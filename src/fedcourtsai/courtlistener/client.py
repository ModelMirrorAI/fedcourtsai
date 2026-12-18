"""Thin, typed client for the CourtListener REST API v4.

Reads dockets and their entries (the ``pull`` channel), plus the opinion
cluster and opinion records a decided case produced — reached from the docket
that links them or from the court and docket number they were filed under (the
opinion-enrichment channel —
:mod:`fedcourtsai.pipeline.opinion_enrichment`), and a lower court's docket
rows by number for the decision-below measurement
(:mod:`fedcourtsai.pipeline.decision_below`), and RECAP search pages for the
adverse-order scan (:mod:`fedcourtsai.pipeline.order_scan`). Every endpoint goes
through one throttled, retried :meth:`CourtListenerClient._get`, so each shares
the same rate governor, retry policy, and error classification.

Used by the deterministic ``run-pull`` scripts. Agents that need
richer, exploratory access use the official CourtListener MCP server instead
(see ``.mcp.json``); this client exists so the routine docket fetching is
reproducible and does not require an agent in the loop.

Auth: pass a CourtListener API token (every CourtListener account gets one).
Docs: https://www.courtlistener.com/help/api/rest/
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from datetime import date
from types import TracebackType
from typing import Any, Final, Literal, NamedTuple
from urllib.parse import parse_qsl, urlsplit

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from .ratelimit import RateLimiter, default_rate_limiter

JsonDict = dict[str, Any]


def is_transient(exc: BaseException) -> bool:
    """Whether a failed request is worth retrying.

    Network/timeout faults (:class:`httpx.RequestError`) and server-side errors
    (HTTP 5xx) or throttling (429) are transient — a retry may succeed. A
    deterministic client error such as a 404 (missing docket) is not: retrying it
    only burns the API budget without changing the outcome, so it propagates to
    the caller on the first attempt. Callers use the same split to tell a
    degraded upstream (worth backing off from) from a per-docket condition.
    """
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        return status == 429 or status >= 500
    return isinstance(exc, httpx.RequestError)


def is_throttled(exc: BaseException) -> bool:
    """Whether a failed request is upstream throttling (HTTP 429) specifically.

    The narrow slice of :func:`is_transient` a caller reads as "the shared
    quota wall, not this request's fault": a 429 that survives the client's
    own retry cycle tells a batch consumer to stop rather than press every
    remaining item into the same wall. Kept here beside ``is_transient`` so
    the status-code taxonomy lives in one place.
    """
    return isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 429


class ThrottleOutlastsWait(httpx.HTTPStatusError):
    """A 429 whose stated wait is longer than this client may hold for.

    Still a 429 to every caller (:func:`is_throttled` and :func:`is_transient`
    read it as one), but the client's own retry cycle does not press on: the
    window upstream named will not have cleared by the last attempt, so the
    retries would only spend requests against it.
    """


def retry_after_seconds(response: httpx.Response) -> float | None:
    """The whole seconds a response's ``Retry-After`` header asks for, or ``None``.

    Upstream's throttle states its wait in seconds. A header that is absent, an
    HTTP date, negative or otherwise unreadable is ``None``: no wait is known.
    """
    raw = response.headers.get("Retry-After", "").strip()
    if not raw.isascii() or not raw.isdigit():
        return None
    return float(raw)


#: The most of upstream's own account of a refusal a failure reason quotes.
_DETAIL_MAX_CHARS: Final = 200


def refusal_detail(exc: BaseException) -> str:
    """What upstream said about a refused request, for a failure reason; ``""`` if nothing.

    An HTTP error's ``Retry-After`` and the ``detail`` string of its JSON body,
    which for a 429 names the limit that refused (``Rate limit exceeded:
    25/min``), so a log line says which window the account ran into. Only that
    one field is quoted, on one line of printable characters, cut to a bounded
    length and with a runner's command markers broken up: an error page is
    never copied into a log, and upstream's text cannot act on one.
    """
    if not isinstance(exc, httpx.HTTPStatusError):
        return ""
    parts: list[str] = []
    wait = retry_after_seconds(exc.response)
    if wait is not None:
        parts.append(f"Retry-After {wait:.0f}s")
    try:
        body = exc.response.json()
    except ValueError:
        body = None
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, str) and detail.strip():
        # Upstream's text reaches a CI log: printable characters only, and
        # nothing a runner would read as a workflow command.
        said = " ".join("".join(c if c.isprintable() else " " for c in detail).split())
        said = said.replace("::", ": :").replace("##[", "## [")
        if len(said) > _DETAIL_MAX_CHARS:
            said = said[:_DETAIL_MAX_CHARS] + "…"
        parts.append(f"upstream said: {said}")
    return "; ".join(parts)


#: The most of a request's cursor a failure reason quotes.
_CURSOR_MAX_CHARS: Final = 120
#: The characters a cursor is quoted in: base64's alphabets and its padding.
_CURSOR_CHARS: Final = frozenset("-_+/=")


def failed_cursor(exc: BaseException) -> str:
    """The ``cursor`` of the request a failure came from, for a failure reason; ``""`` if none.

    A cursor-paginated read names each page after the first by the cursor the
    page before it handed over, so the cursor of the request that failed says
    exactly where a long read stopped. Upstream wrote it and it reaches a CI
    log: only base64's characters are kept, cut to a bounded length, so a
    quoted cursor identifies the page and may not be the one sent byte for
    byte. A failure with no request behind it, or whose request asked for a
    first page, has none.
    """
    if not isinstance(exc, httpx.HTTPError):
        return ""
    try:
        request = exc.request
    except RuntimeError:
        return ""
    raw = request.url.params.get("cursor", "")
    kept = "".join(c for c in raw if c.isascii() and (c.isalnum() or c in _CURSOR_CHARS))
    if len(kept) > _CURSOR_MAX_CHARS:
        kept = kept[:_CURSOR_MAX_CHARS] + "…"
    return kept


def _retries(exc: BaseException) -> bool:
    """What the client's own retry cycle presses on: transient faults it can outwait."""
    return is_transient(exc) and not isinstance(exc, ThrottleOutlastsWait)


#: Seconds added to a stated ``Retry-After`` before the next request, so the
#: request lands after upstream's window has moved rather than on its edge.
_THROTTLE_MARGIN_SECONDS: Final = 1.0


# The failure-queue error-class taxonomy — deliberately the *same* transient /
# permanent split as `is_transient`, not a parallel one, so a retry (part of the
# client) and the durable failure queue agree on what "worth retrying" means.
ErrorClass = Literal["transient", "permanent"]


def classify_error(exc: BaseException) -> ErrorClass:
    """The error class the durable failure queue records for a failed cell.

    A thin label over :func:`is_transient`: a transient fault (timeout, 5xx, 429)
    is worth another attempt; anything else (a 404, a quota/permission wall, a
    deterministic client error) is permanent. Kept here beside ``is_transient``
    so the two never diverge.
    """
    return "transient" if is_transient(exc) else "permanent"


#: The most pages of entries one docket read may cost before it is refused
#: (twenty entries a page upstream).
DEFAULT_MAX_ENTRY_PAGES: Final = 25

#: The ``omit`` value that leaves each document's extracted text out of a page
#: of entries. A page whose entries carry hundreds of documents is megabytes
#: of that text, and upstream does not serve it within the client's timeout;
#: the page size itself is upstream's, and ``page_size`` is ignored there.
_OMIT_DOCUMENT_TEXT: Final = "recap_documents__plain_text"

#: What a cursor ``next`` link adds to the question its first page asked
#: (upstream echoes the requested ``fields`` too, which this client never sets).
_CURSOR_KEYS: Final = frozenset({"cursor"})


class EntryPageCapExceeded(RuntimeError):
    """A docket has more pages of entries than the read may cost."""


class EntryPages(NamedTuple):
    """What a bounded read of a docket's entries returned."""

    entries: list[JsonDict]
    #: Requests spent, one a page.
    pages: int
    #: Whether the last page read was the docket's last.
    complete: bool
    #: Pages asked for without their documents' text, after a page timed out
    #: as first asked; 0 for a read that never had to.
    pages_without_text: int = 0


class CourtListenerClient:
    def __init__(
        self,
        base_url: str = "https://www.courtlistener.com/api/rest/v4/",
        api_token: str | None = None,
        timeout: float = 30.0,
        rate_limiter: RateLimiter | None = None,
        max_throttle_wait: float = 0.0,
        throttle_wait_budget: float = 0.0,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        headers = {"Accept": "application/json"}
        if api_token:
            headers["Authorization"] = f"Token {api_token}"
        # Redirects are not followed, stated rather than inherited: the
        # Authorization header rides every request, so a 3xx off the API origin
        # would be a credential leak and a request this client did not address.
        # A 3xx therefore reaches `raise_for_status` and surfaces as a permanent
        # error the caller records, not as a silent hop to another origin.
        self._client = httpx.Client(
            base_url=base_url, headers=headers, timeout=timeout, follow_redirects=False
        )
        # Throttle to CourtListener's per-token budget unless a limiter is supplied.
        self._rate_limiter = rate_limiter if rate_limiter is not None else default_rate_limiter()
        # A 429 that states its wait is held for rather than retried into: the
        # limiter above counts only this process's requests, so another lane's
        # run on the same account can leave upstream's minute window fuller
        # than this client believes. `max_throttle_wait` is the longest stated
        # wait one refusal may cost (0 = never hold: retry on the backoff
        # alone) and `throttle_wait_budget` the most all of them may cost this
        # client, so a run's wall clock stays bounded.
        if max_throttle_wait < 0 or throttle_wait_budget < 0:
            raise ValueError("throttle waits must be >= 0")
        if max_throttle_wait > throttle_wait_budget:
            raise ValueError("throttle_wait_budget must cover at least one max_throttle_wait")
        self._max_throttle_wait = max_throttle_wait
        self._throttle_wait_left = throttle_wait_budget
        self._throttle_hold = 0.0
        self._sleep = sleep_fn

    @property
    def base_url(self) -> str:
        """The REST base every request is built against.

        Exposed so a caller holding an upstream *hyperlink* (a snapshot
        payload's ``clusters`` entry, say) can check it resolves under this
        client's own API base before trusting the id inside it — the client
        itself only ever takes ids and builds its own paths.
        """
        return str(self._client.base_url)

    def __enter__(self) -> CourtListenerClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(min=1, max=20),
        retry=retry_if_exception(_retries),
        reraise=True,
    )
    def _get(self, path: str, params: JsonDict | None = None) -> JsonDict:
        # A wait the last refusal stated is served before the next request,
        # whichever request that is: the retry of the refused one, or the next
        # read if the refused one had no attempt left.
        hold, self._throttle_hold = self._throttle_hold, 0.0
        if hold > 0:
            self._sleep(hold)
        # Block here so retries (this method re-runs on retry) also count against
        # the budget — every outbound request passes through this throttle.
        self._rate_limiter.acquire()
        resp = self._client.get(path, params=params)
        if resp.status_code == httpx.codes.TOO_MANY_REQUESTS:
            self._hold_for_throttle(resp)
        resp.raise_for_status()
        data: JsonDict = resp.json()
        return data

    def _hold_for_throttle(self, resp: httpx.Response) -> None:
        """Schedule the wait a 429 states, or raise when this client may not serve it.

        Does nothing for a client that never holds, a refusal that states no
        wait, or a stated wait the run's budget no longer covers: the caller's
        ``raise_for_status`` then raises the plain 429 and the retry cycle's
        backoff applies. A stated wait within both ``max_throttle_wait`` and
        what is left of the budget is scheduled for the next request and taken
        off the budget when scheduled; the retry cycle's own backoff, seconds
        long, is slept on top of it and is not counted. A stated wait over
        ``max_throttle_wait`` (an hour- or day-scale window) raises
        :class:`ThrottleOutlastsWait`, which is not retried.
        """
        if self._max_throttle_wait <= 0:
            return
        stated = retry_after_seconds(resp)
        if stated is None:
            return
        need = stated + _THROTTLE_MARGIN_SECONDS
        if need > self._max_throttle_wait:
            raise ThrottleOutlastsWait(
                f"Client error '429 Too Many Requests' for url '{resp.url}': its "
                f"Retry-After of {stated:.0f}s is over the {self._max_throttle_wait:.0f}s "
                "this client may wait on one refusal",
                request=resp.request,
                response=resp,
            )
        if need > self._throttle_wait_left:
            return
        self._throttle_wait_left -= need
        self._throttle_hold = need

    def get_docket(self, docket_id: int) -> JsonDict:
        """Fetch a single docket by CourtListener docket id."""
        return self._get(f"dockets/{docket_id}/")

    def get_cluster(self, cluster_id: int) -> JsonDict:
        """Fetch a single opinion cluster by CourtListener cluster id.

        A cluster is the decision a docket produced: its reporter ``citations``,
        the ``citation_count`` of how often it has been cited since, and the
        ``sub_opinions`` (majority, concurrences, dissents) whose bodies carry
        the text.
        """
        return self._get(f"clusters/{cluster_id}/")

    def list_clusters_by_docket_number(
        self, *, court: str, docket_number: str, date_filed_lte: date | None = None
    ) -> JsonDict:
        """List the opinion clusters upstream joins to a docket number in a court.

        The relation-side read of :meth:`get_cluster`: a case's published
        cluster hangs on whichever of upstream's docket rows for that number
        carries it, which is not always the row a caller tracks. Filtering on
        the docket's ``court`` and ``docket_number`` reaches the cluster
        without knowing which row it sits on, and each result is a full cluster
        serialization, so a caller needs no follow-up fetch to read one.

        Both values travel as query *parameters* — url-encoded by the transport
        — so a stored docket number can only ever be a filter value, never a
        path this client did not build. Upstream's filter semantics are its
        own, so a caller for which the join must be exact verifies the docket a
        returned cluster names rather than taking the match on trust.

        ``date_filed_lte`` narrows the list to clusters filed on or before a
        date, for a caller that wants only what preceded an event.
        """
        params: JsonDict = {"docket__court": court, "docket__docket_number": docket_number}
        if date_filed_lte is not None:
            params["date_filed__lte"] = date_filed_lte.isoformat()
        return self._get("clusters/", params)

    def get_opinion(self, opinion_id: int) -> JsonDict:
        """Fetch a single opinion by CourtListener opinion id.

        One sub-opinion of a cluster; ``plain_text`` carries the extracted body
        where upstream holds one.
        """
        return self._get(f"opinions/{opinion_id}/")

    def list_dockets_by_number(
        self, *, court: str, docket_number: str, core: bool = False
    ) -> JsonDict:
        """List a court's docket rows filed under one docket number (one page).

        ``core`` filters on upstream's ``docket_number_core`` — the year and
        serial digits it distils a number to, which folds spellings such as a
        four-digit year prefix — rather than on the exact ``docket_number``
        string. Upstream fills the core only on some rows, so a caller that
        needs both asks twice. Either value travels as a query *parameter*,
        url-encoded by the transport, never as a path; a caller for which the
        join must be exact checks the court and number each returned row names.
        """
        key = "docket_number_core" if core else "docket_number"
        return self._get("dockets/", {"court": court, key: docket_number})

    def list_docket_entries(
        self,
        docket_id: int,
        *,
        date_filed_gte: date | None = None,
        date_modified_gte: date | None = None,
    ) -> JsonDict:
        """The first page of a docket's entries (the timeline of filings and orders).

        ``date_filed_gte`` narrows it to entries filed on or after a date, so a
        caller reading only what followed a judgment pays for nothing before it.
        ``date_modified_gte`` narrows it to entries added or changed on or after a
        date, so a caller holding an earlier read pays only for what moved since.
        The endpoint is cursor-paginated: a ``page`` number is ignored upstream,
        and only the ``next`` link reaches the following page
        (:meth:`docket_entries` follows it).
        """
        params: JsonDict = {"docket": docket_id}
        if date_filed_gte is not None:
            params["date_filed__gte"] = date_filed_gte.isoformat()
        if date_modified_gte is not None:
            params["date_modified__gte"] = date_modified_gte.isoformat()
        return self._get("docket-entries/", params)

    def count_docket_entries(self, docket_id: int) -> int | None:
        """How many entries a docket holds upstream, in one request, or ``None``.

        Upstream answers ``count=on`` with the list's size alone, so a caller
        can size a whole read before paying for its pages. ``None`` means the
        answer carried no usable count, and the caller sizes the read as it
        would without one.
        """
        payload = self._get("docket-entries/", {"docket": docket_id, "count": "on"})
        found = payload.get("count")
        if isinstance(found, bool) or not isinstance(found, int) or found < 0:
            return None
        return found

    def docket_entries(
        self,
        docket_id: int,
        *,
        max_pages: int,
        date_filed_gte: date | None = None,
        date_modified_gte: date | None = None,
        on_request: Callable[[], None] | None = None,
        cursor: str | None = None,
        on_page: Callable[[list[JsonDict], str | None], None] | None = None,
        on_text_dropped: Callable[[], None] | None = None,
    ) -> EntryPages:
        """Read up to ``max_pages`` pages of a docket's entries, following the cursor.

        Each page after the first is the one the previous page's ``next`` link
        names, checked by :meth:`link_params` to address this client's own
        ``docket-entries/`` endpoint for the same docket. The result says how
        many pages were read and whether the last one had no ``next``: a caller
        that needs every entry treats an incomplete read as a refusal, never as
        the whole docket. ``on_request`` is called before each page is sent, so
        a caller keeping its own request count stays exact when a page fails.

        ``cursor`` starts the read at the page an earlier read's ``next`` link
        named rather than at the first, so a read that stopped part-way can be
        taken up where it stopped; the result then holds only the pages from
        there on. ``on_page`` is called with each page's entries as it arrives
        and the cursor of the page after it (``None`` after the last page, and
        after the page that reaches ``max_pages``), so a caller holds what a
        read fetched, and where it would go next, when a later page fails.

        With ``on_text_dropped``, a page that times out through the client's
        own resends is asked for once more without its documents' extracted
        text (``plain_text``), and so is every page after it: the same entries
        and documents, each document without that one field. A cursor names a
        position among the entries, so it holds whichever way the page is
        asked for. The callback is called before that second request
        (``on_request`` is called for it too), and the result counts the pages
        read that way. A page that times out without the text as well fails
        the read. For a caller that needs the docket's entries more than every
        document's text; a read whose text matters passes none, and a timeout
        fails it.
        """
        if max_pages < 1:
            raise ValueError("max_pages must be >= 1")
        asked = {"docket": str(docket_id)}
        if date_filed_gte is not None:
            asked["date_filed__gte"] = date_filed_gte.isoformat()
        if date_modified_gte is not None:
            asked["date_modified__gte"] = date_modified_gte.isoformat()
        light = 0

        def get(params: JsonDict) -> JsonDict:
            """One page: as asked, or without document text once a page has timed out."""
            nonlocal light
            if on_request is not None:
                on_request()
            if not light:
                try:
                    return self._get("docket-entries/", params)
                except httpx.ReadTimeout:
                    # Upstream took the request and did not answer in time: the
                    # sign of a heavy page. A connection that could not be made
                    # says nothing of the page, and fails the read as before.
                    if on_text_dropped is None:
                        raise
                asked["omit"] = _OMIT_DOCUMENT_TEXT
                on_text_dropped()
                if on_request is not None:
                    on_request()
            light += 1
            return self._get("docket-entries/", {**params, "omit": _OMIT_DOCUMENT_TEXT})

        payload = get(dict(asked) if cursor is None else {**asked, "cursor": cursor})
        entries: list[JsonDict] = []
        pages = 0
        while True:
            found: list[JsonDict] = list(payload.get("results", []))
            entries.extend(found)
            pages += 1
            next_url = payload.get("next")
            params: dict[str, str] | None = None
            if next_url and pages < max_pages:
                params = self.link_params(next_url, "docket-entries/")
                # The link must re-ask the first page's question, adding only its
                # cursor: a dropped date filter would quietly widen the read.
                if {k: v for k, v in params.items() if k not in _CURSOR_KEYS} != asked:
                    raise ValueError(
                        f"docket-entries next link asks another question: {next_url!r}"
                    )
            if on_page is not None:
                on_page(found, params.get("cursor") if params is not None else None)
            if params is None:
                break
            payload = get(dict(params))
        return EntryPages(
            entries=entries,
            pages=pages,
            complete=not payload.get("next"),
            pages_without_text=light,
        )

    def scotus_docket_entries(self, docket_id: int, *, max_pages: int) -> EntryPages:
        """Read up to ``max_pages`` pages of a Supreme Court docket's entries.

        The Supreme Court's entries are served at ``scotus-docket-entries/``
        and not at ``docket-entries/``, each with its documents nested under
        ``scotus_documents``: a document's label, the Court's own address for
        it and its availability, without its text. Cursor-paginated like the
        PACER endpoint, and read the same way: each later page is the one the
        previous page's ``next`` link names, accepted only when it addresses
        this endpoint and re-asks this docket. The result says whether the last
        page read was the docket's last.
        """
        if max_pages < 1:
            raise ValueError("max_pages must be >= 1")
        endpoint = "scotus-docket-entries/"
        asked = {"docket": str(docket_id)}
        payload = self._get(endpoint, dict(asked))
        entries: list[JsonDict] = []
        pages = 0
        while True:
            found = payload.get("results") if isinstance(payload, dict) else None
            if not isinstance(found, list):
                raise ValueError(f"{endpoint} page for docket {docket_id} has no results list")
            entries.extend(found)
            pages += 1
            next_url = payload.get("next")
            if not next_url or pages >= max_pages:
                break
            if not isinstance(next_url, str):
                raise ValueError(f"{endpoint} next link is not a string")
            params = self.link_params(next_url, endpoint)
            if {k: v for k, v in params.items() if k not in _CURSOR_KEYS} != asked:
                raise ValueError(f"{endpoint} next link asks another question: {next_url!r}")
            payload = self._get(endpoint, dict(params))
        return EntryPages(entries=entries, pages=pages, complete=not payload.get("next"))

    def iter_docket_entries(
        self, docket_id: int, *, max_pages: int = DEFAULT_MAX_ENTRY_PAGES
    ) -> list[JsonDict]:
        """Every entry of a docket, or :class:`EntryPageCapExceeded` past ``max_pages`` pages.

        The cap bounds what one docket can cost: a docket longer than it is
        refused whole rather than stored as a truncated record that would read as
        complete.
        """
        read = self.docket_entries(docket_id, max_pages=max_pages)
        if not read.complete:
            raise EntryPageCapExceeded(
                f"docket {docket_id} has more than {max_pages} pages of entries"
            )
        return read.entries

    def list_dockets(
        self,
        court: str,
        date_filed_gte: date,
        page: int = 1,
        order_by: str = "date_filed",
    ) -> JsonDict:
        """List a court's dockets filed on or after ``date_filed_gte`` (one page).

        Forward discovery: the REST analogue of scanning the bulk export for
        new filings. Ascending ``date_filed`` order is the default so a caller
        consuming results under a budget advances a watermark monotonically.
        """
        return self._get(
            "dockets/",
            {
                "court": court,
                "date_filed__gte": date_filed_gte.isoformat(),
                "order_by": order_by,
                "page": page,
            },
        )

    def search(self, params: Mapping[str, str]) -> JsonDict:
        """Fetch the first page of a search (``search/``) for the given filters.

        The filters travel as query parameters, url-encoded by the transport;
        which ones a search type honours is upstream's contract (``type=r``
        answers with dockets, each carrying the entries that matched).
        """
        return self._get("search/", dict(params))

    def search_next(self, next_url: str) -> JsonDict:
        """Fetch the page a search result's ``next`` link names."""
        return self.search(self.search_link_params(next_url))

    def search_link_params(self, next_url: str) -> dict[str, str]:
        """The parameters of a search result's ``next`` link, once it is checked."""
        return self.link_params(next_url, "search/")

    def link_params(self, next_url: str, endpoint: str) -> dict[str, str]:
        """The parameters of a cursor-paginated result's ``next`` link, once it is checked.

        Search and docket-entry pages are cursor-paginated, so the link is the
        only way to the next page. It is accepted only when it addresses this
        client's own ``endpoint`` (same scheme, host and path), and its query
        string is re-sent as parameters, so the request is still one this
        client built. A link anywhere else, or one repeating a parameter,
        raises ``ValueError`` before any request, rather than carrying the token
        to an address this client did not choose, or asking a question the link
        did not.
        """
        expected = urlsplit(f"{self.base_url}{endpoint}")
        link = urlsplit(next_url)
        if (link.scheme, link.netloc, link.path) != (
            expected.scheme,
            expected.netloc,
            expected.path,
        ):
            raise ValueError(f"next link is off the {endpoint.rstrip('/')} endpoint: {next_url!r}")
        pairs = parse_qsl(link.query, keep_blank_values=True)
        params = dict(pairs)
        if len(params) != len(pairs):
            raise ValueError(f"next link repeats a parameter: {next_url!r}")
        return params

    def iter_dockets(
        self,
        court: str,
        date_filed_gte: date,
        *,
        max_results: int,
        order_by: str = "date_filed",
    ) -> list[JsonDict]:
        """Page through new filings for a court, stopping once ``max_results`` is hit.

        ``max_results`` is a hard cap so discovery stays inside the API budget:
        no more pages are fetched than needed to fill it.
        """
        results: list[JsonDict] = []
        page = 1
        while len(results) < max_results:
            payload = self.list_dockets(court, date_filed_gte, page=page, order_by=order_by)
            results.extend(payload.get("results", []))
            if not payload.get("next"):
                break
            page += 1
        return results[:max_results]
