"""Aggregate disposition base-rates over the corpus (read-only, deterministic, offline).

The aggregate counterpart of :func:`fedcourtsai.corpus.retrieve_priors` — the per-case
precedent retrieval behind ``fedcourts query``. Instead of returning a handful of
individual priors, it rolls the *whole* matched set into base-rates: how the realized
dispositions split overall and per a chosen dimension (court, topic, judge, SCOTUS
Term year, disposition). A pure function of the corpus — no clock, no network, no
randomness — so the same corpus yields byte-identical output.

Exposed two ways, both read-only: ``fedcourts stats`` (a maintainer investigating the
corpus, or a predictor pulling base-rate context after a corpus pull) and the
``corpus-stats`` mode of the ``run-analytics`` workflow. It never writes the corpus,
``data/``, the corpus remote, or git.
"""

from __future__ import annotations

import math
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import date
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, Literal, NamedTuple, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field

from . import corpus, store
from .asking_party import (
    CROSS_PETITION_WINDOW_DAYS,
    AskingSides,
    asking_sides,
    caption_heads,
    outcome_lines,
)
from .config import StatpackConfig
from .corpus import CorpusRow, strip_docket_annotation
from .integrity import cell_clock, leakage_excluded
from .paths import CasePaths
from .pipeline import moments as moment_registry
from .pipeline.authorship_rates import authorship_section
from .pipeline.base_rates import (
    INTERIM_APPLICANT_CUT_MIN_RESOLVED,
    INTERIM_BASE_RATE_MIN_RESOLVED,
    INTERIM_LOOKBACK_TERMS,
    INTERIM_WINDOW_FROM_TERM,
    interim_applicant_cut_pool,
)
from .pipeline.caption import CAPTION_RULE_VERSION_V2, caption_rule
from .pipeline.cert_signals import DEFAULT_DISTRIBUTION_PARSE
from .pipeline.interim_signals import ApplicationKind, InterimReading, interim_reading_granted
from .pipeline.judgment import judgment_disturbed, judgment_rode_the_grant_order
from .pipeline.justice_priors import justice_votes_section
from .pipeline.outcome import granted_flag, is_machine_readable

# The reference set's per-label support floor, read here for a second job the docket
# pack states out loud: below it a published bucket's disposition split is reported as
# rows rather than as a rate. One number because the reason is one reason — under ten
# rows a single petition moves a ratio by tens of points — so moving it moves both.
from .pipeline.qp_topics import SUPPORT_FLOOR as _QP_REFERENCE_SUPPORT_FLOOR
from .pipeline.qp_topics import labels_path as qp_topic_labels_path
from .pipeline.salience import (
    SALIENCE_VERSION,
    registered_versions,
    salience_band,
    salience_bands,
    scorer,
)
from .process_version import (
    CURRENT_PROCESS_LABEL,
    frozen_process_record,
    window_label,
    window_of,
)
from .schedule import schedule_path
from .schemas import (
    GRANT_FAMILY_DISPOSITIONS,
    AnalyticsReport,
    AskingDeclineReason,
    BaseRateBucket,
    BigCaseBoard,
    BigCaseCoverage,
    BigCaseCurrentRead,
    BigCaseEvent,
    BigCaseOutcomeLine,
    BigCaseProvenance,
    BigCaseRead,
    BigCaseRow,
    BigCaseScheduled,
    Disposition,
    DispositionShare,
    DocketPack,
    DocketPackApplicationTopics,
    DocketPackPetitionDocketTopics,
    DocketPackQpTopics,
    DocketPackTerm,
    DocketPackTopicMix,
    FeeClass,
    GroupBy,
    InterimApplicantClass,
    InterimCapitalMarking,
    Judgment,
    Moment,
    Outcome,
    PredictableEvent,
    QpTopicApplicationLabels,
    QpTopicLabel,
    QpTopicLabels,
    QpTopicPetitionDocketLabels,
    QpTopicSupport,
    Schedule,
    Stage,
    StatPack,
    StatPackAuthorship,
    StatPackCoverage,
    StatPackInterim,
    StatPackInterimApplicantCut,
    StatPackInterimTerm,
    StatPackJusticeVotes,
    StatPackMerits,
    StatPackMeritsTerm,
    StatPackSection,
    StatPackTerm,
    StatPackTermClass,
    StatPackTermSegment,
    StatPackTermVersionSegments,
    TimingStats,
    TopicMixShare,
    TopicMixStage,
)
from .serialize import load_yaml, read_model
from .short_caption import AGENCY_ACRONYMS, MAX_ORGANISATION_WORDS, MAX_PERSON_WORDS, short_caption
from .store import LedgerPrediction
from .supremecourt import (
    IFP_SERIAL_BASE,
    docket_page_url,
    october_term_year,
    parse_scotus_docket_number,
    reserved_docket_number,
)
from .voids import is_voided

if TYPE_CHECKING:
    import sqlite3

# Bucket key stand-ins for rows that carry no value on the grouped dimension (a null
# topic, an unparseable Term, no panel), for the open cases in a disposition group,
# and for rows whose live-parsed signal columns were never populated (the cert-signal
# dimensions distinguish "no signal observed" from "never looked").
_NONE_KEY = "(none)"
_OPEN_KEY = "(open)"
_UNKNOWN_KEY = "(unknown)"

# Disposition labels that count as a cert grant for the grant-rate summaries — a
# GVR grants the petition, so it sums into the grant rate alongside a plain grant
# (both were a single "granted" bucket before the `gvr` label split them out).
# `granted-in-part` stays its own bucket, preserving the pre-`gvr` definition.
# The label form of `schemas.GRANT_FAMILY_DISPOSITIONS`, which is the one
# definition: the rendered tables print a grant count and a grant rate in
# adjacent columns, and a consumer that reconstructs the count from the rate
# subtracts on these terms — so two enumerations of "what counts as a grant"
# would diverge somewhere visible. It is deliberately *not*
# `pipeline.outcome.granted_flag`'s set, which owns the binary scoring target
# and admits `granted-in-part`. Sorted, so the constant is order-stable.
_GRANT_LABELS = tuple(sorted(d.value for d in GRANT_FAMILY_DISPOSITIONS))


def _grant_family_share(bucket: BaseRateBucket) -> float | None:
    """The pooled grant-family share of a bucket's resolved rows.

    The single definition behind every published ``est_grant*rate`` figure. The
    pooling is load-bearing: the ``gvr`` label is a forward convention, so the
    ``granted`` / ``gvr`` split reflects ingestion history between Terms
    (:data:`_GVR_SPLIT_CAVEAT`), and only the pooled family is comparable
    across them. ``None`` when nothing resolved — an all-denied bucket has a
    real 0% rate; a bucket with nothing resolved has no rate at all.
    """
    if not bucket.resolved:
        return None
    return sum(d.share for d in bucket.dispositions if d.disposition in _GRANT_LABELS)


class AnalyticsQuery(BaseModel):
    """Structured filter selecting the corpus rows an :class:`AnalyticsReport` aggregates.

    Reuses the ``fedcourts query`` vocabulary so the two share one mental model:
    ``court`` / ``topic`` / ``disposition`` match exactly, ``judges`` / ``citations``
    match on **overlap** (a row qualifies if it shares at least one value), and
    ``date_from`` / ``date_to`` bound ``date_filed`` inclusively. Unlike ``query`` the
    default keeps **open** cases, because their count is part of the base-rate picture
    (they are still excluded from each disposition's denominator); flip ``resolved_only``
    to drop them. ``group_by`` chooses the breakdown dimension — any dimension keyed
    off a corpus row; an artifact-keyed dimension is refused — or ``None`` for the
    overall base rate only.
    """

    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    court: str | None = None
    topic: str | None = None
    judges: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    disposition: Disposition | None = None
    date_from: date | None = Field(default=None, description="Keep rows filed on/after this date.")
    date_to: date | None = Field(default=None, description="Keep rows filed on/before this date.")
    term: int | None = Field(
        default=None,
        description="Keep SCOTUS rows whose docket number parses to this October-Term "
        "year. A Term is a SCOTUS concept, so non-SCOTUS rows (whose docket numbers "
        "can coincidentally parse, e.g. ca9 `22-15001`) never match a term filter.",
    )
    era: str | None = Field(
        default=None,
        description="Keep rows in one decade era, e.g. `1890s` "
        "(:func:`fedcourtsai.corpus.case_era`) — usable on exactly the historical "
        "rows whose docket numbers `term` cannot parse.",
    )
    cert_stage: bool = Field(
        default=False,
        description="Keep only modern Term-prefixed discretionary-cert SCOTUS "
        "dockets (:func:`fedcourtsai.corpus.is_modern_cert`), so the base rate "
        "reflects the population the cert model predicts rather than blending in "
        "historical merits-era labels.",
    )
    resolved_only: bool = Field(
        default=False,
        description="Drop unlabeled cases (default keeps them for the open count). "
        "Resolved here means disposition-LABELED — deliberately narrower than "
        "`query`'s resolved reading (which also counts a decision date), because "
        "the disposition denominators this command aggregates need labels.",
    )
    group_by: GroupBy | None = None


def _row_matches(row: CorpusRow, query: AnalyticsQuery) -> bool:
    """Whether ``row`` satisfies the query's Python-side filters.

    ``court`` and ``disposition`` are pushed into SQL by :func:`corpus.iter_rows`; the
    overlap filters (``judges`` / ``citations``), the exact ``topic``, the ``date_filed``
    range, the SCOTUS ``term``, and ``resolved_only`` are applied here over the
    narrowed candidate set. A row matches when no filter it is subject to misses.
    """
    filed = row.date_filed
    mismatches = (
        query.topic is not None and row.topic != query.topic,
        bool(query.judges) and not (set(query.judges) & set(row.judges)),
        bool(query.citations) and not (set(query.citations) & set(row.citations)),
        query.date_from is not None and (filed is None or filed < query.date_from),
        query.date_to is not None and (filed is None or filed > query.date_to),
        query.term is not None
        and (row.court != "scotus" or corpus.scotus_term_year(row.docket_number) != query.term),
        query.era is not None and corpus.case_era(row) != query.era,
        query.cert_stage and not corpus.is_modern_cert(row),
        query.resolved_only and row.disposition is None,
    )
    return not any(mismatches)


def _term_year_key(row: CorpusRow) -> str | None:
    year = corpus.scotus_term_year(row.docket_number)
    return str(year) if year is not None else None


def _relist_bucket_key(row: CorpusRow) -> str:
    """The relist bucket: 0 / 1 / 2 / 3+, or ``(unknown)`` before a live parse.

    Relists are ``distribution_count - 1`` floored at 0 (the first distribution
    is consideration, each further one a relist — an upper bound: a reschedule
    before first consideration also adds an entry). NULL means the proceedings
    were never live-parsed, which is a different fact from "never distributed".
    """
    if row.distribution_count is None:
        return _UNKNOWN_KEY
    relists = max(0, row.distribution_count - 1)
    return "3+" if relists >= 3 else str(relists)


def _cvsg_key(row: CorpusRow) -> str:
    """``cvsg`` / ``none`` / ``(unknown)`` — asserting "none" needs parse coverage.

    ``distribution_count`` is the live-signal family's parse-coverage sentinel:
    only a row whose proceedings were actually parsed can say the Court never
    called for the Solicitor General's views.
    """
    if row.cvsg_date is not None:
        return "cvsg"
    return "none" if row.distribution_count is not None else _UNKNOWN_KEY


def _capital_case_key(row: CorpusRow) -> str:
    """``capital`` / ``unmarked`` / ``(unknown)`` — the marking has one server.

    ``capital_case`` is latched at ingest from supremecourt.gov's own
    ``bCapitalCase`` payload field OR-ed with the ``*** CAPITAL CASE ***``
    annotation the same channel appends to the docket number (either alone
    under-reports), and no other channel serves either reading. So
    ``last_live_polled`` — :func:`corpus.is_live_slice`'s marker — is the
    column's coverage sentinel.

    The rule is deliberately asymmetric, because the two answers need different
    evidence. ``True`` is a positive observation and stands on its own: the
    column max-latches, so only a writer that saw the signal can have raised it,
    and a raised flag buckets ``capital`` whether or not this row also carries a
    poll stamp. The **negative** is what needs coverage — a row no live poll
    stamped reads ``False`` for want of a writer, so bucketing it as unmarked
    would read a coverage gap as an absence of capital cases; it joins
    ``(unknown)`` instead.

    ``unmarked`` is the honest label for that negative even inside the slice:
    the stamp records an attempted poll rather than an ingested payload, and
    ``False`` means no channel that wrote the row read either signal — silence
    rather than a denial. Contamination therefore runs one way, into
    ``unmarked``, which can only shrink an observed gap between the buckets.
    """
    if row.capital_case:
        return "capital"
    return "unmarked" if row.last_live_polled is not None else _UNKNOWN_KEY


def _cert_amicus_key(row: CorpusRow) -> str:
    """The cert-stage amicus bucket: 0 / 1 / 2+, or ``(unknown)`` before a parse.

    Read off ``cert_amicus_briefs``, the count at the petition's disposition
    (:func:`fedcourtsai.pipeline.cert_amicus.cert_amicus_briefs`). NULL means the
    live channel has not read the docket since the column existed, which is a
    different fact from "no amicus brief".

    Two buckets above zero rather than the relist cut's three, because the
    count is concentrated: most paid petitions draw none, and the petitions that
    draw several are few enough that splitting them further leaves cells whose
    rates are noise. ``2+`` is where coordinated amicus support starts, which
    is the signal the cut is for.
    """
    count = row.cert_amicus_briefs
    if count is None:
        return _UNKNOWN_KEY
    return "2+" if count >= 2 else str(count)


def _fee_class(row: CorpusRow) -> FeeClass | None:
    """The docket serial's numbering stream, or ``None`` off the modern-cert form.

    Strips a display annotation before parsing, so an annotated stored number
    lands in its real fee class rather than in the off-form ``None`` bucket.
    """
    if row.court != "scotus":
        return None
    parsed = parse_scotus_docket_number(strip_docket_annotation(row.docket_number))
    if parsed is None:
        return None
    return FeeClass.ifp if parsed[1] >= IFP_SERIAL_BASE else FeeClass.paid


def _fee_class_key(row: CorpusRow) -> str | None:
    fee = _fee_class(row)
    return fee.value if fee is not None else None


def _is_scored_segment_row(row: CorpusRow) -> bool:
    """True for the population the salience scorer scores: paid modern-cert petitions.

    The salience gate excludes IFP petitions at Tier 0 (a merits grant readmits
    only the docket's merits events), so the scored and cert-predicted segment
    is paid-only; the segment base rate must be conditioned on
    the same population it will anchor. ``is_modern_cert`` already implies a
    Term-prefixed SCOTUS docket, and the paid fee class narrows it to the scored set.
    """
    return corpus.is_modern_cert(row) and _fee_class(row) == FeeClass.paid


def _salience_band_key(row: CorpusRow) -> str:
    """The row's band under the active scorer (the pack-wide segment section key)."""
    return salience_band(row)


# Single-valued dimension -> its (possibly absent) key on a row. Judge is the one
# multi-valued dimension, handled apart in `_bucket_keys`. Rows without a value
# share the `(none)` bucket — for `originating_court` that visibility matters
# doubly, since only the REST and live channels populate the linkage (bulk rows
# never carry it); open cases under `disposition` share `(open)` rather than
# scattering. The cert-signal dimensions emit `(unknown)` themselves, so a
# coverage gap never masquerades as a value.
_KEY_FNS: dict[GroupBy, Callable[[CorpusRow], str | None]] = {
    GroupBy.court: lambda row: row.court,
    GroupBy.topic: lambda row: row.topic,
    GroupBy.term_year: _term_year_key,
    GroupBy.era: corpus.case_era,
    GroupBy.originating_court: lambda row: row.originating_court,
    GroupBy.disposition: lambda row: row.disposition,
    GroupBy.relist_bucket: _relist_bucket_key,
    GroupBy.cvsg: _cvsg_key,
    GroupBy.fee_class: _fee_class_key,
    GroupBy.capital_case: _capital_case_key,
    GroupBy.salience_band: _salience_band_key,
}


# The dimensions a key can be read off a corpus row for, so `fedcourts stats`
# offers exactly the cuts it can compute. `judge` joins them by hand because it is
# multi-valued and handled apart. A dimension whose keys come from an artifact
# rather than a row — `qp_topic` — is a section dimension only, and advertising it
# here would offer a `--group-by` the aggregation cannot serve.
STATS_DIMENSIONS: Final[tuple[GroupBy, ...]] = tuple(
    dimension for dimension in GroupBy if dimension is GroupBy.judge or dimension in _KEY_FNS
)


def _bucket_keys(row: CorpusRow, group_by: GroupBy) -> list[str]:
    """The bucket key(s) ``row`` contributes to for the grouped dimension.

    Single-valued for every dimension except ``judge``, where a row joins one bucket
    per panel member (so grouped case counts can exceed the ungrouped total).
    """
    if group_by == GroupBy.judge:
        return list(row.judges) or [_NONE_KEY]
    key = _KEY_FNS[GroupBy(group_by)](row)
    if key is None:
        return [_OPEN_KEY] if group_by == GroupBy.disposition else [_NONE_KEY]
    return [key]


def _bucket_from_counts(key: str, cases: int, labels: Counter[str]) -> BaseRateBucket:
    """Roll accumulated per-label counts into a bucket's counts and base-rates."""
    resolved = sum(labels.values())
    dispositions = [
        DispositionShare(disposition=Disposition(label), count=n, share=n / resolved)
        for label, n in labels.items()
    ]
    # Most common first; ties broken by the disposition label for a total, stable order.
    dispositions.sort(key=lambda d: (-d.count, d.disposition))
    return BaseRateBucket(
        key=key,
        cases=cases,
        resolved=resolved,
        open=cases - resolved,
        dispositions=dispositions,
    )


def _build_bucket(key: str, rows: list[CorpusRow]) -> BaseRateBucket:
    """Roll a slice of rows into its case/resolved/open counts and disposition base-rates."""
    # CorpusRow uses `use_enum_values`, so `row.disposition` is already the string
    # label (or None) at runtime; `str()` only narrows the static type to match.
    labels = Counter(str(row.disposition) for row in rows if row.disposition is not None)
    return _bucket_from_counts(key, len(rows), labels)


def _nearest_rank(sorted_days: list[int], quantile: float) -> float:
    """The nearest-rank percentile of a non-empty ascending list — deterministic.

    ``rank = ceil(quantile x n)``, with a ``round()`` guard against float artifacts
    (0.9 x 10 evaluates to 9.000000000000002; its ceiling must be rank 9, not 10).
    """
    rank = max(1, math.ceil(round(quantile * len(sorted_days), 9)))
    return float(sorted_days[min(rank, len(sorted_days)) - 1])


def _decision_days(row: CorpusRow) -> int | None:
    """Days filed→decided for a resolved row with a usable date pair, else ``None``.

    Rows missing either date — or with a decision before the filing (a data glitch)
    — are excluded rather than guessed.
    """
    if row.disposition is None or row.date_filed is None or row.date_decided is None:
        return None
    days = (row.date_decided - row.date_filed).days
    return days if days >= 0 else None


def _cert_days(row: CorpusRow) -> int | None:
    """Days filed→cert-stage resolution, keyed on :func:`corpus.resolution_date`.

    The per-Term timing key: a granted petition's ``date_decided`` is the merits
    termination months after the grant, so docket-termination timing
    (:func:`_decision_days`) answers a different question on the grant side and
    overstates how long the *petition* took. On the denial side the two dates
    name one moment — the order refusing the writ ends the docket — and reading
    :func:`corpus.resolution_date` keeps one rule across both sides rather than
    a per-disposition special case.
    """
    resolved_on = corpus.resolution_date(row)
    if row.disposition is None or row.date_filed is None or resolved_on is None:
        return None
    days = (resolved_on - row.date_filed).days
    return days if days >= 0 else None


def _timing_from_days(day_values: list[int]) -> TimingStats:
    """Roll accumulated filing→decision day counts into :class:`TimingStats`."""
    days = sorted(day_values)
    if not days:
        return TimingStats()
    return TimingStats(
        cases=len(days),
        mean_days=round(sum(days) / len(days), 1),
        median_days=_nearest_rank(days, 0.5),
        p90_days=_nearest_rank(days, 0.9),
    )


def _require_servable_dimension(query: AnalyticsQuery) -> None:
    """Refuse a ``group_by`` the aggregation cannot serve, by name.

    The CLI offers only servable cuts, but this contract belongs to the
    aggregation itself: a section dimension's keys come from an artifact, not a
    corpus row, or from a column withheld from this surface, so grouping by one
    has no key function here. Checked before the
    absent-corpus grace too — that grace covers a missing corpus, never a
    caller-supplied bad dimension.
    """
    if query.group_by is None:
        return
    dimension = GroupBy(query.group_by)
    if dimension not in STATS_DIMENSIONS:
        choices = ", ".join(g.value for g in STATS_DIMENSIONS)
        raise ValueError(
            f"cannot group by {dimension.value!r}: it is a section-only dimension "
            "(its keys come from an artifact, not a corpus row, or from a column "
            f"withheld from this surface); choose one of: {choices}"
        )


def compute_report(conn: sqlite3.Connection, query: AnalyticsQuery) -> AnalyticsReport:
    """Aggregate the corpus rows matching ``query`` into an :class:`AnalyticsReport`.

    One pass over the (court/disposition-narrowed) candidate rows applies the remaining
    filters, tallies the overall base rate, and — when ``group_by`` is set — the per-group
    breakdown. Buckets sort by case count descending, then key, so the output is
    deterministic under ties.
    """
    _require_servable_dimension(query)
    disposition = Disposition(query.disposition) if query.disposition else None
    matched = [
        row
        for row in corpus.iter_rows(conn, court=query.court, disposition=disposition)
        if _row_matches(row, query)
    ]

    buckets: list[BaseRateBucket] = []
    if query.group_by is not None:
        grouped: dict[str, list[CorpusRow]] = defaultdict(list)
        for row in matched:
            for key in _bucket_keys(row, GroupBy(query.group_by)):
                grouped[key].append(row)
        buckets = [_build_bucket(key, rows) for key, rows in grouped.items()]
        buckets.sort(key=lambda b: (-b.cases, b.key))

    return AnalyticsReport(
        skipped=False,
        group_by=query.group_by,
        total=_build_bucket("", matched),
        buckets=buckets,
    )


def run_analytics(*, corpus_db_path: Path, query: AnalyticsQuery) -> AnalyticsReport:
    """Compute base-rates from the packed corpus, or a skipped report if it is absent.

    Graceful before a corpus pull (mirrors :func:`fedcourtsai.validate.run_scope_audit`):
    a missing corpus yields ``skipped=True`` with an empty total rather than an error.
    A bad dimension is refused *before* that grace — the same query must not raise
    post-pull and pass silently pre-pull.
    """
    _require_servable_dimension(query)
    if not corpus_db_path.exists():
        return AnalyticsReport(skipped=True, group_by=query.group_by)
    with corpus.connect_local_read(corpus_db_path) as conn:
        return compute_report(conn, query)


# A key override for the reader-facing by-originating-court section: the tracked
# circuit id when the linkage resolved, else the raw `LowerCourt` name the live
# channel kept — so state courts appear by name instead of vanishing into `(none)`.
def _originating_court_or_name(row: CorpusRow) -> str | None:
    return row.originating_court or row.originating_court_name


@dataclass(frozen=True)
class _SectionSpec:
    """One curated statpack breakdown: its filters, population, and dimension.

    ``live_slice`` restricts the section to rows the supremecourt.gov channel
    wrote (:func:`corpus.is_live_slice`) — the predictor-facing populations,
    whose dispositions come from parsed proceedings rather than the frozen bulk
    import. ``weighted`` is the published section flag, kept by name: every
    section counts each row once whatever the flag says, and no rendered text
    reads it. ``key_fn``
    overrides the dimension's stock key function where a section wants richer
    keys under the same ``group_by``. ``row_filter`` narrows the population
    beyond the court/live/cert flags (the salience-band section restricts to the
    paid scored segment) — a row failing it joins no bucket. ``population``
    narrows the section's *scope* instead: a row failing it is not counted in
    ``scoped`` either, so a section whose population is not one of the
    court/live/cert flags (the application frame) still states its coverage
    against its own denominator.
    """

    title: str
    court: str | None
    cert_stage: bool
    live_slice: bool
    weighted: bool
    group_by: GroupBy
    key_fn: Callable[[CorpusRow], str | None] | None = None
    row_filter: Callable[[CorpusRow], bool] | None = None
    scope_note: str | None = None
    population: Callable[[CorpusRow], bool] | None = None


# The curated breakdowns, named individually so the two published artifacts
# compose their own tuple from one definition apiece: a cut computed for both
# is the *same* spec, not a copy that can drift.
_BY_COURT = _SectionSpec("Cases by court", None, False, False, False, GroupBy.court)
_SCOTUS_BY_ERA = _SectionSpec("SCOTUS cases by era", "scotus", False, False, False, GroupBy.era)
# The same two cuts for the court-facing pack, carrying the `weighted` section
# flag. The counts are the same row counts the statpack's specs produce: every
# stored row stands for one petition, so the flag changes the published field
# and nothing else.
_BY_COURT_WEIGHTED = replace(_BY_COURT, weighted=True)
_SCOTUS_BY_ERA_WEIGHTED = replace(_SCOTUS_BY_ERA, weighted=True)
# The calibration anchor the predict prompts point at (and ops reads by its
# cert_stage + disposition shape): modern Term-prefixed discretionary-cert
# dockets, live slice, each row counted once — the trustworthy grant/deny split.
_CERT_BY_DISPOSITION = _SectionSpec(
    "Modern discretionary-cert petitions by disposition",
    "scotus",
    True,
    True,
    True,
    GroupBy.disposition,
)
_CERT_BY_CIRCUIT = _SectionSpec(
    "Modern cert petitions by originating circuit",
    "scotus",
    True,
    True,
    True,
    GroupBy.originating_court,
)
# The relist cuts name the distribution parse in their scope note because a
# parse change moves which entries count as a relist while the tier labels
# stay the same words — a reader diffing two packs would otherwise see the
# tiers move with no stated cause.
_RELIST_PARSE_NOTE = (
    "Relists are read off the stored distribution count, which holds the "
    f"`{DEFAULT_DISTRIBUTION_PARSE}` reading; a parse change moves which "
    "entries count as a relist, not the tier labels, so the parse travels "
    "with the numbers. The count is an upper bound on true relists under "
    "either reading — a reschedule before first consideration also adds a "
    "distribution entry."
)
_CERT_BY_RELIST = _SectionSpec(
    "Cert petitions by relist count",
    "scotus",
    True,
    True,
    True,
    GroupBy.relist_bucket,
    scope_note=_RELIST_PARSE_NOTE,
)
_CERT_BY_CVSG = _SectionSpec(
    "Cert petitions by CVSG status", "scotus", True, True, True, GroupBy.cvsg
)
# The segment base rate the salience program turns on: the paid scored segment
# split by the active salience band. Pack-wide (blended across Terms) for the human board;
# the leakage-safe per-Term counterpart is `StatPackTerm.segments`.
# The same two cuts over the **paid scored segment** — the population the salience
# gate actually predicts on. The pooled versions above include IFP petitions,
# which relist far less often and have never drawn a CVSG in this corpus, so their
# levels sit below what a selected petition faces. A court-facing artifact wants
# the pooled view; a predict cell needs its own.
_CERT_BY_RELIST_PAID = _SectionSpec(
    "Cert petitions by relist count (paid scored segment)",
    "scotus",
    True,
    True,
    True,
    GroupBy.relist_bucket,
    row_filter=_is_scored_segment_row,
    scope_note=_RELIST_PARSE_NOTE,
)
_CERT_BY_CVSG_PAID = _SectionSpec(
    "Cert petitions by CVSG status (paid scored segment)",
    "scotus",
    True,
    True,
    True,
    GroupBy.cvsg,
    row_filter=_is_scored_segment_row,
)
# The amicus cut states its timing because the count is only a cert signal under
# a cut: a granted case draws its merits amici after the grant, and counting
# them would read the outcome into the bucket.
_CERT_AMICUS_NOTE = (
    "Amicus briefs are counted at the petition's disposition — every docket "
    "entry before the first disposition entry, the same where-it-ended timing "
    "the relist cut reads off its stored count — so a granted case's merits "
    "amici are not counted. The per-entry reading is the interim amicus "
    "count's: each entry naming amicus or amici curiae, plus each distinct lead "
    "filer docketed as submitted and not yet accepted, less the Court's orders "
    "on amicus motions, so a brief filed by motion counts once. It is a stakes "
    "proxy, not a census of briefs: a multi-filer brief counts once, a paper "
    "reciting the phrase (a consent to amicus filings, a certificate of service "
    "on a brief) counts beside the briefs, and the Solicitor "
    "General's invited brief counts, so a CVSG petition whose invited brief "
    "is on the record sits at 1 or above by construction. `(unknown)` is a "
    "row the live poll has not read since the count was stored. The split is "
    "a marginal one — it describes the populations, not what the count adds "
    "over the relist and CVSG cuts."
)
# The column fills as the live poll re-reads a docket, and the poll skips
# resolved rows, so the resolved history is filled by `run-repair`'s
# `cert-amicus-rederive` pass (`fedcourts rederive-cert-amicus-briefs`); before
# that pass has applied, this section is almost all `(unknown)`.
# `cert_amicus_section` builds it on its own for a reader outside the statpack.
_CERT_BY_AMICUS_PAID = _SectionSpec(
    "Cert petitions by amicus-brief count (paid scored segment)",
    "scotus",
    True,
    True,
    True,
    GroupBy.cert_amicus,
    key_fn=_cert_amicus_key,
    row_filter=_is_scored_segment_row,
    scope_note=_CERT_AMICUS_NOTE,
)
# The capital cuts name their coverage sentinel for the same reason the relist
# cuts name their parse: `unmarked` is a negative only one channel can assert,
# so a reader taking a rate off this cut has to know what the bucket means
# before the numbers mean anything.
_CAPITAL_MARKING_NOTE = (
    "The capital flag is latched from supremecourt.gov's own `bCapitalCase` "
    "payload field, OR-ed with the `*** CAPITAL CASE ***` annotation the same "
    "channel appends to the docket number — either alone under-reports, and no "
    "other channel serves either reading. So `last_live_polled` is the column's "
    "coverage sentinel: a row no live poll stamped buckets as `(unknown)` "
    "rather than as unmarked, and none appear here because this section is "
    "already scoped to the live slice, which is that stamp. Inside the slice "
    "the stamp records an attempted poll rather than an ingested payload, so "
    "`unmarked` means no channel that wrote the row read either signal — "
    "silence, not a denial. Read it as an upper bound: contamination runs one "
    "way, into `unmarked`, so it can only shrink the gap between these buckets, "
    "never widen it. The split is a marginal one — it describes what the two "
    "populations are, not what the marking adds over the cuts beside it."
)
# The composition cut behind the capital re-partition: the marked petitions are
# not a random slice of the paid scored segment, so its pooled rate and theirs
# are different numbers, and a reader anchoring on the pooled one should know
# by how much. Pack-wide, like the band board beside it, so the difference is
# recomputed with every pack rather than quoted from a one-off query.
_CERT_BY_CAPITAL_PAID = _SectionSpec(
    "Cert petitions by capital-case marking (paid scored segment)",
    "scotus",
    True,
    True,
    True,
    GroupBy.capital_case,
    row_filter=_is_scored_segment_row,
    scope_note=_CAPITAL_MARKING_NOTE,
)
# The pooled counterpart for the court-facing artifact, where describing the
# whole cert docket — IFP petitions included — is the point.
_CERT_BY_CAPITAL = _SectionSpec(
    "Cert petitions by capital-case marking",
    "scotus",
    True,
    True,
    True,
    GroupBy.capital_case,
    scope_note=_CAPITAL_MARKING_NOTE,
)
_CERT_BY_SALIENCE_BAND = _SectionSpec(
    "Cert petitions by salience band",
    "scotus",
    True,
    True,
    True,
    GroupBy.salience_band,
    row_filter=_is_scored_segment_row,
)
_PETITIONS_BY_ORIGINATING_COURT = _SectionSpec(
    "Petitions by originating court (incl. state courts)",
    "scotus",
    True,
    True,
    False,
    GroupBy.originating_court,
    key_fn=_originating_court_or_name,
)
# The same reader cut for the court-facing artifact, carrying the `weighted`
# section flag. The counts are the same row counts as the spec above, and the
# render is the same too. This is the only cut in
# which a state court appears.
_PETITIONS_BY_ORIGINATING_COURT_WEIGHTED = _SectionSpec(
    "Petitions by originating court (incl. state courts)",
    "scotus",
    True,
    True,
    True,
    GroupBy.originating_court,
    key_fn=_originating_court_or_name,
)
# Paid petitions number from 1 and IFP petitions from 5001, so the fee class is
# exact from the docket number — the coarsest cut in the cert docket, and one a
# reader of the court-facing artifact expects beside the circuit and relist cuts.
_CERT_BY_FEE_CLASS = _SectionSpec(
    "Cert petitions by fee class (paid vs IFP)",
    "scotus",
    True,
    True,
    True,
    GroupBy.fee_class,
)

# The breakdowns the statpack publishes. Two populations, deliberately side by
# side: the full-corpus overview (court composition, era spread — includes the
# frozen bulk import, labeled so in the render) for human context, and the
# live-slice cert cuts the predict/evaluate prompts anchor on. The per-Term
# detail is not a section — it is the richer `terms` array, built in
# `build_statpack`.
_STATPACK_SECTIONS: tuple[_SectionSpec, ...] = (
    _BY_COURT,
    _SCOTUS_BY_ERA,
    _CERT_BY_DISPOSITION,
    _CERT_BY_CIRCUIT,
    _CERT_BY_RELIST_PAID,
    _CERT_BY_CVSG_PAID,
    _CERT_BY_AMICUS_PAID,
    _CERT_BY_CAPITAL_PAID,
    _CERT_BY_SALIENCE_BAND,
    _PETITIONS_BY_ORIGINATING_COURT,
)

# The breakdowns the court-facing docket pack publishes: the same docket
# composition cuts, plus the fee-class split, minus the salience band — a band
# is a statement about which petitions this project predicts, which is exactly
# the kind of claim that artifact excludes. Every cert cut here carries the
# `weighted` flag; each published rate is over rows, every row counted once.
_DOCKET_SECTIONS: tuple[_SectionSpec, ...] = (
    _BY_COURT_WEIGHTED,
    _SCOTUS_BY_ERA_WEIGHTED,
    _CERT_BY_DISPOSITION,
    _CERT_BY_CIRCUIT,
    _CERT_BY_RELIST,
    _CERT_BY_CVSG,
    _CERT_BY_CAPITAL,
    _PETITIONS_BY_ORIGINATING_COURT_WEIGHTED,
    _CERT_BY_FEE_CLASS,
)

# The question-presented topic cut, which is not a module constant because its
# buckets come from a labeler's artifact rather than a corpus column: the spec
# closes over that run's label map, so it can only be built once the map is read.
# It rides beside the cert cuts above under the same scope and the same
# section flags, narrowed to the labeled rows — an unlabeled petition is out of the
# cut's population, not a `(none)` topic, because no one asked what it is about.
_QP_TOPIC_TITLE = "Cert petitions by question-presented topic (`qp-topic-v0`)"


def _qp_topic_spec(labels: QpTopicLabels) -> _SectionSpec:
    """The QP-topic section spec for one labeler run's artifact.

    Buckets on the **primary** label alone: ``docs/qp-topic.md`` holds secondary
    labels and the vehicle flag out of every published cut while the reference set
    leaves them unmeasured, and primaries-only is also what keeps a distribution
    from summing past 100%. ``unclassifiable`` is a label like any other here — it
    absorbs the extractor's edge failures, so dropping it would quietly inflate
    every other share.
    """
    primaries = {entry.case_id: entry.label for entry in labels.entries}
    return _SectionSpec(
        _QP_TOPIC_TITLE,
        "scotus",
        True,
        True,
        True,
        GroupBy.qp_topic,
        key_fn=lambda row: primaries.get(row.case_id),
        row_filter=lambda row: row.case_id in primaries,
    )


def _qp_topic_reference_spec(labels: QpTopicLabels) -> _SectionSpec:
    """The topic cut narrowed to the rows published from the hand reference set.

    Never rendered as a section: what is read off it is ``kept`` — how many
    reference-sourced rows the topic section itself matched, which the scope
    note's over-representation bound divides by — and its per-label buckets,
    which give each published bucket its reference share. Counted in the same
    streamed pass as the cut it describes, because the counts have to be over the
    same rows: an artifact-level reference tally would count a different
    population than the one the published table sums.

    Buckets on the same primary label as the cut, so a bucket's reference share
    is a share of the rows that bucket published. That share is not uniform —
    the reference set holds every QP-bearing grant it could reach, so the
    grant-heavy topics are the ones it inflates most — which is why one pooled
    factor cannot de-bias a row and each bucket carries its own count.
    """
    members = {entry.case_id for entry in labels.entries if entry.source == "reference"}
    primaries = {entry.case_id: entry.label for entry in labels.entries}
    return _SectionSpec(
        _QP_TOPIC_TITLE,
        "scotus",
        True,
        True,
        True,
        GroupBy.qp_topic,
        key_fn=lambda row: primaries.get(row.case_id),
        row_filter=lambda row: row.case_id in members,
    )


_APPLICATION_TOPIC_TITLE = "Emergency applications by topic (`qp-topic-v1`)"


def _in_application_frame(row: CorpusRow) -> bool:
    """Whether ``row`` is in the application labeling frame's population.

    An application-form docket that is not an extension: the population
    ``qp-corpus --frame applications`` cuts its batches from
    (``fedcourtsai.pipeline.application_topics.application_frame``), so the
    section's ``scoped`` count is the frame's own denominator rather than every
    live-slice row. The frame's docket-number de-duplication is left out — it
    drops a few dozen twin rows, and a twin carries no label of its own to join.
    """
    return (
        corpus.is_scotus_application_form(row.docket_number)
        and row.application_kind != ApplicationKind.extension.value
    )


def _application_topic_specs(
    labels: QpTopicApplicationLabels,
) -> tuple[_SectionSpec, _SectionSpec, _SectionSpec]:
    """The application topic cut and two counters over the rows it matched.

    Live slice, SCOTUS, flagged ``weighted`` like every section in the pack, over the
    application frame, bucketed on the primary ``qp-topic-v1`` label. The second
    spec counts the reference-sourced rows the cut matched, per bucket, as the
    petition pair's does; the third the docket-only ones, so the scope note's
    docket-only count is over the same matched rows as its labeled count.
    """
    primaries = {entry.case_id: entry.label for entry in labels.entries}
    members = {entry.case_id for entry in labels.entries if entry.source == "reference"}
    docket_only = {entry.case_id for entry in labels.entries if entry.input_kind == "docket-only"}
    cut = _SectionSpec(
        _APPLICATION_TOPIC_TITLE,
        "scotus",
        False,
        True,
        True,
        GroupBy.qp_topic,
        key_fn=lambda row: primaries.get(row.case_id),
        row_filter=lambda row: row.case_id in primaries,
        population=_in_application_frame,
    )
    return (
        cut,
        replace(cut, row_filter=lambda row: row.case_id in members),
        replace(cut, row_filter=lambda row: row.case_id in docket_only),
    )


_PETITION_DOCKET_TOPIC_TITLE = (
    "Cert petitions with no stored questions by topic, read from the docket (`qp-topic-v2`)"
)


def _petition_docket_topic_specs(
    labels: QpTopicPetitionDocketLabels, question_labeled: frozenset[str]
) -> tuple[_SectionSpec, _SectionSpec]:
    """The docket-read petition topic cut and its reference-row counter.

    The questions cut's scope and flags, over the petitions the docket-read
    labels artifact labels, bucketed on the primary ``qp-topic-v2`` label.
    ``question_labeled`` is every case the published questions cut labels: a
    petition in both files is counted there, under the label read from its
    questions, and joins no bucket here, so no petition is in two topic cuts.
    The second spec counts the reference-sourced rows the cut matched, per
    bucket, as the other frames' counters do.
    """
    primaries = {
        entry.case_id: entry.label
        for entry in labels.entries
        if entry.case_id not in question_labeled
    }
    members = {
        entry.case_id
        for entry in labels.entries
        if entry.source == "reference" and entry.case_id in primaries
    }
    cut = _SectionSpec(
        _PETITION_DOCKET_TOPIC_TITLE,
        "scotus",
        True,
        True,
        True,
        GroupBy.qp_topic,
        key_fn=lambda row: primaries.get(row.case_id),
        row_filter=lambda row: row.case_id in primaries,
    )
    return cut, replace(cut, row_filter=lambda row: row.case_id in members)


class _QpFrame(NamedTuple):
    """One labeling batch's own count of the frame it was cut from, and what it held.

    The QP-bearing frame is the population a labeling batch is drawn from, and it
    is the denominator the labeled share of the frame needs. Nothing the docket
    pack reads can derive it — the section's own ``scoped`` count is every
    in-scope row, QP-bearing or not — so it travels in the labels artifact's
    per-batch ledger, put there by the extract job that measured it
    (``docs/qp-topic.md``).

    Every field is the **artifact's**, at the newest batch's corpus vintage:
    ``rows`` as that batch's extract counted the frame, and ``labeled`` /
    ``reference`` as the accrued artifact stood once that batch landed. They are
    read together and never mixed with the section's own counts inside one
    figure, because the pack's scan is a later blob: pairing the two would divide
    across vintages, which is the arithmetic the bound was published to avoid.

    ``reference`` is every reference-sourced row in the artifact, taken as the
    part of ``rows`` that rides in with certainty. The two agree while the frame
    holds every reference member the artifact publishes, which is how the batch
    is cut; a member that later leaves the frame is still subtracted, which
    shrinks the drawn pool and so understates the factor — the same direction the
    published figure already declares itself a floor in.
    """

    batch: int
    rows: int
    labeled: int
    reference: int


def _qp_frame(
    labels: QpTopicLabels | QpTopicApplicationLabels | QpTopicPetitionDocketLabels,
) -> _QpFrame | None:
    """The newest batch's frame measurement, or ``None`` where it cannot be used.

    ``None`` on three states, each of which leaves the scope note on its bound:
    a newest batch whose ledger entry carries no frame, a frame that does not
    contain the rows the artifact
    publishes, and an artifact whose rows are all reference members. The last two
    are arithmetic the file should never hold — the schema refuses a frame under
    the batch it measured — but this reads an external file, and a share over a
    denominator that cannot be right is worse than the bound it would replace.
    """
    newest = labels.batches[-1] if labels.batches else None
    if newest is None or newest.frame_rows is None:
        return None
    reference = sum(1 for entry in labels.entries if entry.source == "reference")
    if newest.frame_rows < labels.cases or labels.cases - reference <= 0:
        return None
    return _QpFrame(
        batch=newest.batch,
        rows=newest.frame_rows,
        labeled=labels.cases,
        reference=reference,
    )


def _qp_topic_scope_note(
    rows: _SectionRows, reference_rows: int, frame: _QpFrame | None = None
) -> str:
    """The coverage caveat ``docs/qp-topic.md`` requires beside every published share.

    Carried as a field on the section rather than as prose the renderer emits, so
    the caveat survives a section lifted out of the JSON, and carried with real
    numbers rather than as a standing sentence.

    The mandated string leads and stays contiguous, so it is quotable whole. Its
    two counts are labeled rows over the section's whole in-scope population, in
    ingested rows — rows on hand — not walked serials: this document reserves
    *walked* for the discovery cursors' census, which counts serials probed
    rather than rows stored. That ratio is not
    the labeled share of the *labelable* frame, and the gap clause below is what
    keeps it from being read as one.

    The clauses after it carry what the flags and that string leave unsaid: which
    counts are raw rows and what the note says of the bucket counts (which
    are row counts too), that no weighting recovers the
    docket, that a grant-enriched population makes this section's base-rate
    column incomparable to the cuts above it, **what the gap between the two
    counts is made of**, and **how the labeled subset was chosen** — which the
    batching makes a claim of its own rather than a footnote.

    The gap clause is the one a partial frame makes load-bearing. ``scoped`` is
    every in-scope ingested row, not every *labelable* one, so the rows outside
    ``kept`` are two populations at once: rows carrying no stored
    questions-presented text, which no batch can reach, and QP-bearing rows whose
    batch has not come up. ``frame`` is what tells the two apart: the newest
    batch's own count of the QP-bearing frame it was cut from
    (:func:`_qp_frame`), which the extract job measured and passed to
    ``qp-topics`` as a value. With it the labeled share of the frame is a
    measurement and the clause states it; without it nothing this cut reads
    records where the line falls, and the clause says so rather than letting the
    section's own ratio be read as that share.

    The same unknown decides the over-representation figure. The labeled subset
    is two populations, drawn on different terms: the hand reference set, in
    every batch and so included with certainty, and a stratified draw of the
    QP-bearing remainder, included only as its batch comes up. Both then enter
    the table at one row apiece, so until the frame converges the reference block
    — grant-enriched by design and carrying no sampling weights
    (``docs/qp-topic.md``) — is over-represented by the ratio of those two
    inclusion rates. Without ``frame`` that ratio publishes as an **upper
    bound**, because its denominator is the QP-bearing part of the unlabeled rows
    and only the whole unlabeled count is on hand: dividing by the larger count
    understates the drawn rows' inclusion rate and so overstates the factor,
    which is the direction a caveat may err in, where a figure published as a
    measurement would be arithmetic over a population the draw never ran on. With
    ``frame`` the denominator is the one the draw did run on, so the factor is
    measured instead, and converges to 1.0x as the frame clears.

    Both measured figures are the **artifact's**, at the batch's corpus vintage
    rather than this pack's, and say so where they render: the frame grows with
    every pull, and the section's counts come from a later blob. That is why they
    are computed from the ledger and the artifact's own rows rather than by
    dividing this pack's ``kept`` by the batch's frame, which would be one figure
    over two blobs. And because the frame only grows while the labeled count
    waits for the next batch, each states **which way it errs** against the frame
    as it now stands — the share a ceiling, the factor a floor. That direction is
    the whole reason the figure it replaces was published as a bound, so dropping
    the bound without carrying the direction over would trade a caveat that erred
    safely for a measurement that does not.
    """
    drawn = max(rows.kept - reference_rows, 0)
    unlabeled = max(rows.scoped - rows.kept, 0)
    # Every unlabeled in-scope row plus the drawn ones: an upper bound on the pool
    # the draw ran over, since an unknown share of it carries no questions-presented
    # text at all and was never eligible.
    pool = drawn + unlabeled
    if frame is None:
        gap = (
            f"The {unlabeled} unlabeled row(s) span two gaps at once — rows carrying no stored "
            "questions-presented text, which no labeling batch can reach, and QP-bearing rows "
            "whose batch has not come up — and the labels artifact records neither size, so "
            "what share of the QP-bearing frame is labeled is not a number this cut can state."
            if unlabeled
            else "No in-scope row is unlabeled, so the labeled rows are every row this "
            "section's scope holds; the QP-bearing frame they were drawn from is a subset of "
            "it, of unrecorded size."
        )
    else:
        share = frame.labeled / frame.rows
        # The vintage is not the whole caveat: the frame grows with every pull
        # while the labeled count moves only when a batch lands, so the batch's
        # share is a ceiling on today's. Say which way it errs, since erring
        # downward is what the bound this replaces was published for.
        vintage = (
            f"Both counts are batch {frame.batch}'s, taken at its own corpus vintage rather "
            "than this pack's: the frame grows with every pull while the labeled count moves "
            "only when a batch lands, so read that share as a ceiling on the share of the "
            "frame as it now stands, not as a reading of this blob."
        )
        gap = (
            f"The {unlabeled} unlabeled row(s) span two gaps at once — rows carrying no stored "
            "questions-presented text, which no labeling batch can reach, and QP-bearing rows "
            f"whose batch has not come up — and batch {frame.batch}'s extract sized the "
            f"second: it counted {frame.rows} QP-bearing row(s) in the frame it cut from, of "
            f"which the artifact held {frame.labeled} labeled ({share:.1%}). {vintage}"
            if unlabeled
            else "No in-scope row is unlabeled, so the labeled rows are every row this "
            "section's scope holds. The QP-bearing frame they were drawn from is a subset of "
            f"it, and batch {frame.batch}'s extract counted it: {frame.rows} row(s), "
            f"{frame.labeled} of them labeled ({share:.1%}). {vintage}"
        )
    # Where the drawn rows came from, in the only terms a cut with no frame count
    # can put it: every in-scope row outside the reference block, of which an
    # unrecorded share carries no questions-presented text and was never
    # eligible. The measured branch below replaces it with the frame's own pool.
    source = (
        f"the QP-bearing part of the {pool} in-scope row(s) outside that block (the "
        f"{unlabeled} still unlabeled, plus these)"
    )
    # "No factor" needs *both* populations complete, not just this table's rows:
    # a pack computed over a blob smaller than the batch's extract can hold every
    # in-scope row labeled while the batch's frame was three-quarters unlabeled,
    # and claiming equal inclusion there contradicts the frame clause above it.
    frame_complete = frame is None or frame.labeled >= frame.rows
    if not unlabeled and frame_complete:
        over = "no factor — every in-scope row is labeled, so both entered at the same rate"
    elif not drawn:
        # With no drawn rows the factor is unbounded rather than large: the cut is
        # the reference block alone, which is the strongest form of the caveat and
        # must not round to a finite-looking number. It outranks a measured frame:
        # the factor describes the mix of *this table*, and no frame count makes a
        # table of reference rows a draw.
        over = "an unbounded factor — every labeled row here is a reference-set member"
    elif frame is not None:
        # The denominator the draw actually ran on: the QP-bearing frame the batch
        # was cut from, less the block that rides in every batch. Its numerator is
        # the artifact's drawn rows, not this table's, so the clause carries both
        # of its own counts and says which batch they are from — the table's own
        # split sits in the sentence before it and is this blob's.
        frame_pool = frame.rows - frame.reference
        frame_drawn = frame.labeled - frame.reference
        over = (
            f"at least about {frame_pool / frame_drawn:.1f}x — row for row, how much likelier "
            f"a reference row was to be included than a drawn one when batch {frame.batch} "
            f"landed: {frame.reference} carried in with certainty against {frame_drawn} drawn "
            f"from the {frame_pool} QP-bearing row(s) outside the block that batch's extract "
            "counted. Measured against that frame rather than bounded over rows no batch "
            "could reach — and a floor rather than a ceiling at this pack's vintage, since "
            "the frame grows with every pull while the drawn count waits for the next batch. "
            "It closes to 1.0x as the frame is labeled, which a bound over unreachable rows "
            "never does"
        )
        source = f"the QP-bearing frame batch {frame.batch}'s extract counted"
    else:
        over = (
            f"at most about {pool / drawn:.1f}x — an upper bound over the whole of that "
            "block-outside count, because how many of those rows carry a questions-presented "
            "text is unrecorded. A bound taken that way does not converge: when the last "
            "QP-bearing row is labeled the distortion has closed while this figure, whose "
            "denominator keeps counting rows no batch could reach, still will not read 1.0x"
        )
    return (
        f"QP-bearing rows only — {rows.kept} of {rows.scoped} in-scope ingested rows "
        "labeled; "
        "grant-enriched; primaries only; not docket-representative. Those two counts are raw "
        "rows, and so are the bucket counts, each row counted once; no weighting recovers the "
        "docket — QP presence is itself outcome- and stream-correlated, so this stays a share "
        "of QP-bearing rows. Coverage is uneven across Terms and zero on the earliest of them, "
        "so the mix is not the whole slice's; the base-rate column is over a grant-enriched "
        f"population and is not comparable to the sections above. {gap} Labeling accrues in "
        "batches, "
        f"so the labeled rows are two populations on different terms: {reference_rows} hand "
        f"reference-set members, carried in every batch and so included with certainty, and "
        f"{drawn} drawn over this blob by a Term x fee-class-stratified, seeded-hash order "
        "from "
        f"{source}. Both count once here, so the reference block — "
        "grant-enriched by design and carrying no sampling weights — is over-represented by "
        f"{over}, and this mix is not the frame's until every QP-bearing row is labeled. A "
        "naive share partly counts coordinated filing campaigns rather than subjects; no "
        "de-duplicated companion is published."
    )


def _application_topic_scope_note(
    rows: _SectionRows, reference_rows: int, docket_only: int, frame: _QpFrame | None
) -> str:
    """The coverage caveat beside every published application topic share.

    The application frame's counterpart to :func:`_qp_topic_scope_note`, and
    shorter because the frame is different in the ways that matter. An
    application carries no questions presented, so there is no fetch gap to
    size: every application in the frame is labelable, and the gap between the
    two counts is batching alone. What takes the fetch gap's place is the input
    shape. A labeler reads the stored application where the store holds one and
    the caption, court below and pre-decision docket entries otherwise, and a
    docket-only row that names no subject is ``unclassifiable`` by rule — so that
    bucket measures how thin the dockets are as much as what the applications
    are about, and the note says how many rows were read that way.

    The batch structure is the petition frame's: the reference block rides in
    every batch, so it is over-represented by the ratio of the two inclusion
    rates until the frame is clear, measured from the newest batch's own frame
    count where it recorded one and stated as unmeasured otherwise. The counts
    in the leading string are this pack's raw rows; the frame figures are the
    batch's, at its own vintage, and read as a ceiling on the labeled share of
    the frame as it now stands.
    """
    drawn = max(rows.kept - reference_rows, 0)
    if frame is None:
        batch = (
            "The labels artifact records no frame count for its newest batch, so the labeled "
            "share of the frame and the reference block's over-representation are not "
            "numbers this cut can state."
        )
    else:
        share = frame.labeled / frame.rows
        frame_pool = frame.rows - frame.reference
        frame_drawn = frame.labeled - frame.reference
        over = (
            "no factor — the frame was fully labeled when that batch landed"
            if frame.labeled >= frame.rows
            else f"about {frame_pool / frame_drawn:.1f}x"
        )
        batch = (
            f"Batch {frame.batch}'s extract counted {frame.rows} application(s) in the frame it "
            f"cut from, of which the artifact held {frame.labeled} labeled ({share:.1%}); read "
            "that share as a ceiling on the share of the frame as it now stands, since the "
            "frame grows with every pull. The reference block rides in every batch, so its "
            f"{frame.reference} row(s) are over-represented against the {frame_drawn} drawn "
            f"from the {frame_pool} outside it by {over}, and this mix is not the frame's until "
            "every application is labeled."
        )
    return (
        f"Labeled applications only — {rows.kept} of {rows.scoped} in-frame live-slice "
        f"applications labeled, {docket_only} of the labeled read from the docket alone; "
        "primaries only; not docket-representative. Those counts are raw rows (the second "
        "includes the few duplicate rows the labeling frame folds into one per docket "
        "number); the bucket counts are rows too, each counted once. The frame is "
        "the live slice's non-extension application dockets, substantive asks and asks "
        "whose kind was never read alike, read from different inputs than the petition "
        "cut, so the two are never pooled. A docket-only row whose caption and entries name "
        "no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets "
        f"are as much as what the applications are about. {batch} Of the labeled rows "
        f"here, {reference_rows} are reference-block members and {drawn} were drawn."
    )


def _petition_docket_topic_scope_note(
    rows: _SectionRows, reference_rows: int, superseded: int, frame: _QpFrame | None
) -> str:
    """The coverage caveat beside every published docket-read petition topic share.

    The docket-only petition frame's counterpart to
    :func:`_qp_topic_scope_note`. Four things about this frame decide what a
    share can say, and the note carries each. The frame is a selection, not the
    docket: the petitions with a committed case directory that hold no stored
    questions, so the in-scope rows outside the labeled count are mostly rows
    the frame never held. The input is the docket: a row whose caption and
    entries name no subject is ``unclassifiable`` by rule, and how much a docket
    holds tracks how the petition fared, so the buckets split on docket
    thickness as well as subject. The fill is ordered, not drawn: the reference
    block rides in every batch and the rest is taken newest Term first, so the
    mix is the newest Terms' until the frame is labeled out. And the cut is
    disjoint from the questions cut: a petition labeled both ways is counted
    there.

    The frame figures are the batch's, at its own corpus vintage. No direction
    is stated for them, because this frame moves both ways between batches: a
    newly listed petition enters it, and one whose questions are stored leaves
    it while its row stays in the artifact. The labeled rows are therefore not
    a part of the frame count, the share is stated as a ceiling, and it is
    left out once the artifact holds more rows than the frame does.
    """
    filled = max(rows.kept - reference_rows, 0)
    if frame is None:
        batch = (
            "The labels artifact records no frame count for its newest batch, so the labeled "
            "share of the frame is not a number this cut can state."
        )
    else:
        share = (
            f" (at most {frame.labeled / frame.rows:.1%} of that frame)"
            if frame.labeled <= frame.rows
            else ""
        )
        batch = (
            f"Batch {frame.batch}'s extract counted {frame.rows} petition(s) in the frame it cut "
            f"from, and the artifact held {frame.labeled} labeled row(s) once it landed{share}. "
            "Both counts are that batch's, at its own corpus vintage rather than this pack's, "
            "and the second is not a part of the first: the frame moves both ways between "
            "batches, a newly listed petition entering it and one whose questions are stored "
            "leaving it while its labeled row stays."
        )
    both = (
        f"{superseded} petition(s) labeled from the docket are also labeled in the "
        "question-presented labels file; the label read from the questions is the one "
        "published, and they are left out here."
        if superseded
        else "No petition labeled from the docket is labeled in the question-presented labels "
        "file yet; one that is takes the label read from its questions and is left out here."
    )
    return (
        f"Docket-read petitions only — {rows.kept} of {rows.scoped} in-scope ingested rows "
        "labeled from caption, court below and docket entries; primaries only; not "
        "docket-representative. Those counts are raw rows, and so are the bucket counts, each "
        "row counted once. The labeling frame is not the scope: it is the petitions this "
        "project keeps a case directory for that held no stored questions-presented text "
        "when their docket was read, a "
        "selection and not a sample of the docket, so most in-scope rows outside the labeled "
        "count were never in the frame and no weighting recovers the docket. The labels are "
        "read from different inputs than the question-presented cut, so the two are never "
        f"pooled. {both} A row whose caption and entries name no subject is `unclassifiable` "
        "by rule, so that bucket tracks how thin the dockets are as much as what the petitions "
        "are about; how much a docket holds before the Court acts also tracks how the petition "
        "fared, so the disposition split across buckets is partly a split on docket thickness "
        f"and the base-rate column is not comparable to the sections above. {batch} Of the "
        f"labeled rows here, {reference_rows} are reference-block members, decided petitions "
        f"carried in every batch, and {filled} were filled newest Term first, so this mix is "
        "weighted toward the newest Terms and the reference block and is not the frame's "
        "until every petition in it is labeled: a Term the fill has not reached holds only "
        "its reference-block rows, or none. A naive share partly counts coordinated filing "
        "campaigns rather than subjects; no de-duplicated companion is published."
    )


class _Slice:
    """Streaming accumulator for one published slice (the whole set, a bucket, a Term).

    The unit :func:`_scan_corpus` fills as it streams: each row updates the
    counters of every slice it belongs to, and the buckets/timing are rolled up
    from the counters afterwards, so no row list is materialized.

    Every row counts once: each stored row is one petition or case standing for
    itself. ``cert_timing`` keys the timing pairs on the
    cert-stage resolution date instead of docket termination — the per-Term
    slices use it because the two dates diverge on the grant side, where
    ``date_decided`` is the merits termination months after the petition was
    decided, and a per-Term *petition* timing must not be lengthened by the
    merits proceeding that followed. On the denial side the two keys agree, so
    the choice only ever changes what the grant rows contribute.
    """

    __slots__ = (
        "cases",
        "cert_timing",
        "dated_resolved",
        "days",
        "labels",
        "machine_readable_resolved",
    )

    def __init__(self, *, cert_timing: bool = False) -> None:
        self.cert_timing = cert_timing
        self.cases = 0
        self.labels: Counter[str] = Counter()
        self.days: list[int] = []
        self.machine_readable_resolved = 0
        self.dated_resolved = 0

    def add(self, row: CorpusRow) -> None:
        self.cases += 1
        if row.disposition is not None:
            self.labels[row.disposition] += 1
            # The back-testable slice and its dated share: a machine-readable
            # disposition is scoreable, and a resolution date is what lets the
            # time-masked replay clock anchor the row.
            if is_machine_readable(Disposition(row.disposition)):
                self.machine_readable_resolved += 1
                if corpus.resolution_date(row) is not None:
                    self.dated_resolved += 1
        days = _cert_days(row) if self.cert_timing else _decision_days(row)
        if days is not None:
            self.days.append(days)

    def bucket(self, key: str) -> BaseRateBucket:
        return _bucket_from_counts(key, self.cases, self.labels)

    def timing(self) -> TimingStats:
        return _timing_from_days(self.days)


class _TermAcc:
    """Streaming accumulator for one October Term's live-slice cert population."""

    __slots__ = ("classes", "grant_days", "grants", "overall", "prefixes", "scorers", "segments")

    def __init__(self) -> None:
        self.overall = _Slice(cert_timing=True)
        self.classes: dict[FeeClass, _Slice] = {
            FeeClass.paid: _Slice(cert_timing=True),
            FeeClass.ifp: _Slice(cert_timing=True),
        }
        # One slice per band per registered salience version, over the paid scored
        # segment — the leakage-safe per-Term segment base rate. Every version is
        # accumulated in the same streaming pass, because a base-rate pool is
        # pinned to the scorer that assigned the band it is quoting, so a
        # prediction frozen at a non-active version still needs its own scorer's
        # rate published. Pre-seeded for every band so a Term with no rows in a
        # band still emits that band (a stable JSON shape).
        self.segments: dict[str, dict[str, _Slice]] = {
            version: {band: _Slice() for band in scorer(version).bands}
            for version in registered_versions()
        }
        # The same bands on a **risk-set** denominator: every row that ever
        # *reached* a band, not only those that ended in it. See `add`.
        self.prefixes: dict[str, dict[str, _Slice]] = {
            version: {band: _Slice() for band in scorer(version).bands}
            for version in registered_versions()
        }
        self.scorers = tuple((version, scorer(version)) for version in registered_versions())
        self.grants = 0
        self.grant_days: list[int] = []

    def add(self, row: CorpusRow) -> None:
        self.overall.add(row)
        fee = _fee_class(row)
        if fee is not None:
            self.classes[fee].add(row)
        if _is_scored_segment_row(row):
            # Hoisted per accumulator rather than resolved per row: this runs
            # once for every scored row of a full-corpus pass.
            for version, banding in self.scorers:
                # A version that narrows its segment (sal-v5's Rule 20 writs)
                # pools none of its bands over the rows it leaves out.
                if not banding.in_segment(row):
                    continue
                band = banding.band(row)
                self.segments[version][band].add(row)
                # A band is monotone non-decreasing over a petition's life: the
                # distribution count is max-latched and a CVSG date, once set,
                # stays set. So "this petition has reached band b" is the same
                # event as "its final band is b or stronger" — but only along
                # the ladder its own row can climb, which is what the scorer's
                # `reachable_bands` returns (the whole vocabulary wherever every
                # band is reachable). A caption-banded version's `federal` and
                # `state` are fixed at filing, so a private petition never passes
                # through them and a state one can never reach `federal`; taking
                # the order's prefix instead would pool a class into risk sets
                # its caption made unreachable. The ladder is ordered
                # strongest-first like `bands`, so a row joins its own band's
                # prefix slice and every weaker band it could have sat in.
                ladder = banding.reachable_bands(row)
                try:
                    start = ladder.index(band)
                except ValueError:  # a registration whose ladder and band rule disagree
                    raise ValueError(
                        f"{version} banded {row.case_id} `{band}`, off its ladder {ladder}"
                    ) from None
                for weaker in ladder[start:]:
                    self.prefixes[version][weaker].add(row)
        if row.disposition in _GRANT_LABELS:
            self.grants += 1
            if row.date_filed is not None and row.date_cert_granted is not None:
                days = (row.date_cert_granted - row.date_filed).days
                if days >= 0:
                    self.grant_days.append(days)


# The parsed-ask vocabulary, as stored strings — the membership check that keeps
# a corrupt kind value from silently escaping the published kind split.
_APPLICATION_KINDS = frozenset(kind.value for kind in ApplicationKind)


#: The caption rule the interim applicant-class cut reads the applicant under.
#: ``caption-v2``, the caption-only rule: it reads the applicant caption alone, so
#: the cut needs no counsel block (which an application docket rarely carries
#: in the corpus) and re-derives from the corpus pointer.
INTERIM_APPLICANT_CLASS_RULE: Final = CAPTION_RULE_VERSION_V2

#: The cut's class and marking orders, which the per-Term cells follow.
_APPLICANT_CLASSES: Final[tuple[InterimApplicantClass, ...]] = ("federal", "state", "private")
_CAPITAL_MARKINGS: Final[tuple[InterimCapitalMarking, ...]] = ("capital", "unmarked", "unknown")


def _applicant_cut_key(row: CorpusRow) -> tuple[InterimApplicantClass, InterimCapitalMarking]:
    """One application row's ``(applicant class, capital marking)`` cell.

    The class is :data:`INTERIM_APPLICANT_CLASS_RULE` over the applicant caption
    (an application docket's first-named side is its applicant); the marking is
    the statpack's ``capital_case`` cut's own key (:func:`_capital_case_key`),
    whose ``(unknown)`` bucket is spelled ``unknown`` here.
    """
    applicant = caption_rule(INTERIM_APPLICANT_CLASS_RULE)(row)
    marking = _capital_case_key(row)
    if marking == _UNKNOWN_KEY:
        return applicant, "unknown"
    return applicant, ("capital" if marking == "capital" else "unmarked")


def _applicant_cuts(acc: _InterimAcc) -> list[StatPackInterimApplicantCut]:
    """One Term's non-empty applicant-class cells, in class then marking order."""
    cells: list[StatPackInterimApplicantCut] = []
    for applicant in _APPLICANT_CLASSES:
        for marking in _CAPITAL_MARKINGS:
            counts = acc.applicant_cuts.get((applicant, marking))
            if counts is None or not (counts[0] or counts[2]):
                continue
            cells.append(
                StatPackInterimApplicantCut(
                    applicant_class=applicant,
                    capital_marking=marking,
                    finer_resolved=counts[0],
                    finer_granted=counts[1],
                    wide_finer_resolved=counts[2],
                    wide_finer_granted=counts[3],
                )
            )
    return cells


class _InterimAcc:
    """Streaming accumulator for one slice of the interim application docket.

    Counts are raw throughout — the live channel polls every application it
    discovers, so no row stands in for another
    (``sample_weight`` is unread; every row is written at weight 1). A count
    is of application **numbers**: a number the corpus
    stores under two case ids is added once, and every row
    :func:`corpus.duplicate_application_case_ids` names is tallied in
    ``duplicate_rows`` instead of being added.
    The kind tally keeps ``unknown`` (parsed, ask unreadable) apart from
    ``unparsed`` (never application-parsed), so a coverage gap never masquerades
    as a value; the resolved/granted counters and the escalation signals read the
    **substantive** slice only, because that is the only slice any published rate
    or ladder claim may be computed over.
    """

    __slots__ = (
        "applicant_cuts",
        "applications",
        "duplicate_rows",
        "finer_granted",
        "finer_moot",
        "finer_resolved",
        "finer_unread",
        "kinds",
        "moment_request_granted",
        "moment_request_resolved",
        "moment_response_filed_granted",
        "moment_response_filed_resolved",
        "moment_undated",
        "referred_to_court",
        "response_requested",
        "substantive_granted",
        "substantive_resolved",
        "unparsed",
        "wide_finer_granted",
        "wide_finer_resolved",
        "wide_finer_unread",
        "wide_granted",
        "wide_moment_request_granted",
        "wide_moment_request_resolved",
        "wide_moment_response_filed_granted",
        "wide_moment_response_filed_resolved",
        "wide_moment_undated",
        "wide_resolved",
        "wide_unread",
        "with_amicus",
    )

    def __init__(self) -> None:
        self.applications = 0
        self.duplicate_rows = 0
        # (applicant class, capital marking) -> [finer resolved, finer granted,
        # wide finer resolved, wide finer granted].
        self.applicant_cuts: defaultdict[
            tuple[InterimApplicantClass, InterimCapitalMarking], list[int]
        ] = defaultdict(lambda: [0, 0, 0, 0])
        self.kinds: Counter[str] = Counter()
        self.unparsed = 0
        self.substantive_resolved = 0
        self.substantive_granted = 0
        self.finer_resolved = 0
        self.finer_granted = 0
        self.finer_moot = 0
        self.finer_unread = 0
        self.wide_resolved = 0
        self.wide_granted = 0
        self.wide_finer_resolved = 0
        self.wide_finer_granted = 0
        self.wide_finer_unread = 0
        self.wide_unread = 0
        self.moment_request_resolved = 0
        self.moment_request_granted = 0
        self.moment_response_filed_resolved = 0
        self.moment_response_filed_granted = 0
        self.wide_moment_request_resolved = 0
        self.wide_moment_request_granted = 0
        self.wide_moment_response_filed_resolved = 0
        self.wide_moment_response_filed_granted = 0
        self.moment_undated = 0
        self.wide_moment_undated = 0
        self.response_requested = 0
        self.referred_to_court = 0
        self.with_amicus = 0

    def add(self, row: CorpusRow) -> None:
        self.applications += 1
        if row.application_kind is None:
            self.unparsed += 1
            return
        self._add_wide(row)
        # The blob is external input to this pure function: a kind string
        # outside the vocabulary counts with the unreadable asks rather than
        # vanishing, so the kind split always sums to `applications`.
        kind = (
            row.application_kind
            if row.application_kind in _APPLICATION_KINDS
            else ApplicationKind.unknown.value
        )
        self.kinds[kind] += 1
        if kind != ApplicationKind.substantive.value:
            return
        if row.disposition is not None:
            disposition = Disposition(row.disposition)
            # Machine-readable labels only, as the cert accumulators count and
            # docs/salience.md states the interim rule: an application counts as
            # resolved only when the interim vocabulary matched its disposing
            # entry, so an `other` (or channel-crossed) label joins the visibly
            # unresolved residue instead of entering the rate as a silent denial.
            # The binary outcome mapping owns "what counts as granted"; the
            # interim vocabulary (granted / denied / withdrawn / dismissed)
            # projects through the same function as cert scoring.
            if is_machine_readable(disposition):
                self.substantive_resolved += 1
                self.substantive_granted += granted_flag(disposition)
                self._add_finer(row)
        if row.response_requested:
            self.response_requested += 1
        if row.referred_to_court:
            self.referred_to_court += 1
        if row.amicus_briefs is not None and row.amicus_briefs > 0:
            self.with_amicus += 1

    def _add_wide(self, row: CorpusRow) -> None:
        """Count one application-parsed row under the widened ask vocabulary.

        Beside the registered kind tally and never in place of it: the widened
        slice is the stored ``application_kind_wide`` column, counted on the same
        machine-readable resolution rule, and a resolved row with no stored
        widened ask is counted ``wide_unread`` rather than guessed onto a side.
        """
        if row.disposition is None:
            return
        disposition = Disposition(row.disposition)
        if not is_machine_readable(disposition):
            return
        if row.application_kind_wide not in _APPLICATION_KINDS:
            self.wide_unread += 1
            return
        if row.application_kind_wide != ApplicationKind.substantive.value:
            return
        self.wide_resolved += 1
        self.wide_granted += granted_flag(disposition)
        if row.interim_reading == InterimReading.dismissed_moot.value:
            return
        scored = interim_reading_granted(row.interim_reading)
        if scored is None:
            self.wide_finer_unread += 1
            return
        self.wide_finer_resolved += 1
        self.wide_finer_granted += scored
        requested, response_filed, undated = _moments_reached(row)
        self.wide_moment_undated += undated
        if requested:
            self.wide_moment_request_resolved += 1
            self.wide_moment_request_granted += scored
        if response_filed:
            self.wide_moment_response_filed_resolved += 1
            self.wide_moment_response_filed_granted += scored
        cut = self.applicant_cuts[_applicant_cut_key(row)]
        cut[2] += 1
        cut[3] += scored

    def _add_finer(self, row: CorpusRow) -> None:
        """Count one resolved substantive row under the finer interim reading.

        Beside the registered counts and never in place of them: the finer
        reading is the stored ``interim_reading`` column, a moot dismissal leaves
        the finer pool altogether, and a row with no stored reading is counted
        ``finer_unread`` rather than guessed onto either side. A counted row
        also joins its applicant-class cell, so the cells sum to the Term's
        finer counts.
        """
        reading = row.interim_reading
        if reading == InterimReading.dismissed_moot.value:
            self.finer_moot += 1
            return
        scored = interim_reading_granted(reading)
        if scored is None:
            self.finer_unread += 1
            return
        self.finer_resolved += 1
        self.finer_granted += scored
        requested, response_filed, undated = _moments_reached(row)
        self.moment_undated += undated
        if requested:
            self.moment_request_resolved += 1
            self.moment_request_granted += scored
        if response_filed:
            self.moment_response_filed_resolved += 1
            self.moment_response_filed_granted += scored
        cut = self.applicant_cuts[_applicant_cut_key(row)]
        cut[0] += 1
        cut[1] += scored

    def skip_duplicate(self) -> None:
        """Tally a second row for a number already counted; it joins no count."""
        self.duplicate_rows += 1

    def merge(self, other: _InterimAcc) -> None:
        """Fold another slice's counters into this one (for the pack-level totals)."""
        self.applications += other.applications
        self.duplicate_rows += other.duplicate_rows
        self.kinds.update(other.kinds)
        self.unparsed += other.unparsed
        self.substantive_resolved += other.substantive_resolved
        self.substantive_granted += other.substantive_granted
        self.finer_resolved += other.finer_resolved
        self.finer_granted += other.finer_granted
        self.finer_moot += other.finer_moot
        self.finer_unread += other.finer_unread
        self.wide_resolved += other.wide_resolved
        self.wide_granted += other.wide_granted
        self.wide_finer_resolved += other.wide_finer_resolved
        self.wide_finer_granted += other.wide_finer_granted
        self.wide_finer_unread += other.wide_finer_unread
        self.wide_unread += other.wide_unread
        self.moment_request_resolved += other.moment_request_resolved
        self.moment_request_granted += other.moment_request_granted
        self.moment_response_filed_resolved += other.moment_response_filed_resolved
        self.moment_response_filed_granted += other.moment_response_filed_granted
        self.wide_moment_request_resolved += other.wide_moment_request_resolved
        self.wide_moment_request_granted += other.wide_moment_request_granted
        self.wide_moment_response_filed_resolved += other.wide_moment_response_filed_resolved
        self.wide_moment_response_filed_granted += other.wide_moment_response_filed_granted
        self.moment_undated += other.moment_undated
        self.wide_moment_undated += other.wide_moment_undated
        self.response_requested += other.response_requested
        self.referred_to_court += other.referred_to_court
        self.with_amicus += other.with_amicus


def _moments_reached(row: CorpusRow) -> tuple[bool, bool, bool]:
    """Whether a resolved application reached each later interim moment before its decision.

    ``(response requested, response filed, undated)``. The first two are true only where the dated
    column falls **strictly before** ``date_decided``: a moment dated on the
    decision day opens no scored cell (the forward queue's decided-guard and
    the decision-day set-aside both refuse it), so a row whose moment and
    disposition share a day belongs to no moment pool. A row with no decision
    date reaches neither, because the as-of order cannot be read. The dated
    columns are the same ones moment minting keys on, so a pool counts the
    population a cell at that moment is drawn from.

    ``undated`` marks a row whose membership cannot be read at all: no decision
    date, or the ``response_requested`` flag set with no dated request beside
    it. Such a row joins no pool and is counted, so a Term holding one is a
    partial census a pooled rate refuses rather than a silently smaller pool.
    """
    decided = row.date_decided
    if decided is None:
        return False, False, True
    requested = row.response_requested_at is not None and row.response_requested_at < decided
    filed = row.response_filed_at is not None and row.response_filed_at < decided
    undated = bool(row.response_requested) and row.response_requested_at is None
    return requested, filed, undated


def _interim_counts(acc: _InterimAcc) -> dict[str, Any]:
    """One interim slice's shared count block, keyed by the model's field names.

    ``dict`` rather than a model so the same roll-up feeds both
    :class:`StatPackInterim` and :class:`StatPackInterimTerm` without a copy that
    could drift. The rate divides raw counts and exists only where something
    substantive resolved — an all-denied slice has a real 0%, an unresolved one
    no rate at all.
    """
    return {
        "applications": acc.applications,
        "extension": acc.kinds[ApplicationKind.extension.value],
        "substantive": acc.kinds[ApplicationKind.substantive.value],
        "unknown": acc.kinds[ApplicationKind.unknown.value],
        "unparsed": acc.unparsed,
        "substantive_resolved": acc.substantive_resolved,
        "substantive_granted": acc.substantive_granted,
        "substantive_grant_rate": (
            acc.substantive_granted / acc.substantive_resolved if acc.substantive_resolved else None
        ),
        "response_requested": acc.response_requested,
        "referred_to_court": acc.referred_to_court,
        "with_amicus": acc.with_amicus,
        "duplicate_rows": acc.duplicate_rows,
        "finer_resolved": acc.finer_resolved,
        "finer_granted": acc.finer_granted,
        "finer_moot": acc.finer_moot,
        "finer_unread": acc.finer_unread,
        "wide_resolved": acc.wide_resolved,
        "wide_granted": acc.wide_granted,
        "wide_finer_resolved": acc.wide_finer_resolved,
        "wide_finer_granted": acc.wide_finer_granted,
        "wide_finer_unread": acc.wide_finer_unread,
        "wide_unread": acc.wide_unread,
        "moment_request_resolved": acc.moment_request_resolved,
        "moment_request_granted": acc.moment_request_granted,
        "moment_response_filed_resolved": acc.moment_response_filed_resolved,
        "moment_response_filed_granted": acc.moment_response_filed_granted,
        "wide_moment_request_resolved": acc.wide_moment_request_resolved,
        "wide_moment_request_granted": acc.wide_moment_request_granted,
        "wide_moment_response_filed_resolved": acc.wide_moment_response_filed_resolved,
        "wide_moment_response_filed_granted": acc.wide_moment_response_filed_granted,
        "moment_undated": acc.moment_undated,
        "wide_moment_undated": acc.wide_moment_undated,
    }


def _interim_section(accs: dict[int, _InterimAcc]) -> StatPackInterim | None:
    """Roll the per-application-Term accumulators into the interim stage section.

    ``None`` when the corpus holds no application rows: a stage section is shown
    only once its feed exists, so the pack omits it entirely rather than emitting
    an empty scaffold — and the serializer drops the absent section, so such a
    pack carries no ``interim`` key at all.
    """
    if not accs:
        return None
    total = _InterimAcc()
    for acc in accs.values():
        total.merge(acc)
    terms = [
        StatPackInterimTerm(
            term=year, applicant_cuts=_applicant_cuts(accs[year]), **_interim_counts(accs[year])
        )
        for year in sorted(accs, reverse=True)
    ]
    return StatPackInterim(
        terms=terms, applicant_class_rule=INTERIM_APPLICANT_CLASS_RULE, **_interim_counts(total)
    )


# The merits-judgment vocabulary, as stored strings — the membership check that
# keeps a corrupt column value from silently entering the published distribution
# (the TEXT column's readers re-validate, as `_APPLICATION_KINDS` does for the
# ask column; an out-of-vocabulary value counts as unparsed, since there is no
# `unknown` member to fold it into).
_JUDGMENT_VALUES = frozenset(judgment.value for judgment in Judgment)


def _judgment_rode_its_grant_order(row: CorpusRow) -> bool:
    """Whether a row's parsed, dated judgment fails the label-independent pool guard.

    The label-independent twin of the GVR/summary-reversal disposition
    exclusion: a parsed judgment dated on (or before) its own grant rode the
    cert order (:func:`fedcourtsai.pipeline.judgment.judgment_rode_the_grant_order`),
    so the row is that same decides-in-the-cert-order class whatever its
    disposition label says — the labels lag on exactly this class, most
    recently on IFP GVRs — and it is excluded from the cohort entirely,
    exactly as a labeled GVR is, not merely from the parsed slice: a row that
    fails this test is counted in ``cert_order_excluded`` *instead of* in
    ``granted``, never in both. Only a dated parse can fail the test. An
    **undated** parse is the other case entirely: its membership is untestable,
    so :class:`_MeritsAcc` counts that row in ``granted`` as a visible coverage
    gap while its judgment stays out of the parsed slice and the rate.
    """
    value = row.merits_judgment
    if value is None or value not in _JUDGMENT_VALUES:
        return False
    if row.date_cert_granted is None or row.merits_decided is None:
        return False
    return judgment_rode_the_grant_order(row.merits_decided, row.date_cert_granted)


class _MeritsAcc:
    """Streaming accumulator for one slice of the granted-merits docket.

    Counts are raw throughout — every stored row stands for itself, so no row
    stands in for another and ``sample_weight`` is unread. ``granted`` counts
    the whole cohort and ``parsed`` the rows the merits backfill could read, so
    the published rate's coverage is visible beside it; the disturbed counter
    projects each judgment through
    :func:`fedcourtsai.pipeline.judgment.judgment_disturbed` — the single
    definition of "disturbed" the merits baseline shares
    (:func:`fedcourtsai.pipeline.base_rates.merits_base_rate` pools exactly
    these per-Term counts, strictly-prior). The cohort admitted here is the
    scored population itself: the caller
    (:func:`fedcourtsai.corpus.opens_merits_proceeding`) keeps out the grants
    that decide in the cert order, and its label-independent twin
    (:func:`_judgment_rode_its_grant_order`) keeps out — and counts, as
    ``cert_order_excluded`` — the rows whose parsed judgment carries the
    grant's own date, whatever the label says. Every judgment in the *parsed*
    slice therefore provably postdates its grant; an undated parse stays in
    ``granted`` as a visible coverage gap, since only a dated parse can be
    gap-tested.
    """

    __slots__ = ("cert_order_excluded", "disturbed", "granted", "judgments", "parsed")

    def __init__(self) -> None:
        self.granted = 0
        self.cert_order_excluded = 0
        self.parsed = 0
        self.judgments: Counter[str] = Counter()
        self.disturbed = 0

    def add(self, row: CorpusRow) -> None:
        self.granted += 1
        value = row.merits_judgment
        # The blob is external input to this pure function: an out-of-vocabulary
        # value counts with the never-parsed rows rather than entering the
        # distribution, so the six judgment counts always sum to `parsed`. A
        # parsed judgment with NO date counts the same way — its membership in
        # the argued cohort is untestable (the pool guard needs the gap), so it
        # stays a visible coverage gap rather than touching the rate.
        if value is None or value not in _JUDGMENT_VALUES or row.merits_decided is None:
            return
        self.parsed += 1
        self.judgments[value] += 1
        if judgment_disturbed(Judgment(value)):
            self.disturbed += 1

    def exclude(self) -> None:
        """Record a row the pool guard removed, *instead of* counting it granted.

        The counterpart of :meth:`add`, never a supplement to it: exactly one of
        the two runs per merits-opening row, so ``granted`` and
        ``cert_order_excluded`` partition that population and only ``parsed`` is
        nested inside ``granted``.
        """
        self.cert_order_excluded += 1

    def merge(self, other: _MeritsAcc) -> None:
        """Fold another slice's counters into this one (for the pack-level totals)."""
        self.granted += other.granted
        self.cert_order_excluded += other.cert_order_excluded
        self.parsed += other.parsed
        self.judgments.update(other.judgments)
        self.disturbed += other.disturbed


def _merits_counts(acc: _MeritsAcc) -> dict[str, Any]:
    """One merits slice's shared count block, keyed by the model's field names.

    ``dict`` rather than a model so the same roll-up feeds both
    :class:`StatPackMerits` and :class:`StatPackMeritsTerm` without a copy that
    could drift. The rate divides raw counts and exists only where something
    parsed — an all-affirmed slice has a real 0%, an unparsed one no rate.
    """
    return {
        "granted": acc.granted,
        "cert_order_excluded": acc.cert_order_excluded,
        "parsed": acc.parsed,
        "affirmed": acc.judgments[Judgment.affirmed.value],
        "reversed": acc.judgments[Judgment.reversed.value],
        "vacated": acc.judgments[Judgment.vacated.value],
        "affirmed_in_part": acc.judgments[Judgment.affirmed_in_part.value],
        "dig": acc.judgments[Judgment.dig.value],
        "equally_divided": acc.judgments[Judgment.equally_divided.value],
        "disturbed": acc.disturbed,
        "disturbed_rate": acc.disturbed / acc.parsed if acc.parsed else None,
    }


def _merits_section(accs: dict[int, _MeritsAcc]) -> StatPackMerits | None:
    """Roll the per-grant-Term accumulators into the merits stage section.

    ``None`` while no row carries a parsed judgment — a stage section is shown
    only once its feed exists, exactly as the interim section joins on
    application rows, and the serializer drops the absent section so such a
    pack carries no ``merits`` key at all. The pack-level totals cover the
    whole granted cohort (so coverage is honest), while the per-Term rows keep
    to Terms with at least one parsed judgment — a Term of granted-but-unparsed
    rows would render as pure noise.
    """
    total = _MeritsAcc()
    for acc in accs.values():
        total.merge(acc)
    if total.parsed == 0:
        return None
    terms = [
        StatPackMeritsTerm(term=year, **_merits_counts(accs[year]))
        for year in sorted(accs, reverse=True)
        if accs[year].parsed
    ]
    return StatPackMerits(terms=terms, **_merits_counts(total))


# How each (Term, stream) cursor contributes to its fee class's census: the count
# of docketed serials from the stream's base through the cursor. The forward
# poller's and the historical walker's cursors cover the same serial space, so a
# class's census is the max over its stream family, and completeness is read
# from whichever family cursor is furthest along.
_STREAM_CLASSES: dict[str, tuple[FeeClass, int]] = {
    "paid": (FeeClass.paid, 1),
    "historical-paid": (FeeClass.paid, 1),
    "ifp": (FeeClass.ifp, IFP_SERIAL_BASE),
    "historical-ifp": (FeeClass.ifp, IFP_SERIAL_BASE),
}


def _census(
    cursor_rows: list[tuple[int, str, int, int | None]],
) -> dict[tuple[int, FeeClass], tuple[int, bool]]:
    """Per (Term, fee class): ``(filings, complete)`` from the discovery cursors.

    Filings = serials from the stream base through the family's furthest cursor
    (clamped at zero for a cursor still below its base) — exact for docketed
    numbers, a slight upper bound on real petitions (withheld serials count).
    Complete = the furthest cursor carries a frontier stamp at exactly its
    serial: the walk observed the stream's end there and nothing has been
    served past it since. A never-probed (Term, class) is simply absent.

    Keys are four-digit October-Term years: the cursor table stores the
    two-digit docket-prefix form (the e-filing era is unambiguously 2000+),
    normalized here to match :func:`corpus.scotus_term_year`'s row keys. One
    horizon to note: ``scotus_term_year`` folds prefixes >= 30 into 1900+, so
    at OT2030 the two functions diverge and one Term would split into two
    entries — the century heuristic needs revisiting before then.
    """
    census: dict[tuple[int, FeeClass], tuple[int, bool]] = {}
    for prefix, stream, last_serial, frontier_serial in cursor_rows:
        term = 2000 + prefix
        mapped = _STREAM_CLASSES.get(stream)
        if mapped is None:
            continue
        fee, base = mapped
        filings = max(0, last_serial - base + 1)
        complete = frontier_serial is not None and frontier_serial == last_serial
        stored = census.get((term, fee))
        if stored is None or filings > stored[0]:
            census[(term, fee)] = (filings, complete)
        elif filings == stored[0] and complete and not stored[1]:
            # Equal cursors (both walkers at the same serial): completeness is a
            # fact about the serial space, so either stream's stamp confirms it.
            census[(term, fee)] = (filings, True)
    return census


def _term_entry(
    year: int, acc: _TermAcc | None, census: dict[tuple[int, FeeClass], tuple[int, bool]]
) -> StatPackTerm:
    """Assemble one Term's statpack entry from its accumulator and the census.

    ``acc`` is ``None`` for a cursor-only Term (probed, nothing ingested — e.g.
    a Term whose walk has stored no row so far): the entry
    still appears, carrying its census with zero counts, so coverage is visible.
    """
    acc = acc or _TermAcc()
    classes = []
    for fee in (FeeClass.paid, FeeClass.ifp):
        entry = acc.classes[fee]
        filings_complete = census.get((year, fee))
        weighted = entry.bucket("")
        classes.append(
            StatPackTermClass(
                fee_class=fee,
                filings=filings_complete[0] if filings_complete is not None else None,
                complete=filings_complete[1] if filings_complete is not None else False,
                ingested=entry.cases,
                resolved=entry.bucket("").resolved,
                weighted_resolved=weighted.resolved,
                est_grant_rate=_grant_family_share(weighted),
                dispositions=weighted.dispositions,
                timing=entry.timing(),
            )
        )

    def _segments_for(version: str) -> list[StatPackTermSegment]:
        built = []
        for band in scorer(version).bands:
            entry = acc.segments[version][band]
            weighted = entry.bucket("")
            prefix_acc = acc.prefixes[version][band]
            prefix = prefix_acc.bucket("")
            built.append(
                StatPackTermSegment(
                    band=band,
                    ingested=entry.cases,
                    resolved=entry.bucket("").resolved,
                    weighted_resolved=weighted.resolved,
                    est_grant_rate=_grant_family_share(weighted),
                    prefix_resolved=prefix_acc.bucket("").resolved,
                    prefix_weighted_resolved=prefix.resolved,
                    prefix_est_grant_rate=_grant_family_share(prefix),
                )
            )
        return built

    segments = _segments_for(SALIENCE_VERSION)
    # Non-active versions ride alongside rather than replacing, so a prediction
    # frozen at an older scorer keeps finding its own version's base rate.
    alt_segments = [
        StatPackTermVersionSegments(salience_version=version, segments=_segments_for(version))
        for version in registered_versions()
        if version != SALIENCE_VERSION
    ]
    grant_days = sorted(acc.grant_days)
    base_rates = acc.overall.bucket(str(year))
    return StatPackTerm(
        term=year,
        ingested=acc.overall.cases,
        base_rates=base_rates,
        est_grant_family_rate=_grant_family_share(base_rates),
        timing=acc.overall.timing(),
        classes=classes,
        grants=acc.grants,
        salience_version=SALIENCE_VERSION,
        segments=segments,
        alt_segments=alt_segments,
        median_days_to_grant=_nearest_rank(grant_days, 0.5) if grant_days else None,
    )


class _SectionRows(NamedTuple):
    """Raw row counts behind one section: its population, and what its filter kept.

    Both count rows on hand, and neither can be read back from a
    rolled-up bucket. A section scoped to a subset of its population —
    the QP-topic cut, whose rows are the labeled ones — states its coverage as
    ``kept`` of ``scoped``, which is a claim about how many petitions were read
    and so is stated from these counters. ``kept == scoped`` for a spec with no
    ``row_filter``.
    """

    scoped: int
    kept: int


@dataclass(frozen=True)
class _CorpusScan:
    """The counters one streamed pass over the corpus fills, for any published artifact.

    ``sections`` holds one ``bucket key -> slice`` map per spec, so a caller rolls
    its own sections up without re-reading the corpus. The scan carries the
    ``specs`` it ran under rather than trusting a caller to re-supply them: both
    artifacts' tuples are the same length, so a mismatched pairing would zip
    cleanly and publish a section's buckets under another's title — which in the
    docket pack would mean rendering the salience band the artifact exists to
    exclude. ``terms`` and ``cursor_rows`` back the per-Term census, which both
    published artifacts carry. ``interim`` holds the application-docket
    accumulators (keyed by application-Term year) and ``merits`` the
    granted-cohort accumulators (keyed by grant-Term year); only the statpack
    rolls either into a section — the docket pack ignores them by design.
    ``section_rows`` holds the raw row counts behind each spec, which the
    rolled-up buckets cannot be read back to.
    """

    specs: tuple[_SectionSpec, ...]
    overall: _Slice
    live_slice: _Slice
    sections: tuple[defaultdict[str, _Slice], ...]
    section_rows: tuple[_SectionRows, ...]
    terms: dict[int, _TermAcc]
    interim: dict[int, _InterimAcc]
    merits: dict[int, _MeritsAcc]
    cursor_rows: list[tuple[int, str, int, int | None]]
    corpus_through: date | None


def _accumulate_scotus_terms(
    row: CorpusRow,
    row_is_live: bool,
    term_accs: dict[int, _TermAcc],
    interim_accs: dict[int, _InterimAcc],
    merits_accs: dict[int, _MeritsAcc],
    application_twins: frozenset[str],
) -> None:
    """Offer one SCOTUS row to the per-Term accumulators of every stage axis.

    A docket number parses as the cert ``YY-NNNN`` form or the application
    ``YYAnnn`` form, never both, so a row contributes to at most one of those
    stage populations. The cert entries keep their live-slice restriction; the
    interim axis keys on the form alone, which is the live channel's
    addressable population either way. The merits axis is a *projection* of the
    cert population rather than a third form — the rows whose grant opens a
    merits proceeding (:func:`fedcourtsai.corpus.opens_merits_proceeding`),
    keyed on the Term of the grant — so such a row feeds both a cert Term entry
    and a merits one, describing two different stages of the same case. A GVR
    or summary reversal is a grant that decides in the cert order itself, so it
    contributes no merits row: its vacatur is a cert-stage disposition, and
    pooling it would put a near-certain disturbance into the rate that scores
    merits forecasts, from a case no one was asked to predict.

    ``application_twins`` is the scan's
    :func:`corpus.duplicate_application_case_ids`: a row in it is a second row
    for an application number another row already carries, so it is tallied as
    a duplicate and joins no interim count, and the interim counts — and the
    base rate pooled from them — count each number once.
    """
    if row_is_live:
        year = corpus.scotus_term_year(row.docket_number)
        if year is not None:
            term_accs.setdefault(year, _TermAcc()).add(row)
    application_year = corpus.scotus_application_term_year(row.docket_number)
    if application_year is not None:
        interim_acc = interim_accs.setdefault(application_year, _InterimAcc())
        if row.case_id in application_twins:
            interim_acc.skip_duplicate()
        else:
            interim_acc.add(row)
    if corpus.opens_merits_proceeding(row) and row.date_cert_granted is not None:
        grant_year = october_term_year(row.date_cert_granted)
        acc = merits_accs.setdefault(grant_year, _MeritsAcc())
        if _judgment_rode_its_grant_order(row):
            acc.exclude()
        else:
            acc.add(row)


def _scan_corpus(corpus_db_path: Path, specs: tuple[_SectionSpec, ...]) -> _CorpusScan:
    """Stream every corpus row once, updating every slice the row belongs to.

    The corpus is millions of rows, so a published artifact gets **one pass**: each
    row is offered to each spec (court / live-slice / cert-stage / row filter), to
    the pack-wide totals, and to its October Term's accumulator. No row list is
    materialized and no per-section re-scan runs.
    """
    overall = _Slice()
    live_slice_totals = _Slice()
    # The corpus's own high-water mark, so an artifact can state its vintage
    # without reading a clock and stay a pure function of its input.
    corpus_through: date | None = None
    section_slices: tuple[defaultdict[str, _Slice], ...] = tuple(defaultdict(_Slice) for _ in specs)
    scoped_rows = [0] * len(specs)
    kept_rows = [0] * len(specs)
    term_accs: dict[int, _TermAcc] = {}
    interim_accs: dict[int, _InterimAcc] = {}
    merits_accs: dict[int, _MeritsAcc] = {}
    with corpus.connect_local_read(corpus_db_path) as conn:
        cursor_rows = corpus.live_cursor_rows(conn)
        application_twins = corpus.duplicate_application_case_ids(conn)
        for row in corpus.iter_rows(conn):
            overall.add(row)
            if row.last_pulled is not None and (
                corpus_through is None or row.last_pulled > corpus_through
            ):
                corpus_through = row.last_pulled
            row_is_live = corpus.is_live_slice(row)
            if row_is_live:
                live_slice_totals.add(row)
            for index, (spec, slices) in enumerate(zip(specs, section_slices, strict=True)):
                if spec.court is not None and row.court != spec.court:
                    continue
                if spec.live_slice and not row_is_live:
                    continue
                if spec.cert_stage and not corpus.is_modern_cert(row):
                    continue
                if spec.population is not None and not spec.population(row):
                    continue
                # Counted before the row filter: `scoped` is the section's whole
                # population, the denominator a narrowed section states its
                # coverage against.
                scoped_rows[index] += 1
                if spec.row_filter is not None and not spec.row_filter(row):
                    continue
                kept_rows[index] += 1
                keys = (
                    _bucket_keys(row, spec.group_by)
                    if spec.key_fn is None
                    else [spec.key_fn(row) or _NONE_KEY]
                )
                for key in keys:
                    slices[key].add(row)
            if row.court == "scotus":
                _accumulate_scotus_terms(
                    row, row_is_live, term_accs, interim_accs, merits_accs, application_twins
                )
    return _CorpusScan(
        specs=specs,
        corpus_through=corpus_through,
        overall=overall,
        live_slice=live_slice_totals,
        sections=section_slices,
        section_rows=tuple(
            _SectionRows(scoped, kept) for scoped, kept in zip(scoped_rows, kept_rows, strict=True)
        ),
        terms=term_accs,
        interim=interim_accs,
        merits=merits_accs,
        cursor_rows=cursor_rows,
    )


def _sections(
    specs: tuple[_SectionSpec, ...], scan: _CorpusScan | None = None
) -> list[StatPackSection]:
    """Roll a scan's accumulated slices into one :class:`StatPackSection` per spec.

    ``scan`` is ``None`` when no corpus is present: the sections still render as
    empty scaffolding from ``specs``, so an artifact's shape is stable whether the
    corpus is merely absent or present-but-empty. With a scan present its own
    ``specs`` win — a scan can only be described by the specs it accumulated
    under. Buckets sort by case count descending, then key, so ties order
    deterministically.
    """
    slice_maps: tuple[defaultdict[str, _Slice], ...] = (
        scan.sections if scan is not None else tuple(defaultdict(_Slice) for _ in specs)
    )
    if scan is not None:
        specs = scan.specs
    sections = []
    for spec, slices in zip(specs, slice_maps, strict=True):
        buckets = [entry.bucket(key) for key, entry in slices.items()]
        buckets.sort(key=lambda b: (-b.cases, b.key))
        sections.append(
            StatPackSection(
                title=spec.title,
                court=spec.court,
                cert_stage=spec.cert_stage,
                live_slice=spec.live_slice,
                weighted=spec.weighted,
                group_by=spec.group_by,
                buckets=buckets,
                scope_note=spec.scope_note,
            )
        )
    return sections


def cert_amicus_section(*, corpus_db_path: Path) -> StatPackSection:
    """The cert-stage amicus cut over the paid scored segment, built on its own.

    The same population, weighting and bucket rollup as the relist and CVSG
    cuts beside it in the statpack, over one streamed pass, for a reader that
    wants the cut without the rest of the pack; an absent corpus yields the
    empty section.
    """
    specs = (_CERT_BY_AMICUS_PAID,)
    if not corpus_db_path.exists():
        return _sections(specs)[0]
    return _sections(specs, _scan_corpus(corpus_db_path, specs))[0]


def _authorship_section(corpus_db_path: Path) -> StatPackAuthorship | None:
    """The authorship section, off the per-opinion record the blob holds."""
    with corpus.connect_local_read(corpus_db_path) as conn:
        return authorship_section(conn)


def _justice_votes_section(corpus_db_path: Path) -> StatPackJusticeVotes | None:
    """The per-Justice merits votes section, off the merits lineups the blob holds."""
    with corpus.connect_local_read(corpus_db_path) as conn:
        return justice_votes_section(conn)


def build_statpack(*, corpus_db_path: Path) -> StatPack:
    """Roll the whole corpus into a base-rate statpack, or the empty pack if it is absent.

    Deterministic and offline — a pure function of the corpus — so reruns reproduce it
    byte for byte. Mirrors ``fedcourts backtest`` / ``leaderboard``: an absent corpus
    (run before a corpus pull) yields the empty zero-count pack rather than an error.

    Two populations, kept apart by section flags: the full-corpus overview
    (bulk import included) for composition context, and the live-slice cert
    cuts + per-Term entries the predict/evaluate prompts anchor on. The ``terms``
    array iterates the union of row-derived Terms and cursor-table Terms, so a
    Term the walkers have probed but not yet populated still shows its census.
    Two more populations ride beside them as their own stage sections: the
    interim application docket (``interim``), present only once the corpus
    holds application rows, and the granted-merits cohort (``merits``), present
    only once a row carries a parsed merits judgment. The per-opinion record
    rides beside them as the authorship section, present once it holds an
    argued decision, and the merits lineups as the per-Justice votes section,
    present once one is complete.
    """
    if not corpus_db_path.exists():
        return StatPack(sections=_sections(_STATPACK_SECTIONS))
    scan = _scan_corpus(corpus_db_path, _STATPACK_SECTIONS)
    overall = scan.overall
    live_slice_totals = scan.live_slice
    term_accs = scan.terms
    sections = _sections(_STATPACK_SECTIONS, scan)
    census = _census(scan.cursor_rows)
    term_years = sorted({*term_accs, *(term for term, _ in census)}, reverse=True)
    total = overall.bucket("")
    live_total = live_slice_totals.bucket("")
    census_values = [filings for filings, _ in census.values()]
    return StatPack(
        corpus_rows=overall.cases,
        resolved=total.resolved,
        open=total.open,
        machine_readable_resolved=overall.machine_readable_resolved,
        dated_resolved=overall.dated_resolved,
        overall=total,
        timing=overall.timing(),
        coverage=StatPackCoverage(
            live_slice_rows=live_slice_totals.cases,
            live_slice_resolved=live_total.resolved,
            census_filings=sum(census_values) if census_values else None,
        ),
        sections=sections,
        terms=[_term_entry(year, term_accs.get(year), census) for year in term_years],
        interim=_interim_section(scan.interim),
        merits=_merits_section(scan.merits),
        authorship=_authorship_section(corpus_db_path),
        justice_votes=_justice_votes_section(corpus_db_path),
    )


def _docket_term_entry(
    year: int, acc: _TermAcc | None, census: dict[tuple[int, FeeClass], tuple[int, bool]]
) -> DocketPackTerm:
    """Assemble one Term's docket-pack census, pooling the paid and IFP streams.

    ``filings`` sums the two streams' censuses (``None`` only when neither has
    been probed) and ``complete`` holds when every **probed** stream reached its
    observed frontier. An unprobed stream is absent from the sum and cannot make
    ``complete`` false, so a Term walked on one stream alone can read complete
    over a census that covers half the docket — read ``filings`` alongside it.
    ``acc`` is ``None`` for a cursor-only Term — probed, nothing ingested — which
    still appears with zero counts so the coverage gap is visible.
    """
    probed = [census[(year, fee)] for fee in (FeeClass.paid, FeeClass.ifp) if (year, fee) in census]
    acc = acc or _TermAcc()
    raw = acc.overall.bucket("")
    weighted = acc.overall.bucket("")
    grant_days = sorted(acc.grant_days)
    family_rate = _grant_family_share(weighted)
    return DocketPackTerm(
        term=year,
        filings=sum(filings for filings, _ in probed) if probed else None,
        complete=bool(probed) and all(complete for _, complete in probed),
        ingested=acc.overall.cases,
        resolved=raw.resolved,
        weighted_resolved=weighted.resolved,
        est_grant_rate=family_rate,
        est_grant_family_rate=family_rate,
        dispositions=weighted.dispositions,
        grants=acc.grants,
        median_days_to_grant=_nearest_rank(grant_days, 0.5) if grant_days else None,
        dated_grants=len(grant_days),
    )


def _topic_support(scan: _CorpusScan, index: int) -> list[QpTopicSupport]:
    """Raw rows per bucket of the topic cut at ``index``, reference-sourced beside them.

    The cut's reference-only counter is the spec right after it. Raw rows come
    from the same pass as the table, whose `n=` is a count of resolved rows
    from that pass too. The reference-sourced share
    rides along per bucket because it is not uniform across them.
    """
    reference_slices = scan.sections[index + 1]
    return [
        QpTopicSupport(
            label=cast(QpTopicLabel, key),
            rows=entry.cases,
            reference_rows=(reference_slices[key].cases if key in reference_slices else 0),
        )
        for key, entry in sorted(
            scan.sections[index].items(), key=lambda item: (-item[1].cases, item[0])
        )
        if key != _NONE_KEY
    ]


def _docket_qp_topics(
    labels: QpTopicLabels, scan: _CorpusScan, built: list[StatPackSection], index: int
) -> DocketPackQpTopics | None:
    """The petition topic cut at ``index``, with its provenance, or ``None`` if it matched no row.

    A cut that matched no row publishes nothing: labels produced against a
    different corpus vintage would otherwise render an empty table *and* drop
    the gap bullet, which is the one state a reader most needs it in.
    """
    rows = scan.section_rows[index]
    if not rows.kept:
        return None
    reference_rows = scan.section_rows[index + 1].kept
    frame = _qp_frame(labels)
    return DocketPackQpTopics(
        labeler=labels.labeler,
        batches=len(labels.batches),
        reference_rows=reference_rows,
        # The newest batch's frame, beside the prose that divides by it.
        frame_rows=frame.rows if frame is not None else None,
        agree=labels.agreement.overall_agree,
        n=labels.agreement.overall_n,
        floor=labels.agreement.floor,
        uncovered=labels.agreement.uncovered,
        labeled_cases=labels.cases,
        matched_cases=rows.kept,
        # A rate the artifact withheld is a label the reference set cannot
        # measure, so the bucket it names is uncertified by the headline
        # figure — the one thing the table itself cannot show.
        unmeasured_labels=[row.label for row in labels.agreement.per_label if row.rate is None],
        support=_topic_support(scan, index),
        # The scope note is set here rather than on the spec because its numbers
        # are the scan's: how many rows carry a label is not known until the rows
        # have been walked. With a frame the note measures the labeled share of
        # it, without one it bounds it.
        section=built[index].model_copy(
            update={"scope_note": _qp_topic_scope_note(rows, reference_rows, frame)}
        ),
    )


def _docket_application_topics(
    labels: QpTopicApplicationLabels,
    scan: _CorpusScan,
    built: list[StatPackSection],
    index: int,
) -> DocketPackApplicationTopics | None:
    """The application topic cut at ``index``, on the petition cut's terms."""
    rows = scan.section_rows[index]
    if not rows.kept:
        return None
    reference_rows = scan.section_rows[index + 1].kept
    frame = _qp_frame(labels)
    docket_only = scan.section_rows[index + 2].kept
    return DocketPackApplicationTopics(
        labeler=labels.labeler,
        batches=len(labels.batches),
        reference_rows=reference_rows,
        frame_rows=frame.rows if frame is not None else None,
        agree=labels.agreement.overall_agree,
        n=labels.agreement.overall_n,
        floor=labels.agreement.floor,
        uncovered=labels.agreement.uncovered,
        labeled_cases=labels.cases,
        matched_cases=rows.kept,
        docket_only_cases=docket_only,
        unmeasured_labels=[row.label for row in labels.agreement.per_label if row.rate is None],
        support=_topic_support(scan, index),
        section=built[index].model_copy(
            update={
                "scope_note": _application_topic_scope_note(
                    rows, reference_rows, docket_only, frame
                )
            }
        ),
    )


def _docket_petition_docket_topics(
    labels: QpTopicPetitionDocketLabels,
    scan: _CorpusScan,
    built: list[StatPackSection],
    index: int,
    superseded: int,
) -> DocketPackPetitionDocketTopics | None:
    """The docket-read petition topic cut at ``index``, on the petition cut's terms."""
    rows = scan.section_rows[index]
    if not rows.kept:
        return None
    reference_rows = scan.section_rows[index + 1].kept
    # Read off the ledger without the containment guard the other frames use: a
    # labeled petition leaves this frame when its questions are stored and its
    # row stays, so an artifact larger than its newest frame is a state the file
    # can hold, and the scope note words the pair accordingly.
    newest = labels.batches[-1] if labels.batches else None
    frame = (
        _QpFrame(
            batch=newest.batch,
            rows=newest.frame_rows,
            labeled=labels.cases,
            reference=sum(1 for entry in labels.entries if entry.source == "reference"),
        )
        if newest is not None and newest.frame_rows is not None
        else None
    )
    # A label the reference block holds no row for has no per-label entry at
    # all, so the buckets it publishes are as unmeasured as one whose rate was
    # withheld; both are named.
    per_label = {row.label for row in labels.agreement.per_label}
    unmeasured = [row.label for row in labels.agreement.per_label if row.rate is None] + [
        entry.label for entry in _topic_support(scan, index) if entry.label not in per_label
    ]
    return DocketPackPetitionDocketTopics(
        labeler=labels.labeler,
        batches=len(labels.batches),
        reference_rows=reference_rows,
        frame_rows=frame.rows if frame is not None else None,
        agree=labels.agreement.overall_agree,
        n=labels.agreement.overall_n,
        floor=labels.agreement.floor,
        uncovered=labels.agreement.uncovered,
        labeled_cases=labels.cases,
        superseded_cases=superseded,
        matched_cases=rows.kept,
        unmeasured_labels=unmeasured,
        support=_topic_support(scan, index),
        section=built[index].model_copy(
            update={
                "scope_note": _petition_docket_topic_scope_note(
                    rows, reference_rows, superseded, frame
                )
            }
        ),
    )


def _mix_stage(
    stage: Literal["cert", "merits", "cert-docket-only", "interim"],
    vocabulary: Literal["qp-topic-v0", "qp-topic-v1", "qp-topic-v2"],
    counts: Mapping[str, tuple[int, int]],
    scope_note: str,
) -> TopicMixStage | None:
    """One stage of the topic mix from per-label (counted, raw) pairs, or ``None`` if empty.

    ``classified_share`` divides by the stage's cases outside ``unclassifiable``.
    It is a companion to ``share``, never a replacement: whether a row names a
    subject at all depends on what the labeler had to read, so the classified
    mix is no closer to the docket's subject mix than the full one.
    """
    total = sum(cases for cases, _ in counts.values())
    if total == 0:
        return None
    classified = sum(cases for label, (cases, _) in counts.items() if label != "unclassifiable")
    shares = [
        TopicMixShare(
            label=cast(QpTopicLabel, label),
            cases=cases,
            share=cases / total,
            classified_share=(
                cases / classified if classified and label != "unclassifiable" else None
            ),
            rows=raw,
        )
        for label, (cases, raw) in sorted(counts.items(), key=lambda item: (-item[1][0], item[0]))
        if cases > 0
    ]
    return TopicMixStage(
        stage=stage,
        vocabulary=vocabulary,
        cases=total,
        rows=sum(raw for _, raw in counts.values()),
        shares=shares,
        scope_note=scope_note,
    )


def _merits_scope_note(rows: int, granted: int, frame: _QpFrame | None) -> str:
    """The caveat beside the merits column: labeled grants, of every plenary grant in scope.

    The reference block holds every questions-presented-bearing grant it could
    reach, so while the petition frame accrues the labeled grants are mostly
    reference rows and the drawn ones wait on their batch; once the frame is
    labeled out, what is missing is the grants with no stored
    questions-presented text, which is concentrated in the Terms before
    coverage begins. The note says which of the two states it is in.
    """
    complete = frame is not None and frame.labeled >= frame.rows
    gap = (
        "The labeling frame was fully labeled when its newest batch landed, so the missing "
        "grants are those with no stored questions-presented text."
        if complete
        else "The petition frame is still being labeled, so the missing grants are both those "
        "with no stored questions-presented text and those whose batch has not come up; "
        "reference-set grants are in every batch, so they are over-represented until it clears."
    )
    return (
        f"Granted QP-bearing petitions only — {rows} labeled grant(s) of the {granted} plenary "
        "grant(s) in the cert scope; primaries only; not docket-representative. Plenary review "
        "here is the `granted` disposition, which takes in probable jurisdiction noted on a "
        "direct appeal and leaves out GVRs recorded as such (a few older merits GVRs still "
        f"carry `granted`). {gap} Questions-presented coverage is zero before Term 2023 and "
        "uneven after, so this mix is weighted toward the Terms with stored texts and is not "
        "the merits docket's."
    )


def _topic_mix(
    qp_topics: DocketPackQpTopics | None,
    application_topics: DocketPackApplicationTopics | None,
    scan: _CorpusScan,
    *,
    qp_index: int | None,
    application_index: int | None,
    petition_docket: tuple[DocketPackPetitionDocketTopics, int] | None = None,
    frame: _QpFrame | None,
    by_disposition: StatPackSection,
) -> DocketPackTopicMix | None:
    """The share of labeled cases in each topic, stage by stage, off the cuts already built.

    ``qp_index`` and ``application_index`` are each cut's position in the scan,
    passed explicitly because a gate-passing artifact can still publish no cut;
    ``petition_docket`` is the docket-read cut with its position, or ``None``
    where it published nothing.
    Every count is the count its own section publishes — a count of rows, as
    in every section here — so a stage's share can be checked against the table it
    summarizes, and each stage carries the raw rows beside it. Cert is every
    petition labeled from its questions; merits is the subset the Court granted
    plenary review; cert-docket-only is every petition labeled from its docket
    alone, a column of its own because those rows are in neither of the first
    two and were read from other inputs; interim is every labeled application.
    Each stage carries its own section's whole scope string, because a share
    lifted from the summary must keep its caveat with it.
    """
    stages: list[TopicMixStage] = []
    if qp_topics is not None and qp_index is not None:
        slices = scan.sections[qp_index]
        cert = {
            key: (entry.cases, entry.cases) for key, entry in slices.items() if key != _NONE_KEY
        }
        merits = {
            key: (entry.labels["granted"], entry.labels["granted"])
            for key, entry in slices.items()
            if key != _NONE_KEY
        }
        granted = next((b.cases for b in by_disposition.buckets if b.key == "granted"), 0)
        merits_rows = sum(raw for _, raw in merits.values())
        candidates = (
            _mix_stage("cert", "qp-topic-v0", cert, qp_topics.section.scope_note or ""),
            _mix_stage(
                "merits", "qp-topic-v0", merits, _merits_scope_note(merits_rows, granted, frame)
            ),
        )
        stages += [stage for stage in candidates if stage is not None]
    if petition_docket is not None:
        petition_docket_topics, petition_docket_index = petition_docket
        slices = scan.sections[petition_docket_index]
        docket_only = {
            key: (entry.cases, entry.cases) for key, entry in slices.items() if key != _NONE_KEY
        }
        docket_only_stage = _mix_stage(
            "cert-docket-only",
            "qp-topic-v2",
            docket_only,
            petition_docket_topics.section.scope_note or "",
        )
        if docket_only_stage is not None:
            stages.append(docket_only_stage)
    if application_topics is not None and application_index is not None:
        slices = scan.sections[application_index]
        interim = {
            key: (entry.cases, entry.cases) for key, entry in slices.items() if key != _NONE_KEY
        }
        interim_stage = _mix_stage(
            "interim", "qp-topic-v1", interim, application_topics.section.scope_note or ""
        )
        if interim_stage is not None:
            stages.append(interim_stage)
    return DocketPackTopicMix(stages=stages) if stages else None


def build_docket_pack(
    *,
    corpus_db_path: Path,
    qp_topics_path: Path | None = None,
    qp_topics_applications_path: Path | None = None,
    qp_topics_petition_dockets_path: Path | None = None,
) -> DocketPack:
    """Roll the corpus into the court-facing docket pack, or the empty pack if absent.

    The same streamed pass and the same section machinery as
    :func:`build_statpack`, over :data:`_DOCKET_SECTIONS` — the docket-composition
    cuts plus the fee-class split, without the salience band — and a per-Term
    census that pools the fee streams and drops the salience segments. Nothing
    here reads a prediction, an evaluation, or the leaderboard. Deterministic and
    offline, so reruns reproduce it byte for byte.

    ``qp_topics_path`` names a ``qp-topic-v0`` labels artifact. A gate-passing one
    adds the question-presented topic cut, carrying that run's labeler and measured
    agreement; absent, or below the gate, the pack omits the cut and the
    rendered document names it among the gaps instead. ``gate_passed`` is re-read
    here rather than assumed from the file's existence: ``fedcourts qp-topics``
    declines to *write* a failing run, but the artifact records the flag either
    way, and a hand-copied file is the case that flag exists for.

    One further condition ``docs/qp-topic.md`` sets on publication is **not**
    enforced here and cannot be: no cut may publish until the reference set's
    denial- and GVR-stratified supplement block exists and has been covered by a
    scored labeling run, which is a property of the reference set that nothing in
    the labels artifact records — a run's ``uncovered`` count is over whatever
    reference set it was handed, not over a named block.

    ``qp_topics_applications_path`` names the ``qp-topic-v1`` application labels
    artifact, read on the same terms: a gate-passing one adds the emergency
    application topic cut, measured against the application reference block and
    published apart from the petition cut.

    ``qp_topics_petition_dockets_path`` names the ``qp-topic-v2`` docket-read
    petition labels artifact, read on the same terms: a gate-passing one adds
    the topic cut of petitions with no stored questions, measured against the
    docket-only petition reference block. It is a cut of its own and shares no
    row with the question-presented cut: a petition the published
    question-presented cut labels is counted there and left out here.
    Whichever of the three backs a cut, :func:`_topic_mix` summarizes it stage
    by stage. The
    cell workflows also delete ``data/qp-topics/`` before an agent starts, so a
    pack regenerated inside a cell's checkout omits the cut by construction rather
    than by regression.
    """
    # Read after the corpus check: the documented behaviour with no corpus is the
    # empty pack, and a corrupt labels file must not turn that into an error.
    if not corpus_db_path.exists():
        return DocketPack(sections=_sections(_DOCKET_SECTIONS))
    labels = (
        read_model(qp_topics_path, QpTopicLabels)
        if qp_topics_path is not None and qp_topics_path.is_file()
        else None
    )
    if labels is not None and not labels.agreement.gate_passed:
        labels = None
    application_labels = (
        read_model(qp_topics_applications_path, QpTopicApplicationLabels)
        if qp_topics_applications_path is not None and qp_topics_applications_path.is_file()
        else None
    )
    if application_labels is not None and not application_labels.agreement.gate_passed:
        application_labels = None
    docket_labels = (
        read_model(qp_topics_petition_dockets_path, QpTopicPetitionDocketLabels)
        if qp_topics_petition_dockets_path is not None and qp_topics_petition_dockets_path.is_file()
        else None
    )
    if docket_labels is not None and not docket_labels.agreement.gate_passed:
        docket_labels = None
    # The label read from a petition's questions is the one published where both
    # files label it, so the docket-read cut leaves out every case the published
    # questions cut holds. A questions artifact below its gate publishes no
    # label, so it takes no row out of the docket-read cut.
    question_labeled = (
        frozenset(entry.case_id for entry in labels.entries) if labels is not None else frozenset()
    )
    # Each topic cut and its reference-only counter are appended after the docket
    # sections, so the scan's per-spec parallel arrays keep the docket sections at
    # their own indices. The counters are not sections: they are dropped before
    # the pack is assembled.
    topic_specs: list[_SectionSpec] = []
    # Each cut's position in the scan, fixed by which artifacts passed their gate
    # rather than by which cuts published: a gate-passing artifact that matches
    # no row still holds its slots.
    qp_index: int | None = None
    application_index: int | None = None
    petition_docket_index: int | None = None
    if labels is not None:
        qp_index = len(_DOCKET_SECTIONS) + len(topic_specs)
        topic_specs += [_qp_topic_spec(labels), _qp_topic_reference_spec(labels)]
    if application_labels is not None:
        application_index = len(_DOCKET_SECTIONS) + len(topic_specs)
        topic_specs += list(_application_topic_specs(application_labels))
    if docket_labels is not None:
        petition_docket_index = len(_DOCKET_SECTIONS) + len(topic_specs)
        topic_specs += list(_petition_docket_topic_specs(docket_labels, question_labeled))
    specs = (*_DOCKET_SECTIONS, *topic_specs)
    scan = _scan_corpus(corpus_db_path, specs)
    built = _sections(specs, scan)
    sections = built[: len(_DOCKET_SECTIONS)]
    qp_topics: DocketPackQpTopics | None = None
    application_topics: DocketPackApplicationTopics | None = None
    petition_docket_topics: DocketPackPetitionDocketTopics | None = None
    if labels is not None and qp_index is not None:
        qp_topics = _docket_qp_topics(labels, scan, built, qp_index)
    if application_labels is not None and application_index is not None:
        application_topics = _docket_application_topics(
            application_labels, scan, built, application_index
        )
    if docket_labels is not None and petition_docket_index is not None:
        petition_docket_topics = _docket_petition_docket_topics(
            docket_labels,
            scan,
            built,
            petition_docket_index,
            sum(1 for entry in docket_labels.entries if entry.case_id in question_labeled),
        )
    topic_mix = _topic_mix(
        qp_topics,
        application_topics,
        scan,
        qp_index=qp_index,
        application_index=application_index,
        petition_docket=(
            (petition_docket_topics, petition_docket_index)
            if petition_docket_topics is not None and petition_docket_index is not None
            else None
        ),
        frame=_qp_frame(labels) if labels is not None else None,
        by_disposition=sections[_DOCKET_SECTIONS.index(_CERT_BY_DISPOSITION)],
    )
    census = _census(scan.cursor_rows)
    term_years = sorted({*scan.terms, *(term for term, _ in census)}, reverse=True)
    total = scan.overall.bucket("")
    live_total = scan.live_slice.bucket("")
    census_values = [filings for filings, _ in census.values()]
    return DocketPack(
        corpus_through=scan.corpus_through,
        corpus_rows=scan.overall.cases,
        resolved=total.resolved,
        open=total.open,
        coverage=StatPackCoverage(
            live_slice_rows=scan.live_slice.cases,
            live_slice_resolved=live_total.resolved,
            census_filings=sum(census_values) if census_values else None,
        ),
        sections=sections,
        terms=[_docket_term_entry(year, scan.terms.get(year), census) for year in term_years],
        qp_topics=qp_topics,
        application_topics=application_topics,
        petition_docket_topics=petition_docket_topics,
        topic_mix=topic_mix,
    )


# How many buckets a section's Markdown table shows; the JSON carries them all.
# Sized for the state-court originating-court cut, whose long tail is real data
# but unreadable as a table.
_MARKDOWN_BUCKETS = 25


def _scope_line(section: StatPackSection) -> str:
    """The self-describing scope sentence(s) under a section heading.

    Composed from the section's own flags, then followed verbatim by
    ``scope_note`` where the section carries one — the seam for scope the flags
    cannot express, so a cut with a mandatory population caveat states it here
    rather than in a renderer branch of its own.
    """
    scope = "all courts" if section.court is None else section.court
    if section.cert_stage:
        scope += ", modern discretionary-cert dockets"
    if section.live_slice:
        scope += ", live/historical slice"
    else:
        scope += "; includes the frozen bulk import"
    scope += "; counts are stored rows, each counted once"
    sentences = [f"Scope: {scope}."]
    if section.scope_note is not None:
        sentences.append(section.scope_note)
    return "_" + " ".join(sentences) + "_"


def _section_tables(sections: list[StatPackSection], *, sample_size: bool = False) -> list[str]:
    """One heading, scope line, and capped Markdown table per curated breakdown.

    Shared by both published base-rate artifacts, so a section computed for each
    renders identically. ``sample_size`` appends the base rate's denominator to
    the cell, so a rate quoted out of the table keeps the count it was computed
    over. That denominator renders as ``n=`` on every section and is a count of
    resolved rows, whatever the section's ``weighted`` flag says.
    """
    lines: list[str] = []
    for section in sections:
        lines += [
            "",
            f"## {section.title}",
            _scope_line(section),
            "",
            f"| {section.group_by} | cases | resolved | open | base rate (resolved) |",
            "| --- | --: | --: | --: | --- |",
        ]
        if not section.buckets:
            lines.append("| _(none)_ | 0 | 0 | 0 | — |")
        for bucket in section.buckets[:_MARKDOWN_BUCKETS]:
            key = bucket.key or "—"
            rate = _disposition_summary(bucket)
            if sample_size and bucket.dispositions:
                rate += f" (n={bucket.resolved})"
            lines.append(f"| {key} | {bucket.cases} | {bucket.resolved} | {bucket.open} | {rate} |")
        overflow = len(section.buckets) - _MARKDOWN_BUCKETS
        if overflow > 0:
            lines.append(f"| _… {overflow} more bucket(s) in the JSON_ | | | | |")
    return lines


def render_statpack_markdown(
    pack: StatPack, *, markdown_terms: int | None = None, interim_lookback_terms: int = 0
) -> str:
    """Render a :class:`StatPack` as a publishable Markdown document.

    Leads with headline counts, the overall base rate, coverage, and decision
    timing; then one table per curated breakdown (capped per section — the JSON
    carries every bucket) and the per-Term live-slice detail table for the most
    recent Terms, with the stage sections last (the interim docket, then the
    merits cohort) — each rendered only when the pack carries it.
    Deterministic; safe on the empty pack (renders a one-line note).

    ``markdown_terms`` caps that per-Term detail; ``0`` renders every Term, and
    ``None`` takes :class:`~fedcourtsai.config.StatpackConfig`'s *field* default —
    not the value in ``config/tracking.yaml``, which only the CLI seam reads, so
    this function stays a pure function of its arguments. The cap is not merely
    cosmetic: this document is the surface the predict and evaluate prompts send
    agents to anchor on, so it bounds the forward stratum's segment base-rate
    window as instructed — the counterpart of
    ``salience.base_rate_lookback_terms``, which bounds the same window in code
    for the cert back-test. Both per-Term captions state the rendered window, so a
    truncation is visible to the agent reading the table.

    ``interim_lookback_terms`` is the window the interim applicant-class table
    pools over before the interim window's own Term (``0`` = unbounded): the CLI
    seam passes ``salience.base_rate_lookback_terms``, the window the scored
    interim pool reads, so the table pools what that yardstick pools."""
    lines = ["# Corpus statpack", ""]
    if pack.corpus_rows == 0:
        lines.append("_Empty — no corpus present. Regenerated once a corpus is available._")
        return "\n".join(lines) + "\n"

    dated_share = (
        f" ({_pct(pack.dated_resolved / pack.machine_readable_resolved)})"
        if pack.machine_readable_resolved
        else ""
    )
    census = (
        f"{pack.coverage.census_filings} docketed filing(s) across the walked Terms "
        + "(exact for docketed numbers, a slight upper bound on real petitions — "
        + "withheld serials still count)"
        if pack.coverage.census_filings is not None
        else "no Term census yet"
    )
    lines += [
        f"**{pack.corpus_rows}** case(s): {pack.resolved} resolved, {pack.open} open.",
        "",
        f"**Live/historical slice:** {pack.coverage.live_slice_rows} case(s), "
        f"{pack.coverage.live_slice_resolved} resolved — the polled population the "
        f"live-slice sections below draw from. It also carries the interim "
        f"application rows, which no cert section aggregates, so a cert section's "
        f"denominator can sit below this count; {census}.",
        "",
        f"**Overall base rate (resolved):** {_disposition_summary(pack.overall)}",
        "",
        f"**Dated share:** {pack.dated_resolved} of {pack.machine_readable_resolved} "
        f"machine-readable resolved case(s) carry a resolution date{dated_share} — "
        "the slice the time-masked replay clock can anchor.",
        "",
        f"**Filing → decision timing:** {_timing_summary(pack.timing)}",
        "",
        "_Scope: docket **termination**, every court and both SCOTUS docket forms "
        + "pooled — cert petitions beside emergency applications, whose lifespans "
        + "differ by orders of magnitude. The mixture follows which rows carry a "
        + "`date_decided` at all, so it tracks ingestion coverage rather than a "
        + "chosen population, and the headline moves as coverage does. Read a "
        + "petition-timing question off the per-Term table below, which keys on "
        + "the cert-stage resolution date instead._",
    ]
    lines += _section_tables(pack.sections)
    if pack.terms:
        # `0` means every Term, so it must branch — `pack.terms[:0]` is empty. A
        # negative cap would invert the truncation (dropping the *oldest* Term);
        # `ge=0` guards the config path, and this guards a direct caller.
        window = markdown_terms if markdown_terms is not None else StatpackConfig().markdown_terms
        shown = pack.terms[: max(0, window)] if window > 0 else list(pack.terms)
        lines += [
            "",
            "## SCOTUS cert petitions by Term",
            "_Live/historical slice; counts of stored rows, each counted once. Most recent "
            + f"{len(shown)} of {len(pack.terms)} Term(s); the JSON artifact carries every Term "
            + "and the per-fee-class detail. The filings column is exact for docketed numbers and "
            + "a slight upper bound on real petitions — withheld serials still count — and "
            + "is not nested with `ingested`, which can exceed it._",
            "",
            (
                "| Term | filings (paid/IFP) | ingested | resolved | base rate "
                + "| grant rate | grants | median days | complete |"
            ),
            "| --- | --- | --: | --: | --- | --- | --: | --: | --- |",
        ]
        for entry in shown:
            lines.append(_term_row(entry))
        # The disposition split in the `base rate` column separates `granted`
        # from `gvr`, so the comparability caveat rides directly under the table
        # that prints it — the same text the docket pack carries.
        lines += ["", _GVR_SPLIT_CAVEAT]
        bands = salience_bands()
        version = next((t.salience_version for t in shown if t.salience_version), SALIENCE_VERSION)
        lines += [
            "",
            f"### Segment base rate by salience band ({version})",
            (
                "_Paid scored-segment grant rate per band, this Term's live slice only "
                "(stored rows, each counted once); the leakage-safe base rate the predict prompt "
                "is designed to anchor on and the evaluator will score skill against. `n` is the "
                "resolved denominator. The bracketed `reached` figure is the same band on a "
                "**risk-set** denominator — every petition that ever reached the band, not "
                "only those that ended in it — which is the rate a live petition actually "
                "faces, since a band only ever strengthens. **Which figure is scored depends "
                "on how the band was obtained**: a cell carrying a band frozen at prediction "
                "is scored against the bracketed one, because that is the population it was "
                "in; a cell without one falls back to its terminal band and the leading "
                "figure, which at least agrees with it. A risk set follows each petition's "
                "own **reachable** ladder, not this row's left-to-right order: where the "
                "vocabulary interleaves a fixed-at-filing caption class among the trajectory "
                "tiers (`federal`, `state`), a private petitioner is in no caption band's "
                "risk set and a state one is in none of `federal`'s, `elevated`'s or "
                "`baseline`'s. So the "
                "bracketed denominators are cumulative **down one class's own bands** and a "
                "**partition across** classes: each class's weakest reachable band carries "
                "that whole class, and those class floors together carry the scored segment. "
                "So the weakest band's bracketed figure is that class's own grant rate, not "
                "the whole segment's, and a band with nothing reachable above it shows its "
                "two figures coinciding. "
                f"Most recent {len(shown)} of {len(pack.terms)} Term(s) — "
                "pooling a band over the rows below is bounded by what this table renders._"
            ),
            "",
            "| Term | " + " | ".join(bands) + " |",
            "| --- | " + " | ".join("---" for _ in bands) + " |",
        ]
        for entry in shown:
            lines.append(_term_segment_row(entry, bands))
        lines += [
            "",
            (
                "_Replay/backtest cells: your anchoring clock is "
                + "`record/context.json`'s `decided_before`, an October Term — anchor only "
                + "on Term rows strictly preceding it, because later Terms post-date what "
                + "you are allowed to know. These rows are keyed on the **docket-number** "
                + "Term, so your own Term's row already contains your case._"
            ),
        ]
    if pack.interim is not None:
        lines += _interim_lines(pack.interim)
        lines += _interim_applicant_lines(pack, interim_lookback_terms)
    if pack.merits is not None:
        lines += _merits_lines(pack.merits)
    if pack.justice_votes is not None:
        lines += _justice_votes_lines(pack.justice_votes)
    return "\n".join(lines) + "\n"


def _interim_lines(interim: StatPackInterim) -> list[str]:
    """The interim-docket section of the statpack Markdown.

    Rendered only when the pack carries the section, i.e. once the corpus holds
    application rows. Raw counts with the substantive-only rate discipline the
    schema states; the caption carries the interpretation contract so a quoted
    figure cannot shed it.
    """
    lines = [
        "",
        "## The interim docket (applications)",
        (
            "_SCOTUS application dockets (`YYAnnn` — stays, injunctions, vacaturs, and the "
            + "time-extension requests that dominate the docket), split by application-Term "
            + "year; raw counts of application **numbers**: a number "
            + "the corpus stores under two case ids counts once, at its lowest-docket-id row "
            + "among those the live channel observed (parsed or live-polled), or among all "
            + "of them where none was. The rows below **ground the interim "
            + "stage's scored base rate**: an application cell is scored against the grant "
            + "rate pooled over the resolved substantive slice of application-Terms strictly "
            + "before its own, unweighted, and only where that pooled sample clears the "
            + "pre-registered per-pool floor "
            + f"(`INTERIM_BASE_RATE_MIN_RESOLVED` = {INTERIM_BASE_RATE_MIN_RESOLVED}); below "
            + "it there is no baseline and no substitute — not this table's pack-level rate, "
            + "which contains the case's own Term, and not one Term's alone "
            + "(docs/salience.md). Extensions are counted so their dominance stays visible, "
            + "but they never pool into any rate. Five caveats travel with the number "
            + "wherever it is quoted: resolved means a machine-matched interim disposition, "
            + "so the resolved slice is selected for machine-matchable resolution text and "
            + "an unmatched resolution stays visibly unresolved rather than entering any "
            + "denominator; withdrawn/dismissed resolutions count as ungranted; a mixed "
            + "partial disposition reads denial-first; **parse coverage is uneven across "
            + "Terms** (`unparsed` below), so a pooled rate blends a Term the poller "
            + "covered fully with one it reached only in part; and the **scored population "
            + "is narrower than the pooled one** — the interim reserve fills its slots in "
            + "escalation-ladder order, so a predicted application sits systematically "
            + "higher on those rungs than this cohort, and interim skill against this rate "
            + "is not by itself evidence of forecast skill (docs/salience.md). This is not "
            + "a salience-band product and carries no salience version. "
            + "The escalation-signal columns count over **all** substantive applications in "
            + "the slice, pending ones included — so their denominator is not the resolved "
            + "count beside them, and they are right-censored rather than terminal. They "
            + "also read each row **as at its last poll**: the columns max-latch, the "
            + "application rotation re-polls only unresolved applications, and a resolved "
            + "row's values are final — so a Term's columns are only as uniform as the "
            + "poll recency of the rows behind them. No rate "
            + "here conditions on them; the as-at-prediction values a conditioned rate would "
            + "need live on the cells' own frozen contexts. "
            + "Replay/backtest cells: the cert Term tables' self-selection rule applies here "
            + "too — anchor only on Term rows strictly preceding `record/context.json`'s "
            + "`decided_before`, an October Term._"
        ),
        "",
        f"**{interim.applications}** application(s): {interim.extension} extension, "
        f"{interim.substantive} substantive, {interim.unknown} unknown ask, "
        f"{interim.unparsed} never parsed.",
        "",
        f"**Substantive slice:** {interim.substantive_resolved} resolved, "
        f"{interim.substantive_granted} granted — grant rate {_interim_rate(interim)}. "
        f"Escalation signals: response requested {interim.response_requested}, "
        f"referred to the Court {interim.referred_to_court}, "
        f"with amicus {interim.with_amicus}.",
        "",
        (
            "| Term | applications | extension | substantive | unknown | unparsed "
            + "| resolved (subst.) | granted | grant rate | resp. requested | referred | amicus |"
        ),
        "| --- | --: | --: | --: | --: | --: | --: | --: | --- | --: | --: | --: |",
    ]
    lines += [_interim_term_row(entry) for entry in interim.terms]
    return lines


def _interim_applicant_lines(pack: StatPack, lookback_terms: int) -> list[str]:
    """The interim applicant-class table: the scored pool's Terms, split by applicant.

    Pools the per-Term ``applicant_cuts`` for an application docketed in the
    section's newest Term, over the Terms and vocabulary the scored interim pool
    reads (:func:`~fedcourtsai.pipeline.base_rates.interim_applicant_cut_pool`),
    with each class's and each marking's margin beside the cells. A cell or
    margin below :data:`INTERIM_APPLICANT_CUT_MIN_RESOLVED` shows its resolved
    count and no rate. Nothing renders for a pack whose Terms carry no cut.
    """
    interim = pack.interim
    if interim is None or not interim.terms or interim.terms[0].applicant_cuts is None:
        return []
    term = interim.terms[0].term
    pooled = interim_applicant_cut_pool(term, pack, lookback_terms=lookback_terms)
    windowed = term >= INTERIM_WINDOW_FROM_TERM
    span = INTERIM_LOOKBACK_TERMS if windowed else lookback_terms
    window = (
        f"the {span} application-Term(s) before OT{term}" if span else f"every Term before OT{term}"
    )
    counts = "`wide_finer_*`" if windowed else "`finer_*`"
    lines = [
        "",
        "### Substantive applications by applicant class",
        (
            f"_The scored pool an application docketed in OT{term} reads — {window}, "
            + f"the {counts} counts — split by who applies and whether the Court's docket "
            + "marks the case capital. The applicant's class is "
            + f"`{interim.applicant_class_rule}` over the applicant caption: `federal` is "
            + "the United States, its agencies and its officers named by federal office; "
            + "`state` a State and its officers, a local officer the caption names by "
            + "office (a sheriff, a warden, a district attorney) included, so a State "
            + "asking to vacate a stay of execution reads `state`, in the `capital` "
            + "column; `private` everyone else, a city or county named as itself "
            + "included. **Descriptive context, not a yardstick**: an interim cell is "
            + "still scored against the whole pool (the bottom-right cell, scored only "
            + "where it reaches `INTERIM_BASE_RATE_MIN_RESOLVED` = "
            + f"{INTERIM_BASE_RATE_MIN_RESOLVED}), never against its own class's cell. "
            + "A cell or margin under "
            + f"{INTERIM_APPLICANT_CUT_MIN_RESOLVED} resolved applications "
            + "(`INTERIM_APPLICANT_CUT_MIN_RESOLVED`) shows its counts and no rate: "
            + "thin evidence, not a figure. A margin pools its cells, so it is a coarser "
            + "population than any one of them and can sit far from a thin cell. The "
            + "pool's caveats hold for every cell: the scored applications are "
            + "selected higher on the escalation ladder than this cohort, parse "
            + "coverage is uneven across Terms, and a missed capital marking can only "
            + "read `unmarked`, so the gap between the columns is a lower bound. The "
            + "`federal` row spans administrations. "
            + "Replay/backtest cells: pool the per-Term `applicant_cuts` in "
            + "`statpack.json` over the Terms your own scored pool reads instead._"
        ),
        "",
    ]
    if pooled is None:
        lines.append(
            "_No pool: a Term it covers predates the cut or still holds applications "
            + "the `reread-applications` pass has not read._"
        )
        return lines
    markings = [m for m in _CAPITAL_MARKINGS if m != "unknown" or any(k[1] == m for k in pooled)]

    def _cell(granted: int, resolved: int) -> str:
        if resolved == 0:
            return "—"
        if resolved < INTERIM_APPLICANT_CUT_MIN_RESOLVED:
            return f"{granted}/{resolved}, below floor"
        return f"{_pct(granted / resolved)} ({granted}/{resolved})"

    def _sum(keys: list[tuple[InterimApplicantClass, InterimCapitalMarking]]) -> tuple[int, int]:
        cells = [pooled.get(key, (0, 0)) for key in keys]
        return sum(c[0] for c in cells), sum(c[1] for c in cells)

    lines += [
        "| applicant | " + " | ".join(markings) + " | all |",
        "| --- |" + " --- |" * (len(markings) + 1),
    ]
    for applicant in _APPLICANT_CLASSES:
        row = [_cell(*pooled.get((applicant, m), (0, 0))) for m in markings]
        row.append(_cell(*_sum([(applicant, m) for m in _CAPITAL_MARKINGS])))
        lines.append(f"| {applicant} | " + " | ".join(row) + " |")
    margin = [_cell(*_sum([(a, m) for a in _APPLICANT_CLASSES])) for m in markings]
    margin.append(_cell(*_sum(list(pooled))))
    lines.append("| all | " + " | ".join(margin) + " |")
    return lines


def _merits_lines(merits: StatPackMerits) -> list[str]:
    """The merits-cohort section of the statpack Markdown.

    Rendered only when the pack carries the section, i.e. once a corpus row
    holds a parsed merits judgment. Raw counts with the parsed-only rate
    discipline the schema states; the caption carries the interpretation
    contract so a quoted figure cannot shed it.

    The count columns are two populations, not three nested ones, and the
    rendering says so in every place a reader meets them: ``parsed`` is a
    subset of ``granted``, but the pool guard removes an excluded row *before*
    the cohort, so ``excluded`` is disjoint from ``granted`` and, per Term,
    ``granted + excluded`` is that Term's pre-guard population. Read as nested, the two
    populations' counts sum past ``granted`` and the table looks
    self-contradictory — so the column header carries the disjointness too,
    since a published figure travels without its caption.
    """
    lines = [
        "",
        "## The merits docket (granted cases)",
        (
            "_SCOTUS cases whose cert grant opened a merits proceeding — a plain or "
            + "partial grant; a GVR or summary reversal decides in the cert order itself, "
            + "so it is a cert-stage fact and is excluded by its disposition label and, "
            + "label-independently, by the grant-to-judgment gap: a parsed judgment "
            + "dated on or before its own grant rode the cert order, whatever the "
            + "label says, and sits outside this cohort in the excluded count its "
            + "slice publishes — so every judgment in the parsed slice provably "
            + "postdates its grant, while a parsed judgment with no date to test "
            + "stays in `granted` as a visible coverage gap. "
            + "**The count columns are two populations, not three nested ones:** the "
            + "guard removes an excluded row before the cohort, so `excluded` sits "
            + "outside `granted` — per Term, `granted` + `excluded` is that Term's "
            + "pre-guard population of merits-opening grants — while `parsed` is a "
            + "subset of `granted` and never exceeds it. `parsed` + `excluded` "
            + "running past `granted` is addition across the two populations, not an "
            + "inconsistency. Split "
            + "by the October Term "
            + "certiorari was granted in: a grant-date-keyed axis that does **not** align "
            + "with the cert tables' docket-number Terms (a petition docketed in Term T is "
            + "routinely granted in T+1), and Terms with no parsed judgment are omitted "
            + "from the table. Raw counts. The judgment distribution and disturbed rate cover "
            + "the **parsed** slice only — cases whose stored snapshot the deterministic "
            + "merits parser could read — and `parsed` against `granted` states that "
            + "coverage; the gap blends still-pending cases (granted, not yet decided) "
            + "with genuine parse gaps, so a recent Term's thin `parsed` is mostly "
            + "pendency, not parser failure. The per-Term disturbed rates "
            + "(reversed + vacated + affirmed-in-part over parsed) are the committed "
            + "feed of the registered merits Brier baseline: a merits cell's skill is "
            + "scored against these rates pooled over grant Terms **strictly before** "
            + "the case's (docs/decision-model.md), so a skill claim exists only where "
            + "strictly-prior Terms carry parsed judgments — and the rate is measured "
            + "over exactly the population a merits cell is drawn from, which is why the "
            + "cert-order grants are excluded. "
            + "A DIG or an equally divided affirmance counts as undisturbed "
            + "(both leave the judgment below standing) and sits in the scored pool on "
            + "that footing, since the baseline's denominator counts it the same way. "
            + "This is not a salience-band product and carries "
            + "no salience version. Replay/backtest cells: the cert Term tables' "
            + "self-selection rule applies here too — anchor only on Term rows strictly "
            + "preceding `record/context.json`'s `decided_before`, an October Term._"
        ),
        "",
        _merits_cohort_line(merits),
        "",
        f"**Parsed slice:** {merits.affirmed} affirmed, {merits.reversed} reversed, "
        f"{merits.vacated} vacated, {merits.affirmed_in_part} affirmed in part, "
        f"{merits.dig} DIG, {merits.equally_divided} equally divided — "
        f"disturbed rate {_merits_rate(merits)}.",
        "",
        (
            "| Term | granted | excluded (not in granted) | parsed | affirmed | reversed "
            + "| vacated | in part | DIG | equally divided | disturbed | disturbed rate |"
        ),
        "| --- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: | --- |",
    ]
    lines += [_merits_term_row(entry) for entry in merits.terms]
    return lines


def _merits_cohort_line(merits: StatPackMerits) -> str:
    """The pack-level cohort sentence, in the guarded and pre-guard readings.

    The guarded reading states the removed grants as a *further* population, so
    the count cannot be read as a share of the cohort it sits beside. The
    pre-guard reading cannot say that and must not pretend to: a ``None`` count
    marks a build the guard never ran on, where the cert-order riders are still
    inside ``granted`` — the one case where the two counts really would nest —
    and ``metrics/README.md`` rules that section unquotable.
    """
    head = (
        f"**{merits.granted}** granted case(s) in the cohort, "
        f"{merits.parsed} of them with a parsed, dated judgment."
    )
    if merits.cert_order_excluded is None:
        return (
            f"{head} The pool guard never ran on this build, so these "
            f"{merits.granted} may still contain grants whose judgment rode "
            "the cert order — quote nothing from this section."
        )
    return (
        f"{head} A further {merits.cert_order_excluded} grant(s) the pool guard "
        "removed before the cohort (judgment dated on or before its own grant) "
        f"are **not** among those {merits.granted} — counted across every grant "
        "Term, including any the table omits for want of a parsed judgment."
    )


def _merits_rate(entry: StatPackMerits | StatPackMeritsTerm) -> str:
    """The disturbed rate with its raw denominator beside it, or a dash."""
    if entry.disturbed_rate is None:
        return "—"
    return f"{_pct(entry.disturbed_rate)} (n={entry.parsed})"


def _count_or_dash(count: int | None) -> str:
    """A published count, or the dash of a build whose guard never ran."""
    return "—" if count is None else str(count)


def _merits_term_row(entry: StatPackMeritsTerm) -> str:
    """One grant-Term's row in the merits docket table."""
    return (
        f"| {entry.term} | {entry.granted} | {_count_or_dash(entry.cert_order_excluded)} "
        f"| {entry.parsed} "
        f"| {entry.affirmed} "
        f"| {entry.reversed} | {entry.vacated} | {entry.affirmed_in_part} | {entry.dig} "
        f"| {entry.equally_divided} | {entry.disturbed} | {_merits_rate(entry)} |"
    )


def _interim_rate(entry: StatPackInterim | StatPackInterimTerm) -> str:
    """The substantive grant rate with its raw denominator beside it, or a dash."""
    if entry.substantive_grant_rate is None:
        return "—"
    return f"{_pct(entry.substantive_grant_rate)} (n={entry.substantive_resolved})"


def _interim_term_row(entry: StatPackInterimTerm) -> str:
    """One application-Term's row in the interim docket table."""
    return (
        f"| {entry.term} | {entry.applications} | {entry.extension} | {entry.substantive} "
        f"| {entry.unknown} | {entry.unparsed} | {entry.substantive_resolved} "
        f"| {entry.substantive_granted} | {_interim_rate(entry)} | {entry.response_requested} "
        f"| {entry.referred_to_court} | {entry.with_amicus} |"
    )


def _term_segment_row(entry: StatPackTerm, bands: tuple[str, ...]) -> str:
    """One Term's row in the per-salience-band grant-rate table."""
    by_band = {s.band: s for s in entry.segments}

    def _cell(band: str) -> str:
        """The terminal rate first, with the risk-set rate bracketed beside it so
        the gap is legible without a second table. Which one is scored depends on
        how the reader's band was obtained — see the caption. A band's risk set contains its
        terminal set plus every row that ended stronger **on the same ladder**, so a
        bracketed figure can exist where the leading one does not — a band no
        petition *ended* in, but some passed through."""
        seg = by_band.get(band)
        if seg is None:
            return "—"
        reached = (
            f"[reached {_pct(seg.prefix_est_grant_rate)}, n={seg.prefix_weighted_resolved}]"
            if seg.prefix_est_grant_rate is not None
            else ""
        )
        if seg.est_grant_rate is None:
            return reached or "—"
        return f"{_pct(seg.est_grant_rate)} (n={seg.weighted_resolved}) {reached}".rstrip()

    return f"| {entry.term} | " + " | ".join(_cell(band) for band in bands) + " |"


def _term_row(entry: StatPackTerm) -> str:
    """One Term's row in the Markdown detail table."""
    by_class = {c.fee_class: c for c in entry.classes}
    paid = by_class.get(FeeClass.paid)
    ifp = by_class.get(FeeClass.ifp)

    def _filings(cls: StatPackTermClass | None) -> str:
        return "—" if cls is None or cls.filings is None else str(cls.filings)

    def _complete(cls: StatPackTermClass | None) -> str:
        return "✓" if cls is not None and cls.complete else "partial"

    rates = entry.base_rates
    # The rendered rate is the field's own value, never a recomputation: the JSON
    # and the Markdown must publish the same grant-family pool (a GVR is a grant),
    # and `_grant_family_share` is that pool's one definition.
    grant_rate = entry.est_grant_family_rate
    # `ingested` is every row on hand; `resolved` and the two rate columns are
    # over the resolved rows among them, each row counted once.
    return (
        f"| {entry.term} | {_filings(paid)}/{_filings(ifp)} | {entry.ingested} "
        f"| {rates.resolved} | {_disposition_summary(rates)} "
        f"| {_pct(grant_rate) if grant_rate is not None else '—'} | {entry.grants} "
        f"| {_days(entry.timing.median_days)} "
        f"| {_complete(paid)}/{_complete(ifp)} |"
    )


# The one caveat every surface that prints the `granted` / `gvr` split must
# carry — a single constant so the statpack (the surface the predict/evaluate
# cells anchor on) and the docket pack (the citable court-facing document) can
# never state it differently.
_GVR_SPLIT_CAVEAT = (
    "**The `granted` / `gvr` split is not comparable across Terms.** The `gvr` "
    "label is a forward convention: a resolution recorded before it existed keeps "
    "`granted`, and no post-hoc rule separates a merits GVR from a plenary grant "
    "without re-resolving the source. OT2023 and OT2024 were resolved into the "
    "corpus inside that window, so they carry **zero** GVRs against 30-59% of the "
    "grant family in every Term either side of them — ingestion history, not the "
    "Court changing behaviour. Read the grant family as one number — the JSON "
    "artifacts publish it per Term as `est_grant_family_rate` — because the split "
    "is safe within a Term and meaningless between them."
)


# True only while no labels artifact exists; the cut closes the gap it names, so
# the renderer drops this bullet when the pack carries one.
_QP_TOPIC_GAP = (
    "**What the petitions are about.** The claim taxonomy for this cut exists — "
    "the `qp-topic-v0` vocabulary (`docs/qp-topic.md`) — but no gate-passing labels "
    "artifact was on disk when this pack was built, so the distribution is not "
    "computed here. Where one is, it carries that vocabulary's coverage caveat: QP "
    "presence is a document-fetch artifact, not a sample of the docket."
)

# The statistics a reader of a published court stat pack expects and this
# artifact cannot yet compute. Named in the document rather than left as silent
# gaps, so a citation is not read as a claim that the number is zero.
_DOCKET_GAPS = (
    _GVR_SPLIT_CAVEAT,
    _QP_TOPIC_GAP,
    "**Summary reversals are not broken out.** The disposition vocabulary carries "
    + "a label for them, but no resolver rule reads one off an order, so none is "
    + "produced and a summary reversal is counted inside the grant family above "
    + "rather than being missing from it. "
    + "On mandatory-jurisdiction direct appeals the outcome resolver reads both "
    + "sides: the vacatur-remand form (`gvr`) and probable jurisdiction noted or "
    + "postponed to the merits (`granted`), and a summary affirmance (`denied`) "
    + "or a dismissal for want of a substantial federal question, for want of "
    + "jurisdiction or as moot (`dismissed`). A split order (affirmed in part and "
    + "reversed in part, or dismissed in part and affirmed in part) is read on "
    + "neither side and leaves the docket unresolved.",
    "**Justice-level statistics.** Vote frequencies, agreement matrices, and "
    + "opinion authorship are per-justice facts this docket pack does not carry; "
    + "the statpack's authorship section rolls up the per-opinion record instead.",
)


def _qp_topic_provenance(topics: DocketPackQpTopics) -> list[str]:
    """The lines that make the topic table's numbers readable, under the table.

    The claims a share cannot be quoted without. The agreement figure never
    appears without its ``n``, without the rate a **constant** labeler scores on
    the same entries — on a sixteen-label vocabulary most of any rate is that
    floor, and only the distance from it is skill — or without the word
    *agreement*, since with a single hand rater accuracy is not what was measured.
    It also never appears as if it covered the table: the labels artifact accrues
    over dispatches, so the rate and the labeler named are the **latest batch's**
    while the rows above them came from every batch, and saying so is what stops a
    reader crediting one labeler with the whole distribution. The join count
    separates thin coverage from a labels file produced against a different corpus
    vintage. And the labels the reference set cannot measure are named, because
    the headline rate certifies none of those rows.
    """
    floor = "unmeasured" if topics.floor is None else _pct(topics.floor)
    rate = _pct(topics.agree / topics.n) if topics.n else "—"
    spans = (
        "one labeling batch"
        if topics.batches == 1
        else f"{topics.batches} labeling batches, whose labelers may differ"
    )
    lines = [
        "",
        f"_Accrued over {spans}. The most recent was labeled by {topics.labeler}, whose "
        + f"primaries matched the `qp-topic-v0` reference rater on {topics.agree} of "
        + f"{topics.n} reference case(s) ({rate}), against the {floor} a constant labeler "
        + "scores on the same entries — **agreement, not accuracy**: the reference raters "
        + "were agent sessions too, so rater error and labeler error cannot be separated, "
        + "and the reference frame "
        + "is grant-enriched, so the figure certifies the grant stream only. That rate "
        + "certifies the batch that produced it, not every row in the table above; the "
        + f"per-batch figures are in the labels artifact. {topics.uncovered} reference "
        + f"entr(ies) went uncovered. {topics.matched_cases} of {topics.labeled_cases} "
        + "labeled case(s) joined a row in this section's population; a gap is expected "
        + "across batches, which span corpus vintages, and a large one reads as labels "
        + "produced against another vintage rather than as thin coverage._",
    ]
    if topics.unmeasured_labels:
        lines += [
            "",
            "_Per-label agreement is **unmeasured in v0** for "
            + ", ".join(f"`{label}`" for label in topics.unmeasured_labels)
            + " — fewer reference examples than the support floor, where one entry moves the "
            + "ratio by tens of points. The figure above certifies none of those rows._",
        ]
    lines += _qp_topic_support_lines(topics)
    return lines


def _qp_topic_support_lines(topics: DocketPackQpTopics) -> list[str]:
    """The rows behind each bucket of the topic cut, stated beside the table.

    The table's `n=` is a count of resolved rows; this block states each
    bucket's rows on hand, resolved or not. The
    counts are printed rather than the shares suppressed because suppression
    would need the shared bucket renderer to know about this section; naming the
    rows beside the table answers the same question and leaves the table's
    machinery alone.

    The thin buckets are then named outright, on the same floor the reference set
    uses per label: under it one row moves a disposition split by tens of points,
    and what the cell reports is the rows themselves rather than a rate. The
    reference-sourced count rides beside each bucket because the block is
    over-represented while the frame accrues and unevenly so — it holds every
    QP-bearing grant it could reach, so it inflates the grant-heavy topics most,
    and one pooled factor cannot de-bias a row.
    """
    if not topics.support:
        return []
    counts = ", ".join(
        f"`{entry.label}` {entry.rows} [{entry.reference_rows}]" for entry in topics.support
    )
    lines = [
        "",
        "_Rows on hand behind each bucket, reference-sourced in brackets: "
        + f"{counts}. A bucket's `n=` above counts only its resolved rows; the "
        + "reference share is not uniform across buckets, and the block holds every QP-bearing "
        + "grant it could reach, so it inflates the grant-heavy topics most._",
    ]
    thin = [entry.label for entry in topics.support if entry.rows < _QP_REFERENCE_SUPPORT_FLOOR]
    if thin:
        lines += [
            "",
            "_Read the disposition split of "
            + ", ".join(f"`{label}`" for label in thin)
            + f" as the rows themselves, not as a rate: under {_QP_REFERENCE_SUPPORT_FLOOR} rows "
            + "on hand one petition moves it by tens of points._",
        ]
    return lines


def _application_topic_provenance(topics: DocketPackApplicationTopics) -> list[str]:
    """The lines that make the application topic table readable, under it.

    The petition cut's provenance claims, on the application block: the
    agreement figure beside its ``n``, the constant-labeler floor and the word
    *agreement*, the latest batch named as what it certifies, the labels the
    block cannot measure, and the raw rows behind each bucket with the
    reference-sourced share of them.
    """
    floor = "unmeasured" if topics.floor is None else _pct(topics.floor)
    rate = _pct(topics.agree / topics.n) if topics.n else "—"
    spans = (
        "one labeling batch"
        if topics.batches == 1
        else f"{topics.batches} labeling batches, whose labelers may differ"
    )
    counts = ", ".join(
        f"`{entry.label}` {entry.rows} [{entry.reference_rows}]" for entry in topics.support
    )
    lines = [
        "",
        f"_Accrued over {spans}. The most recent was labeled by {topics.labeler}, whose "
        + "primaries matched the application reference block's adjudicated labels on "
        + f"{topics.agree} of {topics.n} reference case(s) ({rate}), against the {floor} a "
        + "constant labeler scores on the same entries — **agreement, not accuracy**, and "
        + "**not yet quotable**: the block's labels are the majority of three blind raters "
        + "that are instances of the labeler's own model, so their errors and the labeler's "
        + "are correlated, and the held-out check behind them held no row with stored "
        + "application text; "
        + "an independent rater is owed before an application agreement figure is quoted. "
        + "It is the publication gate's reading, printed so the "
        + "gate can be audited. That rate certifies the batch that produced it, not every row "
        + "in the table above; the per-batch figures are in the labels artifact. "
        + f"{topics.uncovered} reference entr(ies) went uncovered. "
        + f"{topics.matched_cases} of {topics.labeled_cases} labeled application(s) joined a "
        + "row in this section's population._",
    ]
    if topics.unmeasured_labels:
        lines += [
            "",
            "_Per-label agreement is **unmeasured** for "
            + ", ".join(f"`{label}`" for label in topics.unmeasured_labels)
            + " — fewer reference examples than the support floor. The figure above certifies "
            + "none of those rows._",
        ]
    if counts:
        lines += [
            "",
            f"_Rows on hand behind each bucket, reference-sourced in brackets: {counts}._",
        ]
    return lines


def _petition_docket_topic_provenance(topics: DocketPackPetitionDocketTopics) -> list[str]:
    """The lines that make the docket-read petition topic table readable, under it.

    The other cuts' provenance claims, on the docket-only petition block: the
    agreement figure beside its ``n``, the constant-labeler floor and the word
    *agreement*, the latest batch named as what it certifies, the labels the
    block cannot measure, and the raw rows behind each bucket with the
    reference-sourced share of them. Two things are this frame's own: the
    figure says nothing about whether a label read from a docket is the label
    the petition's questions would have drawn, and the petitions labeled both
    ways are counted in the other cut.
    """
    floor = "unmeasured" if topics.floor is None else _pct(topics.floor)
    rate = _pct(topics.agree / topics.n) if topics.n else "—"
    spans = (
        "one labeling batch"
        if topics.batches == 1
        else f"{topics.batches} labeling batches, whose labelers may differ"
    )
    counts = ", ".join(
        f"`{entry.label}` {entry.rows} [{entry.reference_rows}]" for entry in topics.support
    )
    lines = [
        "",
        f"_Accrued over {spans}. The most recent was labeled by {topics.labeler}, whose "
        + "primaries matched the docket-only petition reference block's adjudicated labels on "
        + f"{topics.agree} of {topics.n} reference case(s) ({rate}), against the {floor} a "
        + "constant labeler scores on the same entries — **agreement, not accuracy**, and "
        + "**not yet quotable**: the block's labels are the majority of three blind raters "
        + "that are instances of the labeler's own model, so their errors and the labeler's "
        + "are correlated, and the figure says nothing about whether a label read from a "
        + "docket is the label the petition's questions would have drawn, which is not "
        + "measured. It is the publication gate's reading, printed so the gate can be "
        + "audited. That rate certifies the batch that produced it, not every row in the "
        + "table above; the per-batch figures are in the labels artifact. "
        + f"{topics.uncovered} reference entr(ies) went uncovered. Of {topics.labeled_cases} "
        + f"labeled petition(s), {topics.superseded_cases} are also labeled in the "
        + "question-presented labels file and left out here, and "
        + f"{topics.matched_cases} joined a row in this section's population._",
    ]
    if topics.unmeasured_labels:
        lines += [
            "",
            "_Per-label agreement is **unmeasured** for "
            + ", ".join(f"`{label}`" for label in topics.unmeasured_labels)
            + " — fewer reference examples than the support floor, or none at all. The "
            + "figure above certifies none of those rows._",
        ]
    if counts:
        lines += [
            "",
            f"_Rows on hand behind each bucket, reference-sourced in brackets: {counts}._",
        ]
    return lines


def _topic_mix_lines(mix: DocketPackTopicMix) -> list[str]:
    """The stage-by-stage topic shares, one column per stage, each stage's caveat under it.

    One table so the stages read side by side, with a dash where a stage holds
    no case under a label; the scope strings follow the table, one per stage,
    because a share lifted from any column must be quotable with its own.
    """
    labels: list[str] = []
    for stage in mix.stages:
        for share in stage.shares:
            if share.label not in labels:
                labels.append(share.label)
    by_stage = [{share.label: share for share in stage.shares} for stage in mix.stages]
    # A stage's count is its rows, each counted once, so one figure heads the column.
    header = " | ".join(f"{stage.stage} (n={stage.cases})" for stage in mix.stages)
    # The stages a labeler can read from a docket alone, where `unclassifiable`
    # is a rule: each gets a companion column over its subject-bearing rows.
    thin = [stage for stage in mix.stages if stage.stage in ("cert-docket-only", "interim")]
    thin_shares: list[dict[str, TopicMixShare]] = [
        {share.label: share for share in stage.shares} for stage in thin
    ]
    companion = "".join(f" {stage.stage}, subject-bearing only |" for stage in thin)
    docket_only = any(stage.stage == "cert-docket-only" for stage in mix.stages)
    lines = [
        "",
        "## Topic mix by stage",
        "_The share of each stage's **labeled** cases under each primary topic, read off the "
        + "topic cuts above: cert is every cert-form petition labeled from its questions "
        + "presented, merits those of them granted plenary review, interim every labeled "
        + "emergency application. "
        + (
            "cert-docket-only is the cert-form petitions with no such label, labeled "
            + "from their dockets: a column of its own, never added to cert or merits, because "
            + "those labels were read from other inputs and their frame was chosen otherwise. "
            + "A difference between it and cert is not a difference in subject between "
            + "petitions with and without stored questions: the frames were chosen on "
            + "different terms, and a caption and docket entries name some subjects far more "
            + "readily than others. "
            if docket_only
            else ""
        )
        + "Each column is a share of its own stage, never of the docket, and carries the scope "
        + "string under the table. The columns are **not stages of one funnel**: cert is a "
        + "share of a grant-enriched set, merits a share of the labeled "
        + "grants, and interim another frame read from other inputs, so a difference between "
        + "columns is not a grant propensity — the question-presented topic section's "
        + "base-rate column is where that is read._",
        "",
        f"| topic | {header} |{companion}",
        "| --- |" + " --: |" * (len(mix.stages) + len(thin)),
    ]
    for label in labels:
        cells = " | ".join(
            f"{_pct(shares[label].share)} ({shares[label].rows})" if label in shares else "—"
            for shares in by_stage
        )
        for shares in thin_shares:
            entry = shares.get(label)
            cells += " | " + (
                _pct(entry.classified_share)
                if entry is not None and entry.classified_share is not None
                else "—"
            )
        lines.append(f"| {label} | {cells} |")
    lines += [
        "",
        "_Rows on hand in parentheses; each header's count is the stage's count as its section "
        + "publishes it, a count of rows with each row counted once._",
    ]
    if any(stage.stage == "interim" for stage in thin):
        lines += [
            "",
            "_The subject-bearing column divides the interim counts by the applications outside "
            + "`unclassifiable`. It sits beside the full share, never in place of it: whether a "
            + "row names a subject at all depends on whether the labeler read a stored "
            + "application or only the docket, so this column is no closer to what the "
            + "applications are about than the full one._",
        ]
    if docket_only:
        lines += [
            "",
            "_The cert-docket-only subject-bearing column divides that stage's counts by its "
            + "petitions outside `unclassifiable`. It sits beside the full share, never in "
            + "place of it: every one of its rows was read from a docket alone, which dockets "
            + "name a subject is not random, and neither is which subjects a caption and "
            + "docket entries can name, so this column is no closer to what those petitions "
            + "are about than the full one._",
        ]
    for stage in mix.stages:
        lines += ["", f"_{stage.stage}: {stage.scope_note}_"]
    return lines


def render_docket_markdown(pack: DocketPack) -> str:
    """Render a :class:`DocketPack` as a publishable Markdown document.

    Leads with what the document is and — as pointedly — what it is not: a
    reader who does not care how well this project's models forecast the Court
    should still be able to read and cite every figure in it. Then the coverage
    denominators, a how-to-read note on the counts and their labels, one table
    per docket-composition breakdown, each topic cut the pack carries and the
    topic mix over them, the per-Term census, and the named gaps.
    Deterministic; safe on the empty pack (renders a one-line note).

    The topic cut and the gap bullet naming its absence are mutually exclusive:
    the bullet reports that no gate-passing labels artifact backed this build,
    which stops being true exactly when the cut renders.

    Every Term is rendered rather than capped. The statpack's cap bounds what the
    predict/evaluate prompts point agents at; this document is not that surface,
    and capping it would buy nothing anyway — the JSON sibling in the same
    checkout is unbounded either way, so the bound is conventional. What the cap
    does carry there and must carry here is the replay self-selection rule, which
    rides under the Term table.
    """
    lines = ["# Docket pack", ""]
    if pack.corpus_rows == 0:
        lines.append("_Empty — no corpus present. Regenerated once a corpus is available._")
        return "\n".join(lines) + "\n"

    census = (
        f"{pack.coverage.census_filings} docketed filing(s) across the walked Terms"
        if pack.coverage.census_filings is not None
        else "no Term census yet"
    )
    vintage = (
        f", pulled through {pack.corpus_through.isoformat()}"
        if pack.corpus_through is not None
        else ""
    )
    lines += [
        "Facts about the dockets themselves: what the Supreme Court is asked to take, "
        + "from which court below, on which fee stream, after how many relists, and how "
        + "it disposes of what it is asked. It carries **no claim about this project's "
        + "predictions** — no accuracy, no model ranking, no measure of which petitions "
        + "are worth predicting — so it is readable and citable without any interest in "
        + "whether those models are any good.",
        "",
        f"**Corpus.** {pack.corpus_rows} case(s): {pack.resolved} resolved, {pack.open} open"
        f"{vintage}. Most rows are an unlabeled bulk import, so the two overview "
        "sections below describe the **labeled subset only** — read `resolved` against "
        "`cases` before quoting one.",
        "",
        f"**Live/historical slice.** {pack.coverage.live_slice_rows} case(s), "
        f"{pack.coverage.live_slice_resolved} resolved — matters read from the Court's "
        "own docket pages, the population the cert statistics below draw from. It "
        "also carries the interim application rows, which no cert statistic "
        f"aggregates, so a cert denominator can sit below this count; {census}.",
        "",
        "**How to read the tables.** Each section states its own scope: the court and "
        + "the population. **Every count in the breakdown tables is a count of stored "
        + "rows, each row counted once**: no row stands in for another, so a count "
        + "describes the rows on hand and nothing beyond them. Every rate carries its "
        + "denominator, written `n=`. In the breakdown tables that denominator is the "
        + "`resolved` column beside the rate; the per-Term census states its own the "
        + "same way.",
        "",
        "**A rate is only as strong as its `n=`.** A small cell is weak evidence, so "
        + "read its rate against the whole-population figures above it rather than on "
        + "its own.",
        "",
        "**Where a value is missing** the row still appears rather than being dropped, "
        + "so a coverage gap is never hidden inside a rate. A `(none)` bucket means "
        + "*no value on that dimension*, and what that stands for differs by cut, so "
        + "read it against the section rather than as one thing. On the circuit cut it "
        + "is mostly **not** an unknown court below: it is the petitions whose court "
        + "below is not a federal circuit — state supreme courts above all — and the "
        + "section that follows names them. On the era cut it is the absence of any "
        + "date signal. On the fee-class cut it is a parsing gap: fee class is read by "
        + "a stricter serial parser than the one behind the Term cuts, so docket "
        + "numbers it cannot read — consolidated and prefixed spellings, and "
        + "dash-variant numbers the Term cut folds and this one does not — land here. "
        + "A display annotation is not among them: both parses strip it. That "
        + "bucket is therefore **not a random slice**, so read the paid/IFP table as a "
        + "split of the petitions whose numbers parse cleanly rather than a partition "
        + "of the whole docket. Where an `(unknown)` bucket appears — the relist and "
        + "CVSG cuts, whose signal comes from parsed proceedings — it means *not yet "
        + "parsed* rather than *did not happen*.",
    ]
    lines += _section_tables(pack.sections, sample_size=True)
    if pack.qp_topics is not None:
        lines += _section_tables([pack.qp_topics.section], sample_size=True)
        lines += _qp_topic_provenance(pack.qp_topics)
    if pack.application_topics is not None:
        lines += _section_tables([pack.application_topics.section], sample_size=True)
        lines += _application_topic_provenance(pack.application_topics)
    if pack.petition_docket_topics is not None:
        lines += _section_tables([pack.petition_docket_topics.section], sample_size=True)
        lines += _petition_docket_topic_provenance(pack.petition_docket_topics)
    if pack.topic_mix is not None:
        lines += _topic_mix_lines(pack.topic_mix)
    if pack.terms:
        lines += [
            "",
            "## SCOTUS cert petitions by Term",
            "_Live/historical slice. `filings` is the count of docketed serials across "
            + "the paid and IFP streams, read from the discovery cursors — exact for "
            + "docketed numbers, a slight upper bound on real petitions since withheld "
            + "serials still count. **The two columns are not nested**: `ingested` counts "
            + "rows on hand, and a row can sit outside the serial census — a petition "
            + "whose docket number carries no serial the stream parser can read (a "
            + "consolidated, prefixed, or dash-variant spelling), ingested under its "
            + "Term but belonging to no stream's census — so `ingested` can "
            + "exceed `filings`. `ingested` and `grants "
            + "observed` are counts of rows on hand; the grant rate is over the resolved "
            + "rows among them, each counted once, and its `n` is that resolved count. "
            + "The `n` beside the pace to grant is a different count: the granted "
            + "petitions carrying both dates. Dividing `grants observed` by `ingested` "
            + "does **not** reproduce the rate, because `ingested` includes rows not yet "
            + "resolved. The rate pools the paid and IFP streams, whose own "
            + "grant rates differ several-fold, so a Term-over-Term move can be a shift "
            + "in that mix rather than in the Court's appetite. A Term reads `complete` "
            + "only "
            + "once every probed stream was walked to its observed end; until then its "
            + "figures describe the walked prefix, and for a Term still in progress that "
            + "end moves as the Court dockets more petitions, so `complete` there means "
            + "current, not final. Every Term the walk has touched is listed, most recent "
            + "first._",
            "",
            (
                "| Term | filings | ingested (rows) | grant rate "
                + "| grants observed (rows) | median days to grant | census |"
            ),
            "| --- | --: | --: | --- | --: | --- | --- |",
        ]
        for entry in pack.terms:
            lines.append(_docket_term_row(entry))
        lines += [
            "",
            (
                "_Replay/backtest cells: this document sits in the same checkout as the "
                + "statpack and the same rule applies — anchor only on Term rows strictly "
                + "preceding `record/context.json`'s `decided_before`, an October Term, "
                + "because later Terms post-date what you are allowed to know. These rows "
                + "are keyed on the **docket-number** Term, so your own Term's row already "
                + "contains your case._"
            ),
        ]
    lines += ["", "## Not yet included", ""]
    lines += [
        f"- {gap}" for gap in _DOCKET_GAPS if pack.qp_topics is None or gap is not _QP_TOPIC_GAP
    ]
    return "\n".join(lines) + "\n"


def _docket_term_row(entry: DocketPackTerm) -> str:
    """One Term's row in the docket-pack census table."""
    # `n` on the grant-rate column is the resolved rows, `n` on the pace-to-grant
    # column the granted rows carrying both dates.
    # The rate reads the pooled-family field, as the statpack's Term row does.
    rate = (
        f"{_pct(entry.est_grant_family_rate)} (n={entry.weighted_resolved})"
        if entry.est_grant_family_rate is not None
        else "—"
    )
    pace = (
        "—"
        if entry.median_days_to_grant is None
        else f"{_days(entry.median_days_to_grant)} (n={entry.dated_grants})"
    )
    return (
        f"| {entry.term} | {entry.filings if entry.filings is not None else '—'} "
        f"| {entry.ingested} | {rate} | {entry.grants} "
        f"| {pace} "
        f"| {'complete' if entry.complete else 'partial'} |"
    )


def _days(value: float | None) -> str:
    return "—" if value is None else f"{value:.0f}"


def _timing_summary(timing: TimingStats) -> str:
    """A compact ``median 245d, p90 410d (mean 260.1d over N cases)`` line, or a dash."""
    if timing.cases == 0:
        return "—"
    return (
        f"median {_days(timing.median_days)}d, p90 {_days(timing.p90_days)}d "
        f"(mean {timing.mean_days}d over {timing.cases} dated case(s))"
    )


def _justice_votes_lines(votes: StatPackJusticeVotes) -> list[str]:
    """The per-Justice merits votes section of the statpack Markdown.

    One table per Term, most recent first: each Justice's raw counts with the
    rate beside its own denominator. The pairwise agreement counts ride in
    ``statpack.json`` only, since a bench yields three dozen pairs a Term.
    """
    lines = [
        "",
        "## Per-Justice merits votes (complete lineups)",
        (
            "_Each Justice's votes on the signed decisions whose writings seat every "
            + "Justice, by the October Term of the opinions listing (the decision's Term). "
            + "Per curiams and lineups the record could not seat are counted in "
            + "`documents` only, and they are not missing at random: summary reversals, "
            + "which lean toward disturbing, are among them. **With judgment** is of "
            + "`sat`, and a vote in part on each side is in `sat` and on neither side. "
            + "**Disturb** is of the whole-side votes on a plain affirmed, reversed or "
            + "vacated judgment: with the judgment where it was reversed or vacated, in "
            + "dissent where it was affirmed. A DIG, an equally divided Court and a mixed "
            + "judgment are left out, so this axis is narrower than the merits section's "
            + "disturbed rate and not comparable with it. A merits forecast pools only "
            + "the Terms **strictly before** its case's grant Term. Pairwise agreement "
            + "counts are in `statpack.json` (`justice_votes.terms[].pairs`). Under each "
            + "Term's heading, **lineup shapes** counts two shapes among its complete "
            + "decisions: **unanimous**, every sitting Justice wholly with the judgment, "
            + "and **ideological split**, the sitting Justices appointed by a Republican "
            + "president with the judgment and every other sitting Justice in dissent. "
            + "Every other complete decision is some other division. Complete decisions "
            + "leave out the documents whose lineup could not be seated in full, divided "
            + "ones among them, so the unanimous share is of the decisions seated._"
        ),
    ]
    for term in votes.terms:
        lines += [
            "",
            f"### OT{term.term}: {term.complete} of {term.documents} document(s) complete, "
            f"{term.judged} with a plain judgment",
            "",
        ]
        if term.complete and term.unanimous is not None and term.bloc_coalition is not None:
            lines += [
                f"Lineup shapes: {term.unanimous} unanimous "
                + f"({_pct(term.unanimous / term.complete)}), {term.bloc_coalition} ideological "
                + f"split ({_pct(term.bloc_coalition / term.complete)}), of {term.complete} "
                + "complete decision(s).",
                "",
            ]
        lines += [
            "| Justice | Sat | With judgment | In part | Disturb |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for row in term.justices:
            with_judgment = f"{row.majority} ({_pct(row.majority / row.sat)})" if row.sat else "0"
            disturb = (
                f"{row.disturb} of {row.disturb_eligible} "
                f"({_pct(row.disturb / row.disturb_eligible)})"
                if row.disturb_eligible
                else "—"
            )
            lines.append(
                f"| {row.justice} | {row.sat} | {with_judgment} | {row.in_part} | {disturb} |"
            )
    return lines


def _pct(share: float) -> str:
    return f"{share * 100:.1f}%"


def _disposition_summary(bucket: BaseRateBucket) -> str:
    """A compact ``granted 50.0%, denied 50.0%`` line, or a dash when nothing resolved."""
    if not bucket.dispositions:
        return "—"
    return ", ".join(f"{d.disposition} {_pct(d.share)}" for d in bucket.dispositions)


def render_markdown(report: AnalyticsReport) -> str:
    """Render an :class:`AnalyticsReport` as a Markdown summary for the step summary/log.

    Follows the ``ops.render_*`` house style: a heading, the overall base rate, and —
    when grouped — a table of one row per bucket. Safe on a skipped (corpus-absent)
    report.
    """
    if report.skipped:
        return "## Corpus analytics\n\n_No corpus present — run after `fedcourts corpus-pull`._\n"

    total = report.total
    lines = [
        "## Corpus analytics",
        "",
        f"**{total.cases}** matched case(s): {total.resolved} resolved, {total.open} open.",
        "",
        f"**Base rate (resolved):** {_disposition_summary(total)}",
    ]
    if report.group_by:
        lines += [
            "",
            f"### By {report.group_by}",
            "",
            f"| {report.group_by} | cases | resolved | open | base rate (resolved) |",
            "| --- | --: | --: | --: | --- |",
        ]
        for bucket in report.buckets:
            key = bucket.key or "—"
            lines.append(
                f"| {key} | {bucket.cases} | {bucket.resolved} | {bucket.open} "
                f"| {_disposition_summary(bucket)} |"
            )
    return "\n".join(lines) + "\n"


#: Where a board's cell links point when the command is given no repository.
#: `tree/` rather than `blob/`: a cell link addresses the run *directory*, whose
#: documents (the two reasoning files, the flags) are the point of following it.
DEFAULT_REPO_TREE_URL: Final = "https://github.com/ModelMirrorAI/fedcourtsai/tree/main"


# The reading rules the big-case board publishes inside itself. Registered prose
# rather than a renderer's free text: the JSON is read by a public site, where a
# figure travels without the document that explains it, so the caveats have to
# travel in the artifact. The first two sentences of `_BIG_CASE_READING_RULE`
# are `metrics/README.md`'s registered carve-out, which is why they read as they
# do there — a stakes read is outside the scored stream, and the population that
# follows from that is wider than any board beside it.
def _big_case_reading_rule(process_scope: str) -> str:
    """The registered carve-out, worded for the scope the board was built at.

    Scope-aware because the last clause is a claim about the population: at
    ``all`` the board genuinely reads every process version, and at ``frozen``
    it does not, so one sentence cannot serve both without asserting something
    false on one of them.
    """
    versions = (
        "and every process version"
        if process_scope == "all"
        else "though its current reads are scoped to the frozen partition (see *Process scope*, "
        "the `version_scope` field)"
    )
    return (
        "A stakes read is neither scored nor ranked: it resolves against nothing, so no "
        "**stakes** figure here is an accuracy, a calibration or an ordering of predictors, "
        "and none may be quoted as one. The per-cell `probability` carried beside it **is** a "
        "forecast — the cell's raw value, unstratified, unexcluded and unscored — and it is "
        "not a claimable one either; scored forecast performance lives on the leaderboard and "
        "nowhere else. Like the leaderboard's big-case views, this board reads the ledger "
        "directly, so neither the forward-claim exclusion nor the leakage exclusion applies; "
        "it is wider still than those, since it also reads cells no judge has graded "
        f"{versions}. A wider population than the scored boards, deliberately, and a caveat "
        "that has to travel with a quoted number. The mean is a panel opinion about which "
        "cases matter, and it says nothing about how likely any of them is to be granted."
    )


_BIG_CASE_LEAKAGE_NOTE = (
    "A leakage-flagged read is worse here than on a board that drops it. A stakes read is "
    "partly a read of the disposition, so a predictor that saw its own outcome may have read "
    "the stakes off it too — and on this board that cell is not one point inside a "
    "coefficient, it is the published number. Every read and every row carries "
    "`leakage_suspected`, set where any committed grading of that run recorded the bit. Read a "
    "marked row as evidence about the cell, not about the case. The **row** mark is "
    "moment-scoped like every other row figure: it covers the reads the row publishes, so a "
    "flagged read on an earlier moment leaves the row unmarked while staying visible, and "
    "marked, under its own event."
)


def _big_case_version_scope(process_scope: str, cases_out_of_scope: int) -> str:
    """What `process_scope` covers, and what the non-default scope costs.

    The selection effect is the substance here, not a footnote: scoping to the
    frozen partition does not thin the board evenly. It removes every case whose
    reads all predate the freeze, and the re-predict rule
    (:data:`fedcourtsai.pipeline.pull.REPREDICT_MOMENTS`) re-owes only the cert
    distribution, the CVSG and the interim arrival and response-requested
    moments — so the cert *arrival*,
    *sg-brief* and *relist* moments and every *merits* moment are never
    refilled, and a resolved case
    never is at all. A reader handed the frozen board without that sentence would
    read a systematically different population as the same one.
    """
    if process_scope == "all":
        return (
            '`process_scope: "all"` — **version-blind, and that is the default**: every '
            "committed run is eligible as a current read, shakedown, pre-freeze, "
            "de-counted-digest and unstamped cells included, because the board is a census of "
            "what the panel said rather than a measurement of how well it said it, and a "
            "stakes read resolves against nothing for a partition to protect. "
            "`--process-scope frozen` rebuilds it as the **comparison build**, admitting "
            "only runs that are their predictor's counted forecast of their event — a "
            "harness stamp inside a counting window (the predicate the performance boards "
            "scope on; "
            "the record it keys on is published in `frozen_process` on every build, this "
            "one included). That build is not this board with fewer rows: it holds out a "
            "systematically different population — see *Population*, the `population` field. "
            "`process_label` is "
            "what a prediction minted today would stamp and is a filter on nothing here; "
            "`process_scope` is the filter. **No count, mean, rate or spread statistic is "
            "differenced across a scope change.** A row's own mean and `n` move when a "
            "predictor's read falls outside the scope, and every denominator moves at once, "
            "so a coverage rate that rises at "
            "`frozen` rises by construction — the older cells the rate's numerator was "
            "missing are the cells the scope removed — and is never the pre-registered "
            "coverage rise `docs/freeze-record.md` describes."
        )
    return (
        '`process_scope: "frozen"` — **the comparison build, not the published '
        "default**. A run is eligible as a current read only where it is its predictor's "
        "counted forecast of its event — a harness stamp inside a counting window — the "
        "same predicate the performance boards scope on; the record it keys on travels beside it "
        "in `frozen_process`. A pre-freeze, de-counted-digest, shakedown or unstamped run is "
        "**history** under its event: never a current read, never in `n`, never in a mean. "
        "The scope is applied before the moment choice, so such a run cannot move a case's "
        "moment either, and the per-event entries stay unfiltered so nothing disappears. "
        f"**What it costs is not spread evenly**: it holds {cases_out_of_scope} case(s) off "
        "the board entirely (`cases_out_of_scope`), and the held-out set is selected rather "
        "than sampled — see *Population*. `process_label` is what a prediction minted today "
        "would stamp and is a filter on nothing; `process_scope` is the filter. **No count, "
        "mean, rate or spread statistic is differenced against the `all` build.** A row's "
        "own mean and `n` move when a predictor's read falls outside the scope, and every "
        "denominator moves at once, so a coverage rate that rises here rises by "
        "construction — the older cells the rate's numerator was missing are exactly the "
        "cells this scope removed — and is never the "
        "pre-registered coverage rise `docs/freeze-record.md` describes."
    )


_BIG_CASE_RANK_RESOLUTION = (
    "The `#` column is a coarse band, never an ordering. Neighbouring rows sit far closer "
    "together than the predictors inside a single row sit to each other, so the difference "
    "between two adjacent ranks is smaller than the disagreement the ranks are built from. "
    "`median_adjacent_gap` and `median_score_range` are published beside each other so that "
    "comparison can be made rather than assumed. The moment-first collapse sharpens this "
    "rather than settling it: each row is one moment, so a row's mean **is** comparable "
    "across its own predictors, but two rows on different moments are not comparable to "
    "each other and the `#` column orders across moments anyway. The panel reads stakes "
    "systematically higher at later moments, so a row's position reflects which question "
    "its panel answered as well as how big its case is."
)
_BIG_CASE_COLLAPSE_RULE = (
    "The scope first, then the moment, then the predictors on it, so the reads a row averages "
    "are answers to the same question asked under the same contract. Eligibility comes first "
    "and everything below is over the eligible runs only: a run counts as a current read only "
    "where it is in `process_scope` (see *Process scope*), so a case's moment is the newest "
    "event carrying at least one eligible run, and an out-of-scope run can neither become a "
    "current read nor move the moment. The case's current moment (`moment`, with "
    "`moment_opened_at` beside it) is chosen from the **docket** rather than from run times — "
    "with the one fallback named below, where the docket gives no date at all: the newest "
    "**predicted** event by its `opened_at`, which lags the docket wherever no cell has been "
    "dispatched on a newer event; ties broken by the docket's stage progression — the "
    "petition's arrival, then its distribution, any call for a response to it and its first "
    "relist, then the "
    "interim application's arrival, the "
    "response requested on it and the response filed, then the CVSG and the Solicitor "
    "General's invited brief, then the merits moments "
    "— and then by event id, so a date collision never inverts the order a case is actually "
    "walked in. An event whose definition records no `opened_at` is ordered by the **day** of "
    "its first prediction's harness clock, which therefore falls through to the same "
    "tie-break. One exception the pre-registration records (`docs/freeze-record.md`): the "
    "cert petition baseline's `opened_at` is **docketing**, while the moment it declares is "
    "the distribution, so on those rows `moment_opened_at` is the day the petition reached "
    "the docket rather than the day its moment arrived. It is used as an ordering key "
    "regardless, because it is still the docket's own date and still moves only when the "
    "docket does. A re-predict of an older moment cannot move the case's moment; only a newly "
    "predicted moment can. Each predictor's read is then its newest run **on that moment**, "
    "newest by the harness-written cell clock (the process stamp, else `created_at`) rather "
    "than by directory name, ties broken by run id. A predictor with no run on that moment is "
    "excluded from `n` and from the mean exactly as a declared no view is — never carried "
    "over from an older moment, never imputed, never counted as a zero; its earlier read is "
    "history, listed under its own event and never averaged in. **The coverage consequence to "
    "read for**: where a fresh moment has been minted for some predictors and not others, the "
    "row shows the newest moment at a small `n` rather than a fuller `n` on a stage the "
    "docket has left behind. That is the honest reading, and the fuller panel on the previous "
    "moment is in the per-event entries."
)


def _big_case_leaderboard_divergence(process_scope: str) -> str:
    """The three collapses, and how far the leaderboard's population differs.

    The closing clause is scope-aware: the frozen partition is an axis the two
    boards *share* at ``process_scope: "frozen"`` and one that separates them at
    ``all``, so stating it unconditionally is wrong on one of the two builds.
    """
    narrower = (
        "narrower on two further axes this board does not share, being scoped to the "
        "frozen partition and to cells a judge has graded"
        if process_scope == "all"
        else "narrower on one further axis this board does not share, being scoped to cells "
        "a judge has graded post-freeze; the frozen partition is an axis the two very nearly "
        "share on this build, though the leaderboard additionally gates the *evaluation*'s "
        "own stamp and this board has no analogue of that"
    )
    return (
        "Three collapses of a case exist across these artifacts, and a figure from one is "
        "never differenced against a figure from another. (1) The leaderboard's `big_case` "
        "block reads a case as the **mean over its moments** before correlating it with the "
        "evaluator panel — bigness is a property of the case, so its moments are not "
        "independent observations there. (2) A **row** on this board is one moment — the "
        "newest moment the panel has been **asked about**, which lags the docket wherever "
        "no cell has been dispatched on a newer event — and each predictor's newest run on "
        "it. (3) An **event entry** on this board is each predictor's newest run on "
        "**that** event, which is how an earlier moment stays visible as history; those "
        "reads are never averaged into the row. Each answers a different question over a "
        f"different population — and the leaderboard's is {narrower}."
    )


def _big_case_population(process_scope: str, cases_out_of_scope: int) -> str:
    """Which cases are on the board, and — at ``frozen`` — which are held off it.

    The held-out set is *selected*, not sampled, and this is where that has to be
    said, because a reader quoting a row is reading this paragraph's population.
    """
    scope_clause = (
        ""
        if process_scope == "all"
        else (
            f" A further {cases_out_of_scope} case(s) are held off the board by "
            '`process_scope: "frozen"` — no run of theirs is in the frozen partition — '
            "and they are counted separately in `cases_out_of_scope` **because they are not "
            "the same fact**: a case with no score is a panel that declined, a case out of "
            "scope is a panel this build refused to read. The test is **ordered**, and has "
            "to be — a case with no in-scope run cannot be observed to have declined — so "
            "where both would hold the case counts as out of scope only, and this build's "
            "`cases_without_score` counts in-scope decliners alone and is not comparable to "
            "the `all` build's. That held-out set is selected "
            "rather than sampled, and the selection is legible: a **resolved** case is "
            "never re-predicted, so one whose reads predate the freeze can never be "
            "refilled into scope, and the re-predict "
            "rule (`pipeline/pull.py`) re-owes only the cert distribution, the CVSG and the "
            "interim arrival and response-requested moments — so a case sitting at the cert "
            "**arrival**, **sg-brief** "
            "or **relist** moment, or at any **merits** moment, is never refilled either, "
            "however long it waits. "
            "Those are a floor rather than the whole of it: a **pending** case at a moment "
            "the rule does re-owe can still sit outside, because a distribution is re-owed "
            "only while a conference is still ahead of it, and because a re-owed cell has "
            "to be minted and land before it counts. The "
            "frozen board is therefore a live-cert-and-interim slice, not a smaller copy of "
            "the whole, and no row count, rate or ranking on it is comparable to one on the "
            "`all` build."
        )
    )
    return (
        "Every case in the committed ledger carrying at least one **in-scope** scored read "
        "on its current moment, pending and decided alike. `cases_without_score` counts the "
        "predicted cases whose in-scope reads carry no number at all and which are "
        "therefore absent — including a case whose current moment drew only declining "
        "reads whilst an earlier moment carried scores, which are history here and never "
        f"promoted back into a row.{scope_clause} The list is the predictions', never the "
        "corpus's — and the predictions' list is the salience gate's deliberately "
        "non-representative selection (`docs/salience.md`), so the board inherits that gate "
        "and is **not** a sample of the docket or of any conference. `status` says only "
        "whether a committed `outcome.json` sits on the case's predicted events: `pending` "
        "means the ledger records no outcome, which is not a statement about what the Court "
        "has done."
    )


def _big_case_no_time_series(process_scope: str) -> str:
    """Why no movement on this board is a measurement — under either scope."""
    boundary = (
        "Cells either side of it are two populations — the ask changed, so which cells "
        "carry a read changed with it — and **this build spans it**, so the board publishes "
        "no trend and no history."
        if process_scope == "all"
        else "Every current read on **this** build post-dates that amendment, since the "
        "freeze instant does, so the boundary bites on the `all` build and on the per-event "
        "history here rather than on these rows — and the board still publishes no trend "
        "and no history, because a read elicited under one ask is not a revision of one "
        "elicited under another."
    )
    return (
        "The committed ledger spans a boundary at which `big_case_score` became required "
        f"with an explicit null escape (`docs/freeze-record.md`). {boundary} Nor is a "
        "movement between two consecutive builds a measurement: a row's mean, `n` and rank "
        "also move when its `moment` does, which is the **docket** advancing and the whole "
        "panel switching question at once, not a predictor changing its mind. A movement "
        "across any of these boundaries measures nothing."
    )


_BIG_CASE_CAPTION_RULE = (
    "The caption is the `event.yaml` title of the case's **current moment** — the event "
    "`moment` names, which `caption_event_id` repeats so the rule is checkable against "
    "the row without a join. A case read at two moments therefore displays under the one "
    "its panel was collapsed to, and a row is on the board at all only where that moment "
    "carries a score, so the caption never advertises a moment no number came from. A "
    "case whose event definition is absent displays no caption. `case_id` is the "
    "identifier and the caption is the human handle."
)

_BIG_CASE_SHORT_CAPTION_RULE = (
    "`short_caption` is derived from `caption` by a fixed rule and is null wherever the "
    "rule is not sure, because a null costs a reader nothing (the full caption stands) "
    "while a wrong short form misnames a case. Each side of the single ` v. ` (an `In re` "
    "caption has one side) is reduced to its first-named party — the text before the "
    "first comma, everything after it being description. `United States` and a state or "
    "territory stand as written. An organisation — a corporate form, an institutional "
    "noun, an alias segment (`dba`, `fka`, `aka`), or any name not shaped like a "
    "person's — keeps its name with a leading `The`, a parenthetical and trailing "
    "corporate forms dropped (kept where the rest is initials only); a federal "
    "agency the Court's own case names abbreviate takes that acronym "
    f"({', '.join(sorted(AGENCY_ACRONYMS.values()))}), and a federal trial or appellate "
    "court named with its seat keeps the court's name. An organisation name still longer "
    f"than {MAX_ORGANISATION_WORDS} words is null, since its conventional short form is an "
    "acronym or phrase only a reader knows. A person is their surname, the last word; a "
    "name of initials only stands whole, and so does a name of exactly "
    f"{MAX_PERSON_WORDS} full words, whose last two may be one surname; a name with a "
    "surname particle or longer than "
    f"{MAX_PERSON_WORDS} words is null, since the caption cannot say where the surname "
    "starts. Either side null makes the short caption null. Display-only: nothing "
    "predicts, evaluates or scores on it."
)

_BIG_CASE_DOCKET_RULE = (
    "`docket_number` is the Court's own docket number, read from committed data only, so "
    "the board still needs no corpus and no credential. Two sources, in this order, and "
    "`docket_number_source` names the one a row used. First the case id itself: a "
    "live-first case's docket id is minted from its docket number in a reserved range "
    "and packs it losslessly, so decoding it needs no record (`case_id`). Otherwise the "
    "committed question-presented labels artifact, which records each labeled case's "
    "docket number beside its case id (`qp-topics`). A CourtListener-keyed case the "
    "labeler has not reached has neither and publishes null — the id carries no docket "
    "number, and the board does not read the corpus for one. `docket_url` is the Court's "
    "supremecourt.gov docket page for a Term-form or application number, null otherwise. "
    "Display-only: nothing predicts, evaluates or scores on either field."
)

_BIG_CASE_ASKING_RULE = (
    "`asking_party` is the side asking the Court to act at the row's `moment` — the "
    "petitioner, applicant, appellant, plaintiff or movant — and `other_party` the side "
    "answering. Both are read from `caption`: the Court's docket names its asking side "
    "first, and the board has no other committed source for the docket's party labels, so "
    "a caption that still carries a label (`Petitioners`, `Applicants`) is checked against "
    "its order and one that carries none is read by order alone. The names are the "
    "short-caption rule's party names, so a side has one exactly where `short_caption` "
    "would. `outcome_lines` are fixed sentences filled with those names, one per action "
    "open at the stage of `moment` (the moment registry's stage, as the row's collapse "
    "reads it): granted and denied for a petition or an application, reversed, affirmed "
    "and vacated for a merits case. Each line names the `side` of the stage's forecast "
    "binary its action falls on, and that is how it pairs with the forecast. A petition "
    "or application forecast is P(granted): `granted` pairs with it and `not-granted` "
    "with its complement, and the granted side also holds a GVR and a summary reversal, "
    "which the grant line does not describe. A merits forecast is P(judgment below "
    "disturbed): `reversed` and `vacated` are both `disturbed` and pair with it together, "
    "`affirmed` is `undisturbed` and pairs with its complement, and neither side is one "
    "line — the mixed in-part outcome is disturbed and has no line, and a dismissal as "
    "improvidently granted or an equally divided affirmance is undisturbed and has none "
    "either. The lines state what each action does for the sides — consequences only, "
    "never likelihood, each action at the same weight — and never who wins beyond what "
    "the action itself does. All three fields are null together, and `asking_declined` "
    "says why: `no_caption`; `not_scotus`; `in_re` (any `In re` caption — an "
    "extraordinary writ such as mandamus, prohibition or habeas — names no second side); "
    "`not_two_sided`; `docket_labels` (a label that contradicts the order, or a "
    "cross-petitioner label); `short_form` (the short-caption rule declines a side, or "
    "both sides shorten to the same name); `original_jurisdiction` (an original docket "
    "number, or, where the docket number is unknown, a caption whose both sides are "
    "sovereigns — a Term-form petition number or an application number is never "
    "original); `cross_petition` (another committed case names the same two parties in "
    f"reverse order with docket dates within {CROSS_PETITION_WINDOW_DAYS} days, so both "
    "sides are asking — an undated pair counts, and a cross-petition whose other half is "
    "not committed is not seen); `stage` (the moment registry declares no stage for "
    "`moment`). What the rule cannot see is a party supporting the other side, such as "
    "the federal government as respondent agreeing with the petitioner, and who stands "
    "behind a name: the names are the caption's short names, so an official sued in that "
    "capacity appears by surname, not as the government. The lines stay about the action "
    "there. Display-only: nothing predicts, evaluates or scores on these fields."
)


_BIG_CASE_SCHEDULE_RULE = (
    "`schedule` and `scheduled` are joined by case id from the committed "
    "`data/schedule/schedule.json`, which the live poll writes from what each pending public "
    "docket's entries name: the conference its newest 'DISTRIBUTED for Conference of ...' "
    "entry names while it is undecided, the day its newest 'SET FOR ARGUMENT on ...' entry "
    "names while a granted case awaits decision and has not been argued on or after that day, "
    "and the newest stated response deadline while the docket is undecided and no response or "
    "waiver has followed it. "
    "`schedule` lists each such date still ahead on the day the schedule was built, earliest "
    "first; `scheduled` is its conference entry alone, or null. The row carries no build "
    "day, so the board moves only when a case's date does; a reader rendering on a later day "
    "drops a date that has since passed rather than show it as upcoming. A schedule moves on "
    "every relist, reschedule and extension, so the fields are display-only and never a "
    "ledger record: nothing predicts, evaluates or scores on them, and no cell is provisioned "
    "with them. Above the rows, `court_next_conference` is that schedule's own court-wide "
    "field, the first conference on or after the day the schedule was built in the Court's "
    "published case distribution schedule, set whether or not any case on the board is "
    "distributed for it, and null where the schedule carries none; "
    "`cases_at_court_next_conference` counts the rows whose `scheduled` conference is that "
    "day: the board's rows distributed for it so far, not the Court's conference list, since "
    "a case off the board is not counted and a relisted case joins only once its "
    "redistribution is docketed. Both follow the same reader rule: a day that has since "
    "passed is dropped, not shown as upcoming."
)


def _big_case_provenance(
    *, process_scope: str = "all", cases_out_of_scope: int = 0
) -> BigCaseProvenance:
    """The board's registered reading rules, worded for the scope it was built at.

    Five of the twelve strings are scope-aware, because each carries a claim about
    the *population* rather than about the method: asserting version-blindness on
    a frozen build, or the frozen build's selection effect on a version-blind
    one, would publish a false caveat inside the artifact a public site reads.
    Deterministic in both arguments, so the board stays byte-stable.
    """
    return BigCaseProvenance(
        reading_rule=_big_case_reading_rule(process_scope),
        collapse_rule=_BIG_CASE_COLLAPSE_RULE,
        leakage_note=_BIG_CASE_LEAKAGE_NOTE,
        leaderboard_divergence=_big_case_leaderboard_divergence(process_scope),
        population=_big_case_population(process_scope, cases_out_of_scope),
        version_scope=_big_case_version_scope(process_scope, cases_out_of_scope),
        rank_resolution=_BIG_CASE_RANK_RESOLUTION,
        no_time_series=_big_case_no_time_series(process_scope),
        caption_rule=_BIG_CASE_CAPTION_RULE,
        short_caption_rule=_BIG_CASE_SHORT_CAPTION_RULE,
        docket_rule=_BIG_CASE_DOCKET_RULE,
        asking_rule=_BIG_CASE_ASKING_RULE,
        schedule_rule=_BIG_CASE_SCHEDULE_RULE,
        process_label=CURRENT_PROCESS_LABEL,
    )


def _newest_run(rows: list[LedgerPrediction]) -> LedgerPrediction:
    """The newest of several runs, under one total order shared by both collapses.

    Newest by :func:`fedcourtsai.integrity.cell_clock` — the harness stamp, not
    the directory name, which an out-of-order re-queue can spell either way —
    with run id and then event id breaking a tie, so a ledger carrying two runs
    at one instant still collapses to the same one on every machine.
    """
    return max(rows, key=lambda row: (cell_clock(row.prediction), row.run_id, row.event_id))


#: One predictor's output on one event — the key a grading joins on.
type _CellKey = tuple[str, str, str]


class _Leakage(NamedTuple):
    """Which runs a committed grading marked leakage-suspected.

    ``runs`` holds the ``(case, event, predictor, run)`` a grading named
    outright through its harness-stamped ``prediction_run_id``. ``run_blind``
    holds the cells whose flagging grading named no run — a record written
    before that field existed — and those resolve the same way every other
    evaluation reader resolves them (:func:`fedcourtsai.store.scored_prediction`):
    to the predictor's **latest** run on the event, which is ``newest``. One
    join rule, not a second one: fanning a run-blind grading out over every run
    would mark a superseded read off a grading that judged a different one.
    """

    runs: set[tuple[str, str, str, str]]
    run_blind: set[_CellKey]
    newest: dict[_CellKey, str]


def _median(values: list[float]) -> float | None:
    """The median of ``values``, or ``None`` when there are none.

    The even case averages the two middle values and rounds, which keeps the
    board byte-stable: an unrounded average of two 4-place numbers can carry a
    binary-float tail that renders differently on a different build.
    """
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return round((ordered[middle - 1] + ordered[middle]) / 2, 4)


def _leakage_index(data_root: Path, predictions: list[LedgerPrediction]) -> _Leakage:
    """The leakage marks the committed gradings carry, resolved onto runs.

    Ledger-only, like everything else here: an ``evaluation.json`` sits in
    ``data/`` beside the prediction it graded. The bit is read through
    :func:`fedcourtsai.integrity.leakage_excluded`, so a **null** is "not
    assessed" here exactly as it is on every scored surface — reading it as a
    suspicion would mark most of the ledger.
    """
    by_cell: dict[_CellKey, list[LedgerPrediction]] = defaultdict(list)
    for row in predictions:
        by_cell[(row.case_id, row.event_id, row.predictor_id)].append(row)
    runs: set[tuple[str, str, str, str]] = set()
    run_blind: set[_CellKey] = set()
    for evaluation in store.iter_evaluations(data_root):
        if not leakage_excluded(evaluation):
            continue
        key = (evaluation.case_id, evaluation.event_id, evaluation.predictor_id)
        if evaluation.prediction_run_id is None:
            run_blind.add(key)
        else:
            runs.add((*key, evaluation.prediction_run_id))
    return _Leakage(
        runs=runs,
        run_blind=run_blind,
        newest={key: _newest_run(rows).run_id for key, rows in by_cell.items()},
    )


def _is_leakage_flagged(row: LedgerPrediction, leakage: _Leakage) -> bool:
    """Whether a grading flagged this run, under the shared evaluation join rule."""
    key = (row.case_id, row.event_id, row.predictor_id)
    if (*key, row.run_id) in leakage.runs:
        return True
    return key in leakage.run_blind and leakage.newest.get(key) == row.run_id


#: The declared forecast moments in **docket order** — the tie-break when two of a
#: case's events carry the same `opened_at`, so a stage progression never inverts on
#: a date collision. Flat rather than stage-major: an interim response comes earlier
#: in a docket's life than a cert CVSG, and the order a reader checks the rule
#: against is the order the docket walks. It is not
#: :data:`fedcourtsai.pipeline.moments.DECLARED_MOMENTS`' own ordering, which is
#: registry order (the cert arrival moment carries a later cert ordinal while
#: preceding every distribution) — a test pins the two against each other, so a newly
#: registered moment cannot arrive without a position here.
_BIG_CASE_MOMENT_ORDER: Final[tuple[tuple[Stage, Moment], ...]] = (
    (Stage.cert, Moment.arrival),
    (Stage.cert, Moment.distribution),
    (Stage.cert, Moment.response_requested),
    (Stage.cert, Moment.relist),
    (Stage.interim, Moment.arrival),
    (Stage.interim, Moment.response_requested),
    (Stage.interim, Moment.response_filed),
    (Stage.cert, Moment.cvsg),
    (Stage.cert, Moment.sg_brief),
    (Stage.merits, Moment.grant),
    (Stage.merits, Moment.briefed),
    (Stage.merits, Moment.argued),
)

_BIG_CASE_MOMENT_RANK: Final[dict[tuple[Stage, Moment], int]] = {
    pair: rank for rank, pair in enumerate(_BIG_CASE_MOMENT_ORDER)
}


def _moment_rank(event_id: str) -> int:
    """Where ``event_id`` sits in the docket's stage progression.

    ``-1`` for an event the moment registry does not declare — an entry-pinned
    event, or an id written before that table existed. Sorting those *below*
    every declared moment is the conservative direction for a tie-break that
    decides which moment a case is collapsed to: an id whose stage cannot be
    stated never displaces a moment whose stage can. The final tie-break is the
    event id, so the order stays total either way.
    """
    spec = moment_registry.spec_for(event_id)
    if spec is None:
        return -1
    return _BIG_CASE_MOMENT_RANK.get((spec.stage, spec.moment), -1)


def _event_definitions(
    rows: list[LedgerPrediction], *, data_root: Path
) -> dict[str, PredictableEvent | None]:
    """Each predicted event's ``event.yaml``, read once for the whole row.

    ``None`` where the ledger carries predictions under an event whose definition
    is absent — which `validate` refuses but the board reports rather than fails
    on. Read once because two readers need it: the moment choice needs
    ``opened_at``, and the per-event history needs the title.
    """
    paths = CasePaths(data_root, rows[0].court_id, rows[0].docket_id)
    definitions: dict[str, PredictableEvent | None] = {}
    for event_id in sorted({row.event_id for row in rows}):
        event_file = paths.event(event_id).event_file
        definitions[event_id] = (
            read_model(event_file, PredictableEvent) if event_file.is_file() else None
        )
    return definitions


def _moment_key(
    event_id: str, rows: list[LedgerPrediction], definition: PredictableEvent | None
) -> tuple[date, int, str]:
    """The docket-order key one predicted event is chosen on.

    ``opened_at`` first — the docket's own date, which is why a re-predict cannot
    move a case's moment — then the stage progression, then the event id so the
    order is total.

    ``opened_at`` is the *event's* date, which for the cert petition baseline is
    docketing rather than the distribution it declares
    (``opened_at_is_the_moment=False`` in :mod:`fedcourtsai.pipeline.moments`).
    It is ordered on anyway: the distribution has no date in committed data, and
    docketing is still a docket fact that moves only when the docket does, which
    is the property the choice rests on. The registered prose names the exception
    so a published ``moment_opened_at`` is not read as the moment's own day.

    An event whose definition records no ``opened_at`` (or carries
    no definition at all) falls back to the day of its **first** prediction's
    harness clock: the earliest run is the one that dates the moment, since a
    later re-predict of the same moment must not make it look newer than a moment
    minted after it.
    """
    opened_at = definition.opened_at if definition is not None else None
    if opened_at is None:
        opened_at = min(cell_clock(row.prediction) for row in rows).date()
    return (opened_at, _moment_rank(event_id), event_id)


def _case_moment(
    by_event: dict[str, list[LedgerPrediction]],
    definitions: dict[str, PredictableEvent | None],
) -> str:
    """The case's current moment: the newest predicted event, chosen from the docket."""
    return max(
        by_event,
        key=lambda event_id: _moment_key(event_id, by_event[event_id], definitions[event_id]),
    )


def _big_case_read(row: LedgerPrediction, *, repo_url: str, leakage: _Leakage) -> BigCaseRead:
    """One collapsed run rendered as a board entry.

    ``cell_url`` is built only from a repo-relative ``cell_path``. Under an
    absolute data root the path is the build machine's, and concatenating that
    onto the repository URL would publish a link to a directory on a runner.
    """
    prediction = row.prediction
    linkable = bool(repo_url) and not row.cell_path.startswith("/")
    return BigCaseRead(
        predictor_id=row.predictor_id,
        run_id=row.run_id,
        mode=prediction.context.mode if prediction.context is not None else None,
        probability=prediction.probability,
        predicted_disposition=prediction.predicted_disposition,
        granted=prediction.granted,
        confidence=prediction.confidence,
        big_case_score=prediction.big_case_score,
        big_case_rationale=prediction.big_case_rationale,
        cell_path=row.cell_path,
        cell_url=f"{repo_url.rstrip('/')}/{row.cell_path}" if linkable else None,
        leakage_suspected=_is_leakage_flagged(row, leakage),
    )


def _big_case_events(
    rows: list[LedgerPrediction],
    *,
    definitions: dict[str, PredictableEvent | None],
    data_root: Path,
    repo_url: str,
    leakage: _Leakage,
) -> list[BigCaseEvent]:
    """One case's predicted events, each with every predictor's newest read of it.

    The board's **history** collapse, and a different one from the row's: here a
    read is a predictor's newest run on *that* event, so a predictor's read of an
    earlier moment stays visible rather than being averaged into a row that
    collapsed the case to a later one.

    The outcome is read from the event's own ``outcome.json`` rather than from
    the corpus: the board is ledger-only by contract, and a committed outcome is
    the resolution the ledger itself records. A **voided** event's outcome
    records another petition, so it is shown as none rather than beside reads
    of the event's own subject (:mod:`fedcourtsai.voids`).
    """
    by_event: dict[str, dict[str, list[LedgerPrediction]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        by_event[row.event_id][row.predictor_id].append(row)
    events: list[BigCaseEvent] = []
    for event_id in sorted(by_event):
        event_paths = CasePaths(data_root, rows[0].court_id, rows[0].docket_id).event(event_id)
        definition = definitions[event_id]
        outcome = (
            read_model(event_paths.outcome, Outcome)
            if event_paths.outcome.is_file() and not is_voided(rows[0].case_id, event_id)
            else None
        )
        events.append(
            BigCaseEvent(
                event_id=event_id,
                title=definition.title if definition is not None else None,
                actual_disposition=outcome.actual_disposition if outcome is not None else None,
                resolved_at=outcome.resolved_at if outcome is not None else None,
                reads=[
                    _big_case_read(
                        _newest_run(by_event[event_id][predictor_id]),
                        repo_url=repo_url,
                        leakage=leakage,
                    )
                    for predictor_id in sorted(by_event[event_id])
                ],
            )
        )
    return events


def _big_case_status(
    events: list[BigCaseEvent],
) -> Literal["pending", "partly_resolved", "resolved"]:
    """A case's resolution state, from committed outcomes on its predicted events."""
    resolved = sum(1 for event in events if event.resolved_at is not None)
    if resolved == 0:
        return "pending"
    return "resolved" if resolved == len(events) else "partly_resolved"


def _committed_docket_numbers(data_root: Path) -> dict[str, str]:
    """Case id to docket number, from the committed qp-topic labels artifact.

    The one committed file that records a CourtListener-keyed case's docket
    number. Absent until a labeling batch has landed, which is simply an empty
    map: the rows it would have filled publish no docket number.
    """
    path = qp_topic_labels_path(data_root)
    if not path.is_file():
        return {}
    try:
        labels = read_model(path, QpTopicLabels)
    except (ValueError, OSError) as exc:
        # A display field is not worth the daily board: an unreadable labels file
        # costs its rows their docket numbers, loudly, and nothing else.
        print(
            f"big-cases: warning: {path} unreadable ({type(exc).__name__}); "
            "CourtListener-keyed rows publish no docket number",
            file=sys.stderr,
        )
        return {}
    return {entry.case_id: entry.docket_number.strip() for entry in labels.entries}


def _committed_schedule(data_root: Path) -> tuple[dict[str, list[BigCaseScheduled]], date | None]:
    """Case id to its upcoming dates, earliest first, and the Court's next conference.

    Only the dates the schedule itself still holds upcoming: a conference,
    argument day or response deadline that had passed when the schedule was
    written carries no upcoming date, and joins as none. The Court's next
    conference is the schedule's own court-wide field, already judged against
    the day it was built. Both absent when no live poll has written the file,
    and an unreadable file degrades the same way, loudly: a display field is
    not worth the board.
    """
    path = schedule_path(data_root)
    if not path.is_file():
        return {}, None
    try:
        committed = read_model(path, Schedule)
    except (ValueError, OSError) as exc:
        print(
            f"big-cases: warning: {path} unreadable ({type(exc).__name__}); "
            "rows publish no scheduled date",
            file=sys.stderr,
        )
        return {}, None
    joined: dict[str, list[BigCaseScheduled]] = {}
    for entry in committed.entries:
        days: list[BigCaseScheduled] = []
        if entry.next_conference is not None:
            days.append(BigCaseScheduled(kind="conference", date=entry.next_conference))
        if entry.argument is not None and entry.argument.upcoming is not None:
            days.append(BigCaseScheduled(kind="argument", date=entry.argument.upcoming))
        if entry.response_due is not None and entry.response_due.upcoming is not None:
            days.append(BigCaseScheduled(kind="response_due", date=entry.response_due.upcoming))
        if days:
            joined[entry.case_id] = sorted(days, key=lambda day: (day.date, day.kind))
    return joined, committed.court_next_conference


@dataclass(frozen=True)
class _CaptionIndex:
    """Every committed event title's two first-named parties, and each case's dates.

    What the cross-petition test reads: a case is one of a pair where another
    committed case names the same two parties in reverse order, dated close
    enough to be the same Term's filings.
    """

    cases_by_heads: Mapping[tuple[str, str], frozenset[str]]
    dates_by_case: Mapping[str, frozenset[date]]

    def mirrored(self, case_id: str, heads: tuple[str, str]) -> bool:
        """Whether another case's caption mirrors ``heads`` within the cross-petition window.

        An undated case on either side cannot be ruled out, so it counts: the
        decline is the cheap direction.
        """
        own = self.dates_by_case.get(case_id, frozenset())
        for other in self.cases_by_heads.get((heads[1], heads[0]), frozenset()):
            if other == case_id:
                continue
            theirs = self.dates_by_case.get(other, frozenset())
            if not own or not theirs:
                return True
            if min(abs((a - b).days) for a in own for b in theirs) <= CROSS_PETITION_WINDOW_DAYS:
                return True
        return False


def _committed_caption_index(data_root: Path) -> _CaptionIndex:
    """The caption index over every committed SCOTUS ``event.yaml``, predicted or not.

    The whole ledger rather than the board's own cases, because the other half of
    a cross-petition pair need not have been predicted. Parsed with the C loader
    (:func:`fedcourtsai.serialize.load_yaml`): the scan is every event definition
    in the tree.
    """
    cases_by_heads: dict[tuple[str, str], set[str]] = defaultdict(set)
    dates_by_case: dict[str, set[date]] = defaultdict(set)
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return _CaptionIndex(cases_by_heads={}, dates_by_case={})
    for path in sorted(cases_dir.glob("scotus/*/events/*/event.yaml")):
        try:
            raw = load_yaml(path.read_text())
        except (yaml.YAMLError, OSError, ValueError) as exc:
            # A display field is not worth the daily board: an unreadable definition
            # drops out of the cross-petition test, loudly, and nothing else.
            print(
                f"big-cases: warning: {path} unreadable ({type(exc).__name__}); "
                "left out of the cross-petition test",
                file=sys.stderr,
            )
            continue
        if not isinstance(raw, dict):
            continue
        case_id = raw.get("case_id")
        if not isinstance(case_id, str):
            continue
        opened_at = raw.get("opened_at")
        if isinstance(opened_at, str):
            opened_at = _parse_date(opened_at)
        if isinstance(opened_at, date):
            dates_by_case[case_id].add(opened_at)
        title = raw.get("title")
        heads = caption_heads(title if isinstance(title, str) else None)
        if heads is not None:
            cases_by_heads[heads].add(case_id)
    return _CaptionIndex(
        cases_by_heads={heads: frozenset(ids) for heads, ids in cases_by_heads.items()},
        dates_by_case={case_id: frozenset(days) for case_id, days in dates_by_case.items()},
    )


def _parse_date(text: str) -> date | None:
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


@dataclass(frozen=True)
class _AskingFields:
    """The four asking fields of one row: the sides and lines, or the decline."""

    asking: str | None = None
    other: str | None = None
    lines: list[BigCaseOutcomeLine] | None = None
    declined: AskingDeclineReason | None = None


def _asking_fields(
    caption: str | None,
    *,
    case_id: str,
    court_id: str,
    moment: str,
    docket_number: str | None,
    captions: _CaptionIndex,
) -> _AskingFields:
    """A row's asking side, other side and outcome lines, or why it has none."""
    spec = moment_registry.spec_for(moment)
    stage = spec.stage if spec is not None else None
    heads = caption_heads(caption)
    sides = asking_sides(
        caption,
        court_id=court_id,
        docket_number=docket_number,
        stage=stage,
        mirrored=heads is not None and captions.mirrored(case_id, heads),
    )
    if not isinstance(sides, AskingSides):
        return _AskingFields(declined=sides)
    if stage is None:  # unreachable: asking_sides declines a moment with no stage
        return _AskingFields(declined="stage")
    return _AskingFields(
        asking=sides.asking,
        other=sides.other,
        lines=[
            BigCaseOutcomeLine(action=action, side=side, line=line)
            for action, side, line in outcome_lines(stage, sides)
        ],
    )


def _docket_number(
    docket_id: int, case_id: str, committed: Mapping[str, str]
) -> tuple[str, Literal["case_id", "qp-topics"]] | None:
    """A case's docket number and the source it came from, or ``None``.

    The case id first, because a reserved-range id *is* the docket number and
    so cannot disagree with the case; the labels artifact only where the id is
    a CourtListener one.
    """
    decoded = reserved_docket_number(docket_id)
    if decoded is not None:
        return decoded, "case_id"
    recorded = committed.get(case_id)
    return (recorded, "qp-topics") if recorded else None


def _big_case_row(
    case_rows: list[LedgerPrediction],
    *,
    eligible: list[LedgerPrediction],
    data_root: Path,
    repo_url: str,
    leakage: _Leakage,
    docket_numbers: Mapping[str, str],
    captions: _CaptionIndex,
    frozen: bool = False,
) -> BigCaseRow | None:
    """One case's board row, or ``None`` where no predictor holds a current score.

    The moment is chosen first and the panel is read off it, so the reads the mean
    pools are answers to the same question: a predictor whose newest run sits on an
    older moment is absent from the row rather than pooled into it, and its read
    stays under its own event as history. The population filter lives here rather
    than in the caller because it is the same computation: a case is on the board
    iff the collapse leaves at least one number to average.

    ``eligible`` is ``case_rows`` filtered to the runs ``process_scope`` admits,
    and it is what every row-level figure is computed from — the moment included,
    so an out-of-scope run cannot move a case's moment any more than it can be
    its read. ``case_rows`` stays whole and feeds only ``events``, which is where
    the excluded runs remain visible as history.

    ``frozen`` names each current read's counting window. The row's mean pools
    *predictors*, one read each, so on a ledger where a successor has closed a
    window it can pool reads from different windows; it is not split by window
    because nothing here is a per-predictor series — no score, no ranking, no
    figure that follows one forecaster across cases — and each read names its
    own window instead.
    """
    if not eligible:
        return None
    by_event: dict[str, list[LedgerPrediction]] = defaultdict(list)
    for row in eligible:
        by_event[row.event_id].append(row)
    definitions = _event_definitions(case_rows, data_root=data_root)
    moment = _case_moment(by_event, definitions)
    by_predictor: dict[str, list[LedgerPrediction]] = defaultdict(list)
    for row in by_event[moment]:
        by_predictor[row.predictor_id].append(row)
    current = {
        predictor_id: _newest_run(runs) for predictor_id, runs in sorted(by_predictor.items())
    }
    scores = [
        row.prediction.big_case_score
        for row in current.values()
        if row.prediction.big_case_score is not None
    ]
    if not scores:
        return None
    events = _big_case_events(
        case_rows,
        definitions=definitions,
        data_root=data_root,
        repo_url=repo_url,
        leakage=leakage,
    )
    moment_definition = definitions[moment]
    first = case_rows[0]
    caption = moment_definition.title if moment_definition is not None else None
    docket = (
        _docket_number(first.docket_id, first.case_id, docket_numbers)
        if first.court_id == "scotus"
        else None
    )
    asking = _asking_fields(
        caption,
        case_id=first.case_id,
        court_id=first.court_id,
        moment=moment,
        docket_number=docket[0] if docket is not None else None,
        captions=captions,
    )
    return BigCaseRow(
        case_id=first.case_id,
        court_id=first.court_id,
        docket_id=first.docket_id,
        moment=moment,
        moment_opened_at=moment_definition.opened_at if moment_definition is not None else None,
        caption=caption,
        caption_event_id=moment,
        short_caption=short_caption(caption),
        docket_number=docket[0] if docket is not None else None,
        docket_number_source=docket[1] if docket is not None else None,
        docket_url=docket_page_url(docket[0]) if docket is not None else None,
        asking_party=asking.asking,
        other_party=asking.other,
        outcome_lines=asking.lines,
        asking_declined=asking.declined,
        status=_big_case_status(events),
        mean_big_case_score=round(sum(scores) / len(scores), 4),
        n=len(scores),
        score_min=min(scores),
        score_max=max(scores),
        score_range=round(max(scores) - min(scores), 4),
        leakage_suspected=any(_is_leakage_flagged(row, leakage) for row in current.values()),
        current_reads=[
            BigCaseCurrentRead(
                predictor_id=predictor_id,
                event_id=row.event_id,
                run_id=row.run_id,
                big_case_score=row.prediction.big_case_score,
                big_case_rationale=row.prediction.big_case_rationale,
                leakage_suspected=_is_leakage_flagged(row, leakage),
                process_window=(
                    window_label(window_of(row.prediction.process_version)) if frozen else None
                ),
            )
            for predictor_id, row in current.items()
        ],
        events=events,
    )


def build_big_case_board(
    *,
    data_root: Path,
    repo_url: str = DEFAULT_REPO_TREE_URL,
    process_scope: Literal["frozen", "all"] = "all",
) -> BigCaseBoard:
    """Roll the committed predictions into the case-centric big-case board.

    Ledger-only: it reads ``data/`` and nothing else — the predictions, the
    committed qp-topic labels for the docket numbers a CourtListener id does not
    carry, every committed event definition's caption for the cross-petition
    test, and the committed schedule for each row's upcoming dates and the
    Court's next conference — with no
    corpus, no network, no credentials, no clock, so it runs anywhere a
    checkout exists and reruns over
    an unchanged ledger reproduce the artifact byte for byte. That is also why it
    stamps no time and no commit: the board's vintage is the commit that wrote
    it.

    What it computes is one number per case: the mean of the predictors' current
    stakes reads, `n` beside it always. What it deliberately does **not** compute
    is anything about how good those reads are — a stakes read resolves against
    nothing, so the board carries no score, no ranking of predictors, and no
    exclusion borrowed from the scored surfaces.

    ``process_scope`` is the one exclusion it can apply, and only to **current
    reads**. The default is ``all`` — version-blind, every committed run eligible
    — because that is what a census means and a stakes read has no performance
    claim for a partition to protect. ``frozen`` is the **comparison build**:
    a run is eligible only where it is its predictor's counted forecast of its
    event (:func:`fedcourtsai.store.ledger_counts` — a counting window admits
    its harness stamp, and no earlier window holds that predictor's counted
    cell on the event). It is not this board with fewer rows. A resolved
    case is never re-predicted and the re-predict rule re-owes no cert arrival,
    sg-brief or relist moment and no merits moment, so the frozen build is a
    live-cert-and-interim slice of a selected population, which is why the
    artifact states the hold-out beside its own row count. Neither setting
    touches ``events``, which carries every committed run of the case as history
    — an excluded run is relegated, never hidden.
    """
    predictions = store.iter_predictions(data_root)
    by_case: dict[str, list[LedgerPrediction]] = defaultdict(list)
    eligible_by_case: dict[str, list[LedgerPrediction]] = defaultdict(list)
    predictors: set[str] = set()
    counted = store.ledger_counts(predictions) if process_scope == "frozen" else None
    for index, row in enumerate(predictions):
        by_case[row.case_id].append(row)
        if counted is None or counted[index]:
            eligible_by_case[row.case_id].append(row)
            # The roster is the predictors the board can *publish*, so it is the
            # in-scope one: a predictor whose every run is out of scope would
            # otherwise render as a column of blanks on every row.
            predictors.add(row.predictor_id)
    leakage = _leakage_index(data_root, predictions)
    docket_numbers = _committed_docket_numbers(data_root)
    captions = _committed_caption_index(data_root)
    scheduled, court_next_conference = _committed_schedule(data_root)
    rows = [
        board_row
        for case_id in sorted(by_case)
        if (
            board_row := _big_case_row(
                by_case[case_id],
                eligible=eligible_by_case[case_id],
                data_root=data_root,
                repo_url=repo_url,
                leakage=leakage,
                docket_numbers=docket_numbers,
                captions=captions,
                frozen=process_scope == "frozen",
            )
        )
        is not None
    ]
    # The schedule is joined after the collapse: it is a fact about the docket,
    # not about any read, so it plays no part in which cases make the board.
    rows = [
        row.model_copy(
            update={
                "schedule": scheduled[row.case_id],
                "scheduled": next(
                    (day for day in scheduled[row.case_id] if day.kind == "conference"), None
                ),
            }
        )
        if row.case_id in scheduled
        else row
        for row in rows
    ]
    rows.sort(key=lambda row: (-row.mean_big_case_score, -row.n, row.case_id))
    # Two different facts, kept apart: a case whose in-scope reads carry no number
    # is a panel that declined, and a case with no in-scope run at all is a panel
    # this build refused to read. Pooling them would publish the scope's hold-out
    # as though the predictors had had nothing to say.
    out_of_scope = sum(1 for case_id in by_case if not eligible_by_case[case_id])
    scored_case_ids = {row.case_id for row in rows}
    without_score = sum(
        1 for case_id in by_case if eligible_by_case[case_id] and case_id not in scored_case_ids
    )
    coverage = Counter(row.n for row in rows)
    unscored = [read for row in rows for read in row.current_reads if read.big_case_score is None]
    return BigCaseBoard(
        cases=len(rows),
        cases_without_score=without_score,
        cases_out_of_scope=out_of_scope,
        predictors=sorted(predictors),
        current_reads=sum(len(row.current_reads) for row in rows),
        scored_reads=sum(row.n for row in rows),
        # A rationale is what separates the two, and it is the robust split: it
        # holds on any cell, where a process-label test would have to enumerate
        # which labels predate the amendment.
        declared_no_view=sum(1 for read in unscored if read.big_case_rationale),
        missing_reads=sum(1 for read in unscored if not read.big_case_rationale),
        rows_with_leakage_flag=sum(1 for row in rows if row.leakage_suspected),
        median_adjacent_gap=_median(
            [
                round(first.mean_big_case_score - second.mean_big_case_score, 4)
                for first, second in pairwise(rows)
            ]
        ),
        median_score_range=_median([row.score_range for row in rows]),
        coverage=[BigCaseCoverage(n=n, cases=coverage[n]) for n in sorted(coverage, reverse=True)],
        rows=rows,
        court_next_conference=court_next_conference,
        cases_at_court_next_conference=(
            None
            if court_next_conference is None
            else sum(
                1
                for row in rows
                if row.scheduled is not None and row.scheduled.date == court_next_conference
            )
        ),
        process_scope=process_scope,
        frozen_process=frozen_process_record(),
        provenance=_big_case_provenance(
            process_scope=process_scope, cases_out_of_scope=out_of_scope
        ),
    )


def _md_cell(text: str) -> str:
    """One field made safe to sit in a Markdown table cell.

    Table cells are delimited by pipes and broken by newlines, and a caption is
    docket text this project did not write, so both are neutralized rather than
    trusted to be absent.
    """
    return " ".join(text.split()).replace("|", "\\|")


def _big_case_score_cell(read: BigCaseCurrentRead | None) -> str:
    """One predictor's cell: its score, the em dash that means *no score*, or blank.

    The three are different facts and the table has to keep them apart. A score
    is a number. An em dash is a read that carries none — never a zero, which
    would fabricate a panel opinion. A blank is a predictor with no run on the
    case's current moment, which is a coverage gap on that moment rather than a
    withheld view — it may hold a read of an earlier one, which the per-event
    entries carry as history.
    """
    if read is None:
        return ""
    return "—" if read.big_case_score is None else f"{read.big_case_score:.2f}"


def render_big_case_markdown(board: BigCaseBoard) -> str:
    """Render a :class:`BigCaseBoard` as the analytics-side companion document.

    Leads with the reading rules, because the single most available misreading
    of this table is that a high mean means a likely grant. Then the whole board
    rather than a top-N cut: the document is reviewed as a diff, and a cut would
    hide every movement below the cut line. The per-event detail — each cell's
    forecast, its rationale and its link — stays in the JSON sibling, which is
    what the site renders. Deterministic; safe on the empty board.
    """
    lines = ["# Big-case board", ""]
    if not board.rows:
        lines.append(
            "_Empty — no committed prediction carries a stakes read yet._"
            if board.process_scope == "all"
            else "_Empty — no **frozen-process** stakes read yet. The ledger may hold "
            "plenty; `--process-scope all` is the census._"
        )
        return "\n".join(lines) + "\n"

    provenance = board.provenance or _big_case_provenance(
        process_scope=board.process_scope, cases_out_of_scope=board.cases_out_of_scope
    )
    coverage = ", ".join(f"{entry.n} → {entry.cases} case(s)" for entry in board.coverage)
    gap = "—" if board.median_adjacent_gap is None else f"{board.median_adjacent_gap:.3f}"
    spread = "—" if board.median_score_range is None else f"{board.median_score_range:.3f}"
    lines += [
        "Which cases the predictors think matter, and where they disagree. One row per "
        + "predicted case, carrying each predictor's current `big_case_score` and the mean "
        + "across the predictors that gave one.",
        "",
        f"**How to read this.** {provenance.reading_rule}",
        "",
        f"**The rank column.** {provenance.rank_resolution} Here the median gap between "
        f"neighbouring rows is **{gap}** and the median spread inside a row's own panel is "
        f"**{spread}**.",
        "",
        f"**Leakage.** {provenance.leakage_note} {board.rows_with_leakage_flag} of "
        f"{board.cases} row(s) carry the mark, shown in the `leak` column.",
        "",
        f"**The collapse.** {provenance.collapse_rule}",
        "",
        f"**Against the other collapses.** {provenance.leaderboard_divergence}",
        "",
        f"**Population.** {provenance.population}",
        "",
        f"**Process scope.** Built at `process_scope: {board.process_scope}`"
        + (
            f", holding {board.cases_out_of_scope} case(s) off the board"
            if board.cases_out_of_scope
            else ""
        )
        + f". {provenance.version_scope} The label in force today is "
        + f"`{provenance.process_label}`.",
        "",
        f"**No time series.** {provenance.no_time_series}",
        "",
        f"**Captions.** {provenance.caption_rule}",
        "",
        f"**Coverage.** {board.cases} case(s) ranked over {board.current_reads} current "
        f"read(s) from {len(board.predictors)} predictor(s) "
        f"({', '.join(board.predictors)}), of which {board.scored_reads} carry a score. The "
        f"other {board.current_reads - board.scored_reads} are excluded from every mean and "
        "render as an em dash in the predictor columns — **not as a zero**, which would "
        f"fabricate a panel opinion. They split into {board.declared_no_view} declared no "
        "view(s), where the cell weighed the stakes and said it could not place them, and "
        f"{board.missing_reads} missing read(s) with no rationale — "
        + (
            "mostly elicited under the earlier prompt, where the field was optional, "
            "since this build reads cells either side of that amendment — but a "
            "post-amendment cell that simply omitted the rationale lands here too, and "
            "this count does not separate them"
            if board.process_scope == "all"
            else "and on this build that is not the earlier prompt's doing: every current "
            "read here post-dates the amendment that made the field required, so each is "
            "a cell that owed a rationale and gave none"
        )
        + f". {board.cases_without_score} predicted case(s) carry no scored read on their "
        "current moment and are off the board"
        + (
            f", and a further {board.cases_out_of_scope} are held off it by "
            "`process_scope` — a different fact, and not the panel declining to score them"
            if board.cases_out_of_scope
            else ""
        )
        + ". A **blank** "
        "predictor column is different again: that predictor has no run on the case's "
        "current moment, which is a coverage gap on that moment rather than a withheld "
        "view — it may hold a read of an earlier moment, carried in the per-event entries "
        f"as history. Cases by scoring predictors: {coverage}.",
        "",
        # The moment gets its own column because the caption cannot carry it: a
        # party caption is the same string at every moment of a case, so a row
        # whose mean and `n` moved because its moment moved would otherwise show
        # no cause in the diff this document is reviewed as.
        "| # | case | caption | moment | mean | n | range | "
        + " | ".join(board.predictors)
        + " | status | leak |",
        "| --: | --- | --- | --- | --: | --: | --: | "
        + " | ".join("--:" for _ in board.predictors)
        + " | --- | --- |",
    ]
    for rank, row in enumerate(board.rows, start=1):
        reads = {read.predictor_id: read for read in row.current_reads}
        cells = " | ".join(
            _big_case_score_cell(reads.get(predictor_id)) for predictor_id in board.predictors
        )
        lines.append(
            f"| {rank} | `{row.case_id}` | {_md_cell(row.caption or '—')} | "
            f"{f'`{row.moment}`' if row.moment else '—'} | "
            f"{row.mean_big_case_score:.3f} | {row.n} | {row.score_range:.3f} | {cells} | "
            f"{row.status} | {'yes' if row.leakage_suspected else '—'} |"
        )
    lines += [
        "",
        "Read `n` before quoting a mean, and read `range` beside it — a mean of 0.5 over "
        + "reads of 0.5 and 0.5 is a panel that agrees, and one over 0.1 and 0.9 is a panel "
        + "that does not. A `yes` in `leak` means at least one of the row's reads sits on a "
        + "cell a judge flagged as having seen its own outcome; that row is evidence about "
        + "the cell, not about the case. Read `moment` before comparing two rows: each row "
        + "is one moment, so its mean is comparable across its own predictors, but two rows "
        + "on different moments answer different questions and the `#` column orders across "
        + "them regardless.",
    ]
    return "\n".join(lines) + "\n"
