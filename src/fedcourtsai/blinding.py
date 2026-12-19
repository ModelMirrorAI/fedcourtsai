"""Blinded prediction staging, so a grade is formed before the grader knows whose claim it is.

An evaluator that can see *which* predictor wrote a rationale anchors on it, and
`reasoning_quality` — the one number an evaluator authors rather than computes —
then partly measures the anchor. That number is not diagnostic-only: it is the
semantic side of the pre-registered judge-validation tau-b
(`metrics/claim-scores.json`), it feeds the leaderboard's
`mean_reasoning_quality`, and it is the stand-in for the semantic claim grades
until opinion ingestion lands. `docs/outcome-decomposition.md` states blinding as
the precondition on scoring semantic claims; it applies with equal force here.

Two deterministic brackets close around the agent call. The first *derives*: it
reads the committed record to build a masked view of it, and afterwards reads
its own map back to rename what the grader wrote.

1. :func:`provision_blinded_predictions` copies each predictor's latest
   prediction into ``record/blinded/<alias>/``, masking the identity fields and
   scrubbing identifying strings out of the prose and the transcript, and writes
   the alias map to a directory **outside** the case tree. ``record/`` is
   gitignored, so the staged copy rides the cell's artifact and is never
   committed.
2. :func:`unblind_evaluations` reads that map back, renames each
   ``evaluations/<evaluator>/<alias>/<run>/`` directory to the real predictor id,
   rewrites the ``predictor_id`` field inside each ``evaluation.json``, and
   resolves every alias the evaluator wrote into its prose, flags, and captured
   log — so nothing alias-keyed reaches the ledger or the run PR.

The second bracket *moves*, because an alias is worth nothing beside the tree
that names the candidate: :func:`hide_committed_cells` takes the committed
``predictions/`` and ``evaluations/`` trees out of the working tree for the
duration of the run, and :func:`restore_committed_cells` merges them back before
any harness step reads them again.

**Ordering.** Un-aliasing must run **before** ``stamp-cell --role evaluator``.
The stamp joins the evaluation to its prediction through
``predictions_dir.glob(f"{evaluation.predictor_id}/*/prediction.json")`` and
returns ``None`` on no match. The stamp assigns whatever that join produced, so
under an alias it *silently* writes no ``claim_scores`` block — and a null
``prediction_run_id``, leaving the record on the latest-prediction fallback —
rather than
failing (the ``base_rate_salience_version`` is loud only where the evaluation
records a ``risk_set`` basis, whose null version fails the stamp). The
self-check is ``validate data``'s ``check_evaluation_targets``, which resolves
the same join and reports an orphan loudly — so an alias that survives to the
gate fails it rather than shipping.

**A reordered path.** A judge sometimes keys its candidate directories
``<evaluator>/<run_id>/<alias>/`` or ``<alias>/<evaluator>/<run_id>/`` instead
of ``<evaluator>/<alias>/<run_id>/``. :func:`settle_candidate_layout` renames a
whole reordering onto the contract path before the un-aliasing, and declines
anything it cannot place without choosing between the judge's own files.

**What this is, and what it is not.** It is an *anti-anchoring* measure enforced
by a prompt contract, not a sandbox. It removes every route by which identity
reaches the grader incidentally: no predictor id, evaluator id, engine name,
model name, engine-specific cell account name, or tool name spelling out an
engine's vendor survives in the staged bytes or in a staged filename, nor does
the value of a ``provider`` key a captured string serializes, the alias order
is not the registry's order, and the map does not sit in the tree the grader is
told to open. It does not, and
cannot, stop a grader that sets out to break it — the routes below stay open by
construction, and the honest reading of any blinded number depends on naming
them:

- **The permutation is recomputable.** The shuffle is keyed on the run, case, and
  event — all three stated in the evaluator's own kickoff prompt — and this
  module is in the checkout the cell runs in. Deliberately re-deriving the
  mapping is a few lines. What the keying buys is that the alias is not the
  registry's sort order, so nothing is inverted by *accident* or by inspection.
- **The committed record is still in the checkout's history.**
  ``events/<event_id>/predictions/`` names every predictor. Both it and the
  sibling ``evaluations/`` tree are moved out of the working tree for the
  duration of the agent's run (:func:`hide_committed_cells`, restored by
  :func:`restore_committed_cells` before the harness's own steps read them), so
  a routine inventory cannot land on the names. That is the *accidental* route
  closed, not the route: the checkout is not shallow, so every hidden byte is
  one ``git show`` away, and the runner-local directory they were moved to is
  as readable as the alias map beside it. The prompt forbids all of it; nothing
  prevents any of it.
- **The call-class profile is not masked, though the tool names are.** The
  staged ``calls`` keep everything the leakage grading reads, with each
  ``tool`` normalized to the engine-neutral classes below — each engine's raw
  vocabulary is disjoint from the others' while the registry holds one
  predictor per engine, so a raw name on the grader's required reading path
  would name the candidate. What the rename cannot hide is the *shape*: an
  engine that reads through its shell stages a log of nothing but ``shell``,
  which narrows the guessing space the way prose style does. The same holds
  for the capture profile: one engine's telemetry logs how each call ended and
  never what it returned, so an all-``outcome_only`` log with a
  ``result_capture_coverage`` of 0.0 points at it — marginally, since that
  engine's staged log already carries a null ``result_digest`` and a null
  ``retrieved_doc_date`` on every row, both of which pass the mask untouched,
  and its older logs read all-``unobserved`` to the same effect. The marker is
  kept regardless, because dropping it makes every uncaptured call read as one
  that returned nothing — a leakage grade wrong in a known direction, which is
  the worse of the two harms — and respelling ``outcome_only`` as
  ``unobserved`` would hide the one thing those rows tell a grader: that the
  engine marked the call failed. Two fields are the case where that trade reverses and the value is
  dropped instead, both for the same reason — the grading needs neither, and
  each is engine-shaped. Call *provenance*: one engine reaches its manifest
  tools from inside a freeform call, so a row marked as lifted from such a
  call's source names the engine outright. And the log-level count of
  **filing fetches**, which is engine-shaped by construction rather than by
  behaviour: what a fetch leaves in a query slice depends on how an engine
  spells its tools and when its log was captured, so two engines doing the
  same work need not count alike. The
  grader reads the rows, so nothing in the grading depends on the summary over
  them (:func:`mask_retrieval_log`).
- **A query slice is not respelled, and a freeform call's slice is program
  text.** The mask rewrites each call's ``tool`` and leaves ``query``
  unrespelled, which the grading needs — but the engine that reaches its manifest tools from
  inside a freeform call carries that call's *source* in its query slice, and
  the source names those tools in the engine's own ``mcp__<server>__<tool>``
  vocabulary. So the raw spelling the respelling removes from ``tool`` survives
  in the slice beside it, on the grader's own reading path. It is bounded
  rather than closed: the slice is cut at the same width every call shape
  gets, deliberately not widened for this one. The shape of a staged log says
  it too — builtin freeform rows interleaved with the manifest rows lifted out
  of them is a profile only that engine produces.
- **A vendor's bare name is not masked, and neither is a tool name that names
  no vendor.** One engine's vendor is a party to cases the record forecasts,
  so its name cannot be a scrub term without redacting the case names a
  rationale turns on. It is removed where it is unambiguous instead: as the
  value of a serialized ``provider`` key, and inside the one raw tool name
  that spells it out. A predictor that names its vendor in running prose is
  staged with the name legible. And the redaction is itself a mark: only one
  engine's tool name is a scrub term, so a marker standing where a tool name
  would, or under a ``provider`` key, is in that engine's staged copy and no
  other's. The vendor's name is removed from those two shapes; the cell is
  not made less attributable to its engine. The other raw tool names a predictor writes
  into its notes, which a query slice then carries, are engine-disjoint and
  stay legible too: they narrow the guessing space as style does, and
  respelling them would rewrite the notes the leakage grading reads.
- **Style is not masked.** Three candidates over three known engines is a small
  guessing space, and an engine may recognise its own prose.

The first two routes run through a tool call, and tool calls are captured
harness-side into the cell's own ``retrieval_log.json`` — best-effort capture
(an unrecognized log yields ``[]`` and the record is head-truncated at 500
calls), reviewable by a maintainer, and checked by nothing automatically. So a
blinded grade should be read as "formed with the predictor's name removed",
never as "formed blind".
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from . import ids
from .paths import CasePaths, EventPaths
from .pricing import DEFAULT_MODELS, MODEL_RATES
from .process_version import resolvable_runs
from .registry import load_evaluators, load_predictors
from .schemas import (
    BlindingCount,
    BlindingRecord,
    EvaluatorConfig,
    PredictorConfig,
    ProcessVersion,
)
from .serialize import write_json, write_raw_json, write_text

#: Alias directories are opaque and ordinal-free in meaning: ``candidate-a`` is
#: not "the first predictor" under any ordering a reader could invert.
ALIAS_PREFIX: Final = "candidate-"

#: The shape an alias may take, enforced on read as well as on write. The map is
#: a file on the runner, so its contents are treated as untrusted input: an alias
#: or a predictor id is joined into a path, and only a single safe component may
#: ever be.
_SAFE_COMPONENT: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
_ALIAS_SHAPE: Final = re.compile(rf"{re.escape(ALIAS_PREFIX)}[a-z]+\Z")

#: Default home for the alias maps: **outside** the case tree the grader is told
#: to open. Relative, so it resolves against the working directory — at the repo
#: root that is the gitignored ``/.blinding/``. It is a default for local use,
#: not a contract: a workflow passes ``--map-dir`` explicitly, pointing at the
#: runner's own temp directory, so the key is not in the checkout at all.
DEFAULT_MAP_DIR: Final = Path(".blinding")

#: What a scrubbed identifying run is replaced with. Deliberately visible rather
#: than deleted, and shaped like the harness's other redaction marker
#: (``[redacted:rule]`` in ``retrieval_log.json``), so a grader reads a gap as
#: removed text rather than as a typo or as retrieved content.
IDENTITY_REDACTION: Final = "[redacted:identity]"

#: Engine, vendor, and model-family words scrubbed from every staged byte, on top
#: of the full identifiers :func:`identity_terms` reads from the registries and
#: the pricing tables. This list catches the *bare* family name a model uses when
#: it names itself in prose; the full identifiers catch the exact spellings.
#: Matched case-insensitively, and only where no letter or digit precedes and no
#: letter follows — so ``GPT5`` and ``claude-baseline`` match while ``Claudette``
#: does not. A rare false positive costs one redaction marker in prose, which is
#: the cheap side.
ENGINE_TERMS: Final[tuple[str, ...]] = (
    "anthropic",
    "claude",
    "codex",
    "fable",
    "gemini",
    "gpt",
    "haiku",
    "openai",
    "opus",
    "sonnet",
)

#: The accounts a cell's engine runs as where a workflow gives it one of its own
#: (the ``codex-user`` input of ``.github/actions/codex-user-setup``). An account
#: name is fixed per engine and reaches a predictor's notes through its home
#: path (``/home/<account>/.cache/…``), so it names the engine as surely as the
#: engine's own name does — and the family words above do not cover it, because
#: the trailing boundary refuses a match a letter follows. The shared runner
#: account every other engine runs as is the same for all of them and is left
#: alone. Keyed by engine, since a judge on that engine runs as the same account
#: and may name its own (:func:`_own_identity`). ``test_blinding.py`` holds the
#: accounts to the workflows' own values.
CELL_ACCOUNTS: Final[Mapping[str, str]] = {"codex": "codexcell"}
CELL_ACCOUNT_TERMS: Final[tuple[str, ...]] = tuple(sorted(CELL_ACCOUNTS.values()))

#: The raw tool names that spell out their engine's vendor. A predictor names its
#: own tools in its notes, and a query slice that captures those notes carries
#: the name too, so the vendor is legible beside the respelled ``tool`` field.
#: The vendor's bare name is deliberately **not** a scrub term: it is also a
#: party to cases the record forecasts, and a blanket term would redact the case
#: names a rationale turns on. The tool name is no party's name, so it is carried
#: whole, in each spelling prose gives it: the raw name, the name with its
#: underscores written as spaces or hyphens, and each of those in the plural
#: (the scrub refuses a match a letter follows, so the plural is a term of its
#: own). Keyed by engine, since a judge on that engine names its own tools
#: (:func:`_own_identity`). ``test_blinding.py`` holds the list to the raw
#: vocabulary :data:`_NEUTRAL_TOOL_CLASSES` knows.
VENDOR_TOOL_NAMES: Final[Mapping[str, tuple[str, ...]]] = {"gemini": ("google_web_search",)}


def _tool_spellings(name: str) -> tuple[str, ...]:
    """The spellings of one raw tool name the scrub carries as terms."""
    spaced = [name.replace("_", separator) for separator in ("_", " ", "-")]
    return tuple(base + suffix for base in spaced for suffix in ("", "s", "es"))


VENDOR_TOOL_SPELLINGS: Final[Mapping[str, tuple[str, ...]]] = {
    engine: tuple(spelling for name in names for spelling in _tool_spellings(name))
    for engine, names in VENDOR_TOOL_NAMES.items()
}
VENDOR_TOOL_TERMS: Final[tuple[str, ...]] = tuple(
    sorted(spelling for spellings in VENDOR_TOOL_SPELLINGS.values() for spelling in spellings)
)

#: A key that is, or ends in, ``provider`` and the opening of its string value,
#: as a captured string serializes them: a predictor that writes its ``prediction.json`` through a
#: file-write call leaves the whole document in that call's query slice, and
#: where it wrote itself an ``engine`` object the vendor sits under this key.
#: The value is redacted **by key** rather than by term, for the reason
#: :data:`VENDOR_TOOL_NAMES` gives: one vendor's name is a party name elsewhere.
#: Any run of backslashes may precede each quote, since a slice nests the
#: document inside the call's own JSON arguments, and the value runs to the next
#: quote, backslash or line end, so a slice cut mid-value is covered too. The
#: run is bounded at :data:`_PROVIDER_VALUE_WIDTH` characters, which no vendor's
#: name approaches: the redaction is keyed on text a predictor writes, and an
#: unbounded one would let a predictor blank an arbitrary stretch of a query
#: slice the leakage grading reads. The cost is the false positive the key
#: implies: quoted JSON whose key ends in ``provider`` for another reason
#: (``"service_provider": "…"``) loses the head of that value in the staged copy.
#: :func:`scrub_json` applies the same rule to a decoded key and its value,
#: which this pattern never sees as one string.
_PROVIDER_VALUE_WIDTH: Final = 64
_PROVIDER_KEY: Final = re.compile(r"(?<![A-Za-z0-9])provider$", re.IGNORECASE)
_PROVIDER_VALUE: Final = re.compile(
    r"""(?<![A-Za-z0-9])(provider\\*["']\s*:\s*\\*["'])[^"'\\\n]{1,"""
    + str(_PROVIDER_VALUE_WIDTH)
    + "}",
    re.IGNORECASE,
)

#: The prose documents are staged under **harness-chosen** names rather than the
#: names the prediction's pointers happen to carry, because a pointer is the
#: agent's own word and a filename is as identifying as its contents (a
#: ``claude-notes.md`` in the directory listing defeats the whole barrier). The
#: masked ``prediction.json``'s pointers are rewritten to these names, so the
#: contract "follow the pointer" still resolves.
STAGED_REASONING: Final = "reasoning.md"
STAGED_FORECAST: Final = "predicted_reasoning.md"

#: Copied under their own names. ``usage.json``, ``tooling.json``, ``flags.json``,
#: and ``attempt.json`` are **not** staged: dropping beats masking where a file's
#: content is free text a mask cannot make safe, and none of them is an input the
#: grade needs. The cost is real and named in the evaluate prompt — a predictor's
#: own leakage disclosure lives in its ``flags.json``, so the blinded grader sees
#: that disclosure only where the predictor also made it in prose.
FIXED_STAGED_FILES: Final[tuple[str, ...]] = ("retrieval.md", "retrieval_log.json")


class BlindingError(RuntimeError):
    """Blinded staging or un-aliasing cannot proceed correctly.

    Always raised rather than worked around. A degraded blinding ships an
    unmasked identity to the grader; a degraded un-aliasing ships alias-keyed
    evaluations into the ledger. Neither is recoverable after the fact.
    """


@dataclass(frozen=True)
class BlindedCandidate:
    """One staged candidate: its alias, the predictor behind it, and what was copied."""

    alias: str
    predictor_id: str
    source: Path
    staged: tuple[str, ...]


@dataclass(frozen=True)
class BlindingResult:
    """What one :func:`provision_blinded_predictions` call produced."""

    root: Path
    map_path: Path
    candidates: tuple[BlindedCandidate, ...]


# --- alias assignment ---------------------------------------------------------


def alias_for_index(index: int) -> str:
    """The ``index``-th alias name: ``candidate-a`` … ``candidate-z``, ``candidate-aa``, …

    Spreadsheet-column naming, so the scheme has no ceiling at 26 candidates and
    never has to renumber when one is added.
    """
    if index < 0:
        raise BlindingError(f"alias index must be non-negative, not {index}")
    letters = ""
    n = index
    while True:
        letters = chr(ord("a") + n % 26) + letters
        n = n // 26 - 1
        if n < 0:
            break
    return ALIAS_PREFIX + letters


def _shuffle_key(seed: str, predictor_id: str) -> str:
    """A keyed, deterministic sort key for one predictor under one cell's seed."""
    return hashlib.sha256(f"{seed}\x00{predictor_id}".encode()).hexdigest()


def assign_aliases(
    predictor_ids: Iterable[str], *, case_id: str, event_id: str, run_id: str
) -> dict[str, str]:
    """Alias → predictor id, under a keyed shuffle seeded on the cell's identity.

    **Not** predictor-id sort order. Ordering the candidates alphabetically would
    make the alias a lookup any reader performs by inspection — read the
    registry, sort, read off the mapping — so the order is a hash of the cell's
    identity joined with each predictor id. Deterministic, so the same cell
    always assigns the same aliases and a recovery run agrees with the original.

    Deterministic *and* keyed on public inputs, which is the honest limit: the
    seed's three parts are all in the evaluator's kickoff prompt, so this defeats
    inversion by inspection, not inversion by intent (see the module docstring).

    The seed carries the **case** as well as the run and the event, because a
    ``run_id`` is shared across a whole fan-out: seeded on the run and event
    alone, every case in a run would share one permutation.
    """
    seed = "\x00".join((run_id, case_id, event_id))
    ordered = sorted(predictor_ids, key=lambda pid: (_shuffle_key(seed, pid), pid))
    return {alias_for_index(i): pid for i, pid in enumerate(ordered)}


# --- scrubbing ----------------------------------------------------------------


def identity_terms(config_root: Path, *, extra: Iterable[str] = ()) -> tuple[str, ...]:
    """Every string the staged copy must not contain, longest first.

    Read from the sources of truth rather than restated, so a new engine, a
    ``model:`` override, or a re-priced model cannot leak by omission: every
    registered predictor and evaluator id, engine, and model (enabled or not — a
    disabled actor's id still names it), every value in
    :data:`fedcourtsai.pricing.DEFAULT_MODELS` and every key of ``MODEL_RATES``,
    the bare family words in :data:`ENGINE_TERMS`, the cell accounts in
    :data:`CELL_ACCOUNT_TERMS`, the vendor-named tools in
    :data:`VENDOR_TOOL_TERMS`, and ``extra`` (the predictor directories actually
    present, so an id retired from the registry but still on disk is covered).

    Full identifiers are carried whole rather than split into components. A split
    would add terms like ``pro``, ``sol``, and ``code`` — all of which occur in
    ordinary legal prose (``pro se``, the U.S. Code), and scrubbing those would
    eat the substance the grade is formed from. Longest-first ordering is what
    makes the whole-identifier terms win: the alternation the pattern builds is
    leftmost-first per position, so ``claude-fable-5-1`` must be offered before
    ``claude`` or the model would be scrubbed in pieces and its tail left legible.
    The sharper case is a **point release**, since ``MODEL_RATES`` prices a model
    and its successor together and the shorter id is a strict prefix of the
    longer: offered first, it would mask ``claude-fable-5`` and leave ``-1``
    beside the redaction, which names the model as surely as the whole string.
    A test in ``test_blinding.py`` walks the table's prefix pairs for exactly that.
    """
    terms: set[str] = {
        *ENGINE_TERMS,
        *CELL_ACCOUNT_TERMS,
        *VENDOR_TOOL_TERMS,
        *extra,
        *DEFAULT_MODELS.values(),
        *MODEL_RATES,
    }
    actors: list[PredictorConfig | EvaluatorConfig] = [
        *load_predictors(config_root / "predictors.yaml"),
        *load_evaluators(config_root / "evaluators.yaml"),
    ]
    for entry in actors:
        terms.update({entry.id, str(entry.engine), entry.model or ""})
    return tuple(sorted((term for term in terms if term), key=lambda t: (-len(t), t)))


def scrub_pattern(terms: Sequence[str]) -> re.Pattern[str]:
    """A case-insensitive, boundary-anchored alternation over ``terms``.

    The boundaries are asymmetric on purpose. Nothing alphanumeric may *precede*
    a match, so a term that is the tail of a longer word does not fire; but only
    a **letter** may not follow, so a digit-suffixed self-reference — ``GPT5``,
    ``Claude4``, ``Gemini2.5``, which is exactly how a model spells its own name
    in prose — is caught. ``Claudette`` still does not match: the following ``t``
    blocks it.
    """
    if not terms:
        # An empty alternation would match everywhere; refuse rather than
        # silently scrub nothing under a pattern that looks like it works.
        raise BlindingError("cannot build a scrub pattern from an empty term set")
    body = "|".join(re.escape(term) for term in terms)
    return re.compile(rf"(?<![A-Za-z0-9])(?:{body})(?![A-Za-z])", re.IGNORECASE)


def scrub_text(text: str, pattern: re.Pattern[str]) -> str:
    """Replace every identifying run in ``text`` with :data:`IDENTITY_REDACTION`.

    Two passes: the term alternation, then the value of a serialized
    ``provider`` key (:data:`_PROVIDER_VALUE`), whatever that value is.
    The second pass runs last, so a value the first already replaced collapses
    to one marker.
    """
    scrubbed = pattern.sub(IDENTITY_REDACTION, text)
    return _PROVIDER_VALUE.sub(lambda match: match.group(1) + IDENTITY_REDACTION, scrubbed)


def scrub_json(value: Any, pattern: re.Pattern[str]) -> Any:
    """``scrub_text`` over every string in a decoded JSON document, keys included.

    Keys are scrubbed too. On a well-formed artifact every key is a schema field
    name and the pass is a no-op, but this module only checks that its input
    decodes to an object — the guarantee that keys are schema names belongs to
    ``validate``, not here, and a barrier should not rest on a check it does not
    perform. Non-string scalars pass through untouched. A non-empty string
    under a key that is, or ends in, ``provider`` is replaced whole, the decoded
    twin of the serialized shape :data:`_PROVIDER_VALUE` redacts.
    """
    if isinstance(value, str):
        return scrub_text(value, pattern)
    if isinstance(value, list):
        return [scrub_json(item, pattern) for item in value]
    if isinstance(value, dict):
        return {
            scrub_text(str(key), pattern): (
                IDENTITY_REDACTION
                if isinstance(item, str) and item and _PROVIDER_KEY.search(str(key))
                else scrub_json(item, pattern)
            )
            for key, item in value.items()
        }
    return value


# --- masking ------------------------------------------------------------------


def _relativize_snapshot(value: object) -> object:
    """Reduce ``input_snapshot`` to its final path component.

    The field is the agent's own word and each engine spells it differently — a
    repo-rooted ``data/cases/<court>/<docket>/record/snapshots/<day>.json``, a
    ``record/``-relative path, or a bare filename. The spelling is a stylistic
    fingerprint and the leading path merely restates the case the grader already
    knows, so all of them collapse to the filename (both separators, since the
    agent chose the spelling). A non-path sentinel (``missing``, ``none``) has no
    separator and passes through unchanged — that residue is not maskable without
    destroying the field's meaning, and it is style rather than identity.
    """
    if not isinstance(value, str):
        return value
    return value.replace("\\", "/").rsplit("/", 1)[-1]


def mask_prediction(
    payload: Mapping[str, Any],
    *,
    alias: str,
    pattern: re.Pattern[str],
    staged_prose: Mapping[str, str],
) -> dict[str, Any]:
    """The blinded view of one ``prediction.json``.

    ``predictor_id`` becomes the alias; ``engine`` and ``model`` become null;
    ``process_version`` is dropped entirely (its digest is a per-predictor
    fingerprint — the resolved engine, model, and prompt hashed together — so it
    identifies the candidate, and it is no input to a grade); ``input_snapshot``
    is relativized. ``staged_prose`` maps each pointer field to the harness-chosen
    name the document was actually staged under, and a pointer whose document was
    **not** staged is dropped rather than left naming a file the grader will not
    find — a dangling pointer would read as a broken cell rather than an absent
    document.

    Every other field is carried through with only the identity scrub applied:
    the probability, the disposition, the votes, the claims, the
    ``semantic_claims`` propositions a merits cell carries, and the frozen
    ``context`` the base-rate lookup needs — ``context.snapshot_uptake``
    included, deliberately. It is a weak per-round fingerprint (a path bug marks
    every one of a predictor's cells in a round), but the ``missing`` sentinel it
    reports on already survives ``_relativize_snapshot`` in ``input_snapshot``,
    so dropping it would hide from the grader a fact the staged copy discloses
    anyway — and it is a property of the cell's conduct, which a grade may
    legitimately read. The scrub reaches strings anywhere in
    the document, so a rationale string inside ``claims`` — or a semantic
    proposition, which is free text the predictor wrote — can carry a
    ``[redacted:identity]`` marker; the numeric fields a grade is computed from
    cannot be touched by it.

    The result is deliberately **not** a schema-valid :class:`Prediction`: a
    ``Prediction`` requires an ``engine``. That is a property worth keeping — a
    staged copy can never be mistaken for, or committed as, a real prediction,
    because it would fail the gate on sight.
    """
    masked = scrub_json(dict(payload), pattern)
    if not isinstance(masked, dict):  # pragma: no cover - a JSON object by construction
        raise BlindingError("prediction.json does not decode to a JSON object")
    masked.pop("process_version", None)
    # Assigned after the scrub so the pattern cannot eat what the harness chose.
    masked["predictor_id"] = alias
    masked["engine"] = None
    masked["model"] = None
    for field in ("reasoning_doc", "predicted_reasoning_doc"):
        staged = staged_prose.get(field)
        if staged is not None:
            masked[field] = staged
        else:
            masked.pop(field, None)
    if "input_snapshot" in payload:
        masked["input_snapshot"] = _relativize_snapshot(payload["input_snapshot"])
    return masked


# Each engine logs its own tool vocabulary and the vocabularies are disjoint,
# so on the staged copy a raw name is an engine fingerprint. The classes keep
# what the leakage grading distinguishes — whether a call reached the shell,
# the local tree, the web, or an MCP surface — and MCP names keep their
# server and method (the outcome-bearing detail), spelled one way for every
# engine. The map includes the payload-TYPE names the capture falls back to
# where a provider-side call carries no tool name (``web_search_call``,
# ``local_shell_call`` — see ``retrieval._tool_name``'s callers): the hosted
# web search is exactly the row the leakage doctrine singles out, so it must
# stage as ``web-search``, not vanish into ``other``. Anything outside the
# map collapses to "other": pass-through would leak whatever engine-specific
# name the map has not met. The MCP server segment is ``[a-z0-9]+`` because
# the registry schema constrains server ids to exactly that — an underscore
# in a server id would make the two engines' spellings normalize differently
# and the surviving separator would fingerprint the engine; the schema's
# ``id`` rule is the guarantee this class depends on, as ``tool_usage``'s
# twin regex already records. Neutrality of the ``mcp:`` class itself rests
# on the registry giving every predictor the same server set — a
# per-predictor server would name its candidate straight through this seam.
_MCP_TOOL: Final = re.compile(r"^mcp_{1,2}([a-z0-9]+)_{1,2}(.+)$")
_NEUTRAL_TOOL_CLASSES: Final[dict[str, str]] = {
    "bash": "shell",
    "exec": "shell",
    "local_shell_call": "shell",
    "run_shell_command": "shell",
    "read": "file-read",
    "read_file": "file-read",
    "read_many_files": "file-read",
    "apply_patch": "file-write",
    "write": "file-write",
    "edit": "file-write",
    "write_file": "file-write",
    "replace": "file-write",
    "glob": "file-search",
    "grep": "file-search",
    "grep_search": "file-search",
    "list_directory": "file-search",
    "search_file_content": "file-search",
    "websearch": "web-search",
    "google_web_search": "web-search",
    "web_search": "web-search",
    "web_search_call": "web-search",
    "webfetch": "web-fetch",
    "web_fetch": "web-fetch",
}


def neutral_tool_class(tool: str) -> str:
    """The engine-neutral class a staged call's ``tool`` name is spelled as."""
    lowered = tool.lower()
    mcp = _MCP_TOOL.match(lowered)
    if mcp:
        return f"mcp:{mcp.group(1)}:{mcp.group(2)}"
    return _NEUTRAL_TOOL_CLASSES.get(lowered, "other")


def mask_retrieval_log(
    payload: Mapping[str, Any], *, alias: str, pattern: re.Pattern[str]
) -> dict[str, Any]:
    """The blinded view of one ``retrieval_log.json``.

    ``actor_id`` becomes the alias and ``engine`` becomes null; every captured
    string is scrubbed, because a query slice routinely quotes the cell's own
    output path (``predictions/<predictor_id>/…``). ``mode`` and the call list
    survive — the leakage grading is keyed on the first and reads the second, and
    a blinded log the grader cannot grade would trade one contract for another —
    but each call's ``tool`` is respelled as its engine-neutral class
    (:func:`neutral_tool_class`): the raw vocabularies are disjoint per engine,
    so a raw name would identify the candidate on the grader's own required
    reading path. The class is read from the raw name, since a raw name that is
    itself a scrub term (:data:`VENDOR_TOOL_NAMES`) would otherwise stage as
    ``other``, and the class is then scrubbed, since an MCP class carries the
    raw name's server and method. The query slice is scrubbed like any other
    string and not otherwise respelled, and ``retrieved_doc_date`` passes
    through untouched.

    So do each call's ``result_capture`` and ``result_status`` and the
    log-level ``result_capture_coverage`` and ``throttled_calls``, which is a
    trade and not a free pass — the
    capture profile is engine-correlated, as the module docstring's residual
    list records. They survive because stripping them leaks worse: every
    uncaptured call would read as one that returned nothing, which is the
    grader crediting an engine for a result nobody ever saw. Carrying the
    summaries through verbatim is correct only because this mask keeps ``calls``
    one-for-one; a future mask that dropped or filtered calls would have to
    recompute them, since the staged rate and count would otherwise summarize
    rows the grader cannot see.

    The log-level ``self_provisioned_fetches`` is **dropped**, because the trade
    above runs the other way for it. It is a count of the calls through which the
    cell fetched a court filing from outside its provisioned document set, and it
    is engine-shaped by construction rather than by behaviour: what a fetch
    leaves in a query slice depends on how an engine spells its tools and when
    its log was captured, so two engines doing identical work need not count
    alike. Unlike the capture markers there is nothing to weigh against
    that, because the grading reads the *rows* and no part of it reads a summary
    over them — the rows themselves stay, respelled like any other. Dropping it
    also keeps the staged file's field set exactly what it was, so the surface a
    grader reads does not move. A dropped value reads as the same
    never-counted null a pre-field record carries.

    The log-level ``corpus_service`` count is **dropped** on the same ground: how
    many requests a cell's sidecar answered is an engine habit as much as a
    behaviour, and no part of the grading reads it.

    ``call_source`` is **dropped** for the same reason. It names the transcript shape a
    row was read from, and only one engine's transcript has that shape, so it
    identifies the candidate about as directly as the raw tool vocabulary the
    respelling exists to remove. Nothing in the grading needs it — a lifted row
    grades on its tool class, query, and result markers exactly as a direct one
    does — so withholding costs the grader nothing, which is what makes this
    unlike the capture markers. A dropped value reads as the same
    provenance-unknown null a pre-marker record carries.
    """
    masked = scrub_json(dict(payload), pattern)
    if not isinstance(masked, dict):  # pragma: no cover - a JSON object by construction
        raise BlindingError("retrieval_log.json does not decode to a JSON object")
    masked["actor_id"] = alias
    masked["engine"] = None
    masked.pop("self_provisioned_fetches", None)
    masked.pop("corpus_service", None)
    calls = masked.get("calls")
    raw_calls = payload.get("calls")
    if isinstance(calls, list) and isinstance(raw_calls, list):
        # The scrub keeps the list one-for-one, so each masked row pairs with
        # the raw row it was built from.
        for raw, call in zip(raw_calls, calls, strict=True):
            if not isinstance(call, dict) or not isinstance(raw, dict):
                continue
            if isinstance(raw.get("tool"), str):
                # Scrubbed after classing: an MCP class carries the raw
                # name's server and method through verbatim.
                call["tool"] = scrub_text(neutral_tool_class(raw["tool"]), pattern)
            call.pop("call_source", None)
    return masked


# --- staging ------------------------------------------------------------------


def _read_json(path: Path) -> dict[str, Any]:
    try:
        decoded = json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        raise BlindingError(f"{path} is not readable JSON: {exc}") from exc
    if not isinstance(decoded, dict):
        raise BlindingError(f"{path} does not decode to a JSON object")
    return decoded


def _plain_filename(pointer: str, source: Path) -> str:
    """A prose pointer, confirmed to name a file in the prediction's own directory.

    The same rule ``validate``'s ``check_prediction_docs`` enforces on the
    committed record, re-checked here because this one *reads* a pointer the
    agent wrote: one carrying a separator or ``..`` would reach outside the cell.
    """
    if not pointer or "/" in pointer or "\\" in pointer or pointer in {".", ".."}:
        raise BlindingError(f"{source}: prose pointer {pointer!r} is not a plain filename")
    return pointer


def _cell_clock(directory: Path) -> datetime:
    """The prediction's harness clock, or the epoch when unreadable.

    The tolerant mirror of :func:`fedcourtsai.integrity.cell_clock` — the
    process stamp, else ``created_at`` — over the raw payload, because this
    runs pre-agent on whatever bytes are committed and must not crash the
    staging step on a malformed file. Parsed (never compared as strings) so a
    ``Z`` suffix and a ``+00:00`` offset order identically, and normalized
    aware so writers' clocks always compare.
    """
    try:
        payload = json.loads((directory / "prediction.json").read_text())
    except (OSError, ValueError):
        return _EPOCH
    process = payload.get("process_version")
    stamp = process.get("stamped_at") if isinstance(process, dict) else None
    raw = stamp if isinstance(stamp, str) else payload.get("created_at")
    if not isinstance(raw, str):
        return _EPOCH
    try:
        clock = datetime.fromisoformat(raw)
    except ValueError:
        return _EPOCH
    return clock if clock.tzinfo is not None else clock.replace(tzinfo=UTC)


# Sorts an unreadable prediction before every readable one, without crashing.
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def latest_prediction_dirs(event_paths: EventPaths) -> dict[str, Path]:
    """Each predictor's latest prediction run directory for the event.

    One alias means one candidate, so a predictor that ran the event more than
    once contributes its newest cell and no other. "Newest" is the **first**
    maximum of the harness clock (the process stamp, else ``created_at`` —
    :func:`fedcourtsai.integrity.cell_clock`) over the run directories in name
    order — exactly the rule the scored-prediction join falls back to for a
    record with no stamped ``prediction_run_id``
    (:func:`fedcourtsai.store.scored_prediction`), and the resolution the
    stamp then *names* on the evaluation, which every downstream join reads
    first. A run in a later counting window than the predictor's counted cell
    on the event is never a candidate
    (:func:`fedcourtsai.process_version.resolvable_runs`), so it is not staged
    for grading in the earlier window's place. It has to be that rule down
    to the tiebreak: the run staged here is the run the grader reads, so the
    stamp's own latest-resolution naming the same run is what makes the
    stamped identity the graded artifact's — if the two halves picked
    different runs, a cell's grading and its claims would describe different
    predictions and nothing would say so.
    """
    root = event_paths.predictions_dir
    if not root.is_dir():
        return {}
    latest: dict[str, Path] = {}
    for predictor_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        runs = sorted(r for r in predictor_dir.iterdir() if (r / "prediction.json").is_file())
        candidates = resolvable_runs(runs, _stamp)
        if candidates:
            latest[predictor_dir.name] = max(candidates, key=_cell_clock)
    return latest


def _stamp(directory: Path) -> ProcessVersion | None:
    """The prediction's harness stamp, or ``None`` when absent or unreadable.

    Tolerant like :func:`_cell_clock`, for the same reason: an unreadable stamp
    reads as unstamped — outside every counting window, so it takes no part in
    the tie-break — rather than crashing the staging step.
    """
    try:
        payload = json.loads((directory / "prediction.json").read_text())
        return ProcessVersion.model_validate(payload["process_version"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _stage_candidate(
    *, source: Path, dest: Path, alias: str, pattern: re.Pattern[str]
) -> tuple[str, ...]:
    """Copy one prediction's blinded view into ``dest``; return the filenames written."""
    prediction = _read_json(source / "prediction.json")
    written: list[str] = ["prediction.json"]

    # Pointer in, harness-chosen name out, so no agent-chosen filename reaches the
    # directory listing. The prose is staged first because the masked pointers
    # have to name what is actually there: `mask_prediction` is told what landed.
    pointers = [
        ("reasoning_doc", prediction.get("reasoning_doc") or STAGED_REASONING, STAGED_REASONING)
    ]
    forecast = prediction.get("predicted_reasoning_doc")
    if isinstance(forecast, str) and forecast:
        pointers.append(("predicted_reasoning_doc", forecast, STAGED_FORECAST))
    staged_prose: dict[str, str] = {}
    for field, pointer, staged_name in pointers:
        path = source / _plain_filename(str(pointer), source)
        if path.is_file():
            write_text(dest / staged_name, scrub_text(path.read_text(), pattern))
            staged_prose[field] = staged_name
            written.append(staged_name)

    write_raw_json(
        dest / "prediction.json",
        mask_prediction(prediction, alias=alias, pattern=pattern, staged_prose=staged_prose),
    )

    for name in FIXED_STAGED_FILES:
        path = source / name
        if not path.is_file():
            continue
        if name.endswith(".json"):
            write_raw_json(
                dest / name, mask_retrieval_log(_read_json(path), alias=alias, pattern=pattern)
            )
        else:
            write_text(dest / name, scrub_text(path.read_text(), pattern))
        written.append(name)
    return tuple(sorted(written))


def map_path_for(map_dir: Path, *, court: str, docket: int, event_id: str, run_id: str) -> Path:
    """Where one cell's alias map lives — outside the case tree, by construction.

    The map is the one file that undoes the blinding, so it does not go where the
    grader is sent: the prompt has the evaluator list ``record/blinded/``, and a
    map beside it would be found by an ``ls`` that nobody had to intend. Keeping
    it in its own directory makes accidental exposure impossible; a grader with a
    shell can still go looking, which the module docstring states plainly.

    The name is legible rather than hashed, so a maintainer recovering a run can
    tell which cell a map belongs to; every component is sanitized because it is
    joined into a path.
    """
    slug = "-".join((court, str(docket), event_id, run_id))
    return map_dir / f"{re.sub(r'[^A-Za-z0-9._-]', '_', slug)}.json"


def provision_blinded_predictions(
    *,
    data_root: Path,
    config_root: Path,
    court: str,
    docket: int,
    event_id: str,
    run_id: str,
    map_dir: Path = DEFAULT_MAP_DIR,
) -> BlindingResult:
    """Stage every predictor's latest prediction under an opaque alias.

    Writes ``record/blinded/<alias>/`` per candidate, and the alias map into
    ``map_dir`` (outside the case tree — see :func:`map_path_for`). ``record/`` is
    gitignored, so the staging area rides the evaluate cell's uploaded artifact
    and the ``collect`` job never ``git add``s it.

    The staging area holds exactly **one** cell's candidates: it is rewritten from
    scratch each call, so a re-run never leaves a stale candidate behind for the
    grader to score twice, and a second event on the same case replaces the first
    rather than joining it. The map records which cell it is for and
    :func:`read_blinding_map` refuses a map minted for another, so a clobber is a
    hard failure rather than a mis-key.

    Raises :class:`BlindingError` when the event carries no prediction at all: an
    evaluate cell with nothing to score is a matrix fault, and handing the grader
    an empty directory would have it write an empty cell instead of failing.
    """
    case_paths = CasePaths(data_root, court, docket)
    event_paths = case_paths.event(event_id)
    sources = latest_prediction_dirs(event_paths)
    if not sources:
        raise BlindingError(
            f"no prediction to blind for {ids.case_id(court, docket)} {event_id}: "
            "an evaluate cell was scheduled for an event with nothing to score"
        )

    aliases = assign_aliases(
        sources, case_id=ids.case_id(court, docket), event_id=event_id, run_id=run_id
    )
    pattern = scrub_pattern(identity_terms(config_root, extra=sources))

    root = case_paths.blinded_predictions
    # `court`/`docket` reach here from a caller's arguments and compose a delete
    # target; confirm it is the path it is supposed to be before removing it.
    cases_root = (data_root / "cases").resolve()
    if not root.resolve().is_relative_to(cases_root):
        raise BlindingError(f"refusing to stage outside {cases_root}: {root}")
    if root.exists():
        shutil.rmtree(root)
    candidates = tuple(
        BlindedCandidate(
            alias=alias,
            predictor_id=predictor_id,
            source=sources[predictor_id],
            staged=_stage_candidate(
                source=sources[predictor_id],
                dest=case_paths.blinded_prediction_dir(alias),
                alias=alias,
                pattern=pattern,
            ),
        )
        for alias, predictor_id in aliases.items()
    )
    map_path = map_path_for(map_dir, court=court, docket=docket, event_id=event_id, run_id=run_id)
    write_raw_json(
        map_path,
        {
            "case_id": ids.case_id(court, docket),
            "event_id": event_id,
            "run_id": run_id,
            "aliases": dict(aliases),
        },
    )
    return BlindingResult(root=root, map_path=map_path, candidates=candidates)


# --- hiding the committed cell trees ------------------------------------------


#: The two committed cell trees moved out of the agent's checkout while it runs.
#: Named one at a time rather than matched by a wildcard: this pair is what
#: decides whether the gitignored ``record/`` tree — which holds the staged
#: candidates the grader is *sent* to read, and the cell's provisioned snapshot
#: and context — can be swept up by a widened glob. Two literal names at a fixed
#: depth under the event cannot reach it.
HIDDEN_CELL_TREES: Final[tuple[str, ...]] = ("predictions", "evaluations")

#: What :func:`hide_committed_cells` writes into the stash and
#: :func:`restore_committed_cells` requires: the record of what was moved, so
#: putting it back is driven by what actually happened rather than by re-globbing
#: a tree whose contents changed while it was hidden.
HIDDEN_MANIFEST: Final = "manifest.json"

#: The shape a manifest entry must have:
#: ``cases/<court>/<docket>/events/<event>/<tree>``. The manifest is a file on a
#: runner an agent has a shell on and every entry is joined into a move
#: *destination* inside the checkout, so the shape is re-checked on read rather
#: than trusted — the same posture :func:`read_blinding_map` takes.
_HIDDEN_DEPTH: Final = 6


def _hidden_relative(entry: object, source: Path) -> Path:
    """One manifest entry, confirmed to name a committed cell tree and nothing else.

    Every component is checked, not only the fixed ones: the court, docket, and
    event segments are as much a part of the destination path as the literals
    around them, and ``_SAFE_COMPONENT`` is the same screen
    :func:`read_blinding_map` puts on both sides of an alias entry.
    """
    if not isinstance(entry, str) or not entry:
        raise BlindingError(f"{source}: {entry!r} is not a path")
    relative = Path(entry)
    parts = relative.parts
    if (
        relative.is_absolute()
        or len(parts) != _HIDDEN_DEPTH
        or parts[0] != "cases"
        or parts[3] != "events"
        or parts[5] not in HIDDEN_CELL_TREES
        or not all(_SAFE_COMPONENT.match(part) for part in (parts[1], parts[2], parts[4]))
    ):
        raise BlindingError(f"{source}: {entry!r} does not name a committed cell tree")
    return relative


def hide_committed_cells(*, data_root: Path, stash_dir: Path) -> tuple[Path, ...]:
    """Move every committed ``predictions/`` and ``evaluations/`` tree out of the checkout.

    The staging area hands the grader opaque aliases, and then the grader's
    first ``ls`` of the ledger lands on ``events/<event_id>/predictions/<predictor_id>/``
    — the real names, in the same checkout, one directory above what it was sent
    to read. This moves both trees under ``stash_dir`` for the duration of the
    agent's run, preserving their paths relative to ``data_root``;
    :func:`restore_committed_cells` puts them back before the harness's own
    steps read them. The stash belongs outside the checkout for the reason the
    alias map does (:func:`map_path_for`): a hiding place inside the tree the
    grader browses is not one.

    **What this is, and what it is not.** It narrows the *accidental* surface
    and nothing else. The cell's checkout carries full history, so every hidden
    byte is one ``git show`` away; the stash is runner-local, not unreachable,
    exactly as the alias map is; and this module is in that checkout too. What
    it buys is that a routine inventory — the first thing most agents run,
    before they have read the contract that forbids the tree — cannot land on
    the predictor names. Reading them stays forbidden by the prompt and visible
    afterwards in the cell's captured tool calls: anti-anchoring, not a sandbox.

    **Repo-wide, deliberately.** The accidental routes are not confined to the
    graded event: a predictor's prose style on *another* case identifies it just
    as well, and style is a named open route (see the module docstring).
    Repo-wide also means the operation takes no cell coordinates, so there is no
    way to mis-key it onto the wrong event and leave the graded one exposed. The
    cost is a directory rename per tree wherever the stash shares a filesystem
    with the checkout, which is what the runner's temp directory does; across
    devices ``shutil.move`` degrades to a copy.

    Returns the moved paths, relative to ``data_root``, and records them in
    ``stash_dir/manifest.json`` — written in a ``finally``, so a move that fails
    part way through still leaves a record of what it got through and the
    restore half can put that much back.

    Two hard failures, both guarding the same silent outcome — a green run whose
    judge saw every predictor name:

    - **A stash that has already been swept into.** Refused before anything
      moves, on the presence of the manifest — which says only that *some* hide
      ran against this stash, restored or not, and is deliberately not read for
      more than that. A second pass over an already-emptied tree would move
      nothing and overwrite the one record of where the first pass put things,
      so each run gets a stash of its own.
    - **Hiding nothing at all.** A wrong ``data_root``, a wrong working
      directory, or a renamed ledger layout all yield an empty sweep, which
      would otherwise exit green having hidden nothing. Both callers run over a
      ledger that holds committed forecasts — the evaluate cell's staging step
      exits non-zero unless its own event carries a prediction, and a predict
      cell runs against the production ledger, which is never empty — so an
      empty sweep is a fault in the sweep, not a fact about the ledger. A predict
      cell over a fresh, empty data root would fail here, which is the intended
      side: it is a cell pointed at the wrong tree.
    """
    manifest_path = stash_dir / HIDDEN_MANIFEST
    if manifest_path.exists():
        raise BlindingError(
            f"{manifest_path} records an earlier hide into this stash; point at a fresh one"
        )
    cases_root = data_root / "cases"
    moved: list[Path] = []
    try:
        for tree in HIDDEN_CELL_TREES:
            for source in sorted(cases_root.glob(f"*/*/events/*/{tree}")):
                if not source.is_dir():
                    continue
                relative = source.relative_to(data_root)
                destination = stash_dir / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(destination))
                moved.append(relative)
    finally:
        write_raw_json(
            manifest_path,
            {
                "data_root": str(data_root.resolve()),
                "hidden": [str(path) for path in sorted(moved)],
            },
        )
    if not moved:
        raise BlindingError(
            f"no committed cell tree found under {cases_root}: the sweep hid nothing, "
            "which would leave the grader the whole committed record"
        )
    return tuple(sorted(moved))


def restore_committed_cells(*, data_root: Path, stash_dir: Path) -> int:
    """Move the hidden cell trees back into the checkout, file by file.

    Manifest-driven, and a **merge** rather than a directory-level replace,
    because the agent legitimately writes into a hidden tree's place while it is
    hidden: an evaluate cell's own output is
    ``evaluations/<evaluator>/<alias>/<run>/``, so an ``evaluations/`` directory
    reappears under the event the moment the grader writes one. Moving the
    stashed directory back over that would delete the cell's whole output — the
    one thing the run exists to produce.

    A destination file that already exists is a hard failure, never an
    overwrite: a collision means a committed file and an agent-written file
    claim one path, and resolving that silently in either direction either
    discards the cell's work or ships a file nobody wrote knowingly.

    Returns the number of files restored. Raises :class:`BlindingError` on a
    missing or malformed manifest, a manifest minted against another data root,
    a stashed tree that is no longer there, a symlink on either side, or a
    refused overwrite — each of which would otherwise leave committed data out
    of the tree the stamp and ``validate`` read next. The data-root check is why
    the manifest records one: both commands take only ``--stash-dir``, so
    without it a restore pointed at a different root would move the committed
    trees somewhere new and report success.

    **Why symlinks are refused rather than followed.** The agent has a shell for
    the whole window the trees are hidden, and every destination here is a path
    it can create first. ``mkdir(exist_ok=True)`` resolves through a link, so a
    link planted at a destination — or inside the stash — would land the
    committed record outside the checkout while this reported a clean restore:
    the one shape that turns a fail-loud step into a green one. It costs the
    ledger nothing, which carries no symlinks.
    """
    manifest_path = stash_dir / HIDDEN_MANIFEST
    if not manifest_path.is_file():
        raise BlindingError(f"no manifest at {manifest_path}: nothing records what was hidden")
    payload = _read_json(manifest_path)
    hidden_from = payload.get("data_root")
    if hidden_from != str(data_root.resolve()):
        raise BlindingError(
            f"{manifest_path} hid from {hidden_from!r}, not {str(data_root.resolve())!r}"
        )
    entries = payload.get("hidden")
    if not isinstance(entries, list):
        raise BlindingError(f"{manifest_path} carries no usable `hidden` block")
    root = data_root.resolve()
    restored = 0
    for entry in entries:
        relative = _hidden_relative(entry, manifest_path)
        source = stash_dir / relative
        if not source.is_dir():
            raise BlindingError(f"{source} is gone: the hidden tree cannot be restored")
        destination = data_root / relative
        # Resolved before it exists, so a link anywhere along the path — the leaf
        # or an ancestor the agent created — moves the answer and fails here.
        if destination.resolve() != root / relative:
            raise BlindingError(f"{destination} resolves outside {root}; refusing to restore")
        destination.mkdir(parents=True, exist_ok=True)
        for path in sorted(source.rglob("*")):
            target = destination / path.relative_to(source)
            if path.is_symlink() or target.is_symlink():
                raise BlindingError(f"{path if path.is_symlink() else target} is a symlink")
            if path.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if target.exists():
                raise BlindingError(
                    f"{target} was written while the tree was hidden; refusing to overwrite it"
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(target))
            restored += 1
    return restored


# --- un-aliasing --------------------------------------------------------------


#: The judge-level files a cell that dropped its own id from the path leaves at
#: the top of ``evaluations/``. Each is keyed by evaluator and run in the
#: contract, so a copy found there is moved with the candidates or not at all.
JUDGE_LEVEL_FILES: Final[tuple[str, ...]] = ("flags.json", "retrieval.md", "tooling.json")


@dataclass(frozen=True)
class CandidateLayoutSettlement:
    """What :func:`settle_candidate_layout` found and did for one evaluate cell."""

    #: The shape the judge wrote its candidate directories in, when it moved
    #: them; ``None`` when nothing moved.
    layout: str | None = None
    #: The aliases whose output moved to the contract path, in alias order.
    aliases: tuple[str, ...] = ()
    #: The judge-level files moved up from the top of ``evaluations/``.
    judge_files: tuple[str, ...] = ()
    #: Whether the judge's one shared ``evaluation.md`` was copied beside each
    #: candidate's ``evaluation.json`` (the flat shape only).
    shared_notes: bool = False
    #: Why a misplaced directory was left exactly as written, or ``""``.
    declined: str = ""

    @property
    def moved(self) -> bool:
        return bool(self.aliases)


#: The two orderings of a candidate directory's three path components a judge
#: is known to write in place of ``<evaluator>/<alias>/<run_id>/``.
_LAYOUT_UNDER_RUN: Final = "evaluations/<evaluator>/<run_id>/<alias>/"
_LAYOUT_OVER_EVALUATOR: Final = "evaluations/<alias>/<evaluator>/<run_id>/"
#: The flat shape: one ``<alias>.json`` per candidate in the cell's own
#: directory, beside a single ``evaluation.md`` covering all of them.
_LAYOUT_FLAT: Final = "evaluations/<evaluator>/<run_id>/<alias>.json"
_NOTES_NAME: Final = "evaluation.md"


def _plain_dir(path: Path, base: Path) -> bool:
    """A real directory reached without a link, inside ``base``."""
    if path.is_symlink() or not path.is_dir():
        return False
    return path.resolve() == base.resolve() / path.relative_to(base)


def settle_candidate_layout(
    *,
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    evaluator_id: str,
    run_id: str,
    map_dir: Path = DEFAULT_MAP_DIR,
) -> CandidateLayoutSettlement:
    """Move candidate directories a judge keyed in the wrong order onto the contract path.

    The contract keys a grade ``evaluations/<evaluator>/<alias>/<run_id>/``. A
    judge that writes the same three components in another order, either
    ``evaluations/<evaluator>/<run_id>/<alias>/`` or
    ``evaluations/<alias>/<evaluator>/<run_id>/``, has produced every file the
    cell owes under a path nothing downstream reads, so the cell lands nothing
    and is owed again. Each such directory names its candidate, its judge and
    its run unambiguously, so this renames it, contents untouched, to where the
    contract puts it; :func:`unblind_evaluations` then proceeds as over any
    other cell. A judge-level file left at the top of ``evaluations/``
    (:data:`JUDGE_LEVEL_FILES`) moves to the cell's own directory with them.

    A third shape is flat: the judge wrote each grade as
    ``evaluations/<evaluator>/<run_id>/<alias>.json`` and one ``evaluation.md``
    for all of them beside those files. Each file still names its candidate,
    judge and run, so it is renamed to that candidate's ``evaluation.json`` at
    the contract path, and the shared write-up, which is every candidate's, is
    copied beside each one and then removed from the cell's directory. It is
    settled only when no candidate is written as a directory anywhere, the
    shared ``evaluation.md`` is there, and the cell's directory holds no other
    alias-named entry.

    **All or nothing, and only a whole reordering.** Nothing moves unless every
    directory found is one of the two orderings, all of them the same one,
    each a real directory holding a regular ``evaluation.json``, and the move
    would leave no alias-shaped tree or loose file behind at the top of
    ``evaluations/``. So it declines, and says why, when any
    candidate already sits at the contract path (a judge that wrote both is not
    reordering, and choosing between its copies would speak for it), when an
    alias appears under both shapes, when a link stands anywhere on the way,
    when the misplaced tree holds anything besides the run's own directories,
    when the cell's directory also holds an alias-named flat file,
    or when a judge-level file would land on one already written. Declining
    changes nothing: the cell reaches the un-aliasing exactly as the judge left
    it, which fails or lands nothing as before.

    Only the aliases the cell's own map names are looked for, and only under
    this event, evaluator and run, so no committed run is touched. Idempotent:
    a settled cell has its candidates at the contract path and returns an
    empty settlement.
    """
    event_paths = CasePaths(data_root, court, docket).event(event_id)
    aliases = read_blinding_map(
        map_path_for(map_dir, court=court, docket=docket, event_id=event_id, run_id=run_id),
        case_id=ids.case_id(court, docket),
        event_id=event_id,
        run_id=run_id,
    )
    evaluations = event_paths.evaluations_dir
    cell_dir = event_paths.evaluation_cell_dir(evaluator_id, run_id)
    try:
        layout, found = _misplaced_candidates(event_paths, sorted(aliases), evaluator_id, run_id)
        if found:
            _require_no_flat_files(cell_dir)
        else:
            layout, found = _flat_candidates(event_paths, sorted(aliases), evaluator_id, run_id)
        if not found:
            return CandidateLayoutSettlement()
        emptied = set(found) if layout == _LAYOUT_OVER_EVALUATOR else set()
        judge_files = _judge_files_above(event_paths, evaluator_id, run_id, emptied)
        _require_plain_destinations(event_paths, found, evaluator_id, run_id)
    except _LayoutDeclined as exc:
        return CandidateLayoutSettlement(declined=str(exc))

    try:
        for alias, path in found.items():
            dest = event_paths.evaluation_dir(evaluator_id, alias, run_id)
            if layout == _LAYOUT_FLAT:
                dest.mkdir(parents=True)
                shutil.copyfile(cell_dir / _NOTES_NAME, dest / _NOTES_NAME)
                path.rename(dest / "evaluation.json")
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            path.rename(dest)
            if layout == _LAYOUT_OVER_EVALUATOR:
                path.parent.rmdir()
                path.parent.parent.rmdir()
        if layout == _LAYOUT_FLAT:
            (cell_dir / _NOTES_NAME).unlink()
        for name in judge_files:
            cell_dir.mkdir(parents=True, exist_ok=True)
            (evaluations / name).rename(cell_dir / name)
    except OSError as exc:
        # Every precondition was checked above, so this is the filesystem
        # itself; the cell fails here rather than reaching a second pass that
        # would read a half-moved tree as the judge's own.
        raise BlindingError(f"could not move a misplaced candidate: {exc}") from exc
    return CandidateLayoutSettlement(
        layout=layout,
        aliases=tuple(found),
        judge_files=tuple(judge_files),
        shared_notes=layout == _LAYOUT_FLAT,
    )


class _LayoutDeclined(Exception):
    """Why :func:`settle_candidate_layout` leaves a cell as the judge wrote it."""


def _misplaced_candidates(
    event_paths: EventPaths, aliases: Sequence[str], evaluator_id: str, run_id: str
) -> tuple[str, dict[str, Path]]:
    """The one ordering the judge wrote and each alias's directory under it.

    Returns an empty mapping when no alias sits at either known ordering, and
    raises :class:`_LayoutDeclined` on anything short of a whole reordering.
    """
    evaluations = event_paths.evaluations_dir
    cell_dir = event_paths.evaluation_cell_dir(evaluator_id, run_id)
    found: dict[str, tuple[str, Path]] = {}
    for alias in aliases:
        over = evaluations / alias / evaluator_id / run_id
        present = {}
        if os.path.lexists(cell_dir / alias):
            present[_LAYOUT_UNDER_RUN] = cell_dir / alias
        # The top of the alias-first shape counts on its own: an
        # `evaluations/<alias>/` holding anything is a tree the move must empty.
        if os.path.lexists(evaluations / alias):
            present[_LAYOUT_OVER_EVALUATOR] = over
        if len(present) > 1:
            raise _LayoutDeclined(f"{alias} is written under both orderings")
        for item in present.items():
            found[alias] = item
    if not found:
        return "", {}
    if any(
        os.path.lexists(event_paths.evaluation_dir(evaluator_id, alias, run_id))
        for alias in aliases
    ):
        raise _LayoutDeclined("some candidates are at the contract path and some are not")
    layouts = {shape for shape, _ in found.values()}
    if len(layouts) > 1:
        raise _LayoutDeclined("the candidates are written under more than one ordering")
    (layout,) = layouts
    placed = {alias: path for alias, (_, path) in found.items()}
    for alias, path in placed.items():
        _require_whole_directory(event_paths, alias, path, layout, evaluator_id, run_id)
    return layout, placed


def _require_no_flat_files(cell_dir: Path) -> None:
    """Raise :class:`_LayoutDeclined` where a reordered cell also holds an alias-named file.

    A judge that wrote some candidates as directories and others as flat files
    is not plainly either shape, and moving the directories would land part of
    the cell with the rest left behind under an alias.
    """
    if not cell_dir.is_dir():
        return
    for child in sorted(cell_dir.iterdir()):
        if child.name.lower().startswith(ALIAS_PREFIX) and (
            child.is_symlink() or not child.is_dir()
        ):
            raise _LayoutDeclined(f"the cell's directory also holds a flat file, {child.name!r}")


def _flat_candidates(
    event_paths: EventPaths, aliases: Sequence[str], evaluator_id: str, run_id: str
) -> tuple[str, dict[str, Path]]:
    """Each alias's ``<alias>.json`` in the cell's own directory, when that is the whole cell.

    Called only when no alias is written as a directory at either reordering.
    Returns an empty mapping when the cell's directory holds no such file, and
    raises :class:`_LayoutDeclined` when it holds some but the cell is not
    plainly the flat shape and nothing else.
    """
    cell_dir = event_paths.evaluation_cell_dir(evaluator_id, run_id)
    found = {
        alias: cell_dir / f"{alias}.json"
        for alias in aliases
        if os.path.lexists(cell_dir / f"{alias}.json")
    }
    if not found:
        return "", {}
    if any(
        os.path.lexists(event_paths.evaluation_dir(evaluator_id, alias, run_id))
        for alias in aliases
    ):
        raise _LayoutDeclined("some candidates are at the contract path and some are flat files")
    if not _plain_dir(cell_dir, event_paths.base):
        raise _LayoutDeclined(f"{cell_dir.relative_to(event_paths.base)} is not a plain directory")
    for alias, path in found.items():
        if path.is_symlink() or not path.is_file():
            raise _LayoutDeclined(f"{alias}.json is not a regular file")
    notes = cell_dir / _NOTES_NAME
    if notes.is_symlink() or not notes.is_file():
        raise _LayoutDeclined(f"the flat files have no shared {_NOTES_NAME} beside them")
    moving = {path.name for path in found.values()}
    for child in sorted(cell_dir.iterdir()):
        # Anything else named for an alias (a grade for one the map does not
        # hold, a per-candidate write-up) would stay behind under that name.
        if child.name.lower().startswith(ALIAS_PREFIX) and child.name not in moving:
            raise _LayoutDeclined(f"the cell's directory also holds {child.name!r}")
    return _LAYOUT_FLAT, found


def _require_whole_directory(
    event_paths: EventPaths, alias: str, path: Path, layout: str, evaluator_id: str, run_id: str
) -> None:
    """Raise :class:`_LayoutDeclined` unless ``path`` is one candidate's whole output."""
    if not _plain_dir(path, event_paths.base):
        raise _LayoutDeclined(
            f"{alias} is not a plain directory at {path.relative_to(event_paths.base)}"
        )
    report = path / "evaluation.json"
    if report.is_symlink() or not report.is_file():
        raise _LayoutDeclined(f"{alias} carries no evaluation.json")
    if layout == _LAYOUT_OVER_EVALUATOR:
        # `<alias>/` may hold only `<evaluator>/`, and that only `<run_id>/`:
        # anything else would stay behind under a name no predictor answers to.
        top = event_paths.evaluations_dir / alias
        if [child.name for child in top.iterdir()] != [evaluator_id] or [
            child.name for child in (top / evaluator_id).iterdir()
        ] != [run_id]:
            raise _LayoutDeclined(f"evaluations/{alias}/ holds more than this run's directory")


def _judge_files_above(
    event_paths: EventPaths, evaluator_id: str, run_id: str, emptied: Iterable[str]
) -> list[str]:
    """The judge-level files at the top of ``evaluations/`` that can move down.

    Raises :class:`_LayoutDeclined` when that directory holds any other loose
    entry, an alias-shaped directory outside ``emptied`` (the alias trees the
    move removes), or a file that would land on one the judge also wrote in
    place.
    """
    evaluations = event_paths.evaluations_dir
    cell_dir = event_paths.evaluation_cell_dir(evaluator_id, run_id)
    names: list[str] = []
    for child in sorted(evaluations.iterdir()):
        if child.is_dir() and not child.is_symlink():
            # An alias-shaped tree the move does not empty would ship beside
            # the landed cell, under a name no predictor answers to.
            if child.name.lower().startswith(ALIAS_PREFIX) and child.name not in emptied:
                raise _LayoutDeclined(f"evaluations/{child.name}/ is not a tree the move empties")
            continue
        if child.name not in JUDGE_LEVEL_FILES or child.is_symlink() or not child.is_file():
            raise _LayoutDeclined(f"evaluations/ holds a stray entry, {child.name!r}")
        if os.path.lexists(cell_dir / child.name):
            raise _LayoutDeclined(f"{child.name} is at the judge level and above it")
        names.append(child.name)
    return names


def _require_plain_destinations(
    event_paths: EventPaths, aliases: Iterable[str], evaluator_id: str, run_id: str
) -> None:
    """Raise :class:`_LayoutDeclined` where a link stands on the way to a destination.

    Every directory a rename lands under is the judge's to have written: its
    own evaluator directory, the cell's run directory, and each alias's
    directory at the contract path. One that is a link would carry the rename
    out of the event's tree.
    """
    base = event_paths.base
    owned = [
        event_paths.evaluations_dir,
        event_paths.evaluator_dir(evaluator_id),
        event_paths.evaluation_cell_dir(evaluator_id, run_id),
        *(event_paths.evaluation_dir(evaluator_id, alias, run_id).parent for alias in aliases),
    ]
    for own in owned:
        if os.path.lexists(own) and not _plain_dir(own, base):
            raise _LayoutDeclined(f"{own.relative_to(base)} is not a plain directory")


def untracked_files(root: Path, *, limit: int = 60) -> tuple[list[str], int]:
    """The files under ``root`` that git does not track, relative to it, and how many in all.

    What an agent's turn added to a directory of a checkout, read for a log
    line when a cell landed nothing: the listing is where the files went. At
    most ``limit`` paths are returned beside the full count. Ignored files are
    left out, and so is everything when ``root`` is not inside a work tree or
    git cannot be run, since this is a diagnostic and never a gate.
    """
    if not root.is_dir():
        return [], 0
    # The checkout is one an agent had a shell in, so nothing it could have
    # configured is honoured: no user or system config, no hooks, no fsmonitor.
    env = os.environ | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    command = ["git", "-c", f"safe.directory={root.resolve()}"]
    command += ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull]
    command += ["ls-files", "--others", "--exclude-standard", "-z", "--", "."]
    try:
        listed = subprocess.run(
            command, cwd=root, capture_output=True, check=True, timeout=30, env=env
        )
    except (OSError, subprocess.SubprocessError):
        return [], 0
    paths = sorted(os.fsdecode(raw) for raw in listed.stdout.split(b"\0") if raw)
    return paths[:limit], len(paths)


def read_blinding_map(
    map_path: Path, *, case_id: str, event_id: str, run_id: str
) -> dict[str, str]:
    """The alias → predictor mapping for this cell, or a hard failure.

    Every gap is fatal: a missing map, a map that does not parse, a map whose
    ``aliases`` block is the wrong shape, and a map minted for a different case,
    event, or run. The last is the one worth spelling out — a stale map left by an
    earlier cell on a reused checkout would re-key this cell's evaluations onto
    another cell's candidates, which is worse than not un-aliasing at all.

    Both sides of every entry are shape-checked, because both are joined into a
    path and the file sits on a runner an agent has a shell on. An alias must look
    like an alias and a predictor id must be a single safe path component; a
    ``..`` on either side would rename a cell out of its own lane.
    """
    if not map_path.is_file():
        raise BlindingError(f"no blinding map at {map_path}: the cell was never blinded")
    try:
        payload = json.loads(map_path.read_text())
    except (OSError, ValueError) as exc:
        raise BlindingError(f"blinding map {map_path} is not readable JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise BlindingError(f"blinding map {map_path} does not decode to a JSON object")
    for field, expected in (("case_id", case_id), ("event_id", event_id), ("run_id", run_id)):
        found = payload.get(field)
        if found != expected:
            raise BlindingError(
                f"blinding map {map_path} is for {field} {found!r}, not {expected!r}"
            )
    aliases = payload.get("aliases")
    if not isinstance(aliases, dict) or not aliases:
        raise BlindingError(f"blinding map {map_path} carries no usable `aliases` block")
    resolved: dict[str, str] = {}
    for alias, predictor_id in aliases.items():
        if not isinstance(alias, str) or not _ALIAS_SHAPE.match(alias):
            raise BlindingError(f"blinding map {map_path}: {alias!r} is not an alias")
        if not isinstance(predictor_id, str) or not _SAFE_COMPONENT.match(predictor_id):
            raise BlindingError(
                f"blinding map {map_path}: {predictor_id!r} is not a single path component"
            )
        resolved[alias] = predictor_id
    return resolved


def _alias_resolver(aliases: Mapping[str, str]) -> re.Pattern[str]:
    """A boundary-anchored alternation over the cell's alias names, longest first.

    Case-insensitive like the blinding-direction resolver above (the aliases
    are handed out lowercase, but a judge writing prose capitalizes a
    sentence-initial ``Candidate-a``, and an alias that survives un-aliasing
    ships unresolvable to the maintainer in the run PR's flag roll-up — the
    one channel whose key is thrown away with the runner). The right boundary
    is deliberately tighter than that resolver's: a digit after the token
    (``candidate-a1``) proves it is not the alias, so it must not resolve.
    The non-capturing group is load-bearing — ``|`` binds loosest, so without
    it the lookbehind would anchor only the first alternative and the
    lookahead only the last, leaving every middle alias unbounded.
    """
    body = "|".join(re.escape(alias) for alias in sorted(aliases, key=len, reverse=True))
    return re.compile(rf"(?<![A-Za-z0-9])(?:{body})(?![A-Za-z0-9])", re.IGNORECASE)


def _resolve_aliases_in_tree(root: Path, aliases: Mapping[str, str]) -> None:
    """Rewrite every alias the evaluator wrote under ``root`` to its real predictor id.

    Renaming the directories is not enough. An evaluator names the candidate in
    prose it was told to write — ``evaluation.md``, ``leakage.notes``, and above
    all a ``flags.json`` note on a leakage finding, which the ``collect`` job
    rolls into the run PR and the Actions summary. That note ships to a
    maintainer, and the only key that would resolve it is thrown away with the
    runner. So the alias is resolved everywhere it was written, not only where it
    was a path.

    **Only a file that actually changes is rewritten.** Re-emitting an unchanged
    file is not a no-op here: this writes through the repo's canonical
    serializers, and an agent-written JSON does not match their formatting, so a
    touch-everything pass would reformat files this cell never wrote. Those land
    in the ``collect`` job's diff as modifications, and the append-only path jail
    rejects any non-addition — silently costing the whole run its auto-merge.

    Safe because the ``candidate-`` namespace is reserved to this module — nothing
    else in a cell's output can carry one — and idempotent, since a resolved file
    holds no alias for a second pass to find.
    """
    if not root.is_dir():
        return
    resolver = _alias_resolver(aliases)

    # Lowered once: the resolver matches case-insensitively, the map's keys
    # are the lowercase forms it handed out, and a lookup miss must stay
    # impossible whatever case a key arrives in.
    lowered = {alias.lower(): predictor for alias, predictor in aliases.items()}

    def _sub(text: str) -> str:
        return resolver.sub(lambda m: lowered[m.group(0).lower()], text)

    def _walk(value: Any) -> Any:
        if isinstance(value, str):
            return _sub(value)
        if isinstance(value, list):
            return [_walk(item) for item in value]
        if isinstance(value, dict):
            return {_sub(str(key)): _walk(item) for key, item in value.items()}
        return value

    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        try:
            text = path.read_text()
        except (OSError, UnicodeDecodeError):
            continue
        if not resolver.search(text):
            continue
        if path.suffix == ".json":
            try:
                decoded = json.loads(text)
            except ValueError as exc:
                raise BlindingError(f"{path} is not readable JSON: {exc}") from exc
            write_raw_json(path, _walk(decoded))
        else:
            write_text(path, _sub(text))


def unblind_evaluations(
    *,
    data_root: Path,
    config_root: Path,
    court: str,
    docket: int,
    event_id: str,
    evaluator_id: str,
    run_id: str,
    map_dir: Path = DEFAULT_MAP_DIR,
) -> tuple[tuple[str, str], ...]:
    """Rename each alias-keyed evaluation onto its real predictor, and resolve the aliases.

    Moves ``evaluations/<evaluator>/<alias>/<run>/`` to
    ``evaluations/<evaluator>/<predictor_id>/<run>/``, rewrites ``predictor_id``
    inside each ``evaluation.json``, and resolves every alias the evaluator wrote
    into its prose, flags, tooling report, and captured log
    (:func:`_resolve_aliases_in_tree`). Returns the ``(alias, predictor_id)``
    pairs it moved, in alias order.

    **It records what it did.** The rewrite leaves the committed text naming
    predictors with no trace of which names it put there, so before resolving
    anything it counts, per file, the aliases it is about to replace and the
    identity terms (:func:`identity_terms`, ``config_root``'s registries) the
    judge's own text *already* carries, and writes both to the cell's
    ``blinding.json`` (:class:`~fedcourtsai.schemas.BlindingRecord`). The judge
    was staged text with every such term redacted, so the second count is the
    audit signal: a name the judge wrote itself. Written only when something
    moved, so the idempotent re-run leaves the first run's record in place.

    **Runs before ``stamp-cell --role evaluator``.** The stamp joins an
    evaluation to its prediction on the ``predictor_id`` field and returns
    ``None`` on no match, so an alias reaching the stamp costs the cell its
    ``claim_scores`` block silently rather than loudly (a ``risk_set`` basis
    left without its ``base_rate_salience_version`` does fail the stamp, but
    only on that basis). ``validate data``'s
    ``check_evaluation_targets`` is the backstop for the same join, and it does
    fail loudly — so the order is: un-alias, stamp, validate.

    Idempotent: a second call over an already-un-aliased cell finds no alias
    directories and returns nothing. Every other anomaly is fatal, and each is
    checked *before* anything moves — an alias directory carrying no
    ``evaluation.json``, a destination that already exists, a destination outside
    the event's own tree, a file that does not parse, or any alias-shaped
    directory left under the evaluator after the sweep. A half-applied rename
    would leave a cell that a retry then sweeps clean and calls a success, which
    for a step whose contract is "hard-fail rather than degrade" is the one
    outcome that must not be reachable.
    """
    case_paths = CasePaths(data_root, court, docket)
    event_paths = case_paths.event(event_id)
    aliases = read_blinding_map(
        map_path_for(map_dir, court=court, docket=docket, event_id=event_id, run_id=run_id),
        case_id=ids.case_id(court, docket),
        event_id=event_id,
        run_id=run_id,
    )

    planned: list[tuple[str, str, Path, Path]] = []
    base = event_paths.base.resolve()
    for alias in sorted(aliases):
        predictor_id = aliases[alias]
        source = event_paths.evaluation_dir(evaluator_id, alias, run_id)
        if not source.is_dir():
            continue
        if not (source / "evaluation.json").is_file():
            raise BlindingError(f"{source} carries no evaluation.json to un-alias")
        dest = event_paths.evaluation_dir(evaluator_id, predictor_id, run_id)
        if dest.exists():
            raise BlindingError(
                f"cannot un-alias {source} onto {dest}: the destination already exists"
            )
        if not dest.resolve().parent.is_relative_to(base):
            raise BlindingError(f"refusing to un-alias {source} outside {base}: {dest}")
        planned.append((alias, predictor_id, source, dest))

    # Counted before anything moves or is rewritten — the `predictor_id` field
    # below is the harness's own substitution, and so is every resolved alias —
    # over the same files the rewrite reaches, each named where it will land.
    cell_dir = event_paths.evaluation_cell_dir(evaluator_id, run_id)
    evaluator_dir = event_paths.evaluator_dir(evaluator_id)
    record = (
        _unaliasing_record(
            [(source, dest) for _, _, source, dest in planned] + [(cell_dir, cell_dir)],
            evaluator_dir=evaluator_dir,
            aliases=aliases,
            terms=identity_terms(config_root, extra=aliases.values()),
            own=_own_identity(config_root, evaluator_id),
        )
        if planned
        else None
    )

    for _, predictor_id, source, dest in planned:
        dest.parent.mkdir(parents=True, exist_ok=True)
        source.rename(dest)
        # The alias level above is now empty unless the evaluator wrote outside
        # its run; leaving a stray one would trip the sweep below, which is
        # exactly the intent.
        if not any(source.parent.iterdir()):
            source.parent.rmdir()
        payload = _read_json(dest / "evaluation.json")
        payload["predictor_id"] = predictor_id
        write_raw_json(dest / "evaluation.json", payload)

    # Only what *this* cell produced — the destinations just moved, plus the
    # evaluator's own run-keyed files (its `flags.json`, `tooling.json`,
    # `retrieval.md`, and captured log). Scoping matters as much here as it does
    # for an agent: the evaluator directory also holds every earlier committed
    # run for this event, and the harness has no more business rewriting those
    # than a cell has writing outside its lane.
    roots = [dest for _, _, _, dest in planned]
    roots.append(cell_dir)
    for root in roots:
        _resolve_aliases_in_tree(root, aliases)
    _assert_no_alias_survives(evaluator_dir, cell_dir)
    if record is not None:
        scanned, replaced, present = record
        write_json(
            event_paths.evaluation_blinding(evaluator_id, run_id),
            BlindingRecord(
                case_id=ids.case_id(court, docket),
                event_id=event_id,
                run_id=run_id,
                evaluator_id=evaluator_id,
                scanned_files=scanned,
                replaced=replaced,
                names_present=present,
            ),
        )
    return tuple((alias, predictor_id) for alias, predictor_id, _, _ in planned)


#: The files in an evaluate cell's output the harness writes, not the judge.
#: They carry the evaluator's own id, engine and model by construction, so the
#: names-present count leaves them out; an alias in one is still counted as
#: replaced, since the rewrite reaches them too.
HARNESS_CELL_FILES: Final[frozenset[str]] = frozenset(
    {"usage.json", "retrieval_log.json", "blinding.json"}
)


def _own_identity(config_root: Path, evaluator_id: str) -> frozenset[str]:
    """The evaluator's own id, engine, model, cell account and vendor-named tools, lowercase.

    The judge writes these about itself as a matter of course — its
    ``evaluation.json`` carries ``evaluator_id``, ``engine`` and ``model``, and
    a judge whose engine runs as an account of its own
    (:data:`CELL_ACCOUNTS`) quotes that account in its own home path, as one
    whose engine's tools carry its vendor's name (:data:`VENDOR_TOOL_NAMES`)
    names them in its own notes — so
    they are not names of a candidate, and the names-present count leaves them
    out. Everything else in the identity set stays in, the engine family words
    included: the record is per term, so a reader can discount a judge's
    self-reference, and cannot recover a count that was never taken.
    """
    terms = {evaluator_id}
    for entry in load_evaluators(config_root / "evaluators.yaml"):
        if entry.id == evaluator_id:
            engine = str(entry.engine)
            terms.update({engine, entry.model or DEFAULT_MODELS.get(engine, "")})
            terms.add(CELL_ACCOUNTS.get(engine, ""))
            terms.update(VENDOR_TOOL_SPELLINGS.get(engine, ()))
    return frozenset(term.lower() for term in terms if term)


def _unaliasing_record(
    roots: Sequence[tuple[Path, Path]],
    *,
    evaluator_dir: Path,
    aliases: Mapping[str, str],
    terms: Sequence[str],
    own: frozenset[str],
) -> tuple[list[str], list[BlindingCount], list[BlindingCount]]:
    """What un-aliasing is about to replace, and what the judge's text already names.

    ``roots`` pairs each directory as it stands now with where it will land;
    files are named by the second, relative to ``evaluator_dir``. Returns the
    judge-written files scanned, the alias occurrences per file keyed by the
    predictor each resolves to, and the identity terms per file in the judge's
    own text. A match of the whole identity set is skipped when it is the
    judge's own name (``own``) rather than taken out of the set, so
    ``claude-code`` is passed over whole instead of leaving ``claude`` behind to
    match. Every list is in file then term order, so the record is a function of
    the output alone.
    """
    resolver = _alias_resolver(aliases)
    pattern = scrub_pattern(terms)
    lowered = {alias.lower(): predictor for alias, predictor in aliases.items()}
    scanned: list[str] = []
    replaced: list[BlindingCount] = []
    present: list[BlindingCount] = []
    for root, landing in roots:
        if not root.is_dir():
            continue
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            try:
                text = path.read_text()
            except (OSError, UnicodeDecodeError):
                continue
            name = (landing / path.relative_to(root)).relative_to(evaluator_dir).as_posix()
            resolved = (lowered[match.group(0).lower()] for match in resolver.finditer(text))
            replaced.extend(_term_counts(name, resolved))
            if path.name in HARNESS_CELL_FILES:
                continue
            scanned.append(name)
            written = (match.group(0).lower() for match in pattern.finditer(text))
            present.extend(_term_counts(name, (term for term in written if term not in own)))
    return scanned, replaced, present


def _term_counts(file: str, terms: Iterable[str]) -> list[BlindingCount]:
    """One :class:`~fedcourtsai.schemas.BlindingCount` per distinct term, in term order."""
    counts: dict[str, int] = {}
    for term in terms:
        counts[term] = counts.get(term, 0) + 1
    return [
        BlindingCount(file=file, term=term, count=count) for term, count in sorted(counts.items())
    ]


def _assert_no_alias_survives(evaluator_dir: Path, cell_dir: Path) -> None:
    """Fail if any alias-shaped directory is left beside or under the evaluator.

    Catches the case the map cannot: an evaluator that invented an alias it was
    never given, wrote one under a run id other than its own, nested its
    candidates under its own run's cell directory
    (``<evaluator>/<run_id>/<alias>/``) or put the alias above its own id
    (``evaluations/<alias>/...``), in a way :func:`settle_candidate_layout`
    declined to move. Any of these would reach the ledger keyed on a name no
    predictor answers to.
    """
    evaluations = evaluator_dir.parent
    stray = sorted(
        str(child.relative_to(evaluations))
        for parent in (evaluations, evaluator_dir, cell_dir)
        if parent.is_dir()
        for child in parent.iterdir()
        if child.is_dir() and child.name.lower().startswith(ALIAS_PREFIX)
    )
    if stray:
        raise BlindingError(
            f"alias directories survive un-aliasing under {evaluations}: {', '.join(stray)}"
        )
