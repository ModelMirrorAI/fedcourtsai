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
    TOOL_REACH_MIN_CELLS,
    build_tool_reach,
    call_families,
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


def _call(tool: str, query: str | None = None) -> RetrievalCall:
    return RetrievalCall(tool=tool, query=query)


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
            run_id="20261110T000000Z",
        )
        _log(tmp_path, f"new-{i}", engine=Engine.codex, calls=[_call("exec_command", "ls")])
    (codex,) = build_tool_reach(tmp_path, as_of=AS_OF).actors
    assert codex.verdict("web") == "stopped"
    assert codex.prior_family_cells["web"] == codex.prior_cells == TOOL_REACH_MIN_CELLS
    reach = build_tool_reach(tmp_path, as_of=AS_OF)
    assert reach.stopped == (("codex-baseline", "web"),)
    md = render_tool_reach_markdown(reach)
    assert f"0, stopped ({TOOL_REACH_MIN_CELLS})" in md
    assert "**Stopped:** `codex-baseline` reached no `web` tool" in md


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
    assert "websearch" in families_missing(lifted)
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
