"""Whether each engine's recent cells still reach each kind of tool.

Read-only and offline: it reads the committed ``retrieval_log.json`` files under
``data/`` and nothing else, so it runs on any checkout.

The question is narrower than :mod:`fedcourtsai.tool_usage`'s, and dated. That
rollup counts every call ever committed, so an engine that stopped reaching a
tool last week still shows months of calls there. This one looks at a recent
window only and asks, per actor and per **tool family**, in how many cells the
actor got an answered call in the family at all. An actor with enough cells in the
window and none that reached a family is reported ``stopped`` there if its
earlier cells reached it (:data:`TOOL_REACH_HISTORY_RATE`), and ``silent`` if
they did not. ``silent`` is a zero nothing changed behind.

A cell reaches a family by a call that was answered. A call the engine logged
as an error reached nothing, so it counts toward no family, and an actor whose
every search comes back an error reads the same as one that stopped searching.
That leaves the break in between, a tool that still answers some calls and
fails most: the calls of the window's last :data:`TOOL_REACH_FAILING_DAYS`
days in each family whose outcome the log carries are counted beside the ones
that failed, and a family where at least
:data:`TOOL_REACH_FAILING_RATE` of them failed, over
:data:`TOOL_REACH_FAILING_MIN_CALLS` calls or more, the failed ones spread
across :data:`TOOL_REACH_FAILING_MIN_CELLS` cells or more, reads ``failing``
whatever else is true of it. ``stopped`` and ``failing`` are the alarms.

A failure is the engine's own marker on the call (``result_status`` ``error``),
never a reading of what came back. A call the upstream quota turned away
(``throttled``) is an outcome the log carries and not a failure here: the quota
is counted by :mod:`fedcourtsai.tool_usage`, over all time and with no alarm,
so a family throttled on every call for a fortnight reads ``ok`` here. A call
with no outcome in the log (``unobserved``, or a row older than the marker)
can be neither, so it is
counted apart as ``unread`` and printed: a family whose calls are all unread is
one this check cannot see into, which is not the same as one that works. An
engine whose transcript settles none of a family's calls is therefore outside
the ``failing`` verdict altogether, and the report names each such pair beside
its all-clear line.

Rows are per actor, not per engine, because one engine's actors forecast
different things from different records: pooled, a family one actor never
reaches hides behind another that reaches it in every cell. Each count is
printed beside the same count over the window of equal length just before, so
a reach that stopped reads differently from one that was always rare.

The families are the reaches a cell is meant to have:

- ``web``: any open-web tool: the engine's own, by
  :func:`tool_usage.is_web_tool`, a code-mode program's call to its standalone
  search tool, and the manifest's own web search server. It says a cell could
  search the web by some route, and no longer which: an engine whose native
  search stopped still reads as reaching the web while its cells search
  through the sidecar. A manifest search counts here on the terms it counts
  under ``websearch``.
- ``websearch``: the manifest's own web search server alone
  (:data:`ids.WEB_SEARCH_SERVER_ID`), and only a call whose answer reached
  the log: a call site lifted from a code-mode program carries no answer, and
  an engine that refused the call leaves exactly that row. The sidecar
  answers a call it cannot serve (no key, a spent budget, a provider that
  refused) with a tool error, so a key that expired or was never set reads
  here as a reach that stopped. An actor whose manifest does not list the server reads
  ``silent`` or ``thin`` here for good, which is not an alarm.
- ``courtlistener``: any other manifest (MCP) tool, by
  :func:`schemas.normalize_call`.
- ``shell``: the engine's command tool.
- ``corpus-query``: a command whose text names ``fedcourts query``, the corpus
  CLI every cell is offered through its shell. Only a command counts: a cell
  that writes the phrase into a file has not run it.

Every verdict is a prompt to look, never a diagnosis. A log records what a cell
*called*, so zero cells cannot tell a tool the engine was not offered from one
it was offered and declined, or one a sandbox turned away before any call was
logged. Nor is every ``silent`` a break: the floor of
:data:`TOOL_REACH_MIN_CELLS` cells only rules out chance for a family the actor
reaches often, and an actor that reaches a family in one cell in fifty will
read ``silent`` there most weeks. The prior-window count is what separates the
two, and cells are not independent besides (one day's round can be most of a
window), so the run count is printed with the cells. An actor with fewer cells
than the floor is reported ``thin`` and never ``silent``.

One count sits beside the families and is never alarmed on:
``web_by_shell`` counts cells whose shell fetched a URL from outside the runner
(``curl``, ``wget`` or a Python HTTP client against an ``http`` address that is
not the localhost corpus service). It is the workaround a cell without an
open-web tool falls back to, so it reads beside a silent ``web`` row.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Final

from .ids import WEB_SEARCH_SERVER_ID
from .schemas import RetrievalCall, RetrievalLog, UsageRole, normalize_call
from .serialize import read_model
from .tool_usage import is_web_tool

TOOL_REACH_MIN_CELLS: Final = 30
"""Cells an actor needs in the window before a zero is reported ``silent``.

It guards one case only: for a family reached in one cell in eight or more,
thirty cells with none happen by chance about one time in fifty if cells were
independent. For a family reached less often than that the floor proves
nothing, and the prior-window count beside each zero is the evidence to read.
"""

TOOL_REACH_HISTORY_RATE: Final = 0.1
"""The share of an actor's earlier cells that must have reached a family for a
silent pair to read ``stopped``.

``silent`` alone covers two different things: a reach the actor had and lost,
and one it never much used. Only the first is an alarm. An actor whose cells
before the window reached the family in at least one cell in ten, over
:data:`TOOL_REACH_MIN_CELLS` cells or more, had the reach; none in thirty cells
is then about one chance in twenty-four even at that lowest rate. Measured over
every earlier cell rather than the prior window, so a break stays ``stopped``
however long it lasts instead of fading once the prior window is all zeros too.
"""

TOOL_REACH_FAILING_RATE: Final = 0.5
"""The share of a family's calls with a logged outcome that must have failed for
the pair to read ``failing``.

Set for the predictor role, which the daily check reads, and well clear of
what its working tools log. Over the committed predictor logs of November and
December 2026, by actor, family and half-month, the share of logged outcomes
that were errors never passed one in four, and that high only on shell
commands, where any command that exits non-zero is marked an error. Half is
twice the worst of them. Evaluator cells run closer: one judge's shell
commands reached 0.45 over a fortnight of the same months with the tool
working, so a ``failing`` shell there is weaker evidence.
"""

TOOL_REACH_FAILING_MIN_CALLS: Final = 20
"""Calls with a logged outcome a family needs in the window before a failed
share is read at all."""

TOOL_REACH_FAILING_MIN_CELLS: Final = 5
"""Cells the failed calls must come from. One cell that retries a malformed
call twenty times is that cell's trouble, not the tool's, however many other
cells used the tool without one."""

TOOL_REACH_FAILING_DAYS: Final = 14
"""The days, ending on the window's last, whose calls the failed share is read
over, or the whole window where that is shorter.

Shorter than the default window on purpose. A zero needs enough cells to mean
anything, which sets the window's length; a failed share needs calls, which a
fortnight supplies, and read over a longer span a tool that broke outright
would take half that span to reach the threshold.
"""

TOOL_REACH_DEFAULT_DAYS: Final = 28
"""The default window. Long enough that an actor forecasting twice a day
clears :data:`TOOL_REACH_MIN_CELLS`, and no longer: a reach that stopped reads
as a zero only once the window holds no cell from before it."""

FAMILIES: Final = ("web", "websearch", "courtlistener", "shell", "corpus-query")

# Each engine's command tool, by the name its transcript gives it. A code-mode
# codex program reaches the shell through `exec_command`, lifted into a row of
# its own at capture, so the freeform `exec` wrapper is not listed: a program
# that ran no command is not shell use.
_SHELL_TOOLS: Final = frozenset({"Bash", "run_shell_command", "exec_command", "shell"})

_CORPUS_QUERY: Final = re.compile(r"\bfedcourts\s+query\b")
# A code-mode program carries its command as source text, where a line break is
# the two characters `\n` and the `n` would otherwise glue onto the client name.
_HTTP_CLIENT: Final = re.compile(r"(?:\b|(?<=\\n))(?:curl|wget|urllib|requests|httpx)\b")
_REMOTE_URL: Final = re.compile(
    r"https?://(?!(?:127\.0\.0\.1|0\.0\.0\.0|localhost|\[::1\])(?![\w.-]))[\w\[]"
)
# A code-mode program runs its commands from inside the freeform wrapper, and a
# command the capture did not lift into a row of its own is legible only there.
_COMMAND_CARRIERS: Final = _SHELL_TOOLS | {"exec"}

# A code-mode codex model has no hosted search item: its open-web tool is the
# standalone `web__run`, called from inside the freeform wrapper like every
# other tool of that surface. The capture lifts an enumerated set of builtins
# out of a program's source and this is not among them, so the call is legible
# only as program text in the wrapper's own row, which the capture cuts at its
# query cap: a call further into a long program leaves no trace here. No
# committed log carries the spelling yet; it is the name the pinned CLI
# offers the tool under.
_CODE_MODE_WEB_TOOL: Final = "web__run"
_CODE_MODE_WEB_CALL: Final = re.compile(r"\btools\.web__run\s*\(")

_RUN_ID_DAY: Final = re.compile(r"^(\d{4})(\d{2})(\d{2})T")


@dataclass(frozen=True)
class ActorReach:
    """One actor's cells in the window, and how many reached each family."""

    actor_id: str
    engine: str
    cells: int
    runs: int
    family_cells: dict[str, int]
    web_by_shell: int
    prior_cells: int
    prior_family_cells: dict[str, int]
    history_cells: int
    history_family_cells: dict[str, int]
    first_run_id: str | None
    last_run_id: str | None
    #: The window's calls in each family whose outcome the log carries, the
    #: ones among them the engine marked failed, the cells those failed calls
    #: came from, and the calls with no outcome in the log.
    family_known_calls: dict[str, int] = field(default_factory=dict)
    family_failed_calls: dict[str, int] = field(default_factory=dict)
    family_failed_cells: dict[str, int] = field(default_factory=dict)
    family_unread_calls: dict[str, int] = field(default_factory=dict)

    def failing(self, family: str) -> bool:
        """Whether at least half the family's calls with a logged outcome failed."""
        known = self.family_known_calls.get(family, 0)
        return (
            known >= TOOL_REACH_FAILING_MIN_CALLS
            and self.family_failed_cells.get(family, 0) >= TOOL_REACH_FAILING_MIN_CELLS
            and self.family_failed_calls.get(family, 0) >= TOOL_REACH_FAILING_RATE * known
        )

    def verdict(self, family: str) -> str:
        """``ok``, ``failing``, ``stopped``, ``silent`` or ``thin`` for one family.

        ``failing`` is read first: it rests on calls the log shows failing, so
        it says more than the zero it would otherwise hide behind.
        """
        if self.failing(family):
            return "failing"
        if self.family_cells.get(family, 0) > 0:
            return "ok"
        if self.cells < TOOL_REACH_MIN_CELLS:
            return "thin"
        had = (
            self.history_cells >= TOOL_REACH_MIN_CELLS
            and self.history_family_cells.get(family, 0)
            >= TOOL_REACH_HISTORY_RATE * self.history_cells
        )
        return "stopped" if had else "silent"


@dataclass(frozen=True)
class ToolReach:
    """The windowed reach of every actor that has a log in the window."""

    role: UsageRole
    since: date
    as_of: date
    #: The first day of the span the failed share is read over.
    failing_since: date
    unreadable: int
    actors: tuple[ActorReach, ...]

    def _pairs(self, verdict: str) -> tuple[tuple[str, str], ...]:
        return tuple(
            (e.actor_id, family)
            for e in self.actors
            for family in FAMILIES
            if e.verdict(family) == verdict
        )

    @property
    def stopped(self) -> tuple[tuple[str, str], ...]:
        """Every (actor, family) pair that reads ``stopped``: the alarm."""
        return self._pairs("stopped")

    @property
    def failing(self) -> tuple[tuple[str, str], ...]:
        """Every (actor, family) pair that reads ``failing``: the other alarm."""
        return self._pairs("failing")

    @property
    def alarmed(self) -> bool:
        """Whether any pair reads ``stopped`` or ``failing``."""
        return bool(self.stopped or self.failing)

    @property
    def silent(self) -> tuple[tuple[str, str], ...]:
        """Every (actor, family) pair that reads ``silent``: a zero with no history."""
        return self._pairs("silent")

    @property
    def judged(self) -> bool:
        """Whether any actor has cells enough for a zero to mean anything."""
        return any(e.cells >= TOOL_REACH_MIN_CELLS for e in self.actors)


def _run_day(run_id: str) -> date | None:
    match = _RUN_ID_DAY.match(run_id)
    if match is None:
        return None
    try:
        return date(int(match[1]), int(match[2]), int(match[3]))
    except ValueError:
        return None


def call_kinds(call: RetrievalCall) -> set[str]:
    """The families one logged call was made in, whatever came back.

    The membership alone: :func:`call_families` says which of them the call
    reached, and :func:`call_outcome` how it ended.
    """
    families: set[str] = set()
    manifest_call = normalize_call(call.tool)
    manifest_web = manifest_call is not None and (
        manifest_call.partition(".")[0] == WEB_SEARCH_SERVER_ID
    )
    if (
        is_web_tool(call.tool)
        or manifest_web
        or call.tool == _CODE_MODE_WEB_TOOL
        or (call.tool == "exec" and call.query and _CODE_MODE_WEB_CALL.search(call.query))
    ):
        families.add("web")
    if manifest_web:
        families.add("websearch")
    if manifest_call is not None and not manifest_web:
        families.add("courtlistener")
    if call.tool in _SHELL_TOOLS:
        families.add("shell")
    if call.tool in _COMMAND_CARRIERS and call.query and _CORPUS_QUERY.search(call.query):
        families.add("corpus-query")
    return families


def call_outcome(call: RetrievalCall) -> str | None:
    """``failed``, ``answered``, or ``None`` where the log carries no outcome.

    ``failed`` is the engine's own marker and nothing else. A throttled call is
    ``answered``: the server replied, and the quota is another report's to
    count. ``None`` covers a row whose result never reached the log and one
    written before rows carried the marker.
    """
    if call.result_status is None or call.result_status == "unobserved":
        return None
    return "failed" if call.result_status == "error" else "answered"


def call_families(call: RetrievalCall) -> set[str]:
    """The families one logged call reached; empty for file IO and the like.

    A call the engine logged as an error reached nothing. A manifest web
    search whose answer never reached the log is not a reach either: the one
    way such a row arises is a call site lifted from a code-mode program,
    which says the program asked and nothing about whether the engine ran the
    call, and an engine that refuses the call leaves exactly that row. Every
    other family keeps a call with no logged outcome, since for some engines
    that is every call the family has.
    """
    if call.result_status == "error":
        return set()
    families = call_kinds(call)
    if call.result_status == "unobserved" and "websearch" in families:
        families -= {"web", "websearch"}
    return families


def families_missing(log: RetrievalLog) -> tuple[str, ...]:
    """The families one cell's log holds no call in, in :data:`FAMILIES` order.

    The reading a tool probe takes of its own single log: a probe asks for one
    call of each kind, so a family with none is a tool the engine did not reach
    through that invocation. A probe is judged on tools that answered, and
    held to more than a window's cells are: a manifest call counts only where
    its answer reached the log, because every engine's transcript settles such
    a call and one that did not settle was not run.
    """
    reached = _families_of(
        call
        for call in log.calls
        if not (normalize_call(call.tool) is not None and call.result_status == "unobserved")
    )
    return tuple(family for family in FAMILIES if family not in reached)


def fetched_by_shell(call: RetrievalCall) -> bool:
    """Whether a shell call's text fetches a URL from outside the runner."""
    if call.tool not in _SHELL_TOOLS or not call.query:
        return False
    return bool(_HTTP_CLIENT.search(call.query) and _REMOTE_URL.search(call.query))


def build_tool_reach(
    data_root: Path,
    *,
    as_of: date | None = None,
    days: int = TOOL_REACH_DEFAULT_DAYS,
    role: UsageRole = UsageRole.predictor,
) -> ToolReach:
    """Count, per actor, the window's cells that reached each tool family.

    The window is the ``days`` calendar days ending on ``as_of`` (UTC, today by
    default), read from each log's run id; the prior window is the ``days``
    before it, and every cell before the window is the actor's history. A log
    whose run id carries no date is outside all three. One
    that does not parse is counted in ``unreadable`` and otherwise skipped: the
    file is ``validate``'s to report, but a shrunken denominator is said. An
    actor with cells only in the prior window has no row, since nothing recent
    can be said of it. The failed share is counted over the window's last
    :data:`TOOL_REACH_FAILING_DAYS` days alone.
    """
    if days < 1:
        raise ValueError("days must be at least 1")
    last = as_of or datetime.now(UTC).date()
    since = last - timedelta(days=days - 1)
    prior_since = since - timedelta(days=days)
    failing_since = last - timedelta(days=min(days, TOOL_REACH_FAILING_DAYS) - 1)
    engines: dict[str, str] = {}
    cells: Counter[str] = Counter()
    reached: defaultdict[str, Counter[str]] = defaultdict(Counter)
    prior_cells: Counter[str] = Counter()
    prior_reached: defaultdict[str, Counter[str]] = defaultdict(Counter)
    history_cells: Counter[str] = Counter()
    history_reached: defaultdict[str, Counter[str]] = defaultdict(Counter)
    by_shell: Counter[str] = Counter()
    outcomes: defaultdict[str, _Outcomes] = defaultdict(_Outcomes)
    runs: defaultdict[str, set[str]] = defaultdict(set)
    unreadable = 0
    for path in sorted(data_root.rglob("retrieval_log.json")):
        try:
            log = read_model(path, RetrievalLog)
        except (OSError, ValueError):
            unreadable += 1
            continue
        day = _run_day(log.run_id)
        if day is None or day > last or log.role != role:
            continue
        actor = log.actor_id
        families = _families_of(log.calls)
        if day < since:
            history_cells[actor] += 1
            history_reached[actor].update(families)
            if day >= prior_since:
                prior_cells[actor] += 1
                prior_reached[actor].update(families)
            continue
        engines[actor] = str(log.engine)
        cells[actor] += 1
        runs[actor].add(log.run_id)
        reached[actor].update(families)
        if day >= failing_since:
            outcomes[actor].add_cell(log.calls)
        if any(fetched_by_shell(call) for call in log.calls):
            by_shell[actor] += 1
    return ToolReach(
        role=role,
        since=since,
        as_of=last,
        failing_since=failing_since,
        unreadable=unreadable,
        actors=tuple(
            ActorReach(
                actor_id=actor,
                engine=engines[actor],
                cells=cells[actor],
                runs=len(runs[actor]),
                family_cells={family: reached[actor][family] for family in FAMILIES},
                web_by_shell=by_shell[actor],
                prior_cells=prior_cells[actor],
                prior_family_cells={family: prior_reached[actor][family] for family in FAMILIES},
                history_cells=history_cells[actor],
                history_family_cells={
                    family: history_reached[actor][family] for family in FAMILIES
                },
                first_run_id=min(runs[actor]),
                last_run_id=max(runs[actor]),
                family_known_calls=_by_family(outcomes[actor].known),
                family_failed_calls=_by_family(outcomes[actor].failed),
                family_failed_cells=_by_family(outcomes[actor].failed_cells),
                family_unread_calls=_by_family(outcomes[actor].unread),
            )
            for actor in sorted(cells)
        ),
    )


@dataclass
class _Outcomes:
    """One actor's calls in the window, by family and by how each ended."""

    known: Counter[str] = field(default_factory=Counter)
    failed: Counter[str] = field(default_factory=Counter)
    failed_cells: Counter[str] = field(default_factory=Counter)
    unread: Counter[str] = field(default_factory=Counter)

    def add_cell(self, calls: Iterable[RetrievalCall]) -> None:
        cell_failed: set[str] = set()
        for call in calls:
            kinds = call_kinds(call)
            outcome = call_outcome(call)
            if outcome is None:
                self.unread.update(kinds)
                continue
            self.known.update(kinds)
            if outcome == "failed":
                self.failed.update(kinds)
                cell_failed |= kinds
        self.failed_cells.update(cell_failed)


def _by_family(counts: Counter[str]) -> dict[str, int]:
    return {family: counts[family] for family in FAMILIES}


def _families_of(calls: Iterable[RetrievalCall]) -> set[str]:
    families: set[str] = set()
    for call in calls:
        families |= call_families(call)
    return families


def _beside_a_zero(actor: ActorReach, family: str) -> str:
    """What the log does hold of a family no cell reached: its failed and unread calls."""
    failed = actor.family_failed_calls.get(family, 0)
    unread = actor.family_unread_calls.get(family, 0)
    parts = [f"{failed} failed"] if failed else []
    parts += [f"{unread} with no outcome in the log"] if unread else []
    return f" ({', '.join(parts)})" if parts else ""


def render_tool_reach_markdown(reach: ToolReach) -> str:
    """The reach table and the failed-call table, the pairs to read named above them."""
    days = (reach.as_of - reach.since).days + 1
    lines = [
        "## Tool reach",
        "",
        f"Cells of role `{reach.role.value}` with a run id from {reach.since.isoformat()} "
        f"to {reach.as_of.isoformat()} (UTC), by actor: the number with an answered "
        "call in each tool family, and in parentheses the same count over "
        f"the {days} day(s) before. A family no cell reached across "
        f"{TOOL_REACH_MIN_CELLS} cells or more is `stopped` where the actor's earlier "
        "cells reached it and `silent` where they did not; `thin` marks a zero "
        "over fewer cells than that, which is not evidence. A family is `failing` "
        f"where the engine marked at least {TOOL_REACH_FAILING_RATE:.0%} of its calls "
        f"failed, over {TOOL_REACH_FAILING_MIN_CALLS} calls or more with a logged "
        f"outcome from {reach.failing_since.isoformat()} on, the failed ones in "
        f"{TOOL_REACH_FAILING_MIN_CELLS} cells or more.",
        "",
    ]
    if not reach.actors:
        lines.append("No retrieval logs in the window.")
        return "\n".join(lines) + "\n"
    stopped, silent, failing = reach.stopped, reach.silent, reach.failing
    by_actor = {e.actor_id: e for e in reach.actors}
    if failing:
        lines.append(
            "**Failing:** "
            + "; ".join(
                f"`{actor}` had {by_actor[actor].family_failed_calls[family]} of "
                f"{by_actor[actor].family_known_calls[family]} `{family}` calls fail"
                for actor, family in failing
            )
            + ". The engine marked each of those calls failed; the log keeps no "
            "error text, so read one cell's engine log for the reason.\n"
        )
    if stopped:
        lines.append(
            "**Stopped:** "
            + "; ".join(
                f"`{actor}` had no answered `{family}` call"
                + _beside_a_zero(by_actor[actor], family)
                for actor, family in stopped
            )
            + f". Each reached that family in at least {TOOL_REACH_HISTORY_RATE:.0%} of "
            "its cells before the window. A log records calls, so this cannot tell "
            "a tool that is no longer offered from one that is declined or "
            "blocked, and a call with no outcome in the log may have been "
            "answered: read one cell's engine log before concluding."
        )
    if silent:
        lines.append(
            ("" if not stopped else "\n")
            + "**Silent, with no history of reaching it:** "
            + "; ".join(f"`{actor}` on `{family}`" for actor, family in silent)
            + ". Not an alarm: the actor rarely or never reached the family "
            "before, so the zero says nothing changed."
        )
    if not stopped and not silent and not failing:
        lines.append("No actor is silent or failing on any family.")
    unjudged = [
        (e.actor_id, family)
        for e in reach.actors
        for family in FAMILIES
        if e.family_unread_calls.get(family, 0) and not e.family_known_calls.get(family, 0)
    ]
    if unjudged:
        lines.append(
            "\n**Not judged for failing:** "
            + "; ".join(f"`{actor}` on `{family}`" for actor, family in unjudged)
            + ". The log carries no outcome for any of those calls, so a failure "
            "there would not show."
        )
    lines += [
        "",
        "| actor | engine | cells (prior) | runs | "
        + " | ".join(FAMILIES)
        + " | web by shell | run ids |",
        "| --- | --- | --- | --- | " + " | ".join("---" for _ in FAMILIES) + " | --- | --- |",
    ]
    for e in reach.actors:
        row = []
        for family in FAMILIES:
            verdict = e.verdict(family)
            count = e.family_cells.get(family, 0)
            now = str(count) if verdict == "ok" else f"{count}, {verdict}"
            row.append(f"{now} ({e.prior_family_cells.get(family, 0)})")
        lines.append(
            f"| `{e.actor_id}` | `{e.engine}` | {e.cells} ({e.prior_cells}) | {e.runs} | "
            + " | ".join(row)
            + f" | {e.web_by_shell} | `{e.first_run_id}` to `{e.last_run_id}` |"
        )
    lines += [
        "",
        f"Calls from {reach.failing_since.isoformat()} on that the engine marked "
        + "failed, of the calls in each family whose outcome "
        + "the log carries. `unread` counts the calls with no outcome in the log, "
        + "which this check cannot judge either way.",
        "",
        "| actor | " + " | ".join(FAMILIES) + " |",
        "| --- | " + " | ".join("---" for _ in FAMILIES) + " |",
    ]
    for e in reach.actors:
        row = []
        for family in FAMILIES:
            text = (
                f"{e.family_failed_calls.get(family, 0)} of {e.family_known_calls.get(family, 0)}"
            )
            if e.failing(family):
                text += ", failing"
            if e.family_unread_calls.get(family, 0):
                text += f"; {e.family_unread_calls[family]} unread"
            row.append(text)
        lines.append(f"| `{e.actor_id}` | " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"
