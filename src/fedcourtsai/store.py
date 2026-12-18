"""Filesystem queries over the packed corpus and the derived-ledger tree.

Used by the orchestration layer (``run-pull`` / ``run-predict`` / ``run-evaluate``)
to enumerate what exists — which dockets the corpus tracks, which of their
predictable events are open or resolved — without an agent in the loop. Both the
case set and the event state are read from the packed corpus; the git tree under
``data/`` holds only the derived ledger (outcomes, predictions, evaluations).
"""

from __future__ import annotations

import logging
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import UTC, date, datetime, timedelta
from functools import cache, partial
from pathlib import Path
from types import MappingProxyType
from typing import Any, NamedTuple, Protocol

from pydantic import BaseModel

from . import corpus, ids
from .integrity import (
    FORWARD_CLAIM_POLICY,
    LEAKAGE_EXCLUSION_REASON,
    PROCEDURAL,
    RETROSPECTIVE,
    ForwardClaimPolicy,
    StratifiedCell,
    cell_clock,
    classify_stratum,
    forward_claim_breach,
    latest_evaluation_runs,
    leakage_assessed,
    leakage_excluded,
)
from .paths import CasePaths
from .pipeline import moments
from .pipeline.cert_signals import (
    conference_sat_since,
    considering_conference,
    petition_distributions,
)
from .pipeline.moments import first_moment
from .prediction_slices import SCOTUS_POPULATION, Population, population_of
from .process_version import (
    counted_on_event,
    freeze_in_force,
    graded_in_window,
    is_pending,
    refuse_shared_labels,
    resolvable_runs,
    window_of,
)
from .schemas import (
    AgentFlags,
    AgentToolingFeedback,
    CountingWindow,
    DocketPollRecord,
    Evaluation,
    EventKind,
    ModelUsage,
    Moment,
    Outcome,
    PredictableEvent,
    Prediction,
    ProcessVersion,
    SetAsideReason,
    Stage,
    Stratum,
)
from .serialize import read_model
from .set_aside import TIMED_INCREMENT_CLAIMS, claim_set_aside_reason, set_aside_reason
from .voids import voided_reason


def iter_tracked_cases(corpus_db_path: Path) -> list[tuple[str, int]]:
    """Return ``(court_id, docket_id)`` for every case in the packed corpus.

    The corpus is the set of tracked dockets — a case enters it the first time
    ``pull`` ingests its docket. Returns nothing if the corpus does not exist
    yet (rather than creating an empty one as a side effect of reading).
    """
    if not corpus_db_path.exists():
        return []
    found: list[tuple[str, int]] = []
    # A writer-path read (the pull governor), so it opens the file the way the
    # writer that follows does rather than through `connect_local_read`.
    with corpus.connect(corpus_db_path) as conn:
        for row in corpus.iter_rows(conn):
            court_id, _, docket_raw = row.case_id.partition("/")
            if docket_raw.isdigit():
                found.append((court_id, int(docket_raw)))
    return found


def _case_pair(case_id: str) -> tuple[str, int] | None:
    """Split a ``<court_id>/<docket_id>`` case id into a ``(court, docket)`` pair."""
    court_id, _, docket_raw = case_id.partition("/")
    return (court_id, int(docket_raw)) if docket_raw.isdigit() else None


def cases_due_for_pull(
    corpus_db_path: Path,
    *,
    limit: int,
    skip_closed: bool = True,
    eligible_reserve: int = 0,
    live: corpus.LiveRotation | None = None,
    exclude: frozenset[str] = frozenset(),
) -> list[tuple[str, int]]:
    """The ``(court, docket)`` cases ``pull`` should refresh this run, stalest first.

    The budget governor: returns at most ``limit`` cases from the active set in
    oldest-``last_pulled``-first order (skipping closed/resolved cases by
    default), so a run provably touches no more than ``limit`` dockets and a
    large active set rotates over successive days. ``eligible_reserve`` reserves
    up to that many slots for the stalest SCOTUS dockets so the in-scope
    set rotates ahead of the general active set (see
    :func:`fedcourtsai.corpus.rotation_for_pull`); ``live`` narrows
    the rotation to the SCOTUS dockets in the live slice under a CourtListener
    id, then a recent-filing backfill; ``exclude`` names cases another pass owns. Empty if the
    corpus does not exist yet (reading must not create it).
    """
    if not corpus_db_path.exists():
        return []
    # A writer-path read, like `iter_tracked_cases`: the pull that follows
    # writes this file anyway.
    with corpus.connect(corpus_db_path) as conn:
        rows = corpus.rotation_for_pull(
            conn,
            limit=limit,
            skip_closed=skip_closed,
            eligible_reserve=eligible_reserve,
            live=live,
            exclude=exclude,
        )
    return [pair for row in rows if (pair := _case_pair(row.case_id)) is not None]


def open_events(
    corpus_db_path: Path,
    court_id: str,
    docket_id: int,
    *,
    backend: corpus.CorpusBackend | None = None,
) -> list[str]:
    """Event ids the corpus still tracks as unresolved (``resolved = 0``).

    The event-state seam reads from the packed corpus, where the ingestion channels
    record predictable events as raw facts: a case enters the corpus with its
    event(s) open, and outcome detection flips each event's ``resolved`` flag when
    it records that event's ``outcome.json``. ``run-predict`` targets the
    case-baseline subset of these — see :func:`forecastable_events`. Empty (not
    created) if the local corpus does not exist yet; ``backend`` selects the
    read backend (see :func:`corpus.connect_readonly`).

    A case the scope reconcile has latched **out of scope** (``predict_excluded``)
    yields no predictable events here — so a stale/unresolvable or
    inconsistent case is dropped at the source, not just at the read-time matrix
    gate. The reconcile clears the latch if the case ever returns to scope.
    """
    choice = corpus.resolve_backend(backend)
    if choice == "local" and not corpus_db_path.exists():
        return []
    with corpus.connect_readonly(corpus_db_path, backend=choice) as conn:
        return open_event_ids(conn, court_id, docket_id)


def open_event_ids(conn: corpus.ReadConnection, court_id: str, docket_id: int) -> list[str]:
    """:func:`open_events` over an already-open connection.

    The connection-level seam, split out so the corpus query service — which
    holds one long-lived connection for its whole life — can serve the same
    read without reopening the corpus per request.
    """
    case_id = ids.case_id(court_id, docket_id)
    row = corpus.get_row(conn, case_id)
    if row is not None and row.predict_excluded:
        return []
    events = corpus.events_for_case(conn, case_id)
    return [event.event_id for event in events if not event.resolved]


# How many rows one docket-number lookup may return before the lowest docket id
# is picked. A number names one docket; more than a couple of rows is a
# duplicate history, and this only bounds the read.
_DOCKET_NUMBER_ROWS = 50


def resolve_docket_number(
    conn: corpus.ReadConnection,
    court_id: str,
    docket_number: str,
    *,
    decided_before: int | None = None,
    decided_before_day: date | None = None,
) -> int | None:
    """The docket id one court's docket number names, or ``None``.

    Read through :func:`corpus.retrieve_priors` with a ``docket_number`` filter,
    so the lookup is the ``query`` one — normalized spelling, open dockets and
    the SCOTUS letter forms included — and sits under the same replay clock: a
    docket the clock would withhold from ``query`` does not resolve here either.
    Where the lookup returns two rows for the number, the lowest docket id among
    them wins. That is the identity join's tie-break
    (:func:`corpus.scotus_case_id_by_docket_number`) over the rows returned, and
    a live hit returns no non-live duplicate (:func:`corpus.docket_number_rowids`).

    ``ValueError`` (pydantic's) on a number that normalizes to nothing.
    """
    query = corpus.PriorQuery(
        court=court_id,
        docket_number=docket_number,
        decided_before=decided_before,
        decided_before_day=decided_before_day,
        resolved_only=False,
        exclude_non_cert=False,
    )
    rows = corpus.retrieve_priors(conn, query, limit=_DOCKET_NUMBER_ROWS)
    dockets = [pair[1] for row in rows if (pair := _case_pair(row.case_id)) is not None]
    return min(dockets) if dockets else None


def open_events_for_docket_number(
    corpus_db_path: Path,
    court_id: str,
    docket_number: str,
    *,
    backend: corpus.CorpusBackend | None = None,
    decided_before: int | None = None,
    decided_before_day: date | None = None,
) -> tuple[int | None, list[str]]:
    """:func:`open_events` keyed on a docket number: ``(docket id, open event ids)``.

    The docket id is :func:`resolve_docket_number`'s, ``None`` (with no events)
    where the number resolves to nothing under the clock given.
    """
    choice = corpus.resolve_backend(backend)
    if choice == "local" and not corpus_db_path.exists():
        return None, []
    with corpus.connect_readonly(corpus_db_path, backend=choice) as conn:
        return open_event_ids_for_docket_number(
            conn,
            court_id,
            docket_number,
            decided_before=decided_before,
            decided_before_day=decided_before_day,
        )


def open_event_ids_for_docket_number(
    conn: corpus.ReadConnection,
    court_id: str,
    docket_number: str,
    *,
    decided_before: int | None = None,
    decided_before_day: date | None = None,
) -> tuple[int | None, list[str]]:
    """:func:`open_events_for_docket_number` over an already-open connection."""
    docket_id = resolve_docket_number(
        conn,
        court_id,
        docket_number,
        decided_before=decided_before,
        decided_before_day=decided_before_day,
    )
    if docket_id is None:
        return None, []
    return docket_id, open_event_ids(conn, court_id, docket_id)


# The event kinds the forward tournament forecasts unconditionally: the
# case-baseline disposition events. Three stage-keyed admissions sit beside
# this set in `forecastable_event_ids` — the cert-stage CVSG order minted on a
# still-pending petition, the interim-stage motion baseline of an application
# docket, and the merits-stage order event a cert grant mints — and all are
# conditional on the row, because the kind alone does not say which
# population the cell would be scored against. A motion on a *cert* docket is
# recorded and tracked but never queued for prediction: the prompt contract,
# the salience band, and the segment base rate are all conditioned on the cert
# petition, so a cell minted for it would be forecast and scored against a
# population it does not belong to.
_FORECASTABLE_KINDS = frozenset({EventKind.petition, EventKind.appeal})


def forecastable_events(
    corpus_db_path: Path,
    court_id: str,
    docket_id: int,
    *,
    backend: corpus.CorpusBackend | None = None,
    today: date | None = None,
    slice_docket: bool = False,
) -> list[str]:
    """The subset of :func:`open_events` the predict fan-out may target.

    The case-baseline disposition kinds (petition, appeal), plus three
    stage-keyed admissions: the **cert-stage CVSG order** minted on a petition
    still awaiting disposition, the **interim-stage motion baseline** of an
    in-scope application docket, and the **merits-stage order event** minted on
    a case whose cert grant opened a merits proceeding. Every predict queue and
    the predict
    matrix's default-event resolution read this seam; evaluate, outcome
    detection, the rotation, and the corpus service keep the unfiltered
    :func:`open_events`, because an open motion event outside predict scope
    still needs its ground truth tracked — it just never earns a forecast cell.

    ``slice_docket`` says the docket is one an enabled prediction slice names
    (:mod:`fedcourtsai.prediction_slices`), which is forecast on its slice's
    own moments and on nothing else (:func:`forecastable_event_ids`).
    """
    choice = corpus.resolve_backend(backend)
    if choice == "local" and not corpus_db_path.exists():
        return []
    with corpus.connect_readonly(corpus_db_path, backend=choice) as conn:
        return forecastable_event_ids(
            conn, court_id, docket_id, today=today, slice_docket=slice_docket
        )


class DistributionColumns(Protocol):
    """The two distribution columns, on a stored row or an ingestion row alike."""

    @property
    def distribution_count(self) -> int | None: ...

    @property
    def distributed_for_conference(self) -> date | None: ...


def petition_distributed(row: DistributionColumns) -> bool:
    """Whether the petition **itself** has been distributed for a conference.

    The distribution moment opens at the petition's own first distribution, so
    this reads the trajectory count, which ingest takes under the default
    parse (``dist-v3``, :data:`~fedcourtsai.pipeline.cert_signals.DISTRIBUTION_PARSES`)
    that leaves out an ancillary paper's distribution ("Motion (26M8)
    DISTRIBUTED for Conference of …"). The ``distributed_for_conference``
    column cannot answer it: it is the docket's conference *membership*, read
    off any paper's distribution, so a sealing motion or a motion for leave
    filed under a linked M-docket sets it before the petition is distributed
    at all. The column stands in only where no count was ever derived: a row
    never live-parsed, and every application row, whose count is always
    ``None`` (an application has no conference trajectory).
    """
    if row.distribution_count is not None:
        return row.distribution_count > 0
    return row.distributed_for_conference is not None


def _premature_distribution_cell(event: corpus.CorpusEvent, row: corpus.CorpusRow | None) -> bool:
    """Whether this is a SCOTUS distribution-moment cell with no distribution yet.

    The information-set precondition the two cert-capable arms share: the
    petition baseline's moment is the **first distribution**, so a petition the
    Court has not yet distributed has no distribution-moment cell to mint — its
    docketing-time forecast belongs to the arrival moment, on the arrival
    event. One predicate rather than a per-arm condition, because
    :func:`forecastable_event_ids` admits on an or-chain and both the
    case-baseline arm and the cert-stage arm can reach a petition-kind cert
    event: a refusal applied in one arm alone is no refusal at all — the other
    arm re-admits exactly what it refused.

    Keyed on the declared **moment** where a declaration exists, not on the
    kind: the arrival event is petition-kind too, and it is *defined* at zero
    distributions — refusing it here would refuse the very cohort the moment
    exists for. An undeclared petition-kind event keeps the kind reading,
    which on a SCOTUS cert docket names the same distribution baseline.
    "Distributed" is the petition's own distribution
    (:func:`petition_distributed`), never an ancillary paper's.
    Non-SCOTUS rows have no distribution concept and are never premature.
    """
    if row is None or row.court != "scotus":
        return False
    if petition_distributed(row):
        return False
    spec = moments.spec_for(event.event_id)
    if spec is not None:
        return spec.moment is Moment.distribution
    return event.kind == EventKind.petition


logger = logging.getLogger(__name__)

#: A case's latest live docket payload and the day it was stored, or ``None``.
PayloadReader = Callable[[str], tuple[date, Mapping[str, Any]] | None]


def live_payload_reader(conn: corpus.ReadConnection) -> PayloadReader:
    """The conference bound's payload reader over ``conn``: memoized, and never raising.

    Memoized because one admission decision can ask the same case more than
    once — both cert-capable arms test every distribution-moment event — and
    under the corpus split each ask is a content-store read. Never raising
    because the reader sits under the predict backlog, the predict matrix and
    the live routing, where a content-store hiccup must degrade a decision
    rather than fail the run: a read that raises answers ``None``, which
    :func:`distribution_conference_considered` reads as no evidence the
    petition is still open, and so refuses — the cell is deferred to a later
    round, never minted on a guess. The failure is logged.
    """

    @cache
    def read(case_id: str) -> tuple[date, Mapping[str, Any]] | None:
        try:
            return corpus.latest_live_snapshot(conn, case_id)
        except Exception as exc:  # broad by design: a store error refuses, never crashes
            logger.warning("conference bound: live payload for %s unreadable: %s", case_id, exc)
            return None

    return read


def distribution_conference_considered(
    row: corpus.CorpusRow, *, day: date, payloads: PayloadReader
) -> bool:
    """Whether the conference this petition is distributed for has sat on it by ``day``.

    The one predicate the first-time fan-out admission and the re-predict rule
    (:func:`fedcourtsai.pipeline.pull._reopenable_moment`) share, so a
    distribution-moment cell is never minted, by either path, for a conference
    that has already passed **and** considered the petition. The reading of
    "considered" is :func:`fedcourtsai.pipeline.cert_signals.considering_conference`'s
    — the same one the scored-figure set-aside's census applies to cells that
    were minted before this guard — so the cell refused here and the cell set
    aside there are one population.

    The row's ``distributed_for_conference`` column is the cheap first read: a
    petition whose conference is still ahead of ``day`` is open, and nothing
    else is read. The column and the deciding read parse the docket
    differently — the column takes the latest "DISTRIBUTED for Conference"
    entry of any paper, the deciding read only the petition's own
    (the default parse) — so the column only selects which rows are
    read, and never decides a refusal on its own. Once the column names a
    conference on or before ``day`` (the conference day itself counts as sat,
    as the census counts a cell run that day), the case's latest live payload
    decides. A petition the conference
    did **not** consider stays forecastable: a later distribution moves the
    conference ahead, and a call for response or a reschedule entered between
    the distribution and the conference takes the petition off it, so the
    petition was legitimately undecided and a cell on it is forward. Every
    reading that cannot show that — the conference sat, the payload predates
    the conference day, no petition distribution parses, or no live payload is
    readable at all — refuses: an unreadable docket is no evidence the
    petition is still open, and the cost of a wrong refusal is one deferred
    cell, while the cost of a wrong admission is a forecast of a moment that
    has already happened, which an undisposed petition after the grant list
    almost always resolves as a denial.
    """
    conference = row.distributed_for_conference
    if conference is None or conference > day:
        return False
    found = payloads(row.case_id)
    if found is None:
        return True
    _, reading = considering_conference(found[1], found[0], day)
    return reading not in ("off", "ahead")


def _considered_distribution_cell(
    event: corpus.CorpusEvent, row: corpus.CorpusRow | None, *, day: date, payloads: PayloadReader
) -> bool:
    """Whether this is a SCOTUS distribution-moment cell whose conference has considered it.

    The upper bound beside :func:`_premature_distribution_cell`'s lower one,
    keyed on the same moment reading (the declared moment, else the petition
    kind) and shared by the same two arms for the same reason: the or-chain
    routes around a refusal applied on one side alone. The bound itself is
    :func:`distribution_conference_considered`.
    """
    if row is None or row.court != "scotus":
        return False
    spec = moments.spec_for(event.event_id)
    if spec is not None:
        if spec.moment is not Moment.distribution:
            return False
    elif event.kind != EventKind.petition:
        return False
    return distribution_conference_considered(row, day=day, payloads=payloads)


def _distribution_cell_closed(
    event: corpus.CorpusEvent, row: corpus.CorpusRow | None, *, day: date, payloads: PayloadReader
) -> bool:
    """Both bounds on a distribution-moment cell: not yet distributed, or already considered."""
    return _premature_distribution_cell(event, row) or _considered_distribution_cell(
        event, row, day=day, payloads=payloads
    )


#: The cert moments whose information set closes when the next conference sits
#: (:func:`fedcourtsai.pipeline.cert_signals.conference_sat_since`).
_CONFERENCE_BOUNDED_MOMENTS = frozenset({Moment.relist, Moment.sg_brief, Moment.response_requested})


def _conference_bounded_cell_closed(
    event: corpus.CorpusEvent, *, day: date, payloads: PayloadReader
) -> bool:
    """Whether a conference-bounded cert cell's conference has already considered the petition.

    The relist moment forecasts the conference the petition was relisted for,
    the sg-brief moment the first conference after the brief, and the
    call-for-response moment the first conference after the call, once the
    response is in; the relist and call-for-response bounds are inert while
    those moments are switched off. Only the cert admission reads this, so the interim moment
    of the same name never reaches it. A petition
    still pending after that conference sat has been relisted again or held,
    so a cell placed back at the trigger would be scored against a population
    the petition has left: the same reason a distribution cell is refused once
    its conference has considered the petition. An event with no recorded
    opening date, or a docket with no readable live payload, refuses.
    """
    spec = moments.spec_for(event.event_id)
    if spec is None or spec.moment not in _CONFERENCE_BOUNDED_MOMENTS:
        return False
    if event.opened_at is None:
        return True
    found = payloads(event.case_id)
    if found is None:
        return True
    return conference_sat_since(
        found[1],
        found[0],
        day,
        event.opened_at,
        trigger_is_distribution=spec.moment is Moment.relist,
    )


def conference_bound_closed_on(
    event: corpus.CorpusEvent, *, through: date, payloads: PayloadReader
) -> date | None:
    """The day a conference-bounded cert moment closed, read after the fact, or ``None``.

    The first conference on or before ``through`` that
    :func:`_conference_bounded_cell_closed` would have read as sat: from that
    day on the fan-out refused the moment's cells, whatever the petition's own
    resolution date. ``None`` for any other moment, and where no such
    conference shows.

    The admission errs toward refusing; this reading errs the other way,
    because its caller is the missed-forecast monitor and an alarm should
    over-report. So what the admission reads as sat on missing evidence reads
    here as no bound at all: an event with no opening date, a docket with no
    readable payload, a conference later than the stored payload, and a relist
    whose own distribution entry the payload does not carry.
    """
    spec = moments.spec_for(event.event_id)
    if (
        spec is None
        or spec.stage != Stage.cert
        or spec.moment not in _CONFERENCE_BOUNDED_MOMENTS
        or event.opened_at is None
    ):
        return None
    found = payloads(event.case_id)
    if found is None:
        return None
    payload_date, payload = found
    last = min(through, payload_date)
    conferences = sorted(
        {
            conference
            for distributed, conference in petition_distributions(payload, through=last)
            if event.opened_at <= distributed <= conference <= last
        }
    )
    for conference in conferences:
        if conference_sat_since(
            payload,
            payload_date,
            conference,
            event.opened_at,
            trigger_is_distribution=spec.moment is Moment.relist,
        ):
            return conference
    return None


def _cert_forecastable(
    event: corpus.CorpusEvent, row: corpus.CorpusRow | None, *, day: date, payloads: PayloadReader
) -> bool:
    """Whether an event is a forecastable cert-stage moment of a pending petition.

    The cert admission: an event the register declares at the **cert stage**,
    on a scotus row that is neither an application docket nor already decided,
    whose declared moment is still open — its information set exists and,
    for the distribution moment, the conference has not already considered
    the petition (:func:`_distribution_cell_closed`), and for the relist,
    sg-brief and call-for-response moments, no conference after the trigger has
    considered it (:func:`_conference_bounded_cell_closed`). In practice this arm
    carries the **CVSG order**, the **arrival moment** and the **sg-brief**,
    and not the call for response or the first relist, which are declared and
    switched off — the cert moments past the
    registry's first position (the arrival moment is chronologically the
    *earliest*; registry order is not chronology) — since the petition
    baseline the register also declares is already admitted by the
    case-baseline arm. The or-chain makes that overlap harmless only
    while nothing the baseline arm refuses can enter through this one, which
    is why the distribution-moment refusal is the shared predicate rather
    than the baseline arm's own condition: an or-chain routes around any
    refusal applied on one side alone.

    The form check mirrors the case-baseline arm's mislabeled-application
    refusal: a CVSG exists only on a cert docket, but admission is keyed on
    the row, not on the shape of an id.

    The decided-row refusal mirrors the merits arm's latched-judgment check,
    reading the same pair the cohort selection reads (``disposition`` /
    :func:`fedcourtsai.corpus.resolution_date`): a disposition latched while
    the docket's events await their outcome record would otherwise mint a
    cell per predictor, per day, that provisioning then refuses.

    Deliberately **no salience condition**, matching the baseline: the gate
    applies at the queue seams (predict scope, the live sweep), and a CVSG row
    is a sal-v1 carve-out — selection follows the very signal that minted this
    event.
    """
    return (
        _declares_forecastable(event, Stage.cert)
        and row is not None
        and row.court == "scotus"
        and not corpus.is_scotus_application_form(row.docket_number)
        and row.disposition is None
        and corpus.resolution_date(row) is None
        and corpus.out_of_scope_reason(row) is None
        and not _distribution_cell_closed(event, row, day=day, payloads=payloads)
        and not _conference_bounded_cell_closed(event, day=day, payloads=payloads)
    )


def _interim_forecastable(event: corpus.CorpusEvent, row: corpus.CorpusRow | None) -> bool:
    """Whether an event is the forecastable interim baseline of an in-scope case.

    The interim admission: a **motion-kind** event carrying the **interim
    stage**, on an **application-form** row the row-only scope rules keep in
    scope — which, per :func:`fedcourtsai.corpus.is_non_cert_scotus_form`,
    admits only an application whose latched ask reads substantive. The row
    check is what keeps an extension or unknown-ask application's baseline out
    of the fan-out even before the scope reconcile latches ``predict_excluded``
    on its row. Deliberately the **row-only** reason evaluator, not the
    connection-holding ``out_of_scope_reason_full``: the one rule the full
    evaluator adds (the bare opinion-import profile) cannot match an
    application row, and the caller's ``predict_excluded`` check already
    carries any snapshot-aware latch.

    The docket form is load-bearing, not redundant with the stage: a cert
    docket carries interim-stage events too — an entry-pinned stay or
    injunction motion filed on the petition's own docket — and a cert docket is
    squarely in scope, so the scope rules alone would admit one. Its cell would
    then freeze the *petition's* salience band as its conditioning, scoring an
    interim forecast against a cert population. Forecasting those motions is a
    later scope decision with its own baseline; until then the interim fan-out
    is the application docket, whose baseline the discovery mint stamps.
    """
    return (
        _declares_forecastable(event, Stage.interim)
        and row is not None
        and row.court == "scotus"
        and corpus.is_scotus_application_form(row.docket_number)
        and not _row_decided(row)
        and corpus.out_of_scope_reason(row) is None
    )


def _merits_forecastable(
    event: corpus.CorpusEvent, row: corpus.CorpusRow | None, today: date
) -> bool:
    """Whether an event is the forecastable merits event of a granted case.

    The merits admission: a declared merits moment (the grant's order event,
    the briefed moment's brief event, the post-argument moment's argument
    event) carrying the **merits stage**, on a row whose cert grant actually
    opened a merits proceeding, whose judgment is not already latched and whose
    proceeding is not recorded terminated, whose grant is not stale
    (:func:`fedcourtsai.corpus.is_stale_unparsed_grant` — the merits analogue
    of the petition stage's stale-Term refusal: a grant two Terms past with
    neither column latched is a decided docket the record never resolved, and
    a forward cell on it is a mislabeled backtest with unrestricted
    retrieval; the first post-freeze fan-out spent ~25 events' cells on
    exactly this class), and which the row-only scope rules keep in
    scope. The declared register carries the event test, with each moment's
    kind and stage checked against the event's own beside it
    (:func:`_declares_forecastable`).

    The latched-judgment check is not redundant with the event's open flag: a
    parsed judgment whose entry carries no usable date surfaces for triage
    rather than resolving the event, so the row knows the case is decided while
    the event stays open. Without the check that docket mints a cell per
    predictor, per day, that provisioning then refuses.

    The terminated check is the same guard for the case that ends with no
    disposition at all — a post-grant Rule 46 dismissal, a dismissal as moot,
    an abatement on the petitioner's death, a grant the Court vacated, a docket
    whose only terminal notation is the mandate. Nothing will ever latch a
    judgment there, so an unlatched column alone would keep the event
    forecastable for the stale-grant bound's two Terms, and
    on a long-decided docket that is a forward cell on a case whose answer is
    already public. The column
    (``merits_terminated``, :mod:`fedcourtsai.pipeline.judgment`) is what makes
    the record refuse it rather than the scope latch.

    The row predicate is :func:`fedcourtsai.corpus.opens_merits_proceeding` —
    the same rule that mints the event, that the judgment backfill parses, and
    that the statpack merits section measures its disturbed rate over. Checking
    it here rather than trusting the event's existence is what keeps the
    forecast population and the baseline population one population when the two
    could drift: a docket re-resolved to ``gvr`` after its merits event was
    minted leaves the cert order carrying the disposition, so its judgment is a
    cert-stage fact the merits baseline excludes, and a cell forecasting it
    would be scored against a rate its own case is not in. (The baseline side
    applies one further predicate this side cannot: its pool guard excludes
    parsed judgments dated on their own grant — unreachable here, since a
    forecastable merits event requires ``merits_judgment`` unlatched, so the
    gap does not exist yet at admission time. The seam that survives: a
    stale-labeled cert-order vacatur whose event mints and is forecast before
    the poll latches its judgment would score a near-certain disturbance
    against a pool its own class was removed from — bounded by the latch
    window, and named in ``metrics/README.md`` rather than hidden here.)

    The scope rules narrow the forecast population *inside* the baseline's
    rather than matching it exactly: predict scope excludes
    consolidated-out-of-scope members and date-inconsistent rows, while
    :func:`opens_merits_proceeding` — and so the statpack merits section the
    baseline is pooled from — admits them. IFP grants are on both sides: the
    IFP scope rule (:func:`fedcourtsai.corpus.is_ungranted_ifp_petition`)
    stops at the grant, so the criminal/habeas end of the docket, roughly an
    eighth of the committed pack's plain grants, is forecast as well as pooled.
    """
    return (
        _declares_forecastable(event, Stage.merits)
        and row is not None
        and row.merits_judgment is None
        and row.merits_terminated is None
        and corpus.opens_merits_proceeding(row)
        and not corpus.is_stale_unparsed_grant(row, today=today)
        and corpus.out_of_scope_reason(row) is None
    )


def merits_event_forecastable(
    event: corpus.CorpusEvent, row: corpus.CorpusRow | None, today: date
) -> bool:
    """Whether ``event`` would be admitted by the merits arm (:func:`_merits_forecastable`).

    The public seam for a writer deciding whether a merits event it is about to
    mint would ever be forecast: a late-recorded grant whose merits case is
    already decided, terminated or stale is recorded without minting one.
    """
    return _merits_forecastable(event, row, today)


def _case_baseline_forecastable(
    event: corpus.CorpusEvent, row: corpus.CorpusRow | None, *, day: date, payloads: PayloadReader
) -> bool:
    """Whether a case-baseline event is the forecastable baseline of its case.

    The kind is necessary but not sufficient: an **application** docket whose
    baseline still reads petition-kind carries a mislabel, not a cert petition.
    Discovery mints an application's baseline as the interim-stage motion, but a
    row minted before that rule — or one the relabel pass has not reached — keeps
    the cert-shaped id, and admitting it would forecast a stay application under
    the cert contract, against a cert population, on the strength of a name.

    Keyed on the docket form rather than on the event's stage, because the
    mislabel predates the stage stamp: the rows that need excluding are exactly
    the ones carrying no stage at all. That makes forecastability correct on its
    own terms rather than conditional on a data migration having run — the
    migration changes which event is forecast, never whether a mislabeled one is.

    A **declared later moment sharing the baseline's kind** (the cert arrival
    event is petition-kind — the petition is the filing that opens it) must
    not ride this arm: admission here would bypass the register, making the
    ``forecastable`` switch-off inert and skipping the stage arm's decided-row
    refusal. So a declared non-first moment defers entirely to its stage's own
    arm, whatever its kind.

    And the baseline carries the information-set precondition on a SCOTUS
    cert docket (:func:`_premature_distribution_cell`, shared with the
    cert-stage arm so the or-chain cannot route around it): the moment is the
    **first distribution**, so a petition the Court has not yet distributed
    has no distribution-moment cell to mint — its docketing-time forecast is
    the arrival moment's, on the arrival event. Without this an
    arrival-selected petition would sweep premature baseline cells whose
    snapshots carry no conference at all, filed under a moment that has not
    happened. Non-SCOTUS dockets have no distribution concept and admit as
    before.

    The same shared refusal carries the upper bound
    (:func:`_considered_distribution_cell`): once the conference the petition
    was distributed for has sat on it, the distribution moment is over, and a
    cell minted then forecasts a conference whose grant list has already
    issued — a petition entering the backlog between its conference and the
    order list (newly selected, say) is exactly that.
    """
    if event.kind not in _FORECASTABLE_KINDS:
        return False
    spec = moments.spec_for(event.event_id)
    if spec is not None and spec.ordinal != 0:
        return False
    if (
        row is not None
        and row.court == "scotus"
        and corpus.is_scotus_application_form(row.docket_number)
    ):
        return False
    if _row_decided(row):
        return False
    return not _distribution_cell_closed(event, row, day=day, payloads=payloads)


def _row_decided(row: corpus.CorpusRow | None) -> bool:
    """Whether the row records its case-level question decided: a disposition or a date.

    The decided-row refusal the case-baseline and interim arms share with the
    cert arm. A declared moment detection declined stays **open** on such a row
    — re-extraction never closes a stored event — so the open flag alone no
    longer says the question is pending, and without this an open moment on a
    decided docket would be queued for a forecast whose answer is public.
    """
    return row is not None and (
        row.disposition is not None or corpus.resolution_date(row) is not None
    )


def forecastable_event_ids(
    conn: corpus.ReadConnection,
    court_id: str,
    docket_id: int,
    *,
    today: date | None = None,
    slice_docket: bool = False,
) -> list[str]:
    """:func:`forecastable_events` over an already-open connection.

    ``today`` anchors the merits arm's stale-grant bound; callers holding an
    injected clock (the live cycle threads one through routing and stamping)
    pass it so one cycle's decisions cannot straddle midnight, and tests pass
    a fixed date. ``None`` — the default the predict matrix and pull take —
    reads the wall clock, which is what a live queue decision means by now.
    The same day bounds the distribution moment
    (:func:`distribution_conference_considered`), which reads the case's latest
    live payload over ``conn`` only when the row names a conference on or
    before it.

    A **slice docket** (``slice_docket``) is forecast on the trial stage's
    switched-on events alone (:func:`_trial_forecastable`): none of the arms
    below is asked of it, so a lower-court docket's stage-less baseline event
    earns no cell by being listed. And the trial arm is asked of no other
    docket, so a caller that does not know the slices admits no trial event.
    """
    resolved_today = today if today is not None else date.today()
    case_id = ids.case_id(court_id, docket_id)
    row = corpus.get_row(conn, case_id)
    if row is not None and row.predict_excluded:
        return []
    events = corpus.events_for_case(conn, case_id)
    if slice_docket:
        return [
            event.event_id
            for event in events
            if not event.resolved and _trial_forecastable(event, day=resolved_today)
        ]
    payloads = live_payload_reader(conn)
    return [
        event.event_id
        for event in events
        if not event.resolved
        and (
            _case_baseline_forecastable(event, row, day=resolved_today, payloads=payloads)
            or _cert_forecastable(event, row, day=resolved_today, payloads=payloads)
            or _interim_forecastable(event, row)
            or _merits_forecastable(event, row, resolved_today)
        )
    ]


def _trial_forecastable(event: corpus.CorpusEvent, *, day: date) -> bool:
    """Whether ``event`` is a trial-stage event of a moment switched on by ``day``.

    The trial stage's arm (``docs/trial-stage.md``): the id is one a declared
    trial moment writes, the record carries the stage, and the moment is
    switched on. The row is not asked, since a ruling on one motion closes that
    motion's event and says nothing of the docket's other motions.
    """
    return event.stage == Stage.trial and moments.trial_switched_on(event.event_id, day)


def is_forecastable_moment(event: corpus.CorpusEvent, row: corpus.CorpusRow | None) -> bool:
    """Whether ``event`` is a moment the fan-out would forecast, whatever its state.

    :func:`forecastable_event_ids`' four admission arms with the event's own
    open/resolved state and the row's *decided* state taken out, so it can be
    asked of an event after it resolved: was this a kind of moment the predict
    lane forecasts at all? What stays is what defines the moment rather than
    what closes it — the declared register entry, the docket form each arm is
    keyed on, the merits arm's proceeding test, and the distribution
    precondition (a petition never distributed had no distribution moment to
    forecast). What goes is every limb a disposition trips: the cert arm's
    disposition and resolution date, the merits arm's latched judgment,
    termination and stale-grant bound, and the scope rules, which a caller asks
    separately.

    The missed-forecast monitor's "non-forecastable moment" test
    (:mod:`fedcourtsai.pipeline.missed`); the forward fan-out keeps the stricter
    :func:`forecastable_event_ids`.
    """
    application = (
        row is not None
        and row.court == "scotus"
        and corpus.is_scotus_application_form(row.docket_number)
    )
    if _declares_forecastable(event, Stage.interim):
        return application
    if _declares_forecastable(event, Stage.merits):
        return row is not None and corpus.opens_merits_proceeding(row)
    if application or _premature_distribution_cell(event, row):
        return False
    if _declares_forecastable(event, Stage.cert):
        return True
    if event.kind not in _FORECASTABLE_KINDS:
        return False
    spec = moments.spec_for(event.event_id)
    return spec is None or spec.ordinal == 0


def resolved_events(
    corpus_db_path: Path,
    court_id: str,
    docket_id: int,
    *,
    backend: corpus.CorpusBackend | None = None,
) -> list[str]:
    """Event ids the corpus tracks as resolved (``resolved = 1``).

    The mirror of :func:`open_events`: an event whose ``outcome.json`` has been
    recorded is flipped resolved in the corpus, making it ready for
    ``run-evaluate``. A merits event closed because its proceeding ended with
    nothing decided (``merits-terminated``) has nothing to grade against and
    is left out. Empty (not created) if the local corpus does not exist yet;
    ``backend`` selects the read backend (see :func:`corpus.connect_readonly`).
    """
    choice = corpus.resolve_backend(backend)
    if choice == "local" and not corpus_db_path.exists():
        return []
    case_id = ids.case_id(court_id, docket_id)
    with corpus.connect_readonly(corpus_db_path, backend=choice) as conn:
        events = corpus.events_for_case(conn, case_id)
    return [
        event.event_id
        for event in events
        if event.resolved
        and event.resolved_without_outcome_reason != corpus.NO_OUTCOME_MERITS_TERMINATED
    ]


def unforecastable_listed_events(
    corpus_db_path: Path,
    court_id: str,
    docket_id: int,
    *,
    today: date,
    backend: corpus.CorpusBackend | None = None,
) -> dict[str, str]:
    """Why the corpus refuses each of a case's events, keyed by event id.

    The re-check for events a caller *lists* rather than selects: queue
    selection (:func:`forecastable_events`) applies every forecastability rule,
    but a named case list carries its own event ids, and replaying an old one
    bypasses selection entirely. This is the same refusal read back from the
    corpus at fan-out time, in the two classes that turn a listed event
    unforecastable while the round waits:

    * **Resolved since listing** — the event carries ``resolved = 1``. A case
      list is composed when its events are open and fanned out whenever the
      round that reads it runs, and a review hold can put an arbitrary gap
      between the two.
    * **Merits proceeding no longer forecastable** — the row fails one of the
      row-level arms of the selection predicate (:func:`_merits_forecastable`):
      the grant no longer opens a merits proceeding (a docket re-resolved to
      ``gvr`` leaves the cert order carrying the disposition), a judgment or
      termination is latched while the event stays open for triage, or the
      grant is :func:`fedcourtsai.corpus.is_stale_unparsed_grant`. Each is a
      decided or non-existent proceeding a forward cell must not forecast, and
      for all of them this seam is load-bearing: provisioning's forward gate
      re-refuses only the latched-judgment and terminated arms, so the gvr and
      stale classes have no later backstop. The refusal is a property of the
      *proceeding*, not of one moment, so every declared merits moment is
      refused together — keyed per event id without consulting the events
      table, since a merits moment absent from the corpus is still a moment of
      the proceeding the listing names. ``today`` anchors the stale bound,
      passed by the caller so one run's decisions cannot straddle midnight.

    Where both classes apply the resolved reason wins, because it is the one
    that says what to do next (grade it). The row-only scope refusals
    (``predict_excluded``, out-of-scope) are not re-stated here — the scope
    gate drops those whole cases before event resolution. Empty (not created)
    if the local corpus does not exist yet; ``backend`` selects the read
    backend (see :func:`corpus.connect_readonly`).
    """
    choice = corpus.resolve_backend(backend)
    if choice == "local" and not corpus_db_path.exists():
        return {}
    case_id = ids.case_id(court_id, docket_id)
    with corpus.connect_readonly(corpus_db_path, backend=choice) as conn:
        events = corpus.events_for_case(conn, case_id)
        row = corpus.get_row(conn, case_id)
    reasons = {
        event.event_id: "the corpus records it resolved (it closed since the run was queued)"
        for event in events
        if event.resolved
    }
    if row is not None:
        refusal = _merits_listing_refusal(row, today=today)
        if refusal is not None:
            for spec in moments.moments_for(Stage.merits):
                reasons.setdefault(spec.event_id, refusal)
    return reasons


def _merits_listing_refusal(row: corpus.CorpusRow, *, today: date) -> str | None:
    """Why a listed merits moment on this row is unforecastable, or ``None``.

    The row-level arms of :func:`_merits_forecastable`, read back as reasons;
    the arms must not drift apart, so any arm added there is owed here. The
    scope arm is deliberately absent (the scope gate drops those cases whole).
    """
    if row.merits_judgment is not None or row.merits_terminated is not None:
        return (
            "the corpus row already carries its merits outcome (a parsed judgment or a "
            "recorded termination held for triage), so a forward cell would forecast a "
            "decided docket"
        )
    if not corpus.opens_merits_proceeding(row):
        return (
            "the corpus row's grant no longer opens a merits proceeding (re-resolved so the "
            "cert order carries the disposition), so there is nothing left to forecast"
        )
    if corpus.is_stale_unparsed_grant(row, today=today):
        return (
            f"its cert grant is more than {corpus.STALE_GRANT_DAYS} days old with neither a "
            "parsed judgment nor a recorded termination, so the merits proceeding reads as a "
            "decided docket the record never resolved rather than a pending one"
        )
    return None


def event_recorded_closed(
    data_root: Path,
    court_id: str,
    docket_id: int,
    event_id: str,
    events: Sequence[corpus.CorpusEvent],
) -> str | None:
    """Why the record already treats ``event_id`` as closed, or ``None``.

    The record-side half of the forward gate, split out from
    :func:`forward_refusal_reason` because it needs no corpus row: the committed
    ``outcome.json`` and the event's own ``resolved`` flag are both readable
    under every backend, including the casestore source that exposes events but
    not rows. Empty ``event_id`` (a caller that scoped no event) checks nothing
    here — the row-level decided check in :func:`forward_refusal_reason` covers
    that shape.
    """
    if not event_id:
        return None
    outcome_path = CasePaths(data_root, court_id, docket_id).event(event_id).outcome
    if outcome_path.is_file():
        return f"the ledger already records an outcome for {event_id}"
    found = next((e for e in events if e.event_id == event_id), None)
    if found is not None and found.resolved:
        return f"the corpus records {event_id} resolved"
    return None


def forward_refusal_reason_from_parts(
    data_root: Path,
    court_id: str,
    docket_id: int,
    event_id: str,
    events: Sequence[corpus.CorpusEvent],
    row: corpus.CorpusRow | None,
) -> str | None:
    """Why the **record** says no forward cell may be minted for this event.

    The mechanical companion to the snapshot-text guard in provisioning
    (:func:`fedcourtsai.pipeline.outcome.forward_leakage`): that one asks
    whether the provisioned payload *discloses* the outcome, this one asks
    whether the outcome *exists* — and a stale snapshot from a paused pipeline
    answers the first question with
    silence while the second still says no. Three checks, most specific first:
    the committed ``outcome.json`` and the corpus event's ``resolved`` flag
    (both via :func:`event_recorded_closed`), then the row's own latched
    outcome for the event's stage — the merits judgment for a merits moment,
    the disposition / resolution date for everything else. That mirrors the
    decided-row refusals every forecastable predicate applies at queue time
    (the cert and merits arms' own, :func:`_row_decided` on the case-baseline
    and interim arms), so the two seams agree on a decided row. Deliberately **not** full
    :func:`forecastable_event_ids` membership: scope and selection are the
    plan seams' questions (the predict matrix re-asks them), and the corpus
    row legitimately lags its own snapshot — a merits cell provisioned on the
    grant order that opened it must not be refused because the row has not
    latched the grant yet. This gate asks only the question provisioning owns:
    does the record already hold this event's outcome?

    Pure over its inputs so provisioning can feed it the events and row it
    already read on its own connection (one connection per cell, and the
    ranged egress counters stay complete); :func:`forward_refusal_reason` is
    the connection-opening wrapper for callers that hold none.
    """
    closed = event_recorded_closed(data_root, court_id, docket_id, event_id, events)
    if closed is not None or row is None:
        return closed
    spec = moments.spec_for(event_id) if event_id else None
    if spec is not None and spec.stage is Stage.merits:
        if row.merits_judgment is not None:
            return "the corpus already latched the merits judgment"
        if row.merits_terminated is not None:
            # No disposition was ever entered, so no judgment can latch — but
            # the proceeding is over, and a forward cell on it would be
            # forecasting a question the docket already closed.
            return (
                "the corpus records the merits proceeding terminated without a "
                f"disposition ({row.merits_terminated})"
            )
    elif row.disposition is not None or corpus.resolution_date(row) is not None:
        return "the corpus records the case decided"
    return None


def forward_refusal_reason(
    corpus_db_path: Path,
    data_root: Path,
    court_id: str,
    docket_id: int,
    event_id: str,
    *,
    backend: corpus.CorpusBackend | None = None,
) -> str | None:
    """:func:`forward_refusal_reason_from_parts` over its own corpus read.

    Returns ``None`` when the record raises no objection — including when the
    local corpus is absent, where there is no record to consult (the snapshot
    read that precedes this in provisioning fails loudly on that shape anyway).
    """
    choice = corpus.resolve_backend(backend)
    if choice == "local" and not corpus_db_path.exists():
        return None
    case_id = ids.case_id(court_id, docket_id)
    with corpus.connect_readonly(corpus_db_path, backend=choice) as conn:
        events = corpus.events_for_case(conn, case_id)
        row = corpus.get_row(conn, case_id)
    return forward_refusal_reason_from_parts(data_root, court_id, docket_id, event_id, events, row)


def event_has_claimable_prediction(
    data_root: Path, court_id: str, docket_id: int, event_id: str
) -> bool:
    """Whether the event holds a prediction in the process scope a new cell would join.

    The **comparability** gate on the predict sweep's cohort-completion
    carve-out, and the reason that carve-out is not simply
    :func:`fedcourtsai.matrix.event_has_predictions`. Completing a cohort is
    only worth spending on when the completed cohort is one a claimable board
    actually counts, and the board's scope is the frozen partition: `stratify`
    keeps a cell only where the scored predictor's *latest* prediction is its
    counted cell on the event (:func:`prediction_counts`). A cell minted now is stamped
    with a blessed digest at a post-freeze instant and so lands in that
    partition — so completing an event whose existing cohort is entirely
    **unfrozen** does not finish a cohort at all: it manufactures an event on
    which one engine is scored and its rivals are structurally excluded, which
    is the differential-coverage shape a cross-engine claim may not be read
    over. The predicate refuses exactly that, and admits the case the carve-out
    exists for — an event whose cohort a board already counts, missing an engine.

    Keyed per predictor on the latest prediction — the right key *here*, where
    no evaluation exists yet to name a graded run, and exactly the fallback
    rule :func:`scored_prediction` gives an unstamped record — so this answers
    the question the board will ask rather than a near-miss of it. While no
    freeze is in force there is a single process scope and any committed
    prediction qualifies.
    """
    predictions_root = CasePaths(data_root, court_id, docket_id).event(event_id).predictions_dir
    by_predictor: dict[str, list[Prediction]] = {}
    for path in predictions_root.glob("*/*/prediction.json"):
        prediction = read_model(path, Prediction)
        by_predictor.setdefault(prediction.predictor_id, []).append(prediction)
    if not freeze_in_force():
        return bool(by_predictor)
    return any(_counted_among(latest_resolvable(runs), runs) for runs in by_predictor.values())


def predictor_holds_no_counted_prediction(
    data_root: Path, court_id: str, docket_id: int, event_id: str, predictor_id: str
) -> bool:
    """Whether this predictor has committed cells on the event and none of them counts.

    The **ledger half** of the re-predict rule
    (:func:`fedcourtsai.pipeline.pull.derive_predict_backlog`): a predictor
    whose every forecast of an event is **de-counted** holds a cell no
    claimable board will ever count, so while the event is still forward it is
    owed a cell under the process in force. Answers only the ledger question —
    whether the event is genuinely forward, and whether its moment is still
    open, are the deriver's corpus-side gates.

    A cell is de-counted where it sits in no counting window (unstamped, a
    digest no window names — the labels before ``proc-v8`` — or a stamp before
    its window opened), where its window was **revoked**, or where it is a
    later-window cell stamped before the revocation of the earlier window it
    stood behind (:func:`fedcourtsai.process_version.counted_on_event`). A
    **closed** window is none of these: its cells keep counting, so a
    supersession re-owes nothing — an event on which a closed window holds a
    counted cell is not re-owed, and the successor's backlog reaches only the
    events its predecessor did not.

    Three ways to be false, and each is a different case:

    * **No committed prediction at all.** That is the ordinary backlog's
      never-predicted arm, not this one; keeping the two disjoint is what lets
      the deriver order re-owed cells behind never-predicted ones.
    * **A counted cell already exists** for this predictor on this event, at
      any run. Deliberately ``any`` over every run rather than
      :func:`event_has_claimable_prediction`'s latest-run reading: the question
      there is which cohort a *board* counts, while the question here is
      whether the project has already paid this engine a counted forecast of
      this event. Answered on the latest run alone, a de-counted re-run
      committed after a counted cell would buy a third forecast of the same
      moment; answered this way it does not.
    * **No freeze is in force.** There is then one process scope, every
      committed prediction is in it, and the partition this rule repairs does
      not exist.
    * **A cell is pending** (:func:`fedcourtsai.process_version.is_pending`):
      its digest is registered but its registration's carrying merge has not
      stamped it yet. It counts nowhere today, but it is not de-counted — the
      stamp opens its window — so re-owing the event would buy a second
      forecast of a moment the engine has already forecast under the process
      about to count.

    What this reading deliberately does **not** repair: a predictor holding a
    counted cell at an older run and a de-counted one at its latest.
    ``stratify`` reads the latest resolvable run and drops the cell; this reads
    every run and declines to re-owe it, so the event stays out of the board.
    That asymmetry is the price of the choice above and not an oversight — the
    state needs a de-counted run committed *after* a counted one, which the
    lanes do not produce — and closing it by keying on the latest run would
    reopen the case that choice exists to refuse.
    """
    if not freeze_in_force():
        return False
    predictions_root = CasePaths(data_root, court_id, docket_id).event(event_id).predictions_dir
    pattern = f"{predictor_id}/*/prediction.json"
    runs = [read_model(path, Prediction) for path in predictions_root.glob(pattern)]
    if any(is_pending(run.process_version) for run in runs):
        return False
    return bool(runs) and not any(_counted_among(run, runs) for run in runs)


def _counted_among(prediction: Prediction, runs: Sequence[Prediction]) -> bool:
    """Whether ``prediction`` counts, given every run its predictor holds on the event."""
    return counted_on_event(
        prediction.process_version, lambda: [run.process_version for run in runs]
    )


def latest_resolvable(runs: Sequence[Prediction]) -> Prediction:
    """The newest of one predictor's runs on one event that latest-resolution may pick.

    By :func:`fedcourtsai.integrity.cell_clock`, first maximum in the given
    order, over the runs :func:`fedcourtsai.process_version.resolvable_runs`
    leaves — so a later window's cell is never picked in place of the earliest
    window's counted one. ``runs`` must be non-empty; the filter never empties
    a non-empty list, since the earliest window's cells always survive it.
    """
    return max(resolvable_runs(runs, lambda run: run.process_version), key=cell_clock)


def predictor_stamps(event_dir: Path, predictor_id: str) -> list[ProcessVersion | None]:
    """Every harness stamp one predictor committed on one event, in path order."""
    return [
        read_model(path, Prediction).process_version
        for path in sorted(event_dir.glob(f"predictions/{predictor_id}/*/prediction.json"))
    ]


def prediction_counts(event_dir: Path, predictor_id: str, prediction: Prediction) -> bool:
    """Whether ``prediction`` is its predictor's counted forecast of the event at ``event_dir``.

    The event-aware counting rule
    (:func:`fedcourtsai.process_version.counted_on_event`) over the predictor's
    sibling runs, read from the ledger only where the tie-break has something
    to decide. The one predicate every frozen-scope reader applies to the
    prediction it scores.
    """
    return counted_on_event(
        prediction.process_version, lambda: predictor_stamps(event_dir, predictor_id)
    )


def in_population(event_dir: Path, population: Population) -> bool:
    """Whether the event at ``event_dir`` is in ``population``.

    ``event_dir`` is ``<cases>/<court>/<docket>/events/<event>``.

    The population guard every figure reader applies: the SCOTUS figures read
    the SCOTUS population only, so a prediction slice's events
    (:mod:`fedcourtsai.prediction_slices`) never pool with the Court's, and a
    slice's own figures read its list only.
    """
    docket = event_dir.parents[1].name
    return docket.isdigit() and population.admits(event_dir.parents[2].name, int(docket))


def unpopulated_cases(data_root: Path, slices: Mapping[str, Population]) -> list[str]:
    """Every case with a committed cell that no population admits, in case-id order.

    A cell is a ``prediction.json`` or an ``evaluation.json``. Its case must be a
    SCOTUS docket or a docket an enabled slice's list names (``slices``, from
    :func:`fedcourtsai.prediction_slices.load_slices`); a cell anywhere else is
    read by no figure, since every figure reader keeps to one population
    (:func:`in_population`). Returns nothing where the ledger does not exist yet.
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return []
    stray: set[str] = set()
    for pattern in (
        "*/*/events/*/predictions/*/*/prediction.json",
        "*/*/events/*/evaluations/*/*/*/evaluation.json",
    ):
        for path in cases_dir.glob(pattern):
            case_dir = path.relative_to(cases_dir).parts
            court_id, docket = case_dir[0], case_dir[1]
            case_id = f"{court_id}/{docket}"
            if population_of(case_id, slices) is None:
                stray.add(case_id)
    return sorted(stray)


def iter_evaluations(
    data_root: Path, *, population: Population | None = SCOTUS_POPULATION
) -> list[Evaluation]:
    """Every ``evaluation.json`` in the derived ledger, in stable path order.

    Walks ``data/cases/<court>/<docket>/events/<event>/evaluations/<evaluator>/
    <predictor>/<run>/evaluation.json`` and validates each against the schema, so
    a reader sees only well-formed rows. Returns nothing if the ledger does not
    exist yet (reading must not create it).

    Deliberately **uncollapsed**, unlike :func:`stratify`: its caller is the ops
    report's leakage digest, an all-versions diagnostic whose subject is what
    each grading recorded, so a superseded run is evidence rather than a
    duplicate. Nothing that scores a predictor reads the ledger this way.
    ``population`` (the SCOTUS docket by default) is the guard
    :func:`in_population` states; ``None`` reads every population, which is the
    ops report's reading, since a leak in a slice's cell is as much its subject
    as one in the Court's.
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return []
    pattern = "*/*/events/*/evaluations/*/*/*/evaluation.json"
    return [
        read_model(path, Evaluation)
        for path in sorted(cases_dir.glob(pattern))
        # <event_dir>/evaluations/<evaluator>/<predictor>/<run>/evaluation.json
        if population is None or in_population(path.parents[4], population)
    ]


def _declares_forecastable(event: corpus.CorpusEvent, stage: Stage) -> bool:
    """Whether ``event`` is a declared, fan-out-eligible moment of ``stage``.

    The kind/stage pair an admission used to spell out, read off the register
    instead — so adding a moment is a table row rather than an edit to every
    predicate that has to admit it, and a declared-but-switched-off moment
    (``forecastable=False``) stays out of the fan-out without a second flag
    anywhere.
    """
    spec = moments.spec_for(event.event_id)
    return (
        spec is not None
        and spec.stage is stage
        and spec.forecastable
        and event.stage == stage
        and event.kind == spec.kind
    )


def normalized_stage(kind: EventKind, stage: Stage | None) -> Stage | None:
    """The decision standard a cell reads as, normalizing an unrecorded stage.

    A missing or null stage on a petition/appeal-kind event reads as **cert** —
    the case-baseline kinds resolve on the cert standard by construction — while
    a null stage on any other kind stays no-stage, since nothing says which rule
    would govern. The twin of :func:`normalized_moment` on the other axis, and
    one rule in one place: the stratified boards and every surface that captions
    a number by its stage have to agree about what a null means, or the same cell
    reads as two different populations.
    """
    if stage is None and kind in _FORECASTABLE_KINDS:
        return Stage.cert
    return stage


def normalized_moment(stage: Stage | None, moment: Moment | None) -> Moment | None:
    """The forecast moment a cell reads as, normalizing an unrecorded one.

    A record written before the moment axis existed carries none, and its event
    is by construction the stage's **first** moment — there was no second one to
    be. Normalizing here rather than back-filling the record follows the stage
    rule directly above: the join decides what a legacy artifact reads as, and
    the artifact keeps saying only what its writer knew.
    """
    return moment if moment is not None else (first_moment(stage) if stage is not None else None)


class ExcludedCell(NamedTuple):
    """A scored cell an integrity rule kept out of every stratum, and why.

    Shared by the two independent exclusions :func:`stratify` applies — the
    forward-claim rule and the leakage bit — so both publish the same
    ``(cell, reason)`` shape and one stderr reporter can name either.
    """

    evaluation: Evaluation
    reason: str


class SetAsideCell(NamedTuple):
    """A scored cell set aside from the default figures, its stratum kept, and why.

    Unlike :class:`ExcludedCell`, the cell keeps its stratum, stage and moment:
    a set-aside cell is put back in the sensitivity figures beside each default
    it moved (:mod:`fedcourtsai.set_aside`), so it must still know where it
    would have been counted.
    """

    cell: StratifiedCell
    reason: SetAsideReason


def cell_polls(cell_dir: Path) -> tuple[DocketPollRecord | None, DocketPollRecord | None]:
    """A prediction cell's ``usage.json`` ``(pre_mint_poll, post_run_poll)``, ``None`` where absent.

    One read for both, since the increment-timing rule asks the post-run poll
    exactly where it has the pre-mint one in hand.
    """
    path = cell_dir / "usage.json"
    if not path.is_file():
        return None, None
    usage = read_model(path, ModelUsage)
    return usage.pre_mint_poll, usage.post_run_poll


def pre_mint_poll(cell_dir: Path) -> DocketPollRecord | None:
    """A prediction cell's ``usage.json`` ``pre_mint_poll``, or ``None`` where absent."""
    return cell_polls(cell_dir)[0]


def post_run_poll(cell_dir: Path) -> DocketPollRecord | None:
    """A prediction cell's ``usage.json`` ``post_run_poll``, or ``None`` where absent."""
    return cell_polls(cell_dir)[1]


def _pre_mint_poll_state(cell_dir: Path) -> str | None:
    """A prediction cell's ``usage.json`` ``pre_mint_poll.state``, or ``None`` where absent."""
    poll = pre_mint_poll(cell_dir)
    return poll.state if poll is not None else None


#: The interim moment a response request opens, whose committed ``opened_at`` is
#: the request's docket date (the ingest parse's ``response_requested_at``).
_RESPONSE_REQUESTED_EVENT_ID: str = next(
    spec.event_id
    for spec in moments.moments_for(Stage.interim)
    if spec.moment == Moment.response_requested
)


def increment_signal_day(event_dir: Path, claim_id: str, outcome: Outcome | None) -> date | None:
    """The committed docket date of an increment claim's signal, or ``None`` where none is.

    What :func:`fedcourtsai.set_aside.increment_timing` reads when a cell carries
    no usable pre-mint poll, from the ledger alone:

    * ``cvsg-increment`` — the outcome's ``signals.cvsg_date``, the CVSG's date
      frozen at resolution;
    * ``response-requested-increment`` — the ``opened_at`` of the case's
      response-requested moment, which is minted dated by the request entry;
      ``None`` where that moment was never minted;
    * ``referral-increment`` — always ``None``: no committed artifact dates a
      referral (the outcome's flag carries no date and no moment opens on one),
      so an unpolled cell's referral timing is unassessable from the ledger.
    """
    if claim_id == "cvsg-increment":
        if outcome is None or outcome.signals is None:
            return None
        return outcome.signals.cvsg_date
    if claim_id == "response-requested-increment":
        path = event_dir.parent / _RESPONSE_REQUESTED_EVENT_ID / "event.yaml"
        if not path.is_file():
            return None
        return read_model(path, PredictableEvent).opened_at
    return None


def claim_set_asides(
    prediction: Prediction,
    evaluation: Evaluation,
    event_dir: Path,
    cell_dir: Path,
    outcome: Outcome,
) -> Mapping[str, SetAsideReason]:
    """The claim-grain set-asides inside one graded cell, keyed by claim id.

    :func:`fedcourtsai.set_aside.claim_set_aside_reason` over each row of the
    grading's committed claim block, with the two polls and the signal date
    read lazily — only for a forward cell's timed increment claim the record
    resolved. Empty for a cell with no block.
    """
    block = evaluation.claim_scores
    if block is None:
        return MappingProxyType({})
    polls_read: list[tuple[DocketPollRecord | None, DocketPollRecord | None]] = []

    def polls() -> tuple[DocketPollRecord | None, DocketPollRecord | None]:
        if not polls_read:
            polls_read.append(cell_polls(cell_dir))
        return polls_read[0]

    held: dict[str, SetAsideReason] = {}
    for row in block.claims:
        if row.outcome is None or row.claim_id not in TIMED_INCREMENT_CLAIMS:
            continue
        context = prediction.context
        if context is None or context.mode != "forward":
            continue
        pre, post = polls()
        reason = claim_set_aside_reason(
            row.claim_id,
            row.outcome,
            prediction,
            pre,
            partial(increment_signal_day, event_dir, row.claim_id, outcome),
            post_poll=post,
        )
        if reason is not None:
            held[row.claim_id] = reason
    return MappingProxyType(held)


def scored_prediction(
    event_dir: Path, predictor_id: str, prediction_run_id: str | None
) -> Prediction | None:
    """The prediction an evaluation graded, or ``None`` where the predictor wrote none.

    The one join rule every evaluation reader shares — the stratified boards,
    the leaderboard's agreement views, the stamp-time computations, and the
    ``validate`` gates all resolve through here, so no two enforcers of one
    rule can score different predictions. A harness-stamped
    ``prediction_run_id`` names the graded run outright; a record stamped
    before the field existed — or one naming a run whose artifact is gone, a
    state the append-only ledger does not produce and ``validate`` refuses —
    falls back to the predictor's **latest** prediction by
    :func:`fedcourtsai.integrity.cell_clock` — never a later window's cell the
    earliest-window tie-break leaves uncounted
    (:func:`fedcourtsai.process_version.resolvable_runs`) — the historical rule
    the stamp exists to replace. The path is assembled inline because ``event_dir`` is a
    bare directory here, not a :class:`fedcourtsai.paths.EventPaths` — it
    mirrors the glob one line below.
    """
    graded = scored_prediction_cell(event_dir, predictor_id, prediction_run_id)
    return graded[1] if graded is not None else None


def scored_prediction_cell(
    event_dir: Path, predictor_id: str, prediction_run_id: str | None
) -> tuple[Path, Prediction] | None:
    """:func:`scored_prediction` with the run directory it resolved to.

    The same rule, returned with the graded run's directory so a caller keying
    rows on the ledger path — the dataset export's prediction identity — joins
    a grading to the run it graded without trusting the document's own
    ``run_id``.
    """
    if prediction_run_id is not None:
        named = event_dir / "predictions" / predictor_id / prediction_run_id / "prediction.json"
        if named.is_file():
            return named.parent, read_model(named, Prediction)
    files = sorted(event_dir.glob(f"predictions/{predictor_id}/*/prediction.json"))
    cells = [(path.parent, read_model(path, Prediction)) for path in files]
    candidates = resolvable_runs(cells, lambda cell: cell[1].process_version)
    return max(candidates, key=lambda cell: cell_clock(cell[1])) if candidates else None


class _ScopedCell(NamedTuple):
    """One in-scope ``evaluation.json`` with the siblings its stratum needs.

    :func:`stratify`'s first pass: the record, the event directory its path
    identifies, and the scored prediction the frozen gate already resolved —
    carried so the run collapse can drop a superseded grading before the
    outcome join, and so the survivor's prediction is not read twice.
    """

    evaluation: Evaluation
    event_dir: Path
    scored_prediction: Prediction


def _stratum_of(
    scored: Prediction,
    outcome: Outcome,
    *,
    breached: bool,
    policy: ForwardClaimPolicy,
) -> Stratum | None:
    """Which stratum a surviving cell lands in, or ``None`` where it lands in none.

    A mootness-basis outcome never enters the forward/retrospective skill
    aggregates — the label tracks vacatur practice, not cert-worthiness — so it
    routes procedural whatever the timing says. A cell whose forward claim its
    own record contradicts is dropped under ``policy="exclude"`` (the ``None``
    return) and forced retrospective under the other, procedural still winning.
    Every other cell takes the timing rule
    (:func:`fedcourtsai.integrity.classify_stratum`) on the scored prediction's
    harness clock.
    """
    procedural = outcome.disposition_basis == "mootness"
    if breached:
        if policy == "exclude":
            return None
        return PROCEDURAL if procedural else RETROSPECTIVE
    if procedural:
        return PROCEDURAL
    return classify_stratum(cell_clock(scored), outcome.resolved_at)


#: One scored cell's identity — ``(case, event, predictor, evaluator, run)``.
#: The join key for per-cell facts a surface reads beside the cells, since
#: ``Evaluation`` is not hashable.
EvaluationKey = tuple[str, str, str, str, str]


def evaluation_key(evaluation: Evaluation) -> EvaluationKey:
    """This evaluation's :data:`EvaluationKey`."""
    return (
        evaluation.case_id,
        evaluation.event_id,
        evaluation.predictor_id,
        evaluation.evaluator_id,
        evaluation.run_id,
    )


class StratifiedRun(NamedTuple):
    """:func:`stratify`'s result: the scorable cells, and what was excluded.

    ``claimed_forward`` is the breach check's denominator: in-scope cells whose
    harness record carried a forward-claiming context at all — what tells "no
    claim breached" apart from "nothing recorded a claim to check".

    ``superseded`` is how many in-scope gradings the run collapse dropped —
    the only place a re-grade is still countable. Every cell in ``cells`` is a
    survivor, so without this the operation leaves no trace on anything built
    downstream; the leaderboard publishes it so a standing that moved because a
    cell was re-graded says so. Counted **after** the scope gate, exactly where the
    collapse runs, so it is always "superseded within this scope" and never
    mixes a re-grade the scope excludes into a scoped board's audit line.

    ``leaked`` is the second, independent exclusion ledger: cells whose grading
    carries ``leakage_suspected``, dropped from every stratum whatever the
    forward-claim policy is. ``leakage_assessed`` is its denominator — in-scope
    cells whose grading recorded a bit that could carry information
    (:func:`fedcourtsai.integrity.leakage_assessed`) — because a null bit is "not
    assessed" rather than "clean", and so is an unsuspected verdict on a log
    that could not show the calls it would have rested on. A cell caught by
    both rules appears in ``excluded`` **and** ``leaked``: they answer
    different questions over one population, so the counts are published side
    by side and never summed.

    ``voided`` is the third ledger: in-scope gradings of an event
    :data:`fedcourtsai.voids.VOIDED_EVENTS` voids, whose outcome describes
    another petition. They leave the pass before anything is counted — no
    stratum, no window composition, no forward-claim or leakage denominator —
    because they are an observation of nothing, and the boards publish their
    count so the de-count is never silent.

    ``cell_windows`` maps each in-scope cell (:func:`evaluation_key`) to the
    counting window its scored prediction sits in — what a pooled figure's
    composition counts and the by-protocol cut keys on. Empty on an
    all-versions pass, whose cells carry no window.

    ``set_aside`` is the fourth ledger, and the only one whose cells keep
    their stratum: cells the record cannot show to be forward, or to stand at
    the state they were frozen at
    (:func:`fedcourtsai.set_aside.set_aside_reason`), which leave ``cells`` —
    the default figures — and are put back in ``with_set_aside``, the same
    pass's cells in path order with them counted, which a sensitivity figure
    is built over (:meth:`sensitivity_cells`). Asked last, of a cell every
    other rule kept, so a cell is never in two ledgers for one fact.

    ``claim_set_aside`` is the claim grain beside it: for each joined cell
    (:func:`evaluation_key`) — default or cell-grain set-aside alike — the
    claims inside its block a claim-grain reason sets aside
    (:func:`claim_set_asides`). The cell stays where the cell-grain rules put
    it; a claim surface takes those claims' scores out of its default figures
    and counts them back only in that reason's own sensitivity line.
    """

    cells: list[StratifiedCell]
    excluded: list[ExcludedCell]
    leaked: list[ExcludedCell]
    claimed_forward: int = 0
    superseded: int = 0
    leakage_assessed: int = 0
    cell_windows: Mapping[EvaluationKey, CountingWindow] = MappingProxyType({})
    voided: Sequence[ExcludedCell] = ()
    set_aside: Sequence[SetAsideCell] = ()
    with_set_aside: Sequence[StratifiedCell] = ()
    claim_set_aside: Mapping[EvaluationKey, Mapping[str, SetAsideReason]] = MappingProxyType({})

    def sensitivity_cells(self) -> Sequence[StratifiedCell]:
        """The default cells with every set-aside cell put back, in path order.

        The population a sensitivity figure is built over: ``cells`` itself
        where nothing was set aside.
        """
        return self.with_set_aside if self.set_aside else self.cells


def _drop_voided(
    survivors: Sequence[_ScopedCell],
) -> tuple[list[_ScopedCell], list[ExcludedCell]]:
    """Split the collapse's survivors into kept cells and voided-event gradings.

    A voided event's outcome describes another petition, so its gradings are an
    observation of nothing: they leave before any stratum, window or
    denominator counts them, into the ledger the boards publish.
    """
    kept: list[_ScopedCell] = []
    voided: list[ExcludedCell] = []
    for cell in survivors:
        reason = voided_reason(cell.evaluation)
        if reason is None:
            kept.append(cell)
        else:
            voided.append(ExcludedCell(cell.evaluation, reason))
    return kept, voided


def stratify(  # noqa: PLR0912, PLR0915 - one pass: scope gate, collapse, window key, four ledgers
    data_root: Path,
    *,
    frozen_only: bool = True,
    policy: ForwardClaimPolicy = FORWARD_CLAIM_POLICY,
    apply_set_aside: bool = True,
    population: Population = SCOTUS_POPULATION,
) -> StratifiedRun:
    """Every evaluation joined to its stratum, stage, and forecast moment, in path order.

    For each ``evaluation.json``, reads the scored predictor's prediction(s) for
    the same event and the event's ``outcome.json`` — all committed artifacts, so
    the split is deterministic and offline — and classifies the cell forward vs
    retrospective (:func:`fedcourtsai.integrity.classify_stratum`), on the
    prediction's **harness clock** (:func:`fedcourtsai.integrity.cell_clock` —
    the process stamp, with the agent-written ``created_at`` only as the
    unstamped fallback: the stratum boundary is a pre-registration boundary and
    must not rest on a clock the agent controls). The clock that decides is
    the **scored** prediction's — the run the evaluation's harness-stamped
    ``prediction_run_id`` names (:func:`scored_prediction`) — so a predictor's
    later replay of an already-graded event cannot move the graded cell's
    stratum in either direction. A record stamped before the field existed
    falls back to the predictor's **latest** prediction's clock: the
    conservative reading for an ambiguous join, since it never presents a
    possibly post-resolution prediction as a forward forecast. An
    evaluation can only exist for a resolved event with a real prediction (the
    referential checks enforce both), so a missing sibling artifact raises
    rather than guessing a stratum.

    **One grading per cell per judge.** A re-graded cell commits a second
    ``evaluation.json`` beside the first, and both describe one observation, so
    the scoped records are collapsed on ``(case, event, predictor, evaluator)``
    — newest by harness clock
    (:func:`fedcourtsai.integrity.latest_evaluation_runs`) — before anything is
    joined or counted. Every surface built on this stream inherits the collapse,
    so no board, claim aggregate, or exclusion count can double-count a
    re-grade. The collapse never reaches across evaluators: a panel of judges on
    one prediction is several observations, which is what the ``evaluators``
    counts and the agreement views measure. It runs **after** the scope gate
    below, so a re-grade outside the scope cannot displace the in-scope grading
    it superseded — and how many gradings it dropped comes back as
    ``superseded``, since a survivor carries no mark of having superseded
    anything and the boards have nothing else to audit a re-grade from.

    A cell whose harness record **contradicts its own forward claim**
    (:func:`fedcourtsai.integrity.forward_claim_breach` — ``context.mode``
    says forward, the outcome existed when the harness ran it) is not a valid
    observation of any stratum. Under ``policy="exclude"`` (the pre-registered
    default) it lands in ``excluded`` and never in ``cells``; under
    ``policy="retrospective"`` it is forced into the retrospective stratum
    *and* still listed in ``excluded``, so both variants publish the same
    count and the boards' ``forward_claim`` block states which rule built
    them.

    A cell whose grading carries **``leakage_suspected``**
    (:func:`fedcourtsai.integrity.leakage_excluded`) lands in ``leaked`` and
    never in ``cells``, whatever ``policy`` says: the evaluators' bit reports
    that the graded prediction may have read its own outcome, which is not an
    observation of forecasting skill in any stratum. The rule is independent of
    the forward-claim one — the timing split rests on a clock that cannot see a
    leak, so a leaked cell whose outcome resolves *after* its prediction's
    harness clock would otherwise classify forward and be published as claimable
    performance — and a cell both rules catch is listed in both ledgers, since
    they answer different questions over one population. It changes membership
    and never a value: no score on any record is touched.

    The third element is the event's decision **stage**, read off its committed
    ``event.yaml`` and normalized for stratification: a petition/appeal-kind
    event with no recorded stage reads as **cert** — the case-baseline kinds
    resolve on the cert standard by construction — while a null stage on any
    other kind stays ``None`` (no stage, never guessed into one). The
    leaderboard segments its stage axis on this value.

    ``frozen_only`` (the default) keeps only cells whose scored prediction is
    its predictor's **counted** forecast of the event (:func:`prediction_counts`
    — in a counting window, and the earliest window's where the predictor holds
    cells from several), so every
    surface built on this stream — the leaderboard and the ops report both — is
    the frozen headline by construction and the two cannot disagree. It filters on
    the *prediction's* stamp, not the evaluation's digest: the competitor being
    ranked is the predictor. The scored prediction is the one the evaluation's
    harness-stamped ``prediction_run_id`` names — so a grading of a de-counted
    prediction stays attributed to that prediction and cannot ride a frozen
    re-run of the same cell into the counted figures — falling back, for
    records stamped before the field existed, to the predictor's latest
    prediction for the event. The evaluation's own **harness stamp**
    must additionally be at or after the instant that opened that prediction's
    window (:func:`process_version.graded_in_window` — its digest is recorded
    but not enforced, and a successor's later instant is not the gate): under
    the latest-prediction fallback, without the time gate a shakedown
    evaluation would ride into the frozen headline the moment the same
    predictor re-ran its event under the frozen process. An unstamped
    shakedown prediction is never frozen, so the shakedown ledger drops out
    for free.
    ``frozen_only=False`` is the all-versions view, which reproduces every
    scored cell regardless of process.

    **Windows pool, and say so.** Under ``frozen_only`` each in-scope cell's
    scored prediction sits in exactly one counting window, and ``cell_windows``
    names it per cell. A predictor's default figure pools its counted cells
    across every non-revoked window — its forward track record, one counted
    forecast per event — so a caller states the composition beside the pooled
    value and keeps the per-window figure as the by-protocol cut
    (``docs/process-version.md``). Two of one predictor's windows sharing a
    label raise :class:`PooledWindowsError`: no caller could publish them apart.

    **Set-aside cells leave the default.** A cell every rule above kept, but
    whose record cannot show it was made before its outcome was public
    (:func:`fedcourtsai.set_aside.set_aside_reason`), lands in ``set_aside``
    with its stratum rather than in ``cells``, and ``with_set_aside`` holds the
    pass's cells with it counted, for the sensitivity figure beside each
    default it moves. The claim grain rides the same pass: the claims inside
    each joined cell's block that a claim-grain reason sets aside are listed in
    ``claim_set_aside``, and the cell itself stays where the cell rules put it.
    ``apply_set_aside=False`` keeps every such cell in ``cells`` and leaves all
    three empty — the computation the published Release 1
    artifacts were built under, which their own commands
    (``release-sensitivity``, the cohort cut, the dataset export) keep, so a
    re-run of them reproduces what was published.

    **One population.** Only cells whose case is in ``population`` — the
    SCOTUS docket by default — enter the pass (:func:`in_population`), before
    the scope gate and so before anything is collapsed or counted: a
    prediction slice's events are a population of their own and never pool
    into a SCOTUS figure.
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return StratifiedRun([], [], [])
    cells: list[StratifiedCell] = []
    with_set_aside: list[StratifiedCell] = []
    set_aside: list[SetAsideCell] = []
    claim_set_aside: dict[EvaluationKey, Mapping[str, SetAsideReason]] = {}
    excluded: list[ExcludedCell] = []
    leaked: list[ExcludedCell] = []
    assessed_count = 0
    claimed_forward = 0
    scoped: list[_ScopedCell] = []
    for path in sorted(cases_dir.glob("*/*/events/*/evaluations/*/*/*/evaluation.json")):
        # event_dir/evaluations/<evaluator>/<predictor>/<run>/evaluation.json
        event_dir = path.parents[4]
        if not in_population(event_dir, population):
            continue
        evaluation = read_model(path, Evaluation)
        scored = scored_prediction(event_dir, evaluation.predictor_id, evaluation.prediction_run_id)
        if scored is None:
            raise FileNotFoundError(
                f"{path} grades a predictor with no committed prediction on this "
                f"event — the referential checks refuse this ledger"
            )
        if frozen_only and not (
            prediction_counts(event_dir, evaluation.predictor_id, scored)
            and graded_in_window(evaluation.process_version, scored.process_version)
        ):
            continue
        scoped.append(_ScopedCell(evaluation, event_dir, scored))

    # The run collapse runs *after* the scope gate, never before: a cell graded
    # under the frozen process and re-graded outside it must keep the frozen
    # grading on the frozen board rather than lose the cell to a newer run the
    # board does not admit. Every counter below therefore sees one grading per
    # (case, event, predictor, evaluator).
    survivors = latest_evaluation_runs(scoped, lambda cell: cell.evaluation)
    # A voided event's gradings leave here, after the collapse (so a re-grade of
    # one still counts as superseded) and before anything else counts them.
    kept, voided = _drop_voided(survivors)
    # The one place a re-grade is still countable: every survivor below is
    # indistinguishable from a cell that was graded once, so the boards take
    # their audit line from this difference rather than re-scanning the ledger.
    superseded = len(scoped) - len(survivors)
    survivors = kept
    cell_windows: dict[EvaluationKey, CountingWindow] = {}
    if frozen_only:
        for cell in survivors:
            window = window_of(cell.scored_prediction.process_version)
            if window is not None:
                # A window records whose digest it counts; a cell of another
                # predictor stamped with that digest is a mis-attributed cell,
                # and retirement read off the registry would follow it.
                if (
                    window.predictor_id is not None
                    and window.predictor_id != cell.evaluation.predictor_id
                ):
                    raise ValueError(
                        f"{cell.event_dir}: {cell.evaluation.predictor_id}'s scored prediction "
                        f"carries {window.predictor_id}'s digest ({window.label}, "
                        f"{window.digest}) — the counting window names another predictor"
                    )
                cell_windows[evaluation_key(cell.evaluation)] = window
    windows: dict[str, set[CountingWindow]] = {}
    for (_case, _event, predictor_id, _evaluator, _run), window in cell_windows.items():
        windows.setdefault(predictor_id, set()).add(window)
    refuse_shared_labels(
        ((pid, window) for pid, spans in windows.items() for window in spans),
        surface="frozen-scope cells",
    )
    for evaluation, event_dir, scored in survivors:
        outcome = read_model(event_dir / "outcome.json", Outcome)
        if scored.context is not None and scored.context.mode == "forward":
            claimed_forward += 1
        if leakage_assessed(evaluation, scored.run_id):
            assessed_count += 1
        breach = forward_claim_breach(scored, outcome)
        if breach is not None:
            excluded.append(ExcludedCell(evaluation, breach))
        # Both ledgers are filled before either drops the cell, so a cell the
        # two rules both catch is counted in both — they answer different
        # questions over one population, and netting them would understate
        # whichever ran second.
        if leakage_excluded(evaluation):
            leaked.append(ExcludedCell(evaluation, LEAKAGE_EXCLUSION_REASON))
            continue
        stratum = _stratum_of(scored, outcome, breached=breach is not None, policy=policy)
        if stratum is None:
            continue
        event = read_model(event_dir / "event.yaml", PredictableEvent)
        stage = normalized_stage(event.kind, event.stage)
        joined: StratifiedCell = (
            evaluation,
            stratum,
            stage,
            normalized_moment(stage, event.moment),
        )
        with_set_aside.append(joined)
        court_id, _, docket_str = evaluation.case_id.partition("/")
        poll_dir = (
            CasePaths(data_root, court_id, int(docket_str))
            .event(evaluation.event_id)
            .prediction_dir(evaluation.predictor_id, scored.run_id)
        )
        reason = (
            set_aside_reason(
                evaluation.case_id,
                evaluation.event_id,
                scored,
                outcome,
                stage,
                partial(_pre_mint_poll_state, poll_dir),
            )
            if apply_set_aside
            else None
        )
        if apply_set_aside:
            held = claim_set_asides(scored, evaluation, event_dir, poll_dir, outcome)
            if held:
                claim_set_aside[evaluation_key(evaluation)] = held
        if reason is not None:
            set_aside.append(SetAsideCell(joined, reason))
            continue
        cells.append(joined)
    return StratifiedRun(
        cells,
        excluded,
        leaked,
        claimed_forward,
        superseded,
        assessed_count,
        cell_windows,
        voided,
        set_aside,
        with_set_aside if set_aside else [],
        MappingProxyType(claim_set_aside),
    )


def iter_stratified_evaluations(
    data_root: Path, *, frozen_only: bool = True, population: Population = SCOTUS_POPULATION
) -> list[StratifiedCell]:
    """:func:`stratify`'s scorable cells alone, for a caller that needs no ledger.

    The cells-only seam; the boards call :func:`stratify` directly so the two
    exclusion records they publish and the cells they aggregate come from one
    pass.
    """
    return stratify(data_root, frozen_only=frozen_only, population=population).cells


def ledger_cell_counts(
    data_root: Path, *, population: Population = SCOTUS_POPULATION
) -> tuple[int, int, int]:
    """``(prediction cells, events predicted, predicted events resolved)``.

    The pipeline-funnel counts the ops substance section leads with, read
    straight off the committed ledger tree: every ``prediction.json`` is one
    cell; the distinct event directories those cells live under are the
    predicted events; a predicted event counts resolved once its
    ``outcome.json`` has landed beside them. Only cells in ``population`` (the
    SCOTUS docket by default, :func:`in_population`) are counted, so the funnel
    and the :func:`stratify` cells beside it count one population. Returns
    zeros when the ledger does not exist yet (reading must not create it).
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return (0, 0, 0)
    prediction_files = [
        path
        for path in sorted(cases_dir.glob("*/*/events/*/predictions/*/*/prediction.json"))
        if in_population(path.parents[3], population)
    ]
    # prediction path: <event_dir>/predictions/<predictor>/<run>/prediction.json
    event_dirs = {path.parents[3] for path in prediction_files}
    resolved = sum(1 for event_dir in event_dirs if (event_dir / "outcome.json").exists())
    return (len(prediction_files), len(event_dirs), resolved)


class PredictedEventRef(NamedTuple):
    """One predicted event in the committed ledger, cheap enough to enumerate all of.

    The selection index behind the daily prediction-reading digest: identity and
    the newest run that wrote under the event, read from the *path* alone so
    choosing which event to feature never parses hundreds of documents. The
    chosen one is then loaded in full by :func:`load_predicted_event`.
    """

    case_id: str
    event_id: str
    latest_run_id: str


def iter_predicted_events(
    data_root: Path, *, population: Population = SCOTUS_POPULATION
) -> list[PredictedEventRef]:
    """Every event with at least one committed prediction, newest run first.

    ``latest_run_id`` is the newest run id under the event across all
    predictors; run ids are UTC timestamps, so descending lexical order is
    newest-first, and the ordering is total (case, then event) so two callers
    reading the same tree agree on "the newest event". Returns nothing if the
    ledger does not exist yet (reading must not create it). Only events in
    ``population`` (the SCOTUS docket by default, :func:`in_population`) are listed.
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return []
    # <cases>/<court>/<docket>/events/<event>/predictions/<predictor>/<run>/prediction.json
    by_event: dict[tuple[str, str], str] = {}
    for path in cases_dir.glob("*/*/events/*/predictions/*/*/prediction.json"):
        event_dir = path.parents[3]
        if not in_population(event_dir, population):
            continue
        docket = event_dir.parents[1].name
        key = (ids.case_id(event_dir.parents[2].name, int(docket)), event_dir.name)
        run_id = path.parent.name
        by_event[key] = max(by_event.get(key, ""), run_id)
    refs = [
        PredictedEventRef(case_id=case, event_id=event, latest_run_id=run)
        for (case, event), run in by_event.items()
    ]
    refs.sort(key=lambda ref: (ref.latest_run_id, ref.case_id, ref.event_id), reverse=True)
    return refs


class LedgerPrediction(NamedTuple):
    """One committed ``prediction.json``, with the identity its path carries.

    The flat read behind the case-centric boards: every prediction in the ledger
    with the case, event, predictor and run its path spells, so a caller
    collapsing runs never re-derives an identity from a document field the agent
    wrote. ``cell_path`` is the run directory spelled as ``data_root`` spells it
    — repo-relative under the default root, the same convention
    :class:`fedcourtsai.store.PredictionCell` records.
    """

    case_id: str
    court_id: str
    docket_id: int
    event_id: str
    predictor_id: str
    run_id: str
    prediction: Prediction
    cell_path: str


def ledger_counts(rows: Sequence[LedgerPrediction]) -> list[bool]:
    """For each row of :func:`iter_predictions`, whether it counts, in row order.

    :func:`fedcourtsai.process_version.counted_on_event` with each row's
    siblings — the same predictor's rows on the same event — read from
    ``rows`` rather than the ledger again. ``rows`` must hold every committed
    prediction of each (case, event, predictor) it holds any of, which a whole
    :func:`iter_predictions` pass does.
    """
    siblings: dict[tuple[str, str, str], list[ProcessVersion | None]] = {}
    for row in rows:
        key = (row.case_id, row.event_id, row.predictor_id)
        siblings.setdefault(key, []).append(row.prediction.process_version)
    counts: list[bool] = []
    for row in rows:
        stamps = siblings[(row.case_id, row.event_id, row.predictor_id)]
        counts.append(_counted_among_stamps(row.prediction.process_version, stamps))
    return counts


def _counted_among_stamps(
    stamp: ProcessVersion | None, stamps: Sequence[ProcessVersion | None]
) -> bool:
    """:func:`fedcourtsai.process_version.counted_on_event` over known sibling stamps."""
    return counted_on_event(stamp, lambda: stamps)


def iter_predictions(
    data_root: Path, *, population: Population = SCOTUS_POPULATION
) -> list[LedgerPrediction]:
    """Every committed prediction, in a total path order.

    The whole-ledger counterpart of :func:`iter_predicted_events`, which reads
    paths only: this one parses each document, so a caller that needs the
    numbers rather than a selection index pays once here. Ordered by
    (case, event, predictor, run) so two callers reading the same tree agree,
    and returns nothing where the ledger does not exist yet (reading must not
    create it). Only predictions in ``population`` (the SCOTUS docket by
    default, :func:`in_population`) are read.
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return []
    rows: list[LedgerPrediction] = []
    # <cases>/<court>/<docket>/events/<event>/predictions/<predictor>/<run>/prediction.json
    for path in sorted(cases_dir.glob("*/*/events/*/predictions/*/*/prediction.json")):
        event_dir = path.parents[3]
        if not in_population(event_dir, population):
            continue
        docket = event_dir.parents[1].name
        court_id = event_dir.parents[2].name
        docket_id = int(docket)
        rows.append(
            LedgerPrediction(
                case_id=ids.case_id(court_id, docket_id),
                court_id=court_id,
                docket_id=docket_id,
                event_id=event_dir.name,
                predictor_id=path.parents[1].name,
                run_id=path.parent.name,
                prediction=read_model(path, Prediction),
                cell_path=path.parent.as_posix(),
            )
        )
    return rows


class PredictionCell(NamedTuple):
    """One predictor's committed output for an event, documents included.

    ``reasoning`` / ``predicted_reasoning`` are the *text* of the documents the
    prediction names (``None`` where it names none, or where the named file is
    missing — ``validate`` refuses that state, so a reader reports the absence
    rather than failing on it). ``cell_path`` is the run directory spelled as
    ``data_root`` spells it — repo-relative under the default root, the same
    convention ``Prediction.input_snapshot`` records — which is what a digest
    links to for the full artifacts.
    """

    prediction: Prediction
    reasoning: str | None
    predicted_reasoning: str | None
    flags: AgentFlags | None
    cell_path: str


class PredictedEvent(NamedTuple):
    """A predicted event with every predictor's cell — the digest's whole input.

    ``event`` is the committed ``event.yaml`` definition, ``None`` when the
    ledger carries predictions under an event whose definition is absent (a
    state ``validate`` refuses, reported rather than crashed on).
    """

    case_id: str
    event_id: str
    event: PredictableEvent | None
    event_path: str
    cells: list[PredictionCell]


def named_document(cell_dir: Path, name: str | None) -> str | None:
    """The text of the document a prediction names, or ``None``.

    Resolves the pointer under the same rule
    :func:`fedcourtsai.validate.check_prediction_docs` enforces — a plain
    filename beside the record, never a path and never a symlink — rather than
    trusting the gate to have run: its readers publish the text verbatim — to a
    public issue, and into the release dataset — which is where a malformed
    pointer would do harm. A pointer that fails the rule, or a file that is absent or
    unreadable, reports as a missing document rather than raising.
    """
    if not name or Path(name).name != name or name in (".", ".."):
        return None
    path = cell_dir / name
    if path.is_symlink():
        return None
    try:
        return path.read_text()
    except OSError:
        return None


def load_predicted_event(data_root: Path, case_id: str, event_id: str) -> PredictedEvent | None:
    """Load one event's predictions and their documents, or ``None`` if it has none.

    The expensive half of the digest read, run once for the event
    :func:`iter_predicted_events` selected. Cells are ordered by predictor, then
    run, so the rendered document is stable across regenerations; a predictor
    with several runs contributes each of them, newest last.
    """
    pair = _case_pair(case_id)
    if pair is None:
        return None
    event_paths = CasePaths(data_root, *pair).event(event_id)
    files = sorted(event_paths.predictions_dir.glob("*/*/prediction.json"))
    if not files:
        return None
    cells: list[PredictionCell] = []
    for path in files:
        prediction = read_model(path, Prediction)
        cells.append(
            PredictionCell(
                prediction=prediction,
                reasoning=named_document(path.parent, prediction.reasoning_doc),
                predicted_reasoning=named_document(path.parent, prediction.predicted_reasoning_doc),
                flags=(
                    read_model(flags_path, AgentFlags)
                    if (flags_path := path.parent / "flags.json").is_file()
                    else None
                ),
                cell_path=path.parent.as_posix(),
            )
        )
    event_file = event_paths.event_file
    return PredictedEvent(
        case_id=case_id,
        event_id=event_id,
        event=read_model(event_file, PredictableEvent) if event_file.is_file() else None,
        event_path=event_paths.base.as_posix(),
        cells=cells,
    )


class CellCensusRow(NamedTuple):
    """How many cells one ``(role, stage)`` pair produced inside a window."""

    role: str
    stage: str
    cells: int


class RecentCells(NamedTuple):
    """What the ledger recorded inside a trailing window: cells, and their spread.

    ``rows`` is the ``(role, stage)`` breakdown in a stable order, ``cells`` the
    total, ``events`` the distinct events those cells covered. The census is over
    the recorded ``usage.json`` ledger, so it counts cells that *ran*, whatever
    their output — which is the right denominator for "what did the machine
    produce this week" and a different question from the scored-cell funnel.
    """

    rows: list[CellCensusRow]
    cells: int
    events: int
    window_days: int


#: The stage label a census row carries when the moment register declares none
#: for the event — a legacy id, or an entry-pinned event the extractor minted.
#: Named rather than dropped: a bucket that vanished would make the rows stop
#: summing to the total.
UNDECLARED_STAGE = "undeclared"


def recent_cell_census(
    data_root: Path, *, window_days: int, now: datetime | None = None
) -> RecentCells:
    """The ledger's cells inside the trailing window, by role and stage."""
    return cell_census(iter_usage(data_root), window_days=window_days, now=now)


def cell_census(
    usage: Iterable[ModelUsage],
    *,
    window_days: int,
    now: datetime | None = None,
    since: datetime | None = None,
) -> RecentCells:
    """The cells among ``usage`` inside the window, by role and stage.

    Applies the same cutoff rule :func:`fedcourtsai.spend.spend_over` applies to
    the very same records (a naive ``created_at`` reads as UTC), ``since``
    included, so the count and the cost a digest reports describe exactly the
    same set of cells. The stage comes off the moment register
    (:func:`fedcourtsai.pipeline.moments.spec_for`) rather than the ledger, since
    a usage record names its event but not the standard governing it.
    """
    cutoff = (
        since if since is not None else (now or datetime.now(UTC)) - timedelta(days=window_days)
    )
    counts: Counter[tuple[str, str]] = Counter()
    events: set[tuple[str, str]] = set()
    for record in usage:
        created = record.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        if created < cutoff:
            continue
        spec = moments.spec_for(record.event_id)
        stage = str(spec.stage) if spec is not None else UNDECLARED_STAGE
        counts[(str(record.role), stage)] += 1
        events.add((record.case_id, record.event_id))
    rows = [
        CellCensusRow(role=role, stage=stage, cells=cells)
        for (role, stage), cells in sorted(counts.items())
    ]
    return RecentCells(
        rows=rows, cells=sum(counts.values()), events=len(events), window_days=window_days
    )


def iter_usage(data_root: Path) -> list[ModelUsage]:
    """Every ``usage.json`` in the derived ledger, in stable path order.

    Predict usage lives at ``predictions/<predictor>/<run>/usage.json`` and
    evaluate usage at ``evaluations/<evaluator>/<run>/usage.json``; both are
    matched and validated so a cost roll-up sees only well-formed rows. Returns
    nothing if the ledger does not exist yet (reading must not create it).
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return []
    patterns = (
        "*/*/events/*/predictions/*/*/usage.json",
        "*/*/events/*/evaluations/*/*/usage.json",
    )
    paths = sorted(path for pattern in patterns for path in cases_dir.glob(pattern))
    return [read_model(path, ModelUsage) for path in paths]


# The committed agent-artifact layout each stage writes, relative to data/cases:
# predict lives under a per-event prediction dir, evaluate under a per-event
# evaluator x run dir.
_PREDICT_GLOB = "*/*/events/*/predictions/*/*/{name}"
_EVALUATE_GLOB = "*/*/events/*/evaluations/*/*/{name}"


def iter_flags(data_root: Path) -> list[AgentFlags]:
    """Every committed ``flags.json`` in the derived ledger, in stable path order.

    A cell writes one only when it surfaced something to triage; predict flags live
    at ``predictions/<predictor>/<run>/flags.json`` and evaluate at
    ``evaluations/<evaluator>/<run>/flags.json``. All are matched and validated so the
    run-ops report rolls up only well-formed records. Returns nothing if the
    ledger does not exist yet (reading must not create it).
    """
    return _iter_agent_artifact(data_root, "flags.json", AgentFlags)


def iter_tooling(data_root: Path) -> list[AgentToolingFeedback]:
    """Every committed ``tooling.json`` self-report in the ledger, in stable path order.

    Mirrors :func:`iter_flags` across the stages' layouts; the run-ops report
    rolls these into the agent tooling-feedback digest. Returns nothing if the ledger
    does not exist yet (reading must not create it).
    """
    return _iter_agent_artifact(data_root, "tooling.json", AgentToolingFeedback)


def _iter_agent_artifact[T: BaseModel](data_root: Path, name: str, model: type[T]) -> list[T]:
    """Read every committed ``name`` agent artifact across all stages, validated."""
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return []
    patterns = (
        _PREDICT_GLOB.format(name=name),
        _EVALUATE_GLOB.format(name=name),
    )
    paths = sorted(path for pattern in patterns for path in cases_dir.glob(pattern))
    return [read_model(path, model) for path in paths]
