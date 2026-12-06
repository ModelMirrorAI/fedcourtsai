"""The monthly estimate of what the web search sidecar's searches cost."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai.cli import app
from fedcourtsai.web_search_spend import (
    MONTHLY_WARN_USD,
    USD_PER_SEARCH,
    build_web_search_spend,
    render_web_search_spend,
)

runner = CliRunner()


def _log(root: Path, actor: str, run_id: str, tools: list[tuple[str, str | None]]) -> None:
    role = "evaluator" if actor.endswith("judge") else "predictor"
    cell = root / "cases" / "scotus" / "1" / "events" / "evt-x" / role / actor / run_id
    cell.mkdir(parents=True)
    (cell / "retrieval_log.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "role": role,
                "actor_id": actor,
                "run_id": run_id,
                "engine": "codex",
                "case_id": "scotus/1",
                "calls": [
                    {"tool": tool, **({"result_status": status} if status else {})}
                    for tool, status in tools
                ],
            }
        )
    )


@pytest.fixture
def data_root(tmp_path: Path) -> Path:
    search = "mcp__websearch__web_search"
    _log(tmp_path, "codex-baseline", "20261205T010000Z", [(search, None), (search, "error")])
    _log(tmp_path, "codex-baseline", "20261206T010000Z", [(search, None), ("Bash", None)])
    _log(tmp_path, "gemini-judge", "20261207T010000Z", [("mcp_websearch_web_search", "ok")])
    _log(tmp_path, "claude-baseline", "20261208T010000Z", [("mcp__courtlistener__search", None)])
    _log(tmp_path, "claude-baseline", "20261130T010000Z", [(search, None)])
    (tmp_path / "cases" / "broken").mkdir()
    (tmp_path / "cases" / "broken" / "retrieval_log.json").write_text("{")
    return tmp_path


def test_a_month_counts_the_sidecar_searches_that_were_not_errors(data_root: Path) -> None:
    spend = build_web_search_spend(data_root, "2026-12")
    assert spend.searches == {"codex-baseline": 2, "gemini-judge": 1}
    assert spend.total == 3 and spend.cells == 3 and spend.unreadable == 1
    assert spend.estimated_usd == round(3 * USD_PER_SEARCH, 2)
    assert not spend.over
    assert build_web_search_spend(data_root, "2026-11").searches == {"claude-baseline": 1}
    assert build_web_search_spend(data_root, "2026-10").total == 0


def test_the_level_is_a_strict_threshold_on_the_estimate(data_root: Path) -> None:
    assert MONTHLY_WARN_USD == 50.0
    assert build_web_search_spend(data_root, "2026-12", warn_usd=0.01).over
    assert not build_web_search_spend(data_root, "2026-12", warn_usd=0.02).over


def test_a_malformed_month_is_refused(data_root: Path) -> None:
    for month in ("2026-13", "2026-1", "december"):
        with pytest.raises(ValueError, match="YYYY-MM"):
            build_web_search_spend(data_root, month)


def test_the_report_says_it_is_an_estimate_and_limits_nothing(data_root: Path) -> None:
    text = render_web_search_spend(build_web_search_spend(data_root, "2026-12", warn_usd=0.01))
    assert "**3** across 3 cell(s)" in text and "which this passes" in text
    assert "| `codex-baseline` | 2 |" in text
    assert "nothing here limits a search" in text
    assert "1 retrieval log(s) did not parse" in text


def test_the_command_exits_1_only_under_check_and_over(
    data_root: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
    base = ["web-search-spend", "--month", "2026-12"]
    assert runner.invoke(app, [*base, "--check"]).exit_code == 0
    assert runner.invoke(app, [*base, "--warn-usd", "0.01"]).exit_code == 0
    out = tmp_path / "spend.md"
    result = runner.invoke(
        app, [*base, "--warn-usd", "0.01", "--check", "--markdown-out", str(out)]
    )
    assert result.exit_code == 1 and "Web search spend" in out.read_text()
    assert runner.invoke(app, ["web-search-spend", "--month", "soon"]).exit_code == 2
