import json
import re
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai import cli, corpus, ops
from fedcourtsai.agent_feedback import open_issue_once
from fedcourtsai.cli import app
from fedcourtsai.integrity import forward_claim_record, leakage_record
from fedcourtsai.metrics_refresh import arm_mix_text
from fedcourtsai.paths import CasePaths
from fedcourtsai.schemas import (
    AgentFlag,
    AgentFlags,
    AgentToolingFeedback,
    AmicusLineReference,
    Backtest,
    BacktestCourtScore,
    BacktestDocketClassScore,
    BacktestEntry,
    BaseRateBucket,
    CalibrationBin,
    CertBacktest,
    CertBacktestCellLoss,
    CertBacktestDisclosureTally,
    CertBacktestDispatch,
    CertBacktestEntry,
    CertBacktestProvenance,
    ClaimProbability,
    ConferenceBucket,
    CorpusCheck,
    CorpusValidation,
    DataHealth,
    DiscoveryFrontier,
    DiscoveryFrontierStream,
    Disposition,
    DispositionShare,
    Engine,
    EngineMeanReference,
    Evaluation,
    EventKind,
    FlagCategory,
    FlagSeverity,
    FlagSource,
    GroupBy,
    Leaderboard,
    LeaderboardEntry,
    LeaderboardStratum,
    LeakageAssessment,
    LeakageExclusionRecord,
    LedgerValidation,
    LiveFrontier,
    ModelUsage,
    Moment,
    OpsReport,
    Outcome,
    PredictableEvent,
    Prediction,
    SalienceReplay,
    SetAsideRecord,
    Stage,
    StatPack,
    StatPackSection,
    Stratum,
    UsageRole,
)
from fedcourtsai.serialize import write_json, write_text, write_yaml
from fedcourtsai.spend import MeasuredSpend, SpendVerdict
from fedcourtsai.store import (
    CellCensusRow,
    PredictedEventRef,
    RecentCells,
    iter_predicted_events,
    load_predicted_event,
)
from tests.test_cert_backtest import split_arm_report


def _run(
    workflow: str, conclusion: str, *, status: str = "completed", started: str, ended: str
) -> dict[str, object]:
    return {
        "workflowName": workflow,
        "status": status,
        "conclusion": conclusion,
        "createdAt": started,
        "startedAt": started,
        "updatedAt": ended,
    }


def test_summarize_health_rates_durations_and_recency() -> None:
    runs: list[dict[str, object]] = [
        _run("run-pull", "success", started="2026-06-24T00:00:00Z", ended="2026-06-24T00:30:00Z"),
        _run("run-pull", "failure", started="2026-06-25T00:00:00Z", ended="2026-06-25T00:10:00Z"),
        _run("run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:50:00Z"),
        # An in-progress run is not "completed": excluded from rate + durations.
        {
            "workflowName": "run-pull",
            "status": "in_progress",
            "conclusion": None,
            "createdAt": "2026-06-26T01:00:00Z",
        },
    ]
    (health,) = ops.summarize_health(runs)
    assert health.workflow == "run-pull"
    assert health.runs_considered == 4
    assert (health.successes, health.failures) == (2, 1)
    assert health.success_rate == 2 / 3
    # Most recent run is the in-progress one (latest createdAt) -> conclusion None.
    assert health.last_conclusion is None
    assert health.last_run_at == "2026-06-26T01:00:00Z"
    # Durations of the three completed runs: 1800, 600, 3000 -> median 1800.
    assert health.median_seconds == 1800
    assert health.p95_seconds == 3000


def test_summarize_health_groups_and_sorts_by_workflow() -> None:
    runs = [
        _run("run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:05:00Z"),
        _run(
            "run-analytics", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:40:00Z"
        ),
    ]
    assert [h.workflow for h in ops.summarize_health(runs)] == ["run-analytics", "run-pull"]


def test_summarize_health_empty() -> None:
    assert ops.summarize_health([]) == []


def _usage(
    actor: str,
    cost: float,
    *,
    in_tok: int = 100,
    out_tok: int = 10,
    created_at: datetime | None = None,
) -> ModelUsage:
    return ModelUsage(
        case_id="ca9/1",
        event_id="evt-x",
        run_id="20260626T000000Z",
        role=UsageRole.predictor,
        actor_id=actor,
        engine=Engine.claude_code,
        model="claude-opus-4-8",
        created_at=created_at or datetime(2026, 6, 26),
        input_tokens=in_tok,
        output_tokens=out_tok,
        cache_read_input_tokens=5,
        cache_creation_input_tokens=0,
        estimated_cost_usd=cost,
    )


def test_summarize_spend_totals_and_mean() -> None:
    spend = ops.summarize_spend([_usage("a", 0.10), _usage("b", 0.30)])
    assert spend.runs == 2
    assert spend.total_tokens == 2 * (100 + 10 + 5)
    assert spend.estimated_cost_usd == 0.4
    assert spend.mean_cost_usd_per_run == 0.2


def test_summarize_spend_empty_has_zero_mean() -> None:
    spend = ops.summarize_spend([])
    assert (spend.runs, spend.total_tokens, spend.estimated_cost_usd) == (0, 0, 0.0)
    assert spend.mean_cost_usd_per_run == 0.0
    assert spend.window_days is None


def test_summarize_spend_window_spans_the_ledgers_own_stamps() -> None:
    spend = ops.summarize_spend(
        [
            _usage("a", 0.10, created_at=datetime(2026, 6, 24)),
            _usage("b", 0.30, created_at=datetime(2026, 6, 28)),
        ]
    )
    assert spend.window_days == 4.0


@pytest.mark.parametrize(
    ("stamps", "why"),
    [
        ([datetime(2026, 6, 24)], "one record spans nothing"),
        ([datetime(2026, 6, 24), datetime(2026, 6, 24)], "a same-instant batch spans nothing"),
    ],
)
def test_summarize_spend_leaves_an_unspanned_ledger_unrated(
    stamps: list[datetime], why: str
) -> None:
    spend = ops.summarize_spend([_usage("a", 0.10, created_at=s) for s in stamps])
    assert spend.window_days is None, why


def test_build_report_is_passed_the_clock_and_validates() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[
            _run(
                "run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:40:00Z"
            )
        ],
        usage=[_usage("a", 0.25)],
    )
    assert report.generated_at == "2026-06-26T12:00:00+00:00"
    # Round-trips through the strict schema (this is what `validate` would check).
    assert OpsReport.model_validate(report.model_dump()) == report


def test_estimate_cost_actions_minutes_and_monthly_projection() -> None:
    runs = [
        _run("run-pull", "success", started="2026-06-24T00:00:00Z", ended="2026-06-24T00:30:00Z"),
        _run("run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:30:00Z"),
    ]
    cost = ops.estimate_cost(runs, ops.summarize_spend([]))
    assert cost.actions_minutes == 60.0  # two 30-minute runs
    # Public repo: standard runners are free, so minutes carry no dollar cost.
    assert cost.actions_cost_usd == 0.0
    assert ops._ACTIONS_USD_PER_MINUTE == 0.0
    assert cost.window_days == 2.0
    # $0 Actions over 2 days -> the projection reduces to the fixed infra.
    assert cost.actions_monthly_usd == 0.0
    assert cost.estimated_monthly_usd == ops._FIXED_MONTHLY_USD
    assert cost.fixed_monthly_usd == ops._FIXED_MONTHLY_USD


def test_estimate_cost_single_run_has_no_window_or_projection() -> None:
    runs = [
        _run("run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:30:00Z")
    ]
    cost = ops.estimate_cost(runs, ops.summarize_spend([]))
    assert cost.actions_minutes == 30.0
    assert cost.window_days is None  # need >1 run to span a window
    assert cost.actions_monthly_usd is None
    # Actions is free here, so an unrateable Actions window omits nothing: the
    # total still lands. Only a known-*nonzero* unrateable component blanks it.
    assert cost.estimated_monthly_usd == ops._FIXED_MONTHLY_USD


def test_estimate_cost_quiet_week_still_reports_the_model_rate() -> None:
    """A degraded Actions window must degrade its own cell, not the headline.

    Regression: the projection was suppressed whenever `actions_monthly` was None,
    so too few dated runs (a quiet week, or a degraded `gh run list`) erased a
    fully-rated model figure — blanking the number the report exists to show.
    """
    one_run = [
        _run("run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:30:00Z")
    ]
    spend = ops.summarize_spend(
        [
            _usage("a", 20.0, created_at=datetime(2026, 6, 20)),
            _usage("b", 40.0, created_at=datetime(2026, 6, 26)),
        ]
    )
    cost = ops.estimate_cost(one_run, spend)

    assert cost.actions_monthly_usd is None  # the degraded component
    assert cost.model_monthly_usd == 300.0  # the rated one survives
    assert cost.estimated_monthly_usd == 300.0 + ops._FIXED_MONTHLY_USD


def _two_day_runs() -> list[dict[str, object]]:
    return [
        _run("run-pull", "success", started="2026-06-24T00:00:00Z", ended="2026-06-24T00:30:00Z"),
        _run("run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:30:00Z"),
    ]


def test_estimate_cost_projects_model_spend_into_the_run_rate() -> None:
    """The dominant variable cost must be rated, not just reported cumulatively.

    Regression: the projection was `actions + fixed`, so the headline run-rate was
    the fixed infra alone while the tournament was burning orders of magnitude
    more — the reading that missed a cap breach.
    """
    # $60 of model spend over a 6-day ledger span -> $10/day -> $300/mo.
    spend = ops.summarize_spend(
        [
            _usage("a", 20.0, created_at=datetime(2026, 6, 20)),
            _usage("b", 40.0, created_at=datetime(2026, 6, 26)),
        ]
    )
    assert spend.window_days == 6.0
    cost = ops.estimate_cost(_two_day_runs(), spend)

    assert cost.model_monthly_usd == 300.0
    assert cost.model_cost_usd == 60.0  # cumulative still reported alongside the rate
    # Actions is free here, so the all-in total is the model rate plus fixed infra.
    assert cost.estimated_monthly_usd == 300.0 + ops._FIXED_MONTHLY_USD
    assert cost.estimated_monthly_usd != ops._FIXED_MONTHLY_USD


def test_estimate_cost_withholds_a_total_it_cannot_honestly_compute() -> None:
    """Recorded spend with no span to rate -> no projection, rather than infra alone."""
    spend = ops.summarize_spend([_usage("a", 500.0, created_at=datetime(2026, 6, 26))])
    assert (spend.estimated_cost_usd, spend.window_days) == (500.0, None)

    cost = ops.estimate_cost(_two_day_runs(), spend)
    assert cost.model_monthly_usd is None
    assert cost.estimated_monthly_usd is None, "a total omitting $500 of spend would mislead"


def test_estimate_cost_still_totals_when_the_ledger_is_genuinely_empty() -> None:
    """No spend recorded is not unrated spend — the infra-only total is correct."""
    cost = ops.estimate_cost(_two_day_runs(), ops.summarize_spend([]))
    assert cost.model_monthly_usd is None
    assert cost.estimated_monthly_usd == ops._FIXED_MONTHLY_USD


def test_estimate_cost_rates_a_sub_day_span_at_full_precision() -> None:
    """The divisor is the raw span, so display rounding cannot move the rate.

    Regression: `window_days` was persisted as `round(span, 1)` and used as the
    divisor. A 70-minute ledger rounded to `0.0` — stored, not None, because it
    still passed `span > 0` — which unrated a real rate and rendered as `0d`.
    """
    spend = ops.summarize_spend(
        [
            _usage("a", 15.0, created_at=datetime(2026, 6, 26, 0, 0)),
            _usage("b", 15.0, created_at=datetime(2026, 6, 26, 1, 10)),
        ]
    )
    # 70 minutes, carried unrounded rather than collapsing to 0.0.
    assert spend.window_days == pytest.approx(70 / 1440)

    cost = ops.estimate_cost(_two_day_runs(), spend)
    # $30 over 70 min -> $30 * (1440/70) per day * 30 days.
    assert cost.model_monthly_usd == pytest.approx(30 * (1440 / 70) * 30, rel=1e-3)
    assert cost.estimated_monthly_usd is not None


def test_summarize_spend_tolerates_a_naive_ledger_stamp() -> None:
    """One malformed agent-written stamp must not crash the whole ops report."""
    spend = ops.summarize_spend(
        [
            _usage("a", 10.0, created_at=datetime(2026, 6, 20)),
            _usage("b", 10.0, created_at=datetime(2026, 6, 24, tzinfo=UTC)),
        ]
    )
    assert spend.window_days == pytest.approx(4.0)


def test_render_surfaces_the_model_rate_not_just_the_cumulative_total() -> None:
    """Both operator-facing surfaces must name the rate the fix exists to expose."""
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=_two_day_runs(),
        usage=[
            _usage("a", 20.0, created_at=datetime(2026, 6, 20)),
            _usage("b", 40.0, created_at=datetime(2026, 6, 26)),
        ],
    )
    assert report.cost.model_monthly_usd == 300.0

    all_in = f"{300.0 + ops._FIXED_MONTHLY_USD:,.0f}"
    body = ops.render_markdown(report)
    assert "model $300/mo" in body
    assert "$60.00 cumulative over 6.0d of ledger" in body
    assert f"Run-rate **~${all_in}/mo** projected" in body


def test_render_markdown_says_unrated_rather_than_implying_zero_spend() -> None:
    """The None branch must read as 'not computed', never as a small number."""
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=_two_day_runs(),
        usage=[_usage("a", 500.0)],  # one record -> no span -> unrateable
    )
    assert report.cost.estimated_monthly_usd is None

    body = ops.render_markdown(report)
    assert "Run-rate **~—** projected · model —" in body


def test_render_markdown_smoke() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[
            _run(
                "run-pull", "failure", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:10:00Z"
            )
        ],
        usage=[_usage("a", 0.25)],
    )
    md = ops.render_markdown(report)
    assert "# Ops report" in md
    assert "## Pipeline health" in md and "run-pull" in md
    # Spend and cost are one merged section, not two.
    assert "## Spend & cost" in md and "$0.25" in md
    assert "Run-rate" in md and "## Cost run-rate" not in md


def test_measured_spend_window_carries_the_backstops_total_by_source() -> None:
    window = ops.measured_spend_window(
        MeasuredSpend(cells_usd=900.0, summaries_usd=80.0, labeler_usd=100.0),
        window_days=30,
        cells=800,
    )
    assert window.total_usd == 1080.0
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00", runs=[], usage=[_usage("a", 0.25)]
    ).model_copy(update={"measured_spend": window})
    assert OpsReport.model_validate(report.model_dump()) == report
    md = ops.render_markdown(report)
    # The budget's total is stated beside the cumulative cell ledger, by source.
    assert "Trailing 30d measured spend **$1,080.00**" in md
    assert "agent cells $900.00 (800 cells)" in md and "topic labeler $100.00" in md


def test_render_markdown_omits_measured_spend_when_the_snapshot_has_none() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00", runs=[], usage=[_usage("a", 0.25)]
    )
    assert report.measured_spend is None
    assert "measured spend" not in ops.render_markdown(report)


def test_render_markdown_footnotes_a_level_triggered_gate_workflow() -> None:
    """`promote` fails by design until its gates are satisfied, so its rate must not
    read as breakage — the row stays (a broken gate must be visible) and is annotated."""
    report = ops.build_ops_report(
        generated_at="2026-07-27T20:00:00+00:00",
        runs=[
            _run(
                "promote",
                "failure",
                started="2026-07-26T22:04:00Z",
                ended="2026-07-26T22:05:00Z",
            ),
            _run(
                "run-pull",
                "success",
                started="2026-07-27T01:17:00Z",
                ended="2026-07-27T01:20:00Z",
            ),
        ],
        usage=[],
    )
    md = ops.render_markdown(report)
    assert "| promote | failure |" in md  # still shown, never hidden
    assert "promote is level-triggered" in md
    assert "not incidents" in md


def test_render_markdown_omits_the_gate_footnote_when_no_gate_workflow_ran() -> None:
    """The note is scoped to what actually ran, so an ordinary day carries no aside."""
    report = ops.build_ops_report(
        generated_at="2026-07-27T20:00:00+00:00",
        runs=[
            _run(
                "run-pull",
                "success",
                started="2026-07-27T01:17:00Z",
                ended="2026-07-27T01:20:00Z",
            )
        ],
        usage=[],
    )
    assert "level-triggered" not in ops.render_markdown(report)


def test_render_markdown_handles_empty_health() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[],
        usage=[],
    )
    md = ops.render_markdown(report)
    assert "_No runs in the window._" in md


# --- data health --------------------------------------------------------------


def _healthy() -> DataHealth:
    return DataHealth(
        ok=True,
        ledger=LedgerValidation(ok=True, checked=12, invalid=0),
        corpus=CorpusValidation(
            ok=True, corpus_rows=500, checks=[CorpusCheck(name="corpus_opens", passed=True)]
        ),
    )


def _failing() -> DataHealth:
    return DataHealth(
        ok=False,
        ledger=LedgerValidation(ok=True, checked=12, invalid=0),
        corpus=CorpusValidation(
            ok=False,
            corpus_rows=500,
            checks=[
                CorpusCheck(name="corpus_opens", passed=True),
                CorpusCheck(
                    name="row_count_monotonic",
                    passed=False,
                    failures=1,
                    problems=["row count 10 dropped below baseline 20"],
                ),
            ],
        ),
    )


def test_render_data_health_healthy_has_no_failure_table() -> None:
    md = ops.render_data_health(_healthy())
    assert "## Data health" in md
    assert "✅ Healthy" in md
    assert "Ledger schema" in md and "12 artifact(s) valid" in md
    assert "Corpus integrity" in md and "1/1 check(s) over 500 row(s)" in md
    assert "| Check | Failures | Sample |" not in md


def test_render_data_health_surfaces_monitored_within_baseline() -> None:
    # A passed check with non-zero failures (e.g. case_dates_ordered within its
    # accepted baseline) is healthy overall but its count is still surfaced for the monitor.
    health = DataHealth(
        ok=True,
        ledger=LedgerValidation(ok=True, checked=12, invalid=0),
        corpus=CorpusValidation(
            ok=True,
            corpus_rows=500,
            checks=[
                CorpusCheck(name="corpus_opens", passed=True),
                CorpusCheck(
                    name="case_dates_ordered",
                    passed=True,
                    failures=20,
                    detail="0 future-dated, 20 decided-before-filed (12 docket rows vs accepted "
                    + "baseline 30, 8 SCOTUS application rows vs accepted baseline 50)",
                ),
            ],
        ),
    )
    md = ops.render_data_health(health)
    assert "✅ Healthy" in md
    assert "| Check | Failures | Sample |" not in md  # not a failure
    assert "Monitored (a known condition, not a defect)" in md
    assert "case_dates_ordered: 0 future-dated, 20 decided-before-filed" in md


def test_render_data_health_failing_lists_each_failed_check() -> None:
    md = ops.render_data_health(_failing())
    assert "❌ Failing" in md
    assert "| Check | Failures | Sample |" in md
    assert "row_count_monotonic" in md
    assert "dropped below baseline" in md
    # A passing check never appears in the failure table.
    assert "| corpus_opens |" not in md


def test_render_data_health_failure_sample_leads_with_the_detail() -> None:
    # case_dates_ordered counts two populations against separate floors; its
    # first problem can come from the population within its floor, so the
    # table names the exceeded floor (the detail) before the sample.
    health = DataHealth(
        ok=False,
        ledger=LedgerValidation(ok=True, checked=12, invalid=0),
        corpus=CorpusValidation(
            ok=False,
            corpus_rows=500,
            checks=[
                CorpusCheck(
                    name="case_dates_ordered",
                    passed=False,
                    failures=75,
                    detail="0 future-dated, 75 decided-before-filed (21 docket rows vs "
                    + "accepted baseline 30, 54 SCOTUS application rows vs accepted "
                    + "baseline 50)",
                    problems=["case 'ca1/1' is decided before filed (docket row)"],
                ),
            ],
        ),
    )
    md = ops.render_data_health(health)
    row = next(line for line in md.splitlines() if line.startswith("| case_dates_ordered |"))
    assert "54 SCOTUS application rows vs accepted baseline 50" in row
    assert row.index("accepted baseline 50") < row.index("e.g. case 'ca1/1'")


def test_render_data_health_skipped_corpus_reads_as_not_run() -> None:
    md = ops.render_data_health(
        DataHealth(ok=True, ledger=LedgerValidation(ok=True, checked=3), corpus=None)
    )
    assert "_no verdict yet_" in md


def test_render_markdown_includes_data_health_when_present() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[],
        usage=[],
        data_health=_failing(),
    )
    md = ops.render_markdown(report)
    assert "## Data health" in md and "row_count_monotonic" in md
    # Round-trips through the strict schema.
    assert OpsReport.model_validate(report.model_dump()) == report


def test_render_markdown_omits_data_health_when_absent() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[],
        usage=[],
    )
    assert report.data_health is None
    assert "## Data health" not in ops.render_markdown(report)


def test_render_markdown_healthy_data_health_is_one_line() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[],
        usage=[],
        data_health=_healthy(),
    )
    md = ops.render_markdown(report)
    # A green verdict collapses to a single line — no full section, no detail table.
    assert "**Data health:** ✅ Healthy." in md
    assert "## Data health" not in md and "Ledger schema" not in md


def test_render_markdown_green_verdict_still_carries_the_monitored_counts() -> None:
    """A monitored count never reddens a verdict, so a green report is the
    only state it ever occurs in — gating it behind the failing branch would
    hide it permanently. The one-line collapse still holds otherwise."""
    health = _healthy().model_copy(
        update={
            "corpus": CorpusValidation(
                ok=True,
                corpus_rows=500,
                checks=[
                    CorpusCheck(name="corpus_opens", passed=True),
                    CorpusCheck(
                        name="docket_numbers_carry_no_capital_marking",
                        passed=True,
                        failures=462,
                        detail="advisory: 462 of 590570 SCOTUS row(s) still carry the marking",
                    ),
                ],
            )
        }
    )
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[],
        usage=[],
        data_health=health,
    )
    md = ops.render_markdown(report)
    assert "**Data health:** ✅ Healthy." in md
    assert "Monitored (a known condition, not a defect)" in md
    assert "docket_numbers_carry_no_capital_marking: advisory: 462 of" in md
    # Still collapsed: the monitored lines ride the green line, not a full section.
    assert "## Data health" not in md and "Ledger schema" not in md


def test_render_markdown_hides_dormant_workflows() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[
            _run(
                "run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:05:00Z"
            ),
            # Dormant: only skipped runs, so it counts no successes or failures.
            _run(
                "run-seed", "skipped", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:00:01Z"
            ),
        ],
        usage=[],
    )
    md = ops.render_markdown(report)
    assert "| run-pull |" in md
    assert "| run-seed |" not in md
    assert "1 dormant workflow(s) with no runs in the window hidden" in md


# --- agent-flags digest -------------------------------------------------------


def _flags(run_id: str, *flags: AgentFlag, case: str = "ca9/1", actor: str = "p") -> AgentFlags:
    return AgentFlags(
        case_id=case, run_id=run_id, role=UsageRole.predictor, actor_id=actor, flags=list(flags)
    )


def test_summarize_flags_counts_in_window_and_caps_recent_newest_first() -> None:
    older = _flags(
        "20260101T000000Z",
        AgentFlag(category=FlagCategory.scope, severity=FlagSeverity.info, message="old"),
    )
    newer = _flags(
        "20260201T000000Z",
        AgentFlag(category=FlagCategory.blocked, severity=FlagSeverity.blocker, message="stuck"),
        AgentFlag(category=FlagCategory.data_quality, severity=FlagSeverity.warning, message="odd"),
    )
    # A window wide enough to hold both cells: counts cover every in-window flag.
    digest = ops.summarize_flags(
        [older, newer], generated_at="2026-02-05T00:00:00+00:00", window_days=60, limit=1
    )
    assert (digest.total, digest.cells) == (3, 2)
    assert (digest.blockers, digest.warnings, digest.infos) == (1, 1, 1)
    assert digest.archived == 0
    # Newest run first, and the cap keeps only the most recent cell.
    assert [fs.run_id for fs in digest.recent] == ["20260201T000000Z"]


def test_summarize_flags_windows_out_old_flags_but_keeps_them_archived() -> None:
    older = _flags(
        "20260101T000000Z",
        AgentFlag(category=FlagCategory.scope, severity=FlagSeverity.info, message="old"),
    )
    newer = _flags(
        "20260201T000000Z",
        AgentFlag(category=FlagCategory.data_quality, severity=FlagSeverity.warning, message="odd"),
    )
    # The default 14-day window from just after `newer` excludes the month-old cell,
    # which is counted as archived (it stays in the ledger, out of the summary).
    digest = ops.summarize_flags([older, newer], generated_at="2026-02-05T00:00:00+00:00")
    assert (digest.total, digest.cells) == (1, 1)
    assert digest.window_days == ops._AGENT_DIGEST_WINDOW_DAYS
    assert digest.archived == 1
    assert [fs.run_id for fs in digest.recent] == ["20260201T000000Z"]


def test_summarize_flags_tolerates_naive_generated_at_and_unparseable_run_id() -> None:
    older = _flags(
        "20260101T000000Z",
        AgentFlag(category=FlagCategory.scope, severity=FlagSeverity.info, message="old"),
    )
    newer = _flags(
        "20260201T000000Z",
        AgentFlag(category=FlagCategory.data_quality, severity=FlagSeverity.warning, message="odd"),
    )
    # An unparseable run id counts as in-window (surfaced, not silently dropped).
    weird = _flags(
        "not-a-timestamp",
        AgentFlag(category=FlagCategory.other, severity=FlagSeverity.info, message="?"),
    )
    # A hand-passed *naive* generated_at (no offset) must not crash; treated as UTC.
    digest = ops.summarize_flags([older, newer, weird], generated_at="2026-02-05T00:00:00")
    # `newer` (4d) and the unparseable cell are in the 14-day window; `older` (35d) is not.
    assert (digest.total, digest.cells) == (2, 2)
    assert digest.archived == 1
    assert {fs.run_id for fs in digest.recent} == {"20260201T000000Z", "not-a-timestamp"}


def test_render_flags_digest_empty_in_window_notes_archived_older() -> None:
    old = _flags(
        "20260101T000000Z",
        AgentFlag(category=FlagCategory.scope, severity=FlagSeverity.info, message="old"),
    )
    # Generated months later: nothing is in-window, but the old flag is counted archived.
    md = ops.render_flags_digest(
        ops.summarize_flags([old], generated_at="2026-06-01T00:00:00+00:00")
    )
    assert "_No flags in the last 14d._" in md
    assert "1 older flag(s) archived in the ledger." in md


def test_summarize_flags_empty_is_all_zero() -> None:
    digest = ops.summarize_flags([], generated_at="2026-02-05T00:00:00+00:00")
    assert (digest.total, digest.cells, digest.recent) == (0, 0, [])


def test_render_flags_digest_lists_recent_and_notes_truncation() -> None:
    sets = [
        _flags(
            f"202602{n:02d}T000000Z",
            AgentFlag(category=FlagCategory.other, severity=FlagSeverity.info, message=f"n{n}"),
            actor=f"p{n}",
        )
        for n in range(1, 4)
    ]
    md = ops.render_flags_digest(
        ops.summarize_flags(sets, generated_at="2026-02-03T12:00:00+00:00", limit=2)
    )
    assert "### Flags" in md
    assert "**3** flag(s) across **3** cell(s)" in md and "last 14d" in md
    assert "showing the 2 most recent" in md
    # The shared collect table renders the triage columns.
    assert "| severity | category | source | actors | case | event | note |" in md
    # Only the two most recent cells appear in the table, collapsed into the one
    # (case, event, source, category) row they share.
    assert "`p3`" in md and "`p2`" in md and "`p1`" not in md
    assert "`p3`, `p2` (2) · 2 runs" in md
    assert "2 flag(s) in 1 row(s)" in md


def test_render_flags_digest_counts_harness_and_normalised_flags() -> None:
    sets = [
        _flags(
            "20260202T000000Z",
            AgentFlag(category=FlagCategory.other, message="agent note"),
            AgentFlag(
                category=FlagCategory.other,
                message="Harness normalised ...",
                source=FlagSource.harness,
            ),
            AgentFlag(category=FlagCategory.other, message="coerced", normalised=True),
            AgentFlag(category=FlagCategory.other, message="coerced, part 2", normalised=True),
        )
    ]
    digest = ops.summarize_flags(sets, generated_at="2026-02-03T12:00:00+00:00")
    # One malformed file is one normalised cell, however many flags it produced.
    assert (digest.harness, digest.normalised_cells) == (1, 1)
    md = ops.render_flags_digest(digest)
    assert (
        "Among them: 1 flag(s) written by the harness; "
        "1 cell(s) whose malformed flags.json the harness normalised." in md
    )


def test_render_flags_digest_clean_ledger_reads_as_none() -> None:
    md = ops.render_flags_digest(ops.summarize_flags([], generated_at="2026-02-03T12:00:00+00:00"))
    assert "_No flags in the last 14d._" in md


def _tooling(
    run_id: str,
    *,
    used: bool = True,
    helpful: list[str] | None = None,
    gaps: list[str] | None = None,
    actor: str = "p",
    base_rates: bool = False,
) -> AgentToolingFeedback:
    return AgentToolingFeedback(
        case_id="ca9/1",
        run_id=run_id,
        role=UsageRole.predictor,
        actor_id=actor,
        used_corpus_query=used,
        used_base_rates=base_rates,
        helpful=helpful or [],
        gaps=gaps or [],
    )


def test_summarize_tooling_counts_corpus_use_and_ranks_items() -> None:
    reports = [
        _tooling(
            "20260101T000000Z",
            used=True,
            base_rates=True,
            helpful=["query"],
            gaps=["a citation tool"],
        ),
        _tooling("20260102T000000Z", used=True, helpful=["query"], gaps=["docket diff"]),
        _tooling("20260103T000000Z", used=False, helpful=["MCP"], gaps=["a citation tool"]),
    ]
    digest = ops.summarize_tooling(
        reports, generated_at="2026-01-03T12:00:00+00:00", recent_limit=2
    )
    assert digest.reports == 3
    assert digest.corpus_query_uses == 2
    assert digest.base_rate_uses == 1
    # Most-mentioned first: "query" (2) ahead of "MCP" (1); gaps the same way.
    assert [(c.label, c.count) for c in digest.helpful] == [("query", 2), ("MCP", 1)]
    assert digest.gaps[0].label == "a citation tool" and digest.gaps[0].count == 2
    # recent is newest-first and capped.
    assert [r.run_id for r in digest.recent] == ["20260103T000000Z", "20260102T000000Z"]


def test_summarize_tooling_empty_is_zero() -> None:
    digest = ops.summarize_tooling([], generated_at="2026-01-03T12:00:00+00:00")
    assert (digest.reports, digest.corpus_query_uses, digest.helpful, digest.gaps) == (0, 0, [], [])


def test_render_tooling_digest_shows_share_and_items() -> None:
    md = ops.render_tooling_digest(
        ops.summarize_tooling(
            [
                _tooling("r1", used=True, base_rates=True, helpful=["query"]),
                _tooling("r2", used=False, gaps=["x"]),
            ],
            generated_at="2026-01-03T12:00:00+00:00",
        )
    )
    assert "### Tooling feedback" in md
    assert "used by **1/2**" in md
    assert "base-rate `stats` by **1/2**" in md
    assert "Most helpful" in md and "query" in md
    assert "Wished-for / missing" in md and "x" in md


def test_render_tooling_digest_empty_reads_as_none() -> None:
    md = ops.render_tooling_digest(
        ops.summarize_tooling([], generated_at="2026-01-03T12:00:00+00:00")
    )
    assert "_No tooling reports in the last 14d._" in md


def test_ops_report_rolls_up_committed_tooling(tmp_path: Path) -> None:
    report = _tooling("20260615T000000Z", used=True, helpful=["fedcourts query"], actor="codex")
    path = (
        tmp_path
        / "data/cases/ca9/1/events/evt-motion-x/predictions/codex/20260615T000000Z/tooling.json"
    )
    path.parent.mkdir(parents=True)
    path.write_text(report.model_dump_json())

    json_out = tmp_path / "ops.json"
    result = runner.invoke(
        app,
        ["ops-report", "--json", str(json_out), "--generated-at", "2026-06-20T00:00:00+00:00"],
        env=_ops_env(tmp_path),
    )
    assert result.exit_code == 0, result.output
    assert "## Agent signals" in result.output and "### Tooling feedback" in result.output
    assert "fedcourts query" in result.output

    parsed = json.loads(json_out.read_text())
    assert parsed["tooling"]["reports"] == 1 and parsed["tooling"]["corpus_query_uses"] == 1
    assert parsed["tooling"]["helpful"][0]["label"] == "fedcourts query"


def test_render_markdown_includes_agent_flags_section() -> None:
    report = ops.build_ops_report(
        generated_at="2026-06-26T12:00:00+00:00",
        runs=[],
        usage=[],
        flags=[
            _flags(
                "20260620T000000Z",
                AgentFlag(
                    category=FlagCategory.scope, severity=FlagSeverity.warning, message="check"
                ),
            )
        ],
    )
    md = ops.render_markdown(report)
    assert "## Agent signals (last 14d)" in md
    assert "### Flags" in md and "1 warning" in md
    # The digest round-trips through the strict schema.
    assert OpsReport.model_validate(report.model_dump()) == report


# --- stale fan-out labels -------------------------------------------------------


def test_summarize_trigger_issues_filters_and_orders_oldest_first() -> None:
    raw = [
        {
            "number": 387,
            "title": "predict: 4 case(s)",
            "labels": [{"name": "run:predict"}],
            "createdAt": "2026-07-02T08:29:52Z",
        },
        # Not a trigger label: dropped (long-lived trackers are not fan-out markers).
        {
            "number": 117,
            "title": "Agent feedback",
            "labels": [{"name": "agent-feedback"}],
            "createdAt": "2026-06-01T00:00:00Z",
        },
        # An older trigger must lead — the longest-stalled first.
        {
            "number": 377,
            "title": "evaluate: 1 case(s)",
            "labels": [{"name": "run:evaluate"}],
            "createdAt": "2026-07-01T14:22:42Z",
        },
    ]
    issues = ops.summarize_trigger_issues(raw)
    assert [(i.number, i.label) for i in issues] == [
        (377, "run:evaluate"),
        (387, "run:predict"),
    ]


def test_render_open_triggers_lists_age_and_labels() -> None:
    issues = ops.summarize_trigger_issues(
        [
            {
                "number": 5,
                "title": "predict: 2 case(s)",
                "labels": [{"name": "run:predict"}],
                "createdAt": "2026-07-01T12:00:00Z",
            }
        ]
    )
    md = ops.render_open_triggers(issues, "2026-07-02T12:00:00Z")
    assert "## Stale fan-out labels" in md
    assert "| #5 | `run:predict` | 1d |" in md
    assert "a stale marker to clear, not a run to re-fire" in md


def test_render_open_triggers_empty_is_all_clear() -> None:
    md = ops.render_open_triggers([], "2026-07-02T12:00:00Z")
    assert "None — no stale fan-out label is open" in md


def test_ops_report_carries_open_triggers_into_markdown() -> None:
    report = ops.build_ops_report(
        generated_at="2026-07-02T12:00:00+00:00",
        runs=[],
        usage=[],
        open_triggers=ops.summarize_trigger_issues(
            [
                {
                    "number": 9,
                    "title": "evaluate: 1 case(s)",
                    "labels": [{"name": "run:evaluate"}],
                    "createdAt": "2026-07-02T09:00:00Z",
                }
            ]
        ),
    )
    md = ops.render_markdown(report)
    assert "## Stale fan-out labels" in md and "| #9 | `run:evaluate` | 3h |" in md
    assert OpsReport.model_validate(report.model_dump()) == report


# --- ops-report CLI: data-health wiring ---------------------------------------

runner = CliRunner()


def _ops_env(tmp_path: Path) -> dict[str, str]:
    """An isolated CLI env: empty data/, config, and metrics roots.

    The metrics root matters: without it the statpack read falls back to the
    repo's real committed ``metrics/statpack.json`` (the path is CWD-relative),
    and these tests' output would change under a future metrics refresh.
    """
    config_root = tmp_path / "config"
    config_root.mkdir(exist_ok=True)
    return {
        "FEDCOURTS_DATA_ROOT": str(tmp_path / "data"),
        "FEDCOURTS_CONFIG_ROOT": str(config_root),
        "FEDCOURTS_METRICS_ROOT": str(tmp_path / "metrics"),
    }


def test_ops_report_folds_in_corpus_verdict_and_writes_data_health(tmp_path: Path) -> None:
    verdict = CorpusValidation(
        ok=False,
        corpus_rows=42,
        checks=[
            CorpusCheck(name="corpus_opens", passed=True),
            CorpusCheck(
                name="ledger_references_exist",
                passed=False,
                failures=2,
                problems=["outcome X: case is not in the corpus"],
            ),
        ],
    )
    verdict_path = tmp_path / "corpus-validation.json"
    verdict_path.write_text(verdict.model_dump_json())
    json_out = tmp_path / "ops.json"
    dh_out = tmp_path / "data-health.md"

    result = runner.invoke(
        app,
        [
            "ops-report",
            "--corpus-validation",
            str(verdict_path),
            "--json",
            str(json_out),
            "--data-health-out",
            str(dh_out),
            "--generated-at",
            "2026-06-27T00:00:00+00:00",
        ],
        env=_ops_env(tmp_path),
    )
    assert result.exit_code == 0, result.output
    assert "## Data health" in result.output and "❌ Failing" in result.output

    report = json.loads(json_out.read_text())
    assert report["data_health"]["ok"] is False
    assert report["data_health"]["corpus"]["corpus_rows"] == 42
    # The git-only ledger check ran too (empty tree -> a pass).
    assert report["data_health"]["ledger"]["ok"] is True

    body = dh_out.read_text()
    assert "ledger_references_exist" in body


def test_ops_report_without_corpus_verdict_still_has_ledger_health(tmp_path: Path) -> None:
    json_out = tmp_path / "ops.json"
    result = runner.invoke(app, ["ops-report", "--json", str(json_out)], env=_ops_env(tmp_path))
    assert result.exit_code == 0, result.output
    report = json.loads(json_out.read_text())
    # Corpus half absent, ledger half present -> overall ok from the ledger alone.
    assert report["data_health"]["corpus"] is None
    assert report["data_health"]["ledger"]["ok"] is True
    assert report["data_health"]["ok"] is True


def test_ops_report_rolls_up_committed_flags(tmp_path: Path) -> None:
    flags = _flags(
        "20260615T000000Z",
        AgentFlag(category=FlagCategory.scope, severity=FlagSeverity.warning, message="ambiguous"),
        case="ca9/123",
        actor="claude-baseline",
    )
    flags_path = (
        tmp_path
        / "data/cases/ca9/123/events/evt-motion-x/predictions/claude-baseline/20260615T000000Z"
        / "flags.json"
    )
    flags_path.parent.mkdir(parents=True)
    flags_path.write_text(flags.model_dump_json())

    json_out = tmp_path / "ops.json"
    result = runner.invoke(
        app,
        ["ops-report", "--json", str(json_out), "--generated-at", "2026-06-20T00:00:00+00:00"],
        env=_ops_env(tmp_path),
    )
    assert result.exit_code == 0, result.output
    assert "## Agent signals" in result.output and "### Flags" in result.output
    assert "ambiguous" in result.output

    report = json.loads(json_out.read_text())
    assert report["flags"]["total"] == 1 and report["flags"]["warnings"] == 1
    assert report["flags"]["recent"][0]["actor_id"] == "claude-baseline"


def _leaky_evaluation(
    verdict: str, *, run_id: str = "20260710T120000Z", predictor: str = "claude-baseline"
) -> Evaluation:
    return Evaluation(
        case_id="scotus/1",
        event_id="evt-petition-disposition",
        predictor_id=predictor,
        evaluator_id="codex-judge",
        engine="codex",
        run_id=run_id,
        created_at=datetime(2026, 7, 10, 12, tzinfo=UTC),
        correct=1,
        leakage_suspected=verdict in ("possible", "likely"),
        leakage=LeakageAssessment(
            mode="replay" if verdict != "not_applicable" else "forward",
            retrieved_outcome_material=verdict in ("possible", "likely"),
            influenced_prediction=verdict,
        ),
    )


def test_summarize_leakage_buckets_and_names_likely_offenders() -> None:
    evaluations = [
        _leaky_evaluation("not_applicable"),
        _leaky_evaluation("none"),
        _leaky_evaluation("possible"),
        _leaky_evaluation("likely", run_id="20260710T130000Z", predictor="gemini-baseline"),
        # An old-schema record with no leakage block is skipped, not counted.
        _leaky_evaluation("none").model_copy(update={"leakage": None}),
    ]
    digest = ops.summarize_leakage(evaluations, generated_at="2026-07-12T00:00:00+00:00")
    assert (digest.assessed, digest.not_applicable, digest.none) == (4, 1, 1)
    assert (digest.possible, digest.likely) == (1, 1)
    assert digest.flagged == ["scotus/1 evt-petition-disposition gemini-baseline (by codex-judge)"]


def test_summarize_leakage_empty_is_all_zero() -> None:
    digest = ops.summarize_leakage([], generated_at="2026-07-12T00:00:00+00:00")
    assert digest.assessed == 0 and digest.flagged == []


# --- substance: scored cells, calibration, predictor scores, live frontier ------


def _evaluation(
    predictor: str,
    *,
    correct: int | None = 1,
    brier: float | None = 0.1,
    quality: float | None = 0.8,
    brier_skill: float | None = None,
    run_id: str = "20260701T000000Z",
) -> Evaluation:
    return Evaluation(
        case_id="scotus/1",
        event_id="evt-petition-disposition",
        predictor_id=predictor,
        evaluator_id="codex-judge",
        engine=Engine.codex,
        run_id=run_id,
        created_at=datetime(2026, 7, 1, tzinfo=UTC),
        correct=correct,
        brier_score=brier,
        reasoning_quality=quality,
        brier_skill_score=brier_skill,
    )


def _statpack_with_cert_section(denied: int, granted: int) -> StatPack:
    resolved = denied + granted
    return StatPack(
        sections=[
            StatPackSection(
                title="Modern discretionary-cert petitions by disposition",
                court="scotus",
                cert_stage=True,
                group_by=GroupBy.disposition,
                buckets=[
                    BaseRateBucket(key="denied", cases=denied, resolved=denied),
                    BaseRateBucket(key="granted", cases=granted, resolved=granted),
                ],
            )
        ],
        resolved=resolved,
    )


def _statpack_with_salience_section(band_grants: dict[str, tuple[int, int]]) -> StatPack:
    """A statpack carrying only the pack-wide salience-band section.

    ``band_grants`` maps a band to ``(granted, denied)`` weighted counts.
    """
    return StatPack(
        sections=[
            StatPackSection(
                title="Cert petitions by salience band",
                court="scotus",
                cert_stage=True,
                live_slice=True,
                weighted=True,
                group_by=GroupBy.salience_band,
                buckets=[
                    BaseRateBucket(
                        key=band,
                        cases=granted + denied,
                        resolved=granted + denied,
                        dispositions=[
                            DispositionShare(
                                disposition="granted",
                                count=granted,
                                share=granted / (granted + denied),
                            ),
                            DispositionShare(
                                disposition="denied",
                                count=denied,
                                share=denied / (granted + denied),
                            ),
                        ],
                    )
                    for band, (granted, denied) in band_grants.items()
                ],
            )
        ],
        resolved=sum(g + d for g, d in band_grants.values()),
    )


def test_summarize_substance_segment_base_rate_and_skill() -> None:
    # The segment base rate pools the grant family across bands; the replay skill
    # averages the reported brier_skill_score cells (a forward cell is ignored).
    stratified: list[tuple[Evaluation, Stratum]] = [
        (_evaluation("alpha", brier_skill=0.5, run_id="20260701T000000Z"), "retrospective"),
        (_evaluation("alpha", brier_skill=-0.1, run_id="20260702T000000Z"), "retrospective"),
        (_evaluation("alpha", brier_skill=0.9, run_id="20260703T000000Z"), "forward"),
    ]
    digest = ops.summarize_substance(
        cell_counts=(3, 1, 3),
        stratified_evaluations=stratified,
        # high band 40/60, baseline 2/198 -> pooled grants 42 / 300 resolved = 0.14.
        statpack=_statpack_with_salience_section({"high": (40, 60), "baseline": (2, 198)}),
    )
    cal = digest.calibration
    assert cal.segment_grant_rate == 0.14
    assert cal.segment_base_rate_cases == 300
    assert cal.mean_brier_skill == 0.2  # (0.5 - 0.1) / 2, forward cell excluded


def test_summarize_substance_without_salience_section_leaves_segment_null() -> None:
    digest = ops.summarize_substance(
        cell_counts=(1, 1, 1),
        stratified_evaluations=[(_evaluation("p", brier_skill=None), "retrospective")],
        statpack=StatPack(),  # no salience-band section
    )
    assert digest.calibration.segment_grant_rate is None
    assert digest.calibration.segment_base_rate_cases is None
    assert digest.calibration.mean_brier_skill is None


def test_render_substance_shows_the_segment_base_rate_line() -> None:
    digest = ops.summarize_substance(
        cell_counts=(2, 1, 2),
        stratified_evaluations=[(_evaluation("p", correct=1, brier_skill=0.25), "retrospective")],
        statpack=_statpack_with_salience_section({"high": (30, 70)}),
    )
    md = ops.render_substance(digest)
    assert "Salience-scored segment base grant rate **30%**" in md
    assert "(over 100 resolved paid-segment petitions)" in md
    assert "reweighted" not in md  # the denominators are row counts
    assert "replay Brier skill vs baseline **+0.250**" in md


def test_summarize_substance_counts_calibration_and_scores() -> None:
    stratified: list[tuple[Evaluation, Stratum]] = [
        (_evaluation("claude-baseline", correct=1, brier=0.05, quality=0.9), "retrospective"),
        (_evaluation("claude-baseline", correct=0, brier=0.4, quality=0.5), "retrospective"),
        (_evaluation("gemini-baseline", correct=1, brier=None, quality=None), "forward"),
    ]
    digest = ops.summarize_substance(
        cell_counts=(6, 4, 3),
        stratified_evaluations=stratified,
        statpack=_statpack_with_cert_section(denied=90, granted=10),
    )
    cells = digest.cells
    assert (cells.predictions, cells.events_predicted, cells.predicted_resolved) == (6, 4, 3)
    assert (cells.evaluations_forward, cells.evaluations_retrospective) == (1, 2)
    assert cells.predictions_delta is None  # no prior snapshot supplied

    cal = digest.calibration
    assert cal.sample == 2  # replay stratum only
    assert cal.mean_brier == 0.225
    assert cal.accuracy == 0.5
    assert cal.deny_base_rate == 0.9 and cal.base_rate_cases == 100
    assert cal.lift_over_always_deny == -0.4

    by_id = {row.predictor_id: row for row in digest.predictor_scores}
    assert by_id["claude-baseline"].evaluations == 2
    assert by_id["claude-baseline"].median == 0.5 or by_id["claude-baseline"].median == 0.9
    assert by_id["gemini-baseline"].median is None  # no quality grades reported


def test_substance_accuracy_skips_the_cells_reporting_no_correct() -> None:
    """A null `correct` is a missing figure here too, not a wrong call.

    The stamp clears it where the committed prediction or outcome was
    unreadable, so both the calibration block's replay accuracy and the
    per-predictor row average over the cells that report one — and a predictor
    with none reports no accuracy rather than a zero. `sample` still counts the
    cells, as it does for the Brier beside it.
    """
    stratified: list[tuple[Evaluation, Stratum]] = [
        (_evaluation("scored", correct=1, brier=0.05), "retrospective"),
        (_evaluation("scored", correct=None, brier=None), "retrospective"),
        (_evaluation("unscored", correct=None, brier=None), "retrospective"),
    ]
    digest = ops.summarize_substance(cell_counts=(3, 3, 3), stratified_evaluations=stratified)
    assert digest.calibration.sample == 3
    assert digest.calibration.accuracy == 1.0  # 1/1, not 1/3
    assert digest.calibration.accuracy_scored == 1
    by_id = {row.predictor_id: row for row in digest.predictor_scores}
    assert by_id["scored"].accuracy == 1.0
    assert by_id["scored"].evaluations == 2
    assert by_id["scored"].accuracy_scored == 1
    assert by_id["unscored"].accuracy is None
    assert by_id["unscored"].accuracy_scored == 0
    # The rendered line prints accuracy's own base against the cell count, so a
    # percentage over one cell cannot read as a percentage over three.
    md = ops.render_substance(digest)
    assert "(n=1 of 3)" in md
    # An all-versions digest carries no windows, so the composition column reads `—`.
    assert "| unscored | — | 1 | — | 0 |" in md


def test_quantiles_are_deterministic_on_an_odd_sample() -> None:
    stratified: list[tuple[Evaluation, Stratum]] = [
        (_evaluation("p", quality=q, run_id=f"2026070{n}T000000Z"), "retrospective")
        for n, q in enumerate((0.2, 0.5, 0.9), start=1)
    ]
    (row,) = ops.summarize_substance(
        cell_counts=(3, 3, 3), stratified_evaluations=stratified
    ).predictor_scores
    assert (row.p25, row.median, row.p75) == (0.2, 0.5, 0.9)


def test_summarize_substance_deltas_come_from_the_previous_snapshot() -> None:
    prior = ops.build_ops_report(
        generated_at="2026-07-04T00:00:00+00:00",
        runs=[],
        usage=[],
        substance=ops.summarize_substance(cell_counts=(4, 3, 1), stratified_evaluations=[]),
    )
    digest = ops.summarize_substance(
        cell_counts=(6, 4, 3),
        stratified_evaluations=[(_evaluation("p"), "retrospective")],
        previous=prior,
    )
    assert digest.cells.predictions_delta == 2
    assert digest.cells.predicted_resolved_delta == 2
    assert digest.cells.evaluations_retrospective_delta == 1
    assert digest.cells.evaluations_forward_delta == 0


def test_summarize_substance_without_base_rate_leaves_lift_null() -> None:
    digest = ops.summarize_substance(
        cell_counts=(1, 1, 1),
        stratified_evaluations=[(_evaluation("p"), "retrospective")],
        statpack=StatPack(),  # no cert-stage section
    )
    assert digest.calibration.accuracy == 1.0
    assert digest.calibration.deny_base_rate is None
    assert digest.calibration.lift_over_always_deny is None


def test_render_substance_suppresses_empty_subsections() -> None:
    digest = ops.summarize_substance(cell_counts=(0, 0, 0), stratified_evaluations=[])
    md = ops.render_substance(digest)
    assert "## Substance (is it producing?)" in md
    assert "Prediction cells committed: **0**" in md
    # An idle instrument shows only the headline line — no empty sub-blocks or
    # "not producing yet" placeholders.
    assert "**Calibration" not in md
    assert "**Evaluation scores by predictor**" not in md
    assert "**Live frontier**" not in md
    assert "yet._" not in md


def test_render_substance_shows_frontier_and_lift() -> None:
    digest = ops.summarize_substance(
        cell_counts=(6, 4, 3),
        stratified_evaluations=[(_evaluation("p", correct=1), "retrospective")],
        statpack=_statpack_with_cert_section(denied=95, granted=5),
        live_frontier=LiveFrontier(
            generated_on=date(2026, 7, 11),
            watchlist=40,
            next_conference=date(2026, 9, 29),
            next_conference_petitions=35,
            conferences=[ConferenceBucket(conference=date(2026, 9, 29), petitions=35)],
            documents_provisioned=28,
        ),
    )
    md = ops.render_substance(digest)
    assert "lift **+5.0%**" in md
    assert "(n=1)" in md
    assert "Watchlist **40** petition(s)" in md
    assert "next conference **2026-09-29** (35 petition(s))" in md
    assert "documents provisioned on **28/40**" in md


def test_render_markdown_includes_substance_when_present() -> None:
    report = ops.build_ops_report(
        generated_at="2026-07-11T00:00:00+00:00",
        runs=[],
        usage=[],
        substance=ops.summarize_substance(cell_counts=(0, 0, 0), stratified_evaluations=[]),
    )
    md = ops.render_markdown(report)
    assert "## Substance (is it producing?)" in md
    assert OpsReport.model_validate(report.model_dump()) == report


# --- the weekly digest ----------------------------------------------------------


# --- lenient prior snapshots ------------------------------------------------------


def test_ops_report_drops_deltas_on_an_incompatible_prior_snapshot(tmp_path: Path) -> None:
    """A prior snapshot carrying since-removed fields (the strict schema rejects
    them) must silently drop the deltas — never fail the daily report."""
    stale = {
        "schema_version": "1.0",
        "generated_at": "2026-07-01T00:00:00+00:00",
        "spend": {
            "runs": 0,
            "total_tokens": 0,
            "estimated_cost_usd": 0.0,
            "mean_cost_usd_per_run": 0.0,
        },
        "cost": {
            "actions_minutes": 0.0,
            "actions_cost_usd": 0.0,
            "model_cost_usd": 0.0,
            "fixed_monthly_usd": 55.0,
        },
        "backfill": {"courts_total": 14, "courts_complete": 0, "cases_loaded": 0},
        "scope_audit": {"skipped": True},
    }
    prev = tmp_path / "prev-ops.json"
    prev.write_text(json.dumps(stale))
    json_out = tmp_path / "ops.json"
    result = runner.invoke(
        app,
        ["ops-report", "--previous", str(prev), "--json", str(json_out)],
        env=_ops_env(tmp_path),
    )
    assert result.exit_code == 0, result.output
    parsed = json.loads(json_out.read_text())
    assert parsed["substance"]["cells"]["predictions_delta"] is None


def test_ops_report_writes_the_digest_and_reads_the_frontier(tmp_path: Path) -> None:
    frontier = LiveFrontier(
        generated_on=date(2026, 7, 11),
        watchlist=3,
        next_conference=date(2026, 9, 29),
        next_conference_petitions=3,
        documents_provisioned=2,
    )
    frontier_path = tmp_path / "live-frontier.json"
    frontier_path.write_text(frontier.model_dump_json())
    digest_out = tmp_path / "digest.md"
    result = runner.invoke(
        app,
        [
            "ops-report",
            "--live-frontier",
            str(frontier_path),
            "--digest-out",
            str(digest_out),
            "--generated-at",
            "2026-07-11T00:00:00+00:00",
        ],
        env=_ops_env(tmp_path),
    )
    assert result.exit_code == 0, result.output
    assert "documents provisioned on **2/3**" in result.output
    body = digest_out.read_text()
    assert body.startswith("<!-- weekly-digest: ")
    assert "# Weekly performance digest" in body
    assert "## Produced this week (2026-07-04 to 2026-07-11, the 7d before this digest)" in body


def test_ops_report_prints_the_discovery_frontier_and_writes_its_alarm(tmp_path: Path) -> None:
    """The verdict in the published snapshot reaches the report, the JSON bit the
    latch reads, and the alarm body; a snapshot without one writes no body."""
    discovery = DiscoveryFrontier(
        term=26,
        ok=False,
        streams=[
            DiscoveryFrontierStream(
                stream="application",
                cursor=669,
                frontier=669,
                stall_threshold=3,
                checked_on=date(2026, 11, 11),
                outside_serial=672,
                outside_source="miscellaneous-order 2026-11-10",
                alarms=["miscellaneous-order 2026-11-10 names 26A672, above the cursor at 26A669"],
            )
        ],
    )
    frontier_path = tmp_path / "live-frontier.json"
    json_out = tmp_path / "ops.json"
    alarm_out = tmp_path / "discovery-frontier.md"
    args = [
        "ops-report",
        *("--live-frontier", str(frontier_path)),
        *("--json", str(json_out)),
        *("--discovery-frontier-out", str(alarm_out)),
        *("--generated-at", "2026-11-11T08:00:00+00:00"),
    ]

    frontier_path.write_text(LiveFrontier(watchlist=1).model_dump_json())
    result = runner.invoke(app, args, env=_ops_env(tmp_path))
    assert result.exit_code == 0, result.output
    assert "Discovery frontier" not in result.output
    assert not alarm_out.exists()
    assert json.loads(json_out.read_text())["substance"]["live_frontier"]["discovery"] is None

    frontier_path.write_text(LiveFrontier(watchlist=1, discovery=discovery).model_dump_json())
    result = runner.invoke(app, args, env=_ops_env(tmp_path))
    assert result.exit_code == 0, result.output
    assert "**Discovery frontier** (OT26): **behind**" in result.output
    assert "- **application**: cursor 26A669, frontier stamped there" in result.output
    assert "names 26A672, above the cursor at 26A669" in alarm_out.read_text()
    assert (
        json.loads(json_out.read_text())["substance"]["live_frontier"]["discovery"]["ok"] is False
    )


# --- the live-frontier snapshot CLI ------------------------------------------------


def _watchlist_row(docket: int, number: str, conference: date) -> "corpus.CorpusRow":
    return corpus.CorpusRow(
        case_id=f"scotus/{docket}",
        court="scotus",
        docket_number=number,
        distributed_for_conference=conference,
    )


def test_live_frontier_snapshots_watchlist_and_documents(tmp_path: Path) -> None:
    corpus_root = tmp_path / "corpus"
    db = corpus.corpus_db_path(corpus_root)
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _watchlist_row(1, "25-101", date(2026, 9, 29)),
                _watchlist_row(2, "25-102", date(2026, 9, 29)),
                _watchlist_row(3, "25-103", date(2026, 10, 10)),
            ],
        )
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/1",
                    kind="petition",
                    url="https://example/1.pdf",
                    fetched_at=date(2026, 7, 10),
                    text="QUESTION PRESENTED",
                )
            ],
        )
    out = tmp_path / "live-frontier.json"
    result = runner.invoke(
        app,
        ["live-frontier", "--out", str(out), "--today", "2026-07-11"],
        env={"FEDCOURTS_CORPUS_ROOT": str(corpus_root)},
    )
    assert result.exit_code == 0, result.output
    frontier = LiveFrontier.model_validate_json(out.read_text())
    assert frontier.watchlist == 3
    assert frontier.next_conference == date(2026, 9, 29)
    assert frontier.next_conference_petitions == 2
    assert [c.petitions for c in frontier.conferences] == [2, 1]
    assert frontier.documents_provisioned == 1
    assert frontier.skipped is False


def test_live_frontier_skips_gracefully_without_a_corpus(tmp_path: Path) -> None:
    out = tmp_path / "live-frontier.json"
    result = runner.invoke(
        app,
        ["live-frontier", "--out", str(out), "--today", "2026-07-11"],
        env={"FEDCOURTS_CORPUS_ROOT": str(tmp_path / "absent")},
    )
    assert result.exit_code == 0, result.output
    frontier = LiveFrontier.model_validate_json(out.read_text())
    assert frontier.skipped is True and frontier.watchlist == 0


def test_estimate_cost_projection_arithmetic_with_a_nonzero_rate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The public repo prices Actions at zero, which would mask a regression in
    # the projection math — prove the arithmetic with the dormant nonzero path.
    monkeypatch.setattr(ops, "_ACTIONS_USD_PER_MINUTE", 0.006)
    runs = [
        _run("run-pull", "success", started="2026-06-24T00:00:00Z", ended="2026-06-24T00:30:00Z"),
        _run("run-pull", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:30:00Z"),
    ]
    cost = ops.estimate_cost(runs, ops.summarize_spend([]))
    # $0.36 over a 2-day window -> $5.40/mo Actions, plus the fixed infra.
    assert cost.actions_cost_usd == 0.36
    assert cost.actions_monthly_usd == 5.4
    assert cost.estimated_monthly_usd == 5.4 + ops._FIXED_MONTHLY_USD


def test_summarize_health_excludes_label_filter_skips() -> None:
    # The label-triggered workflows complete a skipped run for every unrelated
    # `issues: labeled` event — skips are not executions, so they must not
    # dilute the rate, drag the duration percentiles toward the ~1s skip
    # overhead, or masquerade as the "last" run.
    runs: list[dict[str, object]] = [
        _run(
            "run-predict", "success", started="2026-07-13T10:00:00Z", ended="2026-07-13T10:30:00Z"
        ),
        _run(
            "run-predict", "failure", started="2026-07-13T11:00:00Z", ended="2026-07-13T11:10:00Z"
        ),
        _run(
            "run-predict", "skipped", started="2026-07-13T12:00:00Z", ended="2026-07-13T12:00:01Z"
        ),
        _run(
            "run-predict", "skipped", started="2026-07-13T12:30:00Z", ended="2026-07-13T12:30:01Z"
        ),
    ]
    (health,) = ops.summarize_health(runs)
    assert (health.successes, health.failures) == (1, 1)
    # Rate over conclusive runs only — matching the rendered "(x/y)" fraction.
    assert health.success_rate == 1 / 2
    # Durations exclude the ~1s skips.
    assert health.median_seconds == 600
    # The most recent *execution* is the failure, not the later skips.
    assert health.last_conclusion == "failure"
    assert health.last_run_at == "2026-07-13T11:00:00Z"


def test_summarize_substance_excludes_procedural_cells_from_both_strata() -> None:
    # A mootness-basis (procedural) cell counts in neither timing stratum —
    # the funnel mirrors the leaderboard's segmentation, so no headline
    # metric ever mixes it in.
    stratified: list[tuple[Evaluation, Stratum]] = [
        (_evaluation("claude-baseline", correct=1, brier=0.1, quality=0.8), "forward"),
        (_evaluation("claude-baseline", correct=1, brier=0.0, quality=0.9), "procedural"),
    ]
    digest = ops.summarize_substance(
        cell_counts=(2, 2, 2),
        stratified_evaluations=stratified,
        statpack=None,
    )
    assert (digest.cells.evaluations_forward, digest.cells.evaluations_retrospective) == (1, 0)


def test_substance_labels_the_frozen_scope_and_the_honest_empty_state() -> None:
    """The frozen headline shows the prediction census (version-blind) with zero
    scored cells and says why — not a broken funnel, the shakedown state."""
    digest = ops.summarize_substance(
        cell_counts=(410, 137, 5),  # many predictions committed...
        stratified_evaluations=[],  # ...but none from a frozen process yet
        process_scope="frozen",
    )
    assert digest.process_scope == "frozen"
    md = ops.render_substance(digest)
    # The census still shows the predictions (never version-filtered).
    assert "**410**" in md and "**137**" in md
    # And the scored line names the scope + the honest empty note.
    assert "frozen process only" in md
    assert "No frozen-process evaluations yet" in md


def test_substance_all_versions_scope_has_no_frozen_note() -> None:
    digest = ops.summarize_substance(
        cell_counts=(410, 137, 5),
        stratified_evaluations=[
            (_evaluation("claude-baseline", correct=1, quality=0.9), "retrospective")
        ],
        process_scope="all",
    )
    md = ops.render_substance(digest)
    assert "frozen process only" not in md
    assert "No frozen-process evaluations yet" not in md


def test_leakage_digest_stays_all_versions_while_substance_is_frozen(tmp_path: Path) -> None:
    """Leakage is a diagnostic — shakedown contamination is exactly what it must
    surface — so it must not ride the frozen stream. A shakedown (unstamped) cell
    with a likely-leakage block still counts in the leakage digest even though the
    frozen substance headline is empty."""
    data_root = tmp_path / "data"
    ev = _evaluation("claude-baseline", correct=1)
    ev = ev.model_copy(
        update={
            "case_id": "scotus/1",
            "event_id": "evt-x",
            "leakage": LeakageAssessment(
                mode="forward",
                retrieved_outcome_material=True,
                influenced_prediction="likely",
                notes="read the disposition",
            ),
        }
    )
    event = CasePaths(data_root, "scotus", 1).event("evt-x")
    write_json(event.evaluation(ev.evaluator_id, ev.predictor_id, ev.run_id), ev)
    write_json(
        event.prediction("claude-baseline", "p1"),
        Prediction(
            case_id="scotus/1",
            event_id="evt-x",
            predictor_id="claude-baseline",
            engine=Engine.claude_code,
            run_id="p1",
            created_at=datetime(2026, 6, 20, tzinfo=UTC),
            input_snapshot="corpus",
            granted=1,
            probability=0.7,
            predicted_disposition=Disposition.granted,
            process_version=None,  # shakedown: unstamped
        ),
    )
    write_json(
        event.outcome,
        Outcome.model_validate(
            dict(
                case_id="scotus/1",
                event_id="evt-x",
                resolved_at=date(2026, 6, 23),
                actual_disposition=Disposition.granted,
                actual_granted=1,
                disposition_basis="standard",
            )
        ),
    )

    json_out = tmp_path / "ops.json"
    result = runner.invoke(
        app,
        ["ops-report", "--json", str(json_out), "--generated-at", "2026-06-24T00:00:00+00:00"],
        env=_ops_env(tmp_path),
    )
    assert result.exit_code == 0, result.output
    report = json.loads(json_out.read_text())
    # Frozen substance is empty (the cell is unstamped)...
    assert report["substance"]["process_scope"] == "frozen"
    assert report["substance"]["cells"]["evaluations_forward"] == 0
    # ...but the leakage diagnostic still sees the shakedown contamination.
    assert report["leakage"]["assessed"] >= 1
    assert report["leakage"]["likely"] >= 1


def test_render_substance_names_the_forward_claim_exclusions() -> None:
    # The rendered line appears exactly when the record carries a non-zero
    # count, so an exclusion is legible on the report, not only on the
    # boards.
    quiet = ops.summarize_substance(
        cell_counts=(0, 0, 0),
        stratified_evaluations=[],
        forward_claim=forward_claim_record(0),
    )
    loud = ops.summarize_substance(
        cell_counts=(0, 0, 0),
        stratified_evaluations=[],
        forward_claim=forward_claim_record(2),
    )

    assert "Forward-claim integrity" not in ops.render_substance(quiet)
    assert "Forward-claim integrity: **2** cell(s)" in ops.render_substance(loud)


# --- the daily prediction-reading digest -----------------------------------------


def _seed_digest_cell(  # noqa: PLR0913 - a full cell is this many independent parts
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    *,
    predictor_id: str,
    run_id: str,
    stage: Stage = Stage.cert,
    probability: float = 0.4,
    reasoning: str = "Because the anchor says so.",
    predicted_reasoning: str | None = "The Court will deny.",
    flags: AgentFlags | None = None,
) -> None:
    """Commit one full predict cell — event.yaml, prediction, both documents.

    Richer than ``conftest.seed_prediction``, which writes the record alone: the
    digest's whole subject is the prose beside the number, so its fixtures have
    to carry the documents the prediction names.
    """
    event = CasePaths(data_root, court, docket).event(event_id)
    write_yaml(
        event.event_file,
        PredictableEvent(
            event_id=event_id,
            case_id=f"{court}/{docket}",
            kind=EventKind.petition,
            stage=stage,
            moment=Moment.distribution,
            title=f"Case {docket}",
        ),
    )
    write_json(
        event.prediction(predictor_id, run_id),
        Prediction(
            case_id=f"{court}/{docket}",
            event_id=event_id,
            predictor_id=predictor_id,
            engine="claude-code",
            model="claude-fable-5",
            run_id=run_id,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
            input_snapshot="record/snapshots/2026-01-01.json",
            granted=0,
            probability=probability,
            predicted_disposition=Disposition.denied,
            claims=[ClaimProbability(claim_id="disposition", probability=probability)],
            predicted_reasoning_doc=(
                "predicted_reasoning.md" if predicted_reasoning is not None else None
            ),
        ),
    )
    write_text(event.reasoning(predictor_id, run_id), reasoning)
    if predicted_reasoning is not None:
        write_text(event.predicted_reasoning(predictor_id, run_id), predicted_reasoning)
    if flags is not None:
        write_json(event.prediction_flags(predictor_id, run_id), flags)


def _digest_refs(*specs: tuple[str, str, str]) -> list[PredictedEventRef]:
    """Selection-index rows from ``(case, event, latest run)`` triples, newest first."""
    refs = [
        PredictedEventRef(case_id=case, event_id=event, latest_run_id=run)
        for case, event, run in specs
    ]
    refs.sort(key=lambda ref: (ref.latest_run_id, ref.case_id, ref.event_id), reverse=True)
    return refs


def _digest_body(ref: PredictedEventRef) -> str:
    """A stand-in prior digest body: the marker is all the selector reads."""
    return f"{ops.daily_digest_marker(ref.case_id, ref.event_id)}\n# read me\n"


def test_the_digest_features_the_newest_event_nothing_has_featured() -> None:
    # The point of the habit is to read what just landed, so recency wins over
    # every other ordering the index could offer.
    refs = _digest_refs(
        ("scotus/1", "evt-petition-disposition", "20260101T000000Z"),
        ("scotus/2", "evt-petition-disposition", "20260301T000000Z"),
        ("scotus/3", "evt-petition-disposition", "20260201T000000Z"),
    )

    chosen = ops.select_daily_digest_event(refs, [])

    assert chosen is not None
    assert chosen.case_id == "scotus/2"


def test_two_consecutive_digests_feature_two_different_events() -> None:
    # The whole idempotency contract: yesterday's body is the only state, and
    # reading it back must move the digest on rather than repeat it.
    refs = _digest_refs(
        ("scotus/1", "evt-petition-disposition", "20260101T000000Z"),
        ("scotus/2", "evt-petition-disposition", "20260301T000000Z"),
        ("scotus/3", "evt-petition-disposition", "20260201T000000Z"),
    )

    first = ops.select_daily_digest_event(refs, [])
    assert first is not None
    second = ops.select_daily_digest_event(refs, [_digest_body(first)])

    assert second is not None
    assert (second.case_id, second.event_id) != (first.case_id, first.event_id)
    assert second.case_id == "scotus/3"


def test_the_digest_rotates_rather_than_duplicating_when_nothing_is_new() -> None:
    # Once the ledger stops growing daily every candidate is featured. Repeating
    # the newest reading would make the digest worthless; re-reading the oldest
    # keeps it producing something without inventing a backlog.
    refs = _digest_refs(
        ("scotus/1", "evt-petition-disposition", "20260101T000000Z"),
        ("scotus/2", "evt-petition-disposition", "20260301T000000Z"),
        ("scotus/3", "evt-petition-disposition", "20260201T000000Z"),
    )
    by_case = {ref.case_id: ref for ref in refs}
    # Newest issue first, gh's own order: scotus/1 was featured longest ago.
    prior = [_digest_body(by_case[case]) for case in ("scotus/3", "scotus/2", "scotus/1")]

    chosen = ops.select_daily_digest_event(refs, prior)

    assert chosen is not None
    assert chosen.case_id == "scotus/1"


def test_an_empty_ledger_features_nothing() -> None:
    assert ops.select_daily_digest_event([], []) is None


def test_the_digest_renders_a_header_and_a_section_per_predictor(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    for predictor in ("claude-baseline", "codex-baseline", "gemini-baseline"):
        _seed_digest_cell(
            data_root,
            "scotus",
            9,
            "evt-petition-disposition",
            predictor_id=predictor,
            run_id="20260301T000000Z",
            reasoning=f"{predictor} rationale.",
            predicted_reasoning=f"{predictor} forecast of the Court.",
        )
    event = load_predicted_event(data_root, "scotus/9", "evt-petition-disposition")
    assert event is not None

    body = ops.render_daily_digest(
        event, generated_at="2026-03-02T08:00:00Z", repo="owner/name", ref="main"
    )

    assert body.startswith("<!-- daily-digest-event: scotus/9/evt-petition-disposition -->")
    for predictor in ("claude-baseline", "codex-baseline", "gemini-baseline"):
        assert ops.daily_digest_cell_heading(predictor, "20260301T000000Z") in body
        assert f"{predictor} rationale." in body
        assert f"{predictor} forecast of the Court." in body
    # Header facts a reader needs before the prose means anything.
    assert "kind `petition`, stage `cert`, moment `distribution`" in body
    assert "https://github.com/owner/name/blob/main/" in body


def test_the_digest_labels_the_probability_by_stage_not_by_disposition(tmp_path: Path) -> None:
    # `probability` is P(granted) on cert and interim, P(disturbed) on merits —
    # never P(the predicted disposition). Captioning it with the disposition
    # would render a confident deny as "P(denied) = 0.05", the number inverted
    # by its own caption.
    data_root = tmp_path / "data"
    _seed_digest_cell(
        data_root,
        "scotus",
        1,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
        probability=0.05,
    )
    _seed_digest_cell(
        data_root,
        "scotus",
        2,
        "evt-brief-judgment",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
        stage=Stage.merits,
        probability=0.05,
    )
    cert = load_predicted_event(data_root, "scotus/1", "evt-petition-disposition")
    merits = load_predicted_event(data_root, "scotus/2", "evt-brief-judgment")
    assert cert is not None
    assert merits is not None

    cert_body = ops.render_daily_digest(cert, generated_at="2026-03-02T08:00:00Z")
    merits_body = ops.render_daily_digest(merits, generated_at="2026-03-02T08:00:00Z")

    assert "**P(granted) = 0.05** · predicted disposition `denied`" in cert_body
    assert "**P(disturbed) = 0.05** · predicted disposition `denied`" in merits_body


def test_the_digest_truncates_a_long_document_and_links_the_file(tmp_path: Path) -> None:
    # A cut-off argument must never read as the whole of one, so a truncated
    # document says so and carries the link to the committed text.
    data_root = tmp_path / "data"
    _seed_digest_cell(
        data_root,
        "scotus",
        1,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
        reasoning="x" * 40_000,
    )
    event = load_predicted_event(data_root, "scotus/1", "evt-petition-disposition")
    assert event is not None

    body = ops.render_daily_digest(
        event, generated_at="2026-03-02T08:00:00Z", repo="owner/name", ref="main"
    )

    assert "truncated at 6,000 characters" in body
    assert "the full `reasoning.md` is in" in body
    assert len(body) < 20_000


def test_the_digest_body_is_clamped_under_the_issue_size_limit(tmp_path: Path) -> None:
    # GitHub refuses an over-long body with a 422 rather than truncating it, so a
    # digest of an event that accumulated many predictors must lose its tail
    # rather than lose the whole reading surface.
    data_root = tmp_path / "data"
    for index in range(40):
        _seed_digest_cell(
            data_root,
            "scotus",
            1,
            "evt-petition-disposition",
            predictor_id=f"p{index:02d}-baseline",
            run_id="20260301T000000Z",
            reasoning="y" * 5_000,
            predicted_reasoning="z" * 5_000,
        )
    event = load_predicted_event(data_root, "scotus/1", "evt-petition-disposition")
    assert event is not None

    body = ops.render_daily_digest(event, generated_at="2026-03-02T08:00:00Z")

    assert len(body) <= 60_000
    assert body.endswith("the committed artifacts carry the rest._\n")
    # The marker survives the clamp: it is the first line, so a clamped digest is
    # still recognized as having featured its event.
    assert body.startswith("<!-- daily-digest-event: scotus/1/evt-petition-disposition -->")


def test_daily_digest_cli_writes_a_bounded_body_and_a_title(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    for predictor in ("claude-baseline", "codex-baseline"):
        _seed_digest_cell(
            data_root,
            "scotus",
            7,
            "evt-petition-disposition",
            predictor_id=predictor,
            run_id="20260301T000000Z",
        )
    out = tmp_path / "digest.md"
    title_out = tmp_path / "title.txt"

    result = runner.invoke(
        app,
        [
            "daily-digest",
            "--repo",
            "owner/name",
            "--out",
            str(out),
            "--title-out",
            str(title_out),
            "--generated-at",
            "2026-03-02T08:00:00Z",
        ],
        env=_ops_env(tmp_path),
    )

    assert result.exit_code == 0, result.output
    body = out.read_text()
    assert body.startswith("<!-- daily-digest-event: scotus/7/evt-petition-disposition -->")
    for predictor in ("claude-baseline", "codex-baseline"):
        assert ops.daily_digest_cell_heading(predictor, "20260301T000000Z") in body
    assert len(body) <= 60_000
    assert title_out.read_text().startswith("Daily digest: Case 7 (scotus/7 ")


def test_daily_digest_cli_reads_prior_bodies_and_moves_on(tmp_path: Path) -> None:
    # The workflow-facing contract in file form: yesterday's issue body in,
    # today's different event out — no state store between the two runs.
    data_root = tmp_path / "data"
    for docket, run in ((1, "20260101T000000Z"), (2, "20260301T000000Z")):
        _seed_digest_cell(
            data_root,
            "scotus",
            docket,
            "evt-petition-disposition",
            predictor_id="claude-baseline",
            run_id=run,
        )
    first = tmp_path / "day1.md"
    args = ["daily-digest", "--out", str(first), "--generated-at", "2026-03-02T08:00:00Z"]
    assert runner.invoke(app, args, env=_ops_env(tmp_path)).exit_code == 0
    prior = tmp_path / "prior.json"
    prior.write_text(json.dumps([{"body": first.read_text()}]))
    second = tmp_path / "day2.md"

    result = runner.invoke(
        app,
        [
            "daily-digest",
            "--prior-issues",
            str(prior),
            "--out",
            str(second),
            "--generated-at",
            "2026-03-03T08:00:00Z",
        ],
        env=_ops_env(tmp_path),
    )

    assert result.exit_code == 0, result.output
    assert "scotus/2/evt-petition-disposition" in first.read_text().splitlines()[0]
    assert "scotus/1/evt-petition-disposition" in second.read_text().splitlines()[0]


def test_daily_digest_cli_says_so_when_there_is_nothing_to_feature(tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["daily-digest", "--out", str(tmp_path / "digest.md")], env=_ops_env(tmp_path)
    )

    assert result.exit_code == 0, result.output
    assert "nothing to feature" in result.output
    assert not (tmp_path / "digest.md").exists()


@pytest.mark.reads_data
def test_daily_digest_over_the_committed_ledger_is_bounded_and_complete() -> None:
    # The acceptance dry-run, against the repo's own `data/`: a real event, one
    # section per committed predictor cell, inside the body limit. Asserted
    # structurally rather than against a fixed case, because which event is
    # newest moves with every data run.
    ledger = Path("data")
    if not (ledger / "cases").exists():  # pragma: no cover - the ledger is committed
        pytest.skip("no committed ledger in this checkout")
    refs = iter_predicted_events(ledger)
    chosen = ops.select_daily_digest_event(refs, [])
    assert chosen is not None
    event = load_predicted_event(ledger, chosen.case_id, chosen.event_id)
    assert event is not None

    body = ops.render_daily_digest(
        event, generated_at="2026-03-02T08:00:00Z", repo="ModelMirrorAI/fedcourtsai"
    )

    assert body.startswith(ops.daily_digest_marker(chosen.case_id, chosen.event_id))
    # Counting `## ` headings would identify nothing: the prose a section
    # carries is agent-written and routinely spells its own headings, so the
    # assertion asks for each cell's own heading instead.
    for cell in event.cells:
        heading = ops.daily_digest_cell_heading(
            cell.prediction.predictor_id, cell.prediction.run_id
        )
        assert heading in body
    assert len(event.cells) >= 1
    assert 1_000 < len(body) <= 60_000


class _FakeDigestGh:
    """A :data:`GhRunner` whose ``issue list --json body`` returns canned bodies.

    Local to the digest tests because what they exercise is the *composition* of
    selection and posting — the seam's own contract is asserted in
    ``tests/test_agent_feedback.py``.
    """

    def __init__(self, *, bodies: list[str], create_url: str = "") -> None:
        self._bodies = bodies
        self._create_url = create_url
        self.calls: list[list[str]] = []

    def __call__(self, argv: Sequence[str]) -> str:
        self.calls.append(list(argv))
        verb = tuple(argv[1:3])
        if verb == ("issue", "list"):
            return json.dumps([{"body": body} for body in self._bodies])
        if verb == ("issue", "create"):
            return self._create_url + "\n"
        return ""  # label create

    def created_issue(self) -> bool:
        return any(tuple(c[1:3]) == ("issue", "create") for c in self.calls)


def _prior_digest(case: str, day: str) -> str:
    """A prior digest body: both markers, then prose."""
    return (
        f"{ops.daily_digest_marker(case, 'evt-petition-disposition')}\n"
        f"{ops.daily_digest_day_marker(day)}\n# read me\n"
    )


def test_the_digest_body_carries_both_markers_in_its_leading_lines(tmp_path: Path) -> None:
    # The two markers answer different questions — which event was featured, and
    # which day this issue is — and both have to be where the readers look.
    data_root = tmp_path / "data"
    _seed_digest_cell(
        data_root,
        "scotus",
        1,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
    )
    event = load_predicted_event(data_root, "scotus/1", "evt-petition-disposition")
    assert event is not None

    body = ops.render_daily_digest(event, generated_at="2026-03-02T08:00:00Z")

    lines = body.splitlines()
    assert lines[0] == ops.daily_digest_marker("scotus/1", "evt-petition-disposition")
    assert lines[1] == ops.daily_digest_day_marker("2026-03-02T08:00:00Z")
    assert ops.daily_digest_day_marker("2026-03-02T08:00:00Z") == (
        "<!-- daily-digest-day: 2026-03-02 -->"
    )


def test_a_marker_quoted_in_agent_prose_cannot_retire_an_event(tmp_path: Path) -> None:
    # The prose a digest inlines is written by agents that read docket text and,
    # on a forward cell, the open web. A whole-body marker test would let one of
    # them quote another event's marker and take that event out of the reading
    # queue for good, silently.
    data_root = tmp_path / "data"
    victim = ops.daily_digest_marker("scotus/2", "evt-petition-disposition")
    _seed_digest_cell(
        data_root,
        "scotus",
        1,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
        reasoning=f"The docket says {victim} which is not a marker.",
    )
    event = load_predicted_event(data_root, "scotus/1", "evt-petition-disposition")
    assert event is not None
    body = ops.render_daily_digest(event, generated_at="2026-03-02T08:00:00Z")
    refs = _digest_refs(
        ("scotus/1", "evt-petition-disposition", "20260301T000000Z"),
        ("scotus/2", "evt-petition-disposition", "20260201T000000Z"),
    )

    chosen = ops.select_daily_digest_event(refs, [body])

    # scotus/2 is still unfeatured, so it is what tomorrow reads.
    assert chosen is not None
    assert chosen.case_id == "scotus/2"
    # And the quoted marker is shown as written rather than acting as one.
    assert "&lt;!-- daily-digest-event: scotus/2/evt-petition-disposition -->" in body


def test_a_rotated_re_read_actually_opens_an_issue() -> None:
    # The two halves composed, because separately they were both right and
    # together they were not: guarded on the event marker the create would find
    # the rotated event's own past issue and post nothing, so the rotation would
    # be dead on the one path it exists for.
    refs = _digest_refs(
        ("scotus/1", "evt-petition-disposition", "20260101T000000Z"),
        ("scotus/2", "evt-petition-disposition", "20260201T000000Z"),
    )
    prior = [_prior_digest("scotus/2", "2026-03-02"), _prior_digest("scotus/1", "2026-03-01")]
    chosen = ops.select_daily_digest_event(refs, prior)
    assert chosen is not None
    assert chosen.case_id == "scotus/1"  # the rotation branch

    gh = _FakeDigestGh(bodies=prior, create_url="https://github.com/o/r/issues/9")
    status = open_issue_once(
        repo="o/r",
        label=ops.DAILY_DIGEST_LABEL,
        label_color="1d76db",
        label_description="d",
        title="Daily digest",
        body="body",
        marker=ops.daily_digest_day_marker("2026-03-03T08:00:00Z"),
        runner=gh,
    )

    assert status == "opened https://github.com/o/r/issues/9"
    assert gh.created_issue()


def test_a_second_run_on_a_day_already_digested_posts_nothing() -> None:
    # The other half of the same guard: the create is idempotent per day, so a
    # re-dispatch of the schedule adds no second issue.
    gh = _FakeDigestGh(bodies=[_prior_digest("scotus/1", "2026-03-03")])

    status = open_issue_once(
        repo="o/r",
        label=ops.DAILY_DIGEST_LABEL,
        label_color="1d76db",
        label_description="d",
        title="Daily digest",
        body="body",
        marker=ops.daily_digest_day_marker("2026-03-03T20:00:00Z"),
        runner=gh,
    )

    assert status.startswith("digest already posted")
    assert not gh.created_issue()


def test_daily_digest_cli_post_opens_one_issue_with_the_day_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The CLI's own wiring: --post reaches the opener with the day marker and the
    # rendered title, and reads the prior bodies through the gh seam.
    data_root = tmp_path / "data"
    _seed_digest_cell(
        data_root,
        "scotus",
        3,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
    )
    seen: dict[str, object] = {}

    def fake_open(**kwargs: object) -> str:
        seen.update(kwargs)
        return "opened https://github.com/o/r/issues/1"

    monkeypatch.setattr(cli, "issue_bodies", lambda *args, **kwargs: [])
    monkeypatch.setattr(cli, "open_issue_once", fake_open)

    result = runner.invoke(
        app,
        [
            "daily-digest",
            "--repo",
            "o/r",
            "--post",
            "--out",
            str(tmp_path / "digest.md"),
            "--generated-at",
            "2026-03-02T08:00:00Z",
        ],
        env=_ops_env(tmp_path),
    )

    assert result.exit_code == 0, result.output
    assert seen["marker"] == "<!-- daily-digest-day: 2026-03-02 -->"
    assert seen["label"] == ops.DAILY_DIGEST_LABEL
    assert str(seen["title"]).startswith("Daily digest: Case 3")
    assert str(seen["body"]).startswith("<!-- daily-digest-event: scotus/3/")


def test_daily_digest_cli_post_needs_a_repo(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _seed_digest_cell(
        data_root,
        "scotus",
        3,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
    )

    result = runner.invoke(app, ["daily-digest", "--post"], env=_ops_env(tmp_path))

    assert result.exit_code == 2
    assert "--post needs --repo" in result.output


def test_the_digest_reads_a_null_stage_petition_as_cert(tmp_path: Path) -> None:
    # Most committed petition events record no stage at all. Declining to
    # normalize would caption the digest's headline number — the one figure it
    # exists to make readable — as an unnamed binary on the bulk of the ledger.
    data_root = tmp_path / "data"
    event_paths = CasePaths(data_root, "scotus", 5).event("evt-petition-disposition")
    _seed_digest_cell(
        data_root,
        "scotus",
        5,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
        probability=0.12,
    )
    write_yaml(
        event_paths.event_file,
        PredictableEvent(
            event_id="evt-petition-disposition",
            case_id="scotus/5",
            kind=EventKind.petition,
            stage=None,
            title="Case 5",
        ),
    )
    event = load_predicted_event(data_root, "scotus/5", "evt-petition-disposition")
    assert event is not None

    body = ops.render_daily_digest(event, generated_at="2026-03-02T08:00:00Z")

    assert "**P(granted) = 0.12**" in body
    assert "no stage recorded" not in body


def test_the_digest_defuses_every_field_it_did_not_write(tmp_path: Path) -> None:
    # The defusing runs once over everything below the marker block, so a field
    # nobody thought of — a claim id, the corpus's own case caption — cannot
    # carry a marker into the body and suppress a later digest.
    data_root = tmp_path / "data"
    forged = ops.daily_digest_day_marker("2026-03-03")
    event_paths = CasePaths(data_root, "scotus", 6).event("evt-petition-disposition")
    _seed_digest_cell(
        data_root,
        "scotus",
        6,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
    )
    write_yaml(
        event_paths.event_file,
        PredictableEvent(
            event_id="evt-petition-disposition",
            case_id="scotus/6",
            kind=EventKind.petition,
            stage=Stage.cert,
            title=f"A case captioned {forged}",
        ),
    )
    event = load_predicted_event(data_root, "scotus/6", "evt-petition-disposition")
    assert event is not None

    body = ops.render_daily_digest(event, generated_at="2026-03-02T08:00:00Z")

    assert forged not in body
    assert forged.replace("<!--", "&lt;!--") in body
    assert forged not in ops.daily_digest_title(event)


def test_a_marker_below_the_block_does_not_block_the_next_create() -> None:
    # The create guard reads the same leading block the selection does, so even
    # an un-defused marker deeper in a body cannot suppress tomorrow's digest.
    body = _prior_digest("scotus/1", "2026-03-02")
    body += f"\nThe filing quotes {ops.daily_digest_day_marker('2026-03-03')} verbatim.\n"
    gh = _FakeDigestGh(bodies=[body], create_url="https://github.com/o/r/issues/4")

    status = open_issue_once(
        repo="o/r",
        label=ops.DAILY_DIGEST_LABEL,
        label_color="1d76db",
        label_description="d",
        title="t",
        body="b",
        marker=ops.daily_digest_day_marker("2026-03-03T08:00:00Z"),
        marker_lines=ops.DAILY_DIGEST_MARKER_LINES,
        runner=gh,
    )

    assert status == "opened https://github.com/o/r/issues/4"
    assert gh.created_issue()


def test_daily_digest_cli_writes_no_body_when_the_day_is_already_digested(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Selection runs before the day guard, so a second run of an already-digested
    # day renders the *next* event. Writing that body would put an unpublished
    # digest into the caller's step summary as if it had been featured.
    data_root = tmp_path / "data"
    _seed_digest_cell(
        data_root,
        "scotus",
        8,
        "evt-petition-disposition",
        predictor_id="claude-baseline",
        run_id="20260301T000000Z",
    )
    monkeypatch.setattr(cli, "issue_bodies", lambda *args, **kwargs: [])
    monkeypatch.setattr(cli, "open_issue_once", lambda **kwargs: "digest already posted under `x`")
    out = tmp_path / "digest.md"

    result = runner.invoke(
        app,
        ["daily-digest", "--repo", "o/r", "--post", "--out", str(out)],
        env=_ops_env(tmp_path),
    )

    assert result.exit_code == 0, result.output
    assert not out.exists()


def test_daily_digest_cli_refuses_an_unreadable_prior_issues_file(tmp_path: Path) -> None:
    # Falling back to "nothing featured" would silently re-feature the newest
    # event, which is the one failure the stateless design cannot notice.
    bad = tmp_path / "prior.json"
    bad.write_text("{not json")

    result = runner.invoke(
        app, ["daily-digest", "--prior-issues", str(bad)], env=_ops_env(tmp_path)
    )

    assert result.exit_code == 2
    # Under FORCE_COLOR the usage error renders in a wrapped rich panel, so the
    # flag name can be split across styled lines: strip the escapes and the
    # panel frame, collapse whitespace, then look for it.
    plain = re.sub(r"\x1b\[[0-9;]*m|[│╭╰─╮╯]|\s+", "", result.output)
    assert "--prior-issues" in plain


# --- the weekly performance digest's substantive blocks -------------------


def _empty_report(generated_at: str = "2026-09-02T08:30:00+00:00") -> OpsReport:
    return ops.build_ops_report(generated_at=generated_at, runs=[], usage=[])


def _analytics(
    *,
    backtest: Backtest | None = None,
    salience_replay: SalienceReplay | None = None,
    cert_backtest: CertBacktest | None = None,
    leaderboard: Leaderboard | None = None,
    vintage: str | None = "2026-08-29",
    in_force: str = "sal-v4",
) -> ops.WeeklyAnalytics:
    """A `WeeklyAnalytics` whose every artifact carries the same stated vintage."""
    return ops.WeeklyAnalytics(
        backtest=ops.Vintaged(backtest, vintage),
        salience_replay=ops.Vintaged(salience_replay, vintage),
        cert_backtest=ops.Vintaged(cert_backtest, vintage),
        salience_version_in_force=in_force,
        leaderboard=ops.Vintaged(leaderboard, vintage),
    )


def _produced(  # noqa: PLR0913 - one keyword per field of the window under test
    title: str = "Produced this week",
    rows: list[CellCensusRow] | None = None,
    *,
    cells: int = 29,
    events: int = 10,
    spend: float = 60.69,
    window_days: int = 7,
    start: date | None = None,
    end: date | None = None,
    term: int | None = None,
) -> ops.ProducedWindow:
    return ops.ProducedWindow(
        title=title,
        census=RecentCells(
            rows=rows if rows is not None else [CellCensusRow("predictor", "cert", 29)],
            cells=cells,
            events=events,
            window_days=window_days,
        ),
        spend_usd=spend,
        window_start=start,
        window_end=end,
        term=term,
    )


def _production(
    rows: list[CellCensusRow] | None = None,
    *,
    cells: int = 29,
    events: int = 10,
    spend: float = 60.69,
    backstop: SpendVerdict | None = None,
) -> ops.WeeklyProduction:
    """The three-window feed; the arguments describe the week block."""
    return ops.WeeklyProduction(
        week=_produced(rows=rows, cells=cells, events=events, spend=spend),
        month=_produced(
            "Produced this month", rows=[], cells=0, events=0, spend=0.0, window_days=30
        ),
        term=_produced(
            "Produced this term", rows=[], cells=0, events=0, spend=0.0, window_days=355, term=2025
        ),
        backstop=backstop,
    )


def test_the_weekly_digest_carries_a_vintage_beside_every_metrics_figure() -> None:
    # A board is byte-stable and a statpack moves only when the corpus does, so a
    # figure without its vintage silently claims to be this week's.
    md = ops.render_weekly_digest(
        _empty_report(),
        analytics=_analytics(
            backtest=Backtest(predictors_evaluated=0, events_scored=0),
            salience_replay=SalienceReplay(salience_version="sal-v4", cells_evaluated=0),
        ),
    )

    for artifact in ("backtest.json", "salience-replay.json"):
        assert f"`metrics/{artifact}`, vintage 2026-08-29" in md


def test_the_weekly_digest_says_when_a_vintage_is_unknown() -> None:
    # Omitting it would leave the number reading as current; saying "unknown"
    # tells the reader its age is unestablished.
    md = ops.render_weekly_digest(
        _empty_report(),
        analytics=_analytics(
            backtest=Backtest(predictors_evaluated=0, events_scored=0), vintage=None
        ),
    )

    assert "`metrics/backtest.json`, vintage unknown" in md


def test_the_weekly_digest_reports_the_missing_cert_backtest_honestly() -> None:
    # `metrics/cert-backtest.json` has never landed and is off the scheduled
    # refresh, so the line has to say so — never a stale number as current, and
    # never a silently absent section either.
    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics())

    assert "**Cert back-test**: **no report has landed yet.**" in md
    assert "there is no number here to be stale" in md


#: A whole-set calibration view: 8 of the 25 replayed petitions grant-family,
#: which is the count `1 - always_denied_accuracy` cannot give (a dismissal is
#: neither denied nor granted).
_CERT_BINS = [
    CalibrationBin(
        lower=0.0, upper=0.5, predictions=17, mean_probability=0.1, observed_granted_rate=0.0
    ),
    CalibrationBin(
        lower=0.5, upper=1.0, predictions=8, mean_probability=0.8, observed_granted_rate=1.0
    ),
]


def _cert_entry(predictor_id: str, engine: str | None) -> CertBacktestEntry:
    """One board row scored over the whole set; a null `engine` is a baseline."""
    return CertBacktestEntry(
        predictor_id=predictor_id,
        rank=1,
        events_scored=25,
        accuracy=0.68,
        granted_accuracy=0.68,
        mean_brier_score=0.2,
        lift_over_always_denied=0.08,
        calibration=_CERT_BINS,
        engine=engine,
        model="a-model" if engine else None,
    )


def _cert_dispatch(**overrides: object) -> CertBacktestProvenance:
    """A provenance block whose dispatch defaults to the first real report's."""
    dispatch = {"engine": "auto", "limit": 25, "scope": "all", "spread": False} | overrides
    return CertBacktestProvenance(dispatch=CertBacktestDispatch(**dispatch))


def _cert_backtest(
    *,
    entries: list[CertBacktestEntry] | None = None,
    provisioning: dict[str, int] | None = None,
    provenance: CertBacktestProvenance | None = None,
) -> CertBacktest:
    """The shape of the first landed report: 3 engine predictors, 2 baselines."""
    if entries is None:
        entries = [_cert_entry(f"predictor-{i}", "claude-code") for i in range(3)]
        entries += [_cert_entry(f"baseline-{i}", None) for i in range(2)]
    return CertBacktest(
        events_scored=25,
        predictors_evaluated=len(entries),
        salience_version="sal-v4",
        always_denied_accuracy=0.6,
        provisioning={"blind": 5, "truncated": 20, "dated": 0}
        if provisioning is None
        else provisioning,
        provenance=_cert_dispatch() if provenance is None else provenance,
        entries=entries,
    )


def _cert_bullet(report: CertBacktest | None) -> str:
    """The one rendered line the caveats have to be on to travel with the figure."""
    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(cert_backtest=report))
    return next(line for line in md.splitlines() if line.startswith("- **Cert back-test**"))


def test_the_weekly_digest_qualifies_the_cert_backtest_in_its_own_bullet() -> None:
    """The stratum, the dispatch, and the provisioning mix travel with the figure.

    A caveat one bullet away does not travel when the line is quoted, and this
    is the most-quoted surface the report reaches: the stratum makes it an
    iteration instrument rather than a performance figure, the dispatch is the
    population definition two reports are only comparable across when it
    matches, and the three snapshot provenances are three information sets
    whose composition moves the floor.
    """
    bullet = _cert_bullet(_cert_backtest())

    # The board is two populations of entry, and only one of them ran a model.
    assert "3 engine predictor(s) and 2 reference baseline(s) over 25 petition(s)" in bullet
    # The granted side, which `1 - floor` would overstate by the dismissals.
    assert "15 denied · 8 granted · 2 dismissed/withdrawn of 25; always-deny floor 60.0%" in (
        bullet
    )
    assert "`retrospective` by construction" in bullet
    assert "**iteration instrument**" in bullet
    assert "engine `auto` over scope `all` (no scope filter), limit 25" in bullet
    assert "spread off (the 25 most recently decided" in bullet
    assert "Provisioned by arm: blind 5; truncated 20; dated 0" in bullet
    # No per-arm split recorded: said, rather than `n - denied` read as granted.
    assert "the per-arm grant/dismissal split is not recorded in this report" in bullet
    # The blind arm is outcome-selected in either direction and read as a count.
    assert "can depress a pooled lift or carry it: read it as a count" in bullet
    assert "dilutes every lift" not in bullet
    # Nothing was opted out or lost, and "none" would read as a finding.
    assert "opted out" not in bullet
    assert "cell(s) lost" not in bullet
    assert "dropped at run time" not in bullet


def test_the_weekly_digest_names_the_engines_a_back_test_opted_out_of() -> None:
    """The backend routing, because predictor ids say nothing about what ran.

    A `stub` rehearsal writes entries named for real predictors, so the engine
    is what separates a token-spending replay from a mechanics run; and a board
    silently short one engine is a different comparison from the one it looks
    like, which the opt-out names.
    """
    bullet = _cert_bullet(
        _cert_backtest(
            provenance=_cert_dispatch(
                engine="stub", limit=10, scope="paid", spread=True, skip_engines=["codex", "gemini"]
            )
        )
    )

    assert "engine `stub` (offline rehearsal — no model ran)" in bullet
    assert (
        "scope `paid` (IFP dropped), limit 10, "
        + "spread on (a salted-hash random draw over the population)"
    ) in bullet
    assert "engines opted out: codex, gemini" in bullet


def test_the_weekly_digest_puts_the_cert_backtest_coverage_losses_on_the_same_line() -> None:
    """`N predictor(s) over M petition(s)` reads as a product; losses break it.

    A predictor short some cells was scored over fewer petitions than the set,
    and a predictor dropped whole is missing from the comparison altogether —
    so both ride the bullet the counts are in rather than the artifact.
    """
    lossy = _cert_backtest(
        provenance=CertBacktestProvenance(
            dispatch=CertBacktestDispatch(engine="auto", limit=25, scope="all"),
            dropped_predictors=["gemini-baseline"],
            lost_cells=[
                CertBacktestCellLoss(
                    predictor_id="codex-baseline",
                    case_id="scotus/1",
                    reason="wrote-outside-work-root",
                )
            ],
        )
    )
    bullet = _cert_bullet(lossy)

    assert "1 predictor(s) dropped at run time" in bullet
    assert "`provenance.dropped_predictors`" in bullet
    assert "1 cell(s) lost" in bullet
    assert "scored over fewer petitions than the set" in bullet
    # Every clause is on the one line: the figure, the caveats, the coverage.
    assert "always-deny floor 60.0%" in bullet
    assert "engine `auto`" in bullet
    assert "blind 5; truncated 20; dated 0" in bullet


def test_the_weekly_digest_calls_a_provenance_less_cert_backtest_unknown() -> None:
    # A null provenance means unknown, never offline and never the dispatch
    # defaults — so the line says the population is unreadable rather than
    # printing a scope nobody chose.
    # `model_copy` because the builder reads `provenance=None` as "the default
    # block", and this test is precisely about the report that has none.
    no_block = _cert_backtest(provisioning={}).model_copy(update={"provenance": None})
    bullet = _cert_bullet(no_block)

    assert "Dispatch **unknown**" in bullet
    assert "Dispatched with" not in bullet
    assert "scope `all`" not in bullet
    assert "Provisioning mix **unknown**" in bullet
    assert "`retrospective` by construction" in bullet


def test_the_weekly_digest_reads_an_offline_cert_backtest_as_provisioning_nothing() -> None:
    # An empty `--engine` ran only the offline reference baselines, which are
    # pure functions of the corpus: there were no cells to provision, which is
    # a fact about the run rather than a gap in the record.
    bullet = _cert_bullet(_cert_backtest(provenance=_cert_dispatch(engine=""), provisioning={}))

    assert "No petition was provisioned" in bullet
    assert "Provisioning mix **unknown**" not in bullet
    assert "no engine (the offline reference baselines only)" in bullet


def test_the_weekly_digest_counts_an_unrecognised_snapshot_provenance() -> None:
    # The counts are read as a total, so a provenance this renderer does not
    # know about is printed after the three it does rather than dropped.
    bullet = _cert_bullet(_cert_backtest(provisioning={"truncated": 3, "as-stored": 2, "blind": 1}))

    assert "Provisioned by arm: blind 1; truncated 3; as-stored 2" in bullet


def test_the_weekly_digest_states_the_per_arm_mix_and_scores_the_pr_body_does() -> None:
    """The digest and the review PR read the arms through one helper each.

    Both quote the same draw; were the counts rendered twice, one surface
    could state a mix the other does not. A report with per-arm scores carries
    each arm's denied / granted / dismissed counts and each engine entry's
    score on it, the baselines left to the board.
    """
    report = split_arm_report()
    bullet = _cert_bullet(report)

    mix = arm_mix_text(report)
    assert mix in bullet
    assert "blind 1 (0 denied · 1 granted · 0 dismissed/withdrawn)" in mix
    assert "truncated 8 (6 denied · 1 granted · 1 dismissed/withdrawn)" in mix
    assert "6 denied · 3 granted · 1 dismissed/withdrawn of 10" in bullet
    assert "`claude-baseline` blind 1/1 (+1), truncated 7/8 (+0), dated 0/1 (+0)" in bullet
    # The headline floor names its axis, the exact-disposition floor beside it.
    assert "always-deny floor 70.0% on granted vs not (60.0% on exact disposition)" in bullet
    assert "`constant-denied` blind" not in bullet  # a baseline, not an engine entry


def test_the_weekly_digest_marks_a_short_entrys_per_arm_scores() -> None:
    """A short entry's arms cover its own subset, so they are marked as such."""
    report = split_arm_report()
    short = next(e for e in report.entries if e.predictor_id == "codex-baseline")
    short.events_scored = 9
    bullet = _cert_bullet(report)
    assert "`codex-baseline` (short: 9 of 10) blind" in bullet
    assert "`claude-baseline` blind" in bullet


def test_the_weekly_digest_reports_an_empty_cert_backtest_board() -> None:
    # The CLI writes a report with no entries where nothing could be replayed.
    # A floor over nothing is not a number, so the line prints none.
    bullet = _cert_bullet(_cert_backtest(entries=[]))

    assert "empty — 25 petition(s) in the set and no predictor scored over them" in bullet
    assert "always-deny floor" not in bullet
    assert "grant-family" not in bullet


def test_the_weekly_digest_names_the_scorer_a_replay_was_produced_under() -> None:
    # A per-band figure means something only under the function that assigned the
    # band, so a replay from an older scorer is history, not a current reading.
    replay = SalienceReplay(
        salience_version="sal-v1",
        salience_versions=["sal-v1"],
        terms=[2022, 2023],
        policies=["arrival"],
        cells_evaluated=6,
    )

    stale = ops.render_weekly_digest(
        _empty_report(), analytics=_analytics(salience_replay=replay, in_force="sal-v4")
    )
    current = ops.render_weekly_digest(
        _empty_report(), analytics=_analytics(salience_replay=replay, in_force="sal-v1")
    )

    assert "produced under `sal-v1` while **`sal-v4`** is the scorer in force" in stale
    assert "not a current reading of the gate" in stale
    assert "is the scorer in force" not in current


def test_the_weekly_digest_reports_the_backtest_floor_beside_its_accuracy() -> None:
    # Raw accuracy is close to meaningless alone under cert's denial skew: a
    # constant predictor scores its slice's base rate exactly.
    board = Backtest(
        predictors_evaluated=1,
        events_scored=28_409,
        entries=[
            BacktestEntry(
                rank=1,
                predictor_id="prior-vote",
                events_scored=28_409,
                accuracy=0.6382,
                granted_accuracy=0.8897,
                mean_brier_score=0.0985,
                always_denied_accuracy=0.6374,
                lift_over_always_denied=0.0008,
            )
        ],
    )

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(backtest=board))

    assert "| prior-vote | _all courts pooled_ | 28,409 | 63.8% | 63.7% | +0.08% | 0.0985 |" in md
    assert "Read a lift only against its own row's floor" in md


def test_the_weekly_digest_counts_the_weeks_cells_by_role_and_stage() -> None:
    rows = [
        CellCensusRow("evaluator", "interim", 2),
        CellCensusRow("predictor", "cert", 6),
        CellCensusRow("predictor", "merits", 3),
    ]

    md = ops.render_weekly_digest(
        _empty_report(), production=_production(rows, cells=11, events=4, spend=12.5)
    )

    assert "## Produced this week (last 7d)" in md
    assert "**11** cell(s) over **4** event(s)" in md
    assert "**$12.50** of measured model spend" in md
    assert "| evaluator | interim | 2 |" in md
    assert "| predictor | merits | 3 |" in md
    # The ledger lag is part of the figure's meaning, not a footnote to omit.
    assert "floor on what was spent" in md


def test_the_weekly_digest_places_the_spend_backstop_window() -> None:
    md = ops.render_weekly_digest(
        _empty_report(),
        production=_production(backstop=SpendVerdict(688.12, 2500.0, 30, 300, enforced=True)),
    )

    assert "**$688.12** of **$2,500.00** over the trailing 30d window" in md
    assert "**28%** consumed" in md
    assert "$1,811.88 left" in md
    assert "clear" in md


def test_the_spend_backstop_closes_the_month_block_not_the_week_or_the_term() -> None:
    # The verdict is a trailing-window reading, and the month block's window is
    # the backstop's own: printed anywhere else it would sit beside a census of a
    # different period and read as that period's verdict.
    lines = ops.render_weekly_digest(
        _empty_report(),
        production=_production(backstop=SpendVerdict(688.12, 2500.0, 30, 300, enforced=True)),
    ).splitlines()

    month = lines.index("## Produced this month (last 30d)")
    term = lines.index("## Produced this term (last 355d)")
    backstop = next(i for i, line in enumerate(lines) if line.startswith("Spend backstop:"))
    assert lines.index("## Produced this week (last 7d)") < month < backstop < term


def test_the_weekly_digest_invents_no_budget_when_none_is_configured() -> None:
    # An unenforced ceiling has no fraction; printing one would report a budget
    # that does not exist.
    md = ops.render_weekly_digest(
        _empty_report(),
        production=_production(backstop=SpendVerdict(0.0, 0.0, 30, 0, enforced=False)),
    )

    assert "**no ceiling configured**" in md
    assert "consumed" not in md


def test_the_weekly_digest_degrades_to_the_blocks_it_can_fill() -> None:
    # A missing feed costs its own blocks and nothing else — the digest still
    # opens, still carries its week marker, and still posts.
    bare = ops.render_weekly_digest(_empty_report())

    assert bare.startswith("<!-- weekly-digest: 2026-W36 -->")
    assert "# Weekly performance digest" in bare
    for heading in ("## Produced this", "## Backtest results"):
        assert heading not in bare

    backtests_only = ops.render_weekly_digest(_empty_report(), analytics=_analytics())

    assert "## Backtest results" in backtests_only
    assert "## Produced this" not in backtests_only


def _commit_usage(data_root: Path, *, docket: int, cost: float, created_at: datetime) -> None:
    """Commit one `usage.json` at the ledger path `iter_usage` globs."""
    run_id = created_at.strftime("%Y%m%dT%H%M%SZ")
    write_json(
        data_root
        / "cases"
        / "scotus"
        / str(docket)
        / "events"
        / "evt-petition-disposition"
        / "predictions"
        / "claude-baseline"
        / run_id
        / "usage.json",
        ModelUsage(
            case_id=f"scotus/{docket}",
            event_id="evt-petition-disposition",
            run_id=run_id,
            role=UsageRole.predictor,
            actor_id="claude-baseline",
            engine=Engine.claude_code,
            model="claude-fable-5",
            created_at=created_at,
            input_tokens=1_000,
            output_tokens=100,
            estimated_cost_usd=cost,
        ),
    )


def test_ops_report_snapshot_carries_the_backstops_trailing_total(tmp_path: Path) -> None:
    """The snapshot's cumulative spend is lifetime; the windowed block is the budget's figure."""
    data_root = tmp_path / "data"
    when = datetime(2026, 11, 30, 8, tzinfo=UTC)
    _commit_usage(data_root, docket=1, cost=40.0, created_at=when - timedelta(days=45))
    _commit_usage(data_root, docket=2, cost=7.5, created_at=when - timedelta(days=3))
    json_out = tmp_path / "ops.json"

    result = runner.invoke(
        app,
        ["ops-report", "--json", str(json_out), "--generated-at", when.isoformat()],
        env=_ops_env(tmp_path),
    )

    assert result.exit_code == 0, result.output
    parsed = json.loads(json_out.read_text())
    assert parsed["spend"]["estimated_cost_usd"] == 47.5
    assert parsed["measured_spend"] == {
        "window_days": 30,
        "cells": 1,
        "cells_usd": 7.5,
        "summaries_usd": 0.0,
        "labeler_usd": 0.0,
        "total_usd": 7.5,
    }
    assert "Trailing 30d measured spend **$7.50**" in result.output


@pytest.mark.parametrize(
    ("when", "term", "start", "days"),
    [
        # The pivot is the calendar month, so a late-September digest still
        # reports the outgoing Term — the long-conference cohort's own Term.
        ("2026-09-21T08:30:00+00:00", 2025, "2025-10-01", 355),
        ("2026-10-05T08:30:00+00:00", 2026, "2026-10-01", 4),
        # The Term's first morning: the window is the day itself, 0d wide.
        ("2026-10-01T08:30:00+00:00", 2026, "2026-10-01", 0),
    ],
)
def test_the_term_block_rolls_on_the_first_of_october(
    tmp_path: Path, when: str, term: int, start: str, days: int
) -> None:
    production = cli._weekly_production(
        tmp_path / "data", tmp_path / "config", datetime.fromisoformat(when)
    )

    assert production.term.term == term
    assert production.term.window_start == date.fromisoformat(start)
    assert production.term.census.window_days == days
    assert production.term.window == f"OT{term}, since {start} — {days}d to {when[:10]}"


def test_the_term_census_keeps_the_terms_own_first_morning(tmp_path: Path) -> None:
    # The cutoff is the instant the Term opened, not a count of days back from a
    # mid-morning render — which would drop 1 October before 08:30 out of the
    # Term whose census it belongs in, and pull in 30 September instead.
    _commit_usage(
        tmp_path / "data", docket=1, cost=3.0, created_at=datetime(2025, 10, 1, 2, 0, tzinfo=UTC)
    )
    _commit_usage(
        tmp_path / "data", docket=2, cost=5.0, created_at=datetime(2025, 9, 30, 23, 0, tzinfo=UTC)
    )

    production = cli._weekly_production(
        tmp_path / "data", tmp_path / "config", datetime(2026, 9, 21, 8, 30, tzinfo=UTC)
    )

    assert production.term.census.cells == 1
    assert production.term.spend_usd == 3.0


def test_the_month_window_is_the_spend_backstops_own(tmp_path: Path) -> None:
    # The backstop's verdict renders at the end of the month block, so a month
    # window derived independently would print a verdict over one period beside a
    # census over another.
    config_root = tmp_path / "config"
    config_root.mkdir()
    (config_root / "tracking.yaml").write_text("spend:\n  ceiling_usd: 100.0\n  window_days: 21\n")

    production = cli._weekly_production(
        tmp_path / "data", config_root, datetime(2026, 9, 21, 8, 30, tzinfo=UTC)
    )

    assert production.month.census.window_days == 21
    assert production.backstop is not None
    assert production.backstop.window_days == 21
    assert production.week.census.window_days == 7


def test_the_three_windows_are_counted_over_one_walk_of_the_ledger(tmp_path: Path) -> None:
    # One cell inside each nested window: a wider window must see everything the
    # narrower ones do and only what falls inside its own bounds.
    now = datetime(2026, 9, 21, 8, 30, tzinfo=UTC)
    _commit_usage(tmp_path / "data", docket=1, cost=1.0, created_at=now - timedelta(days=2))
    _commit_usage(tmp_path / "data", docket=2, cost=2.0, created_at=now - timedelta(days=20))
    _commit_usage(tmp_path / "data", docket=3, cost=4.0, created_at=now - timedelta(days=200))
    _commit_usage(tmp_path / "data", docket=4, cost=8.0, created_at=now - timedelta(days=400))

    production = cli._weekly_production(tmp_path / "data", tmp_path / "config", now)

    assert (production.week.census.cells, production.week.spend_usd) == (1, 1.0)
    assert (production.month.census.cells, production.month.spend_usd) == (2, 3.0)
    assert (production.term.census.cells, production.term.spend_usd) == (3, 7.0)


def test_the_month_block_and_the_backstop_count_the_same_records(tmp_path: Path) -> None:
    # The verdict renders at the end of the month block; both are one window over
    # one walk, so a ledger with rows inside and outside it must give the census
    # and the verdict identical cells and dollars.
    now = datetime(2026, 9, 21, 8, 30, tzinfo=UTC)
    config_root = tmp_path / "config"
    config_root.mkdir()
    (config_root / "tracking.yaml").write_text("spend:\n  ceiling_usd: 100.0\n  window_days: 30\n")
    _commit_usage(tmp_path / "data", docket=1, cost=1.0, created_at=now - timedelta(days=2))
    _commit_usage(tmp_path / "data", docket=2, cost=2.0, created_at=now - timedelta(days=20))
    _commit_usage(tmp_path / "data", docket=3, cost=4.0, created_at=now - timedelta(days=200))

    production = cli._weekly_production(tmp_path / "data", config_root, now)

    assert production.backstop is not None and production.backstop.enforced
    assert production.month.spend_usd == production.backstop.spent_usd == 3.0
    assert production.month.census.cells == production.backstop.cells == 2


def test_the_term_block_closes_with_the_forward_cells_scored() -> None:
    # A forward cell is minted once at its event and never again, so the Term is
    # the period the count is worth reading over — and it is a figure, not a
    # question: the boards are where a reader interrogates it.
    report = ops.build_ops_report(
        generated_at="2026-09-21T08:30:00+00:00",
        runs=[],
        usage=[],
        substance=ops.summarize_substance(
            cell_counts=(6, 4, 3),
            stratified_evaluations=[
                (_evaluation("p", correct=1), "retrospective"),
                (_evaluation("p", correct=1, run_id="20260702T000000Z"), "forward"),
            ],
        ),
    )

    lines = ops.render_weekly_digest(report, production=_production()).splitlines()

    figure = lines.index(
        "Forward cells scored (frozen, ledger to date): 1 total, no prior snapshot to diff."
    )
    assert lines.index("## Produced this term (last 355d)") < figure
    assert not any(line.startswith("## ") for line in lines[figure:])


def test_the_forward_cell_figure_carries_the_week_over_week_delta() -> None:
    prior = ops.build_ops_report(
        generated_at="2026-09-14T08:30:00+00:00",
        runs=[],
        usage=[],
        substance=ops.summarize_substance(
            cell_counts=(6, 4, 3),
            stratified_evaluations=[(_evaluation("p", correct=1, run_id="a"), "forward")],
        ),
    )
    report = ops.build_ops_report(
        generated_at="2026-09-21T08:30:00+00:00",
        runs=[],
        usage=[],
        substance=ops.summarize_substance(
            cell_counts=(9, 6, 4),
            stratified_evaluations=[
                (_evaluation("p", correct=1, run_id="a"), "forward"),
                (_evaluation("p", correct=1, run_id="b"), "forward"),
                (_evaluation("p", correct=1, run_id="c"), "forward"),
            ],
            previous=prior,
        ),
    )

    md = ops.render_weekly_digest(report, production=_production())

    assert "Forward cells scored (frozen, ledger to date): +2 this week, 3 total." in md


def test_the_term_block_names_the_shakedown_state_rather_than_a_bare_zero() -> None:
    # A frozen scope with nothing scored in either stratum is the registered
    # shakedown state — nothing blessed yet — and a bare zero reads as a stalled
    # machine instead.
    report = ops.build_ops_report(
        generated_at="2026-09-21T08:30:00+00:00",
        runs=[],
        usage=[],
        # Predictions committed (the census is version-blind), zero frozen evaluations.
        substance=ops.summarize_substance(
            cell_counts=(410, 137, 5), stratified_evaluations=[], process_scope="frozen"
        ),
    )

    md = ops.render_weekly_digest(report, production=_production())

    assert (
        "Forward cells scored (frozen, ledger to date): 0 total, no prior snapshot to diff. "
        "No frozen-process cells yet — still shakedown." in md
    )


def test_an_all_versions_scope_is_not_read_as_the_shakedown_state() -> None:
    report = ops.build_ops_report(
        generated_at="2026-09-21T08:30:00+00:00",
        runs=[],
        usage=[],
        substance=ops.summarize_substance(
            cell_counts=(410, 137, 5), stratified_evaluations=[], process_scope="all"
        ),
    )

    md = ops.render_weekly_digest(report, production=_production())

    assert "Forward cells scored (all, ledger to date): 0 total, no prior snapshot to diff." in md
    assert "still shakedown" not in md


def test_the_term_block_omits_the_figure_without_a_substance_section() -> None:
    md = ops.render_weekly_digest(_empty_report(), production=_production())

    assert "Forward cells scored" not in md


def test_the_weekly_digest_marker_is_one_per_iso_week() -> None:
    # Monday and the following Sunday are the same week and so the same digest;
    # the Monday after is a new one.
    assert ops.weekly_digest_marker("2026-09-02T08:30:00Z") == "<!-- weekly-digest: 2026-W36 -->"
    assert ops.weekly_digest_marker("2026-09-06T23:00:00Z") == "<!-- weekly-digest: 2026-W36 -->"
    assert ops.weekly_digest_marker("2026-09-07T08:30:00Z") == "<!-- weekly-digest: 2026-W37 -->"


@pytest.mark.reads_data
def test_ops_report_renders_every_weekly_section_over_the_committed_tree(tmp_path: Path) -> None:
    # The acceptance dry-run, against the repo's own `metrics/` and `data/`: every
    # block, the missing cert-backtest line, and a vintage beside every
    # metrics-derived figure.
    if not Path("metrics/backtest.json").exists():  # pragma: no cover - it is committed
        pytest.skip("no committed metrics in this checkout")
    out = tmp_path / "digest.md"

    result = runner.invoke(
        app,
        ["ops-report", "--digest-out", str(out), "--generated-at", "2026-09-02T08:30:00+00:00"],
    )

    assert result.exit_code == 0, result.output
    md = out.read_text()
    assert md.startswith("<!-- weekly-digest: 2026-W36 -->")
    for heading in (
        "## Produced this week (2026-08-26 to 2026-09-02, the 7d before this digest)",
        "## Produced this month (",
        "## Produced this term (OT2025, since 2025-10-01 — ",
        "## Backtest results",
    ):
        assert heading in md
    # Structural only. Asserting the *current* contents of `metrics/` — the absent
    # cert back-test — would turn that milestone into a red required check on
    # `main` the day it is reached; the missing-report branch is pinned
    # synthetically above instead.
    for artifact in ("backtest.json", "salience-replay.json"):
        assert f"`metrics/{artifact}`, " in md
    assert len(md) <= 60_000


def test_artifact_vintage_refuses_a_shallow_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A depth-1 clone must yield no vintage, not the tip's date.

    In a shallow clone the single fetched commit is grafted parentless, so a
    pathspec'd ``git log`` matches it for every tracked path and answers with the
    tip's date — stamping a months-old board as today's. That is the exact
    misreading the vintage exists to prevent, and worse than no vintage at all,
    so shallowness is checked before the history is read.
    """
    artifact = tmp_path / "leaderboard.json"
    artifact.write_text("{}")
    calls: list[tuple[str, ...]] = []

    def fake_git(*args: str) -> str | None:
        calls.append(args)
        if args[:2] == ("rev-parse", "--is-shallow-repository"):
            return "true"
        return "2026-09-02"

    monkeypatch.setattr(cli, "_git", fake_git)

    assert cli._artifact_vintage(artifact) is None
    # And the history was never read, so no wrong date could leak out.
    assert all(args[0] != "log" for args in calls)


def test_artifact_vintage_reads_the_commit_date_on_a_full_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    artifact = tmp_path / "leaderboard.json"
    artifact.write_text("{}")

    def fake_git(*args: str) -> str | None:
        return "false" if args[0] == "rev-parse" else "2026-08-29"

    monkeypatch.setattr(cli, "_git", fake_git)

    assert cli._artifact_vintage(artifact) == "2026-08-29"


def test_artifact_vintage_of_an_absent_file_is_unknown(tmp_path: Path) -> None:
    assert cli._artifact_vintage(tmp_path / "never-landed.json") is None


def test_the_weekly_digest_publishes_the_predicted_courts_row_not_only_the_pooled_one() -> None:
    # A pooled lift can be bought entirely on a docket this pipeline never
    # predicts: the SCOTUS floor is ~82% and the appellate floors near zero, so
    # the pooled row is the one that misleads and it is the one that gets quoted.
    board = Backtest(
        predictors_evaluated=1,
        events_scored=28_409,
        entries=[
            BacktestEntry(
                rank=1,
                predictor_id="prior-vote",
                events_scored=28_409,
                accuracy=0.6382,
                granted_accuracy=0.8897,
                mean_brier_score=0.0985,
                always_denied_accuracy=0.6374,
                lift_over_always_denied=0.0008,
                courts=[
                    BacktestCourtScore(
                        court="scotus",
                        events_scored=21_511,
                        accuracy=0.8219,
                        granted_accuracy=0.9,
                        mean_brier_score=0.1,
                        always_denied_accuracy=0.8219,
                        lift_over_always_denied=0.0,
                    ),
                    BacktestCourtScore(
                        court="ca4",
                        events_scored=5_736,
                        accuracy=0.0154,
                        granted_accuracy=0.9,
                        mean_brier_score=0.1,
                        always_denied_accuracy=0.011,
                        lift_over_always_denied=0.0044,
                    ),
                ],
            )
        ],
    )

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(backtest=board))

    assert "| prior-vote | scotus | 21,511 | 82.2% | 82.2% | +0.00% | 0.1000 |" in md
    assert "| prior-vote | _all courts pooled_ | 28,409 |" in md
    assert "Read a lift only against its own row's floor" in md
    assert "iteration instrument" in md


def test_the_weekly_digest_prints_an_uncomputed_backtest_figure_as_unknown() -> None:
    # The floor, the lift and the Brier are all nullable on the schema. Formatting
    # a None raises, which would take the whole ops report down — the digest
    # included — over a figure that simply was not computed.
    board = Backtest(
        predictors_evaluated=1,
        events_scored=10,
        entries=[
            BacktestEntry(
                rank=1,
                predictor_id="p",
                events_scored=10,
                accuracy=0.5,
                granted_accuracy=0.5,
                mean_brier_score=None,
                always_denied_accuracy=None,
                lift_over_always_denied=None,
            )
        ],
    )

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(backtest=board))

    assert "| p | _all courts pooled_ | 10 | 50.0% | — | — | — |" in md


def test_the_weekly_digest_dates_the_window_it_counted() -> None:
    # "last 7d" alone is not recoverable: the census covers the seven days before
    # the run rather than a calendar week, so without bounds the section does not
    # say which seven days it counted.
    production = ops.WeeklyProduction(
        week=_produced(
            "Produced this week",
            rows=[],
            cells=11,
            events=4,
            spend=12.5,
            start=date(2026, 8, 26),
            end=date(2026, 9, 2),
        ),
        month=_produced(
            "Produced this month",
            rows=[],
            cells=48,
            events=19,
            spend=61.25,
            window_days=30,
            start=date(2026, 8, 3),
            end=date(2026, 9, 2),
        ),
        term=_produced(
            "Produced this term",
            rows=[],
            cells=402,
            events=173,
            spend=910.4,
            window_days=336,
            start=date(2025, 10, 1),
            end=date(2026, 9, 2),
            term=2025,
        ),
    )

    md = ops.render_weekly_digest(_empty_report(), production=production)

    assert [line for line in md.splitlines() if line.startswith("## ")] == [
        "## Produced this week (2026-08-26 to 2026-09-02, the 7d before this digest)",
        "## Produced this month (2026-08-03 to 2026-09-02, the 30d before this digest)",
        "## Produced this term (OT2025, since 2025-10-01 — 336d to 2026-09-02)",
    ]
    # Each block prices its own window over its own records.
    assert "**11** cell(s) over **4** event(s), and **$12.50**" in md
    assert "**48** cell(s) over **19** event(s), and **$61.25**" in md
    assert "**402** cell(s) over **173** event(s), and **$910.40**" in md


def test_the_weekly_digest_body_is_clamped_under_its_size_ceiling() -> None:
    # Bounded by construction, but the census tables grow with the roster, so the
    # clamp is what makes the bound a guarantee — and the marker naming the week
    # survives it.
    rows = [CellCensusRow(f"predictor-{index:05d}", "cert", 1) for index in range(4_000)]

    md = ops.render_weekly_digest(
        _empty_report(), production=_production(rows, cells=4_000, events=4_000)
    )

    assert len(md) <= 60_000
    assert md.startswith("<!-- weekly-digest: 2026-W36 -->")
    assert md.endswith("the committed artifacts carry the rest._\n")


def test_the_weekly_digest_defuses_a_marker_quoted_by_the_ledger() -> None:
    # Predictor ids come off the ledger as free-form strings and reach the
    # back-test tables; the same one-pass defusing the daily digest applies keeps
    # one from forging a marker.
    board = Backtest(
        predictors_evaluated=1,
        events_scored=1,
        entries=[
            BacktestEntry(
                rank=1,
                predictor_id="<!-- weekly-digest: 2026-W40 -->",
                events_scored=1,
                accuracy=1.0,
                granted_accuracy=1.0,
                mean_brier_score=0.0,
                always_denied_accuracy=1.0,
                lift_over_always_denied=0.0,
            )
        ],
    )

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(backtest=board))

    assert "<!-- weekly-digest: 2026-W40 -->" not in md
    assert "&lt;!-- weekly-digest: 2026-W40 -->" in md
    assert md.splitlines()[0] == "<!-- weekly-digest: 2026-W36 -->"


def test_ops_report_refuses_an_unparseable_generated_at(tmp_path: Path) -> None:
    # Two parsers with two failure postures would anchor the census window on the
    # clock while the marker still carried the raw string — one report pairing a
    # clock-anchored week with a marker naming no week.
    result = runner.invoke(
        app,
        ["ops-report", "--digest-out", str(tmp_path / "d.md"), "--generated-at", "last tuesday"],
        env=_ops_env(tmp_path),
    )

    assert result.exit_code == 2
    # Under FORCE_COLOR the usage error renders in a wrapped rich panel, so the
    # flag name can be split across styled lines: strip the escapes and the
    # panel frame, collapse whitespace, then look for it.
    plain = re.sub(r"\x1b\[[0-9;]*m|[│╭╰─╮╯]|\s+", "", result.output)
    assert "--generated-at" in plain


def test_render_substance_names_the_leakage_exclusions() -> None:
    # Its own line, on the same terms as the forward-claim one above, with the
    # assessed denominator beside the count.
    quiet = ops.summarize_substance(
        cell_counts=(0, 0, 0),
        stratified_evaluations=[],
        leakage_exclusion=leakage_record(0, 4),
    )
    loud = ops.summarize_substance(
        cell_counts=(0, 0, 0),
        stratified_evaluations=[],
        leakage_exclusion=leakage_record(3, 9),
    )

    assert "Leakage exclusion" not in ops.render_substance(quiet)
    assert "Leakage exclusion: **3** of 9 assessed cell(s)" in ops.render_substance(loud)


def test_a_headline_emptied_by_leakage_is_not_the_shakedown_state() -> None:
    # The shakedown placeholder must not swallow an exclusion-emptied board:
    # the cells existed and were dropped, which the line above says.
    emptied = ops.summarize_substance(
        cell_counts=(2, 1, 1),
        stratified_evaluations=[],
        leakage_exclusion=leakage_record(2, 2),
    )
    rendered = ops.render_substance(emptied)

    assert "No frozen-process evaluations yet" not in rendered
    assert "Leakage exclusion: **2** of 2 assessed cell(s)" in rendered


def test_the_weekly_digest_puts_the_cert_backtest_disclosures_on_the_same_line() -> None:
    """What the cells said about themselves travels with the figure it inflates.

    Nothing is excluded on a disclosure — the back-test runs no evaluator — so
    the line has to say which direction a real exposure moves the number, per
    predictor, and that a cell with no note is silence rather than clean.
    """
    provenance = _cert_dispatch()
    provenance.disclosure_tally = {
        "predictor-0": CertBacktestDisclosureTally(
            cells_read=25, cells_flagged=9, flags_unreadable=1, candidates=2
        ),
        "predictor-1": CertBacktestDisclosureTally(
            cells_read=25, cells_flagged=0, flags_unreadable=0, candidates=0
        ),
    }
    bullet = _cert_bullet(_cert_backtest(provenance=provenance))

    assert (
        "`predictor-0` 9/25 cell(s) flagged, 2 exposure candidate(s), 1 unreadable; "
        + "`predictor-1` 0/25 cell(s) flagged, 0 exposure candidate(s)"
    ) in bullet
    assert "Nothing is excluded" in bullet
    assert "can only bias that predictor's accuracy and lift upward" in bullet
    assert "an unmarked note is not a cleared one" in bullet
    assert "not the same as clean" in bullet
    # Still the one line: the figure is on it too.
    assert "always-deny floor 60.0%" in bullet


def test_the_weekly_digest_calls_a_replay_without_a_disclosure_tally_unrecorded() -> None:
    # A replayed board with no tally cannot say whether any cell disclosed an
    # exposure; an offline one has no cell to have said anything.
    assert "Cell disclosures **unrecorded**" in _cert_bullet(_cert_backtest())
    offline = _cert_backtest(entries=[_cert_entry("baseline-0", None)])
    assert "Cell disclosures" not in _cert_bullet(offline)


def test_a_replaced_corpus_check_poll_is_not_a_failure() -> None:
    runs = [
        _run(
            "corpus-check", "success", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:01:00Z"
        ),
        _run(
            "corpus-check",
            "cancelled",
            started="2026-06-26T00:30:00Z",
            ended="2026-06-26T00:30:01Z",
        ),
        _run(
            "corpus-check", "failure", started="2026-06-26T01:00:00Z", ended="2026-06-26T01:02:00Z"
        ),
        _run(
            "corpus-check",
            "cancelled",
            started="2026-06-26T01:30:00Z",
            ended="2026-06-26T01:30:01Z",
        ),
        # Elsewhere a cancelled run still counts as a failure.
        _run("run-pull", "cancelled", started="2026-06-26T00:00:00Z", ended="2026-06-26T00:10:00Z"),
    ]
    poll, pull = ops.summarize_health(runs)
    assert poll.workflow == "corpus-check"
    assert (poll.successes, poll.failures) == (1, 1)
    # "Last" is the last execution, not the replaced poll after it.
    assert poll.last_conclusion == "failure"
    assert (pull.successes, pull.failures) == (0, 1)


def test_the_window_keeps_ordinary_depth_whatever_the_polls_add() -> None:
    def at(minute: int) -> str:
        return f"2026-06-{1 + minute // 1440:02d}T{minute // 60 % 24:02d}:{minute % 60:02d}:00Z"

    polls = [
        _run("corpus-check", "success", started=at(m), ended=at(m)) for m in range(0, 30000, 30)
    ]
    ordinary = [
        _run("run-pull", "success", started=at(m), ended=at(m)) for m in range(0, 30000, 120)
    ]
    kept = ops.window_runs(polls + ordinary)
    names = [r["workflowName"] for r in kept]
    assert names.count("run-pull") == ops.RUN_WINDOW
    assert names.count("corpus-check") == 48
    newest_poll = max(str(r["createdAt"]) for r in polls)
    assert newest_poll in {str(r["createdAt"]) for r in kept if r["workflowName"] == "corpus-check"}


def test_the_weekly_digest_splits_the_scotus_row_by_docket_class() -> None:
    # One SCOTUS row mixes cert petitions with interim applications, whose floors
    # differ several-fold, so an application back-fill moves the court row while
    # the cert floor stays put. The digest publishes the classes, not the mixture.
    def score(court: str, n: int, floor: float, klass: str | None = None) -> BacktestCourtScore:
        fields: dict[str, object] = {
            "court": court,
            "events_scored": n,
            "accuracy": floor,
            "granted_accuracy": 0.9,
            "mean_brier_score": 0.1,
            "always_denied_accuracy": floor,
            "lift_over_always_denied": 0.0,
        }
        if klass is None:
            return BacktestCourtScore.model_validate(fields)
        return BacktestDocketClassScore.model_validate({**fields, "docket_class": klass})

    board = Backtest(
        predictors_evaluated=1,
        events_scored=25_000,
        entries=[
            BacktestEntry(
                rank=1,
                predictor_id="constant-denied",
                events_scored=25_000,
                accuracy=0.767,
                granted_accuracy=0.8,
                mean_brier_score=0.19,
                always_denied_accuracy=0.767,
                lift_over_always_denied=0.0,
                courts=[score("scotus", 25_000, 0.767)],
                docket_classes=[
                    score("scotus", 20_500, 0.892, "cert"),
                    score("scotus", 4_450, 0.187, "application"),
                    score("scotus", 50, 0.5, "other"),
                ],
            )
        ],
    )

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(backtest=board))

    assert (
        "| constant-denied | scotus — cert petitions | 20,500 | 89.2% | 89.2% | +0.00% | 0.1000 |"
        in md
    )
    assert "| constant-denied | scotus — applications | 4,450 | 18.7% | 18.7% |" in md
    assert "| constant-denied | scotus — other dockets | 50 |" in md
    # The mixed court row is replaced, not printed beside its own parts.
    assert "| constant-denied | scotus | 25,000 |" not in md
    assert "the salience-gated population the cert stage predicts is the cert back-test's" in md


def _forward(
    *,
    events: int = 110,
    accuracy: float = 0.9818,
    floor: float = 0.9455,
    brier: float = 0.0185,
    skill: float | None = 0.6511,
    grants: int | None = 6,
) -> LeaderboardStratum:
    return LeaderboardStratum(
        events_scored=events,
        evaluations=events * 3,
        accuracy=accuracy,
        accuracy_scored=events * 3,
        accuracy_events_scored=events,
        event_accuracy=accuracy,
        event_always_deny_accuracy=floor,
        event_accuracy_lift=accuracy - floor,
        always_deny_accuracy=floor,
        accuracy_lift=accuracy - floor,
        mean_brier_score=brier,
        population_brier_skill_score=skill,
        skill_scored=events * 3 if skill is not None else 0,
        grants_realized=grants,
    )


def _board(
    *entries: LeaderboardEntry, paired: dict[str, LeaderboardStratum] | None = None, **kw: object
) -> Leaderboard:
    """A board whose paired figure is ``paired``, else every entry's own forward."""
    engines = (
        paired
        if paired is not None
        else {e.predictor_id: e.forward for e in entries if e.forward is not None}
    )
    return Leaderboard.model_validate(
        {
            "process_scope": "frozen",
            "predictors_ranked": len(engines),
            "evaluations_total": sum(e.forward.evaluations for e in entries if e.forward),
            "events_scored": max((e.events_scored for e in entries), default=0),
            "entries": entries,
            "paired": {
                "predictors": sorted(engines),
                "events": min((f.accuracy_events_scored for f in engines.values()), default=0),
                "entries": [
                    {"predictor_id": p, "forward": f, "unpaired_events": 0}
                    for p, f in sorted(engines.items())
                ],
            }
            if engines
            else None,
            **kw,
        }
    )


def _lb_entry(predictor_id: str, forward: LeaderboardStratum | None) -> LeaderboardEntry:
    return LeaderboardEntry.model_validate(
        {
            "predictor_id": predictor_id,
            "evaluators": 3,
            "events_scored": forward.events_scored if forward else 0,
            "forward": forward,
        }
    )


def test_the_weekly_digest_leads_its_scored_blocks_with_the_forward_record() -> None:
    board = _board(
        _lb_entry("claude-baseline", _forward()),
        _lb_entry("gemini-baseline", _forward(accuracy=0.9273, brier=0.0508, skill=0.0422)),
        _lb_entry("idle-baseline", None),
        leakage_exclusion=LeakageExclusionRecord(
            excluded=3, assessed=1239, by_predictor={"gemini-baseline": 3}
        ),
        set_aside=SetAsideRecord(excluded=129),
    )

    md = ops.render_weekly_digest(
        _empty_report(), analytics=_analytics(leaderboard=board, vintage="2026-10-19")
    )

    assert "## Forward performance" in md
    assert md.index("## Forward performance") < md.index("## Backtest results")
    assert "`metrics/leaderboard.json`, vintage 2026-10-19" in md
    assert "**110** paired forward event(s)" in md
    assert "**6** of them realized grant-family" in md
    # The lift is counted in events beside its points: at six grants one call is
    # worth almost a whole point. The skill's denominator is gradings, not cells.
    assert (
        "| claude-baseline | 98.2% | 94.5% | +3.63% (+4 events) | 0.0185 "
        "| +0.65 (330 gradings) |" in md
    )
    assert "| gemini-baseline | 92.7% | 94.5% | -1.82% (-2 events) |" in md
    # A predictor with no forward stratum is not printed as a row of dashes.
    assert "idle-baseline" not in md
    assert (
        "3 excluded for suspected leakage (`gemini-baseline` 3); 129 set aside as not "
        "shown to be forward." in md
    )
    assert "not subtractable from the figures above" in md


def test_the_weekly_digest_reads_the_paired_figure_not_each_entrys_own() -> None:
    # An entry's own forward spans events no other engine shares; the ranks, and
    # so the rows, are read off the paired events. One outside them is unranked.
    own = _forward(events=140, accuracy=0.99)
    paired_view = _forward(events=82, accuracy=0.9756, floor=0.9512)
    board = _board(
        _lb_entry("claude-baseline", own),
        _lb_entry("codex-baseline", paired_view),
        _lb_entry("retired-baseline", _forward(events=12)),
        paired={"claude-baseline": paired_view, "codex-baseline": paired_view},
    )

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(leaderboard=board))

    assert "**82** paired forward event(s)" in md
    assert "| claude-baseline | 97.6% | 95.1% |" in md
    assert "| claude-baseline | 99.0% |" not in md
    assert "Unranked, outside the paired events: `retired-baseline`." in md


def test_the_weekly_digest_names_a_forward_board_with_nothing_scored() -> None:
    absent = ops.render_weekly_digest(_empty_report(), analytics=_analytics())
    assert "_`metrics/leaderboard.json` has never landed._" in absent

    empty = ops.render_weekly_digest(
        _empty_report(), analytics=_analytics(leaderboard=_board(_lb_entry("p", None)))
    )
    assert "_No forward cert event is scored by every engine on the board yet" in empty


def test_the_weekly_digest_prints_an_unscored_forward_skill_as_unknown() -> None:
    board = _board(_lb_entry("p", _forward(skill=None, grants=None)))

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(leaderboard=board))

    assert "| p | 98.2% | 94.5% | +3.63% (+4 events) | 0.0185 | — |" in md
    assert "realized grant-family" not in md


def test_the_weekly_digest_reads_the_engine_mean_against_the_best_engine() -> None:
    board = _board(_lb_entry("claude-baseline", _forward()), _lb_entry("p", _forward()))
    assert board.paired is not None

    def with_mean(brier: float) -> str:
        paired = board.paired.model_copy(  # type: ignore[union-attr]
            update={
                "engine_mean": EngineMeanReference(
                    events=110,
                    grants=6,
                    grants_forecast=9.0,
                    brier=brier,
                    engine_brier={"claude-baseline": 0.03, "p": 0.05},
                )
            }
        )
        return ops.render_weekly_digest(
            _empty_report(),
            analytics=_analytics(leaderboard=board.model_copy(update={"paired": paired})),
        )

    worse = with_mean(0.034)
    assert "Reference, not a predictor and never ranked" in worse
    assert "**0.0340** over 110 of 110 paired event(s) (6 granted)" in worse
    assert "not below the best engine's own (`claude-baseline`)" in worse
    assert "`claude-baseline` 0.0300, `p` 0.0500" in worse
    assert "below every engine's own" in with_mean(0.02)
    # A tie with the best engine is not a gain.
    assert "not below the best engine's own" in with_mean(0.03)
    plain = ops.render_weekly_digest(_empty_report(), analytics=_analytics(leaderboard=board))
    assert "Reference, not a predictor" not in plain


def test_the_weekly_digest_reads_the_amicus_line_against_the_band_anchor() -> None:
    board = _board(_lb_entry("claude-baseline", _forward()), _lb_entry("p", _forward()))
    assert board.paired is not None
    paired = board.paired.model_copy(
        update={
            "amicus_line": AmicusLineReference(
                rule="amicus-line-v2",
                events=40,
                left_out=70,
                grants=3,
                grants_forecast=4.2,
                brier=0.041,
                band_brier=0.052,
                engine_brier={"claude-baseline": 0.03, "p": 0.05},
                by_arm={"none": 31, "some": 9},
                fallback_events=2,
                arm_mismatches=1,
            )
        }
    )

    md = ops.render_weekly_digest(
        _empty_report(),
        analytics=_analytics(leaderboard=board.model_copy(update={"paired": paired})),
    )

    assert "cert-stage amicus brief (`amicus-line-v2`)" in md
    assert "**0.0410** over 40 of 110 paired event(s) (3 granted; 31 `none`, 9 `some`)" in md
    assert "against 0.0520 for the frozen band anchor" in md
    assert "`claude-baseline` 0.0300, `p` 0.0500" in md
    assert "2 event(s) read the band rate as a fallback, 1 had engines' cells" in md
    assert "70 paired event(s) were left out" in md
    plain = ops.render_weekly_digest(_empty_report(), analytics=_analytics(leaderboard=board))
    assert "cert-stage amicus brief" not in plain


def test_the_weekly_digest_prints_each_engines_own_grant_forecast() -> None:
    # The engine's own summed P(granted) beside the grants that realized on the
    # same events; a block with no forecast count prints a dash.
    forecast = _forward().model_copy(
        update={
            "grants_forecast": 9.44,
            "grants_forecast_scored": 110,
            "grants_forecast_realized": 6,
        }
    )
    board = _board(_lb_entry("claude-baseline", forecast), _lb_entry("p", _forward()))

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(leaderboard=board))

    assert "| Brier skill | Grants forecast |" in md
    assert "| +0.65 (330 gradings) | 9.4 (6 realized of 110) |" in md
    assert "| +0.65 (330 gradings) | — |" in md


def test_the_weekly_digest_says_an_unsplit_scotus_row_is_still_mixed() -> None:
    board = Backtest(
        predictors_evaluated=1,
        events_scored=100,
        entries=[
            BacktestEntry(
                rank=1,
                predictor_id="constant-denied",
                events_scored=100,
                accuracy=0.766,
                granted_accuracy=0.8,
                mean_brier_score=0.19,
                always_denied_accuracy=0.766,
                lift_over_always_denied=0.0,
                courts=[
                    BacktestCourtScore(
                        court="scotus",
                        events_scored=100,
                        accuracy=0.766,
                        granted_accuracy=0.8,
                        mean_brier_score=0.19,
                        always_denied_accuracy=0.766,
                        lift_over_always_denied=0.0,
                    )
                ],
            )
        ],
    )

    md = ops.render_weekly_digest(_empty_report(), analytics=_analytics(backtest=board))

    assert "| constant-denied | scotus | 100 | 76.6% |" in md
    assert "carries no docket-class split" in md
    assert "The SCOTUS rows split" not in md
