"""Harness-side retrieval capture from the engines' own transcripts."""

from __future__ import annotations

import base64
import json
import os
import random
import re
import time
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from fedcourtsai import collect, retrieval
from fedcourtsai.blinding import _NEUTRAL_TOOL_CLASSES, mask_retrieval_log, neutral_tool_class
from fedcourtsai.cli import app
from fedcourtsai.mcp import _HTTP_BYPASS_RELEASE
from fedcourtsai.paths import CasePaths
from fedcourtsai.retrieval import (
    _SHAPE_COUNT_CAP,
    carries_redaction,
    distill_codex_shapes,
    parse_claude_retrieval,
    parse_codex_retrieval,
    parse_gemini_retrieval,
)
from fedcourtsai.schemas import (
    _NON_FETCH_TOOLS,
    Engine,
    RetrievalCall,
    RetrievalLog,
    UsageRole,
    normalize_call,
    observed_mcp_conditions,
    self_provisioned_fetches,
    target_blind_fetches,
)
from fedcourtsai.secretscan import redact_credentials
from tests.conftest import FixtureCorpus

runner = CliRunner()

# A synthetic stand-in for a Fernet token, never a real credential: the v1
# version+timestamp header then base64url ciphertext. Seeded from random bytes
# rather than a repeated pattern, because capture-time redaction confirms the
# run's entropy before rewriting it — a patterned blob is prose to the
# redactor, which is the whole point of the confirmation.
_FERNET = "gAAAAAB" + base64.urlsafe_b64encode(
    random.Random(20260804).randbytes(360)
).decode().rstrip("=")


def test_claude_transcript_tool_calls_with_results(tmp_path: Path) -> None:
    transcript = [
        {
            "type": "assistant",
            "timestamp": "2026-07-10T12:00:01Z",
            "message": {
                "content": [
                    {"type": "text", "text": "Searching."},
                    {
                        "type": "tool_use",
                        "id": "toolu_1",
                        "name": "mcp__courtlistener__search",
                        "input": {"q": "chevron deference cert petition", "court": "scotus"},
                    },
                ]
            },
        },
        {
            "type": "user",
            "message": {
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "toolu_1",
                        "content": [{"type": "text", "text": '{"dateFiled": "2023-05-01"}'}],
                    }
                ]
            },
        },
        {"type": "result", "usage": {"input_tokens": 10, "output_tokens": 5}},
    ]
    path = tmp_path / "execution.json"
    path.write_text(json.dumps(transcript))
    calls = parse_claude_retrieval(path)
    assert len(calls) == 1
    call = calls[0]
    assert call.tool == "mcp__courtlistener__search"
    assert call.query == "chevron deference cert petition"
    assert call.params_digest and call.result_digest
    assert call.retrieved_doc_date == "2023-05-01"
    assert call.timestamp == "2026-07-10T12:00:01Z"
    assert call.result_capture == "captured"


def test_claude_transcript_missing_or_garbage_is_empty(tmp_path: Path) -> None:
    assert parse_claude_retrieval(tmp_path / "absent.json") == []
    bad = tmp_path / "bad.json"
    bad.write_text("not json")
    assert parse_claude_retrieval(bad) == []


def test_claude_empty_result_is_captured_and_a_missing_one_is_not(tmp_path: Path) -> None:
    """The distinction the marker exists for, which the digests cannot make.

    Both rows end with a null ``result_digest``: one searched and got an empty
    payload back, the other's result never reached the transcript at all. A
    grader reading only the digest scores them identically and credits the
    second with having surfaced nothing.
    """
    transcript = [
        {
            "type": "assistant",
            "message": {
                "content": [
                    {"type": "tool_use", "id": "toolu_1", "name": "search", "input": {"q": "a"}},
                    {"type": "tool_use", "id": "toolu_2", "name": "search", "input": {"q": "b"}},
                ]
            },
        },
        {
            "type": "user",
            # An answered call whose answer was empty — captured, digest null.
            "message": {"content": [{"type": "tool_result", "tool_use_id": "toolu_1"}]},
        },
    ]
    path = tmp_path / "execution.json"
    path.write_text(json.dumps(transcript))
    calls = parse_claude_retrieval(path)
    assert [call.result_capture for call in calls] == ["captured", "unobserved"]
    assert [call.result_digest for call in calls] == [None, None]


def test_claude_failed_result_is_captured_and_an_id_less_call_is_not(tmp_path: Path) -> None:
    # Both are capture-side facts about the pairing, not about what a tool
    # found: a call that errored was answered and is captured, while a call the
    # engine logged with no id has nothing an answer could pair against.
    transcript = [
        {
            "type": "assistant",
            "message": {
                "content": [
                    {"type": "tool_use", "id": "toolu_1", "name": "search", "input": {"q": "a"}},
                    {"type": "tool_use", "name": "search", "input": {"q": "b"}},
                ]
            },
        },
        {
            "type": "user",
            "message": {
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "toolu_1",
                        "is_error": True,
                        "content": "upstream 502",
                    }
                ]
            },
        },
    ]
    path = tmp_path / "execution.json"
    path.write_text(json.dumps(transcript))
    calls = parse_claude_retrieval(path)
    assert [call.result_capture for call in calls] == ["captured", "unobserved"]


def test_codex_rollout_function_calls(tmp_path: Path) -> None:
    rollout = tmp_path / "sessions" / "2026" / "07" / "10" / "rollout-2026-07-10T12-00-00.jsonl"
    rollout.parent.mkdir(parents=True)
    lines = [
        {
            "timestamp": "2026-07-10T12:00:02Z",
            "type": "response_item",
            "payload": {
                "type": "function_call",
                "name": "shell",
                "call_id": "c1",
                "arguments": json.dumps({"command": ["fedcourts", "query", "--court", "scotus"]}),
            },
        },
        {
            "type": "response_item",
            "payload": {"type": "function_call_output", "call_id": "c1", "output": "3 rows"},
        },
        {
            "type": "response_item",
            "payload": {"type": "token_count", "info": {"total_token_usage": {}}},
        },
    ]
    rollout.write_text("\n".join(json.dumps(line) for line in lines))
    calls = parse_codex_retrieval(tmp_path / "sessions")
    assert len(calls) == 1
    assert calls[0].tool == "shell"
    assert calls[0].result_digest is not None
    assert calls[0].timestamp == "2026-07-10T12:00:02Z"
    assert calls[0].result_capture == "captured"


def test_codex_rollout_captures_hosted_web_search(tmp_path: Path) -> None:
    # The hosted search runs provider-side, so it carries no name, no
    # arguments and no call_id — only an `action`. The leakage grading reads
    # this log, so a search that never lands here is a search nobody can see.
    rollout = tmp_path / "sessions" / "2026" / "07" / "10" / "rollout-2026-07-10T12-00-00.jsonl"
    rollout.parent.mkdir(parents=True)
    lines = [
        {
            "timestamp": "2026-07-10T12:00:05Z",
            "type": "response_item",
            "payload": {
                "id": "ws_1",
                "type": "web_search_call",
                "status": "completed",
                "action": {"type": "search", "query": "cert granted Smith v Jones"},
            },
        },
    ]
    rollout.write_text("\n".join(json.dumps(line) for line in lines))
    calls = parse_codex_retrieval(tmp_path / "sessions")
    assert len(calls) == 1
    assert calls[0].tool == "web_search_call"
    assert calls[0].query == "cert granted Smith v Jones"
    assert calls[0].timestamp == "2026-07-10T12:00:05Z"
    # No call_id to pair an output against, and none is ever emitted: the row
    # says what was asked and cannot say what came back.
    assert calls[0].result_capture == "unobserved"


def test_codex_empty_output_is_captured_and_an_unanswered_call_is_not(tmp_path: Path) -> None:
    # Same pairing rule as the Claude transcript: the output *item*, not its
    # content, is what "captured" asserts. A call the rollout never answered
    # (the engine died mid-turn, say) is unobserved.
    rollout = tmp_path / "sessions" / "2026" / "07" / "10" / "rollout-2026-07-10T12-00-00.jsonl"
    rollout.parent.mkdir(parents=True)
    lines = [
        {
            "type": "response_item",
            "payload": {"type": "function_call", "name": "shell", "call_id": "c1", "input": "{}"},
        },
        {"type": "response_item", "payload": {"type": "function_call_output", "call_id": "c1"}},
        {
            "type": "response_item",
            "payload": {"type": "function_call", "name": "shell", "call_id": "c2", "input": "{}"},
        },
    ]
    rollout.write_text("\n".join(json.dumps(line) for line in lines))
    calls = parse_codex_retrieval(tmp_path / "sessions")
    assert [call.result_capture for call in calls] == ["captured", "unobserved"]
    assert [call.result_digest for call in calls] == [None, None]


def _codex_rollout(tmp_path: Path, *payloads: dict[str, object]) -> Path:
    """A one-session rollout of the given response items; returns its sessions dir."""
    rollout = tmp_path / "sessions" / "2026" / "07" / "10" / "rollout-2026-07-10T12-00-00.jsonl"
    rollout.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        {"timestamp": "2026-07-10T12:00:02Z", "type": "response_item", "payload": payload}
        for payload in payloads
    ]
    rollout.write_text("\n".join(json.dumps(line) for line in lines))
    return tmp_path / "sessions"


def test_codex_mcp_tool_call_pairs_a_separate_output(tmp_path: Path) -> None:
    # The rollout's own MCP spelling, answered by a sibling output item like any
    # other call. This path is unchanged by the inline pairing beside it.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_tool_call",
            "name": "search",
            "server_label": "courtlistener",
            "call_id": "m1",
            "arguments": json.dumps({"q": "qualified immunity"}),
        },
        {
            "type": "mcp_tool_call_output",
            "call_id": "m1",
            "output": '{"count": 2, "dateFiled": "2024-01-02"}',
        },
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.tool == "mcp__courtlistener__search"
    assert call.query == "qualified immunity"
    assert call.result_capture == "captured"
    assert call.result_digest is not None
    assert call.retrieved_doc_date == "2024-01-02"


def test_codex_mcp_call_pairs_the_result_carried_inline(tmp_path: Path) -> None:
    # The Responses API settles an MCP call on the call item — the answer under
    # its own `output`, no `*_output` sibling and no `call_id` to pair one by.
    # Read only by `call_id`, every such row would claim `unobserved` while the
    # transcript held the result.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_call",
            "id": "mcp_1",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "chevron deference"}),
            "output": '{"count": 2, "dateFiled": "2024-01-02"}',
            "error": None,
        },
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.tool == "mcp__courtlistener__search"
    assert call.query == "chevron deference"
    assert call.result_capture == "captured"
    assert call.result_digest is not None
    assert call.retrieved_doc_date == "2024-01-02"


def test_codex_mcp_call_inline_error_is_captured(tmp_path: Path) -> None:
    # A failure that reached the transcript is a captured result: the record
    # says what came back, and what came back was an error.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_call",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "chevron deference"}),
            "output": None,
            "error": "tool call failed: 429 rate limited",
        },
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.result_capture == "captured"
    assert call.result_digest is not None
    assert call.retrieved_doc_date is None


def test_codex_mcp_call_inline_empty_output_is_captured(tmp_path: Path) -> None:
    # The load-bearing half of "presence by value, not truthiness": an empty
    # answer that reached the transcript is captured, and only the marker can
    # say so — its digest is null exactly like an uncaptured call's.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_call",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "chevron deference"}),
            "output": "",
        },
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.result_capture == "captured"
    assert call.result_digest is None


def test_codex_mcp_call_with_no_result_at_all_is_unobserved(tmp_path: Path) -> None:
    # Neither a sibling output nor an inline one: the item never settled, and
    # the row must not borrow the inline path's confidence. Both spellings of
    # "nothing settled" — the fields present and null, and the fields absent.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_call",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "chevron deference"}),
            "output": None,
            "error": None,
        },
        {
            "type": "mcp_call",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "major questions"}),
        },
    )
    calls = parse_codex_retrieval(sessions)
    assert [call.result_capture for call in calls] == ["unobserved", "unobserved"]
    assert [call.result_digest for call in calls] == [None, None]


def test_codex_mcp_call_reads_the_rollout_s_own_field_spellings(tmp_path: Path) -> None:
    # The rollout's record of an MCP call may name the same three things
    # `server` / `tool` / `result` rather than `server_label` / `name` /
    # `output`. Both spellings compose and settle the same way; which one codex
    # actually writes is what a real transcript will say.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_tool_call",
            "tool": "search",
            "server": "courtlistener",
            "arguments": json.dumps({"q": "chevron deference"}),
            "result": '{"count": 2, "dateFiled": "2024-01-02"}',
        },
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.tool == "mcp__courtlistener__search"
    assert normalize_call(call.tool) == "courtlistener.search"
    assert call.result_capture == "captured"
    assert call.result_digest is not None
    assert call.retrieved_doc_date == "2024-01-02"


def test_codex_mcp_sibling_output_outranks_the_inline_field(tmp_path: Path) -> None:
    # The sibling is the pairing wherever it carried anything — an empty string
    # included, which is a captured empty answer and not an absent one.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_tool_call",
            "name": "search",
            "server_label": "courtlistener",
            "call_id": "m1",
            "output": '{"dateFiled": "2024-01-02"}',
        },
        {"type": "mcp_tool_call_output", "call_id": "m1", "output": ""},
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.result_capture == "captured"
    assert call.result_digest is None  # the sibling's empty output, not the inline one
    assert call.retrieved_doc_date is None


def test_codex_mcp_null_sibling_output_defers_to_the_inline_field(tmp_path: Path) -> None:
    # A sibling carrying `null` digests to nothing either way, so reading the
    # item's own result in its place can add a captured result and never
    # overwrite one; the marker is `captured` under both readings.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_tool_call",
            "name": "search",
            "server_label": "courtlistener",
            "call_id": "m1",
            "output": '{"dateFiled": "2024-01-02"}',
        },
        {"type": "mcp_tool_call_output", "call_id": "m1"},
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.result_capture == "captured"
    assert call.result_digest is not None
    assert call.retrieved_doc_date == "2024-01-02"


def test_codex_mcp_name_composes_into_the_rollup_s_mcp_spelling(tmp_path: Path) -> None:
    # The bare `name` an MCP item carries is `search` — indistinguishable from
    # an engine builtin once it is a row. Asserted through the rollup's own
    # normalizer rather than against the string, because what the composition
    # buys is the MCP classification, not the spelling.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_call",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "chevron deference"}),
            "output": "{}",
        },
    )
    (call,) = parse_codex_retrieval(sessions)
    assert normalize_call(call.tool) == "courtlistener.search"
    assert normalize_call("search") is None


_OFFERED = ("courtlistener.read_document", "courtlistener.search", "courtlistener.search_document")


def test_codex_manifest_output_serialized_twice_still_yields_its_doc_date(
    tmp_path: Path,
) -> None:
    # A Codex `function_call_output` carries its output as a string, and for a
    # manifest call that string can be the server's content list already
    # serialized, with the server's own JSON inside a text block. Serialized
    # once more for the scan, the date's quotes are escaped twice, and a pattern
    # tolerating a single backslash leaves every such row undated.
    server_json = json.dumps({"count": 1, "results": [{"dateFiled": "2024-01-02"}]})
    output = json.dumps([{"type": "text", "text": server_json}])
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "function_call",
            "name": "search",
            "namespace": "mcp__courtlistener",
            "call_id": "c1",
            "arguments": json.dumps({"q": "qualified immunity"}),
        },
        {"type": "function_call_output", "call_id": "c1", "output": output},
    )
    (call,) = parse_codex_retrieval(sessions, offered=_OFFERED)
    assert call.tool == "mcp__courtlistener__search"
    assert call.result_capture == "captured"
    assert call.retrieved_doc_date == "2024-01-02"


def test_codex_bare_manifest_name_resolves_against_the_offered_set(tmp_path: Path) -> None:
    # Codex logs a manifest call as a `function_call` under the tool's bare
    # name, the server (where recorded) in `namespace`. Read as logged, the
    # row is a builtin, so the call is missing from the MCP counts and its 429
    # is minted `ok`. The offered set is what tells it from a builtin.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "function_call",
            "name": "search",
            "namespace": "mcp__courtlistener",
            "call_id": "c1",
            "arguments": json.dumps({"case_name": "Bost v. Illinois State Board"}),
        },
        {
            "type": "function_call_output",
            "call_id": "c1",
            "output": "Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled.'}",
        },
    )
    (call,) = parse_codex_retrieval(sessions, offered=_OFFERED)
    assert call.tool == "mcp__courtlistener__search"
    assert normalize_call(call.tool) == "courtlistener.search"
    assert call.result_status == "throttled"
    log = _log([call])
    assert log.throttled_calls == 1
    assert observed_mcp_conditions(log.calls) == [call]
    # The same rollout with no offered set is the pre-fix reading: a builtin,
    # whose throttle text the tool gate never reads.
    (blind,) = parse_codex_retrieval(sessions)
    assert blind.tool == "search"
    assert normalize_call(blind.tool) is None
    assert blind.result_status == "ok"


def test_codex_bare_manifest_name_resolves_without_a_namespace(tmp_path: Path) -> None:
    # The committed rows record no namespace, so the offered set alone decides
    # where exactly one pinned server advertises the name.
    sessions = _codex_rollout(
        tmp_path,
        {"type": "function_call", "name": "read_document", "call_id": "c1", "arguments": "{}"},
        {"type": "function_call_output", "call_id": "c1", "output": "{}"},
    )
    (call,) = parse_codex_retrieval(sessions, offered=_OFFERED)
    assert call.tool == "mcp__courtlistener__read_document"


def test_codex_builtin_names_are_not_resolved(tmp_path: Path) -> None:
    # A name no offered server advertises stays as logged — the shell above
    # all, which is where a codex cell does most of its work.
    sessions = _codex_rollout(
        tmp_path,
        {"type": "function_call", "name": "exec_command", "call_id": "c1", "arguments": "{}"},
        {"type": "function_call_output", "call_id": "c1", "output": "429 Too Many Requests"},
    )
    (call,) = parse_codex_retrieval(sessions, offered=_OFFERED)
    assert call.tool == "exec_command"
    assert normalize_call(call.tool) is None
    assert call.result_status == "ok"


def test_codex_bare_name_two_servers_advertise_resolves_only_by_namespace(
    tmp_path: Path,
) -> None:
    # Two pinned servers advertising one bare name: the namespace picks the
    # server where it names one of them, and without one nothing is guessed.
    offered = ("courtlistener.search", "otherserver.search")
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "function_call",
            "name": "search",
            "namespace": "mcp__otherserver__",
            "call_id": "c1",
            "arguments": "{}",
        },
        {"type": "function_call", "name": "search", "call_id": "c2", "arguments": "{}"},
        {
            "type": "function_call",
            "name": "search",
            "namespace": "mcp__unpinned",
            "call_id": "c3",
            "arguments": "{}",
        },
    )
    assert [call.tool for call in parse_codex_retrieval(sessions, offered=offered)] == [
        "mcp__otherserver__search",
        "search",
        "search",
    ]


def test_codex_namespace_naming_no_offered_server_is_not_overridden(tmp_path: Path) -> None:
    # One offered server advertises the name, but the item's namespace names a
    # different one: the engine's word on the server wins, and the
    # single-server fallback must not attribute the call to the pinned server.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "function_call",
            "name": "search",
            "namespace": "mcp__otherserver",
            "call_id": "c1",
            "arguments": "{}",
        },
        {"type": "function_call", "name": "search", "namespace": "", "call_id": "c2"},
    )
    assert [call.tool for call in parse_codex_retrieval(sessions, offered=_OFFERED)] == [
        "search",
        "mcp__courtlistener__search",
    ]


def test_record_retrieval_resolves_codex_bare_names_against_the_registry(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # End to end through the CLI: the offered set the log snapshots is the one
    # the parse resolved against, so a bare codex manifest call lands in the
    # MCP gate on the committed record.
    sessions = _codex_rollout(
        tmp_path,
        {"type": "function_call", "name": "search", "call_id": "c1", "arguments": "{}"},
        {"type": "function_call_output", "call_id": "c1", "output": "{}"},
    )
    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "codex",
            "--role",
            "predictor",
            "--actor",
            "codex-baseline",
            "--codex-sessions-dir",
            str(sessions),
        ],
    )
    assert result.exit_code == 0, result.output
    log_path = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("codex-baseline", "20260710T120000Z")
    )
    log = RetrievalLog.model_validate_json(log_path.read_text())
    assert "courtlistener.search" in log.mcp_tools
    assert [call.tool for call in log.calls] == ["mcp__courtlistener__search"]


def test_codex_custom_tool_call_pairs_its_output(tmp_path: Path) -> None:
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "custom_tool_call",
            "name": "apply_patch",
            "call_id": "t1",
            "input": "*** Begin Patch",
        },
        {"type": "custom_tool_call_output", "call_id": "t1", "output": "patched"},
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.tool == "apply_patch"
    assert call.result_capture == "captured"
    assert call.result_digest is not None


def _code_mode_call(source: str, output: str, *, call_id: str = "c1") -> list[dict[str, object]]:
    """A code-mode freeform call carrying ``source``, answered by its output item."""
    return [
        {"type": "custom_tool_call", "name": "exec", "call_id": call_id, "input": source},
        {"type": "custom_tool_call_output", "call_id": call_id, "output": output},
    ]


def test_codex_code_mode_lifts_a_nested_manifest_call(tmp_path: Path) -> None:
    # A code-mode model reaches the manifest tools from inside the program its
    # one freeform call carries; those invocations emit no item of their own, so
    # a walk that reads items only records the engine as never having retrieved.
    source = (
        'const r = await tools.mcp__courtlistener__search({type:"o",q:"qualified immunity",'
        'num_results:10}); for (const c of (r.content||[])) { if (c.type==="text") text(c.text); }'
    )
    sessions = _codex_rollout(
        tmp_path, *_code_mode_call(source, '{"count": 2, "dateFiled": "2024-01-02"}')
    )
    freeform, nested = parse_codex_retrieval(sessions)

    # The freeform call keeps its own row: a real builtin invocation.
    assert freeform.tool == "exec"
    assert freeform.call_source == "transcript_item"
    assert normalize_call(freeform.tool) is None
    # The manifest call is lifted beside it, in the spelling a direct item carries.
    assert nested.tool == "mcp__courtlistener__search"
    assert nested.call_source == "code_mode_source"
    assert normalize_call(nested.tool) == "courtlistener.search"
    assert nested.query is not None
    assert "qualified immunity" in nested.query
    # The lift makes the CALL visible and claims nothing about its answer: the
    # combined output belongs to the program, not to any one call inside it.
    assert nested.result_capture == "unobserved"
    assert nested.result_status == "unobserved"
    assert nested.result_digest is None
    assert nested.retrieved_doc_date is None
    # The freeform call's own row still carries what came back.
    assert freeform.result_capture == "captured"
    assert freeform.retrieved_doc_date == "2024-01-02"


def _settled_mcp_event(
    tool: str,
    arguments: dict[str, object],
    *,
    server: str = "websearch",
    item_id: str = "mcp-1",
    result: dict[str, object] | None = None,
    error: str | None = None,
) -> dict[str, object]:
    """The rollout record of an MCP call the engine settled, as codex writes it."""
    item: dict[str, object] = {
        "type": "McpToolCall",
        "id": item_id,
        "server": server,
        "tool": tool,
        "arguments": arguments,
        "status": "failed" if error is not None else "completed",
    }
    if result is not None:
        item["result"] = result
    if error is not None:
        item["error"] = {"message": error}
    return {"type": "item_completed", "thread_id": "t", "turn_id": "u", "item": item}


def _codex_event_rollout(tmp_path: Path, *records: tuple[str, dict[str, object]]) -> Path:
    """A one-session rollout of ``(record type, payload)`` pairs, in order."""
    rollout = tmp_path / "sessions" / "2026" / "07" / "10" / "rollout-2026-07-10T12-00-00.jsonl"
    rollout.parent.mkdir(parents=True, exist_ok=True)
    rollout.write_text(
        "\n".join(
            json.dumps({"timestamp": f"2026-07-10T12:00:{i:02d}Z", "type": kind, "payload": body})
            for i, (kind, body) in enumerate(records)
        )
    )
    return tmp_path / "sessions"


_SEARCH_PROGRAM = (
    "let o=await tools.mcp__websearch__web_search({query,max_results:6});"
    + 'text(o.structuredContent||o.content);text((await tools.exec_command({cmd:"ls"})).output)'
)
_CANCELLED = "MCP tool call cancelled: interactive approval is unavailable in exec mode"


def test_codex_settled_mcp_call_records_a_cancelled_search_as_an_error(tmp_path: Path) -> None:
    # The engine refuses a call it would have to ask about before the server
    # hears of it, and records the refusal on the call. Read from the program
    # alone the row says a search was made; read from the engine's record it
    # says the search failed.
    call, output = _code_mode_call(_SEARCH_PROGRAM, _CANCELLED)
    sessions = _codex_event_rollout(
        tmp_path,
        ("response_item", call),
        (
            "event_msg",
            _settled_mcp_event("web_search", {"query": "Hembree petition"}, error=_CANCELLED),
        ),
        ("response_item", output),
    )
    rows = parse_codex_retrieval(sessions)

    assert [(row.tool, row.call_source) for row in rows] == [
        ("exec", "transcript_item"),
        # The builtin site is still lifted; the manifest site is not, because
        # the engine's record stands for it.
        ("exec_command", "code_mode_source"),
        ("mcp__websearch__web_search", "completed_item"),
    ]
    search = rows[-1]
    assert search.query == "Hembree petition"
    assert search.result_capture == "captured"
    assert search.result_status == "error"
    assert search.result_digest is not None
    assert search.timestamp == "2026-07-10T12:00:01Z"
    assert not collect.code_mode_lift_blind(rows)


def test_codex_settled_mcp_call_records_what_a_search_returned(tmp_path: Path) -> None:
    call, output = _code_mode_call(_SEARCH_PROGRAM, "ok")
    result: dict[str, object] = {
        "content": [{"type": "text", "text": '{"results": [{"dateFiled": "2026-11-03"}]}'}],
        "isError": False,
    }
    sessions = _codex_event_rollout(
        tmp_path,
        ("response_item", call),
        ("event_msg", _settled_mcp_event("web_search", {"query": "q"}, result=result)),
        ("response_item", output),
    )
    search = parse_codex_retrieval(sessions)[-1]

    assert search.call_source == "completed_item"
    assert (search.result_capture, search.result_status) == ("captured", "ok")
    assert search.retrieved_doc_date == "2026-11-03"


def test_codex_settled_mcp_calls_count_invocations_not_call_sites(tmp_path: Path) -> None:
    # One site in a loop, run three times: three settled calls, three rows, and
    # no fourth for the site itself.
    source = "for (const q of qs) await tools.mcp__courtlistener__search({q});"
    call, output = _code_mode_call(source, "ok")
    events = [
        (
            "event_msg",
            _settled_mcp_event(
                "search",
                {"q": f"q{i}"},
                server="courtlistener",
                item_id=f"m{i}",
                result={"content": []},
            ),
        )
        for i in range(3)
    ]
    sessions = _codex_event_rollout(
        tmp_path, ("response_item", call), *events, ("response_item", output)
    )
    rows = parse_codex_retrieval(sessions)

    manifest = [row for row in rows if normalize_call(row.tool) == "courtlistener.search"]
    assert [row.query for row in manifest] == ["q0", "q1", "q2"]
    assert all(row.call_source == "completed_item" for row in manifest)


def test_codex_settled_mcp_call_reads_a_server_flagged_error_and_a_throttle(
    tmp_path: Path,
) -> None:
    flagged: dict[str, object] = {"content": [{"type": "text", "text": "boom"}], "isError": True}
    throttled: dict[str, object] = {
        "content": [{"type": "text", "text": "Rate limit exceeded: HTTP 429: slow down."}],
        "isError": True,
    }
    sessions = _codex_event_rollout(
        tmp_path,
        ("event_msg", _settled_mcp_event("web_search", {"query": "a"}, result=flagged)),
        (
            "event_msg",
            _settled_mcp_event(
                "search", {"q": "b"}, server="courtlistener", item_id="m2", result=throttled
            ),
        ),
    )
    first, second = parse_codex_retrieval(sessions)
    assert first.result_status == "error"
    assert second.result_status == "throttled"


def test_codex_settled_mcp_event_is_not_minted_beside_the_item_it_describes(
    tmp_path: Path,
) -> None:
    # A call the model made as an item of its own is logged as that item and
    # again as the engine's settled record of it; the shared id makes it one row.
    sessions = _codex_event_rollout(
        tmp_path,
        (
            "response_item",
            {
                "type": "function_call",
                "name": "mcp__websearch__web_search",
                "call_id": "call-9",
                "arguments": '{"query": "q"}',
            },
        ),
        (
            "event_msg",
            _settled_mcp_event(
                "web_search", {"query": "q"}, item_id="call-9", result={"content": []}
            ),
        ),
        ("response_item", {"type": "function_call_output", "call_id": "call-9", "output": "[]"}),
    )
    rows = parse_codex_retrieval(sessions)
    assert [(row.tool, row.call_source) for row in rows] == [
        ("mcp__websearch__web_search", "transcript_item")
    ]


def test_codex_item_call_takes_the_failure_its_settled_record_carries(tmp_path: Path) -> None:
    # A direct call the engine refused: the paired output has no error flag,
    # so only the settled record says the call failed.
    sessions = _codex_event_rollout(
        tmp_path,
        (
            "response_item",
            {
                "type": "function_call",
                "name": "mcp__websearch__web_search",
                "call_id": "call-9",
                "arguments": '{"query": "q"}',
            },
        ),
        (
            "event_msg",
            _settled_mcp_event("web_search", {"query": "q"}, item_id="call-9", error=_CANCELLED),
        ),
        (
            "response_item",
            {"type": "function_call_output", "call_id": "call-9", "output": _CANCELLED},
        ),
    )
    (row,) = parse_codex_retrieval(sessions)
    assert (row.call_source, row.result_status) == ("transcript_item", "error")


def test_codex_settled_record_sharing_the_program_call_id_is_still_a_row(
    tmp_path: Path,
) -> None:
    # The freeform parent is never the MCP call, so its id hides no record.
    call, output = _code_mode_call(_SEARCH_PROGRAM, "ok", call_id="p1")
    sessions = _codex_event_rollout(
        tmp_path,
        ("response_item", call),
        (
            "event_msg",
            _settled_mcp_event("web_search", {"query": "q"}, item_id="p1", result={"content": []}),
        ),
        ("response_item", output),
    )
    rows = parse_codex_retrieval(sessions)
    assert ("mcp__websearch__web_search", "completed_item") in [
        (row.tool, row.call_source) for row in rows
    ]


def test_codex_lift_keeps_a_manifest_site_the_engine_recorded_nothing_for(
    tmp_path: Path,
) -> None:
    # Two manifest tools in one program, a settled record for one of them: the
    # other keeps its lifted site, so a call is never dropped for want of a record.
    source = (
        "await tools.mcp__websearch__web_search({query});"
        + "await tools.mcp__courtlistener__search({q});"
    )
    call, output = _code_mode_call(source, "ok")
    sessions = _codex_event_rollout(
        tmp_path,
        ("response_item", call),
        ("event_msg", _settled_mcp_event("web_search", {"query": "q"}, result={"content": []})),
        ("response_item", output),
    )
    rows = parse_codex_retrieval(sessions)
    assert [(row.tool, row.call_source) for row in rows] == [
        ("exec", "transcript_item"),
        ("mcp__courtlistener__search", "code_mode_source"),
        ("mcp__websearch__web_search", "completed_item"),
    ]


@pytest.mark.parametrize(
    "item",
    [
        # Another kind of item: a command the program ran.
        {"type": "CommandExecution", "id": "x", "command": ["ls"], "status": "completed"},
        # An MCP call with nothing settled on it.
        {"type": "McpToolCall", "id": "x", "server": "websearch", "tool": "web_search"},
        # One that names no server.
        {"type": "McpToolCall", "id": "x", "tool": "web_search", "result": {"content": []}},
    ],
)
def test_codex_rollout_without_a_settled_mcp_call_keeps_the_lift(
    tmp_path: Path, item: dict[str, object]
) -> None:
    call, output = _code_mode_call(_SEARCH_PROGRAM, "ok")
    sessions = _codex_event_rollout(
        tmp_path,
        ("response_item", call),
        ("event_msg", {"type": "item_completed", "item": item}),
        ("response_item", output),
    )
    rows = parse_codex_retrieval(sessions)
    assert [(row.tool, row.call_source, row.result_status) for row in rows] == [
        ("exec", "transcript_item", "ok"),
        ("mcp__websearch__web_search", "code_mode_source", "unobserved"),
        ("exec_command", "code_mode_source", "unobserved"),
    ]


def test_codex_code_mode_refuses_to_attribute_one_output_to_several_calls(
    tmp_path: Path,
) -> None:
    # The freeform call returns ONE combined output for the whole program. With
    # several manifest calls in it, no result belongs to any one of them, so
    # each lifted row is unobserved rather than claiming a share it cannot own.
    source = (
        'const a = await tools.mcp__courtlistener__search({q:"chevron"});'
        "const b = await tools.mcp__courtlistener__get_endpoint_item({id:42});"
        'const c = await tools.mcp__courtlistener__analyze_citations({text:"429 U.S. 274"});'
    )
    sessions = _codex_rollout(
        tmp_path, *_code_mode_call(source, '{"count": 1, "dateFiled": "2024-01-02"}')
    )
    freeform, *nested = parse_codex_retrieval(sessions)

    assert freeform.tool == "exec"
    assert [call.tool for call in nested] == [
        "mcp__courtlistener__search",
        "mcp__courtlistener__get_endpoint_item",
        "mcp__courtlistener__analyze_citations",
    ]
    assert all(call.call_source == "code_mode_source" for call in nested)
    assert all(call.result_capture == "unobserved" for call in nested)
    assert all(call.result_status == "unobserved" for call in nested)
    # Nothing may be read out of an output that cannot be split.
    assert all(call.result_digest is None for call in nested)
    assert all(call.retrieved_doc_date is None for call in nested)
    # The combined output still belongs to the freeform call itself.
    assert freeform.result_capture == "captured"


def test_codex_code_mode_reads_a_call_past_the_legible_query_slice(tmp_path: Path) -> None:
    # Nested calls are lifted from the UNTRUNCATED source. Read from the row's
    # own query slice instead, a call sitting past the cut would be invisible —
    # and the transcript it could be recovered from dies with the runner.
    filler = "// " + "padding " * 200
    source = filler + '\nconst r = await tools.mcp__courtlistener__search({q:"late arrival"});'
    assert source.index("tools.mcp__") > 500
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    freeform, nested = parse_codex_retrieval(sessions)

    assert nested.tool == "mcp__courtlistener__search"
    assert nested.query is not None
    assert "late arrival" in nested.query
    # The freeform row's own slice is cut at the width every call shape gets,
    # and the call sits past it — so the lifted row is the only record of it,
    # which is precisely why the lift reads the untruncated source.
    assert freeform.query is not None
    assert len(freeform.query) == 500
    assert "late arrival" not in freeform.query


def test_codex_code_mode_without_a_manifest_call_lifts_nothing(tmp_path: Path) -> None:
    # Most code-mode programs are ordinary work. A parser that invented a row
    # per freeform call would inflate every manifest count with builtin work.
    source = 'const text = await readFile("reasoning.md"); text(text.slice(0, 100));'
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "ok"))
    (freeform,) = parse_codex_retrieval(sessions)

    assert freeform.tool == "exec"
    assert freeform.call_source == "transcript_item"


def test_codex_code_mode_nested_call_arguments_survive_a_parenthesis_in_a_string(
    tmp_path: Path,
) -> None:
    # A citation is full of parentheses, so the argument scan is quote-aware:
    # a naive balance would cut the call short and lose what it asked.
    source = (
        'await tools.mcp__courtlistener__search({q:"Roe v. Wade (1973) (per curiam)",type:"o"});'
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    _, nested = parse_codex_retrieval(sessions)

    assert nested.query is not None
    assert "(per curiam)" in nested.query


def test_codex_code_mode_never_reads_builtin_output_under_a_manifest_name(
    tmp_path: Path,
) -> None:
    """A lifted row must not put builtin text through the throttle predicate.

    The freeform call's output holds whatever else the program did — here a
    file read that recounts a throttle. Scanned under the manifest tool's name
    it would pass the gate `_result_status` keeps such text out of and mint a
    throttled row for a call that may not even have run, into a field decided
    once at parse time and never recomputed.
    """
    source = (
        '// tools.mcp__courtlistener__search({q:"never run"})\n'
        + 'const t = await readFile("notes.md"); text(t);'
    )
    output = "notes.md: Rate limit exceeded: HTTP 429: too many requests today."
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, output))
    freeform, nested = parse_codex_retrieval(sessions)

    assert nested.tool == "mcp__courtlistener__search"
    assert nested.result_status == "unobserved"
    # The builtin row reads its own result, where the gate correctly declines
    # to call a builtin's recounted prose this cell being refused.
    assert freeform.result_status == "ok"
    # And nothing in the log claims a throttle happened: the only manifest row
    # is unobserved, so the count has no denominator to be read against.
    assert _log([freeform, nested]).throttled_calls is None


def test_codex_code_mode_lifts_a_call_site_inside_a_loop_without_claiming_its_count(
    tmp_path: Path,
) -> None:
    # One site can run many times, which is half of why no lifted row carries a
    # result: the output covers every iteration and belongs to none of them.
    source = (
        "for (const id of [1,2,3,4]) { "
        + "await tools.mcp__courtlistener__get_endpoint_item({item_id:id}); }"
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, '{"ok":true}'))
    _, nested = parse_codex_retrieval(sessions)

    assert nested.tool == "mcp__courtlistener__get_endpoint_item"
    assert nested.result_capture == "unobserved"


def test_codex_code_mode_lift_is_a_floor_keyed_on_one_calling_idiom(tmp_path: Path) -> None:
    # A call reached through an alias is not lifted. The count supports "the
    # program asked for these tools" as a floor, which is what the
    # offered-vs-called comparison reads it for — not an execution trace.
    source = (
        "const t = tools.mcp__courtlistener__search; "
        + 'await Promise.all([t({q:"a"}), t({q:"b"})]);'
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    rows = parse_codex_retrieval(sessions)

    assert [row.tool for row in rows] == ["exec"]


def test_codex_code_mode_lifts_a_manifest_call_written_by_quoted_index(tmp_path: Path) -> None:
    # `tools["<name>"](` names its tool as plainly as `tools.<name>(` does, so
    # it lands under the same spelling and in the same offered denominator.
    source = (
        """const a = await tools["mcp__courtlistener__search"]({q:"standing"}); """
        + """const b = await tools['exec_command']({cmd:"ls"}); """
        + """const c = await tools[`mcp__courtlistener__get_docket`]({id: 7});"""
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    lifted = parse_codex_retrieval(sessions)[1:]

    assert [row.tool for row in lifted] == [
        "mcp__courtlistener__search",
        "exec_command",
        "mcp__courtlistener__get_docket",
    ]
    assert all(row.call_source == "code_mode_source" for row in lifted)
    assert normalize_call(lifted[0].tool) == "courtlistener.search"
    assert lifted[0].query is not None and "standing" in lifted[0].query


def test_codex_code_mode_lifts_a_call_by_computed_index_without_naming_it(
    tmp_path: Path,
) -> None:
    # A program that discovers a deferred tool and calls it as
    # `tools[result.name](...)` names the tool only at run time. The row says a
    # tool was called, carries the index expression, and stays out of the
    # manifest counts, because nothing in the source says which tool it was.
    source = (
        'const found = await tools.tool_search({query: "docket search", limit: 8}); '
        + 'const hit = found.tools[0]; const r = await tools[hit.name]({q:"mootness"}); '
        + "const s = await tools[names[0]]({id: 1}); "
        + "const t = await tools[`mcp__${server}__search`]({q: 2});"
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    lifted = parse_codex_retrieval(sessions)[1:]

    assert [row.tool for row in lifted] == [
        "tool_search",
        retrieval.CODE_MODE_COMPUTED_TOOL,
        retrieval.CODE_MODE_COMPUTED_TOOL,
        retrieval.CODE_MODE_COMPUTED_TOOL,
    ]
    computed = lifted[1]
    assert computed.query is not None
    assert computed.query.startswith("[hit.name](")
    assert "mootness" in computed.query
    assert lifted[2].query is not None and lifted[2].query.startswith("[names[0]](")
    assert normalize_call(computed.tool) is None
    assert computed.result_capture == "unobserved"
    assert computed.call_source == "code_mode_source"
    # A computed call is not evidence of a manifest call, so the tripwire that
    # watches the manifest idiom still reports this cell as one to look at.
    assert collect.code_mode_lift_blind(parse_codex_retrieval(sessions))


def test_codex_code_mode_leaves_an_index_that_names_no_engine_tool(tmp_path: Path) -> None:
    # Nothing reserves the name `tools` in agent-authored source. A fixed name
    # that is neither a manifest spelling nor a known builtin is the program's
    # own object, and an index that is not called is not a call.
    source = (
        'const tools = {helper: (x) => x}; tools["helper"](1); '
        + "const first = tools[0]; const n = tools[key]; found.tools[0](1);"
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))

    assert [row.tool for row in parse_codex_retrieval(sessions)] == ["exec"]


def test_codex_code_mode_index_scan_stays_linear_on_a_run_of_spaces(tmp_path: Path) -> None:
    # Agent-authored source in a post-run step: an unclosed index followed by a
    # long run of spaces must cost a scan, not a backtracking search.
    source = "tools[" + " " * 20000 + "x"
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    started = time.monotonic()
    rows = parse_codex_retrieval(sessions)

    assert [row.tool for row in rows] == ["exec"]
    assert time.monotonic() - started < 2.0


def test_codex_code_mode_keeps_a_computed_shell_call_out_of_the_attempt_count(
    tmp_path: Path,
) -> None:
    # A computed row names no tool, so nothing says it ran a command.
    source = 'await tools[name]({cmd: "uv run fedcourts query --court scotus"});'
    sessions = _codex_rollout(tmp_path, *_code_mode_call("//\n" * 300 + source, "{}"))
    rows = parse_codex_retrieval(sessions)

    assert rows[-1].tool == retrieval.CODE_MODE_COMPUTED_TOOL
    assert not collect.attempted_corpus_query(rows[1:])


def test_codex_code_mode_cannot_tell_a_program_local_computed_call_from_the_engines(
    tmp_path: Path,
) -> None:
    # The limit of the computed row, pinned so it is read as one: a computed
    # index on the program's own `tools` object looks the same in source as one
    # on the engine's, so it mints the row too. That is why the row is kept
    # out of every manifest count.
    source = "const tools = {a: (x) => x}; const key = 'a'; tools[key](1);"
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))

    assert [row.tool for row in parse_codex_retrieval(sessions)] == [
        "exec",
        retrieval.CODE_MODE_COMPUTED_TOOL,
    ]


def test_codex_code_mode_argument_scan_tolerates_unbalanced_source(tmp_path: Path) -> None:
    # Agent-authored source may be truncated mid-call. The row still records
    # that the call was made and roughly what it asked.
    source = 'await tools.mcp__courtlistener__search({q:"cut off mid'
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    _, nested = parse_codex_retrieval(sessions)

    assert nested.tool == "mcp__courtlistener__search"
    assert nested.query is not None
    assert "cut off mid" in nested.query


def test_codex_code_mode_rows_reach_the_tool_usage_manifest_counts(tmp_path: Path) -> None:
    """The whole point: a code-mode engine's manifest use becomes countable.

    Gated on the same `normalize_call` predicate every manifest surface keys
    on, so a lifted row lands in the offered denominator exactly as a direct
    item's row does.
    """
    source = (
        'await tools.mcp__courtlistener__search({q:"a"}); '
        + "await tools.mcp__courtlistener__get_endpoint_item({item_id:7});"
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    rows = parse_codex_retrieval(sessions)

    manifest = [row for row in rows if normalize_call(row.tool) is not None]
    assert [normalize_call(row.tool) for row in manifest] == [
        "courtlistener.search",
        "courtlistener.get_endpoint_item",
    ]
    # The builtin wrapper is counted apart from the calls it made.
    assert [row.tool for row in rows if normalize_call(row.tool) is None] == ["exec"]


def test_a_code_mode_log_supplies_no_throttle_denominator(tmp_path: Path) -> None:
    """The invariant that keeps the throttle count a floor, at the derived level.

    Row fields are the mechanism; these two are what gets published. A lifted
    row must never enter `observed_mcp_conditions`, so a code-mode log's
    `throttled_calls` stays null — the state that renders as *capture-blind*
    rather than as a clean zero the engine did not earn.
    """
    source = (
        'await tools.mcp__courtlistener__search({q:"a"}); '
        + "await tools.mcp__courtlistener__get_endpoint_item({item_id:7});"
    )
    sessions = _codex_rollout(
        tmp_path, *_code_mode_call(source, "Rate limit exceeded: HTTP 429: slow down.")
    )
    log = _log(parse_codex_retrieval(sessions))

    assert observed_mcp_conditions(log.calls) == []
    assert log.throttled_calls is None


def test_codex_code_mode_lifts_builtin_calls_beside_manifest_calls(tmp_path: Path) -> None:
    """Both calling idioms are lifted, into one list ordered by the source.

    A code-mode program reaches the engine's builtins through the same `tools`
    object it reaches the manifest through, and its shell is where a corpus
    query and a filing read actually happen. Rows grouped by which pattern
    found them would misreport the order the cell worked in.
    """
    source = (
        'const a = await tools.exec_command({cmd:"uv run fedcourts query --court scotus"}); '
        + 'const b = await tools.mcp__courtlistener__search({q:"chevron"}); '
        + 'const c = await tools.exec_command({cmd:"cat record/snapshot.json"});'
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    freeform, *lifted = parse_codex_retrieval(sessions)

    assert freeform.tool == "exec"
    assert freeform.call_source == "transcript_item"
    assert [call.tool for call in lifted] == [
        "exec_command",
        "mcp__courtlistener__search",
        "exec_command",
    ]
    assert all(call.call_source == "code_mode_source" for call in lifted)
    # Each builtin row carries its own command, which is what makes a
    # corpus-prior attempt made from inside a program legible as the call that
    # made it rather than as a slice of the wrapper's program text.
    assert lifted[0].query is not None
    assert "fedcourts query --court scotus" in lifted[0].query
    assert lifted[2].query is not None
    assert "record/snapshot.json" in lifted[2].query


def test_a_lifted_builtin_call_is_unobserved_and_lowers_coverage(tmp_path: Path) -> None:
    """A lifted builtin claims nothing about its answer, exactly as a manifest one does.

    The freeform call returns one combined output for its whole program; no
    part of it belongs to a given call inside. So each lifted row is
    `unobserved`, and the log-level rate falls to the share of rows the
    transcript itself carried — which is the honest reading of a cell whose
    retrieval capture never saw.
    """
    source = (
        'await tools.exec_command({cmd:"curl -s https://example.test/brief.pdf"}); '
        + 'await tools.exec_command({cmd:"pdftotext brief.pdf -"});'
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, '{"ok":true}'))
    freeform, *lifted = parse_codex_retrieval(sessions)

    assert all(call.result_capture == "unobserved" for call in lifted)
    assert all(call.result_status == "unobserved" for call in lifted)
    assert all(call.result_digest is None for call in lifted)
    assert all(call.retrieved_doc_date is None for call in lifted)
    # The wrapping call's own row still carries what came back for the program.
    assert freeform.result_capture == "captured"
    # One captured row of three: the rate is the transcript-item share.
    assert _log([freeform, *lifted]).result_capture_coverage == pytest.approx(1 / 3)


def test_a_lifted_builtin_call_never_enters_the_manifest_or_throttle_denominators(
    tmp_path: Path,
) -> None:
    """A builtin is not what the manifest offers, lifted or not.

    Every manifest surface gates on `normalize_call`, so a lifted builtin row
    must fall outside it the way a directly-logged builtin item does —
    otherwise the offered-vs-called comparison gains calls no server ever
    advertised, and the throttle denominator gains a row whose text is whatever
    the agent asked its shell to read.
    """
    source = 'await tools.exec_command({cmd:"cat notes.md"});'
    sessions = _codex_rollout(
        tmp_path, *_code_mode_call(source, "notes.md: Rate limit exceeded: HTTP 429: slow down.")
    )
    log = _log(parse_codex_retrieval(sessions))

    assert [call.tool for call in log.calls] == ["exec", "exec_command"]
    assert all(normalize_call(call.tool) is None for call in log.calls)
    assert observed_mcp_conditions(log.calls) == []
    assert log.throttled_calls is None


def test_the_builtin_lift_is_keyed_on_named_tools_not_any_attribute_call(
    tmp_path: Path,
) -> None:
    """The builtin names are enumerated, so a program's own helpers stay out.

    Nothing reserves the name `tools` in agent-authored source. A wildcard over
    every attribute call would mint rows naming tools no engine offers, each
    unobserved by construction and each in the coverage denominator.
    """
    source = (
        "const tools = {myHelper: parseDocket, fetchAll: pull}; "
        + 'tools.myHelper("305"); await tools.fetchAll(["a","b"]); '
        + 'await tools.exec_command({cmd:"ls record"});'
    )
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "{}"))
    rows = parse_codex_retrieval(sessions)

    assert [row.tool for row in rows] == ["exec", "exec_command"]


def test_a_program_that_retrieves_only_through_its_shell_is_not_full_coverage(
    tmp_path: Path,
) -> None:
    """The shape the coverage stat has to stop overstating.

    A code-mode cell that reads five filings and runs a corpus query through
    `exec_command` emits ONE transcript item, whose result is captured. Left
    unlifted, its log reports a handful of captured calls at coverage 1.0 — an
    assertion that the grader saw everything, made over a cell whose retrieval
    capture never saw at all, which is worse than a low number because nothing
    in the log marks it as blind.
    """
    reads = " ".join(
        f'await tools.exec_command({{cmd:"curl -sL https://example.test/filing-{n}.pdf"}});'
        for n in range(5)
    )
    source = reads + ' await tools.exec_command({cmd:"uv run fedcourts query --court scotus"});'
    sessions = _codex_rollout(tmp_path, *_code_mode_call(source, "6 files read"))
    log = _log(parse_codex_retrieval(sessions))

    assert [call.tool for call in log.calls] == ["exec"] + ["exec_command"] * 6
    assert log.result_capture_coverage == pytest.approx(1 / 7)
    # The capture the rate is honest about: the one item the transcript held.
    captured = [call for call in log.calls if call.result_capture == "captured"]
    assert [call.call_source for call in captured] == ["transcript_item"]


# The code-mode lift keys on literals the codex CLI owns rather than this repo:
# the freeform tool's name (`exec`, codex's public code-mode tool name), the
# `tools.` object a program reaches every tool through, and the builtin names
# that object exposes. A codex release that renames any of them fails nothing:
# the parser stops recognizing the item or the call, and a code-mode cell's
# manifest and shell work collapses into no rows at all, which reads in the
# ledger and the tool-usage report as an engine that never retrieved. So the
# literals are recorded against the codex version they were confirmed at, and
# the canary below fails the moment the repository's codex pin moves off it.
CODE_MODE_LITERALS_CONFIRMED_AT = "0.180.0"
# Every spelling of the codex pin the repository carries: the `codex-version`
# input of each codex-action step, and the npm pin of the bare CLI. Both the
# workflows and the composite actions are scanned, so a pin that moves into an
# action is still seen. The value is taken as any token, not only a numeric
# one, so a pin moved into a variable or onto a floating tag (`latest`) is seen
# as a version other than the confirmed one rather than skipped.
_CODEX_PIN_RES = (
    re.compile(r"""\bcodex-version:\s*["']?([^\s"'#]+)"""),
    re.compile(r"""@openai/codex@([^\s"'#]+)"""),
)
_CODEX_ACTION_USE_RE = re.compile(r"\buses:\s*openai/codex-action@")
_CODEX_VERSION_INPUT_RE = re.compile(r"\bcodex-version:\s*\S")
_GITHUB_DIR = Path(__file__).resolve().parents[1] / ".github"
# The one pin every workflow installs from, and the expression a step uses to
# defer to it. A step that defers adds no pin of its own; any other value is
# counted as one, so a literal or a variable re-appearing in a workflow is seen.
_ENGINE_PINS = _GITHUB_DIR.parent / "engines" / "codex" / "package.json"
_DEFERS_TO_THE_PIN = "${{"


def _codex_pins() -> dict[str, list[str]]:
    """Each codex version the repository pins, with the files that pin it."""
    pins: dict[str, list[str]] = {}
    pinned = json.loads(_ENGINE_PINS.read_text())["dependencies"]["@openai/codex"]
    pins.setdefault(pinned, []).append(str(_ENGINE_PINS.relative_to(_GITHUB_DIR.parent)))
    for path in sorted(_GITHUB_DIR.rglob("*.y*ml")):
        text = path.read_text()
        # A codex-action step without `codex-version` runs the action's own
        # default codex, which no pin below would show.
        uses = len(_CODEX_ACTION_USE_RE.findall(text))
        inputs = len(_CODEX_VERSION_INPUT_RE.findall(text))
        assert uses <= inputs, (
            f"{path.name}: {uses} codex-action step(s) but {inputs} `codex-version` input(s) "
            f"— a codex-action step without codex-version runs an unpinned codex"
        )
        for pattern in _CODEX_PIN_RES:
            for match in pattern.finditer(text):
                if match.group(1) == _DEFERS_TO_THE_PIN:
                    continue
                where = str(path.relative_to(_GITHUB_DIR.parent))
                pins.setdefault(match.group(1), []).append(where)
    return {version: sorted(set(files)) for version, files in pins.items()}


def test_the_code_mode_literals_are_confirmed_for_the_pinned_codex_version() -> None:
    pins = _codex_pins()
    assert pins, "no codex version pin found — the canary has nothing to watch"
    assert set(pins) == {CODE_MODE_LITERALS_CONFIRMED_AT}, (
        f"the codex pin moved to {sorted(set(pins) - {CODE_MODE_LITERALS_CONFIRMED_AT})} "
        f"(pinned in {pins}), but the code-mode literals in fedcourtsai/retrieval.py were "
        f"confirmed against codex {CODE_MODE_LITERALS_CONFIRMED_AT}. Before moving "
        f"CODE_MODE_LITERALS_CONFIRMED_AT, re-check at the new codex tag: (1) the code-mode "
        f"freeform tool is still named `exec` and still arrives as a `custom_tool_call` "
        f"(_CODEX_CODE_MODE_TOOL in retrieval.py, CODE_MODE_PARENT_TOOL in collect.py); "
        f"(2) a program still reaches tools as `tools.<name>(` with manifest tools spelled "
        f"`mcp__<server>__<tool>` (_CODE_MODE_CALL_RE); (3) the builtins that object "
        f"exposes are still the ones _CODE_MODE_BUILTIN_RE enumerates; (4) a tool the "
        f"surface holds back is still called by index, `tools[<name>](` "
        f"(_CODE_MODE_INDEX_RE); (5) the rollout still records a settled MCP call as an "
        f"`item_completed` event whose item is a `McpToolCall` with `server`, `tool`, "
        f"`arguments`, `status` and a `result` or an `error` (_codex_completed_mcp_item), "
        f"and an unannotated MCP tool is still refused under the rule "
        f"`mcp.codex_asks_approval` mirrors, neither looser nor tighter (a looser rule would "
        f"run a server's unmarked write tools). The item's type spelling is in the "
        f"CLI's source only: the item-shapes artifact shows keys, never a value. A "
        f"session in the CLI's legacy history mode writes `mcp_tool_call_end` instead, "
        f"which capture does not read. Then dispatch the "
        f"integration `engine-smoke` scenario and read its codex item-shapes artifact "
        f"(`fedcourts codex-item-shapes`), which is what shows a real rollout still "
        f"parses. A rename left unchecked reads as a codex that made no manifest calls."
    )
    # The literals themselves, so a change on the parser's side is the same
    # deliberate act as a change of pin rather than a quiet edit.
    assert retrieval._CODEX_COMPLETED_EVENT == "item_completed"
    assert retrieval._CODEX_COMPLETED_MCP_ITEM == "mcptoolcall"
    assert retrieval._CODEX_CODE_MODE_TOOL == "exec"
    assert collect.CODE_MODE_PARENT_TOOL == retrieval._CODEX_CODE_MODE_TOOL
    assert retrieval._CODE_MODE_CALL_RE.pattern.startswith(r"\btools\.(mcp__")
    assert retrieval._CODE_MODE_BUILTIN_RE.pattern == (
        r"\btools\.(exec_command|write_stdin|apply_patch|view_image|update_plan|tool_search)\s*\("
    )
    assert retrieval._CODE_MODE_INDEX_RE.pattern == (
        r"(?<![.\w$])tools\[((?:[^\[\]]|\[[^\[\]]{0,80}\]){1,200}?)\]\s*\("
    )


# Real codex rollout inputs, reconstructed from committed retrieval logs and
# checked against them: each `params_digest` below is the one the committed
# row carries, so the fixture is the input the engine actually emitted rather
# than a paraphrase of it. The code-mode programs are from
# `data/cases/scotus/73274796/events/evt-order-cvsg-disposition/predictions/
# codex-baseline/20260820T181919Z/` (codex in code mode: every call an `exec`);
# the direct call is from `data/cases/scotus/9526000416/events/
# evt-order-response-requested-disposition/predictions/codex-baseline/
# 20260929T212928Z/` (codex calling `exec_command` as an item of its own, the
# shape its recent cells take). The lifted `exec_command` row the code-mode
# test expects is not in that 2026-08-20 log, whose capture predates the
# builtin lift, so its digest is not asserted.
_REAL_CODE_MODE_SHELL_PROGRAM = (
    'const r = await tools.exec_command({"cmd":"sed -n \'1,260p\' AGENTS.md && '
    + "sed -n '1,320p' .github/prompts/predict.md\","
    + '"workdir":"/home/runner/work/fedcourtsai/fedcourtsai",'
    + '"yield_time_ms":10000,"max_output_tokens":40000});\ntext(r.output);\n'
)
_REAL_CODE_MODE_MANIFEST_PROGRAM = (
    'const result = await tools.mcp__courtlistener__search({type:"o", '
    + 'case_name:"Renteria v. Kane", court:["ca10"], '
    + 'fields:["id","caseName","dateFiled","citation","absolute_url","snippet"], '
    + "num_results:5});\n"
    + "for (const c of (result.content||[])) {\n"
    + '  if (c.type === "text") text(c.text);\n'
    + '  else if (c.type === "image") image(c);\n'
    + "}\n"
)
_REAL_EXEC_COMMAND_ARGUMENTS = (
    '{"cmd":"cat AGENTS.md; cat .github/prompts/predict.md","max_output_tokens":22000}'
)


def test_the_code_mode_canary_parses_a_real_code_mode_rollout(tmp_path: Path) -> None:
    sessions = _codex_rollout(
        tmp_path,
        *_code_mode_call(_REAL_CODE_MODE_SHELL_PROGRAM, "ok", call_id="c1"),
        *_code_mode_call(_REAL_CODE_MODE_MANIFEST_PROGRAM, '{"count": 1}', call_id="c2"),
    )
    calls = parse_codex_retrieval(sessions)

    assert [(call.tool, call.call_source) for call in calls] == [
        ("exec", "transcript_item"),
        ("exec_command", "code_mode_source"),
        ("exec", "transcript_item"),
        ("mcp__courtlistener__search", "code_mode_source"),
    ]
    # The committed rows' own digests: the parents' params, and the lifted
    # manifest call's arguments.
    assert [calls[0].params_digest, calls[2].params_digest, calls[3].params_digest] == [
        "c60f3aac81ed101b",
        "d4f7c5e630bade37",
        "f5d41733b5bbfbe4",
    ]
    assert normalize_call(calls[3].tool) == "courtlistener.search"


def test_the_code_mode_canary_parses_a_real_direct_exec_command_rollout(
    tmp_path: Path,
) -> None:
    # Outside code mode the shell is an item of its own, and nothing is lifted.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "function_call",
            "name": "exec_command",
            "call_id": "d1",
            "arguments": _REAL_EXEC_COMMAND_ARGUMENTS,
        },
        {"type": "function_call_output", "call_id": "d1", "output": "# AGENTS.md"},
    )
    (call,) = parse_codex_retrieval(sessions)

    assert (call.tool, call.call_source, call.result_capture) == (
        "exec_command",
        "transcript_item",
        "captured",
    )
    assert call.params_digest == "c4ecad8c960155fa"


def test_codex_local_shell_call_records_its_command(tmp_path: Path) -> None:
    # No `name` and no `arguments`: the invocation describes itself in `action`,
    # so the row is named by payload type and queried from the command.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "local_shell_call",
            "call_id": "s1",
            "action": {"type": "exec", "command": ["fedcourts", "query", "--court", "scotus"]},
        },
        {"type": "local_shell_call_output", "call_id": "s1", "output": "3 rows"},
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.tool == "local_shell_call"
    assert call.query is not None and "fedcourts" in call.query
    assert call.result_capture == "captured"


def test_gemini_telemetry_tool_calls(tmp_path: Path) -> None:
    telemetry = tmp_path / "telemetry.log"
    events = [
        {
            "attributes": [
                {"key": "event.name", "value": {"stringValue": "gemini_cli.tool_call"}},
                {"key": "event.timestamp", "value": {"stringValue": "2026-07-10T12:00:03Z"}},
                {"key": "function_name", "value": {"stringValue": "search"}},
                {"key": "function_args", "value": {"stringValue": '{"q": "qualified immunity"}'}},
            ]
        },
        {"attributes": [{"key": "input_token_count", "value": {"intValue": "10"}}]},
    ]
    telemetry.write_text("\n".join(json.dumps(event) for event in events))
    calls = parse_gemini_retrieval(telemetry)
    assert len(calls) == 1
    assert calls[0].tool == "search"
    assert calls[0].query == "qualified immunity"
    # The local exporter logs how a call ended and no result payload, so the
    # row is outcome-only — never "returned nothing".
    assert calls[0].result_capture == "outcome_only"
    assert (calls[0].result_digest, calls[0].retrieved_doc_date) == (None, None)


def test_gemini_telemetry_ignores_tool_call_metric_points(tmp_path: Path) -> None:
    # The CLI aims its log AND metric exporters at one outfile, and the tool-call
    # metric's attributes carry `function_name` with no args, no event.name, and
    # no timestamp — re-exported cumulatively every ~10s. Only the real log
    # record counts; the metric points must not become phantom retrievals (they
    # once made up ~90% of a committed log and, sorting first on a null
    # timestamp, could push real calls past the cap).
    telemetry = tmp_path / "telemetry.log"
    real = {
        "attributes": [
            {"key": "event.name", "value": {"stringValue": "gemini_cli.tool_call"}},
            {"key": "event.timestamp", "value": {"stringValue": "2026-07-16T07:35:00Z"}},
            {"key": "function_name", "value": {"stringValue": "run_shell_command"}},
            {"key": "function_args", "value": {"stringValue": '{"command": "fedcourts query"}'}},
        ]
    }
    metric_point = {
        "attributes": [
            {"key": "function_name", "value": {"stringValue": "run_shell_command"}},
            {"key": "success", "value": {"boolValue": True}},
        ]
    }
    events = [real] + [metric_point] * 12  # 12 cumulative re-export flushes
    telemetry.write_text("\n".join(json.dumps(event) for event in events))
    calls = parse_gemini_retrieval(telemetry)
    assert len(calls) == 1  # not 13
    assert calls[0].tool == "run_shell_command"
    assert calls[0].query is not None and calls[0].timestamp == "2026-07-16T07:35:00Z"


def test_record_retrieval_writes_log_with_manifest(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    transcript = [
        {
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": "t1",
                        "name": "mcp__courtlistener__search",
                        "input": {"q": "x"},
                    }
                ]
            },
        }
    ]
    execution = tmp_path / "execution.json"
    execution.write_text(json.dumps(transcript))
    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "claude-code",
            "--role",
            "predictor",
            "--actor",
            "claude-baseline",
            "--mode",
            "forward",
            "--claude-execution-file",
            str(execution),
        ],
    )
    assert result.exit_code == 0, result.output
    destination = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("claude-baseline", "20260710T120000Z")
    )
    log = json.loads(destination.read_text())
    assert log["mode"] == "forward"
    assert log["mcp_servers"] == [
        "courtlistener=courtlistener-api-client[mcp]==1.1.0",
        "websearch=fastmcp==4.2.9",
    ]
    assert "websearch.web_search" in log["mcp_tools"]
    assert log["calls"][0]["tool"] == "mcp__courtlistener__search"
    # The transcript carries the call and no result block for it, so the
    # written artifact says so rather than leaving a reader to infer it from a
    # null digest.
    assert log["calls"][0]["result_capture"] == "unobserved"
    assert log["result_capture_coverage"] == 0.0


def test_record_retrieval_empty_transcript_still_records(fixture_corpus: FixtureCorpus) -> None:
    # "Retrieved nothing" is evidence for the leakage grading, not a skip.
    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "gemini",
            "--role",
            "predictor",
            "--actor",
            "gemini-baseline",
        ],
    )
    assert result.exit_code == 0, result.output
    destination = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("gemini-baseline", "20260710T120000Z")
    )
    written = json.loads(destination.read_text())
    assert written["calls"] == []
    # No call carries a marker, so there is no rate to report: zero-of-zero is
    # not 0.0, which would claim every call went uncaptured.
    assert written["result_capture_coverage"] is None


def test_codex_transcript_credential_is_redacted_at_capture(tmp_path: Path) -> None:
    # A transcript records whatever a tool call carried. `message` is not a
    # query key, so the whole params blob becomes the slice — which is how a
    # token riding in an engine payload reaches the log.
    rollout = tmp_path / "sessions" / "2026" / "07" / "10" / "rollout-2026-07-10T12-00-00.jsonl"
    rollout.parent.mkdir(parents=True)
    rollout.write_text(
        json.dumps(
            {
                "timestamp": "2026-07-10T12:00:02Z",
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "mcp__courtlistener__search",
                    "call_id": "c1",
                    "arguments": json.dumps({"message": _FERNET}),
                },
            }
        )
    )
    calls = parse_codex_retrieval(tmp_path / "sessions")
    assert len(calls) == 1
    query = calls[0].query
    assert query is not None
    assert _FERNET[:40] not in query
    assert "[redacted:fernet-token]" in query
    # The params digest still covers the unredacted payload, so the audit trail
    # keeps its identity even though the text is gone.
    assert calls[0].params_digest is not None


def test_codex_inline_mcp_result_is_redacted_at_capture(tmp_path: Path) -> None:
    # The mirror of the separate-output case for the inline path: an MCP item
    # that both asks and answers on one record must give the row no route a
    # credential can ride. The params reach the log as text and are redacted;
    # the result reaches it only as a digest and a date capture, exactly as a
    # sibling output does — the pairing changed, the treatment did not.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_call",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"message": _FERNET}),
            "output": json.dumps({"token": _FERNET, "dateFiled": "2024-01-02"}),
        },
    )
    (call,) = parse_codex_retrieval(sessions)
    assert call.result_capture == "captured"
    assert call.query is not None
    assert _FERNET[:40] not in call.query
    assert "[redacted:fernet-token]" in call.query
    assert carries_redaction(call)
    # Nothing of the inline result survives as text anywhere in the row.
    assert _FERNET[:40] not in call.model_dump_json()
    assert call.result_digest is not None and call.retrieved_doc_date == "2024-01-02"


def test_capture_redacts_a_credential_sitting_past_the_query_cap(tmp_path: Path) -> None:
    # Redaction runs over the whole candidate, not the kept slice: a token
    # beyond the truncation point must not be a token the next payload
    # ordering promotes into the log.
    transcript = [
        {
            "type": "assistant",
            "timestamp": "2026-07-10T12:00:01Z",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": "toolu_1",
                        "name": "mcp__courtlistener__search",
                        "input": {"q": "cert petition " + "standing doctrine " * 40 + _FERNET},
                    }
                ]
            },
        }
    ]
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(json.dumps(transcript))
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query is not None
    assert len(call.query) <= 500
    assert "gAAAAA" not in call.query


def test_capture_leaves_ordinary_query_text_intact(tmp_path: Path) -> None:
    transcript = [
        {
            "type": "assistant",
            "timestamp": "2026-07-10T12:00:01Z",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": "toolu_1",
                        "name": "mcp__courtlistener__search",
                        "input": {
                            "q": "https://www.courtlistener.com/api/rest/v4/search/"
                            "?q=cited_by%3A12345&type=o&court=scotus"
                        },
                    }
                ]
            },
        }
    ]
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(json.dumps(transcript))
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query == (
        "https://www.courtlistener.com/api/rest/v4/search/?q=cited_by%3A12345&type=o&court=scotus"
    )
    assert call.tool == "mcp__courtlistener__search"


def test_capture_redacts_the_tool_name_and_timestamp(tmp_path: Path) -> None:
    # Every string harvested from a transcript is redacted, not just the query
    # slice: nothing about a transcript guarantees which field a payload lands
    # in, and the log is committed whole.
    transcript = [
        {
            "type": "assistant",
            "timestamp": f"2026-07-10T12:00:01Z {_FERNET}",
            "message": {
                "content": [
                    {"type": "tool_use", "id": "toolu_1", "name": f"tool-{_FERNET}", "input": {}}
                ]
            },
        }
    ]
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(json.dumps(transcript))
    (call,) = parse_claude_retrieval(execution_file)
    assert call.tool == "tool-[redacted:fernet-token]"
    assert call.timestamp == "2026-07-10T12:00:01Z [redacted:fernet-token]"
    assert carries_redaction(call)


def test_capture_bounds_the_work_a_payload_can_ask_for(tmp_path: Path) -> None:
    # A tool call's arguments are unbounded and agent-influenced (a file write
    # carries its whole body), so redaction reads a fixed window rather than
    # however much the payload offers.
    transcript = [
        {
            "type": "assistant",
            "timestamp": "2026-07-10T12:00:01Z",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": "toolu_1",
                        "name": "Write",
                        "input": {"content": "-eyJ" * 200_000},
                    }
                ]
            },
        }
    ]
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(json.dumps(transcript))
    started = time.monotonic()
    (call,) = parse_claude_retrieval(execution_file)
    assert time.monotonic() - started < 10
    assert call.query is not None
    assert len(call.query) <= 500


def test_record_retrieval_reports_the_redaction_count(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    transcript = [
        {
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": "t1",
                        "name": "mcp__courtlistener__search",
                        "input": {"message": _FERNET},
                    }
                ]
            },
        }
    ]
    execution = tmp_path / "execution.json"
    execution.write_text(json.dumps(transcript))
    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "claude-code",
            "--role",
            "predictor",
            "--actor",
            "claude-baseline",
            "--claude-execution-file",
            str(execution),
        ],
    )
    assert result.exit_code == 0, result.output
    # Redaction lets through a run the collect scan would have withheld, so the
    # fact that it fired has to surface somewhere.
    assert "1 redacted" in result.output
    assert "::warning::" in result.output


def test_record_retrieval_takes_its_mode_from_the_cell_context(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The harness-written record, not a workflow constant: provisioning wrote
    # the cell's mode into record/context.json, and --mode-from-context reads
    # it back so the retrieval log cannot assert a mode the cell never had.
    provisioned = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])
    assert provisioned.exit_code == 0, provisioned.output

    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "gemini",
            "--role",
            "predictor",
            "--actor",
            "gemini-baseline",
            "--mode-from-context",
        ],
    )

    assert result.exit_code == 0, result.output
    destination = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("gemini-baseline", "20260710T120000Z")
    )
    assert json.loads(destination.read_text())["mode"] == "forward"


def test_record_retrieval_records_unknown_mode_when_no_context_was_provisioned(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A refused provisioning leaves no context.json; the log must say the mode
    # is unknown rather than assert forward on a cell that was never one.
    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "gemini",
            "--role",
            "predictor",
            "--actor",
            "gemini-baseline",
            "--mode-from-context",
        ],
    )

    assert result.exit_code == 0, result.output
    destination = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("gemini-baseline", "20260710T120000Z")
    )
    assert json.loads(destination.read_text())["mode"] is None


def test_record_retrieval_refuses_an_out_of_vocabulary_context_mode(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The context file sits in the agent's workspace, so its mode is trusted
    # only inside the declared vocabulary: anything else falls back to the
    # caller's word instead of reaching the grader.
    provisioned = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])
    assert provisioned.exit_code == 0, provisioned.output
    context_path = CasePaths(fixture_corpus.data_root, "scotus", 305).cell_context
    tampered = json.loads(context_path.read_text())
    tampered["mode"] = "definitely-not-a-mode"
    context_path.write_text(json.dumps(tampered))

    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "gemini",
            "--role",
            "predictor",
            "--actor",
            "gemini-baseline",
            "--mode",
            "forward",
            "--mode-from-context",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "unknown mode" in result.output
    destination = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("gemini-baseline", "20260710T120000Z")
    )
    assert json.loads(destination.read_text())["mode"] == "forward"


def test_record_retrieval_records_an_out_of_vocabulary_mode_as_unknown(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The caller's own word gets the same treatment as the context file's: the
    # recorded mode keys the leakage and tool-usage cuts, so a mistyped label is
    # recorded as unknown rather than becoming a segment of its own. A warning,
    # never a failure — the harvested calls are the point of the step.
    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "gemini",
            "--role",
            "predictor",
            "--actor",
            "gemini-baseline",
            "--mode",
            "fowrard",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "outside the cell vocabulary" in result.output
    destination = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("gemini-baseline", "20260710T120000Z")
    )
    assert json.loads(destination.read_text())["mode"] is None


def test_retrieval_log_refuses_a_mode_outside_the_vocabulary() -> None:
    # The vocabulary is the schema's, not a convention each writer re-checks: a
    # record claiming any other mode is not a record.
    with pytest.raises(ValidationError):
        RetrievalLog(
            case_id="scotus/305",
            run_id="20260710T120000Z",
            role=UsageRole.predictor,
            actor_id="gemini-baseline",
            engine=Engine.gemini,
            mode="sideways",
        )


def _log(calls: list[RetrievalCall]) -> RetrievalLog:
    """A retrieval log carrying nothing but the calls under test."""
    return RetrievalLog(
        case_id="scotus/305",
        run_id="20260710T120000Z",
        role="predictor",
        actor_id="claude-baseline",
        engine="claude-code",
        calls=calls,
    )


def _captured(count: int) -> list[RetrievalCall]:
    return [RetrievalCall(tool="search", result_capture="captured") for _ in range(count)]


def _unobserved(count: int) -> list[RetrievalCall]:
    return [RetrievalCall(tool="search", result_capture="unobserved") for _ in range(count)]


def test_capture_coverage_is_the_share_of_calls_whose_result_was_seen() -> None:
    assert _log(_captured(1) + _unobserved(3)).result_capture_coverage == 0.25
    assert _log(_captured(2)).result_capture_coverage == 1.0
    # A whole log of provider-side calls: a real rate, and a different fact
    # from "no rate", which is why the null below is not spelled 0.0.
    assert _log(_unobserved(3)).result_capture_coverage == 0.0


def test_capture_coverage_is_null_where_no_call_carries_the_marker() -> None:
    """The committed ledger's shape: rows written before the field existed.

    Recomputing over such a log has to reproduce exactly what the record
    already holds — a null — or reading the ledger would restate it.
    """
    assert _log([]).result_capture_coverage is None
    legacy = _log([RetrievalCall(tool="search"), RetrievalCall(tool="read_file")])
    assert legacy.result_capture_coverage is None
    # Mixed: only marker-carrying rows can be the denominator, because a legacy
    # row is capture-unknown rather than a capture failure.
    mixed = _log([*_captured(1), RetrievalCall(tool="read_file")])
    assert mixed.result_capture_coverage == 1.0


def test_capture_coverage_follows_the_calls_rather_than_a_writers_claim() -> None:
    # Derived, so the rate and the rows cannot disagree in a committed artifact.
    asserted = RetrievalLog(
        case_id="scotus/305",
        run_id="20260710T120000Z",
        role="predictor",
        actor_id="claude-baseline",
        engine="claude-code",
        calls=_unobserved(1),
        result_capture_coverage=1.0,
    )
    assert asserted.result_capture_coverage == 0.0


def test_capture_marker_round_trips_through_the_schema() -> None:
    original = _log(_captured(1) + _unobserved(1))
    payload = json.loads(original.model_dump_json())
    assert payload["calls"][0]["result_capture"] == "captured"
    assert payload["calls"][1]["result_capture"] == "unobserved"
    assert payload["result_capture_coverage"] == 0.5
    assert RetrievalLog.model_validate(payload) == original
    # A record written before the field existed still validates, and reads as
    # capture-unknown rather than as a call whose result went uncaptured.
    legacy = {key: value for key, value in payload.items() if key != "result_capture_coverage"}
    legacy["calls"] = [{"tool": "search"}]
    restored = RetrievalLog.model_validate(legacy)
    assert restored.calls[0].result_capture is None
    assert restored.result_capture_coverage is None


# --- the per-call result condition ---------------------------------------------


def _claude_result_transcript(payload: object, *, is_error: bool = False) -> list[object]:
    """A one-call Claude transcript whose ``tool_result`` carries ``payload``."""
    result: dict[str, object] = {
        "type": "tool_result",
        "tool_use_id": "toolu_1",
        "content": payload,
    }
    if is_error:
        result["is_error"] = True
    return [
        {
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": "toolu_1",
                        "name": "mcp__courtlistener__search",
                        "input": {"q": "chevron deference"},
                    }
                ]
            },
        },
        {"type": "user", "message": {"content": [result]}},
    ]


def _claude_status(
    tmp_path: Path,
    payload: object,
    *,
    is_error: bool = False,
    tool: str = "mcp__courtlistener__search",
) -> RetrievalCall:
    path = tmp_path / "execution.json"
    transcript = _claude_result_transcript(payload, is_error=is_error)
    transcript[0]["message"]["content"][0]["name"] = tool  # type: ignore[index]
    path.write_text(json.dumps(transcript))
    (call,) = parse_claude_retrieval(path)
    return call


# The pinned MCP release's own throttle renderings, quoted from
# `courtlistener/mcp/middleware.py` (the 429 branch of `on_call_tool`, whose
# `{exc}` is `CourtListenerAPIError.__str__` -> `HTTP 429: <detail>`) and
# `courtlistener/mcp/tools/citation_utils.py::format_rate_limit_note`.
_PINNED_RELEASE_THROTTLE_STRINGS = [
    "Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled.'}. For higher "
    + "rate limits, you can upgrade your membership at "
    + "https://donate.free.law/forms/membership",
    "Rate limited by the upstream API. Call `resume_citation_analysis` to retry; set "
    + "`wait=true` to have the server sleep through the rate-limit window.",
    "Rate limited by the upstream API (retry in ~41s, "
    + "wait_until=2026-07-10T12:05:00+00:00). Call `resume_citation_analysis` with "
    + "`wait=true` to have the server sleep through the window.",
]


def test_the_predicate_matches_the_pinned_releases_own_error_strings(tmp_path: Path) -> None:
    """The predicate is keyed to the pinned MCP release, not to a standard.

    These are that release's strings, so a manifest pin bump has to re-read its
    error rendering exactly as the sidecar launch has to re-read its
    constructor. Holding them here makes a bump that changes the wording fail a
    test rather than quietly turn the marker off for every later run — and
    asserting the pin itself keeps that coupling local, so the claim the
    `_THROTTLE_RE` comment makes is checked rather than merely written down.
    """
    assert _HTTP_BYPASS_RELEASE == "courtlistener-api-client[mcp]==1.1.0", (
        "the throttle predicate quotes this release's error rendering; re-read "
        "courtlistener/mcp/middleware.py and citation_utils.py before bumping the pin"
    )
    for rendering in _PINNED_RELEASE_THROTTLE_STRINGS:
        assert _claude_status(tmp_path, rendering).result_status == "throttled", rendering


def test_the_predicate_ignores_the_english_its_phrases_are_made_of(tmp_path: Path) -> None:
    """A manifest tool returns documents, so the gate alone is not enough.

    Both shapes are ordinary in what a search legitimately hands back — the
    first in any rate-regulation opinion, the second in a discovery dispute —
    and each is a substring of a phrase this server does emit. A false positive
    invents starvation in a run that had none, so the alternations carry their
    subject or their status code rather than standing alone.
    """
    for payload in (
        "The Commission found that the rate limited the recovery of prudently incurred costs.",
        "Petitioner served too many requests for admission, and the court so held.",
        "Rate limits are discussed at length in the briefing.",
        "See 429 U.S. 274; the request was denied.",
    ):
        assert _claude_status(tmp_path, payload).result_status == "ok", payload


def test_a_throttled_claude_result_is_marked_and_still_digested(tmp_path: Path) -> None:
    # The shape the pinned CourtListener MCP server renders an upstream 429 as.
    # That evidence lives only in the payload, which the row digests away one
    # line later, so the marker is the last place a starved run stays legible —
    # and the digest is untouched, because this reads the result, not replaces it.
    call = _claude_status(
        tmp_path,
        [
            {
                "type": "text",
                "text": (
                    "Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled.'}. "
                    "For higher rate limits, you can upgrade your membership at "
                    "https://donate.free.law/forms/membership"
                ),
            }
        ],
        is_error=True,
    )
    # Throttled outranks the engine's own error flag: a 429 arrives *as* an
    # error, and which error it is, is the whole point of the field.
    assert call.result_status == "throttled"
    assert call.result_capture == "captured"
    assert call.result_digest is not None


def test_the_citation_tools_partial_throttle_note_is_marked_too(tmp_path: Path) -> None:
    # A result the quota cut short rather than refused outright: the call came
    # back with rows, and the cell still did not get what it asked for.
    call = _claude_status(
        tmp_path,
        "Rate limited by the upstream API (retry in ~41s). Call `resume_citation_analysis`.",
    )
    assert call.result_status == "throttled"


def test_an_ordinary_result_is_ok_and_a_us_reports_429_is_not_a_throttle(
    tmp_path: Path,
) -> None:
    # The predicate is phrase-anchored precisely because what it scans is
    # retrieved legal content, where 429 is an everyday reporter volume. A bare
    # number must never invent starvation in a run that had none.
    call = _claude_status(
        tmp_path,
        [{"type": "text", "text": '{"citation": "429 U.S. 274", "dateFiled": "1977-01-11"}'}],
    )
    assert call.result_status == "ok"
    assert call.retrieved_doc_date == "1977-01-11"


def test_a_builtin_reading_prose_about_throttling_is_not_a_throttle(tmp_path: Path) -> None:
    """The false positive the tool-name gate exists for, and it is not hypothetical.

    A cell's checkout contains this repository — including the very strings the
    predicate looks for, in this file and in `docs/predicted-artifacts.md` — and
    an evaluate cell is *instructed* to read the predictor's `reasoning.md`,
    where a starved cell will have written about being throttled. Ungated, a run
    with no 429 at all commits `throttled_calls >= 1` the moment any cell reads
    one of those, and every downstream count inherits it.
    """
    for builtin in ("Read", "Bash", "run_shell_command", "read_file", "WebFetch"):
        call = _claude_status(
            tmp_path,
            "The MCP server returned `Rate limit exceeded: HTTP 429` for every search, "
            "so this prediction rests on the snapshot alone.",
            tool=builtin,
        )
        assert (call.tool, call.result_status) == (builtin, "ok")
    # The identical payload through a manifest tool is the real thing.
    assert _claude_status(tmp_path, "Rate limit exceeded: HTTP 429").result_status == "throttled"


def test_a_builtin_failure_is_still_an_error_because_the_engine_said_so(tmp_path: Path) -> None:
    # The gate is on the *text* predicate only. `is_error` is a flag the engine
    # set, which no retrieved payload can forge, so it needs no tool gate and a
    # failed builtin is honestly an error rather than a widened `ok`.
    call = _claude_status(tmp_path, "No such file", is_error=True, tool="Read")
    assert call.result_status == "error"


def test_an_engine_marked_failure_is_an_error_not_an_ok(tmp_path: Path) -> None:
    # `ok` claims only "captured, unmarked, unthrottled", so a failure the
    # engine itself flagged must not land there.
    assert _claude_status(tmp_path, "upstream 502", is_error=True).result_status == "error"


def test_an_unanswered_claude_call_has_no_condition_to_read(tmp_path: Path) -> None:
    transcript = [
        {
            "type": "assistant",
            "message": {
                "content": [
                    {"type": "tool_use", "id": "toolu_1", "name": "search", "input": {"q": "a"}}
                ]
            },
        }
    ]
    path = tmp_path / "execution.json"
    path.write_text(json.dumps(transcript))
    (call,) = parse_claude_retrieval(path)
    assert (call.result_capture, call.result_status) == ("unobserved", "unobserved")


def test_a_codex_inline_mcp_error_reads_its_condition_from_the_field(tmp_path: Path) -> None:
    # The Codex counterpart of `is_error`: the item's own `error` field is the
    # engine's word that this came back a failure, so no text sniffing is needed
    # to tell it from an `output` that merely reads badly.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_call",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "chevron deference"}),
            "error": "tool call failed: upstream timeout",
        },
        {
            "type": "mcp_call",
            "call_id": "call_2",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "major questions"}),
            "error": "Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled.'}",
        },
        {
            "type": "mcp_call",
            "call_id": "call_3",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "standing"}),
            "output": '{"results": [], "count": 0}',
        },
    )
    assert [call.result_status for call in parse_codex_retrieval(sessions)] == [
        "error",
        "throttled",
        "ok",
    ]


def _gemini_tool_call(tmp_path: Path, **attributes: object) -> RetrievalCall:
    """Parse one ``gemini_cli.tool_call`` record carrying ``attributes``."""
    telemetry = tmp_path / "telemetry.log"
    record = {
        "event.name": "gemini_cli.tool_call",
        "function_name": "mcp_cl_search",
        "function_args": {"q": "chevron"},
        "event.timestamp": "2026-07-10T12:00:01Z",
        **attributes,
    }
    telemetry.write_text(json.dumps({"attributes": record}))
    (call,) = parse_gemini_retrieval(telemetry)
    return call


def test_a_gemini_call_without_a_logged_outcome_reads_as_the_residual(tmp_path: Path) -> None:
    # A record carrying no `success` at all claims nothing either way, so the
    # status is the wide residual rather than a guess at failure.
    call = _gemini_tool_call(tmp_path)
    assert (call.result_capture, call.result_status) == ("outcome_only", "ok")


def test_a_successful_gemini_call_is_ok(tmp_path: Path) -> None:
    call = _gemini_tool_call(tmp_path, success=True, content_length=812)
    assert (call.result_capture, call.result_status) == ("outcome_only", "ok")


def test_a_failed_gemini_call_is_an_engine_error(tmp_path: Path) -> None:
    # A cancelled or policy-rejected call logs `success` false with no message.
    call = _gemini_tool_call(tmp_path, success=False, decision="reject")
    assert call.result_status == "error"


def test_a_gemini_shell_command_that_exited_non_zero_is_an_error(tmp_path: Path) -> None:
    # The shell tool reports a non-zero exit as a successful call whose data
    # carries `isError`; prompt logging puts that data on the record as JSON.
    call = _gemini_tool_call(
        tmp_path,
        function_name="run_shell_command",
        function_args={"command": "uv run fedcourts query --docket 1"},
        success=True,
        metadata=json.dumps({"exitCode": 2, "isError": True}),
    )
    assert (call.result_capture, call.result_status) == ("outcome_only", "error")


def test_a_gemini_metadata_map_in_otlp_typed_form_is_read(tmp_path: Path) -> None:
    # An OTLP exporter types a map attribute as a kvlist of typed values.
    metadata = {
        "kvlistValue": {
            "values": [
                {"key": "exitCode", "value": {"intValue": "2"}},
                {"key": "isError", "value": {"boolValue": True}},
            ]
        }
    }
    call = _gemini_tool_call(
        tmp_path,
        function_name="run_shell_command",
        function_args={"command": "uv run fedcourts query --docket 1"},
        success=True,
        metadata=metadata,
    )
    assert (call.result_capture, call.result_status) == ("outcome_only", "error")


def test_a_gemini_manifest_tool_error_carrying_a_429_is_throttled(tmp_path: Path) -> None:
    # The pinned server raises an upstream 429 as a tool error; the CLI wraps it
    # with the call's arguments and the server's response parts.
    message = (
        "MCP tool 'search' reported tool error for function call: "
        + '{"name":"mcp_cl_search","args":{"q":"chevron"}} with response: '
        + '[{"functionResponse":{"response":{"isError":true,"content":[{"type":"text",'
        + '"text":"Rate limit exceeded: HTTP 429: daily quota"}]}}}]'
    )
    call = _gemini_tool_call(tmp_path, success=False, error=message, **{"error.message": message})
    assert call.result_status == "throttled"


def test_a_gemini_throttle_phrase_in_the_quoted_arguments_is_not_a_throttle(
    tmp_path: Path,
) -> None:
    # The wrapper quotes the agent's own arguments ahead of the server's
    # response; a search FOR the phrase that failed otherwise is an error.
    message = (
        "MCP tool 'search' reported tool error for function call: "
        + '{"name":"mcp_cl_search","args":{"q":"rate limit exceeded"}} with response: '
        + '[{"functionResponse":{"response":{"isError":true,"content":[{"type":"text",'
        + '"text":"invalid court id"}]}}}]'
    )
    call = _gemini_tool_call(tmp_path, success=False, error=message)
    assert call.result_status == "error"


def test_a_gemini_builtin_error_mentioning_a_throttle_is_not_one(tmp_path: Path) -> None:
    # The throttle reading stays gated on the manifest tool, as on every engine.
    call = _gemini_tool_call(
        tmp_path,
        function_name="read_file",
        function_args={"path": "reasoning.md"},
        success=False,
        error="Rate limit exceeded: HTTP 429",
    )
    assert call.result_status == "error"


def test_a_gemini_outcome_in_otlp_list_form_is_read(tmp_path: Path) -> None:
    telemetry = tmp_path / "telemetry.log"
    telemetry.write_text(
        json.dumps(
            {
                "attributes": [
                    {"key": "event.name", "value": {"stringValue": "gemini_cli.tool_call"}},
                    {"key": "function_name", "value": {"stringValue": "mcp_cl_search"}},
                    {"key": "function_args", "value": {"stringValue": '{"q": "x"}'}},
                    {"key": "success", "value": {"boolValue": False}},
                ]
            }
        )
    )
    (call,) = parse_gemini_retrieval(telemetry)
    assert call.result_status == "error"


def test_an_outcome_only_row_carries_no_result(tmp_path: Path) -> None:
    with pytest.raises(ValidationError, match="outcome_only"):
        RetrievalCall(
            tool="search",
            result_capture="outcome_only",
            result_status="ok",
            result_digest="0123456789abcdef",
        )


def test_the_two_result_markers_may_not_disagree_about_capture() -> None:
    # One fact read twice: a condition is legible exactly when a result was
    # captured, so a row claiming otherwise means the parser is broken.
    with pytest.raises(ValidationError, match="disagree about whether"):
        RetrievalCall(tool="search", result_capture="unobserved", result_status="ok")
    with pytest.raises(ValidationError, match="disagree about whether"):
        RetrievalCall(tool="search", result_capture="captured", result_status="unobserved")
    # A null in either field is the legacy record's capture-unknown, which
    # constrains nothing.
    assert RetrievalCall(tool="search", result_status="ok").result_capture is None


def _throttled(count: int) -> list[RetrievalCall]:
    return [
        RetrievalCall(
            tool="mcp__courtlistener__search", result_capture="captured", result_status="throttled"
        )
        for _ in range(count)
    ]


def _ok(count: int, *, tool: str = "mcp__courtlistener__search") -> list[RetrievalCall]:
    return [
        RetrievalCall(tool=tool, result_capture="captured", result_status="ok")
        for _ in range(count)
    ]


def test_the_log_counts_throttles_over_the_manifest_calls_it_could_read() -> None:
    assert _log(_throttled(2) + _ok(3)).throttled_calls == 2
    # A real zero, and the stronger claim: manifest results were legible, none
    # was a throttle.
    assert _log(_ok(3)).throttled_calls == 0
    # Builtins leave both sides of the count untouched — the same exclusion the
    # per-run note and the corpus rollup apply, so the three cannot disagree.
    assert _log(_throttled(1) + _ok(9, tool="Read")).throttled_calls == 1


def test_a_condition_blind_log_reports_no_throttle_count_at_all() -> None:
    # The distinction the whole field turns on. A Gemini cell's every result is
    # unobserved, so a 0 here would assert a clean run out of a blind one.
    blind = _log(
        [
            RetrievalCall(
                tool="mcp_courtlistener_search",
                result_capture="unobserved",
                result_status="unobserved",
            )
            for _ in range(4)
        ]
    )
    assert blind.throttled_calls is None
    assert blind.result_capture_coverage == 0.0
    # As are an empty log and one written before the field existed.
    assert _log([]).throttled_calls is None
    assert _log([RetrievalCall(tool="mcp__courtlistener__search")]).throttled_calls is None
    # And a cell that called only builtins: it read plenty and could not have
    # been throttled by this quota, which is not the same as a clean cell.
    assert _log(_ok(6, tool="Read")).throttled_calls is None


def test_the_count_survives_the_blinding_masks_respelling_of_the_tool() -> None:
    """A staged log is still a RetrievalLog, and revalidating it re-derives this.

    `mask_retrieval_log` rewrites each call's `tool` to its engine-neutral
    class, so a gate that only knew the engines' own spellings would read every
    staged manifest call as a builtin and null a count the mask is not supposed
    to touch — the blinded view would then disagree with the committed log about
    a number, which is exactly what the mask exists not to do.
    """
    masked = neutral_tool_class("mcp__courtlistener__search")
    assert masked == "mcp:courtlistener:search"
    assert normalize_call(masked) == "courtlistener.search"
    staged = _log(
        [
            *_throttled(1),
            RetrievalCall(tool=masked, result_capture="captured", result_status="throttled"),
            RetrievalCall(tool=masked, result_capture="captured", result_status="ok"),
        ]
    )
    assert staged.throttled_calls == 2


def test_the_blinding_mask_drops_call_provenance() -> None:
    """Only one engine reaches its tools from inside a freeform call.

    So a row marked as lifted from such a call's source names the candidate on
    the grader's own reading path — the very thing respelling the tool exists to
    prevent. The grading reads a lifted row exactly as a direct one, so
    withholding provenance costs it nothing, and a dropped value reads as the
    same null a pre-marker record carries.
    """
    log = _log(
        [
            RetrievalCall(tool="mcp__courtlistener__search", call_source="code_mode_source"),
            RetrievalCall(tool="exec", call_source="transcript_item"),
        ]
    )
    masked = mask_retrieval_log(
        json.loads(log.model_dump_json()), alias="candidate-a", pattern=re.compile(r"(?!x)x")
    )
    assert all("call_source" not in call for call in masked["calls"])
    # The rest of the contract is unchanged: the mask still stages the calls
    # one-for-one, and a dropped value reads back as provenance-unknown.
    assert len(masked["calls"]) == 2
    assert all(RetrievalCall.model_validate(call).call_source is None for call in masked["calls"])


def test_the_throttle_count_follows_the_calls_rather_than_a_writers_claim() -> None:
    asserted = RetrievalLog(
        case_id="scotus/305",
        run_id="20260710T120000Z",
        role="predictor",
        actor_id="claude-baseline",
        engine="claude-code",
        calls=_ok(2),
        throttled_calls=7,
    )
    assert asserted.throttled_calls == 0


def test_the_condition_marker_round_trips_through_the_schema() -> None:
    original = _log(_throttled(1) + _ok(1))
    payload = json.loads(original.model_dump_json())
    assert [call["result_status"] for call in payload["calls"]] == ["throttled", "ok"]
    assert payload["throttled_calls"] == 1
    assert RetrievalLog.model_validate(payload) == original
    # A record written before the field existed still validates and reads as
    # condition-unknown rather than as a cell nothing ever turned away.
    legacy = {key: value for key, value in payload.items() if key != "throttled_calls"}
    legacy["calls"] = [{"tool": "search", "result_capture": "captured"}]
    restored = RetrievalLog.model_validate(legacy)
    assert restored.calls[0].result_status is None
    assert restored.throttled_calls is None


# --- the transcript's own item shapes ------------------------------------------


def test_codex_shape_distillation_keeps_types_and_keys_and_drops_every_value(
    tmp_path: Path,
) -> None:
    # The verification lever for the Codex parsing above: what an item's type
    # and field spellings actually are, from a real transcript, without
    # republishing a line of what the cell retrieved.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "mcp_call",
            "name": "search",
            "server_label": "courtlistener",
            "arguments": json.dumps({"q": "qualified immunity"}),
            "output": "Roe v. Wade, 410 U.S. 113",
            "error": None,
        },
    )
    distillation = distill_codex_shapes(sessions)
    assert distillation["files"] == 1
    assert distillation["records"] == 1
    (shape,) = distillation["shapes"]
    assert shape["count"] == 1
    assert shape["record_type"] == "response_item"
    assert shape["record_keys"] == ["payload", "timestamp", "type"]
    assert shape["payload_type"] == "mcp_call"
    assert shape["payload_shape"] == {
        "arguments": "string",
        "error": "null",
        "name": "string",
        "output": "string",
        "server_label": "string",
        "type": "string",
    }
    # The security property, asserted over the whole artifact rather than a
    # field at a time: no value the transcript carried reaches the output.
    rendered = json.dumps(distillation)
    for value in ("qualified immunity", "Roe v. Wade", "courtlistener", "search"):
        assert value not in rendered


def test_codex_shape_distillation_counts_repeats_and_walks_two_levels(tmp_path: Path) -> None:
    sessions = _codex_rollout(
        tmp_path,
        {"type": "function_call", "call_id": "c1", "arguments": "{}"},
        {"type": "function_call", "call_id": "c2", "arguments": "{}"},
        {
            "type": "message",
            "content": [{"type": "output_text", "text": "the model's prose"}],
            "meta": {"nested": {"deeper": "unreachable"}},
        },
    )
    shapes = {shape["payload_type"]: shape for shape in distill_codex_shapes(sessions)["shapes"]}
    # Identical items collapse to one shape with a count, so a long transcript
    # distils to a short artifact.
    assert shapes["function_call"]["count"] == 2
    # One level into an array's elements, and no further: the third level is
    # the type name alone, which is what keeps a nested payload's text out.
    assert shapes["message"]["payload_shape"]["content"] == [{"text": "string", "type": "string"}]
    assert shapes["message"]["payload_shape"]["meta"] == {"nested": "object"}


def test_codex_shape_distillation_screens_a_data_shaped_key(tmp_path: Path) -> None:
    # A key name is emitted verbatim where it is identifier-shaped, so an
    # object keyed by content rather than by schema is the single path by which
    # transcript content could reach the output at all. The screen refuses what
    # does not fit an identifier: spacing, punctuation, a path, a trailing
    # newline (which is why the match is anchored at both ends).
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "custom_tool_call",
            "input": {"petitioner asked whether X": 1},
            "output": {"/opinion/12345/roe-v-wade/": "granted"},
            "meta": {"docket_no\n": "22-1234"},
        },
    )
    (shape,) = distill_codex_shapes(sessions)["shapes"]
    assert shape["payload_shape"]["input"] == {"<non-identifier>": "number"}
    assert shape["payload_shape"]["output"] == {"<non-identifier>": "string"}
    assert shape["payload_shape"]["meta"] == {"<non-identifier>": "string"}
    assert "roe-v-wade" not in json.dumps(shape)


def test_codex_shape_distillation_admits_an_identifier_shaped_data_key(tmp_path: Path) -> None:
    # The residual, pinned rather than pretended away: the screen bounds the
    # data-keyed path, it does not close it. A bare slug and a dotted phrase
    # ARE identifier-shaped, so a key made of retrieved content in those forms
    # crosses into the artifact verbatim, up to 64 characters. Read a published
    # distillation knowing that; it is not proof that no retrieved token
    # appears in it. What holds unconditionally is the other half — no *value*
    # is ever emitted, only its JSON type name.
    sessions = _codex_rollout(
        tmp_path,
        {
            "type": "custom_tool_call",
            "input": {"roe-v-wade": 1, "Petitioner.confidential.sealed.brief": 2},
        },
    )
    (shape,) = distill_codex_shapes(sessions)["shapes"]
    assert shape["payload_shape"]["input"] == {
        "Petitioner.confidential.sealed.brief": "number",
        "roe-v-wade": "number",
    }


def test_codex_shape_distillation_caps_the_shapes_it_retains(tmp_path: Path) -> None:
    # A transcript is agent-influenced input: an item stream whose keys vary
    # per record has as many distinct shapes as records, so the artifact's size
    # would be the agent's to choose. Past the cap the counting continues and
    # the shapes stop, and the output says so rather than reading as a complete
    # census.
    payloads: list[dict[str, object]] = [
        {"type": f"item_{index}"} for index in range(_SHAPE_COUNT_CAP + 25)
    ]
    sessions = _codex_rollout(tmp_path, *payloads)
    distillation = distill_codex_shapes(sessions)
    assert len(distillation["shapes"]) == _SHAPE_COUNT_CAP
    assert distillation["records"] == _SHAPE_COUNT_CAP + 25
    assert distillation["truncated"] is True
    assert distillation["shapes_dropped"] == 25


def test_codex_shape_distillation_reads_every_session_and_tolerates_a_missing_tree(
    tmp_path: Path,
) -> None:
    # Every rollout in the tree, unlike the parser's newest-only read: the
    # question a distillation answers is which shapes the engine emits at all.
    sessions = _codex_rollout(tmp_path, {"type": "function_call", "call_id": "c1"})
    older = sessions / "2026" / "07" / "09" / "rollout-2026-07-09T12-00-00.jsonl"
    older.parent.mkdir(parents=True)
    older.write_text(
        json.dumps({"timestamp": "x", "type": "response_item", "payload": {"type": "reasoning"}})
        + "\nnot json at all\n"
    )
    distillation = distill_codex_shapes(sessions)
    assert distillation["files"] == 2
    assert {shape["payload_type"] for shape in distillation["shapes"]} == {
        "function_call",
        "reasoning",
    }
    # Instrumentation never fails the run it observes.
    assert distill_codex_shapes(tmp_path / "absent") == {
        "files": 0,
        "records": 0,
        "truncated": False,
        "shapes_dropped": 0,
        "shapes": [],
    }


def test_codex_item_shapes_command_writes_the_distillation(tmp_path: Path) -> None:
    sessions = _codex_rollout(tmp_path, {"type": "function_call", "call_id": "c1"})
    out = tmp_path / "artifact" / "codex-item-shapes.json"
    result = runner.invoke(
        app,
        ["codex-item-shapes", "--sessions-dir", str(sessions), "--out", str(out)],
    )
    assert result.exit_code == 0, result.output
    assert "1 file(s), 1 record(s), 1 distinct shape(s)" in result.output
    assert json.loads(out.read_text())["shapes"][0]["payload_type"] == "function_call"


def test_codex_item_shapes_command_survives_a_cell_that_never_ran(tmp_path: Path) -> None:
    # The step runs `if: always()`, so a failed or unstarted cell reaches it
    # with no sessions tree; an empty distillation is the honest answer, and
    # exit 0 leaves the smoke's verdict exactly where the cell put it.
    out = tmp_path / "codex-item-shapes.json"
    result = runner.invoke(
        app,
        ["codex-item-shapes", "--sessions-dir", str(tmp_path / "absent"), "--out", str(out)],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(out.read_text()) == {
        "files": 0,
        "records": 0,
        "truncated": False,
        "shapes_dropped": 0,
        "shapes": [],
    }


def test_codex_item_shapes_command_reports_a_truncated_distillation(tmp_path: Path) -> None:
    # The marker reaches the run log too, not only the artifact: a capped
    # distillation read as a complete census is the wrong reading of it.
    payloads: list[dict[str, object]] = [
        {"type": f"item_{index}"} for index in range(_SHAPE_COUNT_CAP + 2)
    ]
    sessions = _codex_rollout(tmp_path, *payloads)
    out = tmp_path / "codex-item-shapes.json"
    result = runner.invoke(
        app,
        ["codex-item-shapes", "--sessions-dir", str(sessions), "--out", str(out)],
    )
    assert result.exit_code == 0, result.output
    assert "2 record(s) past the shape cap" in result.output
    assert json.loads(out.read_text())["truncated"] is True


# --- self-provisioned filing fetches -------------------------------------------

_BIO_PDF = (
    "https://www.supremecourt.gov/DocketPDF/25/25-901/412472/" + "20260602165555690_StateBOR.pdf"
)


def _row(tool: str, query: str) -> RetrievalCall:
    return RetrievalCall(tool=tool, query=query)


def test_a_filing_fetch_counts_and_a_search_for_the_same_filing_does_not() -> None:
    # The comparability defect this records: the provisioned document set is
    # every predictor's guaranteed-common input, so a cell that pulls a brief
    # the record did not carry has been run on different information from the
    # cell beside it. A *search* is not that — it retrieved no filing text, and
    # on the one engine that spells a hosted search with a bare URL as its query
    # the row carries no result either way.
    fetched = [
        _row("Bash", f'curl -sL -o /tmp/bio.pdf "{_BIO_PDF}" && pdftotext /tmp/bio.pdf -'),
        _row("exec_command", f'{{"cmd": "curl -fsSL \'{_BIO_PDF}\' | pdftotext -layout - -"}}'),
        _row("WebFetch", f"{_BIO_PDF}"),
        _row("web_fetch", f"{_BIO_PDF}"),
    ]
    assert self_provisioned_fetches(fetched) == fetched

    searched = [
        _row("WebSearch", "supreme court 25-901 brief in opposition Washington"),
        _row("web_search_call", _BIO_PDF),
        _row("google_web_search", f"site.supremecourt.gov {_BIO_PDF}"),
        _row("mcp__courtlistener__search", '{"q": "Garcia v. Hobbs certiorari"}'),
        _row("search", '{"query": "25-901 brief in opposition"}'),
        # A *manifest* search is held out on the same ground as an engine's own,
        # even with the filing URL as its query: a search asks a question and a
        # fetch takes a document, and `search` means that in either vocabulary.
        _row("mcp__courtlistener__search", f'{{"q": "{_BIO_PDF}"}}'),
        _row("mcp__courtlistener__search_document", f'{{"q": "{_BIO_PDF}"}}'),
    ]
    assert self_provisioned_fetches(searched) == []
    # A manifest tool that is not a search is a retrieval channel, so a filing
    # URL in its params is a fetch.
    pulled = _row("mcp__courtlistener__read_document", f'{{"url": "{_BIO_PDF}"}}')
    assert self_provisioned_fetches([pulled]) == [pulled]


def test_a_fetch_whose_slice_names_no_address_is_target_blind() -> None:
    # A prompted fetch captured before the URL-first slice rule kept its prompt
    # alone, so what it fetched cannot be read off the row; any fetch-tool row
    # naming no address is in that class, while one naming any address — a
    # filing or not — has a legible target.
    blind = [
        _row("WebFetch", "Summarize the brief in opposition's main arguments"),
        RetrievalCall(tool="web_fetch"),
    ]
    legible = [
        _row("WebFetch", f"{_BIO_PDF}\nSummarize the brief in opposition"),
        _row("web_fetch", "Read https://www.supremecourt.gov/orders/courtorders/x.pdf"),
        # Not a dedicated fetch tool, so never in this class whatever it names.
        _row("Bash", "ls record/documents"),
        _row("WebSearch", "brief in opposition 25-901"),
    ]
    assert target_blind_fetches([*blind, *legible]) == blind


def test_a_fetch_off_the_filing_trees_is_not_a_self_provisioned_filing() -> None:
    # The Court serves more than the parties' filings, and none of the rest is
    # a document the provisioned set was short of: an opinion and an order are
    # the Court's own output, the rules are the rulebook, and the docket sheet
    # is already in the record. A non-court host is not one either.
    off_tree = [
        _row("Bash", "curl -sL https://www.supremecourt.gov/opinions/24pdf/23-477_2cp3.pdf"),
        _row("Bash", "curl -sL https://www.supremecourt.gov/orders/courtorders/092926zor.pdf"),
        _row("Bash", "curl -sL https://www.supremecourt.gov/ctrules/2023RulesoftheCourt.pdf"),
        _row("Bash", "curl -sL https://www.supremecourt.gov/docket/docketfiles/html/public/"),
        _row("WebFetch", "https://www.scotusblog.com/2026/09/relist-watch/"),
        _row("WebFetch", "https://www.courtlistener.com/api/rest/v4/dockets/?docket_number=25-901"),
    ]
    assert self_provisioned_fetches(off_tree) == []
    # RECAP's document store is the same class of object as the Court's own
    # filing tree, so it counts wherever a cell reaches it.
    recap = _row("WebFetch", "https://storage.courtlistener.com/recap/gov.uscourts.ca9.1/1.0.pdf")
    assert self_provisioned_fetches([recap]) == [recap]


def test_a_row_that_only_writes_the_url_down_is_not_a_fetch() -> None:
    # The confusion this screen exists to prevent, and the shape it takes in
    # the committed ledger: a code-mode cell applies a patch to its own
    # `retrieval.md` describing a fetch that FAILED, and the patch body carries
    # the URL it tried. Counting that would record a cell that obtained nothing
    # as one that self-provisioned. The screen is on the command text, not the
    # tool, because the patch arrives under the same shell-running builtin a
    # real `curl` does.
    note = (
        '{"cmd": "apply_patch <<\'PATCH\'\\n*** Update File: retrieval.md\\n'
        + f"-3. Attempted the exact opposition PDF URL `{_BIO_PDF}`. "
        + 'The tool returned a non-retryable safe-open error; no filing text was obtained."}'
    )
    assert self_provisioned_fetches([_row("exec_command", note)]) == []
    assert self_provisioned_fetches([_row("Write", f"See {_BIO_PDF} for the brief.")]) == []
    assert self_provisioned_fetches([_row("Read", f"/tmp/notes.md holds {_BIO_PDF}")]) == []
    assert self_provisioned_fetches([_row("grep", f"-n {_BIO_PDF} retrieval.md")]) == []
    # The same confusion arriving through a SHELL row, which the client test
    # alone does not catch: a cell grepping its own notes for the brief it could
    # not fetch names the URL and `curl` in one line.
    assert self_provisioned_fetches([_row("Bash", f"rg -n curl notes.md  # {_BIO_PDF}")]) == []
    # And through a code-mode program's PROSE builtins, whose argument text is
    # the program's own writing: a plan step about a fetch names the client too.
    plan = f"step 3: curl the opposition brief at {_BIO_PDF}"
    assert self_provisioned_fetches([_row("update_plan", plan)]) == []
    assert self_provisioned_fetches([_row("view_image", f"curl {_BIO_PDF}")]) == []
    # A row with no query slice at all constrains nothing.
    assert self_provisioned_fetches([RetrievalCall(tool="Bash")]) == []


def test_a_shell_row_is_read_as_a_fetch_through_more_than_one_http_client() -> None:
    # `curl` is the commonest shape but not the only one, and the second — a
    # heredoc program importing a client and naming the URL on a later line — is
    # why the client is looked for across the whole slice rather than in the
    # URL's own segment. Segmenting that test would miss every such fetch.
    heredoc = (
        "uv run python - <<'PY'\nimport io\nimport httpx\nfrom pypdf import PdfReader\n"
        + f"url = '{_BIO_PDF}'\nPdfReader(io.BytesIO(httpx.get(url).content))\nPY"
    )
    for query in (
        f'curl -fsSL "{_BIO_PDF}" | pdftotext -layout - -',
        f"wget -q -O bio.pdf {_BIO_PDF}",
        heredoc,
        f"python -c \"import urllib.request; urllib.request.urlopen('{_BIO_PDF}')\"",
    ):
        assert self_provisioned_fetches([_row("Bash", query)]) != [], query
    # A shell row naming no client at all is not a fetch, whatever it carries.
    assert self_provisioned_fetches([_row("Bash", f"ls -la  # {_BIO_PDF}")]) == []


def test_the_non_fetch_tools_carry_both_spellings() -> None:
    # The count answers the same over a blinded log as over the log it was
    # masked from, exactly as `normalize_call`'s two MCP spellings do: the mask
    # respells every `tool` as its neutral class, so a set listing only the
    # engines' own names would let a staged row through that a committed one
    # was screened on. Pinned against the mask's own map in BOTH directions, so
    # a rename there fails here rather than silently admitting a row, and a
    # stale entry here fails rather than lingering unnoticed.
    screened = {"web-search", "file-read", "file-write", "file-search"}
    for raw, neutral in _NEUTRAL_TOOL_CLASSES.items():
        if neutral in screened:
            assert raw in _NON_FETCH_TOOLS, raw
            assert neutral in _NON_FETCH_TOOLS, neutral
        else:
            assert raw not in _NON_FETCH_TOOLS, raw
    # The reverse containment, with the one documented exception: the code-mode
    # lift's prose builtins have no neutral class of their own (both stage as
    # `other`, which must stay fetch-capable for the command-running pair), so
    # they are the one place the two spellings deliberately disagree.
    unmapped = _NON_FETCH_TOOLS - set(_NEUTRAL_TOOL_CLASSES) - screened
    assert unmapped == {"update_plan", "view_image"}


def test_a_manifest_tool_is_read_as_a_fetch_unless_it_is_a_search() -> None:
    # The manifest's own vocabulary, gated on an underscore-delimited TOKEN
    # rather than a substring: a tool that merely contains the letters is a
    # retrieval channel like any other, and sweeping it out with the searches
    # would silently drop a real fetch when the pinned server adds one.
    for tool in ("search", "search_document", "create_search_alert", "delete_search_alert"):
        row = _row(f"mcp__courtlistener__{tool}", f'{{"q": "{_BIO_PDF}"}}')
        assert self_provisioned_fetches([row]) == [], tool
    for tool in ("read_document", "get_endpoint_item", "call_endpoint", "research_document"):
        row = _row(f"mcp__courtlistener__{tool}", f'{{"url": "{_BIO_PDF}"}}')
        assert self_provisioned_fetches([row]) == [row], tool


def test_a_blinded_log_reads_the_same_filing_fetches_as_the_log_it_was_masked_from() -> None:
    # The property the two-spelling set buys, end to end. The mask keeps the
    # calls one-for-one and passes the query slice through untouched, so the
    # same rows must survive the predicate on both sides — otherwise the
    # blinded view and the committed one disagree about a number neither is
    # supposed to change.
    calls = [
        _row("Bash", f'curl -sL "{_BIO_PDF}"'),
        _row("exec_command", f'{{"cmd": "curl -fsSL \'{_BIO_PDF}\'"}}'),
        _row("WebFetch", _BIO_PDF),
        _row("WebSearch", _BIO_PDF),
        _row("Write", f"fetched {_BIO_PDF}"),
        _row("mcp__courtlistener__read_document", f'{{"url": "{_BIO_PDF}"}}'),
    ]
    log = RetrievalLog(
        case_id="scotus/1",
        run_id="R",
        role=UsageRole.predictor,
        actor_id="claude-baseline",
        engine=Engine.claude_code,
        calls=calls,
        self_provisioned_fetches=4,
    )
    payload = mask_retrieval_log(
        log.model_dump(mode="json"), alias="A", pattern=re.compile(r"(?!x)x")
    )
    masked = [RetrievalCall.model_validate(call) for call in payload["calls"]]
    # The mask respelled every tool as its neutral class, so this is the
    # spelling-stability check and not a tautology.
    assert [call.tool for call in masked] != [call.tool for call in calls]
    assert len(self_provisioned_fetches(masked)) == len(self_provisioned_fetches(calls)) == 4
    # The log-level SUMMARY is dropped, though, like `call_source` and for the
    # same reason: what a fetch leaves in a query slice depends on how an engine
    # spells its tools, so the count is engine-shaped by construction, and the
    # grading reads the rows rather than a summary over them. Dropping it also
    # leaves the staged file's field set exactly what it was.
    assert "self_provisioned_fetches" not in payload
    assert all("call_source" not in call for call in payload["calls"])


def test_capture_bakes_the_filing_fetch_count_onto_the_log(
    tmp_path: Path, fixture_corpus: FixtureCorpus
) -> None:
    # The field is stamped once, from the rows as capture minted them, rather
    # than derived on load like the two summaries beside it: a count derived on
    # load would make every log written before the field existed rewrite itself
    # on the next read of the ledger.
    execution = tmp_path / "execution.json"
    execution.write_text(
        json.dumps(
            [
                {
                    "type": "assistant",
                    "message": {
                        "content": [
                            {
                                "type": "tool_use",
                                "id": "t1",
                                "name": "Bash",
                                "input": {"command": f'curl -sL -o b.pdf "{_BIO_PDF}"'},
                            }
                        ]
                    },
                }
            ]
        )
    )
    result = runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "1",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "R",
            "--actor",
            "claude-baseline",
            "--engine",
            "claude-code",
            "--role",
            "predictor",
            "--claude-execution-file",
            str(execution),
        ],
    )
    assert result.exit_code == 0, result.output
    log = RetrievalLog.model_validate_json(
        CasePaths(fixture_corpus.data_root, "scotus", 1)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("claude-baseline", "R")
        .read_text()
    )
    assert log.self_provisioned_fetches == 1
    # Null is unasked, not zero: a record written before the field existed
    # cannot be read as a cell that fetched nothing.
    assert (
        RetrievalLog.model_validate(
            {
                "case_id": "scotus/1",
                "run_id": "R",
                "role": "predictor",
                "actor_id": "claude-baseline",
                "engine": "claude-code",
            }
        ).self_provisioned_fetches
        is None
    )
    # And the invariant the "baked at capture" claim actually rests on: loading
    # a record does NOT recompute the field from its rows, however plainly the
    # rows disagree with it. This is what a line added to
    # `_summaries_follow_the_calls` would break, silently and in the ledger.
    asserted = RetrievalLog.model_validate(
        {
            "case_id": "scotus/1",
            "run_id": "R",
            "role": "predictor",
            "actor_id": "claude-baseline",
            "engine": "claude-code",
            "calls": [{"tool": "Bash", "query": f'curl -sL "{_BIO_PDF}"'}],
            "self_provisioned_fetches": 99,
        }
    )
    assert asserted.self_provisioned_fetches == 99
    assert len(self_provisioned_fetches(asserted.calls)) == 1
    # The two summaries beside it are the opposite case and stay derived, so
    # this is a difference between the fields rather than a slack validator.
    assert asserted.throttled_calls is None


# --- Engine-log shape check (`record-retrieval --strict`) -------------------

_CLAUDE_PROBE_LOG: list[object] = [
    {"type": "system", "subtype": "init"},
    {"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}]}},
    {"type": "result", "usage": {"input_tokens": 10, "output_tokens": 2}},
]


def _write_json(path: Path, doc: object) -> Path:
    path.write_text(json.dumps(doc))
    return path


def test_a_no_tool_claude_log_in_the_parsed_shape_has_no_findings(tmp_path: Path) -> None:
    # The probe's case: one text reply, no tool calls. Nothing to harvest, and
    # nothing wrong either — the walk and the usage path are both there.
    log = _write_json(tmp_path / "exec.json", _CLAUDE_PROBE_LOG)
    assert parse_claude_retrieval(log) == []
    assert retrieval.engine_log_shape_problems(claude_execution_file=log) == []


def test_a_claude_log_the_parsers_cannot_walk_is_named(tmp_path: Path) -> None:
    # A format that moved the content off `message.content` and dropped the
    # terminal usage: both parsers would read it as an empty, usage-less cell.
    moved = [
        {"type": "assistant", "message": {"body": [{"type": "text", "text": "ok"}]}},
        {"type": "summary", "tokens": {"input": 10}},
    ]
    problems = retrieval.engine_log_shape_problems(
        claude_execution_file=_write_json(tmp_path / "exec.json", moved)
    )
    assert any("carry no content-block list" in p for p in problems)
    assert any("no claude assistant event carries a content-block list" in p for p in problems)
    assert any("no claude `result` event carries `usage`" in p for p in problems)


def test_a_claude_tool_block_the_parser_drops_is_named_by_type_only(tmp_path: Path) -> None:
    secret_text = "do-not-echo-this"
    log = [
        _CLAUDE_PROBE_LOG[0],
        {
            "type": "assistant",
            "message": {
                "content": [
                    {"type": "server_tool_use", "id": "s1", "input": {"q": secret_text}},
                    {"type": "tool_use", "id": "t1", "name": "Read", "input": {}},
                ]
            },
        },
        _CLAUDE_PROBE_LOG[2],
    ]
    problems = retrieval.engine_log_shape_problems(
        claude_execution_file=_write_json(tmp_path / "exec.json", log)
    )
    assert problems == [
        "claude content block type(s) the tool-call parser does not read: server_tool_use"
    ]
    assert secret_text not in " ".join(problems)


def test_an_unparseable_claude_log_is_one_finding(tmp_path: Path) -> None:
    garbage = tmp_path / "exec.json"
    garbage.write_text("not json")
    (problem,) = retrieval.engine_log_shape_problems(claude_execution_file=garbage)
    assert "unparseable" in problem
    (absent,) = retrieval.engine_log_shape_problems(claude_execution_file=tmp_path / "missing")
    assert "absent" in absent


def _codex_probe_records() -> list[dict[str, object]]:
    return [
        {"type": "session_meta", "payload": {"id": "s"}},
        {
            "type": "response_item",
            "payload": {"type": "message", "role": "assistant", "content": []},
        },
        {
            "type": "event_msg",
            "payload": {
                "type": "token_count",
                "info": {"total_token_usage": {"input_tokens": 10, "output_tokens": 2}},
            },
        },
    ]


def _codex_sessions(tmp_path: Path, lines: list[str]) -> Path:
    sessions = tmp_path / "sessions"
    day = sessions / "2026" / "10" / "06"
    day.mkdir(parents=True)
    (day / "rollout-2026-10-06T12-00-00-x.jsonl").write_text("\n".join(lines) + "\n")
    return sessions


def test_a_no_tool_codex_rollout_in_the_parsed_shape_has_no_findings(tmp_path: Path) -> None:
    sessions = _codex_sessions(tmp_path, [json.dumps(r) for r in _codex_probe_records()])
    assert parse_codex_retrieval(sessions) == []
    assert retrieval.engine_log_shape_problems(codex_sessions_dir=sessions) == []


def test_a_codex_rollout_the_parsers_cannot_walk_is_named(tmp_path: Path) -> None:
    sessions = _codex_sessions(
        tmp_path,
        [
            "{truncated",
            json.dumps({"kind": "item", "body": {"type": "message"}}),
            json.dumps({"type": "event_msg", "payload": {"type": "agent_message"}}),
            json.dumps({"type": "response_item", "payload": {"type": "browser_call"}}),
        ],
    )
    problems = retrieval.engine_log_shape_problems(codex_sessions_dir=sessions)
    assert "1 codex rollout line(s) are not JSON objects" in problems
    assert "1 codex record(s) carry neither a payload nor a type" in problems
    assert "codex call item type(s) the tool-call parser does not read: browser_call" in problems
    assert "no codex record carries `total_token_usage`" in problems


def test_a_codex_stream_without_response_items_is_named(tmp_path: Path) -> None:
    records = [r for r in _codex_probe_records() if r["type"] != "response_item"]
    sessions = _codex_sessions(tmp_path, [json.dumps(r) for r in records])
    (problem,) = retrieval.engine_log_shape_problems(codex_sessions_dir=sessions)
    assert "no codex `response_item` record" in problem
    (absent,) = retrieval.engine_log_shape_problems(codex_sessions_dir=tmp_path / "none")
    assert "no codex rollout" in absent


_GEMINI_API_RESPONSE = {
    "attributes": [
        {"key": "event.name", "value": {"stringValue": "gemini_cli.api_response"}},
        {"key": "input_token_count", "value": {"intValue": "10"}},
        {"key": "output_token_count", "value": {"intValue": "2"}},
    ]
}


def test_a_no_tool_gemini_log_in_the_parsed_shape_has_no_findings(tmp_path: Path) -> None:
    # Pretty-printed and concatenated, as the CLI's local exporter writes it.
    telemetry = tmp_path / "telemetry.log"
    telemetry.write_text(json.dumps(_GEMINI_API_RESPONSE, indent=2) * 2)
    assert parse_gemini_retrieval(telemetry) == []
    assert retrieval.engine_log_shape_problems(gemini_telemetry_file=telemetry) == []


def test_a_gemini_log_the_parsers_cannot_walk_is_named(tmp_path: Path) -> None:
    renamed = {
        "attributes": [
            {"key": "event.name", "value": {"stringValue": "gemini_cli.tool_invocation"}},
            {"key": "function_name", "value": {"stringValue": "search"}},
        ]
    }
    telemetry = tmp_path / "telemetry.log"
    # A record cut off part-way: the loader keeps what came before and stops.
    telemetry.write_text(json.dumps(renamed) + '\n{"attributes": [')
    problems = retrieval.engine_log_shape_problems(gemini_telemetry_file=telemetry)
    assert any("stops decoding part-way" in p for p in problems)
    assert any("no gemini record carries token counts" in p for p in problems)
    assert any(p.endswith("does not read: gemini_cli.tool_invocation") for p in problems)
    empty = tmp_path / "empty.log"
    empty.write_text("")
    (problem,) = retrieval.engine_log_shape_problems(gemini_telemetry_file=empty)
    assert "empty" in problem


def test_naming_no_engine_log_is_itself_a_finding() -> None:
    assert retrieval.engine_log_shape_problems() == [
        "no engine log was named, so there is no shape to check"
    ]


def _strict_record_retrieval(execution: Path | None) -> list[str]:
    args = [
        "record-retrieval",
        "--court",
        "scotus",
        "--docket",
        "305",
        "--event",
        "evt-petition-disposition",
        "--run-id",
        "20260710T120000Z",
        "--engine",
        "claude-code",
        "--role",
        "predictor",
        "--actor",
        "claude-baseline",
        "--mode",
        "forward",
        "--strict",
    ]
    if execution is not None:
        args += ["--claude-execution-file", str(execution)]
    return args


def test_record_retrieval_strict_passes_a_log_in_the_parsed_shape(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    log = _write_json(tmp_path / "exec.json", _CLAUDE_PROBE_LOG)
    result = runner.invoke(app, _strict_record_retrieval(log))
    assert result.exit_code == 0, result.output
    assert "in the shape the capture parsers read" in result.output


def test_record_retrieval_strict_records_then_fails_on_an_unread_shape(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    moved = [{"type": "assistant", "message": {"body": []}}]
    result = runner.invoke(
        app, _strict_record_retrieval(_write_json(tmp_path / "exec.json", moved))
    )
    assert result.exit_code == 1, result.output
    assert "::error::record-retrieval --strict: no claude `result` event" in result.output
    # The log is still written — exactly what a cell's tolerant capture would
    # have recorded — so the failure is the finding, not a lost artifact.
    destination = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("claude-baseline", "20260710T120000Z")
    )
    assert json.loads(destination.read_text())["calls"] == []


def test_record_retrieval_strict_with_no_log_named_fails(fixture_corpus: FixtureCorpus) -> None:
    result = runner.invoke(app, _strict_record_retrieval(None))
    assert result.exit_code == 1
    assert "no engine log was named" in result.output


def test_record_retrieval_without_strict_stays_tolerant(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # The cells' own capture: the same unreadable log records and exits 0.
    moved = [{"type": "assistant", "message": {"body": []}}]
    args = [
        arg
        for arg in _strict_record_retrieval(_write_json(tmp_path / "exec.json", moved))
        if arg != "--strict"
    ]
    assert runner.invoke(app, args).exit_code == 0


def test_the_gemini_shape_walk_never_reads_into_a_calls_own_arguments(tmp_path: Path) -> None:
    # Arguments are agent-authored: a decoded object carrying the two keys the
    # walk keys on must neither raise a finding nor have its value named.
    call = {
        "event.name": "gemini_cli.tool_call",
        "function_name": "search",
        "function_args": {"function_name": "x", "event.name": "agent_chosen_token"},
    }
    telemetry = tmp_path / "telemetry.log"
    telemetry.write_text(json.dumps(call) + json.dumps(_GEMINI_API_RESPONSE))
    assert retrieval.engine_log_shape_problems(gemini_telemetry_file=telemetry) == []


def test_a_non_identifier_type_is_named_only_as_a_placeholder(tmp_path: Path) -> None:
    records = [*_codex_probe_records(), {"type": "response_item", "payload": {"type": "a b_call"}}]
    sessions = _codex_sessions(tmp_path, [json.dumps(r) for r in records])
    (problem,) = retrieval.engine_log_shape_problems(codex_sessions_dir=sessions)
    assert problem.endswith("does not read: <non-identifier>")


def test_a_single_object_claude_document_is_walked_like_a_one_event_list(tmp_path: Path) -> None:
    # The parser accepts a bare object; so does the check, judging it as one event.
    log = _write_json(tmp_path / "exec.json", _CLAUDE_PROBE_LOG[2])
    problems = retrieval.engine_log_shape_problems(claude_execution_file=log)
    assert problems == [
        "no claude assistant event carries a content-block list, so the tool-call "
        "walk finds nothing to read"
    ]


def test_record_retrieval_strict_refuses_another_engines_log(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    log = _write_json(tmp_path / "exec.json", _CLAUDE_PROBE_LOG)
    args = _strict_record_retrieval(log)
    args[args.index("claude-code")] = "codex"
    result = runner.invoke(app, args)
    assert result.exit_code == 1
    assert "no codex log was named" in result.output


def _webfetch_transcript(tool_input: dict[str, object]) -> list[dict[str, object]]:
    return [
        {
            "type": "assistant",
            "timestamp": "2026-07-10T12:00:01Z",
            "message": {
                "content": [
                    {"type": "tool_use", "id": "toolu_1", "name": "WebFetch", "input": tool_input}
                ]
            },
        }
    ]


def test_a_prompted_fetch_keeps_its_url_ahead_of_the_prompt(tmp_path: Path) -> None:
    # A fetch tool asked a prompt beside its URL keeps both, URL first: the URL
    # is what says what the call reached for, and every URL-keyed read of the
    # log — the self-provisioning record among them — needs it on the row.
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(
        json.dumps(
            _webfetch_transcript(
                {"url": _BIO_PDF, "prompt": "Summarize the State's brief in opposition."}
            )
        )
    )
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query == f"{_BIO_PDF}\nSummarize the State's brief in opposition."
    assert self_provisioned_fetches([call]) == [call]


def test_the_cap_trims_a_long_prompt_and_never_the_fetch_target(tmp_path: Path) -> None:
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(
        json.dumps(_webfetch_transcript({"url": _BIO_PDF, "prompt": "Quote the QP. " * 80}))
    )
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query is not None
    assert len(call.query) == 500
    assert call.query.startswith(f"{_BIO_PDF}\nQuote the QP.")


def test_a_credential_in_a_fetched_url_is_redacted_in_the_composed_slice(tmp_path: Path) -> None:
    # Redaction runs over the composed candidate, so a key carried in the URL a
    # fetch reached for leaves the harness unusable while its host and path stay
    # legible.
    token = "Q9fQ2xLm7Vb3Np8Rt4Kz6Wc1Hd5Yj0Ae"
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(
        json.dumps(
            _webfetch_transcript(
                {
                    "url": f"https://api.example.org/v1/doc?api_key={token}",
                    "prompt": "Summarize it.",
                }
            )
        )
    )
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query is not None
    assert call.query.startswith("https://api.example.org/v1/doc?api_key=")
    assert "[redacted:" in call.query
    assert token not in call.query
    assert call.query.endswith("\nSummarize it.")


@pytest.mark.parametrize(
    ("tool_input", "expected"),
    [
        # Only one of the two keys: the key-order pick, unchanged.
        ({"url": _BIO_PDF}, _BIO_PDF),
        ({"prompt": f"Fetch {_BIO_PDF} and summarize it."}, f"Fetch {_BIO_PDF} and summarize it."),
        # A blank prompt is no prompt.
        ({"url": _BIO_PDF, "prompt": "  "}, _BIO_PDF),
        # A key ranked ahead of `prompt` outranks the fetch rule, exactly as before.
        ({"query": "brief in opposition", "url": _BIO_PDF}, "brief in opposition"),
        (
            {"query": "brief in opposition", "url": _BIO_PDF, "prompt": "Summarize it."},
            "brief in opposition",
        ),
        # No `url`: `prompt` still outranks `command`, as it always did.
        ({"command": "curl -sL x", "prompt": "why"}, "why"),
        # A non-string `url` or `prompt` is not one: the key-order pick.
        ({"url": ["a"], "prompt": "p"}, "p"),
        ({"url": "https://example.org/u", "prompt": 3}, "https://example.org/u"),
    ],
)
def test_a_call_without_both_url_and_prompt_keeps_its_key_order_slice(
    tmp_path: Path, tool_input: dict[str, object], expected: str
) -> None:
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(json.dumps(_webfetch_transcript(tool_input)))
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query == expected


def _codex_call(timestamp: str, call_id: str, command: str) -> list[dict[str, object]]:
    """One shell ``function_call`` and its paired output, as rollout records."""
    return [
        {
            "timestamp": timestamp,
            "type": "response_item",
            "payload": {
                "type": "function_call",
                "name": "shell",
                "call_id": call_id,
                "arguments": json.dumps({"command": command}),
            },
        },
        {
            "timestamp": timestamp,
            "type": "response_item",
            "payload": {"type": "function_call_output", "call_id": call_id, "output": "ok"},
        },
    ]


def test_a_codex_subagent_sessions_calls_join_the_cells_log(tmp_path: Path) -> None:
    # A subagent's session is a rollout of its own, and here the newest one: a
    # log read from the newest file alone would hold the subagent's call and
    # lose the parent's.
    day = tmp_path / "sessions" / "2026" / "10" / "16"
    day.mkdir(parents=True)
    parent = [
        {"type": "session_meta", "payload": {"id": "p", "source": "exec"}},
        *_codex_call("2026-10-16T09:00:01Z", "a", "cat record/context.json"),
        *_codex_call("2026-10-16T09:00:09Z", "b", "cat reasoning.md"),
    ]
    child = [
        {
            "type": "session_meta",
            "payload": {
                "id": "c",
                "source": {"subagent": {"thread_spawn": {"parent_thread_id": "p", "depth": 1}}},
            },
        },
        *_codex_call("2026-10-16T09:00:05Z", "a", "curl https://example.org/opinion"),
    ]
    for name, records in (("09-00-00-p", parent), ("09-00-04-c", child)):
        (day / f"rollout-2026-10-16T{name}.jsonl").write_text(
            "\n".join(json.dumps(record) for record in records) + "\n"
        )
    calls = parse_codex_retrieval(tmp_path / "sessions")
    assert [call.query for call in calls] == [
        "cat record/context.json",
        "curl https://example.org/opinion",
        "cat reasoning.md",
    ]
    assert all(call.result_capture == "captured" for call in calls)


def _record_gemini_retrieval(*extra: str) -> Any:
    return runner.invoke(
        app,
        [
            "record-retrieval",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260710T120000Z",
            "--engine",
            "gemini",
            "--role",
            "predictor",
            "--actor",
            "gemini-baseline",
            *extra,
        ],
    )


def _written_gemini_log(fixture_corpus: FixtureCorpus) -> dict[str, Any]:
    destination = (
        CasePaths(fixture_corpus.data_root, "scotus", 305)
        .event("evt-petition-disposition")
        .prediction_retrieval_log("gemini-baseline", "20260710T120000Z")
    )
    written: dict[str, Any] = json.loads(destination.read_text())
    return written


def test_record_retrieval_counts_the_sidecar_requests(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # The engine-agnostic reading: the transcript here is empty, and the
    # sidecar's own log still says the cell's queries arrived.
    log = tmp_path / "corpus-sidecar.log"
    log.write_text(
        "INFO:fedcourtsai.corpus_service:127.0.0.1 - /healthz -> 200\n"
        + "INFO:fedcourtsai.corpus_service:127.0.0.1 - /v1/query -> 200 (0.3s)\n"
        + "INFO:fedcourtsai.corpus_service:127.0.0.1 - /v1/query -> 200 (0.2s)\n"
    )
    result = _record_gemini_retrieval("--corpus-sidecar-log", str(log))
    assert result.exit_code == 0, result.output
    assert _written_gemini_log(fixture_corpus)["corpus_service"] == {
        "queries": 2,
        "queries_ok": 2,
        "open_events": 0,
        "open_events_ok": 0,
    }


def test_a_missing_sidecar_log_records_no_count_rather_than_zero(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # Zero queries is a claim about the cell; a log nobody could read is not.
    result = _record_gemini_retrieval("--corpus-sidecar-log", str(tmp_path / "absent.log"))
    assert result.exit_code == 0, result.output
    assert "corpus sidecar log not read" in result.output
    assert _written_gemini_log(fixture_corpus)["corpus_service"] is None
    _record_gemini_retrieval()
    assert _written_gemini_log(fixture_corpus)["corpus_service"] is None


def _claude_tool_transcript(name: str, tool_input: dict[str, object]) -> list[dict[str, object]]:
    return [
        {
            "type": "assistant",
            "timestamp": "2026-07-10T12:00:01Z",
            "message": {
                "content": [
                    {"type": "tool_use", "id": "toolu_1", "name": name, "input": tool_input}
                ]
            },
        }
    ]


def test_a_long_write_keeps_its_target_ahead_of_the_content(tmp_path: Path) -> None:
    # Claude's `Write` carries `content` and `file_path`; in sorted key order
    # the content comes first and a long body pushes the target past the cut.
    target = "data/cases/scotus/1/events/evt-x/predictions/claude-baseline/flags.json"
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(
        json.dumps(_claude_tool_transcript("Write", {"content": "x" * 2000, "file_path": target}))
    )
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query is not None
    assert len(call.query) == 500
    assert call.query.startswith(json.dumps({"file_path": target})[:-1] + ', "content": "xxx')


def test_a_gemini_directory_listing_leads_with_its_directory(tmp_path: Path) -> None:
    call = _gemini_tool_call(
        tmp_path,
        function_name="list_directory",
        function_args={"ignore": ["*.pyc"], "dir_path": "data/cases/scotus/1"},
    )
    assert call.query == '{"dir_path": "data/cases/scotus/1", "ignore": ["*.pyc"]}'


@pytest.mark.parametrize(
    "params",
    [
        {"b": {"z": 1, "a": [1, {"y": 2, "c": 3}]}, "a": None},
        {"cmd": "ls", "workdir": "/w", "max_output_tokens": 10},
    ],
)
def test_params_with_no_path_key_read_as_their_sorted_dump(
    tmp_path: Path, params: dict[str, object]
) -> None:
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(json.dumps(_claude_tool_transcript("SomeTool", params)))
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query == json.dumps(params, sort_keys=True)


def test_path_keys_lead_in_their_own_order_and_nested_values_stay_sorted(tmp_path: Path) -> None:
    params: dict[str, object] = {
        "edits": [{"old_string": "a", "new_string": "b"}],
        "path": "p",
        "file_path": "f",
    }
    execution_file = tmp_path / "execution.json"
    execution_file.write_text(json.dumps(_claude_tool_transcript("MultiEdit", params)))
    (call,) = parse_claude_retrieval(execution_file)
    assert call.query == (
        '{"file_path": "f", "path": "p", "edits": [{"new_string": "b", "old_string": "a"}]}'
    )


# --- gemini client-error report distillation -------------------------------

# Text a report must never hand the artifact: record prose, a call's arguments,
# a response payload, the API's message, a credential-shaped run.
_GEMINI_REPORT_SECRETS = (
    "The petition for a writ of certiorari",
    "sealed-exhibit-text",
    "docket payload returned verbatim",
    "Please ensure that function response",
    "AIzaSyD-not-a-real-key-000000000000000000",
)
_GEMINI_REPORT_STAMP = "2026-11-10T15-52-31-123Z"


def _gemini_error_report(directory: Path, *, kind: str = "Turn.run-sendMessageStream") -> Path:
    """One client-error report in gemini-cli's own layout, request included."""
    directory.mkdir(parents=True, exist_ok=True)
    report = directory / f"gemini-client-error-{kind}-{_GEMINI_REPORT_STAMP}.json"
    contents = [
        {"role": "user", "parts": [{"text": "The petition for a writ of certiorari " * 40}]},
        {
            "role": "model",
            "parts": [
                {"text": "reading", "thought": True},
                {
                    "functionCall": {
                        "name": "read_file",
                        "args": {"path": "record/sealed-exhibit-text.txt"},
                    }
                },
            ],
        },
        {
            "role": "user",
            "parts": [
                {
                    "functionResponse": {
                        "id": "call-1",
                        "name": "read_file",
                        "response": {"output": "docket payload returned verbatim"},
                    }
                }
            ],
        },
    ]
    message = (
        '{"error":{"code":400,"message":"Please ensure that function response turn comes '
        + 'immediately after a function call turn. key=AIzaSyD-not-a-real-key-000000000000000000",'
        + '"status":"INVALID_ARGUMENT"}}'
    )
    report.write_text(
        json.dumps({"error": {"message": message, "stack": "Error: at x"}, "context": contents})
    )
    return report


def test_gemini_error_shapes_keep_the_request_structure_and_no_value(tmp_path: Path) -> None:
    _gemini_error_report(tmp_path)
    distillation = retrieval.distill_gemini_error_reports(tmp_path, None)
    assert distillation["reports_found"] == 1
    (report,) = distillation["reports"]
    assert report["raised_in"] == "Turn.run-sendMessageStream"
    assert report["error"]["http_codes"] == [400]
    assert report["error"]["status_names"] == ["INVALID_ARGUMENT"]
    request = report["request"]
    assert request["turn_count"] == 3 and request["turns_dropped"] == 0
    assert [turn["role"] for turn in request["turns"]] == ["user", "model", "user"]
    call = request["turns"][1]["parts"][1]["functionCall"]
    assert call["name"] == "read_file" and call["args_chars"] > 0
    assert call["args_type"] == "object" and call["name_chars"] == len("read_file")
    response = request["turns"][2]["parts"][0]["functionResponse"]
    assert response["name"] == "read_file" and response["has_id"] is True
    assert request["turns"][0]["parts"][0]["text"] == {"chars": 38 * 40}
    rendered = json.dumps(distillation)
    for secret in _GEMINI_REPORT_SECRETS:
        assert secret not in rendered


def test_gemini_error_shapes_screen_names_a_request_could_shape(tmp_path: Path) -> None:
    report = _gemini_error_report(tmp_path, kind="a kind with spaces")
    document = json.loads(report.read_text())
    document["context"][0]["role"] = "a role that is a sentence of record text"
    document["context"][1]["parts"][1]["functionCall"]["name"] = "leak this: sealed-exhibit-text!"
    document["context"][0]["parts"][0]["key that is prose"] = "sealed-exhibit-text"
    report.write_text(json.dumps(document))
    rendered = json.dumps(retrieval.distill_gemini_error_reports(tmp_path, None))
    assert "sentence of record" not in rendered
    assert "leak this" not in rendered
    assert "key that is prose" not in rendered
    assert "with spaces" not in rendered
    assert "<non-identifier>" in rendered


def test_gemini_error_shapes_read_a_one_shot_generation_report(tmp_path: Path) -> None:
    report = _gemini_error_report(tmp_path, kind="generateContent-api")
    document = json.loads(report.read_text())
    document["context"] = {
        "requestContents": document["context"],
        "requestConfig": {"systemInstruction": "sealed-exhibit-text", "temperature": 0},
    }
    report.write_text(json.dumps(document))
    (shape,) = retrieval.distill_gemini_error_reports(tmp_path, None)["reports"]
    assert shape["context_type"] == "object"
    assert shape["context_shape"]["requestConfig"] == {
        "systemInstruction": "string",
        "temperature": "number",
    }
    assert shape["request"]["turn_count"] == 3
    assert "sealed-exhibit-text" not in json.dumps(shape)


def test_gemini_error_shapes_cap_reports_and_turns(tmp_path: Path) -> None:
    for index in range(retrieval._GEMINI_REPORT_CAP + 2):
        path = tmp_path / f"gemini-client-error-startChat-2026-11-10T15-52-3{index}-000Z.json"
        turns: list[dict[str, Any]] = [{"role": "user", "parts": [{"text": "x"}]}] * (
            retrieval._GEMINI_TURN_CAP + 6
        )
        turns.append({"role": None, "parts": [{"text": "x" * (index + 1)}] * 30})
        path.write_text(json.dumps({"error": {"message": "boom"}, "context": turns}))
    distillation = retrieval.distill_gemini_error_reports(tmp_path, None)
    assert distillation["reports_found"] == retrieval._GEMINI_REPORT_CAP + 2
    assert len(distillation["reports"]) == retrieval._GEMINI_REPORT_CAP
    # Newest first by the name's own stamp: the two oldest are the ones left.
    assert [
        r["request"]["turns"][-1]["parts"][0]["text"]["chars"] for r in distillation["reports"]
    ] == [
        7,
        6,
        5,
        4,
        3,
    ]
    request = distillation["reports"][0]["request"]
    assert request["turn_count"] == retrieval._GEMINI_TURN_CAP + 7
    assert request["turns_dropped"] == 7
    assert len(request["turns"]) == retrieval._GEMINI_TURN_CAP
    assert request["turns"][0]["index"] == 7
    last = request["turns"][-1]
    assert last["role"] is None and last["part_count"] == 30
    assert len(last["parts"]) == retrieval._GEMINI_PART_CAP


def test_gemini_error_shapes_never_follow_a_link_out_of_the_report_dir(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    target = _gemini_error_report(outside)
    reports = tmp_path / "tmp"
    reports.mkdir()
    (reports / target.name).symlink_to(target)
    (reports / "gemini-client-error-dir-2026-11-10T15-52-31-123Z.json").mkdir()
    assert retrieval._read_report_file(reports / target.name) is None
    assert retrieval._read_report_file(target) is not None
    assert retrieval.distill_gemini_error_reports(reports, None) == {
        "reports_found": 0,
        "reports": [],
        "api_errors_found": 0,
        "api_errors": [],
        "truncated": False,
    }


def test_gemini_error_shapes_survive_a_malformed_or_oversized_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "gemini-client-error-general-2026-11-10T15-52-31-123Z.json").write_text("{not json")
    (shape,) = retrieval.distill_gemini_error_reports(tmp_path, None)["reports"]
    assert shape == {"raised_in": "general", "bytes": 9, "document_type": None}
    monkeypatch.setattr(retrieval, "_GEMINI_REPORT_MAX_BYTES", 4)
    _gemini_error_report(tmp_path, kind="startChat")
    shapes = retrieval.distill_gemini_error_reports(tmp_path, None)["reports"]
    assert [shape["document_type"] for shape in shapes] == [None, None]
    assert retrieval.distill_gemini_error_reports(tmp_path / "absent", tmp_path / "absent.log") == {
        "reports_found": 0,
        "reports": [],
        "api_errors_found": 0,
        "api_errors": [],
        "truncated": False,
    }


def _gemini_api_error_log(path: Path) -> Path:
    record = {
        "body": "API error for gemini-4-argon. Error: sealed-exhibit-text. Duration: 812ms.",
        "attributes": {
            "event.name": "gemini_cli.api_error",
            "event.timestamp": "2026-11-10T15:52:31.123Z",
            "error.message": "sealed-exhibit-text",
            "error": "sealed-exhibit-text",
            "model": "gemini-4-argon",
            "status_code": 400,
            "error.type": "ApiError",
            "duration_ms": 812,
            "prompt_id": "sealed-exhibit-text",
        },
    }
    other = {"attributes": {"event.name": "gemini_cli.api_response", "input_token_count": 5}}
    path.write_text(json.dumps(record, indent=2) + "\n" + json.dumps(other, indent=2) + "\n")
    return path


def test_gemini_error_shapes_read_the_telemetry_api_errors(tmp_path: Path) -> None:
    log = _gemini_api_error_log(tmp_path / "telemetry.log")
    distillation = retrieval.distill_gemini_error_reports(tmp_path / "absent", log)
    assert distillation["api_errors_found"] == 1
    assert distillation["api_errors"] == [
        {
            "timestamp": "2026-11-10T15:52:31.123Z",
            "model": "gemini-4-argon",
            "status_code": 400,
            "error_type": "ApiError",
            "duration_ms": 812,
            "message_chars": len("sealed-exhibit-text"),
        }
    ]
    assert "sealed-exhibit-text" not in json.dumps(distillation)


def test_gemini_error_shapes_command_writes_only_when_there_is_a_fault(tmp_path: Path) -> None:
    out = tmp_path / "bundle" / "gemini-error-shapes.json"
    quiet = runner.invoke(
        app, ["gemini-error-shapes", "--report-dir", str(tmp_path / "tmp"), "--out", str(out)]
    )
    assert quiet.exit_code == 0, quiet.output
    assert not out.exists()
    _gemini_error_report(tmp_path / "tmp")
    log = _gemini_api_error_log(tmp_path / "telemetry.log")
    result = runner.invoke(
        app,
        [
            "gemini-error-shapes",
            "--report-dir",
            str(tmp_path / "tmp"),
            "--telemetry-file",
            str(log),
            "--out",
            str(out),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "1 report(s) found, 1 read, 1 api_error record(s)" in result.output
    written = out.read_text()
    assert json.loads(written)["reports"][0]["error"]["status_names"] == ["INVALID_ARGUMENT"]
    for secret in _GEMINI_REPORT_SECRETS:
        assert secret not in written


def test_gemini_error_shapes_hold_error_fields_to_their_vocabulary(tmp_path: Path) -> None:
    shape = retrieval._gemini_error_shape(
        {"message": "contents[412] exceeds the limit of 500 tokens. got status: 429 UNAVAILABLE"}
    )
    assert shape["http_codes"] == [429]
    assert shape["status_names"] == ["UNAVAILABLE"]
    assert shape["has_stack"] is False
    assert retrieval._gemini_error_shape(None)["has_stack"] is False
    log = tmp_path / "telemetry.log"
    rows = [
        {"event.name": "gemini_cli.api_error", "event.timestamp": f"2026-11-10T15:52:{n:02d}.000Z"}
        | {"model": "a model named in prose", "status_code": "429", "duration_ms": 10**12}
        for n in range(retrieval._GEMINI_API_ERROR_CAP + 3)
    ]
    rows.append(dict(rows[-1]))
    otlp = {
        "attributes": [
            {"key": "event.name", "value": {"stringValue": "gemini_cli.api_error"}},
            {"key": "status_code", "value": {"intValue": "70000"}},
        ]
    }
    log.write_text("\n".join(json.dumps(row) for row in [*rows, otlp]) + "\n")
    distillation = retrieval.distill_gemini_error_reports(tmp_path / "absent", log)
    assert distillation["api_errors_found"] == retrieval._GEMINI_API_ERROR_CAP + 4
    kept = distillation["api_errors"]
    assert len(kept) == retrieval._GEMINI_API_ERROR_CAP
    assert (
        kept[-1]["timestamp"] == f"2026-11-10T15:52:{retrieval._GEMINI_API_ERROR_CAP + 2:02d}.000Z"
    )
    assert {row["model"] for row in kept} == {"<non-identifier>"}
    assert {row["status_code"] for row in kept} == {429}
    assert {row["duration_ms"] for row in kept} == {None}


def test_gemini_error_shapes_hold_the_whole_output_to_a_budget(tmp_path: Path) -> None:
    def token(n: int) -> str:
        return f"k{n:03d}" + "x" * 59

    part = {token(k): 1 for k in range(40)}
    turn = {"role": token(0), "parts": [part] * 20}
    for index in range(retrieval._GEMINI_REPORT_CAP):
        path = tmp_path / f"gemini-client-error-startChat-2026-11-10T15-52-3{index}-000Z.json"
        path.write_text(json.dumps({"error": {"message": "x"}, "context": [turn] * 200}))
    distillation = retrieval.distill_gemini_error_reports(tmp_path, None)
    assert distillation["truncated"] is True
    assert len(json.dumps(distillation)) <= retrieval._GEMINI_OUTPUT_MAX_BYTES
    request = distillation["reports"][0]["request"]
    assert request["turn_count"] == 200
    assert request["turns_dropped"] == 200 - len(request["turns"])


def test_gemini_error_shapes_replace_a_credential_shaped_token(tmp_path: Path) -> None:
    key = "AIzaSyD" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6"
    assert redact_credentials(key) != key
    report = _gemini_error_report(tmp_path, kind=key)
    document = json.loads(report.read_text())
    document["context"][0]["role"] = key
    document["context"][0]["parts"][0][key] = 1
    document["context"][1]["parts"][1]["functionCall"]["name"] = key
    report.write_text(json.dumps(document))
    log = tmp_path / "telemetry.log"
    log.write_text(json.dumps({"event.name": "gemini_cli.api_error", "model": key}))
    rendered = json.dumps(retrieval.distill_gemini_error_reports(tmp_path, log))
    assert key not in rendered
    assert "<redacted>" in rendered


def test_gemini_error_shapes_read_the_telemetry_log_only_as_a_plain_file(tmp_path: Path) -> None:
    real = _gemini_api_error_log(tmp_path / "real.log")
    link = tmp_path / "telemetry.log"
    link.symlink_to(real)
    assert retrieval.distill_gemini_error_reports(tmp_path, link)["api_errors_found"] == 0
    fifo = tmp_path / "fifo.log"
    os.mkfifo(fifo)
    # A FIFO with no writer would hold a plain read open; this returns.
    assert retrieval.distill_gemini_error_reports(tmp_path, fifo)["api_errors_found"] == 0
