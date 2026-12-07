"""The petition docket extract: what a topic labeler reads for a petition with no stored questions.

Read-side only and deliberately not a prediction input. A petition's topic is
read from its stored ``questions-presented`` text where the content store holds
one (``docs/qp-topic.md``); that text is fetched only for a petition queued for
a forecast, so most docketed petitions hold none. This module builds the
fallback input for those rows, the one the application frame reads for an
application with no stored text
(:mod:`~fedcourtsai.pipeline.application_topics`): the caption, the court
below, and the docket entries that predate the Court's answer.

**What a row holds.** The docket number and case id (the join key pair), the
caption, the court below, and the pre-disposition entries. ``input_kind`` is
always ``docket-only``: a petition whose questions are stored is the
questions-presented extract's row, never this one's, so a case has one input
at a time and the better one wins.

**What a row never holds** is anything that could encode the decision:

- The **cutoff** is the first entry the registered docket-level
  cert-disposition reading
  (:func:`~fedcourtsai.pipeline.cert_signals.docket_disposition_signals`, so a
  direct appeal's non-plenary exit reads too) names, by position, and the
  earliest of its date and the row's stored cert-grant,
  cert-denial and decision dates. Nothing from that entry on is kept, even
  where its date could not be read, since the proceedings list is append-only;
  and of the entries before it only those dated strictly before the cutoff
  date are kept, so a filing docketed the same day as the order goes with it.
  An undated entry cannot be placed and is dropped too.
- An entry recording a **court action** is dropped whatever its date, by this
  module's own pattern (:data:`_COURT_ACTION_RE`): anything granted, denied,
  dismissed, vacated, stayed, ordered, deferred, affirmed, reversed or
  remanded, an issued judgment or mandate, an argument set or held, an
  opinion, a writing respecting or dissenting from a denial, a case removed
  from the docket, and an invitation to the Solicitor General, which names no
  outcome but tracks one closely. A topic is read from what the parties filed.
  Four of the Court's clerical acts are kept, since none names an outcome: a
  request for a response, a distribution for conference, a rescheduling, and
  a request for the record.
- A row the corpus holds as decided on whose docket no disposition is read is
  cut by its stored dates alone, or not at all. The extract counts those rows
  (``decided_unread``) rather than leaving them silent.

**The population** is the questions-presented frame's own (the live slice's
modern discretionary-cert petitions) less every petition with stored questions
the questions-presented extract would read, one row per docket number. Where
several corpus rows share a docket number, stored questions on any of them
keep the docket out, and otherwise the first row stands for it, or the first
named row where the frame is held to named cases.
``case_ids`` narrows it to a named set, which is how a caller holds the frame
to the petitions a published surface lists.

**Versioned.** ``petition-docket-extract-v1`` is this cutoff, this filter and
the entry budget; a change to any of them is a new label, since it changes
what every docket-only petition label was read from.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Final, Literal

from .. import corpus
from .application_topics import ENTRY_BUDGET, ApplicationEntry
from .cert_signals import docket_disposition_signals
from .documents import KIND_QUESTIONS_PRESENTED
from .ingest import _live_entries
from .osg_urls import is_osg_url
from .party_rates import docket_key
from .prefetch import prefetch_by_case

#: This extract rule's version.
PETITION_DOCKET_EXTRACT_RULE: Final[str] = "petition-docket-extract-v1"

#: The vocabulary a docket-only petition row is labeled under.
PETITION_DOCKET_TOPIC_VERSION: Final[str] = "qp-topic-v2"

#: An entry recording the Court's own act, not a filing. This module's own
#: pattern, so the rule's version owns its filter.
_COURT_ACTION_RE: Final = re.compile(
    r"\b(?:granted|denied|dismissed|vacated|stayed|ordered|deferred|affirmed|reversed|remanded"
    r"|administrative\s+stay|stay\s+(?:is\s+)?entered|judgment\s+issued|mandate\s+issued"
    r"|argued|set\s+for\s+argument|argument\s+set|opinion\s+per\s+curiam"
    r"|respecting\s+the\s+denial|dissenting\s+from\s+the\s+denial"
    r"|removed\s+from\s+(?:the\s+)?docket|invited\s+to\s+file)\b",
    re.IGNORECASE,
)

Payload = Mapping[str, Any] | None


@dataclass(frozen=True)
class PetitionDocketRow:
    """One petition's whole labeling input where no questions presented are stored."""

    case_id: str
    docket_number: str
    caption: str
    lower_court: str | None
    entries: tuple[ApplicationEntry, ...]
    input_kind: Literal["docket-only"] = "docket-only"

    def as_json(self) -> dict[str, Any]:
        """The extract file's row shape: the application extract's, less its policy flag."""
        return {
            "case_id": self.case_id,
            "docket_number": self.docket_number,
            "input_kind": self.input_kind,
            "caption": self.caption,
            "lower_court": self.lower_court,
            "text": "",
            "entries": [{"date": entry.date, "text": entry.text} for entry in self.entries],
        }


@dataclass
class PetitionDocketExtract:
    """The rows one docket-only petition labeling run reads, and the tally of the frame."""

    rows: list[PetitionDocketRow] = field(default_factory=list)
    duplicate_rows: int = 0
    #: Frame petitions left to the questions-presented extract: their questions are stored.
    with_questions: int = 0
    #: Rows the corpus holds as decided whose docket no disposition was read on,
    #: so only the stored dates (if any) cut them.
    decided_unread: int = 0
    #: Rows with no entry left to read: the label rests on the caption alone.
    caption_only: int = 0
    #: Term -> rows; Term ``None`` where the number has none.
    coverage: Counter[int | None] = field(default_factory=Counter)


def stored_cutoff(row: corpus.CorpusRow) -> date | None:
    """The earliest date the corpus holds the Court's answer on, or ``None``."""
    known = [day for day in (row.date_cert_granted, row.date_cert_denied, row.date_decided) if day]
    return min(known) if known else None


def _cutoff(entries: Sequence[Mapping[str, Any]], stored: date | None) -> tuple[int, date | None]:
    """Where nothing more may be read: the first disposing entry's index, and the cutoff date."""
    cutoff = stored
    signals = docket_disposition_signals([str(entry.get("description") or "") for entry in entries])
    for index, (entry, signal) in enumerate(zip(entries, signals, strict=True)):
        if signal is None:
            continue
        dated = entry.get("date_filed")
        if dated:
            found = date.fromisoformat(str(dated))
            cutoff = found if cutoff is None else min(cutoff, found)
        return index, cutoff
    return len(entries), cutoff


def pre_disposition_entries(
    payload: Mapping[str, Any], stored: date | None
) -> tuple[bool, date | None, tuple[ApplicationEntry, ...]]:
    """(disposition read, cutoff, the entries a labeler may read), earliest first.

    The module docstring states every rule. ``stored`` is the row's
    :func:`stored_cutoff`.
    """
    entries = _live_entries(payload)
    stop, cutoff = _cutoff(entries, stored)
    kept: list[ApplicationEntry] = []
    for entry in entries[:stop]:
        dated, text = entry.get("date_filed"), str(entry.get("description") or "").strip()
        if not dated or not text:
            continue
        if cutoff is not None and date.fromisoformat(str(dated)) >= cutoff:
            continue
        if _COURT_ACTION_RE.search(text):
            continue
        kept.append(ApplicationEntry(str(dated), text))
    return stop < len(entries), cutoff, tuple(kept[:ENTRY_BUDGET])


def petition_docket_row(row: corpus.CorpusRow, payload: Payload) -> PetitionDocketRow:
    """One petition's docket-only extract row from its corpus row and snapshot."""
    return _row_and_read(row, payload)[0]


def _row_and_read(row: corpus.CorpusRow, payload: Payload) -> tuple[PetitionDocketRow, bool]:
    """(the extract row, whether a disposition was read on the docket)."""
    read, _, entries = (
        pre_disposition_entries(payload, stored_cutoff(row))
        if payload is not None
        else (False, None, ())
    )
    lower_court = str(payload.get("LowerCourt") or "").strip() if payload is not None else ""
    extracted = PetitionDocketRow(
        case_id=row.case_id,
        docket_number=row.docket_number.strip(),
        caption=row.case_name.strip(),
        lower_court=lower_court or None,
        entries=entries,
    )
    return extracted, read


def has_stored_questions(documents: Iterable[corpus.CaseDocument]) -> bool:
    """Whether the questions-presented extract would read this case's stored questions.

    The same three conditions that extract applies: a stored
    ``questions-presented`` document, not cut from the Solicitor General's
    posted petition, with text in it.
    """
    stored = next((doc for doc in documents if doc.kind == KIND_QUESTIONS_PRESENTED), None)
    return stored is not None and not is_osg_url(stored.url) and bool(stored.text.strip())


def petition_frame(
    rows: Iterable[corpus.CorpusRow], case_ids: Collection[str] | None = None
) -> list[list[corpus.CorpusRow]]:
    """The petition frame before the stored-questions cut: one group of rows per docket number.

    Groups come in first-seen order, each holding every corpus row that shares
    the docket number, first seen first. ``case_ids`` holds the frame to the
    dockets a named case belongs to; ``None`` keeps every petition.
    """
    groups: dict[str, list[corpus.CorpusRow]] = {}
    for row in rows:
        if not (corpus.is_live_slice(row) and corpus.is_modern_cert(row)):
            continue
        groups.setdefault(docket_key(row) or row.case_id, []).append(row)
    return [
        group
        for group in groups.values()
        if case_ids is None or any(row.case_id in case_ids for row in group)
    ]


def petition_docket_extract(
    conn: corpus.ReadConnection, *, case_ids: Collection[str] | None = None
) -> PetitionDocketExtract:
    """The docket-only petition rows a labeling run reads, in ``case_id`` order.

    Reads each case's snapshot and documents through the registered payload
    path, prefetched as one batch, so the pass serves from the per-case content
    store under the corpus split and from the blob otherwise.
    """
    frame = petition_frame(corpus.iter_rows(conn, court="scotus", live_slice=True), case_ids)
    extract = PetitionDocketExtract(duplicate_rows=sum(len(group) - 1 for group in frame))

    def read(case_id: str) -> tuple[Payload, list[corpus.CaseDocument]]:
        found = corpus.latest_live_snapshot(conn, case_id)
        return (found[1] if found else None), corpus.documents_for_case(conn, case_id)

    with prefetch_by_case(
        sorted(row.case_id for group in frame for row in group),
        read,
        thread_name_prefix="petition-docket-extract",
    ) as fetched:
        held = dict(fetched)

    def representative(group: Sequence[corpus.CorpusRow]) -> corpus.CorpusRow:
        # A named row stands for its docket, so a frame held to named cases
        # never emits a case outside them.
        if case_ids is not None:
            return next(row for row in group if row.case_id in case_ids)
        return group[0]

    for group in sorted(frame, key=lambda rows: representative(rows).case_id):
        if any(has_stored_questions(held[row.case_id][1]) for row in group):
            extract.with_questions += 1
            continue
        row = representative(group)
        extracted, disposition_read = _row_and_read(row, held[row.case_id][0])
        extract.rows.append(extracted)
        decided = row.disposition is not None or stored_cutoff(row) is not None
        if decided and not disposition_read:
            extract.decided_unread += 1
        if not extracted.entries:
            extract.caption_only += 1
        extract.coverage[corpus.scotus_term_year(row.docket_number)] += 1
    return extract
