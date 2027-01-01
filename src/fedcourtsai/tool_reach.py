"""Whether each engine's recent cells still reach each kind of tool.

Read-only and offline: it reads the committed ``retrieval_log.json`` files under
``data/`` and nothing else, so it runs on any checkout.

The question is narrower than :mod:`fedcourtsai.tool_usage`'s, and dated. That
rollup counts every call ever committed, so an engine that stopped reaching a
tool last week still shows months of calls there. This one looks at a recent
window only and asks, per actor and per **tool family**, in how many cells the
actor called anything in the family at all. An actor with enough cells in the
window and none that reached a family is reported ``stopped`` there if its
earlier cells reached it (:data:`TOOL_REACH_HISTORY_RATE`), and ``silent`` if
they did not. ``stopped`` is the alarm; ``silent`` is a zero nothing changed
behind.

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
  through the sidecar.
- ``websearch``: the manifest's own web search server alone
  (:data:`ids.WEB_SEARCH_SERVER_ID`), and only a call whose answer reached
  the log and was not an error: a call site lifted from a code-mode program
  carries no answer, and an engine that refused the call leaves exactly that
  row. The sidecar answers a call it cannot serve (no key, a spent
  budget, a provider that refused) with a tool error, so a key that expired or
  was never set reads here as a reach that stopped, where ``web`` would count
  the attempt. An actor whose manifest does not list the server reads
  ``silent`` or ``thin`` here for good, which is not an alarm.
- ``courtlistener``: any other manifest (MCP) tool, by
  :func:`schemas.normalize_call`.
- ``shell``: the engine's command tool.
- ``corpus-query``: a command whose text names ``fedcourts query``, the corpus
  CLI every cell is offered through its shell. Only a command counts: a cell
  that writes the phrase into a file has not run it.

Either verdict is a prompt to look, never a diagnosis. A log records what a cell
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
from dataclasses import dataclass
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

TOOL_REACH_DEFAULT_DAYS: Final = 14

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

    def verdict(self, family: str) -> str:
        """``ok``, ``stopped``, ``silent`` or ``thin`` for one family."""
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


def call_families(call: RetrievalCall) -> set[str]:
    """The families one logged call counts toward; empty for file IO and the like."""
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
    # A search whose answer never reached the log is not a reach either: the
    # one way such a row arises is a call site lifted from a code-mode
    # program, which says the program asked and nothing about whether the
    # engine ran the call, and an engine that refuses the call leaves exactly
    # that row.
    if manifest_web and call.result_status not in ("error", "unobserved"):
        families.add("websearch")
    if manifest_call is not None and not manifest_web:
        families.add("courtlistener")
    if call.tool in _SHELL_TOOLS:
        families.add("shell")
    if call.tool in _COMMAND_CARRIERS and call.query and _CORPUS_QUERY.search(call.query):
        families.add("corpus-query")
    return families


def families_missing(log: RetrievalLog) -> tuple[str, ...]:
    """The families one cell's log holds no call in, in :data:`FAMILIES` order.

    The reading a tool probe takes of its own single log: a probe asks for one
    call of each kind, so a family with none is a tool the engine did not reach
    through that invocation. A call the engine logged as an error reached
    nothing, so it does not count: a probe is judged on tools that answered.
    """
    reached = _families_of(call for call in log.calls if call.result_status != "error")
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
    can be said of it.
    """
    if days < 1:
        raise ValueError("days must be at least 1")
    last = as_of or datetime.now(UTC).date()
    since = last - timedelta(days=days - 1)
    prior_since = since - timedelta(days=days)
    engines: dict[str, str] = {}
    cells: Counter[str] = Counter()
    reached: defaultdict[str, Counter[str]] = defaultdict(Counter)
    prior_cells: Counter[str] = Counter()
    prior_reached: defaultdict[str, Counter[str]] = defaultdict(Counter)
    history_cells: Counter[str] = Counter()
    history_reached: defaultdict[str, Counter[str]] = defaultdict(Counter)
    by_shell: Counter[str] = Counter()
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
        if any(fetched_by_shell(call) for call in log.calls):
            by_shell[actor] += 1
    return ToolReach(
        role=role,
        since=since,
        as_of=last,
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
            )
            for actor in sorted(cells)
        ),
    )


def _families_of(calls: Iterable[RetrievalCall]) -> set[str]:
    families: set[str] = set()
    for call in calls:
        families |= call_families(call)
    return families


def render_tool_reach_markdown(reach: ToolReach) -> str:
    """The reach table, with the silent pairs named above it."""
    days = (reach.as_of - reach.since).days + 1
    lines = [
        "## Tool reach",
        "",
        f"Cells of role `{reach.role.value}` with a run id from {reach.since.isoformat()} "
        f"to {reach.as_of.isoformat()} (UTC), by actor: the number that called "
        "anything in each tool family, and in parentheses the same count over "
        f"the {days} day(s) before. A family no cell reached across "
        f"{TOOL_REACH_MIN_CELLS} cells or more is `stopped` where the actor's earlier "
        "cells reached it and `silent` where they did not; `thin` marks a zero "
        "over fewer cells than that, which is not evidence.",
        "",
    ]
    if not reach.actors:
        lines.append("No retrieval logs in the window.")
        return "\n".join(lines) + "\n"
    stopped, silent = reach.stopped, reach.silent
    if stopped:
        lines.append(
            "**Stopped:** "
            + "; ".join(f"`{actor}` reached no `{family}` tool" for actor, family in stopped)
            + f". Each reached that family in at least {TOOL_REACH_HISTORY_RATE:.0%} of "
            "its cells before the window. A log records calls, so this cannot tell "
            "a tool that is no longer offered from one that is declined or "
            "blocked: read one cell's engine log before concluding."
        )
    if silent:
        lines.append(
            ("" if not stopped else "\n")
            + "**Silent, with no history of reaching it:** "
            + "; ".join(f"`{actor}` on `{family}`" for actor, family in silent)
            + ". Not an alarm: the actor rarely or never reached the family "
            "before, so the zero says nothing changed."
        )
    if not stopped and not silent:
        lines.append("No actor is silent on any family.")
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
            now = str(count) if verdict == "ok" else f"0, {verdict}"
            row.append(f"{now} ({e.prior_family_cells.get(family, 0)})")
        lines.append(
            f"| `{e.actor_id}` | `{e.engine}` | {e.cells} ({e.prior_cells}) | {e.runs} | "
            + " | ".join(row)
            + f" | {e.web_by_shell} | `{e.first_run_id}` to `{e.last_run_id}` |"
        )
    return "\n".join(lines) + "\n"
