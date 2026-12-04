"""The SCOTUS live channel's poller: discover and refresh pending petitions.

The live counterpart of :mod:`fedcourtsai.pipeline.pull`, fed by the
supremecourt.gov docket JSON (:class:`fedcourtsai.supremecourt.SupremeCourtClient`)
instead of the CourtListener REST API — minutes-to-hours fresh, budget-free.
Deterministic, no agent. Each cycle:

- **Discovery** probes the current docket Term's next unseen serials per
  numbering stream (paid petitions from 1, IFP from 5001) until the frontier —
  consecutive misses — and onboards each served petition, persisting a per-Term
  cursor (:func:`fedcourtsai.corpus.get_live_cursor`) so the next cycle resumes
  where this one stopped. For a bounded window after the July numbering roll it
  also probes the *outgoing* Term (``LiveConfig.outgoing_term_grace_days``), so a
  late filing onto the old prefix is caught before it is lost.
- **Refresh** re-polls the live modern-cert watchlist
  (:func:`fedcourtsai.corpus.live_rotation` — overdue dockets first, then
  distributed petitions by conference (a past one only until a poll
  ``live.order_list_lag_days`` after it), then recent Terms, then stalest;
  pending petitions plus the granted dockets whose merits proceeding is still
  open) and detects resolution: the disposition orders ride in the proceedings
  text,
  machine-matchable per the reachability probe, so a decided petition lands its
  ``outcome.json`` deterministically through the same
  :func:`~fedcourtsai.pipeline.outcome.resolve_case` seam pull uses — and a
  cert grant mints the open merits event that keeps its docket in this
  rotation until the judgment.
  Ahead of the rotation it polls the live dockets an order document of the
  last days names and still owes a poll
  (:mod:`fedcourtsai.pipeline.order_named`): an order changes a docket the day
  it issues, and a docket not distributed for a conference would otherwise
  wait days for its staleness turn. The application rotation leads with the
  applications so named.
- **The application rotation** re-polls unresolved interim applications
  (:func:`fedcourtsai.corpus.application_rotation`) under its own small
  per-cycle cap, resolving them through the interim vocabulary and persisting
  the escalation signals. A changed, still-unresolved **substantive**
  application in predict scope queues predict (the interim predict path, quota'd
  by the salience reserve — see ``docs/salience.md``); everything else on the
  rotation stays ground-truth collection only.

Identity is reconciled before any row is minted: a petition already in the
corpus (by normalized Term-form docket number) is **enriched** under its
existing ``case_id``; only a genuinely unseen one mints the deterministic
reserved-range live id. Raw JSON is stored as the dated snapshot — the same
store, change detection, and provisioning surface as every other channel.

Queues reuse pull's shapes (:class:`~fedcourtsai.pipeline.pull.PullQueues`):
an in-scope petition queues ``predict`` on a **distribution transition** —
newly distributed for a conference, or relisted to a new one — the cert-calendar
analogue of ``predict_on_change_only``; a newly resolved case queues
``evaluate`` when the ledger holds a prediction to score (the live sweeps
resolve plenty of never-predicted petitions — nothing to score, no cells); an
ambiguous resolution lands on ``unrecorded`` for the window's step summary.
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
import time
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Literal

import httpx

from .. import corpus, ids
from ..config import LiveConfig, PredictScope, SalienceConfig
from ..matrix import event_has_predictions, last_predicted_dates, predicted_case_ids
from ..prediction_slices import SCOTUS_POPULATION_KEY
from ..provision import WITHHELD_KINDS
from ..registry import predictors_for
from ..schemas import Moment, Stage
from ..store import event_has_claimable_prediction, forecastable_events, petition_distributed
from ..supremecourt import (
    IFP_SERIAL_BASE,
    ArgumentSitting,
    ArgumentTranscript,
    SupremeCourtClient,
    current_docket_term,
    live_application_id,
    live_docket_id,
    october_term_year,
    parse_scotus_application_number,
    parse_scotus_docket_number,
    term_roll_date,
)
from .document_backfill import (
    ESTIMATED_DOCKET_SECONDS,
    ESTIMATED_DOCUMENT_SECONDS,
    is_predict_relevant,
)
from .documents import (
    KIND_ARGUMENT_TRANSCRIPT,
    consolidation_lead,
    extract_transcript_text,
    fetch_case_documents,
    fetch_consolidation_lead,
    member_respondent_brief_date,
    select_documents,
    text_cap_for_kind,
    unheld_document_kinds,
)
from .events import extract_events
from .ingest import (
    UNSAMPLED_WEIGHT,
    from_live_record,
    map_live_docket,
    upsert_to_corpus,
)
from .interim_signals import ApplicationKind
from .moments import moments_for
from .order_lineups import OrderFetcher
from .order_named import read_order_named
from .outcome import (
    MERITS_EVENT_ID,
    OutcomeConvergence,
    UnrecordedOutcome,
    converge_ledger_outcomes,
    disposition_basis,
    interim_disposal_signal,
    read_order_markers,
    resolve_case,
    termination_signal,
)
from .prefetch import prefetch_by_case
from .pull import PullQueues, _cell_capped, _in_predict_scope
from .salience import apply_salience_selection

logger = logging.getLogger(__name__)

# The two per-Term numbering streams discovery probes, each from its base.
# The numbering sequences the frontier walk probes, as (name, first serial,
# docket form). The two cert streams share a form and differ only in where their
# serials start; the interim docket is a separate sequence addressed differently
# ("24A1099" rather than "24-1099") and identified in a disjoint id range, since
# `24A1` and `24-1` are different matters.
STREAMS: tuple[tuple[str, int, Literal["cert", "application"]], ...] = (
    ("paid", 1, "cert"),
    ("ifp", IFP_SERIAL_BASE, "cert"),
    ("application", 1, "application"),
)


@dataclass
class LiveResult:
    """One case's live poll, mirroring the pull-side ``PullResult``."""

    case_id: str
    changed: bool
    resolved: list[str]
    unrecorded_events: list[str]
    unrecorded_reason: str | None = None
    # The conference this docket is distributed for after this poll — its
    # membership, read off any paper's distribution, so an ancillary motion's
    # sets it too. The caller compares it against the pre-poll value.
    distributed: date | None = None
    # The petition's own distributions after this poll (the ``dist-v3``
    # trajectory count), and whether there is at least one
    # (:func:`fedcourtsai.store.petition_distributed`). The predict trigger is
    # a rise in that count (:func:`_distribution_transition`), never a move of
    # the membership alone.
    distribution_count: int | None = None
    petition_distributed: bool = False
    # A human-readable reason the fresh docket already reads as decided even
    # though resolution recorded no outcome (a SCOTUS terminal order the cert
    # resolver does not match — e.g. a Rule 39.8 dismissal), or None. Keeps such
    # a case out of the forward-predict queue; mirrors ``PullResult``.
    termination_signal: str | None = None


@dataclass
class LiveDiscovery:
    """What frontier probing found this cycle."""

    onboarded: list[LiveResult] = field(default_factory=list)
    # (stream, reason) for a stream stopped by an upstream error; its cursor is
    # untouched, so the next cycle retries the same serials gap-free.
    failed: list[dict[str, object]] = field(default_factory=list)

    @property
    def case_ids(self) -> list[str]:
        return [result.case_id for result in self.onboarded]


def _resolve_identity(
    conn: sqlite3.Connection,
    payload: dict[str, object],
    term: int,
    serial: int,
    *,
    form: Literal["cert", "application"] = "cert",
    matches: Mapping[str, str] | None = None,
) -> int:
    """The docket id this petition's row keys on: the matched row's, or a live mint.

    The reconciliation decision: join by normalized Term-form docket
    number onto any existing SCOTUS row and enrich it; only a genuinely unseen
    petition mints the deterministic reserved-range id. The minted id is
    permanent — see :func:`fedcourtsai.supremecourt.live_docket_id`.

    ``matches`` is the same join read once for a whole Term
    (:func:`~fedcourtsai.corpus.scotus_case_ids_by_docket_number_prefix`), for a
    caller resolving many serials of it; it must cover the served number's
    prefix, since a number it lacks reads as unseen.
    """
    separator = "A" if form == "application" else "-"
    raw_number = str(payload.get("CaseNumber") or f"{term:02d}{separator}{serial}")
    if matches is None:
        existing = corpus.scotus_case_id_by_docket_number(conn, raw_number)
    else:
        norm = corpus.normalize_docket_number(raw_number)
        existing = None if norm is None else matches.get(norm)
    if existing is not None:
        return int(existing.rsplit("/", 1)[-1])
    if form == "application":
        return live_application_id(term, serial)
    return live_docket_id(term, serial)


def ingest_live_payload(
    corpus_db_path: Path,
    data_root: Path,
    payload: dict[str, object],
    docket_id: int,
    *,
    today: date,
    form: Literal["cert", "application"] = "cert",
) -> LiveResult:
    """Land one fetched docket JSON in the corpus; detect change and resolution.

    The live analogue of ``pull_case`` after its fetch: snapshot the raw JSON
    (change detection against the latest stored snapshot), upsert the normalized
    row (stamping ``last_live_polled``), run resolution over the still-open
    events, then re-extract predictable events from the mapped record so a
    filing that appeared since onboarding becomes trackable.

    The row lands at ``sample_weight`` :data:`~.ingest.UNSAMPLED_WEIGHT`. Every
    live-channel write that lands a SCOTUS *payload* reaches ``upsert_to_corpus``
    through this one call (frontier discovery, the cert and application
    rotations, the selection sweep, the historical walker's ingest), and each
    stores the docket it was served as one row standing for itself, so the
    weight is this function's to write and no caller's to assert.
    """
    case_id = ids.case_id("scotus", docket_id)
    record = map_live_docket(payload, docket_id, form=form)
    row = from_live_record(record)
    with corpus.connect(corpus_db_path) as conn:
        prior = corpus.latest_snapshot(conn, case_id)
        changed = prior is None or prior[1] != payload
        corpus.upsert_snapshot(conn, case_id, today, payload)
    upsert_to_corpus(corpus_db_path, [row], last_live_polled=today, sample_weight=UNSAMPLED_WEIGHT)

    # Resolution before re-extraction, exactly as in pull_case, so detection
    # judges the docket's events as they stood before this poll's extraction
    # adds any. Re-extraction never closes a stored event (`default_event`): an
    # event detection declines here stays open and is retried.
    resolution = resolve_case(
        corpus_db_path,
        data_root,
        row,
        "scotus",
        docket_id,
        disposition_basis=disposition_basis(record),
        # The two order-text markers read the RAW payload rather than the mapped
        # record: `_live_entries` synthesizes a list even for a payload carrying
        # no proceedings key at all, which would report "assessed, nothing
        # found" where nothing was disclosed — and the raw payload is what the
        # snapshot stores, so a later cascade over the same case marks the
        # outcome identically.
        order=read_order_markers(
            payload, disposition=row.disposition, date_cert_granted=row.date_cert_granted
        ),
    )

    extraction = extract_events(record, normalize=from_live_record)
    with corpus.connect(corpus_db_path) as conn:
        corpus.upsert_events(conn, extraction.events)

    return LiveResult(
        case_id=case_id,
        changed=changed,
        resolved=sorted(resolution.outcomes),
        unrecorded_events=[r.event_id for r in resolution.unrecorded],
        unrecorded_reason=resolution.unrecorded[0].reason if resolution.unrecorded else None,
        distributed=row.distributed_for_conference,
        distribution_count=row.distribution_count,
        petition_distributed=petition_distributed(row),
        # Form-keyed decided-guard: the cert scan on a cert docket, the
        # high-recall interim disposal scan on an application — the interim
        # resolver's vocabulary is exact-match, so a disposal it misses must
        # still divert the forward queue rather than mint a cell whose
        # snapshot shows the outcome.
        termination_signal=(
            interim_disposal_signal(record) if form == "application" else termination_signal(record)
        ),
    )


def provision_documents(
    client: SupremeCourtClient,
    corpus_db_path: Path,
    case_id: str,
    payload: dict[str, object],
    *,
    char_cap: int,
    today: date,
) -> int:
    """Fetch this case's predict-input documents into the corpus.

    Filing-keyed, not form-keyed: :func:`~fedcourtsai.pipeline.documents.select_documents`
    reads the payload's own entries, so the same call serves a cert docket (its
    case-opening filing and opposition briefs) and an application docket (its
    application).

    Called on the same **distribution transition** that queues prediction — the
    moment the record is complete enough to predict is the moment its content
    is provisioned, and the fetch happens near filing time (document links are
    a rolling window upstream). Idempotent per (kind, url); returns the number
    of documents written.

    A granted **consolidated member** — a docket carrying the Court's entry that moves
    every later filing to a lead docket — costs one more paced GET, for the
    lead's JSON (:func:`~fedcourtsai.pipeline.documents.fetch_consolidation_lead`),
    because its merits briefs and replies are entered there and never on its
    own docket. They are stored under the member with the lead's URL; a lead
    the fetch did not return is warned into the run log and the member's own
    documents are stored without it. Any other docket costs no extra request.
    """
    with corpus.connect(corpus_db_path) as conn:
        stored = {d.kind: d.url for d in corpus.documents_for_case(conn, case_id)}
    lead = fetch_consolidation_lead(client, case_id, payload).payload
    documents = fetch_case_documents(
        client, case_id, payload, stored_urls=stored, char_cap=char_cap, today=today, lead=lead
    )
    if not documents:
        return 0
    with corpus.connect(corpus_db_path) as conn:
        return corpus.upsert_documents(conn, documents)


def latch_member_brief_on_lead(
    corpus_db_path: Path, case_id: str, payload: Mapping[str, Any]
) -> date | None:
    """Date a consolidated member's respondent brief off its lead's stored docket.

    Consolidation moves the member's later filings to the lead docket, so the
    respondent's merits brief never reaches the member's own payload and its
    ``merits_brief_filed`` stays empty. Called after the poll's ingest, on a
    member (:func:`~fedcourtsai.pipeline.documents.consolidation_lead`) whose
    row as just ingested has neither ``merits_brief_filed`` nor
    ``merits_brief_on_lead`` and no merits judgment, this reads the lead's
    newest stored live snapshot — the lead is a corpus case in the same
    rotation, so it costs no request, at most one rotation stale — and latches
    the first respondent brief the attribution reads as the member's
    (:func:`~fedcourtsai.pipeline.documents.member_respondent_brief_date`). A
    lead the corpus does not hold dates nothing. The date lands in
    ``merits_brief_on_lead``, which opens the member's briefed moment at its
    next poll (:func:`~fedcourtsai.pipeline.outcome.briefed_merits_event_for`).
    """
    lead = consolidation_lead(payload)
    if lead is None:
        return None
    with corpus.connect(corpus_db_path) as conn:
        row = corpus.get_row(conn, case_id)
        if row is None or (
            row.merits_brief_filed is not None
            or row.merits_brief_on_lead is not None
            or row.merits_judgment is not None
        ):
            return None
        lead_case = corpus.scotus_case_id_by_docket_number(conn, f"{lead[0]:02d}-{lead[1]}")
        stored = None if lead_case is None else corpus.latest_live_snapshot(conn, lead_case)
        if stored is None:
            return None
        filed = member_respondent_brief_date(stored[1], payload)
        if filed is not None:
            corpus.latch_merits_brief_on_lead(conn, case_id, filed)
    return filed


@dataclass(frozen=True)
class FreshnessCandidate:
    """One case the freshness pass checks, with the docket to select its documents from.

    ``changed`` is whether this cycle's poll observed the docket move. It orders
    the pass and nothing else: a case whose docket moved is where a new filing
    is, while an unchanged one owes only what an earlier provisioning missed.

    ``payload`` is ``None`` for a case the cycle did not poll
    (:func:`fedcourtsai.corpus.freshness_carryover_rows`): the check reads its
    stored live payload instead, the docket its last poll read, and such a case
    is ordered behind every polled one.
    """

    case_id: str
    payload: dict[str, object] | None
    changed: bool


def _freshness_order(candidate: FreshnessCandidate, today: date) -> tuple[int, str]:
    """A candidate's place in the freshness pass.

    Moved dockets first, then the other polled cases, then the unpolled ones;
    within each of the last two, a per-day key.
    """
    if candidate.changed:
        return 0, ""
    tier = 1 if candidate.payload is not None else 2
    return tier, hashlib.sha256(f"{today.isoformat()}:{candidate.case_id}".encode()).hexdigest()


def _stored_live_payload(conn: corpus.ReadConnection, case_id: str) -> dict[str, object] | None:
    """A case's newest stored live payload, or ``None`` where it holds none."""
    found = corpus.latest_live_snapshot(conn, case_id)
    return found[1] if found is not None else None


_Stale = tuple[FreshnessCandidate, dict[str, object], int, bool]


def _check_freshness(
    corpus_db_path: Path,
    by_case: Mapping[str, FreshnessCandidate],
    *,
    deadline: float | None,
    time_fn: Callable[[], float],
) -> tuple[list[_Stale], dict[str, int], int]:
    """The freshness pass's check phase: the stale cases, the kinds owed, the count read.

    Each stale entry carries the payload its selection was read from, the
    downloads its fetch will make, and whether it owes only withheld kinds.
    """
    stale: list[_Stale] = []
    owed: dict[str, int] = {}
    checked = 0

    def _read(
        conn: corpus.ReadConnection, case_id: str
    ) -> tuple[Mapping[str, str], dict[str, object] | None]:
        payload = by_case[case_id].payload
        if payload is None:
            # An unpolled case's payload is a nicety the pass can do without:
            # a read that fails passes the case over rather than the pass.
            try:
                payload = _stored_live_payload(conn, case_id)
            except Exception as exc:
                logger.warning(
                    "document-freshness: %s payload read failed: %s",
                    case_id,
                    type(exc).__name__,
                )
        return corpus.document_urls_for_case(conn, case_id), payload

    # The check reads links alone (`document_urls_for_case`: the content
    # store's manifest, no document body), plus the stored live payload of a
    # case the cycle did not poll, and keeps only the owed kinds.
    with (
        corpus.connect(corpus_db_path) as conn,
        prefetch_by_case(
            list(by_case),
            lambda case_id: _read(conn, case_id),
            thread_name_prefix="document-freshness",
        ) as fetched,
    ):
        for case_id, (stored, payload) in fetched:
            if deadline is not None and time_fn() >= deadline:
                break
            checked += 1
            if payload is None:
                continue
            candidate = by_case[case_id]
            refs = select_documents(payload)
            unheld = unheld_document_kinds(refs, stored)
            if candidate.payload is None and any(kind in stored for kind in unheld):
                # A stored payload can be older than the stored documents (a
                # provisioning that read the docket fresh stores no snapshot),
                # so a held kind at a different link may be the newer one.
                # Fetching would replace it with the older version; the case's
                # next poll reads the docket and settles which is current.
                continue
            if unheld:
                # Charged per download the fetch will make: an owed opposition
                # re-fetches every brief in its set, not one.
                downloads = sum(1 for ref in refs if ref.kind in unheld)
                withheld_only = all(kind in WITHHELD_KINDS for kind in unheld)
                stale.append((candidate, payload, downloads, withheld_only))
                for kind in unheld:
                    owed[kind] = owed.get(kind, 0) + 1
    return stale, owed, checked


def refresh_stale_documents(
    client: SupremeCourtClient,
    corpus_db_path: Path,
    candidates: list[FreshnessCandidate],
    *,
    cap: int,
    char_cap: int,
    today: date,
    deadline: float | None = None,
    time_fn: Callable[[], float] = time.monotonic,
) -> dict[str, object]:
    """Bring each candidate's stored documents up to the docket it was last read at.

    The provisioning triggers fire on a *transition* — a distribution or relist,
    an application change on its daily debounce, a selection-sweep pick — so on
    their own they leave a filing docketed between triggers (an opposition, a
    cert reply, the Solicitor General's brief, a response to an application),
    and one lost at its first fetch, out of the stored set until a later trigger
    happens to fire, while the snapshot staged beside it moves on every poll.
    This pass closes that gap for every predict-relevant case the cycle polled,
    whose poll has just read the docket, so the selection over it is current,
    and behind them for the undecided ones it did not poll, from the docket
    their last poll stored (a candidate whose ``payload`` is ``None``). A case
    whose stored set
    does not hold every selected link
    (:func:`~fedcourtsai.pipeline.documents.unheld_document_kinds`) is
    provisioned through the poller's own :func:`provision_documents` — the
    same call, the same idempotency per ``(kind, url)``, the same consolidation
    lead GET for a member. An unchanged link is never re-downloaded, so a row
    stored under an older cut keeps it.

    Two phases. The **check** reads each candidate's stored rows (a content-store
    read under the corpus split, prefetched), and an unpolled case's stored live
    payload, and keeps only the kinds owed; it costs no upstream request. An
    unpolled case with no stored live payload is checked and passed over. The **fetch**
    then provisions the stale candidates in order — the ones whose docket moved
    on this poll first, then the ones owing what an earlier fetch missed (the
    polled cases, then the unpolled ones), and
    behind all of them the cases owing only kinds no cell is given yet
    (:data:`fedcourtsai.provision.WITHHELD_KINDS`), so storing ahead of a
    re-bless never delays a filing a cell reads — and stops at ``cap`` cases or
    at the deadline, whichever comes first. The
    unchanged half is taken in a per-day order rather than poll order, so a run
    of cases owing a link upstream never serves cannot hold the cap ahead of the
    same healthy cases cycle after cycle. A stale
    case the cap or the deadline declines is ``deferred`` (``deferred_cases``
    names them): untouched, and owed again the next cycle, as an unpolled case
    where that cycle does not poll it, since the check is a reading of state
    rather than of change. That is also what makes the pass converge without a
    ledger of its own: a case leaves the class by holding what the docket
    selects. A link upstream does not serve keeps its case stale, and the case
    is re-attempted each cycle; the ordering puts those behind every docket that
    moved.

    ``cap`` of ``0`` disables the pass: nothing is read or fetched. The returned
    counts are the run log's ledger line. A case whose fetch raises is counted
    ``failed`` and the pass moves on; the caller isolates the pass as a whole,
    since a store read failing in the check phase must not cost the window its
    corpus push.
    """
    ledger: dict[str, object] = {
        "candidates": 0,
        "checked": 0,
        "stale": 0,
        "refreshed": 0,
        "documents": 0,
        "unwritten": 0,
        "failed": 0,
        "deferred": 0,
        "deferred_cases": [],
        "unchecked": 0,
        "owed": {},
    }
    if cap <= 0 or not candidates:
        return ledger
    seen: set[str] = set()
    ordered: list[FreshnessCandidate] = []

    # Moved dockets first, in poll order. The unchanged half is shuffled by a
    # per-day key instead: it is where a link upstream never serves sits, stale
    # at every poll, and a fixed order would let a run of those hold the cap
    # ahead of the same healthy cases every cycle. The day's key rotates which
    # unchanged cases lead, so none is starved for longer than a day or two.
    for candidate in sorted(candidates, key=lambda c: _freshness_order(c, today)):
        if candidate.case_id not in seen:
            seen.add(candidate.case_id)
            ordered.append(candidate)
    ledger["candidates"] = len(ordered)
    by_case = {candidate.case_id: candidate for candidate in ordered}
    stale, owed, checked = _check_freshness(
        corpus_db_path, by_case, deadline=deadline, time_fn=time_fn
    )
    ledger["checked"] = checked
    ledger["unchecked"] = len(ordered) - checked
    ledger["stale"] = len(stale)
    # A case owing only kinds no cell is given yet (`provision.WITHHELD_KINDS`)
    # goes behind every case owing a staged kind, keeping the check's order
    # within each half: storing ahead of a re-bless must never take a cap slot
    # a cell-facing filing needed.
    stale.sort(key=lambda item: item[3])
    refreshed = documents = deferred = unwritten = failed = 0
    deferred_cases: list[str] = []
    for candidate, payload, downloads, _withheld_only in stale:
        # A consolidated member's lead GET rides on top, charged as one docket.
        estimate = downloads * ESTIMATED_DOCUMENT_SECONDS + ESTIMATED_DOCKET_SECONDS
        if refreshed >= cap or (deadline is not None and deadline - time_fn() < estimate):
            deferred += 1
            deferred_cases.append(candidate.case_id)
            continue
        refreshed += 1
        try:
            written = provision_documents(
                client,
                corpus_db_path,
                candidate.case_id,
                payload,
                char_cap=char_cap,
                today=today,
            )
        except Exception as exc:  # one case's failure must not cost the window its push
            failed += 1
            logger.warning(
                "document-freshness: %s failed: %s", candidate.case_id, type(exc).__name__
            )
            continue
        documents += written
        if not written:
            unwritten += 1
    ledger["refreshed"] = refreshed
    ledger["documents"] = documents
    # Refreshed and stored nothing: every owed link failed upstream (the fetch
    # losses say which). Counted apart because such a case stays stale and takes
    # a slot again the next cycle — a rising count is links upstream no longer
    # serves crowding the cap.
    ledger["unwritten"] = unwritten
    ledger["failed"] = failed
    ledger["deferred"] = deferred
    ledger["deferred_cases"] = deferred_cases
    ledger["owed"] = dict(sorted(owed.items()))
    return ledger


def fetch_argument_transcripts(
    client: SupremeCourtClient,
    corpus_db_path: Path,
    *,
    cap: int,
    char_cap: int,
    today: date,
    deadline: float | None = None,
    time_fn: Callable[[], float] = time.monotonic,
) -> dict[str, object]:
    """Store the oral argument transcripts the Court has listed and the corpus lacks.

    The post-argument moment's acquisition. No docket entry links a transcript:
    the Court posts it the day the case is argued, on one page per October Term
    (:meth:`~fedcourtsai.supremecourt.SupremeCourtClient.get_transcript_listing`).
    So the pass reads that list for the Term ``today`` falls in and the one
    before it — two paced GETs a cycle for the listing, the earlier Term
    covering the spring sittings across the October roll and the back-fill of
    the last Term — and matches each row to a corpus case by docket number. The sittings heading
    each list are stored as they read (:func:`~fedcourtsai.corpus.upsert_argument_sittings`),
    the Court's own grouping of the Term's argument days. A matched case whose
    stored ``argument-transcript`` row is missing or holds another URL owes the
    transcript, as does a latched one whose stored transcript was cut short of
    the transcript's cap (:func:`_owed_transcripts`); owed rows are fetched
    newest argument first, at most ``cap`` a
    cycle and within the deadline, extracted by
    :func:`~fedcourtsai.pipeline.documents.extract_transcript_text` (``char_cap``
    is the document cap, which a transcript keeps a multiple of), stored under
    the argument day, and the day latched into ``argument_transcript_at``
    (:func:`~fedcourtsai.corpus.latch_argument_transcript_at`), which opens the
    moment at the case's next poll; the next cycle leads with that poll
    (:func:`_transcript_owed_pass`). Last, within the deadline, an older Term
    whose sittings are not stored has them back-filled
    (:func:`_backfill_sittings`), a GET or more until every Term from OT2020
    holds them.

    Every argued case is stored, decided or not: the transcript is a fact of the
    case and costs one download, while the moment's mint guards decide whether
    it is forecast. A consolidated member the list does not name gets nothing;
    the list names the docket the argument was heard under. ``cap`` of ``0``
    disables the pass. The returned counts are the run log's ledger line; a
    list or a download that fails is counted and the pass moves on, and the
    caller isolates the pass as a whole.
    """
    ledger: dict[str, object] = dict.fromkeys(
        (
            "listed",
            "sittings",
            "unmatched",
            "held",
            "owed",
            "stored",
            "empty",
            "unavailable",
            "failed",
            "deferred",
            "sittings_backfilled",
            "sittings_unserved",
        ),
        0,
    )
    if cap <= 0 or (deadline is not None and time_fn() >= deadline):
        return ledger
    listed, sittings, failed = _listed_transcripts(client, today)
    if sittings:
        with corpus.connect(corpus_db_path) as conn:
            corpus.upsert_argument_sittings(conn, sittings, read_at=today)
    owed, unmatched, held, cut = _owed_transcripts(
        corpus_db_path, listed, char_cap=char_cap, today=today
    )
    ledger.update(
        listed=len(listed),
        sittings=len(sittings),
        unmatched=unmatched,
        held=held,
        owed=len(owed),
    )
    outcomes: Counter[str] = Counter()
    deferred = 0
    for case_id, row in owed:
        if sum(outcomes.values()) >= cap or (
            deadline is not None and deadline - time_fn() < ESTIMATED_DOCUMENT_SECONDS
        ):
            deferred += 1
            continue
        try:
            outcome = _store_transcript(
                client,
                corpus_db_path,
                case_id,
                row,
                char_cap=char_cap,
                today=today,
                stored_bytes=cut.get(case_id),
            )
        except Exception as exc:  # one transcript's failure must not cost the pass the rest
            logger.warning("argument-transcripts: %s failed: %s", case_id, type(exc).__name__)
            outcome = "failed"
        outcomes[outcome] += 1
    backfilled = unserved = backfill_failed = 0
    if deadline is None or deadline - time_fn() >= ESTIMATED_DOCUMENT_SECONDS:
        backfilled, unserved, backfill_failed = _backfill_sittings(client, corpus_db_path, today)
    ledger.update(
        stored=outcomes["stored"] + outcomes["empty"],
        empty=outcomes["empty"],
        unavailable=outcomes["unavailable"],
        failed=failed + outcomes["failed"] + backfill_failed,
        deferred=deferred,
        sittings_backfilled=backfilled,
        sittings_unserved=unserved,
    )
    return ledger


#: The earliest October Term whose sittings the transcript pass back-fills: the
#: per-opinion record's first Term, so the authorship tally can read every Term
#: that record holds.
SITTINGS_BACKFILL_FLOOR = 2020


def _backfill_sittings(
    client: SupremeCourtClient, corpus_db_path: Path, today: date
) -> tuple[int, int, int]:
    """Store the sittings of the newest older Term that holds none; ``(stored, unserved, failed)``.

    The two Terms the pass lists every cycle keep their own sittings current;
    an older Term's headings do not change, so each is read once. The Terms
    from :data:`SITTINGS_BACKFILL_FLOOR` up to the one before those two that
    hold no stored sitting are asked for newest first, one paced GET each,
    until one yields sittings; only its headings are kept, since its
    transcripts belong to decided cases no moment opens on. A Term whose list
    is not served or heads no sitting is counted as unserved and passed over,
    so it does not hold back the Terms before it, and is asked again next
    cycle. A failed GET ends the step for the cycle. Once every such Term holds
    its sittings the step costs one index read.
    """
    with corpus.connect(corpus_db_path) as conn:
        held = {sitting.term for sitting in corpus.argument_sittings(conn)}
    newest = october_term_year(today) - 2
    unserved = 0
    for term in range(newest, SITTINGS_BACKFILL_FLOOR - 1, -1):
        if term in held:
            continue
        try:
            listing = client.get_transcript_listing(term)
        except Exception as exc:  # the client's deadline among them; the cycle's counts come first
            logger.warning("argument-sittings: OT%d list failed: %s", term, type(exc).__name__)
            return 0, unserved, 1
        if listing is None or not listing.sittings:
            logger.warning("argument-sittings: OT%d list heads no sitting", term)
            unserved += 1
            continue
        with corpus.connect(corpus_db_path) as conn:
            corpus.upsert_argument_sittings(conn, listing.sittings, read_at=today)
        return len(listing.sittings), unserved, 0
    return 0, unserved, 0


def _listed_transcripts(
    client: SupremeCourtClient, today: date
) -> tuple[list[ArgumentTranscript], list[ArgumentSitting], int]:
    """The transcripts and sittings listed for the October Term ``today`` is in and the one before.

    Returns them with the count of lists that failed to load; a list the Court
    does not serve contributes nothing.
    """
    term = october_term_year(today)
    listed: list[ArgumentTranscript] = []
    sittings: list[ArgumentSitting] = []
    failed = 0
    for listing_term in (term, term - 1):
        try:
            listing = client.get_transcript_listing(listing_term)
        except httpx.HTTPError:
            failed += 1
            continue
        if listing is not None:
            listed.extend(listing.transcripts)
            sittings.extend(listing.sittings)
    return listed, sittings, failed


#: How long after its argument a latched case's stored transcript is still
#: checked for a cut (:func:`_owed_transcripts`). The post-argument moment is
#: forecast in the days after the argument, so that is when a cut costs a cell
#: its rebuttal; the window is what keeps the check to the last sittings' cases
#: rather than every docket the two lists name.
TRANSCRIPT_CUT_RECHECK_DAYS = 60


def _owed_transcripts(
    corpus_db_path: Path, listed: list[ArgumentTranscript], *, char_cap: int, today: date
) -> tuple[list[tuple[str, ArgumentTranscript]], int, int, dict[str, int]]:
    """The listed transcripts a corpus case lacks, newest argument first.

    Returns ``(owed, unmatched, held, cut)``: the ``(case_id, row)`` pairs owed,
    the rows no corpus case carries the docket number of, the cases already
    holding a transcript, and, for each owed case that holds a cut transcript,
    the size in bytes of the text it kept. A case whose row has ``argument_transcript_at``
    latched keeps the transcript that opened its moment: neither a reargument's
    later transcript nor a re-posted link replaces a whole one, and outside the
    window below it is held without a store read, so the steady state costs one
    index read per listed docket and one manifest read per case argued inside
    that window. Only an unlatched case has its stored link
    read, which is what keeps a transcript stored with no text from being
    downloaded again. A case listed in both Terms is matched on its newer row.

    The one latched case that owes is one whose stored transcript was cut short
    of the transcript's cap: its row is ``truncated`` and smaller
    than :func:`~fedcourtsai.pipeline.documents.text_cap_for_kind` allows under
    ``char_cap``. It is fetched again from the link the list names today, which
    need not be the stored one (the Court re-posts a transcript at a new link),
    where the list gives the latched argument day, so a reargument is still
    never taken. The check is a manifest read and is made only for a case
    argued within :data:`TRANSCRIPT_CUT_RECHECK_DAYS`. It converges once a
    fetch stores: the row comes back whole, or cut at the cap and no longer
    smaller than it. A fetch that would keep no more than the stored text
    writes nothing (:func:`_store_transcript`), and the case is asked again
    each cycle inside the window.
    """
    ordered = sorted(listed, key=lambda r: r.argued, reverse=True)
    matched: dict[str, ArgumentTranscript] = {}
    unmatched = held = 0
    with corpus.connect(corpus_db_path) as conn:
        by_number = corpus.scotus_case_ids_by_docket_numbers(
            conn, [row.docket_number for row in ordered]
        )
        for row in ordered:
            normalized = corpus.normalize_docket_number(row.docket_number)
            case_id = by_number.get(normalized) if normalized is not None else None
            if case_id is None:
                unmatched += 1
            elif case_id not in matched:
                matched[case_id] = row
        unlatched: list[str] = []
        recheck: list[str] = []
        for case_id, row in matched.items():
            stored_row = corpus.get_row(conn, case_id)
            if stored_row is None or stored_row.argument_transcript_at is None:
                unlatched.append(case_id)
            elif (
                stored_row.argument_transcript_at == row.argued
                and 0 <= (today - row.argued).days <= TRANSCRIPT_CUT_RECHECK_DAYS
            ):
                recheck.append(case_id)
            else:
                held += 1
        # The links alone, as the freshness check reads them: a manifest read
        # per case under the corpus split, prefetched, and no document body.
        with prefetch_by_case(
            unlatched,
            lambda case_id: corpus.document_urls_for_case(conn, case_id),
            thread_name_prefix="argument-transcripts",
        ) as fetched:
            stored_urls = dict(fetched)
        # The same manifest read, for whether the stored transcript was cut.
        with prefetch_by_case(
            recheck,
            lambda case_id: corpus.truncated_document_bytes_for_case(conn, case_id),
            thread_name_prefix="argument-transcripts",
        ) as fetched_cuts:
            cut_bytes = dict(fetched_cuts)
    transcript_cap = text_cap_for_kind(KIND_ARGUMENT_TRANSCRIPT, char_cap)
    owing = {
        case_id
        for case_id in unlatched
        if stored_urls.get(case_id, {}).get(KIND_ARGUMENT_TRANSCRIPT) != matched[case_id].url
    } | {
        case_id
        for case_id in recheck
        if cut_bytes.get(case_id, {}).get(KIND_ARGUMENT_TRANSCRIPT, transcript_cap) < transcript_cap
    }
    held += len(unlatched) + len(recheck) - len(owing)
    # In the matched order, which is newest argument first.
    owed = [(case_id, row) for case_id, row in matched.items() if case_id in owing]
    cut = {
        case_id: cut_bytes[case_id][KIND_ARGUMENT_TRANSCRIPT]
        for case_id in recheck
        if case_id in owing
    }
    return owed, unmatched, held, cut


def _store_transcript(
    client: SupremeCourtClient,
    corpus_db_path: Path,
    case_id: str,
    row: ArgumentTranscript,
    *,
    char_cap: int,
    today: date,
    stored_bytes: int | None = None,
) -> Literal["stored", "empty", "unavailable", "failed"]:
    """Download, extract and store one transcript; return what became of it.

    ``stored_bytes`` is the size of the cut transcript the case already holds,
    where it holds one. Such a row is replaced only by text that keeps more of
    the argument, so a link serving an error page or a shorter reading never
    costs the case the transcript its cells have read; that fetch is counted
    ``unavailable`` and writes nothing.

    Stored under the argument day, which is what places it against a moment
    cutoff. Only a transcript that carries text latches ``argument_transcript_at``:
    a cell filed under the moment with an empty transcript would be forecast
    from the briefed moment's information set.
    """
    try:
        data = client.get_document(row.url)
    except httpx.HTTPError:  # an off-host hop is one of these
        return "failed"
    if data is None:
        return "unavailable"
    extracted = extract_transcript_text(data, char_cap=char_cap)
    if stored_bytes is not None and len(extracted.text.encode()) <= stored_bytes:
        return "unavailable"
    document = corpus.CaseDocument(
        case_id=case_id,
        kind=KIND_ARGUMENT_TRANSCRIPT,
        url=row.url,
        entry_date=row.argued.isoformat(),
        fetched_at=today,
        pages=extracted.pages,
        truncated=extracted.truncated,
        ocr_derived=extracted.ocr_derived,
        text=extracted.text,
    )
    with corpus.connect(corpus_db_path) as conn:
        corpus.upsert_documents(conn, [document])
        if not extracted.text.strip():
            return "empty"
        corpus.latch_argument_transcript_at(conn, case_id, row.argued)
    return "stored"


def _within_term_roll_grace(today: date, grace_days: int) -> bool:
    """Whether ``today`` sits inside the outgoing-Term grace window after a roll.

    The window opens at the July docket-number roll (:func:`term_roll_date`) and
    runs through ``grace_days`` *inclusive* — the roll day itself is day 0 — so
    the outgoing Term is probed alongside the current one only while a late tail
    filing onto it is still plausible. ``term_roll_date`` returns a July 1 at or
    before ``today``, so the lower bound never trips; it is stated for the reader.
    """
    return 0 <= (today - term_roll_date(today)).days <= grace_days


def onboard_served(  # noqa: PLR0913 - one served record plus the cycle's own settings
    client: SupremeCourtClient,
    corpus_db_path: Path,
    data_root: Path,
    payload: dict[str, Any],
    term: int,
    serial: int,
    *,
    form: Literal["cert", "application"],
    document_text_cap: int = 150_000,
    gated: bool = False,
    today: date,
) -> LiveResult:
    """Onboard one served docket: reconcile its identity, snapshot it, define its events.

    The one onboarding step, shared by the sequential walk and by the frontier
    check's re-probe of a number the walk passed before the Court posted it, so
    a docket enters the corpus the same way whichever probe found it. It moves
    no cursor.
    """
    with corpus.connect(corpus_db_path) as conn:
        docket_id = _resolve_identity(conn, payload, term, serial, form=form)
    ingested = ingest_live_payload(
        corpus_db_path, data_root, payload, docket_id, today=today, form=form
    )
    if ingested.petition_distributed and (
        not gated or _in_predict_scope(corpus_db_path, ingested.case_id)
    ):
        # Catch-up on an already-distributed petition that the gate would
        # queue: provision its documents now. A deferred petition just enters
        # the watchlist — the selection sweep provisions it if it is ever
        # latched.
        provision_documents(
            client,
            corpus_db_path,
            ingested.case_id,
            payload,
            char_cap=document_text_cap,
            today=today,
        )
    return ingested


def discover_live(  # noqa: PLR0913 - soft-budget deadline + injected clock over the cycle args
    client: SupremeCourtClient,
    corpus_db_path: Path,
    data_root: Path,
    term: int,
    *,
    max_new: int,
    frontier_misses: int = 2,
    document_text_cap: int = 150_000,
    gated: bool = False,
    today: date,
    deadline: float | None = None,
    time_fn: Callable[[], float] = time.monotonic,
) -> LiveDiscovery:
    """Probe the Term's frontier serials and onboard each served petition.

    Sequential probing per stream from the persisted cursor: a served record is
    onboarded (identity-reconciled, snapshotted, events defined) and advances
    the cursor; ``frontier_misses`` consecutive 404s mark the stream's current
    frontier (numbers are assigned sequentially, so the tolerance only bridges
    the occasional withheld number). An upstream error stops the stream —
    cursor untouched, next cycle retries gap-free — and never aborts the cycle.
    """
    result = LiveDiscovery()
    if max_new <= 0:
        return result
    for stream, base, form in STREAMS:
        if len(result.onboarded) >= max_new or (deadline is not None and time_fn() >= deadline):
            break
        with corpus.connect(corpus_db_path) as conn:
            cursor = corpus.get_live_cursor(conn, term, stream)
        serial = (cursor + 1) if cursor is not None else base
        misses = 0
        while (
            misses < frontier_misses
            and len(result.onboarded) < max_new
            and (deadline is None or time_fn() < deadline)
        ):
            try:
                payload = client.get_docket(term, serial, form=form)
            except httpx.HTTPError as exc:
                result.failed.append(
                    {"stream": stream, "serial": serial, "reason": f"{type(exc).__name__}: {exc}"}
                )
                break
            if payload is None:
                misses += 1
                serial += 1
                continue
            misses = 0
            ingested = onboard_served(
                client,
                corpus_db_path,
                data_root,
                payload,
                term,
                serial,
                form=form,
                document_text_cap=document_text_cap,
                gated=gated,
                today=today,
            )
            with corpus.connect(corpus_db_path) as conn:
                corpus.set_live_cursor(conn, term, stream, serial)
            result.onboarded.append(ingested)
            serial += 1
        if misses >= frontier_misses:
            # This probe observed the stream's current end — stamp it at the
            # cursor so downstream census readers can tell "walked to the
            # frontier" from "stopped at a cap". A cap/error exit leaves any
            # prior stamp alone. No cursor row means nothing was ever served
            # (a Term not yet opened): nothing to stamp.
            with corpus.connect(corpus_db_path) as conn:
                stored = corpus.get_live_cursor(conn, term, stream)
                if stored is not None:
                    corpus.set_live_frontier(conn, term, stream, stored)
    return result


def _last_predict_mint(row: corpus.CorpusRow, minted: date | None) -> date | None:
    """When this case was last minted for prediction, over both lanes' records.

    The relist cooldown's anchor. Two lanes mint predict cells and only one of
    them leaves a corpus stamp: this lane writes ``predict_queued_at`` at queue
    time, while a schedule-driven backlog derivation writes none — those
    credentials live in the writer jobs alone — and records its mint only as the
    committed prediction it eventually lands. So the later of the two is the
    honest answer, and either alone under-reports: the stamp misses every
    backlog-minted case, and the ledger misses a case queued but not yet
    collected.

    The union is not complete either, and the residue is one case: a
    backlog-minted cell whose collect PR has not merged yet — that lane wrote
    no stamp, and the ledger read is of the checkout. Accepted rather than
    closed, because the window is a collect auto-merge and the cooldown it
    would arm is a day; the cost of missing it is one re-tournament, which is
    the behaviour that stood before this anchor existed.

    ``None`` means neither record has anything, which is a case never minted for
    prediction at all — the first-distribution class the cooldown must never
    touch.
    """
    stamped = row.predict_queued_at
    if stamped is None:
        return minted
    if minted is None:
        return stamped
    return max(stamped, minted)


def poll_live_cases(  # noqa: PLR0913 - soft-budget deadline + injected clock over the cycle args
    client: SupremeCourtClient,
    corpus_db_path: Path,
    data_root: Path,
    due: list[corpus.CorpusRow],
    *,
    scope: PredictScope = PredictScope.all,
    salience_config: SalienceConfig | None = None,
    document_text_cap: int = 150_000,
    freshness: list[FreshnessCandidate] | None = None,
    today: date,
    deadline: float | None = None,
    time_fn: Callable[[], float] = time.monotonic,
) -> PullQueues:
    """Refresh each due pending petition and sort it into the pull queues.

    The predict queue entry is written on a **distribution transition** — the
    petition is newly distributed for a conference, or a relist moved its date —
    the live analogue of ``pull.predict_on_change_only`` tuned to the cert calendar:
    distribution is the signal that resolution is imminent and the
    record is complete enough to predict. Ground-truth *recording* is ungated;
    the ``evaluate`` queue requires a committed prediction to score (drops are
    surfaced on ``evaluate_skipped``), and ambiguous resolutions route to
    ``unrecorded`` unconditionally. Two classes are recorded on ``failed`` with
    their ``last_live_polled`` still advancing via the row upsert path, because
    neither may pin the rotation's front: a petition whose docket JSON has
    vanished (404 on a previously served number), and one whose stored docket
    number no strict parser can address — the rotation's membership test is more
    tolerant than the addressing parse, so the residue it admits is skipped here
    and must not be re-selected every cycle for it.

    ``salience_config`` (when the scope is gated) additionally suppresses a
    **relist** transition — as opposed to a petition's first distribution —
    inside ``relist_requeue_cooldown_days`` of the case's last prediction:
    administrative churn, not a materially different posture, while capacity
    is enforced. ``None`` (or an ungated scope) leaves every relist queueing
    unconditionally.

    "Last prediction" is read from **two** sources, because no single one sees
    every mint (:func:`_last_predict_mint`): this lane's own
    ``predict_queued_at`` stamp, and the committed ledger's newest prediction
    run for the case. A schedule-driven backlog derivation writes no stamp — the
    corpus of record is writable only from the writer jobs — so a case it minted
    would leave the cooldown unarmed on the stamp alone, and the next relist
    would read as a first queue days after the tokens were spent. The ledger walk
    is one glob, taken once per cycle and only where the cooldown can apply.

    ``freshness`` collects the polled cases whose stored documents the cycle's
    freshness pass should check (:func:`refresh_stale_documents`): every
    predict-relevant case this poll did **not** provision on its trigger, with
    the payload it just read. Collected rather than fetched here, so the pass's
    filing downloads never spend the poll's own budget ahead of a docket still
    waiting to be read. ``None`` collects nothing.
    """
    queues = PullQueues()
    gated = scope == PredictScope.scotus_docket
    # Only the relist cooldown reads this, so it is walked only where the
    # cooldown can fire at all — an ungated scope, no salience config, or the
    # documented `0` disable each queue every relist unconditionally and need
    # no dates.
    cooldown_armed = (
        gated and salience_config is not None and salience_config.relist_requeue_cooldown_days > 0
    )
    minted = last_predicted_dates(data_root) if cooldown_armed else {}
    for row in due:
        if deadline is not None and time_fn() >= deadline:
            # Soft wall-clock budget reached: stop cleanly with the polls done so
            # far committed (each poll advances last_live_polled), so the caller
            # pushes real progress and the next cycle resumes the rotation where
            # it left off (nearest-conference-first, staleness breaking ties)
            # rather than re-doing this cycle wholesale.
            break
        # `live_rotation` verifies the modern-cert form through
        # `normalize_docket_number`, which is strictly more tolerant than this
        # parse: it folds typographic dashes, drops a `No.` label, removes all
        # whitespace, and shape-strips annotations the write-site strip leaves —
        # and its Term pattern is not end-anchored, so consolidated and suffixed
        # spellings pass it too. The two therefore do **not** agree, by design;
        # stripping the capital marking closes the largest class, and the rest
        # (consolidated numbers, trailing-period spellings, a parenthesized
        # companion) reach the branch below as genuine residue.
        parsed = parse_scotus_docket_number(corpus.strip_docket_annotation(row.docket_number))
        docket_id = int(row.case_id.rsplit("/", 1)[-1])
        if parsed is None:
            # The rotation ordered this row to the front on staleness, so a bare
            # `continue` would re-select it every cycle and let one unaddressable
            # row starve every petition behind it. Stamp the poll, exactly as the
            # 404 branch does: the constraint is that no row may block its own
            # re-poll stamp, whatever is wrong with it.
            with corpus.connect(corpus_db_path) as conn:
                corpus.upsert_rows(conn, [row.model_copy(update={"last_live_polled": today})])
            queues.failed.append(
                {
                    "court": "scotus",
                    "docket": docket_id,
                    "reason": f"docket number {row.docket_number!r} is not addressable upstream",
                }
            )
            continue
        term, serial = parsed
        try:
            payload = client.get_docket(term, serial)
        except httpx.HTTPError as exc:
            queues.failed.append(
                {
                    "court": "scotus",
                    "docket": docket_id,
                    "reason": f"{type(exc).__name__}: {exc}",
                }
            )
            continue
        if payload is None:
            # Previously served, now 404 — upstream withdrew the record. Stamp
            # the poll (so the rotation moves on) and note the casualty.
            with corpus.connect(corpus_db_path) as conn:
                stamped = row.model_copy(update={"last_live_polled": today})
                corpus.upsert_rows(conn, [stamped])
            queues.failed.append(
                {"court": "scotus", "docket": docket_id, "reason": "docket JSON no longer served"}
            )
            continue
        result = ingest_live_payload(corpus_db_path, data_root, payload, docket_id, today=today)
        latch_member_brief_on_lead(corpus_db_path, result.case_id, payload)
        transitioned = _distribution_transition(row, result)
        # The queue decision is made here so provisioning follows it: a
        # transition on a petition the salience latch defers spends neither
        # document fetches nor corpus blob. The latch read is the pre-pass
        # state — the cycle-end selection sweep rescues a petition whose first
        # transition and first selection land in the same cycle.
        queue_predict = transitioned and (
            not gated or _in_predict_scope(corpus_db_path, result.case_id)
        )
        # A relist is a transition where `row` (the pre-poll state) already
        # carried a petition distribution — as opposed to a petition's first
        # ever distribution, which an ancillary paper's earlier one does not
        # make a relist — so the cooldown never touches a case's first
        # prediction, only a repeat. The anchor is the pre-poll state on both
        # sides: `row.predict_queued_at` is the stamp as of before this poll,
        # and `minted` was read before the loop.
        relisted = transitioned and petition_distributed(row)
        last_mint = _last_predict_mint(row, minted.get(result.case_id))
        relist_suppressed = (
            queue_predict
            and relisted
            and gated
            and salience_config is not None
            and last_mint is not None
            and (today - last_mint).days < salience_config.relist_requeue_cooldown_days
        )
        if queue_predict and not relist_suppressed:
            # Predict is about to be queued for this petition — provision its
            # documents (petition / QP / BIO) on the same trigger. Idempotent
            # per (kind, url), so a relist with unchanged filings costs nothing.
            provision_documents(
                client,
                corpus_db_path,
                result.case_id,
                payload,
                char_cap=document_text_cap,
                today=today,
            )
        # The pre-poll row is the one in hand, and the predicate's columns
        # (`predict_queued_at`, `salience_selected`) are written by the queue
        # routing and the selection pass, never by the poll's ingest.
        elif freshness is not None and is_predict_relevant(row):
            freshness.append(FreshnessCandidate(result.case_id, payload, changed=result.changed))
        _route_result(
            queues,
            corpus_db_path,
            data_root,
            result,
            gated=gated,
            queue_predict=queue_predict,
            today=today,
            relist_suppressed=relist_suppressed,
        )
    return queues


def poll_applications(  # noqa: PLR0913 - soft-budget deadline + injected clock over the cycle args
    client: SupremeCourtClient,
    corpus_db_path: Path,
    data_root: Path,
    due: list[corpus.CorpusRow],
    *,
    document_text_cap: int = 150_000,
    freshness: list[FreshnessCandidate] | None = None,
    today: date,
    deadline: float | None = None,
    time_fn: Callable[[], float] = time.monotonic,
) -> PullQueues:
    """Refresh each due unresolved application; queue the predictable slice forward.

    The interim counterpart of :func:`poll_live_cases`. Each poll catches the
    entries filed since the last one — a response request, a referral, an
    amicus brief, the disposition itself — and lands them as the latched corpus
    signals; a machine-matched resolution records the interim ``outcome.json``
    on the motion/interim baseline (:mod:`fedcourtsai.pipeline.outcome`'s
    stage-keyed interim target).

    An application has no distribution calendar, so there is no transition to
    key the predict queue entry on. The signal is instead **any observed
    docket change while the application is still unresolved**, on a
    **substantive** application in predict scope — every filing on a live stay
    application moves its posture, so change is the honest analogue of the cert
    side's distribution transition — debounced to daily by the shared
    ``predict_queued_at`` stamp (the same stamp the routing writes and the
    selection sweep's retry compares), so a busy docket queues at most once a
    day. The scope check is the shared :func:`_in_predict_scope` (row scope —
    which spares only substantive applications — plus the salience latch,
    fail-open until the reserve has scored the row); an extension, an
    unknown-ask application, or a reserve-deferred one never queues. Routing
    stays **ungated** by the cycle's predict scope: the per-row predicate above
    already protects predict spend, while gating would hide out-of-scope
    resolutions from the run log, leaving the stream's accumulation invisible.
    A non-machine-matchable resolution surfaces on ``unrecorded`` while its
    baseline is still open *and* its row is not ``predict_excluded``; once the
    scope reconcile latches an out-of-scope row, ``open_events`` yields nothing
    and the resolution lands silently as the row's latched disposition columns.
    The same politeness applies (the client paces every fetch) and the same
    soft budget: on expiry the polls done so far are committed and the rotation
    resumes next cycle. A vanished docket (404 on a previously served number) is
    stamped so it cannot pin the rotation's front, exactly as in the cert
    refresh, and an unaddressable stored number is stamped the same way — a
    defensive arm here rather than a live one, since this rotation re-verifies
    the addressable form with the same expression the poll parses on, where the
    cert rotation's membership test is the more tolerant of the two.

    ``freshness`` collects the polled applications the cycle's freshness pass
    should check, on the terms :func:`poll_live_cases` states: predict-relevant,
    read on the post-poll row this rotation already holds, and not provisioned on
    this poll's trigger. It is how
    an application's response and reply reach its stored set when the poll that
    sees them does not queue predict — the debounce already spent that day, or a
    response filed after the queue.
    """
    queues = PullQueues()
    for row in due:
        if deadline is not None and time_fn() >= deadline:
            break
        # Stripped before parsing for the same reason as the cert refresh: the
        # stored number may carry a display annotation the strict addressing
        # parser cannot see past.
        parsed = parse_scotus_application_number(corpus.strip_docket_annotation(row.docket_number))
        docket_id = int(row.case_id.rsplit("/", 1)[-1])
        if parsed is None:
            # `application_rotation` re-verifies the addressable form over the
            # same strip, so this is reachable only if the two ever disagree.
            # Stamp the poll rather than skipping bare: an unstamped row keeps
            # its place at the stale front of the rotation and starves the
            # applications behind it.
            with corpus.connect(corpus_db_path) as conn:
                corpus.upsert_rows(conn, [row.model_copy(update={"last_live_polled": today})])
            queues.failed.append(
                {
                    "court": "scotus",
                    "docket": docket_id,
                    "reason": f"docket number {row.docket_number!r} is not addressable upstream",
                }
            )
            continue
        term, serial = parsed
        try:
            payload = client.get_docket(term, serial, form="application")
        except httpx.HTTPError as exc:
            queues.failed.append(
                {
                    "court": "scotus",
                    "docket": docket_id,
                    "reason": f"{type(exc).__name__}: {exc}",
                }
            )
            continue
        if payload is None:
            with corpus.connect(corpus_db_path) as conn:
                stamped = row.model_copy(update={"last_live_polled": today})
                corpus.upsert_rows(conn, [stamped])
            queues.failed.append(
                {"court": "scotus", "docket": docket_id, "reason": "docket JSON no longer served"}
            )
            continue
        result = ingest_live_payload(
            corpus_db_path, data_root, payload, docket_id, today=today, form="application"
        )
        # The interim predict trigger, on the post-poll row (the poll may have
        # just latched the substantive ask — or the resolution, which closes
        # the seam: a resolved application must never mint a forward cell its
        # snapshot already answers). `row` is the pre-poll state, so its
        # `predict_queued_at` carries the debounce.
        with corpus.connect(corpus_db_path) as conn:
            fresh = corpus.get_row(conn, result.case_id)
        # Pending is the two-clause test the reserve uses (no disposition AND
        # no resolution date): a dated resolution whose disposition text the
        # vocabulary could not read is still resolved, never a forward cell.
        queue_predict = (
            result.changed
            and fresh is not None
            and fresh.disposition is None
            and corpus.resolution_date(fresh) is None
            and fresh.application_kind == ApplicationKind.substantive
            and row.predict_queued_at != today
            and _in_predict_scope(corpus_db_path, result.case_id)
        )
        if queue_predict:
            # Predict is about to be queued — provision the application's
            # documents on the same trigger, exactly as the cert refresh does.
            # Idempotent per (kind, url), so a re-queue with unchanged filings
            # costs nothing.
            provision_documents(
                client,
                corpus_db_path,
                result.case_id,
                payload,
                char_cap=document_text_cap,
                today=today,
            )
        elif freshness is not None and is_predict_relevant(fresh if fresh is not None else row):
            freshness.append(FreshnessCandidate(result.case_id, payload, changed=result.changed))
        _route_result(
            queues,
            corpus_db_path,
            data_root,
            result,
            gated=False,
            queue_predict=queue_predict,
            today=today,
        )
    return queues


def _distribution_transition(row: corpus.CorpusRow, result: LiveResult) -> bool:
    """Whether this poll moved the petition onto a conference: the predict trigger.

    ``row`` is the pre-poll corpus row. The petition must be distributed in its
    own right after the poll: an ancillary paper's distribution moves the
    membership column but opens no distribution moment. Where both sides carry
    the petition's own count (the ``dist-v3`` trajectory), a rise in it is the
    transition and nothing else is: a first distribution, a relist, or a
    reschedule to a new date each add a distinct conference, a petition
    distributed for the conference an ancillary paper already named still
    rises, and an ancillary paper distributed for another conference after
    the petition moves the membership without moving the count. Where the
    pre-poll row carries no count (a row never live-parsed), the membership
    column is the only evidence of a prior conference, so a new date on it is
    the transition.
    """
    if not result.petition_distributed:
        return False
    if row.distribution_count is not None and result.distribution_count is not None:
        return result.distribution_count > row.distribution_count
    return result.distributed != row.distributed_for_conference


def _decided_reason(result: LiveResult) -> str | None:
    """The forward-queue guard: why a decided-looking docket must not queue predict.

    A terminal order the cert resolver missed, or an outcome that appears
    decided but was not deterministically recorded, diverts to
    ``predict_skipped_decided`` so the skip is triageable — not a mislabeled
    forward cell whose unrestricted retrieval could read the outcome.
    """
    return result.termination_signal or (
        "docket appears decided; its outcome could not be recorded deterministically"
        if result.unrecorded_events
        else None
    )


def _route_result(
    queues: PullQueues,
    corpus_db_path: Path,
    data_root: Path,
    result: LiveResult,
    *,
    gated: bool,
    queue_predict: bool,
    today: date,
    relist_suppressed: bool = False,
) -> None:
    """Sort one poll result into the pull queues (pull's routing, verbatim).

    ``queue_predict`` is the caller's distribution-transition verdict — it
    gates only the predict queue. The evaluate queue requires a committed
    prediction (an unscoreable resolution lands on ``evaluate_skipped``);
    unrecorded outcomes always route. A predict queue entry stamps
    ``predict_queued_at`` (the selection sweep's daily-retry debounce).
    ``relist_suppressed`` diverts an otherwise-queueable relist to
    ``predict_skipped_relist_cooldown`` instead (checked after the decided
    guard, since a decided docket is never queued regardless of relist timing).
    """
    docket_id = int(result.case_id.rsplit("/", 1)[-1])
    in_scope = not gated or _in_predict_scope(corpus_db_path, result.case_id)
    events = forecastable_events(corpus_db_path, "scotus", docket_id, today=today)
    if queue_predict and in_scope and result.changed and events:
        # A decided-looking docket never queues forward (pull's rule, verbatim).
        decided_reason = _decided_reason(result)
        if decided_reason:
            queues.predict_skipped_decided.append(
                {"court": "scotus", "docket": docket_id, "events": events, "reason": decided_reason}
            )
        elif relist_suppressed:
            queues.predict_skipped_relist_cooldown.append(
                {
                    "court": "scotus",
                    "docket": docket_id,
                    "events": events,
                    "reason": "relisted inside the requeue cooldown of its last prediction",
                }
            )
        else:
            queues.predict.append({"court": "scotus", "docket": docket_id, "events": events})
        # Queue entry and both diverts stamp: the sweep's daily debounce must
        # cover a diverted selected case too, or a later window's sweep
        # re-fetches it and appends a duplicate divert entry the same day.
        with corpus.connect(corpus_db_path) as conn:
            corpus.stamp_predict_queued(conn, [result.case_id], today)
    if in_scope and result.resolved:
        # Only events something actually predicted reach evaluation: the live
        # sweeps resolve plenty of never-predicted petitions (frontier catch-up,
        # historical rotation), and each queued case fans out one agent cell per
        # evaluator — pure spend with nothing to score.
        scoreable = [
            event_id
            for event_id in result.resolved
            if event_has_predictions(data_root, "scotus", docket_id, event_id)
        ]
        if scoreable:
            queues.evaluate.append({"court": "scotus", "docket": docket_id, "events": scoreable})
        unscoreable = [e for e in result.resolved if e not in scoreable]
        if unscoreable:
            queues.evaluate_skipped.append(
                {"court": "scotus", "docket": docket_id, "events": unscoreable}
            )
    if result.unrecorded_events:
        queues.unrecorded.append(
            {
                "court": "scotus",
                "docket": docket_id,
                "events": result.unrecorded_events,
                "reason": result.unrecorded_reason,
            }
        )


def _route_convergence(
    queues: PullQueues,
    corpus_db_path: Path,
    data_root: Path,
    convergence: OutcomeConvergence,
    *,
    gated: bool,
) -> None:
    """Sort a ledger-outcome convergence into the pull queues, as a poll result is.

    A recorded event something predicted queues evaluation and the rest land on
    ``evaluate_skipped`` (:func:`_route_result`'s rule); an event detection still
    declined surfaces on the unrecorded queue with detection's own reason, once
    per case — and not at all for a case this window's polls already put there,
    so one docket never appears twice. A case whose attempt raised lands on
    ``failed``; the pass's counts land on ``queues.convergence`` for the run log.
    """
    queues.convergence = {
        "recorded_cases": len(convergence.recorded),
        "recorded_events": sum(len(events) for events in convergence.recorded.values()),
        "unrecorded_events": len(convergence.unrecorded),
        "failed_cases": len(convergence.failed),
        "deferred_cases": convergence.deferred,
    }
    for case_id, error in convergence.failed.items():
        queues.failed.append(
            {
                "court": "scotus",
                "docket": int(case_id.rsplit("/", 1)[-1]),
                "reason": f"outcome convergence: {error}",
            }
        )
    for case_id, recorded in convergence.recorded.items():
        docket_id = int(case_id.rsplit("/", 1)[-1])
        if gated and not _in_predict_scope(corpus_db_path, case_id):
            continue
        scoreable = [
            e for e in recorded if event_has_predictions(data_root, "scotus", docket_id, e)
        ]
        if scoreable:
            queues.evaluate.append({"court": "scotus", "docket": docket_id, "events": scoreable})
        unscoreable = [e for e in recorded if e not in scoreable]
        if unscoreable:
            queues.evaluate_skipped.append(
                {"court": "scotus", "docket": docket_id, "events": unscoreable}
            )
    already = {entry["docket"] for entry in queues.unrecorded}
    by_case: dict[int, list[UnrecordedOutcome]] = {}
    for unrecorded in convergence.unrecorded:
        if unrecorded.docket_id in already:
            continue
        by_case.setdefault(unrecorded.docket_id, []).append(unrecorded)
    for docket_id, entries in by_case.items():
        queues.unrecorded.append(
            {
                "court": "scotus",
                "docket": docket_id,
                "events": [entry.event_id for entry in entries],
                "reason": entries[0].reason,
            }
        )


def salience_sweep(  # noqa: PLR0913,PLR0912,PLR0915 - cycle args (deadline/clock) + the per-cell owed fallback branch + the dual-form addressing + the cohort narrowing's two arms
    client: SupremeCourtClient,
    corpus_db_path: Path,
    data_root: Path,
    queues: PullQueues,
    *,
    cap: int,
    already_queued: set[int],
    predictors_path: Path | None = None,
    max_attempts: int = 0,
    document_text_cap: int = 150_000,
    today: date,
    deadline: float | None = None,
    time_fn: Callable[[], float] = time.monotonic,
) -> None:
    """Queue the petitions the distribution trigger alone would miss.

    The transition trigger only fires when a poll observes a membership change,
    and the queue-time latch read predates the cycle's selection pass — so four
    real gaps remain: a petition whose first transition and first selection land
    in the same cycle (deferred at queue time), a petition latched when its
    transitions all predate the first applied pass (the catch-up backlog), and a
    selected petition whose queued run left a ``(predictor, event)`` cell without
    a committed prediction (the retry), and a petition **deferred since** its
    run fired, whose event keeps a partial cohort no later transition can finish
    (cohort completion, below). The sweep closes all four: every candidate case
    with an open event still *owed* a prediction is re-polled,
    provisioned, and queued, up to ``cap`` fetches per cycle, stalest first.
    A reserve-selected **application** is swept on identical terms (addressed
    through the application form of the docket JSON): the interim analogue of
    the same-cycle gap is structural there — an application has no distribution
    transition at all — so the sweep is the path that queues one whose
    selection postdates its last docket change.

    **Owed is per ``(predictor, event)`` cell**, mirroring
    :func:`fedcourtsai.pipeline.pull.evaluate_backlog`: with ``predictors_path``
    the sweep re-queues a case while ANY enabled predictor lacks a prediction for
    ANY open event, so a case where two of three engines landed and one
    quota-failed is still swept for the missing engine — the old case-level gate
    treated any single landed prediction as "done" and never retried it. The
    per-cell attempt cap (``max_attempts``, the durable failure queue's poison-pill
    backstop; ``0`` disables it) keeps one cell that fails every attempt from
    re-queuing forever, and checking it per cell means a poison-pill engine never
    suppresses a sibling still owed the same event. Without ``predictors_path``
    (an offline / registry-free caller) the sweep falls back to the case-level
    gate — any committed prediction suppresses — the same ``data_root=None``
    convention :func:`fedcourtsai.matrix.predict_matrix` uses to keep its skip off.

    **Cohort completion re-admits a salience-deferred case, for its predicted
    events only.** Selection decides which petitions earn a forecast, so a case
    scored below the capacity slice is not a sweep candidate — but a case that
    *was* selected when its run fired, and drifted below the line since, can be
    left with an event carrying two of three engines and no path back: the
    distribution transition already fired, and the funding gate refuses it. So a
    case with any committed prediction (:func:`fedcourtsai.matrix.predicted_case_ids`)
    is admitted as a candidate on that ground, and on that ground the queued
    event list is narrowed to the events whose cohort a claimable board will
    count once the event resolves and is graded
    (:func:`fedcourtsai.store.event_has_claimable_prediction`).

    That narrowing carries **two** bounds, and both are load-bearing. The spend
    bound: a deferred case with a partial event and a second, untouched open
    event would otherwise queue both and mint brand-new cells on a case the
    funding gate declined. The comparability bound: an event whose whole
    existing cohort is outside the frozen process scope is not completed by a
    freshly-stamped cell — the new cell lands in the scope, its rivals do not,
    and the board gains an event scored on one engine alone. Completing a cohort
    the board does not count is not the gap this exists to close; it is a new
    one. The per-cell owed check and the attempt cap apply unchanged, so a
    deferred case whose cohort is complete — or whose only gap is poison-pilled
    — is still not swept, and a deferred case with no prediction at all is never
    a candidate.

    The narrowing predicate is ``not row.salience_selected and case_id not in
    merits_open`` — the candidate filter's own arms negated, so admission and
    narrowing cannot disagree — which is **narrower** than
    :func:`fedcourtsai.corpus.is_salience_deferred`: an *unscored* row (no
    ``salience_version``) is fail-open *selected* to that predicate but
    unselected to this one, so a cohort-bearing unscored row is narrowed to its
    predicted events rather than queued whole. Deliberate, and the conservative
    direction: the selection pass runs earlier in the same cycle, so an unscored
    row here is a row selection has not yet had an opinion about, and the sweep
    spends nothing new on it until it does. Reading
    ``is_salience_deferred`` instead would widen spend, not narrow it.

    The ``predict_queued_at`` stamp debounces the retry to daily: a case queued
    today — by this cycle's routing or an earlier window — waits for tomorrow's
    sweep, so an open-but-unmerged run PR is not re-queued every cycle while a
    genuinely failed run still retries the next day. Each sweep re-polls the
    docket, so the decided-looking guard and outcome recording run against
    fresh facts, exactly as a rotation poll would.
    """
    if cap <= 0:
        return
    # Resolve the enabled predictor ids once for the per-cell owed check. None
    # (no registry handle) selects the case-level fallback gate below.
    predictor_ids = (
        [p.id for p in predictors_for(predictors_path, SCOTUS_POPULATION_KEY)]
        if predictors_path is not None
        else None
    )
    # One ledger glob per cycle, mirroring the `merits_open` read below: the
    # candidate filter consults it per row, and a per-row probe would walk the
    # predictions tree once for every SCOTUS case in the corpus.
    predicted = predicted_case_ids(data_root)
    with corpus.connect(corpus_db_path) as conn:
        # Read once, not per row: this comprehension walks every SCOTUS row, and
        # the set is a small ordered slice of the partial open-events index.
        merits_open = corpus.merits_open_case_ids(conn)
        candidates = sorted(
            (
                row
                for row in corpus.iter_rows(conn, court="scotus")
                # `predict_excluded` is the cheap row-level pre-filter: a selected
                # petition later latched out of scope must not spend a fetch slot
                # every cycle only to be rejected post-fetch (the full exclusion
                # reasoning still re-runs on the fresh row before queueing).
                #
                # The merits bypass rides beside it, not through it: a granted
                # docket has no further distribution transition, so this sweep is
                # the ONLY path to a merits cell — and the cert-stage funding
                # question does not apply to a case the Court has already agreed
                # to hear. `predict_excluded` still refuses, so the hard-scope
                # rules are untouched.
                #
                # Cohort completion rides beside both, and is admission ONLY: a
                # case with a committed prediction somewhere may re-enter the
                # sweep, which never says a cell is owed — the per-cell owed
                # check below decides that, and the in-loop narrowing confines
                # the queue to the events holding a *claimable* cohort.
                if (row.salience_selected or row.case_id in merits_open or row.case_id in predicted)
                and not row.predict_excluded
            ),
            # Stalest first, so the catch-up backlog drains fairly under the
            # cap. A same-cycle first-selection was polled today and therefore
            # sorts last — behind the backlog during a drain — but it is never
            # dropped (sticky candidate, unstamped), only deferred to a later
            # cycle while the backlog clears.
            key=lambda row: (row.last_live_polled or date.min, row.case_id),
        )
    fetches = 0
    for row in candidates:
        if fetches >= cap or (deadline is not None and time_fn() >= deadline):
            break
        docket_id = int(row.case_id.rsplit("/", 1)[-1])
        if docket_id in already_queued:
            continue
        if row.predict_queued_at == today:
            continue
        events = forecastable_events(corpus_db_path, "scotus", docket_id, today=today)
        # Which ground admitted this row. The expressions are the candidate
        # filter's, verbatim, so admission and narrowing cannot disagree: only a
        # row that neither selection nor the merits bypass admitted is here on
        # the cohort ground, and only such a row is narrowed.
        cohort_only = not row.salience_selected and row.case_id not in merits_open
        if cohort_only:
            events = [
                event_id
                for event_id in events
                if event_has_claimable_prediction(data_root, "scotus", docket_id, event_id)
            ]
        # The owed check runs BEFORE the fetch — a fully-predicted case costs no
        # docket fetch — exactly where the old any-prediction case gate sat.
        if not events:
            continue
        if predictor_ids is None:
            # Registry-free fallback: the case-level gate (any committed
            # prediction suppresses the whole case). A
            # cohort-only candidate always falls here, because every event left
            # after the narrowing holds a prediction by construction — without
            # the registry there is no engine grain to be owed at.
            if any(
                event_has_predictions(data_root, "scotus", docket_id, event_id)
                for event_id in events
            ):
                continue
        elif not any(
            # Per (predictor, event): the case is owed while some enabled predictor
            # lacks a prediction for some open event and that cell is not
            # attempt-capped. This re-queues a case where some engines landed and
            # one quota-failed — the whole point of the per-cell grain.
            not event_has_predictions(data_root, "scotus", docket_id, event_id, predictor_id=pid)
            and not _cell_capped(
                data_root, "scotus", docket_id, event_id, pid, max_attempts, "predict"
            )
            for event_id in events
            for pid in predictor_ids
        ):
            continue
        # The sweep addresses both docket forms: a reserve-selected application
        # is only ever reachable here (it has no distribution transition, and
        # its selection may postdate its last docket change), so the cert-only
        # parse would strand exactly the cases the reserve funds.
        form: Literal["cert", "application"] = "cert"
        # Stripped once for both forms: a stored display annotation hides the
        # docket from the cert and the application parser alike, and this sweep
        # is the only path to a merits or reserve-selected cell.
        addressable = corpus.strip_docket_annotation(row.docket_number)
        parsed = parse_scotus_docket_number(addressable)
        if parsed is None:
            parsed = parse_scotus_application_number(addressable)
            form = "application"
        if parsed is None:
            # No stamp is owed here, unlike the rotations': candidates are the
            # whole selected slice rather than a bounded head, and a skip
            # spends no fetch budget, so an unaddressable row delays nothing
            # behind it.
            continue
        term, serial = parsed
        fetches += 1
        try:
            payload = client.get_docket(term, serial, form=form)
        except httpx.HTTPError as exc:
            queues.failed.append(
                {"court": "scotus", "docket": docket_id, "reason": f"{type(exc).__name__}: {exc}"}
            )
            continue
        if payload is None:
            queues.failed.append(
                {"court": "scotus", "docket": docket_id, "reason": "docket JSON no longer served"}
            )
            continue
        result = ingest_live_payload(
            corpus_db_path, data_root, payload, docket_id, today=today, form=form
        )
        # Ground-truth routing first: the re-poll may have caught a resolution,
        # in which case there is nothing left to predict.
        _route_result(
            queues, corpus_db_path, data_root, result, gated=True, queue_predict=False, today=today
        )
        open_now = forecastable_events(corpus_db_path, "scotus", docket_id, today=today)
        if cohort_only:
            # Re-narrow after the re-poll, not just before it: the fresh ingest
            # may have minted a NEW open event on this case, and a new event has
            # no cohort to complete — queueing it would be exactly the new spend
            # the funding gate declined.
            open_now = [
                event_id
                for event_id in open_now
                if event_has_claimable_prediction(data_root, "scotus", docket_id, event_id)
            ]
        if not open_now or not _in_predict_scope(
            corpus_db_path, result.case_id, cohort_completion=cohort_only
        ):
            continue
        reason = _decided_reason(result)
        if reason:
            queues.predict_skipped_decided.append(
                {"court": "scotus", "docket": docket_id, "events": open_now, "reason": reason}
            )
            # Stamp the divert too: a decided-looking docket whose outcome stays
            # unrecordable keeps open events, and without the stamp it would
            # re-fetch and re-append every window instead of daily.
            with corpus.connect(corpus_db_path) as conn:
                corpus.stamp_predict_queued(conn, [result.case_id], today)
            continue
        provision_documents(
            client, corpus_db_path, result.case_id, payload, char_cap=document_text_cap, today=today
        )
        queues.predict.append({"court": "scotus", "docket": docket_id, "events": open_now})
        with corpus.connect(corpus_db_path) as conn:
            corpus.stamp_predict_queued(conn, [result.case_id], today)


def live_poll_all(  # noqa: PLR0913,PLR0915 - soft-budget deadline + injected clock over the cycle args + one isolated step per cycle pass
    client: SupremeCourtClient,
    corpus_db_path: Path,
    data_root: Path,
    *,
    term: int,
    config: LiveConfig,
    scope: PredictScope = PredictScope.all,
    salience_config: SalienceConfig | None = None,
    predictors_path: Path | None = None,
    predict_max_attempts: int = 0,
    today: date,
    deadline: float | None = None,
    time_fn: Callable[[], float] = time.monotonic,
) -> tuple[PullQueues, LiveDiscovery]:
    """One live cycle: discovery, the pending refresh, the application rotation,
    then the salience pass.

    Discovery runs the current filing Term and — for
    ``config.outgoing_term_grace_days`` after the July numbering roll — the
    outgoing Term too, from its own cursor, so its late tail is onboarded rather
    than lost; the grace probe shares the cycle's new-case budget behind the
    primary one and routes its onboards through the identical queue logic.

    ``config`` (the ``live:`` section of ``tracking.yaml``) carries the cycle's
    caps and politeness knobs. Discovery runs first so a petition docketed since
    the last cycle is onboarded this same cycle; a case discovery just ingested
    is excluded from the refresh rotation (its poll is seconds old; re-fetching
    it would only spend cadence), and its result is routed through the identical
    queue logic instead. After the cert polls, up to
    ``config.max_applications_per_run`` unresolved interim applications are
    re-polled (:func:`poll_applications`): a changed, unresolved substantive
    application in predict scope queues forward under the change-trigger
    debounce; everything else on the rotation is ground-truth collection.
    Both rotations lead with the rows recent order documents name
    (:func:`_order_named_pass`), up to ``config.order_named_per_run`` a cycle,
    inside the two caps rather than on top of them. Ahead of those, the
    petition rotation leads with the argued dockets whose stored transcript has
    not yet opened the post-argument moment (:func:`_transcript_owed_pass`).
    After the polls, :func:`~.outcome.converge_ledger_outcomes` records every
    selected moment the corpus closed without a ledger outcome, which no poll
    revisits because detection reads open events only.

    Predict timing is the distribution trigger everywhere: a freshly
    onboarded petition queues predict only if it is already distributed for a
    conference (frontier catch-up); an undistributed one simply enters the
    watchlist, and the refresh queues it when its distribution lands.

    ``salience_config`` wires the salience gate into the cycle: it also
    suppresses a near-immediate relist's re-queue during the refresh (see
    :func:`poll_live_cases`), and after the polls have ingested the day's
    transitions, the selection pass scores and latches against the fresh
    cohorts (:func:`apply_salience_selection` — before the caller's corpus
    push, so the committed pointer carries the post-pass latch: every sweep
    pick is either selected at the pointer the predict matrix gate reads or a
    cohort-completion pick that gate keeps narrowed rather than admits whole, and a
    fail-open queue entry the same pass scores-and-defers is dropped by that
    read-time gate, non-destructively), and under the gated scope the
    selection sweep queues what the transition trigger missed. ``None`` skips
    all three, leaving the queue-time deferral check fail-open.

    ``predictors_path`` and ``predict_max_attempts`` feed the sweep's per-cell
    owed check (see :func:`salience_sweep`): with the registry handle the sweep
    re-queues a case while any enabled predictor still owes an open event — a
    case where some engines landed and one quota-failed — instead of treating any
    single landed prediction as done, honoring the predict-side per-cell attempt
    cap. ``None`` leaves the sweep on its case-level fallback gate.

    The cycle ends with the **document-freshness** pass
    (:func:`refresh_stale_documents`) over the predict-relevant cases both
    rotations polled and did not provision on a trigger, capped at
    ``config.document_freshness_per_run`` cases (``0`` disables it, and the
    polls then collect nothing for it), then the **argument-transcript** pass
    (:func:`fetch_argument_transcripts`), capped at
    ``config.argument_transcripts_per_run`` downloads (``0`` disables it).
    """
    gated = scope == PredictScope.scotus_docket
    discovery = discover_live(
        client,
        corpus_db_path,
        data_root,
        term,
        max_new=config.max_new_cases_per_run,
        frontier_misses=config.frontier_misses,
        document_text_cap=config.document_text_cap,
        gated=gated,
        today=today,
        deadline=deadline,
        time_fn=time_fn,
    )
    # The outgoing-Term grace probe. Discovery probes exactly one Term, but the
    # Clerk's docket numbering rolls in July (``supremecourt.current_docket_term``)
    # three months before the Term opens, so at the roll the previous Term's
    # streams stop advancing while late filings may still land on them. The
    # historical walker does not recover them: it advances its cursor over every
    # served serial whether or not the record is decided, so a serial it passes
    # while still pending is never re-read — the tail is lost, not merely
    # delayed. For a bounded window after the roll, probe `term - 1` too,
    # from its own cursor, so a late tail filing is caught at the source and its
    # frontier re-stamped. The window (not a per-stream frontier test) is the
    # retirement: a drained stream would be skipped by the frontier test, which
    # is exactly the post-roll tail this probe exists to catch, so the probe
    # must run past a stale frontier while the window is open. Shares the
    # cycle's new-case budget behind the primary probe. Keyed on `term` being
    # the true current filing Term, so a manual `--term` override addresses one
    # Term only and never drags an unrelated `term - 1` probe with it.
    remaining = config.max_new_cases_per_run - len(discovery.onboarded)
    if (
        config.outgoing_term_grace_days > 0
        and term == current_docket_term(today)
        and _within_term_roll_grace(today, config.outgoing_term_grace_days)
        and remaining > 0
        and (deadline is None or time_fn() < deadline)
    ):
        grace = discover_live(
            client,
            corpus_db_path,
            data_root,
            term - 1,
            max_new=remaining,
            frontier_misses=config.frontier_misses,
            document_text_cap=config.document_text_cap,
            gated=gated,
            today=today,
            deadline=deadline,
            time_fn=time_fn,
        )
        discovery.onboarded.extend(grace.onboarded)
        discovery.failed.extend(grace.failed)
    queues = PullQueues()
    for onboarded in discovery.onboarded:
        # A brand-new row has no prior distribution, so "the petition is
        # distributed at all" is the transition test for the discovery path.
        _route_result(
            queues,
            corpus_db_path,
            data_root,
            onboarded,
            gated=gated,
            queue_predict=onboarded.petition_distributed,
            today=today,
        )

    fresh = set(discovery.case_ids)
    max_cases = config.max_cases_per_run
    overdue_before = (
        today - timedelta(days=config.max_poll_staleness_days)
        if config.max_poll_staleness_days > 0
        else None
    )
    # The dockets the last days' order documents name lead both rotations: an
    # order changed each of them the day it issued, and neither rotation's own
    # order knows that.
    named_petitions, named_applications = _order_named_pass(
        client,
        corpus_db_path,
        config,
        queues,
        exclude=fresh,
        today=today,
        deadline=deadline,
        time_fn=time_fn,
    )
    # Ahead of them, the argued dockets whose transcript an earlier cycle
    # stored: the poll is what opens the post-argument moment.
    argued = _transcript_owed_pass(corpus_db_path, config, queues, exclude=fresh, today=today)[
        :max_cases
    ]
    argued_ids = {row.case_id for row in argued}
    named_petitions = argued + [row for row in named_petitions if row.case_id not in argued_ids]
    named_petitions = named_petitions[:max_cases]
    if argued:
        queues.transcript_owed["led"] = len(argued)
    named_ids = {row.case_id for row in named_petitions}
    rotation_room = max_cases - len(named_petitions)
    with corpus.connect(corpus_db_path) as conn:
        due = (
            named_petitions
            + [
                row
                for row in corpus.live_rotation(
                    conn,
                    limit=rotation_room + len(fresh),
                    term_floor_year=config.term_floor_year,
                    overdue_before=overdue_before,
                    overdue_limit=config.max_overdue_per_run,
                    order_list_lag_days=config.order_list_lag_days,
                    never_polled_reserve=config.never_polled_reserve_per_run,
                    exclude=named_ids,
                )
                if row.case_id not in fresh
            ][:rotation_room]
        )
    freshness: list[FreshnessCandidate] | None = (
        [] if config.document_freshness_per_run > 0 else None
    )
    refreshed = poll_live_cases(
        client,
        corpus_db_path,
        data_root,
        due,
        scope=scope,
        salience_config=salience_config,
        document_text_cap=config.document_text_cap,
        freshness=freshness,
        today=today,
        deadline=deadline,
        time_fn=time_fn,
    )
    queues.predict.extend(refreshed.predict)
    queues.predict_skipped_decided.extend(refreshed.predict_skipped_decided)
    queues.predict_skipped_relist_cooldown.extend(refreshed.predict_skipped_relist_cooldown)
    queues.evaluate.extend(refreshed.evaluate)
    queues.evaluate_skipped.extend(refreshed.evaluate_skipped)
    queues.unrecorded.extend(refreshed.unrecorded)
    queues.failed.extend(refreshed.failed)

    # The application rotation, after the cert polls: unresolved interim
    # applications under their own cap. A changed, unresolved substantive
    # application in scope queues predict (poll_applications' per-row
    # predicate); the rest is ground-truth collection. A case discovery's
    # application stream just onboarded is excluded exactly as the cert
    # refresh excludes fresh petitions — its poll is seconds old.
    max_applications = config.max_applications_per_run
    named_applications = named_applications[:max_applications]
    named_ids = {row.case_id for row in named_applications}
    with corpus.connect(corpus_db_path) as conn:
        applications_due = (
            named_applications
            + [
                row
                for row in corpus.application_rotation(
                    conn,
                    limit=max_applications + len(fresh),
                    term_floor_year=config.term_floor_year,
                )
                if row.case_id not in fresh and row.case_id not in named_ids
            ]
        )[:max_applications]
    application_results = poll_applications(
        client,
        corpus_db_path,
        data_root,
        applications_due,
        document_text_cap=config.document_text_cap,
        freshness=freshness,
        today=today,
        deadline=deadline,
        time_fn=time_fn,
    )
    queues.predict.extend(application_results.predict)
    queues.predict_skipped_decided.extend(application_results.predict_skipped_decided)
    queues.evaluate.extend(application_results.evaluate)
    queues.evaluate_skipped.extend(application_results.evaluate_skipped)
    queues.unrecorded.extend(application_results.unrecorded)
    queues.failed.extend(application_results.failed)

    # The ledger-outcome convergence, after every poll and before the selection
    # sweep: a selected moment the corpus closed without a ledger outcome is
    # recorded here, so the sweep's owed check reads its siblings resolved
    # rather than re-queuing a decided application.
    # Failure-isolated as a whole, not only per case: a failure in the candidate
    # read or its routing must not abort the window, or its polls, cursors and
    # outcomes never reach the corpus push that follows. Routing only appends
    # to the queues, so a raise part-way leaves nothing inconsistent.
    try:
        convergence = converge_ledger_outcomes(corpus_db_path, data_root, today=today)
        _route_convergence(queues, corpus_db_path, data_root, convergence, gated=gated)
    except Exception as exc:  # the sweep is a backstop; the window's own work comes first
        queues.convergence = {"error": type(exc).__name__}

    if salience_config is not None:
        with corpus.connect(corpus_db_path) as conn:
            apply_salience_selection(conn, data_root, salience_config, as_of=today)
        if gated:
            already_queued = {
                int(str(entry["docket"]))
                for entry in (
                    *queues.predict,
                    *queues.predict_skipped_decided,
                    *queues.predict_skipped_relist_cooldown,
                    *queues.unrecorded,
                    *queues.failed,
                )
            }
            salience_sweep(
                client,
                corpus_db_path,
                data_root,
                queues,
                cap=salience_config.sweep_cases_per_cycle,
                already_queued=already_queued,
                predictors_path=predictors_path,
                max_attempts=predict_max_attempts,
                document_text_cap=config.document_text_cap,
                today=today,
                deadline=deadline,
                time_fn=time_fn,
            )
    # Document freshness, last: every predict-relevant case the two rotations
    # polled and did not provision on a trigger has its stored set brought up to
    # the docket just read, and the unpolled predict-relevant ones to the docket
    # last stored for them, under its own per-cycle cap. Last because it is the
    # one step whose work can wait a cycle — a case it does not reach is owed
    # again the next one — so it spends only what the polls, the convergence
    # and the selection sweep left of the cycle's budget, and a filing download
    # never displaces a docket read or a queue decision.
    # Failure-isolated as a whole, as the convergence is: the polls, cursors and
    # outcomes above are already written locally, and a raise here — a content-
    # store read throttled in the check phase, say — would fail the step before
    # the corpus push that banks them.
    if freshness is not None:
        try:
            # The predict-relevant cases this cycle did not poll, from their
            # stored payloads, so a case an earlier cycle's cap declined is
            # reached again without waiting for its next poll.
            polled = {
                *fresh,
                *(row.case_id for row in due),
                *(row.case_id for row in applications_due),
            }
            with corpus.connect(corpus_db_path) as conn:
                freshness.extend(
                    FreshnessCandidate(row.case_id, None, changed=False)
                    for row in corpus.freshness_carryover_rows(
                        conn, exclude=polled, limit=config.document_freshness_carryover_rows
                    )
                )
            queues.document_freshness = refresh_stale_documents(
                client,
                corpus_db_path,
                freshness,
                cap=config.document_freshness_per_run,
                char_cap=config.document_text_cap,
                today=today,
                deadline=deadline,
                time_fn=time_fn,
            )
        except Exception as exc:  # the pass is owed again next cycle; the window's work comes first
            queues.document_freshness = {"error": type(exc).__name__}
    # Argument transcripts, after document freshness and for the same reason: a
    # transcript it does not reach is owed again next cycle, so it spends only
    # what is left.
    queues.argument_transcripts = _argument_transcript_pass(
        client, corpus_db_path, config, today=today, deadline=deadline, time_fn=time_fn
    )
    return queues, discovery


def _order_named_pass(
    client: SupremeCourtClient,
    corpus_db_path: Path,
    config: LiveConfig,
    queues: PullQueues,
    *,
    exclude: set[str],
    today: date,
    deadline: float | None,
    time_fn: Callable[[], float] = time.monotonic,
) -> tuple[list[corpus.CorpusRow], list[corpus.CorpusRow]]:
    """The petitions and applications recent orders name, to lead this cycle's rotations.

    Reads the order documents of the last ``config.order_named_lookback_days``
    days (:func:`~.order_named.read_order_named`) and returns the rows they
    name that are still owed a poll (:func:`corpus.order_named_rows`), less
    the ones discovery just onboarded, at most ``config.order_named_per_run``
    of them, applications (as many as their rotation's cap holds) before
    petitions. The ledger goes on
    ``queues.order_named`` for the run log.

    Failure-isolated as a whole: an unserved listing or a PDF the extractor
    chokes on costs the cycle this ordering and nothing else, and the rotations
    run as they would with the pass off. Empty when it is off (``0``).
    """
    if config.order_named_per_run <= 0:
        return [], []
    if deadline is not None and time_fn() >= deadline:
        queues.order_named = {"skipped": "deadline"}
        return [], []
    try:
        named = read_order_named(
            OrderFetcher(client),
            today=today,
            lookback_days=config.order_named_lookback_days,
            deadline=deadline,
            time_fn=time_fn,
        )
        with corpus.connect(corpus_db_path) as conn:
            petitions, applications = corpus.order_named_rows(
                conn, named.days, term_floor_year=config.term_floor_year
            )
    except Exception as exc:  # the ordering is an optimization; the window's polls come first
        queues.order_named = {"error": type(exc).__name__}
        return [], []
    petitions = [row for row in petitions if row.case_id not in exclude]
    applications = [row for row in applications if row.case_id not in exclude]
    owed = len(petitions) + len(applications)
    # Applications first: they are few, and their rotation's own cap is small.
    applications = applications[: min(config.order_named_per_run, config.max_applications_per_run)]
    petitions = petitions[: config.order_named_per_run - len(applications)]
    queues.order_named = {
        "documents": named.documents,
        "unread": named.unread,
        "dockets": len(named.days),
        "owed": owed,
        "petitions": len(petitions),
        "applications": len(applications),
    }
    return petitions, applications


def _transcript_owed_pass(
    corpus_db_path: Path,
    config: LiveConfig,
    queues: PullQueues,
    *,
    exclude: set[str],
    today: date,
) -> list[corpus.CorpusRow]:
    """The argued dockets a stored transcript owes a poll, to lead this cycle's rotation.

    The transcript pass runs last in a cycle and latches the argument day; the
    post-argument moment is minted by the case's next poll
    (:func:`~.outcome.argued_merits_event_for`), and nothing about an argument
    moves a granted docket forward in the rotation. So each cycle reads the
    rows argued in the last ``config.transcript_lead_days`` days whose
    transcript is stored and whose moment is not open
    (:func:`corpus.transcript_owed_rows`) and polls them first. The count goes
    on ``queues.transcript_owed`` for the run log.

    Failure-isolated: a read that raises costs the cycle this ordering and
    nothing else. Empty when the pass is off (``0``).
    """
    if config.transcript_lead_days <= 0:
        return []
    argued_event_id = next(
        spec.event_id for spec in moments_for(Stage.merits) if spec.moment is Moment.argued
    )
    try:
        with corpus.connect(corpus_db_path) as conn:
            rows = corpus.transcript_owed_rows(
                conn,
                since=today - timedelta(days=config.transcript_lead_days),
                grant_event_id=MERITS_EVENT_ID,
                argued_event_id=argued_event_id,
                term_floor_year=config.term_floor_year,
            )
    except Exception as exc:  # the ordering is an optimization; the window's polls come first
        queues.transcript_owed = {"error": type(exc).__name__}
        return []
    rows = [row for row in rows if row.case_id not in exclude]
    if rows:
        queues.transcript_owed = {"owed": len(rows)}
    return rows


def _argument_transcript_pass(
    client: SupremeCourtClient,
    corpus_db_path: Path,
    config: LiveConfig,
    *,
    today: date,
    deadline: float | None,
    time_fn: Callable[[], float],
) -> dict[str, object]:
    """:func:`fetch_argument_transcripts` under the cycle's config, failure-isolated.

    Isolated as a whole, as the freshness pass is: the cycle's polls and
    outcomes are already written locally, and a raise here must not fail the
    step before the corpus push that banks them. Empty when the pass is off.
    """
    if config.argument_transcripts_per_run <= 0:
        return {}
    try:
        return fetch_argument_transcripts(
            client,
            corpus_db_path,
            cap=config.argument_transcripts_per_run,
            char_cap=config.document_text_cap,
            today=today,
            deadline=deadline,
            time_fn=time_fn,
        )
    except Exception as exc:  # the pass is owed again next cycle; the window's work comes first
        return {"error": type(exc).__name__}
