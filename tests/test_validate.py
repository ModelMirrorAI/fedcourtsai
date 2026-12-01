"""Corpus-integrity + referential validation: the checks, the library, and the CLI."""

import json
import sqlite3
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai import corpus
from fedcourtsai.cli import app
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline.outcome import MERITS_EVENT_ID
from fedcourtsai.schemas import (
    AgentFlag,
    AgentFlags,
    CellFailure,
    ClaimProbability,
    CorpusCheck,
    CorpusScopeAudit,
    CorpusValidation,
    CountingWindow,
    Disposition,
    Engine,
    Evaluation,
    EventKind,
    FlagCategory,
    Judgment,
    JusticeVote,
    MeritsTermination,
    Outcome,
    PredictableEvent,
    Prediction,
    PredictionContext,
    ProcessVersion,
    SemanticClaim,
    SemanticGrade,
    SemanticGradeBlock,
    SemanticSupport,
    Stage,
    UsageRole,
    VoteValue,
)
from fedcourtsai.serialize import read_model, write_json, write_yaml
from fedcourtsai.validate import (
    _OFF_DOCKET_TERMINAL_CASES,
    _STALE_GRANT_DAYS,
    CHECK_BASE_RATE_VERSION,
    CHECK_CASE_DATES,
    CHECK_CORPUS_EVENTS_IN_LEDGER,
    CHECK_CORRECT_AGREES,
    CHECK_DOCKET_NUMBER_MARKING,
    CHECK_DOMAIN_VALUES,
    CHECK_EVALUATION_SEMANTIC,
    CHECK_EVALUATION_TARGETS,
    CHECK_EVENT_DIR_ENTRIES,
    CHECK_JUDGMENT_ONLY_MERITS,
    CHECK_LEDGER_EVENTS_IN_GIT,
    CHECK_LEDGER_REFERENCES,
    CHECK_MERITS_PREDICTIONS,
    CHECK_NO_DUPLICATES,
    CHECK_OUTCOME_VOTES_HELD,
    CHECK_PREDICTED_REASONING_REGISTERED,
    CHECK_PREDICTION_CLAIMS,
    CHECK_PREDICTION_DOCS,
    CHECK_PREDICTION_SEMANTIC,
    CHECK_REQUIRED_COLUMNS,
    CHECK_ROW_COUNT_MONOTONIC,
    CHECK_SAMPLE_WEIGHTS_UNIT,
    CHECK_SCORED_VOTES,
    CHECK_SNAPSHOT_NOT_FUTURE,
    CHECK_STALE_UNPARSED_GRANTS,
    CHECK_TRIAL_EVENTS,
    check_event_dir_entries,
    check_ledger_events_in_git,
    check_no_duplicates,
    check_prediction_claims,
    run_corpus_validation,
    run_ledger_referential_checks,
    run_scope_audit,
    validate_ledger,
)
from tests.conftest import set_windows

runner = CliRunner()

TODAY = date(2026, 6, 27)


def _verdict_by_check(verdict: CorpusValidation) -> dict[str, bool]:
    return {c.name: c.passed for c in verdict.checks}


def _seed_corpus(db: Path) -> None:
    """A small, clean corpus: one case, one event, one (past-dated) snapshot."""
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [corpus.CorpusRow(case_id="ca9/1", court="ca9", disposition=Disposition.granted)],
        )
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-motion-stay",
                    case_id="ca9/1",
                    court="ca9",
                    kind=EventKind.motion,
                )
            ],
        )
        corpus.upsert_snapshot(conn, "ca9/1", date(2026, 1, 1), {"docket": "ca9/1"})


def _open_petition(
    case_id: str, court: str = "scotus", *, resolved: bool = False
) -> corpus.CorpusEvent:
    return corpus.CorpusEvent(
        event_id="evt-petition-disposition",
        case_id=case_id,
        court=court,
        kind=EventKind.petition,
        resolved=resolved,
    )


def _seed_scope_corpus(db: Path) -> None:
    """A corpus exercising every scope-audit branch: in-scope, both exclusions
    (recoverable + bare), a resolved exclusion, and a non-SCOTUS open event."""
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                # Stale-unresolvable, recoverable — carries a citation signal.
                corpus.CorpusRow(
                    case_id="scotus/1004191",
                    court="scotus",
                    docket_number="01-7700",
                    citations=["537 U.S. 1"],
                ),
                # Stale-unresolvable, bare — no disposition signal.
                corpus.CorpusRow(case_id="scotus/1004289", court="scotus", docket_number="93-7515"),
                # Historical-mandatory, bare.
                corpus.CorpusRow(case_id="scotus/1001931", court="scotus", docket_number="801"),
                # In scope: a recent open petition — counts toward the denominator only.
                corpus.CorpusRow(case_id="scotus/2400001", court="scotus", docket_number="24-101"),
                # Out of scope but already resolved — must not be counted (not open).
                corpus.CorpusRow(case_id="scotus/1005000", court="scotus", docket_number="00-100"),
                # A lower court open event — excluded (predicates are SCOTUS-only).
                corpus.CorpusRow(case_id="ca9/9", court="ca9", docket_number="9"),
                # Bare opinion-import: every row field empty, but the
                # snapshot below links an opinion cluster.
                corpus.CorpusRow(case_id="scotus/1038466", court="scotus"),
            ],
        )
        corpus.upsert_snapshot(
            conn,
            "scotus/1038466",
            date(2026, 7, 2),
            {"id": 1038466, "clusters": ["https://example/clusters/88494/"]},
        )
        corpus.upsert_events(
            conn,
            [
                _open_petition("scotus/1004191"),
                _open_petition("scotus/1004289"),
                _open_petition("scotus/1001931"),
                _open_petition("scotus/2400001"),
                _open_petition("scotus/1005000", resolved=True),
                _open_petition("ca9/9", court="ca9"),
                _open_petition("scotus/1038466"),
            ],
        )


def test_run_scope_audit_skips_without_corpus(tmp_path: Path) -> None:
    audit = run_scope_audit(corpus_db_path=tmp_path / "absent.db")
    assert audit.skipped is True and audit.exclusions == []


def test_run_scope_audit_tallies_open_exclusions_with_recoverable_split(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _seed_scope_corpus(db)
    audit = run_scope_audit(corpus_db_path=db)

    assert audit.skipped is False
    # Denominator: the five open SCOTUS events (the resolved one and the ca9 one excluded).
    assert audit.scotus_open_events == 5
    by_reason = {e.reason: e for e in audit.exclusions}
    assert set(by_reason) == {
        "pre-1925 mandatory-jurisdiction matter",
        corpus.STALE_UNRESOLVABLE_REASON,
        corpus.BARE_OPINION_IMPORT_REASON,
    }
    stale = by_reason[corpus.STALE_UNRESOLVABLE_REASON]
    assert (stale.cases, stale.open_events, stale.recoverable) == (2, 2, 1)
    assert stale.sample_cases == ["scotus/1004191", "scotus/1004289"]
    hist = by_reason["pre-1925 mandatory-jurisdiction matter"]
    assert (hist.cases, hist.open_events, hist.recoverable) == (1, 1, 0)
    # The bare opinion-import class is recoverable by construction (the linked
    # cluster is the ingestion-gap hint).
    bare = by_reason[corpus.BARE_OPINION_IMPORT_REASON]
    assert (bare.cases, bare.open_events, bare.recoverable) == (1, 1, 1)
    assert bare.sample_cases == ["scotus/1038466"]
    # The one in-scope open event (recent Term 24-101) lands in the unclassified breakdown.
    assert {u.reason: u.open_events for u in audit.unclassified} == {
        "recent or current Term (legitimately pending)": 1
    }


def test_run_scope_audit_buckets_unclassified_by_reason(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                # recent Term, unresolved -> "recent or current Term"
                corpus.CorpusRow(case_id="scotus/1", court="scotus", docket_number="24-101"),
                # two consolidated forms whose members *disagree* (bare + Term-form),
                # so the consolidated rule refuses to classify them -> they stay
                # visible as "Term not parseable"; same shape, so they aggregate in
                # the histogram. (Agreeing consolidated forms are excluded now.)
                corpus.CorpusRow(
                    case_id="scotus/2", court="scotus", docket_number="No. 155; No. 93-7515"
                ),
                corpus.CorpusRow(
                    case_id="scotus/5", court="scotus", docket_number="No. 157; No. 94-7100"
                ),
                # open event but a disposition is recorded -> "carries a disposition signal"
                corpus.CorpusRow(
                    case_id="scotus/3",
                    court="scotus",
                    docket_number="10-5",
                    disposition=Disposition.denied,
                ),
                # no docket number at all -> "no docket number"
                corpus.CorpusRow(case_id="scotus/4", court="scotus", docket_number=""),
            ],
        )
        corpus.upsert_events(conn, [_open_petition(f"scotus/{n}") for n in (1, 2, 3, 4, 5)])
    audit = run_scope_audit(corpus_db_path=db)

    assert audit.exclusions == []  # none match an exclusion predicate
    assert {u.reason: u.open_events for u in audit.unclassified} == {
        "recent or current Term (legitimately pending)": 1,
        "docket Term not parseable (a format the predicate skips)": 2,
        "carries a disposition signal (open despite a recorded decision)": 1,
        "no docket number": 1,
    }
    # The two unparseable dockets share a shape, so the histogram counts it once at 2 —
    # the concrete format a parser broadening would target.
    assert {s.shape: s.count for s in audit.unparseable_docket_shapes} == {
        "Aa. 999; Aa. 99-9999": 2
    }


def _write_event(data_root: Path, court: str, docket: int, event: str) -> Path:
    """Write an ``event.yaml`` so the event exists in the git ledger tree."""
    ep = CasePaths(data_root, court, docket).event(event)
    write_yaml(
        ep.event_file,
        PredictableEvent(
            event_id=event, case_id=f"{court}/{docket}", kind=EventKind.motion, title="Motion"
        ),
    )
    return ep.event_file


def _write_outcome(data_root: Path, court: str, docket: int, event: str) -> Path:
    ep = CasePaths(data_root, court, docket).event(event)
    outcome = Outcome(
        case_id=f"{court}/{docket}",
        event_id=event,
        resolved_at=date(2026, 1, 2),
        actual_disposition=Disposition.granted,
        actual_granted=1,
    )
    write_json(ep.outcome, outcome)
    return ep.outcome


def _write_prediction(
    data_root: Path,
    court: str,
    docket: int,
    event: str,
    predictor: str,
    *,
    forecast: bool = True,
    docs: bool = True,
) -> Prediction:
    """A prediction with the prose documents its pointers name.

    ``forecast`` controls whether it names a ``predicted_reasoning.md`` at all (a
    prediction that names none is a valid shape); ``docs`` writes only the JSON, for
    the dangling-pointer case.
    """
    ep = CasePaths(data_root, court, docket).event(event)
    run = "2026-01-01T00-00-00Z"
    prediction = Prediction(
        case_id=f"{court}/{docket}",
        event_id=event,
        predictor_id=predictor,
        engine=Engine.claude_code,
        run_id=run,
        created_at=datetime(2026, 1, 1),
        input_snapshot="record/snapshots/2026-01-01.json",
        granted=1,
        probability=0.9,
        predicted_disposition=Disposition.granted,
        predicted_reasoning_doc="predicted_reasoning.md" if forecast else None,
    )
    write_json(ep.prediction(predictor, run), prediction)
    if docs:
        ep.reasoning(predictor, run).write_text("why this number\n")
        if forecast:
            ep.predicted_reasoning(predictor, run).write_text("what the court will do\n")
    return prediction


def _write_evaluation(
    data_root: Path, court: str, docket: int, event: str, predictor: str, evaluator: str
) -> None:
    ep = CasePaths(data_root, court, docket).event(event)
    evaluation = Evaluation(
        case_id=f"{court}/{docket}",
        event_id=event,
        predictor_id=predictor,
        evaluator_id=evaluator,
        engine=Engine.claude_code,
        run_id="2026-02-01T00-00-00Z",
        created_at=datetime(2026, 2, 1),
        correct=1,
    )
    write_json(ep.evaluation(evaluator, predictor, "2026-02-01T00-00-00Z"), evaluation)


def _run(db: Path, data_root: Path, **kw: object) -> CorpusValidation:
    return run_corpus_validation(
        corpus_db_path=db,
        data_root=data_root,
        today=kw.get("today", TODAY),  # type: ignore[arg-type]
        baseline_count=kw.get("baseline_count"),  # type: ignore[arg-type]
    )


# --- clean corpus -------------------------------------------------------------


def test_clean_corpus_passes(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    data_root = tmp_path / "data"
    _seed_corpus(db)
    _write_outcome(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1")
    _write_evaluation(data_root, "ca9", 1, "evt-motion-stay", "p1", "e1")

    verdict = _run(db, data_root, baseline_count=1)
    assert verdict.ok
    assert not verdict.skipped
    assert verdict.corpus_rows == 1
    assert verdict.corpus_events == 1
    assert all(c.passed for c in verdict.checks)
    # The git-only referential checks run on the corpus path too, not only in
    # the PR gate's offline subset.
    assert CHECK_BASE_RATE_VERSION in _verdict_by_check(verdict)


# --- absent corpus ------------------------------------------------------------


def test_absent_corpus_is_skipped(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"  # never created
    verdict = _run(db, tmp_path / "data")
    assert verdict.skipped
    assert verdict.ok
    assert verdict.checks == []


# --- B: append-only row count -------------------------------------------------


def test_non_monotonic_row_count_fails(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)  # one row
    verdict = _run(db, tmp_path / "data", baseline_count=5)
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_ROW_COUNT_MONOTONIC] is False


def test_no_baseline_is_a_pass(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    verdict = _run(db, tmp_path / "data")  # no baseline
    assert _verdict_by_check(verdict)[CHECK_ROW_COUNT_MONOTONIC] is True


# --- B: future-dated snapshot -------------------------------------------------


def test_future_dated_snapshot_fails(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        corpus.upsert_snapshot(conn, "ca9/1", date(2099, 1, 1), {"docket": "ca9/1"})
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_SNAPSHOT_NOT_FUTURE] is False


# --- B: stale unparsed grants -------------------------------------------------


def _grant(db: Path, case_id: str, granted: date, **kw: object) -> None:
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow.model_validate(
                    {
                        "case_id": case_id,
                        "court": "scotus",
                        "docket_number": "24-100",
                        "disposition": Disposition.granted,
                        "date_cert_granted": granted,
                        **kw,
                    }
                )
            ],
        )


def test_a_long_past_grant_with_no_merits_outcome_fails(tmp_path: Path) -> None:
    # The residue the check exists for: a grant years old whose row still reads
    # unresolved, so every merits gate keyed on those columns keeps its event
    # forecastable — a forward cell on a case decided long ago.
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    _grant(db, "scotus/9001", date(2019, 2, 4))
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    check = next(c for c in verdict.checks if c.name == CHECK_STALE_UNPARSED_GRANTS)
    assert not check.passed
    assert any("scotus/9001" in p for p in check.problems)


def test_a_recent_grant_is_simply_pending(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    _grant(db, "scotus/9002", TODAY - timedelta(days=200))
    verdict = _run(db, tmp_path / "data")
    assert _verdict_by_check(verdict)[CHECK_STALE_UNPARSED_GRANTS] is True


def test_the_stale_grant_bound_is_two_terms(tmp_path: Path) -> None:
    """Pin 730 days, so the threshold is a claim rather than a comment.

    The bound is deliberately generous against the six-to-eighteen-month
    grant-to-judgment window `docs/decision-model.md` states, because the
    pending cohort is right-censored by construction — no pending case can be
    older than the Terms elapsed since its grant — so the observed spread is no
    evidence about the upper tail, and an abeyance stretches it.
    """
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    _grant(db, "scotus/9010", TODAY - timedelta(days=_STALE_GRANT_DAYS - 1))
    assert _verdict_by_check(_run(db, tmp_path / "data"))[CHECK_STALE_UNPARSED_GRANTS] is True

    _grant(db, "scotus/9011", TODAY - timedelta(days=_STALE_GRANT_DAYS + 1))
    check = next(
        c for c in _run(db, tmp_path / "data").checks if c.name == CHECK_STALE_UNPARSED_GRANTS
    )
    assert not check.passed
    assert any("scotus/9011" in p for p in check.problems)
    assert not any("scotus/9010" in p for p in check.problems)


def test_a_resolved_old_grant_passes_either_way(tmp_path: Path) -> None:
    # Both resolutions clear the row: the parsed judgment, and the termination
    # that records a proceeding which ended with no disposition at all.
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    _grant(
        db,
        "scotus/9003",
        date(2019, 2, 4),
        merits_judgment=Judgment.reversed.value,
        merits_decided=date(2019, 6, 20),
    )
    _grant(db, "scotus/9004", date(2019, 2, 4))
    with corpus.connect(db) as conn:
        corpus.set_merits_termination(conn, "scotus/9004", MeritsTermination.judgment_issued)
    verdict = _run(db, tmp_path / "data")
    assert _verdict_by_check(verdict)[CHECK_STALE_UNPARSED_GRANTS] is True


def test_the_termination_detail_names_each_class(tmp_path: Path) -> None:
    """The cleared rows are published per class, not as one pooled count.

    A termination clears this check permanently, and the classes do not make
    that an equal trade: most record a proceeding that demonstrably ended with
    nothing to recover, while `judgment-issued` closes pendency over a case that
    *was* decided on a docket whose disposition entry was never captured. One
    number would average the second away behind the first, so the breakdown is
    the part of the detail that carries the information.
    """
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    _grant(db, "scotus/9020", date(2019, 2, 4))
    _grant(db, "scotus/9021", date(2019, 2, 4))
    _grant(db, "scotus/9022", date(2019, 2, 4))
    with corpus.connect(db) as conn:
        corpus.set_merits_termination(conn, "scotus/9020", MeritsTermination.judgment_issued)
        corpus.set_merits_termination(conn, "scotus/9021", MeritsTermination.judgment_issued)
        corpus.set_merits_termination(conn, "scotus/9022", MeritsTermination.abated)
    check = next(
        c for c in _run(db, tmp_path / "data").checks if c.name == CHECK_STALE_UNPARSED_GRANTS
    )
    assert check.passed
    assert "3 resolved by termination" in check.detail
    assert "1 abated" in check.detail
    assert "2 judgment-issued" in check.detail


def test_a_gvr_is_outside_the_stale_grant_population(tmp_path: Path) -> None:
    # The population is the grants that open a merits proceeding: a GVR decides
    # in the cert order, so it never owes a merits outcome.
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    _grant(db, "scotus/9005", date(2019, 2, 4), disposition=Disposition.gvr)
    verdict = _run(db, tmp_path / "data")
    assert _verdict_by_check(verdict)[CHECK_STALE_UNPARSED_GRANTS] is True


def test_an_off_docket_terminal_is_excepted_and_named(tmp_path: Path) -> None:
    """The exception is a decision recorded in code, so the verdict has to show it.

    These rows' defect is real and permanent — the disposition sits on a
    companion docket — so no mending exists to demand. Excepting them is only
    legitimate while the exemption is as readable as a failure would be, which
    is what `detail` carries.
    """
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    excepted = sorted(_OFF_DOCKET_TERMINAL_CASES)
    for case_id in excepted:
        _grant(db, case_id, date(2021, 2, 22))
    verdict = _run(db, tmp_path / "data")
    check = next(c for c in verdict.checks if c.name == CHECK_STALE_UNPARSED_GRANTS)
    assert check.passed and check.problems == []
    # Excepted, never dropped: still counted, and every id named on the verdict.
    assert check.checked == len(excepted)
    assert "excepted (terminal off-docket)" in check.detail
    for case_id in excepted:
        assert case_id in check.detail


def test_a_non_excepted_row_still_fails_beside_an_excepted_one(tmp_path: Path) -> None:
    """The exemption is per id, not a hole in the predicate."""
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    _grant(db, next(iter(sorted(_OFF_DOCKET_TERMINAL_CASES))), date(2021, 2, 22))
    _grant(db, "scotus/9006", date(2021, 2, 22))
    check = next(
        c for c in _run(db, tmp_path / "data").checks if c.name == CHECK_STALE_UNPARSED_GRANTS
    )
    assert not check.passed
    assert [p for p in check.problems if "scotus/9006" in p]
    assert not any(case_id in p for case_id in _OFF_DOCKET_TERMINAL_CASES for p in check.problems)


# --- B: required columns ------------------------------------------------------


def test_empty_court_fails_required_columns(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute("UPDATE cases SET court = '' WHERE case_id = 'ca9/1'")
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_REQUIRED_COLUMNS] is False


# --- B: docket-number annotations (advisory) ----------------------------------


def test_an_annotated_docket_number_warns_without_failing(tmp_path: Path) -> None:
    """The remedy is a re-ingest, not a code fix, so the check reports its count
    and sample while the verdict stays green — a red verdict held across the
    whole backfill interval is one a reader learns to ignore."""
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET docket_number = '25-5184 *** CAPITAL CASE ***' "
            "WHERE case_id = 'ca9/1'"
        )
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert verdict.ok  # advisory: it never turns the verdict red
    assert _verdict_by_check(verdict)[CHECK_DOCKET_NUMBER_MARKING] is True
    check = next(c for c in verdict.checks if c.name == CHECK_DOCKET_NUMBER_MARKING)
    assert check.failures == 1
    assert check.checked == 1  # every case row, not just the annotated ones
    assert any("ca9/1" in p and "25-5184" in p for p in check.problems)
    # `detail` travels into the ::warning:: and the ops report's monitored list,
    # where nothing else marks this apart from a baseline-gated pass.
    assert check.detail.startswith("advisory: ")
    assert "re-ingest" in check.detail  # and it names the path that clears it


def test_a_clean_docket_number_reports_nothing(tmp_path: Path) -> None:
    """The `LIKE` is only a prefilter and the strip decides, so a docket string
    the strip leaves alone is not a defect: a consolidated circuit docket using
    `***` as a separator is stored exactly as served and is not counted."""
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET docket_number = ? WHERE case_id = 'ca9/1'",
            ("Docket 17-2737***; 17-2741***; 17-2994***; August Term, 2017",),
        )
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    check = next(c for c in verdict.checks if c.name == CHECK_DOCKET_NUMBER_MARKING)
    assert verdict.ok and check.failures == 0 and check.problems == []


def test_the_marking_advisory_is_ratcheted(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Advisory is licensed by the population only ever shrinking. Above the
    ceiling it is not a backlog — a write path is landing the marking again,
    which is a code defect and fails like any other check."""
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET docket_number = '25-5184 *** CAPITAL CASE ***' "
            "WHERE case_id = 'ca9/1'"
        )
        conn.commit()
    monkeypatch.setattr("fedcourtsai.validate._DOCKET_MARKING_CEILING", 0)
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    check = next(c for c in verdict.checks if c.name == CHECK_DOCKET_NUMBER_MARKING)
    assert check.passed is False and check.failures == 1
    assert "above the ceiling" in check.detail


# --- B: stored sample weights --------------------------------------------------


@pytest.mark.parametrize("weight", [10, 0])
def test_a_stored_weight_other_than_one_fails_the_verdict(tmp_path: Path, weight: int) -> None:
    """A weighted row moves every weighted figure, so it is a failure, not a count
    to watch: the check names the row and the verdict turns red."""
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute("UPDATE cases SET sample_weight = ? WHERE case_id = 'ca9/1'", (weight,))
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    check = next(c for c in verdict.checks if c.name == CHECK_SAMPLE_WEIGHTS_UNIT)
    assert check.passed is False and check.failures == 1 and check.checked == 1
    assert any("ca9/1" in p and f"sample_weight {weight}" in p for p in check.problems)


@pytest.mark.parametrize("weight", [1, None])
def test_a_unit_or_unset_weight_passes(tmp_path: Path, weight: int | None) -> None:
    """One is the only weight a writer lands, and unset asserts nothing."""
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute("UPDATE cases SET sample_weight = ? WHERE case_id = 'ca9/1'", (weight,))
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    check = next(c for c in verdict.checks if c.name == CHECK_SAMPLE_WEIGHTS_UNIT)
    assert verdict.ok and check.passed and check.failures == 0 and check.problems == []


# --- C: orphan ledger references ----------------------------------------------


def test_orphan_outcome_fails(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    data_root = tmp_path / "data"
    _seed_corpus(db)
    # An outcome for an event the corpus does not define.
    _write_outcome(data_root, "ca9", 1, "evt-motion-ghost")
    verdict = _run(db, data_root)
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_LEDGER_REFERENCES] is False


def test_orphan_case_fails(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    data_root = tmp_path / "data"
    _seed_corpus(db)
    _write_outcome(data_root, "ca9", 999, "evt-motion-stay")  # case not in corpus
    verdict = _run(db, data_root)
    assert _verdict_by_check(verdict)[CHECK_LEDGER_REFERENCES] is False


# --- C: minted moments are defined in the ledger ------------------------------


def _seed_moment(db: Path, event_id: str, kind: EventKind, stage: Stage) -> None:
    """A SCOTUS case carrying one declared-moment event row and nothing else."""
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [corpus.CorpusRow(case_id="scotus/7", court="scotus")])
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id=event_id,
                    case_id="scotus/7",
                    court="scotus",
                    kind=kind,
                    stage=stage,
                )
            ],
        )


def _minted_check(db: Path, data_root: Path) -> CorpusCheck:
    """The corpus→ledger check's own result, so a test can assert what it *looked* at.

    `passed` alone is not enough: a check that stopped examining anything would
    pass every "…passes" case below vacuously, so each asserts `checked` too —
    which is also what pins the population boundary the check exists to draw.
    """
    verdict = _run(db, data_root)
    return next(c for c in verdict.checks if c.name == CHECK_CORPUS_EVENTS_IN_LEDGER)


def test_minted_moment_without_its_ledger_definition_fails(tmp_path: Path) -> None:
    """A half-landed mint: the arrival moment exists in the corpus while the
    committed tree, which is the pre-registration record, declares no event —
    and a moment that never earns a cell never gets a first touch to fix it."""
    db = tmp_path / "corpus.db"
    _seed_moment(db, "evt-petition-arrival-disposition", EventKind.petition, Stage.cert)
    check = _minted_check(db, tmp_path / "data")
    assert check.passed is False
    assert check.checked == 1


def test_minted_moment_with_its_ledger_definition_passes(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    data_root = tmp_path / "data"
    _seed_moment(db, "evt-petition-arrival-disposition", EventKind.petition, Stage.cert)
    _write_event(data_root, "scotus", 7, "evt-petition-arrival-disposition")
    check = _minted_check(db, data_root)
    assert check.passed is True
    assert check.checked == 1


def test_cert_baseline_without_a_ledger_definition_passes(tmp_path: Path) -> None:
    """The cert stage's baseline is derived from the docket's own shape, so the
    corpus holds one for every petition it has ever seen and its ledger half is
    owed at first touch or at resolution — not at discovery. Requiring a file
    here would fail on most of the corpus rather than on a defect."""
    db = tmp_path / "corpus.db"
    _seed_moment(db, "evt-petition-disposition", EventKind.petition, Stage.cert)
    check = _minted_check(db, tmp_path / "data")
    assert check.passed is True
    assert check.checked == 0  # outside the population, not merely satisfied


def test_interim_baseline_without_a_ledger_definition_passes(tmp_path: Path) -> None:
    """The interim stage's baseline is the same shape as the cert stage's: an
    application docket's mere existence mints it."""
    db = tmp_path / "corpus.db"
    _seed_moment(db, "evt-motion-disposition", EventKind.motion, Stage.interim)
    check = _minted_check(db, tmp_path / "data")
    assert check.passed is True
    assert check.checked == 0  # outside the population, not merely satisfied


def test_a_non_scotus_minted_id_is_outside_the_population(tmp_path: Path) -> None:
    """The scan is SCOTUS-scoped: only SCOTUS stages declare moments, so a
    circuit row carrying the same id is another court's event, not a
    half-landed mint this rule has anything to say about."""
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [corpus.CorpusRow(case_id="ca9/7", court="ca9")])
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-petition-arrival-disposition",
                    case_id="ca9/7",
                    court="ca9",
                    kind=EventKind.petition,
                )
            ],
        )
    check = _minted_check(db, tmp_path / "data")
    assert check.passed is True
    assert check.checked == 0


def test_a_minted_id_on_a_non_numeric_docket_is_skipped(tmp_path: Path) -> None:
    """A case id with no numeric docket addresses no ledger path at all, so it
    is a malformed-id defect for another check — counting it here would report
    a missing file that could never exist."""
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [corpus.CorpusRow(case_id="scotus/abc", court="scotus")])
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-petition-arrival-disposition",
                    case_id="scotus/abc",
                    court="scotus",
                    kind=EventKind.petition,
                )
            ],
        )
    check = _minted_check(db, tmp_path / "data")
    assert check.passed is True
    assert check.checked == 0


# --- C: evaluation targets a prediction ---------------------------------------


def test_evaluation_without_prediction_fails(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    data_root = tmp_path / "data"
    _seed_corpus(db)
    _write_outcome(data_root, "ca9", 1, "evt-motion-stay")
    # An evaluation of p1, but no prediction by p1 for this event.
    _write_evaluation(data_root, "ca9", 1, "evt-motion-stay", "p1", "e1")
    verdict = _run(db, data_root)
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_EVALUATION_TARGETS] is False


# --- B: case-date ordering ----------------------------------------------------


def test_future_decided_date_fails(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute("UPDATE cases SET date_decided = '2099-01-01' WHERE case_id = 'ca9/1'")
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_CASE_DATES] is False


def test_decided_before_filed_within_baseline_passes(tmp_path: Path) -> None:
    # A `date_decided < date_filed` row is a faithful upstream quirk; within
    # the accepted baseline the check passes but still records the true count, so the
    # monitor can read it.
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET date_filed = '2026-02-01', date_decided = '2026-01-01' "
            "WHERE case_id = 'ca9/1'"
        )
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    check = next(c for c in verdict.checks if c.name == CHECK_CASE_DATES)
    assert check.passed
    assert check.failures == 1
    assert verdict.ok


def test_decided_before_filed_above_baseline_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A material climb above the accepted floor must still fail — the regression
    # signal the date-order monitor relies on. Drop the baseline to 0 so a single bad row trips it.
    monkeypatch.setattr("fedcourtsai.validate._CASE_DATE_ORDER_BASELINE", 0)
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET date_filed = '2026-02-01', date_decided = '2026-01-01' "
            "WHERE case_id = 'ca9/1'"
        )
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_CASE_DATES] is False


def _decided_before_filed_application(conn: sqlite3.Connection) -> None:
    # An extension of time granted in chambers before the Clerk docketed it: the
    # shape the SCOTUS application population's own baseline exists for.
    corpus.upsert_rows(
        conn,
        [
            corpus.CorpusRow(
                case_id="scotus/72416225",
                court="scotus",
                docket_number="24A3",
                application_kind="extension",
                disposition=Disposition.granted,
                date_filed=date(2024, 7, 3),
                date_decided=date(2024, 7, 2),
            )
        ],
    )
    conn.commit()


def test_decided_before_filed_counts_each_population(tmp_path: Path) -> None:
    # Both populations are counted, each named in the detail, and the true total
    # still rides `failures` for the monitor.
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET date_filed = '2026-02-01', date_decided = '2026-01-01' "
            "WHERE case_id = 'ca9/1'"
        )
        _decided_before_filed_application(conn)
    verdict = _run(db, tmp_path / "data")
    check = next(c for c in verdict.checks if c.name == CHECK_CASE_DATES)
    assert check.passed
    assert check.failures == 2
    assert check.detail is not None
    assert "2 decided-before-filed" in check.detail
    assert "1 docket rows" in check.detail
    assert "1 SCOTUS application rows" in check.detail
    assert any("application row)" in line for line in check.problems)
    assert any("docket row)" in line for line in check.problems)


def test_application_rows_above_their_baseline_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The application population has its own floor: a climb there fails even
    # while the docket rows sit well inside theirs.
    monkeypatch.setattr("fedcourtsai.validate._CASE_DATE_ORDER_APPLICATION_BASELINE", 0)
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        _decided_before_filed_application(conn)
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_CASE_DATES] is False


def test_application_rows_do_not_spend_the_docket_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # An application row is counted against its own floor, never the docket one.
    monkeypatch.setattr("fedcourtsai.validate._CASE_DATE_ORDER_BASELINE", 0)
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        _decided_before_filed_application(conn)
    verdict = _run(db, tmp_path / "data")
    assert _verdict_by_check(verdict)[CHECK_CASE_DATES] is True


def test_ordered_dates_pass(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET date_filed = '2026-01-01', date_decided = '2026-02-01' "
            "WHERE case_id = 'ca9/1'"
        )
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert _verdict_by_check(verdict)[CHECK_CASE_DATES] is True


# --- B: domain vocabulary + tracked courts ------------------------------------


def test_unknown_disposition_fails(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute("UPDATE cases SET disposition = 'bogus' WHERE case_id = 'ca9/1'")
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_DOMAIN_VALUES] is False


def test_unknown_application_kind_fails(tmp_path: Path) -> None:
    # `application_kind` is typed as text on the row models (no enum at write
    # time) and its storage latch compares the literal 'unknown', so this check
    # is the only vocabulary enforcement it gets.
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute("UPDATE cases SET application_kind = 'Unknown' WHERE case_id = 'ca9/1'")
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    assert _verdict_by_check(verdict)[CHECK_DOMAIN_VALUES] is False


def test_untracked_court_fails_when_set_supplied(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)  # corpus court is ca9
    verdict = run_corpus_validation(
        corpus_db_path=db,
        data_root=tmp_path / "data",
        today=TODAY,
        tracked_courts=["ca1"],  # ca9 is not tracked
    )
    assert not verdict.ok
    check = next(c for c in verdict.checks if c.name == CHECK_DOMAIN_VALUES)
    assert not check.passed
    assert any("ca9/1" in p for p in check.problems)


def test_a_case_admitted_by_name_may_sit_in_an_untracked_court(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)  # corpus court is ca9, and the case carries one event
    admitted = run_corpus_validation(
        corpus_db_path=db,
        data_root=tmp_path / "data",
        today=TODAY,
        tracked_courts=["ca1"],
        admitted_case_ids=frozenset({"ca9/1"}),
    )
    other = run_corpus_validation(
        corpus_db_path=db,
        data_root=tmp_path / "data",
        today=TODAY,
        tracked_courts=["ca1"],
        admitted_case_ids=frozenset({"ca9/2"}),
    )
    assert _verdict_by_check(admitted)[CHECK_DOMAIN_VALUES] is True
    assert _verdict_by_check(other)[CHECK_DOMAIN_VALUES] is False


def test_an_event_in_an_untracked_court_needs_its_own_case_admitted(tmp_path: Path) -> None:
    # Admission is by case, never by court: an admitted docket's event passes, and
    # another case's event in the same untracked court still fails.
    db = tmp_path / "corpus.db"
    _seed_corpus(db)  # ca9/1 and its event, in ca9
    with corpus.connect(db) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-motion-stay",
                    case_id="ca9/2",
                    court="ca9",
                    kind=EventKind.motion,
                )
            ],
        )
    verdict = run_corpus_validation(
        corpus_db_path=db,
        data_root=tmp_path / "data",
        today=TODAY,
        tracked_courts=["ca1"],
        admitted_case_ids=frozenset({"ca9/1"}),
    )
    check = next(c for c in verdict.checks if c.name == CHECK_DOMAIN_VALUES)
    assert not check.passed
    assert check.problems == ["event ('ca9/2', 'evt-motion-stay') is in untracked court 'ca9'"]


def test_tracked_court_passes(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    verdict = run_corpus_validation(
        corpus_db_path=db,
        data_root=tmp_path / "data",
        today=TODAY,
        tracked_courts=["ca9"],
    )
    assert _verdict_by_check(verdict)[CHECK_DOMAIN_VALUES] is True


def test_no_tracked_set_skips_court_membership(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)  # ca9, which no court set is supplied to vet
    verdict = _run(db, tmp_path / "data")  # tracked_courts defaults to None
    assert _verdict_by_check(verdict)[CHECK_DOMAIN_VALUES] is True


# --- B: duplicate hardening (snapshots + whitespace-variant ids) --------------


def test_duplicate_snapshot_fails(tmp_path: Path) -> None:
    # The (case_id, snapshot_date) primary key blocks an exact duplicate through
    # the normal write path, so simulate the constraint-free rebuild the check
    # defends against: bare tables with no unique constraints, then a forged dup.
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        "CREATE TABLE cases (case_id TEXT, court TEXT);"
        "CREATE TABLE events (case_id TEXT, event_id TEXT);"
        "CREATE TABLE snapshots (case_id TEXT, snapshot_date TEXT, payload TEXT);"
    )
    conn.execute("INSERT INTO cases VALUES ('ca9/1', 'ca9')")
    conn.executemany(
        "INSERT INTO snapshots VALUES (?, ?, ?)",
        [("ca9/1", "2026-01-01", "{}"), ("ca9/1", "2026-01-01", "{}")],
    )
    conn.commit()
    check = check_no_duplicates(conn)
    conn.close()
    assert not check.passed
    assert any("snapshot" in p for p in check.problems)


def test_whitespace_variant_case_id_fails(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        # A second case id that is the same id but for a trailing space: a distinct
        # primary key, yet one logical id that collides on every referential join.
        conn.execute("INSERT INTO cases (case_id, court) VALUES ('ca9/1 ', 'ca9')")
        conn.commit()
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    check = next(c for c in verdict.checks if c.name == CHECK_NO_DUPLICATES)
    assert not check.passed
    assert any("whitespace-variant" in p for p in check.problems)


# --- C (git-only): events exist in the git ledger -----------------------------


def test_git_orphan_outcome_fails(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    # An outcome with no event.yaml beside it — an orphan referencing a non-existent
    # event, caught without any corpus.
    _write_outcome(data_root, "ca9", 1, "evt-motion-ghost")
    check = check_ledger_events_in_git(data_root)
    assert not check.passed
    assert check.checked == 1
    assert check.failures == 1


def test_git_event_present_passes(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_outcome(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1")
    check = check_ledger_events_in_git(data_root)
    assert check.passed
    assert check.checked == 2  # the event.yaml itself is not a judgment artifact


def test_git_declared_ids_must_match_path(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    # Write a well-formed outcome, then move it under a different event directory so
    # its declared (case_id, event_id) no longer matches where it sits.
    ep_other = CasePaths(data_root, "ca9", 1).event("evt-motion-other")
    outcome = Outcome(
        case_id="ca9/1",
        event_id="evt-motion-stay",
        resolved_at=date(2026, 1, 2),
        actual_disposition=Disposition.granted,
        actual_granted=1,
    )
    write_json(ep_other.outcome, outcome)
    check = check_ledger_events_in_git(data_root)
    assert not check.passed
    assert any("declares" in p for p in check.problems)


# --- event_dirs_hold_only_ledger_entries ---------------------------------------


def _full_event(data_root: Path, docket: int = 1, event: str = "evt-motion-stay") -> Path:
    """An event directory carrying all four legitimate entries; returns its path."""
    _write_event(data_root, "ca9", docket, event)
    _write_outcome(data_root, "ca9", docket, event)
    _write_prediction(data_root, "ca9", docket, event, "p1")
    _write_evaluation(data_root, "ca9", docket, event, "p1", "e1")
    return CasePaths(data_root, "ca9", docket).event(event).base


def test_event_dir_with_only_ledger_entries_passes(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _full_event(data_root)
    check = check_event_dir_entries(data_root)
    assert check.passed, check.problems
    assert check.checked == 4
    assert check.detail == ""


def test_event_dir_entries_check_passes_on_an_empty_ledger(tmp_path: Path) -> None:
    check = check_event_dir_entries(tmp_path / "data")
    assert check.passed
    assert check.checked == 0


def test_salvaged_cell_beside_predictions_is_refused(tmp_path: Path) -> None:
    """The observed shape: a predictor's cell directory one level too high, whose
    prediction.json still validates as a prediction and so passes every
    per-file check."""
    data_root = tmp_path / "data"
    event_dir = _full_event(data_root)
    stray = event_dir / "gemini-baseline"
    stray.mkdir()
    (stray / "prediction.json").write_text("{}")
    (stray / "reasoning.md").write_text("why\n")
    check = check_event_dir_entries(data_root)
    assert not check.passed
    assert check.failures == 1
    assert "'gemini-baseline' is not an event-directory entry" in check.problems[0]


def test_stray_file_in_event_dir_is_refused(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    event_dir = _full_event(data_root)
    (event_dir / "notes.md").write_text("scratch\n")
    check = check_event_dir_entries(data_root)
    assert not check.passed
    assert "'notes.md'" in check.problems[0]


@pytest.mark.parametrize(
    ("name", "make_dir"),
    [
        ("predictions", False),
        ("evaluations", False),
        ("outcome.json", True),
        ("event.yaml", True),
    ],
)
def test_legitimate_name_as_the_wrong_kind_is_refused(
    tmp_path: Path, name: str, make_dir: bool
) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 2, "evt-motion-stay")
    event_dir = CasePaths(data_root, "ca9", 2).event("evt-motion-stay").base
    entry = event_dir / name
    if entry.exists():  # event.yaml, written above as a file
        entry.unlink()
    if make_dir:
        entry.mkdir()
    else:
        entry.write_text("x\n")
    check = check_event_dir_entries(data_root)
    assert not check.passed
    assert f"{name!r} must be" in check.problems[0]


def test_non_directory_directly_under_events_is_refused(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    event_dir = _full_event(data_root)
    (event_dir.parent / "prediction.json").write_text("{}")
    check = check_event_dir_entries(data_root)
    assert not check.passed
    assert "not an event directory" in check.problems[0]


def test_a_cell_left_beside_predictions_is_refused(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    ep = CasePaths(data_root, "scotus", 73280426).event("evt-petition-disposition")
    write_yaml(
        ep.event_file,
        PredictableEvent(
            event_id="evt-petition-disposition",
            case_id="scotus/73280426",
            kind=EventKind.petition,
            title="Petition",
        ),
    )
    (ep.base / "gemini-baseline").mkdir()
    (ep.base / "gemini-baseline" / "reasoning.md").write_text("why\n")
    check = check_event_dir_entries(data_root)
    assert not check.passed
    assert check.failures == 1
    assert "'gemini-baseline' is not an event-directory entry" in check.problems[0]


def test_validate_cli_refuses_a_stray_event_entry(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    event_dir = _full_event(data_root)
    (event_dir / "gemini-baseline").mkdir()
    (event_dir / "gemini-baseline" / "reasoning.md").write_text("why\n")
    result = runner.invoke(app, ["validate", str(data_root)])
    assert result.exit_code == 1
    assert "gemini-baseline" in result.output


def test_run_ledger_referential_checks_is_corpus_free(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_outcome(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1")
    _write_evaluation(data_root, "ca9", 1, "evt-motion-stay", "p1", "e1")
    checks = run_ledger_referential_checks(data_root)
    names = {c.name for c in checks}
    assert names == {
        CHECK_LEDGER_EVENTS_IN_GIT,
        CHECK_EVENT_DIR_ENTRIES,
        CHECK_EVALUATION_TARGETS,
        CHECK_BASE_RATE_VERSION,
        CHECK_PREDICTION_DOCS,
        CHECK_PREDICTION_CLAIMS,
        CHECK_PREDICTION_SEMANTIC,
        CHECK_EVALUATION_SEMANTIC,
        CHECK_PREDICTED_REASONING_REGISTERED,
        CHECK_MERITS_PREDICTIONS,
        CHECK_SCORED_VOTES,
        CHECK_OUTCOME_VOTES_HELD,
        CHECK_CORRECT_AGREES,
        CHECK_JUDGMENT_ONLY_MERITS,
        CHECK_TRIAL_EVENTS,
    }
    assert all(c.passed for c in checks)


# --- C: the base-rate basis agrees with the scored prediction's record --------


def _write_basis_evaluation(data_root: Path, predictor: str, fields: dict[str, object]) -> Path:
    """One evaluation under a fixed event, with the base-rate fields patched in.

    Written through the model, then re-opened as raw JSON so a test can express
    a field's *absence* (not its null) — the shape a record written before the
    field existed actually has, and the one the check reads.
    """
    event = "evt-motion-stay"
    run = "2026-02-01T00-00-00Z"
    path = CasePaths(data_root, "ca9", 1).event(event).evaluation("e1", predictor, run)
    write_json(
        path,
        Evaluation(
            case_id="ca9/1",
            event_id=event,
            predictor_id=predictor,
            evaluator_id="e1",
            engine=Engine.claude_code,
            run_id=run,
            created_at=datetime(2026, 2, 1),
            correct=1,
        ),
    )
    payload = json.loads(path.read_text())
    payload.pop("base_rate_basis", None)
    payload.pop("base_rate_salience_version", None)
    payload.update(fields)
    path.write_text(json.dumps(payload))
    return path


def _basis_check(data_root: Path) -> CorpusCheck:
    return next(
        c for c in run_ledger_referential_checks(data_root) if c.name == CHECK_BASE_RATE_VERSION
    )


def test_a_risk_set_basis_without_a_salience_version_fails(tmp_path: Path) -> None:
    """The pair is one record: a risk-set rate with no version names a banding
    nothing pins down, and the recorded basis must never be rewritten to
    `terminal` to fill the gap — that would look truthful over the wrong
    population."""
    data_root = tmp_path / "data"
    offender = _write_basis_evaluation(
        data_root, "p1", {"base_rate_basis": "risk_set", "base_rate_salience_version": None}
    )
    check = _basis_check(data_root)
    assert not check.passed
    assert check.checked == 1
    assert check.failures == 1
    assert any(str(offender) in p for p in check.problems)


def test_a_resolved_or_terminal_or_absent_basis_passes(tmp_path: Path) -> None:
    """A versioned risk-set record, a band-less terminal one, and no basis all
    pass: the terminal record here has no prediction to contradict it, and a
    record that took no segment base rate has no basis to carry one."""
    data_root = tmp_path / "data"
    _write_basis_evaluation(
        data_root, "p1", {"base_rate_basis": "risk_set", "base_rate_salience_version": "sal-v2"}
    )
    _write_basis_evaluation(
        data_root, "p2", {"base_rate_basis": "terminal", "base_rate_salience_version": None}
    )
    _write_basis_evaluation(data_root, "p3", {})  # no basis recorded at all
    check = _basis_check(data_root)
    assert check.passed
    assert check.checked == 2  # the risk-set and terminal records are in scope


def _write_cert_terminal_cell(
    data_root: Path,
    docket: int,
    predictor: str,
    *,
    band: str | None,
    salience_version: str | None,
    stage: Stage | None = Stage.cert,
) -> Path:
    """A cert-shaped event whose latest prediction froze the given pairing,
    beside an evaluation recording the ``terminal`` basis. Returns the
    evaluation path."""
    event = "evt-petition-writ-of-certiorari"
    ep = CasePaths(data_root, "scotus", docket).event(event)
    write_yaml(
        ep.event_file,
        PredictableEvent(
            event_id=event,
            case_id=f"scotus/{docket}",
            kind=EventKind.petition,
            stage=stage,
            title="Petition for writ of certiorari",
        ),
    )
    run = "2026-01-01T00-00-00Z"
    write_json(
        ep.prediction(predictor, run),
        Prediction(
            case_id=f"scotus/{docket}",
            event_id=event,
            predictor_id=predictor,
            engine=Engine.claude_code,
            run_id=run,
            created_at=datetime(2026, 1, 1),
            input_snapshot="record/snapshots/2026-01-01.json",
            granted=0,
            probability=0.2,
            predicted_disposition=Disposition.denied,
            context=PredictionContext(
                mode="forward",
                snapshot_date=date(2026, 1, 1),
                signals_observable=band is not None,
                distribution_count=1,
                band=band,
                salience_version=salience_version,
                term=2025,
            ),
        ),
    )
    path = ep.evaluation("e1", predictor, run)
    write_json(
        path,
        Evaluation(
            case_id=f"scotus/{docket}",
            event_id=event,
            predictor_id=predictor,
            evaluator_id="e1",
            engine=Engine.claude_code,
            run_id=run,
            created_at=datetime(2026, 1, 2),
            correct=1,
            base_rate_basis="terminal",
            segment_base_rate=0.02,
        ),
    )
    return path


def test_a_terminal_basis_against_a_frozen_band_fails(tmp_path: Path) -> None:
    """`terminal` is the fallback for a prediction that froze no band: recorded
    against a frozen one, the rate was read over the wrong population whether
    or not the band's version resolves — and this check is what keeps that
    record out of a merged ledger, since the stamp's refusal is a run-log
    error the cell-status flag never reads."""
    data_root = tmp_path / "data"
    versioned = _write_cert_terminal_cell(
        data_root, 1, "p1", band="elevated", salience_version="sal-v2"
    )
    versionless = _write_cert_terminal_cell(
        data_root, 2, "p2", band="elevated", salience_version=None
    )
    check = _basis_check(data_root)
    assert not check.passed
    assert check.checked == 2
    assert check.failures == 2
    for offender in (versioned, versionless):
        assert any(str(offender) in p for p in check.problems)
    assert all("'terminal'" in p for p in check.problems)


def test_a_terminal_basis_with_no_frozen_band_or_off_the_cert_stage_passes(
    tmp_path: Path,
) -> None:
    """The legitimate fallback and the out-of-scope stage both pass: a scored
    prediction that froze no band is exactly what `terminal` is for, and the
    frozen-band pairing is a cert-petition concept, so a band frozen per case
    must not reach a rule about another stage's cell."""
    data_root = tmp_path / "data"
    _write_cert_terminal_cell(data_root, 1, "p1", band=None, salience_version=None)
    _write_cert_terminal_cell(
        data_root, 2, "p2", band="elevated", salience_version="sal-v2", stage=None
    )
    check = _basis_check(data_root)
    assert check.passed
    assert check.checked == 2


def test_the_basis_checks_fallback_join_skips_a_later_windows_cell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no ``prediction_run_id`` the check falls back to the newest
    *resolvable* run, as every scoring surface does: a later window's cell
    behind the earliest window's counted one is never the scored prediction, so
    its frozen band does not contradict a ``terminal`` basis recorded against
    the band-less counted cell."""
    w1, w2 = "sha256:window-one", "sha256:window-two"
    opens, successor = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 2, 1, tzinfo=UTC)
    set_windows(
        monkeypatch,
        CountingWindow(label="proc-a", digest=w1, opens=opens, closes=successor),
        CountingWindow(label="proc-b", digest=w2, opens=successor),
    )
    data_root = tmp_path / "data"
    path = _write_cert_terminal_cell(data_root, 1, "p1", band=None, salience_version=None)
    event_paths = CasePaths(data_root, "scotus", 1).event("evt-petition-writ-of-certiorari")
    counted = read_model(event_paths.prediction("p1", "2026-01-01T00-00-00Z"), Prediction)
    stamp = ProcessVersion(
        label="proc-a", digest=w1, stamped_at=datetime(2026, 1, 1, 1, tzinfo=UTC), pipeline_sha="a"
    )
    write_json(
        event_paths.prediction("p1", "2026-01-01T00-00-00Z"),
        counted.model_copy(update={"process_version": stamp}),
    )
    later = datetime(2026, 2, 2, tzinfo=UTC)
    write_json(
        event_paths.prediction("p1", "2026-02-02T00-00-00Z"),
        counted.model_copy(
            update={
                "run_id": "2026-02-02T00-00-00Z",
                "created_at": later,
                "process_version": ProcessVersion(
                    label="proc-b", digest=w2, stamped_at=later, pipeline_sha="b"
                ),
                "context": (counted.context or pytest.fail("no context")).model_copy(
                    update={"band": "elevated", "salience_version": "sal-v2"}
                ),
            }
        ),
    )
    assert read_model(path, Evaluation).prediction_run_id is None
    check = _basis_check(data_root)
    assert check.passed, check.problems


def test_the_basis_check_tolerates_unreadable_records(tmp_path: Path) -> None:
    """Same tolerance as its siblings: a file that does not parse (or is not an
    object) is `validate_ledger`'s concern — schema law — not this check's.

    Run through the whole referential suite, because a raw-JSON reader that
    assumes an object would raise out of the verdict rather than report one.
    """
    data_root = tmp_path / "data"
    good = _write_basis_evaluation(
        data_root, "p1", {"base_rate_basis": "risk_set", "base_rate_salience_version": "sal-v2"}
    )
    # parents[2] is evaluations/<evaluator>, so the siblings land where the glob
    # reaches them — one level deeper and the test would pass by not looking.
    evaluator_dir = good.parents[2]
    for predictor, body in (("p2", "{not json"), ("p3", "[]")):
        malformed = evaluator_dir / predictor / "2026-02-01T00-00-00Z" / "evaluation.json"
        malformed.parent.mkdir(parents=True)
        malformed.write_text(body)
    globbed = (data_root / "cases").glob("*/*/events/*/evaluations/*/*/*/evaluation.json")
    assert len(list(globbed)) == 3
    check = _basis_check(data_root)
    assert check.passed
    assert check.checked == 1


# --- C: a prediction's prose pointers resolve ---------------------------------


def _docs_check(data_root: Path) -> CorpusCheck:
    return next(
        c for c in run_ledger_referential_checks(data_root) if c.name == CHECK_PREDICTION_DOCS
    )


def test_a_claims_block_the_scorer_would_void_fails_validation(tmp_path: Path) -> None:
    """Schema-valid but silently unscoreable is exactly what this check exists for:
    a divergent headline claim voids the block at scoring with no trace, so the
    claim board would simply lack the cell. Surfaced at validation instead,
    while the cell can still be fixed; a coherent block and a block-less
    prediction both pass."""
    data_root = tmp_path / "data"
    event = "evt-petition-writ-of-certiorari"
    ep = CasePaths(data_root, "scotus", 1).event(event)
    run = "2026-01-01T00-00-00Z"

    def _cell(disposition: float) -> Prediction:
        return Prediction(
            case_id="scotus/1",
            event_id=event,
            predictor_id="p1",
            engine=Engine.claude_code,
            run_id=run,
            created_at=datetime(2026, 1, 1),
            input_snapshot="record/snapshots/2026-01-01.json",
            granted=0,
            probability=0.2,
            predicted_disposition=Disposition.denied,
            context=PredictionContext(
                mode="forward",
                snapshot_date=date(2026, 1, 1),
                signals_observable=True,
                distribution_count=1,
                band="baseline",
                salience_version="sal-v1",
                term=2025,
            ),
            claims=[
                ClaimProbability(claim_id="disposition", probability=disposition),
                ClaimProbability(claim_id="relist-increment", probability=0.5),
                ClaimProbability(claim_id="cvsg-increment", probability=0.1),
            ],
        )

    write_json(ep.prediction("p1", run), _cell(disposition=0.3))
    check = check_prediction_claims(data_root)
    assert not check.passed
    assert check.checked == 1
    assert any("two committed numbers" in p for p in check.problems)

    write_json(ep.prediction("p1", run), _cell(disposition=0.2))
    check = check_prediction_claims(data_root)
    assert check.passed and check.checked == 1


def _semantic_check(data_root: Path, name: str) -> CorpusCheck:
    return next(c for c in run_ledger_referential_checks(data_root) if c.name == name)


def test_a_semantic_block_that_misses_the_declaration_fails_validation(tmp_path: Path) -> None:
    """Quieter than the mechanical case, which is why it is checked. The declaration
    fixes what a grader is asked about, so a predictor's invented claim is never
    graded and a skipped one is graded against nothing it wrote — neither leaves a
    trace anywhere downstream, and the grader-side roll-up refuses its block whole
    and silently. Surfaced here while the cell can still be fixed."""
    data_root = tmp_path / "data"
    event = MERITS_EVENT_ID
    ep = CasePaths(data_root, "scotus", 1).event(event)
    run = "2026-01-01T00-00-00Z"

    def _cell(*claim_ids: str) -> Prediction:
        return Prediction(
            case_id="scotus/1",
            event_id=event,
            predictor_id="p1",
            engine=Engine.claude_code,
            run_id=run,
            created_at=datetime(2026, 1, 1),
            input_snapshot="record/snapshots/2026-01-01.json",
            granted=1,
            probability=0.7,
            predicted_disposition=Disposition.other,
            semantic_claims=[
                SemanticClaim(claim_id=claim_id, proposition=f"the Court will {claim_id}")
                for claim_id in claim_ids
            ],
        )

    write_json(ep.prediction("p1", run), _cell("majority-ground"))
    check = _semantic_check(data_root, CHECK_PREDICTION_SEMANTIC)
    assert not check.passed
    assert check.checked == 1
    assert any("'ground-breadth'" in p for p in check.problems)

    write_json(ep.prediction("p1", run), _cell("majority-ground", "ground-breadth"))
    check = _semantic_check(data_root, CHECK_PREDICTION_SEMANTIC)
    assert check.passed and check.checked == 1


def test_a_semantic_grade_block_the_rollup_would_refuse_fails_validation(
    tmp_path: Path,
) -> None:
    """`graded_units` drops a block answering another declaration whole and without
    a word, so the cell would commit green and vanish from the census weeks later."""
    data_root = tmp_path / "data"
    event = MERITS_EVENT_ID
    ep = CasePaths(data_root, "scotus", 1).event(event)
    run = "2026-01-01T00-00-00Z"

    def _cell(version: str) -> Evaluation:
        return Evaluation(
            case_id="scotus/1",
            event_id=event,
            predictor_id="p1",
            evaluator_id="e1",
            engine=Engine.claude_code,
            run_id=run,
            created_at=datetime(2026, 1, 2),
            correct=1,
            semantic_grades=SemanticGradeBlock(
                declared_set_version=version,
                grades=[
                    SemanticGrade(claim_id="majority-ground", grade=SemanticSupport.not_addressed),
                    SemanticGrade(claim_id="ground-breadth", grade=SemanticSupport.not_addressed),
                ],
            ),
        )

    write_json(ep.evaluation("e1", "p1", run), _cell("semantic-v0"))
    check = _semantic_check(data_root, CHECK_EVALUATION_SEMANTIC)
    assert not check.passed
    assert check.checked == 1
    assert any("another declaration" in p for p in check.problems)

    write_json(ep.evaluation("e1", "p1", run), _cell("semantic-v1"))
    check = _semantic_check(data_root, CHECK_EVALUATION_SEMANTIC)
    assert check.passed and check.checked == 1


def test_prediction_naming_a_document_it_never_wrote_fails(tmp_path: Path) -> None:
    # The pointer is the whole value of the field: a prediction that names prose it
    # did not write leaves every later reader nothing to read.
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1", docs=False)
    check = _docs_check(data_root)
    assert not check.passed
    assert any("reasoning_doc 'reasoning.md' does not exist" in p for p in check.problems)
    assert any("predicted_reasoning_doc" in p for p in check.problems)


def test_a_record_written_before_the_field_existed_still_resolves(tmp_path: Path) -> None:
    """The real backward-compatibility shape: the key is **absent**, not null.

    Every committed prediction predates `predicted_reasoning_doc`, so its payload
    has no such key at all — and `reasoning_doc` is likewise often absent and
    resolved from its default. Writing an explicit `null` is a different payload
    and does not exercise this: with an explicit null the whole suite stays green
    even if the forecast field gains a non-None default, while `validate data`
    fails on every committed record. So this test reads a payload with both keys
    omitted, which is the only shape that catches that.
    """
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    run = "2026-01-01T00-00-00Z"
    directory = CasePaths(data_root, "ca9", 1).event("evt-motion-stay").prediction_dir("p1", run)
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "case_id": "ca9/1",
        "event_id": "evt-motion-stay",
        "predictor_id": "p1",
        "run_id": run,
        "created_at": "2026-01-01T00:00:00Z",
        "engine": "claude-code",
        "granted": 0,
        "probability": 0.1,
        "predicted_disposition": "denied",
        "input_snapshot": "record/snapshots/2026-01-01.json",
    }
    assert "reasoning_doc" not in payload and "predicted_reasoning_doc" not in payload
    (directory / "prediction.json").write_text(json.dumps(payload) + "\n")
    (directory / "reasoning.md").write_text("rationale\n")

    parsed = Prediction.model_validate(payload)
    assert parsed.reasoning_doc == "reasoning.md"  # resolved from its default
    assert parsed.predicted_reasoning_doc is None  # absent, not merely null

    check = _docs_check(data_root)
    assert check.passed
    assert check.checked == 1  # the defaulted rationale pointer only


def test_prediction_without_a_forecast_document_passes(tmp_path: Path) -> None:
    # `predicted_reasoning_doc` is optional: a prediction that names no forecast
    # document is a valid cell, and nothing is checked for it.
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    prediction = _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1", forecast=False)
    assert prediction.predicted_reasoning_doc is None
    check = _docs_check(data_root)
    assert check.passed
    assert check.checked == 1  # the rationale pointer only


def test_stamped_prediction_without_a_forecast_document_fails(tmp_path: Path) -> None:
    """The write requirement is mechanical for post-stamp records.

    `predicted_reasoning_doc` is nullable only so records written before the
    field existed still validate. A process-stamped cell provably post-dates
    it — its prompt required the forecast document — so a null pointer there is
    a broken cell, not a legacy shape. The unstamped sibling stays valid
    (`test_prediction_without_a_forecast_document_passes`).
    """
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1", forecast=False)
    path = (
        CasePaths(data_root, "ca9", 1)
        .event("evt-motion-stay")
        .prediction("p1", "2026-01-01T00-00-00Z")
    )
    data = json.loads(path.read_text())
    data["process_version"] = {
        "label": "proc-v2",
        "digest": "sha256:stamped",
        "stamped_at": "2026-08-20T00:00:00Z",
    }
    path.write_text(json.dumps(data))
    check = _docs_check(data_root)
    assert not check.passed
    assert any("process-stamped" in p for p in check.problems)

    # The same stamp with the document written and named is a healthy cell.
    stamped_ok = json.loads(path.read_text())
    stamped_ok["predicted_reasoning_doc"] = "predicted_reasoning.md"
    path.write_text(json.dumps(stamped_ok))
    (path.parent / "predicted_reasoning.md").write_text("what the court will do\n")
    assert _docs_check(data_root).passed


def test_unnamed_forecast_document_fails_before_the_stamp(tmp_path: Path) -> None:
    """A forecast document written but left unnamed is broken on an unstamped cell.

    The stamp lands after the engine exits, so the stamped-cell rule above cannot
    fire on the agent's own `validate` run. A document written beside a null
    pointer is never a legacy shape, so it fails with or without the stamp.
    """
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1", forecast=False)
    ep = CasePaths(data_root, "ca9", 1).event("evt-motion-stay")
    ep.predicted_reasoning("p1", "2026-01-01T00-00-00Z").write_text("what the court will do\n")
    check = _docs_check(data_root)
    assert not check.passed
    assert any("is written beside it" in p for p in check.problems)


def test_prediction_document_pointing_outside_its_directory_fails(tmp_path: Path) -> None:
    # A pointer is a filename beside the prediction, never a path: following one out
    # of the cell's own directory would read another agent's output.
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1")
    path = (
        CasePaths(data_root, "ca9", 1)
        .event("evt-motion-stay")
        .prediction("p1", "2026-01-01T00-00-00Z")
    )
    data = json.loads(path.read_text())
    data["reasoning_doc"] = "../../other/reasoning.md"
    path.write_text(json.dumps(data))
    check = _docs_check(data_root)
    assert not check.passed
    assert any("is not a plain filename" in p for p in check.problems)


def test_validate_cli_reports_a_dangling_document_pointer(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1", docs=False)
    result = runner.invoke(app, ["validate", str(data_root)])
    assert result.exit_code == 1
    assert "reasoning.md" in result.output


def _cell_dir(data_root: Path, predictor: str = "p1") -> Path:
    return (
        CasePaths(data_root, "ca9", 1)
        .event("evt-motion-stay")
        .prediction_dir(predictor, "2026-01-01T00-00-00Z")
    )


def _validate_cell(data_root: Path, cell: Path) -> tuple[int, str]:
    result = runner.invoke(app, ["validate", str(data_root), "--cell", str(cell)])
    return result.exit_code, result.output


def _complete_cell(data_root: Path, *, forecast: bool = True) -> Path:
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1", forecast=forecast)
    cell = _cell_dir(data_root)
    (cell / "prediction_summary.md").write_text("A plain-language paragraph.\n")
    return cell


def test_validate_cell_passes_a_complete_cell(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    cell = _complete_cell(data_root)
    code, output = _validate_cell(data_root, cell)
    assert code == 0, output
    assert "cell complete" in output


def test_validate_cell_fails_an_omitted_forecast_document(tmp_path: Path) -> None:
    """The unstamped miss the ledger-wide check must let through.

    A prediction with no ``predicted_reasoning_doc`` and no document passes
    ``validate data`` (legacy records share that shape) and fails only after the
    stamp, when the cell can no longer fix it. Named as a live cell, it fails now.
    """
    data_root = tmp_path / "data"
    cell = _complete_cell(data_root, forecast=False)
    assert runner.invoke(app, ["validate", str(data_root)]).exit_code == 0
    code, output = _validate_cell(data_root, cell)
    assert code == 1
    assert "INCOMPLETE" in output
    assert "names no forecast document" in output


def test_validate_cell_fails_a_missing_or_blank_summary(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    cell = _complete_cell(data_root)
    (cell / "prediction_summary.md").unlink()
    code, output = _validate_cell(data_root, cell)
    assert code == 1
    assert "no prediction_summary.md" in output
    (cell / "prediction_summary.md").write_text("  \n")
    code, output = _validate_cell(data_root, cell)
    assert code == 1
    assert "no prediction_summary.md" in output


def test_validate_cell_fails_an_omitted_big_case_score(tmp_path: Path) -> None:
    # Required as a number or an explicit null; parsed, absent and null are one
    # value, so only the file as the agent wrote it shows the omission.
    data_root = tmp_path / "data"
    cell = _complete_cell(data_root)
    path = cell / "prediction.json"
    data = json.loads(path.read_text())
    assert "big_case_score" in data
    data.pop("big_case_score")
    path.write_text(json.dumps(data))
    code, output = _validate_cell(data_root, cell)
    assert code == 1
    assert "omits big_case_score" in output


@pytest.mark.parametrize(
    ("event", "blocks"),
    [
        ("evt-petition-disposition", ("no claims block", "no claim_distributions block")),
        (MERITS_EVENT_ID, ("no claims block", "no claim_distributions", "no semantic_claims")),
    ],
)
def test_validate_cell_fails_a_stripped_prediction(
    tmp_path: Path, event: str, blocks: tuple[str, ...]
) -> None:
    """A prediction without the blocks its event declares passes the ledger, not the cell.

    The ledger-wide claims check skips an absent block as legitimate (legacy
    records carry none), so a stripped cell would land with nothing to score.
    """
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, event)
    ep = CasePaths(data_root, "ca9", 1).event(event)
    run = "2026-01-01T00-00-00Z"
    prediction = Prediction(
        case_id="ca9/1",
        event_id=event,
        predictor_id="p1",
        engine=Engine.gemini,
        run_id=run,
        created_at=datetime(2026, 1, 1),
        input_snapshot="2026-01-01.json",
        granted=0,
        probability=0.01,
        predicted_disposition=Disposition.denied,
        predicted_reasoning_doc="predicted_reasoning.md",
    )
    write_json(ep.prediction("p1", run), prediction)
    cell = ep.prediction_dir("p1", run)
    for name in ("reasoning.md", "predicted_reasoning.md", "prediction_summary.md"):
        (cell / name).write_text("prose\n")
    code, output = _validate_cell(data_root, cell)
    assert code == 1
    for block in blocks:
        assert block in output
    assert runner.invoke(app, ["validate", str(data_root)]).exit_code == 0


def test_validate_cell_fails_a_cell_with_no_prediction(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    cell = _cell_dir(data_root)
    cell.mkdir(parents=True)
    code, output = _validate_cell(data_root, cell)
    assert code == 1
    assert "no prediction.json" in output


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("engine", {"cli": "gemini", "model": "gemini-x"}),
        ("justice_votes", []),
        ("outcome_probabilities", {"granted": 0.1}),
    ],
)
def test_validate_cell_reports_an_off_schema_prediction_once(
    tmp_path: Path, field: str, value: object
) -> None:
    """Invented keys and an object ``engine`` fail the schema layer the cell runs.

    The live check leaves a prediction that does not parse to ``validate_ledger``,
    so the error is one INVALID line, not an INVALID line and a second report.
    """
    data_root = tmp_path / "data"
    cell = _complete_cell(data_root)
    path = cell / "prediction.json"
    data = json.loads(path.read_text())
    data[field] = value
    path.write_text(json.dumps(data))
    code, output = _validate_cell(data_root, cell)
    assert code == 1
    assert "INVALID" in output
    assert "INCOMPLETE" not in output


def test_validate_cell_reports_malformed_tooling_json(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    cell = _complete_cell(data_root)
    (cell / "tooling.json").write_text('{"used_corpus_query": true "notes": "x"}')
    code, output = _validate_cell(data_root, cell)
    assert code == 1
    assert "INVALID" in output
    assert "tooling.json" in output


def test_validate_cell_outside_the_tree_is_refused(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    data_root.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    code, output = _validate_cell(data_root, elsewhere)
    assert code == 2
    assert "is not under" in output


# --- corpus that does not open ------------------------------------------------


def test_unopenable_corpus_fails_not_crashes(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    db.write_text("this is not a sqlite database")
    verdict = _run(db, tmp_path / "data")
    assert not verdict.ok
    assert not verdict.skipped
    assert [c.name for c in verdict.checks] == ["corpus_opens"]


# --- A: ledger schema conformance (git-only) ----------------------------------


def test_validate_ledger_passes_clean_artifacts(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_outcome(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1")
    result = validate_ledger(data_root)
    assert result.ok
    assert result.checked == 2
    assert result.invalid == 0
    assert result.problems == []


def test_validate_ledger_flags_malformed_artifact(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    out = _write_outcome(data_root, "ca9", 1, "evt-motion-stay")
    # Corrupt the outcome so it no longer matches its schema.
    out.write_text('{"not": "an outcome"}\n')
    result = validate_ledger(data_root)
    assert not result.ok
    assert result.invalid == 1
    assert any(str(out) in p for p in result.problems)


def test_validate_ledger_empty_tree_is_a_pass(tmp_path: Path) -> None:
    result = validate_ledger(tmp_path / "data")  # never created
    assert result.ok
    assert result.checked == 0


def test_validate_ledger_checks_flags_file(tmp_path: Path) -> None:
    # A committed flags.json is schema law like any other artifact: a good one passes.
    data_root = tmp_path / "data"
    ep = CasePaths(data_root, "ca9", 1).event("evt-motion-stay")
    write_json(
        ep.prediction_flags("p1", "r1"),
        AgentFlags(
            case_id="ca9/1",
            run_id="r1",
            role=UsageRole.predictor,
            actor_id="p1",
            flags=[AgentFlag(category=FlagCategory.data_quality, message="snapshot looks thin")],
        ),
    )
    result = validate_ledger(data_root)
    assert result.ok
    assert result.checked == 1


def test_validate_ledger_flags_malformed_flags_file(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    ep = CasePaths(data_root, "ca9", 1).event("evt-motion-stay")
    flags = ep.prediction_flags("p1", "r1")
    flags.parent.mkdir(parents=True)
    flags.write_text('{"flags": []}\n')  # empty list violates min_length
    result = validate_ledger(data_root)
    assert not result.ok
    assert result.invalid == 1


def test_validate_ledger_accepts_a_well_formed_attempt(tmp_path: Path) -> None:
    # A committed attempt.json is schema law like any other artifact.
    data_root = tmp_path / "data"
    ep = CasePaths(data_root, "scotus", 1).event("evt-petition-disposition")
    write_json(
        ep.prediction_attempt("gemini-baseline", "r1"),
        CellFailure(
            seam="predict",
            actor="gemini-baseline",
            court="scotus",
            docket=1,
            event_id="evt-petition-disposition",
            run_id="r1",
            error_class="no_output",
        ),
    )
    result = validate_ledger(data_root)
    assert result.ok
    assert result.checked == 1


def test_validate_ledger_rejects_a_malformed_attempt(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    ep = CasePaths(data_root, "scotus", 1).event("evt-petition-disposition")
    attempt = ep.prediction_attempt("gemini-baseline", "r1")
    attempt.parent.mkdir(parents=True)
    # `error_class` outside the allowed set violates the Literal.
    attempt.write_text(
        '{"seam": "predict", "actor": "gemini-baseline", "court": "scotus", "docket": 1,'
        ' "event_id": "evt-petition-disposition", "run_id": "r1", "error_class": "boom"}\n'
    )
    result = validate_ledger(data_root)
    assert not result.ok
    assert result.invalid == 1


# --- CLI ----------------------------------------------------------------------


def _cli_env(tmp_path: Path, corpus_root: Path) -> dict[str, str]:
    """An isolated CLI env: fresh data/ and config roots beside the test corpus."""
    config_root = tmp_path / "config"
    config_root.mkdir(exist_ok=True)
    return {
        "FEDCOURTS_CORPUS_ROOT": str(corpus_root),
        "FEDCOURTS_DATA_ROOT": str(tmp_path / "data"),
        "FEDCOURTS_CONFIG_ROOT": str(config_root),
    }


def test_validate_corpus_prints_the_advisory_as_a_warning(tmp_path: Path) -> None:
    """The `::warning::` line is where a workflow-log reader meets the advisory,
    and it is the surface most easily lost in a refactor of the summary block."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _seed_corpus(db)
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET docket_number = '25-5184 *** CAPITAL CASE ***' "
            "WHERE case_id = 'ca9/1'"
        )
        conn.commit()
    result = runner.invoke(
        app,
        ["validate-corpus", "--out", str(tmp_path / "verdict.json")],
        env=_cli_env(tmp_path, tmp_path / "corpus"),
    )
    assert result.exit_code == 0  # advisory never fails the command
    assert f"::warning::corpus-validation: {CHECK_DOCKET_NUMBER_MARKING}" in result.stdout
    assert "advisory: 1 row(s) still carry the marking" in result.stdout


def test_cli_writes_verdict_and_summary(tmp_path: Path) -> None:
    corpus_root = tmp_path / "corpus"
    db = corpus.corpus_db_path(corpus_root)
    _seed_corpus(db)
    out = tmp_path / "verdict.json"
    result = runner.invoke(
        app,
        ["validate-corpus", "--out", str(out), "--today", TODAY.isoformat()],
        env=_cli_env(tmp_path, corpus_root),
    )
    assert result.exit_code == 0, result.output
    assert "corpus-validation: OK" in result.output
    verdict = read_model(out, CorpusValidation)
    assert verdict.ok


def test_cli_absent_corpus_exits_zero(tmp_path: Path) -> None:
    corpus_root = tmp_path / "corpus"  # no corpus.db
    out = tmp_path / "verdict.json"
    result = runner.invoke(
        app,
        ["validate-corpus", "--out", str(out)],
        env=_cli_env(tmp_path, corpus_root),
    )
    assert result.exit_code == 0, result.output
    assert "skipped" in result.output
    assert read_model(out, CorpusValidation).skipped


def test_cli_scope_audit_writes_audit_and_summary(tmp_path: Path) -> None:
    corpus_root = tmp_path / "corpus"
    _seed_scope_corpus(corpus.corpus_db_path(corpus_root))
    out = tmp_path / "scope-audit.json"
    result = runner.invoke(
        app,
        ["corpus-scope-audit", "--out", str(out)],
        env=_cli_env(tmp_path, corpus_root),
    )
    assert result.exit_code == 0, result.output
    assert "corpus-scope-audit: 4 out-of-scope open event(s)" in result.output
    audit = read_model(out, CorpusScopeAudit)
    assert audit.scotus_open_events == 5
    assert {e.reason for e in audit.exclusions} == {
        "pre-1925 mandatory-jurisdiction matter",
        corpus.STALE_UNRESOLVABLE_REASON,
        corpus.BARE_OPINION_IMPORT_REASON,
    }


def test_cli_scope_audit_absent_corpus_exits_zero(tmp_path: Path) -> None:
    out = tmp_path / "scope-audit.json"
    result = runner.invoke(
        app,
        ["corpus-scope-audit", "--out", str(out)],
        env=_cli_env(tmp_path, tmp_path / "corpus"),
    )
    assert result.exit_code == 0, result.output
    assert "skipped" in result.output
    assert read_model(out, CorpusScopeAudit).skipped


def test_cli_validate_flags_git_orphan(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    # A judgment with no event.yaml beside it — a PR-time orphan the gate must catch.
    _write_outcome(data_root, "ca9", 1, "evt-motion-ghost")
    result = runner.invoke(app, ["validate", str(data_root)])
    assert result.exit_code == 1, result.output
    assert "ORPHAN" in result.output


def test_cli_validate_passes_consistent_ledger(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_outcome(data_root, "ca9", 1, "evt-motion-stay")
    result = runner.invoke(app, ["validate", str(data_root)])
    assert result.exit_code == 0, result.output
    assert "OK" in result.output


def test_cli_failed_verdict_exits_nonzero(tmp_path: Path) -> None:
    corpus_root = tmp_path / "corpus"
    db = corpus.corpus_db_path(corpus_root)
    _seed_corpus(db)
    out = tmp_path / "verdict.json"
    result = runner.invoke(
        app,
        ["validate-corpus", "--out", str(out), "--baseline-count", "100"],
        env=_cli_env(tmp_path, corpus_root),
    )
    assert result.exit_code == 1, result.output
    assert "corpus-validation: FAIL" in result.output
    # The verdict is still written even though the check failed (loud-not-fatal).
    assert not read_model(out, CorpusValidation).ok


# --- C: a merits-stage event's scored prediction carries its judgment ------------


def _write_merits_event(data_root: Path, court: str = "scotus", docket: int = 22451) -> Path:
    ep = CasePaths(data_root, court, docket).event("evt-order-judgment")
    write_yaml(
        ep.event_file,
        PredictableEvent(
            event_id="evt-order-judgment",
            case_id=f"{court}/{docket}",
            kind=EventKind.order,
            stage=Stage.merits,
            title="Doe v. Roe",
            decision_target="judgment",
        ),
    )
    return ep.event_file


def _write_merits_prediction(
    data_root: Path,
    *,
    run: str,
    judgment: Judgment | None,
    predictor: str = "p1",
    created_at: datetime,
) -> None:
    ep = CasePaths(data_root, "scotus", 22451).event("evt-order-judgment")
    prediction = Prediction(
        case_id="scotus/22451",
        event_id="evt-order-judgment",
        predictor_id=predictor,
        engine=Engine.claude_code,
        run_id=run,
        created_at=created_at,
        input_snapshot="record/snapshots/2026-01-01.json",
        granted=1,
        probability=0.7,
        predicted_disposition=Disposition.other,
        judgment=judgment,
        votes=[JusticeVote(justice="roberts", vote=VoteValue.majority)] if judgment else [],
    )
    write_json(ep.prediction(predictor, run), prediction)
    ep.reasoning(predictor, run).write_text("why this number\n")


def _merits_check(data_root: Path) -> CorpusCheck:
    return next(
        c for c in run_ledger_referential_checks(data_root) if c.name == CHECK_MERITS_PREDICTIONS
    )


def test_a_merits_prediction_without_a_judgment_fails(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_merits_event(data_root)
    _write_merits_prediction(data_root, run="r1", judgment=None, created_at=datetime(2026, 1, 1))
    check = _merits_check(data_root)
    assert not check.passed
    assert any("carries no judgment" in p for p in check.problems)


def test_a_merits_prediction_with_the_judgment_pair_passes(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_merits_event(data_root)
    _write_merits_prediction(
        data_root, run="r1", judgment=Judgment.reversed, created_at=datetime(2026, 1, 1)
    )
    check = _merits_check(data_root)
    assert check.passed and check.checked == 1


def test_only_the_latest_prediction_per_predictor_is_held_to_the_contract(
    tmp_path: Path,
) -> None:
    # The scoring joins read the predictor's latest prediction; an earlier
    # judgment-less run superseded by a compliant one is history, not a defect.
    data_root = tmp_path / "data"
    _write_merits_event(data_root)
    _write_merits_prediction(data_root, run="r1", judgment=None, created_at=datetime(2026, 1, 1))
    _write_merits_prediction(
        data_root, run="r2", judgment=Judgment.reversed, created_at=datetime(2026, 2, 1)
    )
    assert _merits_check(data_root).passed


def test_non_merits_events_are_outside_the_contract(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_prediction(data_root, "ca9", 1, "evt-motion-stay", "p1")
    check = _merits_check(data_root)
    assert check.passed and check.checked == 0


# --- vote_accuracy_only_on_merits_events ---------------------------------------


def _write_evaluation_with_votes(
    data_root: Path, court: str, docket: int, event: str, *, vote_accuracy: float | None
) -> None:
    ep = CasePaths(data_root, court, docket).event(event)
    evaluation = Evaluation(
        case_id=f"{court}/{docket}",
        event_id=event,
        predictor_id="p1",
        evaluator_id="e1",
        engine=Engine.claude_code,
        run_id="r1",
        created_at=datetime(2026, 1, 3),
        correct=1,
        vote_accuracy=vote_accuracy,
    )
    write_json(ep.evaluation("e1", "p1", "r1"), evaluation)


def _votes_check(data_root: Path) -> CorpusCheck:
    return next(c for c in run_ledger_referential_checks(data_root) if c.name == CHECK_SCORED_VOTES)


def _votes_hold_check(data_root: Path) -> CorpusCheck:
    return next(
        c for c in run_ledger_referential_checks(data_root) if c.name == CHECK_OUTCOME_VOTES_HELD
    )


_OPINION_URL = "https://www.supremecourt.gov/opinions/25pdf/24-43_2b35.pdf"
# The bench the seat roster seats on the outcome's 2026-06-30 decision date.
_BENCH = (
    "Thomas",
    "Roberts",
    "Alito",
    "Sotomayor",
    "Kagan",
    "Gorsuch",
    "Kavanaugh",
    "Barrett",
    "Jackson",
)


def _write_voting_outcome(
    data_root: Path,
    *,
    court: str = "scotus",
    stage: Stage | None = Stage.merits,
    provenance: dict[str, object] | None,
    votes: list[dict[str, object]] | None = None,
    event_id: str = "evt-order-judgment",
) -> Path:
    """A merits outcome carrying the full bench's votes and ``provenance``, raw."""
    ep = CasePaths(data_root, court, 22451).event(event_id)
    write_yaml(
        ep.event_file,
        PredictableEvent(
            event_id=event_id,
            case_id=f"{court}/22451",
            kind=EventKind.order,
            stage=stage,
            title="Doe v. Roe",
            decision_target="judgment",
        ),
    )
    payload = Outcome(
        case_id=f"{court}/22451",
        event_id=event_id,
        resolved_at=date(2026, 6, 30),
        actual_disposition=Disposition.other,
        actual_granted=1,
        judgment=Judgment.reversed,
    ).model_dump(mode="json")
    payload["votes"] = (
        votes
        if votes is not None
        else [{"justice": name, "vote": "majority", "writing": "none"} for name in _BENCH]
    )
    payload["vote_provenance"] = provenance
    ep.outcome.parent.mkdir(parents=True, exist_ok=True)
    ep.outcome.write_text(json.dumps(payload))
    return ep.outcome


def _opinions_provenance(**overrides: object) -> dict[str, object]:
    return {
        "source": "supremecourt-opinions",
        "documents": [_OPINION_URL],
        "grammars": [{"grammar": "scotus-syllabus", "version": 2}],
        "participating": 9,
        "complete": True,
    } | overrides


def test_an_outcome_carrying_unprovenanced_votes_is_refused(tmp_path: Path) -> None:
    """A vote list that cites no source cites no registered one.

    `outcome.json` is public, so a vote list in it is a publication; without a
    provenance block there is nothing to say where its values came from.
    """
    data_root = tmp_path / "data"
    path = _write_outcome(data_root, "scotus", 22451, "evt-order-judgment")
    payload = json.loads(path.read_text())
    payload["votes"] = [{"justice": "Gorsuch", "vote": "majority"}]
    path.write_text(json.dumps(payload))
    check = _votes_hold_check(data_root)
    assert not check.passed
    assert any("cite no registered vote source" in p for p in check.problems)


def test_an_unregistered_vote_source_is_refused_scdb_included(tmp_path: Path) -> None:
    """The hold still refuses every source not registered — SCDB above all.

    SCDB's redistribution terms are unsettled (docs/data-sources.md), so its
    coded values may not reach public git however well-formed the record is.
    A provenance block alone, with no votes, is refused on the same ground.
    """
    data_root = tmp_path / "data"
    _write_voting_outcome(data_root, provenance=_opinions_provenance(source="scdb:2025-01"))
    check = _votes_hold_check(data_root)
    assert not check.passed
    assert any("'scdb:2025-01', which is not a registered" in p for p in check.problems)

    path = _write_outcome(data_root, "scotus", 22451, "evt-order-judgment")
    payload = json.loads(path.read_text())
    payload["vote_provenance"] = {"source": "scdb", "complete": True}
    path.write_text(json.dumps(payload))
    check = _votes_hold_check(data_root)
    assert not check.passed


def test_a_conforming_opinions_vote_record_passes(tmp_path: Path) -> None:
    """The registered channel's record is what the hold now lets through."""
    data_root = tmp_path / "data"
    _write_voting_outcome(data_root, provenance=_opinions_provenance())
    check = _votes_hold_check(data_root)
    assert check.passed, check.problems
    assert check.checked == 1


def test_a_complete_record_must_name_the_bench_that_sat(tmp_path: Path) -> None:
    """`complete: true` is what vote scoring is gated on, so it is checked.

    Seven of the nine Justices with `participating: 7` coheres with itself and
    passes the schema, but the roster seats nine on the decision date, so the
    record is not complete whatever it says. A partial record is not held to
    naming the whole bench, but its `participating` is still the bench that
    sat less the Justices it records not taking part.
    """
    data_root = tmp_path / "data"
    seven: list[dict[str, object]] = [{"justice": n, "vote": "majority"} for n in _BENCH[:7]]
    _write_voting_outcome(data_root, provenance=_opinions_provenance(participating=7), votes=seven)
    check = _votes_hold_check(data_root)
    assert not check.passed
    assert any("but the bench on 2026-06-30 is" in p for p in check.problems)
    _write_voting_outcome(
        data_root, provenance=_opinions_provenance(participating=7, complete=False), votes=seven
    )
    check = _votes_hold_check(data_root)
    assert not check.passed
    assert any("`participating` is 7, but the bench" in p for p in check.problems)
    _write_voting_outcome(
        data_root, provenance=_opinions_provenance(participating=9, complete=False), votes=seven
    )
    assert _votes_hold_check(data_root).passed


@pytest.mark.parametrize(
    ("court", "stage", "overrides", "votes", "expected"),
    [
        ("ca9", Stage.merits, {}, None, "supremecourt-opinions votes on a ca9 case"),
        ("scotus", Stage.cert, {}, None, "votes on a cert-stage event"),
        ("scotus", None, {}, None, "votes on a stage-less-stage event"),
        (
            "scotus",
            Stage.merits,
            {"grammars": [{"grammar": "order-list", "version": 1}]},
            None,
            "read by grammar 'order-list'",
        ),
        (
            "scotus",
            Stage.merits,
            {"grammars": [{"grammar": "scotus-order-notations", "version": 1}]},
            None,
            "read by grammar 'scotus-order-notations'",
        ),
        ("scotus", Stage.merits, {"grammars": []}, None, "stamped with no grammar"),
        (
            "scotus",
            Stage.merits,
            {"documents": ["https://example.org/24-43.pdf"]},
            None,
            "read from 'https://example.org/24-43.pdf'",
        ),
        ("scotus", Stage.merits, {"documents": []}, None, "read from no document"),
        (
            "scotus",
            Stage.merits,
            {"documents": [_OPINION_URL, "https://www.supremecourt.gov/rss/cases/JSON/24-43.json"]},
            None,
            "read from 'https://www.supremecourt.gov/rss/cases/JSON/24-43.json'",
        ),
        (
            "scotus",
            Stage.merits,
            {},
            [{"justice": name.upper(), "vote": "majority"} for name in _BENCH],
            "'THOMAS' is not spelled as the roster",
        ),
    ],
)
def test_a_registered_source_is_held_to_its_registered_shape(
    tmp_path: Path,
    court: str,
    stage: Stage | None,
    overrides: dict[str, object],
    votes: list[dict[str, object]] | None,
    expected: str,
) -> None:
    """Registration is a shape, not a password: each departure is refused.

    The opinions channel reads merits decisions of the Supreme Court, through
    the syllabus grammar, from the Court's own host, and spells Justices as the
    roster does; a record claiming the source while breaking any of that is
    not what the registration covers.
    """
    data_root = tmp_path / "data"
    _write_voting_outcome(
        data_root,
        court=court,
        stage=stage,
        provenance=_opinions_provenance(**overrides),
        votes=votes,
        # A stage-less event under an id the moments table does not declare,
        # so no declared moment supplies a stage either.
        event_id="evt-order-judgment" if stage is not None else "evt-order-entry-99",
    )
    check = _votes_hold_check(data_root)
    assert not check.passed
    assert any(expected in p for p in check.problems), check.problems


def test_a_stage_less_event_takes_the_stage_its_id_declares(tmp_path: Path) -> None:
    """A cert baseline's `event.yaml` carries no stage; its declared moment names one."""
    data_root = tmp_path / "data"
    _write_voting_outcome(data_root, stage=None, provenance=_opinions_provenance())
    check = _votes_hold_check(data_root)
    assert check.passed, check.problems


def test_a_voteless_outcome_passes_the_source_hold(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_outcome(data_root, "scotus", 22451, "evt-order-judgment")
    check = _votes_hold_check(data_root)
    assert check.passed and check.checked == 1


@pytest.mark.parametrize(
    ("author", "problem"),
    [
        ("per-curiam", None),
        ("Kagan", None),
        ("kagan", "is not spelled as the roster spells a Justice"),
        ("Breyer", "did not sit on 2026-01-02"),
    ],
)
def test_a_stamped_merits_author_is_held_to_the_seated_bench(
    tmp_path: Path, author: str, problem: str | None
) -> None:
    """An author-only stamp carries no provenance, and is still checked."""
    data_root = tmp_path / "data"
    path = _write_outcome(data_root, "scotus", 22451, "evt-order-judgment")
    payload = json.loads(path.read_text())
    payload |= {"judgment": "reversed", "merits_author": author}
    path.write_text(json.dumps(payload))
    check = _votes_hold_check(data_root)
    if problem is None:
        assert check.passed, check.problems
    else:
        assert not check.passed and any(problem in p for p in check.problems)


# --- the orders vote source ----------------------------------------------------

_ORDER_LIST_URL = "https://www.supremecourt.gov/orders/courtorders/062226zor_g314.pdf"


def _orders_provenance(**overrides: object) -> dict[str, object]:
    return {
        "source": "supremecourt-orders",
        "documents": [_ORDER_LIST_URL],
        "grammars": [
            {"grammar": "scotus-order-notations", "version": 1},
            {"grammar": "scotus-writing-headers", "version": 1},
        ],
        "participating": 9,
        "complete": False,
    } | overrides


def _write_order_outcome(
    data_root: Path,
    *,
    stage: Stage = Stage.cert,
    provenance: dict[str, object],
    votes: list[dict[str, object]],
    writing_roles: list[dict[str, object]] | None = None,
) -> Path:
    """A denied petition's outcome carrying an order-list record, raw."""
    ep = CasePaths(data_root, "scotus", 22451).event("evt-petition-disposition")
    write_yaml(
        ep.event_file,
        PredictableEvent(
            event_id="evt-petition-disposition",
            case_id="scotus/22451",
            kind=EventKind.petition,
            stage=stage,
            title="Doe v. Roe",
        ),
    )
    payload = Outcome(
        case_id="scotus/22451",
        event_id="evt-petition-disposition",
        resolved_at=date(2026, 6, 22),
        actual_disposition=Disposition.denied,
        actual_granted=0,
    ).model_dump(mode="json")
    payload["votes"] = votes
    payload["vote_provenance"] = provenance
    payload["writing_roles"] = writing_roles
    ep.outcome.parent.mkdir(parents=True, exist_ok=True)
    ep.outcome.write_text(json.dumps(payload))
    return ep.outcome


def test_a_conforming_orders_record_passes(tmp_path: Path) -> None:
    """A partial list of noted votes, with every sitting Justice's writing role."""
    data_root = tmp_path / "data"
    roles: list[dict[str, object]] = [{"justice": n, "writing": "none"} for n in _BENCH]
    roles[2] = {"justice": _BENCH[2], "writing": "dissent"}
    _write_order_outcome(
        data_root,
        provenance=_orders_provenance(),
        votes=[{"justice": _BENCH[2], "vote": "grant", "writing": "dissent"}],
        writing_roles=roles,
    )
    check = _votes_hold_check(data_root)
    assert check.passed, check.problems


def test_an_orders_record_of_roles_alone_passes(tmp_path: Path) -> None:
    """An order read in full where nobody noted a vote: roles, no votes."""
    data_root = tmp_path / "data"
    _write_order_outcome(
        data_root,
        provenance=_orders_provenance(),
        votes=[],
        writing_roles=[{"justice": n, "writing": "none"} for n in _BENCH],
    )
    assert _votes_hold_check(data_root).passed


@pytest.mark.parametrize(
    ("stage", "overrides", "votes", "roles", "expected"),
    [
        (Stage.merits, {}, None, None, "votes on a merits-stage event"),
        (
            Stage.cert,
            {"complete": True},
            [{"justice": name, "vote": "grant"} for name in _BENCH],
            None,
            "records no whole bench",
        ),
        (
            Stage.cert,
            {"grammars": [{"grammar": "scotus-syllabus", "version": 2}]},
            None,
            None,
            "read by grammar 'scotus-syllabus'",
        ),
        (
            Stage.cert,
            {"documents": ["https://www.supremecourt.gov/docket/docketfiles/x.pdf"]},
            None,
            None,
            "read from 'https://www.supremecourt.gov/docket/docketfiles/x.pdf'",
        ),
        (
            Stage.interim,
            {},
            [{"justice": "Breyer", "vote": "grant"}],
            None,
            "who did not sit on 2026-06-22",
        ),
        (
            Stage.cert,
            {"participating": 8},
            None,
            None,
            "`participating` is 8, but the bench",
        ),
        (
            Stage.cert,
            {"participating": 8},
            [{"justice": "Roberts", "vote": "did-not-participate"}],
            [{"justice": n, "writing": "none"} for n in ("Breyer", *_BENCH[2:])],
            "writing roles name",
        ),
    ],
)
def test_an_orders_record_is_held_to_its_registered_shape(
    tmp_path: Path,
    stage: Stage,
    overrides: dict[str, object],
    votes: list[dict[str, object]] | None,
    roles: list[dict[str, object]] | None,
    expected: str,
) -> None:
    """The orders source reads cert and interim acts, never a whole bench."""
    data_root = tmp_path / "data"
    _write_order_outcome(
        data_root,
        stage=stage,
        provenance=_orders_provenance(**overrides),
        votes=votes if votes is not None else [{"justice": "Alito", "vote": "grant"}],
        writing_roles=roles,
    )
    check = _votes_hold_check(data_root)
    assert not check.passed
    assert any(expected in p for p in check.problems), check.problems


def test_a_cert_stage_evaluation_scoring_votes_fails(tmp_path: Path) -> None:
    """The guard the computed gate cannot supply: the evaluator writes this field.

    `vote_accuracy` is the evaluator's own to write on a real cell, so an agent
    can commit a scored cert vote that `pipeline.evaluate` never computed. The
    leaderboard refuses to aggregate it; this refuses to let it be committed.
    """
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_evaluation_with_votes(data_root, "ca9", 1, "evt-motion-stay", vote_accuracy=0.5)
    check = _votes_check(data_root)
    assert not check.passed
    assert any("a vote is scored only on a merits event" in p for p in check.problems)


def test_a_non_merits_evaluation_without_a_vote_score_passes(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_evaluation_with_votes(data_root, "ca9", 1, "evt-motion-stay", vote_accuracy=None)
    check = _votes_check(data_root)
    assert check.passed and check.checked == 1


def test_a_merits_evaluation_may_score_votes(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_merits_event(data_root)
    _write_evaluation_with_votes(
        data_root, "scotus", 22451, "evt-order-judgment", vote_accuracy=0.5
    )
    check = _votes_check(data_root)
    # The merits event is skipped before its evaluations are read, so it is
    # outside this check's population rather than a passing member of it.
    assert check.passed and check.checked == 0


# --- evaluation_correct_agrees -------------------------------------------------


def _write_correct_evaluation(
    data_root: Path,
    *,
    evaluator: str,
    run: str,
    correct: int | None,
    stamped: bool = True,
    predictor: str = "p1",
    stamped_at: datetime = datetime(2026, 2, 1, tzinfo=UTC),
) -> Path:
    """One evaluation of a fixed cell, carrying ``correct`` and the stamp as given.

    ``stamped_at`` is the harness clock the run collapse orders on, so a test
    that cares which of one evaluator's runs is current says so explicitly.

    Written through the model, then re-opened as raw JSON so an *unstamped*
    record carries no ``process_version`` key at all — the shape a pre-harness
    cell actually has, and the one the check excludes.
    """
    event = "evt-motion-stay"
    path = CasePaths(data_root, "ca9", 1).event(event).evaluation(evaluator, predictor, run)
    write_json(
        path,
        Evaluation(
            case_id="ca9/1",
            event_id=event,
            predictor_id=predictor,
            evaluator_id=evaluator,
            engine=Engine.claude_code,
            run_id=run,
            created_at=datetime(2026, 2, 1),
            correct=correct,
            process_version=ProcessVersion(
                label="proc-v3",
                digest="sha256:x",
                stamped_at=stamped_at,
            ),
        ),
    )
    if not stamped:
        payload = json.loads(path.read_text())
        payload.pop("process_version", None)
        path.write_text(json.dumps(payload))
    return path


def _correct_check(data_root: Path) -> CorpusCheck:
    return next(
        c for c in run_ledger_referential_checks(data_root) if c.name == CHECK_CORRECT_AGREES
    )


def test_two_stamped_evaluators_agreeing_on_correct_pass(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_correct_evaluation(data_root, evaluator="e1", run="r1", correct=1)
    _write_correct_evaluation(data_root, evaluator="e2", run="r1", correct=1)
    check = _correct_check(data_root)
    # One cell, however many evaluations answer for it.
    assert check.passed and check.checked == 1


def test_two_stamped_evaluators_disagreeing_on_correct_fail(tmp_path: Path) -> None:
    """`correct` is computed from the prediction and the outcome, not judged, so
    two stamped answers to one cell cannot differ — a disagreement means one of
    them came from somewhere other than those two committed artifacts."""
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_correct_evaluation(data_root, evaluator="e1", run="r1", correct=1)
    offender = _write_correct_evaluation(data_root, evaluator="e2", run="r1", correct=0)
    check = _correct_check(data_root)
    assert not check.passed
    assert check.checked == 1
    problem = check.problems[0]
    assert "'ca9/1'" in problem and "'evt-motion-stay'" in problem and "'p1'" in problem
    assert str(offender) in problem


def test_an_unstamped_evaluation_is_outside_the_agreement_rule(tmp_path: Path) -> None:
    """The exclusion is the point: an unstamped cell's `correct` is whatever it
    was written with, so disagreeing with a stamped sibling is the signal the
    stamp displaces rather than a defect the gate should refuse."""
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_correct_evaluation(data_root, evaluator="e1", run="r1", correct=1)
    _write_correct_evaluation(data_root, evaluator="e2", run="r1", correct=0, stamped=False)
    check = _correct_check(data_root)
    assert check.passed and check.checked == 1


def test_a_superseded_run_of_one_evaluator_does_not_disagree(tmp_path: Path) -> None:
    """A re-graded cell's older stamp is history, not a defect: `correct` is
    computed against the predictor's latest prediction *as at stamp time*, so a
    re-predicted cell legitimately leaves an older bit behind. Nothing reads it
    — every aggregating surface collapses a grader's runs to the newest — so
    this check collapses first and the superseded run cannot fire it."""
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_correct_evaluation(
        data_root,
        evaluator="e1",
        run="2026-02-01T00-00-00Z",
        correct=1,
        stamped_at=datetime(2026, 2, 1, tzinfo=UTC),
    )
    _write_correct_evaluation(
        data_root,
        evaluator="e1",
        run="2026-03-01T00-00-00Z",
        correct=0,
        stamped_at=datetime(2026, 3, 1, tzinfo=UTC),
    )
    check = _correct_check(data_root)
    assert check.passed and check.checked == 1


def test_the_newest_run_is_what_must_agree_across_evaluators(tmp_path: Path) -> None:
    """The collapse narrows the rule to the records the leaderboard reads, and
    does not soften it: two graders' *current* gradings still cannot differ."""
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_correct_evaluation(
        data_root,
        evaluator="e1",
        run="2026-02-01T00-00-00Z",
        correct=0,
        stamped_at=datetime(2026, 2, 1, tzinfo=UTC),
    )
    _write_correct_evaluation(
        data_root,
        evaluator="e1",
        run="2026-03-01T00-00-00Z",
        correct=1,
        stamped_at=datetime(2026, 3, 1, tzinfo=UTC),
    )
    _write_correct_evaluation(data_root, evaluator="e2", run="2026-03-01T00-00-00Z", correct=0)
    check = _correct_check(data_root)
    assert not check.passed and check.checked == 1
    # The superseded run of e1 is absent; the two current gradings are named.
    problem = check.problems[0]
    assert "2026-02-01T00-00-00Z" not in problem
    assert "1 at " in problem and "0 at " in problem


def test_a_null_correct_never_disagrees(tmp_path: Path) -> None:
    """Null is what the stamp writes where a committed artifact is missing — no
    claim, so nothing to contradict."""
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_correct_evaluation(data_root, evaluator="e1", run="r1", correct=1)
    _write_correct_evaluation(data_root, evaluator="e2", run="r1", correct=None)
    check = _correct_check(data_root)
    assert check.passed and check.checked == 1


def test_a_cell_whose_every_stamped_correct_is_null_is_outside_the_population(
    tmp_path: Path,
) -> None:
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_correct_evaluation(data_root, evaluator="e1", run="r1", correct=None)
    _write_correct_evaluation(data_root, evaluator="e2", run="r1", correct=None)
    check = _correct_check(data_root)
    assert check.passed and check.checked == 0


def test_different_predictors_are_different_cells(tmp_path: Path) -> None:
    """The key is the cell, and the prediction half of `correct` is the
    predictor's own — two predictors on one event answer different questions."""
    data_root = tmp_path / "data"
    _write_event(data_root, "ca9", 1, "evt-motion-stay")
    _write_correct_evaluation(data_root, evaluator="e1", run="r1", correct=1, predictor="p1")
    _write_correct_evaluation(data_root, evaluator="e1", run="r1", correct=0, predictor="p2")
    check = _correct_check(data_root)
    assert check.passed and check.checked == 2


# --- judgment_only_on_merits_outcomes ------------------------------------------


def _write_staged_outcome(
    data_root: Path,
    *,
    docket: int,
    stage: Stage | None,
    judgment: Judgment | None,
) -> Path:
    """A staged event beside an outcome recording (or not) a judgment."""
    merits = stage == Stage.merits
    event = "evt-order-judgment" if merits else "evt-petition-writ-of-certiorari"
    ep = CasePaths(data_root, "scotus", docket).event(event)
    write_yaml(
        ep.event_file,
        PredictableEvent(
            event_id=event,
            case_id=f"scotus/{docket}",
            kind=EventKind.order if merits else EventKind.petition,
            stage=stage,
            title="Doe v. Roe" if merits else "Petition for writ of certiorari",
        ),
    )
    write_json(
        ep.outcome,
        Outcome(
            case_id=f"scotus/{docket}",
            event_id=event,
            # A recorded judgment is a disturbed one here, so the stage's binary
            # reads 1 with it — the shape a real merits outcome carries.
            actual_disposition=Disposition.other if judgment else Disposition.denied,
            actual_granted=1 if judgment else 0,
            resolved_at=date(2026, 1, 2),
            judgment=judgment,
        ),
    )
    return ep.outcome


def _judgment_check(data_root: Path) -> CorpusCheck:
    return next(
        c for c in run_ledger_referential_checks(data_root) if c.name == CHECK_JUDGMENT_ONLY_MERITS
    )


def test_a_cert_outcome_recording_a_judgment_fails(tmp_path: Path) -> None:
    """The field routes the accuracy comparison, so a judgment on a cert outcome
    moves the whole cell onto the merits axis rather than merely recording an
    unused value."""
    data_root = tmp_path / "data"
    offender = _write_staged_outcome(
        data_root, docket=20, stage=Stage.cert, judgment=Judgment.reversed
    )
    check = _judgment_check(data_root)
    assert not check.passed
    assert check.checked == 1
    assert any(str(offender) in p and "merits axis" in p for p in check.problems)


def test_a_stage_less_outcome_recording_a_judgment_fails(tmp_path: Path) -> None:
    """`is_correct` routes on the field's presence without reading the stage, so
    a missing stage stamp cannot excuse the misrouting."""
    data_root = tmp_path / "data"
    _write_staged_outcome(data_root, docket=21, stage=None, judgment=Judgment.reversed)
    check = _judgment_check(data_root)
    assert not check.passed
    assert check.checked == 1
    assert any("stage-less-stage event" in p for p in check.problems)


def test_a_cert_outcome_without_a_judgment_passes(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_staged_outcome(data_root, docket=20, stage=Stage.cert, judgment=None)
    check = _judgment_check(data_root)
    assert check.passed and check.checked == 1


def test_a_merits_outcome_may_record_a_judgment(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_staged_outcome(data_root, docket=22451, stage=Stage.merits, judgment=Judgment.reversed)
    check = _judgment_check(data_root)
    # Merits events are skipped before their outcome is read, so they are
    # outside this check's population rather than passing members of it.
    assert check.passed and check.checked == 0


def test_an_event_without_an_outcome_is_not_checked(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_cert_terminal_cell(data_root, 20, "p1", band=None, salience_version=None)
    check = _judgment_check(data_root)
    assert check.passed and check.checked == 0


def test_a_non_conforming_event_yaml_does_not_fire_the_judgment_rule(tmp_path: Path) -> None:
    """A file that does not validate is `validate_ledger`'s concern; a rule keyed
    on the stage must not fire off a record it cannot read."""
    data_root = tmp_path / "data"
    offender = _write_staged_outcome(
        data_root, docket=20, stage=Stage.cert, judgment=Judgment.reversed
    )
    (offender.parent / "event.yaml").write_text("not_an_event: true\n")
    check = _judgment_check(data_root)
    assert check.passed and check.checked == 0
