"""Similar-question lists: the decided merits cases a merits cell's question reads most like."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai import corpus, provision
from fedcourtsai.cli import _read_similar_question, app
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import cascade, moments
from fedcourtsai.pipeline.documents import KIND_QUESTIONS_PRESENTED
from fedcourtsai.pipeline.same_question import (
    SIMILAR_FLOOR,
    SIMILAR_LIMIT,
    CellCutoff,
    MeritsPopulation,
    Petition,
    QuestionFrame,
    QuestionIndex,
    cell_lists,
    decided_before,
    read_merits_population,
    round_lists,
    similar_cell_lists,
    similar_census,
    similar_decided_cases,
)
from fedcourtsai.schemas import (
    Disposition,
    SameQuestionLists,
    SimilarQuestionEntry,
    SimilarQuestionList,
    Stage,
)
from fedcourtsai.serialize import read_model

runner = CliRunner()

RLUIPA = (
    "Whether a land-use regulation violates the equal terms provision of the Religious "
    + "Land Use and Institutionalized Persons Act."
)
RLUIPA_DAMAGES = (
    "Whether an individual may sue a government official for damages for violations of "
    + "the Religious Land Use and Institutionalized Persons Act."
)
PATENT = (
    "Whether claims directed to a method of detecting cell-free fetal DNA are patent "
    + "eligible under 35 U.S.C. 101 as a law of nature."
)
ARBITRATION = (
    "Whether the Federal Arbitration Act preempts a state rule barring waivers of "
    + "representative claims under the Private Attorneys General Act."
)
HABEAS = (
    "Whether a habeas petitioner must exhaust state remedies before raising an "
    + "ineffective assistance claim in a successive federal petition."
)

MERITS_EVENT = next(m for m in moments.DECLARED_MOMENTS if m.stage == Stage.merits).event_id
CERT_EVENT = moments.DECLARED_MOMENTS[0].event_id


def _petition(
    case_id: str,
    text: str,
    *,
    docketed: date | None = date(2024, 1, 10),
    judgment: str | None = None,
    decided: date | None = None,
    method: str | None = "argued-signed",
) -> Petition:
    return Petition(
        case_id=case_id,
        docket_number=f"24-{case_id.rsplit('/', 1)[-1]}",
        docketed=docketed,
        resolved=None,
        disposition=None,
        text=text,
        judgment=judgment,
        decided=decided,
        method=method if judgment is not None else None,
    )


def _index(*petitions: Petition) -> QuestionIndex:
    # The default ceiling drops every shared word in a fixture this small.
    return QuestionIndex(petitions, max_df_share=1.0)


def _fixture(method: str | None = "argued-signed") -> QuestionIndex:
    return _index(
        _petition("scotus/1", RLUIPA),
        _petition(
            "scotus/2",
            RLUIPA_DAMAGES,
            judgment="affirmed",
            decided=date(2025, 6, 20),
            method=method,
        ),
        _petition("scotus/3", PATENT, judgment="reversed", decided=date(2025, 5, 1)),
        _petition("scotus/4", ARBITRATION, judgment="vacated", decided=date(2025, 5, 2)),
        _petition("scotus/5", HABEAS),
    )


def test_a_decided_case_on_the_same_statute_is_listed_with_its_judgment() -> None:
    listed = similar_decided_cases(_fixture(), "scotus/1", date(2026, 1, 1))
    assert listed[0] == SimilarQuestionEntry(
        docket_number="24-2",
        case_id="scotus/2",
        score=listed[0].score,
        judgment="affirmed",
        decided=date(2025, 6, 20),
    )
    assert listed[0].score > SIMILAR_FLOOR
    # A pending case is never listed, whatever it scores, and nor is the case itself.
    assert {entry.case_id for entry in listed} <= {"scotus/2", "scotus/3", "scotus/4"}


def test_a_case_decided_on_the_cutoff_day_is_not_listed() -> None:
    index = _fixture()
    assert similar_decided_cases(index, "scotus/1", date(2025, 6, 20), floor=0.2) == []
    assert [
        entry.case_id
        for entry in similar_decided_cases(index, "scotus/1", date(2025, 6, 21), floor=0.2)
    ] == ["scotus/2"]


def test_a_summary_order_and_an_undated_judgment_are_outside_the_pool() -> None:
    cutoff = date(2026, 1, 1)
    gvr = _petition(
        "scotus/2", RLUIPA, judgment="vacated", decided=date(2025, 6, 20), method="summary-order"
    )
    assert not decided_before(gvr, cutoff)
    assert similar_decided_cases(_fixture("summary-order"), "scotus/1", cutoff) == []
    assert similar_decided_cases(_fixture(None), "scotus/1", cutoff) == []
    undated = _petition("scotus/2", RLUIPA, judgment="affirmed", decided=None)
    assert not decided_before(undated, cutoff)
    for method in ("argued-signed", "argued-per-curiam", "summary-opinion", "dig"):
        assert decided_before(
            _petition(
                "scotus/2", RLUIPA, judgment="affirmed", decided=date(2025, 1, 1), method=method
            ),
            cutoff,
        )


def test_a_companion_on_the_same_question_is_never_listed() -> None:
    # A companion decided on its own docket while the listing case still reads
    # pending would carry the listing case's own outcome.
    cutoff = date(2026, 1, 1)
    index = _index(
        _petition("scotus/1", RLUIPA, judgment="reversed", decided=date(2025, 3, 1)),
        _petition("scotus/2", RLUIPA, judgment="reversed", decided=date(2025, 3, 1)),
        _petition("scotus/3", RLUIPA_DAMAGES, judgment="affirmed", decided=date(2025, 6, 20)),
        _petition("scotus/4", PATENT, judgment="reversed", decided=date(2025, 5, 1)),
        _petition("scotus/5", HABEAS),
    )
    assert index.scores("scotus/1")["scotus/2"] > 0.99
    listed = similar_decided_cases(index, "scotus/1", cutoff, floor=0.0, limit=10)
    # Nor is the case itself, though it is decided and in the pool.
    assert [entry.case_id for entry in listed] == ["scotus/3"]
    (only,) = similar_cell_lists(
        QuestionFrame(list(index.petitions.values()), max_df_share=1.0),
        [CellCutoff("scotus/1", MERITS_EVENT, cutoff)],
        floor=0.0,
        limit=10,
    )
    assert "scotus/2" not in {entry.case_id for entry in only.cases or []}


def test_the_floor_and_the_limit_bound_the_list() -> None:
    index = _fixture()
    cutoff = date(2026, 1, 1)
    everything = similar_decided_cases(index, "scotus/1", cutoff, floor=0.0, limit=10)
    assert everything[0].case_id == "scotus/2"
    assert len(similar_decided_cases(index, "scotus/1", cutoff, floor=0.0, limit=1)) == 1
    assert similar_decided_cases(index, "scotus/1", cutoff, floor=0.99) == []
    assert [entry.score for entry in everything] == sorted(
        (entry.score for entry in everything), reverse=True
    )


def test_each_merits_cell_gets_its_list_at_its_own_cutoff() -> None:
    frame = QuestionFrame(list(_fixture().petitions.values()), max_df_share=1.0)
    early, late, absent = similar_cell_lists(
        frame,
        [
            CellCutoff("scotus/1", MERITS_EVENT, date(2025, 6, 1)),
            CellCutoff("scotus/1", MERITS_EVENT, date(2025, 7, 15)),
            CellCutoff("scotus/9", MERITS_EVENT, date(2025, 7, 15)),
        ],
        floor=0.2,
    )
    assert (early.decided, early.cases) == (2, [])
    assert (late.decided, late.earliest_decided) == (3, date(2025, 5, 1))
    assert [entry.case_id for entry in late.cases or []] == ["scotus/2"]
    assert (late.floor, late.limit) == (0.2, SIMILAR_LIMIT)
    # A case with no stored text has nothing to match on, which is not an empty list.
    assert absent.cases is None


def test_a_round_builds_each_months_index_once_for_both_lists(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def frame() -> QuestionFrame:
        return QuestionFrame(list(_fixture().petitions.values()), max_df_share=1.0)

    cert = [
        CellCutoff("scotus/1", CERT_EVENT, date(2025, 7, 15)),
        CellCutoff("scotus/5", CERT_EVENT, date(2025, 6, 3)),
    ]
    merits = [
        CellCutoff("scotus/1", MERITS_EVENT, date(2025, 6, 21)),
        CellCutoff("scotus/1", MERITS_EVENT, date(2025, 7, 2)),
        CellCutoff("scotus/9", MERITS_EVENT, date(2025, 8, 2)),
    ]
    one = frame()
    apart = (cell_lists(one, cert).lists, similar_cell_lists(one, merits))
    built: list[int] = []
    build = QuestionFrame.index

    def counted(self: QuestionFrame, cutoff: date) -> QuestionIndex:
        before = self._last
        index = build(self, cutoff)
        if self._last is not before:
            built.append(1)
        return index

    monkeypatch.setattr(QuestionFrame, "index", counted)
    together = round_lists(frame(), cert, merits)
    # Three months hold a cutoff, two of them one of each kind.
    assert len(built) == 3
    assert (together.lists, together.similar) == apart
    assert together.similar[1].cases


def test_the_census_counts_each_cut_over_the_pending_cases() -> None:
    index = _fixture()
    population = MeritsPopulation(judged=7, pending=("scotus/1", "scotus/5", "scotus/9"))
    census = similar_census(index, population, date(2026, 1, 1), floor=0.2)
    assert (census.judged, census.judged_with_text, census.decided) == (7, 3, 3)
    assert (census.pending, census.pending_with_text) == (3, 2)
    assert census.at_threshold["0.5"].cases == 0
    assert census.best_n["1"].cases == 1 and census.best_n["1"].listed == 1
    assert (census.best[0].docket_number, census.best[0].best) == ("24-1", "24-2")


def test_the_list_goes_to_merits_cells_alone() -> None:
    # Offering the list is an input change: the predict prompt names the file
    # and the `similar-question-list` harness boundary dates the cells.
    assert provision.SIMILAR_QUESTION_WITHHELD is False
    # A released list is never undated: the registry holds its boundary,
    # pending or stamped.
    registry = json.loads((Path(provision.__file__).parent / "process_registry.json").read_text())
    assert "similar-question-list" in {row["name"] for row in registry["harness_boundaries"]}
    assert provision.carries_similar_question(MERITS_EVENT)
    assert not provision.carries_similar_question(CERT_EVENT)
    assert not provision.carries_similar_question("evt-order-1")


def _lists(cutoff: date) -> SameQuestionLists:
    return SameQuestionLists(
        lists=[],
        similar=[
            SimilarQuestionList(
                case_id="scotus/1",
                event_id=MERITS_EVENT,
                cutoff=cutoff,
                floor=SIMILAR_FLOOR,
                limit=SIMILAR_LIMIT,
                decided=3,
                earliest_decided=date(2025, 5, 1),
                cases=[],
            )
        ],
    )


def test_a_cell_reads_its_list_only_while_not_held_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "lists.json"
    cutoff = date(2026, 3, 1)
    path.write_text(_lists(cutoff).model_dump_json())

    def read(case: str = "scotus/1", at: date | None = cutoff, mode: str = "forward") -> object:
        return _read_similar_question(path, case, MERITS_EVENT, cutoff=at, mode=mode)

    monkeypatch.setattr(provision, "SIMILAR_QUESTION_WITHHELD", True)
    assert read() is None
    monkeypatch.setattr(provision, "SIMILAR_QUESTION_WITHHELD", False)
    assert read() == _lists(cutoff).similar[0]
    assert read(at=None) == _lists(cutoff).similar[0]
    # A replay cell, another case, a list cut elsewhere, a cert cell, or no file: none.
    assert read(mode="replay") is None
    assert read(case="scotus/2") is None
    assert read(at=date(2026, 3, 2)) is None
    assert _read_similar_question(path, "scotus/1", CERT_EVENT, cutoff=None, mode="forward") is None
    assert (
        _read_similar_question(
            tmp_path / "none.json", "scotus/1", MERITS_EVENT, cutoff=None, mode="forward"
        )
        is None
    )
    # A lists file with no `similar` key reads as none.
    assert SameQuestionLists.model_validate_json('{"lists": []}').similar == []


def test_the_record_carries_the_list_only_while_not_held_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = CasePaths(tmp_path / "data", "scotus", 1)
    placement = provision.Placement(
        snapshot_date=date(2026, 1, 25),
        payload={},
        documents=[],
        provenance="as-stored",
        boundary=None,
        dropped_entries=0,
        dropped_documents=0,
    )
    listed = _lists(date(2026, 1, 26)).similar[0]
    monkeypatch.setattr(provision, "SIMILAR_QUESTION_WITHHELD", True)
    held = provision.write_cell_record(
        paths, "scotus/1", placement, mode="forward", cutoff=None, similar_question=listed
    )
    assert held.similar_question is None and not paths.similar_question.exists()
    monkeypatch.setattr(provision, "SIMILAR_QUESTION_WITHHELD", False)
    written = provision.write_cell_record(
        paths, "scotus/1", placement, mode="forward", cutoff=None, similar_question=listed
    )
    assert written.similar_question == listed
    assert read_model(paths.similar_question, SimilarQuestionList) == listed
    # The next cell provisioned in the same tree, with no list, does not inherit it.
    provision.write_cell_record(paths, "scotus/1", placement, mode="forward", cutoff=None)
    assert not paths.similar_question.exists()


def _seed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A pending granted case, a decided case on its statute, a GVR on it, and filler."""
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "data"))
    texts = {"scotus/1": RLUIPA, "scotus/2": RLUIPA_DAMAGES, "scotus/3": RLUIPA_DAMAGES}
    for n in range(10, 22):
        texts[f"scotus/{n}"] = f"Whether statute{n} bars remedy{n} under clause{n}."
    judged = {
        "scotus/2": ("affirmed", date(2025, 6, 20), "argued-signed"),
        "scotus/3": ("vacated", date(2025, 6, 30), "summary-order"),
    }
    rows = []
    for case_id in texts:
        judgment, decided, method = judged.get(case_id, (None, None, None))
        granted = case_id in judged or case_id == "scotus/1"
        rows.append(
            corpus.CorpusRow(
                case_id=case_id,
                court="scotus",
                docket_number=f"24-{case_id.rsplit('/', 1)[-1]}",
                date_filed=date(2024, 10, 1),
                last_live_polled=date(2026, 8, 27),
                disposition=Disposition.granted if granted else None,
                date_cert_granted=date(2026, 1, 9) if granted else None,
                merits_judgment=judgment,
                merits_decided=decided,
                merits_decision_method=method,
            )
        )
    with corpus.connect(corpus.corpus_db_path(tmp_path / "corpus")) as conn:
        corpus.upsert_rows(conn, rows)
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id=case_id,
                    kind=KIND_QUESTIONS_PRESENTED,
                    url=f"https://example/{case_id}.pdf",
                    fetched_at=date(2026, 8, 27),
                    text=text,
                )
                for case_id, text in texts.items()
            ],
        )


def test_the_population_is_read_off_the_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(tmp_path, monkeypatch)
    db = corpus.corpus_db_path(tmp_path / "corpus")
    with corpus.connect_readonly(db, backend="local") as conn:
        assert read_merits_population(conn, today=date(2026, 12, 1)) == MeritsPopulation(
            judged=2, pending=("scotus/1",)
        )
        # A grant left unparsed past the staleness bound is not a pending case.
        assert read_merits_population(conn, today=date(2029, 1, 1)).pending == ()


def test_the_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "data"))
    assert runner.invoke(app, ["similar-questions"]).exit_code == 1  # no corpus yet
    _seed(tmp_path, monkeypatch)
    assert runner.invoke(app, ["similar-questions", "--as-of", "Dec 1"]).exit_code == 2
    assert runner.invoke(app, ["similar-questions", "--floor", "1.5"]).exit_code == 2
    result = runner.invoke(
        app,
        [
            "similar-questions",
            "--docket",
            "No. 24-1",
            "--docket",
            "24-999",
            "--as-of",
            "2026-12-01",
            "--census",
        ],
    )
    assert result.exit_code == 0, result.output
    out = json.loads(result.stdout)
    # The GVR on the same statute is outside the pool; the argued case is listed.
    assert [entry["docket_number"] for entry in out["lists"]["24-1"]] == ["24-2"]
    assert out["lists"]["24-1"][0]["judgment"] == "affirmed"
    assert out["lists"]["24-999"] is None
    census = out["census"]
    assert (census["judged"], census["judged_with_text"], census["decided"]) == (2, 2, 1)
    assert (census["pending"], census["pending_with_text"]) == (1, 1)
    assert census["best"] == [
        {"docket_number": "24-1", "best": "24-2", "score": out["lists"]["24-1"][0]["score"]}
    ]
    # Before the decision, the list is empty and the pool holds nothing.
    earlier = runner.invoke(
        app, ["similar-questions", "--docket", "24-1", "--as-of", "2025-06-19", "--census"]
    )
    assert json.loads(earlier.stdout)["lists"] == {"24-1": []}
    assert json.loads(earlier.stdout)["census"]["decided"] == 0


def _matrix(tmp_path: Path) -> Path:
    matrix = tmp_path / "matrix.json"
    cells = [
        {"predictor_id": "a", "court": "scotus", "docket": 1, "event_id": event}
        for event in (CERT_EVENT, MERITS_EVENT)
    ]
    matrix.write_text(json.dumps({"include": cells}))
    return matrix


def test_the_lists_command_builds_a_merits_list_only_once_released(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(tmp_path, monkeypatch)
    out = tmp_path / "lists.json"
    args = ["same-question-lists", "--matrix-file", str(_matrix(tmp_path)), "--out", str(out)]
    args += ["--today", "2026-12-01"]
    monkeypatch.setattr(provision, "SIMILAR_QUESTION_WITHHELD", True)
    held = runner.invoke(app, args)
    assert held.exit_code == 0, held.output
    assert SameQuestionLists.model_validate_json(out.read_bytes()).similar == []
    # While held, a round of merits cells alone reads no frame at all.
    alone = tmp_path / "merits.json"
    alone.write_text(
        json.dumps({"include": [{"court": "scotus", "docket": 1, "event_id": MERITS_EVENT}]})
    )
    quiet = runner.invoke(
        app, ["same-question-lists", "--matrix-file", str(alone), "--out", str(out)]
    )
    assert "0 petition(s) in the frame" in quiet.output
    monkeypatch.setattr(provision, "SIMILAR_QUESTION_WITHHELD", False)
    released = runner.invoke(app, args)
    assert released.exit_code == 0, released.output
    lists = SameQuestionLists.model_validate_json(out.read_bytes())
    assert [item.event_id for item in lists.lists] == [CERT_EVENT]
    (similar,) = lists.similar
    assert (similar.case_id, similar.event_id) == ("scotus/1", MERITS_EVENT)
    assert similar.cutoff == date(2026, 12, 2)
    assert similar.decided == 1
    assert [entry.docket_number for entry in similar.cases or []] == ["24-2"]


def test_the_cascade_reads_a_list_only_once_released(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(tmp_path, monkeypatch)
    db = corpus.corpus_db_path(tmp_path / "corpus")
    placement = provision.Placement(
        snapshot_date=date(2026, 11, 30),
        payload={},
        documents=[],
        provenance="as-stored",
        boundary=None,
        dropped_entries=0,
        dropped_documents=0,
    )
    read = provision.CellRead(
        latest=None, documents=[], events=[], row=None, cutoff=None, dated=None
    )

    def lists(mode: str) -> dict[str, SimilarQuestionList]:
        return cascade._read_question_lists(
            db,
            "local",
            "scotus/1",
            {MERITS_EVENT: placement},
            {MERITS_EVENT: read},
            {MERITS_EVENT: mode},
        )[1]

    monkeypatch.setattr(provision, "SIMILAR_QUESTION_WITHHELD", True)
    assert lists("forward") == {}
    monkeypatch.setattr(provision, "SIMILAR_QUESTION_WITHHELD", False)
    assert lists("replay") == {}
    found = lists("forward")[MERITS_EVENT]
    # An uncut cell's list is cut at the day after its snapshot.
    assert found.cutoff == date(2026, 12, 1)
    assert [entry.docket_number for entry in found.cases or []] == ["24-2"]
