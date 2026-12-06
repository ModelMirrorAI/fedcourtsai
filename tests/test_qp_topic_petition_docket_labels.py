"""The docket-only petition frame, end to end: the batched extract, the measure, the accrual."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from fedcourtsai import corpus
from fedcourtsai.cli import app
from fedcourtsai.paths import court_cases_dir
from fedcourtsai.pipeline import qp_topics
from fedcourtsai.schemas import (
    QpTopicLabelEntry,
    QpTopicPetitionDocketLabels,
    QpTopicPetitionDocketReference,
)
from fedcourtsai.serialize import read_model, write_json

runner = CliRunner()

FILED = "Petition for a writ of certiorari filed. (Response due November 12, 2026)"
REFERENCE = range(1, 11)
LISTED = range(1, 15)


def _docket(number: int) -> str:
    return f"25-{100 + number}"


def _seed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Fourteen listed petitions (one with stored questions), one unlisted, a ten-row block."""
    corpus_root, data_root = tmp_path / "corpus", tmp_path / "data"
    with corpus.connect(corpus.corpus_db_path(corpus_root)) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=f"scotus/{number}",
                    court="scotus",
                    docket_number=_docket(number),
                    case_name="Jane Doe v. Pamela Bondi, Attorney General",
                    last_live_polled=date(2026, 12, 1),
                )
                for number in range(1, 16)
            ],
        )
        for number in range(1, 16):
            corpus.upsert_snapshot(
                conn,
                f"scotus/{number}",
                date(2026, 12, 1),
                {
                    "LowerCourt": "United States Court of Appeals for the Fifth Circuit",
                    "ProceedingsandOrder": [
                        {"Date": "Oct 09 2026", "Text": FILED},
                        {"Date": "Nov 30 2026", "Text": "Petition DENIED."},
                    ],
                },
            )
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/14",
                    kind="questions-presented",
                    url="https://www.supremecourt.gov/qp/25-00114qp.pdf",
                    entry_date=None,
                    fetched_at=date(2026, 1, 1),
                    text="Whether the statute applies.",
                )
            ],
        )
        conn.commit()
    for number in LISTED:
        (court_cases_dir(data_root, "scotus") / str(number)).mkdir(parents=True)
    write_json(
        qp_topics.petition_docket_reference_path(data_root),
        QpTopicPetitionDocketReference(
            cases=len(REFERENCE),
            entries=[
                {
                    "case_id": f"scotus/{number}",
                    "docket_number": _docket(number),
                    "label": "immigration",
                }
                for number in sorted(REFERENCE, key=lambda n: f"scotus/{n}")
            ],
        ),
    )
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
    return data_root


def _extract(tmp_path: Path, *flags: str) -> tuple[Path, Result]:
    out = tmp_path / "petition-dockets.json"
    result = runner.invoke(
        app, ["qp-corpus", "--frame", "petition-dockets", "--out", str(out), *flags]
    )
    return out, result


def _label(tmp_path: Path, out: Path, *, miss: int) -> Path:
    """A labeler's lines for the extract, wrong on the first ``miss`` reference rows."""
    wrong = {f"scotus/{number}" for number in list(REFERENCE)[:miss]}
    labels = tmp_path / "labels.jsonl"
    labels.write_text(
        "".join(
            json.dumps(
                {
                    "case_id": row["case_id"],
                    "docket_number": row["docket_number"],
                    "label": "tax" if row["case_id"] in wrong else "immigration",
                }
            )
            + "\n"
            for row in json.loads(out.read_text())
        )
    )
    return labels


def _measure(out: Path, labels: Path) -> Result:
    return runner.invoke(
        app,
        [
            "qp-topics",
            "--frame",
            "petition-dockets",
            "--labels",
            str(labels),
            "--texts",
            str(out),
            "--labeler",
            "claude-code/test",
            "--frame-rows",
            "13",
        ],
    )


def test_the_extract_is_the_listed_petitions_with_no_stored_questions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(tmp_path, monkeypatch)
    out, result = _extract(tmp_path)
    assert result.exit_code == 0, result.output
    rows = json.loads(out.read_text())
    # Unlisted scotus/15 and scotus/14, whose questions are stored, are left out.
    assert sorted(row["case_id"] for row in rows) == sorted(f"scotus/{n}" for n in range(1, 14))
    assert {row["input_kind"] for row in rows} == {"docket-only"}
    assert all([entry["text"] for entry in row["entries"]] == [FILED] for row in rows)
    assert "DENIED" not in out.read_text()
    sidecar = json.loads(out.with_name("petition-dockets.batch.json").read_text())
    assert (sidecar["frame"], sidecar["reference_rows"]) == (13, 10)
    assert sidecar["seed"] == qp_topics.PETITION_DOCKET_BATCH_ORDER_SEED
    assert "petition-docket-extract-v1; 13 docket-only row(s) of 14 listed case(s); 1 with" in (
        result.stderr
    )


@pytest.mark.parametrize("flag", ["--all", "--reference-only"])
def test_the_extract_refuses_the_other_frames_forms(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, flag: str
) -> None:
    _seed(tmp_path, monkeypatch)
    out, result = _extract(tmp_path, flag)
    assert result.exit_code == 2
    assert not out.exists()


def test_a_passing_run_writes_its_own_file_and_the_frame_converges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_root = _seed(tmp_path, monkeypatch)
    out, _ = _extract(tmp_path)
    result = _measure(out, _label(tmp_path, out, miss=1))
    assert result.exit_code == 0, result.output
    assert "vs the docket-only petition block" in result.output
    written = qp_topics.petition_docket_labels_path(data_root)
    artifact = read_model(written, QpTopicPetitionDocketLabels)
    assert (artifact.cases, artifact.vocabulary) == (13, "qp-topic-v2")
    assert {entry.input_kind for entry in artifact.entries} == {"docket-only"}
    # A reference member publishes the block's label, whatever the labeler said.
    by_case = {entry.case_id: entry for entry in artifact.entries}
    assert (by_case["scotus/1"].label, by_case["scotus/1"].source) == ("immigration", "reference")
    assert by_case["scotus/11"].source == "labeler"
    assert artifact.batches[-1].frame_rows == 13
    # Neither other labels file is touched.
    assert not qp_topics.labels_path(data_root).exists()
    assert not qp_topics.application_labels_path(data_root).exists()
    assert runner.invoke(app, ["validate", str(written.parent)]).exit_code == 0

    out.unlink()
    _, again = _extract(tmp_path)
    assert again.exit_code == 1
    assert "converged" in again.stderr
    _, stood_down = _extract(tmp_path, "--converged-ok")
    assert stood_down.exit_code == 0
    assert not out.exists()


def test_a_run_below_the_gate_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_root = _seed(tmp_path, monkeypatch)
    out, _ = _extract(tmp_path)
    result = _measure(out, _label(tmp_path, out, miss=3))
    assert result.exit_code == 1
    assert "of the docket-only petition block" in result.stderr
    assert not qp_topics.petition_docket_labels_path(data_root).exists()


def test_the_measure_refuses_another_frames_extract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_root = _seed(tmp_path, monkeypatch)
    out, _ = _extract(tmp_path)
    labels = _label(tmp_path, out, miss=0)
    rows = json.loads(out.read_text())
    rows[0]["input_kind"] = "application-text"
    out.write_text(json.dumps(rows))
    result = _measure(out, labels)
    assert result.exit_code == 1
    assert "not a petition-dockets extract" in result.stderr
    assert not qp_topics.petition_docket_labels_path(data_root).exists()


def test_a_block_mostly_outside_the_frame_stops_the_extract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_root = _seed(tmp_path, monkeypatch)
    # Two of the ten members are no longer listed, so the frame holds 80% of the block.
    for number in (1, 2):
        (court_cases_dir(data_root, "scotus") / str(number)).rmdir()
    out, result = _extract(tmp_path)
    assert result.exit_code == 1
    assert "docket-only petition reference case(s) are in the frame (80.0%)" in result.stderr
    assert not out.exists()


def test_a_listed_row_stands_for_a_docket_an_unlisted_row_shares(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(tmp_path, monkeypatch)
    with corpus.connect(corpus.corpus_db_path(tmp_path / "corpus")) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/0",
                    court="scotus",
                    docket_number=_docket(11),
                    last_live_polled=date(2026, 12, 1),
                )
            ],
        )
        conn.commit()
    out, result = _extract(tmp_path)
    assert result.exit_code == 0, result.output
    case_ids = {row["case_id"] for row in json.loads(out.read_text())}
    assert "scotus/11" in case_ids
    assert "scotus/0" not in case_ids


def test_the_measure_needs_the_block_and_has_no_replicate_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_root = _seed(tmp_path, monkeypatch)
    out, _ = _extract(tmp_path)
    labels = _label(tmp_path, out, miss=0)
    replicate = runner.invoke(
        app,
        [
            "qp-topics",
            "--frame",
            "petition-dockets",
            "--labels",
            str(labels),
            "--texts",
            str(out),
            "--labeler",
            "claude-code/test",
            "--replicate-out",
            str(tmp_path / "replicate.json"),
        ],
    )
    assert replicate.exit_code == 2
    qp_topics.petition_docket_reference_path(data_root).unlink()
    missing = _measure(out, labels)
    assert missing.exit_code == 1
    assert "no docket-only petition block" in missing.stderr


def test_a_second_batch_accrues_onto_the_first() -> None:
    reference = QpTopicPetitionDocketReference(
        cases=10,
        entries=[
            {"case_id": f"scotus/{n}", "docket_number": _docket(n), "label": "immigration"}
            for n in sorted(REFERENCE, key=lambda n: f"scotus/{n}")
        ],
    )

    def batch(fill: int, prior: QpTopicPetitionDocketLabels | None) -> QpTopicPetitionDocketLabels:
        numbers = [*REFERENCE, fill]
        return qp_topics.build_petition_docket_labels(
            entries=[
                QpTopicLabelEntry(case_id=f"scotus/{n}", docket_number=_docket(n), label="tax")
                if n == fill
                else QpTopicLabelEntry(
                    case_id=f"scotus/{n}", docket_number=_docket(n), label="immigration"
                )
                for n in numbers
            ],
            texts={f"scotus/{n}": qp_topics.QpText(_docket(n), "") for n in numbers},
            reference=reference,
            labeler="claude-code/test",
            prior=prior,
        )

    first = batch(11, None)
    second = batch(12, first)
    assert [row.batch for row in second.batches] == [1, 2]
    assert (second.cases, second.batches[-1].published) == (12, 1)
    by_case = {entry.case_id: entry for entry in second.entries}
    assert (by_case["scotus/11"].batch, by_case["scotus/12"].batch) == (1, 2)
    assert {entry.input_kind for entry in second.entries} == {"docket-only"}


def test_the_batch_summary_names_the_frames_own_seed_and_strata() -> None:
    batch = qp_topics.derive_label_batch(
        frame=[("scotus/1", "25-101")],
        reference=QpTopicPetitionDocketReference(
            cases=1,
            entries=[{"case_id": "scotus/1", "docket_number": "25-101", "label": "tax"}],
        ),
        labeled=set(),
        stratum=qp_topics.petition_stratum_key,
        seed=qp_topics.PETITION_DOCKET_BATCH_ORDER_SEED,
        reference_only=True,
    )
    rendered = qp_topics.render_batch(
        batch, seed=qp_topics.PETITION_DOCKET_BATCH_ORDER_SEED, strata="Term"
    )
    assert "seed 'qp-topic-v2:petition-docket-batch-order'), stratified by Term:" in rendered
    assert "stratified by Term x fee class:" in qp_topics.render_batch(batch)


def test_the_fill_takes_the_newest_term_before_any_older_one() -> None:
    frame = (
        [(f"scotus/{n}", f"26-{n}") for n in range(1, 4)]
        + [(f"scotus/{n}", f"25-{n}") for n in range(10, 16)]
        + [(f"scotus/{n}", f"25-{5000 + n}") for n in range(20, 26)]
        + [(f"scotus/{n}", f"24-{n}") for n in range(30, 40)]
        + [("scotus/99", "23-99")]
    )
    reference = QpTopicPetitionDocketReference(
        cases=1,
        entries=[{"case_id": "scotus/99", "docket_number": "23-99", "label": "tax"}],
    )

    def cut(newest_first: bool) -> dict[str, int]:
        batch = qp_topics.derive_label_batch(
            frame=frame,
            reference=reference,
            labeled=set(),
            ceiling=8,
            seed=qp_topics.PETITION_DOCKET_BATCH_ORDER_SEED,
            newest_first=newest_first,
        )
        assert (batch.reference_rows, batch.fill) == (1, 7)
        return {row.key: row.selected for row in batch.strata}

    # All three 2026 rows, then the 2025 Term's four seats split evenly across
    # its two fee classes, and nothing from 2024.
    assert cut(True) == {"2024/paid": 0, "2025/ifp": 2, "2025/paid": 2, "2026/paid": 3}
    proportional = cut(False)
    assert proportional["2024/paid"] > 0
    assert proportional["2026/paid"] < 3
    batch = qp_topics.derive_label_batch(
        frame=frame, reference=reference, labeled=set(), ceiling=8, newest_first=True
    )
    assert "newest Term first, by Term x fee class:" in qp_topics.render_batch(
        batch, newest_first=True
    )


def test_the_command_fills_the_newest_term_first_and_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_root = _seed(tmp_path, monkeypatch)
    newer = range(101, 104)
    with corpus.connect(corpus.corpus_db_path(tmp_path / "corpus")) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=f"scotus/{number}",
                    court="scotus",
                    docket_number=f"26-{number}",
                    case_name="Jane Doe v. Pamela Bondi, Attorney General",
                    last_live_polled=date(2026, 12, 1),
                )
                for number in newer
            ],
        )
        for number in newer:
            corpus.upsert_snapshot(
                conn,
                f"scotus/{number}",
                date(2026, 12, 1),
                {"ProceedingsandOrder": [{"Date": "Oct 09 2026", "Text": FILED}]},
            )
        conn.commit()
    for number in newer:
        (court_cases_dir(data_root, "scotus") / str(number)).mkdir(parents=True)
    # Room for the block and three more rows, with six unlabeled across two Terms.
    monkeypatch.setattr(qp_topics, "LABEL_ROW_CEILING", len(REFERENCE) + 3)

    out, result = _extract(tmp_path)

    assert result.exit_code == 0, result.output
    sidecar = json.loads(out.with_suffix(".batch.json").read_text())
    assert sidecar["order"] == "newest-term-first"
    assert {row["stratum"]: (row["pool"], row["selected"]) for row in sidecar["strata"]} == {
        "2025/paid": (3, 0),
        "2026/paid": (3, 3),
    }
    assert "newest Term first, by Term x fee class:" in result.output


@pytest.mark.parametrize(
    ("case_id", "docket_number"),
    [
        ("scotus/15", "25-115"),  # in the corpus, with no case directory
        ("scotus/NOT-LISTED free text", "25-101"),
        ("ca9/1", "25-101"),
        (None, "arbitrary agent string"),
    ],
)
def test_a_row_that_names_no_listed_petition_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case_id: str | None, docket_number: str
) -> None:
    data_root = _seed(tmp_path, monkeypatch)
    out, result = _extract(tmp_path)
    assert result.exit_code == 0, result.output
    rows = json.loads(out.read_text())
    # Swap one non-reference row at a constant count, as a rewritten extract would.
    target = next(r for r in rows if int(r["case_id"].split("/")[1]) not in REFERENCE)
    target["case_id"], target["docket_number"] = case_id or target["case_id"], docket_number
    out.write_text(json.dumps(rows))

    measured = _measure(out, _label(tmp_path, out, miss=0))

    assert measured.exit_code == 1
    assert "name no listed petition" in measured.output
    assert not qp_topics.petition_docket_labels_path(data_root).exists()
