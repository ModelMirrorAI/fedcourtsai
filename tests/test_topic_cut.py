"""The per-topic forecast cut: every forecast joined to its case's topic, per moment."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from fedcourtsai.cli import app
from fedcourtsai.integrity import FORWARD
from fedcourtsai.leaderboard import cell_facts, skill_components, stage_moment_key, vote_scores
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import qp_topics
from fedcourtsai.schemas import (
    EventKind,
    QpTopicApplicationLabels,
    QpTopicLabel,
    Stage,
    TopicCut,
)
from fedcourtsai.serialize import read_model, write_json
from fedcourtsai.store import stratify
from fedcourtsai.topic_cut import UNLABELED, build_topic_cut, frame_for
from tests.test_docket_pack import _petition_docket_labels, _qp_labels
from tests.test_leaderboard import _evaluation, _write_cell

runner = CliRunner()


def _application_labels(path: Path, primaries: dict[str, QpTopicLabel]) -> None:
    """An application labels artifact, derived from the petition fixture's shape."""
    petition = _qp_labels(path, primaries)
    dumped = petition.read_text(encoding="utf-8")
    raw = json.loads(dumped)
    raw["vocabulary"] = "qp-topic-v1"
    raw["extract_rule"] = "application-extract-v1"
    for entry in raw["entries"]:
        entry["input_kind"] = "docket-only"
    write_json(path, QpTopicApplicationLabels.model_validate(raw))


def _cut(data_root: Path) -> TopicCut:
    cells = list(stratify(data_root, frozen_only=False).cells)
    return build_topic_cut(
        data_root,
        cells,
        process_scope="all",
        skills=skill_components(cells, data_root, None),
        facts=cell_facts(cells, data_root),
        vote_scores=vote_scores(cells, data_root),
    )


def _ledger(data_root: Path) -> None:
    """Cert forecasts on a labeled and an unlabeled case, an interim forecast, a
    merits forecast and a stage-less one."""
    _write_cell(data_root, _evaluation("alpha", case_id="scotus/101", event_id="evt-a"))
    _write_cell(data_root, _evaluation("beta", case_id="scotus/101", event_id="evt-a"))
    _write_cell(data_root, _evaluation("alpha", case_id="scotus/202", event_id="evt-b"))
    _write_cell(
        data_root,
        _evaluation("alpha", case_id="scotus/303", event_id="evt-c"),
        kind=EventKind.motion,
        stage=Stage.interim,
    )
    _write_cell(
        data_root,
        _evaluation("alpha", case_id="scotus/101", event_id="evt-m"),
        stage=Stage.merits,
    )
    _write_cell(
        data_root,
        _evaluation("alpha", case_id="scotus/404", event_id="evt-o"),
        kind=EventKind.order,
    )


def test_frame_for_joins_cert_and_merits_to_petitions_and_interim_to_applications() -> None:
    assert frame_for(Stage.cert) == "petitions"
    assert frame_for(Stage.merits) == "petitions"
    assert frame_for(Stage.interim) == "applications"
    assert frame_for(None) is None
    # The record models store the stage as its string; the join must still hold.
    stored = "interim"
    assert frame_for(stored) == "applications"  # type: ignore[arg-type]


def test_each_forecast_joins_its_frame_and_the_unlabeled_row_keeps_the_rest(
    tmp_path: Path,
) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    # scotus/303 carries a petition label too, which an interim forecast must not read.
    _qp_labels(
        qp_topics.labels_path(data_root),
        {"scotus/101": "criminal-law", "scotus/303": "tax"},
    )
    _application_labels(qp_topics.application_labels_path(data_root), {"scotus/303": "immigration"})

    cut = _cut(data_root)

    rows = {(c.moment.split("@", 1)[0], c.topic): c for c in cut.cells}
    assert set(rows) == {
        ("cert", "criminal-law"),
        ("cert", UNLABELED),
        ("interim", "immigration"),
        ("merits", "criminal-law"),
        ("(none)", UNLABELED),
    }
    # A merits forecast joins the petition frame; a stage-less one joins none.
    assert rows[("merits", "criminal-law")].frame == "petitions"
    stageless = rows[("(none)", UNLABELED)]
    assert stageless.frame is None
    assert "no stage" in stageless.scope
    labeled = rows[("cert", "criminal-law")]
    assert (labeled.forecast_events, labeled.forecast_cells, labeled.events_scored) == (1, 2, 1)
    assert (labeled.forward_events, labeled.retrospective_events) == (1, 0)
    assert labeled.frame == "petitions"
    assert [r.predictor_id for r in labeled.records] == ["alpha", "beta"]
    record = labeled.records[0]
    assert record.events_scored == 1
    assert record.forward is not None
    assert record.retrospective is None
    unlabeled = rows[("cert", UNLABELED)]
    assert (unlabeled.forecast_events, unlabeled.forecast_cells) == (1, 1)
    interim = rows[("interim", "immigration")]
    assert interim.frame == "applications"
    assert interim.forecast_events == 1
    # Every cell carries its frame's caveat, so a figure lifted out keeps it.
    assert "not accuracy" in labeled.scope
    assert "qp-topic-v1 application" in interim.scope
    assert [f.frame for f in cut.frames] == ["petitions", "petition-dockets", "applications"]
    # No docket-read labels are committed, so no row is reported under that frame.
    assert cut.frames[1].labeler is None
    assert "no forecast is reported under this frame" in cut.frames[1].scope
    assert all(c.frame != "petition-dockets" for c in cut.cells)
    assert cut.frames[0].labeled_cases == 2


def test_a_moments_topic_rows_sum_to_its_whole_forecast_population(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    _qp_labels(qp_topics.labels_path(data_root), {"scotus/101": "criminal-law"})

    cut = _cut(data_root)

    cert = [c for c in cut.cells if c.moment.startswith("cert@")]
    assert sum(c.forecast_events for c in cert) == 2
    assert sum(c.forecast_cells for c in cert) == 3
    # No application artifact: the interim forecast is unlabeled, not dropped.
    interim = [c for c in cut.cells if c.moment.startswith("interim")]
    assert [c.topic for c in interim] == [UNLABELED]
    assert "No applications topic labels are read" in interim[0].scope


def test_a_labels_artifact_below_the_gate_is_not_read(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    _qp_labels(
        qp_topics.labels_path(data_root),
        {"scotus/101": "criminal-law"},
        gate_passed=False,
    )

    cut = _cut(data_root)

    assert {c.topic for c in cut.cells if c.moment.startswith("cert@")} == {UNLABELED}
    assert cut.frames[0].labeled_cases == 0
    assert "below the publication gate" in cut.frames[0].scope


def test_records_are_split_by_stratum(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    cells = list(stratify(data_root, frozen_only=False).cells)
    assert {stratum for _, stratum, _, _ in cells} == {FORWARD}

    cut = _cut(data_root)

    for cell in cut.cells:
        for record in cell.records:
            assert record.forward is not None
            assert record.forward.evaluations >= 1


def test_cli_topic_cut_writes_a_valid_cut(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    _qp_labels(qp_topics.labels_path(data_root), {"scotus/101": "criminal-law"})
    out = tmp_path / "topic-cut.json"

    result = runner.invoke(
        app,
        ["topic-cut", "--out", str(out), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root), "FEDCOURTS_METRICS_ROOT": str(tmp_path)},
    )

    assert result.exit_code == 0, result.output
    cut = read_model(out, TopicCut)
    assert cut.process_scope == "all"
    assert "criminal-law" in result.output
    assert UNLABELED in result.output


def test_a_predictor_directory_holding_only_a_failed_attempt_is_not_a_forecast(
    tmp_path: Path,
) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    attempt = (
        CasePaths(data_root, "scotus", 101).event("evt-a").base
        / "predictions"
        / "gamma"
        / "r9"
        / "attempt.json"
    )
    attempt.parent.mkdir(parents=True)
    attempt.write_text("{}", encoding="utf-8")

    cut = _cut(data_root)

    cert = [c for c in cut.cells if c.moment.startswith("cert@")]
    assert sum(c.forecast_cells for c in cert) == 3


def test_each_moment_reports_its_labeled_share(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    _qp_labels(qp_topics.labels_path(data_root), {"scotus/101": "criminal-law"})

    cut = _cut(data_root)

    shares = {m.moment.split("@", 1)[0]: (m.labeled_events, m.forecast_events) for m in cut.moments}
    assert shares["cert"] == (1, 2)
    assert shares["interim"] == (0, 1)
    assert shares["merits"] == (1, 1)


def test_records_summed_over_topics_reproduce_each_moments_scored_population(
    tmp_path: Path,
) -> None:
    # The claim the docs make: a topic row is the board's record re-read over
    # that topic's cells, so no cell is mis-keyed between rows or lost.
    data_root = tmp_path / "data"
    _ledger(data_root)
    _qp_labels(qp_topics.labels_path(data_root), {"scotus/101": "criminal-law"})
    cells = list(stratify(data_root, frozen_only=False).cells)

    cut = _cut(data_root)

    expected: dict[tuple[str, str], int] = {}
    for _, stratum, stage, moment in cells:
        key = (stage_moment_key(stage, moment), str(stratum))
        expected[key] = expected.get(key, 0) + 1
    got: dict[tuple[str, str], int] = {}
    for cell in cut.cells:
        for record in cell.records:
            for name in ("forward", "retrospective", "procedural"):
                stratum_record = getattr(record, name)
                if stratum_record is not None:
                    key = (cell.moment, name)
                    got[key] = got.get(key, 0) + stratum_record.evaluations
    assert got == expected


def test_docket_read_labels_are_rows_of_their_own_and_never_pooled(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    # A second labeled-from-questions cert case under the topic the docket-read
    # row will carry, so the same topic appears once under each frame.
    _write_cell(data_root, _evaluation("alpha", case_id="scotus/505", event_id="evt-e"))
    _qp_labels(
        qp_topics.labels_path(data_root),
        {"scotus/101": "criminal-law", "scotus/505": "tax"},
    )
    # 202 holds no questions label; 101 is labeled both ways and its questions
    # label wins; 303 is an application, which this frame never labels.
    _petition_docket_labels(
        qp_topics.petition_docket_labels_path(data_root),
        {"scotus/202": "tax", "scotus/101": "immigration", "scotus/303": "tax"},
    )
    before = {(c.moment, c.topic): c for c in _cut_without_docket_read(data_root).cells if c.frame}

    cut = _cut(data_root)

    rows = {(c.moment.split("@", 1)[0], c.frame, c.topic): c for c in cut.cells}
    assert set(rows) == {
        ("cert", "petitions", "criminal-law"),
        ("cert", "petitions", "tax"),
        ("cert", "petition-dockets", "tax"),
        ("interim", "applications", UNLABELED),
        ("merits", "petitions", "criminal-law"),
        ("(none)", None, UNLABELED),
    }
    docket_read = rows[("cert", "petition-dockets", "tax")]
    assert (docket_read.forecast_events, docket_read.forecast_cells) == (1, 1)
    assert docket_read.events_scored == 1
    assert [r.predictor_id for r in docket_read.records] == ["alpha"]
    assert "qp-topic-v2 docket-read petition" in docket_read.scope
    assert "never added to them" in docket_read.scope
    # Every question-presented row is what it was without the docket-read file:
    # the new rows take only from the unlabeled row.
    for (moment, topic), cell in before.items():
        if topic != UNLABELED:
            assert rows[(moment.split("@", 1)[0], cell.frame, topic)] == cell
    # The moment's labeled share stays the question-presented one, with the
    # docket-read count beside it, and the rows still sum to the population.
    moments = {m.moment.split("@", 1)[0]: m for m in cut.moments}
    cert = moments["cert"]
    assert (cert.forecast_events, cert.labeled_events, cert.docket_read_events) == (3, 2, 1)
    assert (moments["merits"].labeled_events, moments["merits"].docket_read_events) == (1, 0)
    assert moments["interim"].docket_read_events == 0
    assert sum(c.forecast_events for c in cut.cells) == sum(m.forecast_events for m in cut.moments)
    # Within a moment the docket-read rows follow the moment's own rows.
    cert_frames = [c.frame for c in cut.cells if c.moment.startswith("cert")]
    assert cert_frames == ["petitions", "petitions", "petition-dockets"]


def _cut_without_docket_read(data_root: Path) -> TopicCut:
    path = qp_topics.petition_docket_labels_path(data_root)
    held = path.read_bytes()
    path.unlink()
    try:
        return _cut(data_root)
    finally:
        path.write_bytes(held)


def test_a_docket_read_artifact_below_the_gate_is_not_read(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    _petition_docket_labels(
        qp_topics.petition_docket_labels_path(data_root),
        {"scotus/202": "tax"},
        gate_passed=False,
    )

    cut = _cut(data_root)

    assert all(c.frame != "petition-dockets" for c in cut.cells)
    assert "below the publication gate" in cut.frames[1].scope
    assert all(m.docket_read_events == 0 for m in cut.moments)


def test_a_merits_forecast_with_only_a_docket_read_label_is_reported_apart(
    tmp_path: Path,
) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    _petition_docket_labels(qp_topics.petition_docket_labels_path(data_root), {"scotus/101": "tax"})

    cut = _cut(data_root)

    rows = {(c.moment.split("@", 1)[0], c.frame, c.topic) for c in cut.cells}
    assert ("merits", "petition-dockets", "tax") in rows
    assert ("cert", "petition-dockets", "tax") in rows
    moments = {m.moment.split("@", 1)[0]: m for m in cut.moments}
    assert (moments["merits"].labeled_events, moments["merits"].docket_read_events) == (0, 1)

    result = runner.invoke(
        app, ["topic-cut", "--all-versions"], env={"FEDCOURTS_DATA_ROOT": str(data_root)}
    )
    assert result.exit_code == 0, result.output
    assert "0/1 forecast events labeled, 1 more read from the docket (reported apart)" in (
        result.output
    )
    assert "petition-dockets  tax" in result.output
