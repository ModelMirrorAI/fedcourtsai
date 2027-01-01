"""Extract the cell's tool-call transcript from the engines' own run logs.

The retrieval-logging counterpart of :mod:`fedcourtsai.usage`, and the
load-bearing piece of the lean-agentic leakage approach: the log is harvested
from the engine's transcript — **never the agent's word** — so the
cross-evaluator's leakage grading can see what a replay cell actually
retrieved. The three engines
log tool calls in the same places their token usage lives:

- **Claude Code**: the ``execution_file`` transcript's assistant messages carry
  ``tool_use`` content blocks (name + input); the paired ``tool_result`` blocks
  arrive in subsequent user messages, matched by ``tool_use_id``.
- **Codex**: the session rollout JSONL's response items carry ``function_call``
  / ``custom_tool_call`` / ``local_shell_call`` / ``mcp_tool_call`` payloads
  with a ``call_id`` their ``*_output`` items echo. An MCP item is the shape
  that breaks the echo: the Responses API settles it *on the call item*, with
  the answer in the item's own ``output`` (or ``error``) and no ``*_output``
  sibling to pair, so it is paired from the item itself. A manifest call
  can also arrive as a plain ``function_call`` under its bare tool name
  (``search``); it is named as the manifest call only where the cell's
  offered ``<server>.<tool>`` set says it is one. The hosted
  ``web_search_call`` is the other exception: it runs provider-side and carries
  a query but no ``call_id`` and no output item, so such a row records what was
  asked and never what came back. A **code-mode** model is a third: it is given
  one freeform builtin instead of direct tool exposure and reaches everything —
  the manifest tools and the engine's own builtins alike — from inside the
  program that call carries, so those invocations emit no item of their own.
  They are lifted out of the program's source into rows beside it
  (``call_source`` says which), because a walk that reads items only records
  such an engine as having made one builtin call and no manifest call at all —
  a claim indistinguishable from a cell that never retrieved, and one whose
  single wrapping row is ``captured``, so the coverage rate reports a grader
  who saw everything over a cell whose retrieval is entirely invisible. One
  kind of call inside a program needs no lift: the rollout records each MCP
  call the engine settled as a completed item of its own, with its arguments
  and its result or error, and where a rollout carries those records they are
  the manifest rows, one per invocation with the answer read.
- **Gemini**: the OpenTelemetry log's ``gemini_cli.tool_call`` events carry
  ``function_name`` / ``function_args`` attributes and the call's **outcome** —
  the CLI's ``success`` bit, a failed call's error message, and a shell
  command's non-zero exit in ``metadata`` — but no result payload at all.

All parsers normalize to :class:`~fedcourtsai.schemas.RetrievalCall` rows.
Long parameters and results are digested (SHA-256, 16 hex chars), with a
truncated human-legible ``query`` slice kept where one is extractable — the
log is an audit trail, not a content mirror. Deliberately tolerant, exactly
like the usage parsers: an unreadable or unrecognized log yields ``[]``,
because capture is instrumentation that must never fail a real run. The
opposite posture, for a caller that wants a log it cannot read to fail, is
:func:`engine_log_shape_problems` at the end of this module.

Every row also states whether its result was seen at all: ``result_capture``
is ``captured`` where the transcript carried the result — as a paired result
item, or on the call item itself for an engine that settles it there — and
``unobserved`` where nothing came back to capture — a hosted Codex
``web_search_call``, or any call this pairing rule found no result item for,
which includes one the engine logged without a pairing id and one whose result
sits past a truncated transcript. Between the two sits ``outcome_only``, every
Gemini row: the engine logged whether the call succeeded, and a failure's
message, but never what a call returned. The digests cannot say it, because a null
``result_digest`` or ``retrieved_doc_date`` is what a captured-empty result
and an uncaptured one both leave behind; without the marker a reader grades
"this call surfaced nothing" over calls whose results were never in the log.

Where a result *was* captured, ``result_status`` says what came back in it —
``throttled`` when a **manifest-tool** payload carries the shape the pinned
CourtListener MCP server renders an upstream HTTP 429 as, ``error`` on the
engine's own structural failure marker, ``ok`` otherwise. The throttle state is
the one that changes how a cell should be read: a call the shared daily quota
turned away retrieved nothing, so a starved run's coverage is not comparable
with a well-fed one's, and the 429 evidence exists nowhere else — the payload it
sits in is digested away one line later. Two things keep that reading honest,
because the text is not trustworthy from either direction: the **tool gate**
excludes what a *builtin* hands back (a cell reading its own ``reasoning.md``,
or this repository's own source and docs, sitting in the checkout the cell runs
in), and the **phrasing** of each alternation excludes what a manifest tool
legitimately returns — a search tool's whole job is handing back opinions, and
an opinion may well discuss a rate limitation or too many requests for
admission. The status is a floor by construction, decided once at parse time,
and available only on engines whose results or outcomes reach a transcript at
all. On a Gemini row it is read from the logged outcome rather than a payload:
``error`` where the CLI marked the call failed, ``throttled`` where that
failure's message carries the throttle shape, and ``ok`` otherwise. That makes
Gemini's throttle count a narrower floor than the others': a 429 the server
raised as a tool error is legible, while the citation tools' note appended to a
*successful* result is not, because the result never reached the log.

A transcript is not trusted text: it records whatever a tool call carried,
including a credential the agent never chose to write. Every string harvested
here therefore passes through
:func:`~fedcourtsai.secretscan.redact_credentials` on its way into a row, and
does so *before* truncation, so a token cannot survive by sitting past the
cut. The log is a committed artifact; it must not be able to carry one.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .schemas import RetrievalCall, RetrievalResultStatus, throttle_subject
from .secretscan import REDACTION_MARKER_PREFIX, redact_credentials
from .usage import (
    _decode_json_objects,
    _find_gemini_token_events,
    _gemini_attrs,
    _last_codex_token_usage,
    _load_json,
    _load_json_objects,
    _otel_value,
    codex_cell_rollouts,
)

# The human-legible query slice kept (redacted; the rest is digested).
#
# One cap for every call shape, freeform code-mode source included, and the
# uniformity is load-bearing rather than incidental. A code-mode call's params
# are a *program*, and that program's text names the manifest tools in the
# engine's own vocabulary — the very spelling the blinding mask respells the
# `tool` field to hide, and one the mask does not reach inside a query slice.
# Widening the slice for this shape would carry more of that vocabulary into a
# blinded log, and buy nothing: the calls it holds are lifted into rows of
# their own, each with its own arguments, digest, and query, scanned out to the
# redaction window below rather than to this cut. So coverage of what was
# called never depended on this width, and the narrow cut costs only how much
# of the surrounding program a reader sees.
QUERY_CAP = 500
# How much of a params payload is redacted before that slice is cut. A tool
# call's arguments are unbounded — a file write carries its whole body — and
# scanning all of it per call is work an agent chooses the size of, so the
# redactor sees a fixed window instead. Two orders of magnitude past the cap,
# which is what makes the cut safe: replacements only ever shorten the text,
# and no plausible payload shrinks 16 KiB below 500 chars, so nothing from
# beyond the window can slide into the kept slice.
_REDACT_WINDOW = 16 * 1024
# Keys that carry the query-ish part of a tool's params, most specific first.
_QUERY_KEYS = ("q", "query", "search", "citation", "prompt", "command", "url", "endpoint")
# The keys ahead of ``prompt`` in that order: a call carrying one keeps it, even
# where a ``url`` and a ``prompt`` sit beside it.
_OUTRANKS_PROMPT = _QUERY_KEYS[: _QUERY_KEYS.index("prompt")]
# The keys a file tool names its target with. A call with no query key is kept
# as its whole params object, and these lead it, so the path a file tool read,
# searched or wrote survives the cut however long the content beside it.
PATH_KEYS = ("file_path", "path", "absolute_path", "notebook_path", "dir_path")
# A document/decision date in a result payload — the leakage grading's timing signal. The
# quotes tolerate any run of backslashes, because each layer of JSON a result is
# nested in escapes them once more. A Claude result nests the server's JSON in a
# text block, so the serialized form escapes its quotes once. A Codex rollout
# logs an MCP call's output as a string, which can hold that content list
# already serialized, so its form escapes them twice; a pattern tolerating one
# backslash finds no date there.
_DOC_DATE_RE = re.compile(
    r'\\*"(?:date_?[Ff]iled|date_?[Dd]ecided|decision_?date)\\*"\s*:\s*\\*"(\d{4}-\d{2}-\d{2})\\*"'
)
# The shape a captured result takes when the shared upstream quota turned the
# call away rather than answering it. **Keyed to the pinned MCP release** —
# :data:`fedcourtsai.mcp._HTTP_BYPASS_RELEASE`, the package the sidecar launches
# — because these are that release's own strings, not a standard: its
# tool-handler middleware turns an upstream HTTP 429 into the tool error `Rate
# limit exceeded: HTTP 429: <detail>. For higher rate limits, …`, and its
# citation tools append `Rate limited by the upstream API (retry in ~Ns, …)` to a
# result the throttle cut short. `Too Many Requests` covers a transport-level
# rendering of the same status. A manifest pin bump must re-read those two
# renderings, exactly as the sidecar launch must re-read the constructor;
# `test_the_predicate_matches_the_pinned_releases_own_error_strings` holds the
# strings so the bump fails a test rather than silently going quiet.
#
# Phrase-anchored on purpose, unlike the bare `\b429\b` in
# :mod:`fedcourtsai.pipeline.runner`'s transient-failure regex — that one scans an
# agent's stderr, this one scans *retrieved legal content*, where 429 is an
# everyday U.S. Reports volume ("429 U.S. 274") and a docket number besides. The
# asymmetry is deliberate: a false positive invents starvation in a run that had
# none and taints every comparison drawn from it, while a false negative only
# leaves a throttled call reading as `ok` — where every call sat before the marker
# existed. So the predicate is cheap to miss with and expensive to fire wrongly,
# and every count derived from it is a floor.
#
# Two defences, and neither is sufficient alone. The **tool gate** (see
# :func:`_result_status`) keeps out the text a *builtin* reads back — a cell's
# own `reasoning.md` recounting a throttle, this repository's source and docs
# inside the checkout, the predictor artifacts an evaluate cell is instructed to
# read. It does *not* make the rest of the corpus safe: a manifest tool's whole
# job is returning documents, and an opinion about utility rates or a discovery
# dispute is retrieved through the same call that a 429 comes back on. So each
# alternation must be a string this server emits and not a shape English
# produces — which is why the two loosest ones carry their subject
# ("...by the upstream API") or their status code ("429 Too Many Requests")
# rather than standing alone.
_THROTTLE_RE = re.compile(
    r"""
    # The MCP tool handler's own 429 rendering.
      rate[\s_-]*limit[\s_-]*exceeded
    # The citation tools' partial-result note, quoted to its full subject rather
    # than cut at `rate limited`: "the rate limited the recovery" is ordinary
    # English in a rate-regulation opinion, and a manifest search returns
    # opinions.
    | rate[\s_-]*limited[\s_-]+by[\s_-]+the[\s_-]+upstream[\s_-]+api
    # The API client's `HTTP 429: <detail>` str.
    | \bhttp[\s_-]*429\b
    # The status line as a transport renders it, status and reason adjacent. The
    # reason phrase alone would match "too many requests for admission" in a
    # discovery dispute; pinning it to the code costs nothing, because a bare
    # reason phrase with no status beside it is not a rendering this server emits.
    | 429[\s:_-]*too[\s_-]*many[\s_-]*requests
    """,
    re.IGNORECASE | re.VERBOSE,
)
# Schema cap on calls per log; a longer transcript is truncated head-first
# (the earliest calls are the retrieval-shaped ones worth grading).
RETRIEVAL_CALL_CAP = 500


def _digest(payload: Any) -> str | None:
    """A short stable digest of any JSON-serializable payload, or ``None`` for empty."""
    try:
        text = json.dumps(payload, sort_keys=True, default=str)
    except (TypeError, ValueError):
        text = str(payload)
    if not text or text in ('""', "null", "{}", "[]"):
        return None
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def carries_redaction(call: RetrievalCall) -> bool:
    """Whether capture rewrote credential-shaped text anywhere in this row.

    Reads the marker back out of the fields redaction covers, so the count a
    run reports needs no second channel. Advisory: an agent can type the marker
    into a tool call itself, which inflates the count but cannot suppress it.
    """
    return any(
        REDACTION_MARKER_PREFIX in field
        for field in (call.tool, call.query or "", call.timestamp or "")
    )


def _tool_name(value: Any) -> str:
    """A transcript-harvested tool name, bounded and redacted like any capture."""
    return redact_credentials(str(value)[:_REDACT_WINDOW])


def _text(value: Any) -> str | None:
    """A transcript-harvested scalar as a redacted string, or ``None`` for empty."""
    if not value:
        return None
    return redact_credentials(str(value)[:_REDACT_WINDOW])


def _query_slice(params: Any) -> str | None:
    """The human-legible query portion of a call's params: redacted, then truncated.

    Redaction runs ahead of the cut rather than over the kept slice, so a
    credential cannot survive by sitting past it.
    """
    candidate = _query_candidate(params)
    if not candidate:
        return None
    return redact_credentials(candidate[:_REDACT_WINDOW])[:QUERY_CAP]


def _query_candidate(params: Any) -> str | None:
    """The untruncated, unredacted query portion of a call's params."""
    if isinstance(params, str):
        return params.strip() or None
    if isinstance(params, dict):
        fetched = _fetch_target(params)
        if fetched is not None:
            return fetched
        for key in _QUERY_KEYS:
            value = params.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        try:
            return _path_first_json(params)
        except (TypeError, ValueError):
            return None
    return None


def _path_first_json(params: dict[Any, Any]) -> str:
    """``params`` as JSON with its :data:`PATH_KEYS` first, then every other key sorted.

    Laid out as ``json.dumps`` lays an object out, with each value serialized
    under sorted keys, so a call carrying no path key reads exactly as the
    sorted dump of the whole object. Params decoded from a transcript always
    have string keys; any other mapping is dumped sorted.
    """
    if not all(isinstance(key, str) for key in params):
        return json.dumps(params, sort_keys=True, default=str)
    leading = [key for key in PATH_KEYS if key in params]
    ordered = [*leading, *sorted(key for key in params if key not in leading)]
    members = (
        f"{json.dumps(key)}: {json.dumps(params[key], sort_keys=True, default=str)}"
        for key in ordered
    )
    return "{" + ", ".join(members) + "}"


def _fetch_target(params: dict[str, Any]) -> str | None:
    """A fetch-shaped call's slice: its URL first, then the prompt it was asked.

    Any call whose params carry both a ``url`` and a ``prompt`` — claude's
    ``WebFetch`` is the one that does, but the rule keys on the params, not the
    tool name — would otherwise keep the prompt alone, since ``prompt``
    outranks ``url`` in :data:`_QUERY_KEYS`; and the URL is the one thing that
    says what the call reached for, which the self-provisioning record and the
    leakage grading both key on. Both are kept, URL ahead, so the cap trims the
    prompt's tail rather than the target, at the cost of the URL's length plus
    one from the prompt. A key that outranks ``prompt``
    (:data:`_OUTRANKS_PROMPT`) still wins, and a call carrying only one of the
    two keeps the key-order pick unchanged.
    """
    for key in _OUTRANKS_PROMPT:
        value = params.get(key)
        if isinstance(value, str) and value.strip():
            return None
    url = params.get("url")
    prompt = params.get("prompt")
    if not (isinstance(url, str) and url.strip()):
        return None
    if not (isinstance(prompt, str) and prompt.strip()):
        return None
    return f"{url.strip()}\n{prompt.strip()}"


def _result_text(result: Any) -> str:
    """A captured result payload as the one searchable string both readers scan.

    Serialized once per call and handed to the date and condition reads
    together: a result payload is unbounded, and re-serializing it per question
    costs the walk in proportion to how much the agent retrieved.
    """
    try:
        return json.dumps(result, default=str)
    except (TypeError, ValueError):
        return str(result)


def _doc_date(text: str) -> str | None:
    """The first document/decision date legible in a serialized result, if any."""
    match = _DOC_DATE_RE.search(text)
    return match.group(1) if match else None


def _result_status(
    tool: str, text: str, *, captured: bool, engine_error: bool = False
) -> RetrievalResultStatus:
    """The condition of a call's result, from what capture actually holds.

    ``unobserved`` wherever no result reached the log, so this field and
    ``result_capture`` never disagree about capture (the schema rejects a row
    where they do). Otherwise the throttle predicate decides first — a 429
    arrives *as* an error, and which error it is, is the whole point — then the
    engine's own error marker, then ``ok`` as the residual.

    The two tests are gated differently, and the split is the point. The
    **throttle** test reads the payload's *text*, so it runs only where the tool
    is a manifest one other than the web search server
    (:func:`~fedcourtsai.schemas.throttle_subject`): a builtin's
    result is whatever the agent asked it to read — its own ``reasoning.md``,
    this repository's source, another cell's artifacts — and prose *about*
    throttling is not this call being throttled. The gate narrows the text this
    reads; it does not make that text safe, since a manifest search returns
    documents too, which is why :data:`_THROTTLE_RE` quotes strings this server
    emits rather than shapes English produces. ``engine_error`` is a
    **structural** flag the engine set (a Claude ``tool_result``'s ``is_error``,
    a Codex MCP item's inline ``error``), which retrieved text cannot forge, so
    it needs no such gate and a failed builtin is honestly an error. Nothing
    sniffs a generic failure out of result prose: no marker robust enough
    exists, and inventing one would put a text-shaped judgment in a field whose
    whole value is that it is mechanical.

    So ``ok`` is wide — captured, unmarked, and either not a manifest call or a
    manifest result with no throttle shape — and claims nothing about success.

    Decided once, here, and written into the row: nothing recomputes a status
    from a committed log, because the payload it was read from is already gone.
    A later change to the predicate therefore reaches only logs captured after
    it, and any rollup over the ledger pools whatever predicate each log was
    minted under.
    """
    if not captured:
        return "unobserved"
    if throttle_subject(tool) and _THROTTLE_RE.search(text):
        return "throttled"
    return "error" if engine_error else "ok"


def parse_claude_retrieval(execution_file: Path) -> list[RetrievalCall]:
    """Tool calls from a Claude Code ``execution_file`` JSON transcript."""
    doc = _load_json(execution_file)
    events = doc if isinstance(doc, list) else [doc] if isinstance(doc, dict) else []
    # First pass: index tool-result *blocks* by the tool_use id they answer. The
    # whole block, not just its content: `is_error` rides beside the payload and
    # is the engine's own word on whether the call came back a failure.
    results: dict[str, dict[str, Any]] = {}
    for event in events:
        for block in _message_blocks(event):
            if block.get("type") == "tool_result" and block.get("tool_use_id"):
                results[str(block["tool_use_id"])] = block
    calls: list[RetrievalCall] = []
    for event in events:
        timestamp = event.get("timestamp") if isinstance(event, dict) else None
        for block in _message_blocks(event):
            if block.get("type") != "tool_use" or not block.get("name"):
                continue
            params = block.get("input")
            # Membership, not the value: a `tool_result` carrying empty content
            # was still captured, and that is exactly the case the marker
            # exists to separate from one whose result never reached the log.
            call_id = str(block.get("id", ""))
            answer = results.get(call_id)
            captured = call_id in results
            result = answer.get("content") if answer is not None else None
            text = _result_text(result) if result is not None else ""
            # The redacted name the row will carry, so the manifest-tool gate on
            # the condition read and the rollup's own exclusion see one string.
            tool = _tool_name(block["name"])
            calls.append(
                RetrievalCall(
                    tool=tool,
                    query=_query_slice(params),
                    params_digest=_digest(params),
                    timestamp=_text(timestamp),
                    result_digest=_digest(result),
                    # A date the `\d{4}-\d{2}-\d{2}` capture produced; it has no
                    # room to carry anything else, so it needs no redaction.
                    retrieved_doc_date=_doc_date(text) if result is not None else None,
                    result_capture="captured" if captured else "unobserved",
                    result_status=_result_status(
                        tool,
                        text,
                        captured=captured,
                        engine_error=bool(answer.get("is_error")) if answer is not None else False,
                    ),
                    call_source="transcript_item",
                )
            )
    return calls[:RETRIEVAL_CALL_CAP]


def _message_blocks(event: Any) -> list[dict[str, Any]]:
    """The content blocks of a transcript event's message, tolerant of shape."""
    if not isinstance(event, dict):
        return []
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else event.get("content")
    if not isinstance(content, list):
        return []
    return [block for block in content if isinstance(block, dict)]


# Codex payload types that represent a tool invocation / its output.
# `web_search_call` is the hosted search the engine runs provider-side: it is a
# retrieval channel like any other, so the leakage grading has to see it.
# An MCP invocation answers to two type names — the rollout's `mcp_tool_call`
# and the Responses API's `mcp_call` — and under either it is the one call shape
# that carries its own result rather than echoing a `call_id` an output item
# answers.
_CODEX_MCP_CALL_TYPES = ("mcp_tool_call", "mcp_call")
_CODEX_CALL_TYPES = (
    "function_call",
    "custom_tool_call",
    "local_shell_call",
    *_CODEX_MCP_CALL_TYPES,
    "web_search_call",
)
# The freeform tool a code-mode model is given in place of direct tool
# exposure. Its params are a *program*, and the manifest tools are reached from
# inside that program rather than as items of their own: the model emits one
# `custom_tool_call` and every MCP invocation it makes is dispatched within the
# code-mode session, emitting no MCP-shaped item. Left unread, a code-mode
# engine's whole manifest surface is invisible — the log records builtin calls
# only, which is indistinguishable from a cell that never retrieved. This name,
# the `tools.` prefix and the builtin names below are codex's, not ours (and
# `collect.CODE_MODE_PARENT_TOOL` repeats this one): a test in
# `tests/test_retrieval.py` holds them to the codex version they were confirmed
# at and fails when the pin moves or these literals change without it.
_CODEX_CODE_MODE_TOOL = "exec"
# A manifest call inside code-mode source: `tools.mcp__<server>__<tool>(`. The
# name is taken whole, in the same `mcp__<server>__<tool>` spelling
# `_codex_tool` composes for a direct item, so a lifted row and a direct one
# normalize identically and land in one offered denominator.
#
# The lift reads the *text* of a program rather than executing it, so both
# patterns below are a syntactic count with syntactic limits, in both
# directions. Neither can see a call reached through an alias bound earlier,
# a call by computed index is seen without its name (`_CODE_MODE_INDEX_RE`
# below), and both count a call that appears in the
# source but never ran: one inside a branch not taken, or commented out.
# Neither is worth a JavaScript parser to close, and the cheap screens for the
# second are worse than the miss: `//` earlier on the line is as often a URL in
# a query as a comment, so suppressing on it would drop real calls in exchange
# for rare phantom ones. What the count supports is therefore "the program
# asked for these tools", which is what the offered-vs-called comparison reads
# it for — not an execution trace.
_CODE_MODE_CALL_RE = re.compile(r"\btools\.(mcp__[a-z0-9]+__[A-Za-z0-9_]+)\s*\(")
# A builtin call inside the same source: `tools.<builtin>(`. The code-mode
# surface hands the program the engine's own builtins through the same `tools`
# object it reaches the manifest through, and a code-mode cell's real work runs
# through them — a corpus query, a docket read, a fetched filing all arrive as
# a shell command inside `exec_command`. Lifting the manifest idiom alone
# leaves that work folded into the one freeform row wrapping it, whose result
# *is* captured: the log then reports a program-driven cell as a handful of
# captured calls at `result_capture_coverage` 1.0 — an assertion that capture
# saw everything, made over a cell whose retrieval capture never saw at all.
# The lifted rows put that share where it belongs, and carry each command's own
# query slice, so a corpus-prior attempt made from inside a program is legible
# as the row that made it rather than only as program text in the wrapper.
#
# The names are **enumerated**, not matched as `tools\.(\w+)\(`. The source is
# agent-authored and nothing reserves the name `tools` in it, so a wildcard
# lifts whatever a program happens to hang off an object of that name — its own
# helpers — into rows naming tools no engine offers, each one unobserved by
# construction and each one in the coverage denominator. An enumerated list
# instead misses a builtin the surface adds, which is the same floor the
# manifest pattern is and misses in the direction that costs only a row.
#
# It is also the idiom that puts real pressure on :data:`RETRIEVAL_CALL_CAP`,
# since a program calls its shell many times more often than it calls the
# manifest: the cut past 500 is a head-cut with no marker, and what it drops is
# the *late* rows — the retrieval a leakage reading most wants.
_CODE_MODE_BUILTIN_RE = re.compile(
    r"\btools\.(exec_command|write_stdin|apply_patch|view_image|update_plan|tool_search)\s*\("
)
# The same two calls written by index: `tools[<expression>](`. The code-mode
# surface can hold tools back and have the program discover them, through
# `tools.tool_search`, and then call what it found as
# `tools[result.name](arguments)`, so a program that reaches the manifest that
# way writes no `tools.mcp__` at all. The index is read in two ways. A quoted
# name (`tools["mcp__courtlistener__search"](`) says which tool as plainly as
# the dotted form does, and is lifted under that name where it is a manifest
# spelling or one of the builtins above; any other quoted name is left alone
# for the reason the builtin list is enumerated. A computed index
# (`result.name`, a template with a substitution) names its tool only at run
# time, in a value the program text does not hold, so no reading of the source
# recovers it. That call is lifted under :data:`CODE_MODE_COMPUTED_TOOL`: a row
# that says a tool was called and not which. It sits outside the manifest
# counts, since nothing shows it was a manifest tool: it may be a builtin, or a
# function on the program's own object, and one site in a loop can reach
# several tools. So where a cell carries such rows its manifest counts are
# incomplete by an amount the rows do not bound; they say only that the gap
# exists. One level of brackets inside the index is read, so
# `tools[names[0]](` is one call. The index is taken with its padding and
# trimmed afterwards, so that no two parts of the pattern compete for one run
# of spaces in agent-authored source, and a `tools` that is a property of
# something else (`found.tools[0](`, the shape a search result has) is not the
# engine's object and is not read.
_CODE_MODE_INDEX_RE = re.compile(
    r"(?<![.\w$])tools\[((?:[^\[\]]|\[[^\[\]]{0,80}\]){1,200}?)\]\s*\("
)
_CODE_MODE_QUOTED_NAME_RE = re.compile(
    r"""(?P<quote>["'`])(?P<name>mcp__[a-z0-9]+__[A-Za-z0-9_]+"""
    r"""|exec_command|write_stdin|apply_patch|view_image|update_plan|tool_search)(?P=quote)"""
)
_CODE_MODE_ANY_QUOTED_RE = re.compile(r"""(["'`])[^"'`$]*\1""")
#: The tool name a lifted row carries when the program picked its tool with a
#: computed index, so the name was not in the source to read.
CODE_MODE_COMPUTED_TOOL = "code_mode_computed_call"
# How far past a call's opening parenthesis its argument text is scanned for a
# balancing close. Bounds the per-call walk over agent-authored source, which
# is unbounded and may be unbalanced (a truncated program, a paren inside a
# regex literal): past this the arguments are taken as the raw slice scanned
# and the row still records that the call was made.
_CODE_MODE_ARG_SCAN = 4096
_CODEX_OUTPUT_SUFFIX = "_output"
# Where an MCP call item carries its own settled result, most authoritative
# first: the Responses API's `output` / `error`, then the `result` the rollout's
# own record of the same call may use.
_CODEX_INLINE_RESULT_FIELDS = ("output", "error", "result")


# The event a rollout records when the engine has settled an MCP call it
# dispatched itself: an `event_msg` whose payload is `item_completed` and whose
# `item` is the call, with its server, tool, arguments, status and either a
# result or an error. It is the one record of a manifest call made from inside
# a code-mode program that is an invocation rather than a call site, and the
# one that carries that call's own answer. The spellings are codex's: the item
# type is compared with case and underscores folded, since the engine writes
# the variant's name and the item's fields under different casing rules.
_CODEX_COMPLETED_EVENT = "item_completed"
_CODEX_COMPLETED_MCP_ITEM = "mcptoolcall"
_CODEX_ITEM_FAILED = "failed"


def _codex_completed_mcp_item(payload: dict[str, Any]) -> dict[str, Any] | None:
    """The settled MCP call a rollout ``item_completed`` event carries, else ``None``.

    Only a call the engine settled is read: one naming both its server and its
    tool, and carrying a result or an error. An item still in progress, or one
    of another kind (a command, a message), is not this row's to mint.
    """
    if payload.get("type") != _CODEX_COMPLETED_EVENT:
        return None
    item = payload.get("item")
    if not isinstance(item, dict):
        return None
    kind = str(item.get("type", "")).replace("_", "").lower()
    if kind != _CODEX_COMPLETED_MCP_ITEM or not item.get("server") or not item.get("tool"):
        return None
    if item.get("result") is None and item.get("error") is None:
        return None
    return item


def _codex_item_failed(item: dict[str, Any]) -> bool:
    """Whether the engine's settled record of an MCP call says the call failed.

    Three spellings of one fact: the engine marked the item failed, it answered
    with an ``error`` in place of a result (how it records a call it refused to
    dispatch, such as one cancelled for want of an approval), or the server
    flagged its own result as an error.
    """
    result = item.get("result")
    flagged = isinstance(result, dict) and (
        result.get("isError") is True or result.get("is_error") is True
    )
    return (
        item.get("error") is not None
        or str(item.get("status", "")).lower() == _CODEX_ITEM_FAILED
        or flagged
    )


def _codex_completed_mcp_call(item: dict[str, Any], *, timestamp: str | None) -> RetrievalCall:
    """One settled MCP call as a row, its result read from the engine's own record.

    The engine's word decides the failure, never the answer's prose: a call the
    engine marked failed, one it answered with an ``error`` in place of a
    result (which is how it records a call it refused to dispatch, such as one
    cancelled for want of an approval), and one whose result the server flagged
    as an error all land as ``error`` unless the throttle predicate claims them
    first. The engine cuts what it writes to the rollout: arguments past its
    size limit are recorded as null, and a long result or error is truncated,
    so such a row has no query and a digest of the truncated answer.
    """
    params = _maybe_json(item.get("arguments"))
    error = item.get("error")
    result = error if error is not None else item.get("result")
    engine_error = _codex_item_failed(item)
    text = _result_text(result)
    tool = _tool_name(f"mcp__{item['server']}__{item['tool']}")
    return RetrievalCall(
        tool=tool,
        query=_query_slice(params),
        params_digest=_digest(params),
        timestamp=timestamp,
        result_digest=_digest(result),
        retrieved_doc_date=_doc_date(text),
        result_capture="captured",
        result_status=_result_status(tool, text, captured=True, engine_error=engine_error),
        call_source="completed_item",
    )


def parse_codex_retrieval(
    sessions_dir: Path, *, offered: Sequence[str] = ()
) -> list[RetrievalCall]:
    """Tool calls from the cell's Codex rollouts under ``sessions_dir``.

    The cell's rollouts are its parent session and every subagent session it
    spawned (:func:`~fedcourtsai.usage.codex_cell_rollouts`): a call a subagent
    made is retrieval the cell did, so its rows join the parent's, merged into
    timestamp order. A subagent forked with its parent's history copies the
    parent's messages and events into its own rollout but not its tool calls,
    so no call is read twice.

    ``offered`` is the cell's offered manifest set in the ``<server>.<tool>``
    spelling the log's own ``mcp_tools`` snapshot carries; it is what lets a
    manifest call the rollout names by its bare tool name be told from a
    builtin (:func:`_resolve_codex_bare_name`). Empty means offered-unknown,
    and every bare name then stays as logged.
    """
    rollouts = codex_cell_rollouts(sessions_dir)
    calls = [call for rollout in rollouts for call in _parse_codex_rollout(rollout, offered)]
    if len(rollouts) > 1:
        # Stable, so a code-mode program's lifted rows keep their place beside
        # the wrapping call whose timestamp they share.
        calls.sort(key=lambda call: call.timestamp or "")
    return calls[:RETRIEVAL_CALL_CAP]


@dataclass(frozen=True)
class _CodexRolloutIndex:
    """What one pass over a rollout learns before its calls are read."""

    #: The output items, by the ``call_id`` they answer.
    outputs: dict[str, Any]
    #: The ids of the call items that can themselves be an MCP call, so a
    #: settled-call record describing one of them is not minted a second row.
    #: The freeform code-mode parent is left out: a call made inside a program
    #: is never that item.
    item_ids: frozenset[str]
    #: The ids of settled MCP calls the engine marked failed. A call item
    #: sharing one takes the failure, since its paired output carries no flag.
    failed_ids: frozenset[str]
    #: The composed names of the manifest tools this rollout holds a settled
    #: record for. Those records are that tool's calls, one per invocation, so
    #: the code-mode lift leaves the tool's call sites alone: a row for the
    #: site beside a row for each run of it would count the same call twice.
    #: A tool with no settled record keeps its lifted sites.
    settled_tools: frozenset[str]


_CODEX_DIRECT_MCP_TYPES = ("function_call", *_CODEX_MCP_CALL_TYPES)


def _codex_rollout_index(records: Sequence[dict[str, Any]]) -> _CodexRolloutIndex:
    outputs: dict[str, Any] = {}
    item_ids: set[str] = set()
    failed_ids: set[str] = set()
    settled_tools: set[str] = set()
    for record in records:
        payload = _codex_payload(record)
        if payload is None:
            continue
        if str(payload.get("type", "")).endswith(_CODEX_OUTPUT_SUFFIX) and payload.get("call_id"):
            outputs[str(payload["call_id"])] = payload.get("output")
        elif payload.get("type") in _CODEX_DIRECT_MCP_TYPES:
            item_ids.update(str(payload[key]) for key in ("call_id", "id") if payload.get(key))
        else:
            item = _codex_completed_mcp_item(payload)
            if item is None:
                continue
            settled_tools.add(f"mcp__{item['server']}__{item['tool']}")
            if item.get("id") and _codex_item_failed(item):
                failed_ids.add(str(item["id"]))
    return _CodexRolloutIndex(
        outputs, frozenset(item_ids), frozenset(failed_ids), frozenset(settled_tools)
    )


def _parse_codex_rollout(rollout: Path, offered: Sequence[str]) -> list[RetrievalCall]:
    """Every tool call one Codex rollout JSONL logs, in file order."""
    records = _codex_records(rollout)
    index = _codex_rollout_index(records)
    outputs = index.outputs
    calls: list[RetrievalCall] = []
    for record in records:
        payload = _codex_payload(record)
        if payload is None:
            continue
        completed = _codex_completed_mcp_item(payload)
        if completed is not None:
            if str(completed.get("id", "")) not in index.item_ids:
                calls.append(
                    _codex_completed_mcp_call(completed, timestamp=_text(record.get("timestamp")))
                )
            continue
        if payload.get("type") not in _CODEX_CALL_TYPES:
            continue
        # A hosted `web_search_call` carries neither `arguments` nor `input`,
        # and no `call_id` to pair an output against; its query sits under
        # `action`, which `_query_slice` reads through the shared `query` key.
        # `local_shell_call` also describes itself in `action`, so it records
        # its command here for the same reason a shell `function_call` does.
        params = _maybe_json(payload.get("arguments", payload.get("input", payload.get("action"))))
        # Membership, not the value — an empty output item is still a captured
        # result. A hosted `web_search_call` carries no `call_id` at all, so it
        # can never match and lands as `unobserved`, which is the truth about it.
        call_id = str(payload.get("call_id", ""))
        captured = call_id in outputs
        result = outputs.get(call_id)
        # A sibling `*_output` item carries no failure flag of its own, so a call
        # paired that way has only its text to be read by: the throttle predicate
        # can still classify it, but a generic failure lands as `ok`,
        # except where the engine's settled record of the same call says it
        # failed, which is the engine's word and not the text's.
        engine_error = call_id in index.failed_ids
        # An MCP item settles on itself rather than in a sibling, so where the
        # sibling lookup produced no result, the item's own is the pairing. A
        # sibling that carried anything at all — an empty string included — wins;
        # only a null one, which digests to nothing either way, defers.
        if result is None:
            inline = _codex_inline_result(payload)
            if inline is not None:
                field, result = inline
                captured, engine_error = True, engine_error or field == "error"
        text = _result_text(result) if result is not None else ""
        # The composed, redacted name the row will carry — the same string the
        # manifest-tool gate and the rollup's exclusion both key on.
        tool = _tool_name(_codex_tool(payload, offered))
        # Both halves, so a `function_call` that merely shares the name cannot
        # take the freeform path: code mode arrives as a custom tool call.
        is_code_mode = tool == _CODEX_CODE_MODE_TOOL and payload.get("type") == "custom_tool_call"
        timestamp = _text(record.get("timestamp"))
        calls.append(
            RetrievalCall(
                tool=tool,
                query=_query_slice(params),
                params_digest=_digest(params),
                timestamp=timestamp,
                result_digest=_digest(result),
                retrieved_doc_date=_doc_date(text) if result is not None else None,
                result_capture="captured" if captured else "unobserved",
                result_status=_result_status(
                    tool, text, captured=captured, engine_error=engine_error
                ),
                call_source="transcript_item",
            )
        )
        # The calls this freeform call made from inside itself, lifted into rows
        # of their own beside it — read past the legible query slice, out to the
        # redaction window, so a call sitting beyond the 500-character cut is
        # still counted.
        if is_code_mode:
            calls.extend(
                _code_mode_nested_calls(
                    _query_candidate(params), timestamp=timestamp, settled=index.settled_tools
                )
            )
    return calls


def _code_mode_nested_calls(
    source: str | None, *, timestamp: str | None, settled: frozenset[str] = frozenset()
) -> list[RetrievalCall]:
    """Tool calls made from inside code-mode source, as rows of their own.

    The freeform call keeps its own row — it is a real builtin invocation, and
    it is what carries the program and the combined output — and each call the
    program asked for gets a row beside it, in source order: a manifest one
    named in the composed ``mcp__<server>__<tool>`` spelling a direct item
    would carry, a builtin one under the name the code-mode surface exposes it
    as. Without the manifest rows a code-mode engine's manifest use is absent
    from every count that keys on that spelling — the offered-vs-called
    comparison and the per-engine MCP totals alike. Without the builtin rows
    everything such a cell reads through its shell is one captured wrapper row,
    and the log's capture rate reports a grader who saw all of it.

    **A lifted row is always ``unobserved``, and no result is read into it.**
    The freeform call returns one combined output for its whole program, and
    nothing in the transcript says which part of it — if any — belongs to a
    given call inside it. Two things defeat every rule that would split it. A
    single call *site* is not a single invocation: a site inside a loop runs as
    many times as the loop does, against one output. And the output holds
    whatever else the program did — a shell command, a file read — so reading
    it under a manifest tool's name would put builtin text through the throttle
    predicate that :func:`_result_status`'s tool gate exists to keep it out of,
    where prose about a rate limit is not this call being refused. Both would
    fire wrongly rather than merely miss, into a field decided once at parse
    time and never recomputed. So the lift makes the *call* visible and claims
    nothing about its answer: the manifest counts gain a code-mode engine, the
    capture rate stops overstating what the transcript held, and the throttle
    denominator, which needs a result, gains nothing.

    ``settled`` names the manifest tools the rollout holds a settled record
    for (:func:`_codex_completed_mcp_item`). Those records are that tool's
    calls, one per invocation and each with its own answer, so a call site
    naming such a tool is left unlifted: the site and the runs of it are one
    call, and only the records say how many times it ran and what came back. A
    manifest tool with no settled record keeps its lifted sites, so a call the
    engine recorded nothing for is still a row. Builtin sites and computed
    ones are lifted either way, since no record read here stands for them.
    """
    if not source:
        return []
    rows: list[RetrievalCall] = []
    # The same window the redactor reads, for the same reason: how much source
    # there is to scan is a size the agent chooses, so the scan takes a fixed
    # bite of it rather than however much was written. Both idioms are scanned
    # over that one window and their matches merged by position, so the rows
    # arrive in the order the program wrote its calls rather than grouped by
    # which pattern found them — the same transcript order every other row list
    # here carries. The window biases in one direction, like the schema's
    # 500-row cut: a longer program loses its tail calls, and since every row
    # they would have minted is unobserved, the log's capture rate reads *high*
    # for the same reason it reads honest at all.
    window = source[:_REDACT_WINDOW]
    matches = sorted(
        (
            *_CODE_MODE_CALL_RE.finditer(window),
            *_CODE_MODE_BUILTIN_RE.finditer(window),
            *_CODE_MODE_INDEX_RE.finditer(window),
        ),
        key=lambda match: match.start(),
    )
    for match in matches:
        args = _code_mode_arguments(source, match.end())
        tool = match.group(1)
        if match.re is _CODE_MODE_INDEX_RE:
            index = tool.strip()
            quoted = _CODE_MODE_QUOTED_NAME_RE.fullmatch(index)
            if quoted is not None:
                tool = quoted.group("name")
            elif _CODE_MODE_ANY_QUOTED_RE.fullmatch(index):
                # A fixed name that is neither a manifest spelling nor a known
                # builtin: the program's own object, or a tool no list here names.
                continue
            else:
                # The index expression leads the row's arguments, so the row
                # shows what the program computed its tool name from.
                tool, args = CODE_MODE_COMPUTED_TOOL, f"[{index}]({args or ''})"
        if tool in settled:
            continue
        rows.append(
            RetrievalCall(
                tool=_tool_name(tool),
                query=_query_slice(args),
                params_digest=_digest(args),
                # The parent call's stamp: the transcript times the freeform
                # call, and the invocations inside it share that one moment.
                timestamp=timestamp,
                result_capture="unobserved",
                result_status="unobserved",
                call_source="code_mode_source",
            )
        )
        if len(rows) >= RETRIEVAL_CALL_CAP:
            break
    return rows


def _code_mode_arguments(source: str, start: int) -> str | None:
    """The argument text of a nested call, from just past its opening paren.

    Balanced-paren scan, quote-aware so a parenthesis inside a string literal
    (a query is one, and a citation is full of them) does not close the call
    early. Bounded by :data:`_CODE_MODE_ARG_SCAN`: unbalanced or longer source
    yields the scanned slice rather than nothing, because the row's purpose is
    recording that the call happened and roughly what it asked.
    """
    depth = 1
    quote: str | None = None
    escaped = False
    end = min(len(source), start + _CODE_MODE_ARG_SCAN)
    for index in range(start, end):
        char = source[index]
        if escaped:
            escaped = False
            continue
        if char == "\\":
            # Honoured outside a quote too: the source may arrive JSON-encoded,
            # where every quote is backslashed and counting them as delimiters
            # would flip the parity for the rest of the scan.
            escaped = True
            continue
        if quote is not None:
            if char == quote:
                quote = None
            continue
        if char in "\"'`":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return source[start:index].strip() or None
    return source[start:end].strip() or None


def _codex_records(rollout: Path) -> list[dict[str, Any]]:
    """Every JSON object in a rollout JSONL, tolerant of a line that is not one."""
    try:
        lines = rollout.read_text().splitlines()
    except OSError:
        return []
    records: list[dict[str, Any]] = []
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def _codex_inline_result(payload: dict[str, Any]) -> tuple[str, Any] | None:
    """An MCP call item's own settled result as ``(field, value)``, else ``None``.

    The field name rides back with the value because ``error`` is the engine's
    own word that this call came back a failure — the Codex counterpart of a
    Claude ``tool_result``'s ``is_error`` — and the per-call condition marker
    reads it rather than guessing a failure out of the payload's prose.

    The Responses API settles an MCP call **on the call item** — the answer in
    its ``output``, the failure in its ``error``, and no ``*_output`` sibling
    emitted either way — so a walk that only pairs by ``call_id`` reads every
    such row as ``unobserved`` while the transcript held the result. An inline
    ``error`` counts as captured for the same reason a Claude ``is_error``
    result does: the transcript recorded what came back, and what came back was
    a failure. ``result`` is read after both because the rollout's own record of
    an MCP call may name the answer that way, and the two spellings cost one
    lookup to cover jointly. Only MCP shapes are read this way; every other call
    type pairs against its output item.

    A sibling output item still wins: this is consulted only where the pairing
    found none, or found one carrying ``null`` — which digests to nothing, so
    reading the item's own result in its place can add a captured result but
    never overwrite one.

    Presence is by value, not by key: an unsettled item carries these fields as
    ``null`` (or omits them), while an empty string is a real, captured, empty
    answer.
    """
    if payload.get("type") not in _CODEX_MCP_CALL_TYPES:
        return None
    for field in _CODEX_INLINE_RESULT_FIELDS:
        value = payload.get(field)
        if value is not None:
            return field, value
    return None


def _codex_tool(payload: dict[str, Any], offered: Sequence[str] = ()) -> Any:
    """A Codex call item's tool name, in the spelling the rollup normalizes.

    An MCP item names the server and the bare tool in two fields —
    ``server_label`` + ``name`` in the Responses spelling, ``server`` + ``tool``
    in the rollout's own — so the two are composed into the
    ``mcp__<server>__<tool>`` spelling the engines' MCP calls share.
    Uncomposed, ``search`` is indistinguishable from an engine builtin
    and :func:`~fedcourtsai.schemas.normalize_call` buckets it as one — the
    offered denominator loses the call and the MCP-gated result observability
    reads the engine as having no MCP calls at all.

    The server half flows into the name verbatim, which is what keeps the
    composition honest about an unknown server: a manifest's server ids are
    schema-constrained to lowercase, so anything else lands as the literal
    string the transcript carried rather than as a quietly normalized id.

    An item can also carry a manifest call under its bare tool name with no
    server field — a namespaced ``function_call``, whose server (where the
    engine records one at all) sits in a separate ``namespace`` field. Such a
    name is composed only where the cell's offered set says it is a manifest
    tool (:func:`_resolve_codex_bare_name`), whatever the item's type, because
    the committed rows that show the seam do not record which type they came
    from and the offered set is the authority either way.
    """
    name = payload.get("name") or payload.get("tool")
    server = payload.get("server_label") or payload.get("server")
    if name and server:
        return f"mcp__{server}__{name}"
    if name:
        resolved = _resolve_codex_bare_name(str(name), payload.get("namespace"), offered)
        if resolved is not None:
            return resolved
    return name or payload["type"]


def _resolve_codex_bare_name(name: str, namespace: Any, offered: Sequence[str]) -> str | None:
    """A bare ``function_call`` name as ``mcp__<server>__<tool>``, where the offered set says so.

    Codex hands a manifest tool to the model as a namespaced function, and its
    rollout records the call as a ``function_call`` whose ``name`` is the
    tool's own (``search``) — no ``mcp`` prefix and no server. Read as logged,
    every such row is a builtin to :func:`~fedcourtsai.schemas.normalize_call`,
    so the call never reaches the offered denominator, and the throttle
    predicate, which runs only behind that gate, never reads its result: a
    CourtListener 429 is minted ``ok``.

    The authority is the cell's own offered set, the ``<server>.<tool>``
    snapshot the log records as ``mcp_tools``, not a pattern on the name: a
    name is resolved only where a pinned server advertises exactly it. Where
    the item carries a non-empty ``namespace``, it alone decides: it resolves
    when it names an offered server advertising the name — matched after
    dropping an ``mcp__`` prefix and trailing underscores, since the spelling
    of the namespace is the engine's and not pinned here — and resolves
    nothing otherwise. Only where no namespace was recorded must the name
    belong to exactly one offered server. An offered set that is empty or
    ambiguous resolves nothing: the row keeps its bare name and stays a
    builtin, so the counts this feeds miss a call rather than invent one.

    The offered set is empty when ``record-retrieval`` could not resolve the
    actor's registry entry (its attribution fallback); every bare name then
    stays a builtin, and the log's own empty ``mcp_tools`` marks it.

    One residual is not closed: a codex builtin that shares a bare name with a
    manifest tool would be counted as the manifest call. No builtin the
    committed codex logs carry does.
    """
    servers = sorted(
        server
        for server, _, tool in (entry.partition(".") for entry in offered)
        if tool == name and server
    )
    if isinstance(namespace, str) and namespace:
        # A namespace the engine did record is the engine's word on the
        # server; one naming no offered server is not overridden by the
        # single-server fallback below, which would invent the attribution.
        wanted = namespace.removeprefix("mcp__").strip("_")
        return f"mcp__{wanted}__{name}" if wanted in servers else None
    if len(servers) == 1:
        return f"mcp__{servers[0]}__{name}"
    return None


def _maybe_json(params: Any) -> Any:
    """Decode a JSON-string params payload where the engine serialized it."""
    if isinstance(params, str):
        with suppress(json.JSONDecodeError):
            return json.loads(params)
    return params


def _codex_payload(record: dict[str, Any]) -> dict[str, Any] | None:
    """The response-item payload of a rollout record, wherever Codex nests it."""
    payload = record.get("payload")
    if isinstance(payload, dict):
        inner = payload.get("payload")
        return inner if isinstance(inner, dict) else payload
    return record if "type" in record else None


# --- Codex transcript shape distillation ---------------------------------
#
# The verification lever for the Codex parsing above. That parser reads the
# rollout against the Responses API's documented item shapes plus the
# rollout's own spellings, and a shape it does not recognize costs a whole
# engine's retrieval rows silently — the log records "no calls", which is
# indistinguishable from a cell that retrieved nothing. Distilling a real
# transcript's item shapes says which of the two a zero row-count is.
#
# Shape-only, by construction: a rollout carries retrieved documents and tool
# arguments verbatim, so the distillation must never be able to republish
# them. Every emitted string is either a JSON type name or an
# identifier-shaped token (:data:`_SHAPE_IDENTIFIER`) read from a *key* or a
# type discriminator; every *value* is replaced by its type name.
_SHAPE_DEPTH = 2
_SHAPE_KEY_CAP = 40
_SHAPE_VARIANT_CAP = 3
# How many distinct shapes are retained. A transcript is agent-influenced
# input: an item stream whose keys vary per record has as many distinct shapes
# as records, so an uncapped distillation is an unbounded artifact an agent
# chooses the size of. Past the cap the counting continues and the shapes stop,
# and the output says so (``truncated``) rather than reading as a complete
# census of a stream it stopped following.
_SHAPE_COUNT_CAP = 500
# What an emitted key or type discriminator may look like: a field
# identifier's own shape and nothing wider. Values never reach the output at
# all, so an object keyed by *data* rather than by schema is the single path by
# which transcript content could — and the screen bounds that path rather than
# closing it. It refuses what does not fit an identifier: anything spaced or
# punctuated, a URL or document path, a citation, a sentence, anything past 64
# characters. It admits what does: **a bare slug (`roe-v-wade`) and a dotted
# phrase are identifier-shaped and pass verbatim.** So the honest claim is that
# no *value* is ever emitted and a data-keyed object can still export an
# identifier-shaped fragment of up to 64 characters — bounded further by the
# per-object key cap, the shape cap, and a walk that stops at the item
# envelope, where the keys are the CLI's own. Read the artifact knowing that;
# do not read it as proof that no retrieved token ever appears.
_SHAPE_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,63}")
_SHAPE_NON_IDENTIFIER = "<non-identifier>"


# In order: ``bool`` precedes ``int`` because it is a subclass of one.
_JSON_TYPE_NAMES: tuple[tuple[type | tuple[type, ...], str], ...] = (
    (bool, "bool"),
    ((int, float), "number"),
    (str, "string"),
    (dict, "object"),
    (list, "array"),
)


def _json_type_name(value: Any) -> str:
    """The JSON type name of ``value`` — the only thing a value contributes."""
    if value is None:
        return "null"
    for kinds, name in _JSON_TYPE_NAMES:
        if isinstance(value, kinds):
            return name
    return "unknown"


def _shape_token(value: Any) -> str:
    """A key name or type discriminator, screened to identifier shape.

    ``fullmatch``, not ``match``: a trailing newline sits outside ``$``, so a
    key carrying one — a line of text ending where an identifier would — would
    otherwise pass the screen with the newline still on it.
    """
    text = value if isinstance(value, str) else str(value)
    return text if _SHAPE_IDENTIFIER.fullmatch(text) else _SHAPE_NON_IDENTIFIER


def _shape(value: Any, depth: int) -> Any:
    """``value`` with every leaf replaced by its JSON type name.

    Recurses ``depth`` levels into objects, keeping their keys (screened and
    capped); below that, and for every scalar, only the type name survives. An
    array spends no level of its own — it is a container, not a nesting step,
    and the shape that matters is its elements' — so its distinct element
    shapes (capped) are read at the array's own depth.
    """
    if depth <= 0:
        return _json_type_name(value)
    if isinstance(value, dict):
        keys = sorted(_shape_token(key) for key in value)[:_SHAPE_KEY_CAP]
        by_token = {_shape_token(key): item for key, item in value.items()}
        return {key: _shape(by_token[key], depth - 1) for key in keys}
    if isinstance(value, list):
        variants: list[Any] = []
        for item in value:
            shape = _shape(item, depth)
            if shape not in variants:
                variants.append(shape)
            if len(variants) >= _SHAPE_VARIANT_CAP:
                break
        return variants
    return _json_type_name(value)


def distill_codex_shapes(sessions_dir: Path) -> dict[str, Any]:
    """Distinct item shapes across every Codex rollout under ``sessions_dir``.

    Every rollout in the tree, not the cell's sessions alone
    (:func:`parse_codex_retrieval`'s input): the question a distillation
    answers is which shapes an engine emits at all, and a session that logged
    the interesting item is as good evidence as the last one written.

    Returns a JSON-ready mapping: the file and record totals, then one entry
    per distinct shape — the record envelope's type and keys, the payload's
    own type, and the payload's :func:`_shape` — with the number of records
    that carried it, most frequent first. At most :data:`_SHAPE_COUNT_CAP`
    shapes are retained; past that ``truncated`` is true and
    ``shapes_dropped`` counts the records whose shape was new when the cap was
    already full, so a bounded artifact never passes as a complete census.
    Tolerant like the parsers: a missing
    directory or an unreadable rollout yields an empty distillation, never an
    exception, because this is instrumentation.
    """
    rollouts = sorted(sessions_dir.rglob("*.jsonl")) if sessions_dir.is_dir() else []
    counts: dict[str, int] = {}
    entries: dict[str, dict[str, Any]] = {}
    records = 0
    dropped = 0
    for rollout in rollouts:
        for record in _codex_records(rollout):
            records += 1
            payload = _codex_payload(record)
            entry = {
                "record_type": _shape_token(record["type"]) if "type" in record else None,
                "record_keys": sorted(_shape_token(key) for key in record)[:_SHAPE_KEY_CAP],
                "payload_type": (
                    _shape_token(payload["type"])
                    if payload is not None and "type" in payload
                    else None
                ),
                "payload_shape": None if payload is None else _shape(payload, _SHAPE_DEPTH),
            }
            key = json.dumps(entry, sort_keys=True)
            if key not in entries and len(entries) >= _SHAPE_COUNT_CAP:
                dropped += 1
                continue
            entries.setdefault(key, entry)
            counts[key] = counts.get(key, 0) + 1
    ordered = sorted(counts, key=lambda key: (-counts[key], key))
    return {
        "files": len(rollouts),
        "records": records,
        "truncated": dropped > 0,
        "shapes_dropped": dropped,
        "shapes": [{"count": counts[key], **entries[key]} for key in ordered],
    }


# --- Gemini client-error report distillation ------------------------------
#
# gemini-cli writes a report file to the system temp dir when a model call
# fails for good: the error, and as its context the request that was refused —
# the whole conversation, which is the cell's prompt, its record text and
# whatever it retrieved. The runner is thrown away with the file, so a client
# error (an HTTP 400) the API explains only as "invalid argument" cannot be
# read afterwards against the request that drew it.
#
# The report itself never leaves the runner, for the reason a Codex rollout
# does not: a cell artifact is downloadable for its retention window, and the
# report republishes documents verbatim. What is kept is the request's
# *structure*, which is what a client error is about — the order of the turns,
# what kind each part is, how large each is, which call a response answers —
# under the same rule as the Codex distillation above: no value crosses, every
# emitted string is a JSON type name, an identifier-shaped token (read from a
# key, a role, a function name, a report's file name, or a telemetry record's
# model and error type), a timestamp, or a member of a closed vocabulary.
_GEMINI_REPORT_GLOB = "gemini-client-error-*.json"
_GEMINI_REPORT_NAME = re.compile(
    r"gemini-client-error-(?P<kind>.+)-(?P<stamp>\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}-\d{3}Z)\.json",
    re.ASCII,
)
# How many reports are read, newest first: one is written per failed model
# call, so a step's attempts leave a handful. All are counted.
_GEMINI_REPORT_CAP = 5
# A report larger than this is counted and not parsed. The request of the
# longest cell observed is a few megabytes; the bound keeps a planted file from
# choosing how much the step reads into memory.
_GEMINI_REPORT_MAX_BYTES = 64 * 1024 * 1024
# The turns kept per report are its last ones — a refused request is refused
# for how it ends far more often than for how it began — and the parts kept per
# turn its first. Totals are counted over all of them.
_GEMINI_TURN_CAP = 200
_GEMINI_PART_CAP = 20
_GEMINI_API_ERROR_CAP = 20
# A call's duration past a day is not one; the bound keeps the field a
# duration rather than a number of the log's choosing.
_GEMINI_DURATION_MAX_MS = 24 * 60 * 60 * 1000
# The API's status vocabulary (google.rpc.Code). An error message is free text
# the API composes, and it can quote the request, so nothing of it is kept but
# its length, the HTTP client/server codes it names and the members of this
# closed set it names. The message itself is already in the job log.
_GEMINI_STATUS_NAMES = frozenset(
    {
        "ABORTED",
        "ALREADY_EXISTS",
        "CANCELLED",
        "DATA_LOSS",
        "DEADLINE_EXCEEDED",
        "FAILED_PRECONDITION",
        "INTERNAL",
        "INVALID_ARGUMENT",
        "NOT_FOUND",
        "OUT_OF_RANGE",
        "PERMISSION_DENIED",
        "RESOURCE_EXHAUSTED",
        "UNAUTHENTICATED",
        "UNAVAILABLE",
        "UNIMPLEMENTED",
        "UNKNOWN",
    }
)
_GEMINI_STATUS_WORD = re.compile(r"[A-Z][A-Z_]{3,24}")
# An HTTP code is read only where the message labels it as one (the API's
# `"code": 400`, the SDK's `status: 400` and `[400 Bad Request]`), so a count
# or an index the message happens to quote is not reported as a status.
_GEMINI_HTTP_CODE = re.compile(
    r"(?:\"code\"\s*:\s*|status:?\s+|(?<![A-Za-z0-9_\]])\[)([1-5][0-9]{2})(?![0-9.])", re.IGNORECASE
)
_GEMINI_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z", re.ASCII)
# The telemetry log sits in the workspace, which the engine writes, so it is
# read under the report reader's guards and a size bound of its own.
_GEMINI_TELEMETRY_MAX_BYTES = 256 * 1024 * 1024
# The whole distillation's size bound. Every list above is capped, and the
# caps multiply: a request shaped for it could still fill hundreds of
# megabytes with key names. Past this the kept turns are halved, oldest
# first, until the output fits, and the output says so (``truncated``).
_GEMINI_OUTPUT_MAX_BYTES = 1024 * 1024
_GEMINI_PART_KEY_CAP = 12
_GEMINI_REDACTED_TOKEN = "<redacted>"


def _report_stamp(name: str) -> str:
    """The timestamp a report's file name ends on, or ``""`` where it has none."""
    named = _GEMINI_REPORT_NAME.fullmatch(name)
    return named["stamp"] if named else ""


def _read_plain_file(path: Path, max_bytes: int) -> tuple[int, bytes | None] | None:
    """A file's size and bytes, read only where it is a plain file in place.

    ``None`` for a symlink (refused at open, ``O_NOFOLLOW``) and for anything
    but a regular file (a FIFO or a device would otherwise hold the step);
    the size with no bytes for a file past ``max_bytes``.
    """
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            return None
        if info.st_size > max_bytes:
            return info.st_size, None
        try:
            return info.st_size, handle.read(max_bytes + 1)
        except OSError:
            return info.st_size, None


def _read_report_file(path: Path) -> tuple[int, Any] | None:
    """A report's size and parsed JSON, or ``None`` where it is not a plain file.

    The temp dir is writable by the engine, which runs as the step's own uid,
    so a name matching the report pattern proves nothing about what is behind
    it. A symlink is refused at open (``O_NOFOLLOW``) and anything but a regular
    file after it, so the distiller reads only bytes that are in the temp dir.
    An oversized or unparseable report keeps its size and yields no document.
    """
    read = _read_plain_file(path, _GEMINI_REPORT_MAX_BYTES)
    if read is None or read[1] is None:
        return None if read is None else (read[0], None)
    try:
        return read[0], json.loads(read[1])
    except (ValueError, RecursionError):
        return read[0], None


def _json_size(value: Any) -> int:
    """How many characters ``value`` takes as compact JSON — a size, not content."""
    try:
        return len(json.dumps(value, separators=(",", ":"), ensure_ascii=False))
    except (TypeError, ValueError, RecursionError):
        return 0


def _gemini_part_shape(part: Any) -> dict[str, Any]:
    """One request part as its kind and size: keys, never what they hold.

    A text part contributes its length; a function call or response its
    function's name (identifier-screened) and the size of its payload; any
    other field its JSON type name alone.
    """
    if not isinstance(part, dict):
        return {"type": _json_type_name(part)}
    shape: dict[str, Any] = {}
    for raw_key, value in list(part.items())[:_GEMINI_PART_KEY_CAP]:
        key = _shape_token(raw_key)
        if raw_key == "text" and isinstance(value, str):
            shape[key] = {"chars": len(value)}
        elif raw_key in ("functionCall", "functionResponse") and isinstance(value, dict):
            entry: dict[str, Any] = {
                "keys": sorted(_shape_token(k) for k in value)[:_GEMINI_PART_KEY_CAP]
            }
            if "name" in value:
                entry["name"] = _shape_token(value["name"])
            if "id" in value:
                entry["has_id"] = bool(value["id"])
            if isinstance(value.get("name"), str):
                entry["name_chars"] = len(value["name"])
            payload_key = "args" if raw_key == "functionCall" else "response"
            if payload_key in value:
                entry[f"{payload_key}_type"] = _json_type_name(value[payload_key])
                entry[f"{payload_key}_chars"] = _json_size(value[payload_key])
            shape[key] = entry
        elif isinstance(value, str):
            shape[key] = {"type": "string", "chars": len(value)}
        elif isinstance(value, dict):
            # Inline or referenced media and the like: which fields it has.
            shape[key] = {
                "type": "object",
                "keys": sorted(_shape_token(k) for k in value)[:_GEMINI_PART_KEY_CAP],
            }
        else:
            shape[key] = {"type": _json_type_name(value)}
    return shape


def _gemini_turns(contents: list[Any]) -> dict[str, Any]:
    """The turn sequence of a request: roles and part shapes, last turns kept."""
    kept = contents[-_GEMINI_TURN_CAP:]
    offset = len(contents) - len(kept)
    turns: list[dict[str, Any]] = []
    for index, content in enumerate(kept, start=offset):
        if not isinstance(content, dict):
            turns.append({"index": index, "type": _json_type_name(content)})
            continue
        parts = content.get("parts")
        turn: dict[str, Any] = {
            "index": index,
            "role": _shape_token(content["role"]) if content.get("role") is not None else None,
            "keys": sorted(_shape_token(key) for key in content)[:_GEMINI_PART_KEY_CAP],
        }
        if isinstance(parts, list):
            turn["part_count"] = len(parts)
            turn["parts"] = [_gemini_part_shape(part) for part in parts[:_GEMINI_PART_CAP]]
        else:
            turn["parts_type"] = _json_type_name(parts)
        turns.append(turn)
    return {
        "turn_count": len(contents),
        "turns_dropped": offset,
        "request_chars": _json_size(contents),
        "turns": turns,
    }


def _gemini_error_shape(error: Any) -> dict[str, Any]:
    """What a report's error says, held to a closed vocabulary."""
    message = error.get("message") if isinstance(error, dict) else None
    has_stack = isinstance(error, dict) and isinstance(error.get("stack"), str)
    if not isinstance(message, str):
        return {"message_chars": None, "http_codes": [], "status_names": [], "has_stack": has_stack}
    window = message[:_REDACT_WINDOW]
    return {
        "message_chars": len(message),
        "http_codes": sorted({int(code) for code in _GEMINI_HTTP_CODE.findall(window)})[:5],
        "status_names": sorted(
            {word for word in _GEMINI_STATUS_WORD.findall(window) if word in _GEMINI_STATUS_NAMES}
        ),
        "has_stack": has_stack,
    }


def _gemini_report_shape(name: str, size: int, document: Any) -> dict[str, Any]:
    """One report's distillation: where it was raised, its error, its request."""
    named = _GEMINI_REPORT_NAME.fullmatch(name)
    entry: dict[str, Any] = {
        "raised_in": _shape_token(named["kind"]) if named else None,
        "bytes": size,
        "document_type": _json_type_name(document) if document is not None else None,
    }
    if not isinstance(document, dict):
        return entry
    entry["error"] = _gemini_error_shape(document.get("error"))
    context = document.get("context")
    # The context is the conversation itself where the turn loop raised the
    # report, and an object naming it (`requestContents`) where a one-shot
    # generation did.
    contents = context.get("requestContents") if isinstance(context, dict) else context
    entry["context_type"] = _json_type_name(context)
    if isinstance(context, dict):
        entry["context_shape"] = _shape(context, _SHAPE_DEPTH)
    if isinstance(contents, list):
        entry["request"] = _gemini_turns(contents)
    return entry


def _gemini_api_errors(telemetry_file: Path | None) -> tuple[int, list[dict[str, Any]]]:
    """The telemetry log's ``api_error`` records: when, which model, which status.

    The fallback account where no report was written. The record's error text
    is left where it is for the reason a report's is; the fields kept are the
    CLI's own enumerations and numbers.
    """
    if telemetry_file is None:
        return 0, []
    read = _read_plain_file(telemetry_file, _GEMINI_TELEMETRY_MAX_BYTES)
    if read is None or read[1] is None:
        return 0, []
    seen: set[str] = set()
    errors: list[dict[str, Any]] = []
    stack: list[Any] = [_decode_json_objects(read[1].decode("utf-8", errors="replace"))]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(node)
            continue
        if not isinstance(node, dict):
            continue
        attrs = {**node, **_gemini_attrs(node)}
        if not str(attrs.get("event.name") or "").endswith("api_error"):
            stack.extend(node.values())
            continue
        timestamp = attrs.get("event.timestamp")
        status = attrs.get("status_code")
        if isinstance(status, str) and status.isascii() and status.isdigit() and len(status) == 3:
            status = int(status)
        elif isinstance(status, bool):
            status = None
        duration = attrs.get("duration_ms")
        entry = {
            "timestamp": (
                timestamp
                if isinstance(timestamp, str) and _GEMINI_TIMESTAMP.fullmatch(timestamp)
                else None
            ),
            "model": _shape_token(attrs["model"]) if "model" in attrs else None,
            "status_code": status if isinstance(status, int) and 100 <= status <= 599 else None,
            "error_type": _shape_token(attrs["error.type"]) if "error.type" in attrs else None,
            "duration_ms": (
                int(duration)
                if isinstance(duration, (int, float))
                and not isinstance(duration, bool)
                and 0 <= duration < _GEMINI_DURATION_MAX_MS
                else None
            ),
            "message_chars": (
                len(attrs["error.message"]) if isinstance(attrs.get("error.message"), str) else None
            ),
        }
        # The CLI logs one failed call under more than one record (its own
        # event and a semantic-convention twin); identical rows are one error.
        key = json.dumps(entry, sort_keys=True)
        if key not in seen:
            seen.add(key)
            errors.append(entry)
    errors.sort(key=lambda entry: entry["timestamp"] or "")
    return len(errors), errors[-_GEMINI_API_ERROR_CAP:]


def distill_gemini_error_reports(report_dir: Path, telemetry_file: Path | None) -> dict[str, Any]:
    """The shape of every gemini-cli client-error report under ``report_dir``.

    Reads the report files directly in ``report_dir`` (the CLI's temp dir; not
    its subdirectories), newest first up to :data:`_GEMINI_REPORT_CAP`, and the
    ``api_error`` records of ``telemetry_file`` where one is named. Returns a
    JSON-ready mapping: how many reports were found and read, one entry per
    report read — the call site its file name carries, its size, its error
    held to HTTP codes and the API's status names, and the refused request as
    a turn sequence of roles, part kinds and sizes — and the telemetry errors.

    No **value** of a report crosses into the output: not the request's text,
    not a function call's arguments or a response's payload, not the error
    message. The residual is the Codex distillation's, stated the same way: a
    key, a role, a function name, the call site in a report's file name and a
    telemetry record's model and error type are emitted verbatim where they
    are identifier-shaped, so a request, or an engine that writes its own temp
    dir and telemetry log, can export fragments of up to 64 characters through
    those fields; one the credential redactor would touch is replaced whole.
    Numbers are sizes the distiller measured, or a status code and a duration
    held to their ranges. Every list is capped and the whole output is held to
    :data:`_GEMINI_OUTPUT_MAX_BYTES` (``truncated`` says when turns were
    dropped for it), so a report cannot choose the artifact's size. Both
    inputs are read only as plain files in place, never through a link.
    Tolerant like the capture steps beside it: a missing directory, an
    unreadable or malformed report and a missing telemetry log distill to
    what could be read, never an exception.
    """
    found: list[Path] = []
    if report_dir.is_dir():
        for path in report_dir.glob(_GEMINI_REPORT_GLOB):
            try:
                info = path.lstat()
            except OSError:
                continue
            if stat.S_ISREG(info.st_mode):
                found.append(path)
    # Newest first by the stamp the CLI puts at the end of the name, which
    # sorts as text; a name without one sorts last.
    found.sort(key=lambda path: (_report_stamp(path.name), path.name), reverse=True)
    reports: list[dict[str, Any]] = []
    for path in found[:_GEMINI_REPORT_CAP]:
        read = _read_report_file(path)
        if read is not None:
            reports.append(_gemini_report_shape(path.name, read[0], read[1]))
    api_error_count, api_errors = _gemini_api_errors(telemetry_file)
    distillation: dict[str, Any] = _screen_tokens(
        {
            "reports_found": len(found),
            "reports": reports,
            "api_errors_found": api_error_count,
            "api_errors": api_errors,
            "truncated": False,
        }
    )
    while _json_size(distillation) > _GEMINI_OUTPUT_MAX_BYTES:
        distillation["truncated"] = True
        requests = [
            r["request"] for r in distillation["reports"] if r.get("request", {}).get("turns")
        ]
        if requests:
            for request in requests:
                drop = (len(request["turns"]) + 1) // 2
                request["turns"] = request["turns"][drop:]
                request["turns_dropped"] += drop
        elif any("context_shape" in report for report in distillation["reports"]):
            for report in distillation["reports"]:
                report.pop("context_shape", None)
        else:
            break
    return distillation


def _screen_tokens(value: Any) -> Any:
    """``value`` with every credential-shaped string, key or leaf, replaced.

    An identifier-shaped token can be shaped like a key (an API key is
    identifier characters and under 64 of them), and the engine that could
    plant one in a report holds its own during the turn. Every string the
    distillation would emit goes through the harness's credential redactor,
    and one it would touch is replaced whole.
    """
    if isinstance(value, str):
        return value if redact_credentials(value) == value else _GEMINI_REDACTED_TOKEN
    if isinstance(value, list):
        return [_screen_tokens(item) for item in value]
    if isinstance(value, dict):
        return {_screen_tokens(key): _screen_tokens(item) for key, item in value.items()}
    return value


def parse_gemini_retrieval(telemetry_file: Path) -> list[RetrievalCall]:
    """Tool calls from a Gemini CLI OpenTelemetry ``telemetry.log``.

    Each ``gemini_cli.tool_call`` **log record** carries the invocation's
    ``function_name`` / ``function_args`` and its outcome, but the local
    exporter logs no result payload, so result digests stay ``None`` for this
    engine and every row is ``outcome_only`` (:func:`_gemini_outcome`).

    The CLI points its span, log, **and metric** exporters at the same
    ``outfile``, so the file interleaves log records with metric data points —
    and ``logToolCall`` records a tool-call *metric* whose attributes carry
    ``function_name`` but no args, no ``event.name``, and no timestamp. Those
    points are re-exported **cumulatively every 10s** for the whole session, so
    admitting them (this once accepted any node with a ``function_name`` and no
    event name) both drowned the log — ~90% of rows, one per distinct tool per
    flush — and, because a null timestamp sorts first, pushed real calls past
    ``RETRIEVAL_CALL_CAP``. Requiring the tool-call event name keeps only the log
    records; a real one always carries it.
    """
    calls: list[RetrievalCall] = []
    stack: list[Any] = [_load_json_objects(telemetry_file)]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(node)
            continue
        if not isinstance(node, dict):
            continue
        attrs = _gemini_attrs(node)
        name = attrs.get("function_name") or node.get("function_name")
        event_name = str(attrs.get("event.name") or node.get("event.name") or "")
        if name and event_name.endswith("tool_call"):
            params = _maybe_json(attrs.get("function_args") or node.get("function_args"))
            timestamp = attrs.get("event.timestamp") or node.get("event.timestamp")
            tool = _tool_name(name)
            calls.append(
                RetrievalCall(
                    tool=tool,
                    query=_query_slice(params),
                    params_digest=_digest(params),
                    timestamp=_text(timestamp),
                    # The local exporter logs how the call ended and nothing of
                    # what came back: no digest and no document date can be
                    # read, and the capture marker says so.
                    result_capture="outcome_only",
                    result_status=_gemini_outcome(tool, {**node, **attrs}),
                    call_source="transcript_item",
                )
            )
            continue
        stack.extend(node.values())
    # The stack walk visits nested containers in reverse; restore log order by
    # timestamp where present (stable for ties/absent stamps).
    calls.sort(key=lambda call: call.timestamp or "")
    return calls[:RETRIEVAL_CALL_CAP]


# Where a Gemini MCP tool error's own text begins. The CLI wraps a server's
# `isError` result as `MCP tool '<name>' reported tool error for function call:
# <the call, arguments and all> with response: <the server's parts>`, and the
# arguments are agent-authored: a search for "rate limit exceeded" that failed
# for any other reason would otherwise read as a throttle.
_GEMINI_MCP_RESPONSE_MARK = " with response: "


def _gemini_outcome(tool: str, attrs: dict[str, Any]) -> RetrievalResultStatus:
    """A Gemini tool call's condition, read from the outcome its log record carries.

    Gemini CLI 0.49 logs, on each ``gemini_cli.tool_call`` record, ``success``
    (the call reached the CLI's success state; a cancelled or rejected call and a
    failed one are both false), a failed call's message under ``error`` /
    ``error.message``, and — with prompt logging on, as the cell workflows set it
    — the tool's own ``metadata``, where a shell command that exited non-zero
    leaves ``isError``. Those are flags the engine set, not text a payload can
    forge, so they decide ``error`` exactly as a Claude ``is_error`` does.

    The throttle predicate reads the error message, gated on the manifest tool
    as everywhere else, and only its server-written tail where the CLI's MCP
    wrapper quotes the call's arguments ahead of it
    (:data:`_GEMINI_MCP_RESPONSE_MARK`). A record carrying no ``success`` at all
    (a CLI that stopped logging it) is ``ok`` — the residual, which claims
    nothing about success — rather than a guess either way.
    """
    message = str(attrs.get("error.message") or attrs.get("error") or "")
    failed = not _truthy(attrs.get("success"), default=True) or bool(message)
    metadata = _otel_kvlist(_maybe_json(attrs.get("metadata")))
    if isinstance(metadata, dict) and _truthy(metadata.get("isError"), default=False):
        failed = True
    if not failed:
        return "ok"
    _, marked, tail = message.rpartition(_GEMINI_MCP_RESPONSE_MARK)
    return _result_status(tool, tail if marked else message, captured=True, engine_error=True)


def _otel_kvlist(value: Any) -> Any:
    """A map attribute as a plain dict, whether logged plain or in OTLP's typed form.

    OTLP spells a map ``{"kvlistValue": {"values": [{"key": k, "value": {...}}]}}``
    with each value typed again; an exporter that writes attributes plain leaves
    the map as it was. Anything else is returned unchanged.
    """
    if not isinstance(value, dict) or "kvlistValue" not in value:
        return value
    kvlist = value["kvlistValue"]
    entries = kvlist.get("values") if isinstance(kvlist, dict) else None
    if not isinstance(entries, list):
        return {}
    return {
        str(entry.get("key")): _otel_value(entry.get("value"))
        for entry in entries
        if isinstance(entry, dict) and "key" in entry
    }


def _truthy(value: Any, *, default: bool) -> bool:
    """A logged boolean in any of the spellings an OTLP exporter leaves it in."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in {"true", "false"}:
        return value.strip().lower() == "true"
    return default


# --- Engine-log shape check ------------------------------------------------
#
# The parsers above are tolerant by design — an unrecognized log yields no rows
# and a cell must never fail on instrumentation — and that tolerance is exactly
# what lets a format change pass unseen: an action or CLI bump that moves the
# transcript's shape leaves every cell recording "no calls" and no usage, a gap
# that reads like a quiet cell rather than a broken parse. This is the
# opposite posture, for a caller that *wants* to fail: does the log still have
# the structure the usage and tool-call parsers navigate? It is called by
# ``record-retrieval --strict`` and never on a cell's own capture.
#
# Two kinds of finding, and only the first can fire on a log with no tool
# calls. **Structural**: the log decodes, its records are objects, and the
# path each parser walks — claude's assistant content blocks and terminal
# ``result`` usage, codex's ``response_item`` envelope (the record type call
# items arrive in; the parser reads payloads under any envelope, so this one
# is a proxy for a familiar rollout rather than the walk itself) and
# ``total_token_usage``,
# gemini's token-bearing ``api_response`` records — is present at least once.
# **Tool-shaped but unread**: a call-like item whose type the tool-call parser
# does not take, so its rows would be dropped. That screen needs a tool call to
# see one, so a no-tool probe exercises only the structural half.
#
# Every finding names types through :func:`_shape_token` and counts, never a
# value, because the log carries whatever the agent and its tools wrote.

# The claude content-block types the tool-call parser reads.
_CLAUDE_TOOL_BLOCK_TYPES = ("tool_use", "tool_result")


def engine_log_shape_problems(
    *,
    claude_execution_file: Path | None = None,
    codex_sessions_dir: Path | None = None,
    gemini_telemetry_file: Path | None = None,
) -> list[str]:
    """What, if anything, keeps the capture parsers from reading this engine log.

    Takes the same single source ``record-retrieval`` does, first named wins,
    and returns human-readable findings — empty when the log is in the shape
    both the usage and the tool-call parsers read. Naming no source at all is
    itself a finding: a strict caller with nothing to check has checked nothing.
    """
    if claude_execution_file is not None:
        return _claude_shape_problems(claude_execution_file)
    if codex_sessions_dir is not None:
        return _codex_shape_problems(codex_sessions_dir)
    if gemini_telemetry_file is not None:
        return _gemini_shape_problems(gemini_telemetry_file)
    return ["no engine log was named, so there is no shape to check"]


def _sorted_tokens(values: set[str]) -> str:
    return ", ".join(sorted(values))


def _claude_shape_problems(execution_file: Path) -> list[str]:
    doc = _load_json(execution_file)
    if not isinstance(doc, list | dict):
        return [
            "the claude execution file is absent, unparseable, or neither a JSON array "
            "nor an object"
        ]
    events: list[Any] = doc if isinstance(doc, list) else [doc]
    problems: list[str] = []
    untyped = sum(
        1
        for event in events
        if not isinstance(event, dict) or not isinstance(event.get("type"), str)
    )
    if untyped:
        problems.append(f"{untyped} claude event(s) are not objects carrying a string `type`")
    walkable, flat = _claude_assistant_content_counts(events)
    unread = _claude_unread_block_types(events)
    if flat:
        problems.append(f"{flat} claude assistant event(s) carry no content-block list")
    if not walkable:
        problems.append(
            "no claude assistant event carries a content-block list, so the tool-call "
            "walk finds nothing to read"
        )
    if unread:
        problems.append(
            f"claude content block type(s) the tool-call parser does not read: "
            f"{_sorted_tokens(unread)}"
        )
    if not any(
        isinstance(event, dict)
        and event.get("type") == "result"
        and isinstance(event.get("usage"), dict)
        for event in events
    ):
        problems.append(
            "no claude `result` event carries `usage`, so the usage parser falls back "
            "to a non-cumulative block"
        )
    return problems


def _claude_assistant_content_counts(events: list[Any]) -> tuple[int, int]:
    """How many assistant events carry a content-block list, and how many do not."""
    walkable = flat = 0
    for event in events:
        if not isinstance(event, dict) or event.get("type") != "assistant":
            continue
        message = event.get("message")
        content = message.get("content") if isinstance(message, dict) else event.get("content")
        if isinstance(content, list):
            walkable += 1
        else:
            flat += 1
    return walkable, flat


def _claude_unread_block_types(events: list[Any]) -> set[str]:
    """Tool-shaped content block types the tool-call parser does not take."""
    unread: set[str] = set()
    for event in events:
        for block in _message_blocks(event):
            kind = block.get("type")
            if not isinstance(kind, str):
                unread.add("<untyped>")
            elif "tool" in kind and kind not in _CLAUDE_TOOL_BLOCK_TYPES:
                unread.add(_shape_token(kind))
    return unread


def _codex_shape_problems(sessions_dir: Path) -> list[str]:
    # The parent session's rollout: the one the cell's own turns are in.
    rollout = next(iter(codex_cell_rollouts(sessions_dir)), None)
    if rollout is None:
        return ["no codex rollout-*.jsonl under the sessions directory"]
    undecodable = _undecodable_line_count(rollout)
    if undecodable is None:
        return ["the cell's codex rollout is unreadable"]
    problems: list[str] = []
    if undecodable:
        problems.append(f"{undecodable} codex rollout line(s) are not JSON objects")
    records = _codex_records(rollout)
    unresolved = 0
    response_items = 0
    unread: set[str] = set()
    for record in records:
        payload = _codex_payload(record)
        if payload is None:
            unresolved += 1
            continue
        if record.get("type") == "response_item":
            response_items += 1
        kind = payload.get("type")
        if isinstance(kind, str) and kind.endswith("_call") and kind not in _CODEX_CALL_TYPES:
            unread.add(_shape_token(kind))
    if unresolved:
        problems.append(f"{unresolved} codex record(s) carry neither a payload nor a type")
    if not response_items:
        problems.append(
            "no codex `response_item` record, the envelope call items arrive in — "
            "the rollout no longer looks like the one the tool-call parser was built on"
        )
    if unread:
        problems.append(
            f"codex call item type(s) the tool-call parser does not read: {_sorted_tokens(unread)}"
        )
    if _last_codex_token_usage(rollout) is None:
        problems.append("no codex record carries `total_token_usage`")
    return problems


def _undecodable_line_count(rollout: Path) -> int | None:
    """Non-empty rollout lines that are not JSON objects; ``None`` if unreadable.

    :func:`_codex_records` skips these silently, which is right for a cell and
    is the thing a strict check has to count.
    """
    try:
        lines = [line.strip() for line in rollout.read_text().splitlines() if line.strip()]
    except OSError:
        return None
    count = 0
    for line in lines:
        try:
            decoded = json.loads(line)
        except json.JSONDecodeError:
            count += 1
            continue
        if not isinstance(decoded, dict):
            count += 1
    return count


def _gemini_shape_problems(telemetry_file: Path) -> list[str]:
    try:
        text = telemetry_file.read_text().strip()
    except OSError:
        return ["the gemini telemetry log is absent or unreadable"]
    objects = _load_json_objects(telemetry_file)
    if not text or not objects:
        return ["the gemini telemetry log is empty or carries no JSON record"]
    problems: list[str] = []
    if not _decodes_whole(text):
        problems.append(
            "the gemini telemetry log stops decoding part-way, so every record past "
            "that point is invisible to both parsers"
        )
    if not _find_gemini_token_events(objects):
        problems.append("no gemini record carries token counts (`api_response` attributes)")
    unread: set[str] = set()
    stack: list[Any] = [objects]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(node)
            continue
        if not isinstance(node, dict):
            continue
        attrs = _gemini_attrs(node)
        name = attrs.get("function_name") or node.get("function_name")
        event_name = str(attrs.get("event.name") or node.get("event.name") or "")
        if name and event_name:
            # A recognized call is a leaf, exactly as the parser treats it: its
            # arguments are the agent's, so walking into them would let an
            # agent-chosen key pair raise a finding and name it.
            if not event_name.endswith("tool_call"):
                unread.add(_shape_token(event_name))
            continue
        stack.extend(node.values())
    if unread:
        problems.append(
            "gemini event(s) naming a function under an event name the tool-call parser "
            f"does not read: {_sorted_tokens(unread)}"
        )
    return problems


def _decodes_whole(text: str) -> bool:
    """Whether ``text`` decodes to the end as one JSON value or a run of them.

    The loader the parsers share stops quietly at the first undecodable byte;
    this says whether it reached the end.
    """
    try:
        json.loads(text)
    except json.JSONDecodeError:
        pass
    else:
        return True
    decoder = json.JSONDecoder()
    idx, length = 0, len(text)
    while idx < length:
        while idx < length and text[idx] in " \t\r\n,":
            idx += 1
        if idx >= length:
            return True
        try:
            _, idx = decoder.raw_decode(text, idx)
        except json.JSONDecodeError:
            return False
    return True
