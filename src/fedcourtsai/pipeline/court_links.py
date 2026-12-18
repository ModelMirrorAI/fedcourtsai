"""Document links for the Supreme Court dockets whose own JSON names none of them.

The Court's docket JSON links a filing's PDF only inside a rolling window of
recent Terms (``historical.document_floor_term``). Below it a docket still
lists every entry, and the Court still serves each PDF at the address it was
posted under, but the JSON names none of those addresses, so the selector
(:func:`~fedcourtsai.pipeline.documents.select_documents`) finds nothing to
fetch. CourtListener's Supreme Court collection kept them: its
``scotus-docket-entries/`` endpoint serves each entry with its documents, each
document carrying the label the Clerk posted it under and the Court's own URL.

This module **lends** those addresses to the Court's payload and does nothing
else. :func:`lend_links` pairs each link-less entry of the Court's docket with
the CourtListener entry of the same date and text and writes that entry's
documents into the Court entry's ``Links``, in the shape the Court itself
serves. Everything downstream is unchanged: the same selector reads the lent
payload, and the same fetch reads each PDF **from the Court's host** and
extracts it. CourtListener is the index of where a filing is, never the source
of its bytes or its text, so a lent link that is not on the Court's host is
dropped here, and the Court client would refuse it besides.

:class:`LinkLendingClient` is how a pass takes the loan: a
:class:`~fedcourtsai.supremecourt.SupremeCourtClient` whose ``get_docket``
returns the Court's payload with links lent for the Terms it is configured
for, so a pass written against the Court client (the document back-fill, and
the consolidation-lead read inside it) needs no arm of its own.

Reading CourtListener takes a token, and the job that fetches and extracts a
filing must hold none. So the read and the use are separable: a step holding
the token reads the entries and records them in a :class:`LinkBook`
(:class:`RecordingLinks`), parsing JSON and nothing else, and the step that
fetches filings lends from that book (:class:`BookLinks`) with no credential.

Three readings are kept apart, because a floor is stamped on the strength of
the third alone. A source that **did not answer** (a failed request, a spent
budget, a docket longer than the read may cost, a docket absent from the book)
and a source that answered with **no entry at all** for a docket the Court
lists entries on are both :class:`LinkSourceUnavailable`: the docket is a loss
and nothing is concluded. Only a source that returned the docket's entries and
held no document for the wanted filing lets the docket read at its floor. A
loan that left an upstream document unplaced, withheld by this reader or on an
entry the Court's docket did not pair with, marks the payload
(:data:`UNSETTLED_KEY`), and the back-fill reads a marked docket that nominates
nothing as a loss.
"""

from __future__ import annotations

import html
import logging
import re
from collections import defaultdict, deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Annotated, Any, Final, Literal, Protocol
from urllib.parse import urlsplit, urlunsplit

import httpx
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from ..courtlistener.client import CourtListenerClient
from ..courtlistener.ratelimit import RateBudgetExceeded
from ..supremecourt import (
    DOCUMENT_HOST_SUFFIX,
    SupremeCourtClient,
    is_court_url,
    scotus_docket_slug,
)
from .cert_signals import entry_date
from .documents import one_log_line

logger = logging.getLogger(__name__)

#: The one link source there is, as a pass's flag and a worklist name it.
LINK_SOURCE_COURTLISTENER: Final = "courtlistener"

#: The longest label a lent link may carry. The Clerk's labels are a few words.
MAX_LINK_LABEL: Final = 200

#: The longest address a lent link may carry.
MAX_LINK_URL: Final = 2048

#: The key a lent payload carries when the link source held a document the loan
#: could not place: one it withheld, or one on an entry the Court's docket did
#: not pair with. A docket marked so is never read at a floor.
UNSETTLED_KEY: Final = "LinkSourceUnsettled"

_SPACE: Final = re.compile(r"\s+")
# An encoded dot, slash or backslash: a path segment a server may resolve to
# somewhere other than where the plain text of the path says it is.
_ENCODED_SEPARATOR: Final = re.compile(r"%(2e|2f|5c)", re.IGNORECASE)
_SLUG: Final = re.compile(r"[0-9]{2}[-A][0-9]{1,6}")


class LinkSourceUnavailable(httpx.TransportError):
    """The link source could not answer for a docket.

    A transport error by type, deliberately: every caller of the Court client's
    docket read already treats ``httpx.HTTPError`` as "this docket could not be
    read now" and keeps the case exactly where it was, which is the right
    reading of a link source that failed, ran out of its request budget, or
    served a docket longer than the read may cost. Lending nothing instead
    would read the docket at its floor and stamp the case out of the class on
    the strength of a request that never answered.
    """


def court_document_url(raw: object) -> str | None:
    """The address as an HTTPS link on the Court's host, or ``None``.

    Upstream records the address a filing was posted under, which for the older
    Terms is the plain ``http://`` form of a URL the Court now serves over
    HTTPS. Only that one rewrite is made, and only for the Court's own host:
    anything else is not a link this channel may follow.

    The path must be plain: no query, no fragment, no ``.`` or ``..`` segment,
    no backslash and no encoded dot or separator. A client normalizes dot
    segments before it sends, so a path carrying one is requested somewhere
    other than where a prefix check on its text placed it.
    """
    if not isinstance(raw, str):
        return None
    try:
        parts = urlsplit(raw.strip())
        host = (parts.hostname or "").lower()
        on_court = host == DOCUMENT_HOST_SUFFIX or host.endswith(f".{DOCUMENT_HOST_SUFFIX}")
        if parts.scheme == "http" and on_court and parts.port is None:
            parts = parts._replace(scheme="https")
        if parts.query or parts.fragment or "#" in raw or "?" in raw:
            return None
        if "\\" in parts.path or _ENCODED_SEPARATOR.search(parts.path):
            return None
        if any(segment in {".", ".."} for segment in parts.path.split("/")):
            return None
        url = urlunsplit(parts)
    except ValueError:
        # A string no URL parser accepts is not an address, whatever it names.
        return None
    return url if is_court_url(url) else None


def filed_under(url: str, docket: str) -> bool:
    """Whether a Court document address sits under this docket's own folder.

    The Court posts a docket's filings under ``/DocketPDF/<term>/<number>/``.
    Requiring that folder is what keeps the link source from deciding *which*
    filing is this docket's: an upstream row that named another docket's PDF,
    by error or otherwise, would pass every host check and be stored as this
    case's petition. The prefix is tested on a plain path only
    (:func:`court_document_url`), so no segment can walk back out of it.
    """
    if not _SLUG.fullmatch(docket):
        return False
    if court_document_url(url) != url:
        return False
    prefix = f"/docketpdf/{docket[:2]}/{docket}/".casefold()
    return urlsplit(url).path.casefold().startswith(prefix)


def _text_key(text: object) -> str:
    """An entry's text as the two sources agree on it: entities and spacing folded."""
    return _SPACE.sub(" ", html.unescape(str(text or ""))).strip().casefold()


def _has_links(entry: Mapping[str, Any]) -> bool:
    return any(
        isinstance(link, Mapping) and str(link.get("DocumentUrl") or "").strip()
        for link in entry.get("Links") or []
    )


def _lendable_links(
    entry: Mapping[str, Any], docket: str | None
) -> tuple[list[dict[str, str]], int]:
    """One upstream entry's documents as the Court's own ``Links`` list, and how many were withheld.

    In attachment order, which is the order the Court lists them in. A document
    lends nothing when it has no label, a label longer than any the Clerk
    writes, no address on the Court's host, or, where ``docket`` is given, an
    address outside that docket's own folder (:func:`filed_under`). One that
    names an address and lends nothing is **withheld**, and counted: upstream
    holds a document there, so its absence from the loan is this reader's
    refusal and not the docket's last word.
    """
    carried = entry.get("withheld")  # a link book's own count, absent upstream
    listed = entry.get("scotus_documents")
    documents = [d for d in listed if isinstance(d, Mapping)] if isinstance(listed, list) else []

    def position(document: Mapping[str, Any]) -> int:
        number = document.get("attachment_number")
        return number if isinstance(number, int) and not isinstance(number, bool) else 0

    links: list[dict[str, str]] = []
    withheld = carried if isinstance(carried, int) and not isinstance(carried, bool) else 0
    for document in sorted(documents, key=position):
        label = str(document.get("description") or "").strip()
        raw = document.get("url")
        url = court_document_url(raw)
        if (
            not label
            or len(label) > MAX_LINK_LABEL
            or url is None
            or len(url) > MAX_LINK_URL
            or (docket is not None and not filed_under(url, docket))
        ):
            withheld += 1 if raw else 0
            continue
        links.append({"Description": label, "DocumentUrl": url})
    return links, withheld


def _entry_order(entry: Mapping[str, Any]) -> tuple[str, int]:
    identifier = entry.get("id")
    return (
        str(entry.get("sequence_number") or ""),
        identifier if isinstance(identifier, int) and not isinstance(identifier, bool) else 0,
    )


@dataclass(frozen=True)
class Lent:
    """A Court payload after a loan, and what the loan did."""

    payload: dict[str, Any]
    #: Court entries that had no link and now carry lent ones.
    entries_lent: int = 0
    #: Upstream entries holding a lendable document that no link-less Court
    #: entry of the same date and text took: the two sources disagree there.
    unmatched: int = 0
    #: Upstream documents that name an address and were not lent.
    withheld: int = 0

    @property
    def unsettled(self) -> bool:
        """Whether upstream held a document this loan did not place on the docket."""
        return bool(self.unmatched or self.withheld)


def lend_links(
    payload: Mapping[str, Any],
    entries: Iterable[Mapping[str, Any]],
    *,
    docket: str | None = None,
) -> Lent:
    """The Court's docket with upstream's document links lent to its link-less entries (pure).

    ``docket`` is the docket's own number in upstream form (``18-820``,
    ``26A758``); with it, only an address under that docket's folder is lent.

    A Court entry and an upstream entry are the same entry when they carry the
    same date and the same text. Where a docket repeats an entry on one day,
    the repeats are paired in docket order. An entry the Court already links is
    left exactly as served: the Court's own link always wins, and a loan only
    ever fills an absence. The input payload is not modified.

    A loan that left an upstream document unplaced (:attr:`Lent.unsettled`)
    marks the payload with :data:`UNSETTLED_KEY`, so a reader that finds
    nothing to fetch on it knows the absence is not established.
    """
    offered: dict[tuple[date, str], deque[list[dict[str, str]]]] = defaultdict(deque)
    withheld = 0
    for entry in sorted((e for e in entries if isinstance(e, Mapping)), key=_entry_order):
        links, dropped = _lendable_links(entry, docket)
        withheld += dropped
        filed = entry_date(str(entry.get("date_filed") or "") or None)
        if links and filed is not None:
            offered[(filed, _text_key(entry.get("description")))].append(links)
    lent = 0
    proceedings: list[Any] = []
    for served in payload.get("ProceedingsandOrder") or []:
        entry = served
        if isinstance(served, Mapping) and not _has_links(served):
            filed = entry_date(str(served.get("Date") or "") or None)
            waiting = offered.get((filed, _text_key(served.get("Text")))) if filed else None
            if waiting:
                entry = {**served, "Links": waiting.popleft()}
                lent += 1
        proceedings.append(entry)
    unmatched = sum(len(waiting) for waiting in offered.values())
    marked = {UNSETTLED_KEY: True} if unmatched or withheld else {}
    return Lent(
        payload={**payload, "ProceedingsandOrder": proceedings, **marked},
        entries_lent=lent,
        unmatched=unmatched,
        withheld=withheld,
    )


def unsettled(payload: Mapping[str, Any] | None) -> bool:
    """Whether a docket payload carries a loan that left an upstream document unplaced."""
    return payload is not None and payload.get(UNSETTLED_KEY) is True


class LinkSource(Protocol):
    """Where a docket's entries, with their document addresses, can be read."""

    def entries(self, docket_number: str) -> list[Mapping[str, Any]]:
        """Every entry upstream holds for this Supreme Court docket number.

        Raises :class:`LinkSourceUnavailable` when it cannot say.
        """
        ...


@dataclass
class CourtListenerLinks:
    """The Supreme Court entries CourtListener holds for a docket number.

    A number can name several upstream docket rows, of which one usually holds
    the entries (the others came from an opinion or an oral argument), so every
    row filed under exactly this number at the Supreme Court is read and the
    entries pooled. ``max_entry_pages`` bounds what one row may cost; a row
    longer than it fails the docket rather than lending part of it.
    """

    client: CourtListenerClient
    max_entry_pages: int
    #: Requests this source has sent, for the run's ledger: each docket listing
    #: asked for, and each page of entries of a row read whole. A row whose
    #: read fails part-way adds none of its pages.
    requests: int = 0
    #: Set once the lane's request budget is spent: every later docket fails
    #: without a request.
    exhausted: bool = False

    def entries(self, docket_number: str) -> list[Mapping[str, Any]]:
        if self.exhausted:
            raise LinkSourceUnavailable("the link source's request budget is spent")
        try:
            return self._read(docket_number)
        except RateBudgetExceeded as exc:
            self.exhausted = True
            raise LinkSourceUnavailable(f"request budget spent: {exc}") from exc
        except httpx.HTTPError as exc:
            raise LinkSourceUnavailable(f"{type(exc).__name__}: {exc}") from exc
        except (ValueError, TypeError, AttributeError) as exc:
            # A response in a shape this reader does not know is not an answer.
            raise LinkSourceUnavailable(f"{type(exc).__name__}: {exc}") from exc

    def _read(self, docket_number: str) -> list[Mapping[str, Any]]:
        self.requests += 1
        listing = self.client.list_dockets_by_number(court="scotus", docket_number=docket_number)
        rows = listing.get("results") if isinstance(listing, Mapping) else None
        if not isinstance(rows, list):
            raise ValueError(f"the docket listing for {docket_number} carries no results list")
        if listing.get("next"):
            raise ValueError(f"more than one page of docket rows for {docket_number}")
        found: list[Mapping[str, Any]] = []
        matched = 0
        for row in rows:
            if not isinstance(row, Mapping):
                continue
            identifier = row.get("id")
            if isinstance(identifier, bool) or not isinstance(identifier, int):
                continue
            # The filter is exact upstream; checked here so a changed filter
            # cannot lend another docket's links.
            if str(row.get("docket_number") or "").strip() != docket_number:
                continue
            matched += 1
            read = self.client.scotus_docket_entries(identifier, max_pages=self.max_entry_pages)
            self.requests += read.pages
            if not read.complete:
                raise ValueError(
                    f"docket {identifier} has more than {self.max_entry_pages} pages of entries"
                )
            found.extend(entry for entry in read.entries if isinstance(entry, Mapping))
        if not found:
            # An answer, but not one a floor may rest on: upstream holding no
            # entry for a docket the Court lists entries on is a gap or a
            # change in what it serves, and reads the same as a filing that
            # was never posted unless it is refused here.
            raise ValueError(
                f"upstream holds no entry for {docket_number} "
                f"({len(rows)} docket row(s), {matched} under this number)"
            )
        return found


def _court_url(url: str) -> str:
    if court_document_url(url) != url:
        raise ValueError("not an HTTPS address on the Court's host")
    return url


def _slug(value: str) -> str:
    if not _SLUG.fullmatch(value):
        raise ValueError("not a Supreme Court docket number in upstream form")
    return value


_BookSlug = Annotated[str, AfterValidator(_slug)]


class BookDocument(BaseModel):
    """One document of a recorded entry: its label and its address on the Court's host."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    description: Annotated[str, StringConstraints(min_length=1, max_length=MAX_LINK_LABEL)]
    url: Annotated[str, StringConstraints(max_length=MAX_LINK_URL), AfterValidator(_court_url)]
    attachment_number: int = Field(default=0, strict=True, ge=0, le=100_000)


class BookEntry(BaseModel):
    """One upstream entry that holds a document, as the loan reads it.

    ``withheld`` counts the documents upstream named an address for that the
    recorder would not lend, so the step that lends from the book knows of
    them without being handed their addresses.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: int = Field(default=0, strict=True, ge=0)
    date_filed: date
    sequence_number: Annotated[str, StringConstraints(max_length=64)] = ""
    description: Annotated[str, StringConstraints(max_length=8_000)]
    scotus_documents: list[BookDocument] = Field(default_factory=list, max_length=500)
    withheld: int = Field(default=0, strict=True, ge=0, le=100_000)


class LinkBook(BaseModel):
    """What a link source held for a run's dockets, recorded for a job with no credential.

    Public facts only: for each docket asked about, the entries that hold a
    document, each with its date, its text, and its documents' labels and
    addresses on the Court's host. ``dockets`` names every docket the source
    answered for, with an empty list where it held entries and no lendable
    document; ``unavailable`` names the ones it could not answer for. A docket
    in neither was never asked about, and reads as unavailable.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    format: Literal["fedcourts/court-link-book"] = "fedcourts/court-link-book"
    version: Literal[1] = 1
    link_source: Literal["courtlistener"] = LINK_SOURCE_COURTLISTENER
    requests: int = Field(default=0, ge=0)
    dockets: dict[_BookSlug, list[BookEntry]] = Field(default_factory=dict, max_length=5_000)
    unavailable: list[_BookSlug] = Field(default_factory=list, max_length=5_000)


def _book_entries(entries: Iterable[Mapping[str, Any]], docket: str) -> list[BookEntry]:
    """The entries worth recording: those with a dated text and a document, lent or withheld."""
    kept: list[BookEntry] = []
    for entry in entries:
        links, withheld = _lendable_links(entry, docket)
        filed = entry_date(str(entry.get("date_filed") or "") or None)
        if filed is None or not (links or withheld):
            continue
        identifier = entry.get("id")
        kept.append(
            BookEntry(
                id=identifier
                if isinstance(identifier, int) and not isinstance(identifier, bool)
                else 0,
                date_filed=filed,
                sequence_number=str(entry.get("sequence_number") or "")[:64],
                description=str(entry.get("description") or "")[:8_000],
                scotus_documents=[
                    BookDocument(
                        description=link["Description"],
                        url=link["DocumentUrl"],
                        attachment_number=position,
                    )
                    for position, link in enumerate(links)
                ],
                withheld=withheld,
            )
        )
    return kept


@dataclass
class RecordingLinks:
    """A link source that keeps what it was told, for the book."""

    inner: LinkSource
    _dockets: dict[str, list[BookEntry]] = field(default_factory=dict)
    _unavailable: list[str] = field(default_factory=list)

    @property
    def requests(self) -> int:
        return int(getattr(self.inner, "requests", 0))

    @property
    def exhausted(self) -> bool:
        return bool(getattr(self.inner, "exhausted", False))

    def entries(self, docket_number: str) -> list[Mapping[str, Any]]:
        try:
            found = self.inner.entries(docket_number)
        except LinkSourceUnavailable:
            if docket_number not in self._unavailable:
                self._unavailable.append(docket_number)
            raise
        try:
            self._dockets[docket_number] = _book_entries(found, docket_number)
        except (ValueError, TypeError, AttributeError) as exc:
            # An entry the book's own model refuses is an answer in a shape
            # this reader does not know: one docket's loss, not the run's.
            if docket_number not in self._unavailable:
                self._unavailable.append(docket_number)
            raise LinkSourceUnavailable(
                f"unrecordable entries: {type(exc).__name__}: {one_log_line(str(exc))[:200]}"
            ) from exc
        return found

    def book(self, *, unasked: Iterable[str] = ()) -> LinkBook:
        """Everything this source answered and could not answer, as one hand-off.

        ``unasked`` names the dockets a caller refused without asking once the
        source's budget was spent; they are recorded as unavailable too.
        """
        return LinkBook(
            requests=self.requests,
            dockets=dict(sorted(self._dockets.items())),
            unavailable=sorted((set(self._unavailable) | set(unasked)) - set(self._dockets)),
        )


@dataclass(frozen=True)
class BookLinks:
    """A link source that answers from a recorded book and sends nothing."""

    book: LinkBook

    def entries(self, docket_number: str) -> list[Mapping[str, Any]]:
        recorded = self.book.dockets.get(docket_number)
        if recorded is None:
            raise LinkSourceUnavailable(f"{docket_number} is not in the link book")
        return [entry.model_dump(mode="json") for entry in recorded]


@dataclass
class LendingTally:
    """What one run's loans came to."""

    dockets_asked: int = 0
    dockets_lent: int = 0
    entries_lent: int = 0
    unmatched: int = 0
    withheld: int = 0
    unavailable: int = 0


class LinkLendingClient(SupremeCourtClient):
    """A Court client whose docket read lends links for the configured Terms.

    ``get_docket`` reads the Court's JSON as its parent does. For a docket of a
    Term in ``terms`` that holds at least one link-less entry, it then asks the
    link source for that docket's entries and returns the payload with their
    links lent (:func:`lend_links`). Any other docket is returned as served,
    with no request to the link source. Document fetches are the parent's,
    unchanged, so every PDF is still read from the Court's host.
    """

    def __init__(
        self, source: LinkSource, *, terms: Sequence[int], throttle_seconds: float, **kwargs: Any
    ) -> None:
        super().__init__(throttle_seconds=throttle_seconds, **kwargs)
        self._source = source
        self._terms = frozenset(terms)
        self.tally = LendingTally()
        #: Dockets refused without a request once the source's budget was spent.
        self.unasked: list[str] = []

    def __enter__(self) -> LinkLendingClient:
        return self

    @property
    def source_requests(self) -> int:
        """Requests the link source reports having sent, 0 where it keeps no count."""
        return int(getattr(self._source, "requests", 0))

    @property
    def source_exhausted(self) -> bool:
        """Whether the link source ran out of its request budget during this run."""
        return bool(getattr(self._source, "exhausted", False))

    def get_docket(
        self, term: int, serial: int, *, form: Literal["cert", "application"] = "cert"
    ) -> dict[str, Any] | None:
        if term in self._terms and self.source_exhausted:
            # Known before the Court is asked: the source will not answer, so
            # the paced round trip would buy a loss and nothing else.
            self.tally.unavailable += 1
            self.unasked.append(scotus_docket_slug(term, serial, form=form))
            raise LinkSourceUnavailable("the link source's request budget is spent")
        payload = super().get_docket(term, serial, form=form)
        if payload is None or term not in self._terms:
            return payload
        proceedings = payload.get("ProceedingsandOrder") or []
        if all(_has_links(entry) for entry in proceedings if isinstance(entry, Mapping)):
            return payload
        number = scotus_docket_slug(term, serial, form=form)
        self.tally.dockets_asked += 1
        try:
            entries = self._source.entries(number)
        except LinkSourceUnavailable as exc:
            self.tally.unavailable += 1
            logger.warning(
                "court-links: no link source reading for %s: %s",
                number,
                one_log_line(str(exc))[:400],
            )
            raise
        try:
            lent = lend_links(payload, entries, docket=number)
        except (ValueError, TypeError, AttributeError) as exc:
            self.tally.unavailable += 1
            raise LinkSourceUnavailable(
                f"unreadable entries for {number}: {type(exc).__name__}"
            ) from exc
        self.tally.entries_lent += lent.entries_lent
        self.tally.unmatched += lent.unmatched
        self.tally.withheld += lent.withheld
        if lent.entries_lent:
            self.tally.dockets_lent += 1
        return lent.payload
