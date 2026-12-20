"""The ``Vide``-linked dockets a predict cell reads under ``record/related/``."""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

import boto3
import pytest
from moto import mock_aws
from typer.testing import CliRunner, Result

from fedcourtsai import casestore, corpus
from fedcourtsai.cli import app
from fedcourtsai.fixture import build_fixture_corpus
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import cell_context
from fedcourtsai.pipeline.cascade import run_cascade
from fedcourtsai.pipeline.vide_links import (
    CONSOLIDATED_RELATION,
    MAX_RELATED_DOCKETS,
    consolidated_docket_numbers,
    vide_docket_numbers,
)
from fedcourtsai.pipeline.vided import (
    VIDED_AMICUS_RELATION,
    VIDED_PARTY_RELATION,
    vided_key,
    vided_keys,
)
from fedcourtsai.provision import (
    RelatedRead,
    place_related,
    read_related,
    read_vided,
    related_manifest,
)
from fedcourtsai.schemas import EventKind, Moment, Stage
from tests.conftest import FixtureCorpus
from tests.fixture_metrics import fixture_metrics_root

runner = CliRunner()

_GRANT_DATE = date(2026, 1, 15)
_GRANT_CUTOFF = date(2026, 1, 16)

#: scotus/305 (No. 24-12) as the live channel serves it, linking No. 24-99.
_CELL: dict[str, Any] = {
    "id": 305,
    "docket_number": "24-12",
    "CaseNumber": "24-12 ",
    "RelatedCaseNumber": [
        {"DisplayCaseNumber": "24-99", "RelatedType": "Vide"},
        {"DisplayCaseNumber": "24-12", "RelatedType": "Vide"},
        {"DisplayCaseNumber": "23-500", "RelatedType": "Consolidated"},
        {"DisplayCaseNumber": "24-777", "RelatedType": "Vide"},
    ],
    "docket_entries": [
        {"id": 1, "date_filed": "2025-01-15", "description": "Petition filed."},
        {"id": 2, "date_filed": "2026-01-15", "description": "Petition GRANTED."},
    ],
}

#: The companion, No. 24-99: granted with 24-12, and decided long after.
_COMPANION: dict[str, Any] = {
    "id": 399,
    "docket_number": "24-99",
    "docket_entries": [
        {"id": 1, "date_filed": "2025-01-20", "description": "Cross-petition filed."},
        {"id": 2, "date_filed": "2026-01-15", "description": "Petition GRANTED."},
        {"id": 3, "date_filed": "2026-06-30", "description": "Judgment AFFIRMED."},
    ],
}


def _seed(fixture_corpus: FixtureCorpus) -> None:
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/399",
                    court="scotus",
                    docket_number="24-99",
                    last_live_polled=date(2026, 7, 20),
                )
            ],
        )
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 20), _CELL)
        corpus.upsert_snapshot(conn, "scotus/399", date(2026, 7, 21), _COMPANION)
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-order-judgment",
                    case_id="scotus/305",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.merits,
                    moment=Moment.grant,
                    title="Cascade School District v. Doe",
                    decision_target="judgment",
                    opened_at=_GRANT_DATE,
                )
            ],
        )


def _provision(*args: str) -> Result:
    return runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305", *args])


def _descriptions(payload: dict[str, Any]) -> list[str]:
    return [str(entry["description"]) for entry in payload["docket_entries"]]


def test_only_vide_links_are_read_without_the_dockets_own_number() -> None:
    assert vide_docket_numbers(_CELL) == ("24-99", "24-777")
    assert vide_docket_numbers({"RelatedCaseNumber": "24-99"}) == ()
    assert vide_docket_numbers({}) == ()


def test_the_links_stop_at_the_bound_in_served_order() -> None:
    linked = [
        {"DisplayCaseNumber": f"24-{n}", "RelatedType": "Vide"}
        for n in range(1, MAX_RELATED_DOCKETS + 3)
    ]
    numbers = vide_docket_numbers({"CaseNumber": "25-1", "RelatedCaseNumber": linked})
    assert numbers == tuple(f"24-{n}" for n in range(1, MAX_RELATED_DOCKETS + 1))


def test_a_companion_is_cut_to_the_cells_cutoff() -> None:
    placed = place_related(
        RelatedRead("24-99", "scotus/399", (date(2026, 7, 21), _COMPANION)),
        _GRANT_CUTOFF,
        event="evt-order-judgment",
        mode="replay",
        vintage=date(2026, 7, 20),
    )
    assert placed.payload is not None
    assert _descriptions(placed.payload) == ["Cross-petition filed.", "Petition GRANTED."]
    assert placed.snapshot_date == _GRANT_CUTOFF


def test_an_uncut_forward_cells_companion_is_bounded_by_its_own_snapshot_date() -> None:
    # The companion was pulled a day after the cell's docket; anything it shows
    # from that day on is past what the cell's terminal gate read.
    placed = place_related(
        RelatedRead("24-99", "scotus/399", (date(2026, 7, 21), _COMPANION)),
        None,
        event="evt-petition-disposition",
        mode="forward",
        vintage=date(2026, 6, 30),
    )
    assert placed.payload is not None
    assert "Judgment AFFIRMED." not in _descriptions(placed.payload)
    assert placed.snapshot_date == date(2026, 6, 30)


@pytest.mark.parametrize(
    ("read", "mode", "reason"),
    [
        (RelatedRead("24-777", None, None), "forward", "not in the corpus"),
        (RelatedRead("24-99", "scotus/399", None), "forward", "no stored snapshot"),
        (
            RelatedRead("24-99", "scotus/399", (date(2026, 7, 21), _COMPANION)),
            "replay",
            "a replay cell with no cutoff",
        ),
    ],
)
def test_a_companion_that_cannot_be_placed_is_recorded_with_its_reason(
    read: RelatedRead, mode: str, reason: str
) -> None:
    placed = place_related(
        read, None, event="evt-petition-disposition", mode=mode, vintage=date(2026, 7, 20)
    )
    assert placed.payload is None
    assert placed.reason == reason
    [row] = related_manifest([placed])
    assert row["staged"] is False
    assert row["file"] is None
    assert row["reason"] == reason


def test_provision_stages_the_companion_cut_to_the_moment(fixture_corpus: FixtureCorpus) -> None:
    _seed(fixture_corpus)

    result = _provision("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    staged = json.loads(paths.related_snapshot("24-99").read_text())
    assert _descriptions(staged) == ["Cross-petition filed.", "Petition GRANTED."]
    manifest = json.loads(paths.related_manifest.read_text())
    assert [(row["docket_number"], row["staged"], row["reason"]) for row in manifest] == [
        ("24-99", True, None),
        ("24-777", False, "not in the corpus"),
    ]
    assert "related (24-99, 24-777 (not in the corpus))" in result.output


def test_a_cell_without_an_event_reads_no_companion(fixture_corpus: FixtureCorpus) -> None:
    # The evaluate path names no event: it grades against the resolved docket.
    _seed(fixture_corpus)
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    paths.related_dir.mkdir(parents=True)
    paths.related_snapshot("24-1").write_text("{}")

    result = _provision()

    assert result.exit_code == 0, result.output
    assert not any(paths.related_dir.iterdir())


def test_a_number_not_shaped_as_a_docket_number_is_refused() -> None:
    # The number becomes a file name under record/related/.
    payload = {
        "CaseNumber": "25-1",
        "RelatedCaseNumber": [
            {"DisplayCaseNumber": "../../../x", "RelatedType": "Vide"},
            {"DisplayCaseNumber": "24-99/24-100", "RelatedType": "Vide"},
            {"DisplayCaseNumber": "25A123", "RelatedType": "Vide"},
        ],
    }
    assert vide_docket_numbers(payload) == ("25A123",)


def test_an_entry_listing_several_dockets_links_each() -> None:
    # The Court writes a group of companions into one entry; each number is a
    # link, read in the order written, past the docket's own number and a repeat.
    payload = {
        "CaseNumber": "26-430",
        "RelatedCaseNumber": [
            {"DisplayCaseNumber": "26-199, 26-201, 26-332, 26-335", "RelatedType": "Vide"},
            {"DisplayCaseNumber": "26-201; 26-430 and 26-9", "RelatedType": "Vide"},
        ],
    }
    assert vide_docket_numbers(payload) == ("26-199", "26-201", "26-332", "26-335")
    payload["RelatedCaseNumber"] = [
        {"DisplayCaseNumber": "26-199, ../x, 26-430 & 26-9", "RelatedType": "Vide"}
    ]
    assert vide_docket_numbers(payload) == ("26-199", "26-9")


def test_a_large_group_does_not_crowd_out_a_single_link() -> None:
    # The groups' numbers come after the single-number entries, so the bound
    # keeps a cross-petition the Court lists after a five-docket group.
    payload = {
        "CaseNumber": "23-877",
        "RelatedCaseNumber": [
            {"DisplayCaseNumber": "23-878, 23-879, 23-880, 23-944, 23-1010", "RelatedType": "Vide"},
            {"DisplayCaseNumber": "23-1100", "RelatedType": "Vide"},
        ],
    }
    assert vide_docket_numbers(payload) == ("23-1100", "23-878", "23-879", "23-880")


def test_no_index_is_recorded_as_unread_and_the_own_case_is_dropped() -> None:
    unread = read_related(
        ("24-99",), own_case="scotus/305", resolve=lambda _: None, snapshot=lambda _: None
    )
    assert [(r.docket_number, r.unread) for r in unread] == [
        ("24-99", "no corpus index to resolve it through")
    ]
    placed = place_related(
        unread[0], None, event="evt-petition-disposition", mode="forward", vintage=_GRANT_DATE
    )
    assert placed.reason == "no corpus index to resolve it through"
    own = read_related(
        ("24-12",),
        own_case="scotus/305",
        resolve=lambda _: {"24-12": "scotus/305"},
        snapshot=lambda _: None,
    )
    assert own == ()


def test_the_arrival_moment_bounds_a_companion_before_its_opening_day() -> None:
    # The cell's own docket is cut at the opening entry; a companion carries no
    # anchor, so the opening day is kept out entirely.
    companion = {
        "docket_entries": [
            {"id": 1, "date_filed": "2026-06-21", "description": "Petition filed."},
            {"id": 2, "date_filed": "2026-06-22", "description": "Application submitted."},
            {"id": 3, "date_filed": "2026-06-22", "description": "Application denied."},
        ]
    }
    placed = place_related(
        RelatedRead("26A11", "scotus/306", (date(2026, 7, 1), companion)),
        date(2026, 6, 23),
        event="evt-motion-disposition",
        mode="forward",
        vintage=date(2026, 7, 1),
    )
    assert placed.payload is not None
    assert _descriptions(placed.payload) == ["Petition filed."]


def test_a_companion_loses_its_undated_outcome_markers() -> None:
    granted_later = {
        **_COMPANION,
        "QPLink": "../qp/24-00099qp.pdf",
        "Other": [{"Attorney": "Amicus counsel", "Email": "a@example.com"}],
        "AttorneyHeaderOther": "Other",
        "Petitioner": [{"Attorney": "Self", "Email": "self@example.com"}],
        "PetitionerTitle": "Acme Corp.",
        "RelatedCaseNumber": [{"DisplayCaseNumber": "24-500", "RelatedType": "Vide"}],
        "docket_entries": [*_COMPANION["docket_entries"], {"id": 4, "description": "Undated."}],
    }
    placed = place_related(
        RelatedRead("24-99", "scotus/399", (date(2026, 7, 21), granted_later)),
        _GRANT_CUTOFF,
        event="evt-order-judgment",
        mode="forward",
        vintage=date(2026, 7, 20),
    )
    assert placed.payload is not None
    for key in ("QPLink", "Other", "AttorneyHeaderOther", "Petitioner"):
        assert key not in placed.payload
    assert placed.payload["PetitionerTitle"] == "Acme Corp."
    assert "RelatedCaseNumber" not in placed.payload
    assert "Undated." not in _descriptions(placed.payload)


def test_links_are_read_off_the_placed_snapshot(fixture_corpus: FixtureCorpus) -> None:
    # A dated snapshot from before the moment links nothing; the latest pull
    # links 24-99. The cell reads its moment's links, not today's.
    _seed(fixture_corpus)
    unlinked = {key: value for key, value in _CELL.items() if key != "RelatedCaseNumber"}
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", _GRANT_DATE, unlinked)

    result = _provision("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.related_manifest.exists()


def test_out_leaves_the_record_untouched(fixture_corpus: FixtureCorpus, tmp_path: Any) -> None:
    _seed(fixture_corpus)
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    paths.related_dir.mkdir(parents=True)
    paths.related_snapshot("24-1").write_text("{}")

    result = _provision("--event", "evt-order-judgment", "--out", str(tmp_path / "copy.json"))

    assert result.exit_code == 0, result.output
    assert paths.related_snapshot("24-1").exists()


def test_the_live_lookup_reads_only_the_live_slice(fixture_corpus: FixtureCorpus) -> None:
    _seed(fixture_corpus)
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(case_id="scotus/398", court="scotus", docket_number="24-98"),
                corpus.CorpusRow(
                    case_id="scotus/1399",
                    court="scotus",
                    docket_number="No. 24-99",
                    last_live_polled=date(2026, 7, 20),
                ),
            ],
        )
        found = corpus.live_scotus_case_ids_by_docket_numbers(conn, ["24-99", "24-98", "24-7"])
    assert found == {"24-99": "scotus/399"}


@mock_aws
def test_the_casestore_backend_stages_the_same_companions(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The production backend: numbers resolve through the index, payloads come from the store."""
    boto3.client("s3", region_name="us-east-1").create_bucket(Bucket="fcai-rel")
    monkeypatch.setenv("FEDCOURTS_CASESTORE_URL", "s3://fcai-rel/casestore/v1")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    corpus_root = tmp_path / "corpus"
    corpus_root.mkdir()
    casestore.set_active_transport(casestore.transport_from_settings())
    build_fixture_corpus(corpus.corpus_db_path(corpus_root))
    _seed_vided(FixtureCorpus(corpus_root=corpus_root, data_root=tmp_path / "unused"))
    casestore.reset_active_transport()

    def tree(backend: str, data_root: Any) -> dict[str, bytes]:
        monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
        monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
        result = _provision("--event", "evt-order-judgment", "--corpus-backend", backend)
        assert result.exit_code == 0, result.output
        related = CasePaths(data_root, "scotus", 305).related_dir
        return {p.name: p.read_bytes() for p in sorted(related.iterdir())}

    blob = tree("local", tmp_path / "blob")
    store = tree("casestore", tmp_path / "cs")
    assert set(blob) == {"24-99.json", "24-450.json", "related.json"}
    assert blob == store


def test_a_refused_cell_reads_no_companion(
    fixture_corpus: FixtureCorpus, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(fixture_corpus)
    decided = {
        **_CELL,
        "docket_entries": [
            *_CELL["docket_entries"],
            {"id": 3, "date_filed": "2026-06-30", "description": "Judgment REVERSED."},
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 22), decided)

    def _no_lookup(*_args: object) -> None:
        raise AssertionError("a refused cell resolved its companions")

    monkeypatch.setattr(corpus, "live_scotus_case_ids_by_docket_numbers", _no_lookup)

    result = _provision("--event", "evt-order-judgment", "--refuse-terminal")

    assert result.exit_code == 3, result.output
    assert not CasePaths(fixture_corpus.data_root, "scotus", 305).related_dir.exists()


def test_the_local_cascade_stages_the_companion(
    fixture_corpus: FixtureCorpus, tmp_path: Any
) -> None:
    _seed(fixture_corpus)

    report = run_cascade(
        corpus_db_path=fixture_corpus.db_path,
        data_root=fixture_corpus.data_root,
        config_root=Path("config"),
        metrics_root=fixture_metrics_root(tmp_path),
        court="scotus",
        docket=305,
        event="evt-order-judgment",
        run_id="20260720T120000Z",
    )

    assert report.valid, report.problems
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    manifest = json.loads(paths.related_manifest.read_text())
    assert [(row["docket_number"], row["staged"]) for row in manifest] == [
        ("24-99", True),
        ("24-777", False),
    ]
    staged = json.loads(paths.related_snapshot("24-99").read_text())
    assert _descriptions(staged) == ["Cross-petition filed.", "Petition GRANTED."]


def test_the_context_freezes_the_placed_payloads_links() -> None:
    context = cell_context.build("scotus/305", date(2026, 7, 20), _CELL, "forward")
    assert context.vide_links == ["24-99", "24-777"]
    unlinked = {key: value for key, value in _CELL.items() if key != "RelatedCaseNumber"}
    assert cell_context.build("scotus/305", date(2026, 7, 20), unlinked, "forward").vide_links == []
    rest = {"id": 305, "docket_number": "24-12", "docket_entries": []}
    assert cell_context.build("scotus/305", date(2026, 7, 20), rest, "forward").vide_links is None


def test_the_provisioned_context_carries_the_links(fixture_corpus: FixtureCorpus) -> None:
    _seed(fixture_corpus)

    result = _provision("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert json.loads(paths.cell_context.read_text())["vide_links"] == ["24-99", "24-777"]


#: A VIDED amicus brief scotus/305 shows before the grant cutoff, and one it
#: shows only after it.
_EARLY_BRIEF = ("2025-06-02", "Brief amici curiae of Example Foundation filed.  VIDED.")
_LATE_BRIEF = ("2026-02-02", "Brief amicus curiae of Later Institute filed.  VIDED.")


def _key(brief: tuple[str, str]) -> str:
    key = vided_key(brief[1], brief[0])
    assert key is not None
    return key


def _seed_vided(fixture_corpus: FixtureCorpus) -> None:
    """scotus/305 with both briefs, and three dockets that share one."""
    _seed(fixture_corpus)
    cell = {
        **_CELL,
        "docket_entries": [
            *_CELL["docket_entries"],
            *(
                {"id": 10 + n, "date_filed": filed, "description": text}
                for n, (filed, text) in enumerate((_EARLY_BRIEF, _LATE_BRIEF))
            ),
        ],
    }
    shared = {
        "scotus/450": ("24-450", [_key(_EARLY_BRIEF)]),
        "scotus/460": ("24-460", [_key(_LATE_BRIEF)]),
        # A docket the Court also links as Vide is read once, as Vide.
        "scotus/399": ("24-99", [_key(_EARLY_BRIEF)]),
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 20), cell)
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=case_id,
                    court="scotus",
                    docket_number=number,
                    last_live_polled=date(2026, 7, 20),
                    vided_amicus=keys,
                )
                for case_id, (number, keys) in shared.items()
            ],
        )
        for case_id, (number, _) in shared.items():
            if case_id != "scotus/399":
                corpus.upsert_snapshot(
                    conn,
                    case_id,
                    date(2026, 7, 21),
                    {**_COMPANION, "id": int(case_id.split("/")[1]), "docket_number": number},
                )


def _companion(case_id: str, number: str, *shared: str) -> corpus.VidedCompanion:
    return corpus.VidedCompanion(case_id, number, tuple(shared))


def test_a_vided_read_skips_what_the_cell_already_reads_and_stops_at_the_bound() -> None:
    found = [
        _companion("scotus/399", "24-99", "a", "b"),
        _companion("scotus/305", "24-12", "a"),
        _companion("scotus/1", "not a number", "a"),
        *(_companion(f"scotus/{n}", f"24-{n}", "a") for n in range(500, 510)),
    ]
    asked: list[list[str]] = []

    def find(keys: Any) -> list[corpus.VidedCompanion]:
        asked.append(list(keys))
        return found

    reads = read_vided(
        ["a", "b"],
        own_case="scotus/305",
        linked=["24-99"],
        find=find,
        snapshot=lambda case_id: (date(2026, 7, 21), {"id": case_id}),
    )
    assert asked == [["a", "b"]]
    assert [r.docket_number for r in reads] == ["24-500", "24-501", "24-502"]
    assert len(reads) == MAX_RELATED_DOCKETS - 1
    assert {(r.relation, r.shared) for r in reads} == {(VIDED_AMICUS_RELATION, 1)}


def test_a_vided_read_takes_a_party_tie_before_an_amicus_one() -> None:
    party = "2026-10-30|a court|24 644"
    found = [
        *(_companion(f"scotus/{n}", f"24-{n}", "a", "b") for n in range(500, 504)),
        _companion("scotus/600", "24-600", party),
    ]
    reads = read_vided(
        ["a", "b", party],
        own_case="scotus/305",
        linked=[],
        find=lambda _keys: found,
        snapshot=lambda case_id: (date(2026, 7, 21), {"id": case_id}),
    )
    assert [(r.docket_number, r.relation, r.shared) for r in reads] == [
        ("24-600", VIDED_PARTY_RELATION, 1),
        ("24-500", VIDED_AMICUS_RELATION, 2),
        ("24-501", VIDED_AMICUS_RELATION, 2),
        ("24-502", VIDED_AMICUS_RELATION, 2),
    ]


def test_a_vided_read_with_no_keys_room_or_index_reads_nothing() -> None:
    def find(_keys: Any) -> list[corpus.VidedCompanion] | None:
        return None

    def never(_keys: Any) -> list[corpus.VidedCompanion]:
        raise AssertionError("asked the index with nothing to ask")

    def snapshot(_case: str) -> None:
        return None

    assert read_vided(["a"], own_case="scotus/305", linked=[], find=find, snapshot=snapshot) == ()
    assert read_vided([], own_case="scotus/305", linked=[], find=never, snapshot=snapshot) == ()
    full = [f"24-{n}" for n in range(MAX_RELATED_DOCKETS)]
    assert (
        read_vided(["a"], own_case="scotus/305", linked=full, find=never, snapshot=snapshot) == ()
    )


def test_a_vided_rows_manifest_names_its_relation_and_strength() -> None:
    read = RelatedRead(
        "24-450",
        "scotus/450",
        (date(2026, 7, 21), _COMPANION),
        relation=VIDED_AMICUS_RELATION,
        shared=2,
    )
    staged = place_related(
        read, _GRANT_CUTOFF, event="evt-order-judgment", mode="replay", vintage=date(2026, 7, 20)
    )
    unstaged = place_related(
        RelatedRead("24-460", "scotus/460", None, relation=VIDED_AMICUS_RELATION, shared=1),
        _GRANT_CUTOFF,
        event="evt-order-judgment",
        mode="replay",
        vintage=date(2026, 7, 20),
    )
    vide = place_related(
        RelatedRead("24-99", "scotus/399", (date(2026, 7, 21), _COMPANION)),
        _GRANT_CUTOFF,
        event="evt-order-judgment",
        mode="replay",
        vintage=date(2026, 7, 20),
    )
    rows = related_manifest([vide, staged, unstaged])
    assert [(r["relation"], r["shared_briefs"], r["staged"]) for r in rows] == [
        ("Vide", None, True),
        (VIDED_AMICUS_RELATION, 2, True),
        (VIDED_AMICUS_RELATION, 1, False),
    ]


def test_provision_stages_a_vided_companion_from_the_placed_briefs(
    fixture_corpus: FixtureCorpus,
) -> None:
    _seed_vided(fixture_corpus)

    result = _provision("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    manifest = json.loads(paths.related_manifest.read_text())
    # 24-460 shares only the brief filed after the cutoff, which the placed
    # docket does not show; 24-99 is read once, as the Court's own link.
    assert [
        (row["docket_number"], row["relation"], row["shared_briefs"], row["staged"])
        for row in manifest
    ] == [
        ("24-99", "Vide", None, True),
        ("24-777", "Vide", None, False),
        ("24-450", VIDED_AMICUS_RELATION, 1, True),
    ]
    staged = json.loads(paths.related_snapshot("24-450").read_text())
    assert _descriptions(staged) == ["Cross-petition filed.", "Petition GRANTED."]
    assert "24-450 [vided-amicus x1]" in result.output


def test_provision_stages_a_companion_tied_by_a_vided_opposition(
    fixture_corpus: FixtureCorpus,
) -> None:
    """Two petitions from one case below, one opposition worded for each docket."""
    _seed(fixture_corpus)
    below = {"LowerCourt": "A Court of Appeals", "LowerCourtCaseNumbers": "(24-644)"}
    cell = {
        **_CELL,
        **below,
        "docket_entries": [
            *_CELL["docket_entries"],
            {
                "id": 10,
                "date_filed": "2025-06-02",
                "description": "Brief of respondent Jane Roe in opposition filed.  VIDED.",
            },
        ],
    }
    companion = {
        **below,
        "docket_entries": [
            {
                "date_filed": "2025-06-02",
                "description": "Brief of respondents Jane Roe, et al. in opposition filed. VIDED.",
            }
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 20), cell)
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/450",
                    court="scotus",
                    docket_number="24-450",
                    last_live_polled=date(2026, 7, 20),
                    vided_amicus=vided_keys(companion),
                )
            ],
        )
        corpus.upsert_snapshot(
            conn,
            "scotus/450",
            date(2026, 7, 21),
            {**_COMPANION, "id": 450, "docket_number": "24-450"},
        )

    result = _provision("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    manifest = json.loads(paths.related_manifest.read_text())
    assert [
        (row["docket_number"], row["relation"], row["shared_briefs"], row["staged"])
        for row in manifest
    ] == [
        ("24-99", "Vide", None, True),
        ("24-777", "Vide", None, False),
        ("24-450", VIDED_PARTY_RELATION, 1, True),
    ]
    assert "24-450 [vided-party x1]" in result.output


def test_the_local_cascade_stages_the_vided_companion(
    fixture_corpus: FixtureCorpus, tmp_path: Any
) -> None:
    _seed_vided(fixture_corpus)

    report = run_cascade(
        corpus_db_path=fixture_corpus.db_path,
        data_root=fixture_corpus.data_root,
        config_root=Path("config"),
        metrics_root=fixture_metrics_root(tmp_path),
        court="scotus",
        docket=305,
        event="evt-order-judgment",
        run_id="20260720T120000Z",
    )

    assert report.valid, report.problems
    manifest = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 305).related_manifest.read_text()
    )
    assert [(row["docket_number"], row["relation"]) for row in manifest] == [
        ("24-99", "Vide"),
        ("24-777", "Vide"),
        ("24-450", VIDED_AMICUS_RELATION),
    ]


_CONSOLIDATING_GRANT = (
    "Petition GRANTED.  The petition for a writ of certiorari in No. 24-450 is GRANTED.  "
    + "The cases are consolidated, and a total of one hour is allotted for oral argument.  VIDED."
)


def _ordered(*texts: str, number: str = "24-12") -> dict[str, Any]:
    return {
        "CaseNumber": number,
        "ProceedingsandOrder": [{"Date": "Jan 15 2026", "Text": text} for text in texts],
    }


def test_a_consolidating_order_names_its_dockets() -> None:
    assert consolidated_docket_numbers(_ordered(_CONSOLIDATING_GRANT)) == ("24-450",)
    several = (
        "Petition GRANTED. The petitions for writs of certiorari in Nos. 24-12, 24-450 and "
        + "24-1540 are granted. The cases are consolidated."
    )
    assert consolidated_docket_numbers(_ordered(several)) == ("24-450", "24-1540")
    each = (
        "The petitions for writs of certiorari in No. 24-450 and No. 24-460 are granted. "
        + "The cases are consolidated, and a total of one hour is allotted for oral argument."
    )
    assert consolidated_docket_numbers(_ordered(each)) == ("24-450", "24-460")
    joined = "Petition GRANTED and consolidated with No. 24-450. A total of one hour is allotted."
    assert consolidated_docket_numbers(_ordered(joined)) == ("24-450",)
    # A lower court's number is not a petition's.
    below = (
        "The petition is granted as to Federal Circuit case No. 2020-1037, and the petition "
        + "in No. 24-450 is granted. The cases are consolidated."
    )
    assert consolidated_docket_numbers(_ordered(below)) == ("24-450",)


def test_an_entry_that_consolidates_no_cases_names_none() -> None:
    quiet = [
        "Consolidated brief of petitioners filed (also in 24-450). VIDED.",
        "The motion to consolidate No. 24-450 is denied.",
        "Petition GRANTED. The petition for a writ of certiorari in No. 24-450 is granted.",
        # The Clerk's notice names where the filings go, not which cases the Court joined.
        "Because the Court has consolidated these cases for briefing and oral argument, future "
        + "filings and activity in the cases will now be reflected on the docket of No. 24-450.",
        "The cases are consolidated, and a total of one hour is allotted for oral argument.",
    ]
    assert consolidated_docket_numbers(_ordered(*quiet)) == ()
    assert consolidated_docket_numbers({"CaseNumber": "24-12"}) == ()


@pytest.mark.parametrize(
    "text",
    [
        "Motion of petitioner to have the case consolidated with No. 24-450 DENIED.",
        "Motion of petitioner that the case be consolidated with No. 24-450 filed.",
        "This case is not consolidated with No. 24-450.",
        "Brief of respondents in opposition filed. (Below, consolidated with No. 21-5028.)",
        # A court of appeals' case number, which "in" does not introduce.
        "Petition GRANTED. The mandate of the Court of Appeals, case No. 19-1540, is hereby "
        + "stayed. The petition is granted. The cases are consolidated.",
        # After the clause the order sets briefing by docket and names no member.
        "Petition GRANTED. The cases are consolidated. Respondents in No. 24-450 shall file "
        + "an opening brief.",
        # Worded another way: missed, not guessed at.
        "The petitions (24-450, 24-460) are GRANTED. The cases are consolidated.",
        "Petition GRANTED and consolidated with 24-450.",
    ],
)
def test_a_number_the_order_does_not_consolidate_is_not_read(text: str) -> None:
    assert consolidated_docket_numbers(_ordered(text)) == ()


def test_a_later_severance_takes_the_docket_back_out() -> None:
    severance = "This case is no longer consolidated with No. 24-450, Doe v. Roe, and one hour"
    assert consolidated_docket_numbers(_ordered(_CONSOLIDATING_GRANT, severance)) == ()
    # A severance alone names nothing, and one naming another docket removes only that one.
    assert consolidated_docket_numbers(_ordered(severance)) == ()
    other = "This case is no longer consolidated with No. 24-460."
    assert consolidated_docket_numbers(_ordered(_CONSOLIDATING_GRANT, other)) == ("24-450",)


def test_the_own_number_is_skipped_on_either_payload_shape_and_a_dash_is_folded() -> None:
    listed = (
        "The petitions in Nos. 24-12, 24-450 and 24-460 are granted. The cases are consolidated."
    )
    rest = {
        "docket_number": "24-12",
        "docket_entries": [{"date_filed": "2026-01-15", "description": listed}],
    }
    assert consolidated_docket_numbers(rest, linked=("24-98", "24-99")) == ("24-450", "24-460")
    dashed = "Petition GRANTED and consolidated with No. 24\u2013450."
    assert consolidated_docket_numbers(_ordered(dashed)) == ("24-450",)


def test_a_consolidated_read_skips_the_links_and_stops_at_the_room_they_leave() -> None:
    payload = _ordered(
        "The petitions in Nos. 24-99, 24-450, 24-460 and 24-470 are granted. "
        + "The cases are consolidated."
    )
    assert consolidated_docket_numbers(payload, linked=("24-99", "24-777")) == ("24-450", "24-460")
    full = tuple(f"24-{n}" for n in range(900, 900 + MAX_RELATED_DOCKETS))
    assert consolidated_docket_numbers(payload, linked=full) == ()


def test_a_consolidated_row_names_its_relation_staged_or_not() -> None:
    reads = read_related(
        ("24-450", "24-460"),
        own_case="scotus/305",
        resolve=lambda _: {"24-450": "scotus/450"},
        snapshot=lambda _: (date(2026, 7, 21), _COMPANION),
        relation=CONSOLIDATED_RELATION,
    )
    placed = [
        place_related(
            read, _GRANT_CUTOFF, event="evt-order-judgment", mode="forward", vintage=_GRANT_DATE
        )
        for read in reads
    ]
    assert [
        (r["docket_number"], r["relation"], r["shared_briefs"], r["staged"], r["reason"])
        for r in related_manifest(placed)
    ] == [
        ("24-450", CONSOLIDATED_RELATION, None, True, None),
        ("24-460", CONSOLIDATED_RELATION, None, False, "not in the corpus"),
    ]
    unread = read_related(
        ("24-450",),
        own_case="scotus/305",
        resolve=lambda _: None,
        snapshot=lambda _: None,
        relation=CONSOLIDATED_RELATION,
    )
    assert [(r.relation, r.unread) for r in unread] == [
        (CONSOLIDATED_RELATION, "no corpus index to resolve it through")
    ]


def _seed_consolidated(fixture_corpus: FixtureCorpus) -> None:
    """The cell's grant consolidates it with No. 24-450, which the Court does not link."""
    _seed(fixture_corpus)
    cell = {
        **_CELL,
        "docket_entries": [
            _CELL["docket_entries"][0],
            {"id": 2, "date_filed": "2026-01-15", "description": _CONSOLIDATING_GRANT},
            {
                "id": 3,
                "date_filed": "2026-03-02",
                "description": "Petition GRANTED and consolidated with No. 24-460.",
            },
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 20), cell)
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/450",
                    court="scotus",
                    docket_number="24-450",
                    last_live_polled=date(2026, 7, 20),
                )
            ],
        )
        corpus.upsert_snapshot(
            conn,
            "scotus/450",
            date(2026, 7, 21),
            {**_COMPANION, "id": 450, "docket_number": "24-450"},
        )


def test_provision_stages_the_docket_the_grant_order_consolidates(
    fixture_corpus: FixtureCorpus,
) -> None:
    _seed_consolidated(fixture_corpus)

    result = _provision("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    manifest = json.loads(paths.related_manifest.read_text())
    # 24-460 is named by an order entered after the cell's moment, which the
    # placed docket does not show.
    assert [
        (row["docket_number"], row["relation"], row["shared_briefs"], row["staged"])
        for row in manifest
    ] == [
        ("24-99", "Vide", None, True),
        ("24-777", "Vide", None, False),
        ("24-450", CONSOLIDATED_RELATION, None, True),
    ]
    staged = json.loads(paths.related_snapshot("24-450").read_text())
    assert _descriptions(staged) == ["Cross-petition filed.", "Petition GRANTED."]
    assert "24-450 [consolidated])" in result.output
    # The frozen list stays the Court's own links.
    assert json.loads(paths.cell_context.read_text())["vide_links"] == ["24-99", "24-777"]


@mock_aws
def test_the_casestore_backend_stages_the_same_consolidated_docket(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    boto3.client("s3", region_name="us-east-1").create_bucket(Bucket="fcai-rel")
    monkeypatch.setenv("FEDCOURTS_CASESTORE_URL", "s3://fcai-rel/casestore/v1")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    corpus_root = tmp_path / "corpus"
    corpus_root.mkdir()
    casestore.set_active_transport(casestore.transport_from_settings())
    build_fixture_corpus(corpus.corpus_db_path(corpus_root))
    _seed_consolidated(FixtureCorpus(corpus_root=corpus_root, data_root=tmp_path / "unused"))
    casestore.reset_active_transport()

    def tree(backend: str, data_root: Any) -> dict[str, bytes]:
        monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
        monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
        result = _provision("--event", "evt-order-judgment", "--corpus-backend", backend)
        assert result.exit_code == 0, result.output
        related = CasePaths(data_root, "scotus", 305).related_dir
        return {p.name: p.read_bytes() for p in sorted(related.iterdir())}

    blob = tree("local", tmp_path / "blob")
    store = tree("casestore", tmp_path / "cs")
    assert set(blob) == {"24-99.json", "24-450.json", "related.json"}
    assert blob == store


def test_the_local_cascade_stages_the_consolidated_docket(
    fixture_corpus: FixtureCorpus, tmp_path: Any
) -> None:
    _seed_consolidated(fixture_corpus)

    report = run_cascade(
        corpus_db_path=fixture_corpus.db_path,
        data_root=fixture_corpus.data_root,
        config_root=Path("config"),
        metrics_root=fixture_metrics_root(tmp_path),
        court="scotus",
        docket=305,
        event="evt-order-judgment",
        run_id="20260720T120000Z",
    )

    assert report.valid, report.problems
    manifest = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 305).related_manifest.read_text()
    )
    assert [(row["docket_number"], row["relation"]) for row in manifest] == [
        ("24-99", "Vide"),
        ("24-777", "Vide"),
        ("24-450", CONSOLIDATED_RELATION),
    ]


def test_the_census_counts_the_dockets_only_the_order_ties(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = Path(__file__).resolve().parents[1] / "scripts/checks/consolidating_order_census.py"
    spec = importlib.util.spec_from_file_location("_census_check_consolidating_order", path)
    assert spec is not None and spec.loader is not None
    census = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, census)
    spec.loader.exec_module(census)

    def order(other: str) -> str:
        return (
            f"Petition GRANTED. The petition for a writ of certiorari in No. {other} is granted. "
            + "The cases are consolidated."
        )

    linked = {"RelatedCaseNumber": [{"DisplayCaseNumber": "26-4", "RelatedType": "Vide"}]}
    granted = date(2026, 12, 11)
    dockets: dict[str, tuple[str, dict[str, Any], date | None]] = {
        # Consolidated in the grant order, never linked: the pair to find.
        "scotus/1": ("26-1", _ordered(order("26-2"), number="26-1"), granted),
        "scotus/2": ("26-2", _ordered(order("26-1"), number="26-2"), granted),
        # The same order on a docket the Court links, and one naming an absent docket.
        "scotus/3": ("26-3", {**_ordered(order("26-4"), number="26-3"), **linked}, granted),
        "scotus/4": ("26-4", _ordered(order("26-99"), number="26-4"), granted),
        # Granted alone, and one not granted, which is never read.
        "scotus/5": ("26-5", _ordered("Petition GRANTED.", number="26-5"), granted),
        "scotus/6": ("26-6", _ordered(order("26-1"), number="26-6"), None),
        # Not granted but queued for a forecast: read beside them, and it carries no order.
        "scotus/7": ("26-7", _ordered("Petition filed.", number="26-7"), None),
    }
    queued = {"scotus/7": date(2026, 12, 1)}
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=case_id,
                    court="scotus",
                    docket_number=number,
                    last_live_polled=date(2026, 12, 12),
                    date_cert_granted=when,
                    predict_queued_at=queued.get(case_id),
                )
                for case_id, (number, _, when) in dockets.items()
            ],
        )
        for case_id, (_, payload, _) in dockets.items():
            corpus.upsert_snapshot(conn, case_id, date(2026, 12, 12), payload)
    with corpus.connect_readonly(db) as reader:
        counted = census.run_census(reader, 17, 26)
    assert (counted.read, counted.no_snapshot, counted.ordered) == (5, 0, 4)
    assert counted.unlinked == {"26-1": ("26-2",), "26-2": ("26-1",), "26-4": ("26-99",)}
    assert counted.absent == ["26-99"]
    assert (counted.ungranted_read, counted.ungranted_no_snapshot) == (1, 0)
    assert counted.ungranted_ordered == []
    text = census.render(counted, 17, 26)
    assert "naming a docket not linked as Vide: 3" in text and "GRANTED" not in text


def test_a_docket_the_order_names_is_not_read_again_as_a_vided_candidate(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The consolidated docket shares a VIDED brief with the cell too, as a real pair does."""
    _seed_vided(fixture_corpus)
    with corpus.connect(fixture_corpus.db_path) as conn:
        stored = corpus.latest_snapshot(conn, "scotus/305")
        assert stored is not None
        order = {"id": 20, "date_filed": "2026-01-15", "description": _CONSOLIDATING_GRANT}
        cell = {**stored[1], "docket_entries": [*stored[1]["docket_entries"], order]}
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 20), cell)

    result = _provision("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    manifest = json.loads(paths.related_manifest.read_text())
    assert [(row["docket_number"], row["relation"], row["shared_briefs"]) for row in manifest] == [
        ("24-99", "Vide", None),
        ("24-777", "Vide", None),
        ("24-450", CONSOLIDATED_RELATION, None),
    ]
