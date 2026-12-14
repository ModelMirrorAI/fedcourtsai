"""Model token rates and per-run cost estimation — the single place to keep prices.

The dominant cost in this project is agentic model usage, and the rates below
are the source for every USD figure the pipeline prints: the ``usage.json``
artifact records measured per-run tokens and applies them to turn a run into an
estimated cost, which ``fedcourts usage-summary`` rolls up. ``docs/budget.md``
sizes the program from those measurements rather than supplying them, so these
rates are the one knob a maintainer updates when prices move. A move is two
edits: the new rate in ``MODEL_RATES``, and the outgoing rate in
``EARLIER_RATES`` beside the date the new one takes effect, so a run dated
before it still prices at what it was billed.

Rates are USD per **one million** tokens, as each provider published them;
treat them as a snapshot and re-check each provider's published pricing before relying on a
figure. The same snapshot caveat covers the search-fee shape below.

Cost here is token-derived, so **hosted web search sits outside it**: all three
providers charge a per-search fee, billed per thousand searches, that no token
count carries. What the fee sits beside differs — Anthropic and OpenAI also bill
the retrieved results as input tokens, which the ledger does see, while Google
keeps retrieved search context out of the input-token count entirely, so on that
engine both halves are invisible here. Either way a searching cell's recorded
cost (``usage.json``, ``fedcourts usage-summary``) is a mild undercount.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Final

# Prompt-cache multipliers applied to the input rate. Cached *reads* bill at a
# deep discount; cache *creation* (writes) at a small premium. The numbers mirror
# the providers' published cache pricing and are close enough for a cost estimate.
CACHE_READ_MULTIPLIER: Final = 0.1
CACHE_CREATION_MULTIPLIER: Final = 1.25

_PER_MILLION: Final = 1_000_000


@dataclass(frozen=True)
class ModelRate:
    """On-demand USD rate per one million input / output tokens.

    ``cache_read_per_mtok`` is the model's published cache-read rate where it
    departs from ``CACHE_READ_MULTIPLIER`` times the input rate by enough to
    matter; ``None`` applies the multiplier.
    """

    input_per_mtok: float
    output_per_mtok: float
    cache_read_per_mtok: float | None = None


# Keyed by the model id the engine actually ran. The production models are
# claude-fable-5-2 (predict/evaluate), gpt-6.3-astra, and gemini-4-carbon (each
# engine's frontier tier, the like-for-like comparators), with gpt-6.2-astra
# for the AI-watchlist slice's codex actors, which pin it. The Carbon and Argon
# rows are the $4 / $20 rate in force from 2026-12-01; a run dated before it
# prices at the introductory rate ``EARLIER_RATES`` keeps. Carbon's row is
# its rate as reported at release, to be confirmed against a billed cell. The
# two Astra rows are the provider's published standard rate, which doubles
# for a request of more than 272,000 input tokens; the pinned Codex CLI gives
# both models a 272,000-token context window, so no cell request is expected
# to reach it, which a per-cell usage record cannot confirm.
# The
# table is deliberately wider than what the registries route: the cheaper tier of each
# engine is priced too — claude-sonnet-4-6 and claude-haiku-4-5, gpt-5.6-terra
# and gpt-5.6-luna, gemini-3.7-flash (the newest stable Flash) and the
# gemini-3.6-flash it succeeds — because those are the plausible routes for a
# task that does not need a frontier model, and record-usage refuses a model it
# cannot price rather than recording a zero. Both Flash rates are promotional;
# re-check them after 2026-12-31, when the promotion is scheduled to end.
# Superseded production models (claude-opus-5-5, claude-fable-5-1,
# claude-fable-5, claude-opus-4-8, gpt-6.1-sol, gpt-6-astra, gpt-5.6-sol,
# gpt-5.5,
# gemini-4-argon, gemini-3.1-pro-preview, gemini-3.5-flash) keep
# their rates for the same reason: a re-recorded old cell (record-usage with an
# explicit --model) must still price, and the committed ledger holds cells that
# ran on each of them.
#
# The claude-fable-5-1 and claude-fable-5 entries price identically, which is
# also what a duplicated line looks like: the point release did not move the
# published rate, and a test asserts both rows rather than the newer one alone.
MODEL_RATES: Final[dict[str, ModelRate]] = {
    # Both priced with their own cache-read rate: prompt-cache reads are the
    # largest share of a claude cell's input, and the multiplier would bill
    # them at four times (Fable 5.2) or twice (Opus 5.5) the published $0.20.
    "claude-fable-5-2": ModelRate(8.0, 40.0, cache_read_per_mtok=0.20),
    "claude-opus-5-5": ModelRate(4.0, 20.0, cache_read_per_mtok=0.20),
    "claude-fable-5-1": ModelRate(10.0, 50.0),
    "claude-fable-5": ModelRate(10.0, 50.0),
    "claude-opus-4-8": ModelRate(5.0, 25.0),
    "claude-sonnet-4-6": ModelRate(3.0, 15.0),
    # The case-summary lane's model (`config/tracking.yaml` `summaries.model`),
    # outside the prediction panel: the summarize command prices its plan and
    # each call's recorded usage from this row.
    "claude-sonnet-5": ModelRate(2.0, 10.0),
    "claude-haiku-4-5": ModelRate(1.0, 5.0),
    # These rows carry their own cached-input rate, a twentieth of input, where
    # the uniform multiplier would bill a tenth: cached reads are the largest
    # share of a codex cell's input.
    "gpt-6.3-astra": ModelRate(8.0, 40.0, cache_read_per_mtok=0.40),
    "gpt-6.2-astra": ModelRate(8.0, 40.0, cache_read_per_mtok=0.40),
    "gpt-6.1-sol": ModelRate(2.0, 10.0, cache_read_per_mtok=0.10),
    "gpt-6-astra": ModelRate(10.0, 50.0),
    "gpt-5.6-sol": ModelRate(5.0, 30.0),
    "gpt-5.6-terra": ModelRate(2.0, 12.0),
    "gpt-5.6-luna": ModelRate(0.20, 1.20),
    "gpt-5.5": ModelRate(5.0, 30.0),
    "gemini-4-carbon": ModelRate(4.0, 20.0, cache_read_per_mtok=0.20),
    "gemini-4-argon": ModelRate(4.0, 20.0, cache_read_per_mtok=0.20),
    "gemini-3.1-pro-preview": ModelRate(2.0, 12.0),
    "gemini-3.7-flash": ModelRate(0.75, 3.75),
    "gemini-3.6-flash": ModelRate(0.75, 3.75),
    "gemini-3.5-flash": ModelRate(1.5, 9.0),
}

# A published rate change takes effect on a date, and a run is billed at the
# rate in force the day it ran, so a model whose rate has moved keeps each
# earlier rate here beside the date its successor took effect: a run dated
# before that date prices at the earlier rate, any other at ``MODEL_RATES``.
# Dates are UTC, like run ids; the provider's own cutover hour is not
# published, so a run within hours of midnight on the date may be priced on
# the other side of it. A model's entries are in ascending date order.
_GEMINI_4_INTRODUCTORY: Final = ModelRate(2.0, 10.0, cache_read_per_mtok=0.10)
_GEMINI_4_INTRODUCTORY_ENDS: Final = date(2026, 12, 1)
EARLIER_RATES: Final[dict[str, tuple[tuple[date, ModelRate], ...]]] = {
    "gemini-4-carbon": ((_GEMINI_4_INTRODUCTORY_ENDS, _GEMINI_4_INTRODUCTORY),),
    "gemini-4-argon": ((_GEMINI_4_INTRODUCTORY_ENDS, _GEMINI_4_INTRODUCTORY),),
}

# The model each engine runs when a predictor/evaluator pins no explicit override
# (registry ``model: null``). These are the predict/evaluate defaults the matrix
# resolves into each cell (and record-usage falls back on); the superseded
# claude rates stay so earlier ledger records still price. The only
# registered overrides are the AI-watchlist slice's two codex actors, pinned
# to ``gpt-6.2-astra``, so for every other actor this map *is* what runs — and
# it is a process-digest input through ``process_version._resolved_model``, so
# moving a value here de-blesses that engine's actors and needs a re-bless in
# the same commit (``docs/process-version.md``).
DEFAULT_MODELS: Final[dict[str, str]] = {
    "claude-code": "claude-fable-5-2",
    "codex": "gpt-6.3-astra",
    "gemini": "gemini-4-carbon",
}


@dataclass(frozen=True)
class TokenCounts:
    """A run's token usage, split into the buckets that bill at different rates.

    ``input_tokens`` is fresh (uncached) input; ``cache_read_input_tokens`` is
    input served from the prompt cache (billed at ``CACHE_READ_MULTIPLIER``, or
    the model's own cache-read rate where ``ModelRate`` carries one); and
    ``cache_creation_input_tokens`` is input written to the cache (billed at
    ``CACHE_CREATION_MULTIPLIER``). Engines report these under different names and
    conventions; the parsers in ``fedcourtsai.usage`` normalize to this shape so
    cost estimation is engine-agnostic.
    """

    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return (
            self.input_tokens
            + self.output_tokens
            + self.cache_read_input_tokens
            + self.cache_creation_input_tokens
        )


def rate_on(model: str, day: date) -> ModelRate:
    """``model``'s rate in force on ``day`` (a UTC date).

    Raises ``KeyError`` if ``model`` has no entry in ``MODEL_RATES``.
    """
    current = MODEL_RATES[model]
    for superseded_on, earlier in EARLIER_RATES.get(model, ()):
        if day < superseded_on:
            return earlier
    return current


def estimate_cost_usd(model: str, counts: TokenCounts, *, on: date | None = None) -> float:
    """Estimated on-demand USD cost of ``counts`` at ``model``'s rate on the day ``on``.

    ``on`` is the UTC date the tokens were spent; left out, it is today's, which
    is right for a caller pricing a call it has just made or is about to make.
    Raises ``KeyError`` if ``model`` has no entry in ``MODEL_RATES`` — callers
    decide whether an unknown model is fatal or merely skips cost capture.
    """
    rate = rate_on(model, on if on is not None else datetime.now(UTC).date())
    cache_read = (
        rate.cache_read_per_mtok
        if rate.cache_read_per_mtok is not None
        else rate.input_per_mtok * CACHE_READ_MULTIPLIER
    )
    return (
        counts.input_tokens * rate.input_per_mtok
        + counts.cache_read_input_tokens * cache_read
        + counts.cache_creation_input_tokens * rate.input_per_mtok * CACHE_CREATION_MULTIPLIER
        + counts.output_tokens * rate.output_per_mtok
    ) / _PER_MILLION
