"""The predict backlog deriver — what makes a scheduled ``run-predict`` level-triggered.

The live channel's transition trigger and its selection sweep queue predict off
*this cycle's* observations, and a run dropped on the floor leaves no trace they
can read. :func:`fedcourtsai.pipeline.pull.derive_predict_backlog` re-derives the
owed forecasts from committed state (in scope, funded, provisioned, and some
enabled predictor missing an open forecastable event), writing nothing.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from fedcourtsai import casestore, corpus, process_version
from fedcourtsai.cli import app
from fedcourtsai.matrix import CaseRequest, predict_matrix
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import moments, pull
from fedcourtsai.pipeline.pull import (
    BACKLOG_MAX_POLL_AGE_DAYS,
    REPREDICT_MOMENTS,
    PredictBacklog,
    derive_predict_backlog,
)
from fedcourtsai.prediction_slices import SCOTUS_POPULATION_KEY
from fedcourtsai.registry import predictors_for
from fedcourtsai.schemas import (
    CellFailure,
    CountingWindow,
    Disposition,
    EventKind,
    Moment,
    ProcessVersion,
    Stage,
)
from fedcourtsai.serialize import write_json
from tests.conftest import decounted_stamp, seed_prediction, set_windows

runner = CliRunner()

PREDICTORS = Path("config/predictors.yaml")
_REPO_CONFIG = Path(__file__).resolve().parents[1] / "config"

#: The case-baseline cert event every fixture case carries — the same id the
#: predict matrix tests use, so forecastability is exercised on the real moment.
EVENT = "evt-petition-cert"

#: The day every derivation in this module runs under, and a poll stamp one day
#: old. The freshness bound is an admission predicate now, so a fixture that
#: left `last_live_polled` unset would be held as stale before reaching whatever
#: it meant to exercise — the default says "the live rotation saw this
#: yesterday", which is the shipped corpus's median.
TODAY = date(2026, 7, 20)
FRESH = date(2026, 7, 19)


def _open_case(  # noqa: PLR0913 - one fixture knob per admission predicate under test
    db: Path,
    court: str,
    docket: int,
    *,
    event_id: str = EVENT,
    selected: bool = True,
    scored: bool = True,
    provisioned: bool = True,
    excluded: bool = False,
    stage: Stage | None = None,
    kind: EventKind = EventKind.petition,
    granted_on: date | None = None,
    polled_on: date | None = FRESH,
    queued_on: date | None = None,
    conference: date | None = None,
) -> None:
    """Seed one predict candidate: a distributed SCOTUS row, an open event, documents.

    ``distribution_count`` is not decoration — the case-baseline moment *is* the
    first distribution, so an undistributed petition has no forecastable
    baseline at all (``store._premature_distribution_cell``) and would drop out
    before any predicate this module tests. ``polled_on`` is load-bearing for
    the same reason: the record-freshness hold reads it.
    """
    case_id = f"{court}/{docket}"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=case_id,
                    court=court,
                    distribution_count=1,
                    salience_score=0.9 if scored else None,
                    salience_version="sal-v1" if scored else None,
                    salience_selected=selected,
                    date_cert_granted=granted_on,
                    disposition=Disposition.granted if granted_on else None,
                    last_live_polled=polled_on,
                    distributed_for_conference=conference,
                )
            ],
        )
        if queued_on is not None:
            corpus.stamp_predict_queued(conn, [case_id], queued_on)
        if excluded:
            corpus.set_predict_excluded(conn, case_id, True)
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id=event_id,
                    case_id=case_id,
                    court=court,
                    kind=kind,
                    stage=stage,
                    title="Disposition of the petition",
                    resolved=False,
                )
            ],
        )
        if provisioned:
            _provision(db, case_id)


def _provision(db: Path, case_id: str) -> None:
    """Commit one filed document for the case — the provisioning predicate's input."""
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id=case_id,
                    kind="petition",
                    url=f"https://example.invalid/{case_id}",
                    fetched_at=date(2026, 7, 1),
                    text="The petition text a predict cell is provisioned with.",
                )
            ],
        )


#: The register's second cert moment, for the fixtures that need a *second*
#: forecastable event on one case (per-event narrowing, the cohort bounds).
CVSG_EVENT = "evt-order-cvsg-disposition"


def _backlog(
    db: Path,
    data_root: Path,
    *,
    cap: int = 25,
    max_attempts: int = 0,
    today: date = TODAY,
    already_queued: set[str] | None = None,
) -> PredictBacklog:
    """One read-only derivation, whole."""
    with corpus.connect_readonly(db) as conn:
        return derive_predict_backlog(
            conn,
            data_root,
            PREDICTORS,
            cap=cap,
            max_attempts=max_attempts,
            already_queued=already_queued,
            today=today,
        )


def _derive(
    db: Path,
    data_root: Path,
    *,
    cap: int = 25,
    max_attempts: int = 0,
    today: date = TODAY,
    already_queued: set[str] | None = None,
) -> tuple[str, ...]:
    """Case ids one read-only derivation returns."""
    return _backlog(
        db,
        data_root,
        cap=cap,
        max_attempts=max_attempts,
        today=today,
        already_queued=already_queued,
    ).case_ids


def _entries(
    db: Path, data_root: Path, *, cap: int = 25, max_attempts: int = 0, today: date | None = None
) -> list[dict[str, object]]:
    with corpus.connect_readonly(db) as conn:
        backlog = derive_predict_backlog(
            conn,
            data_root,
            PREDICTORS,
            cap=cap,
            max_attempts=max_attempts,
            today=today or TODAY,
        )
    return [entry.as_queue_entry() for entry in backlog.entries]


def test_the_whole_feature_a_dropped_run_re_derives_then_stops(tmp_path: Path) -> None:
    """The load-bearing test. A predict run is owed, dropped on the floor (nothing
    committed), re-derived on a later cycle, then — once every engine has landed —
    stops re-deriving. This is the level-trigger the deriver exists to provide."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)

    assert _entries(db, data) == [{"court": "scotus", "docket": 1, "events": [EVENT]}]

    # The run is dropped: nothing is committed. A later cycle re-derives it.
    assert _derive(db, data, today=date(2026, 7, 21)) == ("scotus/1",)

    # Now every engine's prediction lands. The deriver goes quiet — the level has
    # been reached, with no stamp anywhere in the story.
    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        seed_prediction(data, "scotus", 1, EVENT, predictor_id=predictor.id)
    assert _derive(db, data, today=date(2026, 7, 22)) == ()


def test_only_the_missing_engines_keep_a_case_owed(tmp_path: Path) -> None:
    """Partial coverage still counts as backlog: an event one engine predicted and
    the others did not is owed, so it re-derives (the matrix gate then mints only
    the missing engines). This is the per-(predictor, event) grain — a case-level
    gate would read the first landed prediction as "done" and never retry."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    seed_prediction(
        data,
        "scotus",
        1,
        EVENT,
        predictor_id=predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)[0].id,
    )

    assert _entries(db, data) == [{"court": "scotus", "docket": 1, "events": [EVENT]}]


def test_a_never_swept_case_is_held_and_admitted_once_provisioned(tmp_path: Path) -> None:
    """The provisioning hold, on the one class it applies to: a case the pull lane
    has never queued and that holds no documents, so provisioning has not been
    *attempted*. Held rather than minted with an empty record/ — and held, not
    excluded: the sweep reaches it, provisions it, and it derives."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, provisioned=False)

    assert _derive(db, data) == (), "provisioning has not been attempted for it yet"

    _provision(db, "scotus/1")
    assert _derive(db, data) == ("scotus/1",)


def test_a_queued_case_is_admitted_even_with_nothing_stored(tmp_path: Path) -> None:
    """The predicate is "provisioning was attempted", not "documents exist", and the
    queue stamp is the pull lane's own record that it ran — the sweep provisions at
    queue time. Reading document presence as the rule instead would conflate "not
    yet provisioned" with "provisioned, found nothing" and permanently strand every
    docket whose route came back empty: a Rule 34.6 paper filing the Court
    publishes no PDF for would be barred from this backlog forever rather than held
    for a window."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, provisioned=False, queued_on=date(2026, 7, 10))

    assert _derive(db, data) == ("scotus/1",)


def test_a_backlog_held_on_provisioning_is_counted_not_silently_empty(tmp_path: Path) -> None:
    """The held cases are reported, because the hold is expected to clear on its
    own. Without the count, a backlog every one of whose cases is waiting on
    run-pull is indistinguishable from a drained queue — the same conflation the
    absent-corpus refusal exists to prevent, one predicate over."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, provisioned=False)
    _open_case(db, "scotus", 2, provisioned=False)

    blocked = _backlog(db, data)
    assert blocked.entries == ()
    assert blocked.held_unswept == 2

    # Provision one: it derives, and only the still-unswept case is held.
    _provision(db, "scotus/1")
    partial = _backlog(db, data)
    assert partial.case_ids == ("scotus/1",)
    assert partial.held_unswept == 1

    # A genuinely drained backlog is the other reading, and says so.
    _provision(db, "scotus/2")
    for docket in (1, 2):
        for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
            seed_prediction(data, "scotus", docket, EVENT, predictor_id=predictor.id)
    drained = _backlog(db, data)
    assert drained.entries == ()
    assert drained.held_unswept == 0


def test_a_decision_below_row_alone_is_not_provisioning(tmp_path: Path) -> None:
    """The decision-below fill stores its CourtListener kinds ahead of the
    docket's own filings, often on a case the live poll has not provisioned. Those
    rows say nothing about provisioning, so a case holding only them stays held
    rather than minting a forward cell whose record the withheld kinds leave
    empty."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, provisioned=False)
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/1",
                    kind=kind,
                    url="https://www.courtlistener.com/opinion/1/",
                    fetched_at=date(2026, 7, 1),
                    text="The court of appeals' opinion.",
                )
                for kind in ("decision-below", "lower-court-docket")
            ],
        )

    held = _backlog(db, data)
    assert held.entries == ()
    assert held.held_unswept == 1

    _provision(db, "scotus/1")
    assert _derive(db, data) == ("scotus/1",)


#: A Court link for a scanned filing: the OCR sweep re-fetches only from the
#: Court's own host, so the unread-scan hold keys on one too.
_SCAN_URL = "https://www.supremecourt.gov/DocketPDF/26/26A1/1/20260718_scan.pdf"


def _store_scan(
    db: Path,
    case_id: str,
    *,
    stored: date,
    text: str = "",
    pages: int = 12,
    url: str = _SCAN_URL,
) -> None:
    """Store one application as the fetch path stores a scan: pages, no text layer."""
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id=case_id,
                    kind="application",
                    url=url,
                    fetched_at=stored,
                    pages=pages,
                    ocr_derived=bool(text),
                    text=text,
                )
            ],
        )


def test_a_fresh_unread_scan_holds_the_case_until_the_sweep_reads_it(tmp_path: Path) -> None:
    """The live channel stores a filing every two hours, and a round can mint
    within the hour; the OCR sweep that reads a scan runs on run-seed's windows,
    about six hours apart. A cell minted in between reads the filing as empty for
    its one forward run, so an owed case holding a fresh unread scan is held, and
    the hold clears once the sweep has stored the text."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    _store_scan(db, "scotus/1", stored=TODAY)

    held = _backlog(db, data)
    assert held.entries == ()
    assert held.held_unread_scan == 1
    assert held.reconciliation is not None
    assert held.reconciliation.sound
    assert held.reconciliation.buckets == {"held_unread_scan": 1}

    _store_scan(db, "scotus/1", stored=TODAY, text="The application, as OCR read it.")
    assert _derive(db, data) == ("scotus/1",)


def test_a_fresh_letterhead_only_filing_holds_the_case_as_an_unread_scan(tmp_path: Path) -> None:
    """A text layer holding a letterhead over a scanned body is not the filing.

    The row is not empty, and a cell would read its few lines as the whole
    paper, so the hold covers it as it covers a scan with no text at all.
    """
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/1",
                    kind="party-letter",
                    url=_SCAN_URL,
                    fetched_at=TODAY,
                    pages=1,
                    text="Smith and Jones LLP\nOne Main Street, Springfield",
                )
            ],
        )

    held = _backlog(db, data)
    assert held.entries == ()
    assert held.held_unread_scan == 1


def test_the_unread_scan_hold_lapses_after_its_bound(tmp_path: Path) -> None:
    """A scan the sweep cannot read stays in its class, so the hold is bounded by
    when the scan was stored: past :data:`pull.SCAN_HOLD_DAYS` the case mints with
    the empty filing rather than waiting for good."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    _store_scan(db, "scotus/1", stored=TODAY - timedelta(days=pull.SCAN_HOLD_DAYS))
    assert _backlog(db, data).held_unread_scan == 1

    _store_scan(db, "scotus/1", stored=TODAY - timedelta(days=pull.SCAN_HOLD_DAYS + 1))
    lapsed = _backlog(db, data)
    assert lapsed.case_ids == ("scotus/1",)
    assert lapsed.held_unread_scan == 0


@pytest.mark.parametrize(
    ("pages", "url"),
    [
        (0, _SCAN_URL),  # a PDF the extractor could not open: not OCR's to repair
        (12, "https://example.invalid/scan.pdf"),  # off the Court's host: the sweep cannot fetch it
    ],
)
def test_an_empty_filing_the_sweep_cannot_read_holds_nothing(
    tmp_path: Path, pages: int, url: str
) -> None:
    """The hold waits only on what the sweep can recover. An empty row outside the
    recovery class, or at a link the sweep refuses to fetch, would hold its case
    for the whole bound and be no better read at the end of it."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    _store_scan(db, "scotus/1", stored=TODAY, pages=pages, url=url)

    backlog = _backlog(db, data)
    assert backlog.case_ids == ("scotus/1",)
    assert backlog.held_unread_scan == 0


def test_a_held_case_that_is_not_owed_is_not_counted_as_held(tmp_path: Path) -> None:
    """The counts are taken over the **owed** population alone. A case that is
    unprovisioned *and* fully predicted is not work this lane owes, so counting it
    would make "held, still owed a forecast" false of the figure — which is exactly
    the reading the line invites. Only a case the holds are the sole obstacle for
    is counted."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, provisioned=False)  # unprovisioned AND fully predicted
    _open_case(db, "scotus", 2, provisioned=False, polled_on=date(2026, 1, 1))  # stale too
    for docket in (1, 2):
        for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
            seed_prediction(data, "scotus", docket, EVENT, predictor_id=predictor.id)

    quiet = _backlog(db, data)
    assert quiet.entries == ()
    assert (quiet.held_unswept, quiet.held_stale) == (0, 0)


def test_the_hold_counts_are_censored_by_the_cap_and_say_so(tmp_path: Path) -> None:
    """The scan stops at the cap, so a candidate past the break is in neither hold
    count. `cap_reached` is what keeps a reader from quoting a lower bound as a
    total — the failure mode of an unqualified operational number."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    # Docket 1 derives and fills a cap of one; 2 would have been held, unexamined.
    _open_case(db, "scotus", 1)
    _open_case(db, "scotus", 2, provisioned=False)

    capped = _backlog(db, data, cap=1)
    assert capped.case_ids == ("scotus/1",)
    assert capped.cap_reached is True
    assert capped.held_unswept == 0, "the held case was never reached, so it is not counted"

    # Room for both: the hold is examined, counted, and the censoring flag is off.
    roomy = _backlog(db, data, cap=25)
    assert roomy.case_ids == ("scotus/1",)
    assert roomy.cap_reached is False
    assert roomy.held_unswept == 1


def test_a_stale_record_is_held_and_re_admitted_on_the_next_poll(tmp_path: Path) -> None:
    """The freshness bound. The live sweep re-polls before it queues and diverts a
    now-decided docket; this scan mints from committed state and cannot, so the
    record's own age is its only guard against a forward cell on a case whose
    answer is already public. Held, never excluded: the next poll re-admits it."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    stale = TODAY - timedelta(days=BACKLOG_MAX_POLL_AGE_DAYS + 1)
    _open_case(db, "scotus", 1, polled_on=stale)

    held = _backlog(db, data)
    assert held.entries == ()
    assert held.held_stale == 1

    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET last_live_polled = ? WHERE case_id = ?",
            (TODAY.isoformat(), "scotus/1"),
        )
        conn.commit()
    assert _derive(db, data) == ("scotus/1",)


def test_a_record_exactly_at_the_freshness_bound_is_still_admitted(tmp_path: Path) -> None:
    """The bound is inclusive, pinned so a refactor cannot quietly shave a day off
    a horizon whose whole job is to be a stated number."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, polled_on=TODAY - timedelta(days=BACKLOG_MAX_POLL_AGE_DAYS))

    assert _derive(db, data) == ("scotus/1",)


def test_a_case_neither_channel_has_ever_observed_is_held_stale(tmp_path: Path) -> None:
    """No stamp from either channel is the limit of "stale", not an exemption from
    it: nothing has ever confirmed the event is still open."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, polled_on=None)

    held = _backlog(db, data)
    assert held.entries == ()
    assert held.held_stale == 1


def test_the_rest_rotation_stamp_counts_as_an_observation(tmp_path: Path) -> None:
    """Freshness is the age of the record, not of one channel's coverage, so the
    freshest of the two rotation stamps answers it. A case the live poller has not
    reached but the CourtListener rotation refreshed today is a fresh record."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, polled_on=TODAY - timedelta(days=30))
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET last_pulled = ? WHERE case_id = ?", (FRESH.isoformat(), "scotus/1")
        )
        conn.commit()

    assert _derive(db, data) == ("scotus/1",)


def test_the_provisioning_predicate_does_not_spend_a_cap_slot(tmp_path: Path) -> None:
    """A held case must not consume the cycle's cap, or a run of unprovisioned rows
    at the stale front of the queue would starve every derivable case behind them
    — the failure mode a held-but-counted candidate quietly creates."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, provisioned=False)
    _open_case(db, "scotus", 2, provisioned=False)
    _open_case(db, "scotus", 3)

    assert _derive(db, data, cap=1) == ("scotus/3",)


def test_an_unscored_unselected_case_is_not_a_candidate(tmp_path: Path) -> None:
    """The funding gate. Predict's case set is a funded salience selection, and a
    row selection has not had an opinion about yet spends nothing until it does —
    the conservative direction, and the sweep's own reading."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, selected=False, scored=False)

    assert _derive(db, data) == ()


def test_a_salience_deferred_case_is_narrowed_to_its_claimable_cohort(tmp_path: Path) -> None:
    """The scope trap, in predict's own shape. A case scored below the funding line
    is not swept — unless it already carries a committed cohort a claimable board
    will count, in which case the missing engines are the only spend left on it and
    the queue is narrowed to exactly those events. An event with no such cohort
    would be brand-new spend on a case the gate declined, so it goes with the
    drop."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, selected=False)
    # A second open event on the same case, carrying no cohort at all.
    _open_case(db, "scotus", 1, event_id="evt-petition-cvsg", selected=False)

    assert _derive(db, data) == (), "deferred and with no cohort anywhere: not a candidate"

    seed_prediction(data, "scotus", 1, EVENT, predictor_id="claude-baseline", frozen=True)
    assert _entries(db, data) == [{"court": "scotus", "docket": 1, "events": [EVENT]}], (
        "admitted for cohort completion, narrowed to the event holding the cohort"
    )


def test_an_open_merits_event_bypasses_the_funding_gate(tmp_path: Path) -> None:
    """A granted case was selected by the Court itself, and the cert-stage funding
    question — which of ~1,500 petitions earns a forecast — has no bearing on a
    population of ~65 grants a Term. So a deferred row carrying an open merits
    event is still owed its merits cells."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(
        db,
        "scotus",
        1,
        event_id="evt-order-judgment",
        selected=False,
        stage=Stage.merits,
        kind=EventKind.order,
        granted_on=date(2026, 6, 1),
    )

    assert _entries(db, data) == [
        {"court": "scotus", "docket": 1, "events": ["evt-order-judgment"]}
    ]


def test_an_excluded_case_is_never_owed(tmp_path: Path) -> None:
    """`predict_excluded` is the hard-scope latch the scope reconcile writes; the
    funding grounds ride beside it, never through it."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, excluded=True)

    assert _derive(db, data) == ()


def test_a_resolved_event_is_not_owed(tmp_path: Path) -> None:
    """The complement of the evaluate backlog: a forecast is owed on an event still
    open, and resolution latches closed. A resolved event is grading work, not
    forecasting work."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    with corpus.connect(db) as conn:
        corpus.set_event_resolved(conn, "scotus/1", EVENT)

    assert _derive(db, data) == ()


def test_a_case_a_caller_already_queued_is_not_double_derived(tmp_path: Path) -> None:
    """The caller's own queue and the deriver share one fan-out; a case already
    covered this cycle must not appear twice."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)

    assert _derive(db, data, already_queued={"scotus/1"}) == ()


def test_the_cap_bounds_the_backlog_and_drains_stalest_first(tmp_path: Path) -> None:
    """The cap bounds spend and PR volume; the backlog drains across cycles, oldest
    `predict_queued_at` first, so nothing is starved."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    for docket in (1, 2, 3):
        _open_case(db, "scotus", docket)
    # Pre-stamp docket 2 as queued longest ago, 3 more recently, 1 never.
    with corpus.connect(db) as conn:
        corpus.stamp_predict_queued(conn, ["scotus/2"], date(2026, 7, 1))
        corpus.stamp_predict_queued(conn, ["scotus/3"], date(2026, 7, 10))

    # Never-queued (None) sorts first, then the stalest stamp.
    assert _derive(db, data, cap=2) == ("scotus/1", "scotus/2")


def test_a_backlog_larger_than_the_cap_fully_drains_over_cycles(tmp_path: Path) -> None:
    """With more owed cases than the cap, does the backlog still drain? It does —
    but only because a consumer eventually commits the predictions. Stamp-free, the
    deriver re-presents the same head each cycle, so the drain is the ledger moving
    under it, not the ordering rotating on its own."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    for docket in range(1, 6):
        _open_case(db, "scotus", docket)

    drained: set[str] = set()
    day = date(2026, 7, 20)
    for _ in range(3):  # ceil(5 / cap=2) = 3 cycles
        cycle = _derive(db, data, cap=2, today=day)
        drained |= set(cycle)
        for case_id in cycle:
            for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
                seed_prediction(
                    data, "scotus", int(case_id.split("/")[1]), EVENT, predictor_id=predictor.id
                )
        day += timedelta(days=1)

    assert drained == {f"scotus/{n}" for n in range(1, 6)}


def test_cap_zero_is_a_no_op(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    assert _derive(db, data, cap=0) == ()


def _fail_cell(
    data_root: Path, court: str, docket: int, predictor_id: str, event_id: str, times: int
) -> None:
    """Commit `times` predict-seam failure facts for one cell into the ledger.

    One run-scoped `attempt.json` per distinct run, so the deriver's ledger glob
    (`cell_failure_count`) counts `times`, mirroring what the collect job writes."""
    for i in range(times):
        run_id = f"20260101T0000{i:02d}Z"
        write_json(
            CasePaths(data_root, court, docket)
            .event(event_id)
            .prediction_attempt(predictor_id, run_id),
            CellFailure(
                seam="predict",
                actor=predictor_id,
                court=court,
                docket=docket,
                event_id=event_id,
                run_id=run_id,
                error_class="no_output",
            ),
        )


def test_a_fresh_never_attempted_cell_is_owed_under_the_cap(tmp_path: Path) -> None:
    """The baseline the cap must not disturb: a cell with no recorded attempts is
    below any positive cap, so it derives exactly as it would with no cap."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)

    assert _derive(db, data, max_attempts=5) == ("scotus/1",)


def test_a_cell_at_the_cap_is_not_re_derived(tmp_path: Path) -> None:
    """The poison-pill backstop. Once every predictor's cell for the event has hit
    the attempt cap the event is no longer owed, so a cell that fails every attempt
    cannot re-derive forever — which a stamp-free deriver alone would allow."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        _fail_cell(data, "scotus", 1, predictor.id, EVENT, times=3)

    assert _derive(db, data, max_attempts=3) == (), "all cells exhausted the cap"

    # The cap is the only thing holding it back: raise the ceiling and the same
    # under-cap cells are owed again (they are still unpredicted).
    assert _derive(db, data, max_attempts=4) == ("scotus/1",)


def test_a_fully_covered_sibling_event_is_dropped_and_the_owed_one_kept(tmp_path: Path) -> None:
    """Per-event narrowing on a **funded** case, where no cohort bound applies. The
    entry carries only the events some predictor still owes: an event every engine
    has covered is dropped even though its sibling keeps the case in the backlog.
    This changes no cell — the matrix's per-(predictor, event) skip would drop
    those anyway — it keeps the fan-out from being handed an event that would
    arrive empty."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    _open_case(db, "scotus", 1, event_id=CVSG_EVENT, stage=Stage.cert, kind=EventKind.order)
    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        seed_prediction(data, "scotus", 1, EVENT, predictor_id=predictor.id)

    assert _entries(db, data) == [{"court": "scotus", "docket": 1, "events": [CVSG_EVENT]}]


def test_an_attempt_capped_sibling_event_is_dropped_stricter_than_the_sweep(
    tmp_path: Path,
) -> None:
    """The second narrowing ground, and the one that is *not* a no-op. An event
    whose every still-missing predictor is attempt-capped is dropped, while a
    sibling under the cap keeps the case — a stricter reading than the live sweep,
    whose owed check is per case and would queue both. Deliberate: an unattended
    lane writes no debounce stamp, so a cell failing every attempt would otherwise
    be re-derived every cycle forever."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    _open_case(db, "scotus", 1, event_id=CVSG_EVENT, stage=Stage.cert, kind=EventKind.order)
    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        _fail_cell(data, "scotus", 1, predictor.id, EVENT, times=3)

    assert _entries(db, data, max_attempts=3) == [
        {"court": "scotus", "docket": 1, "events": [CVSG_EVENT]}
    ]
    # The cap is the only thing dropping it: raise the ceiling and both return.
    assert _entries(db, data, max_attempts=4) == [
        {"court": "scotus", "docket": 1, "events": [CVSG_EVENT, EVENT]}
    ]


def test_the_cap_is_per_cell_a_sibling_predictor_is_still_owed(tmp_path: Path) -> None:
    """Per-(predictor, event) granularity: one engine hitting the cap must not
    suppress a sibling still owed the same event — the reason the cap keys on cell
    identity rather than a coarse per-case counter."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    _fail_cell(
        data, "scotus", 1, predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)[0].id, EVENT, times=3
    )

    assert _derive(db, data, max_attempts=3) == ("scotus/1",)


def test_the_deriver_never_indexes_the_whole_court(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Candidates come from the open-event set, not from a whole-court index.

    Peak memory must scale with the work (cases holding an open event) rather than
    with the corpus, whose SCOTUS slice is hundreds of thousands of rows and only
    grows. `iter_rows` is the whole-court walk — the walk the live sweep does take
    — so making it fatal is what pins the property; a fixture-sized test cannot
    observe the memory itself.
    """
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)

    def _fail(*args: object, **kwargs: object) -> object:
        raise AssertionError("derive_predict_backlog must not walk every row in the court")

    monkeypatch.setattr(corpus, "iter_rows", _fail)
    assert _derive(db, data) == ("scotus/1",)


def test_an_open_event_whose_case_row_is_absent_is_skipped(tmp_path: Path) -> None:
    """An open event with no `cases` row cannot be scope-checked or funded, so it
    is not a candidate — absence must stay a skip rather than becoming a crash."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    with corpus.connect(db) as conn:
        conn.execute("DELETE FROM cases WHERE case_id = ?", ("scotus/1",))
        conn.commit()

    assert _derive(db, data) == ()


def test_the_deriver_reads_through_a_read_only_connection_and_stamps_nothing(
    tmp_path: Path,
) -> None:
    """The scan alone: it finds the owed forecast and leaves `predict_queued_at`
    untouched. That is the contract the predict stage's own schedule depends on —
    it runs outside the writer jobs, so it holds no corpus-write credentials and
    could not stamp even if it wanted to."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)

    with corpus.connect_readonly(db) as conn:
        backlog = derive_predict_backlog(
            conn, data, PREDICTORS, cap=25, max_attempts=5, today=date(2026, 7, 20)
        )

    assert [entry.as_queue_entry() for entry in backlog.entries] == [
        {"court": "scotus", "docket": 1, "events": [EVENT]}
    ]
    assert backlog.case_ids == ("scotus/1",)
    assert backlog.day == date(2026, 7, 20)
    with corpus.connect_readonly(db) as conn:
        row = corpus.get_row(conn, "scotus/1")
    assert row is not None
    assert row.predict_queued_at is None


def test_a_stamp_free_derivation_repeats_until_the_prediction_lands(tmp_path: Path) -> None:
    """Without a debounce stamp the same backlog re-derives every cycle — and that
    is correct, not a leak. Idempotency comes from the ledger the scan reads: the
    moment the predictions are committed, the deriver goes quiet on its own."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)

    # Same day, same cycle, twice over: no stamp means no self-debounce.
    assert _derive(db, data) == ("scotus/1",)
    assert _derive(db, data) == ("scotus/1",)

    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        seed_prediction(data, "scotus", 1, EVENT, predictor_id=predictor.id)
    assert _derive(db, data) == ()


def test_a_stamp_the_pull_lane_wrote_today_does_not_hold_the_derivation_back(
    tmp_path: Path,
) -> None:
    """The pull and live lanes stamp a queued case and mint nothing, so the stamp
    must not hold this, the only minting lane, off it. The live channel re-stamps
    an active docket on each day's first poll, usually before the day's scheduled
    rounds, so a same-day hold would skip that case at every round while its
    docket moved."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    for day in (date(2026, 7, 20), date(2026, 7, 21)):
        with corpus.connect(db) as conn:
            corpus.stamp_predict_queued(conn, ["scotus/1"], day)
        assert _derive(db, data, today=day) == ("scotus/1",)


def _snapshot(db: Path, case_id: str, *descriptions: str) -> None:
    """Store one snapshot whose docket entries read ``descriptions`` in order."""
    with corpus.connect(db) as conn:
        corpus.upsert_snapshot(
            conn,
            case_id,
            FRESH,
            {"docket_entries": [{"description": text} for text in descriptions]},
        )


def test_a_docket_whose_snapshot_shows_the_outcome_is_held_not_derived(
    tmp_path: Path,
) -> None:
    """The live routing diverts a decided-looking docket without recording why, so
    the backlog asks the snapshot itself, with the scan provisioning refuses a
    forward cell on. A case whose every owed event is answered is held and counted;
    a sibling whose snapshot discloses nothing is derived as before."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    _snapshot(db, "scotus/1", "Petition for a writ of certiorari filed.", "Judgment Issued.")
    _open_case(db, "scotus", 2)
    _snapshot(db, "scotus/2", "Petition for a writ of certiorari filed.")

    backlog = _backlog(db, data)
    assert backlog.case_ids == ("scotus/2",)
    assert backlog.held_decided == 1
    ((case_id, event_id, reason),) = backlog.decided_events
    assert (case_id, event_id) == ("scotus/1", EVENT)
    assert "Judgment Issued." in reason


def test_the_decided_hold_is_keyed_per_event_so_a_grant_never_holds_the_merits_event(
    tmp_path: Path,
) -> None:
    """The grant order that answers a cert event is the one that opens the merits
    proceeding, so a case-level scan would hold every granted docket's merits
    forecast. The scan is asked per event, and on the merits event only a judgment
    counts as disclosure."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(
        db,
        "scotus",
        1,
        event_id="evt-order-judgment",
        stage=Stage.merits,
        kind=EventKind.order,
        granted_on=date(2026, 6, 1),
    )
    _snapshot(db, "scotus/1", "Petition for a writ of certiorari filed.", "Petition GRANTED.")

    backlog = _backlog(db, data)
    assert backlog.case_ids == ("scotus/1",)
    assert (backlog.held_decided, backlog.decided_events) == (0, ())


def test_a_replay_bound_holds_exactly_what_the_round_held(tmp_path: Path) -> None:
    """The content store keeps every dated snapshot and is not versioned with the
    blob, so a replay reading "the newest snapshot" sees disclosures stored after
    the round ran. Under the as-of bound the decided hold reads the newest
    snapshot on or before the round's day: a grant stored after it is ignored and
    the case is derived, as it was; a disclosure on the day itself still holds."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)
    _open_case(db, "scotus", 2)
    with corpus.connect(db) as conn:
        corpus.upsert_snapshot(
            conn, "scotus/1", FRESH, {"docket_entries": [{"description": "Petition filed."}]}
        )
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            TODAY + timedelta(days=5),
            {"docket_entries": [{"description": "Judgment Issued."}]},
        )
        corpus.upsert_snapshot(
            conn, "scotus/2", TODAY, {"docket_entries": [{"description": "Judgment Issued."}]}
        )

    live = _backlog(db, data)
    assert (live.case_ids, live.held_decided) == ((), 2)

    with corpus.snapshots_as_of(TODAY) as bound:
        replay = _backlog(db, data)
    assert replay.case_ids == ("scotus/1",)
    assert [(case, event) for case, event, _ in replay.decided_events] == [("scotus/2", EVENT)]
    assert {
        (read["case_id"], read["snapshot_date"])
        for read in bound.as_json()["reads"]
        if read["shape"] == "any"
    } == {("scotus/1", FRESH.isoformat()), ("scotus/2", TODAY.isoformat())}


# --- the predict stage's second input mode, through the CLI ---


def _flat(output: str) -> str:
    """CLI output with ANSI styling stripped and runs of whitespace collapsed.

    Typer renders a refusal inside a bordered box, wrapping the message at the
    frame width, so a phrase that is contiguous in the source is split across
    lines here — and on a CI runner rich emits color escapes mid-phrase, so a
    substring match must strip them too.
    """
    plain = re.sub(r"\x1b\[[0-9;]*m", "", output)
    return " ".join(plain.replace("│", " ").split())


def _cli_env(tmp_path: Path, *dockets: int, provisioned: bool = True) -> dict[str, str]:
    """A hermetic config + corpus holding one predict candidate per docket.

    Every path is under ``tmp_path`` and every setting the derivation reads is
    named explicitly, so the run cannot fall through to an ambient corpus — a
    backlog mode that reads the checkout's real corpus would scan production
    state from inside the unit suite, and would pass or fail on whether the
    machine happened to have pulled one.
    """
    config_root = tmp_path / "config"
    config_root.mkdir(exist_ok=True)
    (config_root / "predictors.yaml").write_text((_REPO_CONFIG / "predictors.yaml").read_text())
    (config_root / "evaluators.yaml").write_text((_REPO_CONFIG / "evaluators.yaml").read_text())
    (config_root / "tracking.yaml").write_text("predict:\n  scope: scotus_docket\n")
    corpus_root = tmp_path / "corpus"
    for docket in dockets:
        # Polled today, not on this module's fixed fixture date: a CLI run reads
        # the wall clock, so a fixture stamp would age past the freshness bound
        # and every case would be held stale for a reason no test meant to set.
        _open_case(
            corpus.corpus_db_path(corpus_root),
            "scotus",
            docket,
            provisioned=provisioned,
            polled_on=date.today(),
        )
    return {
        "FEDCOURTS_CONFIG_ROOT": str(config_root),
        "FEDCOURTS_CORPUS_ROOT": str(corpus_root),
        "FEDCOURTS_DATA_ROOT": str(tmp_path / "data"),
    }


def test_predict_matrix_with_no_body_file_derives_its_cases_from_the_backlog(
    tmp_path: Path,
) -> None:
    """The scheduled mode: given no case list at all, the fan-out is the
    forecasts committed state still owes — the derivation a run-predict
    schedule consumes."""
    env = _cli_env(tmp_path, 24001, 24002)

    result = runner.invoke(app, ["predict-matrix", "--run-id", "RID"], env=env)

    assert result.exit_code == 0, result.output
    cells = json.loads(result.stdout)["include"]
    minted = {(c["docket"], c["predictor_id"]) for c in cells}
    assert minted == {
        (docket, predictor.id)
        for docket in (24001, 24002)
        for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)
    }


def test_predict_plan_takes_the_backlog_mode_too(tmp_path: Path) -> None:
    """The dry run of the scheduled fan-out: the same derivation, reported rather
    than minted, so a maintainer can read what a cron would spend before it does."""
    env = _cli_env(tmp_path, 24001)

    result = runner.invoke(app, ["predict-plan", "--run-id", "RID"], env=env)

    assert result.exit_code == 0, result.output
    plan = json.loads(result.stdout)
    assert {cell["docket"] for cell in plan["would_mint"]} == {24001}


def _disclosed_after(env: dict[str, str], docket: int, *, stored_on: date) -> None:
    """Store a judgment-disclosing snapshot for ``docket`` dated ``stored_on``."""
    with corpus.connect(corpus.corpus_db_path(Path(env["FEDCOURTS_CORPUS_ROOT"]))) as conn:
        corpus.upsert_snapshot(
            conn,
            f"scotus/{docket}",
            stored_on,
            {"docket_entries": [{"description": "Judgment Issued."}]},
        )


def test_predict_plan_as_of_replays_the_round_rather_than_reading_the_live_store(
    tmp_path: Path,
) -> None:
    """A snapshot stored after the as-of day does not reach a replayed plan: the
    live plan holds the case on it, the replay derives it, and only the replay
    carries the `snapshot_bound` block naming what it read."""
    env = _cli_env(tmp_path, 24001)
    _disclosed_after(env, 24001, stored_on=date.today())
    as_of = date.today() - timedelta(days=1)

    live = runner.invoke(app, ["predict-plan", "--run-id", "RID"], env=env)
    replay = runner.invoke(
        app, ["predict-plan", "--run-id", "RID", "--as-of", as_of.isoformat()], env=env
    )

    assert live.exit_code == 0, live.output
    assert replay.exit_code == 0, replay.output
    live_plan, replay_plan = json.loads(live.stdout), json.loads(replay.stdout)
    assert live_plan["would_mint"] == []
    assert "snapshot_bound" not in live_plan
    assert {cell["docket"] for cell in replay_plan["would_mint"]} == {24001}
    assert replay_plan["snapshot_bound"] == {
        "as_of": as_of.isoformat(),
        "reads": [{"case_id": "scotus/24001", "shape": "any", "snapshot_date": None}],
    }


def test_predict_plan_as_of_blob_bounds_by_the_newest_pull_stamp(tmp_path: Path) -> None:
    """`--as-of blob` reads the blob's own vintage, so a replay needs nothing but
    the blob a round read."""
    env = _cli_env(tmp_path, 24001)
    stamp = date.today() - timedelta(days=1)
    with corpus.connect(corpus.corpus_db_path(Path(env["FEDCOURTS_CORPUS_ROOT"]))) as conn:
        conn.execute("UPDATE cases SET last_pulled = ?", (stamp.isoformat(),))
        conn.commit()
    _disclosed_after(env, 24001, stored_on=date.today())

    result = runner.invoke(app, ["predict-plan", "--run-id", "RID", "--as-of", "blob"], env=env)

    assert result.exit_code == 0, result.output
    plan = json.loads(result.stdout)
    assert plan["snapshot_bound"]["as_of"] == stamp.isoformat()
    assert {cell["docket"] for cell in plan["would_mint"]} == {24001}


@pytest.mark.parametrize(
    ("value", "message"),
    [("yesterday", "takes YYYY-MM-DD or `blob`"), ("blob", "carries no pull stamp")],
)
def test_predict_plan_refuses_an_as_of_it_cannot_resolve(
    tmp_path: Path, value: str, message: str
) -> None:
    """An unresolvable bound is refused, never read as no bound: a replay that fell
    back to live reads would be the defect the flag removes."""
    env = _cli_env(tmp_path, 24001)

    result = runner.invoke(app, ["predict-plan", "--run-id", "RID", "--as-of", value], env=env)

    assert result.exit_code != 0
    assert '"would_mint"' not in result.stdout
    assert message in _flat(result.output)


def test_the_backlog_mode_writes_no_debounce_stamp(tmp_path: Path) -> None:
    """The mode must not write the corpus at all: it runs outside the writer jobs,
    which hold the only corpus-write credentials. `predict_queued_at` is the write
    it would otherwise inherit from the live lane, so its absence is asserted
    directly — and the database file's digest with it, since a stray write
    elsewhere in the scan would not move the stamp."""
    env = _cli_env(tmp_path, 24001)
    db = corpus.corpus_db_path(Path(env["FEDCOURTS_CORPUS_ROOT"]))
    digest = hashlib.sha256(db.read_bytes()).hexdigest()

    minted = runner.invoke(app, ["predict-matrix", "--run-id", "RID"], env=env)

    assert minted.exit_code == 0, minted.output
    # Write-freedom *on a run that did the work*: without this, a regression that
    # derived an empty backlog would leave the test green while destroying what it
    # claims to protect.
    assert json.loads(minted.stdout)["include"]
    with corpus.connect_readonly(db) as conn:
        row = corpus.get_row(conn, "scotus/24001")
    assert row is not None
    assert row.predict_queued_at is None
    assert hashlib.sha256(db.read_bytes()).hexdigest() == digest


def test_a_body_file_still_wins_over_the_backlog(tmp_path: Path) -> None:
    """A body file names the fan-out outright, so it takes precedence: the cases
    are the body's, and the backlog is never consulted."""
    env = _cli_env(tmp_path, 24001, 24002)
    body = tmp_path / "issue-body.md"
    body.write_text(
        'Trigger.\n\n```json\n{"court": "scotus", "docket": 24001, "events": ["'
        + EVENT
        + '"]}\n```\n'
    )

    result = runner.invoke(
        app, ["predict-matrix", "--run-id", "RID", "--body-file", str(body)], env=env
    )

    assert result.exit_code == 0, result.output
    assert {c["docket"] for c in json.loads(result.stdout)["include"]} == {24001}


@pytest.mark.parametrize(
    "flags",
    [
        ["--court", "scotus"],
        ["--docket", "24001"],
        ["--event", EVENT],
    ],
)
def test_a_half_named_case_is_refused_rather_than_widened_to_the_backlog(
    tmp_path: Path, flags: list[str]
) -> None:
    """Silence is what selects the backlog mode, so a dropped `--docket` would
    otherwise turn one intended case into a whole-backlog fan-out. That is the one
    typo whose blast radius is model spend, so each half-named form is an error."""
    env = _cli_env(tmp_path, 24001)

    result = runner.invoke(app, ["predict-matrix", "--run-id", "RID", *flags], env=env)

    assert result.exit_code != 0
    assert '"include"' not in result.stdout
    assert "go together" in _flat(result.output) or "--event names" in _flat(result.output)


def test_the_backlog_mode_refuses_a_read_in_place_corpus_backend(tmp_path: Path) -> None:
    """The scan is one pass over every open event plus a point query per candidate
    — the opposite shape from the point lookups a named-case run makes, and so the
    opposite backend. Refused here rather than discovered as a range-request storm
    on an unattended run."""
    env = _cli_env(tmp_path, 24001)

    result = runner.invoke(
        app,
        ["predict-matrix", "--run-id", "RID"],
        env={**env, "FEDCOURTS_CORPUS_BACKEND": "ranged"},
    )

    assert result.exit_code != 0
    assert "cannot be derived over" in _flat(result.output)


def test_the_backlog_mode_refuses_a_corpus_backend_with_no_query_surface(tmp_path: Path) -> None:
    """A backend with no queryable connection is refused by the same gate, and for
    the stronger reason: it could not serve the scan at all. It fails loudly rather
    than falling back to a local file the runner may never have pulled."""
    env = _cli_env(tmp_path, 24001)

    result = runner.invoke(
        app,
        ["predict-matrix", "--run-id", "RID"],
        env={**env, "FEDCOURTS_CORPUS_BACKEND": "service"},
    )

    assert result.exit_code != 0
    assert "cannot be derived over" in _flat(result.output)


def test_the_cli_reports_the_held_count_on_stderr(tmp_path: Path) -> None:
    """The held cases reach the operator, on stderr — stdout carries only the
    matrix JSON. An empty fan-out and one whose every case is waiting on
    provisioning are different operational facts, and only the second says the
    lane is blocked on run-pull rather than done."""
    env = _cli_env(tmp_path, 24001, 24002, provisioned=False)

    result = runner.invoke(app, ["predict-matrix", "--run-id", "RID"], env=env)

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["include"] == []
    assert "held 2 owed case(s) the pull lane has never queued" in _flat(result.stderr)


def test_the_cli_stays_quiet_when_nothing_is_held(tmp_path: Path) -> None:
    """The complement, so the line means something: a fully provisioned backlog
    reports no held cases at all rather than a zero."""
    env = _cli_env(tmp_path, 24001)

    result = runner.invoke(app, ["predict-matrix", "--run-id", "RID"], env=env)

    assert result.exit_code == 0, result.output
    assert "held" not in _flat(result.stderr)
    # The summary line still runs, and names which store answered the probe — a
    # mis-set split flag is otherwise invisible in the plan output.
    assert "1 case(s) owed a forecast" in _flat(result.stderr)
    assert "resolve against the corpus blob" in _flat(result.stderr)


def test_the_backlog_mode_refuses_an_unreachable_content_store(tmp_path: Path) -> None:
    """Under the corpus-split mode the blob holds no documents, so an unbuilt
    casestore transport answers every provisioning probe false — and the transport
    build swallows its own failure by design, so nothing raises. The derivation
    would hold every case and return empty, reading exactly like a drained queue.
    Refused instead, on the same principle as the absent corpus."""
    env = _cli_env(tmp_path, 24001)

    with casestore.transport_override(None):
        result = runner.invoke(
            app,
            ["predict-matrix", "--run-id", "RID"],
            env={**env, "FEDCOURTS_CORPUS_SPLIT": "1"},
        )

    assert result.exit_code != 0
    assert "no content store could be reached" in _flat(result.output)


def test_a_reachable_content_store_serves_the_split_mode_derivation(tmp_path: Path) -> None:
    """The refusal is about reachability, not about the split mode: with a store
    that actually holds the case's documents the derivation runs, and the
    provisioning predicate is answered from the store rather than the blob."""
    env = _cli_env(tmp_path, 24001, provisioned=False)
    transport = casestore.InMemoryObjectTransport()
    casestore.write_documents(
        transport,
        "scotus/24001",
        [
            corpus.CaseDocument(
                case_id="scotus/24001",
                kind="petition",
                url="https://example.invalid/p",
                fetched_at=date(2026, 7, 1),
                text="stored in the content store, not the blob",
            )
        ],
    )

    with casestore.transport_override(transport):
        result = runner.invoke(
            app,
            ["predict-matrix", "--run-id", "RID"],
            env={**env, "FEDCOURTS_CORPUS_SPLIT": "1"},
        )

    assert result.exit_code == 0, result.output
    assert {c["docket"] for c in json.loads(result.stdout)["include"]} == {24001}
    # And the summary names the store that answered, so a mis-set split flag is
    # visible in the plan output rather than an unexplained short fan-out.
    assert "resolve against the content store" in _flat(result.stderr)


def test_the_backlog_mode_refuses_an_absent_corpus(tmp_path: Path) -> None:
    """For an unattended lane, "nothing is owed" and "no corpus on disk" must not
    be the same output — an empty fan-out from a runner that never pulled reads
    exactly like a drained backlog."""
    env = _cli_env(tmp_path, 24001)
    corpus.corpus_db_path(Path(env["FEDCOURTS_CORPUS_ROOT"])).unlink()

    result = runner.invoke(app, ["predict-matrix", "--run-id", "RID"], env=env)

    assert result.exit_code != 0
    assert "corpus-pull" in _flat(result.output)


# --- The pre-freeze re-predict rule ------------------------------------------
#
# The owed check above is version-blind, which is a hole a predictor-half
# re-bless opens: an event whose whole committed cohort carries de-counted digests
# is reported covered while holding forecasts no claimable board will ever
# count. These exercise the rule that re-owes it — and, just as importantly,
# every case it must refuse.

#: The register's cert baseline, whose declared moment is the first
#: distribution. The rule is keyed on the *declared* moment, so these fixtures
#: use the real id rather than this module's undeclared `EVENT`.
BASELINE_EVENT = "evt-petition-disposition"

#: A conference still ahead of `TODAY`, and one already behind it — the
#: distribution moment's open/closed boundary.
FUTURE_CONFERENCE = date(2026, 8, 7)
PAST_CONFERENCE = date(2026, 7, 10)


def _decounted_cohort(
    data: Path,
    docket: int,
    *,
    event_id: str = BASELINE_EVENT,
    frozen_predictors: tuple[str, ...] = (),
    stamp: ProcessVersion | None = None,
) -> None:
    """Commit one prediction per enabled predictor, all but ``frozen_predictors`` de-counted."""
    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        seed_prediction(
            data,
            "scotus",
            docket,
            event_id,
            predictor_id=predictor.id,
            frozen=predictor.id in frozen_predictors,
            stamp=None if predictor.id in frozen_predictors else stamp,
        )


def _reopened(backlog: PredictBacklog) -> dict[str, tuple[str, ...]]:
    return {entry.case_id: entry.reopened for entry in backlog.entries}


def test_an_event_whose_whole_cohort_is_decounted_is_re_owed(tmp_path: Path) -> None:
    """The rule itself. Every predictor has predicted the event, so the
    version-blind owed check reports nothing due — yet no cell it holds is in the
    frozen partition, so when the event resolves the whole cohort is dropped from
    the board and the event is consumed for nothing."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
    _decounted_cohort(data, 1)

    backlog = _backlog(db, data)

    assert backlog.case_ids == ("scotus/1",)
    assert _reopened(backlog) == {"scotus/1": (BASELINE_EVENT,)}
    assert backlog.entries[0].events == (BASELINE_EVENT,)
    assert backlog.reowed_events == 1


def test_a_decounted_digest_reads_the_same_as_an_unstamped_cell(tmp_path: Path) -> None:
    """The two ways out of the frozen partition are one condition. An unstamped
    shakedown cell carries no digest; a de-counted cell carries one the current
    freeze no longer blesses. `is_frozen` rejects both, and so does this rule."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
    _decounted_cohort(data, 1, stamp=decounted_stamp())

    assert _reopened(_backlog(db, data)) == {"scotus/1": (BASELINE_EVENT,)}


def test_a_predictor_holding_a_blessed_cell_is_not_re_owed_one(tmp_path: Path) -> None:
    """The rule buys a blessed cell where there is none, never a second one. With
    every engine already inside the partition there is nothing to repair, and the
    event drops out of the backlog entirely."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
    _decounted_cohort(
        data,
        1,
        frozen_predictors=tuple(p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)),
    )

    assert _backlog(db, data).case_ids == ()


def test_a_partly_blessed_cohort_re_mints_only_its_decounted_half(tmp_path: Path) -> None:
    """Per (predictor, event), not per event: an engine that already re-ran under
    the blessed process keeps its cell, and only the engines still on a de-counted
    digest are minted again."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
    blessed = predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)[0].id
    _decounted_cohort(data, 1, frozen_predictors=(blessed,))

    backlog = _backlog(db, data)
    assert _reopened(backlog) == {"scotus/1": (BASELINE_EVENT,)}

    # The event is re-owed, and the fan-out decides the engines: the blessed one
    # is skipped exactly as an already-predicted cell always was.
    case = CaseRequest("scotus", 1, (BASELINE_EVENT,), reopen_events=(BASELINE_EVENT,))
    minted = predict_matrix(PREDICTORS, [case], "RID", data)["include"]
    assert {cell["predictor_id"] for cell in minted} == {
        p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)
    } - {blessed}


def test_an_event_the_ledger_already_resolved_is_not_re_owed(tmp_path: Path) -> None:
    """A recorded outcome ends the forecast. The rule adds forward cells only, so
    it defers to the same record-side gate the fan-out applies."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
    _decounted_cohort(data, 1)
    # The gate reads the file's existence, not its body.
    outcome = CasePaths(data, "scotus", 1).event(BASELINE_EVENT).outcome
    outcome.parent.mkdir(parents=True, exist_ok=True)
    outcome.write_text("{}")

    assert _backlog(db, data).case_ids == ()


def test_a_case_decided_in_the_corpus_without_an_outcome_yet_is_not_re_owed(
    tmp_path: Path,
) -> None:
    """The maintainer's hard caveat, and the one exclusion a version-blind reading
    would miss. The live channel polls a docket as decided before it writes the
    outcome, so between the two the corpus says decided and the ledger says open.
    A cell minted in that window is a replay wearing forward clothing — with
    unrestricted retrieval over an answer that is already public."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(
        db,
        "scotus",
        1,
        event_id=BASELINE_EVENT,
        conference=FUTURE_CONFERENCE,
        granted_on=date(2026, 7, 15),
    )
    _decounted_cohort(data, 1)

    assert _backlog(db, data).case_ids == ()


def test_the_cert_arrival_moment_is_not_re_owed(tmp_path: Path) -> None:
    """Its whole contract is "forecast at docketing, before any distribution or
    docket-acquired signal exists". A cell minted now would not be a late forecast
    of that moment but a forecast of a different one — the moment is gone, and only
    the original cell ever observed it."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    arrival = "evt-petition-arrival-disposition"
    _open_case(db, "scotus", 1, event_id=arrival, stage=Stage.cert, conference=FUTURE_CONFERENCE)
    _decounted_cohort(data, 1, event_id=arrival)

    assert (Stage.cert, Moment.arrival) not in REPREDICT_MOMENTS
    assert _backlog(db, data).case_ids == ()


def test_a_distribution_whose_conference_has_passed_is_not_re_owed(tmp_path: Path) -> None:
    """The distribution cell forecasts the conference the petition is distributed
    for. Once that conference is behind us the order list has issued or the
    petition relisted, and a cell minted now answers a different question from the
    one the de-counted cells answered."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=PAST_CONFERENCE)
    _decounted_cohort(data, 1)
    # The docket shows the conference sat on the petition: nothing took it off.
    _store_docket(db, PAST_CONFERENCE, "DISTRIBUTED for Conference of 7/10/2026.")

    assert _backlog(db, data).case_ids == ()
    # …and the same case with the conference still ahead is re-owed, so the
    # refusal is the date and nothing else about the fixture.
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
    assert _backlog(db, data).case_ids == ("scotus/1",)


def _store_docket(db: Path, stored: date, *distributions: str, extra: str | None = None) -> None:
    """Store a live payload for `scotus/1`: the petition, its distributions, one more entry."""
    entries = [{"Date": "May 01 2026", "Text": "Petition for a writ of certiorari filed."}]
    entries += [{"Date": "Jun 10 2026", "Text": text} for text in distributions]
    if extra is not None:
        entries.append({"Date": "Jun 20 2026", "Text": extra})
    with corpus.connect(db) as conn:
        corpus.upsert_snapshot(conn, "scotus/1", stored, {"ProceedingsandOrder": entries})


def test_a_distribution_is_not_re_owed_on_its_conference_day(tmp_path: Path) -> None:
    """The conference day counts as sat, on the re-predict path as on first
    admission: the conference sits that morning and the cell would run after it."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=TODAY)
    _decounted_cohort(data, 1)
    _store_docket(db, TODAY, "DISTRIBUTED for Conference of 7/20/2026.")
    assert _backlog(db, data).case_ids == ()


def test_a_petition_taken_off_its_past_conference_is_still_re_owed(tmp_path: Path) -> None:
    """The re-predict bound is the first-time admission's own: a conference that
    did not consider the petition — a call for response entered after the
    distribution took it off — leaves the distribution moment open."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=PAST_CONFERENCE)
    _decounted_cohort(data, 1)
    entries = [
        {"Date": "May 01 2026", "Text": "Petition for a writ of certiorari filed."},
        {"Date": "Jun 10 2026", "Text": "DISTRIBUTED for Conference of 7/10/2026."},
        {"Date": "Jun 20 2026", "Text": "Response Requested. (Due July 20, 2026)"},
    ]
    with corpus.connect(db) as conn:
        corpus.upsert_snapshot(conn, "scotus/1", PAST_CONFERENCE, {"ProceedingsandOrder": entries})
    assert _backlog(db, data).case_ids == ("scotus/1",)


def test_the_moment_allow_list_holds_merits_out_and_is_one_edit_from_taking_them(
    tmp_path: Path,
) -> None:
    """Merits moments resolve months out, so the rule *would* apply to them — they
    are held out because that is spend now for a board population a Term away, a
    funding call rather than a correctness one. The table is the whole switch."""
    assert (Stage.merits, Moment.grant) not in REPREDICT_MOMENTS
    assert (Stage.merits, Moment.briefed) not in REPREDICT_MOMENTS
    assert {
        (Stage.cert, Moment.distribution),
        (Stage.cert, Moment.cvsg),
        (Stage.interim, Moment.arrival),
        (Stage.interim, Moment.response_requested),
    } == REPREDICT_MOMENTS
    # A switched-off moment mints no cell, so there is nothing to re-owe at it.
    switched_on = {
        (spec.stage, spec.moment) for spec in moments.DECLARED_MOMENTS if spec.forecastable
    }
    assert switched_on >= REPREDICT_MOMENTS

    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(
        db,
        "scotus",
        1,
        event_id="evt-order-judgment",
        kind=EventKind.order,
        stage=Stage.merits,
        granted_on=date(2026, 7, 1),
        conference=FUTURE_CONFERENCE,
    )
    _decounted_cohort(data, 1, event_id="evt-order-judgment")

    assert _backlog(db, data).case_ids == ()


def test_re_owed_cases_are_ordered_after_never_predicted_ones(tmp_path: Path) -> None:
    """The rule must never starve the ordinary backlog. Stalest-first would put the
    re-owed case first here; the grouping puts the never-predicted one in front of
    it, so a cap truncates from the re-owed end."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    # The re-owed case is the *staler* of the two, so candidate order alone
    # would lead with it.
    _open_case(
        db,
        "scotus",
        1,
        event_id=BASELINE_EVENT,
        conference=FUTURE_CONFERENCE,
        polled_on=TODAY - timedelta(days=5),
    )
    _decounted_cohort(data, 1)
    _open_case(db, "scotus", 2, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)

    assert _derive(db, data) == ("scotus/2", "scotus/1")
    # And under a cap of one it is the never-predicted case that survives.
    assert _derive(db, data, cap=1) == ("scotus/2",)


def test_within_a_case_the_never_predicted_events_lead(tmp_path: Path) -> None:
    """The same priority at the event grain, so a downstream reader that truncates
    an event list keeps the ordinary backlog first."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
    with corpus.connect(db) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id=CVSG_EVENT,
                    case_id="scotus/1",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.cert,
                    title="CVSG",
                    resolved=False,
                )
            ],
        )
    _decounted_cohort(data, 1)

    entry = _backlog(db, data).entries[0]
    assert entry.events == (CVSG_EVENT, BASELINE_EVENT)
    assert entry.reopened == (BASELINE_EVENT,)


def test_a_salience_declined_case_is_re_owed_its_decounted_cohort(tmp_path: Path) -> None:
    """The funding gate's one widening. A case the salience round declined still
    carries pre-freeze cells on a forward event, and leaving them there is not a
    saving: the event is graded when it resolves and every result is dropped as
    out of frozen scope. So the re-predict rule is the second admission ground at
    the cohort narrowing, and the forward cohort is re-predicted whole rather than
    on its funded half."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(
        db,
        "scotus",
        1,
        event_id=BASELINE_EVENT,
        selected=False,
        conference=FUTURE_CONFERENCE,
    )
    _decounted_cohort(data, 1)

    backlog = _backlog(db, data)

    assert backlog.case_ids == ("scotus/1",)
    assert _reopened(backlog) == {"scotus/1": (BASELINE_EVENT,)}
    assert backlog.entries[0].events == (BASELINE_EVENT,)


def test_a_declined_case_earns_nothing_on_an_event_the_rule_does_not_re_owe(
    tmp_path: Path,
) -> None:
    """The widening reaches the re-predict cohort and stops there. An event no
    predictor has forecast is not re-owed — the rule's ledger gate is false with no
    runs at all — so a declined case admitted for its de-counted cohort still earns no
    brand-new spend on its other events, and the salience selection itself does not
    move.

    The second event is the register's **declared** CVSG moment, which the rule
    allows unconditionally: an entry-pinned or undeclared id would be refused at
    gate 2 and the ledger gate this test exists for would never be asked."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(
        db,
        "scotus",
        1,
        event_id=BASELINE_EVENT,
        selected=False,
        conference=FUTURE_CONFERENCE,
    )
    # A second open event on the same declined case, at an allow-listed moment,
    # carrying no cohort at all.
    with corpus.connect(db) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id=CVSG_EVENT,
                    case_id="scotus/1",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.cert,
                    title="CVSG",
                    resolved=False,
                )
            ],
        )

    assert _backlog(db, data).case_ids == (), "declined, nothing de-counted: not a candidate"

    _decounted_cohort(data, 1)
    entry = _backlog(db, data).entries[0]
    assert entry.events == (BASELINE_EVENT,), "the never-predicted event stays out"
    assert entry.reopened == (BASELINE_EVENT,)


def test_a_declined_case_whose_re_owed_event_also_misses_an_engine_still_orders_last(
    tmp_path: Path,
) -> None:
    """The widening moves no priority even in the mixed state. A declined case whose
    re-owed event *also* misses an engine entirely — what a quota-failed engine
    leaves behind — is still work the funding gate declined, so it follows every
    case owed a never-predicted cell and gives way first under the cap. The missing
    engine is minted all the same: the fan-out's already-predicted skip never drops
    an engine holding nothing, so the cohort completes without the case being
    promoted."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    missing, *decounted = [p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)]
    _open_case(
        db,
        "scotus",
        1,
        event_id=BASELINE_EVENT,
        selected=False,
        conference=FUTURE_CONFERENCE,
        polled_on=FRESH - timedelta(days=2),
    )
    for predictor_id in decounted:
        seed_prediction(data, "scotus", 1, BASELINE_EVENT, predictor_id=predictor_id)
    _open_case(db, "scotus", 2, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)

    assert _derive(db, data) == ("scotus/2", "scotus/1")
    assert _derive(db, data, cap=1) == ("scotus/2",), "the declined case still gives way"

    entry = next(e for e in _backlog(db, data).entries if e.case_id == "scotus/1")
    assert entry.reopened == (BASELINE_EVENT,)
    case = CaseRequest("scotus", 1, entry.events, reopen_events=entry.reopened)
    minted = predict_matrix(PREDICTORS, [case], "RID", data)["include"]
    assert {cell["predictor_id"] for cell in minted} == {missing, *decounted}, (
        "every engine on the event, so the re-minted cohort is complete"
    )


def test_a_declined_case_re_owed_only_by_the_rule_orders_behind_never_predicted_work(
    tmp_path: Path,
) -> None:
    """The widening adds an admission ground and moves no priority. A declined case
    admitted on the rule alone is a re-owed-only entry like any other, so it
    follows every case owed a never-predicted cell and is the end that gives way
    under the cycle cap."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    # The declined case is the staler candidate, so only the ordering rule can
    # put the funded never-predicted one in front of it.
    _open_case(
        db,
        "scotus",
        1,
        event_id=BASELINE_EVENT,
        selected=False,
        conference=FUTURE_CONFERENCE,
        polled_on=FRESH - timedelta(days=2),
    )
    _decounted_cohort(data, 1)
    _open_case(db, "scotus", 2, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)

    assert _derive(db, data) == ("scotus/2", "scotus/1")
    assert _derive(db, data, cap=1) == ("scotus/2",), "the re-owed end gives way"


def test_the_plan_reports_re_owed_cells_in_their_own_bucket(tmp_path: Path) -> None:
    """A re-forecast of an event the ledger already covers is a spend decision, so
    the dry run a maintainer reads before the hold must show it as such rather than
    as an ordinary unpredicted cell."""
    # No docket from the helper: this case carries the register's declared
    # baseline alone, so every cell in the plan is one the rule re-owed.
    env = _cli_env(tmp_path)
    db = corpus.corpus_db_path(Path(env["FEDCOURTS_CORPUS_ROOT"]))
    _open_case(
        db,
        "scotus",
        24001,
        event_id=BASELINE_EVENT,
        polled_on=date.today(),
        conference=date.today() + timedelta(days=14),
    )
    _decounted_cohort(Path(env["FEDCOURTS_DATA_ROOT"]), 24001)

    result = runner.invoke(app, ["predict-plan", "--run-id", "RID"], env=env)

    assert result.exit_code == 0, result.output
    plan = json.loads(result.stdout)
    engines = len(predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY))
    assert plan["counts"]["cell_ledger"]["reowed_pre_freeze_cells"] == engines
    assert plan["counts"]["cell_ledger"]["dropped_already_predicted_cells"] == 0
    assert plan["counts"]["cell_ledger"]["would_mint_cells"] == engines
    assert {r["event_id"] for r in plan["reowed_pre_freeze"]} == {BASELINE_EVENT}
    assert "is de-counted, and the event is still" in plan["reowed_pre_freeze"][0]["reason"]
    assert "RE-OWED under the pre-freeze rule" in _flat(result.stderr)


@pytest.mark.parametrize("revoked", [False, True])
def test_a_supersession_re_owes_no_cell_and_a_revocation_re_owes_the_cohort(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, revoked: bool
) -> None:
    """The acceptance check for closed windows, read off the plan a maintainer sees.

    A cohort forecast inside the current windows, then a successor that closes
    them: the closed windows' cells still count, so ``predict-plan`` re-owes
    nothing. Revoke the closed windows instead and the same cohort is re-owed
    for every engine.
    """
    env = _cli_env(tmp_path)
    db = corpus.corpus_db_path(Path(env["FEDCOURTS_CORPUS_ROOT"]))
    _open_case(
        db,
        "scotus",
        24001,
        event_id=BASELINE_EVENT,
        polled_on=date.today(),
        conference=date.today() + timedelta(days=14),
    )
    live = process_version.COUNTING_WINDOWS
    assert live, "the live registry has windows to supersede"
    opened = live[0].opens
    cohort = ProcessVersion(
        label=live[0].label, digest=live[0].digest, stamped_at=opened + timedelta(days=1)
    )
    _decounted_cohort(Path(env["FEDCOURTS_DATA_ROOT"]), 24001, stamp=cohort)

    successor_at = opened + timedelta(days=10)
    closed = [
        window.model_copy(
            update={"closes": successor_at, "revoked_at": successor_at if revoked else None}
        )
        for window in live
    ]
    successor = CountingWindow(label="proc-next", digest="sha256:" + "c" * 64, opens=successor_at)
    set_windows(monkeypatch, *closed, successor)

    result = runner.invoke(app, ["predict-plan", "--run-id", "RID"], env=env)

    assert result.exit_code == 0, result.output
    plan = json.loads(result.stdout)
    engines = len(predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY))
    reowed = plan["counts"]["cell_ledger"]["reowed_pre_freeze_cells"]
    assert reowed == (engines if revoked else 0)


def test_the_plan_keeps_a_salience_declined_case_the_rule_re_owes(tmp_path: Path) -> None:
    """The deriver and the plan's scope backstop have to agree about the widening,
    or the run silently halves the cohort: the backstop reads the funding gate for
    itself, and a declined case it refused would be dropped whole after the
    derivation admitted it. The licence travels on the derivation's own
    ``reopen_events``, which is why a trigger body cannot reach this arm."""
    env = _cli_env(tmp_path)
    db = corpus.corpus_db_path(Path(env["FEDCOURTS_CORPUS_ROOT"]))
    _open_case(
        db,
        "scotus",
        24001,
        event_id=BASELINE_EVENT,
        selected=False,
        polled_on=date.today(),
        conference=date.today() + timedelta(days=14),
    )
    _decounted_cohort(Path(env["FEDCOURTS_DATA_ROOT"]), 24001)

    result = runner.invoke(app, ["predict-plan", "--run-id", "RID"], env=env)

    assert result.exit_code == 0, result.output
    plan = json.loads(result.stdout)
    engines = len(predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY))
    assert plan["counts"]["provenance"]["dropped_out_of_scope_cases"] == 0, (
        "the backstop must not drop a case the derivation admitted under the rule"
    )
    assert plan["counts"]["cell_ledger"]["reowed_pre_freeze_cells"] == engines
    assert plan["counts"]["cell_ledger"]["would_mint_cells"] == engines
    assert "for cohort completion" in _flat(result.stderr)


def test_an_event_with_one_missing_engine_and_two_decounted_ones_re_owes_both_arms(
    tmp_path: Path,
) -> None:
    """The two arms overlap per event and stay disjoint per cell. This is the state
    a run leaves when one engine quota-fails before a re-bless, and taking only the
    never-predicted arm would mint that engine, stamp it blessed, and leave its
    rivals de-counted — a one-engine frozen cohort, which is the very shape the
    cohort-completion bound exists to refuse."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
    predictors = [p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)]
    missing, *decounted = predictors
    for predictor_id in decounted:
        seed_prediction(data, "scotus", 1, BASELINE_EVENT, predictor_id=predictor_id)

    entry = _backlog(db, data).entries[0]
    # The event is owed on both grounds, and is listed once.
    assert entry.events == (BASELINE_EVENT,)
    assert entry.reopened == (BASELINE_EVENT,)

    # And the fan-out mints every engine: the missing one because it has no
    # cell, the other two because theirs are out of frozen scope.
    case = CaseRequest("scotus", 1, entry.events, reopen_events=entry.reopened)
    minted = predict_matrix(PREDICTORS, [case], "RID", data)["include"]
    assert {cell["predictor_id"] for cell in minted} == {missing, *decounted}


def test_a_distribution_event_with_no_conference_at_all_is_not_re_owed(tmp_path: Path) -> None:
    """The distribution moment has not happened, so there is no cell of it to
    re-mint — the same information-set precondition the fan-out's own premature-cell
    refusal applies. Only the live channel parses that column, so this is the limb
    most likely to decide real yield."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, event_id=BASELINE_EVENT, conference=None)
    _decounted_cohort(data, 1)

    assert _backlog(db, data).case_ids == ()


def test_an_undeclared_event_is_not_re_owed_however_decounted_its_cohort(tmp_path: Path) -> None:
    """The register cannot place an entry-pinned or legacy event in a cohort, so
    the rule leaves it alone rather than guessing one. The rule ADDS admissions to
    a version-blind backlog, so an event it cannot classify is refused."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    # `EVENT` is this module's undeclared baseline id: `moments.spec_for` has no
    # row for it, which is exactly the case under test.
    _open_case(db, "scotus", 1, event_id=EVENT, conference=FUTURE_CONFERENCE)
    _decounted_cohort(data, 1, event_id=EVENT)

    assert _backlog(db, data).case_ids == ()


def test_cap_reached_is_set_when_the_budget_fills_with_re_owed_work(tmp_path: Path) -> None:
    """The cap's second stopping shape. The walk no longer breaks outright once the
    budget is full of re-owed cases — it keeps looking for never-predicted work —
    but it stops evaluating re-predict grounds, so the counts past that point are
    censored and the flag has to say so."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    for docket in (1, 2):
        _open_case(db, "scotus", docket, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
        _decounted_cohort(data, docket)

    uncapped = _backlog(db, data)
    assert uncapped.case_ids == ("scotus/1", "scotus/2")
    assert not uncapped.cap_reached

    capped = _backlog(db, data, cap=1)
    assert capped.case_ids == ("scotus/1",)
    assert capped.cap_reached


# --- Case-grain reconciliation ---------------------------------------------------


def _fully_predicted(data_root: Path, docket: int) -> None:
    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        seed_prediction(data_root, "scotus", docket, EVENT, predictor_id=predictor.id)


def test_every_universe_case_is_filed_in_exactly_one_bucket(tmp_path: Path) -> None:
    """The reconciliation's resting state: each in-scope, funded case with an open
    forecastable event lands in one bucket with its reason, and cases outside the
    universe (excluded, unselected) are not counted against it."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1)  # derived
    _open_case(db, "scotus", 2, provisioned=False)  # held: never swept
    _open_case(db, "scotus", 3, polled_on=TODAY - timedelta(days=30))  # held: stale
    _open_case(db, "scotus", 4)  # owed nothing
    _fully_predicted(data, 4)
    _open_case(db, "scotus", 5)  # already queued by the caller
    _open_case(db, "scotus", 6, excluded=True)  # outside the universe
    _open_case(db, "scotus", 7, selected=False)  # outside the universe: not funded

    backlog = _backlog(db, data, already_queued={"scotus/5"})

    recon = backlog.reconciliation
    assert recon is not None
    assert recon.sound
    assert recon.universe == 5
    assert recon.buckets == {
        "derived": 1,
        "held_unswept": 1,
        "held_stale": 1,
        "dropped_owed_nothing": 1,
        "dropped_already_queued": 1,
    }
    counts = recon.counts_json()
    filed = sum(
        value for key, value in counts.items() if key.endswith("_cases") and key != "universe_cases"
    )
    assert counts["universe_cases"] == filed


def test_a_silent_filter_in_the_walk_leaves_the_owed_case_unaccounted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The guard's reason to exist, replayed on the shape that hid owed work for
    weeks: a same-day debounce added to the candidate walk that drops a case
    without filing it. The universe is computed apart from the walk, so the case
    stays in it — and is named unaccounted rather than vanishing from the count."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, queued_on=TODAY)  # re-stamped today by the live lane
    _open_case(db, "scotus", 2)

    real = pull._predict_backlog_candidates

    def with_same_day_skip(*args: Any, **kwargs: Any) -> Any:
        candidates = real(*args, **kwargs)
        return [(row, only) for row, only in candidates if row.predict_queued_at != TODAY]

    monkeypatch.setattr(pull, "_predict_backlog_candidates", with_same_day_skip)

    backlog = _backlog(db, data)

    assert backlog.case_ids == ("scotus/2",)
    recon = backlog.reconciliation
    assert recon is not None
    assert not recon.sound
    assert recon.unaccounted == ("scotus/1",)
    assert recon.buckets == {"derived": 1}


def test_cap_censoring_is_filed_explicitly_not_left_unaccounted(tmp_path: Path) -> None:
    """A walk stopped at the cycle cap examines nothing past it, so those cases are
    filed as cap-reached — censored, and said to be — rather than unaccounted."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    for docket in (1, 2, 3):
        _open_case(db, "scotus", docket)

    backlog = _backlog(db, data, cap=1)

    recon = backlog.reconciliation
    assert recon is not None
    assert backlog.cap_reached
    assert recon.sound
    assert recon.buckets == {"derived": 1, "dropped_cap_reached": 2}


def test_a_case_filed_twice_is_named_multiply_accounted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The other half of "exactly one bucket": a walk that files a case twice no
    longer partitions the universe, and the reconciliation says which case broke it."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(db, "scotus", 1, polled_on=TODAY - timedelta(days=30))  # held stale
    real_record = pull._DispositionLog.record

    def file_twice(self: Any, case_id: str, disposition: pull.CaseDisposition) -> None:
        real_record(self, case_id, disposition)
        if disposition is pull.CaseDisposition.held_stale:
            real_record(self, case_id, pull.CaseDisposition.dropped_owed_nothing)

    monkeypatch.setattr(pull._DispositionLog, "record", file_twice)

    recon = _backlog(db, data).reconciliation

    assert recon is not None
    assert recon.multiply_accounted == ("scotus/1",)
    assert not recon.sound


def test_the_plan_reports_the_case_reconciliation(tmp_path: Path) -> None:
    """`predict-plan` in the backlog mode carries the buckets at case grain, and a
    named-case plan carries `null`, since a named list has no universe."""
    env = _cli_env(tmp_path, 24001, 24002)
    db = corpus.corpus_db_path(Path(env["FEDCOURTS_CORPUS_ROOT"]))
    _open_case(db, "scotus", 24003, provisioned=False, polled_on=date.today())

    result = runner.invoke(app, ["predict-plan", "--run-id", "RID"], env=env)

    assert result.exit_code == 0, result.output
    plan = json.loads(result.stdout)
    block = plan["counts"]["case_reconciliation"]
    assert block["universe_cases"] == 3
    assert block["derived_cases"] == 2
    assert block["held_unswept_cases"] == 1
    assert block["unaccounted_cases"] == 0
    assert plan["case_reconciliation"] == {
        "unaccounted": [],
        "multiply_accounted": [],
        "admitted_outside_universe": [],
    }
    assert "::warning::" not in result.stderr
    assert "case reconciliation over 3 in-scope, funded case(s)" in _flat(result.stderr)

    body = tmp_path / "issue-body.md"
    body.write_text(
        '```json\n{"court": "scotus", "docket": 24001, "events": ["' + EVENT + '"]}\n```\n'
    )
    named = runner.invoke(
        app, ["predict-plan", "--run-id", "RID", "--body-file", str(body)], env=env
    )
    assert named.exit_code == 0, named.output
    named_plan = json.loads(named.stdout)
    assert named_plan["counts"]["case_reconciliation"] is None
    assert named_plan["case_reconciliation"] is None


def test_an_unaccounted_case_raises_a_warning_that_names_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The acceptance test: an owed case a filter drops without a reason reaches the
    plan job as a `::warning::` naming it — on `predict-matrix`, which every
    scheduled round runs, as well as in `predict-plan`'s JSON."""
    env = _cli_env(tmp_path, 24001, 24002)
    real = pull._predict_backlog_candidates

    def drop_24001(*args: Any, **kwargs: Any) -> Any:
        candidates = real(*args, **kwargs)
        return [(row, only) for row, only in candidates if row.case_id != "scotus/24001"]

    monkeypatch.setattr(pull, "_predict_backlog_candidates", drop_24001)

    matrix = runner.invoke(app, ["predict-matrix", "--run-id", "RID"], env=env)
    assert matrix.exit_code == 0, matrix.output
    warning = _flat(matrix.stderr)
    assert "::warning::predict backlog: 1 case(s) unaccounted" in warning
    assert "scotus/24001" in warning

    plan = runner.invoke(app, ["predict-plan", "--run-id", "RID"], env=env)
    assert plan.exit_code == 0, plan.output
    document = json.loads(plan.stdout)
    assert document["counts"]["case_reconciliation"]["unaccounted_cases"] == 1
    assert document["case_reconciliation"]["unaccounted"] == ["scotus/24001"]


def test_a_displaced_re_owed_case_is_refiled_as_cap_reached(tmp_path: Path) -> None:
    """The displacement path: under a cap of one, a never-predicted case found after
    a re-owed one pushes it out, and the pushed-out case is refiled as censored, so
    the reconciliation stays sound and the buckets still partition the universe."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _open_case(
        db,
        "scotus",
        1,
        event_id=BASELINE_EVENT,
        conference=FUTURE_CONFERENCE,
        polled_on=TODAY - timedelta(days=5),
    )
    _decounted_cohort(data, 1)
    _open_case(db, "scotus", 2, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)

    backlog = _backlog(db, data, cap=1)

    assert backlog.case_ids == ("scotus/2",)
    recon = backlog.reconciliation
    assert recon is not None
    assert recon.sound
    assert recon.buckets == {"derived": 1, "dropped_cap_reached": 1}


def test_a_case_reached_past_a_full_re_predict_budget_is_filed_censored(tmp_path: Path) -> None:
    """Past a full re-predict budget the re-owed arm is not asked, so a case owed
    nothing never-predicted is filed as cap-reached rather than owed-nothing, and
    the counts block carries the censoring flag beside the buckets."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    for docket in (1, 2):
        _open_case(db, "scotus", docket, event_id=BASELINE_EVENT, conference=FUTURE_CONFERENCE)
        _decounted_cohort(data, docket)

    backlog = _backlog(db, data, cap=1)

    recon = backlog.reconciliation
    assert recon is not None
    assert recon.sound
    assert recon.buckets == {"derived": 1, "dropped_cap_reached": 1}
    assert recon.counts_json()["cap_reached"] is True


ARRIVAL = "evt-petition-arrival-disposition"


def _arrival_case(
    db: Path,
    docket: int,
    *,
    opened_on: date | None = TODAY,
    lower_court: str | None = "ca11",
    attempted_on: date | None = None,
    extra_event: str | None = None,
) -> str:
    """A just-docketed cert petition owed its arrival cell, from ``lower_court``."""
    _open_case(db, "scotus", docket, event_id=ARRIVAL, stage=Stage.cert)
    case_id = f"scotus/{docket}"
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET originating_court = ?, docket_number = ? WHERE case_id = ?",
            (lower_court, f"26-{docket}", case_id),
        )
        conn.execute(
            "UPDATE events SET opened_at = ? WHERE case_id = ?",
            (opened_on.isoformat() if opened_on else None, case_id),
        )
        if attempted_on is not None:
            corpus.stamp_decision_below_attempt(conn, case_id, attempted_on)
        if extra_event is not None:
            corpus.upsert_events(
                conn,
                [
                    corpus.CorpusEvent(
                        event_id=extra_event,
                        case_id=case_id,
                        court="scotus",
                        kind=EventKind.petition,
                        title="Disposition of the petition",
                        resolved=False,
                    )
                ],
            )
        conn.commit()
    return case_id


def test_an_arrival_cell_waits_for_the_decision_below_fill(tmp_path: Path) -> None:
    """A petition from a circuit the fill joins, docketed between two fill
    windows, would otherwise be forecast at every engine before its lower
    court's opinion is stored. The arrival event is held until the fill has
    attempted the petition, and minted once it has, whatever it found."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    case_id = _arrival_case(db, 583)

    held = _backlog(db, data)
    assert held.entries == ()
    assert held.held_decision_below == 1
    assert held.decision_below_events == ((case_id, ARRIVAL),)
    assert held.reconciliation is not None
    assert held.reconciliation.sound
    assert held.reconciliation.buckets == {"held_decision_below": 1}

    with corpus.connect(db) as conn:
        corpus.stamp_decision_below_attempt(conn, case_id, TODAY)
        conn.commit()
    tried = _backlog(db, data)
    assert tried.case_ids == (case_id,)
    assert tried.entries[0].events == (ARRIVAL,)
    assert tried.held_decision_below == 0


def test_the_decision_below_hold_lapses_after_its_bound(tmp_path: Path) -> None:
    """A fill that cannot run, or one a rate wall defers, must not hold the
    forecast for good: past :data:`pull.DECISION_BELOW_HOLD_DAYS` from the day
    the event opened the cell mints without the decision below."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    bound = TODAY - timedelta(days=pull.DECISION_BELOW_HOLD_DAYS)
    case_id = _arrival_case(db, 583, opened_on=bound)
    assert _backlog(db, data).held_decision_below == 1

    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE events SET opened_at = ? WHERE case_id = ?",
            ((bound - timedelta(days=1)).isoformat(), case_id),
        )
        conn.commit()
    lapsed = _backlog(db, data)
    assert lapsed.case_ids == (case_id,)
    assert lapsed.held_decision_below == 0


@pytest.mark.parametrize(
    ("lower_court", "opened_on"),
    [
        (None, TODAY),  # no court the fill joins, by id or by name
        ("ca11", None),  # a moment with no recorded day to bound the wait from
        ("ca11", TODAY + timedelta(days=1)),  # opened after the plan day
    ],
)
def test_the_decision_below_hold_waits_only_on_what_the_fill_reaches(
    tmp_path: Path, lower_court: str | None, opened_on: date | None
) -> None:
    """The hold waits only where the fill can store something: a petition from a
    court the fill never joins, or an event with no opened date, mints at once."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    case_id = _arrival_case(db, 583, lower_court=lower_court, opened_on=opened_on)
    backlog = _backlog(db, data)
    assert backlog.case_ids == (case_id,)
    assert backlog.held_decision_below == 0


def test_the_decision_below_hold_is_the_arrival_moments_alone(tmp_path: Path) -> None:
    """The hold is keyed on the arrival moment, so any other owed event of the
    case — here the undeclared baseline id — is derived beside the held arrival,
    and the hold names the one event it held."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    case_id = _arrival_case(db, 583, extra_event=EVENT)
    backlog = _backlog(db, data)
    assert backlog.case_ids == (case_id,)
    assert backlog.entries[0].events == (EVENT,)
    assert backlog.held_decision_below == 0
    assert backlog.decision_below_events == ((case_id, ARRIVAL),)


def test_the_decision_below_hold_reads_the_lower_court_name_too(tmp_path: Path) -> None:
    """A row with no latched court id is joined by its payload's court name, as
    the fill joins it, so a circuit petition is held and a state court's is not."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    circuit = _arrival_case(db, 583, lower_court=None)
    state = _arrival_case(db, 584, lower_court=None)
    with corpus.connect(db) as conn:
        for case_id, name in (
            (circuit, "United States Court of Appeals for the Eleventh Circuit"),
            (state, "Supreme Court of Texas"),
        ):
            conn.execute(
                "UPDATE cases SET originating_court_name = ? WHERE case_id = ?", (name, case_id)
            )
        conn.commit()
    backlog = _backlog(db, data)
    assert backlog.case_ids == (state,)
    assert backlog.decision_below_events == ((circuit, ARRIVAL),)
