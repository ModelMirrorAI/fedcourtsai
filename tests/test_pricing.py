"""Per-run cost estimation from token counts."""

from datetime import date, datetime, tzinfo

import pytest

from fedcourtsai import pricing
from fedcourtsai.pricing import (
    CACHE_CREATION_MULTIPLIER,
    CACHE_READ_MULTIPLIER,
    DEFAULT_MODELS,
    EARLIER_RATES,
    MODEL_RATES,
    ModelRate,
    TokenCounts,
    estimate_cost_usd,
    rate_on,
)


def test_default_models_have_rates() -> None:
    # Every engine's default model must be priceable, or capture would fail.
    for model in DEFAULT_MODELS.values():
        assert model in MODEL_RATES


def test_gemini_default_model_and_rate() -> None:
    # The frontier tier is the like-for-like comparator against the other
    # engines' defaults, with its own cached-input rate rather than the
    # uniform multiplier.
    assert DEFAULT_MODELS["gemini"] == "gemini-4-carbon"
    assert MODEL_RATES["gemini-4-carbon"] == ModelRate(4.0, 20.0, cache_read_per_mtok=0.20)


@pytest.mark.parametrize("model", ["gemini-4-carbon", "gemini-4-argon"])
def test_gemini_4_rate_doubles_on_its_effective_date(model: str) -> None:
    # A run is billed at the rate in force the day it ran: the introductory
    # rate through 2026-11-30, double it in every bucket from 2026-12-01.
    introductory = ModelRate(2.0, 10.0, cache_read_per_mtok=0.10)
    assert rate_on(model, date(2026, 11, 12)) == introductory
    assert rate_on(model, date(2026, 11, 30)) == introductory
    assert rate_on(model, date(2026, 12, 1)) == MODEL_RATES[model]
    assert rate_on(model, date(2027, 6, 1)) == MODEL_RATES[model]

    counts = TokenCounts(
        input_tokens=1_000_000, output_tokens=1_000_000, cache_read_input_tokens=1_000_000
    )
    before = estimate_cost_usd(model, counts, on=date(2026, 11, 30))
    after = estimate_cost_usd(model, counts, on=date(2026, 12, 1))
    assert before == pytest.approx(12.10)
    assert after == pytest.approx(24.20)


def test_a_model_with_no_earlier_rate_prices_the_same_on_any_date() -> None:
    assert "claude-opus-4-8" not in EARLIER_RATES
    assert rate_on("claude-opus-4-8", date(2020, 1, 1)) == MODEL_RATES["claude-opus-4-8"]


def test_earlier_rates_name_priced_models_in_date_order() -> None:
    # rate_on returns the first entry the day precedes, so a model's entries
    # must ascend; an entry for a model MODEL_RATES lacks could never be read.
    for model, entries in EARLIER_RATES.items():
        assert model in MODEL_RATES
        days = [day for day, _ in entries]
        assert days == sorted(set(days))


def test_an_undated_estimate_prices_at_todays_rate(monkeypatch: pytest.MonkeyPatch) -> None:
    counts = TokenCounts(input_tokens=1_000_000)

    class _Clock(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> "_Clock":
            return cls(2026, 11, 30, 23, 59, tzinfo=tz)

    monkeypatch.setattr(pricing, "datetime", _Clock)
    assert estimate_cost_usd("gemini-4-carbon", counts) == pytest.approx(2.0)


def test_codex_default_model_and_rate() -> None:
    # The frontier tier, priced at four times gpt-6.1-sol in every bucket. The
    # point release it succeeds keeps the same published rate, and both rows
    # are asserted so a dropped one is not read as a duplicate removed.
    assert DEFAULT_MODELS["codex"] == "gpt-6.3-astra"
    assert MODEL_RATES["gpt-6.3-astra"] == ModelRate(8.0, 40.0, cache_read_per_mtok=0.40)
    assert MODEL_RATES["gpt-6.2-astra"] == ModelRate(8.0, 40.0, cache_read_per_mtok=0.40)


def test_superseded_production_models_stay_priceable() -> None:
    # record-usage exits non-zero on a model absent from MODEL_RATES, so a
    # re-recorded old cell (explicit --model) needs the superseded production
    # models to keep their entries.
    assert MODEL_RATES["gpt-6-astra"] == ModelRate(10.0, 50.0)
    assert MODEL_RATES["gpt-6.1-sol"] == ModelRate(2.0, 10.0, cache_read_per_mtok=0.10)
    assert MODEL_RATES["gemini-3.1-pro-preview"] == ModelRate(2.0, 12.0)
    assert MODEL_RATES["gemini-4-argon"] == ModelRate(4.0, 20.0, cache_read_per_mtok=0.20)
    assert "gpt-5.6-sol" in MODEL_RATES
    assert "gpt-5.5" in MODEL_RATES
    assert "gemini-3.5-flash" in MODEL_RATES


def test_cheaper_tiers_are_priceable_at_their_published_rates() -> None:
    # record-usage exits non-zero on a model absent from MODEL_RATES, so a cell
    # routed to a sub-frontier tier needs an entry or it drops off the ledger
    # entirely. The rates are asserted, not just the keys: the two Flash tiers
    # price identically, which is also what a duplicated line looks like.
    assert MODEL_RATES["claude-sonnet-4-6"] == ModelRate(3.0, 15.0)
    assert MODEL_RATES["claude-haiku-4-5"] == ModelRate(1.0, 5.0)
    assert MODEL_RATES["gpt-5.6-terra"] == ModelRate(2.0, 12.0)
    assert MODEL_RATES["gpt-5.6-luna"] == ModelRate(0.20, 1.20)
    assert MODEL_RATES["gemini-3.7-flash"] == ModelRate(0.75, 3.75)
    assert MODEL_RATES["gemini-3.6-flash"] == ModelRate(0.75, 3.75)


def test_claude_default_model_and_rate() -> None:
    # Predict/evaluate default to Fable 5.2. The superseded claude models stay
    # priceable so earlier ledger records still price; both earlier Fable rows
    # are asserted rather than one alone, since two identical rates are also
    # what a duplicated line looks like.
    assert DEFAULT_MODELS["claude-code"] == "claude-fable-5-2"
    assert MODEL_RATES["claude-fable-5-2"] == ModelRate(8.0, 40.0, cache_read_per_mtok=0.20)
    assert MODEL_RATES["claude-opus-5-5"] == ModelRate(4.0, 20.0, cache_read_per_mtok=0.20)
    assert MODEL_RATES["claude-fable-5-1"] == ModelRate(10.0, 50.0)
    assert MODEL_RATES["claude-fable-5"] == ModelRate(10.0, 50.0)
    assert "claude-opus-4-8" in MODEL_RATES


def test_plain_input_output_cost() -> None:
    # 1M input + 1M output on claude-opus-4-8 ($5 in / $25 out) = $30.
    counts = TokenCounts(input_tokens=1_000_000, output_tokens=1_000_000)
    assert estimate_cost_usd("claude-opus-4-8", counts) == pytest.approx(30.0)


def test_cache_buckets_apply_their_multipliers() -> None:
    counts = TokenCounts(cache_read_input_tokens=1_000_000, cache_creation_input_tokens=1_000_000)
    rate = MODEL_RATES["claude-opus-4-8"].input_per_mtok
    expected = rate * CACHE_READ_MULTIPLIER + rate * CACHE_CREATION_MULTIPLIER
    assert estimate_cost_usd("claude-opus-4-8", counts) == pytest.approx(expected)


def test_planning_assumption_lands_in_dollar_range() -> None:
    # ~200K input + 12K output — a typical cell's shape — lands near the ~$1-2 guess.
    counts = TokenCounts(input_tokens=200_000, output_tokens=12_000)
    cost = estimate_cost_usd("claude-opus-4-8", counts)
    assert 1.0 <= cost <= 2.0


def test_unknown_model_raises() -> None:
    with pytest.raises(KeyError):
        estimate_cost_usd("no-such-model", TokenCounts(input_tokens=10))


def test_total_tokens_sums_all_buckets() -> None:
    counts = TokenCounts(
        input_tokens=1,
        output_tokens=2,
        cache_read_input_tokens=4,
        cache_creation_input_tokens=8,
    )
    assert counts.total_tokens == 15


def test_a_model_cache_read_rate_overrides_the_multiplier() -> None:
    # 1M cache-read tokens on claude-opus-5-5 bill at its published $0.20, not
    # the multiplier's $0.40; a model without its own rate keeps the multiplier.
    reads = TokenCounts(cache_read_input_tokens=1_000_000)
    assert estimate_cost_usd("claude-opus-5-5", reads) == pytest.approx(0.20)
    assert estimate_cost_usd("claude-opus-4-8", reads) == pytest.approx(0.50)
