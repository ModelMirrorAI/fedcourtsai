"""The producer-side secret scan (:mod:`fedcourtsai.secretscan`).

These lock the properties that make the gate trustworthy: real credential
shapes (and the live token in any cheap encoding) are caught, the ledger's
ordinary content — citations, docket numbers, digests, run ids, URLs, legal
prose — passes clean, misconfiguration fails closed, and no rendered output
ever contains the matched text.

The same shapes serve capture-time redaction one layer earlier, so its truth
table lives here too: every credential format is rewritten to a marker, and
the content a retrieval log legitimately carries survives untouched.
"""

from __future__ import annotations

import base64
import json
import random
import struct
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai.cli import app
from fedcourtsai.collect import PathChange, parse_name_status
from fedcourtsai.paths import CasePaths, EventPaths
from fedcourtsai.secretscan import (
    _MAX_SEGMENT,
    Finding,
    _is_own_run_path,
    is_cell_retrieval_file,
    redact_credentials,
    render_issue_comment,
    render_warnings,
    scan_changes,
    scan_lines,
    secret_variants,
)

runner = CliRunner()

# A fake live credential: 28 chars (not a multiple of 3) so its base64 forms
# genuinely carry padding, which the unpadded-needle variants must still catch.
_TOKEN = "c4f4e8a1b2d3TESTtoken0099zZq"

# The real protected token's shape: 40 lowercase hex.
_HEX_TOKEN = "89f3a1c07d5e4b2a6f8091c3d5e7f90a1b2c3d4e"


def _scan(line: str, known: tuple[str, ...] = ()) -> list[str]:
    return [f.rule for f in scan_lines("data/x/reasoning.md", [line], known)]


def _scan_for_run(line: str, run_id: str, known: tuple[str, ...] = ()) -> list[str]:
    """As :func:`_scan`, but naming the run whose output is being collected."""
    return [f.rule for f in scan_lines("data/x/reasoning.md", [line], known, run_id=run_id)]


# --- detectors: real-shaped fakes are caught ---


def test_aws_key_ids_detected() -> None:
    assert _scan("saw AKIAIOSFODNN7EXAMPLE in env") == ["aws-key-id"]
    assert _scan("ASIAIOSFODNN7EXAMPLE") == ["aws-key-id"]


def test_aws_session_token_detected() -> None:
    blob = "IQoJ" + "b3JpZ2luX2VjEJr" * 8
    assert "aws-session-token" in _scan(blob)


def test_pem_private_key_detected() -> None:
    assert _scan("-----BEGIN RSA PRIVATE KEY-----") == ["pem-private-key"]
    assert _scan("-----BEGIN PRIVATE KEY-----") == ["pem-private-key"]


def test_github_tokens_detected() -> None:
    assert _scan("ghp_" + "A1b2C3d4" * 5) == ["github-token"]
    assert _scan("github_pat_" + "A1b2C3d4" * 4) == ["github-token"]


def test_keyword_assignment_detected() -> None:
    assert "keyword-assignment" in _scan('api_key = "x9v2K4n8Q1r5T7w0"')
    assert "keyword-assignment" in _scan("token: x9v2K4n8Q1r5T7w0abc")


def test_high_entropy_blob_detected_by_design() -> None:
    # An agent pasting an opaque blob into free text is exactly what should
    # withhold the branch, even when no other rule names it.
    blob = base64.b64encode(bytes(range(7, 47))).decode()
    assert "high-entropy" in _scan(f"observed value {blob} in output")


# --- known-token containment, all encodings ---


@pytest.mark.parametrize("variant", secret_variants(_TOKEN))
def test_known_token_containment_catches_each_encoding(variant: str) -> None:
    assert "known-token" in _scan(f"the value is {variant} apparently", known=(_TOKEN,))


def test_known_token_variants_cover_the_cheap_encodings() -> None:
    encoded = _TOKEN.encode()
    variants = secret_variants(_TOKEN)
    assert _TOKEN in variants
    assert base64.b64encode(encoded).decode().rstrip("=") in variants
    assert base64.urlsafe_b64encode(encoded).decode().rstrip("=") in variants
    assert encoded.hex() in variants
    assert encoded.hex().upper() in variants


def test_padded_base64_still_matches_the_unpadded_needle() -> None:
    padded = base64.b64encode(_TOKEN.encode()).decode()
    assert padded.endswith("=")  # the fixture genuinely exercises padding
    assert "known-token" in _scan(f"blob: {padded}", known=(_TOKEN,))


def test_uppercase_hex_of_a_hex_shaped_token_is_caught() -> None:
    # The protected token is itself lowercase hex; its uppercase-hex form has
    # only two character classes, so containment — not entropy — must catch it.
    shouted = _HEX_TOKEN.encode().hex().upper()
    assert "known-token" in _scan(f"value {shouted}", known=(_HEX_TOKEN,))
    assert "known-token" in _scan(f"value {_HEX_TOKEN.upper()}", known=(_HEX_TOKEN.upper(),))


# --- domain negatives: the ledger's normal content passes clean ---


@pytest.mark.parametrize(
    "line",
    [
        "See 570 U.S. 205 (2013) and 599 U.S. 1 (2023).",
        "Docket 22-1078; consolidated with 1:22-cv-01234 (D.D.C.).",
        "https://www.courtlistener.com/opinion/4801990/mata-v-avianca-inc/",
        "https://www.supremecourt.gov/DocketPDF/25/25-962/401003/"
        + "20260316144707617_25-962acPresidentProTemporeOfTheState.pdf",
        # The two highest-entropy readable strings in a real predict run's
        # files (0.802 normalized) — the calibration's upper bound.
        "https://www.supremecourt.gov/DocketPDF/25/25-918/399221/"
        + "20260522140121672_COService_RespMotExpedite.pdf",
        "https://www.supremecourt.gov/DocketPDF/25/25-1019/402118/"
        + "20260601120539217_E-Filing_Proof_of_Service.pdf",
        "fetched the BIO from https://www.supremecourt.gov/DocketPDF/25/25-944/"
        + "398765/20260601120000000_RobinhoodBriefInOppositionToPetition.pdf",
        "params_digest: 9f86d081884c7d65",
        "sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "id: 08bfc68e-3166-4d04-a5d6-90dacf06c4d4",
        "run_id: 20260716T123618Z",
        "token: COURTLISTENER_API_TOKEN is configured for the MCP server",
        "The petition for certiorari presents the question whether the court "
        + "of appeals correctly held that respondents lacked standing.",
        "the CVSG brief recommended a grant limited to the first question presented",
    ],
)
def test_ordinary_ledger_content_not_flagged(line: str) -> None:
    assert _scan(line, known=(_TOKEN,)) == []


# --- redaction: rendered output never carries the matched text ---


def test_rendered_output_never_contains_the_secret() -> None:
    findings = scan_lines("data/x/reasoning.md", [f"leak: {_TOKEN}"], (_TOKEN,))
    assert findings
    rendered = "\n".join(
        [
            *render_warnings(findings),
            render_issue_comment(findings, "https://example.invalid/run/1"),
        ]
    )
    assert _TOKEN not in rendered
    assert "known-token" in rendered  # the rule and location are what surface


def test_issue_comment_empty_when_clean() -> None:
    assert render_issue_comment([], "https://example.invalid/run/1") == ""


def test_findings_carry_location_not_text() -> None:
    finding = scan_lines("data/x/flags.json", ["ok", f"x {_TOKEN}"], (_TOKEN,))[0]
    assert finding == Finding(path="data/x/flags.json", rule="known-token", line=2)


def test_comment_table_sanitizes_paths_and_caps_rows() -> None:
    hostile = Finding(path="data/x/`](http://evil)|.md", rule="pem-private-key", line=1)
    many = [hostile] + [
        Finding(path=f"data/x/{i}.md", rule="pem-private-key", line=i) for i in range(40)
    ]
    comment = render_issue_comment(many, "https://example.invalid/run/1")
    assert "`](http://evil)" not in comment  # markdown metacharacters neutralized
    assert "data/x/?](http.//evil)?.md".replace("(", "?") not in comment  # sanity: no raw echo
    assert "more finding(s)" in comment
    assert comment.count("pem-private-key") <= 25


# --- scope: every changed data/ file with bytes on disk is scanned ---


def test_scan_changes_reads_every_changed_data_file(tmp_path: Path) -> None:
    # Modified tracked files matter too: a non-addition trips the path jail,
    # but the jail only downgrades to a draft — which is still a push — so a
    # secret in an M file must be caught here, not left to the jail.
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "added.md").write_text(f"leak {_TOKEN}\n")
    (tmp_path / "data" / "modified.md").write_text(f"leak {_TOKEN}\n")
    (tmp_path / "outside.md").write_text(f"leak {_TOKEN}\n")
    changes = parse_name_status(
        "A\tdata/added.md\nM\tdata/modified.md\nD\tdata/deleted.md\nA\toutside.md\n"
    )
    findings = scan_changes(changes, tmp_path, (_TOKEN,))
    assert [f.path for f in findings] == ["data/added.md", "data/modified.md"]


def test_scan_changes_skips_listed_but_missing_files(tmp_path: Path) -> None:
    changes = [PathChange(status="A", path="data/gone.md")]
    assert scan_changes(changes, tmp_path, (_TOKEN,)) == []


# --- the CLI command layer ---


def _write_tree(tmp_path: Path, content: str) -> Path:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "reasoning.md").write_text(content)
    changes = tmp_path / "changes.txt"
    changes.write_text("A\tdata/reasoning.md\n")
    return changes


def test_cli_clean_scan_exits_zero(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    changes = _write_tree(tmp_path, "ordinary reasoning about certiorari.\n")
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["scan-diff-for-secrets", "--name-status-file", str(changes)])
    assert result.exit_code == 0
    assert "secret scan OK" in result.output


def test_cli_hit_exits_one_and_writes_redacted_comment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    changes = _write_tree(tmp_path, f"leak {_TOKEN}\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FAKE_SECRET_SOURCE", _TOKEN)
    issue_file = tmp_path / "issue.md"
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--known-secret-env",
            "FAKE_SECRET_SOURCE",
            "--issue-comment-file",
            str(issue_file),
            "--run-url",
            "https://example.invalid/run/1",
        ],
    )
    assert result.exit_code == 1
    assert "::warning::secret-scan: known-token" in result.output
    text = issue_file.read_text()
    assert "known-token" in text
    assert _TOKEN not in text
    assert "https://example.invalid/run/1" in text


def test_cli_issue_comment_file_appends_across_invocations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    changes = _write_tree(tmp_path, "-----BEGIN PRIVATE KEY-----\n")
    monkeypatch.chdir(tmp_path)
    issue_file = tmp_path / "issue.md"
    args = [
        "scan-diff-for-secrets",
        "--name-status-file",
        str(changes),
        "--issue-comment-file",
        str(issue_file),
    ]
    assert runner.invoke(app, args).exit_code == 1
    assert runner.invoke(app, args).exit_code == 1
    assert issue_file.read_text().count("pem-private-key") >= 2


def test_cli_unset_known_secret_env_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A renamed/unset workflow secret must not silently degrade the gate to
    # heuristics: the scan fails (distinct exit code) and the collect job
    # withholds, exactly as it would for findings.
    changes = _write_tree(tmp_path, "ordinary reasoning.\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ABSENT_SECRET_SOURCE", raising=False)
    issue_file = tmp_path / "issue.md"
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--known-secret-env",
            "ABSENT_SECRET_SOURCE",
            "--issue-comment-file",
            str(issue_file),
            "--run-url",
            "https://example.invalid/run/1",
        ],
    )
    assert result.exit_code == 2
    assert "::error::secret-scan: $ABSENT_SECRET_SOURCE" in result.output
    # Withholding is never silent on the run's report, even with no findings.
    text = issue_file.read_text()
    assert "could not run" in text
    assert "https://example.invalid/run/1" in text


def test_cli_extra_file_is_scanned(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    changes = _write_tree(tmp_path, "clean artifact.\n")
    body = tmp_path / "pr-body.md"
    body.write_text("flag roll-up quoting -----BEGIN PRIVATE KEY-----\n")
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--extra-file",
            str(body),
        ],
    )
    assert result.exit_code == 1
    assert "pem-private-key" in result.output


def test_cli_missing_extra_file_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    changes = _write_tree(tmp_path, "clean artifact.\n")
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--extra-file",
            str(tmp_path / "never-written.md"),
        ],
    )
    assert result.exit_code == 2
    assert "is missing" in result.output


def test_workspace_output_paths_are_not_flagged() -> None:
    # The regression from the first live trip: a cell's shell commands carry
    # its own long output path — slashes, dashes, digits, and the run id's
    # T/Z pushing it past three character classes and (in aggregate) the
    # entropy bar. Judged per segment, a path is just short wordy pieces.
    line = (
        '"query": "date -u +%Y-%m-%dT%H:%M:%SZ; mkdir -p /home/runner/work/'
        "fedcourtsai/fedcourtsai/data/cases/scotus/73280380/events/"
        "evt-petition-disposition/predictions/claude-baseline/"
        '20260716T181711Z; rm -f tmp_stderr1.txt"'
    )
    assert _scan(line, known=(_TOKEN,)) == []


_OWN_RUN_ID = "20260816T173750Z"


def _own_run_line(actor: str = "gemini-baseline", run_id: str = _OWN_RUN_ID) -> str:
    """A cell's logged shell command naming its own ledger directory *relatively*.

    The relative form is the one that trips: it carries two slashes, one short
    of the path-like threshold, so the whole run is scored as a single token.
    """
    return (
        '"query": "cd data/cases/scotus/73274859/events/evt-brief-judgment '
        f'&& mkdir -p predictions/{actor}/{run_id}"'
    )


def test_own_run_path_flags_without_the_run_id_and_is_clean_with_it() -> None:
    # The regression this exemption exists for. `predictions/<actor>/<run id>`
    # is 44 chars over four character classes at 0.829 normalized entropy —
    # past the 0.82 bar — and it is not gemini-specific: claude-baseline scores
    # 0.836 and codex-baseline 0.839. Told which run it is collecting, the scan
    # recognizes that run's own directory and says nothing.
    line = _own_run_line()
    assert _scan(line, known=(_TOKEN,)) == ["high-entropy"]
    assert _scan_for_run(line, _OWN_RUN_ID, known=(_TOKEN,)) == []


def test_a_different_runs_path_still_flags() -> None:
    # The exemption is pinned to the run being collected by *equality*, not to
    # the directory shape: another run's id in the same layout is exactly what
    # an agent could invent, so it gets no relief. The stand-in id differs by a
    # single digit and scores 0.829 — identical to the collected run's — so the
    # verdict turns on the equality check and on nothing about the timestamp.
    line = _own_run_line(run_id="20260815T173750Z")
    assert _scan(line) == ["high-entropy"]
    assert _scan_for_run(line, _OWN_RUN_ID, known=(_TOKEN,)) == ["high-entropy"]


def test_a_blob_in_the_actor_position_still_flags_for_the_collected_run() -> None:
    # The anti-regression that matters: splicing credential-length material
    # where the predictor id belongs must not ride the exemption out. Two
    # independent pins catch it — base64 is mixed-case while the actor segment
    # is lowercase-only, and the segment is capped below the length at which
    # the detector judges a run at all.
    blob = base64.b64encode(bytes(range(7, 47))).decode().replace("/", "A")
    assert len(blob) >= 40
    assert not blob.islower()  # mixed case: outside the exempted charset
    assert "high-entropy" in _scan_for_run(_own_run_line(actor=blob), _OWN_RUN_ID)
    # And re-encoded into the exempted charset exactly, so only the length cap
    # stands between it and the exemption — which is the pin that matters.
    rng = random.Random(20260816)
    lowered = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(44))
    assert set(lowered) <= set("abcdefghijklmnopqrstuvwxyz0123456789")
    assert "high-entropy" in _scan_for_run(_own_run_line(actor=lowered), _OWN_RUN_ID)


def test_a_prefixed_or_suffixed_candidate_is_not_exempt() -> None:
    # The anchor is fullmatch plus the segment charset: a lowercase, in-cap
    # extension is absorbed as a free segment (the accepted residual the cap
    # boundary test prices), while mixed-case or over-cap material defeats
    # the exemption at whichever end it grew. A later switch to `search`, or
    # a widened segment charset, fails here first.
    assert _is_own_run_path(f"xpredictions/gemini-baseline/{_OWN_RUN_ID}", _OWN_RUN_ID)
    assert not _is_own_run_path(f"Xpredictions/gemini-baseline/{_OWN_RUN_ID}", _OWN_RUN_ID)
    suffixed = f"predictions/gemini-baseline/{_OWN_RUN_ID}AAAAAAAA"
    assert not _is_own_run_path(suffixed, _OWN_RUN_ID)


def test_the_length_cap_boundary_is_exempt_at_24_and_not_above() -> None:
    # The accepted residual, pinned at its boundary: a 24-char lowercase
    # segment rides the exemption out — deliberately, because the same string
    # standalone sits below the length at which the entropy rule judges a run
    # at all, so no standalone conviction is lost. Raising the cap is a test
    # change, never a quiet widening.
    rng = random.Random(20260817)
    at_cap = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(24))
    assert _scan_for_run(_own_run_line(actor=at_cap), _OWN_RUN_ID) == []
    assert _scan(at_cap) == []  # invisible standalone: the residual costs no detection
    assert not _is_own_run_path(f"predictions/{at_cap}x/{_OWN_RUN_ID}", _OWN_RUN_ID)


def test_an_uppercase_actor_segment_is_not_exempt() -> None:
    # Registry ids are lowercase slugs. A mixed-case segment is outside the
    # exempted charset, so the run is scored as any other candidate would be.
    line = _own_run_line(actor="Gemini-Baseline")
    assert "high-entropy" in _scan_for_run(line, _OWN_RUN_ID)


def test_the_evaluations_ledger_path_is_clean_either_way() -> None:
    # `evaluations/<evaluator>/<predictor>/<run id>` carries three slashes, so
    # it reaches the per-segment branch and is never scored whole — every
    # segment is under the 40-char floor. (Whole it would score 0.735-0.754,
    # under the bar anyway.) It is clean before the exemption and stays clean
    # after, which is what pins the exemption to *adding* no verdict here.
    line = f'"query": "mkdir -p evaluations/claude-baseline/gemini-baseline/{_OWN_RUN_ID}"'
    path = f"evaluations/claude-baseline/gemini-baseline/{_OWN_RUN_ID}"
    assert path.count("/") >= 3  # the reason: per-segment branch, never scored whole
    assert _scan(line, known=(_TOKEN,)) == []
    assert _scan_for_run(line, _OWN_RUN_ID, known=(_TOKEN,)) == []


def _own_run_file_line(
    actor: str = "codex-baseline", run_id: str = _OWN_RUN_ID, stem: str = "evaluation"
) -> str:
    """A cell's logged reference to its own output file, relative to the ledger parent.

    The form a cell writes once it has changed into `predictions/` or
    `evaluations/<evaluator>/`: `<actor>/<run id>/<file>`. Two slashes, so the
    run is scored whole — and the `.json` suffix falls outside the candidate
    charset, so the stem is what the detector sees.
    """
    return f'"query": "import json; json.load(open(\'{actor}/{run_id}/{stem}.json\'))"'


def test_own_run_output_file_path_flags_without_the_run_id_and_is_clean_with_it() -> None:
    # The evaluate-seam regression: a judge validating its own per-predictor
    # output logged `codex-baseline/<run id>/evaluation` — 42 chars, four
    # classes, 0.843 normalized entropy with this run id (0.826 in the run
    # that surfaced it) — and the hit withheld a whole clean 18-cell run.
    # Told which run it is collecting, the scan recognizes the layout.
    line = _own_run_file_line()
    assert _scan(line, known=(_TOKEN,)) == ["high-entropy"]
    assert _scan_for_run(line, _OWN_RUN_ID, known=(_TOKEN,)) == []
    # The predict seam writes the same relative form.
    assert _scan_for_run(_own_run_file_line(stem="prediction"), _OWN_RUN_ID) == []


def test_an_underscored_file_stem_is_exempt_in_the_file_position_only() -> None:
    # `retrieval_log` carries the ledger's one extra separator; the file
    # position admits it. The actor position does not — an underscored
    # leading segment is outside the registry-slug charset and stays scored.
    line = _own_run_file_line(actor="claude-judge", stem="retrieval_log")
    assert _scan(line) == ["high-entropy"]
    assert _scan_for_run(line, _OWN_RUN_ID) == []
    underscored_actor = _own_run_file_line(actor="claude_judge", stem="retrieval_log")
    assert "high-entropy" in _scan_for_run(underscored_actor, _OWN_RUN_ID)


def test_evaluators_own_run_directory_is_exempt() -> None:
    # `evaluations/<evaluator>/<run id>` is the evaluate cell's own run
    # directory — two slashes, judged whole, and over the bar for every judge
    # in the registry (0.850, 0.853, 0.871 with this run id).
    for judge in ("claude-judge", "gemini-judge", "codex-judge"):
        line = f'"query": "mkdir -p evaluations/{judge}/{_OWN_RUN_ID}"'
        assert _scan(line) == ["high-entropy"]
        assert _scan_for_run(line, _OWN_RUN_ID) == []


def test_the_per_predictor_output_directory_is_exempt() -> None:
    # `<evaluator>/<predictor>/<run id>` is what an evaluate cell logs once
    # it has changed into `evaluations/` — two slashes, judged whole, 0.829-
    # 0.837 across judge/predictor pairs with this run id — while the same
    # layout under another run's id gets no relief.
    line = f'"query": "ls codex-judge/gemini-baseline/{_OWN_RUN_ID}"'
    assert _scan(line) == ["high-entropy"]
    assert _scan_for_run(line, _OWN_RUN_ID) == []
    assert "high-entropy" in _scan_for_run(line, "20260815T173750Z")


def test_a_different_runs_output_file_path_still_flags() -> None:
    # Equality, not shape, on the literal-free arm too: the same layout under
    # another run's id is exactly what an agent could invent.
    line = _own_run_file_line(run_id="20260815T173750Z")
    assert "high-entropy" in _scan_for_run(line, _OWN_RUN_ID)


def test_a_blob_in_the_file_position_still_flags() -> None:
    # The trailing segment carries the same two pins as the actor position:
    # base64 is mixed-case while the stem charset is lowercase, and the
    # segment is capped below the detector's judging floor.
    blob = base64.b64encode(bytes(range(7, 47))).decode().replace("/", "A")
    assert "high-entropy" in _scan_for_run(
        _own_run_file_line(stem=blob), _OWN_RUN_ID, known=(_TOKEN,)
    )


def test_the_literal_free_arm_is_pinned_by_fullmatch_at_both_ends() -> None:
    # With no ledger literal to anchor on, fullmatch and the segment charset
    # are the anchor together: any *short lowercase* leading segment rides
    # (the same accepted residual the 39-char boundary test pins), while a
    # candidate extended with mixed-case material — the charset both base64
    # alphabets live in — fails at whichever end it grew.
    assert _is_own_run_path(f"xcodex-baseline/{_OWN_RUN_ID}/evaluation", _OWN_RUN_ID)
    assert not _is_own_run_path(f"Xcodex-baseline/{_OWN_RUN_ID}/evaluation", _OWN_RUN_ID)
    assert not _is_own_run_path(f"codex-baseline/{_OWN_RUN_ID}/evaluationAAAAAAAA", _OWN_RUN_ID)
    assert _is_own_run_path(f"codex-baseline/{_OWN_RUN_ID}/evaluation", _OWN_RUN_ID)
    assert _is_own_run_path(f"codex-baseline/{_OWN_RUN_ID}", _OWN_RUN_ID)
    assert _is_own_run_path(f"evaluations/codex-judge/{_OWN_RUN_ID}", _OWN_RUN_ID)


def test_credential_length_segment_inside_a_path_still_flags() -> None:
    blob = base64.b64encode(bytes(range(7, 47))).decode().replace("/", "A")
    assert len(blob) >= 40
    line = f"cat /tmp/cache/{blob}/payload.bin"
    assert "high-entropy" in _scan(line)


def test_base64_up_to_two_slashes_is_still_judged_whole() -> None:
    # Two slashes is the boundary: only runs at three or more read as paths
    # and get the per-segment treatment, so a blob with a couple of incidental
    # slashes is still scored — and caught — as one opaque token.
    blob = base64.b64encode(bytes(range(7, 47))).decode().replace("/", "A")
    seeded = blob[:20] + "/" + blob[20:38] + "/" + blob[38:]
    assert seeded.count("/") == 2
    assert "high-entropy" in _scan(f"observed {seeded} in output")


def test_known_gap_base64_split_by_three_slashes_is_missed() -> None:
    # Pins this layer's dominant, deliberate gap (see _PATHLIKE_SLASHES): a
    # std-base64 secret carrying 3+ incidental slashes is scored per segment,
    # and segments under the 40-char floor go unscored. url-safe base64 has no
    # slashes, and a *known* secret is caught by containment regardless — this
    # test exists so the trade stays visible rather than silently widening.
    blob = base64.b64encode(bytes(range(7, 47))).decode().replace("/", "A")
    slashy = "/".join([blob[:14], blob[14:28], blob[28:42], blob[42:]])
    assert slashy.count("/") == 3
    assert _scan(f"observed {slashy} in output") == []
    # ...but containment still catches it when the value is a known secret.
    assert "known-token" in _scan(f"observed {slashy} in output", known=(slashy,))


# --- capture-time redaction: what the harness rewrites before it commits ---


# Synthetic stand-ins, never real credentials. The Fernet blob carries the
# shape a codex cell logs when a token rides in a tool-call payload: the v1
# version+timestamp header, then base64url ciphertext to ~487 chars, unpadded.
# Seeded rather than patterned, so it has a real token's entropy and the gate
# would genuinely withhold a run over it.
_FERNET = "gAAAAAB" + base64.urlsafe_b64encode(
    random.Random(20260804).randbytes(360)
).decode().rstrip("=")
_JWT = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
    ".eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkFnZW50In0"
    ".dBjftJeZ4CVP7mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
)
_OPAQUE = base64.urlsafe_b64encode(bytes(range(7, 71))).decode().rstrip("=")


@pytest.mark.parametrize(
    ("text", "rule"),
    [
        (_FERNET, "fernet-token"),
        (f'{{"message": "{_FERNET}"}}', "fernet-token"),
        # No left anchor: a token pasted into the middle of a longer run in
        # the same alphabet is still a token, and the prefix still finds it.
        ("session-" + _FERNET, "fernet-token"),
        (_JWT, "jwt"),
        ("sk-ant-api03-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7", "model-provider-key"),
        ("sk-ant-oat01-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7", "model-provider-key"),
        ("sk-proj-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7", "model-provider-key"),
        ("sk-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7", "model-provider-key"),
        ("ghp_" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC0eF2hiJ5k", "github-token"),
        ("gho_" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC0eF2hiJ5k", "github-token"),
        ("ghs_" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC0eF2hiJ5k", "github-token"),
        ("github_pat_" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC", "github-token"),
        ("AIza" + "SyD3fG6hJ9kL2mN5pQ8rS1tU4vW7xY0zA", "google-key"),
        ("ya29." + "a0AfH6SMBx3dE6gH9jK2mN5pQ8sT1vW4yZ7", "google-key"),
        ("tvly-" + "dev-aB3dE6gH9jK2mN5pQ8sT1vW4yZ7", "search-provider-key"),
        ("tvly-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7", "search-provider-key"),
        ("AKIA" + "IOSFODNN7EXAMPLE", "aws-key-id"),
        ("ASIA" + "IOSFODNN7EXAMPLE", "aws-key-id"),
        (_OPAQUE, "opaque"),
    ],
)
def test_credential_shapes_are_redacted(text: str, rule: str) -> None:
    redacted = redact_credentials(f"searched for {text} in the docket")
    assert f"[redacted:{rule}]" in redacted
    assert text not in redacted


_SHAPED = {
    "model-provider-key": "sk-proj-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7",
    "aws-session-token": "FwoG" + "ZXIvYXdzEA0aD" * 8,
    "jwt": _JWT,
    "github-token": "ghs_" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC0eF2hiJ5k",
    "aws-key-id": "AKIA" + "IOSFODNN7EXAMPLE",
    "google-key": "AIza" + "SyD3fG6hJ9kL2mN5pQ8rS1tU4vW7xY0zA",
    "slack-token": "xoxb-" + "123456789012-aBcDeFgHiJkL",
    "search-provider-key": "tvly-" + "dev-aB3dE6gH9jK2mN5pQ8sT1vW4yZ7",
}


@pytest.mark.parametrize("rule", sorted(_SHAPED))
@pytest.mark.parametrize(
    "place",
    [
        # A transcript is JSON, so a token a tool printed at the start of a
        # line reaches the scan as an escaped control character and then the
        # token, with no word boundary between the escape's letter and it.
        lambda token: json.dumps({"stdout": "ok\n" + token}),
        lambda token: json.dumps({"stdout": "ok\t" + token}),
        lambda token: json.dumps({"stdout": "ok\r\n" + token}),
        # A transcript nested in a tool result is escaped twice.
        lambda token: json.dumps({"result": json.dumps({"stdout": "ok\n" + token})}),
        # A control character JSON has no short escape for.
        lambda token: json.dumps({"stdout": "ok\x1b" + token}),
        lambda token: "ANTHROPIC_AUTH_" + token,
        # A coloured terminal line, and a query string in a logged URL.
        lambda token: json.dumps({"stdout": "\x1b[32mok\x1b[0m" + token}),
        lambda token: "https://example.com/v1?key%3D" + token,
    ],
)
def test_a_shaped_credential_is_found_after_a_json_escape_or_an_underscore(
    rule: str, place: Callable[[str], str]
) -> None:
    """With the entropy rule off, as on the transcript surface, the shapes are
    the whole gate, so they must hold wherever a transcript puts a token."""
    token = _SHAPED[rule]
    line = place(token)
    assert rule in {f.rule for f in scan_lines("transcript.json", [line], [], entropy=False)}
    redacted = redact_credentials(line)
    assert token not in redacted
    assert f"[redacted:{rule}]" in redacted


@pytest.mark.parametrize(
    ("token", "rule"),
    [
        ("sk-ant-oat01-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7", "model-provider-key"),
        ("github_pat_" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC", "github-token"),
    ],
)
def test_a_distinctive_prefix_is_found_glued_to_any_text(token: str, rule: str) -> None:
    line = "bearer" + token
    assert rule in {f.rule for f in scan_lines("t", [line], [], entropy=False)}
    assert token not in redact_credentials(line)


@pytest.mark.parametrize(
    "text",
    [
        "the task-force-on-pretrial-detention-and-release-reform report",
        "see MoneyJournalists.wordpress.example.com/2019/archive",
        "risk-adjusted-return-on-capital-employed-in-the-period",
        "docket entry 12: MAKIAVELLIANPRINCIPLES0 of the brief",
        r"C:\notes\task-force-on-pretrial-detention-and-release",
        # `\a` is no JSON escape, so it starts nothing.
        r"C:\ask-the-expert-forum-archive-2019-and-later",
        "weighs_" + "0123456789abcdef" * 3,
        "highs_" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC0eF2hiJ5k9",
    ],
)
def test_a_prefix_inside_an_ordinary_word_starts_no_match(text: str) -> None:
    assert scan_lines("t", [text], [], entropy=False) == []
    assert redact_credentials(text) == text


_SLUG_URL = (
    "https://www.courtlistener.com/opinion/4653305/"
    + "dcpp-vs-sk-and-ck-in-the-matter-of-jek-and-jak-fn-04-0619-15/"
)


@pytest.mark.parametrize(
    "text",
    [
        # An opinion URL whose slug carries a party's initials after a hyphen.
        f"[S.K.]({_SLUG_URL}).)",
        _SLUG_URL,
        "in-re-sk-and-jk-minors-under-the-age-of-eighteen-2019",
        # Common long caption words stay inside the segment cap.
        "state-v-sk-telecommunications-and-pharmaceuticals-holdings",
        # A slug that ends the line, and one closed by punctuation.
        "see dcpp-vs-sk-and-ck-in-the-matter-of-jek-and-jak",
        "(dcpp-vs-sk-and-ck-in-the-matter-of-jek-and-jak.)",
    ],
)
def test_a_hyphenated_slug_after_bare_sk_is_no_model_provider_key(text: str) -> None:
    """The prefix `sk-` after a hyphen is where an opinion slug puts initials;
    a tail of short lowercase segments is a caption, not a key."""
    assert scan_lines("reasoning.md", [text], [], entropy=False) == []
    assert redact_credentials(text) == text


@pytest.mark.parametrize(
    "token",
    [
        # Mixed case, with and without hyphens dividing it into short pieces.
        "sk-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7",
        "sk-proj-" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7",
        "sk-proj-" + "aB3d-E6gH-9jK2-mN5p-Q8sT-1vW4",
        "sk-" + "abcdefgh-ijklmnop-qrstuvwX",
        # An underscore is no slug character.
        "sk-" + "abcd_efgh-ijkl-mnop-qrst",
        # Single-case bodies no hyphen divides: hex, and a typed hex key.
        "sk-" + "0123456789abcdef" * 2,
        "sk-or-v1-" + "0123456789abcdef" * 4,
        # One over-cap segment convicts a tail that is otherwise slug-shaped.
        "sk-and-ck-" + "a1b2c3d4e5f6a7b8c9d0",
        # An empty segment is no slug.
        "sk-and-ck--in-the-matter-of-jek",
        "sk-and-ck-in-the-matter-of-jek-",
    ],
)
@pytest.mark.parametrize(
    "place",
    [
        lambda token: token,
        lambda token: f"https://example.com/opinion/123/dcpp-vs-{token}/",
        lambda token: json.dumps({"stdout": "ok\n" + token}),
    ],
)
def test_a_key_shaped_tail_after_bare_sk_is_still_a_model_provider_key(
    token: str, place: Callable[[str], str]
) -> None:
    line = place(token)
    rules = {f.rule for f in scan_lines("reasoning.md", [line], [], entropy=False)}
    assert "model-provider-key" in rules
    assert "[redacted:model-provider-key]" in redact_credentials(line)


def test_the_typed_anthropic_prefix_ignores_the_slug_reading() -> None:
    """The slug reading narrows the bare prefix only: a typed prefix convicts
    whatever follows it, a lowercase hyphenated tail included."""
    token = "sk-ant-api03-" + "and-ck-in-the-matter-of-jek"
    assert "model-provider-key" in {f.rule for f in scan_lines("t", [token], [], entropy=False)}
    assert token not in redact_credentials(token)


def _sk_rules(text: str) -> set[str]:
    return {f.rule for f in scan_lines("t", [text], [], entropy=False)}


def test_the_slug_reading_stops_at_its_segment_cap() -> None:
    at_cap = "sk-and-ck-" + "a" * 19 + "-in-the-matter"
    over_cap = "sk-and-ck-" + "a" * 20 + "-in-the-matter"
    assert _sk_rules(at_cap) == set()
    assert _sk_rules(over_cap) == {"model-provider-key"}


def test_the_slug_reading_stops_at_its_segment_count() -> None:
    at_count = "sk-" + "-".join(["ab"] * 40)
    over_count = "sk-" + "-".join(["ab"] * 41)
    assert _sk_rules(at_count) == set()
    assert _sk_rules(over_count) == {"model-provider-key"}
    assert redact_credentials(over_count) == "[redacted:model-provider-key]"


@pytest.mark.parametrize(
    "text",
    [
        "x_sk-and-ck-in-the-matter-of-jek-and-jak",
        "dcpp-vs-sk-and-ck-in-the-matter-of-jek_2019.pdf",
    ],
)
def test_an_underscore_beside_the_slug_reads_as_the_rule_says(text: str) -> None:
    """An underscore starts a match like any boundary, and one inside the
    tail is no slug character."""
    expected = set() if text.startswith("x_") else {"model-provider-key"}
    assert _sk_rules(text) == expected


@pytest.mark.parametrize(
    "token",
    [
        "sk-" + "3f2a9c1e-7b4d-4e8a-9c1f-0a2b3c4d5e6f",
        "sk-team-master-key-prod-2024",
        "sk-proj-" + "abcd1234efgh5678-ijkl9012mnop3456",
    ],
)
def test_a_lowercase_hyphenated_key_is_the_stated_miss(token: str) -> None:
    """Pinned so the residual the module states cannot widen or narrow
    unnoticed: by shape these read as slugs, and containment is what finds
    one the pipeline holds."""
    assert _sk_rules(token) == set()
    assert scan_lines("t", [token], [token], entropy=False) == [
        Finding(path="t", rule="known-token", line=1)
    ]


def test_a_long_chain_of_bare_prefixes_is_read_in_bounded_time() -> None:
    """A declined tail consumes nothing, so the reading must be bounded per
    start or a run of repeated prefixes costs the square of its length."""
    chain = "sk-" * 100_000 + "x "
    started = time.perf_counter()
    assert _sk_rules(chain) == {"model-provider-key"}
    assert "sk-" not in redact_credentials(chain)
    # Slug-shaped runs, each inside both caps, so every start is declined.
    declined = ("vs-" + "sk-" * 39 + "x ") * 5_000
    assert _sk_rules(declined) == set()
    assert redact_credentials(declined) == declined
    assert time.perf_counter() - started < 10


# A dotted `<public-id>.<secret>` credential — the shape config-service and
# vault tokens take, and the one that a value class stopping at `.` would
# redact only the front half of.
_DOTTED = "aaaa1111bbbb2222.cccc3333dddd4444"


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        (f"Authorization: Bearer {_OPAQUE}", _OPAQUE),
        (f'{{"headers": {{"Authorization": "Bearer {_OPAQUE}"}}}}', _OPAQUE),
        (f'{{"api_key": "{_TOKEN}"}}', _TOKEN),
        (f"x-api-key={_TOKEN}", _TOKEN),
        (f"password: {_TOKEN}", _TOKEN),
        (f"password: {_DOTTED}", _DOTTED),
        (f'{{"proxy-authorization": "Basic {_TOKEN}"}}', _TOKEN),
    ],
)
def test_credential_headers_and_assignments_are_redacted(text: str, secret: str) -> None:
    redacted = redact_credentials(text)
    assert "[redacted:credential]" in redacted
    # No usable fragment of the value may survive. A rule that redacted only
    # part of a dotted credential would leave the secret half behind *and*
    # rewrite the line past what the collect scan would have flagged.
    for start in range(0, len(secret) - 12):
        assert secret[start : start + 12] not in redacted


def test_a_message_payload_loses_only_the_token_span() -> None:
    # The shape capture-time redaction exists to survive: a delegated-agent
    # `send_message` payload is exactly the evidence the leakage grading reads,
    # so the credential-shaped *span* goes and the instruction around it stays
    # legible. A rule that ate the containing value instead would leave the
    # audit trail unrecoverable.
    prose = (
        "Review the cell's flags.json and report whether the delegated "
        "reviewer read outside its own prediction path."
    )
    redacted = redact_credentials(f'{{"message": "{prose} {_FERNET}"}}')
    assert redacted == f'{{"message": "{prose} [redacted:fernet-token]"}}'
    assert _FERNET not in redacted


# A long run in the base64url alphabet that carries the Fernet header without
# any of a token's entropy. Synthetic and periodic rather than drawn from a
# captured payload: it stands for the class the confirmation exists to spare —
# agent-authored text long enough, and in the right alphabet, to be convicted
# by a six-character prefix alone — not for any particular observed payload.
_PATTERNED_RUN = "gAAAAAB" + "Xy7qL2m9Vt4Rz8Wc" * 30

# The same class in the shape it actually turns up in: a readable identifier
# run, where `_` carries the word breaks that would otherwise end the match.
_IDENTIFIER_RUN = (
    "gAAAAAB-report_whether_the_delegated_reviewer_read_outside_its_own_cell"
    "-listing_under_the_committed_predictions_tree_evaluations_entry_four"
)


def test_a_low_entropy_run_carrying_the_fernet_prefix_survives() -> None:
    # Left whole, not partly rewritten: the prefix says where a token *could*
    # start, and the entropy discriminator — the same one the opaque rule and
    # the scan use — says this run is not one.
    assert redact_credentials(_PATTERNED_RUN) == _PATTERNED_RUN
    # And withdrawing the rewrite costs the gate nothing *here*, because the
    # scan reads the identical run on the identical threshold and finds
    # nothing either. Where that symmetry would have cost something — a real
    # token diluted below the bar — the windowed score keeps the redaction;
    # see the test below.
    assert _scan(_PATTERNED_RUN) == []
    assert _scan(f'{{"message": "{_PATTERNED_RUN}"}}') == []
    assert redact_credentials(_IDENTIFIER_RUN) == _IDENTIFIER_RUN
    assert _scan(_IDENTIFIER_RUN) == []


@pytest.mark.parametrize(
    "diluted",
    [
        # Filler after the token, in the same separator-free alphabet.
        _FERNET[:140] + "_standing_doctrine" * 16,
        _FERNET[:140] + "Aa1_" * 200,
        # And before it — worse, because the greedy match starts at the *first*
        # header and swallows the real token, so the genuine occurrence inside
        # the span is never offered to the rule a second time.
        "gAAAAA" + "Aa1_" * 300 + _FERNET[:140],
        "gAAAAA" + "_standing_doctrine" * 40 + _FERNET[:140],
    ],
    ids=["words-after", "padding-after", "padding-before", "words-before"],
)
def test_a_token_diluted_with_low_entropy_filler_is_still_redacted(diluted: str) -> None:
    # The evasion a whole-span-average confirmation opens: the match is greedy
    # over an alphabet with no separator, so an agent can pad a real token
    # until the span's mean entropy falls under the bar. The scan cannot
    # backstop this one — it scores the same maximal run on the same
    # threshold — so redaction is the only layer, and it has to hold.
    assert _scan(diluted) == [], "the scan is blind here; redaction is the only layer"
    redacted = redact_credentials(f'{{"message": "{diluted}"}}')
    assert "[redacted:fernet-token]" in redacted
    assert _FERNET[:60] not in redacted


def _fernet_token(plaintext_bytes: int, rng: random.Random) -> str:
    """A synthetic token in the real Fernet v1 layout — never a real credential.

    Version byte, 64-bit timestamp, IV, whole cipher blocks, 32-byte HMAC. The
    shortest such token is 100 base64url characters.
    """
    body = (
        b"\x80"
        + struct.pack(">Q", 1786000000)
        + rng.randbytes(16)
        + rng.randbytes(((plaintext_bytes // 16) + 1) * 16)
        + rng.randbytes(32)
    )
    return base64.urlsafe_b64encode(body).decode().rstrip("=")


def test_real_fernet_tokens_are_redacted_at_every_plaintext_size() -> None:
    # The confirmation may not cost the rule its actual job. At minimum token
    # length one 64-char window is a large enough fraction of the whole that
    # sampling variance starts to bite; scoring the whole run alongside the
    # windows, at a quarter-window stride, is what holds this case.
    rng = random.Random(20260814)
    for plaintext in (1, 16, 32, 256, 1024):
        for _ in range(200):
            token = _fernet_token(plaintext, rng)
            assert token.startswith("gAAAAA")
            assert redact_credentials(token) == "[redacted:fernet-token]"


def test_a_token_straddling_the_match_ceiling_is_still_redacted() -> None:
    # The seam between the repeat ceiling and the decline path: a header
    # landing in the last window-width of a ceiling-bounded match is consumed
    # with that match — `re.sub` resumes past it — so the token behind it is
    # never offered to the rule a second time, and the padded run blinds the
    # opaque rule and the scan alike. Confirming over the maximal alphabet run
    # rather than over the truncated match is what sees it.
    #
    # Swept across the band rather than probed at one offset: the failure is
    # alignment-dependent, so a single point would pass by luck.
    token = _fernet_token(32, random.Random(20260815))
    for offset in range(_MAX_SEGMENT - 60, _MAX_SEGMENT + 7):
        filler = "Aa1_" * ((offset - 6) // 4) + "A" * ((offset - 6) % 4)
        text = "gAAAAA" + filler + token
        assert text.index(token) == offset, "fixture must place the header where intended"
        assert _scan(text) == [], "the scan is blind here too; redaction is the only layer"
        assert token[:60] not in redact_credentials(text)


def test_redaction_never_leaves_a_run_the_scan_would_have_withheld() -> None:
    # The property that makes rewriting-instead-of-withholding safe: whatever
    # redaction touches, what it leaves behind is clean by the gate's own
    # detectors — a partial redaction that silenced a finding would be worse
    # than no redaction at all.
    for text in (
        f'{{"message": "{_FERNET}"}}',
        f"Authorization: Bearer {_OPAQUE}",
        f"password: {_DOTTED}",
        f"api_key = {_TOKEN}",
        "ghp_" + "aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC0eF2hiJ5k",
        "AKIA" + "IOSFODNN7EXAMPLE",
    ):
        assert _scan(text) != [], "fixture must be something the gate would catch"
        assert _scan(redact_credentials(text)) == []


@pytest.mark.parametrize(
    "text",
    [
        # Docket prose, at the length a real query slice runs to.
        "The petition for a writ of certiorari to the United States Court of "
        + "Appeals for the Ninth Circuit presents the question whether the "
        + "court of appeals correctly held that respondents lacked standing.",
        "Docket 22-1078; consolidated with 1:22-cv-01234 (D.D.C.); see 570 U.S. 205 (2013).",
        "params_digest: 9f86d081884c7d65",
        "sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "evt-petition-disposition",
        "https://www.courtlistener.com/api/rest/v4/search/"
        + "?q=cited_by%3A12345&type=o&order_by=dateFiled%20desc&court=scotus",
        "https://www.supremecourt.gov/DocketPDF/25/25-962/401003/"
        + "20260316144707617_25-962acPresidentProTemporeOfTheState.pdf",
        "/home/runner/work/fedcourtsai/fedcourtsai/data/cases/scotus/24-1234/events/"
        + "evt-petition-disposition/predictions/claude-baseline/20260710T120000Z/"
        + "08bfc68e-3166-4d04-a5d6-90dacf06c4d4/prediction.json",
        "run_id: 20260716T123618Z",
        "token: COURTLISTENER_API_TOKEN is configured for the MCP server",
        "Trump-v-United-States-Petition-For-Writ-Of-Certiorari-Granted-In-Part-2026",
        "mcp__courtlistener__search",
        # `bearer` and `basic` are ordinary English next to a 16-char run, so
        # the rule anchors on a credential keyword rather than on the scheme.
        "the bearer of the note assumed basic responsibilities1 under the order",
    ],
)
def test_legitimate_capture_content_survives_redaction(text: str) -> None:
    assert redact_credentials(text) == text


def test_redaction_is_idempotent() -> None:
    once = redact_credentials(f'{{"message": "{_FERNET}"}}')
    assert redact_credentials(once) == once


def test_redaction_terminates_on_a_hostile_payload() -> None:
    # Every variable run in the patterns is repeat-bounded, because the text
    # redaction reads is agent-influenced and arrives uncapped: an unbounded
    # `{n,}` either side of a required literal backtracks quadratically, which
    # is a hung capture step and a lost cell rather than a slow one. The
    # fernet rule adds a second way to spend forever — its confirmation reads
    # the whole alphabet run each match sits in, so a payload made of nothing
    # but headers would rescore the same run once per header if the verdict
    # were not remembered across the pass.
    started = time.monotonic()
    redact_credentials("-eyJ" * 50_000)
    redact_credentials("gAAAAA" * 50_000)
    assert time.monotonic() - started < 10


def _transcript_line() -> str:
    """One execution-log line shaped like real engine output: prose plus the
    server-generated ids whose entropy the generic heuristic convicts."""
    rng = random.Random(20260814)
    ident = "".join(
        rng.choice("ABCDEFGHJKMNPQRSTVWXYZabcdefghjkmnpqrstvwxyz0123456789") for _ in range(40)
    )
    return (
        '{"type":"assistant","message":{"id":"msg_' + ident + '",'
        '"content":[{"type":"tool_use","id":"toolu_01' + ident[:22] + '",'
        '"name":"Write","input":{"file_path":"/tmp/qp-labels.jsonl"}}]}}'
    )


def test_cli_transcript_file_skips_only_the_entropy_heuristic(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # As an --extra-file the transcript's own ids convict it; as a
    # --transcript-file the same bytes pass, because the generic entropy
    # heuristic is the one detector its format guarantees to trip.
    changes = _write_tree(tmp_path, "clean artifact.\n")
    transcript = tmp_path / "claude-execution-output.json"
    transcript.write_text(_transcript_line() + "\n")
    monkeypatch.chdir(tmp_path)
    as_extra = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--extra-file",
            str(transcript),
        ],
    )
    assert as_extra.exit_code == 1
    assert "high-entropy" in as_extra.output
    as_transcript = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--transcript-file",
            str(transcript),
        ],
    )
    assert as_transcript.exit_code == 0


def test_cli_transcript_file_still_catches_a_credential(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The detectors that can actually name a secret in a transcript all still
    # run: the known-token containment and the structured credential shapes.
    changes = _write_tree(tmp_path, "clean artifact.\n")
    secret = "sk-ant-" + "x1Yz" * 12
    transcript = tmp_path / "claude-execution-output.json"
    transcript.write_text(_transcript_line() + "\n" + f'{{"leak":"{secret}"}}\n')
    monkeypatch.setenv("LIVE_SECRET_SOURCE", secret)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--known-secret-env",
            "LIVE_SECRET_SOURCE",
            "--transcript-file",
            str(transcript),
        ],
    )
    assert result.exit_code == 1
    assert "known-token" in result.output


def test_cli_run_id_exempts_only_the_collected_runs_own_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The same bytes, the same tree, opposite verdicts: without --run-id the
    # cell's own output directory withholds the run, with it the scan passes.
    changes = _write_tree(tmp_path, _own_run_line() + "\n")
    monkeypatch.chdir(tmp_path)
    without = runner.invoke(app, ["scan-diff-for-secrets", "--name-status-file", str(changes)])
    assert without.exit_code == 1
    assert "high-entropy" in without.output
    with_run_id = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--run-id",
            _OWN_RUN_ID,
        ],
    )
    assert with_run_id.exit_code == 0
    assert "secret scan OK" in with_run_id.output


def test_cli_a_malformed_run_id_is_a_misconfiguration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The run id is the one caller-supplied value that defines the exemption's
    # shape, so an interpolation gone wrong must fail closed as a scan
    # misconfiguration, never widen the exemption. On a dirty tree the findings
    # exit (1) wins — the malformed id is nulled, so the offending line still
    # flags; on a clean tree the misconfiguration itself (2) surfaces.
    dirty = _write_tree(tmp_path, _own_run_line() + "\n")
    monkeypatch.chdir(tmp_path)
    args = ["scan-diff-for-secrets", "--run-id", "predictions/not-a-run-id"]
    result = runner.invoke(app, [*args, "--name-status-file", str(dirty)])
    assert result.exit_code == 1
    assert "not a run id" in result.output
    assert "high-entropy" in result.output  # the exemption was not applied

    clean_dir = tmp_path / "clean"
    clean_dir.mkdir()
    clean = _write_tree(clean_dir, "nothing to see\n")
    monkeypatch.chdir(clean_dir)
    result = runner.invoke(app, [*args, "--name-status-file", str(clean)])
    assert result.exit_code == 2
    assert "not a run id" in result.output


def test_cli_run_id_does_not_silence_containment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # --run-id narrows one heuristic, not the gate: a live credential in the
    # same file as the exempted path is still caught, and the run withheld.
    changes = _write_tree(tmp_path, _own_run_line() + f"\nleak {_TOKEN}\n")
    monkeypatch.setenv("FAKE_SECRET_SOURCE", _TOKEN)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--known-secret-env",
            "FAKE_SECRET_SOURCE",
            "--run-id",
            _OWN_RUN_ID,
        ],
    )
    assert result.exit_code == 1
    assert "known-token" in result.output
    assert "high-entropy" not in result.output


def test_cli_missing_transcript_file_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    changes = _write_tree(tmp_path, "clean artifact.\n")
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--transcript-file",
            str(tmp_path / "never-written.json"),
        ],
    )
    assert result.exit_code == 2
    assert "transcript file" in result.output


def test_transcript_surface_catches_prefixed_keys_without_the_known_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The structured shapes are what carry the transcript surface when no
    # known-secret env var is named: a provider key and a JWT must both
    # convict without containment.
    changes = _write_tree(tmp_path, "clean artifact.\n")
    rng = random.Random(20260814)
    tail = "".join(rng.choice("ABCDEFabcdef0123456789") for _ in range(60))
    transcript = tmp_path / "claude-execution-output.json"
    transcript.write_text(
        f'{{"leak":"sk-ant-api03-{tail}"}}\n'
        + '{"env":"eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJydW5uZXIifQ.'
        + tail[:20]
        + '"}\n'
    )
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--transcript-file",
            str(transcript),
        ],
    )
    assert result.exit_code == 1
    assert "model-provider-key" in result.output
    assert "jwt" in result.output


# --- a cell's retrieval pair ---

# Two files hold what a cell's tool calls carried: `retrieval_log.json`, which
# the harness captures, and `retrieval.md`, which the agent writes as its own
# account of the same calls. Both are scanned by every detector except the
# generic entropy heuristic, which reads a document URL or a search query as
# an opaque blob; every other file the cell writes keeps it.

_CELL_RUN_ID = "20260916T201911Z"
_CELL_CASE = ("scotus", 73274859)
_CELL_EVENT = "evt-brief-judgment"

# A masked stand-in for the Court's Rules PDF, same host and directory and a
# filename of the same length. The candidate the heuristic extracts runs from
# the host's last label to the extension — 42 characters over four character
# classes, 0.849 normalized entropy against the 0.82 bar, and two slashes, one
# short of the per-segment branch, so it is judged whole and convicted.
_COURT_URL = "https://www.supremecourt.gov/filingandrules/2023RulesOfTheCourt_ADA.pdf"


def _cell_event(root: Path) -> EventPaths:
    return CasePaths(root / "data", *_CELL_CASE).event(_CELL_EVENT)


def _write_cell_file(root: Path, path: Path, content: str) -> str:
    """Write one of a cell's files and return its repo-relative path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path.relative_to(root).as_posix()


def _scan_cell_file(root: Path, path: Path, line: str, known: tuple[str, ...] = ()) -> list[str]:
    """Scan one cell file through ``scan_changes``, which owns the per-file switch."""
    rel = _write_cell_file(root, path, line + "\n")
    return [f.rule for f in scan_changes(parse_name_status(f"A\t{rel}\n"), root, known)]


def test_the_scoped_surface_is_the_layout_paths_builds(tmp_path: Path) -> None:
    # Pinned against `fedcourtsai.paths` rather than a literal, so a layout
    # change cannot silently widen or void the scoping.
    event = _cell_event(tmp_path)
    for path in (
        event.prediction_retrieval("codex-baseline", _CELL_RUN_ID),
        event.prediction_retrieval_log("codex-baseline", _CELL_RUN_ID),
        event.evaluation_retrieval("claude-judge", _CELL_RUN_ID),
        event.evaluation_retrieval_log("claude-judge", _CELL_RUN_ID),
    ):
        assert is_cell_retrieval_file(path.relative_to(tmp_path).as_posix())
    # The same cell's composed surfaces are not the scoped one.
    for path in (
        event.reasoning("codex-baseline", _CELL_RUN_ID),
        event.prediction_flags("codex-baseline", _CELL_RUN_ID),
        event.evaluation_flags("claude-judge", _CELL_RUN_ID),
    ):
        assert not is_cell_retrieval_file(path.relative_to(tmp_path).as_posix())
    # ...and neither is a file that merely carries the name somewhere else,
    # nor one reached through a traversal component.
    assert not is_cell_retrieval_file("data/cases/scotus/73274859/retrieval.md")
    assert not is_cell_retrieval_file(
        "data/cases/scotus/../events/evt-brief-judgment/"
        + "predictions/codex-baseline/20260916T201911Z/retrieval.md"
    )
    assert not is_cell_retrieval_file(
        "data/cases/scotus/73274859/events/evt-brief-judgment/"
        + "predictions/codex-baseline/notarun/retrieval.md"
    )


def test_the_predict_cells_own_run_path_passes_in_a_retrieval_file(tmp_path: Path) -> None:
    # The first withheld shape: a logged `mkdir -p predictions/<actor>/<run
    # id>`, which scores 0.829 whole. The run-id exemption covers it only when
    # the caller names the run; in a retrieval file it passes either way.
    line = _own_run_line()
    event = _cell_event(tmp_path)
    log = event.prediction_retrieval_log("gemini-baseline", _OWN_RUN_ID)
    assert _scan_cell_file(tmp_path, log, line, known=(_TOKEN,)) == []
    prose = event.reasoning("gemini-baseline", _OWN_RUN_ID)
    assert _scan_cell_file(tmp_path, prose, line, known=(_TOKEN,)) == ["high-entropy"]


def test_the_evaluate_cells_relative_output_path_passes_in_a_retrieval_file(
    tmp_path: Path,
) -> None:
    # The second withheld shape: a judge validating its own outputs from
    # inside `evaluations/<evaluator>/` logs `<predictor>/<run id>/evaluation`,
    # which scores 0.826 whole.
    run_id = "20260824T231401Z"
    line = f'"query": "test -s codex-baseline/{run_id}/evaluation.json"'
    event = _cell_event(tmp_path)
    log = event.evaluation_retrieval_log("claude-judge", run_id)
    assert _scan_cell_file(tmp_path, log, line, known=(_TOKEN,)) == []
    prose = event.reasoning("gemini-baseline", run_id)
    assert _scan_cell_file(tmp_path, prose, line, known=(_TOKEN,)) == ["high-entropy"]


def test_a_court_document_url_passes_in_both_retrieval_files(tmp_path: Path) -> None:
    # The third withheld shape, in the two places one round recorded it: the
    # harness's captured tool call, and the agent's account of the same call.
    # Released by where the file sits, not by anything about the URL — the
    # same address in the cell's prose is scored exactly as before.
    event = _cell_event(tmp_path)
    logged = f'{{"tool": "fetch", "query": "{_COURT_URL}"}}'
    narrated = f"I read the Court's Rules for the Rule 10 criteria: <{_COURT_URL}>."
    assert (
        _scan_cell_file(
            tmp_path, event.prediction_retrieval_log("codex-baseline", _CELL_RUN_ID), logged
        )
        == []
    )
    assert (
        _scan_cell_file(
            tmp_path, event.prediction_retrieval("codex-baseline", _CELL_RUN_ID), narrated
        )
        == []
    )
    assert _scan_cell_file(tmp_path, event.reasoning("codex-baseline", _CELL_RUN_ID), narrated) == [
        "high-entropy"
    ]


def test_agent_prose_in_the_same_cell_keeps_the_entropy_heuristic(tmp_path: Path) -> None:
    # The scoping is per file, not per cell: an opaque blob in the reasoning
    # the predictor composed still withholds the run.
    blob = base64.urlsafe_b64encode(bytes(range(23, 63))).decode().rstrip("=")
    event = _cell_event(tmp_path)
    prose = event.reasoning("codex-baseline", _CELL_RUN_ID)
    assert _scan_cell_file(tmp_path, prose, f"note: {blob}") == ["high-entropy"]


def test_structured_shapes_still_fire_in_a_retrieval_file(tmp_path: Path) -> None:
    # Only the generic heuristic is off there. Every rule that can name a
    # credential by its shape still reads the file.
    event = _cell_event(tmp_path)
    log = event.prediction_retrieval_log("codex-baseline", _CELL_RUN_ID)
    assert "jwt" in _scan_cell_file(tmp_path, log, f'{{"seen": "{_JWT}"}}')
    assert "keyword-assignment" in _scan_cell_file(
        tmp_path, log, '{"header": "x-api-key: 4f1c8b2e9a7d6035"}'
    )
    narrative = event.prediction_retrieval("codex-baseline", _CELL_RUN_ID)
    assert "aws-key-id" in _scan_cell_file(tmp_path, narrative, "I saw AKIAIOSFODNN7EXAMPLE.")


def test_a_fernet_token_leaves_a_retrieval_log_at_capture(tmp_path: Path) -> None:
    # The one credential shape the scan's structured set does not name is
    # rewritten a layer earlier, by capture-time redaction, so what reaches
    # the scanned file carries a marker rather than a token.
    captured = redact_credentials(f'{{"result": "{_FERNET}"}}')
    assert _FERNET not in captured
    assert "[redacted:fernet-token]" in captured
    event = _cell_event(tmp_path)
    log = event.prediction_retrieval_log("codex-baseline", _CELL_RUN_ID)
    assert _scan_cell_file(tmp_path, log, captured) == []


def test_a_live_credential_in_a_retrieval_file_still_trips(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Containment is what carries the scoped surface: the literal value of a
    # credential the pipeline holds withholds the run from a retrieval file
    # exactly as from anywhere else, in any of the cheap encodings.
    event = _cell_event(tmp_path)
    rel = _write_cell_file(
        tmp_path,
        event.prediction_retrieval_log("codex-baseline", _CELL_RUN_ID),
        f'{{"query": "curl -H x: {base64.b64encode(_TOKEN.encode()).decode()}"}}\n',
    )
    changes = tmp_path / "changes.txt"
    changes.write_text(f"A\t{rel}\n")
    monkeypatch.setenv("FEDCOURTS_TEST_TOKEN", _TOKEN)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "scan-diff-for-secrets",
            "--name-status-file",
            str(changes),
            "--known-secret-env",
            "FEDCOURTS_TEST_TOKEN",
        ],
    )
    assert result.exit_code == 1
    assert "known-token" in result.output


def test_the_extra_file_surface_is_scoped_by_the_option_not_the_filename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The rendered PR body and flag roll-up keep the heuristic wherever they
    # are written, so a path that happens to look like a retrieval file buys
    # a `--extra-file` nothing.
    changes = _write_tree(tmp_path, "clean artifact.\n")
    blob = base64.urlsafe_b64encode(bytes(range(31, 71))).decode().rstrip("=")
    body = tmp_path / "retrieval.md"
    body.write_text(f"flag quoted: {blob}\n")
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        ["scan-diff-for-secrets", "--name-status-file", str(changes), "--extra-file", str(body)],
    )
    assert result.exit_code == 1
    assert "high-entropy" in result.output
