"""Blind grading: the staged copy carries no identity, and the round trip restores it.

Two failures matter more than the rest and both are silent, so both are pinned
here. A leaked identifier in the staging area defeats the whole barrier without
anything erroring; and an alias that survives to the ledger keys an evaluation on
a name no predictor answers to — which ``stamp-cell`` absorbs quietly (its
prediction join simply misses and writes no claim block) and only ``validate``
reports.

The leak test deliberately does **not** reuse the module's own scrub pattern to
decide what counts as a leak: a test that grades an implementation with the
implementation's own ruler cannot see a boundary bug. It reads the forbidden
terms off the live registries and pricing tables and searches for them as plain
case-insensitive substrings, in file bodies *and* in filenames.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from fedcourtsai import blinding, tool_usage
from fedcourtsai.agent_flags import CellCoordinates
from fedcourtsai.blinding import (
    ALIAS_PREFIX,
    CELL_ACCOUNT_TERMS,
    ENGINE_TERMS,
    BlindingError,
    assign_aliases,
    provision_blinded_predictions,
    unblind_evaluations,
)
from fedcourtsai.cli import _flag_names_the_judge_wrote, app
from fedcourtsai.paths import CasePaths
from fedcourtsai.pricing import DEFAULT_MODELS, MODEL_RATES
from fedcourtsai.registry import load_evaluators, load_predictors
from fedcourtsai.schemas import (
    AgentFlag,
    AgentFlags,
    Disposition,
    Evaluation,
    EvaluatorConfig,
    EventKind,
    ModelUsage,
    Outcome,
    PredictableEvent,
    Prediction,
    PredictionContext,
    PredictorConfig,
    RetrievalCall,
    RetrievalLog,
    SemanticClaim,
    Stage,
    UsageRole,
)
from fedcourtsai.serialize import read_model, write_json, write_text, write_yaml
from fedcourtsai.validate import (
    check_evaluation_targets,
    run_ledger_referential_checks,
    validate_ledger,
)

runner = CliRunner()

CONFIG_ROOT = Path("config")
WORKFLOWS_ROOT = Path(".github/workflows")
COURT = "scotus"
DOCKET = 73369987
EVENT = "evt-petition-disposition"
PREDICT_RUN = "20260718T000130Z"
EVALUATE_RUN = "20260801T090000Z"
EVALUATOR = "claude-judge"

# The three registry predictors, so the fixture ledger is the shape a real cell
# blinds — one candidate per engine, ids that embed the engine name.
CANDIDATES: tuple[tuple[str, str, str], ...] = (
    ("claude-baseline", "claude-code", "claude-fable-5"),
    ("codex-baseline", "codex", "gpt-5.6-sol"),
    ("gemini-baseline", "gemini", "gemini-3.1-pro-preview"),
)


# --- fixtures -----------------------------------------------------------------


def _seed_event(data_root: Path) -> None:
    event_paths = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    write_yaml(
        event_paths.event_file,
        PredictableEvent(
            event_id=EVENT,
            case_id=f"{COURT}/{DOCKET}",
            kind=EventKind.petition,
            stage=Stage.cert,
            title="Petition for a writ of certiorari",
            resolved=True,
        ),
    )
    write_json(
        event_paths.outcome,
        Outcome(
            case_id=f"{COURT}/{DOCKET}",
            event_id=EVENT,
            resolved_at=date(2026, 7, 20),
            actual_disposition=Disposition.denied,
            actual_granted=0,
        ),
    )


def _seed_prediction(
    data_root: Path,
    predictor_id: str,
    engine: str,
    model: str,
    *,
    run_id: str = PREDICT_RUN,
    created_at: datetime = datetime(2026, 7, 18, tzinfo=UTC),
    reasoning_doc: str = "reasoning.md",
) -> Path:
    """One predictor's full cell, in the shape the committed ledger actually holds."""
    event_paths = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    directory = event_paths.prediction_dir(predictor_id, run_id)
    write_json(
        event_paths.prediction(predictor_id, run_id),
        Prediction(
            case_id=f"{COURT}/{DOCKET}",
            event_id=EVENT,
            predictor_id=predictor_id,
            engine=engine,
            model=model,
            run_id=run_id,
            created_at=created_at,
            input_snapshot=f"data/cases/{COURT}/{DOCKET}/record/snapshots/2026-07-17.json",
            granted=0,
            probability=0.04,
            predicted_disposition=Disposition.denied,
            reasoning_doc=reasoning_doc,
            predicted_reasoning_doc="predicted_reasoning.md",
            context=PredictionContext(
                mode="forward",
                snapshot_date=date(2026, 7, 17),
                signals_observable=True,
                distribution_count=1,
                band="baseline",
                salience_version="sal-v1",
                term=2025,
            ),
            # Free text a merits cell writes and a grader is handed to grade.
            # Seeded on every cell (not only a merits one) because what is under
            # test is the mask, which is stage-blind.
            semantic_claims=[
                SemanticClaim(
                    claim_id="majority-ground",
                    proposition=f"{model} expects the textualist reading to carry the holding",
                )
            ],
        ),
    )
    write_text(
        directory / reasoning_doc,
        f"# Reasoning — {predictor_id}\n\nOne distribution; the band rate governs.\n",
    )
    write_text(
        directory / "predicted_reasoning.md",
        f"# Forecast — {predictor_id}\n\nDenial without comment at the next conference.\n",
    )
    # The self-identifying title line 125 committed retrieval.md files carry, plus
    # the digit-suffixed self-reference a model writes in prose.
    write_text(
        directory / "retrieval.md",
        f"# Retrieval log — {COURT}/{DOCKET} / {predictor_id} / {run_id}\n\n"
        f"Ran as {model} on {engine}. I am GPT5. Consulted `metrics/statpack.md` only.\n",
    )
    write_json(
        event_paths.prediction_retrieval_log(predictor_id, run_id),
        RetrievalLog(
            case_id=f"{COURT}/{DOCKET}",
            run_id=run_id,
            role="predictor",
            actor_id=predictor_id,
            engine=engine,
            mode="forward",
            mcp_servers=["courtlistener==1.1.0"],
            mcp_tools=["search"],
            calls=[
                RetrievalCall(
                    tool="read_file",
                    # A query slice quoting the cell's own output path — the leak
                    # a field-only mask would sail straight past.
                    query=f'{{"file_path": "…/predictions/{predictor_id}/{run_id}/"}}',
                    params_digest="7b04ede542faba4e",
                    result_capture="captured",
                ),
            ],
        ),
    )
    # Deliberately not staged: dropping beats masking on the free-text files.
    write_json(
        event_paths.prediction_flags(predictor_id, run_id),
        AgentFlags(
            case_id=f"{COURT}/{DOCKET}",
            run_id=run_id,
            role="predictor",
            actor_id=predictor_id,
            flags=[AgentFlag(category="data-quality", severity="info", message="snapshot thin")],
        ),
    )
    write_json(
        event_paths.prediction_usage(predictor_id, run_id),
        ModelUsage(
            case_id=f"{COURT}/{DOCKET}",
            event_id=EVENT,
            run_id=run_id,
            role="predictor",
            actor_id=predictor_id,
            engine=engine,
            model=model,
            created_at=created_at,
            input_tokens=1000,
            output_tokens=200,
            estimated_cost_usd=0.02,
        ),
    )
    return directory


@pytest.fixture
def ledger(tmp_path: Path) -> Path:
    """A resolved event with all three registry predictors' full cells committed."""
    data_root = tmp_path / "data"
    _seed_event(data_root)
    for predictor_id, engine, model in CANDIDATES:
        _seed_prediction(data_root, predictor_id, engine, model)
    return data_root


def _map_dir(data_root: Path) -> Path:
    """Runner-local, outside the case tree — where the real cell keeps the key."""
    return data_root.parent / ".blinding"


def _map_path(data_root: Path) -> Path:
    return blinding.map_path_for(
        _map_dir(data_root), court=COURT, docket=DOCKET, event_id=EVENT, run_id=EVALUATE_RUN
    )


def _blind(data_root: Path, *, run_id: str = EVALUATE_RUN) -> blinding.BlindingResult:
    return provision_blinded_predictions(
        data_root=data_root,
        config_root=CONFIG_ROOT,
        court=COURT,
        docket=DOCKET,
        event_id=EVENT,
        run_id=run_id,
        map_dir=_map_dir(data_root),
    )


def _unblind(data_root: Path) -> tuple[tuple[str, str], ...]:
    return unblind_evaluations(
        data_root=data_root,
        config_root=CONFIG_ROOT,
        court=COURT,
        docket=DOCKET,
        event_id=EVENT,
        evaluator_id=EVALUATOR,
        run_id=EVALUATE_RUN,
        map_dir=_map_dir(data_root),
    )


def _staged_files(data_root: Path) -> list[Path]:
    root = CasePaths(data_root, COURT, DOCKET).blinded_predictions
    return sorted(p for p in root.rglob("*") if p.is_file())


def _forbidden_terms() -> list[str]:
    """Every identifier the staged copy must not contain, read off the live sources.

    Built from the registries, the pricing tables, and the module's family list
    rather than from a constant in this file, so adding a fourth engine to
    ``config/predictors.yaml`` — or re-pricing a model — fails here rather than
    leaking silently.
    """
    terms: set[str] = {
        *ENGINE_TERMS,
        *CELL_ACCOUNT_TERMS,
        *blinding.VENDOR_TOOL_TERMS,
        *DEFAULT_MODELS.values(),
        *MODEL_RATES,
    }
    actors: list[PredictorConfig | EvaluatorConfig] = [
        *load_predictors(CONFIG_ROOT / "predictors.yaml"),
        *load_evaluators(CONFIG_ROOT / "evaluators.yaml"),
    ]
    for entry in actors:
        terms.update({entry.id, str(entry.engine), entry.model or ""})
    for predictor_id, engine, model in CANDIDATES:
        terms.update({predictor_id, engine, model})
    return sorted(term for term in terms if term)


# --- what the grader may see --------------------------------------------------


def test_no_identifier_survives_anywhere_in_the_staged_copy(ledger: Path) -> None:
    """Every staged byte and every staged filename is free of predictor/engine/model names."""
    _blind(ledger)
    forbidden = _forbidden_terms()
    files = _staged_files(ledger)
    assert files, "blinding staged nothing"
    for path in files:
        haystack = f"{path.name}\n{path.read_text()}".lower()
        for term in forbidden:
            assert term.lower() not in haystack, f"{term!r} survives in {path}"
    # The digit-suffixed self-reference a letter-and-digit trailing boundary lets through.
    assert not any("gpt5" in path.read_text().lower() for path in files)


def test_the_alias_map_is_not_in_the_tree_the_grader_is_sent_into(ledger: Path) -> None:
    """The key does not sit beside the lock: an `ls record/` must not disclose it."""
    result = _blind(ledger)
    assert result.map_path.is_file()
    assert not result.map_path.is_relative_to(ledger)
    forbidden = _forbidden_terms()
    record = CasePaths(ledger, COURT, DOCKET).record
    for path in sorted(p for p in record.rglob("*") if p.is_file()):
        body = f"{path.name}\n{path.read_text()}".lower()
        assert not any(term.lower() in body for term in forbidden), path


def test_an_agent_chosen_prose_filename_is_staged_under_the_harness_name(tmp_path: Path) -> None:
    """A pointer is the agent's word, and a filename is as identifying as its contents."""
    data_root = tmp_path / "data"
    _seed_event(data_root)
    _seed_prediction(
        data_root,
        "claude-baseline",
        "claude-code",
        "claude-fable-5",
        reasoning_doc="claude-notes.md",
    )
    result = _blind(data_root)
    alias_dir = CasePaths(data_root, COURT, DOCKET).blinded_prediction_dir(
        result.candidates[0].alias
    )
    assert (alias_dir / "reasoning.md").is_file()
    assert not (alias_dir / "claude-notes.md").exists()
    # The masked pointer names the staged file, so "follow the pointer" resolves.
    payload = json.loads((alias_dir / "prediction.json").read_text())
    assert payload["reasoning_doc"] == "reasoning.md"
    assert (alias_dir / payload["reasoning_doc"]).is_file()


def test_a_model_whose_name_extends_another_priced_model_is_scrubbed_whole() -> None:
    """A point-release id is masked entirely, not down to its version tail.

    ``MODEL_RATES`` prices both a model and its point release, and the shorter
    id is a strict prefix of the longer one. The alternation is leftmost-first
    per position and the trailing boundary admits a digit, so offering the
    prefix first would mask ``claude-fable-5`` and leave ``-1`` legible beside
    the redaction — a tail that names the model as surely as the whole string
    does. Longest-first ordering is what prevents it, and the prefix pairs the
    table actually holds are what this walks, so the guard follows a re-pricing
    rather than pinning today's ids.
    """
    terms = blinding.identity_terms(CONFIG_ROOT)
    pattern = blinding.scrub_pattern(terms)
    pairs = [
        (short, long)
        for short in MODEL_RATES
        for long in MODEL_RATES
        if long != short and long.startswith(short)
    ]
    assert pairs, "no prefix pair in MODEL_RATES — this guard has nothing to walk"
    for _short, long in pairs:
        scrubbed = blinding.scrub_text(f"I am {long}, answering.", pattern)
        assert scrubbed == f"I am {blinding.IDENTITY_REDACTION}, answering.", (
            f"{long} was masked in pieces, leaving its tail beside the redaction: {scrubbed}"
        )


def test_every_engine_default_model_is_scrubbed_whole() -> None:
    """The model each engine runs today is masked as one token.

    A dotted id (``gpt-6.3-astra``) shares its head with an earlier id of the
    same family (``gpt-6-astra``) without extending it, so the prefix walk
    above does not reach it; this names the live defaults directly.
    """
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    for model in DEFAULT_MODELS.values():
        scrubbed = blinding.scrub_text(f"Model: {model}.", pattern)
        assert scrubbed == f"Model: {blinding.IDENTITY_REDACTION}.", scrubbed


def test_retrieval_md_self_identification_is_scrubbed(ledger: Path) -> None:
    """The title line the committed logs carry names the predictor; the staged one does not."""
    result = _blind(ledger)
    alias_dir = CasePaths(ledger, COURT, DOCKET).blinded_prediction_dir(result.candidates[0].alias)
    staged = (alias_dir / "retrieval.md").read_text()
    assert blinding.IDENTITY_REDACTION in staged
    assert "Retrieval log" in staged, "the scrub replaces identity, not the document"


def _workflow_cell_accounts() -> dict[str, set[str]]:
    """Every ``codex-user`` a workflow step passes, with the workflows passing it."""
    accounts: dict[str, set[str]] = {}
    for path in sorted(WORKFLOWS_ROOT.glob("*.yml")):
        jobs = yaml.safe_load(path.read_text()).get("jobs") or {}
        for job in jobs.values():
            for step in job.get("steps") or []:
                account = (step.get("with") or {}).get("codex-user")
                if account is not None:
                    accounts.setdefault(str(account), set()).add(path.name)
    return accounts


def test_every_cell_account_a_workflow_names_is_a_scrub_term() -> None:
    """An engine's own account names it, so the scrub's list follows the workflows.

    The account is a workflow input, not a registry field, so nothing reads it
    into the term set: a renamed or added account would pass the scrub in a home
    path until someone noticed. This walks the values the workflows pass.
    """
    accounts = _workflow_cell_accounts()
    assert accounts, "no workflow passes a cell account: this guard has nothing to walk"
    terms = blinding.identity_terms(CONFIG_ROOT)
    for account, workflows in accounts.items():
        assert account in terms, (
            f"{sorted(workflows)} run a cell as {account!r}, which the blinding scrub "
            "does not mask: add it to blinding.CELL_ACCOUNT_TERMS"
        )
    assert set(CELL_ACCOUNT_TERMS) <= set(accounts), (
        "CELL_ACCOUNT_TERMS names an account no workflow runs a cell as"
    )


@pytest.mark.parametrize(
    "text",
    [
        "uv cache at /home/codexcell/.cache/x",
        "`UV_CACHE_DIR=/home/codexcell/.cache/uv uv run fedcourts query`",
        "the session ran as codexcell, which owns /home/codexcell/.codex/sessions",
        "file:///home/CodexCell/notes.md",
    ],
)
def test_a_cell_account_home_path_is_scrubbed(text: str) -> None:
    """The family word inside an account name is not left legible by the letter after it."""
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    scrubbed = blinding.scrub_text(text, pattern)
    assert "codex" not in scrubbed.lower(), scrubbed
    assert "/home/" + blinding.IDENTITY_REDACTION in scrubbed, (
        "the account is masked, not the path around it"
    )


def test_a_judge_naming_its_own_cell_account_is_not_counted_as_naming_a_candidate() -> None:
    """A judge on an engine with its own account quotes that account's home path freely."""
    assert "codexcell" in blinding._own_identity(CONFIG_ROOT, "codex-judge")
    assert "codexcell" not in blinding._own_identity(CONFIG_ROOT, "claude-judge")
    assert set(blinding.CELL_ACCOUNTS) <= set(ENGINE_TERMS)


def test_every_raw_tool_name_spelling_out_a_vendor_is_a_scrub_term() -> None:
    """A tool named for its vendor names the engine, so the scrub's list follows the vocabulary.

    The vendor's bare name is not a term (it is a party name too), so a raw tool
    name carrying it has to be listed itself. This walks the raw names the
    respelling knows, so a new one fails here until it is listed.
    """
    vendors = ("google", *ENGINE_TERMS)
    raw = [
        name for name in blinding._NEUTRAL_TOOL_CLASSES if any(vendor in name for vendor in vendors)
    ]
    assert raw, "no raw tool name spells out a vendor: this guard has nothing to walk"
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    for name in raw:
        assert blinding.scrub_text(f"`{name}`", pattern) == f"`{blinding.IDENTITY_REDACTION}`", name
    listed = {name for names in blinding.VENDOR_TOOL_NAMES.values() for name in names}
    assert listed <= set(blinding._NEUTRAL_TOOL_CLASSES), (
        "VENDOR_TOOL_NAMES names a tool the respelling does not know"
    )
    assert listed <= set(blinding.VENDOR_TOOL_TERMS)
    assert set(blinding.VENDOR_TOOL_NAMES) <= set(ENGINE_TERMS)


@pytest.mark.parametrize(
    "text",
    [
        "No web searches (`google_web_search` / `web_fetch`) were attempted.",
        "Ran three Google Web Search queries.",
        "google-web-search returned nothing",
        "Two google_web_searches for the docket number.",
        "default_api.google_web_search(query=...)",
    ],
)
def test_a_vendor_named_tool_is_scrubbed_in_each_spelling(text: str) -> None:
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    scrubbed = blinding.scrub_text(text, pattern)
    assert "google" not in scrubbed.lower(), scrubbed
    assert scrubbed.count(blinding.IDENTITY_REDACTION) == 1, scrubbed


@pytest.mark.parametrize(
    ("raw", "staged"),
    [
        ("google_web_search", "web-search"),
        ("mcp__courtlistener__search", "mcp:courtlistener:search"),
        ("mcp__codex__search", f"mcp:{blinding.IDENTITY_REDACTION}:search"),
        ("mcp__websearch__google_web_search", f"mcp:websearch:{blinding.IDENTITY_REDACTION}"),
        (
            "mcp__courtlistener__claude-baseline",
            f"mcp:courtlistener:{blinding.IDENTITY_REDACTION}",
        ),
    ],
)
def test_a_staged_tool_class_is_read_from_the_raw_name_and_carries_no_term(
    raw: str, staged: str
) -> None:
    """A vendor-named tool keeps its class; an MCP name's own segments are still scrubbed."""
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    log = {"actor_id": "x", "engine": "x", "calls": [{"tool": raw, "query": "q"}]}
    masked = blinding.mask_retrieval_log(log, alias="candidate-a", pattern=pattern)
    assert masked["calls"][0]["tool"] == staged


def test_a_judge_naming_its_own_vendor_named_tool_is_not_counted_as_naming_a_candidate() -> None:
    assert "google_web_search" in blinding._own_identity(CONFIG_ROOT, "gemini-judge")
    assert "google web searches" in blinding._own_identity(CONFIG_ROOT, "gemini-judge")
    assert "google_web_search" not in blinding._own_identity(CONFIG_ROOT, "claude-judge")


@pytest.mark.parametrize(
    "text",
    [
        '"engine": {"provider": "google", "model": "x"}',
        '\\"engine\\": {\\n    \\"provider\\": \\"google\\",\\n',
        '\\\\\\"provider\\\\\\": \\\\\\"Google LLC\\\\\\"',
        "{'provider': 'google'}",
        '"Provider":"google"',
        '"model_provider": "google"',
        '"provider": "google-openai"',
        '\\"provider\\": \\"goo',
    ],
)
def test_a_serialized_provider_value_is_scrubbed(text: str) -> None:
    """The vendor under a ``provider`` key is redacted by key, at any escaping depth."""
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    scrubbed = blinding.scrub_text(text, pattern)
    assert "goo" not in scrubbed.lower(), scrubbed
    assert blinding.IDENTITY_REDACTION in scrubbed
    assert scrubbed.lower().startswith(text.lower().split("goo")[0]), (
        "the key and its quoting are kept; only the value is replaced"
    )
    assert scrubbed.count(blinding.IDENTITY_REDACTION) == 1, scrubbed
    assert blinding.scrub_text(scrubbed, pattern) == scrubbed, "the scrub is idempotent"


def test_a_provider_redaction_is_bounded_and_leaves_an_empty_or_null_value_alone() -> None:
    """A predictor cannot blank a whole query slice by opening it like a provider value."""
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    for text in ('"provider": "", "x": "Google LLC"', '"provider": null, "x": "Google LLC"'):
        assert blinding.scrub_text(text, pattern) == text
    tail = "cert denied in the case below " * 10
    scrubbed = blinding.scrub_text(f'provider": "{tail}', pattern)
    assert scrubbed.endswith(tail[blinding._PROVIDER_VALUE_WIDTH :])


def test_a_decoded_provider_key_has_its_string_value_replaced() -> None:
    """The decoded twin of the serialized shape: key and value are separate strings there."""
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    scrubbed = blinding.scrub_json(
        {"engine": {"provider": "google", "Model_Provider": "google", "n": 1, "provider_id": "g"}},
        pattern,
    )
    assert scrubbed == {
        "engine": {
            "provider": blinding.IDENTITY_REDACTION,
            "Model_Provider": blinding.IDENTITY_REDACTION,
            "n": 1,
            "provider_id": "g",
        }
    }
    assert blinding.scrub_json({"provider": ""}, pattern) == {"provider": ""}


@pytest.mark.parametrize(
    "text",
    [
        "Sophia v. Google LLC in E.D. Tex.",
        "Authors Guild v. Google, Inc., 804 F.3d 202",
        "the provider: Google Workspace for Education",
        "a health-care provider's duty",
        '"query": "Google Workspace for Education Terms of Service"',
    ],
)
def test_a_vendor_name_that_is_a_party_name_is_left_alone(text: str) -> None:
    """The bare name is a party to forecast cases, so only the keyed value is redacted."""
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    assert blinding.scrub_text(text, pattern) == text


def test_a_staged_log_quoting_an_engine_object_and_a_vendor_tool_names_no_vendor(
    ledger: Path,
) -> None:
    """A captured prediction write and the predictor's own tool list stage without the vendor."""
    source = blinding.latest_prediction_dirs(CasePaths(ledger, COURT, DOCKET).event(EVENT))[
        "gemini-baseline"
    ]
    notes = source / "retrieval.md"
    write_text(notes, notes.read_text() + "\nNo web searches (`google_web_search`) were run.\n")
    log_path = source / "retrieval_log.json"
    log = json.loads(log_path.read_text())
    written = json.dumps({"engine": {"provider": "google", "model": "m"}}, indent=2)
    log["calls"][0]["tool"] = "write_file"
    log["calls"][0]["query"] = json.dumps({"file_path": "prediction.json", "content": written})
    log["calls"].append(
        {**log["calls"][0], "tool": "google_web_search", "query": "Sophia v. Google LLC"}
    )
    log_path.write_text(json.dumps(log))

    result = _blind(ledger)
    alias = next(c.alias for c in result.candidates if c.predictor_id == "gemini-baseline")
    alias_dir = CasePaths(ledger, COURT, DOCKET).blinded_prediction_dir(alias)
    staged_notes = (alias_dir / "retrieval.md").read_text()
    staged = json.loads((alias_dir / "retrieval_log.json").read_text())
    assert f"(`{blinding.IDENTITY_REDACTION}`)" in staged_notes
    assert "google" not in staged_notes.lower()
    assert "google" not in staged["calls"][0]["query"].lower()
    assert f'provider\\": \\"{blinding.IDENTITY_REDACTION}' in staged["calls"][0]["query"]
    assert staged["calls"][0]["tool"] == "file-write"
    # The class is read from the raw name: a tool that is itself a scrub term
    # still stages as its class, and a party name in its query is kept.
    assert staged["calls"][-1]["tool"] == "web-search"
    assert staged["calls"][-1]["query"] == "Sophia v. Google LLC"
    assert "google_web_search" in notes.read_text(), "the committed notes are not rewritten"


def test_the_shared_runner_home_path_is_left_alone() -> None:
    """Every engine but one runs as the runner account, so its home path names nobody."""
    pattern = blinding.scrub_pattern(blinding.identity_terms(CONFIG_ROOT))
    text = "read /home/runner/work/repo/repo/data/cases/scotus/1/record/context.json"
    assert blinding.scrub_text(text, pattern) == text


def test_a_staged_note_naming_the_cell_account_home_carries_no_engine_word(
    ledger: Path,
) -> None:
    """A predictor's notes and transcript quote its own home path; the staged copies do not."""
    source = blinding.latest_prediction_dirs(CasePaths(ledger, COURT, DOCKET).event(EVENT))[
        "codex-baseline"
    ]
    notes = source / "retrieval.md"
    write_text(notes, notes.read_text() + "\nThe uv cache sat at /home/codexcell/.cache/x.\n")
    log_path = source / "retrieval_log.json"
    log = json.loads(log_path.read_text())
    log["calls"][0]["query"] = "UV_CACHE_DIR=/home/codexcell/.cache/uv uv run fedcourts query"
    log_path.write_text(json.dumps(log))

    result = _blind(ledger)
    alias = next(c.alias for c in result.candidates if c.predictor_id == "codex-baseline")
    alias_dir = CasePaths(ledger, COURT, DOCKET).blinded_prediction_dir(alias)
    staged_notes = (alias_dir / "retrieval.md").read_text()
    staged_log = (alias_dir / "retrieval_log.json").read_text()
    assert f"/home/{blinding.IDENTITY_REDACTION}/.cache/x" in staged_notes
    assert f"/home/{blinding.IDENTITY_REDACTION}/.cache/uv" in staged_log
    for path in _staged_files(ledger):
        assert "codex" not in path.read_text().lower(), path
    assert "codexcell" in notes.read_text(), "the committed notes are not rewritten"


def test_prediction_identity_fields_are_masked(ledger: Path) -> None:
    result = _blind(ledger)
    for candidate in result.candidates:
        path = (
            CasePaths(ledger, COURT, DOCKET).blinded_prediction_dir(candidate.alias)
            / "prediction.json"
        )
        payload = json.loads(path.read_text())
        assert payload["predictor_id"] == candidate.alias
        assert payload["engine"] is None
        assert payload["model"] is None
        assert "process_version" not in payload
        # Relativized: the repo-rooted spelling is an engine fingerprint, and the
        # leading path only restates the case the grader already knows.
        assert payload["input_snapshot"] == "2026-07-17.json"
        # What the grade actually reads is carried through untouched.
        assert payload["probability"] == pytest.approx(0.04)
        assert payload["context"]["band"] == "baseline"


def test_semantic_propositions_are_carried_through_the_scrub(ledger: Path) -> None:
    """The block is agent-written free text the grader reads, so it must be staged
    *and* scrubbed: dropping it would leave a merits grader nothing to grade, and
    passing it raw would carry a model name straight past the mask. The property
    is a consequence of `mask_prediction` carrying every non-special field, which
    a refactor to an explicit field list would silently lose."""
    result = _blind(ledger)
    for candidate in result.candidates:
        path = (
            CasePaths(ledger, COURT, DOCKET).blinded_prediction_dir(candidate.alias)
            / "prediction.json"
        )
        payload = json.loads(path.read_text())
        claims = payload["semantic_claims"]
        assert [c["claim_id"] for c in claims] == ["majority-ground"]
        assert blinding.IDENTITY_REDACTION in claims[0]["proposition"]
        assert "textualist reading" in claims[0]["proposition"], (
            "the scrub replaces identity, not the proposition"
        )


def test_retrieval_log_keeps_what_the_leakage_grading_reads(ledger: Path) -> None:
    result = _blind(ledger)
    path = (
        CasePaths(ledger, COURT, DOCKET).blinded_prediction_dir(result.candidates[0].alias)
        / "retrieval_log.json"
    )
    payload = json.loads(path.read_text())
    assert payload["actor_id"] == result.candidates[0].alias
    assert payload["engine"] is None
    assert payload["mode"] == "forward", "the leakage grading is keyed on the mode"
    assert payload["calls"], "the call list is the leakage evidence and must survive"
    assert blinding.IDENTITY_REDACTION in payload["calls"][0]["query"]
    # The fixture's engine-flavored "read_file" is respelled: raw vocabularies
    # are disjoint per engine, so a raw name would name the candidate.
    assert payload["calls"][0]["tool"] == "file-read"
    # The capture marker survives the mask. Stripping it would hand the grader
    # a log in which a call whose result was never captured is indistinguishable
    # from one that returned nothing — the mis-grade the marker exists to end.
    assert payload["calls"][0]["result_capture"] == "captured"
    assert payload["result_capture_coverage"] == 1.0


def test_staged_tool_names_are_engine_neutral() -> None:
    """The three engines' disjoint tool vocabularies collapse to one spelling.

    The registry holds one predictor per engine, so a raw tool name on the
    grader's required reading path names the candidate. The classes keep what
    the leakage grading distinguishes — shell/file/web/MCP — and an MCP name
    keeps its server and method, spelled identically whichever engine logged
    it.
    """
    assert blinding.neutral_tool_class("Bash") == "shell"
    assert blinding.neutral_tool_class("exec") == "shell"
    assert blinding.neutral_tool_class("run_shell_command") == "shell"
    assert (
        blinding.neutral_tool_class("mcp__courtlistener__search")
        == blinding.neutral_tool_class("mcp_courtlistener_search")
        == "mcp:courtlistener:search"
    )
    assert (
        blinding.neutral_tool_class("mcp_courtlistener_get_endpoint_item")
        == "mcp:courtlistener:get_endpoint_item"
    )
    assert blinding.neutral_tool_class("google_web_search") == "web-search"
    assert blinding.neutral_tool_class("WebFetch") == "web-fetch"
    # The payload-TYPE fallbacks a provider-side call is captured under: the
    # hosted web search is the row the leakage doctrine singles out, so it
    # must stage as web-search — and "web-search" appearing on every engine
    # is also what stops the class reading as "not codex".
    assert blinding.neutral_tool_class("web_search_call") == "web-search"
    assert blinding.neutral_tool_class("local_shell_call") == "shell"
    assert blinding.neutral_tool_class("apply_patch") == "file-write"
    assert blinding.neutral_tool_class("search_file_content") == "file-search"
    assert blinding.neutral_tool_class("read_many_files") == "file-read"
    # An unmapped name collapses rather than passing through — pass-through
    # would leak any engine-specific name the map has not met.
    assert blinding.neutral_tool_class("update_topic") == "other"
    assert blinding.neutral_tool_class("ToolSearch") == "other"


def test_every_known_web_tool_stages_as_a_web_class() -> None:
    """The web-tool inventory and the neutral classes cannot drift apart.

    ``tool_usage`` owns the canonical set of names the engines' web calls are
    logged under; a member missing from the blinding map would stage as
    "other", making the web class an inverse engine fingerprint and the
    hosted-search leakage instruction unexecutable on the staged copy.
    """
    for name in tool_usage._WEB_TOOLS:
        assert blinding.neutral_tool_class(name).startswith("web-"), name


def test_free_text_cell_files_are_not_staged_at_all(ledger: Path) -> None:
    """`usage.json` / `tooling.json` / `flags.json` are dropped rather than masked."""
    _blind(ledger)
    staged = {path.name for path in _staged_files(ledger)}
    assert staged == {
        "prediction.json",
        "reasoning.md",
        "predicted_reasoning.md",
        "retrieval.md",
        "retrieval_log.json",
    }


def test_the_staging_area_does_not_break_the_gate(ledger: Path) -> None:
    """A masked prediction is not a `Prediction`, and `validate` knows record/ is not ledger."""
    _blind(ledger)
    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems
    assert verdict.checked, "the scan skipped record/, not the whole ledger"


def test_the_provisioning_skip_is_anchored_on_the_case_layout(tmp_path: Path) -> None:
    """An unanchored `record` match would validate nothing under a root named `record`."""
    data_root = tmp_path / "record" / "data"
    _seed_event(data_root)
    _seed_prediction(data_root, "claude-baseline", "claude-code", "claude-fable-5")
    CasePaths(data_root, COURT, DOCKET).event(EVENT).prediction(
        "claude-baseline", PREDICT_RUN
    ).write_text('{"nonsense": true}')
    verdict = validate_ledger(data_root)
    assert not verdict.ok, "a malformed prediction under a `record`-named root must still fail"


def test_the_latest_prediction_is_the_one_downstream_scores(ledger: Path) -> None:
    """The harness clock decides (created_at here — the runs are unstamped),
    matching every join the harness makes on the same cell."""
    _seed_prediction(
        ledger,
        "claude-baseline",
        "claude-code",
        "claude-fable-5",
        run_id="20260101T000000Z",  # sorts first by name, latest by created_at
        created_at=datetime(2026, 12, 1, tzinfo=UTC),
    )
    latest = blinding.latest_prediction_dirs(CasePaths(ledger, COURT, DOCKET).event(EVENT))
    assert latest["claude-baseline"].name == "20260101T000000Z"


def test_a_created_at_tie_breaks_the_way_the_stamp_breaks_it(ledger: Path) -> None:
    """`max` over path-sorted runs takes the FIRST maximum — the lowest run name.

    The stamp and the stratifier both do exactly that, so the grader and the
    harness must not read different runs when two carry the same `created_at`.
    """
    _seed_prediction(
        ledger,
        "claude-baseline",
        "claude-code",
        "claude-fable-5",
        run_id="20260101T000000Z",  # same created_at as the fixture's run
    )
    latest = blinding.latest_prediction_dirs(CasePaths(ledger, COURT, DOCKET).event(EVENT))
    assert latest["claude-baseline"].name == "20260101T000000Z"

    event_dir = CasePaths(ledger, COURT, DOCKET).event(EVENT).base
    files = sorted(event_dir.glob("predictions/claude-baseline/*/prediction.json"))
    downstream = max(files, key=lambda p: blinding._cell_clock(p.parent))
    assert downstream.parent == latest["claude-baseline"]


# --- the alias is not a lookup ------------------------------------------------


def test_alias_order_is_not_predictor_id_sort_order(ledger: Path) -> None:
    """At least one seed permutes the candidates away from their sorted order.

    Sorted order would make the alias a lookup: read the registry, sort, read off
    the mapping. The seeded shuffle sometimes *coincides* with sorted order — one
    permutation in six for three candidates — so this asserts over a set of run
    ids rather than one.
    """
    predictor_ids = [predictor_id for predictor_id, _, _ in CANDIDATES]
    ordered = sorted(predictor_ids)
    permuted = [
        list(
            assign_aliases(
                predictor_ids, case_id=f"{COURT}/{DOCKET}", event_id=EVENT, run_id=run
            ).values()
        )
        for run in (f"2026080{n}T000000Z" for n in range(1, 8))
    ]
    assert any(order != ordered for order in permuted), "the alias order is predictor-id sort order"


def test_alias_assignment_is_deterministic(ledger: Path) -> None:
    first = _blind(ledger)
    second = _blind(ledger)
    assert [(c.alias, c.predictor_id) for c in first.candidates] == [
        (c.alias, c.predictor_id) for c in second.candidates
    ]


def test_the_seed_carries_the_case_not_just_the_run(ledger: Path) -> None:
    """Two cases in one run must not share a permutation, or one leak unlocks the fan-out."""
    predictor_ids = [predictor_id for predictor_id, _, _ in CANDIDATES]
    here = assign_aliases(predictor_ids, case_id="scotus/1", event_id=EVENT, run_id=EVALUATE_RUN)
    there = assign_aliases(predictor_ids, case_id="scotus/2", event_id=EVENT, run_id=EVALUATE_RUN)
    assert here != there


def test_blinding_refuses_an_event_with_nothing_to_score(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _seed_event(data_root)
    with pytest.raises(BlindingError, match="nothing to score"):
        _blind(data_root)


def test_restaging_clears_a_stale_candidate(ledger: Path) -> None:
    """A re-run must not leave a previous run's alias behind for the grader to score."""
    _blind(ledger, run_id="20260801T000000Z")
    stale = CasePaths(ledger, COURT, DOCKET).blinded_prediction_dir("candidate-z")
    write_text(stale / "reasoning.md", "left over\n")
    _blind(ledger, run_id=EVALUATE_RUN)
    assert not stale.exists()


# --- the round trip -----------------------------------------------------------


def _seed_evaluations(data_root: Path, result: blinding.BlindingResult) -> None:
    """The grader's output, keyed on the aliases it was given — prose and flags included."""
    event_paths = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    for candidate in result.candidates:
        write_json(
            event_paths.evaluation(EVALUATOR, candidate.alias, EVALUATE_RUN),
            Evaluation(
                case_id=f"{COURT}/{DOCKET}",
                event_id=EVENT,
                predictor_id=candidate.alias,
                evaluator_id=EVALUATOR,
                engine="claude-code",
                run_id=EVALUATE_RUN,
                created_at=datetime(2026, 8, 1, tzinfo=UTC),
                correct=1,
                brier_score=0.0016,
                reasoning_quality=0.7,
            ),
        )
        write_text(
            event_paths.evaluation_dir(EVALUATOR, candidate.alias, EVALUATE_RUN) / "evaluation.md",
            f"{candidate.alias} was sound on the band base rate.\n",
        )
    # The durable channel: a leakage note keyed on an alias the maintainer who
    # reads the run PR has no way to resolve.
    write_json(
        event_paths.evaluation_flags(EVALUATOR, EVALUATE_RUN),
        AgentFlags(
            case_id=f"{COURT}/{DOCKET}",
            run_id=EVALUATE_RUN,
            role="evaluator",
            actor_id=EVALUATOR,
            flags=[
                AgentFlag(
                    category="data-quality",
                    severity="warning",
                    message=f"{result.candidates[0].alias} cited a post-decision order",
                )
            ],
        ),
    )


def test_round_trip_restores_every_predictor_id_exactly(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)

    moved = _unblind(ledger)
    assert dict(moved) == {c.alias: c.predictor_id for c in result.candidates}

    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    for candidate in result.candidates:
        path = event_paths.evaluation(EVALUATOR, candidate.predictor_id, EVALUATE_RUN)
        assert json.loads(path.read_text())["predictor_id"] == candidate.predictor_id
        prose = (path.parent / "evaluation.md").read_text()
        assert candidate.predictor_id in prose and candidate.alias not in prose
        assert not event_paths.evaluation_dir(EVALUATOR, candidate.alias, EVALUATE_RUN).exists()

    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems
    for check in run_ledger_referential_checks(ledger):
        assert check.passed, (check.name, check.problems)


def test_the_evaluators_flags_are_resolved_too(ledger: Path) -> None:
    """A leakage note reaches a maintainer through the run PR; it must name a predictor."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _unblind(ledger)
    flags = json.loads(
        CasePaths(ledger, COURT, DOCKET)
        .event(EVENT)
        .evaluation_flags(EVALUATOR, EVALUATE_RUN)
        .read_text()
    )
    message = flags["flags"][0]["message"]
    assert result.candidates[0].predictor_id in message
    assert ALIAS_PREFIX not in message


def test_an_earlier_committed_run_is_left_byte_identical(ledger: Path) -> None:
    """Un-aliasing rewrites what this cell wrote and nothing else.

    The evaluator directory also holds every earlier committed run for the event.
    Those were written by an agent, so they do not match the repo's canonical JSON
    formatting — a touch-everything pass would reformat them, they would land in
    the collect job's diff as **modifications**, and the append-only path jail
    would silently cost the whole run its auto-merge.
    """
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    earlier = event_paths.evaluation(
        EVALUATOR, result.candidates[0].predictor_id, "20260101T000000Z"
    )
    earlier.parent.mkdir(parents=True, exist_ok=True)
    # Agent-written spelling: four-space indent, unsorted keys, no trailing newline.
    real = result.candidates[0].predictor_id
    body = f'{{\n    "predictor_id": "{real}",\n    "case_id": "{COURT}/{DOCKET}"\n}}'
    earlier.write_text(body)
    (earlier.parent / "evaluation.md").write_text("no trailing newline")

    _unblind(ledger)

    assert earlier.read_text() == body
    assert (earlier.parent / "evaluation.md").read_text() == "no trailing newline"


def test_an_alias_that_survives_fails_the_gate_loudly(ledger: Path) -> None:
    """The self-check on the ordering rule: `check_evaluation_targets` reports the orphan."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    check = check_evaluation_targets(ledger)
    assert not check.passed
    assert any(ALIAS_PREFIX in problem for problem in check.problems)


def test_a_dangling_prediction_run_id_fails_the_gate(ledger: Path) -> None:
    """A stamped run id must resolve, and must be a plain segment.

    Every scoring surface resolves the named run *first*, so a dangling
    pointer would silently score a different prediction than the record
    claims — the exact undetectable disagreement the field exists to close —
    and a separator-carrying value could resolve into another predictor's
    cell. Both are the pointer discipline `check_prediction_docs` already
    applies to a prediction's named prose.
    """
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _unblind(ledger)
    assert check_evaluation_targets(ledger).passed

    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    real = result.candidates[0].predictor_id
    eval_path = event_paths.evaluation(EVALUATOR, real, EVALUATE_RUN)
    record = read_model(eval_path, Evaluation)

    committed = record.model_copy(update={"prediction_run_id": PREDICT_RUN})
    write_json(eval_path, committed)
    assert check_evaluation_targets(ledger).passed

    for bad in ("no-such-run", f"../{real}/{PREDICT_RUN}"):
        write_json(eval_path, record.model_copy(update={"prediction_run_id": bad}))
        check = check_evaluation_targets(ledger)
        assert not check.passed
        assert any("prediction_run_id" in problem for problem in check.problems)


def test_unblinding_is_idempotent(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    assert _unblind(ledger)
    assert _unblind(ledger) == ()
    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems


def test_unblinding_hard_fails_without_a_map(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _map_path(ledger).unlink()
    with pytest.raises(BlindingError, match="never blinded"):
        _unblind(ledger)


@pytest.mark.parametrize(
    ("aliases", "match"),
    [
        pytest.param({}, "no usable `aliases` block", id="empty"),
        pytest.param({"candidate-a": "../../escaped"}, "single path component", id="traversal"),
        pytest.param({"../evil": "claude-baseline"}, "is not an alias", id="alias-traversal"),
    ],
)
def test_unblinding_hard_fails_on_a_hostile_map(
    ledger: Path, aliases: dict[str, str], match: str
) -> None:
    """The map is a file on a runner an agent has a shell on, so it is untrusted input."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    payload = json.loads(_map_path(ledger).read_text())
    payload["aliases"] = aliases
    _map_path(ledger).write_text(json.dumps(payload))
    with pytest.raises(BlindingError, match=match):
        _unblind(ledger)


def test_unblinding_hard_fails_on_an_unreadable_map(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _map_path(ledger).write_text("{not json")
    with pytest.raises(BlindingError, match="not readable JSON"):
        _unblind(ledger)


def test_unblinding_hard_fails_on_a_map_for_another_cell(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    payload = json.loads(_map_path(ledger).read_text())
    payload["case_id"] = "scotus/999"
    _map_path(ledger).write_text(json.dumps(payload))
    with pytest.raises(BlindingError, match="is for case_id"):
        _unblind(ledger)


def test_unblinding_hard_fails_on_an_invented_alias(ledger: Path) -> None:
    """A grader that wrote under an alias it was never given must not ship it."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    write_text(
        event_paths.evaluation_dir(EVALUATOR, f"{ALIAS_PREFIX}zz", EVALUATE_RUN) / "evaluation.md",
        "invented\n",
    )
    with pytest.raises(BlindingError, match="alias directories survive"):
        _unblind(ledger)


def test_unblinding_hard_fails_on_an_alias_nested_under_the_cell(ledger: Path) -> None:
    """A grader that wrote `<evaluator>/<run_id>/<alias>/` instead of
    `<evaluator>/<alias>/<run_id>/` must not ship its grade under the alias."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    alias = result.candidates[0].alias
    write_text(
        event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN) / alias / "evaluation.json",
        "{}\n",
    )
    with pytest.raises(BlindingError, match="alias directories survive"):
        _unblind(ledger)


# --- a judge that reordered the path ------------------------------------------


def _settle(data_root: Path) -> blinding.CandidateLayoutSettlement:
    return blinding.settle_candidate_layout(
        data_root=data_root,
        court=COURT,
        docket=DOCKET,
        event_id=EVENT,
        evaluator_id=EVALUATOR,
        run_id=EVALUATE_RUN,
        map_dir=_map_dir(data_root),
    )


def _reorder(data_root: Path, result: blinding.BlindingResult, layout: str) -> None:
    """Move the contract-keyed fixture output to where a reordering judge writes it."""
    event_paths = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    for candidate in result.candidates:
        source = event_paths.evaluation_dir(EVALUATOR, candidate.alias, EVALUATE_RUN)
        if layout == "under-run":
            dest = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN) / candidate.alias
        else:
            dest = event_paths.evaluations_dir / candidate.alias / EVALUATOR / EVALUATE_RUN
        dest.parent.mkdir(parents=True, exist_ok=True)
        source.rename(dest)
        source.parent.rmdir()


def _file_bytes(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@pytest.mark.parametrize(
    ("layout", "shape"),
    [
        ("under-run", "evaluations/<evaluator>/<run_id>/<alias>/"),
        ("over-evaluator", "evaluations/<alias>/<evaluator>/<run_id>/"),
    ],
)
def test_a_reordered_candidate_path_is_moved_to_the_contract_path(
    ledger: Path, layout: str, shape: str
) -> None:
    """Both orderings a judge is known to write land the cell, bytes untouched."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    written = {
        c.alias: _file_bytes(event_paths.evaluation_dir(EVALUATOR, c.alias, EVALUATE_RUN))
        for c in result.candidates
    }
    _reorder(ledger, result, layout)

    settled = _settle(ledger)

    assert settled.layout == shape
    assert settled.aliases == tuple(sorted(c.alias for c in result.candidates))
    for candidate in result.candidates:
        landed = event_paths.evaluation_dir(EVALUATOR, candidate.alias, EVALUATE_RUN)
        assert _file_bytes(landed) == written[candidate.alias]
        assert not (event_paths.evaluations_dir / candidate.alias).exists()
    assert _settle(ledger) == blinding.CandidateLayoutSettlement()
    assert dict(_unblind(ledger)) == {c.alias: c.predictor_id for c in result.candidates}
    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems


def test_judge_level_files_left_above_the_evaluator_move_with_the_candidates(
    ledger: Path,
) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    _reorder(ledger, result, "over-evaluator")
    event_paths.evaluation_flags(EVALUATOR, EVALUATE_RUN).unlink()
    write_text(event_paths.evaluations_dir / "retrieval.md", "nothing fetched\n")

    settled = _settle(ledger)

    assert settled.judge_files == ("retrieval.md",)
    moved = event_paths.evaluation_retrieval(EVALUATOR, EVALUATE_RUN)
    assert moved.read_text() == "nothing fetched\n"
    assert not (event_paths.evaluations_dir / "retrieval.md").exists()


def _decline_mixed(ledger: Path, result: blinding.BlindingResult) -> None:
    """One candidate back at the contract path, beside the reordered rest."""
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    alias = result.candidates[0].alias
    write_text(
        event_paths.evaluation_dir(EVALUATOR, alias, EVALUATE_RUN) / "evaluation.json", "{}\n"
    )


def _decline_both_orderings(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    alias = result.candidates[0].alias
    write_text(
        event_paths.evaluations_dir / alias / EVALUATOR / EVALUATE_RUN / "evaluation.json",
        "{}\n",
    )


def _decline_missing_report(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    cell = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    (cell / result.candidates[0].alias / "evaluation.json").unlink()


def _decline_linked_directory(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    cell = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    first, second = result.candidates[0].alias, result.candidates[1].alias
    shutil.rmtree(cell / first)
    (cell / first).symlink_to(cell / second, target_is_directory=True)


def _decline_linked_destination(ledger: Path, result: blinding.BlindingResult) -> None:
    """A link planted where a candidate's contract directory will be made."""
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    outside = ledger.parent / "outside"
    outside.mkdir()
    alias = result.candidates[0].alias
    (event_paths.evaluator_dir(EVALUATOR) / alias).symlink_to(outside, target_is_directory=True)


def _decline_file_at_destination(ledger: Path, result: blinding.BlindingResult) -> None:
    """A regular file where the last candidate's contract directory will be made."""
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    alias = sorted(c.alias for c in result.candidates)[-1]
    write_text(event_paths.evaluator_dir(EVALUATOR) / alias, "in the way\n")


def _decline_unmapped_alias_tree(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    write_text(
        event_paths.evaluations_dir
        / f"{ALIAS_PREFIX}zz"
        / EVALUATOR
        / EVALUATE_RUN
        / "evaluation.json",
        "{}\n",
    )


def _decline_stray_file(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    write_text(event_paths.evaluations_dir / "notes.txt", "scratch\n")


def _decline_judge_file_collision(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    write_text(event_paths.evaluations_dir / "flags.json", "{}\n")


@pytest.mark.parametrize(
    ("spoil", "reason"),
    [
        (_decline_mixed, "some candidates are at the contract path"),
        (_decline_both_orderings, "under both orderings"),
        (_decline_missing_report, "no evaluation.json"),
        (_decline_linked_directory, "not a plain directory"),
        (_decline_linked_destination, "not a plain directory"),
        (_decline_file_at_destination, "not a plain directory"),
        (_decline_unmapped_alias_tree, "not a tree the move empties"),
        (_decline_stray_file, "stray entry"),
        (_decline_judge_file_collision, "at the judge level and above it"),
    ],
)
def test_anything_short_of_a_whole_reordering_is_left_exactly_as_written(
    ledger: Path,
    spoil: Callable[[Path, blinding.BlindingResult], None],
    reason: str,
) -> None:
    """Declining changes nothing, so the un-aliasing meets the judge's own tree."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _reorder(ledger, result, "under-run")
    spoil(ledger, result)
    event_dir = CasePaths(ledger, COURT, DOCKET).event(EVENT).base
    before = _file_bytes(event_dir)
    links = sorted(str(p) for p in event_dir.rglob("*") if p.is_symlink())

    settled = _settle(ledger)

    assert not settled.moved
    assert reason in settled.declined
    assert _file_bytes(event_dir) == before
    assert sorted(str(p) for p in event_dir.rglob("*") if p.is_symlink()) == links
    outside = ledger.parent / "outside"
    assert not outside.exists() or not any(outside.iterdir())


@pytest.mark.parametrize(
    "spoil",
    [
        _decline_mixed,
        _decline_linked_destination,
        _decline_file_at_destination,
        _decline_unmapped_alias_tree,
        _decline_stray_file,
        _decline_judge_file_collision,
    ],
)
def test_the_alias_first_ordering_declines_on_the_same_terms(
    ledger: Path, spoil: Callable[[Path, blinding.BlindingResult], None]
) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _reorder(ledger, result, "over-evaluator")
    spoil(ledger, result)
    event_dir = CasePaths(ledger, COURT, DOCKET).event(EVENT).base
    before = _file_bytes(event_dir)

    settled = _settle(ledger)

    assert not settled.moved and settled.declined
    assert _file_bytes(event_dir) == before


def test_a_reordered_cell_missing_a_candidate_lands_the_rest(ledger: Path) -> None:
    """The same as a contract-path cell that graded only some candidates."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _reorder(ledger, result, "under-run")
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    skipped = sorted(c.alias for c in result.candidates)[-1]
    shutil.rmtree(event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN) / skipped)

    assert skipped not in _settle(ledger).aliases
    assert len(_unblind(ledger)) == len(result.candidates) - 1


def test_the_command_says_why_it_left_a_cell_and_lists_its_files_on_failure(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _reorder(ledger, result, "under-run")
    _decline_stray_file(ledger, result)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com"]
    subprocess.run([*git, "init", "--quiet", str(ledger)], check=True)

    done = runner.invoke(
        app,
        [
            "unblind-evaluations",
            *["--court", COURT, "--docket", str(DOCKET), "--event", EVENT],
            *["--evaluator", EVALUATOR, "--run-id", EVALUATE_RUN],
            *["--map-dir", str(_map_dir(ledger))],
        ],
    )

    assert done.exit_code == 1
    assert "misplaced candidates left as written" in done.output
    assert "alias directories survive" in done.output
    assert "evaluations/notes.txt" in done.output


def test_an_alias_tree_holding_another_run_is_not_emptied(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _reorder(ledger, result, "over-evaluator")
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    alias = result.candidates[0].alias
    write_text(
        event_paths.evaluations_dir / alias / EVALUATOR / "20260101T000000Z" / "evaluation.md",
        "another run\n",
    )

    settled = _settle(ledger)

    assert not settled.moved
    assert "more than this run's directory" in settled.declined


def _flatten(data_root: Path, result: blinding.BlindingResult) -> None:
    """Rewrite the fixture output as one ``<alias>.json`` each and one shared write-up."""
    event_paths = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    cell_dir = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    for candidate in result.candidates:
        source = event_paths.evaluation_dir(EVALUATOR, candidate.alias, EVALUATE_RUN)
        (source / "evaluation.json").rename(cell_dir / f"{candidate.alias}.json")
        (source / "evaluation.md").unlink()
        source.rmdir()
        source.parent.rmdir()
    aliases = ", ".join(c.alias for c in result.candidates)
    write_text(cell_dir / "evaluation.md", f"{aliases} were each sound on the base rate.\n")


def test_flat_candidate_files_are_moved_to_the_contract_path(ledger: Path) -> None:
    """One ``<alias>.json`` each and a shared write-up land as a pair per candidate."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    written = {
        c.alias: event_paths.evaluation(EVALUATOR, c.alias, EVALUATE_RUN).read_bytes()
        for c in result.candidates
    }
    _flatten(ledger, result)
    cell_dir = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    shared = (cell_dir / "evaluation.md").read_bytes()

    settled = _settle(ledger)

    assert settled.layout == "evaluations/<evaluator>/<run_id>/<alias>.json"
    assert settled.shared_notes
    assert settled.aliases == tuple(sorted(c.alias for c in result.candidates))
    for candidate in result.candidates:
        landed = event_paths.evaluation_dir(EVALUATOR, candidate.alias, EVALUATE_RUN)
        assert _file_bytes(landed) == {
            "evaluation.json": written[candidate.alias],
            "evaluation.md": shared,
        }
        assert not (cell_dir / f"{candidate.alias}.json").exists()
    assert not (cell_dir / "evaluation.md").exists()
    assert _settle(ledger) == blinding.CandidateLayoutSettlement()
    assert dict(_unblind(ledger)) == {c.alias: c.predictor_id for c in result.candidates}
    for candidate in result.candidates:
        notes = event_paths.evaluation_notes(EVALUATOR, candidate.predictor_id, EVALUATE_RUN)
        assert ALIAS_PREFIX not in notes.read_text()
    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems


def _flat_no_notes(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    (event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN) / "evaluation.md").unlink()


def _flat_linked_file(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    cell_dir = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    flat = cell_dir / f"{result.candidates[0].alias}.json"
    flat.rename(ledger / "elsewhere.json")
    flat.symlink_to(ledger / "elsewhere.json")


def _flat_unmapped_alias_file(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    cell_dir = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    write_text(cell_dir / f"{ALIAS_PREFIX}zz.json", "{}\n")


def _flat_per_candidate_notes(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    cell_dir = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    write_text(cell_dir / f"{result.candidates[0].alias}.md", "notes\n")


def _flat_beside_a_contract_directory(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    alias = result.candidates[0].alias
    write_text(event_paths.evaluation(EVALUATOR, alias, EVALUATE_RUN), "{}\n")


def _flat_stray_above(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    write_text(event_paths.evaluations_dir / "notes.txt", "stray\n")


def _flat_linked_evaluator_directory(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    real = event_paths.evaluations_dir.parent / "elsewhere"
    event_paths.evaluator_dir(EVALUATOR).rename(real)
    event_paths.evaluator_dir(EVALUATOR).symlink_to(real, target_is_directory=True)


@pytest.mark.parametrize(
    "spoil",
    [
        _flat_no_notes,
        _flat_linked_file,
        _flat_unmapped_alias_file,
        _flat_per_candidate_notes,
        _flat_beside_a_contract_directory,
        _flat_stray_above,
        _flat_linked_evaluator_directory,
    ],
)
def test_anything_short_of_a_whole_flat_cell_is_left_exactly_as_written(
    ledger: Path, spoil: Callable[[Path, blinding.BlindingResult], None]
) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _flatten(ledger, result)
    spoil(ledger, result)
    before = _file_bytes(ledger)

    settled = _settle(ledger)

    assert not settled.moved
    assert settled.declined
    assert _file_bytes(ledger) == before


def _flat_linked_notes(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    notes = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN) / "evaluation.md"
    notes.rename(ledger / "elsewhere.md")
    notes.symlink_to(ledger / "elsewhere.md")


def _flat_linked_cell_directory(ledger: Path, result: blinding.BlindingResult) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    cell_dir = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    real = event_paths.evaluations_dir.parent / "elsewhere"
    cell_dir.rename(real)
    cell_dir.symlink_to(real, target_is_directory=True)


@pytest.mark.parametrize("spoil", [_flat_linked_notes, _flat_linked_cell_directory])
def test_a_flat_cell_with_a_link_in_it_is_left_exactly_as_written(
    ledger: Path, spoil: Callable[[Path, blinding.BlindingResult], None]
) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _flatten(ledger, result)
    spoil(ledger, result)
    before = _file_bytes(ledger)

    settled = _settle(ledger)

    assert not settled.moved
    assert settled.declined
    assert _file_bytes(ledger) == before


def test_a_cell_part_reordered_and_part_flat_is_left_exactly_as_written(ledger: Path) -> None:
    """Directories for some candidates and a flat file for another is neither shape."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _reorder(ledger, result, "under-run")
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    cell_dir = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    flat = result.candidates[0].alias
    (cell_dir / flat / "evaluation.json").rename(cell_dir / f"{flat}.json")
    (cell_dir / flat / "evaluation.md").rename(cell_dir / "evaluation.md")
    (cell_dir / flat).rmdir()
    before = _file_bytes(ledger)

    settled = _settle(ledger)

    assert not settled.moved
    assert "flat file" in settled.declined
    assert _file_bytes(ledger) == before


def test_judge_level_files_above_a_flat_cell_move_with_it(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _flatten(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    write_text(event_paths.evaluations_dir / "retrieval.md", "nothing fetched\n")

    settled = _settle(ledger)

    assert settled.moved
    assert settled.judge_files == ("retrieval.md",)
    assert event_paths.evaluation_retrieval(EVALUATOR, EVALUATE_RUN).is_file()


def test_a_flat_cell_missing_a_candidate_lands_the_rest(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _flatten(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    dropped = result.candidates[0].alias
    (event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN) / f"{dropped}.json").unlink()

    settled = _settle(ledger)

    assert dropped not in settled.aliases
    assert len(settled.aliases) == len(result.candidates) - 1
    assert len(_unblind(ledger)) == len(result.candidates) - 1
    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems


def test_the_command_moves_a_flat_cell_and_says_so_in_its_flags(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _flatten(ledger, result)

    done = runner.invoke(
        app,
        [
            "unblind-evaluations",
            *["--court", COURT, "--docket", str(DOCKET), "--event", EVENT],
            *["--evaluator", EVALUATOR, "--run-id", EVALUATE_RUN],
            *["--map-dir", str(_map_dir(ledger))],
        ],
    )

    assert done.exit_code == 0, done.output
    assert "un-aliased 3 evaluation(s)" in done.output
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    flags = read_model(event_paths.evaluation_flags(EVALUATOR, EVALUATE_RUN), AgentFlags)
    notes = [flag for flag in flags.flags if flag.source == "harness"]
    assert len(notes) == 1
    assert "evaluations/<evaluator>/<run_id>/<alias>.json" in notes[0].message
    assert "copied the one shared evaluation.md" in notes[0].message
    assert ALIAS_PREFIX not in notes[0].message
    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems


def test_a_cell_at_the_contract_path_is_not_touched(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    assert _settle(ledger) == blinding.CandidateLayoutSettlement()


def test_the_command_moves_a_reordered_cell_and_says_so_in_its_flags(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _reorder(ledger, result, "over-evaluator")

    done = runner.invoke(
        app,
        [
            "unblind-evaluations",
            *["--court", COURT, "--docket", str(DOCKET), "--event", EVENT],
            *["--evaluator", EVALUATOR, "--run-id", EVALUATE_RUN],
            *["--map-dir", str(_map_dir(ledger))],
        ],
    )

    assert done.exit_code == 0, done.output
    assert "un-aliased 3 evaluation(s)" in done.output
    assert "moved to the contract path" in done.output
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    flags = read_model(event_paths.evaluation_flags(EVALUATOR, EVALUATE_RUN), AgentFlags)
    notes = [flag for flag in flags.flags if flag.source == "harness"]
    assert len(notes) == 1
    assert "evaluations/<alias>/<evaluator>/<run_id>/" in notes[0].message
    assert ALIAS_PREFIX not in notes[0].message
    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems


def test_the_command_lists_where_the_files_went_when_nothing_lands(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A layout the harness does not move is at least named in the log."""
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    result = _blind(ledger)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    cell = event_paths.evaluation_cell_dir(EVALUATOR, EVALUATE_RUN)
    flat = f"{result.candidates[0].alias}.json"
    write_text(cell / flat, "{}\n")
    write_text(cell / "::error::forged\nline.md", "x\n")
    write_text(cell / "##[stop-commands]x.md", "x\n")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com"]
    subprocess.run([*git, "init", "--quiet", str(ledger)], check=True)

    done = runner.invoke(
        app,
        [
            "unblind-evaluations",
            *["--court", COURT, "--docket", str(DOCKET), "--event", EVENT],
            *["--evaluator", EVALUATOR, "--run-id", EVALUATE_RUN],
            *["--map-dir", str(_map_dir(ledger))],
        ],
    )

    assert done.exit_code == 0, done.output
    assert "un-aliased 0 evaluation(s)" in done.output
    assert f"evaluations/{EVALUATOR}/{EVALUATE_RUN}/{flat}" in done.output
    assert not any(line.startswith("::error::") for line in done.output.splitlines())
    assert "##[" not in done.output


def test_untracked_files_is_silent_outside_a_work_tree(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("x")
    assert blinding.untracked_files(tmp_path / "missing") == ([], 0)
    assert blinding.untracked_files(tmp_path) == ([], 0)


def test_unblinding_hard_fails_on_an_alias_tree_above_the_evaluator(ledger: Path) -> None:
    """A stale `evaluations/<alias>/...` beside good output must not ship with it."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _decline_both_orderings(ledger, result)
    assert not _settle(ledger).moved
    with pytest.raises(BlindingError, match="alias directories survive"):
        _unblind(ledger)


def test_a_partial_cell_fails_before_anything_moves(ledger: Path) -> None:
    """Mutate-then-check would let a retry sweep the wreckage clean and call it a success."""
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    event_paths.evaluation(EVALUATOR, result.candidates[0].alias, EVALUATE_RUN).unlink()
    with pytest.raises(BlindingError, match=r"no evaluation\.json"):
        _unblind(ledger)
    # Nothing moved, so a maintainer sees the same tree the failure described.
    for candidate in result.candidates:
        assert event_paths.evaluation_dir(EVALUATOR, candidate.alias, EVALUATE_RUN).is_dir()
        assert not event_paths.evaluation_dir(
            EVALUATOR, candidate.predictor_id, EVALUATE_RUN
        ).exists()


# --- the commands the workflow calls ------------------------------------------


def test_the_two_commands_drive_the_whole_round_trip(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    common = ["--court", COURT, "--docket", str(DOCKET), "--event", EVENT]
    map_args = ["--map-dir", str(_map_dir(ledger)), "--run-id", EVALUATE_RUN]
    blind = runner.invoke(app, ["provision-blinded-predictions", *common, *map_args])
    assert blind.exit_code == 0, blind.output
    assert "blinded 3 candidate(s)" in blind.output

    aliases = json.loads(_map_path(ledger).read_text())["aliases"]
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    for alias in aliases:
        write_json(
            event_paths.evaluation(EVALUATOR, alias, EVALUATE_RUN),
            Evaluation(
                case_id=f"{COURT}/{DOCKET}",
                event_id=EVENT,
                predictor_id=alias,
                evaluator_id=EVALUATOR,
                engine="claude-code",
                run_id=EVALUATE_RUN,
                created_at=datetime(2026, 8, 1, tzinfo=UTC),
                correct=1,
            ),
        )

    unblind = runner.invoke(
        app, ["unblind-evaluations", *common, "--evaluator", EVALUATOR, *map_args]
    )
    assert unblind.exit_code == 0, unblind.output
    assert "un-aliased 3 evaluation(s)" in unblind.output
    assert check_evaluation_targets(ledger).passed


def test_the_command_exits_non_zero_when_it_cannot_un_alias(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    result = runner.invoke(
        app,
        [
            "unblind-evaluations",
            *["--court", COURT, "--docket", str(DOCKET), "--event", EVENT],
            *["--evaluator", EVALUATOR, "--run-id", EVALUATE_RUN],
            *["--map-dir", str(_map_dir(ledger))],
        ],
    )
    assert result.exit_code == 1
    assert "un-aliasing failed" in result.output


def test_a_harness_stamp_outranks_an_agent_backdate_in_latest_selection(ledger: Path) -> None:
    """The harness clock decides, matching the stratified join's rule.

    A run whose agent-written `created_at` is later must not outrank a run
    whose harness stamp is later still — both the grader's staging and the
    stratifier read the same clock, or the two halves of a cell would describe
    different predictions.
    """
    # The fixture run carries created_at 2026-07-18 and no stamp. Add an
    # earlier-created run whose harness stamp postdates everything.
    stamped_dir = _seed_prediction(
        ledger,
        "claude-baseline",
        "claude-code",
        "claude-fable-5",
        run_id="20260101T000000Z",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    payload = json.loads((stamped_dir / "prediction.json").read_text())
    payload["process_version"] = {
        "label": "proc-v2",
        "digest": "sha256:any",
        "stamped_at": "2026-12-31T00:00:00+00:00",
    }
    (stamped_dir / "prediction.json").write_text(json.dumps(payload))

    latest = blinding.latest_prediction_dirs(CasePaths(ledger, COURT, DOCKET).event(EVENT))

    assert latest["claude-baseline"].name == "20260101T000000Z"


@pytest.mark.parametrize(
    "payload",
    [
        "not json at all",
        json.dumps({"created_at": 12345}),
        json.dumps({"created_at": "not-a-timestamp"}),
        json.dumps({"process_version": {"stamped_at": "also-not"}, "created_at": None}),
    ],
)
def test_cell_clock_degrades_to_the_epoch_on_unreadable_bytes(tmp_path: Path, payload: str) -> None:
    # This runs pre-agent over committed bytes; a malformed prediction must
    # sort first (the epoch), never crash the staging step.
    directory = tmp_path / "run"
    directory.mkdir()
    (directory / "prediction.json").write_text(payload)

    clock = blinding._cell_clock(directory)

    assert clock == blinding._EPOCH


def test_unaliasing_resolves_a_sentence_initial_capitalized_alias(tmp_path: Path) -> None:
    # Aliases are handed out lowercase, but a judge's prose capitalizes at
    # sentence start — "Candidate-a explicitly repeated ..." — and an alias
    # that survives un-aliasing ships unresolvable in the run PR's flag
    # roll-up. The resolver matches case-insensitively and looks the match up
    # lowered, exactly like the blinding-direction resolver.
    root = tmp_path / "out"
    root.mkdir()
    (root / "flags.json").write_text(
        json.dumps({"note": "Candidate-a repeated the outcome. candidate-b did not."})
    )

    blinding._resolve_aliases_in_tree(
        root, {"candidate-a": "gemini-baseline", "candidate-b": "claude-baseline"}
    )

    resolved = json.loads((root / "flags.json").read_text())
    assert resolved["note"] == "gemini-baseline repeated the outcome. claude-baseline did not."


def test_the_resolver_bounds_every_alternative(tmp_path: Path) -> None:
    # `|` binds loosest: without the non-capturing group the lookbehind
    # anchored only the first alternative and the lookahead only the last, so
    # a middle alias resolved inside larger tokens. Three aliases, middle one
    # embedded — none may resolve.
    root = tmp_path / "out"
    root.mkdir()
    (root / "note.md").write_text("xcandidate-b y precandidate-a candidate-c1\n")

    blinding._resolve_aliases_in_tree(
        root,
        {
            "candidate-a": "gemini-baseline",
            "candidate-b": "claude-baseline",
            "candidate-c": "codex-baseline",
        },
    )

    assert (root / "note.md").read_text() == "xcandidate-b y precandidate-a candidate-c1\n"


# --- hiding the committed cell trees ------------------------------------------
#
# The staged aliases are only worth as much as the tree beside them: an `ls` of
# the ledger names every predictor one directory above the staging area, which
# is what a judge runs before it has read the contract forbidding that tree.
# What is pinned here is the pair of failures that would cost real work — a hide
# that reaches the gitignored `record/` the grader is *sent* to read, and a
# restore that replaces the directory the agent just wrote its output into.


def _stash(data_root: Path) -> Path:
    """Runner-local, outside the checkout — where the real cell keeps the hidden trees."""
    return data_root.parent / "hidden-record"


def _hide(data_root: Path) -> tuple[Path, ...]:
    return blinding.hide_committed_cells(data_root=data_root, stash_dir=_stash(data_root))


def _restore(data_root: Path) -> int:
    return blinding.restore_committed_cells(data_root=data_root, stash_dir=_stash(data_root))


def _tree(root: Path) -> dict[str, str]:
    """Every file under ``root`` by relative path, so a round trip is comparable."""
    return {
        str(path.relative_to(root)): path.read_text()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _seed_second_case(data_root: Path) -> Path:
    """Another case's committed cell, since the hide is repo-wide by design."""
    other = CasePaths(data_root, COURT, DOCKET + 1).event(EVENT)
    write_text(other.prediction_dir("claude-baseline", PREDICT_RUN) / "reasoning.md", "elsewhere\n")
    return other.base


def test_hiding_moves_every_committed_cell_tree(ledger: Path) -> None:
    """Both trees, on every case — style on another case identifies a predictor too."""
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    write_text(
        event_paths.evaluation_dir(EVALUATOR, "claude-baseline", EVALUATE_RUN) / "evaluation.md",
        "an earlier run's committed grade\n",
    )
    other_base = _seed_second_case(ledger)

    hidden = _hide(ledger)

    assert not event_paths.predictions_dir.exists()
    assert not event_paths.evaluations_dir.exists()
    assert not (other_base / "predictions").exists()
    assert set(hidden) == {
        Path(f"cases/{COURT}/{DOCKET}/events/{EVENT}/predictions"),
        Path(f"cases/{COURT}/{DOCKET}/events/{EVENT}/evaluations"),
        Path(f"cases/{COURT}/{DOCKET + 1}/events/{EVENT}/predictions"),
    }
    manifest = json.loads((_stash(ledger) / blinding.HIDDEN_MANIFEST).read_text())
    assert sorted(manifest["hidden"]) == sorted(str(path) for path in hidden)


def test_hiding_leaves_the_event_definition_and_the_gitignored_record_dir(ledger: Path) -> None:
    """The grader still has everything it grades from — and `record/` is unreachable by shape."""
    result = _blind(ledger)
    case_paths = CasePaths(ledger, COURT, DOCKET)
    event_paths = case_paths.event(EVENT)
    staged_before = _tree(case_paths.blinded_predictions)

    _hide(ledger)

    assert event_paths.event_file.is_file()
    assert event_paths.outcome.is_file()
    assert _tree(case_paths.blinded_predictions) == staged_before
    assert staged_before, "the staging area is what the grader reads; it must survive"
    assert result.map_path.is_file()


def test_restoring_returns_every_hidden_file(ledger: Path) -> None:
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    before = _tree(event_paths.predictions_dir)

    hidden_count = len(_hide(ledger))
    restored = _restore(ledger)

    assert hidden_count == 1
    assert restored == len(before)
    assert _tree(event_paths.predictions_dir) == before


def test_restoring_merges_beside_output_the_agent_wrote_while_hidden(ledger: Path) -> None:
    """The keystone: the cell writes its own `evaluations/` where a hidden tree stood.

    An evaluate cell's output is ``evaluations/<evaluator>/<alias>/<run>/``, so
    the directory the hide moved away reappears under the event while it is
    hidden. A directory-level replace would delete the whole cell — the one
    thing the run exists to produce — so the restore merges file by file.
    """
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    write_text(
        event_paths.evaluation_dir(EVALUATOR, "claude-baseline", "20260101T000000Z")
        / "evaluation.md",
        "an earlier run's committed grade\n",
    )
    _hide(ledger)
    # What the agent writes into the emptied place, under a fresh alias + run.
    agent_doc = (
        event_paths.evaluation_dir(EVALUATOR, f"{ALIAS_PREFIX}a", EVALUATE_RUN) / "evaluation.md"
    )
    write_text(agent_doc, "this cell's grade\n")

    _restore(ledger)

    assert agent_doc.read_text() == "this cell's grade\n"
    assert (
        event_paths.evaluation_dir(EVALUATOR, "claude-baseline", "20260101T000000Z")
        / "evaluation.md"
    ).read_text() == "an earlier run's committed grade\n"


def test_restoring_refuses_to_clobber_the_agents_output(ledger: Path) -> None:
    """A collision is loud: the harness must not pick a winner between two claimants."""
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    contested = event_paths.prediction_dir("claude-baseline", PREDICT_RUN) / "reasoning.md"
    _hide(ledger)
    write_text(contested, "written while the tree was hidden\n")

    with pytest.raises(BlindingError, match="refusing to overwrite"):
        _restore(ledger)

    assert contested.read_text() == "written while the tree was hidden\n"


def test_hide_then_restore_is_a_round_trip_over_the_whole_tree(ledger: Path) -> None:
    _seed_second_case(ledger)
    before = _tree(ledger)

    _hide(ledger)
    assert _tree(ledger) != before
    _restore(ledger)

    assert _tree(ledger) == before


def test_the_hidden_names_are_the_ledger_layout_the_paths_module_defines(tmp_path: Path) -> None:
    """A renamed ledger directory must fail here, not un-blind a cell in silence.

    The sweep matches two literal names at a fixed depth, and nothing else in
    the tree would notice if `paths.py` renamed one of them: the glob would
    simply match nothing. So the coupling is asserted rather than assumed.
    """
    event_paths = CasePaths(tmp_path, COURT, DOCKET).event(EVENT)

    assert set(blinding.HIDDEN_CELL_TREES) == {
        event_paths.predictions_dir.name,
        event_paths.evaluations_dir.name,
    }
    assert event_paths.base.parent.name == "events"


@pytest.mark.parametrize(
    "entry",
    [
        "../../etc",
        "cases/scotus/1/events/evt-x/record",
        "cases/../../etc/events/evt-x/predictions",
        12345,
    ],
)
def test_restoring_refuses_a_manifest_entry_outside_the_cell_trees(
    ledger: Path, entry: object
) -> None:
    """The manifest is a file on a runner an agent has a shell on; entries are checked."""
    _hide(ledger)
    manifest_path = _stash(ledger) / blinding.HIDDEN_MANIFEST
    manifest_path.write_text(json.dumps({"data_root": str(ledger.resolve()), "hidden": [entry]}))

    with pytest.raises(BlindingError, match=r"does not name a committed cell tree|is not a path"):
        _restore(ledger)


def test_restoring_refuses_a_malformed_hidden_block(ledger: Path) -> None:
    _hide(ledger)
    manifest_path = _stash(ledger) / blinding.HIDDEN_MANIFEST
    manifest_path.write_text(json.dumps({"data_root": str(ledger.resolve()), "hidden": "all"}))

    with pytest.raises(BlindingError, match="no usable `hidden` block"):
        _restore(ledger)


def test_restoring_refuses_a_manifest_minted_against_another_data_root(ledger: Path) -> None:
    """Both commands take only `--stash-dir`, so this check is what pairs them."""
    _hide(ledger)

    with pytest.raises(BlindingError, match="hid from"):
        blinding.restore_committed_cells(
            data_root=ledger.parent / "other-data", stash_dir=_stash(ledger)
        )


def test_restoring_refuses_when_the_stashed_tree_is_gone(ledger: Path) -> None:
    """Committed data that cannot be put back is the loud case, not a skipped entry."""
    hidden = _hide(ledger)
    shutil.rmtree(_stash(ledger) / hidden[0])

    with pytest.raises(BlindingError, match="is gone"):
        _restore(ledger)


def test_restoring_refuses_a_destination_linked_out_of_the_checkout(ledger: Path) -> None:
    """`mkdir(exist_ok=True)` resolves through a link, and the agent can plant one.

    The whole window the trees are hidden is a window in which the cell's shell
    can create the paths the restore is about to write to. A link left at one of
    them would land the committed record outside the checkout while the command
    reported a clean restore — a fail-loud step turned green, which is the one
    outcome this design exists to prevent.
    """
    hidden = _hide(ledger)
    elsewhere = ledger.parent / "elsewhere"
    elsewhere.mkdir()
    linked = ledger / hidden[0]
    linked.parent.mkdir(parents=True, exist_ok=True)
    linked.symlink_to(elsewhere, target_is_directory=True)

    with pytest.raises(BlindingError, match="resolves outside"):
        _restore(ledger)

    assert not any(elsewhere.rglob("*")), "nothing may be written through the link"


def test_restoring_refuses_a_symlink_planted_inside_the_stash(ledger: Path) -> None:
    """The stash is runner-local too, so a link inside it must not be re-created."""
    hidden = _hide(ledger)
    (_stash(ledger) / hidden[0] / "elsewhere").symlink_to(ledger.parent)

    with pytest.raises(BlindingError, match="is a symlink"):
        _restore(ledger)


def test_restoring_without_a_manifest_is_a_hard_failure(ledger: Path) -> None:
    """ "Never hidden" must not read as "hid nothing" to the restore half."""
    with pytest.raises(BlindingError, match="nothing records what was hidden"):
        _restore(ledger)


def test_hiding_over_an_unrestored_stash_is_refused_before_anything_moves(ledger: Path) -> None:
    """A second sweep finds an emptied tree, so it would overwrite the only record.

    The first hide's manifest is the sole record of where the committed trees
    went. A second pass would match nothing — they are already gone — rewrite
    the manifest as empty, and strand every hidden tree in the stash with
    nothing naming it: green, and unrecoverable without a maintainer reading
    the stash by hand.
    """
    first = _hide(ledger)

    with pytest.raises(BlindingError, match="records an earlier hide"):
        _hide(ledger)

    manifest = json.loads((_stash(ledger) / blinding.HIDDEN_MANIFEST).read_text())
    assert manifest["hidden"] == [str(path) for path in first]
    assert _restore(ledger) > 0


def test_hiding_nothing_is_a_failure_not_a_quiet_success(tmp_path: Path) -> None:
    """The feature's central failure mode: a sweep that matches nothing runs green.

    A wrong data root, a wrong working directory, or a renamed ledger layout all
    produce an empty sweep — and an empty sweep that exits 0 hands the grader
    the whole committed record with nothing downstream to notice. The cell's
    staging step has already failed unless a prediction exists, so there is
    always something to hide by the time this runs.
    """
    empty = tmp_path / "data"
    (empty / "cases").mkdir(parents=True)

    with pytest.raises(BlindingError, match="hid nothing"):
        blinding.hide_committed_cells(data_root=empty, stash_dir=tmp_path / "stash")


def test_a_partial_hide_still_records_what_it_moved(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A manifest written only on success would report a half-hide as "never ran"."""
    real_move = shutil.move
    moves = 0

    def failing_move(src: str, dst: str) -> object:
        nonlocal moves
        moves += 1
        if moves > 1:
            raise OSError("the stash filesystem went away")
        return real_move(src, dst)

    monkeypatch.setattr(shutil, "move", failing_move)
    _seed_second_case(ledger)
    with pytest.raises(OSError, match="stash filesystem"):
        _hide(ledger)

    monkeypatch.undo()
    manifest = json.loads((_stash(ledger) / blinding.HIDDEN_MANIFEST).read_text())
    assert len(manifest["hidden"]) == 1
    # What it got through is recoverable, rather than stranded in the stash.
    assert _restore(ledger) > 0


def test_blinding_still_sees_the_committed_tree_before_the_prune(ledger: Path) -> None:
    """The ordering guard: staging reads the committed predictions, so it runs first."""
    result = _blind(ledger)
    assert len(result.candidates) == len(CANDIDATES)

    _hide(ledger)

    with pytest.raises(BlindingError, match="no prediction to blind"):
        _blind(ledger, run_id="20260801T100000Z")


def test_the_hide_and_restore_commands_drive_the_round_trip(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    stash = ["--stash-dir", str(_stash(ledger))]
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    before = _tree(event_paths.predictions_dir)

    hide = runner.invoke(app, ["hide-cell-record", *stash])
    assert hide.exit_code == 0, hide.output
    assert "hid 1 committed cell tree(s)" in hide.output
    assert not event_paths.predictions_dir.exists()

    restore = runner.invoke(app, ["restore-cell-record", *stash])
    assert restore.exit_code == 0, restore.output
    assert f"restored {len(before)} file(s)" in restore.output
    assert _tree(event_paths.predictions_dir) == before


def test_the_restore_command_exits_non_zero_with_no_manifest(
    ledger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))

    result = runner.invoke(app, ["restore-cell-record", "--stash-dir", str(_stash(ledger))])

    assert result.exit_code == 1
    assert "restoring failed" in result.output


def _blinding_record(data_root: Path) -> dict[str, Any]:
    path = (
        CasePaths(data_root, COURT, DOCKET)
        .event(EVENT)
        .evaluation_blinding(EVALUATOR, EVALUATE_RUN)
    )
    record: dict[str, Any] = json.loads(path.read_text())
    return record


def test_unblinding_records_what_it_replaced_and_finds_no_name_the_judge_wrote(
    ledger: Path,
) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _unblind(ledger)
    record = _blinding_record(ledger)
    first = result.candidates[0]
    replaced = {(row["file"], row["term"]): row["count"] for row in record["replaced"]}
    for candidate in result.candidates:
        prefix = f"{candidate.predictor_id}/{EVALUATE_RUN}"
        assert replaced[(f"{prefix}/evaluation.md", candidate.predictor_id)] == 1
        assert replaced[(f"{prefix}/evaluation.json", candidate.predictor_id)] == 1
        assert f"{prefix}/evaluation.md" in record["scanned_files"]
    assert replaced[(f"{EVALUATE_RUN}/flags.json", first.predictor_id)] == 1
    # The judge's own id, engine and model sit in its evaluation.json about
    # itself; nothing it was staged named a candidate, so nothing is present.
    assert record["names_present"] == []
    # The record validates where the gate reads it.
    verdict = validate_ledger(ledger)
    assert verdict.ok, verdict.problems


def test_unblinding_counts_a_name_the_judge_wrote_itself(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    first = result.candidates[0]
    other = next(c for c in result.candidates if c.predictor_id != first.predictor_id)
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    notes = event_paths.evaluation_dir(EVALUATOR, first.alias, EVALUATE_RUN) / "evaluation.md"
    notes.write_text(
        f"{first.alias} reads like {other.predictor_id}; GPT5-style hedging throughout.\n"
    )
    _unblind(ledger)
    record = _blinding_record(ledger)
    present = {(row["file"], row["term"]): row["count"] for row in record["names_present"]}
    where = f"{first.predictor_id}/{EVALUATE_RUN}/evaluation.md"
    assert present == {(where, other.predictor_id): 1, (where, "gpt"): 1}
    # The substituted name and the judge's own are told apart in the record,
    # though the committed prose now reads the same for both.
    replaced = {(row["file"], row["term"]) for row in record["replaced"]}
    assert (where, first.predictor_id) in replaced


def test_a_second_unblinding_keeps_the_first_runs_record(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    _unblind(ledger)
    first = _blinding_record(ledger)
    assert _unblind(ledger) == ()
    assert _blinding_record(ledger) == first


def test_the_stamp_notes_a_name_the_judge_wrote_in_its_flags(ledger: Path) -> None:
    result = _blind(ledger)
    _seed_evaluations(ledger, result)
    first = result.candidates[0]
    event_paths = CasePaths(ledger, COURT, DOCKET).event(EVENT)
    notes = event_paths.evaluation_dir(EVALUATOR, first.alias, EVALUATE_RUN) / "evaluation.md"
    notes.write_text("Reads like Gemini to me.\n")
    _unblind(ledger)
    where = CellCoordinates(
        case_id=f"{COURT}/{DOCKET}",
        run_id=EVALUATE_RUN,
        role=UsageRole.evaluator,
        actor_id=EVALUATOR,
    )
    _flag_names_the_judge_wrote(event_paths, where, EVENT)
    _flag_names_the_judge_wrote(event_paths, where, EVENT)  # a re-stamp adds nothing
    flags = json.loads(event_paths.evaluation_flags(EVALUATOR, EVALUATE_RUN).read_text())
    harness = [flag for flag in flags["flags"] if flag["source"] == "harness"]
    assert len(harness) == 1
    assert harness[0]["severity"] == "warning"
    assert (
        f"`gemini` x1 in `{first.predictor_id}/{EVALUATE_RUN}/evaluation.md`"
        in (harness[0]["message"])
    )


def test_the_sidecar_request_count_does_not_reach_the_grader() -> None:
    # How often a cell queried is an engine habit, and the grading reads rows.
    masked = blinding.mask_retrieval_log(
        {
            "actor_id": "gemini-baseline",
            "engine": "gemini",
            "calls": [],
            "corpus_service": {
                "queries": 3,
                "queries_ok": 3,
                "open_events": 0,
                "open_events_ok": 0,
            },
        },
        alias="candidate-a",
        pattern=re.compile("gemini"),
    )
    assert "corpus_service" not in masked
