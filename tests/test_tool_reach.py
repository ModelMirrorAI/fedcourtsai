"""Tests for the windowed per-engine tool reach check.

The behaviours that make a `silent` worth reading: only the window's cells
count, a zero over too few cells is `thin` rather than `silent`, each engine's
spelling of a tool lands in the same family, and a shell fetch of a remote URL
is counted beside the families without standing in for the web tool.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai.cli import app
from fedcourtsai.schemas import Engine, RetrievalCall, RetrievalLog, UsageRole
from fedcourtsai.serialize import read_model, write_json
from fedcourtsai.tool_reach import (
    FAMILIES,
    TOOL_REACH_FAILING_MIN_CALLS,
    TOOL_REACH_FAILING_MIN_CELLS,
    TOOL_REACH_MIN_CELLS,
    build_tool_reach,
    call_families,
    call_kinds,
    call_outcome,
    families_missing,
    fetched_by_shell,
    render_tool_reach_markdown,
)

AS_OF = date(2026, 12, 3)


def _log(
    root: Path,
    name: str,
    *,
    engine: Engine,
    calls: list[RetrievalCall],
    run_id: str = "20261201T000000Z",
    actor: str | None = None,
    role: UsageRole = UsageRole.predictor,
) -> None:
    write_json(
        root / name / "retrieval_log.json",
        RetrievalLog(
            case_id="scotus/1",
            run_id=run_id,
            role=role,
            actor_id=actor or f"{engine.value}-baseline",
            engine=engine,
            calls=calls,
        ),
    )


def _call(tool: str, query: str | None = None, status: str | None = None) -> RetrievalCall:
    capture = None if status is None else "unobserved" if status == "unobserved" else "captured"
    return RetrievalCall.model_validate(
        {"tool": tool, "query": query, "result_status": status, "result_capture": capture}
    )


def test_each_engines_spelling_lands_in_the_same_family() -> None:
    for tool in ("WebSearch", "WebFetch", "google_web_search", "web_fetch", "web_search_call"):
        assert call_families(_call(tool)) == {"web"}
    for tool in ("mcp__courtlistener__search", "mcp_courtlistener_search"):
        assert call_families(_call(tool)) == {"courtlistener"}
    for tool in ("Bash", "run_shell_command", "exec_command"):
        assert call_families(_call(tool, "ls")) == {"shell"}
    assert call_families(_call("Bash", "uv run fedcourts query --court scotus")) == {
        "shell",
        "corpus-query",
    }
    assert call_families(_call("Read", "record/snapshot.json")) == set()
    # Writing the phrase is not running the command.
    assert call_families(_call("write_file", "could not run fedcourts query")) == set()
    # A code-mode program's command is legible in its wrapper.
    assert call_families(_call("exec", "exec_command({cmd:`uv run fedcourts query`})")) == {
        "corpus-query"
    }
    # The code-mode wrapper is not itself a command.
    assert "shell" not in call_families(_call("exec", "const r = 1"))


def test_a_shell_fetch_counts_only_for_a_remote_url() -> None:
    assert fetched_by_shell(_call("exec_command", "curl -s https://www.supremecourt.gov/x"))
    assert fetched_by_shell(_call("Bash", "python -c 'import urllib.request; http://a.example'"))
    assert fetched_by_shell(
        _call("exec_command", r"{cmd:`set -e\ncurl -fsSL 'https://a.example/x'`}")
    )
    assert fetched_by_shell(_call("Bash", "curl http://localhost.example.com/x"))
    assert not fetched_by_shell(_call("Bash", "curl http://127.0.0.1:8765/query"))
    assert not fetched_by_shell(_call("Bash", "curl http://localhost:8765/query"))
    assert not fetched_by_shell(_call("Bash", "cat notes-on-https://a.example"))
    assert not fetched_by_shell(_call("WebFetch", "curl https://a.example"))


def test_zero_over_enough_cells_is_silent_and_over_few_is_thin(tmp_path: Path) -> None:
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(
            tmp_path,
            f"codex-{i}",
            engine=Engine.codex,
            calls=[_call("exec_command", "curl https://a.example"), _call("mcp__cl__search")],
        )
    for i in range(TOOL_REACH_MIN_CELLS - 1):
        _log(tmp_path, f"gemini-{i}", engine=Engine.gemini, calls=[_call("run_shell_command")])
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    codex, gemini = reach.actors
    assert (codex.actor_id, codex.engine, codex.cells) == (
        "codex-baseline",
        "codex",
        TOOL_REACH_MIN_CELLS,
    )
    assert codex.runs == 1
    assert codex.web_by_shell == TOOL_REACH_MIN_CELLS
    assert codex.verdict("web") == "silent"
    assert codex.verdict("courtlistener") == "ok"
    assert codex.verdict("shell") == "ok"
    assert gemini.verdict("web") == "thin"
    assert reach.silent == (
        ("codex-baseline", "web"),
        ("codex-baseline", "websearch"),
        ("codex-baseline", "corpus-query"),
    )
    assert reach.stopped == () and reach.judged
    md = render_tool_reach_markdown(reach)
    assert "`codex-baseline` on `web`" in md and "Not an alarm" in md
    assert "0, thin (0)" in md and "0, silent (0)" in md


def test_one_cell_reaching_a_family_clears_it(tmp_path: Path) -> None:
    for i in range(TOOL_REACH_MIN_CELLS):
        calls = [_call("Bash", "uv run fedcourts query"), _call("mcp__cl__search")]
        if i == 0:
            calls.append(_call("mcp__websearch__web_search"))
        _log(tmp_path, f"c-{i}", engine=Engine.claude_code, calls=calls)
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    assert reach.silent == ()
    assert reach.actors[0].family_cells == dict.fromkeys(FAMILIES, TOOL_REACH_MIN_CELLS) | {
        "web": 1,
        "websearch": 1,
    }
    assert "No actor is silent" in render_tool_reach_markdown(reach)


def test_only_the_windows_cells_of_the_role_count(tmp_path: Path) -> None:
    web = [_call("WebSearch")]
    _log(tmp_path, "in", engine=Engine.claude_code, calls=web, run_id="20261203T235959Z")
    _log(tmp_path, "edge", engine=Engine.claude_code, calls=web, run_id="20261120T000000Z")
    _log(tmp_path, "old", engine=Engine.claude_code, calls=web, run_id="20261119T235959Z")
    _log(tmp_path, "late", engine=Engine.claude_code, calls=web, run_id="20261204T000000Z")
    _log(tmp_path, "undated", engine=Engine.claude_code, calls=web, run_id="r")
    _log(tmp_path, "judge", engine=Engine.claude_code, calls=web, role=UsageRole.evaluator)
    reach = build_tool_reach(tmp_path, as_of=AS_OF, days=14)
    (engine,) = reach.actors
    assert (engine.cells, engine.runs) == (2, 2)
    # The day before the window opens the prior window, which is counted apart.
    assert (engine.prior_cells, engine.prior_family_cells["web"]) == (1, 1)
    assert (engine.first_run_id, engine.last_run_id) == ("20261120T000000Z", "20261203T235959Z")
    assert (reach.since, reach.as_of) == (date(2026, 11, 20), AS_OF)
    judges = build_tool_reach(tmp_path, as_of=AS_OF, role=UsageRole.evaluator)
    assert [e.cells for e in judges.actors] == [1]


def test_one_engines_actors_are_not_pooled(tmp_path: Path) -> None:
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(tmp_path, f"b-{i}", engine=Engine.codex, calls=[_call("exec_command", "ls")])
        _log(
            tmp_path,
            f"t-{i}",
            engine=Engine.codex,
            actor="codex-trial",
            calls=[_call("web_search_call")],
        )
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    assert [a.actor_id for a in reach.actors] == ["codex-baseline", "codex-trial"]
    assert ("codex-baseline", "web") in reach.silent
    assert ("codex-trial", "web") not in reach.silent


def test_a_reach_that_stopped_shows_in_the_prior_count(tmp_path: Path) -> None:
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(
            tmp_path,
            f"old-{i}",
            engine=Engine.codex,
            calls=[_call("web_search_call")],
            run_id="20261101T000000Z",
        )
        _log(tmp_path, f"new-{i}", engine=Engine.codex, calls=[_call("exec_command", "ls")])
    (codex,) = build_tool_reach(tmp_path, as_of=AS_OF).actors
    assert codex.verdict("web") == "stopped"
    assert codex.prior_family_cells["web"] == codex.prior_cells == TOOL_REACH_MIN_CELLS
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    assert reach.stopped == (("codex-baseline", "web"),)
    md = render_tool_reach_markdown(reach)
    assert f"0, stopped ({TOOL_REACH_MIN_CELLS})" in md
    assert "**Stopped:** `codex-baseline` had no answered `web` call." in md


def test_a_break_stays_stopped_after_the_prior_window_is_all_zeros(tmp_path: Path) -> None:
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(
            tmp_path,
            f"old-{i}",
            engine=Engine.codex,
            calls=[_call("web_search_call")],
            run_id="20260901T000000Z",
        )
        _log(tmp_path, f"new-{i}", engine=Engine.codex, calls=[_call("exec_command", "ls")])
    (codex,) = build_tool_reach(tmp_path, as_of=AS_OF).actors
    assert (codex.prior_cells, codex.history_cells) == (0, TOOL_REACH_MIN_CELLS)
    assert codex.verdict("web") == "stopped"


def test_a_family_rarely_reached_before_is_silent_not_stopped(tmp_path: Path) -> None:
    for i in range(TOOL_REACH_MIN_CELLS):
        old = [_call("WebSearch")] if i == 0 else [_call("Bash", "ls")]
        _log(tmp_path, f"old-{i}", engine=Engine.claude_code, calls=old, run_id="20260901T000000Z")
        _log(tmp_path, f"new-{i}", engine=Engine.claude_code, calls=[_call("Bash", "ls")])
    (claude,) = build_tool_reach(tmp_path, as_of=AS_OF).actors
    assert claude.history_family_cells["web"] == 1
    assert claude.verdict("web") == "silent"


def test_an_unreadable_log_is_counted_not_dropped_unseen(tmp_path: Path) -> None:
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "retrieval_log.json").write_text("{", encoding="utf-8")
    assert build_tool_reach(tmp_path, as_of=AS_OF).unreadable == 1


def test_an_empty_window_renders_and_is_not_silent(tmp_path: Path) -> None:
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    assert reach.actors == () and reach.silent == ()
    assert "No retrieval logs in the window" in render_tool_reach_markdown(reach)


def test_check_exits_one_on_a_stopped_pair_and_three_on_no_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path))
    runner = CliRunner()
    args = ["tool-reach", "--as-of", AS_OF.isoformat()]
    # An empty window is no verdict, not a clean one.
    assert runner.invoke(app, args).exit_code == 0
    assert runner.invoke(app, [*args, "--check"]).exit_code == 3
    full = [_call("Bash", "uv run fedcourts query"), _call("mcp__cl__search")]
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(tmp_path, f"c-{i}", engine=Engine.codex, calls=full)
    # Silent with no history: reported, not an alarm.
    report = runner.invoke(app, [*args, "--check"])
    assert report.exit_code == 0 and "0, silent (0)" in report.output
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(
            tmp_path,
            f"old-{i}",
            engine=Engine.codex,
            calls=[*full, _call("web_search_call")],
            run_id="20261001T000000Z",
        )
    assert runner.invoke(app, [*args, "--check"]).exit_code == 1
    _log(tmp_path, "c-0", engine=Engine.codex, calls=[*full, _call("web_search_call")])
    assert runner.invoke(app, [*args, "--check"]).exit_code == 0
    assert runner.invoke(app, ["tool-reach", "--as-of", "yesterday"]).exit_code == 2


def test_a_code_mode_programs_search_call_counts_as_web() -> None:
    # A code-mode model's open-web tool is called from inside the wrapper and
    # the capture lifts no row for it, so the program text is the only trace.
    assert "web" in call_families(_call("exec", "const r = await tools.web__run({q:`x`})"))
    assert call_families(_call("web__run")) == {"web"}
    # Naming the tool is not calling it.
    assert "web" not in call_families(_call("exec", "// web__run is not offered"))


def test_a_failed_call_reaches_no_family_and_an_unread_one_is_neither() -> None:
    for tool in ("WebSearch", "mcp__courtlistener__search", "mcp__websearch__web_search"):
        assert call_families(_call(tool, status="error")) == set()
        assert call_outcome(_call(tool, status="error")) == "failed"
        assert call_outcome(_call(tool, status="ok")) == "answered"
        assert call_outcome(_call(tool)) is None
        assert call_outcome(_call(tool, status="unobserved")) is None
    assert call_families(_call("Bash", "uv run fedcourts query", status="error")) == set()
    assert call_kinds(_call("Bash", "uv run fedcourts query", status="error")) == {
        "shell",
        "corpus-query",
    }
    # The quota turning a call away is an outcome, and not this check's failure.
    throttled = _call("mcp__courtlistener__search", status="throttled")
    assert call_outcome(throttled) == "answered"
    assert call_families(throttled) == {"courtlistener"}
    # A manifest search with no answer in the log is no open-web reach either,
    # while a family whose every row is unread on some engine keeps its rows.
    lifted = _call("mcp__websearch__web_search", status="unobserved")
    assert call_families(lifted) == set()
    assert call_kinds(lifted) == {"web", "websearch"}
    assert call_families(_call("mcp__courtlistener__search", status="unobserved")) == {
        "courtlistener"
    }
    assert call_families(_call("web_search_call", status="unobserved")) == {"web"}


def test_searches_that_all_error_read_as_a_reach_that_stopped(tmp_path: Path) -> None:
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(
            tmp_path,
            f"old-{i}",
            engine=Engine.claude_code,
            calls=[_call("WebSearch", status="ok")],
            run_id="20261001T000000Z",
        )
        # Too few calls with an outcome for a failed share, but none answered.
        calls = [_call("WebSearch", status="error")] if i < 3 else [_call("Bash", "ls")]
        _log(tmp_path, f"new-{i}", engine=Engine.claude_code, calls=calls)
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    (claude,) = reach.actors
    assert claude.family_cells["web"] == 0
    assert (claude.family_failed_calls["web"], claude.family_known_calls["web"]) == (3, 3)
    assert reach.stopped == (("claude-code-baseline", "web"),) and reach.failing == ()


def test_a_tool_that_answers_some_calls_and_fails_most_is_failing(tmp_path: Path) -> None:
    ok = _call("mcp__websearch__web_search", status="ok")
    bad = _call("mcp__websearch__web_search", status="error")
    for i in range(TOOL_REACH_FAILING_MIN_CELLS):
        # Every cell got one answer, so no family reads as unreached.
        _log(tmp_path, f"g-{i}", engine=Engine.gemini, calls=[ok, bad, bad, bad])
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    (gemini,) = reach.actors
    assert gemini.family_cells["websearch"] == TOOL_REACH_FAILING_MIN_CELLS
    assert gemini.family_known_calls["websearch"] == TOOL_REACH_FAILING_MIN_CALLS
    assert gemini.family_failed_calls["websearch"] == 15
    assert gemini.verdict("websearch") == gemini.verdict("web") == "failing"
    assert reach.failing == (("gemini-baseline", "web"), ("gemini-baseline", "websearch"))
    assert reach.alarmed and reach.stopped == ()
    md = render_tool_reach_markdown(reach)
    assert "**Failing:** `gemini-baseline` had 15 of 20 `web` calls fail" in md
    assert "| 15 of 20, failing |" in md and f"{TOOL_REACH_FAILING_MIN_CELLS}, failing (0)" in md


def test_a_failed_share_needs_enough_calls_spread_over_enough_cells(tmp_path: Path) -> None:
    bad = _call("mcp__courtlistener__search", status="error")
    # One cell retrying a malformed call is that cell's trouble.
    _log(tmp_path, "loop", engine=Engine.claude_code, calls=[bad] * 40)
    # Too few calls, though across enough cells.
    for i in range(TOOL_REACH_FAILING_MIN_CELLS):
        _log(tmp_path, f"g-{i}", engine=Engine.gemini, calls=[bad] * 3)
    # Under half failed.
    for i in range(TOOL_REACH_FAILING_MIN_CELLS):
        _log(
            tmp_path,
            f"x-{i}",
            engine=Engine.codex,
            calls=[bad] * 2 + [_call("mcp__courtlistener__search", status="ok")] * 3,
        )
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    assert reach.failing == () and not reach.alarmed
    assert [a.family_failed_cells["courtlistener"] for a in reach.actors] == [1, 5, 5]


def test_one_looping_cell_among_healthy_ones_is_not_a_failing_tool(tmp_path: Path) -> None:
    bad = _call("mcp__courtlistener__search", status="error")
    ok = _call("mcp__courtlistener__search", status="ok")
    _log(tmp_path, "loop", engine=Engine.gemini, calls=[bad] * 40)
    for i in range(TOOL_REACH_FAILING_MIN_CELLS - 1):
        _log(tmp_path, f"fine-{i}", engine=Engine.gemini, calls=[ok])
    (gemini,) = build_tool_reach(tmp_path, as_of=AS_OF).actors
    assert (gemini.family_failed_calls["courtlistener"], gemini.family_failed_cells) == (
        40,
        dict.fromkeys(FAMILIES, 0) | {"courtlistener": 1},
    )
    assert gemini.verdict("courtlistener") == "ok"


def test_the_failed_share_is_read_over_the_windows_last_fortnight(tmp_path: Path) -> None:
    bad = [_call("WebSearch", status="error")] * 4
    for i in range(TOOL_REACH_FAILING_MIN_CELLS):
        # In the window, and before the span the failed share is read over.
        _log(tmp_path, f"c-{i}", engine=Engine.claude_code, calls=bad, run_id="20261115T000000Z")
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    (claude,) = reach.actors
    assert (reach.since, reach.failing_since) == (date(2026, 11, 6), date(2026, 11, 20))
    assert claude.cells == TOOL_REACH_FAILING_MIN_CELLS
    assert claude.family_known_calls["web"] == 0 and reach.failing == ()
    # A window shorter than that span is read whole.
    assert build_tool_reach(tmp_path, as_of=AS_OF, days=7).failing_since == date(2026, 11, 27)
    assert build_tool_reach(tmp_path, as_of=date(2026, 11, 20)).failing == (
        ("claude-code-baseline", "web"),
    )


def test_exactly_half_failed_is_failing(tmp_path: Path) -> None:
    calls = [_call("WebSearch", status="ok")] * 2 + [_call("WebSearch", status="error")] * 2
    for i in range(TOOL_REACH_FAILING_MIN_CELLS):
        _log(tmp_path, f"c-{i}", engine=Engine.claude_code, calls=calls)
    (claude,) = build_tool_reach(tmp_path, as_of=AS_OF).actors
    assert claude.verdict("web") == "failing"


def test_failing_is_read_before_a_zero_and_an_old_error_is_no_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(
            tmp_path,
            f"old-{i}",
            engine=Engine.gemini,
            calls=[_call("google_web_search", status="ok"), _call("Bash", "ls", status="error")],
            run_id="20261001T000000Z",
        )
        _log(
            tmp_path,
            f"new-{i}",
            engine=Engine.gemini,
            calls=[_call("google_web_search", status="error")],
        )
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    (gemini,) = reach.actors
    assert gemini.family_cells["web"] == 0
    assert reach.failing == (("gemini-baseline", "web"),) and reach.stopped == ()
    # A cell whose only shell command failed did not reach the shell.
    assert gemini.history_family_cells["shell"] == 0
    assert gemini.verdict("shell") == "silent"
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path))
    result = CliRunner().invoke(app, ["tool-reach", "--as-of", AS_OF.isoformat(), "--check"])
    assert result.exit_code == 1 and "0, failing" in result.output


def test_a_search_with_no_outcome_in_the_log_is_no_reach_and_says_so(tmp_path: Path) -> None:
    lifted = _call("mcp__websearch__web_search", status="unobserved")
    for i in range(TOOL_REACH_MIN_CELLS):
        _log(
            tmp_path,
            f"old-{i}",
            engine=Engine.codex,
            calls=[_call("web_search_call")],
            run_id="20261001T000000Z",
        )
        _log(tmp_path, f"new-{i}", engine=Engine.codex, calls=[lifted, _call("exec_command")])
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    assert reach.stopped == (("codex-baseline", "web"),)
    md = render_tool_reach_markdown(reach)
    assert (
        f"`codex-baseline` had no answered `web` call ({TOOL_REACH_MIN_CELLS} with no "
        "outcome in the log)"
    ) in md
    assert "**Not judged for failing:** `codex-baseline` on `web`; " in md


def test_calls_with_no_outcome_are_counted_apart_and_never_fail(tmp_path: Path) -> None:
    lifted = _call("mcp__courtlistener__search", status="unobserved")
    for i in range(TOOL_REACH_FAILING_MIN_CELLS):
        _log(tmp_path, f"c-{i}", engine=Engine.codex, calls=[lifted] * 5 + [_call("exec_command")])
    (codex,) = build_tool_reach(tmp_path, as_of=AS_OF).actors
    assert codex.family_unread_calls["courtlistener"] == 25
    assert codex.family_unread_calls["shell"] == TOOL_REACH_FAILING_MIN_CELLS
    assert codex.family_known_calls["courtlistener"] == 0
    assert codex.verdict("courtlistener") == "ok"
    md = render_tool_reach_markdown(build_tool_reach(tmp_path, as_of=AS_OF))
    assert "| 0 of 0; 25 unread |" in md


def test_check_exits_one_on_a_failing_pair(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path))
    calls = [_call("WebSearch", status="ok"), *[_call("WebSearch", status="error")] * 3]
    for i in range(TOOL_REACH_FAILING_MIN_CELLS):
        _log(tmp_path, f"c-{i}", engine=Engine.claude_code, calls=calls)
    result = CliRunner().invoke(app, ["tool-reach", "--as-of", AS_OF.isoformat(), "--check"])
    # Too few cells for a zero to mean anything, and the failed share still alarms.
    assert result.exit_code == 1 and "1 failing pair(s)" in result.output


def test_a_probe_log_names_the_families_it_left_no_call_in(tmp_path: Path) -> None:
    full = [
        _call("WebSearch"),
        _call("mcp__websearch__web_search"),
        _call("mcp__courtlistener__search"),
        _call("Bash", "uv run fedcourts query --help"),
    ]
    _log(tmp_path, "full", engine=Engine.claude_code, calls=full)
    _log(tmp_path, "blind", engine=Engine.codex, calls=full[2:])
    _log(tmp_path, "none", engine=Engine.gemini, calls=[])
    runner = CliRunner()

    def check(name: str) -> tuple[int, str]:
        result = runner.invoke(
            app, ["tool-probe-check", "--log", str(tmp_path / name / "retrieval_log.json")]
        )
        return result.exit_code, result.output

    code, output = check("full")
    assert code == 0 and "no call" not in output
    code, output = check("blind")
    assert code == 1 and "- `web`: no call" in output and "- `shell`: called" in output
    # The exit is the verdict's own, not an exception's that shares its code.
    assert "tool-probe-check: codex made no call in: web" in output
    refused = runner.invoke(
        app, ["tool-probe-check", "--log", str(tmp_path / "blind" / "retrieval_log.json")]
    )
    assert isinstance(refused.exception, SystemExit)
    code, output = check("none")
    assert code == 1 and output.count("`: no call") == len(FAMILIES)
    # A missing or malformed log is no verdict, and says so with its own code.
    assert check("absent")[0] == 2
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "retrieval_log.json").write_text("{}")
    assert check("bad")[0] == 2
    # A call the engine logged as an error reached nothing.
    errored = RetrievalLog.model_validate(
        {
            **read_model(tmp_path / "full" / "retrieval_log.json", RetrievalLog).model_dump(),
            "calls": [
                *(c.model_dump() for c in full[2:]),
                {"tool": "WebSearch", "result_status": "error"},
                {"tool": "mcp__websearch__web_search", "result_status": "error"},
            ],
        }
    )
    assert families_missing(errored) == ("web", "websearch")
    # Nor did a search whose answer never reached the log: a call site lifted
    # from a program says the program asked, and a refused call leaves just that.
    lifted = RetrievalLog.model_validate(
        {
            **read_model(tmp_path / "full" / "retrieval_log.json", RetrievalLog).model_dump(),
            "calls": [
                *(c.model_dump() for c in full[2:]),
                {
                    "tool": "mcp__websearch__web_search",
                    "result_status": "unobserved",
                    "result_capture": "unobserved",
                    "call_source": "code_mode_source",
                },
            ],
        }
    )
    assert families_missing(lifted) == ("web", "websearch")
    # A probe holds every manifest call to that: one the engine did not settle
    # was not run, whichever server it names.
    unsettled = RetrievalLog.model_validate(
        {
            **read_model(tmp_path / "full" / "retrieval_log.json", RetrievalLog).model_dump(),
            "calls": [
                *(c.model_dump() for c in (full[0], full[3])),
                {
                    "tool": "mcp__courtlistener__search",
                    "result_status": "unobserved",
                    "result_capture": "unobserved",
                    "call_source": "code_mode_source",
                },
            ],
        }
    )
    assert families_missing(unsettled) == ("websearch", "courtlistener")
    blind = read_model(tmp_path / "blind" / "retrieval_log.json", RetrievalLog)
    assert families_missing(blind) == ("web", "websearch")
    # The sidecar's search is an open-web route of its own: it covers `web`
    # where the engine's native search made no call.
    sidecar_only = RetrievalLog.model_validate(
        {
            **read_model(tmp_path / "full" / "retrieval_log.json", RetrievalLog).model_dump(),
            "calls": [c.model_dump() for c in full[1:]],
        }
    )
    assert families_missing(sidecar_only) == ()
