"""The first-party web search sidecar: its date bound, budget and provider call."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from fedcourtsai import mcp, tool_reach
from fedcourtsai.cli import app
from fedcourtsai.ids import WEB_SEARCH_SERVER_ID
from fedcourtsai.registry import load_mcp_servers, load_predictors, resolve_mcp_servers
from fedcourtsai.schemas import McpServerConfig, RetrievalCall
from fedcourtsai.web_search import (
    FORWARD,
    WEB_SEARCH_DEPENDENCY_GROUP,
    WEB_SEARCH_KEY_ENV,
    WEB_SEARCH_MAX_RESULTS,
    WEB_SEARCH_SNIPPET_CHARS,
    WEB_SEARCH_TOOL,
    SearchBound,
    SearchBoundError,
    WebSearchService,
    bound_args,
    bound_from_context,
    bound_from_context_file,
    filter_results,
    provider_request,
)

_SERVER = McpServerConfig(
    id="websearch",
    package="fastmcp==4.2.9",
    command="fedcourtsai.web_search",
    token_env="WEB_SEARCH_API_KEY",
    tools=["web_search"],
)
_CL = McpServerConfig(id="courtlistener", package="pkg==1", command="cl-mcp")


def test_a_forward_cell_searches_unbounded() -> None:
    assert bound_from_context({"mode": "forward", "cutoff": "2026-03-04"}) == FORWARD
    assert not FORWARD.bounded


def test_a_replay_cell_is_bounded_by_its_cutoff() -> None:
    bound = bound_from_context({"mode": "replay", "cutoff": "2025-03-04", "cut_kind": "date"})
    assert bound == SearchBound(before=date(2025, 3, 4))


def test_an_arrival_position_cut_puts_the_opening_day_outside_the_bound() -> None:
    bound = bound_from_context(
        {"mode": "replay", "cutoff": "2025-03-04", "cut_kind": "arrival-position"}
    )
    assert bound.before == date(2025, 3, 3)


def test_a_replay_cell_with_no_cutoff_is_refused_not_unbounded() -> None:
    assert bound_from_context({"mode": "replay", "cutoff": None}) == SearchBound(refuse=True)


@pytest.mark.parametrize(
    "context", [{}, {"mode": "live"}, {"mode": "replay", "cutoff": "last tuesday"}]
)
def test_a_context_without_a_usable_mode_or_date_is_an_error(context: dict[str, object]) -> None:
    with pytest.raises(SearchBoundError):
        bound_from_context(context)


def test_an_unreadable_context_file_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(SearchBoundError):
        bound_from_context_file(tmp_path / "absent.json")
    (tmp_path / "list.json").write_text("[]")
    with pytest.raises(SearchBoundError):
        bound_from_context_file(tmp_path / "list.json")
    (tmp_path / "context.json").write_text(json.dumps({"mode": "forward"}))
    assert bound_from_context_file(tmp_path / "context.json") == FORWARD


def test_bound_args_restate_each_bound() -> None:
    assert bound_args(FORWARD) == ["--unbounded"]
    assert bound_args(SearchBound(refuse=True)) == ["--refuse"]
    assert bound_args(SearchBound(before=date(2025, 3, 4))) == ["--before", "2025-03-04"]


def test_a_bounded_request_asks_for_dated_pages_through_the_day_before() -> None:
    body = provider_request("q", 5, SearchBound(before=date(2025, 3, 4)))
    assert body["end_date"] == "2025-03-03"
    assert body["filter_by_published_date"] is True
    assert body["include_published_date"] is True
    unbounded = provider_request("q", 5, FORWARD)
    assert "end_date" not in unbounded and "filter_by_published_date" not in unbounded
    assert unbounded["include_raw_content"] is False


def test_the_bound_is_applied_again_to_what_the_provider_returns() -> None:
    raw = [
        {"url": "https://a.example/1", "title": "before", "published_date": "2025-03-03"},
        {"url": "https://a.example/2", "title": "on the bound", "published_date": "2025-03-04"},
        {"url": "https://a.example/3", "title": "after", "published_date": "2025-06-01T10:00:00Z"},
        {"url": "https://a.example/4", "title": "undated"},
        {"url": "https://a.example/5", "published_date": "Mon, 03 Mar 2025 10:00:00 GMT"},
        {"url": "https://a.example/6", "published_date": "sometime"},
        {"title": "no address", "published_date": "2025-01-01"},
        "not a result",
    ]
    kept, withheld = filter_results(raw, SearchBound(before=date(2025, 3, 4)))
    assert [r["url"] for r in kept] == ["https://a.example/1", "https://a.example/5"]
    assert withheld == 4
    kept, withheld = filter_results(raw, FORWARD)
    assert len(kept) == 6 and withheld == 0
    assert kept[3]["published_date"] is None
    assert filter_results(None, FORWARD) == ([], 0)


def test_a_snippet_is_capped() -> None:
    kept, _ = filter_results([{"url": "https://a.example", "content": "x" * 5000}], FORWARD)
    snippet = kept[0]["snippet"]
    assert snippet is not None and len(snippet) == WEB_SEARCH_SNIPPET_CHARS


def _service(
    handler: httpx.MockTransport | None = None,
    *,
    bound: SearchBound = FORWARD,
    api_key: str | None = "key-123",
    max_calls: int = 3,
) -> tuple[WebSearchService, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def default(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": f"https://a.example/{n}",
                        "title": f"t{n}",
                        "content": "body",
                        "published_date": "2025-01-0" + str(n + 1),
                    }
                    for n in range(9)
                ]
            },
        )

    client = httpx.Client(transport=handler or httpx.MockTransport(default))
    return WebSearchService(api_key=api_key, bound=bound, client=client, max_calls=max_calls), seen


def test_a_search_sends_the_key_as_a_header_and_returns_capped_results() -> None:
    service, seen = _service()
    answer = service.search("  cert grant rate  ", max_results=50)
    assert answer["query"] == "cert grant rate"
    results = answer["results"]
    assert isinstance(results, list) and len(results) == WEB_SEARCH_MAX_RESULTS
    assert answer["searches_remaining"] == 2
    assert "published_before" not in answer
    request = seen[0]
    assert str(request.url) == "https://api.tavily.com/search"
    assert request.headers["Authorization"] == "Bearer key-123"
    assert "key-123" not in request.content.decode()
    assert "key-123" not in json.dumps(answer)


def test_a_replay_answer_names_its_bound_and_what_it_withheld() -> None:
    service, seen = _service(bound=SearchBound(before=date(2025, 1, 4)))
    answer = service.search("q")
    assert json.loads(seen[0].content)["end_date"] == "2025-01-03"
    assert answer["published_before"] == "2025-01-04"
    assert answer["withheld_by_date_bound"] == 6
    results = answer["results"]
    assert isinstance(results, list)
    assert [r["published_date"] for r in results] == ["2025-01-01", "2025-01-02", "2025-01-03"]


def test_the_budget_is_per_cell_and_a_refused_search_spends_none() -> None:
    service, seen = _service(max_calls=2)
    assert "error" in service.search("   ")
    assert "error" in service.search("x" * 401)
    assert "error" not in service.search("one")
    assert service.search("two")["searches_remaining"] == 0
    assert "budget" in str(service.search("three")["error"])
    assert len(seen) == 2


def test_without_a_key_or_a_bound_nothing_is_sent() -> None:
    service, seen = _service(api_key=None)
    assert "not configured" in str(service.search("q")["error"])
    service2, seen2 = _service(bound=SearchBound(refuse=True))
    assert "no cutoff" in str(service2.search("q")["error"])
    assert seen == [] and seen2 == []


def test_a_provider_failure_is_an_error_that_carries_no_provider_text() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text="invalid key key-123")

    def garbage(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>")

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route for Bearer key-123")

    for handler, needle in ((refuse, "HTTP 401"), (garbage, "unreadable"), (down, "ConnectError")):
        service, _ = _service(httpx.MockTransport(handler))
        error = str(service.search("q")["error"])
        assert needle in error and "key-123" not in error


def test_the_sidecar_launch_carries_the_bound_on_argv_and_the_key_in_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(WEB_SEARCH_KEY_ENV, "key-123")
    command, args, env = mcp.web_search_sidecar_launch(
        _SERVER, SearchBound(before=date(2025, 3, 4))
    )
    assert command == "uv"
    assert args == [
        "run",
        "--locked",
        "--group",
        "sidecar",
        "python",
        "-m",
        "fedcourtsai.web_search",
        "--port",
        "8379",
        "--before",
        "2025-03-04",
    ]
    assert env == {WEB_SEARCH_KEY_ENV: "key-123"}
    assert "key-123" not in " ".join(args)
    monkeypatch.delenv(WEB_SEARCH_KEY_ENV)
    assert mcp.web_search_sidecar_launch(_SERVER, FORWARD)[2] == {}
    with pytest.raises(ValueError, match="not the web search server"):
        mcp.web_search_sidecar_launch(_CL, FORWARD)


def test_a_client_config_names_the_web_search_server_only_at_a_sidecar_url() -> None:
    servers = [_CL, _SERVER]
    urls = mcp.sidecar_urls(servers)
    assert urls == {
        "courtlistener": "http://127.0.0.1:8378/mcp",
        "websearch": "http://127.0.0.1:8379/mcp",
    }
    claude = json.loads(mcp.claude_mcp_config(servers, http_urls=urls))
    assert claude["mcpServers"]["websearch"] == {"type": "http", "url": urls["websearch"]}
    assert '[mcp_servers.websearch]\nurl = "http://127.0.0.1:8379/mcp"' in mcp.codex_mcp_config(
        servers, http_urls=urls
    )
    gemini = json.loads(mcp.gemini_mcp_settings(servers, http_urls=urls))
    assert gemini["mcpServers"]["websearch"] == {"httpUrl": urls["websearch"]}
    # With no URL for it the server is left out: nothing spawns it over stdio.
    assert "websearch" not in json.loads(mcp.claude_mcp_config(servers))["mcpServers"]
    assert "websearch" not in mcp.codex_mcp_config(servers)
    assert "websearch" not in json.loads(mcp.gemini_mcp_settings(servers))["mcpServers"]
    assert mcp.sidecar_urls([_CL]) == {"courtlistener": "http://127.0.0.1:8378/mcp"}


def test_the_registry_gives_the_scotus_predictors_the_one_tool() -> None:
    registry = Path("config") / "predictors.yaml"
    manifest = {s.id: s for s in load_mcp_servers(registry)}
    entry = manifest[WEB_SEARCH_SERVER_ID]
    assert entry.tools == [WEB_SEARCH_TOOL]
    assert entry.token_env == WEB_SEARCH_KEY_ENV
    assert entry.command == "fedcourtsai.web_search"
    for predictor in load_predictors(registry):
        resolved = {
            s.id for s in resolve_mcp_servers(list(manifest.values()), predictor.mcp_servers)
        }
        assert (WEB_SEARCH_SERVER_ID in resolved) == (predictor.population == "scotus"), (
            predictor.id
        )


@pytest.mark.parametrize(
    "tool",
    ["mcp__websearch__web_search", "mcp_websearch_web_search", "mcp:websearch:web_search"],
)
def test_a_sidecar_search_counts_as_web_reach_not_courtlistener(tool: str) -> None:
    assert tool_reach.call_families(RetrievalCall(tool=tool, query="q")) == {"web", "websearch"}
    # A search the engine marked failed reached nothing, though it was made there.
    failed = RetrievalCall(tool=tool, query="q", result_capture="captured", result_status="error")
    assert tool_reach.call_families(failed) == set()
    assert tool_reach.call_kinds(failed) == {"web", "websearch"}
    assert tool_reach.call_families(RetrievalCall(tool="mcp__courtlistener__search")) == {
        "courtlistener"
    }


runner = CliRunner()


def _exec_capture(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    captured: dict[str, object] = {}

    def fake_execvpe(command: str, argv: list[str], env: dict[str, str]) -> None:
        captured.update(command=command, argv=argv, env=env)
        raise SystemExit(0)  # exec never returns; the test must not either

    monkeypatch.setattr("fedcourtsai.cli.os.execvpe", fake_execvpe)
    return captured


def _serve(*extra: str, actor: str = "codex-baseline") -> list[str]:
    return ["mcp-serve", "--role", "predictor", "--actor", actor, "--server", "websearch", *extra]


def test_cli_mcp_serve_bounds_the_web_search_sidecar_from_the_cell_context(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = _exec_capture(monkeypatch)
    monkeypatch.setenv(WEB_SEARCH_KEY_ENV, "key-123")
    context = tmp_path / "context.json"
    context.write_text(json.dumps({"mode": "replay", "cutoff": "2025-03-04", "cut_kind": "date"}))
    result = runner.invoke(app, _serve("--context", str(context)))
    assert result.exit_code == 0, result.output
    argv = captured["argv"]
    assert isinstance(argv, list)
    assert argv[-4:] == ["--port", "8379", "--before", "2025-03-04"]
    env = captured["env"]
    assert isinstance(env, dict) and env[WEB_SEARCH_KEY_ENV] == "key-123"
    assert "key-123" not in result.output


def test_cli_mcp_serve_refuses_a_web_search_sidecar_it_cannot_bound(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = _exec_capture(monkeypatch)
    # No bound named, both named, and a context that does not read.
    assert runner.invoke(app, _serve()).exit_code == 2
    context = tmp_path / "context.json"
    context.write_text(json.dumps({"mode": "forward"}))
    assert runner.invoke(app, _serve("--context", str(context), "--unbounded")).exit_code == 2
    assert runner.invoke(app, _serve("--context", str(tmp_path / "absent.json"))).exit_code == 2
    assert captured == {}
    # A probe with no cell behind it serves unbounded, by name.
    assert runner.invoke(app, _serve("--unbounded")).exit_code == 0
    argv = captured["argv"]
    assert isinstance(argv, list) and argv[-1] == "--unbounded"


def test_cli_mcp_serve_keeps_the_bound_options_to_the_web_search_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = _exec_capture(monkeypatch)
    result = runner.invoke(
        app, ["mcp-serve", "--role", "predictor", "--actor", "codex-baseline", "--unbounded"]
    )
    assert result.exit_code == 2 and captured == {}
    # An actor whose manifest does not list the server has none to serve; the
    # sidecar action reads this message to stay quiet about it.
    result = runner.invoke(app, _serve("--unbounded", actor="codex-trial"))
    assert result.exit_code == 2 and "has no manifest server" in result.output


def test_cli_mcp_config_sidecar_names_every_sidecar_the_actor_has() -> None:
    base = ["mcp-config", "--engine", "claude-code", "--role", "predictor"]
    doc = json.loads(runner.invoke(app, [*base, "--actor", "claude-baseline", "--sidecar"]).stdout)
    assert doc["mcpServers"] == {
        "courtlistener": {"type": "http", "url": "http://127.0.0.1:8378/mcp"},
        "websearch": {"type": "http", "url": "http://127.0.0.1:8379/mcp"},
    }
    doc = json.loads(runner.invoke(app, [*base, "--actor", "claude-trial", "--sidecar"]).stdout)
    assert set(doc["mcpServers"]) == {"courtlistener"}
    # Named for CourtListener alone, the config leaves the web search server out.
    doc = json.loads(
        runner.invoke(
            app,
            [
                *base,
                "--actor",
                "claude-baseline",
                "--http-url=courtlistener=http://127.0.0.1:8378/mcp",
            ],
        ).stdout
    )
    assert set(doc["mcpServers"]) == {"courtlistener"}


def test_the_locked_server_library_is_the_one_the_manifest_records() -> None:
    """The sidecar runs from the lockfile's `sidecar` group, and the manifest's
    `package` is what the process digest and every retrieval log record: the
    two must name the same pin."""
    import tomllib  # noqa: PLC0415

    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    group = pyproject["dependency-groups"][WEB_SEARCH_DEPENDENCY_GROUP]
    manifest = {s.id: s for s in load_mcp_servers(Path("config") / "predictors.yaml")}
    assert group == [manifest[WEB_SEARCH_SERVER_ID].package]
    judges = {s.id: s for s in load_mcp_servers(Path("config") / "evaluators.yaml")}
    ours, theirs = manifest[WEB_SEARCH_SERVER_ID], judges[WEB_SEARCH_SERVER_ID]
    assert (theirs.package, theirs.command, theirs.tools) == (
        ours.package,
        ours.command,
        ours.tools,
    )


def test_dependabot_proposes_the_server_library_apart_from_the_python_group() -> None:
    """The pinned library is a process-digest input, so its bump is a
    registration: grouped with the lock-only updates it turns the whole group's
    pull request red on the pin test above, and the other updates wait with it."""
    import tomllib  # noqa: PLC0415

    import yaml  # noqa: PLC0415

    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    (pin,) = pyproject["dependency-groups"][WEB_SEARCH_DEPENDENCY_GROUP]
    name = pin.split("==")[0]
    config = yaml.safe_load(Path(".github/dependabot.yml").read_text(encoding="utf-8"))
    (entry,) = [e for e in config["updates"] if e["package-ecosystem"] == "uv"]
    assert name in entry["groups"]["python"]["exclude-patterns"]
    ignored = [i["dependency-name"] for i in entry.get("ignore", [])]
    assert name not in ignored, "an ignored library's releases are never proposed at all"
