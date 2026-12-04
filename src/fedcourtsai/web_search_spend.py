"""What the web search sidecar's searches cost in one calendar month, estimated.

Read-only and offline: it reads the committed ``retrieval_log.json`` files under
``data/`` and nothing else. The search provider bills per search and no
committed artifact records the bill, so this counts the searches the cells
logged and prices them at one rate, :data:`USD_PER_SEARCH`. It is an estimate
from the logs, and the provider's own dashboard is the record: a search made by
a cell whose run was never committed is billed and not counted here, and a
provider that changes its price moves the bill and not this figure.

The monthly level, :data:`MONTHLY_WARN_USD`, is a warning and not a limit. No
search is refused for passing it; the per-cell budget in
:mod:`fedcourtsai.web_search` is the only cap the pipeline enforces.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from .schemas import RetrievalLog, normalize_call
from .serialize import read_model
from .web_search import WEB_SEARCH_SERVER_ID

USD_PER_SEARCH: Final = 0.008
"""The provider's pay-as-you-go price of one basic search, as quoted in
December 2026. A planning rate: the invoice is the provider's."""

MONTHLY_WARN_USD: Final = 50.0
"""The month's estimated spend above which the daily ops run raises a warning."""

_MONTH: Final = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_RUN_ID_MONTH: Final = re.compile(r"^(\d{4})(\d{2})\d{2}T")


@dataclass(frozen=True)
class WebSearchSpend:
    """One month's logged sidecar searches, by actor, and their estimated cost."""

    month: str
    searches: dict[str, int]
    cells: int
    unreadable: int
    usd_per_search: float = USD_PER_SEARCH
    warn_usd: float = MONTHLY_WARN_USD

    @property
    def total(self) -> int:
        return sum(self.searches.values())

    @property
    def estimated_usd(self) -> float:
        return round(self.total * self.usd_per_search, 2)

    @property
    def over(self) -> bool:
        return self.estimated_usd > self.warn_usd


def _is_billed_search(tool: str, result_status: str | None) -> bool:
    """A sidecar search the provider was asked: a call the engine logged as an
    error (a spent budget, an unconfigured key, a provider failure) is left out."""
    name = normalize_call(tool)
    return (
        name is not None
        and name.partition(".")[0] == WEB_SEARCH_SERVER_ID
        and result_status != "error"
    )


def build_web_search_spend(
    data_root: Path, month: str, *, warn_usd: float = MONTHLY_WARN_USD
) -> WebSearchSpend:
    """Count the month's sidecar searches over every committed retrieval log.

    ``month`` is ``YYYY-MM`` (UTC), matched against each log's run id; both
    predictor and evaluator cells count, since both spend the one account. A
    log that does not parse is counted in ``unreadable`` and skipped.
    """
    if _MONTH.match(month) is None:
        raise ValueError(f"month must be YYYY-MM, not {month!r}")
    searches: Counter[str] = Counter()
    cells = 0
    unreadable = 0
    for path in sorted(data_root.rglob("retrieval_log.json")):
        try:
            log = read_model(path, RetrievalLog)
        except (OSError, ValueError):
            unreadable += 1
            continue
        match = _RUN_ID_MONTH.match(log.run_id)
        if match is None or f"{match[1]}-{match[2]}" != month:
            continue
        count = sum(_is_billed_search(call.tool, call.result_status) for call in log.calls)
        if count:
            cells += 1
            searches[log.actor_id] += count
    return WebSearchSpend(
        month=month,
        searches=dict(sorted(searches.items())),
        cells=cells,
        unreadable=unreadable,
        warn_usd=warn_usd,
    )


def render_web_search_spend(spend: WebSearchSpend) -> str:
    """The Markdown the ops run prints and, over the warning level, files."""
    lines = [
        "## Web search spend",
        "",
        f"Searches the web search sidecar logged in committed cells with a run id in "
        f"{spend.month} (UTC): **{spend.total}** across {spend.cells} cell(s), an estimated "
        f"**${spend.estimated_usd:.2f}** at ${spend.usd_per_search:.3f} a search. The warning "
        f"level is ${spend.warn_usd:.2f} a month"
        + (", which this passes." if spend.over else ".")
        + " This is an estimate from the retrieval logs; the provider's dashboard is the bill, "
        "and nothing here limits a search.",
    ]
    if spend.searches:
        lines += ["", "| actor | searches |", "| --- | --- |"]
        lines += [f"| `{actor}` | {count} |" for actor, count in spend.searches.items()]
    if spend.unreadable:
        lines += ["", f"{spend.unreadable} retrieval log(s) did not parse and were skipped."]
    return "\n".join(lines) + "\n"
