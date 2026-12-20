"""The unified raw-fact corpus.

All *raw facts* — dockets, dated snapshots, judges, case metadata and tracking
state, and event definitions — live in one packed, queryable store, written
**identically** by every ingestion channel (the CourtListener REST API and the
supremecourt.gov live + historical channels) through this one ingestion seam.
The packed store is a single **SQLite**
database (``corpus/corpus.db``): the data blob lives in the S3 corpus remote
(content-addressed, add-only — see :mod:`fedcourtsai.corpus_remote`) and only
the small ``corpus.db.ref`` pointer is committed to git.

SQLite was chosen over Parquet shards because the corpus is a single artifact
(one pointer, not a sharded tree), it is queryable with plain SQL for
retrieval (filter by court / judges / topic / citation), and it needs no extra
runtime dependency. The *format* is internal; the stable contract the ledger
relies on is this row schema — its identifiers and ``Disposition`` vocabulary,
shared with :mod:`fedcourtsai.schemas`.

Each row is a normalized, **labeled** record: it carries the realized
``disposition`` so the corpus doubles as a back-testing set (replay a predictor
against resolved events, score against the known label) and a retrieval source
(pull a handful of relevant priors at prediction time).
"""

from __future__ import annotations

import atexit
import json
import logging
import re
import shutil
import sqlite3
import tempfile
import threading
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# `CorpusBackend` is defined in `config` because this module imports that one,
# and re-exported here because `corpus.CorpusBackend` is where every caller
# reaches for it. One definition, so the setting, the annotations, and the CLI
# help cannot drift apart. The `as` spelling is mypy's explicit re-export under
# --strict; ruff reads it as a redundant alias, which is exactly what it is.
from .config import CorpusBackend as CorpusBackend  # noqa: PLC0414
from .config import get_settings
from .corpus_ranged import (
    IndexPointer,
    RangedBackendError,
    connect_ranged,
    find_pointer,
    parse_pointer_override,
    read_index_pointer,
)
from .pipeline.interim_signals import ApplicationKind
from .schemas import (
    GRANTED_DISPOSITIONS,
    MERITS_PROCEEDING_DISPOSITIONS,
    ConferenceStep,
    Disposition,
    EventKind,
    Judgment,
    MeritsTermination,
    Moment,
    Stage,
)
from .supremecourt import (
    IFP_SERIAL_BASE,
    LIVE_DOCKET_ID_BASE,
    ArgumentSitting,
    parse_scotus_application_number,
    parse_scotus_docket_number,
)

logger = logging.getLogger(__name__)

CORPUS_DB_FILENAME = "corpus.db"

# The corpus file's physical layout is a contract with ranged remote reads
# (read-only SQLite over HTTP range requests against the immutable blob on the
# corpus remote): 64 KB pages keep a B-tree descent to a handful of round trips
# (SQLite's maximum page size), and the file must not be in WAL mode at rest —
# a WAL reader needs the `-wal` sidecar, which never ships with the blob.
# `connect` creates databases with this layout, `ensure_ranged_layout` migrates
# a pre-existing file, and `check_ranged_layout` is the offline drift check
# `fedcourts corpus-status` enforces.
RANGED_PAGE_SIZE = 65536

# SQLite database header: the page size is the big-endian 16-bit word at offset
# 16, where the value 1 encodes 65536; the bytes at offsets 18/19 are the
# file-format write/read versions, 2 meaning WAL.
_HEADER_LEN = 20
_WAL_FORMAT_VERSION = 2


def corpus_db_path(corpus_root: Path) -> Path:
    """Location of the packed corpus database within ``corpus_root``."""
    return corpus_root / CORPUS_DB_FILENAME


def _file_layout(db_path: Path) -> tuple[int, bool] | None:
    """``(page_size, is_wal)`` from the SQLite file header, ``None`` if absent/empty."""
    if not db_path.is_file():
        return None
    with db_path.open("rb") as fh:
        header = fh.read(_HEADER_LEN)
    if len(header) < _HEADER_LEN:
        return None
    raw = int.from_bytes(header[16:18], "big")
    page_size = 65536 if raw == 1 else raw
    is_wal = _WAL_FORMAT_VERSION in (header[18], header[19])
    return page_size, is_wal


def check_ranged_layout(db_path: Path) -> list[str]:
    """Layout problems that would break ranged remote reads; empty when fine.

    Reads only the file header, so it is offline-safe and graceful before a
    corpus pull — an absent or empty file is not a problem, there is simply
    nothing to check yet.
    """
    layout = _file_layout(db_path)
    if layout is None:
        return []
    page_size, is_wal = layout
    problems: list[str] = []
    if page_size != RANGED_PAGE_SIZE:
        problems.append(
            f"{db_path}: page size {page_size} (ranged reads require {RANGED_PAGE_SIZE}; "
            "a corpus writer run migrates it)"
        )
    if is_wal:
        problems.append(
            f"{db_path}: WAL journal mode (the corpus must be non-WAL at rest; "
            "a corpus writer run migrates it)"
        )
    return problems


def ensure_ranged_layout(db_path: Path) -> bool:
    """Rebuild ``db_path`` to the ranged-read layout if it drifted; True if rebuilt.

    The migration for a file created under different settings: reset WAL to a
    rollback journal, set the 64 KB page size, and ``VACUUM`` so every page is
    rewritten at the new size. The corpus writers call this before their
    push, so a migration runs inside the job that already holds the
    ``corpus-write`` lock and the rebuilt file is what gets pushed. When the
    layout is already right this is a header read and a no-op.
    """
    if not check_ranged_layout(db_path):
        return False
    conn = sqlite3.connect(db_path)
    try:
        # Page-size changes need a VACUUM and cannot happen in WAL mode, so the
        # order matters: leave WAL first, set the size, then rebuild.
        conn.execute("PRAGMA journal_mode = DELETE")
        conn.execute(f"PRAGMA page_size = {RANGED_PAGE_SIZE}")
        conn.execute("VACUUM")
    finally:
        conn.close()
    return True


class HotJournalError(RuntimeError):
    """A rollback journal still sits beside the corpus file after settling it."""


def settle_hot_journal(db_path: Path) -> bool:
    """Roll back a hot journal beside ``db_path``; True if there was one to settle.

    A writer killed mid-transaction leaves its rollback journal
    (``corpus.db-journal``) beside a database file that may hold half-written
    pages, and only SQLite reading the file through a writable connection
    replays it. The push digests the file without opening it, so without this
    a killed writer's torn file is what would be published. Opening the file
    read-write and reading the schema lets SQLite roll the journal back and
    delete it.

    The connection is ``mode=rw`` on purpose: never ``rwc``, which would create
    an empty database where there is none, and never ``ro``, which cannot roll
    a journal back. A journal still present afterwards (one SQLite does not
    consider hot, or a rollback that could not complete) raises
    :class:`HotJournalError`: the file's consistency is then unknown, so the
    caller must refuse to publish it. An absent database is a no-op.
    """
    journal = db_path.with_name(db_path.name + "-journal")
    if not db_path.is_file() or not journal.exists():
        return False
    try:
        conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=rw", uri=True)
        try:
            conn.execute("SELECT count(*) FROM sqlite_master").fetchone()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise HotJournalError(
            f"could not open {db_path} read-write to roll back {journal}: {exc}"
        ) from exc
    if journal.exists():
        raise HotJournalError(
            f"{journal} is still present after opening {db_path} read-write; the file may "
            "hold a half-written transaction, so it must not be published"
        )
    return True


class PanelMember(BaseModel):
    """One judge on a decided case's panel, resolved against the people directory.

    The flat ``judges`` name list drives retrieval overlap; this carries the
    structured detail a name string cannot — the authoritative ``name`` and the
    judge's ``seniority`` (active / senior / chief / …) at decision time — for
    the sibling people-db bulk file the staged join resolves the cluster panel
    against. ``seniority`` is ``None`` when the directory does not record it.
    """

    model_config = ConfigDict(extra="forbid")

    name: str
    seniority: str | None = None


class CounselRole(StrEnum):
    """Which side of the caption a counsel entry sits on."""

    petitioner = "petitioner"
    respondent = "respondent"
    other = "other"


class CounselEntry(BaseModel):
    """One party/attorney pairing on a SCOTUS docket, with the side it appears for.

    Stands to the flat ``parties`` / ``attorneys`` lists as ``panel`` stands to
    ``judges``: the flat lists drive retrieval overlap, this carries the structure
    a name string cannot. The side is the part that matters and the part the flat
    lists destroy — "the Solicitor General is on this docket" is nearly
    uninformative, because the SG appears as counsel for the *respondent* on a
    large share of criminal petitions, opposing cert. "The United States is the
    petitioner" is a different fact entirely, and only the role separates them.

    The role also separates a stable fact from a moving one, which the flat lists
    silently mix. ``petitioner`` and ``respondent`` blocks are set when the petition
    is docketed and do not move as the docket progresses — unlike
    ``distribution_count`` and ``cvsg_date``, they are **arrival-time**, which is
    what makes them usable in a prospective score. ``other`` is the opposite: it
    accumulates amici over the docket's life and overwhelmingly *after* a grant (a
    merits case carries dozens where a denied petition carries none), so it is as
    outcome-correlated as a relist count and must never be read as arrival-time.
    Counting ``other`` on a decided docket is a grant oracle.

    Empty off the SCOTUS live/historical channel: the CourtListener REST path
    reports no role, exactly as it reports no ``seniority``.
    """

    model_config = ConfigDict(extra="forbid")

    party: str
    attorney: str | None = None
    role: CounselRole = CounselRole.other
    counsel_of_record: bool = False


class CorpusRow(BaseModel):
    """One normalized, labeled raw-fact record in the corpus.

    Written identically whichever channel a row originates from; the ingestion
    core maps every source onto this shape.
    """

    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    case_id: str = Field(description="Canonical `<court_id>/<docket_id>` id; primary key.")
    court: str
    docket_number: str = ""
    case_name: str = Field(
        default="",
        description="Case caption (e.g. `Doe v. Roe`), from the docket's case-name "
        "fields on both ingestion paths. The retrieval-judgment signal: a `query` "
        "prior without a caption cannot be assessed for comparability.",
    )
    petitioner_title: str | None = Field(
        default=None,
        description="The petitioner's caption as upstream structures it "
        "(supremecourt.gov `PetitionerTitle`, role suffix stripped) — kept as its "
        "own column so a party-class reading keys on who the party is, never on "
        "how a joined `case_name` string happened to be rendered. `None` on rows "
        "ingested before the column existed or from sources without the field; "
        "readers fall back to the caption's pre-` v. ` half.",
    )
    date_filed: date | None = None
    date_decided: date | None = None
    date_cert_granted: date | None = Field(
        default=None,
        description="Petition-stage date certiorari was granted — the petition "
        "event's true resolution moment. Distinct from `date_decided`, which keeps "
        "termination semantics: for a granted petition the docket terminates only "
        "at the merits judgment, months later.",
    )
    date_cert_denied: date | None = Field(
        default=None,
        description="Petition-stage date certiorari was denied — the petition "
        "event's resolution moment (for a denied petition, termination and the "
        "petition-stage decision usually coincide).",
    )
    disposition: Disposition | None = Field(
        default=None, description="Realized outcome label; None while unresolved."
    )
    judges: list[str] = Field(default_factory=list)
    panel: list[PanelMember] = Field(
        default_factory=list,
        description="Structured panel (name + seniority) resolved from the people directory; "
        "the joined detail behind the flat `judges` names.",
    )
    parties: list[str] = Field(
        default_factory=list, description="Party names on the docket (plaintiffs, appellants, …)."
    )
    attorneys: list[str] = Field(
        default_factory=list, description="Attorney names of record on the docket."
    )
    counsel: list[CounselEntry] = Field(
        default_factory=list,
        description="Structured counsel (party + attorney + side + counsel-of-record) from the "
        "SCOTUS docket's per-side blocks; the joined detail behind the flat `parties` and "
        "`attorneys` names, and the only place the petitioner/respondent side survives. "
        "Empty off the SCOTUS live/historical channel, and on a row last written before "
        "the column existed. Latched on upsert: an empty incoming list keeps the stored "
        "one, a non-empty reading replaces it.",
    )
    topic: str | None = Field(default=None, description="Nature of suit / subject-matter topic.")
    citations: list[str] = Field(default_factory=list)
    citation_count: int | None = Field(
        default=None, description="Times the decision has been cited (importance signal)."
    )
    precedential_status: str | None = Field(
        default=None, description="Published / Unpublished / Errata — the opinion's status."
    )
    opinion_text: str | None = None
    summary: str | None = None
    last_pulled: date | None = Field(
        default=None,
        description="Tracking state: date `pull` last refreshed this case via REST; "
        "None until first pulled. Drives the budget governor's rotation.",
    )
    opinion_enrich_attempted_at: date | None = Field(
        default=None,
        description="Tracking state: date the opinion-enrichment walk "
        "(`pipeline/opinion_enrichment.py`) last reached a verdict about this case "
        "— a landed body, no linked cluster, a refusal, a 4xx on one of its records; "
        "None "
        "until first attempted, and left alone where the fault said nothing about "
        "the docket (a 5xx, a transport failure). It is that walk's rotation key, "
        "read never-attempted-first then stalest-stamp-first, which is what keeps "
        "the grants that can never converge (a GVR or DIG that publishes no "
        "opinion; a decided grant neither of that walk's two routes resolves) "
        "from holding the head of every run. Written only by that pass, "
        "and a fill-in latch like `last_pulled`, so a channel carrying no stamp "
        "preserves it.",
    )
    document_floor_probed_at: date | None = Field(
        default=None,
        description="Tracking state: date the document back-fill "
        "(`pipeline/document_backfill.py`) last read this case at one of its "
        "floors — it fetched the docket and the selector found nothing fetchable "
        "behind any kind the case is still missing. None until first floored. It "
        "is that pass's exclusion key rather than a rotation key: a floored "
        "candidate is held out of the gap class while this stamp is no older than "
        "`last_live_polled`, because the floor was read off the same "
        "supremecourt.gov docket that stamp tracks and a re-read would spend a "
        "paced round trip to learn the same thing. The next poll of the docket "
        "moves `last_live_polled` past the stamp and the candidate is a candidate "
        "again — within a cycle for a docket the live rotation still serves, and "
        "never for one that has left it (decided, or below the rotation's Term "
        "floor), which is the terminal reading for a closed docket the Court "
        "served no PDF on. "
        "Written only by that pass, on an apply, and only at a floor a fetch "
        "cannot be blamed for — a recovered case leaves the class on its own, "
        "and a floor on a modern docket the selector could not read is the "
        "pass's own alarm rather than the docket's word, so it is never "
        "stamped. Written through `stamp_document_floor_probe` rather than the "
        "row upsert, and a fill-in latch like `last_pulled` so a channel "
        "carrying no stamp preserves it — under the split the latch is the only "
        "thing that does, since the live channel's own upserts carry none.",
    )
    decision_below_attempted_at: date | None = Field(
        default=None,
        description="Tracking state: date the decision-below fill "
        "(`pipeline/decision_below.py`, `fedcourts enrich-decision-below`) last "
        "joined this case's lower-court docket on CourtListener and got an answer "
        "about it — a stored opinion, a docket with no opinion on the judgment "
        "date, no docket at all; None until first attempted or after the re-read pass "
        "(`fedcourts reread-decision-below`) cleared it, and left alone where "
        "the walk stopped at a throttle or a refused credential before reaching "
        "the case. It is that fill's rotation key: never-attempted rows first, "
        "then a stale stamp, so a docket CourtListener has not ingested yet is "
        "asked again later rather than every run. Written through "
        "`stamp_decision_below_attempt` and cleared through "
        "`clear_decision_below_attempts`, rather than the row upsert, and a fill-in "
        "latch like `document_floor_probed_at`.",
    )
    last_live_polled: date | None = Field(
        default=None,
        description="Tracking state: date the SCOTUS live channel (supremecourt.gov "
        "docket JSON) last polled this case; None until first polled. Drives "
        "the live poller's rotation, kept separate from `last_pulled` so the two "
        "channels' rotations never disturb each other.",
    )
    distributed_for_conference: date | None = Field(
        default=None,
        description="The SCOTUS conference this petition is currently distributed for, "
        "parsed from the live proceedings ('DISTRIBUTED for Conference of …'; the "
        "latest entry wins, so a re-distribution updates it). The watchlist "
        "prioritizes and the conference-set report groups on it. Only the live "
        "channel supplies it; other writers preserve the stored value.",
    )
    distribution_count: int | None = Field(
        default=None,
        description="How many distinct conferences this petition has been distributed "
        "for, parsed from the live proceedings (relists = count - 1, floored at 0). "
        "None means the proceedings were never live-parsed — the parse-coverage "
        "sentinel for the whole live-signal family — while 0 asserts the petition "
        "was parsed and never distributed. Only the live channel supplies it; the "
        "upsert max-latches it (proceedings are append-only, so it only grows).",
    )
    cvsg_date: date | None = Field(
        default=None,
        description="Date the Court called for the views of the Solicitor General "
        "(the 'Solicitor General is invited to file' proceedings entry), parsed by "
        "the live channel. None asserts 'no CVSG observed' only where "
        "`distribution_count` is not None (the proceedings were parsed at all).",
    )
    call_for_response_at: date | None = Field(
        default=None,
        description="When the Court called for a response to the petition "
        "(`pipeline.cert_signals.call_for_response_date`): the first `Response "
        "Requested` entry before any disposition — the cert stage's "
        "call-for-response forecast moment. Distinct from `response_requested_at`, "
        "the interim stage's request for a response to an application. Written by "
        "the live poll at ingest; fill-in latched. Withheld from the retrieval "
        "surface (`RETRIEVAL_WITHHELD_COLUMNS`). None = no call, not yet, or not "
        "parsed — on a decided row polled before the column existed, never parsed "
        "until the `salience-cert-backfill` run-repair pass reads its stored snapshot.",
    )
    relisted_at: date | None = Field(
        default=None,
        description="When the Court first relisted the petition "
        "(`pipeline.cert_signals.first_relist_date`): the first petition "
        "distribution for a later conference, docketed within two weeks after the "
        "earlier conference sat on the petition, before any disposition — the cert stage's relist "
        "forecast moment. Written by the live poll at ingest; fill-in latched. "
        "Withheld from the retrieval surface (`RETRIEVAL_WITHHELD_COLUMNS`). None = "
        "no relist, not yet, or not parsed — on a decided row polled before the "
        "column existed, never parsed.",
    )
    argument_transcript_at: date | None = Field(
        default=None,
        description="The argument day of the first oral argument transcript the "
        "Court's per-Term transcript list gave for this docket and the live poll's "
        "transcript pass stored (`pipeline.live.fetch_argument_transcripts`) — the "
        "merits stage's post-argument forecast moment. Fill-in latched: a later "
        "reargument never moves it. Withheld from the retrieval surface "
        "(`RETRIEVAL_WITHHELD_COLUMNS`). None = not argued, no transcript listed "
        "yet, or not read.",
    )
    merits_brief_on_lead: date | None = Field(
        default=None,
        description="When a consolidated member's own respondent filed its brief on "
        "the merits on the group's **lead** docket "
        "(`pipeline.documents.member_respondent_brief_date`): the first such entry "
        "after both the member's grant and the lead's that the member attribution "
        "reads as filed for it. Consolidation moves every later filing to the lead, "
        "so the member's own `merits_brief_filed` stays empty. Written by the live "
        "poll from the lead's "
        "newest stored live snapshot; fill-in latched. "
        "Withheld from the retrieval surface (`RETRIEVAL_WITHHELD_COLUMNS`). Opens the "
        "member's briefed moment where `merits_brief_filed` is empty. "
        "None = not a consolidated member, not yet filed, or the lead not stored.",
    )
    sg_brief_filed: date | None = Field(
        default=None,
        description="When the Solicitor General filed the brief the Court invited "
        "(`pipeline.cert_signals.sg_brief_date`): the first brief for the United "
        "States as amicus curiae after the CVSG and before any disposition — the "
        "cert stage's sg-brief forecast moment. Written by the live poll at "
        "ingest alone, which reaches every row the moment can still open on (the "
        "rotation serves the undecided slice); fill-in latched. Withheld from the "
        "retrieval surface (`RETRIEVAL_WITHHELD_COLUMNS`). None = not yet filed, "
        "or not parsed — on a decided row polled before the column existed, "
        "never parsed; a coverage gap, never an observed absence.",
    )
    originating_court_name: str | None = Field(
        default=None,
        description="The raw lower-court name the live docket JSON carries "
        "(`LowerCourt`), kept verbatim so unmapped tribunals — state courts, "
        "military courts — stay identifiable where `originating_court` (the "
        "tracked-court id linkage) is None. Only the live channel supplies it.",
    )
    application_kind: str | None = Field(
        default=None,
        description="What an interim-docket application asks the Court for "
        "(`extension` | `substantive` | `unknown`), read from the application's "
        "own ask clause by the live channel's application branch. None means the "
        "proceedings were never application-parsed — the same "
        "never-parsed sentinel `distribution_count` carries — while `unknown` "
        "asserts they were parsed and the ask could not be read. The upsert "
        "keeps a real reading over an `unknown` (a degraded payload parses "
        "confidently to `unknown`, the interim twin of the confident 0).",
    )
    interim_reading: str | None = Field(
        default=None,
        description="The finer interim reading of the application's disposing "
        "entry (`pipeline.interim_signals.read_interim_disposition`: `granted` | "
        "`granted-in-part` | `denied` | `dismissed-moot` | `withdrawn` | "
        "`dismissed`), stored beside the registered `disposition` and never "
        "replacing it. Written by the live channel's application branch on the "
        "same last-disposing-entry rule, and filled for stored rows by the "
        "`reread-applications` pass. None means no reading was taken (a "
        "pending application, a cert-form row, or a row the pass has not "
        "reached). The upsert fills it in, so a writer that carries no reading "
        "keeps the stored one.",
    )
    application_kind_wide: str | None = Field(
        default=None,
        description="The application's ask under the widened ask vocabulary "
        "(`pipeline.interim_signals.application_kind_wide`: `extension` | "
        "`substantive` | `unknown`), stored beside `application_kind`. From "
        "the OT2027 application Term the two agree by construction, the widened "
        "reading being what `application_kind` stores there; before it, this "
        "column is what the OT2027 interim pool counts prior Terms on. Written "
        "by the live channel's application branch and filled for stored rows by "
        "the `reread-applications` pass. None means it was never read; the "
        "upsert latches it as it does `application_kind`.",
    )
    response_requested: bool | None = Field(
        default=None,
        description="Whether the Court (or a Circuit Justice) requested a "
        "response to an interim application — the interim analogue of a CVSG. "
        "None = never application-parsed; the upsert max-latches it (the Court "
        "does not un-request a response, so a degraded parse's confident False "
        "never regresses a stored True). Live application branch only.",
    )
    referred_to_court: bool | None = Field(
        default=None,
        description="Whether an interim application was referred to the full "
        "Court rather than decided by a Circuit Justice alone — the signal the "
        "interim aggregation rule turns on. None = never application-parsed; "
        "max-latched like `response_requested` (a referral is never undone). "
        "Live application branch only.",
    )
    amicus_briefs: int | None = Field(
        default=None,
        description="How many amicus briefs an interim application's docket "
        "records (every entry naming amicus or amici curiae, plus every distinct "
        "lead filer whose brief is docketed as submitted and not yet accepted — "
        "a stakes proxy, and an approximation: a multi-filer entry counts once, "
        "a motion reciting the phrase counts alongside the brief, a submission "
        "the Clerk later refuses stays counted, and the max-latch makes any "
        "overcount permanent; see `interim_signals.amicus_briefs`). On a "
        "resolved application the derivation stops at the end of the disposition "
        "day (`interim_signals.amicus_briefs_through`), so an entry the Court "
        "filed afterwards is not read into the value an outcome freezes. None = "
        "never application-parsed; the upsert max-latches it (filings are "
        "append-only, so under a fixed cut the count only ever grows and a "
        "degraded parse's confident 0 never regresses it — the one fall a "
        "derivation can produce is the poll that first reads a disposition date "
        "and applies the cut, and the latch strands that row at its unbounded "
        "value until a re-derivation). Live application branch only.",
    )
    cert_amicus_briefs: int | None = Field(
        default=None,
        description="How many amicus briefs a cert petition's docket recorded "
        "before the Court disposed of the petition "
        "(`pipeline.cert_amicus.cert_amicus_briefs`): the interim count's per-entry "
        "reading (`interim_signals.amicus_briefs`) over the entries before the "
        "first disposition entry in docket order, less the Court's orders on "
        "amicus motions, so a granted case's merits amici never reach it and a "
        "brief filed by motion counts once. A stakes proxy with that reading's "
        "other approximations. Max-latched: the cut fixes a resolved petition's "
        "value and an open petition's only grows, so a degraded parse's "
        "confident 0 never regresses it. Withheld from the retrieval surface "
        "(`RETRIEVAL_WITHHELD_COLUMNS`). None = not cert-parsed since the column "
        "existed: a row the live poll has not read since then, which a resolved "
        "row the poll rotation skips stays until the cert amicus back-fill "
        "(`rederive-cert-amicus-briefs`, a run-repair pass) fills it. Written by "
        "the live cert branch and that back-fill only.",
    )
    distributed_after_call: int | None = Field(
        default=None,
        description="How many conferences the petition was first distributed for "
        "after the Court called for a response "
        "(`pipeline.cert_signals.distributions_after_call`): distinct conference "
        "dates named by petition distributions (the `dist-v3` reading "
        "`distribution_count` holds) filed after `call_for_response_at`'s entry, "
        "less any a distribution filed on or before it also names. The sal-v5 "
        "relist count's input. Written by the live cert branch at ingest; "
        "fill-in latched. Withheld from the retrieval surface "
        "(`RETRIEVAL_WITHHELD_COLUMNS`). None = no dated call for response, or not "
        "parsed — on a decided row polled before the column existed, never parsed "
        "until the `salience-cert-backfill` run-repair pass reads its stored snapshot.",
    )
    opening_writ: str | None = Field(
        default=None,
        description="The writ the docket's opening petition entry names "
        '(`pipeline.cert_signals.opening_writ`), read off the first "Petition for '
        'a writ of … filed" entry: `certiorari` (certiorari before judgment '
        "included), `rule-20` (mandamus, prohibition or habeas corpus, and no "
        "certiorari), `ambiguous` (both) or `other` (neither). Classified by the "
        'entry text, never by an "In re" caption, which a sealed certiorari '
        "petition carries too. Fixed at filing. Written by the live cert branch at "
        "ingest; fill-in latched. Withheld from the retrieval surface "
        "(`RETRIEVAL_WITHHELD_COLUMNS`). None = no opening petition entry "
        "disclosed, or not parsed — on a decided row polled before the column "
        "existed, never parsed until the `salience-cert-backfill` run-repair pass "
        "reads its stored snapshot.",
    )
    vided_amicus: list[str] | None = Field(
        default=None,
        description="The filings the docket marks `VIDED` — one filing "
        "entered on several dockets — as keys (`pipeline.vided.vided_keys`), "
        "sorted: an amicus filing as `<ISO date>|<filer text>`, a party filing as "
        "`<ISO date>|<lower court>|<lower-court number>`, one per number the docket "
        "lists. Two dockets sharing a key share a filing, which is how a companion "
        "the Court never linked as `Vide` "
        "is found (`vided_companions`, asked with the keys a placed payload shows). "
        "Written by the live cert branch at ingest; fill-in latched, so a poll "
        "that discloses no proceedings keeps the stored keys. Withheld from the "
        "retrieval surface (`RETRIEVAL_WITHHELD_COLUMNS`). "
        "None = no VIDED filing seen, or not live-parsed since the column "
        "existed.",
    )
    argument_set_for: date | None = Field(
        default=None,
        description="The day the docket's newest 'SET FOR ARGUMENT on …' entry names "
        "(`pipeline.schedule_signals.argument_set_date`), whether or not it has "
        "passed; a rescheduled argument reads its new day. Display data for the "
        "published schedule (`data/schedule/schedule.json`). Written by the live "
        "cert branch at ingest; fill-in latched. Withheld from the retrieval surface "
        "(`RETRIEVAL_WITHHELD_COLUMNS`). None = never set for argument, or not parsed.",
    )
    response_due: date | None = Field(
        default=None,
        description="The newest response deadline the proceedings state "
        "(`pipeline.schedule_signals.response_deadline`): the docketing entry's "
        "'(Response due …)', a call for response's '(Due …)', a granted extension, or a "
        "Justice's request for a response to an application. Display data for the "
        "published schedule. Written by the live channel at ingest; latched as a pair "
        "with `response_due_state`. Withheld from the retrieval surface "
        "(`RETRIEVAL_WITHHELD_COLUMNS`). None = no deadline stated, or not parsed.",
    )
    response_due_state: str | None = Field(
        default=None,
        description="Whether the response `response_due` names is still owed: `due` "
        "(no answer since the newest deadline), `filed` (a respondent's response or "
        "brief in opposition followed it) or `waived` (a waiver of the right to "
        "respond did). The key of the `response_due` pair latch: a writer with no "
        "reading (NULL) keeps both stored values, a fresh reading takes both. Withheld "
        "from the retrieval surface. None = not parsed.",
    )
    conference_history: list[ConferenceStep] | None = Field(
        default=None,
        description="Every conference the cert petition was distributed for, in docket "
        "order, one step per distinct date with the docket entry's filing date and how "
        "the petition got there (`relist`, `reschedule`, …; "
        "`pipeline.cert_signals.conference_history`). Its `relist` steps are the exact "
        "relist count, where `distribution_count - 1` is an upper bound. Written by the "
        "live cert branch at ingest; latched so a longer reading wins and a shorter one "
        "(a payload served with entries missing) keeps the stored history. Withheld from "
        "the retrieval surface (`RETRIEVAL_WITHHELD_COLUMNS`). None = not live-parsed "
        "since the column existed; an empty list = parsed, never distributed.",
    )
    sample_weight: int | None = Field(
        default=None,
        description="How many petitions this row stands for under the corpus's "
        "construction, which a weighted aggregate multiplies by: 1 on every row a "
        "channel has weighted, since each decided petition is stored as its own row. "
        "The live-ingest seam writes 1, a write at any other weight is refused, and "
        "`validate-corpus` fails on a stored one. None means no channel weighted the "
        "row: permanent on rows the live channel never wrote, pre-capture within the "
        "live slice (back-filled to 1).",
    )
    predict_eligible: bool = Field(
        default=False,
        description="Derived convenience mirror of the prediction scope "
        "(court == 'scotus'). Every scope seam reads the court predicate "
        "directly; ingestion writes this column by the same rule and the scope "
        "reconcile normalizes stale values, so it is queryable but never the "
        "source of truth.",
    )
    predict_excluded: bool = Field(
        default=False,
        description="Out-of-scope latch: True when the seed reconcile has "
        "marked this case excluded from predict scope (an out-of-scope predicate matched). "
        "Owned by the reconcile — not monotonic (cleared when a case returns to scope) and "
        "preserved across ingestion re-writes. Read by `open_events` so excluded cases yield "
        "no predictable events.",
    )
    originating_court: str | None = Field(
        default=None,
        description="Lower-court linkage: the court id this appellate / SCOTUS docket "
        "came from (CourtListener `appeal_from`), e.g. `ca9` for a SCOTUS petition. "
        "None when the source carries no lower-court link.",
    )
    originating_docket_number: str | None = Field(
        default=None,
        description="Lower-court linkage: the docket-number string in the originating "
        "court (CourtListener `original_court_info.docket_number`). With "
        "`originating_court` this is the (court + number) join key onto the lower-court "
        "docket; the REST pull and the SCOTUS live channel populate it (bulk omits "
        "the table).",
    )
    has_opinion: bool = Field(
        default=False,
        description="Whether the case has a linked published opinion — the "
        "presence signal the scope classifiers key on (a merits disposition that "
        "lives only in the opinion text). Derived from `opinion_text` at "
        "construction, but stored as its own column so it survives the corpus "
        "split: under the split, the heavy `opinion_text` body moves to the "
        "content store and the corpus keeps only this bit. The upsert "
        "max-latches it: a writer that does not carry the body cannot flip a "
        "stored True back to False.",
    )
    salience_score: float | None = Field(
        default=None,
        description="The deterministic salience score for this cert petition "
        "(higher = a historically higher grant rate for cases with these "
        "features), or None if no salience pass has scored it. Written only by the "
        "salience selection pass, never by an ingestion channel; see "
        "docs/salience.md.",
    )
    salience_version: str | None = Field(
        default=None,
        description="The frozen salience-function version that produced "
        "`salience_score` (e.g. `sal-v1`), or None if never scored. A scoring "
        "change is a new version, never an in-place edit, so a past ranking "
        "replays against the version that produced it. Its presence marks a row as "
        "salience-scored: enforcement treats a row with no version as selected "
        "(fail-open), so legacy rows are never stranded.",
    )
    salience_selected: bool = Field(
        default=False,
        description="Whether the salience selection pass picked this petition into "
        "the fundable tournament slice. A one-way latch (only 0->1) owned by that "
        "pass — a case selected once stays selected, so a petition that later "
        "drifts below the capacity line keeps its committed prediction. Meaningful "
        "only when `salience_version` is set; see docs/salience.md.",
    )
    predict_queued_at: date | None = Field(
        default=None,
        description="The last date a channel routed this case at the predict seam "
        "— queued forward, or diverted (decided-looking, or a relist inside its "
        "cooldown) — by transition routing, the pull queue, or the selection "
        "sweep; None if never routed. Owned by "
        "the queue routing, never an ingestion channel; the selection sweep's "
        "debounce reads it so an already-routed case is retried no more than "
        "daily while its run PR is in flight or failed.",
    )
    evaluate_queued_at: date | None = Field(
        default=None,
        description="The last date any caller stamped this case at the evaluate "
        "seam; None if never — and no standing lane stamps it. The evaluate "
        "twin of `predict_queued_at`, and owned the same way — the queue "
        "routing, never an ingestion channel. The deriver's daily debounce "
        "reads it. It carries only scheduling; the queue itself is "
        "re-derivable from the git ledger (resolved event + committed "
        "prediction + no evaluation), so losing it costs at most a duplicate "
        "round, never a grading.",
    )
    merits_judgment: str | None = Field(
        default=None,
        description="What the Court did to the judgment below on this granted "
        "case — the merits axis, a `Judgment` value stored as text (the same "
        "blob-tolerant TEXT pattern as `application_kind`: readers re-validate "
        "against the vocabulary rather than failing the row). Parsed "
        "deterministically from the docket's disposition entry by the shared "
        "parser (`pipeline/judgment.py`), stamped by two writers: the live "
        "poll at ingest on a granted docket, and the offline backfill pass "
        "over stored snapshots; the upsert latch keeps a stored parse when a "
        "writer carries none. None = no parsed judgment: the case is pending, "
        "unsnapshotted, "
        "or its terminal entry matched no judgment shape — a coverage gap, "
        "never an observed absence. Feeds the statpack's merits stage section, "
        "the merits base rate pooled from it, and merits outcome detection "
        "(`pipeline/outcome.py`).",
    )
    merits_decided: date | None = Field(
        default=None,
        description="The docket date of the disposition entry `merits_judgment` "
        "was parsed from, or None when that entry carries no fully specified "
        "date (a judgment may be parsed from an undated entry). Meaningful only "
        "beside a non-None `merits_judgment`, and latched as a pair with it; "
        "the merits event's `resolved_at` when detection records the outcome.",
    )
    merits_terminated: str | None = Field(
        default=None,
        description="Why this granted case's merits proceeding ended **without** "
        "a disposition of the judgment below — a `MeritsTermination` value "
        "stored as text (blob-tolerant like `merits_judgment`). Written only by "
        "the offline backfill pass, and only where no judgment shape matched "
        "anywhere in the snapshot; cleared by any write of a parsed judgment "
        "(the backfill's or the live poll's), so it never sits beside a parsed "
        "disposition. The clear is one-way: a later retraction of the parse "
        "does not restore it. Deliberately a separate column rather than a seventh "
        "`Judgment`: it resolves the row's *pendency* — the forward-forecast "
        "and provisioning gates refuse a terminated row exactly as they refuse "
        "a latched one — while asserting nothing about the judgment below, so "
        "the row stays outside the statpack's parsed slice and the disturbed "
        "rate pooled from it. None = not known to have terminated.",
    )
    merits_argued: date | None = Field(
        default=None,
        description="When the granted case was argued: the date of the "
        "docket's last `Argued.` / `Reargued.` entry on or after the grant "
        "(`pipeline.merits_signals.argued_date`), so a reargued case carries "
        "its reargument. Written by the live poll at ingest on any granted "
        "docket and by `backfill-decision-record` over stored snapshots; "
        "fill-in latched. None = not argued, or not yet parsed — a summary "
        "disposition and a pending case both read None, so read it beside "
        "`merits_decision_method`. Part of the decision record, which is "
        "withheld from the retrieval surface (`RETRIEVAL_WITHHELD_COLUMNS`).",
    )
    merits_decision_method: str | None = Field(
        default=None,
        description="How the Court decided this granted case — a "
        "`MeritsDecisionMethod` value stored as text (blob-tolerant like "
        "`merits_judgment`): argued and signed, argued per curiam, summary "
        "with an opinion, summary order, or DIG. Covers every granted row, "
        "GVRs and summary reversals included, unlike the merits pair, whose "
        "population is the merits proceeding alone. Read by "
        "`pipeline/decision_record.py` from the docket's last judgment-shaped "
        "entry, the grant date and `merits_argued`; written by the live poll "
        "at ingest and by `backfill-decision-record`; fill-in latched. None = "
        "unclassified (pending, terminated without a disposition, or an entry "
        "the reader cannot place). Withheld from the retrieval surface "
        "(`RETRIEVAL_WITHHELD_COLUMNS`).",
    )
    response_requested_at: date | None = Field(
        default=None,
        description="When the Court or a Circuit Justice asked for a response to "
        "the application — the interim stage's second forecast moment. Dated "
        "sibling of the `response_requested` flag, which the escalation ladder "
        "reads; the two disagree only on an undated request, where the flag is "
        "set and no date can be.",
    )
    response_filed_at: date | None = Field(
        default=None,
        description="When a response to the application was filed — the interim "
        "stage's third forecast moment. A different event from the Court asking: "
        "a respondent may answer uninvited, and a requested response may never "
        "arrive.",
    )
    merits_brief_filed: date | None = Field(
        default=None,
        description="When the respondent filed its brief on the merits "
        "(`pipeline.merits_signals.respondent_brief_date`) — the point at which "
        "both sides' arguments are on the record. Where the respondent confesses "
        "error, the brief defending the judgment dates it instead: an adverse "
        "co-respondent's or a Court-appointed amicus's. Opens the merits stage's "
        "second forecast moment. None = not yet filed, or not parsed: the case "
        "is pending, unsnapshotted, or its briefing is recorded in a shape the "
        "pattern misses — a coverage gap, never an observed absence.",
    )
    capital_case: bool = Field(
        default=False,
        description="Whether the Court's docket marks this case a capital one — "
        "the `*** CAPITAL CASE ***` annotation upstream appends to the docket "
        "number, latched here at ingest as the number itself is stripped to its "
        "canonical spelling. The flag is the only surviving record of a signal "
        "that would otherwise sit inside an unparseable `docket_number`. "
        "Max-latched on upsert: the two channels disagree about carrying the "
        "annotation (CourtListener serves the plain number), so a channel that "
        "cannot see the marker must never clear a channel that did. False means "
        "*not marked by any channel that wrote this row* — on a row written only "
        "by the channel that omits the annotation, that is silence, not a denial. "
        "**`last_live_polled` is this column's coverage sentinel**: the raise is "
        "channel-agnostic by design (a future annotated channel is covered), but "
        "in practice only supremecourt.gov serves the marking, so a row the live "
        "channel has never polled reads False for want of a writer, and any rate "
        "taken over this column must condition on that stamp or it reads a "
        "coverage gap as an absence of capital cases. The sentinel is *attempted*, "
        "not *read*: a poll that failed before ingesting a payload still stamps "
        "(so the rotation cannot starve on it), leaving False beside a stamp on a "
        "row no writer ever looked at.",
    )
    # embedding[] — a later upgrade for semantic retrieval; not stored yet.

    @model_validator(mode="after")
    def _derive_has_opinion(self) -> CorpusRow:
        # `has_opinion` reflects "an opinion body is present OR the stored flag
        # already says so." Monotonic OR, so it is consistent in every case: a
        # fresh ingest with `opinion_text` sets it True; a split-mode read (body
        # stripped to the store, flag column = 1) keeps it True; a plain read
        # round-trips unchanged. Never regresses a True to False.
        if self.opinion_text and not self.has_opinion:
            self.has_opinion = True
        return self


class CorpusEvent(BaseModel):
    """A predictable event defined as a raw fact in the corpus.

    The corpus analogue of the git-ledger :class:`fedcourtsai.schemas.PredictableEvent`:
    when ``pull`` discovers a newly-filed docket it records the thing(s) the
    pipeline should predict about it — e.g. the disposition of the appeal — as
    corpus rows rather than per-case ``event.yaml`` files. Keyed by
    ``(case_id, event_id)`` so a case can carry more than one predictable event.
    """

    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    event_id: str = Field(description="Stable `evt-<kind>-<slug>` id; unique within a case.")
    case_id: str
    court: str
    kind: EventKind
    stage: Stage | None = Field(
        default=None,
        description="Which decision standard governs this event (cert / interim / "
        "merits); None where no stage is recorded — no Supreme Court standard "
        "applies, or the writer does not classify one for this event.",
    )
    moment: Moment | None = Field(
        default=None,
        description="Which forecast moment of the stage this event is; None where "
        "unrecorded, read downstream as the stage's first moment.",
    )
    title: str = ""
    description: str | None = None
    docket_entry_id: int | None = Field(
        default=None,
        description="CourtListener id of the docket entry this event is pinned to, "
        "when derived from a specific filing; None for case-level events.",
    )
    decision_target: str = "disposition"
    opened_at: date | None = Field(default=None, description="When the event became predictable.")
    resolved: bool = False
    resolved_without_outcome: bool = Field(
        default=False,
        description="Closed with no ledger `outcome.json` behind it, on purpose and visibly: "
        "the event was first minted on a row already decided, or the outcome pass could "
        "not attribute the row's disposition to it. Set only beside `resolved`; cleared "
        "when an outcome is recorded.",
    )
    resolved_without_outcome_reason: str | None = Field(
        default=None,
        description="Why the event is closed without an outcome, from a fixed vocabulary "
        "(`NO_OUTCOME_REASONS`); None unless `resolved_without_outcome` is set.",
    )


class CaseDocument(BaseModel):
    """One filed document's extracted text, stored as a raw fact.

    Fetched pipeline-side by the live poller (never agent-side) and keyed
    ``(case_id, kind)`` — the latest fetch of a kind wins, so a corrected or
    re-filed document supersedes. Text lives here in the access-gated corpus,
    never the git ledger (the no-republication posture);
    provisioning materializes it into a cell's gitignored ``record/`` path.
    """

    model_config = ConfigDict(extra="forbid")

    case_id: str
    kind: str = Field(
        description="petition (the case-opening filing on a cert-form docket, "
        "whichever writ it seeks) | application (the interim relief an "
        "application-form docket is opened by) | appendix (the appendix the "
        "case-opening or application entry posts under its own link) | "
        "application-response (the first response to the application, the filing "
        "that opens the interim response-filed moment) | application-reply (the "
        "applicant's reply to it) | "
        "brief-in-opposition (the cert-stage opposition, every respondent's in one "
        "row) | cert-reply (the petitioner's cert-stage replies, before the grant, "
        "in one row) | brief-in-support (every respondent's cert-stage brief in "
        "support of the petition, in one row) | "
        "sg-invited-brief (the brief for the United States as amicus curiae "
        "filed on the Court's invitation) | "
        "merits-brief-petitioner | merits-brief-respondent (each side's brief on "
        "the merits, one row per side, selected only after the cert grant) | "
        "merits-reply-petitioner | merits-reply-respondent (each side's reply on "
        "the merits, one row per side, on the same post-grant bound — the "
        "cert-stage reply to a brief in opposition is spelled identically and is "
        "cert-reply) | questions-presented | …"
    )
    url: str = Field(
        description="The supremecourt.gov DocumentUrl fetched (on a docket the Court "
        "keeps on paper only, the Solicitor General's own posted PDF on www.justice.gov "
        "for a petition, opposition or cert-stage reply); for a combined "
        "brief-in-opposition (multiple respondents) the '|'-joined set of fetched "
        "URLs, an idempotency key rather than a single fetchable link. Every "
        "other kind names a single link — the merits briefs included, stored per "
        "side precisely so no row has to join two filings; on the derived "
        "questions-presented row that link is the petition's, the filing its "
        "text was cut out of rather than a link to the row itself"
    )
    entry_date: str | None = Field(
        default=None, description="The proceedings entry date the link rode on, verbatim"
    )
    fetched_at: date
    pages: int = Field(default=0, description="PDF page count (0 for a derived section)")
    truncated: bool = Field(
        default=False, description="Extracted text hit the storage cap and was cut"
    )
    ocr_derived: bool = Field(
        default=False,
        description="Some or all of this text was read off the page image by OCR rather "
        "than extracted from the PDF's text layer. OCR output is a lossy derivation of a "
        "scanned image — misread characters, lost layout, dropped marginalia — not the "
        "filed text itself, so a reader must not quote it as the document's exact words. "
        "False on a fetched extraction, and on a questions-presented row derived from one "
        "— a row derived from an OCR reading is an OCR reading, and says so.",
    )
    text: str = Field(description="Extracted text (capped at ingest; may be empty for a scan)")


class DiscoveryWatermark(BaseModel):
    """Per-court forward-discovery cursor: the newest ``date_filed`` seen so far.

    Tracking state (not a docket fact): ``pull``
    discovers dockets filed on or after this date, then advances it, so each run
    resumes where the last left off without rescanning the whole court.
    """

    model_config = ConfigDict(extra="forbid")

    court: str
    last_filed: date


_SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    case_id             TEXT PRIMARY KEY,
    court               TEXT NOT NULL,
    docket_number       TEXT NOT NULL DEFAULT '',
    case_name           TEXT NOT NULL DEFAULT '',
    petitioner_title    TEXT,
    date_filed          TEXT,
    date_decided        TEXT,
    disposition         TEXT,
    judges              TEXT NOT NULL DEFAULT '[]',
    panel               TEXT NOT NULL DEFAULT '[]',
    counsel             TEXT NOT NULL DEFAULT '[]',
    parties             TEXT NOT NULL DEFAULT '[]',
    attorneys           TEXT NOT NULL DEFAULT '[]',
    topic               TEXT,
    citations           TEXT NOT NULL DEFAULT '[]',
    citation_count      INTEGER,
    precedential_status TEXT,
    opinion_text        TEXT,
    summary             TEXT,
    last_pulled         TEXT,
    predict_eligible    INTEGER NOT NULL DEFAULT 0,
    predict_excluded    INTEGER NOT NULL DEFAULT 0,
    originating_court            TEXT,
    originating_docket_number    TEXT,
    date_cert_granted   TEXT,
    date_cert_denied    TEXT,
    last_live_polled    TEXT,
    distributed_for_conference TEXT,
    distribution_count  INTEGER,
    cvsg_date           TEXT,
    originating_court_name TEXT,
    sample_weight       INTEGER,
    -- Presence bit for a linked published opinion (see CorpusRow.has_opinion):
    -- kept in the index so the scope classifiers still work when the corpus
    -- split moves the `opinion_text` body out to the content store.
    has_opinion         INTEGER NOT NULL DEFAULT 0,
    -- Salience gate (see docs/salience.md): the deterministic score, its frozen
    -- version, and the one-way selection latch. Owned by the salience selection
    -- pass, never an ingestion channel; a NULL version marks an unscored row.
    salience_score      REAL,
    salience_version    TEXT,
    salience_selected   INTEGER NOT NULL DEFAULT 0,
    -- The last date the live channel queued predict for this case (routing or
    -- selection sweep). Owned by the queue routing; the sweep's daily-retry
    -- debounce reads it.
    predict_queued_at   TEXT,
    -- The last date the evaluate backlog deriver queued evaluate. Owned the same
    -- way; the deriver's daily-retry debounce reads it.
    evaluate_queued_at  TEXT,
    -- Interim-docket signals (see CorpusRow and pipeline/interim_signals.py):
    -- the application's ask and the three escalation-ladder signals, written by
    -- the live channel's application branch. NULL = never application-parsed —
    -- the conditioning set a future interim base rate accumulates over.
    application_kind    TEXT,
    -- The finer interim reading beside the registered `disposition` (see
    -- CorpusRow and pipeline/interim_signals.py), written by the same branch.
    interim_reading     TEXT,
    -- The ask under the widened vocabulary, beside `application_kind`.
    application_kind_wide TEXT,
    response_requested  INTEGER,
    referred_to_court   INTEGER,
    amicus_briefs       INTEGER,
    -- The merits judgment (see CorpusRow and pipeline/judgment.py): what the
    -- Court did to the judgment below on a granted case, parsed
    -- deterministically from the docket's disposition entry, plus that
    -- entry's own date. Stamped through the shared parser by the live poll at
    -- ingest and by the offline backfill pass (`backfill-merits-judgments`);
    -- the upsert latches the pair (a NULL incoming judgment keeps both stored
    -- values). NULL = no parsed judgment (pending, no snapshot, or no
    -- matching entry). Merits outcome detection reads these columns.
    merits_judgment     TEXT,
    merits_decided      TEXT,
    -- Why a granted case's merits proceeding ended with no disposition (see
    -- CorpusRow and pipeline/judgment.py): a `MeritsTermination` value, written
    -- by the backfill pass alone and only where no judgment shape matched.
    -- Closes the row's pendency for the forecast and provisioning gates without
    -- asserting anything about the judgment below, so it stays out of the
    -- statpack's parsed slice. NULL = not known to have terminated.
    merits_terminated   TEXT,
    -- The `*** CAPITAL CASE ***` annotation upstream appends to a docket
    -- number, latched as a flag while the number itself is stored in its
    -- canonical spelling (see CorpusRow). Max-latched on upsert, because the
    -- channel that omits the annotation must not clear the one that carries it.
    -- 0 = not marked by any channel that wrote this row.
    capital_case        INTEGER NOT NULL DEFAULT 0,
    -- The opinion-enrichment walk's rotation key (see CorpusRow and
    -- pipeline/opinion_enrichment.py): the date that pass last attempted this
    -- case, stamped on every candidate the walk reached a verdict about. The
    -- walk takes never-attempted rows first and then the stalest stamp, so its
    -- permanent residue rotates to the back instead of heading every run.
    -- NULL = never attempted.
    opinion_enrich_attempted_at TEXT,
    -- The document back-fill's floor probe (see CorpusRow and
    -- pipeline/document_backfill.py): the date that pass last read this case at
    -- one of its floors, having fetched the docket and found nothing fetchable
    -- behind a kind the case is missing. The gap class holds the candidate out
    -- while the stamp is no older than `last_live_polled`, so a floor costs one
    -- paced docket GET per poll of that docket rather than one per dispatch.
    -- NULL = never floored.
    document_floor_probed_at TEXT,
    -- The decision-below fill's rotation key (see CorpusRow and
    -- pipeline/decision_below.py): the date that pass last got an answer from
    -- CourtListener about this case's lower-court docket. NULL = never attempted.
    decision_below_attempted_at TEXT,
    -- The decision record beside the merits pair (see CorpusRow and
    -- pipeline/decision_record.py): the date of the docket's last argument
    -- on or after the grant, and how the case was decided (a `MeritsDecisionMethod`
    -- value), over every granted row. Written by the live poll at ingest and
    -- by `backfill-decision-record`; fill-in latched. Withheld from the
    -- retrieval surface. NULL = not argued / unclassified, or not yet parsed.
    merits_argued       TEXT,
    merits_decision_method TEXT,
    -- The Solicitor General's invited brief (see CorpusRow and
    -- pipeline/cert_signals.py): the date that opens the cert stage's
    -- sg-brief moment. Written by the live poll at ingest; fill-in latched.
    -- Withheld from the retrieval surface. NULL = not yet filed, or not parsed.
    sg_brief_filed      TEXT,
    -- The Court's call for a response to a cert petition (see CorpusRow and
    -- pipeline/cert_signals.py): the date that opens the cert stage's
    -- call-for-response moment. Written by the live poll at ingest; fill-in
    -- latched. Withheld from the retrieval surface. NULL = no call yet, or not
    -- parsed.
    call_for_response_at TEXT,
    -- A consolidated member's own respondent brief on the merits, as filed on
    -- the lead docket (see CorpusRow and pipeline/documents.py). Written by the
    -- live poll; fill-in latched. Withheld from the retrieval surface and read
    -- by no mint. NULL = not a consolidated member, not yet filed, or not read.
    merits_brief_on_lead TEXT,
    -- The Court's first relist of a cert petition (see CorpusRow and
    -- pipeline/cert_signals.py): the date that opens the cert stage's relist
    -- moment. Written by the live poll at ingest; fill-in latched. Withheld from
    -- the retrieval surface. NULL = no relist yet, or not parsed.
    relisted_at TEXT,
    -- The argument day of the first oral argument transcript stored for the
    -- docket (see CorpusRow and pipeline/live.py): the date that opens the merits
    -- stage's post-argument moment. Written by the live poll's transcript pass;
    -- fill-in latched. Withheld from the retrieval surface. NULL = no transcript
    -- stored yet.
    argument_transcript_at TEXT,
    -- The cert-stage amicus count (see CorpusRow and pipeline/cert_amicus.py):
    -- the amicus briefs a petition's docket recorded before its first
    -- disposition entry. Written by the live poll's cert branch at ingest and
    -- by the cert amicus back-fill (pipeline/cert_amicus_rederive.py);
    -- max-latched. Withheld from the retrieval surface. NULL = never
    -- cert-parsed since the column existed.
    cert_amicus_briefs INTEGER,
    -- The writ a cert-form docket's opening petition entry names (see
    -- CorpusRow and pipeline/cert_signals.py): certiorari, rule-20, ambiguous
    -- or other. Written by the live poll's cert branch at ingest; fill-in
    -- latched. Withheld from the retrieval surface. NULL = no opening petition
    -- entry disclosed, or not parsed.
    opening_writ TEXT,
    -- The VIDED keys (see CorpusRow and pipeline/vided.py): one
    -- `<date>|<filer>` key per amicus filing the docket marks VIDED and one
    -- `<date>|<lower court>|<number>` key per party filing and lower-court
    -- number, as a sorted JSON list. Written by the live poll's cert branch at ingest;
    -- fill-in latched. Withheld from the retrieval surface. NULL = none seen.
    vided_amicus TEXT,
    -- The conferences a cert petition was first distributed for after a call
    -- for response (see CorpusRow and pipeline/cert_signals.py). Written by the
    -- live poll's cert branch at ingest; fill-in latched. Withheld from the
    -- retrieval surface. NULL = no dated call for response, or not parsed.
    distributed_after_call INTEGER,
    -- The day the newest SET FOR ARGUMENT entry names (see CorpusRow and
    -- pipeline/schedule_signals.py). Written by the live poll's cert branch at
    -- ingest; fill-in latched. Withheld from the retrieval surface. NULL =
    -- never set for argument, or not parsed.
    argument_set_for TEXT,
    -- The newest stated response deadline and whether it is still owed (due,
    -- filed or waived). Written by the live poll at ingest; latched as a pair
    -- keyed on response_due_state. Withheld from the retrieval surface. NULL =
    -- no deadline stated, or not parsed.
    response_due TEXT,
    response_due_state TEXT,
    -- Every conference the cert petition was distributed for, in docket order,
    -- as a JSON list of {conference, distributed, transition} (see CorpusRow
    -- and pipeline/cert_signals.py). Written by the live poll's cert branch at
    -- ingest; a longer reading replaces it, a shorter one keeps it. Withheld
    -- from the retrieval surface. NULL = not parsed.
    conference_history TEXT
);
CREATE INDEX IF NOT EXISTS idx_cases_court ON cases(court);
CREATE INDEX IF NOT EXISTS idx_cases_disposition ON cases(disposition);
-- The governor rotates oldest-last_pulled-first over the unresolved set.
CREATE INDEX IF NOT EXISTS idx_cases_last_pulled ON cases(last_pulled);
-- retrieve_priors pushes its exact-match filters into SQL; court / topic /
-- disposition are index-served so a ranged remote read narrows before it
-- scans. (The resolved-only OR-predicate itself is not index-served; real
-- queries carry a court filter, which narrows first. The recency index that
-- serves the overlap-free ranking is created post-migration — see
-- `_migrate_cases` — because its expression references migrated columns.)
CREATE INDEX IF NOT EXISTS idx_cases_topic ON cases(topic);
-- The rows a `--citation` filter can match, and the count that says how few
-- they are (`_overlap_scan`, `citation_rows`). `citations` is filled only for
-- the cert-granted slice the opinion-enrichment walk reaches, so it is
-- populated for a few hundred rows against the whole table; with no index over
-- the predicate, both the filter's scan and that count meant visiting every row
-- in the court scope and pulling its full payload to read one column, which
-- over ranged reads is the blob rather than a page. This partial index holds
-- exactly the populated rows — which is the whole candidate set, since an empty
-- `citations` cannot overlap a non-empty filter. The count is answered from the
-- index alone; the filter still reads each candidate row in full, so what it
-- saves is the other rows, not the row reads. Keyed on court, so its entries
-- run in rowid order within one and those reads walk sequential pages — the
-- same order the plain court index gives the overlap path otherwise.
CREATE INDEX IF NOT EXISTS idx_cases_citations_present ON cases(court)
    WHERE citations != '[]';

-- Predictable event definitions: raw facts, one or more per case.
CREATE TABLE IF NOT EXISTS events (
    case_id         TEXT NOT NULL,
    event_id        TEXT NOT NULL,
    court           TEXT NOT NULL,
    kind            TEXT NOT NULL,
    stage           TEXT,
    moment          TEXT,
    title           TEXT NOT NULL DEFAULT '',
    description     TEXT,
    docket_entry_id INTEGER,
    decision_target TEXT NOT NULL DEFAULT 'disposition',
    opened_at       TEXT,
    resolved        INTEGER NOT NULL DEFAULT 0,
    resolved_without_outcome        INTEGER NOT NULL DEFAULT 0,
    resolved_without_outcome_reason TEXT,
    PRIMARY KEY (case_id, event_id)
);
CREATE INDEX IF NOT EXISTS idx_events_case ON events(case_id);
-- The open-events census reads only unresolved rows; the partial index holds
-- exactly that (shrinking) subset in (case_id, event_id) order, so the census
-- is an ordered walk of a small index rather than a scan of every event —
-- which over ranged remote reads is the difference between KBs and the table.
CREATE INDEX IF NOT EXISTS idx_events_open ON events(case_id, event_id) WHERE resolved = 0;

-- Per-court forward-discovery watermark (the date_filed cursor for `pull`).
CREATE TABLE IF NOT EXISTS discovery_watermarks (
    court       TEXT PRIMARY KEY,
    last_filed  TEXT NOT NULL
);

-- Per-Term live-discovery cursor for the SCOTUS live channel: the highest
-- docket serial confirmed served, per numbering stream. Tracking state,
-- mirroring the watermarks above: a sequential prober resumes from the cursor
-- and a 404 past it marks the Term's frontier. Two walkers share the table
-- under disjoint stream names: the forward poller's frontier discovery uses
-- "paid" / "ifp" (paid petitions from 1, IFP from 5001), and the historical
-- Term walker (pipeline.historical) uses "historical-paid" / "historical-ifp"
-- over the same serial spaces — so the walker can walk a Term the poller is
-- also tracking without either rewinding the other.
CREATE TABLE IF NOT EXISTS live_discovery_cursors (
    term         INTEGER NOT NULL,
    stream       TEXT NOT NULL,
    last_serial  INTEGER NOT NULL,
    -- The serial the stream's frontier (consecutive 404s) was last observed at,
    -- or NULL if no walk has reached it. `frontier_serial = last_serial` means
    -- the walk is complete *at the current cursor*: a cursor that later
    -- advances past the stamp degrades the stream to partial until a fresh
    -- miss-exit re-confirms the end. The per-Term walk-complete signal for
    -- downstream census readers — no clock involved.
    frontier_serial INTEGER,
    PRIMARY KEY (term, stream)
);

-- The discovery frontier check's last reading per (Term, stream) of the forward
-- poller: what a probe past the cursor, a re-probe of skipped serials and the
-- Court's own published lists said on `checked_on`. Monitoring state, written
-- by the live lane at most once a UTC day and read by the readiness snapshot;
-- nothing in discovery reads it back; the table itself moves no cursor.
CREATE TABLE IF NOT EXISTS live_frontier_checks (
    term             INTEGER NOT NULL,
    stream           TEXT NOT NULL,
    checked_on       TEXT NOT NULL,
    -- The cursor the reading left: the one it started at, or the last number
    -- a crossing moved it onto.
    cursor_serial    INTEGER NOT NULL,
    -- The highest serial of this stream named on a list the cursor does not
    -- drive, and which list; NULL when no list read named one.
    outside_serial   INTEGER,
    outside_source   TEXT,
    lookahead_probed INTEGER NOT NULL DEFAULT 0,
    -- Served serials past the cursor that sequential probing cannot reach and
    -- the check did not cross.
    lookahead_hits   TEXT NOT NULL DEFAULT '[]',
    holes_reprobed   INTEGER NOT NULL DEFAULT 0,
    -- Serials below the cursor with no corpus row that served on a re-probe,
    -- carried from reading to reading until a row holds them.
    holes_serving    TEXT NOT NULL DEFAULT '[]',
    problems         TEXT NOT NULL DEFAULT '[]',
    PRIMARY KEY (term, stream)
);

-- Per-case filed-document text: a raw fact fetched pipeline-side by the
-- live poller on the distribution transition. Keyed (case_id, kind) — the
-- latest fetch of a kind wins. Text stays in the access-gated corpus,
-- never the git ledger; provisioning materializes it per cell.
CREATE TABLE IF NOT EXISTS documents (
    case_id     TEXT NOT NULL,
    kind        TEXT NOT NULL,
    url         TEXT NOT NULL,
    entry_date  TEXT,
    fetched_at  TEXT NOT NULL,
    pages       INTEGER NOT NULL DEFAULT 0,
    truncated   INTEGER NOT NULL DEFAULT 0,
    text        TEXT NOT NULL,
    -- Whether the text was read off the page image by OCR rather than out of
    -- the PDF's text layer: a lossy derivation, which the cell manifest and
    -- every reader downstream must be able to tell from a clean extraction.
    ocr_derived INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (case_id, kind)
);

-- Dated point-in-time docket snapshots: a raw fact, one per (case, pull date).
-- The full-docket JSON (docket + entries) a normalized `cases` row cannot fully
-- capture. Backs `pull`'s change detection and is the snapshot predictors and
-- evaluators are provisioned from at prediction time.
CREATE TABLE IF NOT EXISTS snapshots (
    case_id        TEXT NOT NULL,
    snapshot_date  TEXT NOT NULL,
    payload        TEXT NOT NULL,
    PRIMARY KEY (case_id, snapshot_date)
);
CREATE INDEX IF NOT EXISTS idx_snapshots_case ON snapshots(case_id);
"""

# Per-column DDL for the `cases` table, in storage order. Mirrors the `cases`
# definition in `_SCHEMA` and drives the additive migration below; a drift test
# keeps the two in lockstep. Every column beyond the original base set carries a
# constant DEFAULT so it can be back-filled with `ALTER TABLE ADD COLUMN` on a
# populated table.
_CASES_COLUMN_DDL: dict[str, str] = {
    "case_id": "TEXT PRIMARY KEY",
    "court": "TEXT NOT NULL",
    "docket_number": "TEXT NOT NULL DEFAULT ''",
    "case_name": "TEXT NOT NULL DEFAULT ''",
    "petitioner_title": "TEXT",
    "date_filed": "TEXT",
    "date_decided": "TEXT",
    "disposition": "TEXT",
    "judges": "TEXT NOT NULL DEFAULT '[]'",
    "panel": "TEXT NOT NULL DEFAULT '[]'",
    "counsel": "TEXT NOT NULL DEFAULT '[]'",
    "parties": "TEXT NOT NULL DEFAULT '[]'",
    "attorneys": "TEXT NOT NULL DEFAULT '[]'",
    "topic": "TEXT",
    "citations": "TEXT NOT NULL DEFAULT '[]'",
    "citation_count": "INTEGER",
    "precedential_status": "TEXT",
    "opinion_text": "TEXT",
    "summary": "TEXT",
    "last_pulled": "TEXT",
    "predict_eligible": "INTEGER NOT NULL DEFAULT 0",
    "predict_excluded": "INTEGER NOT NULL DEFAULT 0",
    "originating_court": "TEXT",
    "originating_docket_number": "TEXT",
    "date_cert_granted": "TEXT",
    "date_cert_denied": "TEXT",
    "last_live_polled": "TEXT",
    "distributed_for_conference": "TEXT",
    "distribution_count": "INTEGER",
    "cvsg_date": "TEXT",
    "originating_court_name": "TEXT",
    "sample_weight": "INTEGER",
    "has_opinion": "INTEGER NOT NULL DEFAULT 0",
    "salience_score": "REAL",
    "salience_version": "TEXT",
    "salience_selected": "INTEGER NOT NULL DEFAULT 0",
    "predict_queued_at": "TEXT",
    "evaluate_queued_at": "TEXT",
    "application_kind": "TEXT",
    "interim_reading": "TEXT",
    "application_kind_wide": "TEXT",
    "response_requested": "INTEGER",
    "referred_to_court": "INTEGER",
    "amicus_briefs": "INTEGER",
    "merits_judgment": "TEXT",
    "merits_decided": "TEXT",
    "merits_brief_filed": "TEXT",
    "response_requested_at": "TEXT",
    "response_filed_at": "TEXT",
    "merits_terminated": "TEXT",
    "capital_case": "INTEGER NOT NULL DEFAULT 0",
    "opinion_enrich_attempted_at": "TEXT",
    "document_floor_probed_at": "TEXT",
    "decision_below_attempted_at": "TEXT",
    "merits_argued": "TEXT",
    "merits_decision_method": "TEXT",
    "sg_brief_filed": "TEXT",
    "call_for_response_at": "TEXT",
    "merits_brief_on_lead": "TEXT",
    "relisted_at": "TEXT",
    "argument_transcript_at": "TEXT",
    "cert_amicus_briefs": "INTEGER",
    "opening_writ": "TEXT",
    "vided_amicus": "TEXT",
    "distributed_after_call": "INTEGER",
    "argument_set_for": "TEXT",
    "response_due": "TEXT",
    "response_due_state": "TEXT",
    "conference_history": "TEXT",
}

_COLUMNS = tuple(_CASES_COLUMN_DDL)


def _migrate_cases(conn: sqlite3.Connection) -> None:
    """Back-fill `cases` columns added after the table was first created.

    `CREATE TABLE IF NOT EXISTS` leaves an existing table untouched, so a corpus
    written by an older schema is missing any column introduced since. Add each
    missing column with its declared DDL; the constant DEFAULTs keep the ALTER
    valid on populated rows. Idempotent — a current-schema table adds nothing.
    """
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(cases)")}
    for column in _COLUMNS:
        if column not in existing:
            conn.execute(f"ALTER TABLE cases ADD COLUMN {column} {_CASES_COLUMN_DDL[column]}")
    # The priors ranking, index-served for the overlap-free query (the common
    # cell shape): court equality, then the derived resolution date
    # newest-first (`resolution_date` in SQL — the petition-stage cert date on
    # SCOTUS rows, the docket decision date elsewhere; DESC puts NULLs last,
    # exactly the Python key's undated-rows-after-dated), then case_id as the
    # tie-break. Serving ORDER BY from this index is what turns the
    # whole-court-slice scan into a handful of pages on the ranged backend; a
    # test pins the query plan. Created here rather than in the base schema
    # script because it references migrated columns, which a legacy table
    # gains only in the loop above.
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_cases_priors_recency ON cases("
        "court, "
        "(CASE WHEN court = 'scotus' "
        "THEN coalesce(date_cert_granted, date_cert_denied, date_decided) "
        "ELSE date_decided END) DESC, "
        "case_id)"
    )
    # The docket-number lookup reads the live slice's SCOTUS docket numbers
    # before it pays for a scope walk (`LIVE_DOCKET_INDEX`). The live slice is a
    # small, slowly-growing minority of the SCOTUS rows, but the predicate is a
    # NULL test on a column no other index covers, so serving it from the table
    # means visiting every SCOTUS row and pulling its full payload (opinion text
    # included) to read one field. Holding exactly the live slice, in
    # (court, docket_number) order, makes the read an ordered walk of a small
    # covering index instead. Created here rather than in the base schema for
    # the same reason as the index above: its partial predicate names a migrated
    # column, which a legacy table gains only in the loop above.
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_cases_live_docket ON cases(court, docket_number) "
        "WHERE last_live_polled IS NOT NULL"
    )
    # The VIDED companion lookup (`vided_companions`) reads every row carrying
    # a VIDED key, a few hundred among millions, so a covering partial
    # index makes it one short walk rather than a table scan: on the ranged
    # backend, a few pages rather than the whole blob. Created here for the
    # same reason as the index above.
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_cases_vided_amicus "
        "ON cases(court, case_id, docket_number, vided_amicus) "
        "WHERE vided_amicus IS NOT NULL"
    )
    # The merits-judgment filter (`PriorQuery.merits_judgment`) reads only the
    # rows carrying a parsed merits judgment, a few hundred among the SCOTUS
    # scope's hundreds of thousands, so a partial index holding exactly those
    # rows, newest judgment first, makes the filter a short ordered walk; on
    # the ranged backend, a few pages rather than every row in scope. Created
    # here for the same reason as the indexes above.
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_cases_merits_judged "
        "ON cases(court, merits_decided DESC, case_id) "
        "WHERE merits_judgment IS NOT NULL"
    )


def _migrate_live_cursors(conn: sqlite3.Connection) -> None:
    """Back-fill `live_discovery_cursors` columns added after table creation.

    The cursors table's counterpart of :func:`_migrate_cases` — before
    ``frontier_serial`` the table needed no migration path. Nullable, no
    DEFAULT needed; idempotent on a current-schema table.
    """
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(live_discovery_cursors)")}
    if "frontier_serial" not in existing:
        conn.execute("ALTER TABLE live_discovery_cursors ADD COLUMN frontier_serial INTEGER")


# Per-column DDL for `events`, in storage order — mirrors the `events`
# definition in `_SCHEMA` and drives both the writers' bound column list
# (`_EVENT_COLUMNS`) and the migration below, the same one-object construction
# that keeps `cases` immune to migration gaps: a column added here cannot be
# bound without also being migrated. As with `_CASES_COLUMN_DDL`, the base
# NOT-NULL-no-DEFAULT columns could never be ALTER-added onto a populated
# table — unreachable, since every table ever created carries them from its
# CREATE TABLE.
_EVENTS_COLUMN_DDL: dict[str, str] = {
    "case_id": "TEXT NOT NULL",
    "event_id": "TEXT NOT NULL",
    "court": "TEXT NOT NULL",
    "kind": "TEXT NOT NULL",
    "stage": "TEXT",
    "moment": "TEXT",
    "title": "TEXT NOT NULL DEFAULT ''",
    "description": "TEXT",
    "docket_entry_id": "INTEGER",
    "decision_target": "TEXT NOT NULL DEFAULT 'disposition'",
    "opened_at": "TEXT",
    "resolved": "INTEGER NOT NULL DEFAULT 0",
    "resolved_without_outcome": "INTEGER NOT NULL DEFAULT 0",
    "resolved_without_outcome_reason": "TEXT",
}


def _migrate_events(conn: sqlite3.Connection) -> None:
    """Back-fill `events` columns added after table creation.

    The events table's counterpart of :func:`_migrate_cases`, driven by the
    same DDL map the writers' bound column list is built from — so a column
    the writers bind cannot miss the migration, and `_event_upsert_sql`
    naming the full column list can never fail a pre-migration blob's first
    event write again. A back-filled column starts NULL (or its constant
    DEFAULT); a pre-existing row simply carries no stage or moment until the
    next re-ingest (or the moment-stamp sweep) writes one. Idempotent on a
    current-schema table.
    """
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(events)")}
    for column, ddl in _EVENTS_COLUMN_DDL.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE events ADD COLUMN {column} {ddl}")


# Per-column DDL for `documents`, in storage order — mirrors the `documents`
# definition in `_SCHEMA` and drives both the writers' bound column list
# (`_DOCUMENT_COLUMNS`) and the migration below, the same one-object
# construction `cases` and `events` use: a column added here cannot be bound
# without also being migrated. The base NOT-NULL-no-DEFAULT columns are
# unreachable by ALTER and never need to be — every table ever created carries
# them from its CREATE TABLE.
_DOCUMENTS_COLUMN_DDL: dict[str, str] = {
    "case_id": "TEXT NOT NULL",
    "kind": "TEXT NOT NULL",
    "url": "TEXT NOT NULL",
    "entry_date": "TEXT",
    "fetched_at": "TEXT NOT NULL",
    "pages": "INTEGER NOT NULL DEFAULT 0",
    "truncated": "INTEGER NOT NULL DEFAULT 0",
    "text": "TEXT NOT NULL",
    "ocr_derived": "INTEGER NOT NULL DEFAULT 0",
}

_DOCUMENT_COLUMNS = tuple(_DOCUMENTS_COLUMN_DDL)


def _migrate_documents(conn: sqlite3.Connection) -> None:
    """Back-fill `documents` columns added after table creation.

    The documents table's counterpart of :func:`_migrate_cases`, driven by the
    same DDL map the writers' bound column list is built from. A back-filled
    column starts at its constant DEFAULT, which is the right reading for the
    derivation marker: every row written before the marker existed came off
    pypdf's text layer, so `ocr_derived = 0` states a fact rather than a
    guess. Idempotent on a current-schema table.
    """
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(documents)")}
    for column, ddl in _DOCUMENTS_COLUMN_DDL.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE documents ADD COLUMN {column} {ddl}")


# Per-column DDL for `opinions`, the per-opinion record
# (`pipeline.opinion_record`): one row per opinion in a document the Court's
# opinions listing links, keyed by the listing row (Term, listing number) and
# the opinion's order in the document. A historical decision record, like the
# case row's decision columns, written only by the `backfill-opinion-record`
# pass and read by no retrieval, provisioning or outcome path; scoring reaches
# it only through the statpack's authorship section. The table is created
# from this map and migrated by it, the same one-object construction the other
# tables use.
OPINIONS_COLUMN_DDL: dict[str, str] = {
    "term": "INTEGER NOT NULL",
    "listing_number": "TEXT NOT NULL",
    "position": "INTEGER NOT NULL",
    "docket": "TEXT NOT NULL",
    "dockets": "TEXT NOT NULL DEFAULT '[]'",
    "case_id": "TEXT",
    "case_name": "TEXT NOT NULL DEFAULT ''",
    "decided": "TEXT NOT NULL",
    "argued": "TEXT",
    "kind": "TEXT NOT NULL",
    "author": "TEXT",
    "coauthors": "TEXT NOT NULL DEFAULT '[]'",
    "joins": "TEXT NOT NULL DEFAULT '[]'",
    "scope": "TEXT",
    "words": "INTEGER NOT NULL",
    "footnote_words": "INTEGER NOT NULL DEFAULT 0",
    "word_rule": "TEXT NOT NULL",
    "lineup": "TEXT NOT NULL DEFAULT ''",
    "source_format": "TEXT NOT NULL DEFAULT ''",
    "document_url": "TEXT NOT NULL",
    "header": "TEXT NOT NULL DEFAULT ''",
    "read_at": "TEXT NOT NULL",
}


def _migrate_opinions(conn: sqlite3.Connection) -> None:
    """Create `opinions` from its DDL map, and add any column added since.

    Idempotent; a corpus written before the table existed gains it, empty, on
    its first writable connect. Only a writer's connection gets here: the
    pass's own dry run opens the blob read-only and reads a missing table as
    an empty record.
    """
    columns = ", ".join(f"{name} {ddl}" for name, ddl in OPINIONS_COLUMN_DDL.items())
    conn.execute(
        f"CREATE TABLE IF NOT EXISTS opinions ({columns}, "
        "PRIMARY KEY (term, listing_number, position))"
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_opinions_case ON opinions(case_id)")
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(opinions)")}
    for column, ddl in OPINIONS_COLUMN_DDL.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE opinions ADD COLUMN {column} {ddl}")


# Per-column DDL for `opinion_benches`, who sat on each signed decision the
# per-opinion record holds (`pipeline.opinion_record`): one row per listing row,
# keyed as `opinions` is, carrying the bench the reader seated and the Justices
# the syllabus says took no part. The one fact a decision's writings do not
# carry, and the one the merits lineups (`pipeline.merits_lineups`) need beside
# them to account for a Justice who signs nothing. Written only by the
# `backfill-opinion-record` pass, fill-only. Both lists are read only off a
# complete syllabus lineup and are NULL otherwise — "read, and participation
# not observed", never "nobody was absent" — so the row also says the pass has
# nothing left to read for the document.
OPINION_BENCHES_COLUMN_DDL: dict[str, str] = {
    "term": "INTEGER NOT NULL",
    "listing_number": "TEXT NOT NULL",
    "bench": "TEXT",
    "took_no_part": "TEXT",
    "lineup": "TEXT NOT NULL",
    "read_at": "TEXT NOT NULL",
}


def _migrate_opinion_benches(conn: sqlite3.Connection) -> None:
    """Create `opinion_benches` from its DDL map, and add any column added since.

    Idempotent, and like `opinions` reached only by a writer's connection: a
    read-only open of a blob written before the table existed reads it as empty.
    """
    columns = ", ".join(f"{name} {ddl}" for name, ddl in OPINION_BENCHES_COLUMN_DDL.items())
    conn.execute(
        f"CREATE TABLE IF NOT EXISTS opinion_benches ({columns}, "
        "PRIMARY KEY (term, listing_number))"
    )
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(opinion_benches)")}
    for column, ddl in OPINION_BENCHES_COLUMN_DDL.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE opinion_benches ADD COLUMN {column} {ddl}")


# Per-column DDL for `opinion_texts`: at most one row per document the
# per-opinion record holds (`pipeline.opinion_record`), keyed as `opinions` is,
# pointing at the content-store object that holds each of its writings' text
# (`casestore.opinion_text_key`). The text is payload, so it lives in the store
# and this row is its pointer: the object's key, digest and size, and the text
# rule it was cut under. Written only by the `backfill-opinion-record` pass,
# fill-only, after the object is stored, in the transaction that inserts the
# document's other rows or on a later pass for a document recorded without
# one. A row whose `object_key` is null says the re-read writings were not the
# stored ones, so no text was stored for them, which also ends the re-reading.
OPINION_TEXTS_COLUMN_DDL: dict[str, str] = {
    "term": "INTEGER NOT NULL",
    "listing_number": "TEXT NOT NULL",
    "object_key": "TEXT",
    "digest": "TEXT",
    "bytes": "INTEGER",
    "text_rule": "TEXT NOT NULL",
    "read_at": "TEXT NOT NULL",
}


def _migrate_opinion_texts(conn: sqlite3.Connection) -> None:
    """Create `opinion_texts` from its DDL map, and add any column added since.

    Idempotent, and like `opinions` reached only by a writer's connection: a
    read-only open of a blob written before the table existed reads it as empty.
    """
    columns = ", ".join(f"{name} {ddl}" for name, ddl in OPINION_TEXTS_COLUMN_DDL.items())
    conn.execute(
        f"CREATE TABLE IF NOT EXISTS opinion_texts ({columns}, PRIMARY KEY (term, listing_number))"
    )
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(opinion_texts)")}
    for column, ddl in OPINION_TEXTS_COLUMN_DDL.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE opinion_texts ADD COLUMN {column} {ddl}")


# Per-column DDL for `argument_sittings`: one row per argument session of an
# October Term, as the Court's transcript list heads it, keyed by the Term and
# the session's first day. Written by the live poll's transcript pass, which
# re-reads the current and previous Term's headings every cycle and upserts each
# by its key, so a widened heading takes its new last day and ``read_at`` is the
# last read; an older Term from OT2020 on is back-filled once. Metadata, not
# payload: it stays in the index blob under the corpus-split mode.
ARGUMENT_SITTINGS_COLUMN_DDL: dict[str, str] = {
    "term": "INTEGER NOT NULL",
    "start": "TEXT NOT NULL",
    "end": "TEXT NOT NULL",
    "read_at": "TEXT NOT NULL",
}


def _migrate_argument_sittings(conn: sqlite3.Connection) -> None:
    """Create `argument_sittings` from its DDL map, and add any column added since.

    Idempotent, and reached only by a writer's connection: a read-only open of
    a blob written before the table existed reads it as empty
    (:func:`argument_sittings`).
    """
    columns = ", ".join(f"{name} {ddl}" for name, ddl in ARGUMENT_SITTINGS_COLUMN_DDL.items())
    conn.execute(
        f"CREATE TABLE IF NOT EXISTS argument_sittings ({columns}, PRIMARY KEY (term, start))"
    )
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(argument_sittings)")}
    for column, ddl in ARGUMENT_SITTINGS_COLUMN_DDL.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE argument_sittings ADD COLUMN {column} {ddl}")


def upsert_argument_sittings(
    conn: sqlite3.Connection, sittings: Iterable[ArgumentSitting], *, read_at: date
) -> int:
    """Insert or replace each sitting by ``(term, start)``; returns rows written."""
    rows = [
        (sitting.term, sitting.start.isoformat(), sitting.end.isoformat(), read_at.isoformat())
        for sitting in sittings
    ]
    with conn:
        conn.executemany(
            'INSERT OR REPLACE INTO argument_sittings (term, start, "end", read_at) '
            "VALUES (?, ?, ?, ?)",
            rows,
        )
    return len(rows)


def argument_sittings(conn: ReadConnection, *, term: int | None = None) -> list[ArgumentSitting]:
    """The stored sittings, earliest first, of one Term or of all.

    A blob written before the table existed reads as holding none.
    """
    sql = 'SELECT term, start, "end" FROM argument_sittings'
    params: tuple[int, ...] = ()
    if term is not None:
        sql += " WHERE term = ?"
        params = (term,)
    try:
        rows = conn.execute(sql + " ORDER BY start", params).fetchall()
    except Exception as exc:
        # sqlite3's OperationalError locally, the ranged backend's own error type remotely.
        if "no such table" not in str(exc).lower():
            raise
        return []
    return [
        ArgumentSitting(
            term=int(row[0]), start=date.fromisoformat(row[1]), end=date.fromisoformat(row[2])
        )
        for row in rows
    ]


_DN_LABEL = re.compile(r"^NOS?\.?\s+")  # a leading "No." / "Nos." / "No " docket-number label
_DN_WHITESPACE = re.compile(r"\s+")
# A display annotation the Court appends to some docket numbers, most often
# "*** CAPITAL CASE ***". It is a flag on the case, not part of its number, and
# the two upstream channels do not agree on carrying it — so leaving it in makes
# the same docket normalize two ways and the identity join miss.
_DN_ANNOTATION = re.compile(r"\*{2,}[^*]*\*{2,}")
# The one annotation whose meaning is known, matched by its words rather than by
# the shape above, and the pair `strip_docket_annotation` /
# `is_capital_docket_number` both read. Matching the words is what keeps the
# ingest strip from eating a consolidated circuit docket string that uses `***`
# as a separator between numbers. Spacing is upstream's and not guaranteed, so it
# is matched loosely.
_DN_CAPITAL = re.compile(r"\*{2,}\s*CAPITAL\s+CASE\s*\*{2,}", re.IGNORECASE)
# Typographic dashes (en U+2013 / em U+2014) that stand in for a plain hyphen in a
# docket number, folded so a dash-variant reads as the modern Term-year form.
_DN_DASHES = {0x2013: "-", 0x2014: "-"}


def strip_docket_annotation(raw: str) -> str:
    """A docket number with the Court's ``*** CAPITAL CASE ***`` marking removed.

    Upstream serves some SCOTUS docket numbers with that marking appended —
    ``"19-1094 *** CAPITAL CASE ***"`` — and it is a flag on the case, not part of
    its number. Everything that *parses* a docket number (the Term/serial
    readers behind the fee class, the Term-year cuts, and the live channel's
    upstream addressing) reads the whole string, so a marked number parses as
    nothing at all: the strip is what makes those readers see the docket.

    The lighter sibling of :func:`normalize_docket_number`: that one folds a number
    to a comparison key (upper-cased, whitespace-free, label-stripped) for the
    identity join, while this one keeps the number as upstream spells it. That is
    what makes it safe at the **ingest write site**, where the stored value must
    stay the docket's own spelling — a consolidated ``"21-1, 21-2"`` keeps its
    comma and space, and only the marking (and the whitespace it leaves behind)
    goes. An **unmarked** value is returned byte-identical, trailing whitespace
    and double spaces included: the collapse and the trim exist to close the gap
    the marking leaves, so they run only where there was one, and a number that
    legitimately carries odd spacing is not re-spaced by every re-ingest.

    Matched by its **exact words**, not by the ``*** … ***`` shape
    :data:`_DN_ANNOTATION` reads, and the difference is why: a shape match treats
    the asterisks as delimiters and so eats whatever sits between two of them,
    which on a consolidated circuit docket string that uses ``***`` as a
    *separator* — ``"Docket 17-2737***; 17-2741***; 17-2994***; …"`` — deletes an
    entire docket number from the stored value. Tolerable in a comparison key,
    where the worst case is a missed join; not tolerable in a column that is the
    record. So the write site removes only the annotation whose wording is known,
    and anything else is stored exactly as served.

    Stripping alone would be lossy, which is why the write site pairs it with
    :func:`is_capital_docket_number`: the ``capital_case`` column carries the
    signal the marking was the only record of.
    """
    if not _DN_CAPITAL.search(raw):
        # Nothing to remove, so nothing is rewritten — not even the whitespace.
        # The collapse exists to close the gap the marking leaves behind, and
        # running it unconditionally would quietly re-space unrelated numbers
        # that legitimately carry a double space.
        return raw
    return _DN_WHITESPACE.sub(" ", _DN_CAPITAL.sub("", raw)).strip()


def is_capital_docket_number(raw: str) -> bool:
    """Whether a docket number carries the Court's ``*** CAPITAL CASE ***`` marking.

    The flag half of :func:`strip_docket_annotation`, reading exactly what that
    one removes: the two are the same rule seen from either side, so the number
    the store keeps and the flag beside it can never disagree about what was
    there. Widen them together, or not at all.
    """
    return _DN_CAPITAL.search(raw) is not None


def normalize_docket_number(raw: str | None) -> str | None:
    """Canonicalize a docket-number string for the lower-court join, or ``None``.

    Upper-cases, drops a leading ``No.`` label, folds a typographic en/em dash to a
    plain hyphen, strips a bracketing ``*** … ***`` annotation, and removes all
    whitespace, so two spellings of the *same* number compare equal
    (``"No. 21-35466"`` == ``"21-35466"``, a dash-variant Term docket reads like
    ``"01-7700"``, and ``"25-5184 *** CAPITAL CASE ***"`` == ``"25-5184"``).

    The annotation is a flag on the case, not part of its number, and the two
    upstream channels disagree about carrying it — CourtListener discovers the
    plain number while supremecourt.gov serves the annotated one. Leaving it in
    made the same docket normalize two ways, so the identity join missed and both
    channels minted a row.

    Deliberately a light, lossless normalization that yields no false matches: a
    consolidated / multi-number string (``"21-1, 21-2"``) keeps
    its punctuation and so will not match a single tracked docket — a miss, never a
    wrong link. Blank input (and a string that normalizes to empty) returns
    ``None``. Registered as the SQLite ``norm_dn`` function so the join can compare
    a stored ``docket_number`` against a normalized incoming value.
    """
    if raw is None:
        return None
    stripped = _DN_ANNOTATION.sub("", raw.strip().upper().translate(_DN_DASHES))
    text = _DN_WHITESPACE.sub("", _DN_LABEL.sub("", stripped.strip()))
    return text or None


@contextmanager
def connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open the corpus database (creating its schema), yielding a connection."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    # The lower-court join normalizes the stored docket_number with the same rule
    # the caller normalizes the incoming value, so both sides compare canonically.
    conn.create_function("norm_dn", 1, normalize_docket_number, deterministic=True)
    try:
        # Before any page exists: a fresh database is born with the ranged-read
        # page size (inert on an existing file, whose size is already fixed).
        conn.execute(f"PRAGMA page_size = {RANGED_PAGE_SIZE}")
        _apply_schema(conn)
        yield conn
    finally:
        conn.close()


def _apply_schema(conn: sqlite3.Connection) -> None:
    """Create the schema and run every additive migration — the one definition
    :func:`connect` applies in place and :func:`schema_is_current` dry-runs."""
    conn.executescript(_SCHEMA)
    _migrate_cases(conn)
    _migrate_live_cursors(conn)
    _migrate_events(conn)
    _migrate_documents(conn)
    _migrate_opinions(conn)
    _migrate_opinion_benches(conn)
    _migrate_opinion_texts(conn)
    _migrate_argument_sittings(conn)


def _schema_entries(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    """Every user schema object's ``(type, name, sql)``, in a stable order."""
    rows = conn.execute(
        "SELECT type, name, sql FROM sqlite_master "
        "WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite\\_%' ESCAPE '\\' "
        "ORDER BY rowid"
    ).fetchall()
    return [(str(r[0]), str(r[1]), str(r[2])) for r in rows]


def schema_is_current(conn: sqlite3.Connection) -> bool:
    """Whether :func:`connect` would leave ``conn``'s schema exactly as it is.

    Decided on a schema-only replica, never on ``conn``: the database's DDL is
    replayed into an empty in-memory database, the schema and migrations run
    there, and the two schemas are compared. The migrations are purely
    additive DDL, so an unchanged schema means an in-place open would not
    have changed the file either — which is what lets a read open a current
    blob strictly read-only and still see every column this code knows.

    A blob whose DDL does not replay into the replica reads as not current, so
    the caller falls back to a migrated copy rather than failing the read.
    """
    entries = _schema_entries(conn)
    replica = sqlite3.connect(":memory:")
    replica.row_factory = sqlite3.Row
    replica.create_function("norm_dn", 1, normalize_docket_number, deterministic=True)
    try:
        try:
            for _, _, sql in entries:
                replica.execute(sql)
        except sqlite3.Error:
            return False
        before = _schema_entries(replica)
        _apply_schema(replica)
        return _schema_entries(replica) == before
    finally:
        replica.close()


# The per-process migrated copies `connect_local_read` reads when the pulled blob
# predates this code's schema, keyed by the blob's identity at copy time so a blob
# that changes (a writer migrated it, a re-pull replaced it) is re-examined.
_READ_COPIES: dict[tuple[str, int, int], Path] = {}
_READ_COPIES_LOCK = threading.Lock()


def _discard_read_copies() -> None:
    for copy in _READ_COPIES.values():
        shutil.rmtree(copy.parent, ignore_errors=True)
    _READ_COPIES.clear()


atexit.register(_discard_read_copies)


def _migrated_read_copy(db_path: Path) -> Path:
    """A temporary, migrated copy of ``db_path``, made at most once per process.

    Per process, not per checkout: every ``fedcourts`` command is its own
    process, so each read command run while the blob predates the code's
    schema copies the whole blob once (about a gigabyte for the production
    corpus). A copy for an earlier state of the same file is removed when a
    new one is made, and every copy is removed at exit.
    """
    stat = db_path.stat()
    resolved = str(db_path.resolve())
    key = (resolved, stat.st_size, stat.st_mtime_ns)
    with _READ_COPIES_LOCK:
        cached = _READ_COPIES.get(key)
        if cached is not None and cached.is_file():
            return cached
        for stale in [k for k in _READ_COPIES if k[0] == resolved]:
            shutil.rmtree(_READ_COPIES.pop(stale).parent, ignore_errors=True)
        logger.warning(
            "corpus: %s predates this code's schema; reading a migrated temporary "
            "copy so the file keeps the bytes its pointer names",
            db_path,
        )
        copy = Path(tempfile.mkdtemp(prefix="fedcourts-corpus-read-")) / CORPUS_DB_FILENAME
        shutil.copyfile(db_path, copy)
        with connect(copy):
            pass
        _READ_COPIES[key] = copy
        return copy


@contextmanager
def connect_local_read(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open the local corpus file for reading, never changing its bytes.

    The read-side counterpart of :func:`connect`, for every caller that only
    reads: it sees the full current schema, as :func:`connect` would give it,
    without migrating the pulled blob in place — so the file keeps matching
    the sha256 its pointer names.

    - **The file's schema is current** (:func:`schema_is_current`): it is
      opened strictly read-only (SQLite ``mode=ro``), the common case.
    - **The file predates this code's schema** (a checkout whose code is newer
      than the published blob): a temporary copy is migrated and read
      instead, made once per process and removed at exit. Each read command
      pays one copy of the blob (time and temporary disk) for that window,
      which closes when the next writer job publishes a blob carrying the new
      schema.
    - **No file** (before a pull): an empty in-memory database with the
      current schema, so a read answers empty without creating the file.
    """
    if not db_path.exists():
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.create_function("norm_dn", 1, normalize_docket_number, deterministic=True)
        try:
            _apply_schema(conn)
            yield conn
        finally:
            conn.close()
        return
    with connect_local_unmigrated(db_path) as ro:
        current = schema_is_current(ro)
        if current:
            yield ro
    if not current:
        with connect(_migrated_read_copy(db_path)) as conn:
            yield conn


@contextmanager
def connect_maintenance(db_path: Path, *, apply: bool) -> Iterator[sqlite3.Connection]:
    """The connection a maintenance command opens: writable only for an apply.

    An apply takes :func:`connect`, which migrates the blob in place and writes
    it. A dry run takes :func:`connect_local_read`, so it reads the full current
    schema without changing the pulled file: a dry run against a blob older than
    this code reads a migrated temporary copy rather than migrating the blob, and
    the file keeps the sha256 its pointer names.
    """
    if apply:
        with connect(db_path) as conn:
            yield conn
    else:
        with connect_local_read(db_path) as conn:
            yield conn


def resolve_backend(override: CorpusBackend | None = None) -> CorpusBackend:
    """The effective read backend: an explicit override, else the setting."""
    if override is not None:
        return override
    return get_settings().corpus_backend


def resolve_read_pointer(db_path: Path) -> IndexPointer:
    """The index pointer READ paths resolve, from whichever carrier holds it.

    The out-of-band override when set, else the committed ``.ref`` file
    beside ``db_path``. The override (``Settings.corpus_pointer``) exists to read a corpus pair
    whose pointer is not committed — the staging pair — and both carriers get
    identical validation, so preferring it swaps which immutable blob is read
    and nothing else. Write paths never call this: a writer publishes the
    committed pointer, and ``corpus-push`` refuses to run while the override
    is set.
    """
    override = get_settings().corpus_pointer
    if override is not None:
        return parse_pointer_override(override)
    return read_index_pointer(find_pointer(db_path))


class ReadConnection(Protocol):
    """The read seam the retrieval/provisioning helpers require of a connection.

    ``sqlite3.Connection`` satisfies it structurally (the local backend), as
    does :class:`fedcourtsai.corpus_ranged.RangedConnection` (the ranged
    backend) — rows only need name indexing, which both provide.
    """

    def execute(self, sql: str, parameters: Sequence[object] = (), /) -> Any: ...


class RecordRow(Protocol):
    """One name-indexable result row — ``sqlite3.Row`` or the ranged ``Row``."""

    def __getitem__(self, key: str) -> Any: ...


@contextmanager
def connect_readonly(
    db_path: Path,
    *,
    backend: CorpusBackend | None = None,
    remote_url: str | None = None,
    migrate: bool = True,
) -> Iterator[ReadConnection]:
    """Open the corpus for reading via the selected backend.

    ``local`` (the default) opens the pulled file through
    :func:`connect_local_read`, which sees the current schema and never
    changes the file's bytes; ``ranged`` queries the immutable blob in place on the
    corpus remote (see :mod:`fedcourtsai.corpus_ranged`), resolving the
    committed ``.ref`` pointer next to ``db_path`` against the out-of-band
    remote URL. ``backend`` overrides the ``FEDCOURTS_CORPUS_BACKEND`` setting.
    ``migrate=False`` opens the local file strictly read-only (SQLite
    ``mode=ro``) with no schema view at all — the blob as packed, even when it
    predates this code's schema. It is for a caller that reads only columns
    every blob carries, such as the ``corpus-info`` vintage report, and never
    pays for a migrated copy; a caller that reads a column newer than the
    pulled blob keeps the default. Neither mode writes the local file.
    ``remote_url`` pins which remote the ranged read resolves against, for a
    caller whose source must not follow the ambient setting (the staging
    seeder); unset, the environment's value serves as ever.
    Writers never use this seam — they need the concrete local connection and
    always own the file.

    The ``casestore`` backend has no query surface (it serves per-case
    *provisioning* reads from content objects, not SQL), so it is rejected here — a
    command that only reads via this seam cannot serve it and must not silently fall
    back to ``local``. ``service`` is likewise rejected: it has no client-side
    connection at all — ``fedcourts query`` / ``open-events`` forward whole
    requests to the corpus query service (see :mod:`fedcourtsai.corpus_service`),
    so any other consumer inheriting that setting must fail loudly here.
    """
    effective = resolve_backend(backend)
    if effective == "casestore":
        raise ValueError(
            "the casestore backend has no queryable connection; it serves only "
            "per-case provisioning reads (see fedcourtsai.provision)"
        )
    if effective == "service":
        raise ValueError(
            "the service backend has no client-side connection; `fedcourts query` "
            "and `open-events` forward to the corpus query service "
            "(see fedcourtsai.corpus_service)"
        )
    if effective == "ranged":
        effective_remote = remote_url or get_settings().corpus_remote_url
        if effective_remote is None:
            raise RangedBackendError(
                "the ranged corpus backend needs the corpus remote URL from the "
                "environment (the same out-of-band value the workflows use)"
            )
        pointer = resolve_read_pointer(db_path)
        with connect_ranged(pointer, effective_remote) as ranged:
            yield ranged
    elif not migrate:
        with connect_local_unmigrated(db_path) as conn:
            yield conn
    else:
        with connect_local_read(db_path) as conn:
            yield conn


@contextmanager
def connect_local_unmigrated(db_path: Path) -> Iterator[sqlite3.Connection]:
    """The pulled file opened read-only, with no schema created or migrated.

    The one non-migrating local open: SQLite ``mode=ro`` refuses every write, so
    the file's bytes stay the ones its pointer names. A reader on this
    connection sees the blob as packed and must tolerate a column the blob
    predates, as the ranged backend's readers already do.
    """
    conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.create_function("norm_dn", 1, normalize_docket_number, deterministic=True)
    try:
        yield conn
    finally:
        conn.close()


def _to_record(row: CorpusRow) -> dict[str, object]:
    return {
        "case_id": row.case_id,
        "court": row.court,
        "docket_number": row.docket_number,
        "case_name": row.case_name,
        "petitioner_title": row.petitioner_title,
        "date_filed": row.date_filed.isoformat() if row.date_filed else None,
        "date_decided": row.date_decided.isoformat() if row.date_decided else None,
        "disposition": row.disposition,
        "judges": json.dumps(row.judges, sort_keys=True),
        "panel": json.dumps([m.model_dump() for m in row.panel], sort_keys=True),
        "counsel": json.dumps([c.model_dump(mode="json") for c in row.counsel], sort_keys=True),
        "parties": json.dumps(row.parties, sort_keys=True),
        "attorneys": json.dumps(row.attorneys, sort_keys=True),
        "topic": row.topic,
        "citations": json.dumps(row.citations, sort_keys=True),
        "citation_count": row.citation_count,
        "precedential_status": row.precedential_status,
        "opinion_text": row.opinion_text,
        "summary": row.summary,
        "last_pulled": row.last_pulled.isoformat() if row.last_pulled else None,
        "opinion_enrich_attempted_at": (
            row.opinion_enrich_attempted_at.isoformat() if row.opinion_enrich_attempted_at else None
        ),
        "document_floor_probed_at": (
            row.document_floor_probed_at.isoformat() if row.document_floor_probed_at else None
        ),
        "decision_below_attempted_at": (
            row.decision_below_attempted_at.isoformat() if row.decision_below_attempted_at else None
        ),
        "predict_eligible": int(row.predict_eligible),
        "predict_excluded": int(row.predict_excluded),
        "originating_court": row.originating_court,
        "originating_docket_number": row.originating_docket_number,
        "date_cert_granted": (row.date_cert_granted.isoformat() if row.date_cert_granted else None),
        "date_cert_denied": row.date_cert_denied.isoformat() if row.date_cert_denied else None,
        "last_live_polled": row.last_live_polled.isoformat() if row.last_live_polled else None,
        "distributed_for_conference": (
            row.distributed_for_conference.isoformat() if row.distributed_for_conference else None
        ),
        "distribution_count": row.distribution_count,
        "cvsg_date": row.cvsg_date.isoformat() if row.cvsg_date else None,
        "originating_court_name": row.originating_court_name,
        "sample_weight": row.sample_weight,
        "has_opinion": int(row.has_opinion),
        "salience_score": row.salience_score,
        "salience_version": row.salience_version,
        "salience_selected": int(row.salience_selected),
        "predict_queued_at": row.predict_queued_at.isoformat() if row.predict_queued_at else None,
        "evaluate_queued_at": (
            row.evaluate_queued_at.isoformat() if row.evaluate_queued_at else None
        ),
        "application_kind": row.application_kind,
        "interim_reading": row.interim_reading,
        "application_kind_wide": row.application_kind_wide,
        "response_requested": (
            int(row.response_requested) if row.response_requested is not None else None
        ),
        "referred_to_court": (
            int(row.referred_to_court) if row.referred_to_court is not None else None
        ),
        "amicus_briefs": row.amicus_briefs,
        "merits_judgment": row.merits_judgment,
        "merits_decided": row.merits_decided.isoformat() if row.merits_decided else None,
        "merits_brief_filed": (
            row.merits_brief_filed.isoformat() if row.merits_brief_filed else None
        ),
        "response_requested_at": (
            row.response_requested_at.isoformat() if row.response_requested_at else None
        ),
        "response_filed_at": (row.response_filed_at.isoformat() if row.response_filed_at else None),
        "merits_terminated": row.merits_terminated,
        "merits_argued": row.merits_argued.isoformat() if row.merits_argued else None,
        "merits_decision_method": row.merits_decision_method,
        "sg_brief_filed": row.sg_brief_filed.isoformat() if row.sg_brief_filed else None,
        "call_for_response_at": (
            row.call_for_response_at.isoformat() if row.call_for_response_at else None
        ),
        "merits_brief_on_lead": (
            row.merits_brief_on_lead.isoformat() if row.merits_brief_on_lead else None
        ),
        "relisted_at": row.relisted_at.isoformat() if row.relisted_at else None,
        "argument_transcript_at": (
            row.argument_transcript_at.isoformat() if row.argument_transcript_at else None
        ),
        "cert_amicus_briefs": row.cert_amicus_briefs,
        "opening_writ": row.opening_writ,
        "vided_amicus": json.dumps(row.vided_amicus) if row.vided_amicus else None,
        "distributed_after_call": row.distributed_after_call,
        "argument_set_for": row.argument_set_for.isoformat() if row.argument_set_for else None,
        "response_due": row.response_due.isoformat() if row.response_due else None,
        "response_due_state": row.response_due_state,
        "conference_history": (
            None
            if row.conference_history is None
            else json.dumps([step.model_dump(mode="json") for step in row.conference_history])
        ),
        "capital_case": int(row.capital_case),
    }


def _optional_date(record: RecordRow, column: str) -> date | None:
    """Read a date column that a remote blob packed under an older schema lacks.

    A default local read sees every column (``connect_local_read`` serves the
    current schema), but
    the ranged backend and a ``migrate=False`` local read serve the blob as-is,
    and their ``Row`` raises for a column the blob predates — treat that as
    unset rather than failing the row.
    """
    try:
        raw = record[column]
    except (KeyError, IndexError):
        return None
    return date.fromisoformat(raw) if raw else None


def _optional_int(record: RecordRow, column: str) -> int | None:
    """Read an integer column an older remote blob lacks (see ``_optional_date``)."""
    try:
        raw = record[column]
    except (KeyError, IndexError):
        return None
    return int(raw) if raw is not None else None


def _optional_json_list(record: RecordRow, column: str) -> list[str] | None:
    """Read a JSON-list text column an older remote blob lacks; ``None`` when empty."""
    raw = _optional_str(record, column)
    if raw is None:
        return None
    return [str(value) for value in json.loads(raw)] or None


def _optional_conference_history(record: RecordRow) -> list[ConferenceStep] | None:
    """Read ``conference_history``; ``None`` when unread, ``[]`` when read and empty."""
    try:
        raw = record["conference_history"]
    except (KeyError, IndexError):
        return None
    if raw is None:
        return None
    return [ConferenceStep.model_validate(step) for step in json.loads(raw)]


def _optional_str(record: RecordRow, column: str) -> str | None:
    """Read a text column an older remote blob lacks (see ``_optional_date``)."""
    try:
        raw = record[column]
    except (KeyError, IndexError):
        return None
    return raw if raw else None


def _optional_bool(record: RecordRow, column: str) -> bool | None:
    """Read a nullable-boolean column an older remote blob lacks (see ``_optional_date``).

    ``None`` (missing column or NULL) stays ``None`` — the never-parsed
    sentinel — rather than collapsing to ``False``, which would assert a parse
    that never happened.
    """
    raw = _optional_int(record, column)
    return bool(raw) if raw is not None else None


def _optional_float(record: RecordRow, column: str) -> float | None:
    """Read a real column an older remote blob lacks (see ``_optional_date``)."""
    try:
        raw = record[column]
    except (KeyError, IndexError):
        return None
    return float(raw) if raw is not None else None


def _from_record(record: RecordRow) -> CorpusRow:
    return CorpusRow(
        case_id=record["case_id"],
        court=record["court"],
        docket_number=record["docket_number"],
        case_name=record["case_name"],
        petitioner_title=_optional_str(record, "petitioner_title"),
        date_filed=date.fromisoformat(record["date_filed"]) if record["date_filed"] else None,
        date_decided=(
            date.fromisoformat(record["date_decided"]) if record["date_decided"] else None
        ),
        disposition=record["disposition"],
        judges=json.loads(record["judges"]),
        panel=[PanelMember(**m) for m in json.loads(record["panel"])],
        counsel=[CounselEntry(**c) for c in json.loads(_optional_str(record, "counsel") or "[]")],
        parties=json.loads(record["parties"]),
        attorneys=json.loads(record["attorneys"]),
        topic=record["topic"],
        citations=json.loads(record["citations"]),
        citation_count=record["citation_count"],
        precedential_status=record["precedential_status"],
        opinion_text=record["opinion_text"],
        summary=record["summary"],
        last_pulled=(date.fromisoformat(record["last_pulled"]) if record["last_pulled"] else None),
        opinion_enrich_attempted_at=_optional_date(record, "opinion_enrich_attempted_at"),
        document_floor_probed_at=_optional_date(record, "document_floor_probed_at"),
        decision_below_attempted_at=_optional_date(record, "decision_below_attempted_at"),
        predict_eligible=bool(record["predict_eligible"]),
        predict_excluded=bool(record["predict_excluded"]),
        originating_court=record["originating_court"],
        originating_docket_number=record["originating_docket_number"],
        date_cert_granted=_optional_date(record, "date_cert_granted"),
        date_cert_denied=_optional_date(record, "date_cert_denied"),
        last_live_polled=_optional_date(record, "last_live_polled"),
        distributed_for_conference=_optional_date(record, "distributed_for_conference"),
        distribution_count=_optional_int(record, "distribution_count"),
        cvsg_date=_optional_date(record, "cvsg_date"),
        originating_court_name=_optional_str(record, "originating_court_name"),
        sample_weight=_optional_int(record, "sample_weight"),
        has_opinion=bool(_optional_int(record, "has_opinion")),
        salience_score=_optional_float(record, "salience_score"),
        salience_version=_optional_str(record, "salience_version"),
        salience_selected=bool(_optional_int(record, "salience_selected")),
        predict_queued_at=_optional_date(record, "predict_queued_at"),
        evaluate_queued_at=_optional_date(record, "evaluate_queued_at"),
        application_kind=_optional_str(record, "application_kind"),
        interim_reading=_optional_str(record, "interim_reading"),
        application_kind_wide=_optional_str(record, "application_kind_wide"),
        response_requested=_optional_bool(record, "response_requested"),
        referred_to_court=_optional_bool(record, "referred_to_court"),
        amicus_briefs=_optional_int(record, "amicus_briefs"),
        merits_judgment=_optional_str(record, "merits_judgment"),
        merits_decided=_optional_date(record, "merits_decided"),
        merits_brief_filed=_optional_date(record, "merits_brief_filed"),
        response_requested_at=_optional_date(record, "response_requested_at"),
        response_filed_at=_optional_date(record, "response_filed_at"),
        merits_terminated=_optional_str(record, "merits_terminated"),
        merits_argued=_optional_date(record, "merits_argued"),
        merits_decision_method=_optional_str(record, "merits_decision_method"),
        sg_brief_filed=_optional_date(record, "sg_brief_filed"),
        call_for_response_at=_optional_date(record, "call_for_response_at"),
        merits_brief_on_lead=_optional_date(record, "merits_brief_on_lead"),
        relisted_at=_optional_date(record, "relisted_at"),
        argument_transcript_at=_optional_date(record, "argument_transcript_at"),
        cert_amicus_briefs=_optional_int(record, "cert_amicus_briefs"),
        opening_writ=_optional_str(record, "opening_writ"),
        vided_amicus=_optional_json_list(record, "vided_amicus"),
        distributed_after_call=_optional_int(record, "distributed_after_call"),
        argument_set_for=_optional_date(record, "argument_set_for"),
        response_due=_optional_date(record, "response_due"),
        response_due_state=_optional_str(record, "response_due_state"),
        conference_history=_optional_conference_history(record),
        capital_case=bool(_optional_int(record, "capital_case")),
    )


def _update_clause(column: str) -> str:
    """The ``ON CONFLICT`` assignment for one column, honoring its latch (if any).

    Most columns take the incoming value (``excluded``). Five latch families are
    special: channel-supplied facts (``last_pulled``, the opinion-enrichment
    walk's ``opinion_enrich_attempted_at`` cursor, the document back-fill's
    ``document_floor_probed_at`` floor probe, and the fill-in slice of
    the live-parsed signals — the conference, CVSG, invited-brief,
    call-for-response and first-relist dates, the dated interim/merits signals beside them (a
    consolidated member's lead-filed respondent brief and the post-argument
    transcript's argument day among them), the merits decision record, and the
    writ the opening petition entry names, the VIDED keys, and the
    conferences distributed after a call for response) only ever fill in, so a
    writer that
    does not carry the fact keeps what another channel stamped;
    ``distribution_count``, the interim escalation signals
    (``response_requested``, ``referred_to_court``, ``amicus_briefs``),
    the cert-stage ``cert_amicus_briefs`` count,
    the ``has_opinion`` presence bit, and the ``capital_case`` marking
    are max-latches (proceedings are append-only and the signals monotone —
    an opinion once linked is never unlinked, and only one channel can even see
    the capital marking, so the other's confident False must not erase it — so
    each only ever grows — and ``application_kind`` gets the same protection in
    TEXT form: a real reading is never wiped by a degraded parse's confident
    ``unknown``); ``counsel`` takes that TEXT latch's shape in JSON-list form,
    with ``'[]'`` in the role of ``unknown`` — an empty list only fills a gap,
    so a channel that maps no counsel keeps the live channel's per-side
    reading, while a non-empty one replaces it; ``sample_weight`` is a
    min-latch (the smaller of the stored and the incoming weight is kept, and
    a writer asserting none keeps the stored one); ``predict_excluded`` is
    owned by the scope reconcile (not an
    ingestion fact), so an upsert keeps the stored value rather than resetting
    it to the model default; the ``salience_*`` columns (the salience
    selection pass) are owned on the same keep-stored rationale; and the
    ``merits_*`` pair latches as a pair — a writer with no parse (NULL
    judgment) keeps both stored values, a fresh parse takes both, so the live
    channel's ingest-time parse and the offline backfill converge on the same
    columns without either wiping the other, while ``merits_terminated`` is
    kept unless the incoming row carries a parsed judgment, which clears it
    (one-way). ``predict_eligible``
    deliberately takes the incoming value: it is a derived mirror of the court
    predicate, so a re-ingest self-heals a stale value rather than latching it.
    """
    if column in (
        "last_pulled",
        "opinion_enrich_attempted_at",
        "document_floor_probed_at",
        "decision_below_attempted_at",
        "last_live_polled",
        "distributed_for_conference",
        "cvsg_date",
        "originating_court_name",
        "petitioner_title",
        "response_requested_at",
        "response_filed_at",
        "merits_brief_filed",
        "merits_argued",
        "merits_decision_method",
        "sg_brief_filed",
        "call_for_response_at",
        "merits_brief_on_lead",
        "relisted_at",
        "argument_transcript_at",
        "opening_writ",
        "vided_amicus",
        "distributed_after_call",
        "interim_reading",
        "argument_set_for",
    ):
        # Channel-supplied values only ever fill in: a writer that does not carry
        # the fact (a CourtListener enrichment without the live channel's
        # conference parse) must not wipe what another channel stamped. Safe for
        # exactly the columns whose degraded parse yields NULL. The dated
        # interim/merits signals qualify on the same grounds as `cvsg_date`, and
        # share its accepted exposure: their first-match parses read the
        # earliest qualifying entry, so a payload served with its head entries
        # missing can move a stored date later — accepted because a fresh parse
        # must still be able to correct a wrong date, and the open-first-moment
        # guards bound what a moved date can re-open. The decision record
        # (`merits_argued`, `merits_decision_method`) joins them on the same
        # terms: a payload that yields no reading keeps the stored one, while a
        # fresh reading — a reargument after the first argument, a decision
        # after a pending poll — takes over. It shares the exposure too: a
        # payload served without its argument entry can move `merits_argued`
        # back to an earlier argument, or read an argued per curiam as a
        # summary one — accepted for the same reason, since a fresh read must
        # be able to correct a wrong reading and nothing scored reads them.
        # `opinion_enrich_attempted_at` takes the same rule from the other side:
        # only the enrichment walk ever carries it, so every other writer's NULL
        # must preserve the cursor, while the walk's own stamp — never NULL —
        # always wins and so advances the rotation. `document_floor_probed_at`
        # is that shape again, and the latch is what makes it readable at all:
        # the probe means something only when it is compared against
        # `last_live_polled`, so a live poll that wiped it would destroy the
        # comparison at exactly the moment it is supposed to settle it.
        # `decision_below_attempted_at` is the enrichment cursor's shape again:
        # only its own pass carries it.
        # `interim_reading` is the fill-in in its plainest form: only the
        # application branch and the `reread-applications` pass carry it, a
        # pending application reads NULL, and a fresh reading of a later
        # disposing entry replaces the stored one as the registered label does.
        return f"{column}=COALESCE(excluded.{column}, cases.{column})"
    if column in (
        "distribution_count",
        "response_requested",
        "referred_to_court",
        "amicus_briefs",
        "cert_amicus_briefs",
        "has_opinion",
        "capital_case",
    ):
        # A fill-in latch is not enough here: a degraded live parse (a payload
        # served with its proceedings missing) yields a confident 0 — not NULL —
        # and 0 asserts "parsed, never distributed", so COALESCE would let it
        # wipe a stored count. Proceedings are append-only upstream: the count
        # only ever legitimately grows, so the max-latch takes every real
        # advance and rejects the regression. The interim escalation signals
        # share the property exactly (the Court does not un-request a response,
        # un-refer an application, or un-file an amicus brief), so the boolean
        # flags max-latch as 0/1 integers and the amicus count as a count. The
        # amicus count carries one qualification the other two do not: its
        # derivation is cut at the end of the disposition day, so the poll that
        # first reads a disposition date can produce a value below an earlier
        # unbounded one. The latch keeps the higher number, which is the accepted
        # cost of protecting every other row from a degraded parse — bringing such
        # a row down is a re-derivation, not a poll. The cert-stage amicus count
        # has no such fall from a poll: its cut is the first disposition entry,
        # which every later poll of the same docket reads in the same place. It
        # shares the other exposure, though: a narrower reading of an entry,
        # shipped later, cannot lower a value already latched either, and needs
        # a re-derivation to reach the stored rows.
        # `has_opinion` is the same shape again: an opinion once linked is never
        # unlinked, and every writer asserts the bit (NOT NULL, default False),
        # so a channel that does not carry the body would otherwise flip a
        # stored True back to False, dropping the case's body from `query
        # --full` hydration and weakening the presence checks that OR on the
        # bit — the max-latch keeps the bit
        # monotonic in the store the way the model validator keeps it in memory.
        # `capital_case` closes the family for the same reason from the other
        # side: only one channel serves the `*** CAPITAL CASE ***` annotation the
        # flag is read from, so every write from the channel that omits it
        # asserts a confident 0 that would otherwise erase the marking.
        return (
            f"{column}=MAX("
            f"COALESCE(excluded.{column}, cases.{column}), "
            f"COALESCE(cases.{column}, excluded.{column}))"
        )
    if column in ("application_kind", "application_kind_wide"):
        # The TEXT twin of the max-latch above: a degraded application parse
        # (proceedings missing) reads a confident 'unknown' — not NULL — so a
        # plain fill-in would let it wipe a real reading. 'unknown' only ever
        # fills a gap, and a writer with nothing to assert (NULL — a cert-form
        # or CourtListener write) keeps what the application branch stamped. A
        # real reading ('extension' / 'substantive') deliberately overwrites a
        # stored real reading: the ask clause is normally the first proceedings
        # entry of an append-only list, so a flip is rare — a parser fix, or a
        # payload served with its head entries missing whose surviving text
        # recites a companion application's ask — and letting the fresh parse
        # win is what lets a wrong stored reading self-heal.
        return (
            f"{column}=CASE "
            f"WHEN excluded.{column} IS NULL OR excluded.{column} = 'unknown' "
            f"THEN COALESCE(cases.{column}, excluded.{column}) "
            f"ELSE excluded.{column} END"
        )
    if column == "sample_weight":
        # The smaller of the stored and the incoming weight is kept, so a row
        # stored at 1 stays there, and a writer with no weight to assert (NULL)
        # preserves the stored value.
        return (
            f"{column}=MIN("
            f"COALESCE(excluded.{column}, cases.{column}), "
            f"COALESCE(cases.{column}, excluded.{column}))"
        )
    if column in (
        "predict_excluded",
        "salience_score",
        "salience_version",
        "salience_selected",
        "predict_queued_at",
        "evaluate_queued_at",
    ):
        # Owned elsewhere, so an ingestion upsert keeps the stored value: the
        # scope reconcile owns `predict_excluded` (not an ingestion fact, not
        # monotonic), the salience selection pass owns the salience columns
        # (the pass recomputes score/version and maintains the one-way
        # `salience_selected` latch), and the queue routing owns the
        # `*_queued_at` stamps — clearing one on re-ingest would let a
        # deriver's daily-retry debounce re-queue a case every cycle its
        # rotation poll touches it.
        return f"{column}=cases.{column}"
    if column == "merits_terminated":
        # A snapshot-sweep reading rather than a channel fact: no ingestion
        # writer ever has one to assert, so an upsert keeps the stored value —
        # letting it carry its NULL through would clear the sweep's finding on
        # the next poll. With one exception, keyed like the merits pair below:
        # an upsert carrying a parsed judgment clears it, because the two
        # columns never describe one row together and a read disposition
        # supersedes the no-disposition record (`set_merits_judgment` does the
        # same). The clear is one-way: an upsert that later carries no judgment
        # restores nothing.
        clause = (
            f"{column}=CASE WHEN excluded.merits_judgment IS NULL THEN cases.{column} ELSE NULL END"
        )
    elif column in ("merits_judgment", "merits_decided"):
        # The merits pair moves as a PAIR, keyed on the incoming judgment: two
        # writers stamp it through the shared parser (the live poll at ingest
        # for a granted docket, and the offline backfill via
        # `set_merits_judgment`), a writer with no parse (NULL judgment — a
        # CourtListener enrichment, a bulk row, a degraded payload) keeps both
        # stored values, and a fresh parse takes both — its `merits_decided`
        # included even when that is NULL (an undated entry), because a date
        # kept from a different entry's parse would fabricate a mismatched
        # pair. A fresh parse overwrites a stored one deliberately: the docket's
        # last judgment-shaped entry is the realized word (a granted-rehearing
        # docket restates it), the same last-entry rule the backfill applies.
        clause = (
            f"{column}=CASE WHEN excluded.merits_judgment IS NULL "
            f"THEN cases.{column} ELSE excluded.{column} END"
        )
    elif column in ("response_due", "response_due_state"):
        # The response deadline moves as a PAIR, keyed on the incoming state, the
        # merits pair's shape: a writer with no reading (a CourtListener row, a
        # payload served without its proceedings) keeps both stored values, and
        # a fresh reading takes both — its NULL date included, where a waiver or
        # a response was filed before any deadline was stated. A fill-in latch
        # would not do here, because the reading that matters most is the one
        # that ends the deadline: a filed response must replace a stored `due`.
        clause = (
            f"{column}=CASE WHEN excluded.response_due_state IS NULL "
            f"THEN cases.{column} ELSE excluded.{column} END"
        )
    elif column == "conference_history":
        # The history only grows: every live poll re-reads the whole docket, so a
        # fresh reading is a superset of the stored one. A writer with no reading
        # (NULL: a CourtListener row, an application, a payload served without
        # its proceedings) keeps it, and so does a shorter reading — a payload
        # served with entries missing — the `distribution_count` max latch's
        # shape. An equal or longer reading replaces it, so a corrected
        # classification still lands; the accepted cost, shared with the other
        # latches, is that a payload missing only a non-distribution entry (a
        # "Response Requested") can re-classify a step at the same length.
        # `json_array_length` is SQLite's built-in JSON1, deliberately relied on.
        clause = (
            f"{column}=CASE WHEN excluded.{column} IS NULL THEN cases.{column} "
            f"WHEN cases.{column} IS NULL THEN excluded.{column} "
            f"WHEN json_array_length(excluded.{column}) >= json_array_length(cases.{column}) "
            f"THEN excluded.{column} ELSE cases.{column} END"
        )
    elif column == "counsel":
        # The JSON-list twin of the fill-in latch: every writer asserts the column
        # (NOT NULL, default '[]'), so a channel that maps no counsel blocks — a
        # CourtListener REST or bulk row, whose record has no per-side blocks —
        # writes a confident '[]' rather than NULL, and a plain assignment would
        # erase what the live channel parsed. An empty incoming list therefore
        # keeps the stored one; a non-empty list, the live channel's fresh
        # re-read, always replaces it, so a corrected parse still lands. The
        # accepted cost: a docket whose upstream blocks genuinely empty out
        # keeps its last non-empty reading.
        clause = (
            f"{column}=CASE WHEN excluded.{column} = '[]' "
            f"THEN cases.{column} ELSE excluded.{column} END"
        )
    else:
        clause = f"{column}=excluded.{column}"
    return clause


# --- dual-write sink (dependency-inverted) ------------------------------------
#
# The per-case content store (fedcourtsai.casestore) mirrors each mutated case for
# the corpus split. To keep this storage module free of the S3 mirror — and free of
# an import cycle — corpus does NOT import casestore; instead casestore registers a
# sink here when it is imported (wired in fedcourtsai/__init__). No sink registered
# → dual-write off (the default) → every hook below is a pure no-op.


class MirrorSink(Protocol):
    """The dual-write callbacks casestore registers via :func:`set_mirror_sink`."""

    def mirrors_connection(self, conn: ReadConnection) -> bool:
        """Whether a write on ``conn`` may mirror at all.

        The write seams ask before every mirror call, so the sink — which knows
        which store it would write to — decides per connection: a temporary or
        scratch database is never the corpus, and its rows stay local.
        """
        ...

    def mirror_cases(self, rows: Sequence[CorpusRow]) -> None: ...

    def mirror_snapshot(
        self, case_id: str, snapshot_date: date, payload: Mapping[str, Any]
    ) -> None: ...

    def mirror_documents_for_cases(self, conn: ReadConnection, case_ids: Iterable[str]) -> None: ...

    def mirror_documents(self, documents: Sequence[CaseDocument]) -> None: ...

    def mirror_events_for_cases(self, conn: ReadConnection, case_ids: Iterable[str]) -> None: ...


_MIRROR: dict[str, MirrorSink] = {}


def set_mirror_sink(sink: MirrorSink | None) -> None:
    """Register (``None`` clears) the dual-write sink; called by casestore on import."""
    if sink is None:
        _MIRROR.pop("sink", None)
    else:
        _MIRROR["sink"] = sink


def _mirror_sink(conn: ReadConnection) -> MirrorSink | None:
    """The registered sink when a write on ``conn`` may mirror, else ``None``."""
    sink = _MIRROR.get("sink")
    if sink is None or not sink.mirrors_connection(conn):
        return None
    return sink


# --- payload read source (dependency-inverted, symmetric to the mirror sink) --
#
# Under the corpus split the bulk payloads (snapshots, documents, the opinion
# body) live only in the content store, not the blob — so the payload *reads* must
# come from the store too: change detection and document dedup in the writer,
# provisioning / back-test replay in the readers, and the opinion body that
# `query --full` emits (the one consumer that is a query-output field rather than a
# snapshot or document). casestore registers a read source here with the same
# inversion as the mirror sink (corpus never imports casestore). Every consulting
# reader checks it ONLY when `corpus_split` is on, so with the mode off every read
# is the byte-for-byte SQLite path it is today.


class PayloadReadSource(Protocol):
    """Casestore-backed payload reads, consulted under the corpus-split mode.

    Implementations must tolerate **concurrent reads**: callers keyed on
    :func:`payload_reads_offloaded` may fan document reads across worker
    threads. An implementation with non-thread-safe first-use construction
    must make that construction safe or complete it on the first (serial)
    call — callers warm it with one read before pooling, but the contract is
    the implementation's to keep.
    """

    def latest_snapshot(self, case_id: str) -> tuple[date, dict[str, Any]] | None: ...

    def snapshot_at(self, case_id: str, *, before: date) -> tuple[date, dict[str, Any]] | None: ...

    def latest_live_snapshot(self, case_id: str) -> tuple[date, dict[str, Any]] | None: ...

    def documents_for_case(self, case_id: str) -> list[CaseDocument]: ...

    def has_documents(self, case_id: str) -> bool:
        """Whether the case has any stored document, without reading their text.

        The existence probe :func:`has_documents_for_case` serves. Separate from
        :meth:`documents_for_case` because a scan that only asks *whether* a case
        is provisioned — the predict backlog's admission — would otherwise pull
        every document body over the wire per candidate, unbounded by anything
        the caller's cap controls.
        """
        ...

    def document_urls(self, case_id: str) -> dict[str, str]:
        """The case's stored kind -> url mapping, without reading any text.

        What :func:`document_urls_for_case` serves: the document-freshness
        check compares links only, so it pays the manifest alone rather than a
        read per document body.
        """
        ...

    def truncated_document_bytes(self, case_id: str) -> dict[str, int]:
        """The case's truncated documents as kind -> stored text size in bytes.

        What :func:`truncated_document_bytes_for_case` serves: which rows were
        cut and how much each kept, off the manifest alone.
        """
        ...

    def opinion_text(self, case_id: str) -> str | None: ...


_READ_SOURCE: dict[str, PayloadReadSource] = {}


def set_payload_read_source(source: PayloadReadSource | None) -> None:
    """Register (``None`` clears) the casestore payload read source (called by casestore)."""
    if source is None:
        _READ_SOURCE.pop("source", None)
    else:
        _READ_SOURCE["source"] = source


def _payload_read_source() -> PayloadReadSource | None:
    """The read source, or ``None`` unless the corpus-split mode is on AND one is
    registered — so the default path never leaves SQLite."""
    if not get_settings().corpus_split:
        return None
    return _READ_SOURCE.get("source")


def payload_reads_offloaded() -> bool:
    """Whether payload reads are served by the registered source rather than SQLite.

    The seam concurrency-sensitive callers key on: the registered
    :class:`PayloadReadSource` owes concurrent-read safety (see its contract),
    while the SQLite fallback rides the caller's connection, which must stay
    on a single thread. True exactly when a payload read source will serve
    the next read.
    """
    return _payload_read_source() is not None


def _split_mode() -> bool:
    """Whether the corpus-split write mode is on: the payload columns/tables are
    left empty (the content store is the system of record for them) so the blob
    stays a small metadata index. Off by default — the writer is unchanged."""
    return get_settings().corpus_split


def upsert_rows(conn: sqlite3.Connection, rows: list[CorpusRow]) -> int:
    """Insert or replace rows by ``case_id``; returns the number written.

    Idempotent: re-ingesting the same case overwrites its row, so every
    channel can write a case without producing duplicates.
    """
    placeholders = ", ".join("?" for _ in _COLUMNS)
    updates = ", ".join(_update_clause(c) for c in _COLUMNS if c != "case_id")
    sql = (
        f"INSERT INTO cases ({', '.join(_COLUMNS)}) VALUES ({placeholders}) "
        f"ON CONFLICT(case_id) DO UPDATE SET {updates}"
    )
    split = _split_mode()

    def _stored(row: CorpusRow) -> dict[str, object]:
        record = _to_record(row)
        if split:
            # The opinion body moves to the content store (still mirrored below via
            # the full `rows`); the index keeps only the `has_opinion` bit.
            record["opinion_text"] = None
        return record

    with conn:
        conn.executemany(sql, [tuple(_stored(r)[c] for c in _COLUMNS) for r in rows])
    if (sink := _mirror_sink(conn)) is not None:
        sink.mirror_cases(rows)
    return len(rows)


def normalize_predict_eligible(conn: sqlite3.Connection) -> int:
    """Converge the derived scope columns to the scope predicate.

    ``predict_eligible`` is a convenience mirror of ``court == 'scotus'`` (the
    prediction scope); every scope seam reads the court predicate directly, so
    correctness never depends on this. A non-SCOTUS row also sheds any stale
    ``predict_excluded`` latch — outside the reconcile's universe nothing would
    ever release it, and under ``scope=all`` a stale latch silently empties the
    case's open events. Run by the scope reconcile so rows written under an
    earlier, broader rule read consistently. Idempotent; returns rows changed.
    """
    with conn:
        changed = conn.execute(
            "UPDATE cases SET predict_eligible = (court = 'scotus') "
            "WHERE predict_eligible != (court = 'scotus')"
        ).rowcount
        changed += conn.execute(
            "UPDATE cases SET predict_excluded = 0 WHERE court != 'scotus' AND predict_excluded = 1"
        ).rowcount
        return changed


#: The rows the decision-date convergence owns: a SCOTUS petition whose cert
#: **denial** is dated but whose ``date_decided`` never took that date. A denial
#: ends the docket, so the two ordinarily name one moment
#: (``date_cert_denied``'s own contract on :class:`CorpusRow`, hedge included),
#: and the fill writes the date :func:`resolution_date` already returns for the
#: row — which is why this is a convergence and not a guess. The grant side is
#: deliberately absent: a granted docket terminates at its merits judgment, a
#: different and later date that no stored column here carries.
#:
#: Two date guards ride the predicate, and both **decline** rather than
#: propagate. A denial dated before its own filing is upstream nonsense
#: (:func:`is_date_inconsistent` — faithful, never rewritten), and copying it
#: into a second column would spread one bad pair into the ordering monitor's
#: population without making the row any more correct. A denial dated after the
#: as-of day is a clock or ingestion bug, and ``check_case_dates`` fails
#: outright on a future-dated ``date_decided``, with no baseline to absorb it —
#: so the sweep will not be the writer that creates one. Either row keeps its
#: null and converges on its own once the bad date is corrected upstream.
#:
#: Safe to inline the disposition: it is a closed-enum code constant, never user
#: input. The as-of day is bound as a parameter.
DENIAL_TERMINATION_GAP_SQL = (
    f"court = 'scotus' AND disposition = '{Disposition.denied.value}' "
    "AND date_cert_denied IS NOT NULL AND date_decided IS NULL "
    "AND (date_filed IS NULL OR date_cert_denied >= date_filed) "
    "AND date_cert_denied <= ?"
)


def denial_termination_gap_case_ids(conn: ReadConnection, *, today: date) -> list[str]:
    """The case ids :func:`converge_denial_termination_dates` would write, in id order.

    The convergence's dry run and its own write set: one query, so the count a
    maintainer reads off a plan and the rows an apply touches cannot come from
    different predicates. ``today`` is the as-of day the future-date guard reads.
    """
    cur = conn.execute(
        f"SELECT case_id FROM cases WHERE {DENIAL_TERMINATION_GAP_SQL} ORDER BY case_id",
        (today.isoformat(),),
    )
    return [str(record["case_id"]) for record in cur]


def converge_denial_termination_dates(conn: sqlite3.Connection, *, today: date) -> int:
    """Stamp a denied petition's termination date from its own denial date.

    The decision-date convergence's sole writer; returns the rows written.
    Idempotent — a converged row leaves the population, since the predicate
    requires a null ``date_decided`` — and it only ever fills a gap: no stored
    date is moved, and no date is derived that is not already in the row.

    Deliberately **not** an upsert. ``date_decided`` is a last-write-wins column
    (see :func:`_update_clause`), so this write survives only because the
    ingestion default converges the column toward the same value
    (:func:`fedcourtsai.pipeline.ingest._live_resolution` dates a denial's
    termination): without that, a Term re-walk would re-serve the row with a
    null and undo every write this made. That pairing is the whole reason the
    two land together, and it is the same discipline
    :func:`set_distribution_count` states from the other side.

    Like its ``set_*`` siblings it writes the index only, never the casestore
    mirror, so the mirrored ``case.json`` lags this column until the walker's
    next Term re-serve rewrites the row through the upsert — the standing
    caveat :mod:`fedcourtsai.casestore` registers for every direct-``UPDATE``
    writer. Nothing on the pull or live rotations re-serves a resolved denied
    row, so that re-serve is the walk's, not a poll's.
    """
    with conn:
        return int(
            conn.execute(
                "UPDATE cases SET date_decided = date_cert_denied "
                f"WHERE {DENIAL_TERMINATION_GAP_SQL}",
                (today.isoformat(),),
            ).rowcount
        )


def scotus_case_id_by_docket_number(conn: sqlite3.Connection, raw: str | None) -> str | None:
    """The existing SCOTUS row matching a Term-form docket number, or ``None``.

    The identity-reconciliation join for the live channel: the corpus
    keys on docket ids, which a supremecourt.gov record does not carry, so both
    channels reconcile on the normalized docket-number string (the same
    ``norm_dn`` rule the lower-court link join uses) before minting a row — a live
    poll enriches the CourtListener-keyed row when one exists, and CourtListener
    discovery enriches the live-keyed row when the live channel saw the petition
    first. Should two rows ever match (a pre-guard historical duplicate), the
    lowest docket id — the CourtListener-keyed row — wins deterministically.
    """
    norm = normalize_docket_number(raw)
    if norm is None:
        return None
    return _scotus_docket_number_matches(conn, "norm_dn(docket_number) = ?", (norm,)).get(norm)


def scotus_case_ids_by_docket_numbers(
    conn: ReadConnection, raws: Iterable[str | None]
) -> dict[str, str]:
    """:func:`scotus_case_id_by_docket_number` for many numbers, in one walk of the SCOTUS rows.

    Keyed by the normalized number (:func:`normalize_docket_number`), with the
    same lowest-docket-id rule. ``conn`` must carry the ``norm_dn`` function,
    which :func:`connect` registers and a caller's own read-only connection
    registers itself.
    """
    wanted = sorted({n for raw in raws if (n := normalize_docket_number(raw)) is not None})
    if not wanted:
        return {}
    marks = ",".join("?" for _ in wanted)
    return _scotus_docket_number_matches(conn, f"norm_dn(docket_number) IN ({marks})", wanted)


def scotus_case_ids_by_docket_number_prefix(conn: ReadConnection, prefix: str) -> dict[str, str]:
    """:func:`scotus_case_id_by_docket_number` for every number under ``prefix``, in one read.

    Keyed by the normalized number, with the same lowest-docket-id rule. The
    single join cannot use an index — ``norm_dn`` is a Python function — so each
    call walks every SCOTUS row; a caller resolving a whole Term's serials reads
    them once here instead of once per serial. ``prefix`` is a normalized prefix
    free of GLOB metacharacters (``"24A"``).
    """
    if any(char in prefix for char in "*?[]"):
        raise ValueError(f"not a plain docket-number prefix: {prefix!r}")
    return _scotus_docket_number_matches(conn, "norm_dn(docket_number) GLOB ?", (f"{prefix}*",))


def _scotus_docket_number_matches(
    conn: ReadConnection, predicate: str, parameters: Sequence[object]
) -> dict[str, str]:
    """Normalized docket number -> the lowest-docket-id SCOTUS row matching ``predicate``."""
    cur = conn.execute(
        "SELECT norm_dn(docket_number) AS norm, case_id FROM cases "
        f"WHERE court = 'scotus' AND {predicate}",
        tuple(parameters),
    )
    best: dict[str, str] = {}
    for record in cur:
        norm, case_id = str(record["norm"]), str(record["case_id"])
        held = best.get(norm)
        if held is None or int(case_id.rsplit("/", 1)[-1]) < int(held.rsplit("/", 1)[-1]):
            best[norm] = case_id
    return best


# The Judiciary Act of 1925 (the "Judges' Bill") made the Supreme Court's
# jurisdiction largely discretionary; matters filed before it were appeals and
# writs of error heard *as of right* and decided on the merits. A pre-1925 docket
# number is a bare sequential integer ("801"); the modern discretionary-cert era
# carries a Term-year prefix ("01-7700", "22-451", "22A123").
_DISCRETIONARY_ERA_YEAR = 1925


def is_historical_mandatory(row: CorpusRow) -> bool:
    """Whether a SCOTUS row is a pre-1925 mandatory-jurisdiction matter.

    The ``evt-petition-disposition`` event model targets the *modern discretionary
    cert* regime (a ~1% grant base rate, "granted" = the Court takes the case up).
    Pre-1925 appeals heard as of right do not fit it — for them the meaningful
    disposition is the merits outcome (affirmed / reversed), a different label — so
    the predict/evaluate scope excludes them rather than overloading one event kind
    across two regimes. Detected by the one signal their unusually sparse snapshots
    reliably carry: a **bare sequential docket number** with no Term-year prefix
    (e.g. ``801`` vs a modern ``01-7700``); a ``date_filed`` before the Judiciary
    Act of 1925 corroborates it on the rare row that carries one (these snapshots
    typically have every activity date null).

    Non-SCOTUS rows are never historical-mandatory here — the regime is a Supreme
    Court concept, and the scope gate only ever weighs SCOTUS dockets.

    The bare-number test is applied to the *normalized* docket: a great
    many historical SCOTUS dockets carry a ``No.`` label (``"No. 123"``), which a raw
    ``isdigit`` misses; :func:`normalize_docket_number` strips that, so they read as
    the bare sequential numbers they are.
    """
    if row.court != "scotus":
        return False
    docket_number = normalize_docket_number(row.docket_number) or ""
    bare_sequential = docket_number.isdigit()
    pre_discretionary = row.date_filed is not None and row.date_filed.year < _DISCRETIONARY_ERA_YEAR
    return bare_sequential or pre_discretionary


# SCOTUS docket numbers lead with a two-digit October-Term year ("01-7700" ->
# OT2001, "93-7515" -> OT1993). The century pivot is 30: a 30-99 prefix is 19xx
# and 00-29 is 20xx. The corpus demonstrably holds mid-century year-prefixed
# dockets (e.g. "68-..." petitions from OT1968), while a Term decades in the
# future cannot exist — so every prefix >= 30 must be 19xx. Good through OT2029;
# revisit the pivot before the 2030 Term.
_SCOTUS_TERM_RE = re.compile(r"^(\d{2})-\d+")

# The staleness cutoff: a still-open SCOTUS petition or application docketed in an
# October Term before this one is past any pending horizon — even a petition held for
# a merits case resolves within the Term after its own — so the corpus never recorded
# its outcome rather than the Court never reached it. A fixed year rather than one
# read off the calendar, so every scope seam (the reconcile, the audit, the cleanup
# sweep, the backlog) decides a row identically on any day. Raise it as Terms pass:
# a cutoff left behind under-catches, and the scope audit's per-Term buckets show the
# open rows it no longer reaches.
STALE_TERM_CUTOFF_YEAR = 2024

#: The exclusion reason :func:`is_stale_unresolvable` files a row under.
STALE_UNRESOLVABLE_REASON = (
    "stale unresolvable old SCOTUS petition or application "
    + f"(docketed before OT{STALE_TERM_CUTOFF_YEAR}, still open)"
)


def scotus_term_year(docket_number: str) -> int | None:
    """Parse the October-Term year from a modern SCOTUS docket number, or ``None``.

    ``"01-7700"`` -> ``2001``, ``"93-7515"`` -> ``1993``, ``"68-123"`` -> ``1968``,
    and (after normalization) ``"No. 01-7700"`` -> ``2001`` — the ``No.`` label
    dominates the historical SCOTUS dockets the raw parser used to miss. Returns
    ``None`` for anything that is not the ``YY-NNNN`` form — bare sequential
    numbers (``"801"``), application/original dockets (``"22A123"``, ``"22O141"``),
    or blank — so callers fall through rather than guess a year. Public so the
    scope audit can bucket the open events the predicate does *not* catch.
    """
    match = _SCOTUS_TERM_RE.match(normalize_docket_number(docket_number) or "")
    if match is None:
        return None
    two_digit = int(match.group(1))
    return 1900 + two_digit if two_digit >= 30 else 2000 + two_digit


def scotus_application_term_year(docket_number: str) -> int | None:
    """Parse the October-Term year from an interim application docket number.

    ``"24A1099"`` -> ``2024``, under the same century pivot as
    :func:`scotus_term_year` (a two-digit prefix >= 30 reads as 19xx). Keyed on
    the strict A-form parser, so exactly the ``YYAnnn`` form the live channel can
    address parses — historical spellings (``A-363``) return ``None`` and fall
    outside any per-Term application cut, as they carry none of the
    application-parsed columns anyway.

    Strips a display annotation first, so an annotated stored number
    (``"24A1099 *** CAPITAL CASE ***"``) reads as the Term it belongs to rather
    than falling out of every per-Term cut.
    """
    parsed = parse_scotus_application_number(strip_docket_annotation(docket_number))
    if parsed is None:
        return None
    two_digit = parsed[0]
    return 1900 + two_digit if two_digit >= 30 else 2000 + two_digit


def _survivor_order(case_id: str, observed: bool) -> tuple[bool, int, int, str]:
    """Sort key putting an observed row first, then the lowest numeric docket id."""
    tail = case_id.rsplit("/", 1)[-1]
    if tail.isdigit():
        return (not observed, 0, int(tail), case_id)
    return (not observed, 1, 0, case_id)


def duplicate_application_case_ids(conn: ReadConnection) -> frozenset[str]:
    """The SCOTUS application rows a count or rate reads past: one number, one row.

    The corpus can hold one interim application number under more than one
    ``case_id`` (two upstream docket ids for the same number, each written as
    its own row), so a reader that counts rows counts that application twice.
    Every reader whose figure is a count or rate over application numbers (the
    statpack's interim section, and with it the interim base rate; the interim
    reading census that replicates it) skips the ids this returns, so each
    number counts once. The salience pass's interim reserve picks past them
    too, so an unlatched number contends for a slot through one row.

    The key is the numeric ``(term, serial)`` pair the strict ``YYAnnn`` parse
    yields, annotation stripped and case folded (``24A09`` and ``24a9`` are one
    number) — the parse :func:`scotus_application_term_year` already reads, so a
    row this skips is one the interim section would otherwise have counted.

    The **survivor** of each group is chosen in two steps. A row the live channel
    has observed — application-parsed (``application_kind`` set) or live-polled
    (``last_live_polled`` set) — is preferred over one it has not, so a
    CourtListener stub can never displace the parsed row of the same number and
    take its ask and disposition out of the count. Among the rows left, the
    lowest numeric docket id wins, the rule the identity join
    (:func:`scotus_case_id_by_docket_number`) applies when two rows match one
    number and the one :mod:`fedcourtsai.dedupe` keeps. Where every row agrees,
    which survives moves no count; the dedupe census
    (``scripts/checks/application_duplicates.py``) lists each group's differing
    fields. Read-only: a row is skipped, never altered, and a corpus merge of
    the groups would leave this returning an empty set.
    """
    groups: dict[tuple[int, int], list[tuple[str, bool]]] = {}
    for record in conn.execute(
        "SELECT case_id, docket_number, "
        "(application_kind IS NOT NULL OR last_live_polled IS NOT NULL) AS observed "
        "FROM cases WHERE court = 'scotus' AND docket_number LIKE '%A%'"
    ):
        key = parse_scotus_application_number(
            strip_docket_annotation(str(record["docket_number"] or ""))
        )
        if key is not None:
            groups.setdefault(key, []).append((str(record["case_id"]), bool(record["observed"])))
    return frozenset(
        case_id
        for members in groups.values()
        if len(members) > 1
        for case_id, _ in sorted(members, key=lambda member: _survivor_order(*member))[1:]
    )


def is_modern_cert(row: CorpusRow) -> bool:
    """Whether a SCOTUS docket is a modern discretionary-cert petition, by form.

    The Term-prefixed ``YY-NNNN`` docket number is the post-1925 discretionary-cert
    form — the population the ``evt-petition-disposition`` model actually predicts.
    Bare sequential (pre-1925), application (``22A123``), original (``22O141``),
    and unparseable numbers all fall outside it, as does every non-SCOTUS row.
    The cert-stage base-rate cut keys on this, so the calibration anchor the
    prompts point at reflects modern grant/deny petitions rather than blending in
    historical merits-era labels.
    """
    return row.court == "scotus" and scotus_term_year(row.docket_number) is not None


def is_rule_20_writ(row: CorpusRow) -> bool:
    """Whether a docket's opening petition is a Rule 20 extraordinary writ.

    Reads the ingest-latched ``opening_writ`` column: ``rule-20`` is a petition
    for a writ of mandamus, prohibition or habeas corpus that names no
    certiorari. A certiorari petition — certiorari before judgment and a sealed
    petition captioned "In re …" included — is not one, and neither is an
    ``ambiguous`` entry naming both writs. A row whose column was never parsed
    (``None``) reads False: the predicate excludes only what the docket's own
    opening entry shows.
    """
    return row.opening_writ == "rule-20"


class MeritsProceedingRow(Protocol):
    """The three fields :func:`opens_merits_proceeding` reads.

    Structural, because the rule has to hold at both ends of the pipeline and
    the two ends carry different row models: ingestion builds a
    ``pipeline.ingest.CorpusRow`` and everything downstream reads a
    :class:`CorpusRow`. Restating the predicate against each would let the mint
    and the population that scores it drift apart — which is precisely the
    failure the rule exists to prevent.
    """

    @property
    def court(self) -> str: ...

    @property
    def date_cert_granted(self) -> date | None: ...

    @property
    def disposition(self) -> str | None: ...


def opens_merits_proceeding(row: MeritsProceedingRow) -> bool:
    """Whether a SCOTUS row's cert grant is followed by a merits proceeding.

    A cert grant date alone does not mean a merits decision follows: a GVR and a
    summary reversal are grants whose disposition rides in the cert order
    itself, so they leave nothing to argue, decide, or forecast. Both the
    judgment backfill's population and the statpack's merits section key on
    this, matching the rule that mints the open merits event
    (:data:`fedcourtsai.schemas.MERITS_PROCEEDING_DISPOSITIONS`) — a case never
    forecast at the merits stage must not enter the rate that scores merits
    forecasts, and a GVR's vacatur would otherwise count as a disturbed
    judgment by construction.
    """
    return (
        row.court == "scotus"
        and row.date_cert_granted is not None
        and row.disposition in MERITS_PROCEEDING_DISPOSITIONS
    )


def is_live_slice(row: CorpusRow) -> bool:
    """Whether a row belongs to the live/historical provenance slice.

    The slice the statpack's predictor-facing base rates aggregate over: rows
    the supremecourt.gov channel (forward poller or historical Term walker) has
    written, whose dispositions and dates come from parsed proceedings text
    rather than the frozen bulk import. ``last_live_polled`` is the marker —
    every live-channel write stamps it and the upsert COALESCE-latch means a
    later REST enrichment can never wipe it — so membership is monotonic.
    SQL pushdown uses :data:`LIVE_SLICE_SQL`.
    """
    return row.last_live_polled is not None


# The SQL form of `is_live_slice`, for pushed-down filtering.
LIVE_SLICE_SQL = "last_live_polled IS NOT NULL"


def live_slice_sql(alias: str = "") -> str:
    """:data:`LIVE_SLICE_SQL`, qualified for a query that joins another table.

    The bare constant resolves only because no other table carries the column;
    the day one does, every unqualified use starts raising *ambiguous column
    name* from a module that never mentions it. A join passes its ``cases``
    alias here instead.
    """
    return f"{alias}.{LIVE_SLICE_SQL}" if alias else LIVE_SLICE_SQL


class ResolutionDatedRow(Protocol):
    """The fields resolution timing reads — satisfied by both the storage row
    (:class:`CorpusRow`) and the ingestion row, which carry the same date facts."""

    @property
    def court(self) -> str: ...
    @property
    def date_decided(self) -> date | None: ...
    @property
    def date_cert_granted(self) -> date | None: ...
    @property
    def date_cert_denied(self) -> date | None: ...


def resolution_date(row: ResolutionDatedRow) -> date | None:
    """When the matter this row predicts actually resolved, or ``None``.

    For a SCOTUS docket the predicted event is the cert petition, whose true
    resolution moment is the petition-stage decision: the cert grant/denial date
    when the row carries one, falling back to ``date_decided``. (For a granted
    petition ``date_decided`` is the *termination* of the whole case — the merits
    judgment, months after the grant — so the cert date must win.) Everywhere
    else the docket-level decision date is the resolution.
    """
    if row.court == "scotus":
        return row.date_cert_granted or row.date_cert_denied or row.date_decided
    return row.date_decided


def case_year(row: CorpusRow) -> int | None:
    """The year a case is anchored to, from its best temporal signal, or ``None``.

    A SCOTUS row's parsed October-Term year, then ``date_filed``, then the
    :func:`resolution_date` (petition-stage cert date before the docket's
    ``date_decided``). Most corpus rows carry no full dates, so this year is the
    finest timing signal that generalizes: it is the key behind
    :func:`case_era` and the ``decided_before`` retrieval cutoff. ``None`` when
    the row carries no signal at all (the bare bulk-import shells).
    """
    if row.court == "scotus":
        year = scotus_term_year(row.docket_number)
        if year is not None:
            return year
    if row.date_filed is not None:
        return row.date_filed.year
    resolved = resolution_date(row)
    if resolved is not None:
        return resolved.year
    return None


def case_era(row: CorpusRow) -> str | None:
    """The decade bucket a case belongs to (``"1890s"``, ``"2020s"``), or ``None``.

    :func:`case_year`'s decade; ``None`` when the row carries no temporal signal,
    so consumers show a visible no-era bucket rather than guessing. Historical
    cases can thereby be base-rated against their own period even where
    ``--term`` cannot parse.
    """
    year = case_year(row)
    if year is None:
        return None
    return f"{year - year % 10}s"


#: The floor of the ``era`` vocabulary, and the reason that vocabulary is
#: enumerable at all: the federal judiciary opened under the Judiciary Act of
#: 1789, so nothing older can be dated at all. The decade rather than the year,
#: since eras are decade buckets.
FIRST_ERA_DECADE = 1780


def era_tokens(today: date | None = None) -> tuple[str, ...]:
    """Every decade token the ``era`` filter accepts, oldest first.

    :func:`case_era`'s range over a well-dated row, derived from that
    function's own arithmetic rather than typed out a second time — so the CLI
    can tell an agent that guessed a court-name era ("Roberts Court") what the
    tokens actually are, without offering a decade no row could ever carry.
    Bounded rather than open because a vocabulary is only useful printed: the
    cost is that a row carrying a date outside the window (a corrupt year, a
    docket dated into a decade that has not begun) has an era this refuses,
    which is why the refusal prints the whole list rather than just failing.
    """
    now = today if today is not None else date.today()
    return tuple(f"{decade}s" for decade in range(FIRST_ERA_DECADE, now.year + 1, 10))


#: How long after its cert grant a merits proceeding may sit with neither a
#: parsed judgment nor a recorded termination before the row reads as stale
#: rather than pending. Two October Terms, against the six-to-eighteen-month
#: grant-to-judgment window `docs/decision-model.md` states: 730 days clears
#: the far end of that window by half a Term, which covers the outliers the
#: window does not name — a case held in abeyance, or one restored for
#: reargument. One bound, two consumers: `validate`'s
#: `no_stale_unparsed_grants` check reports the class, and the merits
#: forecastability arm refuses it — a row this old is not a pending case but a
#: decided docket the record never resolved, and a forward cell on it is a
#: mislabeled backtest with unrestricted retrieval.
STALE_GRANT_DAYS = 730


def is_stale_unparsed_grant(row: CorpusRow, *, today: date) -> bool:
    """Whether a granted row's merits proceeding is stale rather than pending.

    The merits analogue of :func:`is_stale_unresolvable`: the population is
    :func:`opens_merits_proceeding` (the grants whose disposition does not
    ride in the cert order), and a member carrying neither a parsed
    ``merits_judgment`` nor a recorded ``merits_terminated``
    :data:`STALE_GRANT_DAYS` after its own grant reads as unresolvable, not
    open. The same population and bound as ``validate``'s
    ``no_stale_unparsed_grants`` check, so a row that check turns red can never
    also be spending forecast cells. The implication runs one way only: that
    check carries a named exception list
    (:data:`fedcourtsai.validate._OFF_DOCKET_TERMINAL_CASES`) for rows whose
    terminal is not on their own docket and so can never be mended, and those
    stay refused here — excepting a row says its *record* needs no mending, never
    that the case is still pending, and a forward cell on a case decided years
    ago would be a mislabeled backtest either way. Releases itself: a later
    re-fetch that latches either column takes the row out of the class.
    """
    if not opens_merits_proceeding(row):
        return False
    if row.merits_judgment is not None or row.merits_terminated is not None:
        return False
    granted = row.date_cert_granted
    return granted is not None and (today - granted).days > STALE_GRANT_DAYS


def is_stale_unresolvable(row: CorpusRow) -> bool:
    """Whether a SCOTUS row is an old petition or application the corpus can never resolve.

    Modern-format SCOTUS petitions from old Terms (e.g. ``93-7515`` -> OT1993,
    ``01-7700`` -> OT2001) and interim applications (``16A450`` -> OT2016) whose
    snapshots carry no disposition sit perpetually open because deterministic
    outcome detection has nothing to resolve them from. Left in scope, they are
    owed a **forward** forecast years after they actually resolved — a cell whose
    predictor may remember the answer, on an event whose outcome is public.
    Distinct from :func:`is_historical_mandatory`: those are *pre-1925* mandatory-
    jurisdiction matters with bare sequential numbers; these are post-1925
    dockets that are simply too old to still be pending.

    **Deliberately conservative — the scope reconcile refines it.** Caught only
    when: SCOTUS; no realized ``disposition`` and no ``date_decided`` (still open
    in the corpus); and a docket-number Term year before
    :data:`STALE_TERM_CUTOFF_YEAR`. Rows whose Term year cannot be parsed from
    the docket number (a bare number, an original docket, a labelled or
    historical application spelling) are left in scope, so the rule may
    under-catch (a stub still flags) but never drops a live modern docket.
    """
    if row.court != "scotus":
        return False
    if row.disposition is not None or row.date_decided is not None:
        return False
    term_year = scotus_term_year(row.docket_number) or scotus_application_term_year(
        row.docket_number
    )
    return term_year is not None and term_year < STALE_TERM_CUTOFF_YEAR


def is_published_opinion_unresolvable(row: CorpusRow) -> bool:
    """Whether a still-open SCOTUS row's disposition lives only in an opinion.

    Some historical ``evt-petition-disposition`` cases (observed on the
    bulk-era import) carry a **linked published opinion** (a reporter
    citation / non-zero ``citation_count`` / ``opinion_text``) but **no machine-readable
    disposition** on either the docket or the cluster and no docket entries. The outcome
    exists only in the opinion *text* — recoverable by parsing it, not by a structured
    re-ingest — and for a cert event it is a **merits** label (affirmed / reversed), not
    a cert grant/deny, so the modern discretionary-cert model cannot score it. Predict
    scope therefore excludes it.

    Complements the two siblings for the cases their docket-number tests cannot
    parse: :func:`is_stale_unresolvable` needs a parseable ``YY-NNNN`` Term year,
    and :func:`is_historical_mandatory` needs a bare sequential number or a pre-1925
    ``date_filed`` (null on these rows) — so an old, oddly-formatted docket with a
    published opinion falls through both and lands here instead.

    Safe against a live petition **by construction**: a pending cert petition has no
    published opinion yet (no citation, no ``has_opinion``), so it can never match.
    SCOTUS-only, and only while still open (no ``disposition`` and no ``date_decided``);
    a case that later gains a real disposition is released by the two-directional scope
    reconcile. The published-opinion signal mirrors ``validate._recoverable_signal``.

    Reads the ``has_opinion`` presence bit rather than ``opinion_text`` so it holds
    under the corpus split, where the opinion body moves to the content store.
    """
    if row.court != "scotus":
        return False
    if row.disposition is not None or row.date_decided is not None:
        return False
    return bool(row.citations or row.citation_count or row.has_opinion)


# SCOTUS application ("22A123", older "A-9999"), original-jurisdiction ("22O141"),
# and miscellaneous/motions ("22M75", "03M77", hyphenated "M-62") docket numbers —
# the term letter (A / O / M) marks a form that is not the modern
# discretionary-cert petition. Each form also carries a **trailing-letter**
# historical spelling — a bare number followed by the letter ("515 M", "133M",
# "979 A") — the pre-unification way the separate dockets were written. Each form
# tolerates a trailing period on the historical spelling ("22A99.") and a single
# trailing parenthetical companion — a related docket ("A-706 (98-1368)") or a
# Term annotation ("A-241 (O. T. 1995)") — which would otherwise defeat the end
# anchor; the letter is what a cert docket's ``YY-NNNN`` never carries (and the
# trailing-letter alternative requires no hyphen, so a hyphenated cert number
# can never reach it). Typographic dashes are already folded to a hyphen by
# :func:`normalize_docket_number` before these regexes see the string.
_SCOTUS_FORM_SUFFIX = r"(?:\([^()]+\))?\.?$"
# The serial may itself carry hyphens ("A-0245-12", "A14-662") and may end in a
# letter ("18A142T"). Both are real spellings on the application docket, and an
# end-anchored `\d+` misses them — which let five application rows past this rule
# and into predict scope. The letter after (or before) the digits is still what
# discriminates: a modern cert number is `YY-NNNN` with no letter anywhere, so
# widening the serial cannot reach one. Trailing digit required, so a dangling
# hyphen does not satisfy the serial.
_SCOTUS_FORM_SERIAL = r"[\d-]*\d[A-Z]?"
_SCOTUS_APPLICATION_RE = re.compile(
    r"^(?:\d{2}A"
    + _SCOTUS_FORM_SERIAL
    + r"|A-?"
    + _SCOTUS_FORM_SERIAL
    + r"|\d+A)"
    + _SCOTUS_FORM_SUFFIX
)
_SCOTUS_ORIGINAL_RE = re.compile(
    r"^(?:\d{2}O" + _SCOTUS_FORM_SERIAL + r"|\d+O)" + _SCOTUS_FORM_SUFFIX
)
_SCOTUS_MISCELLANEOUS_RE = re.compile(
    r"^(?:\d{2}M"
    + _SCOTUS_FORM_SERIAL
    + r"|M-?"
    + _SCOTUS_FORM_SERIAL
    + r"|\d+M)"
    + _SCOTUS_FORM_SUFFIX
)
# SCOTUS disbarment ("D-2464", Term-prefixed "16D2924" / "16D02977") — the
# attorney-discipline docket, same tolerances as the sibling letter forms.
_SCOTUS_DISBARMENT_RE = re.compile(
    r"^(?:\d{2}D"
    + _SCOTUS_FORM_SERIAL
    + r"|D-?"
    + _SCOTUS_FORM_SERIAL
    + r"|\d+D)"
    + _SCOTUS_FORM_SUFFIX
)
# The spelled-out original-jurisdiction ("No. 155, Orig." / "155, Original.") and
# miscellaneous ("No. 33, Misc." — the pre-1971 separate docket, merged into the
# unified numbering at OT1970) markers — the text-form counterparts of the numeric
# letter forms, tells a cert docket's `YY-NNNN` never carries.
_SCOTUS_ORIGINAL_TEXT_RE = re.compile(r"ORIG")
_SCOTUS_MISC_TEXT_RE = re.compile(r"MISC")


def is_scotus_application_form(docket_number: str | None) -> bool:
    """Whether a SCOTUS docket number is an interim application, in any spelling.

    The tolerant recognizer — ``22A123``, older ``A-9999`` / ``A-706 (98-1368)``,
    trailing-letter serials — where
    :func:`fedcourtsai.supremecourt.parse_scotus_application_number` is strict:
    this has to *recognize* every spelling an application might carry so none is
    ever treated as a cert docket (scope exclusion, and the cert-rule outcome
    guard in :mod:`fedcourtsai.pipeline.outcome`), while the strict parser has
    to *address* one on the upstream JSON endpoint. Callers gate on
    ``court == "scotus"`` themselves — the form is meaningless elsewhere.
    """
    dn = normalize_docket_number(docket_number) or ""
    return bool(_SCOTUS_APPLICATION_RE.match(dn))


def is_non_cert_scotus_form(row: CorpusRow) -> bool:
    """Whether a SCOTUS docket is a non-predictable letter-form matter.

    An **original-jurisdiction** case (``22O141`` numeric, or its spelled-out
    ``No. 155, Orig.`` / ``Original`` form — e.g. a State-v-State dispute), a
    **miscellaneous** docket (``22M75`` / ``03M77``, hyphenated ``M-62``,
    trailing-letter ``515 M`` — the motions docket, e.g. leave to file out of
    time — or the pre-1971 ``No. 33, Misc.`` separate docket, merged into the
    unified numbering at OT1970), and the non-substantive slice of the
    **application** docket (``22A123``, older ``A-9999``, with or without a
    parenthetical companion like ``A-706 (98-1368)``) are not a form any
    predict path targets: an original case's disposition is a merits judgment,
    a motions docket's a procedural leave, and a time-extension application is
    single-Justice routine that no fact about the case moves. So predict scope
    excludes them (as it does the pre-1925 mandatory-jurisdiction regime),
    keyed on the term letter (``A`` / ``O`` / ``M``) or the ``Orig`` / ``Misc``
    marker that a cert docket's ``YY-NNNN`` never carries. SCOTUS-only.

    An application docket is **spared when — and only when — its latched
    ``application_kind`` reads ``substantive``** (a stay, an injunction, a
    vacatur: the interim predict scope, per
    :func:`fedcourtsai.pipeline.interim_signals.is_predictable_application`).
    An extension stays excluded, and so does an application whose ask was never
    read or could not be (``application_kind`` ``None`` / ``unknown``) — a
    parser gap must shrink coverage visibly, never admit a matter of unknown
    character into a scored population. The two-directional scope reconcile
    releases a latched application when a later poll latches the substantive
    reading. A historical spelling the live channel cannot address
    (``A-9999``) never carries the parse, so it stays excluded for free.

    Conservative — outside the application spare it matches on format alone, so
    it never catches a modern cert petition (which carries a hyphen, no letter
    and no ``Orig``/``Misc`` marker).
    """
    if row.court != "scotus":
        return False
    if is_scotus_application_form(row.docket_number):
        return row.application_kind != ApplicationKind.substantive.value
    dn = normalize_docket_number(row.docket_number) or ""
    return bool(
        _SCOTUS_ORIGINAL_RE.match(dn)
        or _SCOTUS_MISCELLANEOUS_RE.match(dn)
        or _SCOTUS_ORIGINAL_TEXT_RE.search(dn)
        or _SCOTUS_MISC_TEXT_RE.search(dn)
    )


def is_ifp_petition(row: CorpusRow) -> bool:
    """Whether a SCOTUS cert docket is a pro se / in-forma-pauperis petition.

    Fee class is carried in the docket serial: the paid docket numbers from 1 and
    the IFP docket from ``IFP_SERIAL_BASE`` (5001), so a modern Term-form number
    whose serial is at or above the base is an IFP petition. A documented scope
    decision (see ``docs/salience.md``): IFP petitions are excluded from the
    predict tournament up to a merits grant — the salience gate spends the
    fundable slice on the paid cert docket, and the scope rule itself is
    :func:`is_ungranted_ifp_petition`, which readmits the granted ones. IFP
    grants are rare but non-zero (Gideon arrived IFP), so this is a deliberate,
    recorded choice, not a claim IFP cases never matter. This predicate stays
    the fee-class reading every stratum and cut keys on, grant or no grant.
    Keyed on the parsed serial, so it fires only on a genuine cert
    docket (applications / original / miscellaneous forms do not parse). SCOTUS-only.

    Strips a display annotation before parsing: an annotated number parses as
    nothing, and "does not parse" reads here as *paid*, so leaving it in would
    invert the exclusion on exactly the annotated rows whose serial is in the
    IFP range.
    """
    if row.court != "scotus":
        return False
    parsed = parse_scotus_docket_number(strip_docket_annotation(row.docket_number))
    return parsed is not None and parsed[1] >= IFP_SERIAL_BASE


def is_ungranted_ifp_petition(row: CorpusRow) -> bool:
    """Whether an IFP cert docket stays outside predict scope: every one but a merits grant.

    The predict-scope reading of :func:`is_ifp_petition`. The exclusion is a
    cert-stage funding decision — the salience gate spends the fundable slice on
    the paid petition docket — so it holds for an IFP petition at every point
    up to the grant, and stops holding once the grant opens a merits proceeding
    (:func:`opens_merits_proceeding`). From there the case is the Court's own
    selection, the merits stream sits outside the salience gate, and the merits
    baseline already pools IFP grants in its ``parsed`` denominator, so
    excluding them would score a paid-only forecast population against a
    pooled rate. A GVR or summary reversal on an IFP docket opens no merits
    proceeding and stays excluded.

    Readmitting the case leaves its cert stage untouched: a grant resolves the
    petition, so no cert cell is ever owed on it, and the cert-stage baselines
    read the paid fee-class cut rather than this rule. The rule is two-way like
    every row predicate here — a docket re-resolved off the grant family leaves
    scope again on the next scope reconcile.
    """
    return is_ifp_petition(row) and not opens_merits_proceeding(row)


def is_salience_deferred(row: CorpusRow) -> bool:
    """Whether a scored case was *not* selected into the tournament slice.

    The read side of the salience gate (see ``docs/salience.md``): the selection
    pass scores every in-scope case — cert petitions into the per-conference
    cohorts, substantive applications against the interim reserve quota — and
    latches ``salience_selected`` on the fundable slice. A row that has been **scored**
    (``salience_version`` set) but **not selected** is deferred — dropped from the
    predict matrix and the pull queue this round, but never pruned (this is *not*
    an out-of-scope reason, so ``cleanup-out-of-scope-predictions`` leaves its
    committed predictions alone). **Fail-open**: a row with no
    ``salience_version`` has not been scored — the pass may never have run, or run
    after this row — so it is treated as selected, never stranded. A pure row
    predicate, distinct from the destructive hard-scope exclusion.
    """
    return row.salience_version is not None and not row.salience_selected


def has_open_merits_event(conn: ReadConnection, case_id: str) -> bool:
    """Whether a case carries an open merits-stage event.

    The **funding bypass** the salience seams consult: a case only reaches this
    state after the Court has granted it, which is the Court's own selection
    signal and a far stronger one than the gate's. The cert-stage funding
    question — which of ~1,500 petitions is worth a forecast — simply does not
    apply to a population of ~65 grants a Term, so a petition that missed the
    cap must still be forecast at the merits stage.

    Deliberately **not** a salience-column read. The gate stays a cert
    construct: `salience_selected` keeps meaning "spent tournament budget at
    cert", and latching it on granted rows to get this effect would corrupt the
    one reading it is documented to carry (``docs/salience.md``).
    """
    cur = conn.execute(
        "SELECT 1 FROM events WHERE case_id = ? AND resolved = 0 AND stage = ? LIMIT 1",
        (case_id, Stage.merits.value),
    )
    return cur.fetchone() is not None


def merits_open_case_ids(conn: ReadConnection) -> set[str]:
    """Every case id carrying an open merits-stage event.

    The bulk form of :func:`has_open_merits_event`, for a caller that walks the
    whole SCOTUS table and would otherwise issue a point query per row. Served
    by the partial open-events index, so it reads a small ordered slice rather
    than scanning the table.
    """
    cur = conn.execute(
        "SELECT DISTINCT case_id FROM events WHERE resolved = 0 AND stage = ?",
        (Stage.merits.value,),
    )
    return {str(record["case_id"]) for record in cur}


def is_disbarment_docket(row: CorpusRow) -> bool:
    """Whether a still-open SCOTUS docket is a disbarment (attorney-discipline) matter.

    The Court's disbarment docket — ``No. D-2464``, or the Term-prefixed spelling
    ``16D2924`` / ``16D02977`` (October-Term year + the same ``D`` sequence, whose
    numbers continue the plain ``D-####`` series) — disciplines members of the
    Court's bar, typically reciprocally after state-court discipline. Its
    disposition is a disbarment order, not the cert grant/deny the
    ``evt-petition-disposition`` model calibrates on, so predict scope excludes
    it, keyed on the ``D`` form letter a cert docket's ``YY-NNNN`` never carries
    (same period / parenthetical / dash tolerances as the sibling letter forms).

    Same guards as the siblings: SCOTUS-only, and only while the row is still
    open (no ``disposition`` and no ``date_decided``) — a resolved row carries
    ground truth and is never this rule's business, and the two-directional
    scope reconcile releases a latched row that later resolves. Format-only
    otherwise, so it can never catch a live cert petition.
    """
    if row.court != "scotus":
        return False
    if row.disposition is not None or row.date_decided is not None:
        return False
    dn = normalize_docket_number(row.docket_number) or ""
    return bool(_SCOTUS_DISBARMENT_RE.match(dn))


# Separators a consolidated multi-docket string joins its members with:
# "No. 155; No. 156", "Nos. 522, 523, 524", "Nos. 155 and 156", "155 & 156".
_CONSOLIDATED_SEPARATORS = re.compile(r";|,|&|\band\b", re.IGNORECASE)


def consolidated_docket_members(raw: str) -> list[str] | None:
    """The member docket numbers of a consolidated multi-docket string, or ``None``.

    Splits the **raw** string on the separators and normalizes each member
    individually (so a per-member ``No.`` / ``Nos.`` label is stripped), keeping
    the non-empty results. ``None`` when the string is not consolidated — no
    separator, or fewer than two members survive — so the single-docket
    predicates own it. Deliberately a *scope* reader, not a join key:
    :func:`normalize_docket_number` keeps refusing multi-number strings for the
    lower-court join (a miss, never a wrong link), while the scope predicates may
    classify the members it refuses to match.
    """
    if not raw or not _CONSOLIDATED_SEPARATORS.search(raw):
        return None
    members = [normalize_docket_number(part) for part in _CONSOLIDATED_SEPARATORS.split(raw)]
    found = [member for member in members if member]
    return found if len(found) >= 2 else None


def is_consolidated_out_of_scope(row: CorpusRow) -> bool:
    """Whether a consolidated SCOTUS docket's members all classify out of scope.

    A consolidated row carries several docket numbers in one string, so no
    single-number predicate can read it. This rule splits the members
    (:func:`consolidated_docket_members`) and runs **each member through the
    existing single-docket predicates** on a copy of the row: the row leaves
    predict scope only when *every* member agrees — all bare-sequential numbers
    (the pre-1925 mandatory-jurisdiction regime), all stale Term years
    on a still-open row, or all non-cert letter forms
    (:func:`is_non_cert_scotus_form` — e.g. the consolidated miscellaneous
    pair ``No. 99M81; No. 99M82`` or application pair ``A-363; A-366``). Any
    disagreement, or any member the predicates cannot read, keeps the row in
    scope and visible in the audit's unclassified bucket — conservative like
    every sibling: it can under-catch, never drop a live consolidated petition
    (whose members parse to recent Terms and match no branch). SCOTUS-only.
    """
    if row.court != "scotus":
        return False
    members = consolidated_docket_members(row.docket_number)
    if members is None:
        return False
    member_rows = [row.model_copy(update={"docket_number": member}) for member in members]
    return (
        all(is_historical_mandatory(member) for member in member_rows)
        or all(is_stale_unresolvable(member) for member in member_rows)
        or all(is_non_cert_scotus_form(member) for member in member_rows)
    )


def is_date_inconsistent(row: CorpusRow) -> bool:
    """Whether a case's filing/decision dates are internally inconsistent.

    ``date_decided`` before ``date_filed`` — a case that looks decided before it was
    filed. A faithful but nonsensical CourtListener ordering the validation monitor
    tracks *without* rewriting; such a case cannot yield a meaningful
    prediction, so the predict scope excludes it. Court-agnostic (the malformation is
    not SCOTUS-specific). This does **not** weaken the monitor — the validation check
    still counts these rows; only prediction skips them.

    One arm of the pairing can be derived rather than served: a denied SCOTUS
    petition takes its ``date_decided`` from its own ``date_cert_denied``
    (:func:`converge_denial_termination_dates`), so a docket whose upstream
    ``date_filed`` postdates the denial entry matches here. The disagreement is
    still upstream's — both dates come from the record — but the rows it catches
    are then denials, which is worth knowing when reading a climb in the count.
    """
    return (
        row.date_filed is not None
        and row.date_decided is not None
        and row.date_decided < row.date_filed
    )


def is_bare_import_profile(row: CorpusRow) -> bool:
    """Whether a SCOTUS row carries none of the fields the sibling predicates key on.

    The bulk import leaves a class of historical opinion-import dockets with an
    **empty docket number, null dates, no disposition, and no citation/opinion
    fields** — exactly the row fields every other exclusion predicate tests — so
    they fall through all of them. This profile is one half of
    :func:`is_bare_opinion_import`; alone it is *not* an exclusion
    signal, because a row this empty could also be a malformed but genuinely live
    case. The other half — the latest snapshot linking a published opinion
    cluster — is what marks it as a decided historical matter.
    """
    if row.court != "scotus":
        return False
    if normalize_docket_number(row.docket_number):
        return False
    if row.date_filed is not None or row.date_decided is not None or row.disposition is not None:
        return False
    return not (row.citations or row.citation_count or row.has_opinion)


def snapshot_links_opinion_cluster(payload: Mapping[str, Any]) -> bool:
    """Whether a docket snapshot links at least one opinion cluster.

    CourtListener dockets carry a ``clusters`` list of opinion-cluster URLs; a
    non-empty list means a published opinion exists for the docket — the decided
    signal a bare bulk-import row itself does not carry.
    """
    return bool(payload.get("clusters"))


def is_bare_opinion_import(row: CorpusRow, snapshot: Mapping[str, Any] | None) -> bool:
    """Whether a row is a bare bulk-import docket whose snapshot links an opinion.

    The profile of a historical opinion-import docket: every row field the sibling
    exclusion predicates key on is empty (:func:`is_bare_import_profile`), while
    the latest snapshot **links an opinion cluster** — the decision is published,
    so the matter resolved long ago, but the petition-stage facts a cert
    prediction needs were never imported. Predicting such a case only ever emits
    the raw base rate, so predict scope excludes it.

    Safe against a live petition by construction, like the sibling
    :func:`is_published_opinion_unresolvable`: a pending case has no published
    opinion cluster to link. Two-directional like every latched exclusion — a
    later re-ingest that fills in real petition-stage facts (a docket number, a
    filing date) breaks the bare profile and the scope reconcile releases the
    latch. Needs the snapshot, so it cannot join the row-only
    ``OUT_OF_SCOPE_RULES``; :func:`out_of_scope_reason_full` applies it wherever
    the corpus is at hand, and row-only seams see it through ``predict_excluded``.
    """
    return (
        is_bare_import_profile(row)
        and snapshot is not None
        and (snapshot_links_opinion_cluster(snapshot))
    )


BARE_OPINION_IMPORT_REASON = "bare bulk-import row whose snapshot links a published opinion cluster"


# Each (predicate, reason) the predict-scope gate excludes a case on from the row
# alone — shared by every enforcement seam via :func:`out_of_scope_reason` /
# :func:`out_of_scope_reason_full`, so an exclusion that lands here is enforced at
# every point. Snapshot-aware exclusions (the bare opinion-import rule) cannot live
# in this row-only list; they are applied by :func:`out_of_scope_reason_full`.
OUT_OF_SCOPE_RULES: list[tuple[Callable[[CorpusRow], bool], str]] = [
    (is_historical_mandatory, "pre-1925 mandatory-jurisdiction matter"),
    (is_stale_unresolvable, STALE_UNRESOLVABLE_REASON),
    (
        is_published_opinion_unresolvable,
        "published opinion but no machine-readable cert disposition",
    ),
    (
        is_non_cert_scotus_form,
        "non-substantive SCOTUS application / original-jurisdiction docket — "
        + "not a predictable form",
    ),
    (
        is_ungranted_ifp_petition,
        "in-forma-pauperis petition — a documented predict-scope exclusion",
    ),
    (
        is_disbarment_docket,
        "SCOTUS disbarment docket — attorney discipline, not discretionary cert",
    ),
    (
        is_consolidated_out_of_scope,
        "consolidated docket whose members all classify out of scope",
    ),
    (is_date_inconsistent, "internally inconsistent dates — decided before filed"),
]


def out_of_scope_reason(row: CorpusRow) -> str | None:
    """The first exclusion reason matching ``row``, or ``None`` if it is in predict scope.

    Row-only: applies just the predicates a :class:`CorpusRow` can answer.
    Callers holding a corpus connection should prefer
    :func:`out_of_scope_reason_full`, which adds the snapshot-aware rules; a seam
    without the corpus sees those through the ``predict_excluded`` latch instead.
    """
    for predicate, reason in OUT_OF_SCOPE_RULES:
        if predicate(row):
            return reason
    return None


def out_of_scope_reason_full(conn: ReadConnection, row: CorpusRow) -> str | None:
    """Every exclusion reason a corpus connection can evaluate, or ``None`` if in scope.

    The row rules (:func:`out_of_scope_reason`) plus the snapshot-aware bare
    opinion-import rule (:func:`is_bare_opinion_import`), which needs the case's
    latest snapshot. The one reason evaluator for every seam that holds the
    corpus — the scope reconcile, the scope audit, the cleanup sweep, the pull
    queue gate, and the matrix backstop. The snapshot is fetched only for rows
    matching the bare profile, so the common case costs nothing extra.
    """
    reason = out_of_scope_reason(row)
    if reason is not None:
        return reason
    if is_bare_import_profile(row):
        snap = latest_snapshot(conn, row.case_id)
        if snap is not None and snapshot_links_opinion_cluster(snap[1]):
            return BARE_OPINION_IMPORT_REASON
    return None


def get_row(conn: ReadConnection, case_id: str) -> CorpusRow | None:
    """Fetch a single case row, or ``None`` if it is not in the corpus."""
    cur = conn.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
    record = cur.fetchone()
    return _from_record(record) if record is not None else None


def count(conn: ReadConnection) -> int:
    """Number of rows currently in the corpus."""
    cur = conn.execute("SELECT COUNT(*) AS n FROM cases")
    return int(cur.fetchone()["n"])


def iter_rows(
    conn: ReadConnection,
    *,
    court: str | None = None,
    disposition: Disposition | None = None,
    resolved: bool | None = None,
    live_slice: bool | None = None,
) -> Iterator[CorpusRow]:
    """Yield rows in ``case_id`` order, optionally filtered by court, disposition,
    resolution, or live-slice membership.

    The filters cover the common retrieval and back-test selections; richer
    querying (by judge, topic, citation, or semantic similarity) is layered on
    top of this same store. ``resolved`` keeps only rows carrying (``True``) or
    lacking (``False``) a realized disposition **label** — deliberately narrower
    than ``retrieve_priors``' resolved reading (which also counts a decision
    date), because this seam's consumers (the prior-vote index, disposition
    aggregation) need the label itself — pushed into SQL so a consumer of the
    small resolved slice never pays a full-corpus scan. ``live_slice`` is the
    same trade for :func:`is_live_slice` (via :data:`LIVE_SLICE_SQL`): the slice
    is a low-percent sliver of a corpus whose SCOTUS half runs to hundreds of
    thousands of bulk-import rows, so a pass that only wants it must not
    hydrate every one of them to discard it in Python.
    """
    clauses: list[str] = []
    params: list[object] = []
    if court is not None:
        clauses.append("court = ?")
        params.append(court)
    if live_slice is not None:
        clauses.append(LIVE_SLICE_SQL if live_slice else f"NOT ({LIVE_SLICE_SQL})")
    if disposition is not None:
        clauses.append("disposition = ?")
        params.append(Disposition(disposition).value)
    if resolved is not None:
        clauses.append("disposition IS NOT NULL" if resolved else "disposition IS NULL")
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    cur = conn.execute(f"SELECT * FROM cases{where} ORDER BY case_id", params)
    for record in cur:
        yield _from_record(record)


def set_predict_excluded(conn: sqlite3.Connection, case_id: str, excluded: bool) -> None:
    """Set a case's out-of-scope latch. The scope reconcile's sole writer.

    Owned here rather than through ``upsert_rows`` so ingestion never disturbs it
    (the upsert keeps the stored value — see :func:`_update_clause`) and so the
    reconcile can both set and clear it as a case leaves or re-enters scope.
    """
    with conn:
        conn.execute(
            "UPDATE cases SET predict_excluded = ? WHERE case_id = ?", (int(excluded), case_id)
        )


def set_salience_scores(
    conn: sqlite3.Connection, scores: Mapping[str, float], version: str
) -> None:
    """Stamp the salience score and version on each case. The salience pass's writer.

    Owned here rather than through ``upsert_rows`` so ingestion never disturbs the
    columns (the upsert keeps the stored value — see :func:`_update_clause`). A
    single transaction over the whole in-scope set, which the pass rescores every
    run.
    """
    with conn:
        conn.executemany(
            "UPDATE cases SET salience_score = ?, salience_version = ? WHERE case_id = ?",
            [(score, version, case_id) for case_id, score in scores.items()],
        )


def refuse_salience_scores(conn: sqlite3.Connection, case_ids: Iterable[str], version: str) -> None:
    """Stamp the active version with no score on each case its segment refuses.

    The salience pass's writer for an in-scope row outside the active
    version's segment. The version marks the row as decided under it, so
    :func:`is_salience_deferred` reads an unlatched one as deferred rather
    than failing open, and a score another version wrote does not survive
    into a column that holds the active version's view alone. The latch is
    left as it stands.
    """
    with conn:
        conn.executemany(
            "UPDATE cases SET salience_score = NULL, salience_version = ? WHERE case_id = ?",
            [(version, case_id) for case_id in case_ids],
        )


def latch_salience_selected(conn: sqlite3.Connection, case_ids: Iterable[str]) -> None:
    """Latch ``salience_selected`` on each case. One-way (0->1): only ever sets, never clears.

    The salience selection pass's sole writer of the latch. Monotonicity lives here
    — the SQL only assigns 1 — so a case selected once stays selected and its
    committed prediction is never stranded, and re-running the pass converges.
    The one sanctioned clear is :func:`unlatch_salience_selected` — a
    maintainer-run migration, never any pass on a schedule.
    """
    with conn:
        conn.executemany(
            "UPDATE cases SET salience_selected = 1 WHERE case_id = ?",
            [(case_id,) for case_id in case_ids],
        )


def latch_merits_brief_on_lead(conn: sqlite3.Connection, case_id: str, filed: date) -> None:
    """Fill in ``merits_brief_on_lead`` on one case, keeping a date already stored.

    The live poll's writer for a consolidated member, whose respondent brief is
    read off the lead docket rather than the member's own payload, so it lands
    beside the row upsert rather than through it. Stricter than the column's
    upsert clause, which lets an incoming date replace a stored one: here the
    first brief the attribution reads is the moment, and a later read never
    moves it. Like the ``set_*`` writers, a direct ``UPDATE`` of the index and
    never the casestore mirror.
    """
    with conn:
        conn.execute(
            "UPDATE cases SET merits_brief_on_lead = COALESCE(merits_brief_on_lead, ?) "
            "WHERE case_id = ?",
            (filed.isoformat(), case_id),
        )


def latch_argument_transcript_at(conn: sqlite3.Connection, case_id: str, argued: date) -> None:
    """Fill in ``argument_transcript_at`` on one case, keeping a date already stored.

    The live poll's transcript pass is the writer: the transcript comes off the
    Court's per-Term list rather than the docket payload, so it lands beside the
    row upsert rather than through it, as :func:`latch_merits_brief_on_lead` does
    and for the same reason. The first transcript stored opens the moment, so a
    reargument's later transcript never moves it. A direct ``UPDATE`` of the
    index and never the casestore mirror.
    """
    with conn:
        conn.execute(
            "UPDATE cases SET argument_transcript_at = COALESCE(argument_transcript_at, ?) "
            "WHERE case_id = ?",
            (argued.isoformat(), case_id),
        )


def unlatch_salience_selected(conn: sqlite3.Connection, case_ids: Iterable[str]) -> None:
    """Clear ``salience_selected`` on each case — the latch's one sanctioned exception.

    The live pass's latch is one-way by design; this writer exists solely for
    the deliberate, maintainer-run reconcile
    (:func:`fedcourtsai.pipeline.salience.unlatch_overselected`) that shrinks
    the standing overhang a capacity resize leaves behind. Nothing on a
    schedule calls it, and a committed prediction on an unlatched case stays
    committed — the case merely stops earning future cells.
    """
    with conn:
        conn.executemany(
            "UPDATE cases SET salience_selected = 0 WHERE case_id = ?",
            [(case_id,) for case_id in case_ids],
        )


def set_merits_judgment(
    conn: sqlite3.Connection, case_id: str, judgment: Judgment, decided: date | None
) -> None:
    """Stamp the parsed merits judgment (and its entry date) on one granted case.

    The merits backfill pass's sole writer. Owned here rather than through
    ``upsert_rows`` so ingestion never disturbs the columns (the upsert keeps
    the stored value — see :func:`_update_clause`): the judgment is parsed from
    a stored snapshot's disposition entry, not supplied by a channel. Overwrites
    forward — a re-run with a corrected parser self-heals a stored reading —
    and never clears the pair: the pass simply does not call this for a case
    whose snapshot no longer matches.

    It does clear ``merits_terminated``, as the ingestion upsert does on a
    parsed judgment (:func:`_update_clause`). The two columns never describe
    one row together: a termination says the proceeding ended with no
    disposition to read, so a disposition read from the same docket
    supersedes it — the mandate notation (``judgment-issued``) a docket's
    unparsed disposition entry left as its only readable word is the usual
    case — and leaving it would keep the row out of every reader that counts a
    terminated row apart. The clear is one-way: a parse later retracted leaves
    the judgment in place (the pass never clears a pair) and restores no
    termination.
    """
    with conn:
        conn.execute(
            "UPDATE cases SET merits_judgment = ?, merits_decided = ?, "
            "merits_terminated = NULL WHERE case_id = ?",
            (judgment.value, decided.isoformat() if decided else None, case_id),
        )


def set_merits_termination(
    conn: sqlite3.Connection, case_id: str, termination: MeritsTermination
) -> None:
    """Record that one granted case's merits proceeding ended with no disposition.

    The :func:`set_merits_judgment` sibling, owned here for the same reason —
    the finding comes from a stored snapshot's entries, not from a channel, and
    :func:`_update_clause` keeps an ingestion upsert from clearing it. Note what
    it does **not** touch: ``merits_judgment`` stays null, because a termination
    is the record saying the case is over, not what happened to the judgment
    below. Overwrites forward and never clears. The backfill calls it only on a
    row with no parsed judgment, and a later parsed judgment clears what it
    wrote (:func:`set_merits_judgment`, :func:`_update_clause`).
    """
    with conn:
        conn.execute(
            "UPDATE cases SET merits_terminated = ? WHERE case_id = ?",
            (termination.value, case_id),
        )


def set_distribution_count(conn: sqlite3.Connection, counts: Iterable[tuple[str, int]]) -> int:
    """Write re-derived conference-distribution counts, **bypassing the max latch**.

    The one writer of ``distribution_count`` that is not an upsert, and the
    bypass is its whole purpose. :func:`_update_clause` max-latches this column
    so a degraded live payload's confident ``0`` cannot wipe a stored count; a
    re-derivation under a *narrower* registered parse
    (:mod:`fedcourtsai.pipeline.distribution_rederive`) moves every changed row
    **down**, which is exactly the write that latch rejects — routed through
    :func:`upsert_rows` it would write nothing while reporting success. So the
    re-derivation writes here instead, where a lower count lands.

    That makes this function the sharp edge the latch exists to blunt, and the
    caller owns what the latch was doing: the sweep never calls it for a case
    whose snapshot discloses no proceedings (the degradation the latch guards),
    and bounds its own write set. Do not reach for it to record a *channel's*
    count — a channel's reading belongs in the upsert path, under the latch.

    One transaction over the whole batch, so a re-derivation lands or does not;
    returns the rows the statements actually touched, which a caller can compare
    against what it planned to write. Like its ``set_merits_*`` siblings it
    writes the index only, never the casestore mirror — a store-side rebuild
    from ``case.json`` would resurrect the pre-sweep counts, which is why a
    re-derivation belongs in the same batch as the ingest default it converges
    the column toward.
    """
    written = 0
    with conn:
        for case_id, count in counts:
            cursor = conn.execute(
                "UPDATE cases SET distribution_count = ? WHERE case_id = ?", (count, case_id)
            )
            written += cursor.rowcount
    return written


def set_amicus_briefs(conn: sqlite3.Connection, counts: Iterable[tuple[str, int]]) -> int:
    """Write re-derived interim ``amicus_briefs`` counts, **bypassing the max latch**.

    The ``amicus_briefs`` twin of :func:`set_distribution_count`, and the bypass
    is its whole purpose for the same reason. :func:`_update_clause` max-latches
    this column so a degraded live application payload cannot lower a stored
    count; a re-derivation under the widened submitted-form reading with the
    **end-of-day cut** (:func:`fedcourtsai.pipeline.interim_signals.amicus_briefs_through`,
    :mod:`fedcourtsai.pipeline.amicus_rederive`) removes entries filed after the
    disposition day, which moves a resolved application's count **down** — exactly
    the write the latch rejects — so routed through :func:`upsert_rows` it would
    write nothing while reporting success. The re-derivation writes here instead,
    where a lower count lands, and just as often a higher one where the widened
    reading now counts a submitted-form brief the old reading did not.

    That makes this function the sharp edge the latch exists to blunt, and the
    caller owns what the latch was doing: the re-derivation touches only a row
    carrying a readable disposition date (a resolved application, whose cut value
    is fixed and cannot be lowered by a degraded later poll — ``live_rotation``
    stops polling it), never an open one, whose column the live channel maintains
    under the same widened reading. Do not reach for it to record a *channel's*
    count — a channel's reading belongs in the upsert path, under the latch.

    One transaction over the whole batch, so a re-derivation lands or does not;
    returns the rows the statements actually touched, which a caller can compare
    against what it planned to write. Like its ``set_distribution_count`` sibling
    it writes the index only, never the casestore mirror — a store-side rebuild
    from ``case.json`` would resurrect the pre-sweep counts, which is why the
    re-derivation is durable only because the ingest default already reads the
    widened reading it converges the column toward.
    """
    written = 0
    with conn:
        for case_id, count in counts:
            cursor = conn.execute(
                "UPDATE cases SET amicus_briefs = ? WHERE case_id = ?", (count, case_id)
            )
            written += cursor.rowcount
    return written


def raise_cert_amicus_briefs(conn: sqlite3.Connection, counts: Iterable[tuple[str, int]]) -> int:
    """Write re-derived cert-stage ``cert_amicus_briefs`` counts **under the max latch**.

    The back-fill writer of :mod:`fedcourtsai.pipeline.cert_amicus_rederive`,
    and deliberately *not* a twin of :func:`set_amicus_briefs`: each statement
    lands only where the stored value is NULL or below the incoming one, which is
    the rule :func:`_update_clause` applies to this column on every upsert. A
    lower recount touches nothing. Lowering this column is never a legitimate
    write — its reading is the one ingest has used since the column's first write,
    and its cut is the docket's first disposition entry, which every read of the
    same docket finds in the same place — so a recount below the stored value
    reads a snapshot that has lost entries, the degradation the latch exists to
    reject.

    A guarded ``UPDATE`` rather than :func:`upsert_rows`, because an upsert
    re-asserts the whole row and mirrors its ``case.json`` to the content store:
    for a one-column back-fill over the cert live slice that is one store write
    per row for a single integer, and a mirror of rows read from a split-mode
    blob, which carries no opinion body. Like its ``set_*`` siblings it writes the
    index only. A store-side rebuild from ``case.json`` would therefore bring
    back NULL on a resolved row the live rotation no longer polls; re-running the
    back-fill fills it again.

    One transaction over the whole batch; returns the rows the statements
    actually touched, which a caller compares against what it planned to write.
    """
    written = 0
    with conn:
        for case_id, count in counts:
            cursor = conn.execute(
                "UPDATE cases SET cert_amicus_briefs = ? WHERE case_id = ? "
                "AND (cert_amicus_briefs IS NULL OR cert_amicus_briefs < ?)",
                (count, case_id, count),
            )
            written += cursor.rowcount
    return written


def set_interim_readings(conn: sqlite3.Connection, readings: Iterable[tuple[str, str]]) -> int:
    """Write re-read ``interim_reading`` values onto stored application rows.

    The writer of :mod:`fedcourtsai.pipeline.application_reread`. A direct
    ``UPDATE`` of the one column, for the reason :func:`raise_cert_amicus_briefs`
    gives: an upsert re-asserts the whole row and mirrors its ``case.json`` per
    row, for a single TEXT value. It writes the index only, so a store-side
    rebuild from ``case.json`` would bring back NULL on a resolved row the live
    rotation no longer polls; re-running the pass fills it again.

    Unlike the upsert's fill-in, it overwrites a stored value: the pass reads the
    same stored snapshot with the same function ingest uses
    (:func:`fedcourtsai.pipeline.ingest.stored_interim_reading`), so a value that
    differs is a reading the code has since corrected, and the dry-run ledger
    lists every such move before an apply.

    One transaction over the whole batch; returns the rows the statements
    actually touched, which a caller compares against what it planned to write.
    """
    written = 0
    with conn:
        for case_id, reading in readings:
            cursor = conn.execute(
                "UPDATE cases SET interim_reading = ? WHERE case_id = ?",
                (reading, case_id),
            )
            written += cursor.rowcount
    return written


def set_application_kinds_wide(conn: sqlite3.Connection, kinds: Iterable[tuple[str, str]]) -> int:
    """Write re-read ``application_kind_wide`` values onto stored application rows.

    :func:`set_interim_readings`'s twin for the widened ask, under the same
    contract: a direct ``UPDATE`` of the one column, overwriting a stored value
    the dry-run ledger lists, in one transaction, returning the rows touched.
    """
    written = 0
    with conn:
        for case_id, kind in kinds:
            cursor = conn.execute(
                "UPDATE cases SET application_kind_wide = ? WHERE case_id = ?",
                (kind, case_id),
            )
            written += cursor.rowcount
    return written


def stamp_evaluate_queued(conn: sqlite3.Connection, case_ids: Iterable[str], day: date) -> None:
    """Record that a caller routed each case at the evaluate seam on ``day``.

    The evaluate twin of :func:`stamp_predict_queued`. Overwrites forward —
    "most recent evaluate-routing date", which the deriver's daily debounce
    compares against today. No standing lane stamps it: the scheduled evaluate
    lane is read-only and the pull lane deliberately leaves it alone (a stamp
    the day of the evaluate slot would hold the only grading lane off the
    case). No caller today; kept as the column's writer for a future
    maintenance pass, and tests pin the reader's semantics through it.
    """
    with conn:
        conn.executemany(
            "UPDATE cases SET evaluate_queued_at = ? WHERE case_id = ?",
            [(day.isoformat(), case_id) for case_id in case_ids],
        )


def stamp_document_floor_probe(conn: sqlite3.Connection, case_id: str, probed_at: date) -> None:
    """Record the date the document back-fill read this case at a fetch floor.

    That pass's sole writer of ``document_floor_probed_at``, and the reason it
    is a direct ``UPDATE`` rather than an :func:`upsert_rows` round trip is the
    corpus split. The pass reads its population off the **index**, where the
    opinion body is stripped (:func:`upsert_rows` nulls it there and the store's
    ``case.json`` holds it), so writing such a row back would re-mirror a
    body-less ``case.json`` over the one the store has — deleting the body in
    place while ``has_opinion`` stays max-latched ``True``, on a class that is
    granted and decided and so exactly the class the opinion enrichment lands
    bodies on. A column write touches the column.

    The cost is the one every direct-``UPDATE`` writer on ``cases`` pays, and
    :mod:`fedcourtsai.casestore`'s header records this one among them:
    ``case.json`` lags the index on this column until the case is next
    re-ingested. That is the right side to be wrong on —
    the index is the system of record for a tracking column, nothing reads this
    one out of the store, and a stale stamp there costs a reader nothing, where
    a lost opinion body costs a case its text.

    Overwrites forward: the stamp is "when this pass last read a floor here",
    and a later reading of the same floor is the one the exclusion is measured
    against.
    """
    with conn:
        conn.execute(
            "UPDATE cases SET document_floor_probed_at = ? WHERE case_id = ?",
            (probed_at.isoformat(), case_id),
        )


def stamp_decision_below_attempt(
    conn: sqlite3.Connection, case_id: str, attempted_at: date
) -> None:
    """Record the date the decision-below fill got an answer about this case.

    That pass's sole writer of ``decision_below_attempted_at`` (the re-read
    pass clears it, through :func:`clear_decision_below_attempts`), a direct
    ``UPDATE`` for the reason :func:`stamp_document_floor_probe` gives: the pass
    reads its population off the index, where an upsert of the row would
    re-mirror a body-less ``case.json`` over the content store's. Overwrites
    forward, so a re-attempt moves the case to the back of the rotation.
    """
    with conn:
        conn.execute(
            "UPDATE cases SET decision_below_attempted_at = ? WHERE case_id = ?",
            (attempted_at.isoformat(), case_id),
        )


def clear_decision_below_attempts(conn: sqlite3.Connection, case_ids: Iterable[str]) -> None:
    """Clear the decision-below fill's stamp on each case, in one transaction.

    The re-read pass's sole write (``pipeline.decision_below_reread``): a case
    with no stamp reads as never attempted, so the fill's rotation walks it at
    its next window. A direct ``UPDATE``, for the reason
    :func:`stamp_decision_below_attempt` gives.
    """
    with conn:
        conn.executemany(
            "UPDATE cases SET decision_below_attempted_at = NULL WHERE case_id = ?",
            [(case_id,) for case_id in case_ids],
        )


def stamp_predict_queued(conn: sqlite3.Connection, case_ids: Iterable[str], day: date) -> None:
    """Record that a channel routed each case at the predict seam on ``day``.

    The queue routing's sole writer of ``predict_queued_at`` — the live
    transition routing, the pull queue, and the selection sweep all stamp
    through here, on the forward queue entry and every divert alike
    (decided-looking, or a relist inside its cooldown). Overwrites forward —
    the stamp is "most recent routing date", which the sweep's daily-retry
    debounce compares against today.
    """
    with conn:
        conn.executemany(
            "UPDATE cases SET predict_queued_at = ? WHERE case_id = ?",
            [(day.isoformat(), case_id) for case_id in case_ids],
        )


# The per-cell attempt cap counts committed ledger facts
# (`fedcourtsai.matrix.cell_failure_count` over the per-run attempt.json), because
# the only failure observer — the corpus-blind collect job — cannot write the
# corpus. An earlier durable-failure-queue corpus column and its helpers were
# retired here; the model and DDL no longer name that column, so a newly created DB
# omits it and an existing DB simply keeps an unreferenced extra table column
# (SQLite tolerates it) — no destructive migration.


DEFAULT_PRIOR_LIMIT = 20


#: The ``merits_judgment`` filter value that admits every judged row, whatever
#: its judgment.
MERITS_JUDGMENT_ANY = "any"

#: The shortest caption text a ``case_name`` filter matches on. Below it the
#: text is a fragment of most captions ("v.", "of") and narrows nothing.
CASE_NAME_MIN_CHARS = 3


def merits_judgment_tokens() -> tuple[str, ...]:
    """The values a ``merits_judgment`` filter accepts, ``any`` first."""
    return (MERITS_JUDGMENT_ANY, *(judgment.value for judgment in Judgment))


class PriorQuery(BaseModel):
    """Structured filter for retrieving a handful of relevant priors.

    At prediction time a model wants a few *similar resolved* cases — precedent —
    not the bulk set in context. Each field narrows the candidate set: ``court``,
    ``topic`` and ``disposition`` are exact-match filters; ``judges`` and
    ``citations`` match on **overlap** (a row qualifies if it shares at least one
    value). Results come back ranked by relevance — total overlap across the
    multi-valued filters — so the closest priors lead. Semantic / embedding
    similarity is a later upgrade layered on this same seam.

    ``resolved_only`` defaults to ``True`` because a prior is only useful as
    precedent once its outcome is known; flip it off to retrieve open cases too.
    ``exclude_non_cert`` defaults to ``True`` for the same reason read one step
    further: the SCOTUS letter forms carry a disposition that is not the
    disposition a cert cell is reasoning about.
    """

    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    court: str | None = None
    docket_number: str | None = Field(
        default=None,
        max_length=64,
        description="Look up one docket by its number rather than its CourtListener "
        "id: rows whose `docket_number` normalizes (`normalize_docket_number`) to "
        "this value's normal form, so `No. 25-1323`, `25-1323` and an en-dash "
        "spelling are one lookup, as are `26A477` and `No. 26A477`. Stored "
        "normalized. An exact-match filter like `court`, and like every filter "
        "it sits under the replay clock: a docket the clock does not admit is "
        "not returned. Requires `court`, since a number is only unique within one "
        "court and a miss walks the scope.",
    )
    topic: str | None = Field(default=None, description="Exact nature-of-suit / subject topic.")
    judges: list[str] = Field(
        default_factory=list, description="Match cases sharing any of these judges."
    )
    citations: list[str] = Field(
        default_factory=list,
        description="Match cases whose OWN reporter citations overlap any of these "
        "(a case's `citations` column holds its own parallel cites, e.g. "
        "`597 U.S. 1` for the case reported there) — a way to look up specific "
        "known cases, NOT a cases-citing-this-authority search (the corpus "
        "carries no citation graph).",
    )
    disposition: Disposition | None = Field(
        default=None, description="Restrict to one realized outcome label."
    )
    merits_judgment: str | None = Field(
        default=None,
        description="Restrict to rows carrying a parsed merits judgment: one "
        "`Judgment` value (`reversed`, `vacated`, `affirmed`, …) for that "
        "judgment alone, or `any` for every judged row. The filter reads what "
        "the caller is handed: under a replay clock a judgment that does not "
        "provably precede the clock is withheld from the row "
        "(`_mask_post_clock_merits`), and a row whose judgment is withheld does "
        "not match, so the filter never admits a row by a judgment its caller "
        "may not see. Matching rows rank by `merits_decided`, newest first, "
        "rather than by the petition-stage date. The judged rows include the "
        "summary dispositions (a GVR carries `vacated`), which `disposition` "
        "tells apart: `granted` leaves the GVRs out.",
    )
    case_name: str | None = Field(
        default=None,
        min_length=CASE_NAME_MIN_CHARS,
        max_length=120,
        description="Keep the rows whose caption contains this text, compared "
        "case-insensitively: a known-case lookup by a party's name (`Macquarie`). "
        "Requires `merits_judgment`, which bounds the read to the judged rows; "
        "a caption match over a whole court scope would visit every row in it.",
    )
    era: str | None = Field(
        default=None,
        description="Restrict to one decade era, e.g. `1890s` (see `case_era`) — "
        "so historical cases retrieve priors from their own period.",
    )
    decided_before: int | None = Field(
        default=None,
        description="Exclusive year cutoff: keep only priors whose best-known year "
        "(`case_year`) strictly precedes it. Rows with no derivable year are "
        "excluded — a prior qualifies only when it provably came first. The "
        "merits columns on a qualifying row are held to the same bar "
        "separately: a merits judgment is a later fact than the row's own year, "
        "so the pair is stripped unless `merits_decided` also provably precedes "
        "the cutoff, and `merits_terminated` is stripped unconditionally, since "
        "it carries no date to test and records the very fact — the proceeding "
        "ended — that the clock exists to hide. The rest of a qualifying row's "
        "last-pull state is held to the bar too: the undated accruals and "
        "tracking stamps (`REPLAY_MASKED_UNDATED_COLUMNS`) are reset on every "
        "admitted row; the opinion-cluster columns "
        "(`REPLAY_DECISION_RECORD_COLUMNS`) are reset unless every decision date "
        "the row carries (`date_decided`, `merits_decided`) provably precedes "
        "the cutoff; and the dated columns (`REPLAY_DATE_TESTED_COLUMNS`: "
        "`date_decided`, `merits_brief_filed`, `distributed_for_conference`) are "
        "each nulled unless their own date does. Which rows qualify, and their "
        "order, read the stored row. This is the back-test replay clock; the "
        "forward harness never sets it, but a forward agent may pass it itself "
        "and is then masked the same way.",
    )
    decided_before_day: date | None = Field(
        default=None,
        description="The calendar cutoff a dated replay cell was placed at, "
        "screening ON TOP OF `decided_before` rather than instead of it: a row "
        "must clear the Term bar AND, where it carries a resolution date, have "
        "resolved strictly before this day. A row with no resolution date is "
        "left to the Term bar, which is the only thing that can speak for it. "
        "So the day **only ever removes rows** — it is the finer half of one "
        "clock, not a second clock, and with the Term set to the case's own "
        "docket Term a cell sees exactly what it saw before, minus the priors "
        "that had not yet resolved when it was placed. Set alone (a hand "
        "`--decided-before <date>`) it applies the day bar by itself, which "
        "cannot screen an undated row at all; pair it with a Term to bar those.",
    )
    resolved_only: bool = Field(
        default=True,
        description="Keep only decided cases — precedent. A case counts as "
        "decided when it carries a disposition label OR a decision date (the "
        "same closed-case reading the refresh rotation uses), so a decided "
        "docket whose disposition was never machine-labeled still retrieves.",
    )
    exclude_non_cert: bool = Field(
        default=True,
        description="Drop the SCOTUS letter-form dockets that are not a cert "
        "petition (`is_non_cert_scotus_form`): time-extension and unread-ask "
        "applications, original-jurisdiction and miscellaneous matters. Their "
        "outcomes land in the same `disposition` column as a cert vote while "
        "recording something else entirely — an extension granted by a single "
        "Justice, a procedural leave, a merits judgment — and because an "
        "extension resolves within days the recency ranking floats them above "
        "the petitions a cert cell asked for. A **substantive** application "
        "(a stay, an injunction, a vacatur) is kept: it is the interim predict "
        "scope, a real prior for a real event. Reads one docket number, so a "
        "consolidated row carrying several (`A-363; A-366`) is not screened — "
        "the same single-form bar the predicate itself draws. Flip it off to "
        "retrieve the whole letter-form docket.",
    )

    @field_validator("docket_number")
    @classmethod
    def _normalize_docket_number(cls, value: str | None) -> str | None:
        """Hold ``docket_number`` in its normal form, refusing one with none.

        Refused rather than dropped: a blank number that fell through to "no
        filter" would answer a one-docket lookup with a sweep of the scope.
        """
        if value is None:
            return None
        normal = normalize_docket_number(value)
        if normal is None:
            raise ValueError(f"docket_number {value!r} names no docket number")
        return normal

    @field_validator("merits_judgment")
    @classmethod
    def _known_merits_judgment(cls, value: str | None) -> str | None:
        """Refuse a judgment outside the vocabulary rather than match nothing."""
        if value is None or value == MERITS_JUDGMENT_ANY:
            return value
        return Judgment(value).value

    @field_validator("case_name")
    @classmethod
    def _stripped_case_name(cls, value: str | None) -> str | None:
        """Hold the caption text trimmed, refusing one too short to narrow anything."""
        if value is None:
            return None
        text = " ".join(value.split())
        if len(text) < CASE_NAME_MIN_CHARS:
            raise ValueError(
                f"case_name needs at least {CASE_NAME_MIN_CHARS} characters to match on"
            )
        return text

    @model_validator(mode="after")
    def _case_name_needs_merits_judgment(self) -> PriorQuery:
        """Refuse a caption match with no judged-row bound: it would walk the scope."""
        if self.case_name is not None and self.merits_judgment is None:
            raise ValueError(
                "a case_name match needs merits_judgment (e.g. merits_judgment='any'): "
                "it is served over the judged rows only"
            )
        return self

    @model_validator(mode="after")
    def _docket_number_needs_court(self) -> PriorQuery:
        """Refuse a court-less number: its miss would walk every court's rows."""
        if self.docket_number is not None and self.court is None:
            raise ValueError("a docket_number lookup needs a court (e.g. court='scotus')")
        return self


def opinion_body(row: CorpusRow) -> str | None:
    """The row's opinion body, from whichever half of the estate keeps it.

    One definition of "where the text is", because the answer depends on how the
    estate was written and no caller should have to know: with the corpus split
    off the body is the row's own ``opinion_text`` column; under the split that
    column is NULL and the per-case content store holds it, reached through the
    registered :class:`PayloadReadSource`.

    Narrowly gated, and the gates are the point. The retained ``has_opinion``
    bit is consulted before any store request, so a row with no linked opinion
    costs nothing; and the store is asked only where the column is actually
    empty, so an unsplit estate never leaves SQLite. ``None`` means the same
    thing every way it is reached — no body to be had here — which is what lets
    a caller treat "no opinion" as one state rather than three.
    """
    if row.opinion_text is not None:
        return row.opinion_text
    if not row.has_opinion:
        return None
    source = _payload_read_source()
    return None if source is None else source.opinion_text(row.case_id)


#: Columns a ``query`` prior never carries, though the row stores them. The
#: invited-brief, call-for-response, first-relist, argument-transcript and a
#: consolidated member's lead-filed respondent brief dates are mint triggers, the
#: opening petition's writ and the conferences distributed after a call for
#: response are salience inputs, the argument day and response deadline the
#: Court has set are display data for the published schedule, and the
#: merits decision record, the cert-stage amicus count and the conference
#: history (whose relist count would also show a replay cell later relists) are analytics
#: surfaces — what a stat-pack or a
#: per-Justice vote reader would read — and no registered process has admitted
#: any of them to what a predict or
#: evaluate cell retrieves. A column added to the rows a cell retrieves changes a
#: frozen process's inputs without moving its digest, which is the one kind of
#: process change the digest cannot see. Withholding them here means a ``query``
#: row carries no decision-record column at all, and keeps the replay
#: clock (:func:`_mask_post_clock_merits`) from having to learn to hide a new
#: post-clock fact. A process change that wants the argued date in front of a
#: cell admits it by removing it from this set, under its own re-bless.
RETRIEVAL_WITHHELD_COLUMNS: frozenset[str] = frozenset(
    {
        "merits_argued",
        "merits_decision_method",
        "sg_brief_filed",
        "call_for_response_at",
        "merits_brief_on_lead",
        "relisted_at",
        "argument_transcript_at",
        "cert_amicus_briefs",
        "opening_writ",
        "vided_amicus",
        "distributed_after_call",
        "argument_set_for",
        "response_due",
        "response_due_state",
        "conference_history",
    }
)


def prior_payload(row: CorpusRow, *, full: bool = False) -> dict[str, object]:
    """Shape one retrieved prior into the ``query`` output row.

    The JSON-mode dump plus the derived decade ``era`` (era is derived, not
    stored; carrying it on each prior makes relevance judgeable without
    re-deriving), with ``opinion_text`` omitted unless ``full``. Shared by the
    CLI's local/ranged path and the corpus query service's handler, so every
    backend emits byte-identical rows — which is why the split-mode opinion
    hydration below lives here and not at either call site.

    Under the corpus-split mode the body is not in the blob (the ``cases`` column
    is NULL; the content store holds it), so ``full`` would otherwise emit an
    empty body. :func:`opinion_body` is where that routing lives — here and in
    provisioning's opinion slot alike, so the two cannot disagree about where the
    text is — and it is reached only when ``full`` is asked for, keeping the
    default path exactly as it was.

    The :data:`RETRIEVAL_WITHHELD_COLUMNS` never leave here, ``full`` or not.
    """
    payload = row.model_dump(mode="json", exclude=set(RETRIEVAL_WITHHELD_COLUMNS))
    payload["era"] = case_era(row)
    if not full:
        payload.pop("opinion_text", None)
    elif row.opinion_text is None:
        payload["opinion_text"] = opinion_body(row)
    return payload


def recency_key(row: CorpusRow) -> tuple[int, int]:
    """Sort key putting decided cases first, newest decision first.

    Keys on :func:`resolution_date` — the petition-stage cert date on SCOTUS
    dockets, the docket decision date elsewhere — so a granted petition ranks by
    when cert was granted, not by the merits termination months later. Undated
    rows sort after dated ones; among dated rows the negated ordinal makes the
    most recent decision compare smallest (so it leads in an ascending sort).
    """
    resolved = resolution_date(row)
    if resolved is not None:
        return (0, -resolved.toordinal())
    return (1, 0)


def _mask_post_clock_merits(
    row: CorpusRow, decided_before: int | None, decided_before_day: date | None = None
) -> CorpusRow:
    """Strip a masked prior's merits columns unless they provably precede the clock.

    The ``decided_before`` mask admits a *row* by its best-known year, but the
    merits judgment on an admitted row is a later fact: a petition docketed in
    Term Y-1 qualifies under a clock of Y while its judgment issued a year or
    two afterwards, and the ``query`` output row dumps every column
    (:func:`prior_payload`) — so without this the one retrieval surface a
    replay cell leans on would quietly carry post-clock outcome facts. Fail
    closed at the mask's own year granularity, the same provably-came-first bar
    the row filter applies: the pair survives only when ``merits_decided`` is
    present and its year strictly precedes the cutoff — an undated judgment
    cannot prove precedence, so it is stripped (mirroring the snapshot
    truncation's fail-closed treatment of undated entries).

    ``decided_before_day``, where the clock carries one, is an **additional**
    bar on this pair exactly as it is on the row: the judgment survives only
    when ``merits_decided`` clears every bar the clock sets. An undated judgment
    is stripped either way, so there is no "left to the Term rule" arm here —
    the pair is the one place where absence of a date is already fatal.

    ``merits_terminated`` is stripped **unconditionally** whenever it is set,
    because it carries no date to test: the column records that the merits
    proceeding ended, which is exactly the post-clock fact the mask exists to
    hide, and nothing in it can prove it came first.
    """
    if row.merits_terminated is not None:
        row = row.model_copy(update={"merits_terminated": None})
    if row.merits_judgment is None and row.merits_decided is None:
        return row
    decided = row.merits_decided
    if decided is not None:
        clears_term = decided_before is None or decided.year < decided_before
        clears_day = decided_before_day is None or decided < decided_before_day
        if clears_term and clears_day:
            return row
    return row.model_copy(update={"merits_judgment": None, "merits_decided": None})


#: The last-pull columns the replay clock resets on every prior it admits,
#: whatever their value: each holds the row's *current* state with no date of
#: its own to test against the clock. The SCOTUS party and counsel blocks
#: accrue over a docket's life — every third-party filing appends its counsel
#: of record, and amici (``role=other``) pile onto a petition overwhelmingly
#: after a grant — so a prior that resolved before the clock still carries, in
#: these lists, filings made after it. ``parties`` and ``attorneys`` are the
#: flat names read off the same blocks and carry the same amici, so masking
#: ``counsel`` alone would leave the amicus grant oracle in plain sight. Whole
#: lists rather than the ``role=other`` entries: no entry is dated, a
#: post-clock filing for a named side is as possible as an amicus brief, and
#: this is the stance the replayed case's own snapshot already takes
#: (:func:`fedcourtsai.cert_backtest.redact_snapshot` strips every party and
#: counsel block). ``citation_count`` is the same kind of column: a count of
#: the later opinions citing this one, which keeps growing after any clock
#: however early the opinion issued, so it has no as-at-clock reading at all.
#: The tracking stamps are the third kind: each dates when a pipeline channel
#: last touched the row (``last_pulled``, ``last_live_polled``,
#: ``opinion_enrich_attempted_at``, ``document_floor_probed_at``,
#: ``decision_below_attempted_at``) or routed it
#: (``predict_queued_at``, ``evaluate_queued_at``). They describe the corpus's
#: activity, not the case, and every one of them is a pipeline date from after
#: any clock a replay cell runs under; ``last_live_polled`` in particular keeps
#: moving while the live channel follows a granted prior through its merits
#: stage, so its value says the prior stayed live past the clock. Reset to the
#: column's no-reading default (``[]`` / ``None``), and applied to every
#: admitted row alike so the value's presence carries no signal either. The
#: cost is the stated one: a replay cell cannot see who appeared on a prior,
#: how often it was later cited, nor when the pipeline last read it, which an
#: unclocked query can.
REPLAY_MASKED_UNDATED_COLUMNS: frozenset[str] = frozenset(
    {
        "counsel",
        "parties",
        "attorneys",
        "citation_count",
        "last_pulled",
        "last_live_polled",
        "opinion_enrich_attempted_at",
        "document_floor_probed_at",
        "decision_below_attempted_at",
        "predict_queued_at",
        "evaluate_queued_at",
    }
)

#: The decision-record columns a prior carries from its opinion cluster, which
#: the replay clock passes only where the decision they record provably
#: preceded it. None carries a date of its own; each exists because the matter
#: was decided, and the row dates that decision in two places: ``date_decided``,
#: the docket's termination, on or after the opinion issued (on a granted
#: SCOTUS prior, the merits judgment months after the grant, not the cert
#: date), and ``merits_decided`` where the merits disposition was parsed. So
#: the family survives exactly where the row carries at least one of the two
#: and every one it carries clears every bar the clock sets
#: (:func:`decision_clears_replay_clock`), and is reset to its no-reading
#: default otherwise — an undated row included, since it cannot prove its
#: decision came first. ``has_opinion`` goes with
#: ``opinion_text`` so a ``--full`` query never hydrates the body from the
#: content store either (:func:`opinion_body` consults the bit first).
#:
#: ``judges`` and ``panel`` are deliberately **not** in the family, though a
#: cluster fills them too: they pass as stored. They are the keys a
#: ``--judge`` filter overlaps and the prior-vote index posts on
#: (:class:`fedcourtsai.backtest.PriorIndex`), so masking them would move which
#: priors return, not only what they carry; and they name who sat on the
#: deciding bench, not how the matter came out. Read them as the one opinion
#: cluster field a replay cell still sees on a post-clock decision: on a
#: SCOTUS prior the sitting Court, on a circuit prior the panel.
REPLAY_DECISION_RECORD_COLUMNS: frozenset[str] = frozenset(
    {"citations", "summary", "precedential_status", "has_opinion", "opinion_text"}
)

#: The dated last-pull columns the replay clock tests on their own date: each
#: survives only where it clears every bar the clock sets — the bar the merits
#: pair is held to — and is ``None`` otherwise. ``date_decided`` is the
#: docket's termination (on a granted SCOTUS prior, the merits judgment),
#: ``merits_brief_filed`` a merits-stage filing, and
#: ``distributed_for_conference`` the latest conference the live channel saw
#: the petition distributed for, which on a held or relisted prior can fall
#: after the clock; each can postdate a prior whose cert-stage resolution
#: preceded the clock.
REPLAY_DATE_TESTED_COLUMNS: frozenset[str] = frozenset(
    {"date_decided", "merits_brief_filed", "distributed_for_conference"}
)


def _no_reading(column: str) -> object:
    """The value a :class:`CorpusRow` column holds when nothing was read for it."""
    return CorpusRow.model_fields[column].get_default(call_default_factory=True)


def _clears_replay_clock(
    when: date | None, decided_before: int | None, decided_before_day: date | None
) -> bool:
    """Whether one dated fact provably precedes every bar a replay clock sets.

    The merits pair's bar (:func:`_mask_post_clock_merits`), applied to any one
    date: present, its year strictly before the Term where the clock carries
    one, and itself strictly before the day where the clock carries one. An
    absent date proves nothing and fails.
    """
    if when is None:
        return False
    if decided_before is not None and when.year >= decided_before:
        return False
    return decided_before_day is None or when < decided_before_day


def decision_dates(row: CorpusRow) -> tuple[date, ...]:
    """The stored dates of the decision a row's opinion-cluster columns record.

    ``date_decided`` (the docket's termination: on a granted SCOTUS prior, the
    merits judgment) and ``merits_decided`` (the parsed merits disposition's
    docket date), whichever the row carries.
    """
    return tuple(when for when in (row.date_decided, row.merits_decided) if when is not None)


def decision_clears_replay_clock(
    dates: Sequence[date], decided_before: int | None, decided_before_day: date | None
) -> bool:
    """Whether a prior's recorded decision provably preceded a replay clock.

    ``dates`` is :func:`decision_dates`: at least one must be present and every
    one must clear the clock (:func:`_clears_replay_clock`). Requiring all of
    them, not the earliest, is the fail-closed reading — a merits judgment
    dated after the clock makes the opinion on the row a post-clock document,
    whatever the docket's termination date says. Public because the prior-vote
    index (:class:`fedcourtsai.backtest.PriorIndex`) applies the same gate to a
    citation match, keeping its parity with :func:`retrieve_priors`.
    """
    return bool(dates) and all(
        _clears_replay_clock(when, decided_before, decided_before_day) for when in dates
    )


def _mask_last_pull_state(row: CorpusRow, query: PriorQuery) -> CorpusRow:
    """Reset a clocked prior's last-pull columns that cannot prove they came first.

    Removal only. The undated accruals (:data:`REPLAY_MASKED_UNDATED_COLUMNS`)
    go unconditionally, for the reason ``merits_terminated`` does: nothing in
    the value can prove it came first. The decision-record family
    (:data:`REPLAY_DECISION_RECORD_COLUMNS`) goes unless the decision it records
    is dated before the clock (:func:`decision_clears_replay_clock`), and each
    dated column (:data:`REPLAY_DATE_TESTED_COLUMNS`) unless its own date does;
    the family's gate reads the stored dates, so this runs before
    :func:`_mask_post_clock_merits` strips ``merits_decided``. Under the clock an
    empty or null value in any of these columns can therefore mean *masked* as
    readily as "nothing recorded", and a reader of a clocked row cannot tell the
    two apart.
    """
    term, day = query.decided_before, query.decided_before_day
    update = {column: _no_reading(column) for column in REPLAY_MASKED_UNDATED_COLUMNS}
    if not decision_clears_replay_clock(decision_dates(row), term, day):
        update.update({column: _no_reading(column) for column in REPLAY_DECISION_RECORD_COLUMNS})
    for column in REPLAY_DATE_TESTED_COLUMNS:
        if not _clears_replay_clock(getattr(row, column), term, day):
            update[column] = None
    return row.model_copy(update=update)


def _mask_for_replay_clock(row: CorpusRow, query: PriorQuery) -> CorpusRow:
    """What a clocked ``query`` hands back for one prior the clock admitted.

    The row's last-pull state (:func:`_mask_last_pull_state`), read off the
    stored decision dates, then the merits pair and ``merits_terminated``
    (:func:`_mask_post_clock_merits`). Forward retrieval, with no clock, gets
    the row back untouched.
    """
    if query.decided_before is None and query.decided_before_day is None:
        return row
    masked = _mask_last_pull_state(row, query)
    return _mask_post_clock_merits(masked, query.decided_before, query.decided_before_day)


def _precedes_replay_clock(row: CorpusRow, query: PriorQuery) -> bool:
    """Whether one row provably precedes the query's replay clock.

    One doctrine at two resolutions: history that cannot be proven to precede
    the cutoff is never consulted. Where the clock carries a **Term year**, the
    best-known year must strictly precede it, and a row with no derivable year
    is refused. Where it also carries a **day**, a row whose resolution date is
    known must strictly precede that day too; a row with no resolution date
    cannot be tested against a day, so it passes the day check and is left to
    the Term screen.

    The two are halves of one clock and conjoin; neither replaces the other.
    The Term is the coarse half and the only one that can speak for an undated
    row; the day is the fine half and refines nothing it cannot date. So a day
    **only ever removes rows** from what its Term admits. That is what makes it
    safe to add to a cell whose Term is its own docket Term: the cell sees
    exactly what it saw before, minus the priors that had not yet resolved when
    it was placed. Nothing about the Term is re-derived from the day — a Term
    read off a calendar cutoff is wrong in both directions (behind the docket
    Term for a petition docketed after the July roll, ahead of it for one held
    over), and this predicate never computes one.
    """
    if query.decided_before is not None:
        year = case_year(row)
        if year is None or year >= query.decided_before:
            return False
    if query.decided_before_day is not None:
        resolved = resolution_date(row)
        if resolved is not None and resolved >= query.decided_before_day:
            return False
    return True


def _screen_derived(row: CorpusRow, query: PriorQuery) -> bool:
    """Whether the query's derived filters admit one retrieved row.

    Era, the replay clock and docket form are computed from the row (decade,
    best-known year or resolution date, the letter-form recognizers) rather
    than read from a column, so they screen retrieved rows instead of riding
    the SQL. Both retrieval paths screen through here, so the ranked fast path
    and the scored path admit exactly the same rows. Admission and the recency
    order read the stored row; what an admitted row carries under the clock,
    and so what a ``citations`` filter can overlap, is
    :func:`_mask_for_replay_clock`'s.
    """
    if query.exclude_non_cert and is_non_cert_scotus_form(row):
        return False
    if query.era is not None and case_era(row) != query.era:
        return False
    if query.decided_before_day is not None or query.decided_before is not None:
        return _precedes_replay_clock(row, query)
    return True


def _screens_in_python(query: PriorQuery) -> bool:
    """Whether any of the query's derived filters can drop a row after SQL.

    ``era``, the replay clock in either spelling (``decided_before`` /
    ``decided_before_day``) and ``exclude_non_cert`` are computed from the
    row (decade, best-known year, resolution date, docket-number form), not from
    a column SQL can filter on, so they screen the retrieved stream. A screened row must not
    consume a result slot — which is what makes this the condition on pushing
    the ``LIMIT`` down, and (with no court equality to serve the ordering) the
    condition on taking the ranked fast path at all.

    The non-cert screen is SCOTUS-only, so a query pinned to another court
    cannot lose a row to it and keeps the pushdown for free.
    """
    if (
        query.era is not None
        or query.decided_before is not None
        or query.decided_before_day is not None
    ):
        return True
    return query.exclude_non_cert and query.court in (None, "scotus")


def _retrieve_priors_ranked(
    conn: ReadConnection,
    query: PriorQuery,
    where: str,
    params: list[object],
    limit: int,
) -> list[CorpusRow]:
    """The overlap-free priors fast path: the ranking served by SQL.

    The common cell shape: no overlap filter means relevance is uniformly zero
    and the ranking is pure recency-then-case_id — an ordering SQL serves off
    ``idx_cases_priors_recency`` (ISO date text compares chronologically; DESC
    puts the undated rows last, matching ``recency_key``'s dated-first key).
    Streaming the ranked cursor and stopping at ``limit`` reads a handful of
    index pages instead of the whole court slice; the era / decided_before /
    exclude_non_cert filters are derived in Python, so they screen the stream
    rather than the SQL, and the LIMIT is pushed down only when no such screen
    runs (:func:`_screens_in_python`) — a screened-out row must never spend a
    result slot.
    """
    recency = (
        "CASE WHEN court = 'scotus' "
        "THEN coalesce(date_cert_granted, date_cert_denied, date_decided) "
        "ELSE date_decided END"
    )
    sql = f"SELECT * FROM cases{where} ORDER BY {recency} DESC, case_id"
    if not _screens_in_python(query):
        sql += " LIMIT ?"
        params = [*params, limit]
    ranked: list[CorpusRow] = []
    for record in conn.execute(sql, params):
        row = _from_record(record)
        if not _screen_derived(row, query):
            continue
        ranked.append(_mask_for_replay_clock(row, query))
        if len(ranked) >= limit:
            break
    return ranked


def _overlap_scan(
    conn: ReadConnection,
    query: PriorQuery,
    clauses: list[str],
    *,
    want_citations: bool,
) -> tuple[str, str]:
    """The ``FROM`` source and ``WHERE`` the overlap path scans, each pinned.

    A citation filter narrows first where the blob carries the partial index
    over the populated rows: a row whose ``citations`` is empty cannot overlap a
    non-empty want-set, so that index holds every row the filter can match — on
    the SCOTUS scope a couple of hundred full-row reads against the scope's
    every row. The added clause is row-identical, dropping only rows the Python
    overlap test drops next.

    Failing that, a court-narrowed scan is pinned to the plain court index: the
    recency index also carries the court equality and the planner tie-breaks
    toward it, which turns the table walk from rowid order (sequential pages)
    into recency order (scattered pages) — same rows, far more ranged reads.

    Pinned rather than left to the planner in both cases, because the table
    statistics say nothing about how thin the citation column is or how
    scattered a recency walk is.
    """
    if want_citations and _has_index(conn, CITATIONS_PRESENT_INDEX):
        clauses = [*clauses, "citations != '[]'"]
        return f"cases INDEXED BY {CITATIONS_PRESENT_INDEX}", f" WHERE {' AND '.join(clauses)}"
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    if query.court is not None:
        return "cases INDEXED BY idx_cases_court", where
    return "cases", where


#: The covering partial index over the live slice's ``(court, docket_number)``,
#: which the docket-number lookup reads before it pays for a scope walk.
LIVE_DOCKET_INDEX = "idx_cases_live_docket"


def _rowids_matching(records: Iterable[Any], want: str) -> list[int]:
    return [
        int(record["rid"])
        for record in records
        if normalize_docket_number(str(record["docket_number"] or "")) == want
    ]


def docket_number_rowids(conn: ReadConnection, docket_number: str, court: str | None) -> list[int]:
    """The ``cases`` rowids whose docket number normalizes to ``docket_number``'s form.

    Two reads, cheapest first. The live slice — every docket the supremecourt.gov
    channel follows, which is where a pending companion or cross-petition sits —
    is answered off :data:`LIVE_DOCKET_INDEX` alone: the index carries both
    columns, so the read never touches the table. Only when that finds nothing
    does the lookup walk the scope's rows (pinned to the court index, so the
    walk runs in rowid order), which is what reaches a bulk-ingested historical
    docket. A live hit therefore ends the lookup, and a non-live duplicate of
    the same number — the pre-guard historical case the identity join's
    lowest-docket-id rule exists for — is not returned beside it.

    The comparison is :func:`normalize_docket_number` on both sides, applied in
    Python rather than through the ``norm_dn`` SQL function, which the ranged
    backend's connection does not register. No other filter applies here:
    the caller narrows the rowids with the rest of its query.
    """
    want = normalize_docket_number(docket_number)
    if want is None:
        return []
    params: list[object] = [court] if court is not None else []
    if _has_index(conn, LIVE_DOCKET_INDEX):
        court_clause = "court = ? AND " if court is not None else ""
        live = _rowids_matching(
            conn.execute(
                f"SELECT rowid AS rid, docket_number FROM cases INDEXED BY {LIVE_DOCKET_INDEX} "
                f"WHERE {court_clause}last_live_polled IS NOT NULL",
                params,
            ),
            want,
        )
        if live:
            return live
    if court is not None:
        sql = "SELECT rowid AS rid, docket_number FROM cases INDEXED BY idx_cases_court "
        sql += "WHERE court = ?"
    else:
        sql = "SELECT rowid AS rid, docket_number FROM cases"
    return _rowids_matching(conn.execute(sql, params), want)


def live_scotus_case_ids_by_docket_numbers(
    conn: ReadConnection, docket_numbers: Sequence[str]
) -> dict[str, str] | None:
    """The live-slice SCOTUS row for each of ``docket_numbers``, keyed by normalized number.

    :func:`docket_number_rowids`'s first read alone, in one scan for every
    number, for a caller asking about dockets the supremecourt.gov channel
    would follow (a companion or a cross-petition linked from a live docket): a
    miss costs the live index and never a walk of every SCOTUS row. A number no
    live row carries is absent from the answer. ``None`` where the blob carries
    no live index, which is not the same answer as a miss: the walk it would
    take instead is the cost this exists to avoid, so nothing was looked up.
    Two rows on one number resolve to the lowest docket id, as the identity
    join does.
    """
    wanted = {norm for raw in docket_numbers if (norm := normalize_docket_number(raw))}
    if not _has_index(conn, LIVE_DOCKET_INDEX):
        return None
    if not wanted:
        return {}
    matched: dict[int, str] = {}
    for record in conn.execute(
        f"SELECT rowid AS rid, docket_number FROM cases INDEXED BY {LIVE_DOCKET_INDEX} "
        "WHERE court = ? AND last_live_polled IS NOT NULL",
        ("scotus",),
    ):
        norm = normalize_docket_number(str(record["docket_number"] or ""))
        if norm in wanted:
            matched[int(record["rid"])] = norm
    if not matched:
        return {}
    marks = ",".join("?" for _ in matched)
    found: dict[str, str] = {}
    for record in conn.execute(
        f"SELECT rowid AS rid, case_id FROM cases WHERE rowid IN ({marks})", list(matched)
    ):
        norm, case_id = matched[int(record["rid"])], str(record["case_id"])
        held = found.get(norm)
        if held is None or _docket_id_of(case_id) < _docket_id_of(held):
            found[norm] = case_id
    return found


#: The partial index over rows carrying a VIDED key (`_migrate_cases`).
VIDED_AMICUS_INDEX = "idx_cases_vided_amicus"


@dataclass(frozen=True)
class VidedCompanion:
    """A docket sharing at least one VIDED key with the asked one."""

    case_id: str
    docket_number: str
    shared: tuple[str, ...]


def vided_companions(
    conn: ReadConnection, keys: Iterable[str], *, own_case: str
) -> list[VidedCompanion] | None:
    """The SCOTUS dockets that carry any of ``keys``, most shared first.

    ``keys`` are VIDED keys (:func:`fedcourtsai.pipeline.vided.vided_keys`)
    read off the payload the caller holds, so a cell placed at a cutoff asks
    only about the filings its own docket showed by then; ``own_case`` is left
    out of the answer. Every other SCOTUS row carrying a key is read through
    the partial index that holds exactly those rows, and a row sharing at least
    one is kept: a candidate, since one filer's two unrelated VIDED briefs on a
    day read alike (:mod:`.pipeline.vided`), so the shared count orders them
    and ties break on the case id. Empty for no keys. ``None`` where the blob
    carries no such index, which is not the same answer as no companion:
    nothing was looked up.
    """
    if not _has_index(conn, VIDED_AMICUS_INDEX):
        return None
    wanted = set(keys)
    if not wanted:
        return []
    found: list[VidedCompanion] = []
    for record in conn.execute(
        "SELECT case_id, docket_number, vided_amicus FROM cases "
        f"INDEXED BY {VIDED_AMICUS_INDEX} WHERE court = ? AND vided_amicus IS NOT NULL",
        ("scotus",),
    ):
        other = str(record["case_id"])
        if other == own_case:
            continue
        shared = wanted.intersection(json.loads(record["vided_amicus"]))
        if shared:
            found.append(
                VidedCompanion(other, str(record["docket_number"] or ""), tuple(sorted(shared)))
            )
    found.sort(key=lambda companion: (-len(companion.shared), companion.case_id))
    return found


def _docket_id_of(case_id: str) -> int:
    return int(case_id.rsplit("/", 1)[1])


def _term_bar_refuses_number(query: PriorQuery) -> bool:
    """Whether the Term bar refuses a SCOTUS number before any row is read.

    A SCOTUS row's Term is read off its own docket number (:func:`case_year`),
    so a number at or past ``decided_before`` can only ever be screened out.
    Answering it before the read keeps a withheld docket from costing, or
    timing, any differently from one the corpus does not hold.
    """
    if query.court != "scotus" or query.decided_before is None or query.docket_number is None:
        return False
    term = scotus_term_year(query.docket_number)
    return term is not None and term >= query.decided_before


def merits_recency_key(row: CorpusRow) -> tuple[int, int]:
    """Sort key putting the newest merits judgment first, undated ones last.

    The :func:`recency_key` shape on ``merits_decided``: a judged prior ranks
    by when the Court decided it, not by the grant a Term or two earlier.
    """
    if row.merits_decided is not None:
        return (0, -row.merits_decided.toordinal())
    return (1, 0)


def _matches_merits_filters(row: CorpusRow, query: PriorQuery) -> bool:
    """Whether one masked row passes the query's merits-judgment and caption filters.

    Read off the row the caller is handed, after the replay mask: a judgment
    the clock withheld is ``None`` here and matches nothing, so a clocked
    filter cannot admit a row by a judgment that postdates the clock. The
    caption is compared case-insensitively as a substring.
    """
    if query.merits_judgment is not None:
        if row.merits_judgment is None:
            return False
        if query.merits_judgment not in (MERITS_JUDGMENT_ANY, row.merits_judgment):
            return False
    if query.case_name is not None:
        return query.case_name.casefold() in row.case_name.casefold()
    return True


#: The partial index over the rows carrying a parsed merits judgment, newest
#: judgment first. The merits-judgment filter scans it instead of the scope,
#: and the miss note counts from it; both first confirm it exists, since a
#: blob written before it carries none.
MERITS_JUDGED_INDEX = "idx_cases_merits_judged"


def _merits_scan(conn: ReadConnection, query: PriorQuery, clauses: list[str]) -> tuple[str, str]:
    """The ``FROM`` source and ``WHERE`` a merits-judgment filter scans.

    Every row the filter can match carries a judgment, so the partial index
    over the judged rows holds all of them: a few hundred entries against the
    scope's every row. Pinned for the reason :func:`_overlap_scan` pins: the
    table statistics say nothing about how few rows are judged. A blob with no
    such index is scanned as an overlap query's scope is.
    """
    where = f" WHERE {' AND '.join(clauses)}"
    if _has_index(conn, MERITS_JUDGED_INDEX):
        return f"cases INDEXED BY {MERITS_JUDGED_INDEX}", where
    if query.court is not None:
        return "cases INDEXED BY idx_cases_court", where
    return "cases", where


def _rank_scored(records: Iterable[Any], query: PriorQuery, limit: int) -> list[CorpusRow]:
    """The scored ranking over a candidate stream: relevance, then recency, then case id.

    Screens each record through the derived filters, masks it for the replay
    clock, requires the overlap filters and the merits filters where given, and
    keeps the best ``limit``. Under a ``merits_judgment`` filter recency is the
    judgment's date (:func:`merits_recency_key`), read off the masked row: a
    row that got this far carries a judgment the clock passed.
    """
    want_judges = set(query.judges)
    want_citations = set(query.citations)
    judged = query.merits_judgment is not None
    scored: list[tuple[int, tuple[int, int], str, CorpusRow]] = []
    for record in records:
        stored = _from_record(record)
        if not _screen_derived(stored, query):
            continue
        # Overlap reads what the cell will be handed, so a clocked citation
        # match never returns a prior whose cite postdates the clock; the
        # recency order reads the stored row, as the fast path's SQL does.
        row = _mask_for_replay_clock(stored, query)
        judge_overlap = want_judges & set(row.judges)
        citation_overlap = want_citations & set(row.citations)
        # Overlap filters are required when given: skip a row that shares none.
        if want_judges and not judge_overlap:
            continue
        if want_citations and not citation_overlap:
            continue
        if not _matches_merits_filters(row, query):
            continue
        score = len(judge_overlap) + len(citation_overlap)
        recency = merits_recency_key(row) if judged else recency_key(stored)
        scored.append((-score, recency, row.case_id, row))
    scored.sort(key=lambda item: (item[0], item[1], item[2]))
    return [row for *_, row in scored[:limit]]


def _exact_clauses(query: PriorQuery) -> tuple[list[str], list[object]]:
    """The SQL clauses, and their parameters, for the query's exact-match filters."""
    clauses: list[str] = []
    params: list[object] = []
    if query.court is not None:
        clauses.append("court = ?")
        params.append(query.court)
    if query.topic is not None:
        clauses.append("topic = ?")
        params.append(query.topic)
    if query.disposition is not None:
        clauses.append("disposition = ?")
        params.append(Disposition(query.disposition).value)
    if query.resolved_only:
        # Match the rotation's closed-case reading: a decision date closes a
        # case even when no disposition label was ever machine-derived —
        # otherwise decided-but-unlabeled rows are invisibly excluded from
        # precedent retrieval.
        clauses.append("(disposition IS NOT NULL OR date_decided IS NOT NULL)")
    if query.merits_judgment is not None:
        # Row-identical narrowing: the Python filter reads the masked row and
        # can only drop more. The judgment value rides the SQL too, so a
        # one-judgment filter reads that judgment's rows alone.
        clauses.append("merits_judgment IS NOT NULL")
        if query.merits_judgment != MERITS_JUDGMENT_ANY:
            clauses.append("merits_judgment = ?")
            params.append(query.merits_judgment)
    return clauses, params


def retrieve_priors(
    conn: ReadConnection,
    query: PriorQuery,
    *,
    limit: int = DEFAULT_PRIOR_LIMIT,
) -> list[CorpusRow]:
    """Return up to ``limit`` priors matching ``query``, most relevant first.

    The exact-match filters (``court`` / ``topic`` / ``disposition`` and the
    ``resolved_only`` toggle) are pushed into SQL so only a narrowed candidate
    set is scanned; the overlap filters (``judges`` / ``citations``, stored as
    JSON arrays) are applied in Python, where each match also contributes to the
    relevance score. Ranking is relevance descending, then most-recent decision,
    then ``case_id`` so the result is deterministic. With no overlap filter the
    relevance term is uniformly zero and the whole ranking is served by SQL off
    the recency index — the same ordering, a fraction of the pages — with a
    test pinning the two paths byte-identical.

    A ``citations`` filter narrows in SQL before any of that, where the blob
    carries the partial index over the populated rows: an empty ``citations``
    cannot overlap a non-empty want-set, so that index holds every row the
    filter can match and the scan is bounded to it rather than to the scope.

    A ``merits_judgment`` filter is bounded the same way, by the partial index
    over the judged rows, and ranks by the judgment's date; ``case_name`` then
    narrows those rows by caption.

    A ``docket_number`` lookup resolves its rows first
    (:func:`docket_number_rowids`) and narrows them by primary key, then ranks
    them on the scored path, under the same screens and replay mask.

    The derived screens run in Python on either path: ``era`` /
    ``decided_before``, and the ``exclude_non_cert`` default that keeps the
    SCOTUS letter forms out of a cert cell's priors. Screening after the SQL
    means the screened rows never spend a result slot, so a full page comes
    back whenever the corpus can fill one.
    """
    if limit <= 0:
        return []
    clauses, params = _exact_clauses(query)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""

    if query.docket_number is not None:
        # A one-docket lookup: the number resolves to a handful of rowids
        # first, and the rest of the query narrows those rows by primary key
        # instead of steering a scope walk. They then take the scored path
        # below, so the derived screens, the replay mask and the ranking are
        # the ones every other query gets.
        if _term_bar_refuses_number(query):
            return []
        rowids = docket_number_rowids(conn, query.docket_number, query.court)
        if not rowids:
            return []
        marks = ",".join("?" for _ in rowids)
        source, where = "cases", f" WHERE {' AND '.join([*clauses, f'rowid IN ({marks})'])}"
        params = [*params, *rowids]
    else:
        # The fast path needs its ORDER BY to be cheap: either the LIMIT is
        # pushable (no derived screen, so SQLite top-Ns without a full sort) or
        # a court equality lets the recency index serve the ordering outright.
        # A screened, court-less query has neither — an unbounded sort that
        # spills to a temp file the ranged backend's VFS refuses to open — so
        # that shape keeps the Python ranking, which scans exactly as it always
        # did.
        sortable = not _screens_in_python(query) or query.court is not None
        judged = query.merits_judgment is not None
        if not query.judges and not query.citations and not judged and sortable:
            return _retrieve_priors_ranked(conn, query, where, params, limit)
        if judged and not query.citations:
            # The judged rows are a few hundred, and their own ranking (newest
            # judgment first) is not the recency index's, so they take the
            # scored path off their partial index.
            source, where = _merits_scan(conn, query, clauses)
        else:
            source, where = _overlap_scan(
                conn, query, clauses, want_citations=bool(query.citations)
            )

    return _rank_scored(conn.execute(f"SELECT * FROM {source}{where}", params), query, limit)


def _scope_coverage(
    conn: ReadConnection, predicate: str, where: str, params: Sequence[object]
) -> tuple[int, int]:
    """``(rows matching predicate, total rows)`` within the query's court scope."""
    total = int(conn.execute(f"SELECT count(*) AS n FROM cases{where}", params).fetchone()["n"])
    clause = f"{where} AND {predicate}" if where else f" WHERE {predicate}"
    populated = int(
        conn.execute(f"SELECT count(*) AS n FROM cases{clause}", params).fetchone()["n"]
    )
    return populated, total


#: The partial index over the rows whose ``citations`` is non-empty. Named
#: because two readers pin it: the coverage sentinel counts from it, and the
#: citation filter scans it instead of the scope. Both first confirm it exists
#: — a blob written before it carries neither, and falls back to the scan it
#: always did rather than failing on a pinned index that is not there.
CITATIONS_PRESENT_INDEX = "idx_cases_citations_present"

#: Below this many rows carrying a reporter citation, a ``--citation`` filter
#: over that scope is worth a word before it runs: at this order it is a column
#: that was never filled rather than one whose values missed. Absolute rather
#: than a share of the scope, so reading it costs one index count however large
#: the scope is — a share would need the scope counted too, which is the walk
#: the sentinel is trying not to pay for.
SPARSE_CITATION_ROWS = 1_000


def _has_index(conn: ReadConnection, name: str) -> bool:
    """Whether this blob carries ``name`` — one page, off the schema table."""
    return (
        conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'index' AND name = ?", (name,)
        ).fetchone()
        is not None
    )


def citation_rows(conn: ReadConnection, court: str | None) -> int | None:
    """How many rows in the court scope carry any reporter citation, or ``None``.

    Index-served off :data:`CITATIONS_PRESENT_INDEX`, the partial index holding
    exactly the rows whose ``citations`` is non-empty: a few hundred entries on
    one page, against the visit to every row in scope that reading the column
    off the table costs. That is what lets a caller read the column's population
    *before* deciding anything about it, over the ranged backend as over a local
    file.

    ``None`` means the blob predates the index — a schema every writer open
    creates, so a transient state of an older published blob rather than a shape
    to plan around. Counting without it costs the scan the count exists to
    avoid, so the answer is "unknown" and the caller proceeds as it always did.
    """
    if not _has_index(conn, CITATIONS_PRESENT_INDEX):
        return None
    where = " WHERE court = ? AND" if court is not None else " WHERE"
    params: list[object] = [court] if court is not None else []
    # Pinned rather than left to the planner: the table statistics say nothing
    # about how thin the column is, so an unpinned plan takes a court index and
    # pays the row visits this read exists to avoid. Safe because the index was
    # just confirmed.
    row = conn.execute(
        f"SELECT count(*) AS n FROM cases INDEXED BY {CITATIONS_PRESENT_INDEX}"
        f"{where} citations != '[]'",
        params,
    ).fetchone()
    return int(row["n"])


def sparse_citation_notice(conn: ReadConnection, query: PriorQuery) -> str | None:
    """The word said *before* a ``--citation`` filter runs over a thin column.

    The ``citations`` column is filled only for the cert-granted slice the
    opinion walk reaches, so on the SCOTUS scope a citation filter is
    overwhelmingly likely to come back empty — and an empty result set says
    nothing about why. The coverage note on an empty result
    (:func:`sparse_filter_coverage`) is the same reading after the fact; saying
    it first means a caller whose filter *did* match still learns how little
    the column holds, and a caller whose filter did not is never left reading
    "no such case" into it.

    ``None`` where there is no citation filter, where the population cannot be
    read cheaply, or where the column is populated enough that a miss is a miss.
    """
    if not query.citations:
        return None
    populated = citation_rows(conn, query.court)
    if populated is None or populated >= SPARSE_CITATION_ROWS:
        return None
    scope = query.court if query.court is not None else "any court"
    return (
        f"citations filter: only {populated} row(s) in scope ({scope}) carry any reporter "
        "citation at all, and the column holds a case's OWN parallel cites (not a "
        "cases-citing-this-authority graph) — the filter is served off those rows alone, "
        "so an empty result here is far likelier a column that was never filled than a "
        "case that does not exist. To identify one known case by its cite, use the "
        "CourtListener MCP server; to retrieve priors here, filter on --court / "
        "--disposition / --era"
    )


def docket_number_miss_note(query: PriorQuery) -> str:
    """The word said when a docket-number lookup comes back empty.

    Static on purpose. Telling "the corpus does not hold this number" from
    "a filter screened it" would cost the lookup a second time on exactly the
    path that has already paid the slow half of it, and under a replay clock
    the distinction would say whether a docket the clock withholds exists at
    all. So the note names every reason the lookup can come back empty, and
    only an unclocked lookup is pointed at the open docket: a clocked one is a
    replay cell's, which must not go looking for what the clock withholds.
    """
    scope = query.court if query.court is not None else "any court"
    head = f"docket-number lookup: no row for {query.docket_number} ({scope})"
    if query.decided_before is not None or query.decided_before_day is not None:
        return (
            f"{head} — the corpus holds no such number in scope, the other filters "
            "screened it, or the replay clock does not admit it (a docket of the "
            "clock's own Term or later is never returned)"
        )
    return (
        f"{head} — the corpus holds no such number in scope, or the other filters "
        "screened it; the CourtListener MCP server can look a docket up by number"
    )


def merits_judged_rows(conn: ReadConnection, court: str | None) -> tuple[int, date | None] | None:
    """How many rows in the court scope carry a merits judgment, and the earliest.

    Index-served off :data:`MERITS_JUDGED_INDEX`, as :func:`citation_rows` is
    off its own; ``None`` where the blob predates the index, since counting
    without it is the scope walk the count exists to avoid.
    """
    if not _has_index(conn, MERITS_JUDGED_INDEX):
        return None
    where = " WHERE court = ? AND" if court is not None else " WHERE"
    params: list[object] = [court] if court is not None else []
    row = conn.execute(
        f"SELECT count(*) AS n, min(merits_decided) AS earliest "
        f"FROM cases INDEXED BY {MERITS_JUDGED_INDEX}{where} merits_judgment IS NOT NULL",
        params,
    ).fetchone()
    earliest = row["earliest"]
    return int(row["n"]), date.fromisoformat(str(earliest)[:10]) if earliest else None


def merits_filter_miss_note(conn: ReadConnection, query: PriorQuery) -> str:
    """The word said when a merits-judgment filter comes back empty.

    The judged rows are the decisions the live channel and the back-fill
    walked, which start at a known Term, so an empty result for a named older
    precedent means the corpus does not reach that far rather than that no
    such decision exists. An unclocked note says how many judged rows the
    scope holds and from when. A clocked one says only that the clock
    withholds later judgments: the count would be of rows the caller may not
    see.
    """
    scope = query.court if query.court is not None else "any court"
    head = f"merits-judgment filter: no judged row matched in scope ({scope})"
    if query.decided_before is not None or query.decided_before_day is not None:
        return (
            f"{head} — the other filters screened every judged row, or the replay "
            "clock withholds its judgment (a judgment that does not provably "
            "precede the clock is never matched)"
        )
    population = merits_judged_rows(conn, query.court)
    if population is None:
        return f"{head} — the other filters screened every row carrying a merits judgment"
    rows, earliest = population
    since = f", the earliest decided {earliest.isoformat()}" if earliest is not None else ""
    return (
        f"{head} — {rows} row(s) in scope carry a merits judgment{since}; a decision "
        "before that is not held as a judged row, so an empty result for an older "
        "precedent means the corpus does not reach it, not that it does not exist. "
        "The CourtListener MCP server finds a decided case by case name and court"
    )


def sparse_filter_coverage(
    conn: ReadConnection, query: PriorQuery, *, skip_citations: bool = False
) -> list[str]:
    """Coverage notes for the sparse columns a zero-row query filtered on.

    ``citations`` and ``topic`` are sparsely populated — neither the
    supremecourt.gov live channel nor the bulk docket seeds carry them — so a
    zero-row result through those filters usually means *missing data*, not
    *no match*: a distinction a predict cell cannot see from an empty result
    set, and exactly the silence that misleads it into retrying doomed query
    shapes. For each sparse filter the query uses, count how many rows in its
    court scope carry the column at all and render one note; empty when no
    sparse filter is in use. Callers surface the notes only on empty results,
    so the two count queries are paid on the already-wasted path. A
    docket-number lookup that came back empty gets
    :func:`docket_number_miss_note`, which counts nothing, and an empty
    merits-judgment filter :func:`merits_filter_miss_note`.

    ``skip_citations`` is for the caller that already said it: the citation
    sentinel (:func:`sparse_citation_notice`) reads the same population before
    the scan, and printing that reading twice over one result teaches nothing
    the first line did not.
    """
    notes: list[str] = []
    where = " WHERE court = ?" if query.court is not None else ""
    params: list[object] = [query.court] if query.court is not None else []
    scope = query.court if query.court is not None else "any court"
    if query.citations and not skip_citations:
        indexed = citation_rows(conn, query.court)
        if indexed is None:
            populated, total = _scope_coverage(conn, "citations != '[]'", where, params)
        else:
            # The populated half is index-served; the scope total is left, and
            # is the one scope-sized read on this path — it runs only where the
            # sentinel said nothing, which is a populated column or a blob with
            # no index, and only on an already-empty result.
            populated = indexed
            total = int(
                conn.execute(f"SELECT count(*) AS n FROM cases{where}", params).fetchone()["n"]
            )
        notes.append(
            f"citations filter: {populated} of {total} rows in scope ({scope}) carry "
            "citation data, and the column holds a case's OWN reporter cites (not a "
            "cases-citing-this-authority graph) — an empty result here usually means "
            "missing data, not no match"
        )
    if query.docket_number is not None:
        notes.append(docket_number_miss_note(query))
    if query.merits_judgment is not None:
        notes.append(merits_filter_miss_note(conn, query))
    if query.topic is not None:
        populated, total = _scope_coverage(conn, "topic IS NOT NULL", where, params)
        notes.append(
            f"topic filter: {populated} of {total} rows in scope ({scope}) carry a topic, "
            "and matching is exact against nature-of-suit strings like "
            "'3440 Other Civil Rights' (circuit rows only) — an empty result here "
            "usually means missing data or an inexact string, not no match"
        )
    return notes


def _rotation_rows(
    conn: sqlite3.Connection,
    *,
    limit: int,
    skip_closed: bool,
    only_scotus: bool = False,
    live_tier: Literal["live", "backfill"] | None = None,
    pulled_before: date | None = None,
    filed_since: date | None = None,
    exclude: frozenset[str] = frozenset(),
) -> list[CorpusRow]:
    """Stalest-first active cases: never-pulled first, then oldest ``last_pulled``.

    The shared query behind :func:`rotation_for_pull`. ``skip_closed`` drops cases
    carrying a realized ``disposition`` / ``date_decided`` (their outcome is known);
    ``only_scotus`` further restricts to SCOTUS dockets (the prediction scope);
    ``live_tier`` keeps only SCOTUS dockets under a CourtListener docket id that
    are in the live slice (``"live"``) or outside it (``"backfill"``), see
    :func:`rotation_for_pull`; ``pulled_before`` drops cases pulled on or after
    that date; ``filed_since`` keeps cases filed on or after that date;
    ``exclude`` drops the named case ids. Among equally stale cases the newest
    filing goes first, and ``case_id`` breaks ties so the order is deterministic.
    """
    if limit <= 0:
        return []
    clauses: list[str] = []
    params: list[object] = []
    if skip_closed:
        clauses.append("disposition IS NULL AND date_decided IS NULL")
    if only_scotus or live_tier is not None:
        clauses.append("court = 'scotus'")
    if live_tier is not None:
        # A live-first docket's id is synthetic (at or above the reserved base),
        # which CourtListener cannot fetch.
        clauses.append("CAST(substr(case_id, instr(case_id, '/') + 1) AS INTEGER) < ?")
        params.append(LIVE_DOCKET_ID_BASE)
        clauses.append(LIVE_SLICE_SQL if live_tier == "live" else f"NOT ({LIVE_SLICE_SQL})")
    if pulled_before is not None:
        clauses.append("(last_pulled IS NULL OR last_pulled < ?)")
        params.append(pulled_before.isoformat())
    if filed_since is not None:
        clauses.append("date_filed >= ?")
        params.append(filed_since.isoformat())
    if exclude:
        clauses.append(f"case_id NOT IN ({', '.join('?' for _ in exclude)})")
        params.extend(sorted(exclude))
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    cur = conn.execute(
        f"SELECT * FROM cases{where} "
        "ORDER BY last_pulled IS NOT NULL, last_pulled ASC, date_filed DESC, case_id ASC "
        "LIMIT ?",
        (*params, limit),
    )
    return [_from_record(record) for record in cur]


@dataclass(frozen=True)
class LiveRotation:
    """The live-scoped rotation's knobs (see :func:`rotation_for_pull`).

    ``min_interval_days``: a live-slice docket pulled fewer days ago than this
    waits, so its slot goes to the backfill. ``backfill_filed_since``: the
    earliest filing date the backfill tier reaches; ``None`` turns it off.
    """

    min_interval_days: int = 0
    backfill_filed_since: date | None = None


def rotation_for_pull(
    conn: sqlite3.Connection,
    *,
    limit: int,
    skip_closed: bool = True,
    eligible_reserve: int = 0,
    live: LiveRotation | None = None,
    today: date | None = None,
    exclude: frozenset[str] = frozenset(),
) -> list[CorpusRow]:
    """The next ``limit`` cases ``pull`` should refresh, stalest first.

    The CourtListener REST budget caps a run at a handful of dockets, so the
    governor refreshes the **oldest-``last_pulled``-first** slice of the active
    set and lets a large active set rotate over several days. Never-pulled cases
    (``last_pulled IS NULL``) are the stalest and sort ahead of any dated stamp;
    ``case_id`` breaks ties so the order is deterministic.

    With ``skip_closed`` (the default) a case that is **closed or resolved** —
    one carrying a realized ``disposition`` or a ``date_decided`` — is excluded,
    so no budget is spent re-fetching a docket whose outcome is already known.

    ``eligible_reserve`` reserves up to that many of the ``limit`` slots for the
    stalest **SCOTUS dockets** (the prediction scope), filled
    first; the remainder fall to the normal stalest-first rotation over the whole
    active set. This keeps the in-scope pool rotating fast enough to
    catch new docket activity before a case resolves, instead of waiting its turn
    behind the much larger active set. Reserve slots the SCOTUS pool cannot fill
    fall through to the general rotation, so the reserve never wastes budget; a
    case picked by the reserve is not picked again by the general fill.

    ``live`` replaces both with two tiers over open SCOTUS dockets under a
    CourtListener docket id (a live-first docket's synthetic id cannot be
    fetched), with no general fall-through, so a run may refresh fewer than
    ``limit``. First the dockets in the live slice (:data:`LIVE_SLICE_SQL`: the
    supremecourt.gov channel has written them), stalest first, leaving out any
    pulled within ``live.min_interval_days`` of ``today``: the live channel
    keeps these current from the Court's own docket, so the pull is their
    cross-check. The slots they leave go to the **backfill**: dockets outside
    the live slice filed on or after ``live.backfill_filed_since``, never-pulled
    first and the newest filing first, under the same spacing. The open SCOTUS
    rows with no filing date or an older one are left out: they are mostly
    bulk-loaded historical dockets left open for want of a recorded
    disposition. ``eligible_reserve`` is ignored.

    ``exclude`` names cases another pass owns, so this rotation never reads them:
    the AI watchlist's dockets, which ``watchlist-refresh`` keeps current on its
    own share and without event extraction.
    """
    if limit <= 0:
        return []
    if live is not None:
        pulled_before = (
            (today or date.today()) - timedelta(days=live.min_interval_days - 1)
            if live.min_interval_days > 0
            else None
        )
        live_picked = _rotation_rows(
            conn,
            limit=limit,
            skip_closed=skip_closed,
            live_tier="live",
            pulled_before=pulled_before,
            exclude=exclude,
        )
        if live.backfill_filed_since is not None:
            live_picked += _rotation_rows(
                conn,
                limit=limit - len(live_picked),
                skip_closed=skip_closed,
                live_tier="backfill",
                pulled_before=pulled_before,
                filed_since=live.backfill_filed_since,
                exclude=exclude,
            )
        return live_picked
    reserve = min(eligible_reserve, limit)
    picked: list[CorpusRow] = []
    seen: set[str] = set()
    if reserve > 0:
        for row in _rotation_rows(
            conn, limit=reserve, skip_closed=skip_closed, only_scotus=True, exclude=exclude
        ):
            picked.append(row)
            seen.add(row.case_id)
    remaining = limit - len(picked)
    if remaining > 0:
        # Over-fetch by the reserved count so dropping cases already taken by the
        # eligible reserve still leaves ``remaining`` distinct general cases.
        for row in _rotation_rows(
            conn, limit=remaining + len(seen), skip_closed=skip_closed, exclude=exclude
        ):
            if row.case_id in seen:
                continue
            picked.append(row)
            seen.add(row.case_id)
            if len(picked) >= limit:
                break
    return picked


# SQL October-Term-year expression over the modern Term-prefixed docket form,
# with the same century pivot as `scotus_term_year` (>= 30 -> 19xx). Requires
# the GLOB prefilter so the leading two characters are digits; candidates are
# re-verified in Python by each rotation's own form check (`is_modern_cert` for
# the cert rotation, the strict application-number parser for the interim one).
_TERM_YEAR_SQL = (
    "CASE WHEN CAST(substr(docket_number, 1, 2) AS INTEGER) >= 30 "
    "THEN 1900 + CAST(substr(docket_number, 1, 2) AS INTEGER) "
    "ELSE 2000 + CAST(substr(docket_number, 1, 2) AS INTEGER) END"
)


# SQL literal of `schemas.GRANTED_DISPOSITIONS`, built from the constant so the
# rotation's granted-docket retention and `granted_flag` can never disagree on
# membership. Deliberately the full granted set, though only the dispositions
# that open a merits proceeding ever mint one: the open-merits-event EXISTS
# beside it is what carries that subset distinction, so a GVR or summary
# reversal (no merits event) still exits. Safe to inline: the values are
# closed-enum code constants, never user input.
_GRANTED_SQL = ", ".join(f"'{d.value}'" for d in sorted(GRANTED_DISPOSITIONS))

# A pending petition's conference-proximity sort key: the distributed-leads
# ordering exists because a distributed *pending* petition is days from its
# order-list result. A granted docket retained for its merits proceeding still
# carries the (past) conference that produced the grant, so keying it on that
# date would park the whole granted cohort at the head of every cycle until
# judgment; masking the date once a disposition lands returns those rows to the
# staleness rotation.
_PENDING_CONFERENCE_SQL = "(CASE WHEN disposition IS NULL THEN distributed_for_conference END)"


def _pending_conference_sql(order_list_lag_days: int | None) -> str:
    """The conference-tier sort key, with a read past conference demoted.

    :data:`_PENDING_CONFERENCE_SQL`, plus — when ``order_list_lag_days`` is set
    — NULL for a row live-polled *after* its conference date plus that many
    days. By then the conference's order list has issued and this poll has
    read it, so a petition still pending (held, CVSG, rescheduled without a new
    distribution entry) is not days from a result any more: re-polling it each
    cycle buys nothing until its docket moves, and keyed on its past date it
    would lead every cycle indefinitely. Demoted, it rotates on Term and
    staleness like any undistributed pending row, under the overdue bound. A
    never-polled row (NULL stamp) and one polled only inside the lag keep the
    tier; a relist or new distribution writes a later conference date, which
    re-admits the row. The lag is an int, inlined as a date modifier.
    """
    if order_list_lag_days is None:
        return _PENDING_CONFERENCE_SQL
    if order_list_lag_days < 0:
        raise ValueError(f"order_list_lag_days must be >= 0, got {order_list_lag_days}")
    modifier = f"'+{int(order_list_lag_days)} days'"
    return (
        "(CASE WHEN disposition IS NOT NULL THEN NULL "
        f"WHEN last_live_polled > date(distributed_for_conference, {modifier}) THEN NULL "
        "ELSE distributed_for_conference END)"
    )


# The overdue tier's sort key: the stored poll date when it falls before the
# bound parameter, else NULL. A NULL bound (the tier disabled) or a never-polled
# row compares to NULL, so neither is overdue. ISO date text orders as dates.
_OVERDUE_SQL = "(CASE WHEN last_live_polled < ? THEN last_live_polled END)"

# The live petitions (:func:`live_rotation` states the test), one parameter: the
# Term floor. Shared by the rotation and by the order-named read, so a docket an
# order names is polled ahead of its turn only where the rotation would poll it
# at all.
_LIVE_PETITION_SQL = (
    "SELECT * FROM cases WHERE court = 'scotus' "
    "AND date_decided IS NULL "
    "AND (disposition IS NULL "
    f"     OR (disposition IN ({_GRANTED_SQL}) "
    "         AND EXISTS (SELECT 1 FROM events "
    "                     WHERE events.case_id = cases.case_id "
    "                     AND events.resolved = 0 AND events.stage = 'merits'))) "
    "AND docket_number GLOB '[0-9][0-9]-*' "
    f"AND {_TERM_YEAR_SQL} >= ? "
    "AND EXISTS (SELECT 1 FROM events "
    "            WHERE events.case_id = cases.case_id AND events.resolved = 0) "
)

# The unresolved applications (:func:`application_rotation` states the test),
# one parameter: the Term floor.
_UNRESOLVED_APPLICATION_SQL = (
    "SELECT * FROM cases WHERE court = 'scotus' "
    "AND disposition IS NULL AND date_decided IS NULL "
    "AND docket_number GLOB '[0-9][0-9]A*' "
    f"AND {_TERM_YEAR_SQL} >= ? "
)


def live_rotation(
    conn: sqlite3.Connection,
    *,
    limit: int,
    term_floor_year: int = 2017,
    overdue_before: date | None = None,
    overdue_limit: int | None = None,
    order_list_lag_days: int | None = None,
    never_polled_reserve: int = 0,
    exclude: Collection[str] = (),
) -> list[CorpusRow]:
    """The next ``limit`` live petitions the live poller should refresh.

    ``exclude`` names rows the cycle already holds a slot for (the order-named
    rows, :func:`order_named_rows`): no tier returns one, and the ``limit``
    slots go to the rows behind them.

    The SCOTUS live channel's counterpart of :func:`rotation_for_pull`: live
    modern-cert dockets from ``term_floor_year`` forward — the floor the
    reachability probe established (docs/live-sources.md). A docket is live
    while it is **pending** (no disposition, no termination, an open event) or
    **granted with its merits proceeding open** (a granted-set disposition, an
    unresolved ``merits``-stage event — minted at the cert grant — and no
    docket-level decision yet: the case stays on the merits docket until the
    judgment). **Overdue dockets lead**: a row last live-polled before
    ``overdue_before`` sorts ahead of every priority tier, stalest first, which
    is what bounds how long any polled docket can go unpolled — the priority
    tiers below are each unbounded in size, so without this tier a large enough
    one holds the whole per-cycle cap indefinitely and everything behind it
    is never reached. A never-polled row is not overdue (it has no stamp to age);
    it keeps its ordinary priority-tier place. ``None`` disables the tier.
    ``overdue_limit`` caps how many of the ``limit`` slots the overdue tier may
    take (``None``: uncapped), so a large backlog drains over several cycles
    while the priority tiers keep the rest of each one; an overdue row past the
    cap keeps its ordinary place below. Then
    **distributed pending petitions** (nearest conference first — they are
    days from resolution, the opposite of stalest-first; a past conference date
    sorts first of all, since that petition is overdue for its order-list
    result; a granted docket's stale conference date is masked —
    :data:`_PENDING_CONFERENCE_SQL`; within one conference, never-polled then
    stalest first, so a conference's whole distributed set is re-read after its
    order list rather than its newest Term's dockets over and over), then
    recent Terms first, then
    never-polled before stale, then ``case_id`` for determinism. A past
    conference leads only until a poll more than ``order_list_lag_days`` after
    it has read that conference's order list; that poll demotes the row to the
    Term tiers (:func:`_pending_conference_sql`; ``None`` never demotes). Rotates on
    ``last_live_polled``, never ``last_pulled``, so the CourtListener
    enrichment rotation is undisturbed.

    **Never-polled reserve.** Inside the tiers, recent Terms lead and the
    current Terms always hold more than ``limit`` rows, so an older Term's
    never-polled row would otherwise never reach a cycle.
    ``never_polled_reserve`` slots go to such rows, oldest Term first (see
    :func:`never_polled_rows`). The reserve takes its slots whatever the
    distributed set's size and yields only to the overdue tier, so it shrinks
    while an overdue backlog drains. It displaces the cycle's tail: the Term
    tiers, or while the distributed petitions fill the cap, the most recently
    polled petitions of the last conference the cycle reaches, which can be a
    past conference's awaiting its order-list read; the next cycle reaches
    them. Its rows are listed last. 0 disables it.
    """
    if limit <= 0:
        return []
    picked = _live_rotation_tiers(
        conn,
        limit=limit,
        term_floor_year=term_floor_year,
        overdue_before=overdue_before,
        overdue_limit=overdue_limit,
        order_list_lag_days=order_list_lag_days,
        exclude=exclude,
    )
    if never_polled_reserve <= 0:
        return picked
    # Only the overdue tier is held ahead of the reserve: the tiers lead with
    # it, capped at ``overdue_limit``, so the first such stale rows are the tier.
    overdue = (
        [
            row.case_id
            for row in picked
            if row.last_live_polled is not None and row.last_live_polled < overdue_before
        ]
        if overdue_before is not None
        else []
    )
    protected = set(overdue if overdue_limit is None else overdue[:overdue_limit])
    free = limit - len(protected)
    reserve = never_polled_rows(
        conn,
        limit=min(never_polled_reserve, free),
        term_floor_year=term_floor_year,
        exclude=protected | set(exclude),
    )
    if not reserve:
        return picked
    reserved = {row.case_id for row in reserve}
    head = [row for row in picked if row.case_id in protected]
    tail = [row for row in picked if row.case_id not in protected and row.case_id not in reserved]
    # Listed last, so a cycle cut short by its wall-clock budget loses reserve
    # rows before the conference petitions it displaced room from.
    return head + tail[: limit - len(head) - len(reserve)] + reserve


def never_polled_rows(
    conn: sqlite3.Connection, *, limit: int, term_floor_year: int, exclude: Collection[str]
) -> list[CorpusRow]:
    """Up to ``limit`` live rows the channel has never polled, oldest Term first.

    Only the row the identity join resolves its number to
    (:func:`scotus_case_ids_by_docket_numbers`, lowest docket id) qualifies. A
    poll writes to the row it was asked about, so polling a second upstream row
    for a number would fill a duplicate with the same facts and every figure
    counting rows would count the petition twice; such a row is passed over and
    left as it is. A row whose number already has a polled sibling is dropped
    in SQL, through the live-docket index, before the join is asked, and so is
    one stored under the same spelling as a lower docket id, which the join
    would pass over every cycle. The join still decides between spellings that
    normalize alike; the candidates are read a page at a time until ``limit``
    qualify, so such rows cannot hold the head of the order and starve the
    reserve, and the scan stops after ``_RESERVE_SCAN_PAGES`` pages.
    """
    if limit <= 0:
        return []
    page = (limit + len(exclude)) * 4 + 50
    picked: list[CorpusRow] = []
    for number in range(_RESERVE_SCAN_PAGES):
        candidates = _never_polled_page(
            conn, term_floor_year=term_floor_year, size=page, offset=number * page
        )
        eligible = [row for row in candidates if is_modern_cert(row) and row.case_id not in exclude]
        canonical = scotus_case_ids_by_docket_numbers(conn, [row.docket_number for row in eligible])
        picked += [
            row
            for row in eligible
            if canonical.get(normalize_docket_number(row.docket_number) or "") == row.case_id
        ]
        if len(picked) >= limit or len(candidates) < page:
            break
    return picked[:limit]


# Pages of never-polled candidates one cycle reads before its reserve gives up.
_RESERVE_SCAN_PAGES = 10


def _never_polled_page(
    conn: sqlite3.Connection, *, term_floor_year: int, size: int, offset: int
) -> list[CorpusRow]:
    """One page of :func:`never_polled_rows`'s candidates, oldest Term first.

    A row stored under the same spelling as a lower docket id is dropped by
    joining each candidate to its spelling's lowest id, computed once per page
    in ``lowest``. The live-docket index covers only polled rows, so a
    correlated lower-id probe would walk every SCOTUS row for each candidate.
    """
    term_year = _TERM_YEAR_SQL.replace("docket_number", "cases.docket_number")
    cur = conn.execute(
        "WITH lowest AS ("
        "    SELECT docket_number, MIN(CAST(substr(case_id, 8) AS INTEGER)) AS low_id "
        "    FROM cases WHERE court = 'scotus' AND docket_number GLOB '[0-9][0-9]-*' "
        "    GROUP BY docket_number) "
        "SELECT cases.* FROM cases JOIN lowest "
        "    ON lowest.docket_number = cases.docket_number "
        "    AND lowest.low_id = CAST(substr(cases.case_id, 8) AS INTEGER) "
        "WHERE cases.court = 'scotus' "
        "AND cases.date_decided IS NULL AND cases.disposition IS NULL "
        "AND cases.last_live_polled IS NULL "
        "AND cases.docket_number GLOB '[0-9][0-9]-*' "
        f"AND {term_year} >= ? "
        "AND EXISTS (SELECT 1 FROM events "
        "            WHERE events.case_id = cases.case_id AND events.resolved = 0) "
        "AND NOT EXISTS (SELECT 1 FROM cases AS sibling "
        "                WHERE sibling.court = 'scotus' "
        "                AND sibling.docket_number = cases.docket_number "
        "                AND sibling.last_live_polled IS NOT NULL) "
        f"ORDER BY {term_year} ASC, cases.case_id ASC LIMIT ? OFFSET ?",
        (term_floor_year, size, offset),
    )
    return [_from_record(record) for record in cur]


def _live_rotation_tiers(
    conn: sqlite3.Connection,
    *,
    limit: int,
    term_floor_year: int,
    overdue_before: date | None,
    overdue_limit: int | None,
    order_list_lag_days: int | None,
    exclude: Collection[str] = (),
) -> list[CorpusRow]:
    """:func:`live_rotation`'s tiers: overdue, distributed, then Term."""
    excluded = set(exclude)
    # Each read over-fetches by the excluded rows, which the filter then drops.
    spare = len(excluded)
    live_sql = _LIVE_PETITION_SQL
    # Within one conference, staleness leads the Term: every distributed
    # petition on a conference must be re-read once its order list issues, and
    # a Term-first order lets the newest Term's still-pending dockets (relisted,
    # rescheduled) hold the head of every cycle while an older Term's petitions
    # on the same conference are never reached.
    conference = _pending_conference_sql(order_list_lag_days)
    priority_order = (
        f"{conference} IS NULL, {conference} ASC, "
        f"CASE WHEN {conference} IS NOT NULL THEN last_live_polled END ASC, "
        f"{_TERM_YEAR_SQL} DESC, last_live_polled IS NOT NULL, "
        "last_live_polled ASC, case_id ASC"
    )
    cutoff = overdue_before.isoformat() if overdue_before is not None else None
    # Over-fetch to cover candidates the Python re-verification drops (labeled
    # docket-number spellings the raw GLOB admits but `is_modern_cert` rejects).
    if overdue_limit is None:
        sql = (
            f"{live_sql}ORDER BY {_OVERDUE_SQL} IS NULL, {_OVERDUE_SQL} ASC, "
            f"{priority_order} LIMIT ?"
        )
        cur = conn.execute(sql, (term_floor_year, cutoff, cutoff, limit * 2 + spare))
        picked = [
            row
            for record in cur
            if is_modern_cert(row := _from_record(record)) and row.case_id not in excluded
        ]
        return picked[:limit]
    overdue: list[CorpusRow] = []
    if cutoff is not None and overdue_limit > 0:
        cur = conn.execute(
            f"{live_sql}AND last_live_polled < ? "
            f"ORDER BY last_live_polled ASC, {priority_order} LIMIT ?",
            (term_floor_year, cutoff, min(overdue_limit, limit) * 2 + spare),
        )
        overdue = [
            row
            for record in cur
            if is_modern_cert(row := _from_record(record)) and row.case_id not in excluded
        ]
        overdue = overdue[: min(overdue_limit, limit)]
    taken = {row.case_id for row in overdue}
    cur = conn.execute(
        f"{live_sql}ORDER BY {priority_order} LIMIT ?",
        (term_floor_year, (limit + len(taken)) * 2 + spare),
    )
    rest = [
        row
        for record in cur
        if is_modern_cert(row := _from_record(record))
        and row.case_id not in taken
        and row.case_id not in excluded
    ]
    picked = overdue + rest
    return picked[:limit]


def freshness_carryover_rows(
    conn: sqlite3.Connection, *, exclude: Collection[str], limit: int
) -> list[CorpusRow]:
    """Undecided predict-relevant SCOTUS rows a cycle did not poll, most recently polled first.

    The document-freshness pass's second source of candidates
    (:func:`fedcourtsai.pipeline.live.refresh_stale_documents`). That pass
    checks the cases a cycle polled; a stale case its per-cycle cap declined is
    owed again only at its next poll, which can be a week away, while its
    stored payload already names what it owes. These rows are offered to the
    check from that stored payload, so a declined case is reached again the
    next cycle without an upstream read.

    Predict-relevant is :func:`fedcourtsai.pipeline.document_backfill.is_predict_relevant`:
    queued for prediction, or selected by the salience gate. Undecided is the
    live poller's own test (:func:`live_rotation`): no decision date, no
    disposition or a granted one with its merits proceeding open, and an open
    event. A row never live-polled carries no live payload to select from, so it
    is left out. ``exclude`` names the rows the cycle already polled.

    Most recently polled first, because the case a capped pass just declined is
    a recently polled one, and the stalest-polled rows are the ones the
    poller's own rotation reaches next.
    """
    if limit <= 0:
        return []
    sql = (
        "SELECT * FROM cases WHERE court = 'scotus' "
        "AND date_decided IS NULL "
        "AND last_live_polled IS NOT NULL "
        "AND (predict_queued_at IS NOT NULL OR salience_selected = 1) "
        "AND (disposition IS NULL "
        f"     OR (disposition IN ({_GRANTED_SQL}) "
        "         AND EXISTS (SELECT 1 FROM events "
        "                     WHERE events.case_id = cases.case_id "
        "                     AND events.resolved = 0 AND events.stage = 'merits'))) "
        "AND EXISTS (SELECT 1 FROM events "
        "            WHERE events.case_id = cases.case_id AND events.resolved = 0) "
        "ORDER BY last_live_polled DESC, case_id ASC"
    )
    excluded = set(exclude)
    rows: list[CorpusRow] = []
    for record in conn.execute(sql):
        row = _from_record(record)
        if row.case_id in excluded:
            continue
        rows.append(row)
        if len(rows) >= limit:
            break
    return rows


def application_rotation(
    conn: sqlite3.Connection, *, limit: int, term_floor_year: int = 2017
) -> list[CorpusRow]:
    """The next ``limit`` unresolved applications the live poller should re-poll.

    The interim docket's counterpart of :func:`live_rotation`, which the
    ``'[0-9][0-9]-*'`` cert GLOB can never reach (an application docket is
    ``24A1099``): unresolved applications (no disposition, no termination) from
    ``term_floor_year`` forward — the cert streams' reachability floor, applied
    here by inference since both forms ride the same upstream JSON endpoint
    (the probe's stated conclusions cover the petition streams; extend it to
    the application sequence when it is next re-run). Recent Terms first, then never-polled
    before stale, then ``case_id`` for determinism; no conference ordering,
    because an application is never distributed. Rotates on ``last_live_polled``
    exactly as the cert rotation does, sharing the stamp — an application is
    only ever polled by the live channel, so the shared key costs nothing and
    keeps one staleness clock per row.
    """
    if limit <= 0:
        return []
    sql = (
        f"{_UNRESOLVED_APPLICATION_SQL}"
        f"ORDER BY {_TERM_YEAR_SQL} DESC, last_live_polled IS NOT NULL, "
        "last_live_polled ASC, case_id ASC LIMIT ?"
    )
    # Over-fetch to cover candidates the Python re-verification drops (spellings
    # the raw GLOB admits but the strict application-number parser — the form
    # the upstream endpoint can actually be addressed by — rejects). A stored
    # display annotation is stripped before that parse rather than dropped by
    # it: an annotated application is addressable at its number, so excluding it
    # would strand a live docket the rotation exists to poll.
    cur = conn.execute(sql, (term_floor_year, limit * 2))
    picked = [
        row
        for record in cur
        if parse_scotus_application_number(
            strip_docket_annotation((row := _from_record(record)).docket_number)
        )
        is not None
    ]
    return picked[:limit]


def order_named_rows(
    conn: sqlite3.Connection, named: Mapping[str, date], *, term_floor_year: int = 2017
) -> tuple[list[CorpusRow], list[CorpusRow]]:
    """The live petitions and unresolved applications an order names and still owes a poll.

    ``named`` maps a docket number to the latest day an order document names it
    (:func:`fedcourtsai.pipeline.order_named.read_order_named`). A row is owed
    only while it is one its rotation would poll at all (:func:`live_rotation`,
    :func:`application_rotation`: the same tests, so a decided docket named in
    a rehearing denial is never re-polled).

    A **petition** is owed while its ``last_live_polled`` is not after that
    day. The stamp is a date, so a poll on the order's own day cannot say
    whether it ran before the order was entered: the row stays owed through
    that day, and the first poll of the next one clears it. The stamp is a UTC
    day and the document's day is the Court's own, so an order entered in the
    Eastern evening, after a poll already stamped the next UTC day, is not owed
    and the row keeps its ordinary place.

    An **application** is owed for as long as it is named and unresolved,
    whatever its stamp. An order that names an application almost always
    disposes of it, so a named application the corpus still holds open is one
    whose docket no poll has read the order on: the Court can post the order's
    entry to an application's docket most of a day after the order issues, and
    a poll dated after the order then reads the docket as it stood before.
    The stamp cannot tell that poll from one that read the entry; the open row
    can. The rare application an order names without disposing of it is
    re-polled each cycle until its order leaves the caller's window.

    Each number resolves through the identity join
    (:func:`scotus_case_ids_by_docket_numbers`, lowest docket id), so a
    caption-only upstream duplicate is never polled into a second full row. A
    number no row carries is left to discovery. Petitions, then applications,
    each never-polled first, then stalest, then ``case_id``.
    """
    if not named:
        return [], []
    days: dict[str, date] = {}
    for raw, day in named.items():
        norm = normalize_docket_number(raw)
        if norm is not None and (norm not in days or day > days[norm]):
            days[norm] = day
    owed = {
        case_id: days[norm]
        for norm, case_id in scotus_case_ids_by_docket_numbers(conn, days).items()
    }
    petitions: list[CorpusRow] = []
    applications: list[CorpusRow] = []
    case_ids = sorted(owed)
    marks = ",".join("?" for _ in case_ids)
    for select, rows, until_resolved in (
        (_LIVE_PETITION_SQL, petitions, False),
        (_UNRESOLVED_APPLICATION_SQL, applications, True),
    ):
        for record in conn.execute(
            f"{select}AND case_id IN ({marks})", (term_floor_year, *case_ids)
        ):
            row = _from_record(record)
            polled = row.last_live_polled
            if until_resolved or polled is None or polled <= owed[row.case_id]:
                rows.append(row)
    petitions = [row for row in petitions if is_modern_cert(row)]
    applications = [
        row
        for row in applications
        if parse_scotus_application_number(strip_docket_annotation(row.docket_number)) is not None
    ]

    def stalest_first(row: CorpusRow) -> tuple[bool, date, str]:
        return (row.last_live_polled is not None, row.last_live_polled or date.min, row.case_id)

    return sorted(petitions, key=stalest_first), sorted(applications, key=stalest_first)


def transcript_owed_rows(
    conn: sqlite3.Connection,
    *,
    since: date,
    grant_event_id: str,
    argued_event_id: str,
    term_floor_year: int = 2017,
) -> list[CorpusRow]:
    """The argued dockets whose stored transcript has not yet opened the post-argument moment.

    The transcript pass latches ``argument_transcript_at`` and the moment is
    minted by the case's next poll, so a row is owed that poll while it is one
    the rotation would poll at all (:func:`live_rotation`: the same SQL test), its
    transcript day is on or after ``since``, and the events table holds the
    open grant moment (``grant_event_id``) and no post-argument one
    (``argued_event_id``). The remaining tests are the mint's own guards as the
    stored row can state them (no merits judgment, no recorded termination, a
    grant a merits proceeding follows, and not excluded from prediction, since
    the poll reads no open event on an excluded row), so a row
    returned here mints at its poll and leaves the list, and one that cannot
    mint is never returned. A row whose poll fails is returned again, the
    poll stamp notwithstanding. ``since`` bounds that, and a row those guards
    misjudge: past it the row waits for its ordinary turn. Newest argument
    first, then ``case_id``.
    """
    sql = (
        f"{_LIVE_PETITION_SQL}"
        "AND argument_transcript_at IS NOT NULL AND argument_transcript_at >= ? "
        "AND merits_judgment IS NULL AND merits_terminated IS NULL "
        "AND predict_excluded = 0 "
        "AND EXISTS (SELECT 1 FROM events "
        "            WHERE events.case_id = cases.case_id "
        "            AND events.event_id = ? AND events.resolved = 0) "
        "AND NOT EXISTS (SELECT 1 FROM events "
        "                WHERE events.case_id = cases.case_id AND events.event_id = ?) "
        "ORDER BY argument_transcript_at DESC, case_id"
    )
    cur = conn.execute(sql, (term_floor_year, since.isoformat(), grant_event_id, argued_event_id))
    return [row for record in cur if opens_merits_proceeding(row := _from_record(record))]


def conference_watchlist(conn: ReadConnection, *, term_floor_year: int = 2017) -> list[CorpusRow]:
    """Every pending petition distributed for a conference, nearest date first.

    The live cert watchlist read: pending modern-cert petitions whose
    proceedings carry a parsed ``distributed_for_conference``, ordered by that
    date then ``case_id``. The pending-before-conference set — the September
    framing's long-conference set is a date-slice of it — exposed via the
    ``conference-set`` CLI so the set is visible before a live run fires.
    """
    sql = (
        "SELECT * FROM cases WHERE court = 'scotus' "
        "AND disposition IS NULL AND date_decided IS NULL "
        "AND distributed_for_conference IS NOT NULL "
        "AND docket_number GLOB '[0-9][0-9]-*' "
        f"AND {_TERM_YEAR_SQL} >= ? "
        "ORDER BY distributed_for_conference ASC, case_id ASC"
    )
    return [
        row
        for record in conn.execute(sql, (term_floor_year,))
        if is_modern_cert(row := _from_record(record))
    ]


# The resolution-date expression `idx_cases_priors_recency` is built over (see
# `_migrate_cases`), spelled against a qualified `cases` so it can sit in a join.
# `IS NULL` over it is the SQL form of "``resolution_date`` has not happened yet":
# on SCOTUS the cert grant/denial date, elsewhere the docket decision date.
_UNRESOLVED_SQL = (
    "(CASE WHEN cases.court = 'scotus' "
    "THEN coalesce(cases.date_cert_granted, cases.date_cert_denied, cases.date_decided) "
    "ELSE cases.date_decided END) IS NULL"
)


# The still-predictable screen both candidate windows below apply to `cases`, so
# the two cannot drift: undisposed, no resolution date, unlatched, and carrying
# at least one unresolved event. One `?` placeholder, the court.
_STILL_PREDICTABLE_SQL = (
    "cases.court = ? "
    f"AND {_UNRESOLVED_SQL} "
    "AND cases.disposition IS NULL "
    "AND cases.predict_excluded = 0 "
    "AND EXISTS (SELECT 1 FROM events "
    "            WHERE events.case_id = cases.case_id AND events.resolved = 0)"
)

# Both windows hand candidates over most recently live-polled first, never-polled
# rows at the tail, `case_id` breaking ties — so the same corpus always yields the
# same window, whichever one answered.
_CANDIDATE_ORDER_SQL = "ORDER BY cases.last_live_polled DESC, cases.case_id ASC LIMIT ?"


def snapshot_bearing_open_cases(conn: ReadConnection, *, court: str, limit: int) -> list[CorpusRow]:
    """Up to ``limit`` still-predictable cases the blob stores a snapshot for.

    The bounded candidate window a caller needing *some* case it can actually
    provision reads — the integration suite's run-time case resolver
    (:func:`fedcourtsai.integration_check.resolve_integration_case`).

    A row qualifies when the blob holds a snapshot for it, it carries no
    ``disposition`` and no resolution date (:func:`resolution_date` — the cert
    grant/denial date on SCOTUS, so a granted petition awaiting its merits
    judgment is *not* still-predictable at the case baseline, which is the shape
    a forward provisioning gate refuses), it carries no predict-scope exclusion
    latch, and it has at least one unresolved event. Ordered by
    ``last_live_polled`` **descending** — most recently polled first, never-polled
    rows at the tail — with ``case_id`` breaking ties, so the same corpus always
    yields the same window. The live poll is the freshness signal that matters
    here and ``last_pulled`` is not: the pull governor rotates over the whole
    active set including the historical bulk import, so its newest stamps are
    ancient dockets a repair sweep happened to touch, while the live channel
    stamps exactly the modern petitions the suite wants.

    **The snapshot set is what makes this bounded**, and it is why the join is
    written to drive from ``snapshots``: that table covers a tiny fraction of the
    corpus, so a co-routine over ``idx_snapshots_case`` feeding point seeks into
    ``idx_cases_priors_recency`` visits candidates in the thousands rather than
    walking the court's whole slice — the difference between a page or two of
    ranged reads and the blob. ``CROSS JOIN`` states that order rather than
    leaving it to the planner, which otherwise drives from ``cases`` and walks
    every undisposed row in the court to find the few that are snapshotted.

    Empty over a blob that carries no snapshot rows: an estate written
    *entirely* under the **corpus-split** mode, whose payloads only ever reached
    the content store. The seeded staging slice is one. The production corpus is
    not — it is split-on, but it keeps every snapshot row written before the
    cutover, so its window answers. Callers must handle the empty case, since
    there it means "cannot tell from the index", not "no such case" —
    :func:`payload_reads_offloaded` is the seam that says whether the store is
    worth asking, and :func:`still_predictable_open_cases` is the window that
    asks it.

    The remaining screen stays with the caller, which holds the connection: the full
    scope reason (:func:`out_of_scope_reason_full`, whose snapshot-aware rules
    the ``predict_excluded`` latch cannot carry on its own).
    """
    if limit <= 0:
        return []
    sql = (
        "SELECT cases.* FROM (SELECT DISTINCT case_id FROM snapshots) AS snap "
        "CROSS JOIN cases ON cases.case_id = snap.case_id "
        f"WHERE {_STILL_PREDICTABLE_SQL} {_CANDIDATE_ORDER_SQL}"
    )
    return [_from_record(record) for record in conn.execute(sql, (court, limit))]


def still_predictable_open_cases(
    conn: ReadConnection, *, court: str, limit: int
) -> list[CorpusRow]:
    """Up to ``limit`` still-predictable cases, whether or not the blob snapshots them.

    :func:`snapshot_bearing_open_cases` without the snapshot join: the same
    predicates on ``cases`` and the same ordering, so the two windows agree on
    every case both can see and a caller that falls back from one to the other
    changes only *where the snapshot fact comes from*.

    The window for an estate whose snapshots are not in the blob to be found in —
    a slice seeded under the **corpus-split** mode, where the payloads live only
    in the content store. There the snapshot-driven window is empty by
    construction, so the snapshot screen cannot be a join and moves to the
    caller, which probes the store per candidate.

    Unlike its sibling this is **not** self-bounding, and ``limit`` bounds less
    than it looks like it does. No index serves this ordering —
    ``idx_cases_priors_recency`` is built over the resolution-date expression,
    not ``last_live_polled`` — so the plan is a search of the court's
    still-predictable slice feeding a temp-B-tree sort, and ``LIMIT`` caps the
    rows *returned*, not the rows *visited*. The walk is therefore proportional
    to the court's undisposed slice however small ``limit`` is; what ``limit``
    genuinely caps is what the caller does *per returned row*, which for the
    caller this exists for is a content-store round trip per candidate. Pick it
    for that cost, and expect the index read underneath to be the same size
    either way. (``tests/test_corpus_layout.py`` pins the plan, so a later index
    that does serve the order will surface there rather than in this prose.)
    """
    if limit <= 0:
        return []
    sql = f"SELECT cases.* FROM cases WHERE {_STILL_PREDICTABLE_SQL} {_CANDIDATE_ORDER_SQL}"
    return [_from_record(record) for record in conn.execute(sql, (court, limit))]


# --- predictable event definitions (raw facts) ---------------------------------

# The writers' bound column list IS the migration's DDL map (see
# `_EVENTS_COLUMN_DDL`): one object, so the two sets cannot drift.
_EVENT_COLUMNS = tuple(_EVENTS_COLUMN_DDL)


def _event_to_record(event: CorpusEvent) -> dict[str, object]:
    return {
        "case_id": event.case_id,
        "event_id": event.event_id,
        "court": event.court,
        "kind": event.kind,
        "stage": event.stage,
        "moment": event.moment,
        "title": event.title,
        "description": event.description,
        "docket_entry_id": event.docket_entry_id,
        "decision_target": event.decision_target,
        "opened_at": event.opened_at.isoformat() if event.opened_at else None,
        "resolved": int(event.resolved),
        "resolved_without_outcome": int(event.resolved_without_outcome),
        "resolved_without_outcome_reason": event.resolved_without_outcome_reason,
    }


def _event_from_record(record: RecordRow) -> CorpusEvent:
    return CorpusEvent(
        case_id=record["case_id"],
        event_id=record["event_id"],
        court=record["court"],
        kind=record["kind"],
        # The ranged backend serves the remote blob as-is, so a blob written
        # before the column existed must read as unset, not fail the row.
        stage=_optional_str(record, "stage"),
        moment=_optional_str(record, "moment"),
        title=record["title"],
        description=record["description"],
        docket_entry_id=record["docket_entry_id"],
        decision_target=record["decision_target"],
        opened_at=date.fromisoformat(record["opened_at"]) if record["opened_at"] else None,
        resolved=bool(record["resolved"]),
        resolved_without_outcome=bool(_optional_int(record, "resolved_without_outcome")),
        resolved_without_outcome_reason=_optional_str(record, "resolved_without_outcome_reason"),
    )


#: Why an event is closed without a ledger outcome: the fixed vocabulary of
#: ``events.resolved_without_outcome_reason``. ``ingested-decided`` is the
#: extraction's: the event was first minted on a row already decided, so it was
#: never open for detection to resolve. The rest are the outcome pass's
#: (:func:`fedcourtsai.pipeline.outcome.record_lost_outcomes`) reasons for a
#: corpus-resolved moment it could not attribute: no stored snapshot to read the
#: order text from, no decision date for the stage, a moment that opened after
#: the decision, a moment whose caption names another petition than the docket
#: now does (a re-docketed number), or a disposition detection declined.
#: ``merits-terminated`` is the merits backfill's
#: (:func:`fedcourtsai.pipeline.judgment.backfill_merits_judgments`): a merits
#: moment on a row whose proceeding ended with nothing decided
#: (``merits_terminated``), which has no outcome to record.
NO_OUTCOME_INGESTED_DECIDED = "ingested-decided"
NO_OUTCOME_MERITS_TERMINATED = "merits-terminated"
NO_OUTCOME_REASONS: tuple[str, ...] = (
    NO_OUTCOME_INGESTED_DECIDED,
    "no-snapshot",
    "undated",
    "opened-after-decision",
    "redocketed",
    "declined",
    NO_OUTCOME_MERITS_TERMINATED,
)


def _event_update_clause(column: str) -> str:
    """The ``ON CONFLICT`` assignment for one event column, honoring its latch.

    ``resolved`` only ever latches **on**, so a re-discovery or a historical
    re-walk never reopens an event a prior outcome closed. An incoming row
    latches it on only when that row is not a no-outcome closure. Extraction
    mints a stored baseline with ``resolved = 0``: closing a stored declared
    moment is outcome detection's alone (:func:`set_event_resolved`, beside the
    ``outcome.json`` it writes). A baseline minted on a row that is already
    decided arrives ``resolved_without_outcome``, and that is a fact about the
    *first* mint: on a conflict the incoming closure is dropped and the stored
    flag stands, so a re-extraction can never close an event detection
    declined. An entry-pinned event extraction closes on a citing order carries
    no such mark and latches as before.

    The two no-outcome columns are never rewritten by an upsert: an insert
    takes them, and afterwards only :func:`set_event_resolved` and
    :func:`mark_resolved_without_outcome` move them. Every other column takes
    the incoming value. Mirrors the ``cases`` upsert's :func:`_update_clause`
    for ``predict_eligible``.
    """
    if column == "resolved":
        return (
            f"{column}=CASE WHEN excluded.resolved_without_outcome = 1 THEN events.{column} "
            f"ELSE MAX(excluded.{column}, events.{column}) END"
        )
    if column in ("resolved_without_outcome", "resolved_without_outcome_reason"):
        return f"{column}=events.{column}"
    return f"{column}=excluded.{column}"


def _event_upsert_sql() -> str:
    """The one events upsert statement, honoring each column's latch."""
    placeholders = ", ".join("?" for _ in _EVENT_COLUMNS)
    updates = ", ".join(
        _event_update_clause(c) for c in _EVENT_COLUMNS if c not in ("case_id", "event_id")
    )
    return (
        f"INSERT INTO events ({', '.join(_EVENT_COLUMNS)}) VALUES ({placeholders}) "
        f"ON CONFLICT(case_id, event_id) DO UPDATE SET {updates}"
    )


def upsert_events(conn: sqlite3.Connection, events: list[CorpusEvent]) -> int:
    """Insert or replace predictable-event definitions by ``(case_id, event_id)``.

    Idempotent, so re-discovering a docket overwrites its event rows rather than
    duplicating them — like the ``cases`` upsert, this keeps every channel
    able to rewrite the same fact without proliferating rows. ``resolved`` is the
    one column a re-ingest cannot regress (see :func:`_event_update_clause`), so a
    re-discovery or reconcile never reopens an already-closed event.
    """
    with conn:
        conn.executemany(
            _event_upsert_sql(),
            [tuple(_event_to_record(e)[c] for c in _EVENT_COLUMNS) for e in events],
        )
    # The mirror reads the full committed set back per case (guarded on the flag,
    # so this is a pure no-op when the store is off).
    if (sink := _mirror_sink(conn)) is not None:
        sink.mirror_events_for_cases(conn, [e.case_id for e in events])
    return len(events)


def events_for_case(conn: ReadConnection, case_id: str) -> list[CorpusEvent]:
    """Predictable events defined for one case, in ``event_id`` order."""
    cur = conn.execute("SELECT * FROM events WHERE case_id = ? ORDER BY event_id", (case_id,))
    return [_event_from_record(record) for record in cur]


def iter_open_events(conn: ReadConnection, *, court: str | None = None) -> Iterator[CorpusEvent]:
    """Yield unresolved (``resolved = 0``) events in ``(case_id, event_id)`` order.

    Optionally filtered to one ``court``. The corpus-wide complement of
    :func:`events_for_case`, for read-only censuses (e.g. the predict-scope audit)
    that must scan every still-open event rather than one case's.
    """
    clauses = ["resolved = 0"]
    params: list[object] = []
    if court is not None:
        clauses.append("court = ?")
        params.append(court)
    where = " AND ".join(clauses)
    cur = conn.execute(f"SELECT * FROM events WHERE {where} ORDER BY case_id, event_id", params)
    for record in cur:
        yield _event_from_record(record)


def open_unexcluded_case_ids(conn: ReadConnection, *, court: str) -> list[str]:
    """Case ids in ``court`` with an open event whose row is not latched ``predict_excluded``.

    ``case_id``-ordered and distinct. The scope latch is a column on the case
    row, so answering it in the join reads only the rows it keeps: on a SCOTUS
    corpus the open-event set is nearly every case and the unexcluded share of
    it a few percent, which is the difference between hydrating hundreds of
    thousands of rows and a few thousand. An open event with no case row is not
    returned — it cannot be scope-checked at all.
    """
    cur = conn.execute(
        "SELECT DISTINCT e.case_id FROM events e JOIN cases c ON c.case_id = e.case_id "
        "WHERE e.resolved = 0 AND e.court = ? AND c.predict_excluded = 0 ORDER BY e.case_id",
        (court,),
    )
    return [str(record["case_id"]) for record in cur]


def iter_court_events(conn: ReadConnection, *, court: str) -> Iterator[CorpusEvent]:
    """Yield every event of one ``court``, open and resolved, in ``(case_id, event_id)`` order.

    The union of :func:`iter_open_events` and :func:`iter_resolved_events` as one
    scan, for a read that compares the corpus against the committed ledger
    whatever each event's resolution — one pass over the table rather than a
    per-case query for each of thousands of committed definitions.
    """
    cur = conn.execute("SELECT * FROM events WHERE court = ? ORDER BY case_id, event_id", (court,))
    for record in cur:
        yield _event_from_record(record)


def iter_resolved_events(
    conn: ReadConnection, *, court: str | None = None
) -> Iterator[CorpusEvent]:
    """Yield resolved (``resolved = 1``) events in ``(case_id, event_id)`` order.

    The mirror of :func:`iter_open_events` and the read side of the evaluate
    backlog: an event with a recorded outcome is a candidate to grade. Optionally
    filtered to one ``court``. The corpus-wide complement of
    :func:`store.resolved_events` (which answers one case).
    """
    clauses = ["resolved = 1"]
    params: list[object] = []
    if court is not None:
        clauses.append("court = ?")
        params.append(court)
    where = " AND ".join(clauses)
    cur = conn.execute(f"SELECT * FROM events WHERE {where} ORDER BY case_id, event_id", params)
    for record in cur:
        yield _event_from_record(record)


def events_on_selected_rows(conn: ReadConnection, *, court: str) -> list[CorpusEvent]:
    """Every event whose case row is latched ``salience_selected`` and in scope.

    ``(case_id, event_id)``-ordered, open and resolved alike. The candidate read
    of the ledger-outcome convergence and the outcome pass
    (:func:`fedcourtsai.pipeline.outcome.converge_ledger_outcomes`,
    :func:`fedcourtsai.pipeline.outcome.record_lost_outcomes`): answered in the
    join so it hydrates only the selected, not ``predict_excluded`` population —
    a few thousand rows — rather than every event the court carries. A selected
    row the scope reconcile has latched out of scope is excluded: selection runs
    over the in-scope set, so such a row carries a stale latch, not a case the
    pipeline owes ground truth.
    """
    cur = conn.execute(
        "SELECT e.* FROM events e JOIN cases c ON c.case_id = e.case_id "
        "WHERE e.court = ? AND c.salience_selected = 1 "
        "AND c.predict_excluded = 0 "
        "ORDER BY e.case_id, e.event_id",
        (court,),
    )
    return [_event_from_record(record) for record in cur]


def stage_shows_decided(row: CorpusRow, stage: Stage | str | None) -> bool:
    """Whether the row records ``stage``'s question decided, dated or not.

    A parsed merits judgment for the merits stage; a disposition or a
    resolution date (:func:`resolution_date`) for every other stage. The test
    an **open** declared moment is held to before it counts as decided without
    an outcome: re-extraction never closes a stored event, so the open flag
    alone does not say the question is pending.
    """
    if stage == Stage.merits:
        return row.merits_judgment is not None
    return row.disposition is not None or resolution_date(row) is not None


def open_events_on_decided_rows(conn: ReadConnection, *, court: str) -> list[CorpusEvent]:
    """Open events whose case row records some decision, ``(case_id, event_id)``-ordered.

    A coarse SQL screen — any disposition, decision date, cert date or parsed
    merits judgment on the row — answered in the join so the read hydrates only
    the decided slice of the open set; a caller narrows it per stage with
    :func:`stage_shows_decided`. The read side of the missed-forecast monitor's
    open-decline arm.
    """
    cur = conn.execute(
        "SELECT e.* FROM events e JOIN cases c ON c.case_id = e.case_id "
        "WHERE e.resolved = 0 AND e.court = ? AND ("
        "c.disposition IS NOT NULL OR c.date_decided IS NOT NULL "
        "OR c.date_cert_granted IS NOT NULL OR c.date_cert_denied IS NOT NULL "
        "OR c.merits_judgment IS NOT NULL) "
        "ORDER BY e.case_id, e.event_id",
        (court,),
    )
    return [_event_from_record(record) for record in cur]


def set_event_resolved(
    conn: sqlite3.Connection, case_id: str, event_id: str, *, resolved: bool = True
) -> None:
    """Flip a predictable event's ``resolved`` flag in the corpus.

    The corpus event row is the source of truth for whether an event is still
    open: outcome detection calls this to close an event the moment it records
    that event's ``outcome.json``, so the next ``open_events`` read no longer
    queues it for prediction. Either direction clears the no-outcome mark: a
    close here is a close *with* an outcome, and a reopen leaves no closure to
    explain. A no-op if ``(case_id, event_id)`` is not a known event.
    """
    with conn:
        conn.execute(
            "UPDATE events SET resolved = ?, resolved_without_outcome = 0, "
            "resolved_without_outcome_reason = NULL WHERE case_id = ? AND event_id = ?",
            (int(resolved), case_id, event_id),
        )
    # Resolving is a direct UPDATE the upsert_events hook never sees, so re-mirror
    # the case's events here too — otherwise the casestore events.json keeps the
    # stale resolved=0 until the next re-ingest, and a casestore-provisioned
    # event.yaml would carry a stale flag for a replay cell's resolved target.
    if (sink := _mirror_sink(conn)) is not None:
        sink.mirror_events_for_cases(conn, [case_id])


def mark_resolved_without_outcome(
    conn: sqlite3.Connection, case_id: str, event_id: str, reason: str
) -> None:
    """Close one event visibly without a ledger outcome, naming why.

    The outcome pass's residue write
    (:func:`fedcourtsai.pipeline.outcome.record_lost_outcomes`): a
    corpus-resolved declared moment the pass could not attribute stays closed,
    and carries the mark and its reason so a census can tell it from one closed
    by a recorded outcome. The trial stage's pass
    (:mod:`fedcourtsai.pipeline.trial_events`) writes the same mark on an
    event a maintainer's row dates as decided before it opened. ``reason``
    must come from :data:`NO_OUTCOME_REASONS`.
    A no-op if ``(case_id, event_id)`` is not a known event.
    """
    if reason not in NO_OUTCOME_REASONS:
        raise ValueError(
            f"unknown no-outcome reason {reason!r}; expected one of {NO_OUTCOME_REASONS}"
        )
    with conn:
        conn.execute(
            "UPDATE events SET resolved = 1, resolved_without_outcome = 1, "
            "resolved_without_outcome_reason = ? WHERE case_id = ? AND event_id = ?",
            (reason, case_id, event_id),
        )
    if (sink := _mirror_sink(conn)) is not None:
        sink.mirror_events_for_cases(conn, [case_id])


def stamp_first_moments(conn: sqlite3.Connection, stage: Stage, moment: Moment) -> int:
    """Stamp ``moment`` on every ``stage``-staged event row whose moment is null.

    The ``backfill-event-moments`` sweep's sole writer. A null ``moment``
    already *reads* downstream as the stage's first moment (the
    :class:`CorpusEvent` field contract), so the stamp materializes that
    reading into the column; the caller supplies the ``(stage, moment)`` pair
    (:func:`fedcourtsai.pipeline.moments.first_moment`), keeping this module
    below the declared-moments table. Idempotent — a stamped row no longer
    matches the null predicate. Returns the number of rows stamped. A direct
    UPDATE the ``upsert_events`` mirror hook never sees, so the touched cases
    are re-mirrored here, as :func:`set_event_resolved` does.
    """
    with conn:
        case_ids = [
            str(record["case_id"])
            for record in conn.execute(
                "SELECT DISTINCT case_id FROM events WHERE stage = ? AND moment IS NULL",
                (stage.value,),
            )
        ]
        stamped = conn.execute(
            "UPDATE events SET moment = ? WHERE stage = ? AND moment IS NULL",
            (moment.value, stage.value),
        ).rowcount
    if case_ids and (sink := _mirror_sink(conn)) is not None:
        sink.mirror_events_for_cases(conn, case_ids)
    return int(stamped)


def stamp_event_opened_at(conn: sqlite3.Connection, stamps: Sequence[tuple[str, str, date]]) -> int:
    """Write ``opened_at`` on the named event rows, in one transaction.

    The arrival back-fill's sole writer, and a direct ``UPDATE`` for the reason
    :func:`stamp_first_moments` is: the caller has already decided which rows
    move and to what, and an ``upsert_events`` round trip would have to
    reconstruct every other column of a row it is not changing. As there, the
    write bypasses the upsert mirror hook, so the touched cases are re-mirrored
    here — provisioning reads events back through the content store, and a stale
    ``events.json`` would hand a cell the very stamp this call replaced.

    Unconditional on the stored value rather than fill-in only, because this
    column has two defects to repair and a ``COALESCE`` would reach one of them:
    a row carrying no stamp at all, and one carrying the docketing date where
    the arrival entry is the declared moment. What keeps that safe is the
    caller's own predicate, not a latch here. Returns the rows written.
    """
    if not stamps:
        return 0
    with conn:
        written = sum(
            conn.execute(
                "UPDATE events SET opened_at = ? WHERE case_id = ? AND event_id = ?",
                (opened_at.isoformat(), case_id, event_id),
            ).rowcount
            for case_id, event_id, opened_at in stamps
        )
    if (sink := _mirror_sink(conn)) is not None:
        sink.mirror_events_for_cases(conn, sorted({case_id for case_id, _, _ in stamps}))
    return int(written)


def rename_event(
    conn: sqlite3.Connection, case_id: str, old_event_id: str, new_event: CorpusEvent
) -> None:
    """Move one predictable event to a new identity, atomically.

    The relabel primitive: in a single transaction, writes ``new_event`` (through
    the same upsert as :func:`upsert_events`, so it folds onto an existing row of
    that id rather than duplicating it) and deletes the ``(case_id,
    old_event_id)`` row — no reader ever sees the case carrying both identities
    or neither. ``resolved`` keeps its latch across the rename: the new row takes
    the MAX over the old row, ``new_event``, and any pre-existing row under the
    new id, so a rename can never reopen an event a prior outcome closed. The
    old row's no-outcome mark rides along onto a new identity, and onto a
    fold's open target, whose closure the latch carries; a target already
    closed keeps its own state. Every other column is written exactly
    as ``new_event`` carries it. A field derived from the identity, ``moment``
    above all, is therefore the caller's
    to re-derive for the new id: this module sits below the declared-moments
    table and cannot tell a carried moment from a correct one.
    Raises ``ValueError`` when ``new_event`` names a different case, keeps the
    same event id (upsert-then-delete would silently *drop* the event — use
    :func:`upsert_events` to rewrite in place), or the old row is absent — a
    rename is deliberate surgery, so a degenerate subject is a caller bug, not
    a no-op.
    """
    if new_event.case_id != case_id:
        raise ValueError(
            f"rename_event: new event names case {new_event.case_id!r}, expected {case_id!r}"
        )
    if new_event.event_id == old_event_id:
        raise ValueError(
            f"rename_event: new event keeps the id {old_event_id!r}; a same-identity "
            "rewrite belongs to upsert_events"
        )
    with conn:
        record = conn.execute(
            "SELECT * FROM events WHERE case_id = ? AND event_id = ?",
            (case_id, old_event_id),
        ).fetchone()
        if record is None:
            raise ValueError(f"rename_event: no event {old_event_id!r} on {case_id!r} to rename")
        old = _event_from_record(record)
        target_record = conn.execute(
            "SELECT * FROM events WHERE case_id = ? AND event_id = ?",
            (case_id, new_event.event_id),
        ).fetchone()
        target = _event_from_record(target_record) if target_record is not None else None
        # The no-outcome mark travels with the closure it explains. Onto a new
        # identity it rides the insert. On a fold the upsert never rewrites the
        # mark while the MAX latch can carry the old row's closure onto the
        # target, so the mark is set there too — unless the target was already
        # closed by a recorded outcome (resolved and unmarked), a closure that
        # needs no explaining.
        carry_mark = old.resolved_without_outcome and target is None
        fold_mark = (
            old.resolved_without_outcome
            and target is not None
            and not target.resolved_without_outcome
            and not target.resolved
        )
        carried = new_event.model_copy(
            update={
                "resolved": bool(new_event.resolved or old.resolved),
                "resolved_without_outcome": carry_mark,
                "resolved_without_outcome_reason": (
                    old.resolved_without_outcome_reason if carry_mark else None
                ),
            }
        )
        conn.execute(
            _event_upsert_sql(),
            tuple(_event_to_record(carried)[c] for c in _EVENT_COLUMNS),
        )
        if fold_mark:
            conn.execute(
                "UPDATE events SET resolved_without_outcome = 1, "
                "resolved_without_outcome_reason = ? WHERE case_id = ? AND event_id = ?",
                (old.resolved_without_outcome_reason, case_id, new_event.event_id),
            )
        # The old identity's row is dropped as half of the rename. A predictable
        # event is a raw fact that otherwise only ever accretes or resolves, so
        # the corpus exposes no general delete; the one standalone drop is
        # :func:`delete_event`, for an event the extraction rules can no longer
        # mint at all.
        conn.execute(
            "DELETE FROM events WHERE case_id = ? AND event_id = ?", (case_id, old_event_id)
        )
    # Re-mirror the case's committed event set, exactly as `upsert_events` does,
    # so the casestore events.json reflects the rename rather than keeping the
    # old identity until the next re-ingest.
    if (sink := _mirror_sink(conn)) is not None:
        sink.mirror_events_for_cases(conn, [case_id])


def delete_event(conn: sqlite3.Connection, case_id: str, event_id: str) -> None:
    """Drop one predictable event outright — deliberate surgery, not a write path.

    A predictable event otherwise only accretes or resolves, so the corpus keeps
    no general delete: an event that turned out to be wrong is normally
    *reopened* or *renamed* (:func:`rename_event`), because it still names
    something the docket really carries. This exists for the case where it does
    not — an event the extraction rules can no longer mint, so re-ingesting its
    docket reproduces the corpus without it and leaving the row would keep a
    fact no source supports. Raises ``ValueError`` when the row is absent, so a
    caller cannot mistake a typo for a completed removal.
    """
    with conn:
        deleted = conn.execute(
            "DELETE FROM events WHERE case_id = ? AND event_id = ?", (case_id, event_id)
        ).rowcount
    if not deleted:
        raise ValueError(f"delete_event: no event {event_id!r} on {case_id!r} to delete")
    # Re-mirror as the rename does, so the casestore events.json drops it too.
    if (sink := _mirror_sink(conn)) is not None:
        sink.mirror_events_for_cases(conn, [case_id])


def event_count(conn: ReadConnection) -> int:
    """Total number of predictable-event rows in the corpus."""
    cur = conn.execute("SELECT COUNT(*) AS n FROM events")
    return int(cur.fetchone()["n"])


# --- per-court discovery watermark (tracking state) ----------------------------


def get_discovery_watermark(conn: sqlite3.Connection, court: str) -> date | None:
    """The newest ``date_filed`` ``pull`` has discovered for ``court``, or ``None``.

    ``None`` means the court has never been discovered; the caller supplies the
    starting date for that first pass.
    """
    cur = conn.execute("SELECT last_filed FROM discovery_watermarks WHERE court = ?", (court,))
    record = cur.fetchone()
    return date.fromisoformat(record["last_filed"]) if record is not None else None


def set_discovery_watermark(conn: sqlite3.Connection, court: str, last_filed: date) -> None:
    """Advance (or initialize) ``court``'s forward-discovery watermark.

    The watermark only moves forward: a write older than the stored value is
    ignored, so a re-run that discovers nothing new cannot rewind the cursor.
    """
    with conn:
        conn.execute(
            "INSERT INTO discovery_watermarks (court, last_filed) VALUES (?, ?) "
            "ON CONFLICT(court) DO UPDATE SET last_filed = excluded.last_filed "
            "WHERE excluded.last_filed > discovery_watermarks.last_filed",
            (court, last_filed.isoformat()),
        )


# --- per-Term live-discovery cursors (tracking state) ---------------------


def get_live_cursor(conn: sqlite3.Connection, term: int, stream: str) -> int | None:
    """The highest docket serial the live prober has confirmed served, or ``None``.

    ``None`` means the (Term, stream) pair has never been probed; the caller
    starts from the stream's numbering base (paid petitions from 1, IFP from
    5001).
    """
    cur = conn.execute(
        "SELECT last_serial FROM live_discovery_cursors WHERE term = ? AND stream = ?",
        (term, stream),
    )
    record = cur.fetchone()
    return int(record["last_serial"]) if record is not None else None


def set_live_cursor(conn: sqlite3.Connection, term: int, stream: str, last_serial: int) -> None:
    """Advance (or initialize) a (Term, stream) live-discovery cursor.

    Forward-only, mirroring :func:`set_discovery_watermark`: a write below the
    stored serial is ignored, so a degraded run cannot rewind the frontier and
    re-onboard the whole Term.
    """
    with conn:
        conn.execute(
            "INSERT INTO live_discovery_cursors (term, stream, last_serial) VALUES (?, ?, ?) "
            "ON CONFLICT(term, stream) DO UPDATE SET last_serial = excluded.last_serial "
            "WHERE excluded.last_serial > live_discovery_cursors.last_serial",
            (term, stream, last_serial),
        )


def get_live_frontier(conn: sqlite3.Connection, term: int, stream: str) -> int | None:
    """The serial the stream's frontier was last observed at, or ``None``.

    ``None`` means either the (Term, stream) was never probed or its walk has
    never reached the end. A value equal to :func:`get_live_cursor`'s means the
    stream is complete at the current cursor (see the table DDL).
    """
    cur = conn.execute(
        "SELECT frontier_serial FROM live_discovery_cursors WHERE term = ? AND stream = ?",
        (term, stream),
    )
    record = cur.fetchone()
    if record is None or record["frontier_serial"] is None:
        return None
    return int(record["frontier_serial"])


def clear_live_cursor(conn: sqlite3.Connection, term: int, stream: str) -> bool:
    """Drop a (Term, stream) cursor so the next walk re-covers it from the base.

    The deliberate exception to :func:`set_live_cursor`'s forward-only rule, and
    the reason it is a separate function rather than a lower write: rewinding is
    never something a *walk* may do — a degraded run that rewound its own cursor
    would silently re-onboard a whole Term — but it is exactly what a maintainer
    must be able to do when the pipeline starts capturing something the last pass
    did not record. Deleting rather than zeroing keeps one meaning for an absent
    row: never probed, start at the numbering base.

    Returns whether a cursor was actually removed, so a caller can tell "reset" from
    "there was nothing to reset" instead of reporting both as success.

    Re-walking **adds**; it never deletes. Every re-served docket upserts onto its
    existing row through the same latches (``distribution_count`` max, ``sample_weight``
    min), so a refreshed row keeps every fact the first pass captured and gains the
    ones it did not. ``case_id`` is unaffected, which is what makes this safe to
    re-run: identity is resolved from the docket number, not from walk order.
    """
    with conn:
        cur = conn.execute(
            "DELETE FROM live_discovery_cursors WHERE term = ? AND stream = ?", (term, stream)
        )
    return cur.rowcount > 0


def set_live_frontier(conn: sqlite3.Connection, term: int, stream: str, serial: int) -> None:
    """Stamp where a walk observed the (Term, stream) frontier.

    Called on a miss-exit (consecutive 404s) with the cursor at that moment.
    Overwrites — the frontier of a live Term legitimately moves forward as new
    petitions are docketed — but only onto an existing cursor row: a stream
    with no cursor has served nothing, so it has no frontier worth recording.
    """
    with conn:
        conn.execute(
            "UPDATE live_discovery_cursors SET frontier_serial = ? WHERE term = ? AND stream = ?",
            (serial, term, stream),
        )


@dataclass(frozen=True)
class FrontierCheck:
    """One (Term, stream)'s stored discovery frontier reading (`live_frontier_checks`)."""

    term: int
    stream: str
    checked_on: date
    cursor_serial: int
    outside_serial: int | None = None
    outside_source: str | None = None
    lookahead_probed: int = 0
    lookahead_hits: tuple[int, ...] = ()
    holes_reprobed: int = 0
    holes_serving: tuple[int, ...] = ()
    problems: tuple[str, ...] = ()


def set_live_frontier_check(conn: sqlite3.Connection, check: FrontierCheck) -> None:
    """Store a (Term, stream)'s frontier reading, replacing the one before it."""
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO live_frontier_checks (term, stream, checked_on, "
            "cursor_serial, outside_serial, outside_source, lookahead_probed, lookahead_hits, "
            "holes_reprobed, holes_serving, problems) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                check.term,
                check.stream,
                check.checked_on.isoformat(),
                check.cursor_serial,
                check.outside_serial,
                check.outside_source,
                check.lookahead_probed,
                json.dumps(list(check.lookahead_hits)),
                check.holes_reprobed,
                json.dumps(list(check.holes_serving)),
                json.dumps(list(check.problems)),
            ),
        )


def live_frontier_checks(conn: ReadConnection, term: int) -> dict[str, FrontierCheck]:
    """One Term's stored frontier readings, by stream."""
    cur = conn.execute(
        "SELECT term, stream, checked_on, cursor_serial, outside_serial, outside_source, "
        "lookahead_probed, lookahead_hits, holes_reprobed, holes_serving, problems "
        "FROM live_frontier_checks WHERE term = ?",
        (term,),
    )
    return {
        str(row["stream"]): FrontierCheck(
            term=int(row["term"]),
            stream=str(row["stream"]),
            checked_on=date.fromisoformat(row["checked_on"]),
            cursor_serial=int(row["cursor_serial"]),
            outside_serial=(
                int(row["outside_serial"]) if row["outside_serial"] is not None else None
            ),
            outside_source=row["outside_source"],
            lookahead_probed=int(row["lookahead_probed"]),
            lookahead_hits=tuple(int(s) for s in json.loads(row["lookahead_hits"])),
            holes_reprobed=int(row["holes_reprobed"]),
            holes_serving=tuple(int(s) for s in json.loads(row["holes_serving"])),
            problems=tuple(str(p) for p in json.loads(row["problems"])),
        )
        for row in cur
    }


def live_cursor_rows(conn: ReadConnection) -> list[tuple[int, str, int, int | None]]:
    """Every live-discovery cursor as ``(term, stream, last_serial, frontier_serial)``.

    The statpack's census/completeness read: one query over the whole (small)
    table, deterministically ordered. Local opens migrate the schema, so both
    columns always exist here.
    """
    cur = conn.execute(
        "SELECT term, stream, last_serial, frontier_serial FROM live_discovery_cursors "
        "ORDER BY term, stream"
    )
    return [
        (
            int(row["term"]),
            str(row["stream"]),
            int(row["last_serial"]),
            int(row["frontier_serial"]) if row["frontier_serial"] is not None else None,
        )
        for row in cur
    ]


def rename_live_streams(conn: sqlite3.Connection, renames: Mapping[str, str]) -> int:
    """Rename live-discovery cursor streams in place; idempotent migration helper.

    Each old-named row folds into its new name with the same forward-only rule
    as :func:`set_live_cursor` (the further-along serial wins on a collision),
    then the old row is dropped. A corpus with no old-named rows is a no-op, so
    a walker can run this unconditionally at start. Returns rows migrated.
    """
    migrated = 0
    with conn:
        for old, new in renames.items():
            rows = conn.execute(
                "SELECT term, last_serial, frontier_serial FROM live_discovery_cursors "
                "WHERE stream = ?",
                (old,),
            ).fetchall()
            for record in rows:
                # The frontier stamp travels with the serial it was observed at:
                # on a collision it follows the further-along cursor (the same
                # forward-only rule), so a stale stamp never overwrites a live one.
                conn.execute(
                    "INSERT INTO live_discovery_cursors (term, stream, last_serial, "
                    "frontier_serial) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(term, stream) DO UPDATE SET "
                    "last_serial = excluded.last_serial, "
                    "frontier_serial = excluded.frontier_serial "
                    "WHERE excluded.last_serial > live_discovery_cursors.last_serial",
                    (
                        int(record["term"]),
                        new,
                        int(record["last_serial"]),
                        record["frontier_serial"],
                    ),
                )
                conn.execute(
                    "DELETE FROM live_discovery_cursors WHERE term = ? AND stream = ?",
                    (int(record["term"]), old),
                )
                migrated += 1
    return migrated


# --- dated point-in-time snapshots (raw facts) ---------------------------------


def upsert_snapshot(
    conn: sqlite3.Connection, case_id: str, snapshot_date: date, payload: Mapping[str, Any]
) -> None:
    """Store one pull's full-docket snapshot, keyed by ``(case_id, snapshot_date)``.

    The snapshot is the raw point-in-time docket JSON (docket + entries) that a
    normalized ``cases`` row does not fully capture — it is what ``pull`` diffs to
    detect change and what predictors/evaluators are provisioned from. Serialized
    with sorted keys so a re-store of the same facts is byte-identical. Idempotent:
    a second write on the same day overwrites that day's snapshot rather than
    duplicating it, so a caller that must not replace what the day already
    holds checks first: ``pull_case`` leaves a day's live-shaped snapshot in
    place.
    """
    # Under the split mode the snapshot lives only in the content store (mirrored
    # below); the blob keeps no snapshots table content, so change detection reads
    # the store via the read source instead.
    if not _split_mode():
        with conn:
            conn.execute(
                "INSERT INTO snapshots (case_id, snapshot_date, payload) VALUES (?, ?, ?) "
                "ON CONFLICT(case_id, snapshot_date) DO UPDATE SET payload = excluded.payload",
                (case_id, snapshot_date.isoformat(), json.dumps(payload, sort_keys=True)),
            )
    if (sink := _mirror_sink(conn)) is not None:
        sink.mirror_snapshot(case_id, snapshot_date, payload)


def latest_snapshot(conn: ReadConnection, case_id: str) -> tuple[date, dict[str, Any]] | None:
    """The most recent dated snapshot for a case — ``(date, payload)`` — or ``None``.

    Ordered by ``snapshot_date`` so the newest pull wins; ``None`` means the case
    has never been snapshotted (the onboarding signal for ``pull``). Under the
    corpus-split mode the snapshots live in the content store, so the read is
    served from there (``conn`` is unused) — see :func:`_payload_read_source`.

    Inside :func:`snapshots_as_of` "most recent" means most recent dated on or
    before the bound's date, and the read is recorded on the bound.
    """
    if (bound := _active_snapshot_bound()) is not None:
        found = snapshot_at(conn, case_id, before=bound.as_of + timedelta(days=1))
        bound.record(case_id, "any", found)
        return found
    if (source := _payload_read_source()) is not None:
        return source.latest_snapshot(case_id)
    cur = conn.execute(
        "SELECT snapshot_date, payload FROM snapshots WHERE case_id = ? "
        "ORDER BY snapshot_date DESC LIMIT 1",
        (case_id,),
    )
    record = cur.fetchone()
    if record is None:
        return None
    payload: dict[str, Any] = json.loads(record["payload"])
    return date.fromisoformat(record["snapshot_date"]), payload


def snapshot_at(
    conn: ReadConnection, case_id: str, *, before: date
) -> tuple[date, dict[str, Any]] | None:
    """The newest dated snapshot strictly before ``before``, or ``None``.

    Exclusive, matching the truncation cutoff it is used with: a snapshot pulled
    *on* the cutoff day may already carry that day's entries, which truncation
    would have dropped. Inclusive would make the two provenances two different
    instants while claiming to be one.

    A genuine point-in-time read, which is strictly better than reconstructing one
    by truncating a later payload: it is what the docket *actually* served then,
    including whatever had not yet been added. Truncation can only remove entries
    dated after a cutoff; it cannot know that an entry dated before the cutoff was
    back-filled later, which is the residual a replay carries when no real
    snapshot exists for the moment it wants.

    Under corpus-split mode the payloads live in the content store, where every
    dated snapshot is its own addressable object, so the read is served from
    there (``conn`` is unused) — see :func:`_payload_read_source`.
    """
    if (source := _payload_read_source()) is not None:
        return source.snapshot_at(case_id, before=before)
    cur = conn.execute(
        "SELECT snapshot_date, payload FROM snapshots "
        "WHERE case_id = ? AND snapshot_date < ? "
        "ORDER BY snapshot_date DESC LIMIT 1",
        (case_id, before.isoformat()),
    )
    record = cur.fetchone()
    if record is None:
        return None
    payload: dict[str, Any] = json.loads(record["payload"])
    return date.fromisoformat(record["snapshot_date"]), payload


def latest_live_snapshot(conn: ReadConnection, case_id: str) -> tuple[date, dict[str, Any]] | None:
    """The most recent **live-shaped** snapshot for a case, or ``None``.

    The `snapshots` table holds both channels' payloads under one key space —
    a supremecourt.gov docket JSON (carrying ``ProceedingsandOrder``) and a
    CourtListener REST docket look nothing alike — so a consumer of the live
    proceedings (the signal backfill) must skip past any newer REST snapshot a
    later ``pull`` stored, not just take the newest row. Under the corpus-split
    mode the snapshots live in the content store, so it is served from there.

    Inside :func:`snapshots_as_of` "most recent" means most recent dated on or
    before the bound's date, and the read is recorded on the bound.
    """
    if (bound := _active_snapshot_bound()) is not None:
        found = _live_snapshot_on_or_before(conn, case_id, bound.as_of)
        bound.record(case_id, "live", found)
        return found
    if (source := _payload_read_source()) is not None:
        return source.latest_live_snapshot(case_id)
    cur = conn.execute(
        "SELECT snapshot_date, payload FROM snapshots WHERE case_id = ? "
        "ORDER BY snapshot_date DESC",
        (case_id,),
    )
    for record in cur:
        payload: dict[str, Any] = json.loads(record["payload"])
        if "ProceedingsandOrder" in payload:
            return date.fromisoformat(record["snapshot_date"]), payload
    return None


def _live_snapshot_on_or_before(
    conn: ReadConnection, case_id: str, as_of: date
) -> tuple[date, dict[str, Any]] | None:
    """The newest live-shaped snapshot dated on or before ``as_of``, or ``None``.

    Walks back through :func:`snapshot_at`, skipping each REST-shaped row the way
    :func:`latest_live_snapshot` does, so it needs nothing of the read source
    beyond the point-in-time read every backend already serves. That read gives
    no date for a stored day whose body is missing, so where the unbounded
    store reader steps past such a day this walk stops and answers ``None``:
    the replay reads the case as unsnapshotted rather than guessing.
    """
    before = as_of + timedelta(days=1)
    while (found := snapshot_at(conn, case_id, before=before)) is not None:
        if "ProceedingsandOrder" in found[1]:
            return found
        before = found[0]
    return None


#: Which reader a recorded bounded read came through: ``any`` for
#: :func:`latest_snapshot`, ``live`` for :func:`latest_live_snapshot`.
SnapshotShape = Literal["any", "live"]


class SnapshotBound:
    """An as-of date the newest-snapshot reads are bounded by, and what they read.

    The content store is not versioned with the blob: it keeps every dated
    snapshot, so "the case's newest snapshot" answers with whatever the store
    holds when the read runs, which can postdate the blob a plan was derived
    from. Bounding those reads to the blob's vintage is what lets a derivation
    over a content-addressed blob replay what the round read.

    ``reads`` maps each ``(case_id, shape)`` asked to the date of the snapshot
    that answered, or ``None`` where none was stored on or before ``as_of``.
    """

    def __init__(self, as_of: date) -> None:
        self.as_of = as_of
        self.reads: dict[tuple[str, SnapshotShape], date | None] = {}
        self._lock = threading.Lock()

    def record(
        self, case_id: str, shape: SnapshotShape, found: tuple[date, dict[str, Any]] | None
    ) -> None:
        """Note which snapshot answered one bounded read."""
        with self._lock:
            self.reads[(case_id, shape)] = None if found is None else found[0]

    def as_json(self) -> dict[str, Any]:
        """The bound and its reads, sorted, in the shape a plan document carries."""
        with self._lock:
            reads = sorted(self.reads.items())
        return {
            "as_of": self.as_of.isoformat(),
            "reads": [
                {
                    "case_id": case_id,
                    "shape": shape,
                    "snapshot_date": None if found is None else found.isoformat(),
                }
                for (case_id, shape), found in reads
            ],
        }


_SNAPSHOT_BOUND: dict[str, SnapshotBound] = {}


def _active_snapshot_bound() -> SnapshotBound | None:
    """The bound :func:`snapshots_as_of` has set, or ``None`` outside one."""
    return _SNAPSHOT_BOUND.get("bound")


@contextmanager
def snapshots_as_of(as_of: date) -> Iterator[SnapshotBound]:
    """Bound :func:`latest_snapshot` and :func:`latest_live_snapshot` to ``as_of``.

    Within the block each answers with the newest snapshot dated **on or before**
    ``as_of`` rather than the newest stored, on whichever backend serves it, and
    records what it read on the yielded :class:`SnapshotBound`. Process-wide
    rather than per-thread, so a read a caller fans across worker threads is
    bounded too. It is for read-only replay (``predict-plan --as-of``): a
    writer's change detection must compare against the newest stored snapshot,
    so no writer runs inside one. Outside a block every read is unchanged. Not
    re-entrant — a nested bound would silently re-date its parent's reads — so a
    second one is refused.
    """
    if _active_snapshot_bound() is not None:
        raise RuntimeError("snapshots_as_of is already active; bounds do not nest")
    bound = SnapshotBound(as_of)
    _SNAPSHOT_BOUND["bound"] = bound
    try:
        yield bound
    finally:
        _SNAPSHOT_BOUND.pop("bound", None)


def snapshot_count(conn: ReadConnection) -> int:
    """Total number of dated snapshot rows in the corpus."""
    cur = conn.execute("SELECT COUNT(*) AS n FROM snapshots")
    return int(cur.fetchone()["n"])


def latest_snapshot_date(conn: ReadConnection) -> date | None:
    """The newest ``snapshot_date`` any case carries, or ``None`` if none does.

    The dated freshness of the docket state a payload-carrying blob holds. A
    payload-free index carries no snapshot rows at all, so this reads ``None``
    there and :func:`latest_pull_date` is the surface that survives the split.
    """
    cur = conn.execute("SELECT MAX(snapshot_date) AS d FROM snapshots")
    record = cur.fetchone()
    stamp = record["d"] if record is not None else None
    return date.fromisoformat(stamp) if stamp else None


def legacy_sample_rows(conn: ReadConnection) -> dict[int, int]:
    """SCOTUS rows stored at a ``sample_weight`` above 1, by October-Term year.

    Every stored row stands for one petition, so every writer stores weight 1,
    a write at another weight is refused, and ``validate-corpus`` fails on a
    stored one: the expected result is empty. A non-empty result names the
    Terms holding the rows the validator fails on. A row whose docket number
    parses to no Term is
    counted under ``0``. It reads every ``cases`` row, since no index covers
    the weight: over a ranged connection that is a full scan of the table.
    """
    counts: dict[int, int] = {}
    cur = conn.execute(
        "SELECT docket_number FROM cases WHERE court = 'scotus' AND sample_weight > 1"
    )
    for record in cur.fetchall():
        term = scotus_term_year(record["docket_number"] or "") or 0
        counts[term] = counts.get(term, 0) + 1
    return dict(sorted(counts.items()))


def latest_pull_date(conn: ReadConnection) -> date | None:
    """The newest ``last_pulled`` stamp across cases, or ``None`` if none is set.

    How recently *any* row was refreshed — the freshness surface a blob keeps
    whether or not it carries payloads, since ``last_pulled`` is a ``cases``
    column the index build preserves. Answers "how old is the blob I hold",
    which the committed pointer cannot: it is a content digest with no date.

    Sits beside :func:`latest_snapshot_date` deliberately: the two are read as
    a pair, since which of them is meaningful depends on whether the blob in
    hand carries payloads.
    """
    cur = conn.execute("SELECT MAX(last_pulled) AS d FROM cases")
    record = cur.fetchone()
    stamp = record["d"] if record is not None else None
    return date.fromisoformat(stamp) if stamp else None


# --- per-case filed-document text (raw facts) ------------------------------


def _document_to_record(document: CaseDocument) -> dict[str, object]:
    """One document's stored column values, keyed by column name.

    A `KeyError` in :func:`upsert_documents` is the intended failure when a
    column joins `_DOCUMENTS_COLUMN_DDL` without a value here — loud at the
    first write rather than silently binding a default.
    """
    return {
        "case_id": document.case_id,
        "kind": document.kind,
        "url": document.url,
        "entry_date": document.entry_date,
        "fetched_at": document.fetched_at.isoformat(),
        "pages": document.pages,
        "truncated": int(document.truncated),
        "text": document.text,
        "ocr_derived": int(document.ocr_derived),
    }


def _document_upsert_sql() -> str:
    """The one documents upsert statement, latest-wins on ``(case_id, kind)``.

    Built from the DDL map the migration is driven by, so a column the writer
    binds cannot miss the migration and a pre-migration blob's first document
    write cannot fail on an unknown column.
    """
    placeholders = ", ".join("?" for _ in _DOCUMENT_COLUMNS)
    updates = ", ".join(
        f"{column} = excluded.{column}"
        for column in _DOCUMENT_COLUMNS
        if column not in ("case_id", "kind")
    )
    return (
        f"INSERT INTO documents ({', '.join(_DOCUMENT_COLUMNS)}) VALUES ({placeholders}) "
        f"ON CONFLICT(case_id, kind) DO UPDATE SET {updates}"
    )


def upsert_documents(conn: sqlite3.Connection, documents: list[CaseDocument]) -> int:
    """Insert or replace documents by ``(case_id, kind)``; returns rows written.

    Latest-wins by design: a corrected or re-filed document (a new BIO after a
    bounced one) simply supersedes the stored text for its kind.
    """
    split = _split_mode()
    if not split:
        with conn:
            conn.executemany(
                _document_upsert_sql(),
                [
                    tuple(_document_to_record(d)[column] for column in _DOCUMENT_COLUMNS)
                    for d in documents
                ],
            )
    if (sink := _mirror_sink(conn)) is not None:
        if split:
            # The blob holds no documents to read back; the store is the system of
            # record, so mirror the in-hand batch and let it merge with the case's
            # existing manifest (the writer already deduped against the store).
            sink.mirror_documents(documents)
        else:
            # The mirror reads the full committed set back per case (guarded on the
            # flag, so this is a pure no-op when the store is off).
            sink.mirror_documents_for_cases(conn, [d.case_id for d in documents])
    return len(documents)


def documents_for_case(conn: ReadConnection, case_id: str) -> list[CaseDocument]:
    """Every stored document for a case, ordered by kind (deterministic).

    Provisioning materializes these into the cell's gitignored ``record/``
    path; empty when the live poller has not fetched for this case (a
    pre-OT2021 petition whose links the site no longer serves, or a case the
    distribution trigger has not yet reached). Like :func:`_optional_date` for
    columns, a remote blob packed before the table existed reads as "no
    documents" rather than failing the ranged cell. Under the corpus-split mode the
    documents live in the content store, so the set is served from there.
    """
    if (source := _payload_read_source()) is not None:
        return source.documents_for_case(case_id)
    try:
        # `SELECT *`, not the bound column list: a default local read sees every
        # column (`connect_local_read` serves the current schema), but the ranged backend and a
        # `migrate=False` local read serve the blob as-is, and naming a column
        # the blob predates fails the whole read rather than the one field (see
        # :func:`_optional_date`).
        cur = conn.execute(
            "SELECT * FROM documents WHERE case_id = ? ORDER BY kind",
            (case_id,),
        )
    except Exception as exc:
        if "no such table" in str(exc).lower():
            return []
        raise
    return [
        CaseDocument(
            case_id=record["case_id"],
            kind=record["kind"],
            url=record["url"],
            entry_date=record["entry_date"],
            fetched_at=date.fromisoformat(record["fetched_at"]),
            pages=int(record["pages"]),
            truncated=bool(record["truncated"]),
            # A blob packed before the marker existed holds only extractions, so
            # its absence reads as "not OCR" — the migrator's DEFAULT by another
            # route, for the one backend that cannot be migrated.
            ocr_derived=bool(_optional_bool(record, "ocr_derived")),
            text=record["text"],
        )
        for record in cur
    ]


def document_urls_for_case(conn: ReadConnection, case_id: str) -> dict[str, str]:
    """The case's stored documents as kind -> url, without their text.

    The question the live document-freshness check asks of every polled
    predict-relevant case each cycle — is each link the docket now selects
    already stored? — answered without the bodies: under the corpus-split mode
    one manifest read rather than one read per document, on SQLite two columns
    rather than the rows. A store failure is not swallowed here; the caller
    isolates it.
    """
    if (source := _payload_read_source()) is not None:
        return source.document_urls(case_id)
    try:
        cur = conn.execute("SELECT kind, url FROM documents WHERE case_id = ?", (case_id,))
    except Exception as exc:
        if "no such table" in str(exc).lower():
            return {}
        raise
    return {str(kind): str(url) for kind, url in cur.fetchall()}


def truncated_document_bytes_for_case(conn: ReadConnection, case_id: str) -> dict[str, int]:
    """The case's truncated documents as kind -> the UTF-8 size of the text kept.

    Whether a stored row was cut, and at what size, without its text: the
    question a pass asks before fetching again a row cut short of its cap.
    One manifest read under the corpus-split mode, as
    :func:`document_urls_for_case` is. The size is in bytes, which is never
    under the character count, so a row whose size is under a cap in characters
    kept fewer characters than that cap allows.
    """
    if (source := _payload_read_source()) is not None:
        return source.truncated_document_bytes(case_id)
    try:
        cur = conn.execute(
            "SELECT kind, length(CAST(text AS BLOB)) FROM documents "
            "WHERE case_id = ? AND truncated",
            (case_id,),
        )
    except Exception as exc:
        if "no such table" in str(exc).lower():
            return {}
        raise
    return {str(kind): int(size) for kind, size in cur.fetchall()}


def has_documents_for_case(conn: ReadConnection, case_id: str) -> bool:
    """Whether the case has any stored document — the existence probe alone.

    The same question :func:`documents_for_case` answers by truth of an empty
    list, asked without materializing the text. On SQLite that is a ``LIMIT 1``
    instead of a full row read; under the corpus-split mode it is the content
    store's own cheap probe (one manifest read rather than a read per document
    body). The difference matters to a scan that asks it per candidate: the
    predict backlog's provisioning predicate holds an unprovisioned case
    *without* spending a cap slot, so the probes are bounded by the candidate
    set rather than by the cap, and a probe that downloaded every body would
    make the scan's cost a function of the corpus's document volume.

    A store failure is **not** swallowed here. The split-mode read source
    degrades an unreadable case to "no documents" only where a missing body may
    silently degrade the answer (a query's opinion text); an admission
    predicate that reads a transport error as "not provisioned" would hold the
    whole backlog and report it as drained.
    """
    if (source := _payload_read_source()) is not None:
        return source.has_documents(case_id)
    try:
        cur = conn.execute("SELECT 1 FROM documents WHERE case_id = ? LIMIT 1", (case_id,))
    except Exception as exc:
        if "no such table" in str(exc).lower():
            return False
        raise
    return cur.fetchone() is not None
