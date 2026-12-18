"""Outcome detection: turn a resolved docket into ``outcome.json`` (or surface it).

This is ``pull``'s third job (see ``docs/data-pipeline.md``): once a refresh
re-ingests a docket through the shared core, decide whether any of the case's
**open** predictable events have now been decided, and record the ground truth
that ``run-evaluate`` scores against.

The corpus row carries only **case-level** facts — the docket's resolution
date (:func:`fedcourtsai.corpus.resolution_date`: the petition-stage cert date
on a SCOTUS docket, ``date_decided`` elsewhere) and a normalized
``disposition`` — so detection reasons at the case level and is deliberately
conservative:

- **Deterministic write.** When the docket appears decided, the disposition is
  *machine-readable* (a concrete :class:`Disposition`, not the ``other`` catch-all
  or ``None``), there is a decision date to stamp as ``resolved_at``, and the case
  has exactly **one** open event, the event's outcome is unambiguous: write
  ``outcome.json`` and mark the event resolved.
- **Surface otherwise.** Anything ambiguous — an unreadable/absent disposition,
  no decision date, or open events the case-level disposition cannot be
  attributed to one of — produces an :class:`UnrecordedOutcome`, surfaced on the
  refresh window's Actions step summary for maintainer triage. Nothing is written on a guess.

Attribution is **stage-routed**, with the docket's form selecting the
disposition's source and therefore its stage: on a cert docket the case-level
disposition is the *cert*-stage decision, so it belongs to the open event whose
``stage`` is ``cert`` — even when other events (an interim motion) are open
beside it, which then simply stay open — with stage-less events falling back to
the case-baseline id-prefix rule; on an application docket it is the *interim*
disposition the interim vocabulary matched at ingest, so it belongs to the open
``interim``-stage events. One routing function serves every stage
(:func:`_stage_disposition_targets`).

**A stage may carry several open events, and they all resolve together.** Two
forecast moments of one question share one ground truth, so each gets its own
``outcome.json`` carrying identical facts — which is what lets each be scored
against the information set it actually had. What is refused is a same-stage
event that declares no forecast moment: it has no claim on the disposition, and
it takes the whole stage to triage rather than quietly receiving one.

A recorded cert **grant** is also a birth: it opens the merits proceeding, so
:func:`resolve_case` mints the case's open merits event
(:func:`mint_moment_events` — after the attribution completes, so the detection
pass that resolves the petition never sees it), and the live rotation keeps
polling the granted docket toward its judgment on that event's account. Once
the petition event has closed, a re-poll's decided-looking row is recognized
as the record of that resolution (:func:`_cert_already_attributed`) and
resolves to a clean no-op rather than triage — until the judgment lands: the
live channel latches the parsed merits pair onto the row at ingest
(``merits_judgment`` / ``merits_decided``, via the shared
:mod:`fedcourtsai.pipeline.judgment` parser), and detection resolves the open
merits-stage event from those columns (:func:`build_merits_outcome` — the
judgment axis on the outcome, the disturbed projection as its declared
binary), at which point the case's last open event closes and the docket
exits the rotation.

The pure decision (:func:`detect_resolution`) is separated from the ledger write
(:func:`record_outcomes`) so the logic is testable without a filesystem.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Literal, Protocol, cast, get_args

from .. import corpus, ids
from ..paths import CasePaths
from ..schemas import (
    CERT_ORDER_DISPOSITIONS,
    GRANTED_DISPOSITIONS,
    MERITS_PROCEEDING_DISPOSITIONS,
    Disposition,
    EventKind,
    InterimReadingLabel,
    InterimResolutionSignals,
    Judgment,
    MeritsDecisionMethod,
    MeritsTermination,
    Moment,
    Outcome,
    PredictableEvent,
    ResolutionSignals,
    Stage,
)
from ..serialize import write_json, write_yaml
from ..store import merits_event_forecastable, open_events
from . import moments, trial_resolver
from .cert_signals import (
    DEFAULT_DISTRIBUTION_PARSE,
    direct_appeal_exit_gates,
    dissent_from_denial,
    docket_disposition_signals,
    match_disposition_signal,
    mootness_disposition,
    proceedings_entries,
    snapshot_carries_proceedings,
)
from .ingest import CorpusRow
from .interim_signals import interim_reading_granted
from .judgment import (
    judgment_disturbed,
    judgment_rode_the_grant_order,
    last_judgment_entry,
    match_merits_termination,
)
from .redocket import (
    REDOCKETED_REASON,
    EventIdentity,
    ledger_identities,
    redocketed_events,
)

#: The row detection reads: the ingestion-stage row a refresh channel just built,
#: or the persisted corpus row the ledger-outcome convergence re-reads. Both
#: models carry every column detection and the outcome builder touch, so one
#: rule serves both without a conversion that could drop a field.
ResolvableRow = CorpusRow | corpus.CorpusRow

_FINER_LABELS: frozenset[str] = frozenset(get_args(InterimReadingLabel))

# Which grants open a merits proceeding is one definition, shared with the
# judgment backfill and the statpack's merits section so the population that is
# predicted is the population the base rate is measured over.
_MERITS_PROCEEDING = MERITS_PROCEEDING_DISPOSITIONS


def _known_judgment(value: str) -> Judgment | None:
    """The stored merits judgment as a :class:`Judgment`, or ``None`` if unknown.

    ``merits_judgment`` is a blob-tolerant TEXT column whose readers re-validate
    against the vocabulary rather than failing the row, so an out-of-vocabulary
    value degrades to the unrecorded path everywhere it is read.
    """
    try:
        return Judgment(value)
    except ValueError:
        return None


def known_decision_method(value: str | None) -> MeritsDecisionMethod | None:
    """The stored decision method as a :class:`MeritsDecisionMethod`, or ``None``.

    ``merits_decision_method`` is blob-tolerant TEXT like ``merits_judgment``,
    so an unknown value reads as unclassified rather than failing the outcome.
    """
    if value is None:
        return None
    try:
        return MeritsDecisionMethod(value)
    except ValueError:
        return None


#: The id of the merits event a cert grant mints: the grant order is the filing
#: that opened it (kind names the filing, stage names the standard — the
#: ``Stage`` docstring), and the thing to predict is the judgment. Declared in
#: :mod:`fedcourtsai.pipeline.moments`; kept here as the name most callers know.
MERITS_EVENT_ID = ids.event_id("order", "judgment")


class MeritsMintRow(Protocol):
    """The row fields the merits mint seams read.

    Structural, for the same reason :class:`fedcourtsai.corpus.MeritsProceedingRow`
    is: the mint runs at both ends of the pipeline — the live resolution pass
    holds an ingestion-stage :class:`~fedcourtsai.pipeline.ingest.CorpusRow`,
    the corpus-convergence backfill
    (:mod:`fedcourtsai.merits_event_migration`) a persisted
    :class:`fedcourtsai.corpus.CorpusRow` — and the two carry the same facts as
    different models, so one construction rule serves both only by reading the
    fields structurally.
    """

    @property
    def case_id(self) -> str: ...

    @property
    def court(self) -> str: ...

    @property
    def docket_number(self) -> str: ...

    @property
    def case_name(self) -> str: ...

    @property
    def disposition(self) -> Disposition | None: ...

    @property
    def date_cert_granted(self) -> date | None: ...

    @property
    def merits_judgment(self) -> str | None: ...

    @property
    def merits_brief_filed(self) -> date | None: ...


def granted_flag(disposition: Disposition) -> int:
    """Project a disposition onto the binary ``actual_granted`` target (1=granted)."""
    return int(disposition in GRANTED_DISPOSITIONS)


def is_machine_readable(disposition: Disposition | None) -> bool:
    """Whether a disposition is a concrete label we can record without a human.

    ``None`` (no disposition) and :attr:`Disposition.other` (the normalizer's
    catch-all for text it could not classify) are *not* machine-readable — they
    mean "decided, but we do not know how", which is the unrecorded path.
    """
    return disposition is not None and disposition != Disposition.other


def appears_decided(row: ResolvableRow) -> bool:
    """Whether the refreshed docket now looks resolved.

    A resolution date — the petition-stage cert grant/denial date on a SCOTUS
    docket, or the docket-level decision date (``date_terminated``/``date_decided``
    upstream) — or any disposition at all is the signal that the matter is no
    longer pending.
    """
    return corpus.resolution_date(row) is not None or row.disposition is not None


# Docket-entry descriptions that state the matter is over even when the docket
# row carries no decision date or disposition. Four families:
#   - appellate dockets CourtListener stopped indexing years ago
#     (``date_terminated`` stays null): the clerk's termination entry and the
#     published-opinion entry;
#   - SCOTUS terminal orders the cert-disposition resolver deliberately does not
#     match — an IFP denial that dismisses under Rule 39.8, an original/habeas
#     petition dismissal (many words separate "petition" from "dismissed"), and a
#     fee-default closure;
#   - SCOTUS decided-merits orders the resolver's grant-anchored patterns miss:
#     a vacate-and-remand disposition with no "grant" word ("Judgment VACATED
#     and case REMANDED for further consideration in light of ..."), the
#     "Judgment Issued" entry that follows it (the mandate analog — on a SCOTUS
#     docket the matter is over once judgment issues), and the merits judgment
#     itself ("Adjudged to be AFFIRMED", "Judgment REVERSED") — its latest entry
#     leaked a granted-argued-and-decided cert-before-judgment docket forward;
#   - the cert-before-judgment disposition — grant, denial, and dismissal — whose
#     "before judgment" gap separates the noun from the verb, so the resolver
#     misses all three (a CBJ grant decides the petition-disposition event just
#     as a denial does).
# The new shapes are anchored against pending-shaped near-misses: "judgment
# issued" and the merits and CBJ branches are start-anchored (like "opinion
# issued") so a docketing recital ("NOTICE OF APPEAL filed from the judgment
# issued/affirmed on ...", the expedite *motion* reciting the CBJ petition) stays
# pending, and the vacate pair requires the disposition order's noun-verb shape —
# "judgment ... vacated ... remand" — so the SG's confession-of-error *motion*
# ("Motion of respondent to vacate the judgment and remand ... filed", verb
# before noun) and an en banc panel-opinion vacatur ("panel opinion is VACATED
# and the case is REMANDED to the panel", no judgment) stay pending too.
# This is a high-recall *routing* backstop that also feeds the forward-cell
# provisioning refusal (``provision-snapshot --refuse-terminal``): a match
# diverts a decided-looking case out of the forward-predict queue for triage
# (``predict_skipped_decided``), or refuses a fanned-out cell outright.
# Routing (``termination_signal``) reads only the latest entry (pendency, so a
# reactivation reopens the docket); the provisioning leakage guard
# (``snapshot_shows_disposition``) scans every entry with no reactivation
# exception (the outcome must not be legible anywhere in the cell's snapshot). It
# never records an ``outcome.json``, so — unlike broadening the resolving
# instrument (:func:`fedcourtsai.pipeline.cert_signals.match_disposition_signal`) —
# a false positive is cheap (a case parked for triage or one degraded cell, its
# events left open), not a fabricated ground truth. The initial IFP denial that
# only sets a fee deadline ("...is denied. Petitioner allowed until ... to pay")
# is deliberately *not* matched: that petition may still proceed on payment, so
# the later closure / dismissal entry — not the denial — is the terminal signal.
_TERMINAL_ENTRY_RE = re.compile(
    r"^opinion issued\b"
    r"|\bcase termination\b"
    r"|\bconsidered closed\b"
    r"|\brule\s*39\.8\b"
    r"|\bpetitions?\b.{0,80}?\bdismissed\b"
    r"|^judgment issued\b"
    r"|\bjudgment\b.{0,40}?\bvacated\b.{0,80}?\bremand\w*"
    # The SCOTUS merits judgment: once the Court enters judgment the case is
    # over, so nothing about the petition is pending. Start-anchored to the
    # disposition entry's own noun ("Adjudged to be AFFIRMED", "Judgment
    # REVERSED") — a lower-court-history recital opens with "Notice of appeal
    # ..." / "Motion ..." and stays clear. This is the shape that leaked a
    # granted-argued-and-decided cert-before-judgment docket into a forward
    # cell: its latest entry is the merits ruling, which no other branch read.
    r"|^(?:adjudged|judgment)\b.{0,40}?\b(?:affirmed|reversed)\b"
    # The cert-before-judgment disposition — grant as well as denial/dismissal.
    # Denial and dismissal are deliberate resolver misses (the multi-word
    # noun-verb gap would also admit the expedite-motion recital), so routing is
    # their only net. The *grant* the resolver now reads at ingest (a decided
    # grant otherwise wastes forward-predict cells), but the branch stays here as
    # defense in depth: once cert-before-judgment is granted the petition event
    # is decided, so a snapshot still carrying it must route out of the forward
    # queue / refuse provisioning even if ingest resolution did not fire (a
    # pre-resolution snapshot, a replay, a multi-event docket the resolver
    # declined). Start-anchored — the disposition entry opens with the noun,
    # while the expedite order opens with "Motion ..." and must stay pending.
    r"|^(?:the\s+)?petitions? for (?:a )?writs? of certiorari before judgment "
    r"(?:are |is )?(?:denied|dismiss|granted)",
    re.IGNORECASE,
)


def entry_descriptions(docket: Mapping[str, Any]) -> list[str]:
    """Every non-empty entry description in a docket payload, in docket order.

    Reads both payload shapes a stored snapshot can carry: the REST/mapped
    ``docket_entries`` list (``description`` / ``short_description``) and the
    raw supremecourt.gov ``ProceedingsandOrder`` list (``Text``) that the live
    channel stores verbatim as the point-in-time raw fact. The shapes are
    mutually exclusive per stored payload (each channel stores its own payload
    whole), so the concatenation order is immaterial in practice. Tolerates
    malformed entries (skipped, never raised) — the raw payload is unvalidated.
    """
    descriptions: list[str] = []
    for entry in docket.get("docket_entries") or []:
        if not isinstance(entry, Mapping):
            continue
        for key in ("description", "short_description"):
            description = str(entry.get(key) or "").strip()
            if description:
                descriptions.append(description)
                break
    for entry in docket.get("ProceedingsandOrder") or []:
        if not isinstance(entry, Mapping):
            continue
        description = str(entry.get("Text") or "").strip()
        if description:
            descriptions.append(description)
    return descriptions


def termination_signal(docket: Mapping[str, Any]) -> str | None:
    """A human-readable reason the fresh docket looks already decided, or ``None``.

    Complements :func:`appears_decided`, which keys on the normalized row's
    resolution date / disposition: a stale appellate docket often carries
    neither, yet its **latest** entry ("Case termination for order and
    judgment", "Opinion Issued") shows the matter is over. Only the last
    described entry counts — pendency is event-level, and a filing *after* a
    terminal entry (a stay-the-mandate motion, a rehearing petition) means the
    docket is active again, so an earlier terminal entry must not starve the
    later event. (A linked opinion cluster alone is deliberately not a signal
    here, matching :func:`fedcourtsai.corpus.snapshot_links_opinion_cluster`'s
    callers: a motions-panel opinion can publish on a still-pending appeal.)
    Pure, over the fresh full-docket payload in either shape
    (:func:`entry_descriptions`). Used to keep decided-looking cases out of
    the forward-prediction queue — a forward cell on a decided case is a
    mislabeled back-test with unrestricted retrieval, so any predictor could
    trivially read the outcome.
    """
    descriptions = entry_descriptions(docket)
    last_description = descriptions[-1] if descriptions else ""
    if last_description and _TERMINAL_ENTRY_RE.search(last_description):
        return f"latest docket entry reads as terminal: {last_description!r}"
    return None


def snapshot_shows_disposition(docket: Mapping[str, Any]) -> str | None:
    """A terminal disposition visible **anywhere** in the snapshot, or ``None``.

    The whole-snapshot counterpart of :func:`termination_signal` for the
    forward-cell provisioning leakage guard. The question here is not docket
    *pendency* (:func:`termination_signal`'s latest-entry, reactivation-aware
    rule) but whether the outcome is *visible in the snapshot a forward cell
    would read* — so it deliberately scans every entry and takes no reactivation
    exception: once a disposition order sits in the snapshot, a predictor can
    read it even if a later filing reopened the docket. Uses the same high-recall
    :data:`_TERMINAL_ENTRY_RE` as the routing backstop (a false positive costs
    the cell, which is refused rather than handed an outcome — the cheaper of
    the two errors), which catches the shapes the resolver
    deliberately omits — the cert-before-judgment grant, the merits judgment,
    "Judgment Issued" — that trailing administrative notations ("Application ...
    denied as moot") hide from the latest-entry rule. Pure, over either payload
    shape (:func:`entry_descriptions`).
    """
    for description in entry_descriptions(docket):
        if _TERMINAL_ENTRY_RE.search(description):
            return f"snapshot entry reads as terminal: {description!r}"
    return None


# The one :data:`_TERMINAL_ENTRY_RE` shape that is a merits cell's own opening
# rather than its outcome: a cert-before-judgment GRANT opens a merits
# proceeding exactly as an ordinary grant does, so a merits cell's snapshot
# necessarily carries it. Its denial/dismissal siblings stay terminal for the
# merits scan, since neither leaves anything to argue.
_CBJ_GRANT_RE = re.compile(
    r"^(?:the\s+)?petitions? for (?:a )?writs? of certiorari before judgment "
    r"(?:are |is )?granted",
    re.IGNORECASE,
)


def snapshot_shows_judgment(docket: Mapping[str, Any]) -> str | None:
    """A **merits** outcome visible anywhere in the snapshot, or ``None``.

    The merits-event counterpart of :func:`snapshot_shows_disposition` for the
    forward-cell provisioning guard, which is keyed on the event because one
    docket carries several events' outcomes at once. It keeps that function's
    high-recall :data:`_TERMINAL_ENTRY_RE` rather than narrowing to the
    deterministic merits parser: the parser is deliberately conservative (a
    miss there costs one unparsed row in a descriptive count), while a miss
    *here* hands a forward cell its answer, so the two failure costs point in
    opposite directions and the guard must take the wider net. Every terminal
    shape the cert scan catches — "Opinion Issued", "Judgment Issued", a case
    termination, a dismissal — is a decided merits docket too.

    One branch is dropped: the **cert-before-judgment grant**, which is the
    order that mints the merits event rather than a disclosure of its outcome.
    The plain cert grant needs no exclusion because it matches no branch of the
    regex at all — only the resolver sees it, and the merits scan does not run
    the resolver.

    One vocabulary is added: the merits **terminations**
    (:func:`fedcourtsai.pipeline.judgment.match_merits_termination`), which end
    a granted case with no disposition and so are invisible to a regex written
    around dispositions. The post-grant Rule 46 dismissal is the shape that
    matters — the cert-stage scan has no branch for it — and a merits cell
    whose snapshot carries it can see the case ended.
    Sourced from the parser so the two seams cannot drift.

    The parser is read with ``cert_granted=False``, which is not a claim about
    the docket (this function sees a payload and no row) but a refusal to make
    one: the shapes it thereby declines are the *petition*-subject ones, and
    those are the ones :data:`_TERMINAL_ENTRY_RE` reads for itself through its
    "petition(s) ... dismissed" branch — "Petition Dismissed - Rule 46.",
    the Court's in-order decree on several dockets ("the petitions in Nos. ...
    are dismissed pursuant to Rule 46.1"),
    "Petition dismissed as moot.", the abatement spelled on the petition. The
    split is exact, and it is what makes the refusal free: the shapes the regex
    misses are precisely the ones whose subject is the case or the writ ("Writ
    of Certiorari Dismissed - Rule 46.", the Court vacating its own grant
    order, an abatement spelled on the writ — the branch keys on "petition" or
    "petitions", neither of which matches inside "petitioner"), and those are precisely the
    shapes the parser admits with no docket-level fact at all. So the two
    instruments are complementary rather than redundant, the guard needs both,
    and neither the assumption nor the recall is lost.
    """
    for description in entry_descriptions(docket):
        if _CBJ_GRANT_RE.search(description):
            continue
        if _TERMINAL_ENTRY_RE.search(description) or match_merits_termination(
            description, cert_granted=False
        ):
            return f"snapshot entry reads as terminal: {description!r}"
    return None


# High-recall interim disposal shapes, for the routing and provisioning
# backstops on APPLICATION-FORM dockets only. Deliberately wider than the
# resolving vocabulary (`interim_signals.match_interim_disposition`), which
# anchors on the word "application": a disposing order can name the relief
# instead ("Stay granted pending disposition", "The motion for an injunction
# ... is denied"), leaving the row unresolved while the outcome sits legible in
# the snapshot — on the cert side that single point of failure is covered by
# `_TERMINAL_ENTRY_RE`, which matches no application phrasing. A match here
# never records an outcome; it only diverts the forward queue
# (`predict_skipped_decided`) or refuses provisioning, so a false positive (a
# recital of a lower court's stay denial) parks a cell — the cheap failure the
# `_TERMINAL_ENTRY_RE` doctrine already endorses. Form-keyed by the callers, so
# a cert docket's stay-order recital can never refuse a legitimate cert cell.
_INTERIM_DISPOSAL_RE = re.compile(
    r"\b(?:applications?|stays?|injunctions?|vacaturs?|motions?)\b[^.]{0,200}?"
    r"\b(?:granted|denied|dismissed|withdrawn)\b",
    re.IGNORECASE,
)

# The cheap failure stops being cheap where it is routine: a contested
# application's docket carries orders on side motions (leave to file an amicus
# brief, to seal, to expedite), each of which the scan above reads as a
# disposal. So one exception is carved out, and it is deliberately narrow: a
# clause is set aside only when the WHOLE clause is a side-motion order of a
# closed shape — "[the] [joint|emergency|unopposed|renewed|consent] motion(s)
# [of <movant>] <ask from the closed list> [is|are] granted|denied|withdrawn",
# and nothing else before the clause ends. Anything outside that shape is
# scanned as before, so an unforeseen wording parks a cell (the cheap failure)
# rather than minting one whose snapshot shows its outcome.
_SIDE_MOTION_ASKS = (
    # amicus briefs
    r"(?:for\s+leave\s+)?to\s+file\s+(?:an?\s+|the\s+)?(?:amicus\s+(?:curiae\s+)?briefs?"
    r"|briefs?\s+(?:as\s+)?amic(?:us|i)\s+curiae)"
    r"(?:\s+in\s+support\s+of\s+(?:the\s+)?(?:applicants?|respondents?|application))?",
    # sealing
    r"(?:for\s+leave\s+)?to\s+file\s+(?:(?:an?|the|its|their)\s+)?"
    r"(?:(?:application|response|reply|appendix|exhibits?|brief)\s+)?under\s+seal"
    r"(?:\s+with\s+redacted\s+copies(?:\s+for\s+the\s+public\s+record)?)?",
    r"to\s+(?:seal|unseal)(?:\s+the\s+(?:application|response|reply|record|appendix|exhibits?))?",
    # further briefing
    r"(?:for\s+leave\s+)?to\s+file\s+(?:an?\s+|the\s+)?"
    r"(?:reply(?:\s+brief)?|sur-?reply|supplemental\s+brief|response)"
    r"(?:\s+in\s+support\s+of\s+the\s+application(?:\s+for\s+(?:a\s+)?stay)?)?",
    r"(?:for\s+leave\s+)?to\s+exceed\s+(?:the\s+)?word\s+limits?",
    # scheduling and argument
    r"for\s+divided\s+argument",
    r"to\s+expedite(?:\s+consideration(?:\s+of\s+the\s+application(?:\s+for\s+(?:a\s+)?stay)?)?)?",
    r"for\s+(?:an?\s+)?extension\s+of\s+time"
    r"(?:\s+to\s+file\s+(?:an?\s+|the\s+|its\s+)?(?:response|reply|brief)"
    r"(?:\s+to\s+the\s+application)?)?",
    # parties and counsel
    r"(?:for\s+leave\s+)?to\s+intervene",
    r"(?:for\s+leave\s+)?to\s+proceed\s+in\s+forma\s+pauperis",
    r"to\s+withdraw\s+as\s+counsel(?:\s+of\s+record)?",
    r"to\s+dispense\s+with\s+printing(?:\s+the\s+(?:application|appendix))?",
)
_RELIEF_WORD = (
    r"\b(?:(?:cross-)?applications?|stays?|injunctions?|injunctive|enjoin\w*|restraining"
    r"|relief|vacat\w*|dismiss\w*|withdraw\s+the\s+application|mandate|judgment|recall)\b"
)
# A movant names a party, and a span that reads as a second ask is never read
# as one: relief vocabulary, "leave", a coordinated ask ("and for", "or to",
# ", for"), "for" before an article or a relief noun ("for a TRO", "for release
# on bail", "for interim protection"), or "seeking", "requesting" or "pending"
# ("Motion of applicant for a TRO and for leave to file under seal"). A name
# with "for" in it ("Center for Individual Rights") still reads as a movant.
_SIDE_MOTION_MOVANT = (
    rf"(?:(?!{_RELIEF_WORD}|\bleave\b|(?:\b(?:and|or)|,)\s+(?:for|to)\b"
    r"|\bfor\s+(?:an?|the|release|bail|interim|emergency)\b"
    r"|\b(?:seeking|requesting|pending)\b)[^.;:()]){1,120}?"
)
_SIDE_MOTION_CLAUSE_RE = re.compile(
    r"^\s*(?:the\s+)?(?:(?:joint|emergency|unopposed|renewed|consent)\s+)?motions?\s+"
    rf"(?:of\s+{_SIDE_MOTION_MOVANT}\s+)?"
    rf"(?:{'|'.join(_SIDE_MOTION_ASKS)})"
    rf"(?:\s+filed\s+by\s+{_SIDE_MOTION_MOVANT})?"
    r",?\s+(?:(?:is|are)\s+)?(?:granted|denied|withdrawn)\s*$",
    re.IGNORECASE,
)
# Refusals checked on the clause as a whole, independent of how the shape
# matched: mootness (a side motion mooted by the application's own fate), a
# coordinator carrying relief ("... and for an administrative stay"), a relief
# noun with a disposing participle, and a second "leave to" (an ask the closed
# list did not read).
_SIDE_MOTION_REFUSALS = (
    re.compile(r"\bmoot\b", re.IGNORECASE),
    re.compile(
        rf"(?:\b(?:and|as\s+well\s+as|together\s+with|which)\b|,).*{_RELIEF_WORD}",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:stays?|injunctions?|orders?|judgments?|mandates?)\b.*"
        r"\b(?:vacated|dissolved|lifted)\b",
        re.IGNORECASE,
    ),
    # The shape admits one "leave to", the listed ask's own; the movant span
    # excludes the word, so this only restates the closed list as a refusal.
    re.compile(r"\bleave\s+to\b.*\bleave\s+to\b", re.IGNORECASE),
)
# What a masked entry's remaining text is also read for: a relief or order
# noun with a disposing participle ("the administrative stay ... is vacated",
# "Judgment below vacated", "Stay entered"), which the scan above has no verb
# for. The noun set matches the clause refusal's above.
_RELIEF_PARTICIPLE_RE = re.compile(
    r"\b(?:stays?|injunctions?|vacaturs?|orders?|judgments?|mandates?)\b[^.]{0,200}?"
    + r"\b(?:vacated|dissolved|lifted|entered)\b",
    re.IGNORECASE,
)
# A Justice's notation that they would (have) granted, denied, dismissed or
# vacated, or that they dissent, reads a disposal into the whole entry,
# whichever sentence it sits in ("Motion for leave to file amicus brief
# granted. Justice Alito would deny the application."), so no clause of such
# an entry is set aside.
_WOULD_DISPOSE_RE = re.compile(
    r"\bwould\s+(?:have\s+)?(?:grant|deni|deny|dismiss|vacat)\w*|\bdissent\w*",
    re.IGNORECASE,
)
# Clause boundaries. "et al." is a name, not a sentence end. Other abbreviations
# ("U.S.", "Inc.", "No.", "v.") split a clause, which only ever keeps it from
# matching the side-motion shape, so the error is toward firing.
_CLAUSE_SPLIT_RE = re.compile(r"((?<!\bet al)[.;:])", re.IGNORECASE)


def _is_side_motion_clause(clause: str) -> bool:
    """Whether a whole clause is a side-motion order of the closed shape."""
    if _SIDE_MOTION_CLAUSE_RE.match(clause) is None:
        return False
    return not any(refusal.search(clause) for refusal in _SIDE_MOTION_REFUSALS)


def _reads_as_interim_disposal(description: str) -> bool:
    """Whether one entry reads as an interim disposal, side-motion clauses aside.

    An entry the unmasked scan does not match never reads as a disposal, so the
    result is never wider than that scan. An entry with no side-motion clause
    reads exactly as the scan reads it. Where one is set aside, the rest of the
    entry is scanned with its clause boundaries kept, and is also read for a
    disposing participle. An entry carrying a Justice's "would grant/deny/
    dismiss/vacate" notation sets no clause aside.
    """
    if _INTERIM_DISPOSAL_RE.search(description) is None:
        return False
    if _WOULD_DISPOSE_RE.search(description) is not None:
        return True
    parts = _CLAUSE_SPLIT_RE.split(description)
    kept = ["" if _is_side_motion_clause(part) else part for part in parts]
    if kept == parts:
        return True
    remainder = "".join(kept)
    return (
        _INTERIM_DISPOSAL_RE.search(remainder) is not None
        or _RELIEF_PARTICIPLE_RE.search(remainder) is not None
    )


def interim_disposal_signal(docket: Mapping[str, Any]) -> str | None:
    """An interim disposal legible **anywhere** in an application docket's payload.

    The application-form counterpart of :func:`snapshot_shows_disposition` —
    leakage semantics, so it scans every entry and takes no reactivation
    exception — used by the live routing's decided-guard and the forward-cell
    provisioning refusal on application dockets only (the caller keys on
    :func:`fedcourtsai.corpus.is_scotus_application_form`). Pure, over either
    payload shape (:func:`entry_descriptions`).

    A clause that is wholly a side-motion order of the closed shape
    (:data:`_SIDE_MOTION_CLAUSE_RE`, e.g. "Motion for leave to file amicus
    brief granted.") is not a disposal; any other clause of the same entry is
    still read.
    """
    for description in entry_descriptions(docket):
        if _reads_as_interim_disposal(description):
            return f"snapshot entry reads as an interim disposal: {description!r}"
    return None


def trial_leakage(payload: Mapping[str, Any], event_id: str) -> str | None:
    """Why a district docket's snapshot already shows a trial event's outcome.

    The trial resolver's own reading of the snapshot's entries, keyed on the
    event: the ruling on the one motion a motion event names, or the action's
    final disposition for the judgment event. A reading the resolver would
    send to triage refuses too, since the record has moved on the event even
    where the rule cannot say how. The resolver passes over what it cannot
    read exactly, so an event it reads as open is put to the stage's wider net
    as well: a motion to :func:`.trial_resolver.motion_disposal_signal`, the
    judgment event to :func:`.trial_resolver.action_over_signal`. The reason
    names docket entry numbers and never their text.
    """
    spec = moments.trial_spec_for(event_id)
    if spec is None:
        return None
    entries = [e for e in payload.get("docket_entries") or [] if isinstance(e, Mapping)]
    number = moments.trial_entry_number(event_id)
    found = (
        trial_resolver.resolve_judgment(entries)
        if number is None
        else trial_resolver.resolve_motion(
            trial_resolver.MotionEvent(trial_resolver.TrialMoment(spec.moment.value), number),
            entries,
        )
    )
    if found is None and number is None:
        over = trial_resolver.action_over_signal(entries)
        if over is None:
            return None
        named = (
            "an unnumbered docket entry"
            if over.entry_number is None
            else f"docket entry {over.entry_number}"
        )
        return f"snapshot {named} may show the action over, for {event_id}"
    if found is None:
        assert number is not None
        return _motion_signal(spec, number, entries, event_id)
    if isinstance(found, trial_resolver.Unresolved):
        weighed = ", ".join(
            str(c.entry_number) for c in found.candidates if c.entry_number is not None
        )
        return (
            f"snapshot entries read as moving on {event_id} without a ruling the "
            f"rule can read (docket entries weighed: {weighed or 'none numbered'})"
        )
    entry = found.cited.entry_number
    named = "an unnumbered docket entry" if entry is None else f"docket entry {entry}"
    return f"snapshot {named} resolves {event_id}"


def _motion_signal(
    spec: moments.TrialMomentSpec,
    number: int,
    entries: list[Mapping[str, Any]],
    event_id: str,
) -> str | None:
    """The wider net a motion's forward cell is held to, as a refusal reason."""
    sign = trial_resolver.motion_disposal_signal(
        trial_resolver.MotionEvent(trial_resolver.TrialMoment(spec.moment.value), number), entries
    )
    if sign is None:
        return None
    if sign == "motion-entry-absent":
        return f"snapshot does not carry docket entry {number}, the motion {event_id} names"
    named = (
        "an unnumbered docket entry"
        if sign.entry_number is None
        else f"docket entry {sign.entry_number}"
    )
    return f"snapshot {named} may dispose of {event_id}"


def forward_leakage(payload: Mapping[str, Any], court: str, event_id: str) -> str | None:
    """Why a forward cell's snapshot already shows **its own** event's outcome.

    A forward *prediction* cell forecasts a genuinely pending event, so a
    snapshot disclosing that event's outcome must never be materialized — it
    would hand the predictor the answer. The question is always keyed on the
    event, because one docket carries outcomes of different events at once: a
    granted cert docket's grant order *is* a disclosed cert outcome and is also
    the thing that opens the merits proceeding, so the same entry that must
    refuse a cert cell must not refuse the merits cell it created.

    On the **merits** event the disclosed outcome is the judgment, tested two
    ways because they fail differently. The shared merits parser
    (:func:`fedcourtsai.pipeline.judgment.last_judgment_entry`) names the
    judgment it read, which makes the refusal legible; it is deliberately
    conservative, though, so :func:`snapshot_shows_judgment` runs beside it and
    supplies the recall — every terminal shape the cert scan catches is a
    decided merits docket too, and a miss here hands a forward cell its answer.
    Nothing cert-shaped applies beyond that: the grant, the distributions, and
    the CVSG are the merits cell's legitimate provisioned record.

    On every other event the disclosed outcome is the cert or interim
    disposition, and three checks run over either payload shape (REST
    ``docket_entries`` or the raw live ``ProceedingsandOrder``):

    - the high-recall terminal scan (:func:`snapshot_shows_disposition`, over
      *every* entry) — provisioning's semantic is "outcome visible anywhere in
      the snapshot", not docket pendency, so a disposition followed by
      administrative notations ("Application ... denied as moot") that hide it
      from the latest-entry rule, and the cert-before-judgment grant / merits
      judgment the resolver omits, are still caught;
    - the resolver over *every* entry, read at the docket level
      (:func:`docket_disposition_signals`), which adds the plain cert
      grant/denial orders that are not terminal-shaped and a direct appeal's
      summary affirmance or dismissal;
    - on an application-form docket, the high-recall interim disposal scan
      (:func:`interim_disposal_signal`) — the cert-shaped checks above match no
      application phrasing, and the interim resolver's exact vocabulary can
      miss a disposal that names the relief instead of the application.

    On a **trial** event, whatever the court, none of that applies: the
    question is the trial resolver's (:func:`trial_leakage`).

    The pull-side routing skip and the resolver latch are the primary
    protections; this refusal is defense-in-depth for cells fanned out before
    the docket latched.
    """
    # Keyed on the event's declared STAGE, not on one event id: every merits
    # moment forecasts the judgment, so every one of them must take the judgment
    # branch. Testing an id would send a later merits moment down the cert
    # branch, where the grant order that opened its own proceeding reads as a
    # disclosed outcome — refusing the cell permanently, and silently.
    if moments.trial_spec_for(event_id) is not None:
        return trial_leakage(payload, event_id)
    spec = moments.spec_for(event_id)
    if spec is not None and spec.stage is Stage.merits:
        judgment = last_judgment_entry(payload)
        if judgment is not None:
            return f"snapshot carries a merits judgment: {judgment[0].value!r}"
        return snapshot_shows_judgment(payload)
    terminal = snapshot_shows_disposition(payload)
    payload_number = str(payload.get("docket_number") or payload.get("CaseNumber") or "")
    if terminal is None and court == "scotus" and corpus.is_scotus_application_form(payload_number):
        terminal = interim_disposal_signal(payload)
    if terminal is None:
        for matched in docket_disposition_signals(entry_descriptions(payload)):
            if matched is not None:
                return f"snapshot carries a disposition order: {matched[2]!r}"
    return terminal


@dataclass(frozen=True)
class UnrecordedOutcome:
    """An open event that appears decided but cannot be recorded deterministically.

    Carried out of the library so the workflow can surface it on the window's
    Actions step summary; ``reason`` explains why automatic recording was
    declined. ``reason`` must stay a fixed-vocabulary string (the literals in
    :func:`detect_resolution`, interpolating only closed-enum values and
    event ids — slugified ``[a-z0-9._-]`` strings minted by
    :func:`fedcourtsai.ids.event_id`, never raw text): it is
    rendered into a run's Actions step summary, so raw docket text — e.g.
    :func:`termination_signal` output — must never route here.
    """

    case_id: str
    court_id: str
    docket_id: int
    event_id: str
    disposition: Disposition | None
    date_decided: date | None
    reason: str


@dataclass(frozen=True)
class Resolution:
    """The outcome of detection for one case in one refresh.

    ``outcomes`` maps each deterministically-resolved event id to the
    :class:`Outcome` to write; ``unrecorded`` lists the events left for triage.
    """

    outcomes: dict[str, Outcome] = field(default_factory=dict)
    unrecorded: tuple[UnrecordedOutcome, ...] = ()


def disposition_basis(docket: Mapping[str, Any]) -> Literal["standard", "mootness"]:
    """What drove the payload's disposition wording — the ``Outcome`` basis marker.

    Pure over the fresh full-docket payload (either shape, via
    :func:`entry_descriptions`), so the refresh channels compute it from the
    payload they already hold and pass it into :func:`resolve_case`. "mootness"
    when the first disposition-bearing entry is mootness practice
    (:func:`fedcourtsai.pipeline.cert_signals.mootness_disposition` — a
    Munsingwear vacatur or a dismissal as moot): the label then tracks vacatur
    practice rather than cert-worthiness, and scoring segments the cell into
    the leaderboard's procedural stratum. On the REST shape the recorded
    disposition can come from upstream fields or cert dates rather than entry
    text, so the basis attaches to the first disposition-bearing *entry* — the
    same first-entry rule the live resolver applies, read at the same docket
    level (:func:`docket_disposition_signals`), so a direct appeal dismissed as
    moot carries the mootness basis.
    """
    texts = entry_descriptions(docket)
    gates = direct_appeal_exit_gates(texts)
    for text, gate in zip(texts, gates, strict=True):
        if match_disposition_signal(text, direct_appeal_exit=gate) is not None:
            return "mootness" if mootness_disposition(text, direct_appeal_exit=gate) else "standard"
    return "standard"


def disposition_route(
    docket: Mapping[str, Any],
    *,
    disposition: Disposition | None,
    date_cert_granted: date | None,
) -> Literal["plenary", "gvr", "summary-merits"] | None:
    """How a granted petition's review was routed — the ``Outcome`` route marker.

    Pure over the payload the refresh channels already hold, threaded into
    :func:`resolve_case` exactly as :func:`disposition_basis` is, and taking the
    row's own ``disposition`` / ``date_cert_granted`` rather than the row,
    because the ingest-stage and persisted rows are different models and both
    reach this.

    **Assessability is a property of coverage, never of the route.** *Every*
    grant-family row takes the same two admission tests — a payload that
    discloses proceedings, and a cert-grant date — before any route is written,
    including the two whose label alone would settle it. That symmetry is
    load-bearing rather than tidy: gating only the plain-``granted`` path would
    make the case that resolves 1 always assessable and the case that resolves 0
    assessable only where a payload happened to be retained, so the assessed
    subpopulation's realized rate would run above the baseline's by an amount a
    predictor could learn and bank. A mask correlated with the outcome it masks
    is leakage wearing a coverage sentinel's clothes
    (``docs/outcome-decomposition.md``, the eight tests' third condition).

    Three routes and a mask:

    - ``"gvr"`` / ``"summary-merits"`` from the label, wherever it is one
      of :data:`~fedcourtsai.schemas.CERT_ORDER_DISPOSITIONS` — the case ended in
      the order that granted it, and the label's own name says which.
    - ``"summary-merits"`` for a plain ``granted`` whose parsed judgment carries
      the grant's own date, read through the label-independent guard the merits
      pool already applies (:func:`~fedcourtsai.pipeline.judgment.judgment_rode_the_grant_order`
      over :func:`~fedcourtsai.pipeline.judgment.last_judgment_entry`). This is
      the class the `summary-reversal` label was introduced for and never
      applied to: a summary reversal resolved into the corpus before the label
      existed reads "Petition GRANTED. Judgment REVERSED. ... Opinion per
      curiam." and stays recorded as ``granted``. Marking it here rather than
      relabelling it is deliberate — a relabel would move the case out of the
      merits population and shift every committed disposition figure, so the
      route travels beside the label instead of replacing it.
    - ``"plenary"`` for every other resolved grant: review was set for briefing
      and argument. A grant with no judgment-shaped entry at all reads here —
      nothing rode the order, whether the case is still being briefed or its
      judgment is not yet on the docket.
    - ``None`` — **not assessed** — on a denial or an unresolved docket (no
      route exists to read), and on any grant whose record cannot carry the
      test: a payload disclosing no proceedings at all, no cert-grant date to
      measure the judgment's gap against, or a judgment entry the strict date
      parse refuses, which leaves the gap unmeasurable rather than zero. Never a
      guessed ``"plenary"``: the claim's coverage mask is what keeps "argued"
      and "nobody looked" apart.

    The judgment read is the docket's **last** judgment-shaped entry against a
    ``<=`` gap, so in principle any judgment dated at or before the grant reads
    as riding the order. On the refresh paths that cannot arise — at cert
    resolution no merits judgment exists yet — and on the cascade's replay over a
    later snapshot the noun-anchored parser makes a pre-grant judgment shape
    vanishingly unlikely; the assumption is stated rather than guarded, on the
    same footing as the merits pool's own use of that guard.
    """
    if disposition is None or not granted_flag(disposition):
        return None
    # The symmetric admission test, applied before the label is read at all.
    if date_cert_granted is None or not snapshot_carries_proceedings(docket):
        return None
    if disposition in CERT_ORDER_DISPOSITIONS:
        return "gvr" if disposition == Disposition.gvr else "summary-merits"
    found = last_judgment_entry(docket)
    if found is None:
        return "plenary"
    _judgment, decided = found
    if decided is None:
        # A judgment is on the docket but undated under the strict parse, so
        # the grant→judgment gap the guard rests on cannot be measured. That is
        # unknown, not plenary: an undated summary reversal would otherwise
        # record the one answer its own text contradicts.
        return None
    return (
        "summary-merits" if judgment_rode_the_grant_order(decided, date_cert_granted) else "plenary"
    )


@dataclass(frozen=True)
class OrderMarkers:
    """What a disposing order's own **text** disclosed, beyond its label.

    Carried as one value rather than as a widening argument list on
    :func:`detect_resolution` and :func:`resolve_case`: the two travel together
    from the same payload to the same outcome, and a marker read from order text
    is a different kind of input from the row-level facts detection otherwise
    works on.

    Both default to ``None`` — **not assessed** — so a caller holding no payload
    records no observation rather than a silent negative.
    """

    route: Literal["plenary", "gvr", "summary-merits"] | None = None
    dissent: bool | None = None


#: The no-observation state, named so every seam that defaults to it says so in
#: the signature rather than constructing an empty value inline. Safe as a
#: shared default because the dataclass is frozen.
NO_ORDER_MARKERS = OrderMarkers()


def noted_dissent_from_denial(
    docket: Mapping[str, Any], *, disposition: Disposition | None
) -> bool | None:
    """Whether any retained order entry records a noted dissent from the denial.

    Pure over the payload, threaded into :func:`resolve_case` beside
    :func:`disposition_basis`. Aggregated existence only — the per-entry read is
    :func:`fedcourtsai.pipeline.cert_signals.dissent_from_denial`, which never
    names a Justice, and nothing here counts them either.

    Written **only on a denied petition**, the population the field's name and
    description describe. The gate is not redundant with the per-entry read: the
    would-grant notation is self-anchored, so it reads on an entry carrying no
    disposition of its own — and "Justice Alito would grant the petition and set
    the case for argument" is a real notation on a *grant-side* order list.
    Without the gate a granted docket could commit a true dissent-from-denial
    marker, an assertion the field does not cover; the resolver masks it either
    way, but committed ground truth should not need the resolver to be right.

    ``None`` means **nobody looked**: this is not a denial to read, or the
    payload discloses no proceedings list, so its silence is not evidence of a
    quiet denial. That is the same line
    :func:`resolution_signals` draws for the docket-progress family and the same
    reason — false and unobserved are different facts, and most of the ledger
    carries no retained order text at all.
    """
    if disposition != Disposition.denied or not snapshot_carries_proceedings(docket):
        return None
    return any(dissent_from_denial(text) for text, _raw in proceedings_entries(docket))


def read_order_markers(
    docket: Mapping[str, Any],
    *,
    disposition: Disposition | None,
    date_cert_granted: date | None,
) -> OrderMarkers:
    """Both order-text markers from one payload — the refresh channels' one call.

    Each half is its own pure function (:func:`disposition_route`,
    :func:`noted_dissent_from_denial`) and separately testable; this is the seam
    the channels use, so a marker added later reaches every channel at once
    rather than one call site at a time.
    """
    return OrderMarkers(
        route=disposition_route(
            docket, disposition=disposition, date_cert_granted=date_cert_granted
        ),
        dissent=noted_dissent_from_denial(docket, disposition=disposition),
    )


def resolution_signals(
    distribution_count: int | None, cvsg_date: date | None
) -> ResolutionSignals | None:
    """The live-parsed docket signals to freeze onto a resolving event's outcome.

    Takes the two values rather than a row: the ingest-stage and the persisted row
    are different models and both reach this, so passing the fields keeps one rule
    in one place without coupling it to either.

    ``None`` when the proceedings were never live-parsed, which is exactly what an
    absent ``distribution_count`` means — the corpus treats it as the coverage
    sentinel for the whole live-signal family, so emitting a block there would
    assert an observation nobody made.

    The block stamps the column's declared parse
    (``DEFAULT_DISTRIBUTION_PARSE``) beside the count, so a later re-score can
    tell whether the frozen prediction-time count is comparable — the
    relist-increment resolver's parse mask reads that stamp, never the default
    live at scoring time.
    """
    if distribution_count is None:
        return None
    return ResolutionSignals(
        distribution_count=distribution_count,
        distribution_parse=DEFAULT_DISTRIBUTION_PARSE,
        cvsg_date=cvsg_date,
    )


def interim_resolution_signals(
    application_kind: str | None,
    response_requested: bool | None,
    referred_to_court: bool | None,
    amicus_briefs: int | None,
) -> InterimResolutionSignals | None:
    """The interim escalation signals to freeze onto a resolving application's outcome.

    Takes the four values rather than a row for the same reason
    :func:`resolution_signals` does: the ingest-stage and the persisted row are
    different models and both reach this, so passing the fields keeps one rule in
    one place without coupling it to either.

    ``None`` when the proceedings were never application-parsed — an absent
    ``application_kind`` is the coverage sentinel for the whole interim signal
    family, the twin of ``distribution_count``'s role on the cert side — and
    also when any single latched value is absent. An unobserved signal is never
    coerced to ``False`` or ``0``: the block's whole value is that a ``False``
    inside it means the Court did not act, and one manufactured from a missing
    column would resolve an increment claim against a fact nobody recorded.
    """
    if (
        application_kind is None
        or response_requested is None
        or referred_to_court is None
        or amicus_briefs is None
    ):
        return None
    return InterimResolutionSignals(
        response_requested=response_requested,
        referred_to_court=referred_to_court,
        amicus_briefs=amicus_briefs,
    )


def _build_outcome(
    row: ResolvableRow,
    event_id: str,
    basis: Literal["standard", "mootness"],
    *,
    interim: bool = False,
    route: Literal["plenary", "gvr", "summary-merits"] | None = None,
    dissent: bool | None = None,
) -> Outcome:
    """Construct the ground-truth ``Outcome`` from a decided, machine-readable row.

    ``resolved_at`` is the :func:`corpus.resolution_date` — for a SCOTUS petition
    the cert-stage decision date, so a granted petition's outcome is stamped when
    cert was granted, not at the merits termination; for an application docket
    the cert dates are empty by construction, so it is the disposing entry's
    date the interim resolver latched at ingest. ``interim`` marks an
    interim-stage recording, and it selects **which** signals block the outcome
    carries — never both, because the two describe different dockets. A cert
    outcome carries ``signals`` (distribution count, CVSG), observations nobody
    makes on an application; an interim outcome carries ``interim_signals``
    (response requested, referral, amicus count), observations nobody makes on a
    petition.

    An interim recording also copies the finer reading (``interim_reading``,
    with its scored binary ``interim_granted``) from the row's own column, beside
    the registered label and never in its place; a cert recording carries
    neither.

    ``route`` and ``dissent`` are the cert-order markers the caller computed
    from the payload in hand (:func:`disposition_route`,
    :func:`noted_dissent_from_denial`). They are gated off an interim recording
    on the same reasoning as ``signals``: both read the *cert* order — a
    plenary/summary route and a dissent from the denial of certiorari are not
    observations anyone makes on an application docket, whose ``granted`` means
    a stay was granted.
    """
    resolved_at = corpus.resolution_date(row)
    assert row.disposition is not None and resolved_at is not None
    # The finer interim reading rides beside the registered label, copied from
    # its own column and never derived from `disposition`. A value outside the
    # vocabulary (a blob this code does not know) is recorded as no reading.
    finer = (
        cast(InterimReadingLabel, row.interim_reading)
        if interim and row.interim_reading in _FINER_LABELS
        else None
    )
    return Outcome(
        case_id=row.case_id,
        event_id=event_id,
        resolved_at=resolved_at,
        actual_disposition=row.disposition,
        actual_granted=granted_flag(row.disposition),
        signals=None if interim else resolution_signals(row.distribution_count, row.cvsg_date),
        interim_signals=(
            interim_resolution_signals(
                row.application_kind,
                row.response_requested,
                row.referred_to_court,
                row.amicus_briefs,
            )
            if interim
            else None
        ),
        source=row.citations[0] if row.citations else None,
        disposition_basis=basis,
        interim_reading=finer,
        interim_granted=interim_reading_granted(finer),
        disposition_route=None if interim else route,
        noted_dissent_from_denial=None if interim else dissent,
    )


def build_merits_outcome(
    case_id: str,
    event_id: str,
    judgment: Judgment,
    decided: date,
    *,
    distribution_count: int | None,
    cvsg_date: date | None,
    source: str | None,
    decision_method: MeritsDecisionMethod | None = None,
) -> Outcome:
    """Construct the merits ground truth from a parsed judgment and its date.

    Takes the values rather than a row for the same reason
    :func:`resolution_signals` does: the ingest-stage row (live detection) and
    the persisted corpus row (the cascade's replay of an already-resolved
    event) are different models and both reach this, so passing the fields
    keeps one mapping in one place.

    The mapping is the least-corrupting one the vocabularies allow, and each
    choice is deliberate:

    - ``actual_disposition`` is :attr:`Disposition.other` — the Judgment values
      are deliberately not Dispositions (forcing one onto the cert binary would
      corrupt the comparability anchor, per the ``Judgment`` docstring), so the
      cert vocabulary's catch-all records that no cert label applies and
      ``judgment`` carries the result. The stage axis keeps such outcomes out
      of every cert-vocabulary figure.
    - ``actual_granted`` is the **declared merits binary** — the judgment
      disturbed the decision below (:func:`~fedcourtsai.pipeline.judgment.judgment_disturbed`) —
      matching ``Prediction.probability``'s merits meaning, P(disturbed), so
      the Brier formula scores every stage unchanged. A DIG and an equally
      divided affirmance record 0: both leave the judgment below standing.
    - ``votes`` stays empty and ``vote_provenance`` absent ("nobody looked"),
      deliberately: the terminal entry's authorship recital names at most the
      opinion's author and never the participating count that
      ``VoteProvenance`` requires as the aggregation denominator, so an honest
      provenance block cannot be built from docket text — and a vote list
      without one would be illegible. A real vote source (an order list, the
      opinion) is the seam that populates these, not this writer;
      :func:`~fedcourtsai.pipeline.judgment.opinion_author` stays advisory.
    - ``resolved_at`` is ``decided`` — the judgment entry's own docket date
      (``merits_decided``); detection refuses to resolve on an undated parse
      rather than stamping a guess.
    - ``merits_decision_method`` is the row's decision record as read, null
      where it is unclassified: what the majority-author claim checks the
      opinions writer's ``merits_author`` stamp against.
    """
    return Outcome(
        case_id=case_id,
        event_id=event_id,
        resolved_at=decided,
        actual_disposition=Disposition.other,
        actual_granted=int(judgment_disturbed(judgment)),
        judgment=judgment,
        merits_decision_method=decision_method,
        signals=resolution_signals(distribution_count, cvsg_date),
        source=source,
    )


# The event kinds the case-level disposition may resolve: the case-baseline
# petition/appeal events (`evt-<kind>-<slug>`, so the kind is the id's first
# segment). An entry-pinned event of another kind (a stay motion on a cert
# docket) resolves on its own filing's terms, and letting it inherit the
# docket's cert disposition writes the petition's outcome onto a motion — the
# resolved-sequentially shape of exactly that failure sits in the committed
# ledger. An application docket's motion/interim baseline is likewise
# deliberately outside this tuple: its disposition resolves under the interim
# standard, routed by the explicit interim stage (`_interim_disposition_target`)
# rather than by any id-prefix fallback, so it can never inherit the cert rule.
CASE_BASELINE_ID_PREFIXES = tuple(
    f"evt-{kind.value}-" for kind in (EventKind.petition, EventKind.appeal)
)


def _stage_disposition_targets(
    stage: Stage,
    open_event_ids: list[str],
    stages: Mapping[str, Stage | None],
    entry_pinned: Collection[str] = frozenset(),
) -> list[str]:
    """The open events one stage's case-level disposition attributes to.

    The corpus row carries exactly one case-level disposition per stage — on a
    cert docket the petition-stage cert decision
    (:func:`fedcourtsai.corpus.resolution_date`), on an application docket the
    interim vocabulary's match at ingest — and this routes it to the events
    that decision actually decides.

    **A stage may carry several open events, and they all resolve together.**
    Two forecast moments of one question — a petition at its first distribution
    and the same petition after a CVSG — are two events sharing one ground
    truth, so refusing to attribute would leave both permanently open and
    permanently in triage. What is refused instead is an event that has no
    claim on the disposition: every same-stage event must be a **declared
    moment** of the stage (:mod:`fedcourtsai.pipeline.moments`), and one that is
    not takes the whole stage to triage.

    That is a narrower guard than "exactly one", not a looser one. The declared
    table is closed and written only by the mint seams, so the shape it still
    refuses is the one it was built to refuse: a *spurious* duplicate baseline,
    which would otherwise take a case-level disposition it has no claim on.

    **An entry-pinned event is never a claimant.** An event pinned to one
    docket entry (``docket_entry_id`` set by extraction) forecasts that filing,
    not the stage's case-level question, so it resolves on its own filing's
    terms and neither receives the stage's disposition nor refuses it to the
    declared moments. The guard above exists for a spurious *baseline* — an
    unpinned event claiming the case-level question — and an entry pin is
    exactly what such a baseline lacks. On an application docket this is not
    hypothetical: an application whose own submission line also names a motion
    ("Application for a stay and motion for leave to file …") extracts an
    interim-staged entry-pinned event, and treating it as a claimant would take
    every declared interim moment to triage on every poll.

    Where no event carries the stage, the **cert** stage-less fallback applies:
    a lone open event with no recorded stage and a case-baseline id prefix.
    There is deliberately no interim fallback — the only stage-less baseline an
    application docket carries is a historical spelling's petition-kind event,
    whose cert-shaped id must never receive an interim disposition. An event
    carrying an explicit other stage never inherits this one's disposition,
    whatever its id.
    """
    staged = [eid for eid in open_event_ids if stages.get(eid) == stage and eid not in entry_pinned]
    if len(staged) == 1:
        return staged
    if staged:
        # Every one of them must be a declared moment of this stage, or the
        # disposition has no unambiguous set of claimants.
        if all(moments.declares(eid, stage) for eid in staged):
            return sorted(staged)
        return []
    if (
        stage is Stage.cert
        and len(open_event_ids) == 1
        and stages.get(open_event_ids[0]) is None
        and open_event_ids[0] not in entry_pinned
        and open_event_ids[0].startswith(CASE_BASELINE_ID_PREFIXES)
    ):
        return open_event_ids
    return []


def _cert_already_attributed(
    resolved_event_ids: list[str], stages: Mapping[str, Stage | None]
) -> bool:
    """Whether a **resolved** event already carries the case-level cert disposition.

    The same event shapes :func:`_cert_disposition_target` routes the
    disposition to — a cert-staged event, or a stage-less case-baseline one —
    but over the resolved set: once such an event has closed, the row-level
    decided signals (the cert date, the latched disposition) are the record of
    *that* resolution, not news about any event still open.
    """
    return any(
        stages.get(event_id) == Stage.cert
        or (stages.get(event_id) is None and event_id.startswith(CASE_BASELINE_ID_PREFIXES))
        for event_id in resolved_event_ids
    )


def _undeclared_same_stage(
    stage: Stage,
    open_event_ids: list[str],
    stages: Mapping[str, Stage | None],
    entry_pinned: Collection[str] = frozenset(),
) -> list[str]:
    """The same-stage open events that declare no moment — the triage reason's detail.

    Computed only to *name* the offenders in the surfaced reason, so a
    maintainer reading the queue sees which event took the stage to triage
    rather than a bare count.
    """
    return sorted(
        eid
        for eid in open_event_ids
        if stages.get(eid) == stage and eid not in entry_pinned and not moments.declares(eid, stage)
    )


#: The triage reason for a moment that opened after the decision it would have
#: received. Fixed text, so a reader (the outcome pass's residue classing among
#: them) can key on it.
OPENED_AFTER_DECISION_REASON = (
    "the moment opened after the stage's decision; an outcome is attributed only to a "
    "moment open on or before its resolved_at"
)


def _stage_label(stage: Stage | str | None) -> str | None:
    """A stored event stage as the plain label :class:`EventIdentity` carries."""
    return None if stage is None else str(stage)


def _attributable(
    outcomes: Mapping[str, Outcome],
    opened: Mapping[str, date | None],
    redocketed: Collection[str],
    row: ResolvableRow,
    court_id: str,
    docket_id: int,
) -> Resolution:
    """Keep the outcomes their moment may receive; surface the rest for triage.

    A moment whose caption names another petition than the docket now does is
    refused first (:data:`REDOCKETED_REASON`), then a moment that opened after
    the outcome's ``resolved_at`` (:data:`OPENED_AFTER_DECISION_REASON`).
    """
    kept: dict[str, Outcome] = {}
    refused: list[UnrecordedOutcome] = []
    for event_id, outcome in outcomes.items():
        opened_at = opened.get(event_id)
        if event_id in redocketed:
            reason = REDOCKETED_REASON
        elif opened_at is not None and opened_at > outcome.resolved_at:
            reason = OPENED_AFTER_DECISION_REASON
        else:
            kept[event_id] = outcome
            continue
        refused.append(
            UnrecordedOutcome(
                case_id=row.case_id,
                court_id=court_id,
                docket_id=docket_id,
                event_id=event_id,
                disposition=row.disposition,
                date_decided=row.date_decided,
                reason=reason,
            )
        )
    return Resolution(outcomes=kept, unrecorded=tuple(refused))


def detect_resolution(  # noqa: PLR0913 - the row plus the corpus facts detection is pure over
    row: ResolvableRow,
    court_id: str,
    docket_id: int,
    open_event_ids: list[str],
    disposition_basis: Literal["standard", "mootness"] = "standard",
    *,
    stages: Mapping[str, Stage | None] | None = None,
    resolved_event_ids: list[str] | None = None,
    order: OrderMarkers = NO_ORDER_MARKERS,
    entry_pinned: Collection[str] = frozenset(),
    opened: Mapping[str, date | None] | None = None,
    redocketed: Collection[str] = frozenset(),
) -> Resolution:
    """Decide how each open event resolves, given the refreshed corpus row.

    Pure: no I/O. Returns deterministic outcomes to write and unrecorded
    outcomes for the rest. An undecided docket, or one with no open events, resolves to an
    empty :class:`Resolution` (nothing to do). ``stages`` maps each event id
    to its recorded decision stage (from the corpus event rows) and drives the
    stage-routed attribution — :func:`_cert_disposition_target` on a cert
    docket, :func:`_interim_disposition_target` on an application docket;
    omitted, every event reads as stage-less, so on a cert docket only the
    case-baseline prefix fallback applies and on an application docket nothing
    is ever attributed.
    When the stage identifies the target unambiguously *and* the disposition is
    recordable, the other open events are neither resolved nor surfaced for
    triage — they stay open on their own filings' terms, still tracked by the
    corpus open-event reads rather than silently dropped. An unreadable or
    undated disposition still surfaces **every** open event: with nothing
    recordable, whole-docket triage is the conservative call.

    A row carrying a parsed merits judgment (``merits_judgment`` /
    ``merits_decided``, latched at ingest by the shared parser) resolves the
    case's lone open **merits-stage** event instead
    (:func:`build_merits_outcome`); an undated parse surfaces that event for
    triage, since ``resolved_at`` is never guessed.

    ``entry_pinned`` names the open events pinned to a docket entry; they are
    never claimants of a stage's disposition (:func:`_stage_disposition_targets`)
    and stay open on their own filings' terms.

    ``opened`` maps each event id to its ``opened_at``. An outcome is attributed
    to a moment only if the moment opened **on or before** the outcome's
    ``resolved_at``: a moment that opened after the decision forecast nothing
    the decision answered, so it is surfaced for triage with that reason instead
    of receiving the disposition. Its siblings that opened in time still
    resolve. A moment with no recorded ``opened_at`` cannot be checked and is
    not refused.

    ``redocketed`` names the events opened under another petition than the row
    now names (:func:`fedcourtsai.pipeline.redocket.is_redocketed`):
    the docket number was re-entered for a different petition after the event
    opened, so the row's disposition is not that event's outcome. Such an event
    is surfaced for triage with :data:`REDOCKETED_REASON` and never receives
    the disposition; its siblings still resolve.

    ``resolved_event_ids`` lists the case's already-closed events and gates the
    one clean no-op: when no open event can claim the disposition, a resolved
    event already carries it (:func:`_cert_already_attributed`), and the row
    still tells that resolution's story — a granted-set disposition with no
    docket-level decision date — the decided-looking row is the record of the
    earlier grant: the shape every re-poll of a retained granted docket
    presents, its petition event closed and the minted merits event open (and
    no judgment parsed yet), so
    nothing is recorded and nothing is surfaced. Without it a retained granted
    docket would re-surface an unrecorded outcome on every poll until
    judgment. The no-op is deliberately that narrow: a latched ``date_decided``
    (a termination arriving upstream without a judgment-shaped entry) or a
    disposition outside the
    granted set (a DIG relabeled ``dismissed``, an upstream correction) is news
    no detection rule reads, so those shapes fall through to the
    conservative triage surface instead of being absorbed.
    """
    if not open_event_ids or not appears_decided(row):
        return Resolution()

    readable = is_machine_readable(row.disposition) and corpus.resolution_date(row) is not None
    # An application docket never takes the cert rule, whatever its baseline's
    # current shape: its disposition resolves under the interim standard, routed
    # to the interim-stage baseline by the sibling target rule. Keyed on the
    # tolerant docket-form recognizer so every recorded application spelling is
    # covered, not just the strict `YYAnnn` the baseline mint and the relabel
    # migration key on.
    application = row.court == "scotus" and corpus.is_scotus_application_form(row.docket_number)
    stage = Stage.interim if application else Stage.cert
    targets = _stage_disposition_targets(stage, open_event_ids, stages or {}, entry_pinned)
    if readable and targets:
        # One disposition, every declared moment of the stage. The moments are
        # separate forecasts of one question, so they share one ground truth —
        # each gets its own `outcome.json` carrying identical facts, which is
        # what lets each be scored against the information set it actually had.
        return _attributable(
            {
                target: _build_outcome(
                    row,
                    target,
                    disposition_basis,
                    interim=application,
                    route=order.route,
                    dissent=order.dissent,
                )
                for target in targets
            },
            opened or {},
            redocketed,
            row,
            court_id,
            docket_id,
        )

    # The merits branch: a retained granted docket whose refreshed row carries
    # a parsed judgment (latched at ingest via the shared parser) resolves its
    # lone open merits-stage event from the columns — the row-level facts, the
    # same discipline as the cert branch, so detection stays pure and
    # deterministic. Other open events (an entry-pinned motion) stay open on
    # their own filings' terms, exactly as under the cert stage routing. A
    # judgment parsed from an undated entry has no `resolved_at` to stamp, so
    # it surfaces for triage rather than being recorded on a guessed date.
    merits_events = _stage_disposition_targets(
        Stage.merits, open_event_ids, stages or {}, entry_pinned
    )
    if not application and row.merits_judgment is not None and merits_events:
        # The column is blob-tolerant TEXT whose readers re-validate against the
        # vocabulary rather than failing the row (the field's own contract, and
        # the same guard the cascade's replay applies): an out-of-vocabulary
        # value surfaces for triage, never a crash in the poll.
        parsed = _known_judgment(row.merits_judgment)
        if parsed is not None and row.merits_decided is not None:
            return _attributable(
                {
                    merits_event: build_merits_outcome(
                        row.case_id,
                        merits_event,
                        parsed,
                        row.merits_decided,
                        distribution_count=row.distribution_count,
                        cvsg_date=row.cvsg_date,
                        source=row.citations[0] if row.citations else None,
                        decision_method=known_decision_method(row.merits_decision_method),
                    )
                    for merits_event in merits_events
                },
                opened or {},
                redocketed,
                row,
                court_id,
                docket_id,
            )
        # Every merits moment surfaces, not just the first: they share the one
        # judgment, so an unusable judgment leaves all of them unresolved.
        return Resolution(
            unrecorded=tuple(
                UnrecordedOutcome(
                    case_id=row.case_id,
                    court_id=court_id,
                    docket_id=docket_id,
                    event_id=merits_event,
                    disposition=row.disposition,
                    date_decided=row.date_decided,
                    reason=(
                        f"merits judgment {row.merits_judgment!r} is out of vocabulary"
                        if parsed is None
                        else (
                            f"merits judgment parsed ({row.merits_judgment}) but its docket "
                            "entry is undated; no resolved_at can be stamped"
                        )
                    ),
                )
                for merits_event in merits_events
            )
        )

    # A retained granted docket re-polls with its cert disposition already
    # attributed to the (resolved) cert event and only the merits event open:
    # a clean no-op, not a triage case. Narrow by design — a latched
    # date_decided or a mutated disposition falls through to triage.
    if (
        not application
        and not targets
        and row.date_decided is None
        and row.disposition in GRANTED_DISPOSITIONS
        and _cert_already_attributed(resolved_event_ids or [], stages or {})
    ):
        return Resolution()

    undeclared = _undeclared_same_stage(stage, open_event_ids, stages or {}, entry_pinned)
    if undeclared:
        # The one same-stage shape still refused: an event that declares no
        # forecast moment has no claim on the stage's disposition, and taking
        # the whole stage to triage is what keeps a spurious duplicate baseline
        # from quietly receiving one.
        reason = (
            f"docket decided ({row.disposition}) but {', '.join(undeclared)} "
            f"share the {stage.value} stage without declaring a forecast moment; "
            "the disposition is not attributed to any of them"
        )
    elif application and readable:
        reason = (
            f"decided application docket ({row.disposition}) but no open "
            "interim-stage event to attribute the interim disposition to; an "
            "application's disposition belongs to its interim moments only"
        )
    elif not is_machine_readable(row.disposition):
        reason = "docket appears decided but its disposition is not machine-readable"
    elif corpus.resolution_date(row) is None:
        reason = "disposition is machine-readable but the docket carries no decision date"
    elif len(open_event_ids) == 1:
        reason = (
            f"docket decided ({row.disposition}) but the one open event "
            f"({open_event_ids[0]}) forecasts a different filing; the case-level "
            "disposition belongs to the case-baseline event only"
        )
    else:
        reason = (
            f"docket decided ({row.disposition}) but {len(open_event_ids)} events are open; "
            "the case-level disposition cannot be attributed to one event"
        )
    unrecorded = tuple(
        UnrecordedOutcome(
            case_id=row.case_id,
            court_id=court_id,
            docket_id=docket_id,
            event_id=event_id,
            disposition=row.disposition,
            date_decided=row.date_decided,
            reason=reason,
        )
        for event_id in open_event_ids
    )
    return Resolution(unrecorded=unrecorded)


def record_outcomes(
    corpus_db_path: Path,
    data_root: Path,
    court_id: str,
    docket_id: int,
    resolution: Resolution,
) -> list[str]:
    """Write each deterministic ``outcome.json`` and close its event in the corpus.

    The derived judgment (``outcome.json``) lands in the git ledger; the event's
    open/resolved state is a raw fact, so the matching ``CorpusEvent`` is flipped
    ``resolved`` in the packed corpus. The event's ``event.yaml`` is materialized
    beside the outcome from the same corpus row: an outcome committed without its
    event definition is a referential orphan the offline ``validate`` gate
    rejects, and unlike the agent cells (whose workflows run ``materialize-event``
    first) the deterministic writers commit straight from this working tree, so
    this is the only place that can guarantee the pair. Returns the event ids
    written, sorted. Idempotent: a resolved event is filtered out upstream by
    :func:`open_events` (which reads the same corpus flag), so a re-run never
    duplicates or overwrites a recorded outcome.

    **The only writer that closes a declared moment.** Re-extraction never
    closes a stored event (:func:`fedcourtsai.pipeline.ingest.default_event`),
    so a corpus event closes here, beside its ``outcome.json``, or not at all —
    apart from the visible no-outcome closures
    (``resolved_without_outcome``), which this write clears when it records the
    outcome after all. An outcome whose event opened after its ``resolved_at``
    is refused with nothing on disk.
    """
    case = CasePaths(data_root, court_id, docket_id)
    case_id = ids.case_id(court_id, docket_id)
    written: list[str] = []
    with corpus.connect(corpus_db_path) as conn:
        events_by_id = {e.event_id: e for e in corpus.events_for_case(conn, case_id)}
        # Every model is built and validated before the first write, so a
        # deterministic failure (a missing corpus event, a field the ledger
        # model refuses) raises with nothing on disk rather than leaving an
        # outcome without the event definition the gate requires beside it.
        planned: list[tuple[str, Outcome, PredictableEvent]] = []
        for event_id, outcome in sorted(resolution.outcomes.items()):
            event = events_by_id.get(event_id)
            if event is None:
                # An outcome without its event definition is exactly the orphan
                # the gate rejects, and a resolution for an event the corpus
                # does not hold is an internal inconsistency (the open-events
                # read and this write use the same table), not upstream
                # degradation.
                raise RuntimeError(
                    f"corpus holds no event {event_id!r} for {case_id}; "
                    "refusing to write an orphaned outcome"
                )
            if event.opened_at is not None and event.opened_at > outcome.resolved_at:
                # Detection never attributes to a moment opened after the
                # decision (`_attributable`); reaching here is a caller that
                # built the resolution some other way, and the write refuses it.
                raise RuntimeError(
                    f"{case_id} {event_id!r} opened {event.opened_at} after its outcome's "
                    f"resolved_at {outcome.resolved_at}; refusing to attribute it"
                )
            definition = PredictableEvent(
                event_id=event.event_id,
                case_id=event.case_id,
                kind=event.kind,
                stage=event.stage,
                moment=event.moment,
                title=event.title,
                description=event.description,
                docket_entry_id=event.docket_entry_id,
                opened_at=event.opened_at,
                decision_target=event.decision_target,
                resolved=True,  # the outcome beside it is the resolution
            )
            planned.append((event_id, Outcome.model_validate(outcome.model_dump()), definition))
        for event_id, outcome, definition in planned:
            write_json(case.event(event_id).outcome, outcome)
            write_yaml(case.event(event_id).event_file, definition)
            # An event with a realized outcome is, by definition, resolved: close
            # it in the corpus so the next open_events read stops queuing it.
            corpus.set_event_resolved(conn, case_id, event_id)
            written.append(event_id)
    return written


def merits_grant_event(row: MeritsMintRow, opened_at: date) -> corpus.CorpusEvent:
    """The open grant-moment merits event for ``row``, opened at ``opened_at``.

    The construction half of :func:`merits_event_for`, kept apart from its
    once-only guards because two callers date the same birth from different
    records: the live resolution pass opens it at the grant outcome's
    ``resolved_at``, and the corpus-convergence backfill
    (:mod:`fedcourtsai.merits_event_migration`) at the row's latched
    ``date_cert_granted`` — the same fact, read from whichever record the
    caller holds. This constructs; the callers own the population guards
    (:func:`fedcourtsai.corpus.opens_merits_proceeding`, and firing at most
    once per case).
    """
    return corpus.CorpusEvent(
        event_id=MERITS_EVENT_ID,
        case_id=row.case_id,
        court=row.court,
        kind=EventKind.order,
        stage=Stage.merits,
        moment=Moment.grant,
        # The same fallback chain the baseline event uses, so a payload with no
        # petitioner title never yields an empty-titled event definition.
        title=row.case_name or row.docket_number or row.case_id,
        description="Disposition of the judgment below, following the cert grant.",
        opened_at=opened_at,
        decision_target="judgment",
        resolved=False,
    )


def merits_event_for(row: ResolvableRow, resolution: Resolution) -> corpus.CorpusEvent | None:
    """The open merits event a freshly-recorded cert grant implies, or ``None``.

    Pure. A grant in the merits-proceeding subset (:data:`_MERITS_PROCEEDING` —
    ``gvr`` and ``summary-reversal`` terminate at the cert order and mint
    nothing) puts the case on the merits docket, so the grant that closes the
    petition event is also the birth of the next predictable thing: the
    judgment. The grant order is the filing that opened it (``kind=order``),
    the merits standard governs it (``stage=merits``), and it opens on the
    grant date the outcome was stamped with. Keyed on the outcomes recorded in
    *this* resolution — not the row's latched disposition — so it fires exactly
    once, at cert-grant detection, and a later re-poll of the granted docket
    (whose resolution is an empty no-op) never re-mints.

    Two guards, and both are load-bearing. The row must be one whose grant
    :func:`~fedcourtsai.corpus.opens_merits_proceeding` — which is what keeps a
    granted *application* off the merits docket. The resolution must carry the
    grant — which is what keeps the mint to once.
    """
    if not corpus.opens_merits_proceeding(row):
        # The row predicate, not a bare court check, because two other granted
        # dispositions reach this seam and neither opens a merits proceeding.
        # A circuit docket's grant is not a cert grant at all (pull refreshes
        # every court). And a granted **application** — a stay, an injunction —
        # is a SCOTUS grant in the interim vocabulary whose matter ends at the
        # order; minting a merits event on it would put a judgment forecast on
        # a docket that will never enter one. `opens_merits_proceeding` refuses
        # both by requiring `date_cert_granted`, which the application ingest
        # branch nulls by design, and it is the same rule the judgment backfill
        # and the statpack's merits population already key on.
        return None
    grant = next(
        (
            outcome
            for outcome in resolution.outcomes.values()
            # A mootness disposition recorded under a plain grant label (a
            # Munsingwear vacatur) ends at the order: nothing is argued.
            if outcome.actual_disposition in _MERITS_PROCEEDING
            and outcome.disposition_basis != "mootness"
        ),
        None,
    )
    if grant is None:
        return None
    return merits_grant_event(row, grant.resolved_at)


def interim_response_events_for(
    row: CorpusRow, open_event_ids: list[str]
) -> list[corpus.CorpusEvent]:
    """The interim stage's later forecast moments, in ordinal order.

    An application is forecast on arrival, then again as the record fills: once
    the Court **asks** for a response, and once one is **filed**. They are
    different events and are kept apart deliberately — a respondent may answer
    uninvited, and a requested response may never arrive — so each is scored on
    its own and the next refit can drop whichever earns nothing.

    Their horizons differ sharply, which is why they are separate moments rather
    than one "the record filled" signal. The figures that decided the split were
    measured over the 219-substantive population the corpus carried when the
    moments were declared, and are quoted against that population throughout: a
    **requested** response precedes the disposition by a median 17 days and
    never fewer than 3, on 12.3% of applications, with a 37.0% grant rate
    against a 7.8% base. A **filed** response covers more — 30.6% — but precedes
    the disposition by a median of only 2 days, and 7 of the 67 filed responses
    (30.6% of 219) land the same day.
    The response-requested share is the one of these the statpack's `interim`
    section can restate (`response_requested` over `substantive`); the filed
    share and both horizons rest on corpus-only fields no artifact publishes, so
    the population is named rather than the numbers refreshed. Expect a
    materially higher share of the filed moment's cells to classify
    retrospective, because the pipeline's own commit latency eats a two-day
    horizon.

    Same forever-true triggers as the other later moments, and the same two
    guards: the interim baseline must still be open, and the row must not
    record the application decided. The open flag alone no longer says
    pending — a baseline detection declined stays open on a decided row — so
    the decided-row guard is what keeps a refresh from minting a moment whose
    question is already answered.
    """
    if row.court != "scotus":
        return []
    declared = moments.moments_for(Stage.interim)
    if declared[0].event_id not in open_event_ids or appears_decided(row):
        return []
    dates = {
        Moment.response_requested: row.response_requested_at,
        Moment.response_filed: row.response_filed_at,
    }
    return [
        corpus.CorpusEvent(
            event_id=spec.event_id,
            case_id=row.case_id,
            court=row.court,
            kind=spec.kind,
            stage=spec.stage,
            moment=spec.moment,
            title=row.case_name or row.docket_number or row.case_id,
            description=spec.description,
            opened_at=opened,
            decision_target=spec.decision_target,
            resolved=False,
        )
        for spec in declared[1:]
        if (opened := dates.get(spec.moment)) is not None
    ]


def cvsg_event_for(row: CorpusRow, open_event_ids: list[str]) -> corpus.CorpusEvent | None:
    """The cert stage's **second** forecast moment, or ``None``.

    A Call for the Views of the Solicitor General is the Court's own signal that
    a petition is worth a closer look, and it arrives while the petition is
    still pending — so the same cert disposition can be forecast again from a
    materially better evidence base. It is rare (about 1.3% of paid petitions,
    ~20 a Term) and disproportionately consequential: CVSG petitions are 7.0% of
    all grants.

    No parser: the CVSG date is already latched at ingest
    (``cert_signals.snapshot_cvsg_date``). Like the briefed merits moment, this
    is a docket observation that stays true forever, so the trigger re-fires on
    every poll and is made safe by two guards — the **open-first-moment** guard
    and the **decided-row** guard (:func:`appears_decided`). The second is not
    redundant: a baseline detection declined stays open on a decided row, and a
    CVSG on an already-decided petition would otherwise mint an event whose
    question is answered.
    """
    if row.cvsg_date is None or row.court != "scotus":
        return None
    first, spec = moments.moments_for(Stage.cert)[:2]
    if first.event_id not in open_event_ids or appears_decided(row):
        return None
    return corpus.CorpusEvent(
        event_id=spec.event_id,
        case_id=row.case_id,
        court=row.court,
        kind=spec.kind,
        stage=spec.stage,
        moment=spec.moment,
        title=row.case_name or row.docket_number or row.case_id,
        description=spec.description,
        opened_at=row.cvsg_date,
        decision_target=spec.decision_target,
        resolved=False,
    )


def sg_brief_event_for(row: CorpusRow, open_event_ids: list[str]) -> corpus.CorpusEvent | None:
    """The cert stage's sg-brief forecast moment, or ``None``.

    The CVSG moment forecasts at the invitation; this one forecasts once the
    brief the Court asked for is on the docket, typically months later. The
    Solicitor General's recommendation is the strongest single cert signal there
    is, so the same disposition can be forecast again from a materially better
    evidence base: the brief itself, provisioned as ``sg-invited-brief``.

    No parser here: the date is latched at ingest
    (:func:`~fedcourtsai.pipeline.cert_signals.sg_brief_date`), which already
    requires the invitation before the brief, so a row carrying the date has a
    CVSG behind it. The trigger stays true forever, so it re-fires on every poll
    and is made safe by the same two guards as :func:`cvsg_event_for`: the cert
    baseline must still be open, and the row must not record the petition
    decided.
    """
    if row.sg_brief_filed is None or row.court != "scotus":
        return None
    first = moments.moments_for(Stage.cert)[0]
    if first.event_id not in open_event_ids or appears_decided(row):
        return None
    spec = next(s for s in moments.moments_for(Stage.cert) if s.moment is Moment.sg_brief)
    return corpus.CorpusEvent(
        event_id=spec.event_id,
        case_id=row.case_id,
        court=row.court,
        kind=spec.kind,
        stage=spec.stage,
        moment=spec.moment,
        title=row.case_name or row.docket_number or row.case_id,
        description=spec.description,
        opened_at=row.sg_brief_filed,
        decision_target=spec.decision_target,
        resolved=False,
    )


def call_for_response_event_for(
    row: CorpusRow, open_event_ids: list[str]
) -> corpus.CorpusEvent | None:
    """The cert stage's call-for-response moment, or ``None``.

    A call for a response is the Court's first sign that someone in chambers
    has read a petition the respondent was content to waive, and it arrives
    while the petition is pending. The moment is declared and switched off
    (:mod:`fedcourtsai.pipeline.moments`): the event opens and resolves, and
    no cell is minted at it. The date is latched at ingest
    (:func:`~fedcourtsai.pipeline.cert_signals.call_for_response_date`); the
    trigger stays true forever, so it re-fires on every poll behind the CVSG
    moment's two guards: the cert baseline must still be open, and the row must
    not record the petition decided.

    Never on an application docket, whose own response request is the interim
    stage's moment and is read by a different parse into different columns.
    """
    if row.call_for_response_at is None or row.court != "scotus":
        return None
    if corpus.is_scotus_application_form(row.docket_number):
        return None
    first = moments.moments_for(Stage.cert)[0]
    if first.event_id not in open_event_ids or appears_decided(row):
        return None
    spec = next(s for s in moments.moments_for(Stage.cert) if s.moment is Moment.response_requested)
    return corpus.CorpusEvent(
        event_id=spec.event_id,
        case_id=row.case_id,
        court=row.court,
        kind=spec.kind,
        stage=spec.stage,
        moment=spec.moment,
        title=row.case_name or row.docket_number or row.case_id,
        description=spec.description,
        opened_at=row.call_for_response_at,
        decision_target=spec.decision_target,
        resolved=False,
    )


def relist_event_for(row: CorpusRow, open_event_ids: list[str]) -> corpus.CorpusEvent | None:
    """The cert stage's relist moment, or ``None``.

    A relist means a conference considered the petition and the Court listed it
    again rather than deciding it, the public signal that someone is looking
    closely. The moment is declared and switched off
    (:mod:`fedcourtsai.pipeline.moments`): the event opens and resolves, and
    no cell is minted at it. The date is latched at ingest
    (:func:`~fedcourtsai.pipeline.cert_signals.first_relist_date`); the trigger
    stays true forever, so it re-fires on every poll behind the CVSG moment's
    two guards: the cert baseline must still be open, and the row must not
    record the petition decided. Never on an application docket.
    """
    if row.relisted_at is None or row.court != "scotus":
        return None
    if corpus.is_scotus_application_form(row.docket_number):
        return None
    first = moments.moments_for(Stage.cert)[0]
    if first.event_id not in open_event_ids or appears_decided(row):
        return None
    spec = next(s for s in moments.moments_for(Stage.cert) if s.moment is Moment.relist)
    return corpus.CorpusEvent(
        event_id=spec.event_id,
        case_id=row.case_id,
        court=row.court,
        kind=spec.kind,
        stage=spec.stage,
        moment=spec.moment,
        title=row.case_name or row.docket_number or row.case_id,
        description=spec.description,
        opened_at=row.relisted_at,
        decision_target=spec.decision_target,
        resolved=False,
    )


def arrival_event_for(
    row: corpus.CorpusRow, open_event_ids: list[str]
) -> corpus.CorpusEvent | None:
    """The cert stage's arrival forecast moment, or ``None``.

    The sal-v2 arrival cohort's event: unlike every other cert trigger this is
    minted by **selection** (the deterministic arrival draw or the arrival
    carve-in), not by a docket signal, so the caller owns the selection
    predicate and this helper owns the guards — a SCOTUS cert-form docket,
    the petition baseline still open on an undecided row (the same
    open-first-moment and decided-row guards as the CVSG mint: an arrival event
    on a decided petition answers nothing), a docketing date to open the event at, and **arrival
    freshness**: no distribution on the docket yet. The selection predicate
    (the deterministic draw) is forever-true of a case id, so without the
    freshness guard an activation-day pass would mint arrival-labelled
    events across the whole pending backlog — cells whose snapshots carry
    relists, filed under the one moment whose value rests on being a
    docketing-time draw.
    """
    if row.court != "scotus" or corpus.is_scotus_application_form(row.docket_number):
        return None
    if row.date_filed is None:
        return None
    if row.distributed_for_conference is not None or row.distribution_count:
        return None
    first = moments.moments_for(Stage.cert)[0]
    if first.event_id not in open_event_ids or appears_decided(row):
        return None
    spec = next(s for s in moments.moments_for(Stage.cert) if s.moment is Moment.arrival)
    return corpus.CorpusEvent(
        event_id=spec.event_id,
        case_id=row.case_id,
        court=row.court,
        kind=spec.kind,
        stage=spec.stage,
        moment=spec.moment,
        title=row.case_name or row.docket_number or row.case_id,
        description=spec.description,
        opened_at=row.date_filed,
        decision_target=spec.decision_target,
        resolved=False,
    )


def briefed_merits_event_for(
    row: MeritsMintRow, open_event_ids: list[str], brief_on_lead: date | None = None
) -> corpus.CorpusEvent | None:
    """The merits stage's **second** forecast moment, or ``None``.

    Takes the structural :class:`MeritsMintRow` rather than the ingestion row,
    because the same rule serves the live poll and the merits-event backfill —
    the reason the protocol exists.

    Once both sides' merits briefs are on the record the case is substantively
    ready to be decided, and the same judgment can be forecast again from a much
    larger evidence base — a median 159 days before it lands, in a sample
    measured before the moment's later readings, which can move that lead in
    either direction (:mod:`fedcourtsai.pipeline.merits_signals`).

    Unlike the grant moment, this cannot be keyed on *this* resolution's
    outcomes: the brief is a docket observation that stays true forever, so the
    trigger re-fires on every poll. That is safe — the upsert is idempotent by
    ``(case_id, event_id)`` and writing identical YAML is a git no-op — but only
    because of the **open-first-moment** guard: without it, a brief on a docket
    whose judgment has already landed would mint a permanently open phantom
    event that nothing could ever resolve.

    A consolidated member's respondent files on the group's lead docket, so its
    own ``merits_brief_filed`` stays empty; ``brief_on_lead`` is that filing's
    date, latched on the stored row (``merits_brief_on_lead``) by the live poll
    after its ingest, so a member's moment mints at the case's next poll after
    the latch. The member's own brief, where it has one, wins.
    """
    briefed_at = row.merits_brief_filed or brief_on_lead
    if briefed_at is None or row.merits_judgment is not None:
        return None
    spec = moments.moments_for(Stage.merits)[1]
    if not corpus.opens_merits_proceeding(row):
        return None
    if MERITS_EVENT_ID not in open_event_ids:
        # The first moment must still be open: it closes at the judgment, so an
        # already-closed one means the case is decided and there is nothing left
        # to forecast.
        return None
    return corpus.CorpusEvent(
        event_id=spec.event_id,
        case_id=row.case_id,
        court=row.court,
        kind=spec.kind,
        stage=spec.stage,
        moment=spec.moment,
        title=row.case_name or row.docket_number or row.case_id,
        description=spec.description,
        opened_at=briefed_at,
        decision_target=spec.decision_target,
        resolved=False,
    )


def argued_merits_event_for(
    row: CorpusRow, open_event_ids: list[str], transcript_at: date | None
) -> corpus.CorpusEvent | None:
    """The merits stage's post-argument forecast moment, or ``None``.

    The argument is the last public step before the opinion: the Justices'
    questions are on the record, and the same judgment can be forecast again
    from them. The trigger is the transcript, not the argued date, because the
    transcript is what the moment adds to a cell's information set. Its argument
    day, ``transcript_at``, is latched on the stored row by the live poll's
    transcript pass (:func:`~fedcourtsai.pipeline.live.fetch_argument_transcripts`)
    rather than read off this poll's payload, which links no transcript, so the
    event mints at the case's next poll after the pass stores it. The trigger
    stays true forever, so it re-fires on every poll behind the briefed
    moment's guards: the row must open a merits proceeding, carry no merits
    judgment, and keep the grant moment open.
    """
    if transcript_at is None or row.merits_judgment is not None:
        return None
    if not corpus.opens_merits_proceeding(row) or MERITS_EVENT_ID not in open_event_ids:
        return None
    spec = next(s for s in moments.moments_for(Stage.merits) if s.moment is Moment.argued)
    return corpus.CorpusEvent(
        event_id=spec.event_id,
        case_id=row.case_id,
        court=row.court,
        kind=spec.kind,
        stage=spec.stage,
        moment=spec.moment,
        title=row.case_name or row.docket_number or row.case_id,
        description=spec.description,
        opened_at=transcript_at,
        decision_target=spec.decision_target,
        resolved=False,
    )


def mint_moment_events(
    corpus_db_path: Path,
    data_root: Path,
    court_id: str,
    docket_id: int,
    row: CorpusRow,
    resolution: Resolution,
    open_event_ids: list[str] | None = None,
) -> list[str]:
    """Record every later forecast moment this poll opens; return their ids.

    The live-poll driver over the mint seams: collect the events this
    resolution and this row open, then write them through
    :func:`persist_moment_events` — the shared write path whose upsert and
    MAX-latched ``resolved`` make a re-detection unable to duplicate an event
    or reopen a merits event a later judgment has closed. ``record_outcomes``
    materializes ``event.yaml`` only beside a
    written outcome, but a cell materializes a ledger event
    definition on first touch only and the merits event is *born at* an
    outcome write:
    the deterministic writers commit straight from this working tree, so this
    is the only seam that can put the open event definition in the git tree it
    ships with (an open ``event.yaml`` with ``resolved=False`` is the same
    shape ``materialize-event`` provisions for the agent cells).
    """
    opens = list(open_event_ids or [])
    stored = _stored_merits_row(corpus_db_path, row, opens)
    minted = [
        event
        for event in (
            merits_event_for(row, resolution),
            briefed_merits_event_for(
                row, opens, None if stored is None else stored.merits_brief_on_lead
            ),
            argued_merits_event_for(
                row, opens, None if stored is None else stored.argument_transcript_at
            ),
            cvsg_event_for(row, opens),
            sg_brief_event_for(row, opens),
            call_for_response_event_for(row, opens),
            relist_event_for(row, opens),
        )
        if event is not None
    ]
    minted.extend(interim_response_events_for(row, opens))
    if not minted:
        return []
    with corpus.connect(corpus_db_path) as conn:
        minted = _without_terminated_merits(conn, row.case_id, minted)
        if not minted:
            return []
        return persist_moment_events(conn, data_root, court_id, docket_id, minted)


def _stored_merits_row(
    corpus_db_path: Path, row: CorpusRow, open_event_ids: list[str]
) -> corpus.CorpusRow | None:
    """The stored corpus row, read only where a merits moment could mint off it.

    The ingestion row is built from the docket payload, which links no
    transcript and, on a consolidated member, carries no respondent brief, so
    the post-argument trigger (``argument_transcript_at``) and a member's
    briefed trigger (``merits_brief_on_lead``) are read off the corpus row the
    live passes latched them on. Read only while the grant moment is open and
    no judgment is recorded, the two conditions without which neither moment
    can mint, so a cert or interim poll opens no extra read.
    """
    if MERITS_EVENT_ID not in open_event_ids or row.merits_judgment is not None:
        return None
    with corpus.connect(corpus_db_path) as conn:
        return corpus.get_row(conn, row.case_id)


def _without_terminated_merits(
    conn: sqlite3.Connection, case_id: str, minted: list[corpus.CorpusEvent]
) -> list[corpus.CorpusEvent]:
    """Drop merits-stage mints on a docket recorded as terminated, if any.

    The mint seams read the **ingestion** row, which by design carries no
    ``merits_terminated``: no channel asserts one, so the column belongs to the
    offline judgment sweep alone and the row this poll just built cannot show
    it. Left unchecked that is a phantom-event source — a merits brief latching
    on a docket whose proceeding ended with no disposition would mint
    ``evt-brief-judgment``, and nothing resolves a merits event on a terminated
    row (detection keys on ``merits_judgment``), so it would stay open forever
    while provisioning refused every cell it earned. The stored row settles it,
    read on the connection this seam already opens and only when a merits mint
    is actually on the table; the interim and cert mints never consult it.

    A row the corpus has not stored yet reads as *no finding*, not as a refusal:
    the column is a sweep product, so its absence is the ordinary state of a
    docket the sweep has never walked, and failing closed there would stop the
    merits event minting on the very grant order that opens it.

    The offline twin of this guard is the merits-event backfill's own
    forward-only population (:mod:`fedcourtsai.merits_event_migration`), so both
    ends of the pipeline refuse the same docket.
    """
    # `==`, not `is`: the event model stores the stage by value, so a member
    # read back off one is a plain string that no enum member is identical to.
    if not any(event.stage == Stage.merits for event in minted):
        return minted
    stored = corpus.get_row(conn, case_id)
    if stored is None or stored.merits_terminated is None:
        return minted
    return [event for event in minted if event.stage != Stage.merits]


def persist_moment_events(
    conn: sqlite3.Connection,
    data_root: Path,
    court_id: str,
    docket_id: int,
    events: list[corpus.CorpusEvent],
) -> list[str]:
    """Write one case's minted moment events to both stores; return their ids.

    The one write path for a minted forecast moment, shared by the live mint
    (:func:`mint_moment_events`) and the corpus-convergence backfill
    (:mod:`fedcourtsai.merits_event_migration`) so both carry one idempotency
    story: the corpus upsert is keyed on ``(case_id, event_id)`` and
    ``resolved`` MAX-latches, so a re-mint can neither duplicate an event nor
    reopen one a later judgment closed — and the ledger ``event.yaml`` is
    written from the **post-upsert** row (its title excepted, below), so the
    committed definition honours the same latch. Corpus first, ledger second:
    the ledger file is derived from the corpus row, so an interruption leaves
    the corpus authoritative and the next run converges the ledger.
    ``events`` must all belong to the case ``(court_id, docket_id)`` names.

    **When each half of an event is owed.** A stage's case-level *baseline* —
    the cert petition's ``evt-petition-disposition``, the interim application's
    ``evt-motion-disposition`` — is derived from a docket's mere existence by
    the ingest projection, so its corpus row lands at discovery and its ledger
    ``event.yaml`` arrives later: at first touch (``materialize-event`` in a
    predict cell) or at resolution (:func:`record_outcomes`). Every other
    declared moment (:func:`fedcourtsai.pipeline.moments.minted_moment_ids`) is
    *minted*, and a mint owes both halves at once — it goes through this
    function, never a bare :func:`fedcourtsai.corpus.upsert_events` (the
    dedupe merge's re-key moves existing rows and creates none). The
    asymmetry is what makes a baseline row without a ledger file ordinary and a
    minted row without one a defect, which is the line
    ``validate-corpus``'s corpus→ledger check draws.

    **A re-mint keeps the committed caption.** A moment mint re-fires on every
    poll that still sees its trigger (the CVSG, SG brief, call-for-response,
    relist, interim response and later merits moments), and each re-fire
    restamps the corpus title from the row's current caption. The ledger ``event.yaml``
    keeps the title it was first written with, so it stays the caption a
    prediction on the moment was made under — the witness the re-docketing
    check (:mod:`fedcourtsai.pipeline.redocket`) reads when the corpus title
    has re-tracked a re-entered number. A committed file the check could not
    read as a witness (:func:`ledger_identities`) is rewritten whole.
    """
    if not events:
        return []
    corpus.upsert_events(conn, events)
    stored_all = {e.event_id: e for e in corpus.events_for_case(conn, events[0].case_id)}
    committed = ledger_identities(data_root, court_id, docket_id, (e.event_id for e in events))
    for event in events:
        stored = stored_all[event.event_id]
        prior = committed.get(event.event_id)
        write_yaml(
            CasePaths(data_root, court_id, docket_id).event(event.event_id).event_file,
            PredictableEvent(
                event_id=stored.event_id,
                case_id=stored.case_id,
                kind=stored.kind,
                stage=stored.stage,
                moment=stored.moment,
                title=prior.title if prior is not None else stored.title,
                description=stored.description,
                docket_entry_id=stored.docket_entry_id,
                opened_at=stored.opened_at,
                decision_target=stored.decision_target,
                resolved=stored.resolved,
            ),
        )
    return [event.event_id for event in events]


def resolve_case(
    corpus_db_path: Path,
    data_root: Path,
    row: CorpusRow,
    court_id: str,
    docket_id: int,
    disposition_basis: Literal["standard", "mootness"] = "standard",
    *,
    order: OrderMarkers = NO_ORDER_MARKERS,
) -> Resolution:
    """Detect and record resolution for one freshly-refreshed case.

    Reads the case's open events from the corpus (:func:`open_events`) along with
    every event's recorded decision stage and resolved flag (which route the
    case-level disposition — see :func:`_cert_disposition_target` — and gate the
    already-attributed no-op), decides
    each (:func:`detect_resolution`), writes the deterministic outcomes and closes
    their corpus events (:func:`record_outcomes`), and returns the full
    :class:`Resolution` so the caller can surface the unrecorded rest.

    A recorded cert grant then mints the case's open merits event
    (:func:`mint_moment_events`) — strictly *after* the outcome attribution, so
    the detection pass that resolves the petition never sees the merits event
    among the open set (the single-open-event and stage-routing logic judge the
    docket as it stood when the grant was detected).

    ``disposition_basis`` and ``order`` are the order-text markers the refresh
    channel computed from the payload it already holds
    (:func:`disposition_basis`, :func:`read_order_markers`) — passed in rather
    than re-read here, so this seam stays payload-free and every channel marks an
    outcome the same way. ``order`` defaults to
    :data:`NO_ORDER_MARKERS`, which is "not assessed" and not "no": a caller with
    no payload records no observation.
    """
    open_event_ids = open_events(corpus_db_path, court_id, docket_id)
    stages: dict[str, Stage | None] = {}
    resolved_event_ids: list[str] = []
    entry_pinned: set[str] = set()
    opened: dict[str, date | None] = {}
    identities: dict[str, EventIdentity] = {}
    if open_event_ids:  # the corpus exists — open_events read from it
        with corpus.connect(corpus_db_path) as conn:
            for event in corpus.events_for_case(conn, ids.case_id(court_id, docket_id)):
                stages[event.event_id] = event.stage
                opened[event.event_id] = event.opened_at
                identities[event.event_id] = EventIdentity(
                    event.title, event.opened_at, _stage_label(event.stage)
                )
                if event.resolved:
                    resolved_event_ids.append(event.event_id)
                if event.docket_entry_id is not None:
                    entry_pinned.add(event.event_id)
    resolution = detect_resolution(
        row,
        court_id,
        docket_id,
        open_event_ids,
        disposition_basis,
        stages=stages,
        resolved_event_ids=resolved_event_ids,
        order=order,
        entry_pinned=entry_pinned,
        opened=opened,
        # Re-docketing is the Supreme Court Clerk's (`pipeline.redocket`); on
        # another court's docket an event's title is not the docket's caption.
        redocketed=(
            redocketed_events(
                row.case_name,
                row.date_filed,
                {eid: identities[eid] for eid in open_event_ids if eid in identities},
                ledger_identities(data_root, court_id, docket_id, open_event_ids),
            )
            if court_id == "scotus"
            else frozenset()
        ),
    )
    record_outcomes(corpus_db_path, data_root, court_id, docket_id, resolution)
    # After the attribution, so the detection pass that resolves the petition
    # never sees the events it opens. `open_event_ids` is the PRE-resolution
    # set, which is what the briefed moment's guard wants: the first merits
    # moment must still have been open when this poll began.
    mint_moment_events(
        corpus_db_path,
        data_root,
        court_id,
        docket_id,
        row,
        resolution,
        open_event_ids=open_event_ids,
    )
    return resolution


#: How far back, by the stage's decision date, the ledger-outcome convergence
#: reaches for an **unpredicted** gap. It is a standing sweep: every live
#: window re-runs it, so a gap opened by any cause is closed within a window of
#: its resolution, and the lookback only has to cover the time until the sweep
#: first sees it. History beyond it is the outcome pass's
#: (:func:`record_lost_outcomes`, dispatched on ``run-repair``), which runs the
#: same detection with no lookback. A gap whose stage carries a committed
#: prediction on the case is exempt: an owed grade does not expire, and a
#: lookback there would drop exactly the late-fixed triage shapes (GVRs,
#: dismissals) — an outcome-correlated exclusion from scoring.
OUTCOME_CONVERGENCE_LOOKBACK_DAYS = 90

#: Cases the convergence **records** per invocation. A bound on one window's
#: ledger writes, not a population estimate: the steady-state population is
#: zero. A declined case does not spend it, so persistently declined gaps
#: starve a recordable one only past the attempt bound below, which they spend.
OUTCOME_CONVERGENCE_MAX_CASES = 25

#: Cases the convergence **attempts** per invocation, recorded or not — the
#: bound on the per-case snapshot reads one window spends. Candidates are
#: attempted newest decision first, so the current Term's gaps come before a
#: backlog of older declines.
OUTCOME_CONVERGENCE_MAX_ATTEMPTS = 100

#: The fixed reason both passes give a gap whose stage carries no decision date.
_UNDATED_REASON = (
    "the corpus records the stage decided with no ledger outcome, but the row carries "
    "no decision date for its stage; no resolved_at can be stamped"
)
#: The fixed reason both passes give a case with no stored snapshot.
_NO_SNAPSHOT_REASON = (
    "the corpus records the stage decided with no ledger outcome, but no stored snapshot "
    "to read the disposition basis and order markers from"
)


@dataclass
class OutcomeConvergence:
    """What one ledger-outcome convergence pass recorded, and what it could not.

    ``recorded`` maps each case id to the event ids whose ``outcome.json`` it
    wrote; ``unrecorded`` carries detection's own triage for a gap it could
    not close, and the sweep's own refusals (no stored snapshot, no decision
    date); ``failed`` maps a case id to the exception type that aborted its
    attempt, isolated to that case; ``deferred`` counts due cases the per-pass
    bounds left for the next window.
    """

    recorded: dict[str, list[str]] = field(default_factory=dict)
    unrecorded: list[UnrecordedOutcome] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    deferred: int = 0


def _stage_decided(row: corpus.CorpusRow, stage: Stage) -> date | None:
    """When the row records ``stage``'s question decided, or ``None``.

    Per stage rather than the row's newest date, because a granted petition's
    two decisions are months apart: keyed on the merits judgment, a petition
    ingested long after its grant would read as freshly decided and have its
    cert outcome written as though the window had just seen it.
    """
    return row.merits_decided if stage is Stage.merits else corpus.resolution_date(row)


def _stage_shows_decided(row: corpus.CorpusRow, stage: Stage) -> bool:
    """Whether the row records ``stage``'s question decided, dated or not.

    The open-event arm of the gap read: an open declared moment is a gap only
    once its stage's question is decided on the row — a parsed merits judgment
    for the merits stage, a disposition or a decision date for the others
    (:func:`fedcourtsai.corpus.stage_shows_decided`).
    """
    return corpus.stage_shows_decided(row, stage)


def _predicted_stages(
    data_root: Path, docket_id: int, events: list[corpus.CorpusEvent]
) -> set[str]:
    """The stages (by value) at which the ledger holds a committed prediction on this case."""
    case = CasePaths(data_root, "scotus", docket_id)
    if not case.base.exists():
        return set()
    return {
        str(event.stage)
        for event in events
        if event.stage is not None
        and any(case.event(event.event_id).predictions_dir.glob("*/*/prediction.json"))
    }


def _sweep_unrecorded(
    row: corpus.CorpusRow, event_ids: list[str], reason: str
) -> list[UnrecordedOutcome]:
    """The sweep's own refusals, in detection's triage shape (fixed-vocabulary reasons)."""
    docket_id = int(row.case_id.rsplit("/", 1)[-1])
    return [
        UnrecordedOutcome(
            case_id=row.case_id,
            court_id="scotus",
            docket_id=docket_id,
            event_id=event_id,
            disposition=row.disposition,
            date_decided=row.date_decided,
            reason=reason,
        )
        for event_id in event_ids
    ]


@dataclass(frozen=True)
class _DueCase:
    row: corpus.CorpusRow
    gap_ids: list[str]
    decided: date
    #: The gap ids the corpus already records resolved (the rest are open).
    closed_ids: frozenset[str] = frozenset()


@dataclass(frozen=True)
class _UndatedGap:
    row: corpus.CorpusRow
    event_ids: list[str]
    closed_ids: frozenset[str]


def _gap_events(
    conn: sqlite3.Connection, data_root: Path
) -> dict[str, list[tuple[corpus.CorpusEvent, Stage]]]:
    """Every declared moment on a selected row whose ledger pair is incomplete, by case.

    Resolved or open alike: a resolved one is a closure with no ground truth
    beside it, and an open one is checked against its row by the caller
    (:func:`_stage_shows_decided`). Incomplete means no ``outcome.json``, or no
    ``event.yaml`` beside it, so a write interrupted between the two is
    finished on the next pass rather than published as an orphan forever.
    """
    gaps: dict[str, list[tuple[corpus.CorpusEvent, Stage]]] = {}
    for event in corpus.events_on_selected_rows(conn, court="scotus"):
        spec = moments.spec_for(event.event_id)
        if spec is None:
            continue
        docket_id = int(event.case_id.rsplit("/", 1)[-1])
        paths = CasePaths(data_root, "scotus", docket_id).event(event.event_id)
        if paths.outcome.exists() and paths.event_file.exists():
            continue
        gaps.setdefault(event.case_id, []).append((event, spec.stage))
    return gaps


def _closed_by_termination(event: corpus.CorpusEvent, row: corpus.CorpusRow) -> bool:
    """Whether a merits moment is closed because its proceeding ended undecided.

    The merits backfill closes an open merits moment on a terminated row
    without an outcome (``merits-terminated``). It is no gap while the row
    stays terminated: there is no decision to attribute and no date to window
    it by, and filing it with the undated residue would overwrite its reason.
    Once a judgment parses on the row, the termination is cleared and the
    moment is an ordinary dated gap again, recorded over the mark. A row
    re-read as the bare mandate notation (a decided docket) is a gap again
    too, as the backfill would have left it open.
    """
    return (
        event.resolved_without_outcome_reason == corpus.NO_OUTCOME_MERITS_TERMINATED
        and row.merits_terminated is not None
        and row.merits_terminated != MeritsTermination.judgment_issued.value
        and row.merits_judgment is None
    )


def _due_cases(
    conn: sqlite3.Connection,
    data_root: Path,
    floor: date | None,
    *,
    undated_out: list[_UndatedGap],
) -> list[_DueCase]:
    """The cases carrying an outcome gap, newest decision first.

    A gap is a declared moment on a salience-selected, in-scope SCOTUS row
    whose stage the row records decided, with no complete ledger pair: either
    the corpus records it resolved (a closure with no ground truth), or it is
    still open (detection declined it on the poll that saw the decision, and
    re-extraction never closes it). A merits moment the backfill closed on a
    terminated row is no gap (:func:`_closed_by_termination`). It is due when
    its stage was decided on or after ``floor``, or at any age when the case
    holds a committed prediction at that stage; ``floor=None`` takes every gap
    at any age. A gap whose stage the row carries no decision date for is
    appended to ``undated_out`` rather than dropped: there is no date to
    window it by and none for ``resolved_at``, so it cannot be recorded, but
    it must not vanish either.
    """
    due: list[_DueCase] = []
    for case_id, gap_events in _gap_events(conn, data_root).items():
        row = corpus.get_row(conn, case_id)
        if row is None:
            continue
        docket_id = int(case_id.rsplit("/", 1)[-1])
        predicted: set[str] | None = None
        picked: list[str] = []
        closed: set[str] = set()
        newest: date | None = None
        undated: list[str] = []
        for event, stage in gap_events:
            if (not event.resolved and not _stage_shows_decided(row, stage)) or (
                _closed_by_termination(event, row)
            ):
                # An open moment of an undecided stage is simply pending; one
                # closed by its termination has nothing decided to record.
                continue
            decided = _stage_decided(row, stage)
            if decided is None:
                undated.append(event.event_id)
                if event.resolved:
                    closed.add(event.event_id)
                continue
            if floor is not None and decided < floor:
                if predicted is None:
                    predicted = _predicted_stages(
                        data_root, docket_id, corpus.events_for_case(conn, case_id)
                    )
                if stage.value not in predicted:
                    continue
            picked.append(event.event_id)
            if event.resolved:
                closed.add(event.event_id)
            newest = decided if newest is None or decided > newest else newest
        if undated:
            undated_out.append(_UndatedGap(row, undated, frozenset(closed.intersection(undated))))
        if picked and newest is not None:
            due.append(_DueCase(row, picked, newest, frozenset(closed.intersection(picked))))
    # Newest decision first, then case id for determinism.
    due.sort(key=lambda d: (-d.decided.toordinal(), d.row.case_id))
    return due


@dataclass(frozen=True)
class _CasePlan:
    """What detection decides for one due case, before anything is written."""

    resolution: Resolution
    #: The corpus events of the case as read when the plan was made.
    events: list[corpus.CorpusEvent]
    #: ``True`` when the case has no stored snapshot, so nothing was detected.
    no_snapshot: bool = False


def _plan_case(
    corpus_db_path: Path, data_root: Path, due: _DueCase, *, apply: bool = True
) -> _CasePlan:
    """Re-run detection for one due case, writing nothing.

    The gap's moments are counted as claimants beside the case's open events,
    and the disposition basis and order markers are read from the case's
    **latest** stored snapshot. Entry-pinned events are never claimants, and an
    outcome is attributed only to a moment that opened on or before its
    ``resolved_at`` and whose caption names the petition the docket now does.
    """
    row, gap_ids = due.row, due.gap_ids
    docket_id = int(row.case_id.rsplit("/", 1)[-1])
    with corpus.connect_maintenance(corpus_db_path, apply=apply) as conn:
        events = corpus.events_for_case(conn, row.case_id)
        snapshot = corpus.latest_snapshot(conn, row.case_id)
    if snapshot is None:
        # The basis and the order markers are read from order text; without it
        # a mootness disposition would record as "standard" and land in the
        # ranked strata. Declined, and retried once a snapshot is stored.
        return _CasePlan(Resolution(), events, no_snapshot=True)
    payload = snapshot[1]
    open_ids = [e.event_id for e in events if not e.resolved]
    claimants = open_ids + [eid for eid in gap_ids if eid not in open_ids]
    resolution = detect_resolution(
        row,
        "scotus",
        docket_id,
        claimants,
        disposition_basis(payload),
        stages={e.event_id: e.stage for e in events},
        resolved_event_ids=[e.event_id for e in events if e.resolved and e.event_id not in gap_ids],
        order=read_order_markers(
            payload, disposition=row.disposition, date_cert_granted=row.date_cert_granted
        ),
        entry_pinned={e.event_id for e in events if e.docket_entry_id is not None},
        opened={e.event_id: e.opened_at for e in events},
        redocketed=redocketed_events(
            row.case_name,
            row.date_filed,
            {
                e.event_id: EventIdentity(e.title, e.opened_at, _stage_label(e.stage))
                for e in events
                if e.event_id in claimants
            },
            ledger_identities(data_root, "scotus", docket_id, claimants),
        ),
    )
    return _CasePlan(resolution, events)


#: Why a recorded grant mints no merits event: the merits case is already
#: decided (a latched judgment), recorded terminated, past the stale-grant
#: bound, or outside predict scope. ``minted-pending`` is the one verdict that
#: mints.
MeritsMintVerdict = Literal[
    "minted-pending", "judgment-latched", "terminated", "stale", "out-of-scope"
]


def _merits_mint_verdict(
    row: corpus.CorpusRow, plan: _CasePlan, today: date
) -> tuple[MeritsMintVerdict, corpus.CorpusEvent] | None:
    """Whether a plan's recorded grant mints the merits event, and why not if not.

    ``None`` when the plan records no merits-opening grant, or the case already
    carries a merits event (the upsert would rewrite its title and description
    under whatever predictions it holds). Otherwise the merits event is minted
    only when its case is still **pending and forecastable**
    (:func:`fedcourtsai.store.merits_event_forecastable`): a grant recorded
    long after it issued may sit on a case whose judgment has latched, whose
    proceeding ended, or whose grant is stale, and an open merits event there
    would either resolve at once or never — so the grant outcome is recorded
    and the merits event is not minted.
    """
    merits = merits_event_for(row, plan.resolution)
    if merits is None or any(e.event_id == MERITS_EVENT_ID for e in plan.events):
        return None
    if row.merits_judgment is not None:
        return "judgment-latched", merits
    if row.merits_terminated is not None:
        return "terminated", merits
    if corpus.is_stale_unparsed_grant(row, today=today):
        return "stale", merits
    if not merits_event_forecastable(merits, row, today):
        return "out-of-scope", merits
    return "minted-pending", merits


def _write_plan(
    corpus_db_path: Path,
    data_root: Path,
    row: corpus.CorpusRow,
    plan: _CasePlan,
    today: date,
) -> tuple[list[str], bool]:
    """Record one plan's outcomes; return the ids written and whether a merits event was minted."""
    docket_id = int(row.case_id.rsplit("/", 1)[-1])
    written = record_outcomes(corpus_db_path, data_root, "scotus", docket_id, plan.resolution)
    minted = False
    if written:
        # A recorded grant is the birth of the merits event, exactly as on the
        # poll (:func:`resolve_case`), when its case is still pending. Only the
        # grant mint: the later-moment mints key on the open-first-moment
        # guard, which the gap's own closed baseline already answers.
        verdict = _merits_mint_verdict(row, plan, today)
        if verdict is not None and verdict[0] == "minted-pending":
            with corpus.connect(corpus_db_path) as conn:
                kept = _without_terminated_merits(conn, row.case_id, [verdict[1]])
                minted = bool(persist_moment_events(conn, data_root, "scotus", docket_id, kept))
    return written, minted


def _converge_case(
    corpus_db_path: Path,
    data_root: Path,
    due: _DueCase,
    result: OutcomeConvergence,
    today: date,
) -> None:
    """Re-run detection for one due case and record what it attributes."""
    plan = _plan_case(corpus_db_path, data_root, due)
    if plan.no_snapshot:
        result.unrecorded.extend(_sweep_unrecorded(due.row, due.gap_ids, _NO_SNAPSHOT_REASON))
        return
    written, _ = _write_plan(corpus_db_path, data_root, due.row, plan, today)
    if written:
        result.recorded[due.row.case_id] = written
    result.unrecorded.extend(plan.resolution.unrecorded)


def converge_ledger_outcomes(
    corpus_db_path: Path,
    data_root: Path,
    *,
    today: date,
    lookback_days: int = OUTCOME_CONVERGENCE_LOOKBACK_DAYS,
    max_cases: int = OUTCOME_CONVERGENCE_MAX_CASES,
    max_attempts: int = OUTCOME_CONVERGENCE_MAX_ATTEMPTS,
) -> OutcomeConvergence:
    """Record the ledger outcome of every selected moment decided without one.

    The corpus ``resolved`` flag and the ledger ``outcome.json`` move together:
    :func:`record_outcomes` is the only writer that closes a declared moment.
    So a decided moment with no outcome is either one the poll's detection
    declined — still open, and :func:`resolve_case` never sees it again,
    because the poll rotations skip a decided row — or a corpus closure with
    no outcome beside it (a first mint on an already-decided row, or a closure
    the corpus otherwise holds unexplained). Evaluate can never grade such an
    event, and a sibling moment still open beside it stays owed.

    This pass closes that gap from the other side. Over every **declared
    moment** (:func:`fedcourtsai.pipeline.moments.spec_for`) on a
    **salience-selected**, in-scope SCOTUS row whose stage the row records
    decided but whose ledger pair is incomplete (:func:`_due_cases`) — decided
    within ``lookback_days`` of ``today`` (:func:`_stage_decided`, inclusive),
    or at any age where the case holds a prediction at that stage — it re-runs
    :func:`detect_resolution` with those events counted as claimants beside the
    case's open ones, and records what detection attributes through
    :func:`record_outcomes`: the same rule, the same writer, the same
    ``event.yaml`` materialization. Open sibling moments of the same stage
    resolve in the same call from the same disposition, and a recorded cert
    grant mints the merits event as the poll does — when its merits case is
    still pending and forecastable (:func:`_merits_mint_verdict`). The disposition basis and
    order markers are read from the case's **latest** stored snapshot rather
    than the payload the resolving poll held, so they can differ from what that
    poll would have written where later entries change the reading. A case with
    no stored snapshot is declined, never recorded on a guessed ``standard``
    basis. Entry-pinned events are never claimants, and a moment that opened
    after the decision never receives it.

    What detection still declines is returned as ``unrecorded`` with its own
    reason and retried on the next pass. An exception on one case is isolated
    to it (``failed``) and the rest of the pass continues.

    Idempotent: a recorded event carries its ``outcome.json``, so the next pass
    finds no gap. Bounded per call by ``max_cases`` recorded cases and
    ``max_attempts`` attempted ones, newest decision first.
    """
    result = OutcomeConvergence()
    if not corpus_db_path.exists():
        return result
    floor = date.fromordinal(today.toordinal() - lookback_days)
    undated: list[_UndatedGap] = []
    # The writable connection, as everywhere a writer lane reads the blob it is
    # about to mutate: a read-only connection may resolve to the remote backend,
    # which lags this window's own writes.
    with corpus.connect(corpus_db_path) as conn:
        due = _due_cases(conn, data_root, floor, undated_out=undated)
    for gap in undated:
        result.unrecorded.extend(_sweep_unrecorded(gap.row, gap.event_ids, _UNDATED_REASON))
    attempted = 0
    for case in due:
        if len(result.recorded) >= max_cases or attempted >= max_attempts:
            break
        attempted += 1
        try:
            _converge_case(corpus_db_path, data_root, case, result, today)
        except Exception as exc:  # one case's failure must not end the pass
            result.failed[case.row.case_id] = type(exc).__name__
    result.deferred = len(due) - attempted
    return result


# --- the outcome pass: every lost outcome, no lookback ---------------------------


@dataclass
class LostOutcomePass:
    """What the outcome pass recorded (or would record), and the residue it marks.

    ``recorded`` maps each case id to the event ids whose ``outcome.json`` the
    pass writes; ``merits_minted`` lists the cases whose recorded grant mints
    the merits event, and ``merits_not_minted`` maps each case whose recorded
    grant mints none to the :data:`MeritsMintVerdict` saying why. ``residue``
    maps a case id to ``{event_id: reason}`` for every corpus-resolved gap
    the pass cannot attribute, each reason from
    :data:`fedcourtsai.corpus.NO_OUTCOME_REASONS`; an apply marks them
    ``resolved_without_outcome``. ``open_declined`` lists the open gaps
    detection still declines, which stay open and are only reported, and
    ``open_declined_reasons`` gives each one the vocabulary word its decline
    would carry were it closed.
    ``held_predicted`` lists cases left to the live convergence because a gap's
    stage carries a committed prediction (that lane routes the grade to
    evaluate; this one has no evaluate queue). ``failed`` maps a case id to the
    exception type that aborted its attempt. ``recorded_by_disposition`` and
    ``residue_by_disposition`` count gap **events** by the row's disposition
    label (``none`` when unset); ``refused`` is set when an apply's planned
    case writes exceed its bound, and then nothing was written.
    """

    recorded: dict[str, list[str]] = field(default_factory=dict)
    merits_minted: list[str] = field(default_factory=list)
    merits_not_minted: dict[str, str] = field(default_factory=dict)
    residue: dict[str, dict[str, str]] = field(default_factory=dict)
    open_declined: dict[str, list[str]] = field(default_factory=dict)
    open_declined_reasons: dict[str, dict[str, str]] = field(default_factory=dict)
    held_predicted: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    recorded_by_disposition: dict[str, int] = field(default_factory=dict)
    residue_by_disposition: dict[str, int] = field(default_factory=dict)
    population: int = 0
    applied: bool = False
    refused: bool = False

    @property
    def cases_written(self) -> int:
        """Cases an apply writes: one with an outcome recorded or a residue mark."""
        return len(set(self.recorded) | set(self.residue))


def _residue_reason(reason: str) -> str:
    """The no-outcome vocabulary word for one triage reason."""
    if reason == OPENED_AFTER_DECISION_REASON:
        return "opened-after-decision"
    if reason == REDOCKETED_REASON:
        return "redocketed"
    return "declined"


def _label(row: corpus.CorpusRow) -> str:
    return str(row.disposition) if row.disposition is not None else "none"


def record_lost_outcomes(
    corpus_db_path: Path,
    data_root: Path,
    *,
    apply: bool = False,
    max_cases: int | None = None,
    today: date | None = None,
) -> LostOutcomePass:
    """Record every lost outcome on the selected rows, and mark what stays unattributable.

    The maintainer-run, no-lookback twin of :func:`converge_ledger_outcomes`,
    dispatched as ``run-repair``'s ``lost-outcomes`` pass. The population is the
    same gap read (:func:`_due_cases`) with no decision-date floor: every
    declared moment on a salience-selected, in-scope SCOTUS row whose stage the
    row records decided and whose ledger pair is incomplete. Each case goes
    through the same detection (:func:`_plan_case`) and the same writer
    (:func:`record_outcomes`, plus the merits mint a recorded grant implies
    where the merits case is still pending and forecastable — a grant recorded
    on a case whose judgment has latched, whose proceeding ended or whose grant
    is stale is recorded with no merits event, and reported), so what lands
    is exactly what the live convergence would have written had it reached
    the gap.

    What it cannot attribute is the residue, and only the **corpus-resolved**
    part of it is written: an apply marks each such moment
    ``resolved_without_outcome`` with its reason (no stored snapshot, no
    decision date, opened after the decision, or declined by detection), so it
    stays closed and visible. An open gap detection declines stays open — this
    pass closes nothing that was open — and is reported in ``open_declined``.
    A case whose gap stage carries a committed prediction is held back
    (``held_predicted``), on the undated arm as on the dated one: the live
    convergence reaches it at any age and routes the grade to evaluate. A
    moment already carrying a complete ledger pair is not in the population,
    so outcomes already recorded are never rewritten.

    Dry-run by default: detection runs and nothing is written. ``apply``
    requires ``max_cases`` and refuses, writing nothing, when the planned case
    writes exceed it — the number applied is the one read off the dry run.
    Idempotent: a recorded moment leaves the population, and a marked one is
    re-planned to the same mark (or recorded, if its row now attributes).
    """
    if apply and max_cases is None:
        raise ValueError("record_lost_outcomes: apply requires max_cases")
    result = LostOutcomePass(applied=apply)
    if not corpus_db_path.exists():
        return result
    day = today if today is not None else date.today()
    undated: list[_UndatedGap] = []
    with corpus.connect_maintenance(corpus_db_path, apply=apply) as conn:
        due = _due_cases(conn, data_root, None, undated_out=undated)
    result.population = sum(len(d.gap_ids) for d in due) + sum(len(g.event_ids) for g in undated)

    plans = _plan_all(corpus_db_path, data_root, result, due, undated, day, apply=apply)

    if not apply:
        return result
    assert max_cases is not None
    if result.cases_written > max_cases:
        result.refused = True
        return result
    for case_id in sorted(set(plans) | set(result.residue)):
        try:
            _apply_lost_case(corpus_db_path, data_root, result, case_id, plans.get(case_id), day)
        except Exception as exc:  # one case's failure must not end the pass
            result.failed[case_id] = type(exc).__name__
    return result


def _plan_all(
    corpus_db_path: Path,
    data_root: Path,
    result: LostOutcomePass,
    due: list[_DueCase],
    undated: list[_UndatedGap],
    day: date,
    *,
    apply: bool,
) -> dict[str, tuple[_DueCase, _CasePlan]]:
    """Plan every due case and file the classification on ``result``; return the plans."""
    # The undated arm is screened first, so a case held on it is held whole:
    # a held case writes nothing on either arm.
    held: set[str] = set()
    for gap in undated:
        try:
            if _gap_stage_predicted(corpus_db_path, data_root, gap.row, gap.event_ids, apply=apply):
                held.add(gap.row.case_id)
        except Exception as exc:  # one case's failure must not end the pass
            result.failed[gap.row.case_id] = type(exc).__name__
    plans: dict[str, tuple[_DueCase, _CasePlan]] = {}
    for case in due:
        if case.row.case_id in held or case.row.case_id in result.failed:
            continue
        try:
            plan = _plan_unless_predicted(corpus_db_path, data_root, case, apply=apply)
        except Exception as exc:  # one case's failure must not end the pass
            result.failed[case.row.case_id] = type(exc).__name__
            continue
        if plan is None:
            held.add(case.row.case_id)
            continue
        plans[case.row.case_id] = (case, plan)
        _classify_plan(result, case, plan, day)
    result.held_predicted = sorted(held)
    for gap in undated:
        if gap.row.case_id not in held and gap.row.case_id not in result.failed:
            _classify_undated(result, gap)
    return plans


def _gap_stage_predicted(
    corpus_db_path: Path,
    data_root: Path,
    row: corpus.CorpusRow,
    gap_ids: list[str],
    *,
    apply: bool,
) -> bool:
    """Whether any gap's stage carries a committed prediction on the case."""
    docket_id = int(row.case_id.rsplit("/", 1)[-1])
    with corpus.connect_maintenance(corpus_db_path, apply=apply) as conn:
        events = corpus.events_for_case(conn, row.case_id)
    gap_stages = {str(e.stage) for e in events if e.event_id in gap_ids and e.stage is not None}
    return bool(gap_stages & _predicted_stages(data_root, docket_id, events))


def _plan_unless_predicted(
    corpus_db_path: Path, data_root: Path, case: _DueCase, *, apply: bool
) -> _CasePlan | None:
    """Plan one case, or ``None`` when a gap's stage carries a committed prediction."""
    if _gap_stage_predicted(corpus_db_path, data_root, case.row, case.gap_ids, apply=apply):
        return None
    return _plan_case(corpus_db_path, data_root, case, apply=apply)


def _bump(counts: dict[str, int], label: str, by: int) -> None:
    if by:
        counts[label] = counts.get(label, 0) + by


def _classify_plan(result: LostOutcomePass, case: _DueCase, plan: _CasePlan, today: date) -> None:
    """File one planned case's outcomes, residue and open declines on ``result``."""
    case_id, label = case.row.case_id, _label(case.row)
    outcomes = plan.resolution.outcomes
    if plan.no_snapshot:
        reasons = dict.fromkeys(case.gap_ids, "no-snapshot")
    else:
        reasons = {
            u.event_id: _residue_reason(u.reason)
            for u in plan.resolution.unrecorded
            if u.event_id in case.gap_ids
        }
        for event_id in case.gap_ids:
            if event_id not in outcomes:
                reasons.setdefault(event_id, "declined")
    if outcomes:
        result.recorded[case_id] = sorted(outcomes)
        _bump(result.recorded_by_disposition, label, sum(eid in outcomes for eid in case.gap_ids))
        verdict = _merits_mint_verdict(case.row, plan, today)
        if verdict is not None and verdict[0] == "minted-pending":
            result.merits_minted.append(case_id)
        elif verdict is not None:
            result.merits_not_minted[case_id] = verdict[0]
    closed = {eid: why for eid, why in reasons.items() if eid in case.closed_ids}
    if closed:
        result.residue[case_id] = closed
        _bump(result.residue_by_disposition, label, len(closed))
    still_open = sorted(eid for eid in reasons if eid not in case.closed_ids)
    if still_open:
        result.open_declined[case_id] = still_open
        result.open_declined_reasons[case_id] = {eid: reasons[eid] for eid in still_open}


def _classify_undated(result: LostOutcomePass, gap: _UndatedGap) -> None:
    """File one case's undated gaps: the closed ones are residue, the open ones reported."""
    case_id = gap.row.case_id
    if gap.closed_ids:
        result.residue.setdefault(case_id, {}).update(
            dict.fromkeys(sorted(gap.closed_ids), "undated")
        )
        _bump(result.residue_by_disposition, _label(gap.row), len(gap.closed_ids))
    still_open = sorted(set(gap.event_ids) - gap.closed_ids)
    if still_open:
        result.open_declined.setdefault(case_id, []).extend(still_open)
        result.open_declined_reasons.setdefault(case_id, {}).update(
            dict.fromkeys(still_open, "undated")
        )


def _apply_lost_case(
    corpus_db_path: Path,
    data_root: Path,
    result: LostOutcomePass,
    case_id: str,
    planned: tuple[_DueCase, _CasePlan] | None,
    today: date,
) -> None:
    """Write one case's recorded outcomes, then its residue marks."""
    if planned is not None and case_id in result.recorded:
        case, plan = planned
        _write_plan(corpus_db_path, data_root, case.row, plan, today)
    marks = result.residue.get(case_id, {})
    if marks:
        with corpus.connect(corpus_db_path) as conn:
            for event_id, reason in sorted(marks.items()):
                corpus.mark_resolved_without_outcome(conn, case_id, event_id, reason)
