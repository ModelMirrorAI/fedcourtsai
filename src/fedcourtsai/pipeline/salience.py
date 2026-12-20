"""The salience gate: deterministic scoring and per-conference selection.

The write pass behind salience-ordered prediction scope (see ``docs/salience.md``).
It scores every in-scope SCOTUS case with the **active frozen** salience
function and latches ``salience_selected`` on the fundable slice: each conference
cohort's top-``N`` by score, plus the always-include carve-outs (CVSG petitions
and anything at/above the salience floor), which sit *above* ``N``, plus the
**interim reserve** — up to ``interim_reserve_slots`` pending substantive
applications per pass, a quota of its own beside ``N`` that takes nothing
from a cohort's rank fill (``docs/salience.md``, *The interim docket*).

Two invariants make the pass safe to re-run over a live conference:

- **Sticky selection.** ``salience_selected`` is a one-way latch
  (:func:`fedcourtsai.corpus.latch_salience_selected` only ever sets it), so a
  petition selected early keeps its committed forward prediction even if fresher
  petitions later out-rank it. The pass never de-selects; the realized selected
  count may drift above ``N``. The one sanctioned clear lives in this module
  too — :func:`unlatch_overselected`, a maintainer-run migration for the
  overhang a capacity resize leaves, never part of the pass.
- **Per-conference cohorts.** The cap is applied within each
  ``distributed_for_conference`` cohort, so "why this case and not that one"
  replays against one conference's candidate pool at a fixed score version. A
  petition not yet distributed for conference is scored but not selected — it is
  not up for prediction yet — unless the active scorer selects arrivals
  (``selects_arrivals``), in which case a second, cohort-less pass latches the
  arrival picks (the keyed random draw plus the carve-in predicate) and mints
  each pick's arrival event, with no rank and no capacity: the arrival cohort
  rides beside ``N``, never inside it. A petition already **decided**
  (:func:`fedcourtsai.corpus.resolution_date` is not ``None``) is scored (the
  board's historical rows still want a band) but never enters a cohort, so a
  historical conference's decided docket cannot be newly latched — it has no
  open event to predict, and counting it would muddy "selected = tournament
  spend" on the salience board.

The score is recomputed every run (a pure function of the row's current features);
only the selection latch persists. This module owns no destructive behavior — it
writes only the ``salience_*`` columns; the read-time enforcement that consumes the
latch lives elsewhere.

**Scoring is versioned by registry, not by edit.** :data:`SCORERS` holds every
frozen salience version as a :class:`SalienceScorer` — score function, band
function, band names, always-include rule, and the distribution parse the
ranking's primary feature is read under, together, because each of them decides
what a band label means. :func:`distribution_census` is the read-only artifact
that measures what a candidate parse would move before any version pins it.
:data:`SALIENCE_VERSION` names the **active** one: the
version the live pass scores with and stamps onto the corpus and onto every
:class:`~fedcourtsai.schemas.PredictionContext`. A refit registers a new version
beside the old rather than editing it, so a past ranking always replays against
the function that produced it, and the base-rate pool stays pinned to the scorer
whose band it is quoting (``pipeline.base_rates._pooled_band_rate``).

The corpus itself is deliberately **single-version**: ``salience_score`` and
``salience_version`` are one column each, holding the active scorer's view. What
makes history safe is not the corpus but the frozen band and version on each
committed prediction — so re-pointing the active version can never retroactively
re-band a prediction already written.
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from types import MappingProxyType

from .. import corpus
from ..config import SalienceConfig
from ..paths import CasePaths
from ..schemas import (
    DistributionBandTransition,
    DistributionCensus,
    DistributionCensusBand,
    DistributionCensusTerm,
    Moment,
    ReserveOccupant,
    SalienceSelectionResult,
    SalienceUnlatchResult,
    Stage,
)
from ..supremecourt import parse_scotus_application_number
from . import caption, cert_signals, moments

logger = logging.getLogger(__name__)

# The **active** salience-function version: the one the live selection pass scores
# and stamps with. A refit is a NEW version registered alongside, never an
# in-place edit, so any past ranking replays against the function that produced
# it — see :data:`SCORERS`.
SALIENCE_VERSION = "sal-v10"

# sal-v1 builds a ranking score from empirical grant rates. Every constant below
# is a real SCOTUS cert grant rate from ``metrics/statpack.md``,
# so the ranking is interpretable and grounded in reality rather than invented
# weights. The primary signal is the stronger of the petition's *own-trajectory*
# grant rates — relist bucket and CVSG — and the originating circuit rides only as
# a small nudge (a circuit's marginal already reflects its relist mix, so treating
# it as a co-equal signal would double-count and inflate every petition from a
# high-grant circuit). The joint/compounding cut is deferred to a later
# version (sal-v2 reuses this score unchanged). Frozen for
# sal-v1: a refit is a new version.
_RELIST_GRANT_RATE: dict[int, float] = {0: 0.008, 1: 0.078}
_RELIST_HIGH_RATE = 0.394  # 2+ relists (the relist-3+ empirical dip is small-sample noise)
_RELIST_UNKNOWN_RATE = 0.024  # never live-parsed: a conservative sub-relist-1 sentinel
# (the most recent Term's overall grant rate, statpack Term table), so an unscanned
# petition ranks below any known relist count rather than being assumed distributed.
_CVSG_GRANT_RATE = 0.283
# How much the originating circuit's grant rate nudges the score — a bounded
# secondary tie-breaker (at most ~0.046 for cadc), never enough to lift a
# low-relist petition over the always-include floor on its own.
_CIRCUIT_WEIGHT = 0.1
_CIRCUIT_GRANT_RATE: dict[str, float] = {
    "ca1": 0.065,
    "ca2": 0.228,
    "ca3": 0.160,
    "ca4": 0.254,
    "ca5": 0.257,
    "ca6": 0.155,
    "ca7": 0.102,
    "ca8": 0.186,
    "ca9": 0.168,
    "ca10": 0.245,
    "ca11": 0.229,
    "cadc": 0.457,
    "cafc": 0.200,
}
_CIRCUIT_DEFAULT_RATE = 0.05  # state courts / unlinked petitions: grant rarely in the sample

# Bounded per-direction sample of selected case ids, for the run log / PR note.
_MAX_SAMPLE = 20

# The Term's opening "long conference" sits in late September; every other
# conference runs during the Term (October-June). The Court holds no *regular*
# September conference, so keying the larger cap on the month cleanly identifies
# the long conference without a separate calendar. Used only to pick the capacity.
_LONG_CONFERENCE_MONTH = 9


#: The sal-v2 arrival draw's key — deliberately a string literal, never
#: `SALIENCE_VERSION`: the assignment is fixed by registration, so the
#: pointer flips and the draw does not, and a later version that wants an
#: arrival slice registers its own key (a new pre-registered population,
#: never a silent re-draw of this one). Re-running the draw under this key
#: over the same case ids reproduces the same slice, for the replay and for
#: any skeptic, and no selection rule can steer it (the hash input is the
#: public case id and this public constant).
_ARRIVAL_DRAW_KEY = "sal-v2"

#: When the sal-v2 arrival cohort begins: the OT2026 docket-year roll. A case
#: filed before this instant is not at its arrival moment — it is the standing
#: pre-registration-era backlog, which includes years of never-resolved
#: data-gap rows whose `distribution_count` was simply never parsed (a dry run
#: over the 2026-08 corpus finds ~560 such rows the draw would otherwise
#: latch, against the cohort's budgeted ~95/Term). Registration-fixed like
#: the draw key: moving it changes the arrival population, so a change is a
#: new pre-registered population, never a quiet widening. Backlog cases still
#: earn escalation selection as their trajectory signals accrue.
ARRIVAL_COHORT_SINCE = date(2026, 7, 1)

#: The last filing date the arrival random slice draws over. The slice is a
#: rate-``arrival_sample_rate`` sample of the paid petitions filed from
#: :data:`ARRIVAL_COHORT_SINCE` through this date, the first half of the
#: OT2026 docket year, that a selection pass reached still undistributed and
#: undecided, and a petition filed later is outside it whatever its hash. A
#: bound on the filing date rather than on the day of the pass, so a
#: petition filed inside the window and discovered after it is still drawn,
#: and the realized slice stays a sample of a declared population at one
#: rate. It bounds the draw alone: the federal carve-in selects at arrival on
#: either side of it. Registration-fixed like the start bound: moving it
#: changes the slice's population.
ARRIVAL_SLICE_UNTIL = date(2026, 12, 31)

#: The cert stage's arrival moment — the event this module's selection pass
#: mints. Read off the declared-moments register rather than spelled here, so
#: the id has exactly one definition and this pass and the mint seam it calls
#: can never disagree about which event is owed.
_ARRIVAL_EVENT_ID = next(
    spec.event_id for spec in moments.moments_for(Stage.cert) if spec.moment is Moment.arrival
)


def arrival_draw(case_id: str, rate: float) -> bool:
    """Whether ``case_id`` falls in the deterministic arrival random slice.

    A keyed hash draw (the :mod:`fedcourtsai.blinding` shuffle-key shape):
    ``sha256(key NUL case_id)`` — the NUL byte the separator — with the
    digest's first 8 bytes read big-endian as a fraction of the hash space,
    selected iff below ``rate``. ``case_id`` is the canonical
    :func:`fedcourtsai.ids.case_id` form; any other spelling of the same case
    draws a different, silently valid answer. Pure and replayable — no stored
    column, no clock, no RNG state — so the slice is reproducible from the
    corpus and the committed constant alone, which is what lets its
    unbiasedness claim be audited rather than trusted; a golden-vector test
    pins the exact mapping. ``rate`` 0 selects nothing; 1 everything.
    """
    if rate <= 0.0:
        return False
    if rate >= 1.0:
        return True
    digest = hashlib.sha256(f"{_ARRIVAL_DRAW_KEY}\x00{case_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") < rate * 2**64


def _relist_signal(row: corpus.CorpusRow) -> float:
    """The relist bucket's empirical grant rate; the parse-coverage sentinel is NULL."""
    if row.distribution_count is None:
        return _RELIST_UNKNOWN_RATE
    relists = max(0, row.distribution_count - 1)
    if relists >= 2:
        return _RELIST_HIGH_RATE
    return _RELIST_GRANT_RATE[relists]


def _sal_v1_score(row: corpus.CorpusRow) -> float:
    """The frozen ``sal-v1`` ranking score, built from empirical grant rates.

    The primary signal is the stronger of the petition's own-trajectory grant
    rates — relist bucket and (if present) CVSG — nudged by a small fraction of its
    originating circuit's grant rate. Monotone in each feature. Fee class does not
    enter: IFP petitions are excluded at Tier 0 (the ``OUT_OF_SCOPE_RULES``
    predicate), and the selection pass skips the IFP grants that rule readmits
    at the merits stage, leaving the scored set paid-only (see
    ``docs/salience.md``). A pure function of the row's features, so a rescoring
    reproduces the same value.
    """
    primary = _relist_signal(row)
    if row.cvsg_date is not None:
        primary = max(primary, _CVSG_GRANT_RATE)
    circuit = _CIRCUIT_GRANT_RATE.get(row.originating_court or "", _CIRCUIT_DEFAULT_RATE)
    return primary + _CIRCUIT_WEIGHT * circuit


# Frozen sal-v1 salience bands: score cutpoints that collapse the scored petitions
# into three interpretable grant-likelihood segments. The cutpoints sit in the gaps
# *between* the relist/CVSG grant-rate tiers, so the band tracks a petition's primary
# trajectory signal and the bounded circuit nudge never carries a petition across a
# boundary — a band is, in effect, "which relist/CVSG tier is this petition in". The
# band (not the raw score) is what the statpack conditions its per-Term base rate on,
# so a case's baseline is its own tier's historical grant rate — a relisted petition
# is not scored against the whole-docket rate. Frozen with sal-v1: a rescore
# reproduces the band, and a refit is a new version. Ordered strongest-first.
_SALIENCE_BANDS: tuple[tuple[str, float], ...] = (
    ("high", 0.20),  # CVSG (0.283) or 2+ relists (0.394) — the always-include tier
    ("elevated", 0.075),  # one relist (0.078)
    ("baseline", 0.0),  # relist-0 (0.008) or never-scanned (0.024)
)


def _sal_v1_band(row: corpus.CorpusRow) -> str:
    """The frozen ``sal-v1`` salience band of a row (see :data:`_SALIENCE_BANDS`).

    A pure function of :func:`_sal_v1_score`, so it inherits the scorer's
    determinism: the same row features reproduce the same band.
    """
    score = _sal_v1_score(row)
    for band, lower in _SALIENCE_BANDS:
        if score >= lower:
            return band
    return _SALIENCE_BANDS[-1][0]  # unreachable (the baseline cutpoint is 0.0); a guard


def _sal_v1_carve_out(row: corpus.CorpusRow, score: float, floor: float) -> bool:
    """``sal-v1``'s always-include rule: a CVSG petition, or a score at/above the floor."""
    return row.cvsg_date is not None or score >= floor


# sal-v2: the arrival-aware version. The RANKING is sal-v1's exactly — the
# caption enters as a band dimension and an always-include predicate, never a
# score weight, because the class's discrimination replicates while its
# magnitude is a census figure that re-measures every Term (the reviewed
# verdict; docs/salience.md). What sal-v2 adds:
#
# - a `federal` band above `high` and a `state` band between `high` and
#   `elevated`, ordered by measured grant rate (census caption-v1: federal
#   ~0.70; the state CLASS marginal ~0.23 against high's 0.28-0.44 span and
#   elevated's 0.078 — the band's own realized rate sits below the marginal,
#   since its strongest members band `high`; the statpack measures each band
#   empirically either way). The
#   band is the strongest of the caption-class band and the relist/CVSG
#   tier, so it stays monotone over a petition's life: the class is fixed at
#   filing and the trajectory tier only rises.
# - the federal arrival carve-in beside sal-v1's CVSG/floor rule: a
#   government petitioner is always in, at any score — the one arrival-time
#   signal whose discrimination replicated in all eight complete measured
#   Terms (OT2017-OT2024, lift 8.1x-16.4x; OT2025 is right-censored and
#   counted as supportive, never as held-out). The frozen thing is the
#   PREDICATE (classify_petitioner == "federal" under caption-v1), not the
#   concept "government petitioner" — which is why that rule's federal recall
#   gap is answered by a new caption rule under a new salience version
#   (sal-v3, below) rather than by widening anything here.
# - the arrival random slice (`arrival_draw`), applied at the selection
#   seam rather than here: the draw is selection policy over undistributed
#   arrivals, not a property of a row's strength.
_SAL_V2_BAND_ORDER: tuple[str, ...] = ("federal", "high", "state", "elevated", "baseline")


def _sal_v2_band(row: corpus.CorpusRow) -> str:
    """The strongest of the caption-class band and the sal-v1 trajectory tier."""
    trajectory = _sal_v1_band(row)
    cls = caption.petitioner_class(row)
    if cls == "federal":
        return "federal"
    if cls == "state" and trajectory not in ("high",):
        return "state"
    return trajectory


def _caption_reachable_bands(cls: caption.PetitionerClass) -> tuple[str, ...]:
    """The bands a petition of ``cls`` can occupy over its life, strongest-first.

    The caption-banded rule reads two features of different kinds: the class is
    fixed at filing, while the relist/CVSG trajectory tier only ever rises. So
    the class **partitions** the band vocabulary rather than ordering itself
    inside it, and each class walks its own ladder:

    * ``federal`` bands ``federal`` at every trajectory tier, so its ladder is
      that one band;
    * ``state`` bands ``state`` below ``high`` and ``high`` at it, so it climbs
      ``state`` → ``high`` and can never reach ``federal``;
    * ``private`` never leaves the trajectory tiers, so it climbs
      ``baseline`` → ``elevated`` → ``high`` and reaches neither caption band.

    This is what a band's **risk set** is taken over
    (:meth:`SalienceScorer.reachable_bands`):
    pooling the order's whole prefix would put every federal petition in the
    risk set of bands its caption made unreachable, and price a private
    petitioner's forecast against a population it was never in.
    """
    if cls == "federal":
        return ("federal",)
    if cls == "state":
        return ("high", "state")
    return ("high", "elevated", "baseline")


def _sal_v2_reachable(row: corpus.CorpusRow) -> tuple[str, ...]:
    """``sal-v2``'s reachable ladder: the caption partition read through ``caption-v1``."""
    return _caption_reachable_bands(caption.petitioner_class(row))


def _sal_v2_carve_out(row: corpus.CorpusRow, score: float, floor: float) -> bool:
    """sal-v1's rule, plus the federal arrival carve-in."""
    return _sal_v1_carve_out(row, score, floor) or caption.petitioner_class(row) == "federal"


# sal-v3: sal-v2 with the caption predicate at `caption-v2`. Everything else is
# sal-v2's byte for byte — the same sal-v1 ranking score, the same band
# vocabulary and order (`_SAL_V2_BAND_ORDER`, shared deliberately: the two
# versions' band labels mean the same tier, so a band name is comparable across
# them and only the class predicate moves), and the same carve-in shape. What
# changes is recall of the frozen thing: sal-v2's carve-in predicate is
# `classify_petitioner == "federal"` under caption-v1, whose measured federal
# recall gap classifies genuinely federal petitioners `private`; sal-v3's is the
# same predicate under caption-v2, which reads those shapes. caption-v2 keeps
# every non-`private` caption-v1 read by construction, so a row's band under
# sal-v3 is its sal-v2 band or stronger and its carve status only ever gains —
# what the widened captions do is migrate from their trajectory tier into the
# `federal` band and the carve-in, which is a census question with its own
# statistical review (docs/salience.md).


def _sal_v3_band(row: corpus.CorpusRow) -> str:
    """sal-v2's band rule, read through ``caption-v2``."""
    trajectory = _sal_v1_band(row)
    cls = caption.petitioner_class_v2(row)
    if cls == "federal":
        return "federal"
    if cls == "state" and trajectory not in ("high",):
        return "state"
    return trajectory


def _sal_v3_reachable(row: corpus.CorpusRow) -> tuple[str, ...]:
    """``sal-v3``'s reachable ladder: the caption partition read through ``caption-v2``."""
    return _caption_reachable_bands(caption.petitioner_class_v2(row))


def _sal_v3_carve_out(row: corpus.CorpusRow, score: float, floor: float) -> bool:
    """sal-v1's rule, plus the federal arrival carve-in read through ``caption-v2``."""
    return _sal_v1_carve_out(row, score, floor) or caption.petitioner_class_v2(row) == "federal"


# sal-v5: sal-v4 with three registered changes, each one a new input rather
# than a re-fitted constant — the ranking constants, the band cutpoints, the
# band vocabulary and order, the parse pin and the arrival draw are sal-v4's.
#
# - The caption predicate is `caption-v3`: caption-v2, with the Solicitor
#   General's office as petitioner-side counsel (sg-office-v1) read as a
#   federal petitioner ahead of every caption pattern. The class enters the band
#   and the carve-in exactly as caption-v2's does under sal-v3.
# - The relist count allows for a call for response (`_sal_v5_relists`). A
#   call for response takes the petition off the conference it was first
#   distributed for, so the next distribution is its first real conference,
#   not a relist; the census reads that second distribution's grant-family
#   rate at the single-distribution level, not the relist level.
# - Rule 20 extraordinary writs leave the scored segment (`_sal_v5_admits`): a
#   petition whose opening entry is a writ of mandamus, prohibition or habeas
#   corpus is neither scored nor selected, and enters none of sal-v5's bands.
#
# The `distributed_after_call` column the relist rule reads and the
# `opening_writ` column the scope reads are latched by the live poll at ingest,
# so a decided row polled before each column existed carries NULL until a
# back-fill reads its stored snapshot. On such a row sal-v5 reads as sal-v4
# reads (no discounted call, no writ), which is what its
# published pools over past Terms measure until that back-fill lands
# (docs/salience.md).


def call_for_response_superseded(row: corpus.CorpusRow) -> bool:
    """Whether a call for response took the place of a conference the petition was distributed for.

    True when the petition was distributed before the call and again after it:
    ``distributed_after_call`` (the conferences first named by a distribution
    filed after the call) is at least 1, and ``distribution_count`` less that
    is at least 1. The distribution after the call is then the conference the
    call deferred the petition to, not a relist.

    Monotone over a petition's life by construction: a call arriving after the
    petition's distributions has no later distribution yet, so it removes no
    relist the petition already had, and the redistribution that turns the
    rule on adds one conference to the count in the same poll, so the relist
    count it discounts never falls.
    """
    after = row.distributed_after_call
    if after is None or row.distribution_count is None:
        return False
    return after >= 1 and row.distribution_count - after >= 1


def _sal_v5_relists(row: corpus.CorpusRow) -> int | None:
    """sal-v5's relist count: ``distribution_count - 1``, less a superseded first distribution.

    ``None`` where the count was never live-parsed (the sentinel sal-v1 scores
    as unknown); otherwise floored at 0.
    """
    if row.distribution_count is None:
        return None
    relists = row.distribution_count - 1 - int(call_for_response_superseded(row))
    return max(0, relists)


def _sal_v5_score(row: corpus.CorpusRow) -> float:
    """sal-v1's ranking score with the relist bucket read off :func:`_sal_v5_relists`.

    The same constants and the same shape — the stronger of the relist and CVSG
    grant rates, nudged by the circuit — so a row without a superseding call
    for response scores exactly as it does under sal-v4.
    """
    relists = _sal_v5_relists(row)
    if relists is None:
        primary = _RELIST_UNKNOWN_RATE
    elif relists >= 2:
        primary = _RELIST_HIGH_RATE
    else:
        primary = _RELIST_GRANT_RATE[relists]
    if row.cvsg_date is not None:
        primary = max(primary, _CVSG_GRANT_RATE)
    circuit = _CIRCUIT_GRANT_RATE.get(row.originating_court or "", _CIRCUIT_DEFAULT_RATE)
    return primary + _CIRCUIT_WEIGHT * circuit


def _sal_v5_trajectory(row: corpus.CorpusRow) -> str:
    """sal-v1's trajectory tier (:data:`_SALIENCE_BANDS`) over :func:`_sal_v5_score`."""
    score = _sal_v5_score(row)
    for band, lower in _SALIENCE_BANDS:
        if score >= lower:
            return band
    return _SALIENCE_BANDS[-1][0]  # unreachable (the baseline cutpoint is 0.0); a guard


def _sal_v5_band(row: corpus.CorpusRow) -> str:
    """sal-v3's band rule, read through ``caption-v3`` and the call-for-response relist count."""
    trajectory = _sal_v5_trajectory(row)
    cls = caption.petitioner_class_v3(row)
    if cls == "federal":
        return "federal"
    if cls == "state" and trajectory not in ("high",):
        return "state"
    return trajectory


def _sal_v5_reachable(row: corpus.CorpusRow) -> tuple[str, ...]:
    """``sal-v5``'s reachable ladder: the caption partition read through ``caption-v3``."""
    return _caption_reachable_bands(caption.petitioner_class_v3(row))


def _sal_v5_carve_out(row: corpus.CorpusRow, score: float, floor: float) -> bool:
    """sal-v1's rule, plus the federal arrival carve-in read through ``caption-v3``."""
    return (
        row.cvsg_date is not None or score >= floor or caption.petitioner_class_v3(row) == "federal"
    )


def _sal_v5_admits(row: corpus.CorpusRow) -> bool:
    """sal-v5's segment: every row but a Rule 20 extraordinary writ (``corpus.is_rule_20_writ``)."""
    return not corpus.is_rule_20_writ(row)


# sal-v6: sal-v5 without caption-v3. The call-for-response relist count and the
# Rule 20 writ scope are sal-v5's own callables; the petitioner class is read
# through caption-v2, exactly as sal-v3 and sal-v4 read it. caption-v3's
# counsel reading is not usable as a band input: the Clerk lists a United
# States amicus supporting petitioners on the petitioner side, and that entry
# is written after the grant, so on a resolved row the `federal` class it adds
# can be the outcome itself (docs/freeze-record.md, 2026-10-30). sal-v5 stays
# registered so its published pools replay, and is never activated.


def _sal_v6_band(row: corpus.CorpusRow) -> str:
    """sal-v3's band rule, read through ``caption-v2`` and the call-for-response relist count."""
    trajectory = _sal_v5_trajectory(row)
    cls = caption.petitioner_class_v2(row)
    if cls == "federal":
        return "federal"
    if cls == "state" and trajectory not in ("high",):
        return "state"
    return trajectory


# sal-v7: sal-v6 with the petitioner class read through caption-v4. The relist
# count, the writ scope, the parse pin, the cutpoints, the band vocabulary and
# the arrival draw are sal-v6's, as the same callables. caption-v4 keeps v3's
# Solicitor General reading only where the office is counsel of record for the
# party the caption names — the entry the petition's own filing writes — so the
# two post-outcome shapes that set sal-v5 aside (a supporting amicus listed
# under the petitioner, a consolidation at the grant) never move a class
# (docs/salience.md).


def _sal_v7_band(row: corpus.CorpusRow) -> str:
    """sal-v6's band rule, read through ``caption-v4``."""
    trajectory = _sal_v5_trajectory(row)
    cls = caption.petitioner_class_v4(row)
    if cls == "federal":
        return "federal"
    if cls == "state" and trajectory not in ("high",):
        return "state"
    return trajectory


def _sal_v7_reachable(row: corpus.CorpusRow) -> tuple[str, ...]:
    """``sal-v7``'s reachable ladder: the caption partition read through ``caption-v4``."""
    return _caption_reachable_bands(caption.petitioner_class_v4(row))


def _sal_v7_carve_out(row: corpus.CorpusRow, score: float, floor: float) -> bool:
    """sal-v1's rule, plus the federal arrival carve-in read through ``caption-v4``."""
    return _sal_v1_carve_out(row, score, floor) or caption.petitioner_class_v4(row) == "federal"


# sal-v8: sal-v7 with the petitioner class read through caption-v5. caption-v5
# is caption-v4 on every stored row, so the live pass, the statpack's bands and
# every census read sal-v8 exactly as sal-v7; it differs only on a frozen cell
# band, where a forward cell placed on a `truncated` payload reads the office's
# counsel-of-record entry its own record already carries (docs/salience.md).


def _sal_v8_band(row: corpus.CorpusRow) -> str:
    """sal-v7's band rule, read through ``caption-v5``."""
    trajectory = _sal_v5_trajectory(row)
    cls = caption.petitioner_class_v5(row)
    if cls == "federal":
        return "federal"
    if cls == "state" and trajectory not in ("high",):
        return "state"
    return trajectory


def _sal_v8_reachable(row: corpus.CorpusRow) -> tuple[str, ...]:
    """``sal-v8``'s reachable ladder: the caption partition read through ``caption-v5``."""
    return _caption_reachable_bands(caption.petitioner_class_v5(row))


def _sal_v8_carve_out(row: corpus.CorpusRow, score: float, floor: float) -> bool:
    """sal-v1's rule, plus the federal arrival carve-in read through ``caption-v5``."""
    return _sal_v1_carve_out(row, score, floor) or caption.petitioner_class_v5(row) == "federal"


# sal-v9: sal-v8 with the petitioner class read through caption-v6. caption-v6
# reads federal every row caption-v5 does, and also a petition whose petitioner
# side has no counsel of record but the Solicitor General's office, whatever
# party label the Clerk gave its entry (docs/salience.md).


def _sal_v9_band(row: corpus.CorpusRow) -> str:
    """sal-v8's band rule, read through ``caption-v6``."""
    trajectory = _sal_v5_trajectory(row)
    cls = caption.petitioner_class_v6(row)
    if cls == "federal":
        return "federal"
    if cls == "state" and trajectory not in ("high",):
        return "state"
    return trajectory


def _sal_v9_reachable(row: corpus.CorpusRow) -> tuple[str, ...]:
    """``sal-v9``'s reachable ladder: the caption partition read through ``caption-v6``."""
    return _caption_reachable_bands(caption.petitioner_class_v6(row))


def _sal_v9_carve_out(row: corpus.CorpusRow, score: float, floor: float) -> bool:
    """sal-v1's rule, plus the federal arrival carve-in read through ``caption-v6``."""
    return _sal_v1_carve_out(row, score, floor) or caption.petitioner_class_v6(row) == "federal"


@dataclass(frozen=True)
class SalienceScorer:
    """One frozen salience version: everything that makes a ranking reproducible.

    A version is not just a score function. The band cutpoints, the band *names*,
    the always-include rule, and the parse that reads the ranking's primary
    feature off a docket are all part of what "sal-v1 high" means, so a refit
    that changed any of them while reusing the label would silently redefine a
    published segment. Bundling them here makes a version a single object to
    register, and makes "which function produced this band" answerable by lookup
    rather than by reading the commit that was live at the time.

    ``reachable`` is the same argument one step further: which bands a row can
    ever occupy is a property of the band *rule*, so it is registered with the
    rule rather than inferred from the order — and the statpack's risk sets are
    pooled over it (:meth:`reachable_bands`).

    The pairing of ``carve_out`` with ``bands`` is load-bearing and pinned by
    test: the always-include floor and the strongest band's cutpoint must select
    the same petitions, or a refit opens a silent gap between "carved in" and the
    band the statpack conditions its base rate on.
    """

    version: str
    score: Callable[[corpus.CorpusRow], float]
    band: Callable[[corpus.CorpusRow], str]
    bands: tuple[str, ...]
    carve_out: Callable[[corpus.CorpusRow, float, float], bool]
    # Whether this version selects an ARRIVAL cohort: undistributed pending
    # petitions picked at docketing by the deterministic draw
    # (`arrival_draw` at `config.arrival_sample_rate`) or the version's own
    # carve-out predicate. False for sal-v1 — its features are
    # docket-acquired, so it has nothing to say at arrival.
    selects_arrivals: bool = False
    # Which registered reading of the DISTRIBUTED phrase this version's relist
    # tier was fitted on (`cert_signals.DISTRIBUTION_PARSES`). The count is the
    # band's primary feature, so two parses of one docket are two different
    # inputs to the same cutpoints — which makes the parse part of what a band
    # label means, exactly as the cutpoints and the carve-out rule are. Pinned
    # by a literal, never by the parse registry's default, for the reason
    # `_ARRIVAL_DRAW_KEY` is a literal: registration fixes the assignment, so a
    # later default cannot re-read a frozen version's ranking. This field default
    # is the FIRST reading rather than the current one, and it stays there
    # exactly because the registry's default has since moved past it: sal-v1
    # through sal-v3 take their pin from here, so re-pointing it would re-read
    # three frozen versions. A version registered from here on states its parse
    # explicitly, as sal-v4 does — and forgetting to is a loud failure rather
    # than a silent inherited default, because
    # `test_every_registered_scorer_pins_a_registered_distribution_parse` walks
    # the registry against an indexed expectation map and KeyErrors on a version
    # that did not declare one.
    distribution_parse: str = "dist-v1"
    # Which of this version's bands a given row could ever occupy, strongest-first
    # — the ladder its `band` walks over the petition's life. `None` means every
    # band is reachable by every row, which is what a version whose bands are
    # cutpoints on one monotone score means (sal-v1: a petition climbs the whole
    # vocabulary). A version that also bands on a fixed-at-filing feature
    # partitions the vocabulary instead, and must say so here — see
    # `_caption_reachable_bands`. Read through `reachable_bands`, never directly.
    reachable: Callable[[corpus.CorpusRow], tuple[str, ...]] | None = None
    # Which rows of the gate's scored segment this version scores, bands and
    # selects at all. `None` means the whole segment, which is every version
    # through sal-v4. A version that narrows its segment says so here, and every
    # consumer of a version's bands — the selection pass, the gate replay, the
    # statpack's per-version slices, the distribution census — reads it
    # through `in_segment`, so a row outside it enters none of that version's
    # cohorts, carve-ins or base-rate pools.
    admits: Callable[[corpus.CorpusRow], bool] | None = None

    def in_segment(self, row: corpus.CorpusRow) -> bool:
        """Whether this version scores and selects ``row`` (:attr:`admits`; all rows if unset)."""
        return True if self.admits is None else self.admits(row)

    def reachable_bands(self, row: corpus.CorpusRow) -> tuple[str, ...]:
        """The bands ``row`` could occupy over its life, strongest-first.

        A subsequence of :attr:`bands` that always contains ``band(row)``, and
        the population a band's **risk set** is taken over: "this petition has
        reached band *b*" means "*b* is on this row's own ladder, and the row
        ended at *b* or above **on that ladder**" — not "the row ended at *b* or
        above in the vocabulary's order". The two readings coincide exactly where
        every band is reachable, which is the :data:`None` default.
        """
        return self.bands if self.reachable is None else self.reachable(row)


_SAL_V1 = SalienceScorer(
    version="sal-v1",
    score=_sal_v1_score,
    band=_sal_v1_band,
    bands=tuple(band for band, _ in _SALIENCE_BANDS),
    carve_out=_sal_v1_carve_out,
)

_SAL_V2 = SalienceScorer(
    version="sal-v2",
    score=_sal_v1_score,  # the ranking IS sal-v1's; the caption never weights it
    band=_sal_v2_band,
    bands=_SAL_V2_BAND_ORDER,
    carve_out=_sal_v2_carve_out,
    selects_arrivals=True,
    reachable=_sal_v2_reachable,
)

_SAL_V3 = SalienceScorer(
    version="sal-v3",
    score=_sal_v1_score,  # still sal-v1's ranking; the caption never weights it
    band=_sal_v3_band,
    bands=_SAL_V2_BAND_ORDER,  # the same band vocabulary, in the same order
    carve_out=_sal_v3_carve_out,
    selects_arrivals=True,
    reachable=_sal_v3_reachable,
)

# sal-v4: sal-v3 with the distribution parse pinned to `dist-v2`, and nothing
# else. It reuses sal-v3's score, band, vocabulary, carve-out and reachable
# ladder as the SAME callables rather than copies, so the two versions cannot
# drift apart in anything but the parse and every property the registry sweeps
# pin on sal-v3 holds on sal-v4 by construction. What moves is the *input* the
# ranking's primary feature is read from: `dist-v1` matches the conference phrase
# anywhere in an entry, so an ancillary paper's trip to conference — a motion, an
# application, a suggestion of mootness — lifts the petition's relist trajectory;
# `dist-v2` anchors the phrase at the entry start and so reads the petition's own
# distributions only. The candidate's matches are a subset of the baseline's, so
# a count can only FALL and every band function here is monotone in it: a row's
# sal-v4 band is its sal-v3 band or weaker, never stronger. That direction is
# exactly why the parse is a new registered version and not an edit — the sal-v3
# band labels are frozen on populations counted under `dist-v1`, and re-reading
# the count under a stable label would re-point every published per-band rate at
# a population it was never measured on.
#
# Activated with `cert_signals.DEFAULT_DISTRIBUTION_PARSE` naming `dist-v2`
# beside it, and superseded by sal-v6, which pins the same parse. The version and
# the default parse move together by necessity, not by tidiness, wherever an
# activation changes the pinned parse — the relist-increment claim reads its
# prediction-time count from the frozen context (the active scorer's parse) and
# its resolution-time count from the outcome's signals block (stamped with the
# default parse at resolution), so a split between them would resolve every
# cell frozen during it unavailable: the claim's resolver masks a pair whose
# two recorded parses differ rather than compare across the boundary.
# The stored column is re-derived under `dist-v2` ahead of the flip, on a
# latch-bypassing writer UPDATE, which is what makes the pair honest rather than
# merely consistent in label (docs/salience.md).
_SAL_V4 = SalienceScorer(
    version="sal-v4",
    score=_sal_v1_score,  # still sal-v1's ranking; the parse moves its input, not its shape
    band=_sal_v3_band,  # sal-v3's band rule, unchanged
    bands=_SAL_V2_BAND_ORDER,  # the same band vocabulary, in the same order
    carve_out=_sal_v3_carve_out,
    selects_arrivals=True,
    reachable=_sal_v3_reachable,
    distribution_parse="dist-v2",
)

# sal-v5: registered, never active. Its bands are published in the statpack's
# `alt_segments` and scored in every gate replay. It is never activated: its
# caption-v3 counsel reading carries post-outcome information, so sal-v6 is
# activated in its place (docs/salience.md).
_SAL_V5 = SalienceScorer(
    version="sal-v5",
    score=_sal_v5_score,
    band=_sal_v5_band,
    bands=_SAL_V2_BAND_ORDER,  # the same band vocabulary, in the same order
    carve_out=_sal_v5_carve_out,
    selects_arrivals=True,
    reachable=_sal_v5_reachable,
    distribution_parse="dist-v2",
    admits=_sal_v5_admits,
)

# sal-v6: registered inactive first, flipped active as a separate step, and
# superseded by sal-v7 (docs/salience.md). It is sal-v5's relist rule and
# writ scope over sal-v3's caption-v2 carve-out and reachable ladder, reusing
# each as the SAME callable so the versions cannot drift in what they share. It
# pins `dist-v2`, the default parse at its activation, so that moved one
# constant.
_SAL_V6 = SalienceScorer(
    version="sal-v6",
    score=_sal_v5_score,  # sal-v5's relist count; the caption never weights it
    band=_sal_v6_band,
    bands=_SAL_V2_BAND_ORDER,  # the same band vocabulary, in the same order
    carve_out=_sal_v3_carve_out,  # sal-v3's caption-v2 carve-in, unchanged
    selects_arrivals=True,
    reachable=_sal_v3_reachable,  # caption-v2's partition, fixed at filing
    distribution_parse="dist-v2",
    admits=_sal_v5_admits,  # sal-v5's segment: Rule 20 writs out
)

# sal-v7: registered inactive first, flipped active as a separate step, and
# superseded by sal-v8 (docs/salience.md). sal-v6's relist rule, writ scope and
# parse pin as the same callables, with the band, carve-in and reachable ladder
# read through caption-v4. It pins `dist-v2`, the default parse at its
# activation, so that moved one constant.
_SAL_V7 = SalienceScorer(
    version="sal-v7",
    score=_sal_v5_score,  # sal-v6's score, unchanged; the caption never weights it
    band=_sal_v7_band,
    bands=_SAL_V2_BAND_ORDER,  # the same band vocabulary, in the same order
    carve_out=_sal_v7_carve_out,
    selects_arrivals=True,
    reachable=_sal_v7_reachable,  # caption-v4's partition
    distribution_parse="dist-v2",
    admits=_sal_v5_admits,  # sal-v6's segment: Rule 20 writs out
)

# sal-v8: registered inactive first, flipped active as a separate step, and
# superseded by sal-v9 (docs/salience.md). sal-v7's score, writ scope and parse
# pin as the same callables, with the band, carve-in and reachable ladder read
# through caption-v5, which reads every stored row as caption-v4 does. It pins
# `dist-v2`, the default parse at its activation, so that moved one constant.
_SAL_V8 = SalienceScorer(
    version="sal-v8",
    score=_sal_v5_score,  # sal-v7's score, unchanged; the caption never weights it
    band=_sal_v8_band,
    bands=_SAL_V2_BAND_ORDER,  # the same band vocabulary, in the same order
    carve_out=_sal_v8_carve_out,
    selects_arrivals=True,
    reachable=_sal_v8_reachable,  # caption-v5's partition, caption-v4's on a stored row
    distribution_parse="dist-v2",
    admits=_sal_v5_admits,  # sal-v7's segment: Rule 20 writs out
)

# sal-v9: registered inactive first, flipped active as a separate step, and
# superseded by sal-v10 (docs/salience.md). sal-v8's score, writ scope and parse
# pin as the same callables, with the band, carve-in and reachable ladder read
# through caption-v6. It pins `dist-v2`, the default parse at its activation,
# which moved one constant.
_SAL_V9 = SalienceScorer(
    version="sal-v9",
    score=_sal_v5_score,  # sal-v8's score, unchanged; the caption never weights it
    band=_sal_v9_band,
    bands=_SAL_V2_BAND_ORDER,  # the same band vocabulary, in the same order
    carve_out=_sal_v9_carve_out,
    selects_arrivals=True,
    reachable=_sal_v9_reachable,  # caption-v6's partition
    distribution_parse="dist-v2",
    admits=_sal_v5_admits,  # sal-v8's segment: Rule 20 writs out
)

# sal-v10: the ACTIVE version (`SALIENCE_VERSION`), registered inactive first
# and flipped as a separate step (docs/salience.md). sal-v9 with the
# distribution parse pinned to `dist-v3`, and nothing else: the score, band,
# vocabulary, carve-in, reachable ladder and writ scope are sal-v9's as the SAME
# callables, so the two versions cannot drift in anything but the parse. What
# moves is the input the relist count is read from. `dist-v2` reads every
# entry-initial distribution as the petition's own; `dist-v3` leaves out one
# dated before the docket's docketed date, which is a motion's or an
# application's trip to conference carried onto the petition's docket. Its
# matches are a subset of `dist-v2`'s, so a count can only fall and a row's
# sal-v10 band is its sal-v9 band or weaker. It pins a parse the default did
# not name at its registration, so its activation moved `SALIENCE_VERSION` and
# `cert_signals.DEFAULT_DISTRIBUTION_PARSE` in one commit, after the stored
# column was re-derived, as sal-v4's did.
_SAL_V10 = SalienceScorer(
    version="sal-v10",
    score=_sal_v5_score,  # sal-v9's score, unchanged; the parse moves its input
    band=_sal_v9_band,  # sal-v9's band rule, unchanged
    bands=_SAL_V2_BAND_ORDER,  # the same band vocabulary, in the same order
    carve_out=_sal_v9_carve_out,
    selects_arrivals=True,
    reachable=_sal_v9_reachable,  # caption-v6's partition
    distribution_parse="dist-v3",
    admits=_sal_v5_admits,  # sal-v9's segment: Rule 20 writs out
)

# Every registered version, keyed by label. A past ranking replays against the
# function that produced it, so a version is only ever added here — never edited
# and never removed, whatever the live pass currently scores with.
SCORERS: Mapping[str, SalienceScorer] = MappingProxyType(
    {
        _SAL_V1.version: _SAL_V1,
        _SAL_V2.version: _SAL_V2,
        _SAL_V3.version: _SAL_V3,
        _SAL_V4.version: _SAL_V4,
        _SAL_V5.version: _SAL_V5,
        _SAL_V6.version: _SAL_V6,
        _SAL_V7.version: _SAL_V7,
        _SAL_V8.version: _SAL_V8,
        _SAL_V9.version: _SAL_V9,
        _SAL_V10.version: _SAL_V10,
    }
)


def scorer(version: str | None = None) -> SalienceScorer:
    """The registered scorer for ``version``, defaulting to the active one.

    Raises :class:`KeyError` for an unregistered label rather than falling back
    to the active scorer: a caller asking for a version the process cannot
    produce wants an error, not silently re-banded output under a name it did
    not ask for.
    """
    return SCORERS[version if version is not None else SALIENCE_VERSION]


def registered_versions() -> tuple[str, ...]:
    """The registered version labels, active first, then the rest sorted.

    The order any all-versions consumer iterates in, so a report's cell order is
    stable across runs and puts the live scorer's numbers first.
    """
    rest = sorted(version for version in SCORERS if version != SALIENCE_VERSION)
    return (SALIENCE_VERSION, *rest)


def salience_score(row: corpus.CorpusRow) -> float:
    """The **active** scorer's ranking score for a row."""
    return scorer().score(row)


def salience_band(row: corpus.CorpusRow) -> str:
    """The **active** scorer's salience band for a row."""
    return scorer().band(row)


def salience_bands() -> tuple[str, ...]:
    """The active scorer's band names strongest→weakest — the statpack's segment order."""
    return scorer().bands


@dataclass
class _TermTally:
    """One Term's census counters, named so a transposed slot cannot publish."""

    cases: int = 0
    count_changed: int = 0
    band_changed: int = 0
    pending: int = 0
    # Pending across the Term's whole frame, unobservable rows included, and so
    # counted before observability is decided. `pending` above rides the
    # observable rows only, over a frame that holds more; publishing one number
    # would leave a reader to guess which denominator it sits over.
    frame_pending: int = 0
    pending_count_changed: int = 0
    pending_band_changed: int = 0
    unobservable: int = 0


@dataclass
class _BandTally:
    """One baseline band's census counters — the per-band cut, keyed on the incumbent label.

    Keyed on the band the baseline parse implies — the incumbent reading of the
    snapshot, not the max-latched corpus column, which neither side of the
    census reads. Only observable rows reach it: an unobservable case has no
    count and so no band to key on.
    """

    cases: int = 0
    pending: int = 0
    count_changed: int = 0
    band_changed: int = 0


def _require_declared_bands(active: SalienceScorer, observed: set[str], *, case_id: str) -> None:
    """Refuse a census whose observed bands escape the version's declared vocabulary.

    The census emits its per-band cut and its transition square from
    :attr:`SalienceScorer.bands`, so a band function returning a label outside
    that tuple would drop cases out of both while the totals still counted them
    — a matrix that silently does not add up. Louder than a wrong artifact, and
    checked per row so the refusal names the first offending case rather than
    a set discovered after the whole frame was walked.
    """
    stray = observed - set(active.bands)
    if stray:
        raise ValueError(
            f"{case_id}: band function returned {sorted(stray)}, outside "
            f"{active.version}'s declared bands {list(active.bands)}"
        )


def distribution_census(
    conn: corpus.ReadConnection,
    *,
    corpus_sha256: str = "",
    baseline_parse: str = cert_signals.DEFAULT_DISTRIBUTION_PARSE,
    candidate_parse: str,
    version: str | None = None,
) -> DistributionCensus:
    """What re-reading the DISTRIBUTED phrase would move, case by case and band by band.

    Two registered parses (:data:`.cert_signals.DISTRIBUTION_PARSES`) count the
    same docket, and one salience version's band function bands both counts, so
    the delta reported here is attributable to the phrase-reading alone.
    ``version`` defaults to the active scorer — the labels a parse change would
    actually move — and an unregistered parse or version raises rather than
    falling back.

    **The frame is the gate's scored segment, pending rows included**:
    live-slice, paid, modern-cert SCOTUS petitions with a parseable Term. It
    departs from the caption census's frame in exactly one way, and
    deliberately — that census counts realized grant rates, so it can only read
    resolved rows, while this one counts a *banding input*, which the gate reads
    on a pending petition to decide selection. A resolved-only frame would omit
    the live pending dockets where ancillary-paper distributions accumulate,
    which is the population the reading is about.

    Both counts come off each case's latest **live-shaped** snapshot, never the
    newest snapshot of either shape. The two channels docket the same facts in
    different prose, and the entry-initial reading is a claim about the live
    channel's entry conventions, so counting a REST payload's ``docket_entries``
    text under it would report a channel artifact as a parse delta. A case with
    no live snapshot, or whose snapshot discloses no proceedings list, is
    counted ``unobservable`` and enters no cell — silence is not agreement
    between the parses. The corpus's own ``distribution_count`` column supplies
    neither side: it holds one parse's answer, max-latched across pulls, so it
    could not produce the candidate's count nor be compared against it on equal
    terms.

    **Every cut is published, and every denominator with it.** The delta is
    reported per Term, per **baseline** band (the incumbent reading's label, so a
    reader can see what share of a band would move without joining the changed
    ids back against the corpus), and as the band-transition matrix. The matrix
    is the full band-by-band square, zero-filled, because an omitted cell and an
    observed zero are different findings; which half of it a parse pair can
    occupy at all is a property of the pair rather than of this artifact — where
    the candidate's matches are a subset of the baseline's the count can only
    fall, and every registered band function is monotone in the count (a test
    pins that over the registry), so no case can move to a stronger band.
    ``count_increased`` is the frame-level observation of the first half — the
    parses nested on the rows actually read — and the zero-filled strengthening
    cells are the conclusion itself, measured. Maturity is carried over two denominators
    that are not the same population: ``frame_pending`` counts pending across
    the whole frame, before observability is decided, while the per-Term
    ``pending`` counts it among the observable rows only.

    Every figure here is a raw count, each row counted once, as in the caption
    census: each stored row stands for one petition, which the corpus validator
    enforces.

    **What a transition matrix here does not license.** The corpus column, the
    statpack's per-band base rates, and the relist-tier cutpoints the bands are
    built from were all fitted under
    :data:`.cert_signals.DEFAULT_DISTRIBUTION_PARSE`. So this artifact is the
    *input-level* cut — it says which cases the readings disagree about and
    which band labels move — and it is conditional on the corpus column being
    re-derived under the candidate parse before anything downstream is read.
    Pinning a new parse in a registered version is therefore three pieces of
    work, not one: re-derive ``distribution_count`` on a writer job — with a
    write that bypasses the upsert path's max latch (a direct ``UPDATE``, the
    bulk scrubs' shape), since a narrower count routed through ``upsert_rows``
    is a silent no-op — rebuild the statpack so each band's base rate is
    measured under the same parse, and re-measure the relist-tier grant rates
    the cutpoints sit between. The
    *selection* question — who the gate would actually fund — is a different
    instrument again: rank-and-cap means a band move also moves cohort rank, so
    that is read from ``salience-replay`` with the candidate version registered,
    never from this matrix.

    Deterministic and read-only: rows are ``case_id``-ordered and every count is
    a pure function of a stored payload, so two runs over one corpus pointer
    agree byte for byte — which is what lets a statistical review of this
    artifact license a version pinning the candidate parse (``docs/salience.md``).
    """
    active = scorer(version)
    # Resolve both parses up front, so an unregistered label fails on the empty
    # frame too rather than only where the frame happens to hold a snapshot.
    cert_signals.distribution_pattern(baseline_parse)
    cert_signals.distribution_pattern(candidate_parse)
    transitions: dict[tuple[str, str], int] = defaultdict(int)
    per_term: dict[int, _TermTally] = defaultdict(_TermTally)
    per_band: dict[str, _BandTally] = defaultdict(_BandTally)
    count_changed: list[str] = []
    band_changed: list[str] = []
    cases = 0
    unobservable = 0
    frame_pending = 0
    count_increased = 0
    for row in corpus.iter_rows(conn, court="scotus"):
        if (
            not corpus.is_live_slice(row)
            or not caption._scored_segment(row)
            or not active.in_segment(row)
        ):
            continue
        term = corpus.scotus_term_year(row.docket_number)
        if term is None:
            continue
        term_cell = per_term[term]
        # Maturity is a property of the docket and readability a property of the
        # pull, so pending is counted here — over the whole frame — and again
        # below over the observable rows. Two denominators, both published.
        pending = row.disposition is None
        frame_pending += int(pending)
        term_cell.frame_pending += int(pending)
        # The live channel only: see the docstring on why the newest snapshot of
        # either shape would report a channel artifact as a parse delta.
        found = corpus.latest_live_snapshot(conn, row.case_id)
        counts = (
            (
                cert_signals.snapshot_distribution_count(found[1], parse=baseline_parse),
                cert_signals.snapshot_distribution_count(found[1], parse=candidate_parse),
            )
            if found is not None
            else (None, None)
        )
        if counts[0] is None or counts[1] is None:
            unobservable += 1
            term_cell.unobservable += 1
            continue
        # One row, two counts: every other band input — caption, CVSG, circuit —
        # is held at the corpus's own value, so the band delta isolates the parse.
        bands = tuple(active.band(row.model_copy(update={"distribution_count": n})) for n in counts)
        _require_declared_bands(active, set(bands), case_id=row.case_id)
        # Maturity is tracked per Term and per band because it confounds the
        # trend outright: a recent Term is mostly pending, and a pending docket
        # has had fewer conferences to accumulate ancillary traffic than a
        # resolved one.
        band_cell = per_band[bands[0]]
        cases += 1
        transitions[(bands[0], bands[1])] += 1
        term_cell.cases += 1
        term_cell.pending += int(pending)
        band_cell.cases += 1
        band_cell.pending += int(pending)
        if counts[0] != counts[1]:
            count_changed.append(row.case_id)
            count_increased += int(counts[1] > counts[0])
            term_cell.count_changed += 1
            term_cell.pending_count_changed += int(pending)
            band_cell.count_changed += 1
        if bands[0] != bands[1]:
            band_changed.append(row.case_id)
            term_cell.band_changed += 1
            term_cell.pending_band_changed += int(pending)
            band_cell.band_changed += 1
    return DistributionCensus(
        baseline_parse=baseline_parse,
        candidate_parse=candidate_parse,
        salience_version=active.version,
        corpus_sha256=corpus_sha256,
        cases=cases,
        unobservable=unobservable,
        frame_pending=frame_pending,
        # Observable pending is the per-Term tallies' own sum, published at the
        # top level so a JSON consumer reads it beside frame_pending directly.
        pending=sum(cell.pending for cell in per_term.values()),
        count_changed=len(count_changed),
        band_changed=len(band_changed),
        count_increased=count_increased,
        count_decreased=len(count_changed) - count_increased,
        # The full band-by-band square, zero-filled, rather than the occupied
        # cells: an absent row and an observed zero are different findings, and
        # which half of the square a parse pair can reach at all depends on the
        # arguments (a subset candidate can only lower the count, so it can only
        # move a case down the band order — reverse the two parses and the empty
        # half is the other one). `count_increased` is the direction check.
        transitions=[
            DistributionBandTransition(
                from_band=from_band, to_band=to_band, n=transitions[(from_band, to_band)]
            )
            for from_band in active.bands
            for to_band in active.bands
        ],
        bands=[
            DistributionCensusBand(
                band=band,
                cases=per_band[band].cases,
                pending=per_band[band].pending,
                count_changed=per_band[band].count_changed,
                band_changed=per_band[band].band_changed,
            )
            for band in active.bands
        ],
        terms=[
            DistributionCensusTerm(
                term=term,
                cases=per_term[term].cases,
                pending=per_term[term].pending,
                frame_pending=per_term[term].frame_pending,
                unobservable=per_term[term].unobservable,
                count_changed=per_term[term].count_changed,
                band_changed=per_term[term].band_changed,
                pending_count_changed=per_term[term].pending_count_changed,
                pending_band_changed=per_term[term].pending_band_changed,
            )
            for term in sorted(per_term)
        ],
        count_changed_case_ids=sorted(count_changed),
        band_changed_case_ids=sorted(band_changed),
    )


def carve_out(row: corpus.CorpusRow, score: float, floor: float) -> bool:
    """The **active** scorer's always-include rule.

    The version-agnostic entry point, for a caller that means "whatever the live
    pass would carve in". A caller working with a specific version — the gate
    replay, which must apply the same predicate the selector applied — reaches
    :attr:`SalienceScorer.carve_out` on that version's record instead, so its
    report cannot drift from the selection it describes.
    """
    return scorer().carve_out(row, score, floor)


def _capacity(conference: date, config: SalienceConfig) -> int:
    """The per-cohort ``N``: a larger cap for the Term's opening long conference."""
    if conference.month == _LONG_CONFERENCE_MONTH:
        return config.long_conference_capacity
    return config.per_conference_capacity


def _select_cohort(
    rows: list[corpus.CorpusRow],
    scores: dict[str, float],
    capacity: int,
    floor: float,
    *,
    version: SalienceScorer,
) -> set[str]:
    """The case ids to hold selected in one conference cohort.

    Carve-outs (:func:`carve_out` — CVSG petitions and anything at/above the
    floor) are selected unconditionally and sit *above* the ``N`` budget; the
    remainder is ranked by score (descending, case_id tie-break) and fills to
    ``N``. The interim reserve is a quota of its own beside ``N`` and takes
    nothing from this fill.
    """
    selected = {row.case_id for row in rows if version.carve_out(row, scores[row.case_id], floor)}
    remainder = sorted(
        (row for row in rows if row.case_id not in selected),
        key=lambda row: (-scores[row.case_id], row.case_id),
    )
    selected.update(row.case_id for row in remainder[: max(0, capacity)])
    return selected


def _application_key(row: corpus.CorpusRow) -> tuple[int, int] | str:
    """The application number a row carries, or its ``case_id`` where none parses."""
    number = parse_scotus_application_number(
        corpus.strip_docket_annotation(row.docket_number or "")
    )
    return number if number is not None else row.case_id


def _interim_ladder_key(row: corpus.CorpusRow) -> tuple[int, int, str]:
    """Reserve pick order: furthest up the escalation ladder first.

    Two of the latched interim signals, strongest first — a requested response
    (the Court's affirmative act of attention), then the amicus count — with
    ``case_id`` for determinism. The referral signal stays on the ladder as a
    latched observation but out of the pick order:
    a referral is usually the disposition docket entry itself, so it carries
    no forecast horizon — a slot spent on it funds a prediction of an already
    written order. A deliberate *ordering*, not a scored rate: no grant
    probability is asserted, only which pending applications the bounded reserve
    funds first. The ordering is nonetheless a **selection** the interim
    baseline is not conditioned on, which is registered as the estimator's
    stated limitation (``docs/salience.md``, *The interim docket*). ``None``
    signals sort as absent, so a never-parsed row never outranks a parsed one.
    """
    return (
        0 if row.response_requested else 1,
        -(row.amicus_briefs or 0),
        row.case_id,
    )


def reserve_age_days(row: corpus.CorpusRow, as_of: date) -> int | None:
    """Days from an application's filing to ``as_of``; None when it has no filing date."""
    return None if row.date_filed is None else (as_of - row.date_filed).days


def reserve_aged_out(row: corpus.CorpusRow, as_of: date | None, horizon_days: int) -> bool:
    """Whether an application is past the interim reserve's age-out horizon at ``as_of``.

    Past it means filed more than ``horizon_days`` before ``as_of``, the
    selection pass's own date. A row with no filing date, a pass with no date
    (``as_of`` None) and a horizon of 0 never age out.
    """
    if as_of is None or horizon_days <= 0:
        return False
    age = reserve_age_days(row, as_of)
    return age is not None and age > horizon_days


def plan_cohorts(
    rows: Iterable[corpus.CorpusRow],
    config: SalienceConfig,
    *,
    version: SalienceScorer | None = None,
    select_arrivals: bool | None = None,
    released: Callable[[corpus.CorpusRow], bool] | None = None,
    application_twins: frozenset[str] = frozenset(),
    as_of: date | None = None,
) -> tuple[dict[str, float], list[str], int, int]:
    """Score ``rows`` and pick each conference cohort's selected slice.

    ``version`` selects the scorer, defaulting to the active one; the gate
    replay passes each registered version in turn so one report can say what
    every scorer would have picked at the same reconstructed moment.

    The connection-free core of the selection pass, shared with the gate replay
    (:mod:`fedcourtsai.salience_replay`), which feeds it point-in-time
    synthesized rows instead of the live corpus scan. Callers own eligibility:
    every row given is scored, so the Tier-0 filter runs before this. Returns
    ``(scores, to_select, eligible, conferences)`` where ``to_select`` holds
    only the **not-yet-latched** picks (the sticky latch is additive; the plan
    never de-selects). Cohorting keys on each row's
    ``distributed_for_conference``, so a replay caller sets that field to the
    as-of value it reconstructs.

    An **application** row (the interim docket — only substantive applications
    survive Tier 0) is never distributed for conference, so it competes for the
    **interim reserve** instead of a cohort: pending (unresolved) applications
    fill up to ``interim_reserve_slots``, escalation-ladder order
    (:func:`_interim_ladder_key`), counting the still-pending already-selected
    ones against the cap first. A slot frees when its occupant resolves, or
    when ``released`` returns True for the occupant — the live pass's test of
    whether its stored docket already reads as an interim disposal
    (:func:`_reserve_occupant`), which the forward queue already treats as
    decided. It is called once per pending occupant and on nothing else. A
    caller with no snapshots to read (the gate replay) passes none, and every
    pending occupant holds its slot.
    A slot also frees on **age**: given ``as_of``, the selection pass's own
    date, a pending occupant filed more than
    ``interim_reserve_age_out_days`` before it keeps its latch but not its slot
    (:func:`reserve_aged_out`), and a pending application past the horizon does
    not contend for a slot, so a freed slot never goes to an application the
    next pass would free again. A row with no filing date, or a call with no
    ``as_of`` (the gate replay), never ages out.
    The reserve is a quota of its own beside ``N``: a slot in use lowers no
    cohort's rank-fill limit, so an application never costs a cert pick
    (``docs/salience.md``, *The interim docket*).

    A slot belongs to an application **number**, the unit the interim base
    rate counts, not to a corpus row: a number the corpus stores under more
    than one ``case_id`` holds one slot through whichever row carries the
    latch, and none of its other rows contends while it does. Unlatched, it
    contends through its survivor alone — ``application_twins`` names the
    other rows (:func:`fedcourtsai.corpus.duplicate_application_case_ids`),
    which are scored and never picked — so where the survivor is resolved or
    out of scope and a twin is pending, the number does not contend at all.
    The survivor can move (an unobserved stub becomes the survivor once it is
    first polled), which is why a held slot is keyed on the number and not on
    the row that survives today.
    """
    active = version if version is not None else scorer()
    # `select_arrivals` narrows (never widens) the version's own arrival
    # semantics: the gate replay passes False at every non-arrival policy,
    # because "still undistributed at a later cutoff" is a property of the
    # reconstruction, not a live arrival — pooling those picks into an
    # escalation cell is the cohort blend the design forbids.
    arrivals_on = (
        active.selects_arrivals
        if select_arrivals is None
        else (select_arrivals and active.selects_arrivals)
    )
    scores: dict[str, float] = {}
    cohorts: dict[date, list[corpus.CorpusRow]] = defaultdict(list)
    applications: list[corpus.CorpusRow] = []
    arrivals: list[str] = []
    already_selected: set[str] = set()
    eligible = 0
    for row in rows:
        # A row outside the version's own segment (the Rule 20 writs sal-v5
        # and later leave out) is neither scored nor selected under it; the
        # live write passes stamp it as refused (`_planned_selection`).
        if not active.in_segment(row):
            continue
        eligible += 1
        scores[row.case_id] = active.score(row)
        if row.salience_selected:
            already_selected.add(row.case_id)
        if row.court == "scotus" and corpus.is_scotus_application_form(row.docket_number):
            # An application is never distributed for conference, so it can
            # never enter a cert cohort; a pending one competes for the
            # interim reserve instead. Resolved ones are scored only, exactly
            # like decided petitions below.
            if row.disposition is None and corpus.resolution_date(row) is None:
                applications.append(row)
            continue
        # A decided petition has no open event left to predict, so latching it
        # spends nothing — but it would still count toward "newly selected" and
        # muddy the salience board's "selected = tournament spend" reading with
        # historical cohorts. Score it (the board's historical rows still want a
        # band), but leave it out of cohort selection entirely.
        if row.distributed_for_conference is not None and corpus.resolution_date(row) is None:
            cohorts[row.distributed_for_conference].append(row)
        elif (
            arrivals_on
            and row.distributed_for_conference is None
            and not row.distribution_count
            and corpus.resolution_date(row) is None
            and row.disposition is None
            and not row.salience_selected
            and row.date_filed is not None
            and row.date_filed >= ARRIVAL_COHORT_SINCE
            and (
                (
                    row.date_filed <= ARRIVAL_SLICE_UNTIL
                    and arrival_draw(row.case_id, config.arrival_sample_rate)
                )
                or active.carve_out(row, scores[row.case_id], config.floor)
            )
        ):
            # The arrival cohort: predicate-selected at docketing — the
            # deterministic slice, over its filing window, or the version's
            # always-include rule — with
            # no rank and no capacity, because the whole design is that no
            # ranking exists yet worth the name (docs/salience.md). The
            # freshness condition mirrors the arrival event's own mint guard,
            # and the cohort-start bound keeps the standing backlog out (a
            # dateless row is likewise out: no filing date, no arrival moment).
            arrivals.append(row.case_id)

    # The interim reserve: still-pending occupants hold their slots (sticky
    # latch), new picks fill the remainder in ladder order. An occupant whose
    # stored docket already reads as disposed, or that was filed past the
    # age-out horizon, keeps its latch but not its slot. The slot is the
    # number's: a number latched under any of its rows holds one slot unless
    # released, and none of its rows contends again either way. `released` is
    # asked of every pending occupant, aged or not, so the caller's ledger
    # records each occupant's snapshot read.
    horizon = config.interim_reserve_age_out_days
    latched = [row for row in applications if row.salience_selected]
    held = {_application_key(row) for row in latched}
    occupants = list(
        {
            _application_key(row): row
            for row in latched
            if not (released is not None and released(row))
            and not reserve_aged_out(row, as_of, horizon)
        }.values()
    )
    open_slots = max(0, config.interim_reserve_slots - len(occupants))
    contenders = sorted(
        (
            row
            for row in applications
            if not row.salience_selected
            and row.case_id not in application_twins
            and _application_key(row) not in held
            and not reserve_aged_out(row, as_of, horizon)
        ),
        key=_interim_ladder_key,
    )
    reserve_picks = [row.case_id for row in contenders[:open_slots]]

    to_select: list[str] = [*reserve_picks, *arrivals]
    for conference, cohort_rows in cohorts.items():
        selected = _select_cohort(
            cohort_rows,
            scores,
            _capacity(conference, config),
            config.floor,
            version=active,
        )
        # Sticky + additive: latch only the not-yet-selected; never de-select.
        to_select.extend(case_id for case_id in selected if case_id not in already_selected)
    return scores, to_select, eligible, len(cohorts)


def _reserve_occupant(
    conn: sqlite3.Connection, row: corpus.CorpusRow, *, as_of: date, horizon_days: int
) -> ReserveOccupant:
    """Read a pending reserve occupant's newest stored snapshot for a disposal.

    An occupant whose snapshot reads as an interim disposal
    (:func:`fedcourtsai.pipeline.outcome.interim_disposal_signal`) is reported
    with ``holds_slot`` False. The resolver's vocabulary is exact-match and
    can miss a disposing order phrased around the relief, which leaves the row
    unresolved while the outcome is legible; the forward queue already reads
    the same signal as decided, so no cell will be minted for the slot to fund.
    A row with no stored snapshot, or whose read fails, holds its slot — the
    rule before the release existed — so a content-store outage can only leave
    the reserve as full as it was, never fail the pass. A failed read is logged
    as a warning and marked ``snapshot_read_failed``, so the ledger tells it
    apart from an occupant with nothing stored.

    The record also carries the occupant's age at ``as_of`` and whether it is
    past the age-out horizon (:func:`reserve_aged_out`); an aged occupant does
    not hold its slot whatever its snapshot reads.
    """
    from . import outcome  # noqa: PLC0415 - outcome<-moments<-... keeps this deferred

    read_failed = False
    try:
        snapshot = corpus.latest_snapshot(conn, row.case_id)
    except Exception as exc:  # an unreadable store must not cost the live window its push
        snapshot = None
        read_failed = True
        logger.warning(
            "salience reserve: snapshot read for %s failed (%s); it holds its slot",
            row.case_id,
            type(exc).__name__,
        )
    disposed = snapshot is not None and outcome.interim_disposal_signal(snapshot[1]) is not None
    aged_out = reserve_aged_out(row, as_of, horizon_days)
    return ReserveOccupant(
        case_id=row.case_id,
        docket_number=row.docket_number,
        date_filed=row.date_filed,
        snapshot_date=snapshot[0] if snapshot is not None else None,
        age_days=reserve_age_days(row, as_of),
        aged_out=aged_out,
        holds_slot=not (disposed or aged_out),
        snapshot_read_failed=read_failed,
    )


def _planned_selection(
    conn: sqlite3.Connection, config: SalienceConfig, *, as_of: date
) -> tuple[tuple[dict[str, float], list[str], int, int], list[ReserveOccupant], list[str]]:
    """The selection plan beside the reserve occupants and the refused rows.

    One snapshot read per pending occupant, so the cost is bounded by the
    reserve's size plus whatever latched applications remain unresolved.
    ``as_of`` is the pass's own date, which the reserve's age-out measures to.

    The third element names the in-scope rows outside the active version's
    segment. The write passes stamp them with the active version and no score
    (:func:`fedcourtsai.corpus.refuse_salience_scores`), so the gate reads
    each as scored and not selected — deferred — rather than as never scored,
    which the gate's fail-open would treat as selected.
    """
    occupancy: list[ReserveOccupant] = []
    active = scorer()
    refused: list[str] = []

    def in_scope(row: corpus.CorpusRow) -> bool:
        # Tier-0 excluded, and every IFP docket — the granted ones the IFP
        # rule readmits belong to the merits stream, which this cert-stage
        # gate does not fund: not scored, not selected.
        if corpus.out_of_scope_reason_full(conn, row) is not None or corpus.is_ifp_petition(row):
            return False
        if not active.in_segment(row):
            refused.append(row.case_id)
        return True

    def released(row: corpus.CorpusRow) -> bool:
        occupant = _reserve_occupant(
            conn, row, as_of=as_of, horizon_days=config.interim_reserve_age_out_days
        )
        occupancy.append(occupant)
        return not occupant.holds_slot

    plan = plan_cohorts(
        (row for row in corpus.iter_rows(conn, court="scotus") if in_scope(row)),
        config,
        released=released,
        application_twins=corpus.duplicate_application_case_ids(conn),
        as_of=as_of,
    )
    return plan, occupancy, refused


def _selection_plan(
    conn: sqlite3.Connection, config: SalienceConfig, *, as_of: date
) -> tuple[dict[str, float], list[str], int, int]:
    """Score the in-scope SCOTUS cases and pick each cohort's selected slice.

    The pure planning half of the pass: the live corpus scan with the Tier-0
    eligibility filter applied (which admits cert petitions and substantive
    applications), delegating scoring, cohort selection, and the interim
    reserve to :func:`plan_cohorts`, whose reserve slot is an application
    number's — with the reserve's occupants whose stored docket already reads
    as disposed, or filed past the age-out horizon at ``as_of``, released
    (:func:`_reserve_occupant`).
    """
    return _planned_selection(conn, config, as_of=as_of)[0]


def apply_salience_selection(
    conn: sqlite3.Connection, data_root: Path, config: SalienceConfig, *, as_of: date
) -> list[str]:
    """The live cycle's write pass: score, latch, and return the newly-latched ids.

    Runs after the cycle's polls so the cohorts reflect the day's ingested
    transitions, and before the caller's corpus push so the committed pointer
    always carries the latch state downstream readers see. The returned ids are
    the cycle's newly-latched picks (the selection sweep queues them via the
    ``predict_queued_at`` debounce — a never-queued case passes it).
    ``as_of`` is the cycle's own date, which the interim reserve's age-out
    measures each application's filing date to.

    Under a scorer with ``selects_arrivals`` the pass also mints the
    **arrival event** — both halves, into ``data_root``'s ledger as well as the
    corpus — for every latched, pending, undistributed cert row
    that lacks one — driven off *state*, not off this pass's latch delta, so
    it is idempotent, a crash between the latch write and the mint heals on
    the next pass, and the manual ``reconcile-salience-selection`` command
    mints correctly too. The mint matters because the sweep queues a latched
    case's open events and an undistributed petition's only mintable cert
    cell is the arrival moment's — the baseline waits for its own
    distribution moment (``store``'s admission), so an unminted pick would
    sit latched with nothing to forecast.
    """
    (scores, to_select, _, _), _, refused = _planned_selection(conn, config, as_of=as_of)
    corpus.set_salience_scores(conn, scores, SALIENCE_VERSION)
    corpus.refuse_salience_scores(conn, refused, SALIENCE_VERSION)
    corpus.latch_salience_selected(conn, to_select)
    _mint_owed_arrival_events(conn, data_root)
    return to_select


def _mint_owed_arrival_events(conn: sqlite3.Connection, data_root: Path) -> None:
    """Mint the arrival event for every selected arrival still lacking one.

    State-driven and idempotent: scans the latched, pending, undistributed
    SCOTUS cert rows and mints where the event is absent — the recovery path
    for a pass interrupted between its latch write and its mint, and the
    reason the manual reconcile needs no minting logic of its own. A no-op
    under a scorer without arrival semantics.

    "Absent" means either half. The arrival moment is a *declared* moment, so
    it is minted through :func:`fedcourtsai.pipeline.outcome.persist_moment_events`
    and owes its ledger ``event.yaml`` at the mint, not at some later touch;
    a corpus row whose ledger file is missing is a half-landed mint, and
    skipping on the corpus row alone would leave it that way forever. Keying
    the skip on the **pair** makes the ledger half level-triggered like the
    rest of the pass: the next cycle writes what is missing (for as long as
    the row still passes the arrival guards — a since-distributed pick needs a
    hand ``materialize-event``), and the write
    path's ``resolved`` latch means re-minting can never reopen an event a
    resolution already closed.
    """
    if not scorer().selects_arrivals:
        return
    from . import outcome  # noqa: PLC0415 - outcome<-moments<-... keeps this deferred

    # Scan to completion first, write after: `iter_rows` streams an open cursor
    # over `cases` and the mint seam commits, so buffering keeps the scan one
    # consistent pass rather than reading through its own writes.
    owed: list[tuple[str, int, corpus.CorpusEvent]] = []
    for row in corpus.iter_rows(conn, court="scotus"):
        if (
            not row.salience_selected
            or row.distributed_for_conference is not None
            or row.distribution_count
            or corpus.resolution_date(row) is not None
            or corpus.is_scotus_application_form(row.docket_number)
            # The cohort-start bound, restated here so a row latched some other
            # way (a pre-boundary carve-out, an older latch vintage) can never
            # back into an arrival event it was never selected for.
            or row.date_filed is None
            or row.date_filed < ARRIVAL_COHORT_SINCE
        ):
            continue
        court_id, _, docket = row.case_id.partition("/")
        if not docket.isdigit():
            # No numeric docket id means no ledger path to mint the other half
            # into, so the pair this pass maintains cannot exist for the row.
            continue
        docket_id = int(docket)
        case_events = corpus.events_for_case(conn, row.case_id)
        ledger_file = CasePaths(data_root, court_id, docket_id).event(_ARRIVAL_EVENT_ID).event_file
        if any(e.event_id == _ARRIVAL_EVENT_ID for e in case_events) and ledger_file.is_file():
            continue
        open_ids = [e.event_id for e in case_events if not e.resolved]
        minted = outcome.arrival_event_for(row, open_ids)
        if minted is not None:
            owed.append((court_id, docket_id, minted))
    for court_id, docket_id, event in owed:
        outcome.persist_moment_events(conn, data_root, court_id, docket_id, [event])


def reconcile_salience_selection(
    conn: sqlite3.Connection,
    data_root: Path,
    config: SalienceConfig,
    *,
    apply: bool,
    as_of: date,
) -> SalienceSelectionResult:
    """Score the in-scope SCOTUS cases and latch the per-conference selected slice.

    Dry run by default (scores and picks are computed but nothing is written);
    ``apply`` writes the scores/version on every in-scope case and latches
    ``salience_selected`` on the newly-selected ones, and mints each owed
    arrival event into both stores — ``data_root`` is the git ledger root the
    mint's ``event.yaml`` half lands under. Idempotent under the sticky
    latch — a second run with no corpus change latches nothing new.
    ``as_of`` is the pass's own date, which the interim reserve's age-out
    measures each application's filing date to.
    """
    (scores, to_select, eligible, conferences), occupancy, refused = _planned_selection(
        conn, config, as_of=as_of
    )
    if apply:
        corpus.set_salience_scores(conn, scores, SALIENCE_VERSION)
        corpus.refuse_salience_scores(conn, refused, SALIENCE_VERSION)
        corpus.latch_salience_selected(conn, to_select)
        _mint_owed_arrival_events(conn, data_root)
    return SalienceSelectionResult(
        applied=apply,
        version=SALIENCE_VERSION,
        eligible_cases=eligible,
        scored=len(scores),
        conferences=conferences,
        newly_selected=len(to_select),
        sample_selected=sorted(to_select)[:_MAX_SAMPLE],
        reserve_occupants=occupancy,
    )


def _unlatch_scan(
    conn: sqlite3.Connection, active: SalienceScorer
) -> tuple[dict[str, float], dict[date, list[corpus.CorpusRow]], int, int]:
    """The reconcile's eligibility scan, mirroring ``_selection_plan``'s.

    Returns ``(scores, pending cohorts, spared_out_of_scope,
    spared_undistributed)`` — the spared counts tally latched pending rows the
    sweep deliberately leaves outside every cohort, so the result's ledger
    reconciles against the corpus's own latched-row count.
    """
    scores: dict[str, float] = {}
    cohorts: dict[date, list[corpus.CorpusRow]] = defaultdict(list)
    spared_out_of_scope = 0
    spared_undistributed = 0
    for row in corpus.iter_rows(conn, court="scotus"):
        pending = corpus.resolution_date(row) is None
        if (
            corpus.is_ifp_petition(row)
            or corpus.out_of_scope_reason_full(conn, row) is not None
            or not active.in_segment(row)
        ):
            if row.salience_selected and pending:
                spared_out_of_scope += 1
            continue
        scores[row.case_id] = active.score(row)
        if corpus.is_scotus_application_form(row.docket_number):
            continue
        if row.distributed_for_conference is None:
            if row.salience_selected and pending:
                spared_undistributed += 1
            continue
        if pending:
            cohorts[row.distributed_for_conference].append(row)
    return scores, cohorts, spared_out_of_scope, spared_undistributed


def unlatch_overselected(
    conn: sqlite3.Connection, config: SalienceConfig, *, apply: bool
) -> SalienceUnlatchResult:
    """Clear the latch where a from-scratch selection would not pick — one-time.

    The sticky latch is additive by design, so a capacity resize leaves every
    petition latched under the old caps latched — a standing overhang the live
    pass can never shrink, spending cells the shipped envelope never budgeted.
    This deliberate, maintainer-run migration recomputes each **pending**
    conference cohort's selection from scratch — same scorer, same carve-outs,
    same capacity — and clears the latch on pending petitions the
    recomputation would not pick.

    Deliberately untouched, each counted in the result so the ledger
    reconciles against the corpus: decided rows (their latch is the
    historical record of having been selected), interim applications (the
    reserve's occupancy is its own sticky contract), never-distributed
    petitions — under sal-v2 these are the arrival cohort, a frozen
    pre-registered draw that is never re-cut, so its picks are spared by
    policy; under sal-v1 there is simply no cohort to recompute — and
    Tier-0-excluded rows —
    those keep a stale latch that is inert under ``predict_excluded`` and the
    shared exclusion reasoning, deliberately not cleared here. A committed
    prediction on a cleared case stays committed **and stays graded**: the
    evaluate matrix reads the scope filter without the salience skip, so
    clearing a latch never strands a prediction from scoring. One residual
    the recomputation accepts by construction: a stale cohort's from-scratch
    pick ranks its *stragglers* (resolved members are gone), so "retained" is
    top-N of what remains, not what the gate would pick from the original
    pool. Run ``dedupe-live-rows --apply`` first: a merge takes the latch
    stickily from either twin, so an unmerged bulk twin could re-latch a
    cleared case. Idempotent: a reconciled corpus clears nothing. Dry-run by
    default; ``apply`` writes.
    """
    active = scorer()
    scores, cohorts, spared_out_of_scope, spared_undistributed = _unlatch_scan(conn, active)
    latched_pending = 0
    retained = 0
    unlatch: list[str] = []
    for conference, cohort_rows in cohorts.items():
        keep = _select_cohort(
            cohort_rows,
            scores,
            _capacity(conference, config),
            config.floor,
            version=active,
        )
        for row in cohort_rows:
            if not row.salience_selected:
                continue
            latched_pending += 1
            if row.case_id in keep:
                retained += 1
            else:
                unlatch.append(row.case_id)
    if apply and unlatch:
        corpus.unlatch_salience_selected(conn, unlatch)
    return SalienceUnlatchResult(
        applied=apply,
        version=SALIENCE_VERSION,
        pending_cohorts=len(cohorts),
        latched_pending=latched_pending,
        retained=retained,
        unlatched=len(unlatch),
        spared_out_of_scope=spared_out_of_scope,
        spared_undistributed=spared_undistributed,
        unlatched_case_ids=sorted(unlatch),
    )
