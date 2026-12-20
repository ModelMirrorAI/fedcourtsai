"""The merits forecast audit over a small fixture ledger."""

from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from fedcourtsai.agent_flags import FlagTheme
from fedcourtsai.cli import app
from fedcourtsai.merits_forecast_audit import (
    ALL_PAIRS,
    IN_ORDER,
    INPUTS,
    MeritsForecastAudit,
    build_merits_forecast_audit,
    render_merits_forecast_audit_markdown,
    url_kind,
)
from fedcourtsai.schemas import (
    AgentFlag,
    AgentFlags,
    AgentToolingFeedback,
    CellMode,
    Disposition,
    Engine,
    EventKind,
    FlagCategory,
    Judgment,
    JusticeVote,
    Moment,
    PredictableEvent,
    Prediction,
    PredictionContext,
    RetrievalCall,
    RetrievalLog,
    Stage,
    StatPack,
    StatPackMerits,
    StatPackMeritsTerm,
    VoteValue,
)
from fedcourtsai.serialize import write_json, write_text
from tests.conftest import frozen_stamp

GRANT = "evt-order-judgment"
BRIEFED = "evt-brief-judgment"
RUN = "20251105T000000Z"
ENGINES = {
    "alpha": Engine.claude_code,
    "beta": Engine.codex,
    "gamma": Engine.gemini,
}
_MOMENTS = {GRANT: (EventKind.order, Moment.grant), BRIEFED: (EventKind.brief, Moment.briefed)}


def _pack() -> StatPack:
    """A merits section whose OT2024 rate, 28 of 40, is what an OT2025 grant pools."""
    terms = [
        StatPackMeritsTerm(term=2025, disturbed=1, parsed=40, cert_order_excluded=0),
        StatPackMeritsTerm(term=2024, disturbed=28, parsed=40, cert_order_excluded=0),
    ]
    return StatPack(corpus_rows=1, merits=StatPackMerits(parsed=80, disturbed=29, terms=terms))


def _event_dir(data_root: Path, docket: int, event_id: str) -> Path:
    return data_root / "cases" / "scotus" / str(docket) / "events" / event_id


def _open(data_root: Path, docket: int, event_id: str, opened_at: date) -> None:
    kind, moment = _MOMENTS[event_id]
    event = PredictableEvent(
        event_id=event_id,
        case_id=f"scotus/{docket}",
        kind=kind,
        stage=Stage.merits,
        moment=moment,
        title=f"Case {docket}",
        opened_at=opened_at,
        decision_target="judgment",
    )
    write_text(
        _event_dir(data_root, docket, event_id) / "event.yaml",
        yaml.safe_dump(event.model_dump(mode="json")),
    )


_BENCH = [
    "Roberts",
    "Thomas",
    "Alito",
    "Gorsuch",
    "Kavanaugh",
    "Barrett",
    "Sotomayor",
    "Kagan",
    "Jackson",
]


def _votes(with_judgment: int, dissent: int) -> list[JusticeVote]:
    names = _BENCH[:with_judgment] + _BENCH[::-1][:dissent]
    return [
        JusticeVote(
            justice=name,
            vote=VoteValue.majority if index < with_judgment else VoteValue.dissent,
        )
        for index, name in enumerate(names)
    ]


def _predict(
    data_root: Path,
    docket: int,
    predictor_id: str,
    probability: float,
    *,
    event_id: str = GRANT,
    judgment: Judgment = Judgment.reversed,
    votes: tuple[int, int] = (6, 3),
    **stamp: Any,
) -> Path:
    run_id: str = stamp.get("run_id", RUN)
    mode: CellMode = stamp.get("mode", "forward")
    snapshot: date = stamp.get("snapshot", date(2025, 11, 4))
    run_dir = _event_dir(data_root, docket, event_id) / "predictions" / predictor_id / run_id
    write_json(
        run_dir / "prediction.json",
        Prediction(
            case_id=f"scotus/{docket}",
            event_id=event_id,
            predictor_id=predictor_id,
            engine=ENGINES[predictor_id],
            run_id=run_id,
            created_at=datetime.strptime(run_id, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC),
            input_snapshot="record/snapshot.json",
            granted=int(judgment in (Judgment.reversed, Judgment.vacated)),
            probability=probability,
            predicted_disposition=Disposition.other,
            judgment=judgment,
            votes=_votes(*votes),
            process_version=stamp.get("process_version"),
            context=PredictionContext(mode=mode, snapshot_date=snapshot, signals_observable=True),
        ),
    )
    return run_dir


def _log(run_dir: Path, predictor_id: str, calls: list[RetrievalCall], **extra: object) -> None:
    write_json(
        run_dir / "retrieval_log.json",
        RetrievalLog(
            case_id="scotus/1",
            run_id=run_dir.name,
            role="predictor",
            actor_id=predictor_id,
            engine=ENGINES[predictor_id],
            calls=calls,
            **extra,
        ),
    )


def _ledger(data_root: Path) -> None:
    """Two cases at grant, the first also at briefed, three predictors each."""
    for docket in (1, 2):
        _open(data_root, docket, GRANT, date(2025, 11, 3))
    _open(data_root, 1, BRIEFED, date(2026, 10, 6))
    _predict(data_root, 1, "alpha", 0.72)
    _predict(data_root, 1, "beta", 0.80)
    _predict(data_root, 1, "gamma", 0.30, judgment=Judgment.affirmed, votes=(9, 0))
    _predict(data_root, 2, "alpha", 0.90, votes=(9, 0))
    _predict(data_root, 2, "beta", 0.85)
    _predict(data_root, 2, "gamma", 0.88)
    _predict(data_root, 1, "alpha", 0.60, event_id=BRIEFED)
    _predict(data_root, 1, "beta", 0.90, event_id=BRIEFED)
    _predict(data_root, 1, "gamma", 0.30, event_id=BRIEFED, judgment=Judgment.affirmed)


def _audit(data_root: Path, **kwargs: Any) -> MeritsForecastAudit:
    return build_merits_forecast_audit(data_root, _pack(), **kwargs)


def test_the_level_is_read_against_the_grant_terms_base_rate(tmp_path: Path) -> None:
    _ledger(tmp_path)

    audit = _audit(tmp_path)

    assert (audit.cells, audit.events, audit.cases) == (9, 3, 2)
    alpha = next(r for r in audit.levels if (r.predictor_id, r.moment) == ("alpha", "grant"))
    assert alpha.cells == 2
    assert alpha.mean_base_rate == pytest.approx(0.7)
    assert alpha.mean == pytest.approx(0.81)
    assert (alpha.near_base_rate, alpha.above_base_rate, alpha.below_base_rate) == (1, 1, 0)
    gamma = next(r for r in audit.levels if (r.predictor_id, r.moment) == ("gamma", "grant"))
    assert (gamma.below_even, gamma.below_base_rate) == (1, 1)
    # The briefed moment opened in the next Term, whose pool would hold OT2025
    # too: it is the grant's opening day that keys the pool.
    briefed = next(r for r in audit.levels if (r.predictor_id, r.moment) == ("alpha", "briefed"))
    assert briefed.mean_base_rate == pytest.approx(0.7)


def test_no_statpack_leaves_the_base_rate_unstated(tmp_path: Path) -> None:
    _ledger(tmp_path)

    audit = build_merits_forecast_audit(tmp_path, None)

    assert all(row.with_base_rate == 0 and row.mean_gap is None for row in audit.levels)
    assert "n/a" in render_merits_forecast_audit_markdown(audit)


def test_a_cell_at_odds_with_itself_is_listed(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    _predict(tmp_path, 1, "alpha", 0.30)  # reversed at 0.30
    _predict(tmp_path, 1, "beta", 0.80, votes=(4, 5))
    _predict(tmp_path, 1, "gamma", 0.80, votes=(5, 3))

    audit = _audit(tmp_path)

    findings = {ref.predictor_id: ref.finding for ref in audit.incoherent_cells}
    assert findings == {
        "alpha": "probability against label",
        "beta": "no majority",
        "gamma": "bench not full",
    }
    rows = {row.predictor_id: row for row in audit.coherence}
    assert rows["alpha"].probability_against_label == 1
    assert rows["beta"].no_majority == 1
    assert rows["gamma"].splits == {"5-3": 1}
    assert rows["beta"].bloc_coalition == 0


def test_an_equally_divided_call_needs_an_even_split(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    _predict(tmp_path, 1, "alpha", 0.20, judgment=Judgment.equally_divided, votes=(4, 4))
    _predict(tmp_path, 1, "beta", 0.20, judgment=Judgment.equally_divided, votes=(5, 3))

    audit = _audit(tmp_path)

    findings = {ref.predictor_id: ref.finding for ref in audit.incoherent_cells}
    assert findings == {"alpha": "bench not full", "beta": "no majority; bench not full"}


def test_predicted_unanimity_is_counted_with_its_confidence(tmp_path: Path) -> None:
    _ledger(tmp_path)

    audit = _audit(tmp_path)

    alpha = next(r for r in audit.coherence if (r.predictor_id, r.moment) == ("alpha", "grant"))
    assert (alpha.unanimous, alpha.cells) == (1, 2)
    assert alpha.mean_confidence_unanimous == pytest.approx(0.90)
    assert alpha.mean_confidence_divided == pytest.approx(0.72)
    assert alpha.splits == {"6-3": 1, "9-0": 1}
    # The 6-3 is the bloc's; a 5-4 that seats Barrett with the dissenters is not.
    assert alpha.bloc_coalition == 1
    assert audit.incoherent_cells == []


def test_coherence_is_cut_by_process_label(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    _open(tmp_path, 2, GRANT, date(2025, 11, 3))
    _open(tmp_path, 3, GRANT, date(2025, 11, 3))
    stamp = frozen_stamp()
    run_id = stamp.stamped_at.strftime("%Y%m%dT%H%M%SZ")
    _predict(tmp_path, 1, "alpha", 0.90, votes=(9, 0), process_version=stamp, run_id=run_id)
    _predict(tmp_path, 2, "alpha", 0.30, process_version=stamp, run_id=run_id)
    _predict(tmp_path, 3, "alpha", 0.72)
    _predict(tmp_path, 3, "beta", 0.72)

    audit = _audit(tmp_path)

    rows = {(row.predictor_id, row.process_label): row for row in audit.coherence_by_process}
    assert list(rows) == [("alpha", "unstamped"), ("alpha", stamp.label), ("beta", "unstamped")]
    stamped = rows[("alpha", stamp.label)]
    assert (stamped.cells, stamped.counted, stamped.cases) == (2, 2, 2)
    assert stamped.moments == {"grant": 2}
    assert rows[("alpha", "unstamped")].counted == 0
    assert (stamped.unanimous, stamped.bloc_coalition) == (1, 1)
    assert stamped.probability_against_label == 1
    assert rows[("alpha", "unstamped")].unanimous == 0
    # The cut regroups the moment cut's cells and drops none.
    assert sum(row.cells for row in rows.values()) == sum(row.cells for row in audit.coherence)
    row = f"| alpha | {stamp.label} | 2 | 2 | 2 | grant x2 | 1 | 0 | 0 | 0 | 0 | 1 of 2 | 1 of 2 |"
    assert row in render_merits_forecast_audit_markdown(audit)
    counted = _audit(tmp_path, counted_only=True)
    assert [(r.predictor_id, r.process_label) for r in counted.coherence_by_process] == [
        ("alpha", stamp.label)
    ]
    assert audit.as_json()["coherence_by_process"][0]["process_label"] == "unstamped"


def test_only_the_latest_forward_run_is_audited(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    _predict(tmp_path, 1, "alpha", 0.10, run_id="20251104T000000Z")
    _predict(tmp_path, 1, "alpha", 0.75)
    _predict(tmp_path, 1, "beta", 0.75, mode="replay")

    audit = _audit(tmp_path)

    assert (audit.cells, audit.superseded_runs, audit.replay_predictions) == (1, 1, 1)
    assert audit.levels[0].mean == pytest.approx(0.75)
    [repeat] = audit.repeats
    assert repeat.spread == pytest.approx(0.65)
    assert list(repeat.runs.values()) == [(None, 0.10), (None, 0.75)]
    assert "Repeat runs" in render_merits_forecast_audit_markdown(audit)


def test_a_forecast_in_a_counting_window_is_counted(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    stamp = frozen_stamp()
    run_id = stamp.stamped_at.strftime("%Y%m%dT%H%M%SZ")
    _predict(tmp_path, 1, "alpha", 0.75, process_version=stamp, run_id=run_id)
    _predict(tmp_path, 1, "beta", 0.75)

    audit = _audit(tmp_path)
    counted = _audit(tmp_path, counted_only=True)

    assert (audit.cells, audit.counted_cells) == (2, 1)
    assert [cell.predictor_id for cell in counted.levels] == ["alpha"]
    assert (counted.cells, counted.uncounted_left_out) == (1, 1)


def test_an_unstamped_forecast_is_not_counted(tmp_path: Path) -> None:
    _ledger(tmp_path)

    audit = _audit(tmp_path)
    counted = _audit(tmp_path, counted_only=True)

    assert (audit.cells, audit.counted_cells) == (9, 0)
    assert sum(row.counted for row in audit.timing) == 0
    assert (counted.cells, counted.counted_only) == (0, True)
    assert "Only the forecasts the counting rule counts" in render_merits_forecast_audit_markdown(
        counted
    )


def test_movement_is_each_predictors_later_forecast_minus_its_earlier(tmp_path: Path) -> None:
    _ledger(tmp_path)

    audit = _audit(tmp_path)

    moves = {row.predictor_id: row for row in audit.movement if row.scope == ALL_PAIRS}
    assert {row.transition for row in audit.movement} == {"grant to briefed"}
    assert moves["alpha"].mean_move == pytest.approx(-0.12)
    assert moves["beta"].mean_move == pytest.approx(0.10)
    assert (moves["gamma"].unmoved, moves["gamma"].label_changed) == (1, 0)
    direction = next(row for row in audit.directions if row.scope == ALL_PAIRS)
    assert (direction.cases, direction.opposed, direction.all_up) == (1, 1, 0)
    assert [(m.predictor_id, m.before, m.after) for m in audit.largest_moves[:2]] == [
        ("alpha", 0.72, 0.60),
        ("beta", 0.80, 0.90),
    ]


def test_a_move_across_even_odds_is_counted(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    _open(tmp_path, 1, BRIEFED, date(2026, 2, 2))
    _predict(tmp_path, 1, "alpha", 0.70)
    _predict(tmp_path, 1, "alpha", 0.40, event_id=BRIEFED, judgment=Judgment.affirmed)

    rows = _audit(tmp_path).movement

    assert [(row.scope, row.crossed_even, row.label_changed) for row in rows] == [
        (ALL_PAIRS, 1, 1),
        (IN_ORDER, 1, 1),
    ]


def test_a_late_cut_earlier_forecast_is_left_out_of_the_in_order_reading(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    _open(tmp_path, 1, BRIEFED, date(2026, 2, 2))
    # alpha's grant forecast was cut after the briefed moment opened; beta's was not.
    _predict(tmp_path, 1, "alpha", 0.70, snapshot=date(2026, 3, 1))
    _predict(tmp_path, 1, "beta", 0.70)
    # gamma's was cut at the grant but ran after the briefed moment opened.
    _predict(tmp_path, 1, "gamma", 0.70, run_id="20260210T000000Z")
    for predictor in ("alpha", "beta", "gamma"):
        _predict(
            tmp_path,
            1,
            predictor,
            0.80,
            event_id=BRIEFED,
            snapshot=date(2026, 2, 3),
            run_id="20260301T000000Z",
        )

    audit = _audit(tmp_path)

    assert [(row.scope, row.predictor_id) for row in audit.movement] == [
        (ALL_PAIRS, "alpha"),
        (ALL_PAIRS, "beta"),
        (ALL_PAIRS, "gamma"),
        (IN_ORDER, "beta"),
    ]
    assert [(row.scope, row.cases) for row in audit.directions] == [(ALL_PAIRS, 1)]
    assert {ref.predictor_id: ref.earlier_saw_later for ref in audit.largest_moves} == {
        "alpha": True,
        "beta": False,
        "gamma": True,
    }
    grant = next(row for row in audit.timing if row.moment == "grant")
    assert (grant.cells, grant.median_lag_days, grant.longest_lag_days) == (3, 1, 118)
    assert grant.longest_placement_lag_days == 98


def test_the_watch_list_leads_with_the_widest_spread(tmp_path: Path) -> None:
    _ledger(tmp_path)

    audit = _audit(tmp_path, top=2)

    assert [(e.case_id, e.event_id) for e in audit.watch_list] == [
        ("scotus/1", BRIEFED),
        ("scotus/1", GRANT),
    ]
    assert audit.watch_list[0].spread == pytest.approx(0.60)
    assert audit.watch_list[0].opposite_sides
    grant = next(row for row in audit.disagreement if row.moment == "grant")
    assert (grant.events, grant.spread_at_least_20, grant.opposite_sides, grant.label_split) == (
        2,
        1,
        1,
        1,
    )


def test_tool_use_is_read_from_the_log(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    alpha = _predict(tmp_path, 1, "alpha", 0.75)
    beta = _predict(tmp_path, 1, "beta", 0.75)
    _log(
        alpha,
        "alpha",
        [
            RetrievalCall(tool="Bash", query="uv run fedcourts query --court scotus | head"),
            RetrievalCall(tool="Read", query='{"file_path": "/w/metrics/statpack.md"}'),
            RetrievalCall(
                tool="Bash", query="cat record/documents/decision-below.txt", result_status="error"
            ),
            RetrievalCall(tool="mcp__courtlistener__search", query="q", result_status="throttled"),
            RetrievalCall(
                tool="WebFetch",
                query="https://www.supremecourt.gov/DocketPDF/25/25-1/1/brief.pdf",
            ),
            # A file the cell wrote names an input it never opened, and a query
            # cut inside a subcommand names no command.
            RetrievalCall(tool="Write", query="record/argument-features.json was absent"),
            # A fetch tool that logs its prompt names no address.
            RetrievalCall(tool="WebFetch", query="What did the court below hold?"),
            RetrievalCall(tool="Bash", query="uv run fedcourts que"),
        ],
    )
    _log(
        beta,
        "beta",
        [RetrievalCall(tool="search", query="q", result_status="ok")],
        mcp_tools=["courtlistener.search", "courtlistener.read_document"],
    )
    write_json(
        alpha / "tooling.json",
        AgentToolingFeedback(
            case_id="scotus/1",
            run_id=RUN,
            role="predictor",
            actor_id="alpha",
            used_corpus_query=False,
            gaps=["no sitting assignments"],
        ),
    )

    audit = _audit(tmp_path)

    claude = next(row for row in audit.engines if row.engine == "claude-code")
    assert (claude.cells, claude.logs, claude.calls, claude.mcp_calls) == (1, 1, 8, 1)
    assert (claude.mcp_throttled, claude.mcp_legible, claude.cells_with_mcp_error) == (1, 1, 1)
    assert (claude.other_errors, claude.other_legible) == (1, 1)
    assert (claude.cells_with_web_call, claude.cells_self_provisioned) == (1, 1)
    assert (claude.web_calls, claude.web_calls_without_address) == (2, 1)
    assert (claude.logged_priors_command, claude.logged_without_reported) == (1, 1)
    assert [(row.tool, row.calls) for row in audit.commands] == [("query", 1)]
    named = next(row for row in audit.inputs_by_cell if row.group == "alpha grant").named
    assert {name for name, count in named.items() if count} == {"statpack", "decision-below"}
    assert set(named) == {name for name, _pattern in INPUTS}
    assert [(row.engine, row.kind, row.urls) for row in audit.urls] == [
        ("claude-code", "supremecourt.gov filing", 1)
    ]
    codex = [row for row in audit.tools if row.engine == "codex"]
    assert [(row.kind, row.tool) for row in codex] == [("mcp", "courtlistener.search")]
    assert [(gap.predictor_id, gap.text) for gap in audit.gaps] == [
        ("alpha", "no sitting assignments")
    ]


@pytest.mark.parametrize(
    ("host", "path", "kind"),
    [
        ("www.supremecourt.gov", "/DocketPDF/25/25-1/1/a.pdf", "supremecourt.gov filing"),
        ("www.supremecourt.gov", "/opinions/24pdf/24-1_abc.pdf", "supremecourt.gov opinion"),
        (
            "www.supremecourt.gov",
            "/search.aspx?filename=%2Fdocket%2Fdocketfiles%2Fhtml%2Fpublic%2F25-1.html",
            "supremecourt.gov docket sheet",
        ),
        ("www.supremecourt.gov", "/about/biographies.aspx", "supremecourt.gov other"),
        ("ww3.ca2.uscourts.gov", "/decisions", "lower-court site"),
        ("uscode.house.gov", "/view.xhtml", "statute or regulation text"),
        ("supreme.justia.com", "/cases/federal/us/574/418/", "case-law mirror"),
        ("example.org", "", "other site"),
        ("notsupremecourt.gov", "/opinions/x.pdf", "other site"),
    ],
)
def test_a_url_is_classed_by_the_document_it_names(host: str, path: str, kind: str) -> None:
    assert url_kind(host, path) == kind


def test_flags_carry_the_theme_that_tracks_them(tmp_path: Path) -> None:
    _open(tmp_path, 1, GRANT, date(2025, 11, 3))
    run_dir = _predict(tmp_path, 1, "alpha", 0.75)
    write_json(
        run_dir / "flags.json",
        AgentFlags(
            case_id="scotus/1",
            run_id=RUN,
            role="predictor",
            actor_id="alpha",
            flags=[
                AgentFlag(category=FlagCategory.data_quality, message="the amicus brief is absent"),
                AgentFlag(category=FlagCategory.other, message="nothing tracked"),
            ],
        ),
    )
    theme = FlagTheme(id="amicus", issue=7, summary="amicus briefs", all_of=("amicus",))

    audit = _audit(tmp_path, themes=[theme])

    assert [(row.category, row.theme, row.issue) for row in audit.flags] == [
        ("data-quality", "amicus", 7),
        ("other", None, None),
    ]
    assert "| #7 |" in render_merits_forecast_audit_markdown(audit)


def test_the_command_is_byte_stable_and_prints_every_section(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _ledger(data_root)
    write_json(tmp_path / "metrics" / "statpack.json", _pack())
    env = {
        "FEDCOURTS_DATA_ROOT": str(data_root),
        "FEDCOURTS_METRICS_ROOT": str(tmp_path / "metrics"),
    }
    first, second = tmp_path / "a.json", tmp_path / "b.json"
    runner = CliRunner()
    for out in (first, second):
        result = runner.invoke(app, ["merits-forecast-audit", "--out", str(out)], env=env)
        assert result.exit_code == 0, result.output
    assert first.read_bytes() == second.read_bytes()
    for heading in (
        "## 1. Level and spread",
        "## 2. Internal coherence",
        "## 3. Movement between moments",
        "## 4. Disagreement",
        "## 5. Tool use",
        "## 6. Flags",
    ):
        assert heading in result.output
    assert "| alpha | grant | 2 | 0.81 |" in result.output


def test_the_commonest_value_is_reported_with_its_count(tmp_path: Path) -> None:
    for docket in (1, 2, 3):
        _open(tmp_path, docket, GRANT, date(2025, 11, 3))
    _predict(tmp_path, 1, "alpha", 0.85)
    _predict(tmp_path, 2, "alpha", 0.85)
    _predict(tmp_path, 3, "alpha", 0.60)

    [row] = _audit(tmp_path).levels

    assert (row.commonest, row.commonest_cells) == (0.85, 2)
