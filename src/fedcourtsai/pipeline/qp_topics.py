"""Batching, shadow rules, and reference agreement for ``qp-topic-v0`` labels.

The labeling frame runs well past what one dispatch can finish, so
:func:`derive_label_batch` cuts each run's batch from committed state and
:func:`build_labels` accrues the artifact batch by batch; the rule, the seed, and
what "converged" means are documented on those two functions and in
``docs/qp-topic.md``.

Labeling authority belongs to the agent labeler alone (``docs/qp-topic.md``):
the vocabulary's labels are defined by what a question *asks*, the two largest
error sinks carry no distinctive citation, and keywords actively mislead —
background prose fires rules, a cited statute often belongs to a different
subject than the question, and a case name mentioned in passing contaminates.
Nothing here assigns a published label. The four rules below are a **shadow
check**: they publish nothing and pre-empt nothing, and their disagreement rate
with the labeler is a standing regression trip-wire, so a drifting labeler shows
up as a moving disagreement rate before it shows up in a cut.

The rules are therefore **precision-first**, twice over. Each is written from
the statutes and doctrinal phrases the label's own definition names, so it fires
only where the vocabulary itself is explicit; and :func:`shadow_label` returns a
label only when *exactly one* rule fires, so a text that trips two rules is
silently declined rather than arbitrated. Declining costs recall, which the
shadow check can afford; guessing costs precision, which is the only thing it
has.

Measured against the reference set's founding block (189 labels; the labels are
committed, their texts are corpus-only, read at corpus pointer ``0efacfd9…``, so
no test can pin the table below and this docstring is its whole record):

===================================  ======  =======  ==========================
Rule                                  fired  correct  in-sample precision (bound)
===================================  ======  =======  ==========================
``firearms``                             23       23  1.000
``intellectual-property``                 4        4  1.000
``tax``                                   2        2  1.000
``employment-and-antidiscrimination``     7        7  1.000
===================================  ======  =======  ==========================

Jointly, exactly one rule fires on 36 of the 189 founding texts and is right on
all 36; no founding text trips two rules, and each rule fires on every founding
entry of its own label, so in-sample *recall* is likewise 1.000 and an equally
weak bound. The reference supplement (164 texts these patterns were never tuned
on) is the out-of-sample check, and it lands where the warning below predicts:
32 firings, 23 in agreement — 71.9% — with ``firearms`` holding (12/13) and
``tax``/``intellectual-property`` collapsing to 1/3 each on exactly the
``taxpayer``-standing and trademark-speech contaminations named there.

Read all of it as **bounds, not estimates**. The patterns were tuned on the same
189 texts they are measured on; the labels they cover rest on 2 to 23 reference
positives each; and the reference set's frame is grant-enriched, so precision on
the denial stream — where a labeler run spends most of its texts — is
unmeasured. Three out-of-sample failures are readable off the vocabulary itself:
``taxpayer`` fires on taxpayer-standing questions, which the vocabulary routes to
``civil-procedure``; ``lanham act`` / ``trademark`` fires on First Amendment
challenges to registration bars, which route to ``first-amendment``; and ``nlrb``
fires on agency-power questions about the Board, which route to
``administrative-law-and-benefit-programs``. A perfect in-sample rate is what
tuning on the measurement set buys; it is not evidence about the next text.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, NamedTuple, Protocol, cast, get_args

from ..corpus import scotus_application_term_year, scotus_term_year, strip_docket_annotation
from ..planning_rates import SIDE_CODE_FRAME, label_rate_usd_per_row, label_rates_for
from ..schemas import (
    QP_TOPIC_LABELS,
    QpTopicAgreement,
    QpTopicApplicationLabelEntry,
    QpTopicApplicationLabels,
    QpTopicApplicationPublishedEntry,
    QpTopicApplicationReference,
    QpTopicBatchEntry,
    QpTopicKindAgreement,
    QpTopicLabel,
    QpTopicLabelAgreement,
    QpTopicLabelEntry,
    QpTopicLabels,
    QpTopicPetitionDocketLabels,
    QpTopicPetitionDocketPublishedEntry,
    QpTopicPetitionDocketReference,
    QpTopicPublishedEntry,
    QpTopicReference,
    QpTopicReplicate,
    QpTopicShadow,
    QpTopicTriangleRow,
)
from ..supremecourt import IFP_SERIAL_BASE, parse_scotus_docket_number

# The publication gate: a labeler whose overall agreement with the reference
# rater falls below this publishes nothing (``docs/qp-topic.md``).
AGREEMENT_GATE: Final = 0.80

# Per-label support floor. Under it a label's agreement is reported as a raw
# count and never as a rate — one entry moves the ratio by tens of points. The
# docket pack reads it for the same reason on its own published buckets (a
# disposition split over fewer rows than this is reported as rows), so a change
# here moves a court-facing document's caveats as well as the agreement table's.
SUPPORT_FLOOR: Final = 10

# The share of the reference set a run must cover for its rate to be a
# measurement of the stream rather than of a sliver. Without it the gate is
# trivially defeated: label the five easiest reference cases correctly, cover
# nothing else, and 100% of n=5 licenses a thousand unmeasured labels.
COVERAGE_FLOOR: Final = 0.90

# The most extract rows one labeling dispatch may be handed. The single place
# the labeling budget is stated: `qp-corpus` sizes each derived batch to it, and
# the labeling prompt states its budget as "whatever the extract holds" rather
# than restating a number that could drift from this one.
#
# Derived from what a dispatch can *finish*, and from the cap that actually
# stops it. That is the **labeler step's** 40 minutes, not the surrounding job's
# 75: the step is bounded below the job deliberately, so a runaway trips the
# step and leaves something to report. A ceiling sized against the job cap would
# therefore admit an extract the step kills, which is the exact failure the
# ceiling exists to prevent.
#
# 40 minutes buys about 1,200 texts: a declared budget, checked against a
# measured pace rather than derived from one. The check is one run — a
# ceiling-sized extract labeled in full at the frontier tier in 35.7 minutes,
# about four minutes inside the step cap — and a second complete batch at the
# same tier whose wall-clock is unread, so the headroom figure rests on the
# shorter of the two. Be honest about what that makes this number: the budget
# it comes from was written when the extract happened to be about this size, so
# the ceiling is not independent of the population it bounds, and one timed run
# is a floor under the pace, not a distribution. The next complete run's
# minutes are what would re-derive it; until then the guard's value is that it
# refuses *loudly* rather than that it sits in exactly the right place. Turns
# are not the bound and the labeling prompt states no turn budget: the two
# complete batches took 76 and 128 of them, and the action raises a turn
# overrun only after the labels file is written (``docs/qp-topic.md``).
#
# Raising the caps is not the lever either. The step cap sits inside a 75-minute
# job cap on purpose — a runaway that trips the step still leaves a run to
# report, where a job-level cancellation leaves nothing — so lifting the step
# means lifting both, and a single agent turn measured in hours is not a shape
# this repository runs. A population above the ceiling is served by batching
# (:func:`derive_label_batch`) rather than by a bigger number here.
LABEL_ROW_CEILING: Final = 1200

# The seed the within-stratum draw order is derived from. Named, constant, and
# never varied per run: the batch has to be a pure function of committed state,
# so re-deriving it on another runner, or after a failed dispatch, selects the
# same rows. A random seed would make the batch unreproducible; a per-run seed
# would make two dispatches over the same committed state disagree, and the
# second would then re-label rows the first had already published.
#
# The order it induces is a keyed hash of the case id, which is what keeps the
# draw off every property a docket number carries. `case_id` order is docket
# order, so a prefix of the frame selects on Term and fee class — the two things
# the labeling contract works hardest to keep out of the labeler's reach — and
# would make the published topic mix a function of docket number. The
# stratification below restores Term and fee class *deliberately*, as
# proportions; the hash decides only who goes first inside a stratum.
#
# Not a pre-registered constant, and no digest reads it. Moving it re-draws only
# *future* batches — label-once already excludes every published row, so nothing
# already in the artifact can be re-based by a new seed — which is why a change
# here needs a diff review rather than a version bump.
BATCH_ORDER_SEED: Final = "qp-topic-v0:batch-order"

# The application frame's draw seed, on the same terms. Its own string, so the
# application frame's order is not a re-use of the petition frame's.
APPLICATION_BATCH_ORDER_SEED: Final = "qp-topic-v1:application-batch-order"

#: The docket-only petition frame's batch-order seed, its own for the same reason.
PETITION_DOCKET_BATCH_ORDER_SEED: Final = "qp-topic-v2:petition-docket-batch-order"

# The stratum an unparsable docket number falls into. Empty over the labeling
# frame by construction — it is modern-cert-scoped, so every number parses — and
# kept so a frame that ever widens buckets those rows visibly rather than
# dropping them out of the draw.
UNPARSED_STRATUM: Final = "(unparsed)"

# The confusion-matrix labels, in row and column order. These three carry the
# boundaries where the labeling actually goes wrong, so they get a matrix rather
# than a rate.
TRIANGLE: Final[tuple[QpTopicLabel, ...]] = (
    "constitutional-rights",
    "criminal-law",
    "civil-procedure",
)

# One rule per label it covers, each a disjunction of the statutes and doctrinal
# phrases that label's definition names. Patterns run against normalized text
# (see :func:`_normalize`). ``title ix`` alone is education, not employment — a
# sex-discrimination-in-schools question is `constitutional-rights` when it is
# framed on equal protection — so it fires only where employment vocabulary
# *follows* it, a deliberately one-directional lookahead: the cheap miss is the
# right trade for a rule whose only asset is precision.
_SHADOW_RULES: Final[tuple[tuple[QpTopicLabel, re.Pattern[str]], ...]] = (
    (
        "employment-and-antidiscrimination",
        re.compile(
            r"\btitle vii\b|americans with disabilities|rehabilitation act"
            + r"|fair labor standards|\bflsa\b|\berisa\b|employee retirement income"
            + r"|national labor relations|\bnlrb\b|\bfela\b|fair housing act"
            + r"|age discrimination in employment|\btitle ix\b(?=.*\bemploy)"
        ),
    ),
    (
        "firearms",
        re.compile(
            r"\b922\s*\(\s*g\s*\)|second (and \w+ )?amendments?\b|keep and bear arms"
            + r"|\bfirearms? (licens|regulat|dealer)|27 c\.?f\.?r\.? ?478"
        ),
    ),
    (
        "intellectual-property",
        re.compile(
            r"\bcopyright|\btrademarks?\b|\btrade secrets?\b|lanham act"
            + r"|\bpatent(s|ed|able|ability)?\b"
        ),
    ),
    (
        "tax",
        re.compile(
            r"internal revenue|\b26 u\.?s\.?c|\btax court\b|\btaxpayer\b"
            + r"|\b(estate|income|excise|franchise|property) tax\b"
        ),
    ),
)


class QpTopicError(ValueError):
    """A labeler's output cannot be reconciled with the vocabulary or the reference set."""


class _ReferenceEntry(Protocol):
    """What a measurement reads off one hand-labeled row, in either reference file."""

    @property
    def case_id(self) -> str: ...

    @property
    def docket_number(self) -> str: ...

    @property
    def label(self) -> QpTopicLabel: ...


class _Reference(Protocol):
    """A hand reference set: the petition set or the application block."""

    @property
    def entries(self) -> Sequence[_ReferenceEntry]: ...


#: The application extract's two row shapes, as its ``input_kind`` names them.
InputKind = Literal["application-text", "docket-only"]


def reference_path(data_root: Path) -> Path:
    """Where the hand reference set lives under a data root."""
    return data_root / "qp-topics" / "qp-topic-reference.json"


def application_reference_path(data_root: Path) -> Path:
    """Where the application reference block lives under a data root.

    A file of its own rather than a block of the petition reference set, so the
    petition set stays byte-identical and an application gate's floors can bind
    apart from the petition gate's.
    """
    return data_root / "qp-topics" / "qp-topic-reference-applications.json"


def petition_docket_reference_path(data_root: Path) -> Path:
    """Where the docket-only petition reference block lives under a data root.

    A file of its own for the reason the application block is one: the other
    two reference files stay byte-identical, and this frame's gate binds apart.
    """
    return data_root / "qp-topics" / "qp-topic-reference-petition-dockets.json"


def petition_docket_labels_path(data_root: Path) -> Path:
    """Where the docket-only petition frame's labels artifact lives under a data root."""
    return data_root / "qp-topics" / "qp-topics-petition-dockets.json"


def labels_path(data_root: Path) -> Path:
    """Where a labeler run's artifact lives under a data root.

    One definition because the writer and every reader must agree on it: a
    docket-pack build that looked one directory away from where ``qp-topics``
    wrote would omit the topic cut and report it as an absent labels artifact.
    """
    return data_root / "qp-topics" / "qp-topics.json"


def application_labels_path(data_root: Path) -> Path:
    """Where the application frame's labels artifact lives under a data root.

    A file of its own beside the petition artifact, for the reason the
    application reference block is one: the petition file and every reader of
    it stay as they are, and the application gate binds apart.
    """
    return data_root / "qp-topics" / "qp-topics-applications.json"


def run_spend_dir(data_root: Path) -> Path:
    """Where the labeling runs' spend records live under a data root.

    Inside the lane's own ``data/qp-topics/`` directory, so the labels PR's
    fixed branches carry a record beside the labels file, or alone for a run
    that published nothing.
    """
    return data_root / "qp-topics" / "spend"


def run_spend_path(data_root: Path, run_id: str, run_attempt: int) -> Path:
    """One labeling attempt's spend record: ``spend/<run_id>-<run_attempt>.json``.

    Keyed on the attempt as well as the run, because a re-run of the labeling
    job spends again and must not overwrite the first attempt's record.
    """
    return run_spend_dir(data_root) / f"{run_id}-{run_attempt}.json"


def rate_source(model: str, *, frame: str) -> str:
    """Where a label round's per-row rate comes from.

    ``measured`` for a topic-label model the table names, ``provisional`` for a
    side-coder model the table names (that table is set ahead of any measured
    run), and ``highest-rate fallback`` for a model its frame's table does not
    name. Re-anchoring the side-coder table on a measured run moves its rows
    to ``measured`` here too.
    """
    if model not in label_rates_for(frame):
        return "highest-rate fallback"
    return "provisional" if frame == SIDE_CODE_FRAME else "measured"


def build_label_plan(*, frame: str, model: str, rows: int) -> dict[str, object]:
    """The plan document a topic-label round is held on.

    Priced at the batch's rows times the labeler's per-row planning rate, so
    the review hold reads one upper estimate the way it reads a summarize
    plan's. A model the frame's rate table does not name is priced at its
    highest rate and the plan says so; the ``alignment-sides`` frame (the merits
    side coder, :mod:`fedcourtsai.pipeline.alignment_side`) prices at the side
    coder's own table.
    """
    rate = label_rate_usd_per_row(model, frame=frame)
    return {
        "stage": "label",
        "frame": frame,
        "model": model,
        "labeler": f"claude-code/{model}",
        "rows": rows,
        "rate_usd_per_row": rate,
        "rate_source": rate_source(model, frame=frame),
        "estimated_cost_usd_high": round(rows * rate, 2),
        "basis": (
            "rows x the side coder's provisional per-row rate (fedcourtsai.planning_rates), "
            "three times the topic labeler's for the same model until a measured run "
            "re-anchors it; one headless session, so a short run spends about what a "
            "published one does"
            if frame == SIDE_CODE_FRAME
            else "rows x the labeler's per-row planning rate (fedcourtsai.planning_rates), "
            "set at or above the measured ceiling-sized batches; one headless session, so a "
            "refused or short run spends about what a published one does"
        ),
    }


def render_label_plan(plan: Mapping[str, object]) -> str:
    """The plan's step-summary report: what the round labels and what it is priced at."""
    fallback = {
        "measured": "",
        "provisional": " (a provisional rate, set ahead of any measured run)",
    }.get(
        str(plan.get("rate_source")),
        " (a model the rate table does not name, so its highest rate)",
    )
    return (
        f"### qp-topic label plan ({plan['frame']} frame)\n\n"
        f"- **Labeler:** `{plan['labeler']}`\n"
        f"- **Batch:** {plan['rows']} row(s)\n"
        f"- **Price:** {plan['rows']} x ${float(str(plan['rate_usd_per_row'])):.2f} a row"
        f"{fallback} = **${float(str(plan['estimated_cost_usd_high'])):,.2f}**, the upper "
        "estimate the review hold judges the round on\n"
    )


@dataclass(frozen=True)
class QpTopicStratum:
    """One Term x fee-class cell of the unlabeled pool, and what the batch drew from it."""

    key: str
    pool: int
    selected: int


@dataclass(frozen=True)
class QpTopicBatch:
    """The rows one labeling dispatch is handed, and the arithmetic that chose them."""

    case_ids: tuple[str, ...]
    frame: int
    labeled: int
    reference_rows: int
    reference_total: int
    pool: int
    fill: int
    remaining: int
    strata: tuple[QpTopicStratum, ...]
    converged: bool

    @property
    def reference_covered(self) -> float:
        """The share of the committed reference set this batch will be measured over.

        Exact rather than projected: the batch carries every reference member the
        frame holds and the labeler labels every extract row, so this is the
        coverage :func:`measure_agreement` will compute. Reference members the
        frame does not hold are simply unreachable — a case in the labeling scope
        whose stored questions-presented text is gone is a case no batch can put
        in front of a labeler — so this is the number that decides whether the
        run can clear the coverage floor at all, knowable before the dispatch.
        """
        return self.reference_rows / self.reference_total if self.reference_total else 0.0


def _batch_order_key(case_id: str, seed: str = BATCH_ORDER_SEED) -> tuple[bytes, str]:
    """The seeded hash a stratum's rows are ordered by, ties broken on the id itself.

    ``blake2b`` rather than :func:`hash`, which is salted per process: a batch
    that changed with ``PYTHONHASHSEED`` would not be a function of committed
    state at all.
    """
    digest = hashlib.blake2b(f"{seed}\x00{case_id}".encode(), digest_size=16).digest()
    return (digest, case_id)


def petition_stratum_key(docket_number: str) -> str:
    """The ``<Term>/<fee class>`` cell a docket number belongs to.

    Both halves ride in the number itself — the Term prefix and the serial, which
    runs from :data:`~fedcourtsai.supremecourt.IFP_SERIAL_BASE` on the IFP
    stream — read with the same two helpers the docket pack's own Term and
    fee-class cuts use, so a batch's strata name the same cells a published cut
    does.

    These are the two dimensions the batch is stratified on because they are the
    two the frame is most obviously *not* uniform across: coverage is thin and
    growing Term over Term, and far higher on paid dockets than IFP. What the
    stratification buys is **variance reduction, not bias removal** — the order
    key is a keyed hash independent of both dimensions, so an unstratified draw
    of the lowest hashes would already be an equal-probability sample and
    unbiased for the pool's mix. Proportional allocation makes each batch's
    margins exact instead of binomially noisy, which is what keeps an early batch
    from being read as a Term or fee-class statement it is not.
    """
    year = scotus_term_year(docket_number)
    parsed = parse_scotus_docket_number(strip_docket_annotation(docket_number))
    if year is None or parsed is None:
        return UNPARSED_STRATUM
    return f"{year}/{'ifp' if parsed[1] >= IFP_SERIAL_BASE else 'paid'}"


def application_stratum_key(docket_number: str) -> str:
    """The ``<Term>/application`` cell an application docket number belongs to.

    An application carries no fee class, so the application frame stratifies on
    Term alone, read from the ``A`` docket number the way the extract's
    coverage tally reads it.
    """
    year = scotus_application_term_year(strip_docket_annotation(docket_number))
    return UNPARSED_STRATUM if year is None else f"{year}/application"


def _apportion(sizes: Mapping[str, int], quota: int) -> dict[str, int]:
    """Split ``quota`` across strata in proportion to their sizes (largest remainder).

    Integer arithmetic throughout: the remainders are compared as exact integers
    rather than as floats, so the apportionment cannot depend on rounding, and
    ties fall to the lower stratum key. Under-quota strata are never allocated
    more than they hold — with ``quota < total`` every floor is strictly below
    its stratum's size, so the one seat a remainder can add still fits.
    """
    total = sum(sizes.values())
    if total == 0:
        return dict.fromkeys(sizes, 0)
    if quota >= total:
        return dict(sizes)
    base = {key: quota * size // total for key, size in sizes.items()}
    remainders = {key: quota * size - base[key] * total for key, size in sizes.items()}
    seats = quota - sum(base.values())
    for key in sorted(sizes, key=lambda key: (-remainders[key], key))[:seats]:
        base[key] += 1
    return base


def _apportion_newest_first(sizes: Mapping[str, int], quota: int) -> dict[str, int]:
    """Spend ``quota`` on the newest Term's strata first, then each Term back in turn.

    A stratum key's Term is the text before its first ``/``; a key that carries
    none (:data:`UNPARSED_STRATUM`) is filled last. Inside one Term the seats
    are split across its strata by :func:`_apportion`, so a Term the quota covers
    is taken whole and the one it runs out in keeps its own proportions.
    """
    terms: dict[str, dict[str, int]] = {}
    for key, size in sizes.items():
        term = key.split("/", 1)[0] if "/" in key else ""
        terms.setdefault(term, {})[key] = size
    allocation = dict.fromkeys(sizes, 0)
    left = quota
    for term in sorted(terms, reverse=True):
        take = min(left, sum(terms[term].values()))
        allocation.update(_apportion(terms[term], take))
        left -= take
    return allocation


def derive_label_batch(
    *,
    frame: Sequence[tuple[str, str]],
    reference: _Reference,
    labeled: Collection[str],
    ceiling: int | None = None,
    stratum: Callable[[str], str] = petition_stratum_key,
    seed: str = BATCH_ORDER_SEED,
    reference_only: bool = False,
    newest_first: bool = False,
) -> QpTopicBatch:
    """Choose the rows one labeling dispatch labels, from committed state alone.

    ``frame`` is the scoped extract as ``(case_id, docket_number)`` pairs,
    ``reference`` the committed hand set, and ``labeled`` the case ids the
    committed labels artifact already publishes. Nothing else is read, and
    nothing about the run enters: the same three inputs always produce the same
    batch, on any runner, in any order.

    The rule, in two clauses:

    1. **Every reference member present in the frame is force-included**, batch
       after batch. They are the measurement, not the output — their published
       labels come from the reference set, so re-labeling them costs a fraction
       of each batch and buys the agreement rate the publication gate turns on.
       Including only some would both lower the coverage the gate measures and
       turn membership in the batch into a probe on a set whose membership
       encodes cert outcomes. Note what the complete force-include does *not*
       promise: reference members the frame does not hold cannot be reached at
       all, so the coverage a run will be graded on is ``reference_covered``, and
       a frame missing enough of them cannot clear the floor however well the
       labeler reads. The caller checks that before spending the dispatch.
    2. **The rest of the ceiling is filled from the not-yet-labeled rows**,
       stratified by Term x fee class in proportion to that stratum's share of
       the unlabeled pool, ordered inside each stratum by :func:`_batch_order_key`.
       Already-published rows are excluded, so a row is labeled once and no
       second labeling exists to disagree with the first.

    Because both clauses read only committed files, batch membership discloses
    nothing a reader of those files does not already have — which is the whole
    reason the force-include is *complete*: a partial one would make membership
    informative about the reference set, and the reference set is an outcome
    oracle (``docs/qp-topic.md``).

    Repeat dispatches clear the frame batch by batch. When the unlabeled pool
    empties the batch is ``converged``: everything outside the reference set is
    labeled, and another run would re-grade the reference and publish nothing.

    The application frame cuts its batches by the same rule against the
    application reference block, with ``stratum`` set to
    :func:`application_stratum_key` and its own ``seed``.

    ``reference_only`` keeps clause 1 and drops clause 2: the batch is the
    in-frame reference members alone, with no fill. That is a **replicate**
    batch (``docs/qp-topic.md``): it measures the labeler against the reference
    and publishes nothing, so repeat replicates read identical inputs and their
    spread is the labeler's run-to-run variation. The pool and strata are still
    counted, so the arithmetic printed beside a replicate names the frame it was
    cut from.

    ``newest_first`` changes clause 2's allocation and nothing else: the fill
    goes to the newest Term's unlabeled rows until that Term is exhausted, then
    the next Term back, split across a Term's own strata in proportion. The
    docket-only petition frame cuts its batches this way, because its labels
    serve a weekly reader of the current Term and its back Terms are several
    batches deep. A batch cut this way is not a sample of the frame's Term mix,
    and says so in its strata; agreement is unaffected, since it is measured on
    the reference rows every batch carries whole.
    """
    # Resolved here rather than as a default argument, which would bind the
    # module value once at import and ignore any later reading of it.
    budget = LABEL_ROW_CEILING if ceiling is None else ceiling
    members = {entry.case_id for entry in reference.entries}
    published = set(labeled)
    numbers = dict(frame)
    if len(numbers) != len(frame):
        # `dict` would keep the last docket number and report a frame one row
        # short, so a duplicated case would silently shrink the population every
        # later count is taken against. `read_texts` refuses the same thing.
        seen = Counter(case_id for case_id, _ in frame)
        raise QpTopicError(
            "duplicate case_id in the frame: "
            + ", ".join(sorted(case_id for case_id, count in seen.items() if count > 1))
        )
    in_reference = sorted(case_id for case_id in numbers if case_id in members)
    if len(in_reference) > budget:
        raise QpTopicError(
            f"{len(in_reference)} reference case(s) are in the frame, over the {budget}-row "
            "labeling ceiling — every batch carries the whole reference set, so no batch can "
            "be both measurable and inside the budget. Raising the ceiling means raising the "
            "labeling step's cap; narrowing the reference set means re-deriving the gate"
        )
    pool = [case_id for case_id in numbers if case_id not in members and case_id not in published]
    buckets: dict[str, list[str]] = {}
    for case_id in pool:
        buckets.setdefault(stratum(numbers[case_id]), []).append(case_id)
    for rows in buckets.values():
        rows.sort(key=lambda case_id: _batch_order_key(case_id, seed))
    sizes = {key: len(rows) for key, rows in buckets.items()}
    quota = 0 if reference_only else budget - len(in_reference)
    allocation = _apportion_newest_first(sizes, quota) if newest_first else _apportion(sizes, quota)
    drawn = [case_id for key in sorted(buckets) for case_id in buckets[key][: allocation[key]]]
    return QpTopicBatch(
        case_ids=tuple(sorted([*in_reference, *drawn])),
        frame=len(numbers),
        labeled=sum(1 for case_id in numbers if case_id in published),
        reference_rows=len(in_reference),
        reference_total=len(reference.entries),
        pool=len(pool),
        fill=len(drawn),
        remaining=len(pool) - len(drawn),
        strata=tuple(
            QpTopicStratum(key=key, pool=len(buckets[key]), selected=allocation[key])
            for key in sorted(buckets)
        ),
        converged=not pool,
    )


def batch_metadata(
    batch: QpTopicBatch, *, ceiling: int | None = None, seed: str = BATCH_ORDER_SEED
) -> dict[str, object]:
    """The batch's arithmetic as JSON, for the record beside the extract.

    Deliberately **not** written into the extract itself. The extract is the
    labeler's entire evidentiary input and the contract is text-only; strata
    counts are Term and fee-class counts, and the selection rule is exactly what
    the labeling prompt forbids reasoning from. Handing the labeler the shape of
    its own draw — how many of its rows are measured, how the fee streams split —
    is the effort asymmetry the gate cannot detect. The withholding is
    shape-level, not absolute: ``docs/qp-topic.md`` states the rule and the
    reference share in prose, and the prompt sends the labeler there. What no
    channel gives it is which of *its* rows are which.

    ``reference_rows`` travels with ``reference_total`` and the coverage they
    make, because this file and the run log are where a maintainer decides
    whether to spend the dispatch, and a count without its denominator is the
    shape of claim the rest of this repository refuses.
    """
    return {
        "seed": seed,
        "ceiling": LABEL_ROW_CEILING if ceiling is None else ceiling,
        "frame": batch.frame,
        "labeled": batch.labeled,
        # `rows`, not `batch`: the ledger's `batch` is an index, and one word for
        # a size in one artifact and an index in the other invites a mis-read.
        "rows": len(batch.case_ids),
        "reference_rows": batch.reference_rows,
        "reference_total": batch.reference_total,
        "reference_covered": batch.reference_covered,
        "coverage_floor": COVERAGE_FLOOR,
        "pool": batch.pool,
        "fill": batch.fill,
        "remaining": batch.remaining,
        "converged": batch.converged,
        "strata": [
            {"stratum": row.key, "pool": row.pool, "selected": row.selected} for row in batch.strata
        ],
    }


def render_batch(
    batch: QpTopicBatch,
    *,
    seed: str = BATCH_ORDER_SEED,
    strata: str = "Term x fee class",
    newest_first: bool = False,
) -> str:
    """The batch block a labeling dispatch's extract job prints for the run log."""
    lines = [
        f"  frame:     {batch.frame} scoped row(s), {batch.labeled} already labeled",
        f"  batch:     {len(batch.case_ids)} row(s) = {batch.reference_rows} reference "
        + f"(re-graded every run, published from the hand labels) + {batch.fill} new",
        f"  measured:  {batch.reference_rows} of {batch.reference_total} reference case(s) "
        + f"({batch.reference_covered:.1%}) against a {COVERAGE_FLOOR:.0%} coverage floor",
        f"  remaining: {batch.remaining} unlabeled row(s) for later batches",
        f"  order:     seeded hash of case_id (seed {seed!r}), "
        + (f"newest Term first, by {strata}:" if newest_first else f"stratified by {strata}:"),
    ]
    lines += [f"    {row.key:16s} {row.selected} of {row.pool} unlabeled" for row in batch.strata]
    return "\n".join(lines)


def _normalize(text: str) -> str:
    """Lowercase, rejoin hyphenated line breaks, and collapse whitespace.

    The stored texts come out of petition PDFs, where a word is routinely split
    across lines (``Amend- ments``, ``regu- lated``). Rejoining those before a
    rule runs is the difference between a pattern that matches the sentence a
    reader sees and one that matches the column width the printer chose.
    """
    lowered = text.lower()
    return re.sub(r"\s+", " ", re.sub(r"(\w)-\s+(\w)", r"\1\2", lowered))


def shadow_label(text: str) -> QpTopicLabel | None:
    """The shadow rules' label for one question-presented text, or ``None``.

    A label is returned only when **exactly one** rule fires. Two rules firing
    means the text names two subjects' statutes, which is precisely the case the
    keyword rules cannot arbitrate — the vocabulary picks a primary by what the
    question asks, and a rule cannot see that — so the shadow check declines
    instead of guessing. No rule firing is the ordinary case: twelve of the
    sixteen labels have no rule at all.
    """
    normalized = _normalize(text)
    fired = [label for label, pattern in _SHADOW_RULES if pattern.search(normalized)]
    return fired[0] if len(fired) == 1 else None


def measure_agreement(labels: Mapping[str, str], reference: _Reference) -> QpTopicAgreement:
    """Measure a labeler's primaries against the hand reference set.

    ``labels`` maps ``case_id`` to the labeler's primary. Only reference entries
    the labeler covered are compared; the rest are counted in ``uncovered``
    rather than scored as disagreements, so a partial run reports what it
    measured instead of being punished for what it did not read. What comes back
    is agreement with a single hand rater, not accuracy — see
    :class:`~fedcourtsai.schemas.QpTopicAgreement`.

    The gate therefore takes **two** conditions, because forgiving what was not
    covered would otherwise pay for skipping it: the rate must reach
    :data:`AGREEMENT_GATE`, *and* the compared entries must reach
    :data:`COVERAGE_FLOOR` of the reference set.
    """
    compared = [entry for entry in reference.entries if entry.case_id in labels]
    overall_n = len(compared)
    overall_agree = sum(1 for entry in compared if labels[entry.case_id] == entry.label)
    overall_rate = overall_agree / overall_n if overall_n else None

    per_label: list[QpTopicLabelAgreement] = []
    for label in QP_TOPIC_LABELS:
        rows = [entry for entry in compared if entry.label == label]
        if not rows:
            continue
        agree = sum(1 for entry in rows if labels[entry.case_id] == label)
        per_label.append(
            QpTopicLabelAgreement(
                label=label,
                agree=agree,
                n=len(rows),
                rate=agree / len(rows) if len(rows) >= SUPPORT_FLOOR else None,
            )
        )

    triangle: list[QpTopicTriangleRow] = []
    for row_label in TRIANGLE:
        rows = [entry for entry in compared if entry.label == row_label]
        counts = [
            sum(1 for entry in rows if labels[entry.case_id] == column) for column in TRIANGLE
        ]
        triangle.append(
            QpTopicTriangleRow(
                reference=row_label,
                counts=counts,
                other=len(rows) - sum(counts),
                n=len(rows),
            )
        )

    # What a constant labeler scores on the same entries: the largest reference
    # class's share. The rate alone is unreadable — only the distance from here
    # is skill, and on a sixteen-label vocabulary that distance is most of it.
    class_counts = Counter(entry.label for entry in compared)
    floor = max(class_counts.values()) / overall_n if overall_n else None

    covered = overall_n / len(reference.entries) if reference.entries else 0.0
    return QpTopicAgreement(
        floor=floor,
        overall_agree=overall_agree,
        overall_n=overall_n,
        overall_rate=overall_rate,
        uncovered=len(reference.entries) - overall_n,
        per_label=per_label,
        triangle=triangle,
        gate_passed=(
            overall_rate is not None
            and overall_rate >= AGREEMENT_GATE
            and covered >= COVERAGE_FLOOR
        ),
    )


def _read_lines[Line: QpTopicLabelEntry](path: Path, model: type[Line]) -> list[Line]:
    """Read the labeler's JSONL intermediate, one entry per line.

    ``model`` is the line shape: the topic line, or on the application frame
    :class:`~fedcourtsai.schemas.QpTopicApplicationLabelEntry`, which also
    carries the policy area (:func:`read_label_lines`,
    :func:`read_application_label_lines`).

    Every line validates against the vocabulary before anything is measured: an
    unknown label is a labeler that has drifted from ``docs/qp-topic.md``, and
    silently dropping the line would move the measurement instead of failing it.
    The offending line is quoted back with its number, because the labeler that
    has to fix it reads a run log, not a traceback.
    """
    entries: list[Line] = []
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            entries.append(model.model_validate(json.loads(line)))
        except (ValueError, TypeError) as exc:
            # Echo the head of the line only: a labeler that pasted petition
            # text into it would otherwise republish that text into a run log.
            raise QpTopicError(
                f"{path}:{number}: unusable label line: {line.strip()[:160]} ({exc})"
            ) from exc
    if not entries:
        raise QpTopicError(f"{path}: no label lines")
    return entries


def read_label_lines(path: Path) -> list[QpTopicLabelEntry]:
    """Read a topic labeler's JSONL, by :func:`_read_lines`'s rules."""
    return _read_lines(path, QpTopicLabelEntry)


def read_application_label_lines(path: Path) -> list[QpTopicApplicationLabelEntry]:
    """Read an application labeler's JSONL, policy area included."""
    return _read_lines(path, QpTopicApplicationLabelEntry)


class QpText(NamedTuple):
    """One ``qp-corpus`` row: the docket number it was extracted under, and the text."""

    docket_number: str
    text: str


def read_texts(path: Path) -> dict[str, QpText]:
    """Read the ``qp-corpus`` extract into ``case_id`` -> row.

    The docket number is kept, not discarded: it is the second half of the key
    pair, and checking the labeler copied it back unchanged is the only thing
    standing between a mistyped row and a label attached to the wrong case.
    """
    payload = json.loads(path.read_text())
    if not isinstance(payload, list):
        raise QpTopicError(f"{path}: expected a JSON list of qp-corpus rows")
    texts: dict[str, QpText] = {}
    for row in payload:
        if not isinstance(row, dict) or not {"case_id", "docket_number", "text"} <= set(row):
            raise QpTopicError(f"{path}: row is not a qp-corpus row: {sorted(row)!r}")
        case_id = str(row["case_id"])
        if case_id in texts:
            raise QpTopicError(f"{path}: duplicate case_id {case_id}")
        texts[case_id] = QpText(str(row["docket_number"]), str(row["text"]))
    return texts


def read_input_kinds(path: Path) -> dict[str, InputKind]:
    """Read each application extract row's ``input_kind``, keyed by ``case_id``.

    The application labels artifact stamps every row with the shape its label
    was read from, and the extract is where that shape is recorded.
    """
    payload = json.loads(path.read_text())
    if not isinstance(payload, list):
        raise QpTopicError(f"{path}: expected a JSON list of qp-corpus rows")
    kinds: dict[str, InputKind] = {}
    for row in payload:
        kind = row.get("input_kind") if isinstance(row, dict) else None
        if kind in get_args(InputKind):
            kinds[str(row["case_id"])] = cast(InputKind, kind)
            continue
        raise QpTopicError(f"{path}: row is not an application extract row (input_kind {kind!r})")
    return kinds


def _check_reference_join(entries: Sequence[QpTopicLabelEntry], reference: _Reference) -> None:
    """Fail loudly when a labeled case and a reference entry half-match.

    The two sets are joined on ``case_id`` *and* ``docket_number``. A pair that
    agrees on one key and disagrees on the other is a mis-join, not a
    disagreement: it would silently measure one case's label against another
    case's text. Measuring is not worth doing until it is resolved by hand.

    Docket numbers compare with the Court's ``*** CAPITAL CASE ***`` marking
    removed (:func:`~fedcourtsai.corpus.strip_docket_annotation`). The marking
    is a flag on the case, not part of its number: the extract carries the
    stored, unmarked spelling, while a hand reference row may keep the marked
    one it was recorded from, and the two name the same docket.
    """
    by_case = {entry.case_id: entry for entry in reference.entries}
    by_docket = {strip_docket_annotation(entry.docket_number): entry for entry in reference.entries}
    if len(by_docket) != len(reference.entries):
        # Two reference entries naming one docket (marked and unmarked, say)
        # would leave one of them without a mirror-image check below.
        raise QpTopicError("reference set names one docket number on two entries")
    for entry in entries:
        docket = strip_docket_annotation(entry.docket_number)
        reference_entry = by_case.get(entry.case_id)
        if reference_entry is not None and (
            strip_docket_annotation(reference_entry.docket_number) != docket
        ):
            raise QpTopicError(
                f"reference join mismatch: {entry.case_id} is docket "
                f"{reference_entry.docket_number} in the reference set, "
                f"{entry.docket_number} in the labels"
            )
        reference_entry = by_docket.get(docket)
        if reference_entry is not None and reference_entry.case_id != entry.case_id:
            raise QpTopicError(
                f"reference join mismatch: docket {entry.docket_number} is "
                f"{reference_entry.case_id} in the reference set, {entry.case_id} in the labels"
            )


def check_extract_join(entries: Sequence[QpTopicLabelEntry], texts: Mapping[str, QpText]) -> None:
    """Fail unless the labels and the extract are the same cases, keyed the same way.

    The extract is the labeler's entire entitled input, so exact coverage is the
    contract — the prompt asks for one line per text. Enforcing it closes three
    holes at once: a labeled case that is in no extract row carries an unverified
    key pair into the artifact; a partial run turns the printed ``n`` into a
    membership probe on the reference set, whose membership encodes cert
    outcomes; and a truncated run measures a prefix of ``case_id`` order, which
    is not a random sample of the frame.

    The docket comparison here is byte-exact, unlike the reference join's: both
    sides are the same machine-produced extract row, one copied back by the
    labeler, so this is a copy-back fidelity check rather than a join across
    two sources, and the prompt's "copied, never reconstructed" rests on it.
    """
    labeled = {entry.case_id for entry in entries}
    missing = sorted(labeled - set(texts))
    unlabeled = sorted(set(texts) - labeled)
    if missing or unlabeled:
        raise QpTopicError(
            f"labels and texts are not the same case set: {len(missing)} labeled case(s) "
            f"absent from the extract (e.g. {missing[:3]}), {len(unlabeled)} extract row(s) "
            f"left unlabeled (e.g. {unlabeled[:3]}) — label every row of the extract, once"
        )
    for entry in entries:
        extracted = texts[entry.case_id].docket_number
        if extracted != entry.docket_number:
            raise QpTopicError(
                f"extract join mismatch: {entry.case_id} is docket {extracted} in the "
                f"extract, {entry.docket_number} in the labels"
            )


def build_labels(
    *,
    entries: Sequence[QpTopicLabelEntry],
    texts: Mapping[str, QpText],
    reference: QpTopicReference,
    labeler: str,
    prior: QpTopicLabels | None = None,
    frame_rows: int | None = None,
) -> QpTopicLabels:
    """Assemble the labels artifact: this batch's measurement over the accumulated union.

    ``entries`` is one batch's labeler output and ``texts`` that batch's extract;
    ``prior`` is the committed artifact the batch accrues onto, or ``None`` for
    the first batch. Pure: every input is already in memory, so the same inputs
    reproduce the artifact byte for byte. The gate is *measured* here and
    enforced by the caller — the artifact records ``gate_passed`` either way, and
    it is the writer that refuses to put a failing run on disk.

    ``frame_rows`` is the QP-bearing frame this batch was cut from, counted by the
    extract that cut it and handed here as a **value**. It is the one number that
    turns the docket pack's labeled share of the frame from a bound into a
    measurement, and it travels this way rather than through the extract's
    ``.batch.json`` sidecar for the reason :func:`batch_metadata` gives: the
    sidecar carries the shape of the draw, and the labeling job never sees it. A
    single integer carries no such shape, and it reaches this function after the
    labeler has finished either way. ``None`` where the caller has no count: a
    batch whose ledger entry records none, and the integration scenario's canned
    legs, which cut no frame to count.

    Two publication rules, and they are the point of the design rather than
    bookkeeping:

    **A reference member publishes the reference's hand label, never the
    labeler's.** The labeler's call on those rows is measurement input: it is
    scored into the agreement rate above and then discarded. So a labeler that
    flips a reference case moves that run's measured rate — the only thing it
    should move — and can neither block the run (the gate reads the rate, and one
    row moves it by a fraction of a point on a set this size) nor change a
    published row.

    **Every other row is published once.** The batch a dispatch is handed already
    excludes what the artifact publishes (:func:`derive_label_batch`), so a
    second labeling of the same row is a derivation bug rather than a
    disagreement to arbitrate, and it stops the run. Deliberate relabeling — a
    vocabulary version bump, or an extraction repair that changes the text a
    label was assigned from — supersedes by rewriting the artifact under its own
    reviewed diff, not by a labeler quietly disagreeing with an earlier one.
    """
    accrued = _accrue(
        entries=entries,
        texts=texts,
        reference=reference,
        labeler=labeler,
        prior_entries=prior.entries if prior is not None else (),
        prior_batches=prior.batches if prior is not None else (),
        frame_rows=frame_rows,
        publish=lambda row: QpTopicPublishedEntry(**row),
    )
    return QpTopicLabels(
        labeler=labeler,
        cases=len(accrued.entries),
        agreement=accrued.agreement,
        shadow=accrued.shadow,
        batches=accrued.batches,
        entries=accrued.entries,
    )


def build_application_labels(
    *,
    entries: Sequence[QpTopicLabelEntry],
    texts: Mapping[str, QpText],
    input_kinds: Mapping[str, InputKind],
    reference: QpTopicApplicationReference,
    labeler: str,
    prior: QpTopicApplicationLabels | None = None,
    frame_rows: int | None = None,
) -> QpTopicApplicationLabels:
    """Assemble the application labels artifact, by :func:`build_labels`'s rules.

    The same two publication rules, measured against the application reference
    block. Each published row is stamped with the shape its label was read from:
    a labeler row with the ``input_kind`` of this batch's extract row, and a
    reference row with the block's own ``input_kind``, since the adjudicated
    label is what that row publishes and the block records what it was read
    from. So a reference row's stamp moves only with a reviewed edit of the
    block, never with the corpus. ``texts`` carries each row's stored
    application text, empty on a ``docket-only`` row, so the shadow rules fire on
    the application's own words or not at all.
    """
    missing = sorted(set(texts) - set(input_kinds))
    if missing:
        raise QpTopicError(f"extract rows carry no input_kind: {missing[:3]}")
    block = {entry.case_id: entry.input_kind for entry in reference.entries}
    standing = {entry.case_id: entry for entry in prior.entries} if prior is not None else {}

    def publish(row: dict[str, object]) -> QpTopicApplicationPublishedEntry:
        case_id = str(row["case_id"])
        kind = block[case_id] if row["source"] == "reference" else input_kinds[case_id]
        # A row's policy area is accrued apart from its topic label
        # (:mod:`.application_policy`), so a topic row rebuilt here keeps the
        # area it already carries.
        held = standing.get(case_id)
        policy = (
            {
                "policy_area": held.policy_area,
                "policy_source": held.policy_source,
                "policy_batch": held.policy_batch,
            }
            if held is not None
            else {}
        )
        return QpTopicApplicationPublishedEntry(**row, input_kind=kind, **policy)

    accrued = _accrue(
        entries=entries,
        texts=texts,
        reference=reference,
        labeler=labeler,
        prior_entries=prior.entries if prior is not None else (),
        prior_batches=prior.batches if prior is not None else (),
        frame_rows=frame_rows,
        publish=publish,
    )
    rows: list[QpTopicApplicationPublishedEntry] = []
    for entry in accrued.entries:
        if not isinstance(entry, QpTopicApplicationPublishedEntry):
            raise QpTopicError(f"{entry.case_id} is not an application row")
        rows.append(entry)
    return QpTopicApplicationLabels(
        labeler=labeler,
        cases=len(rows),
        agreement=accrued.agreement,
        shadow=accrued.shadow,
        policy_agreement=prior.policy_agreement if prior is not None else None,
        batches=accrued.batches,
        entries=rows,
    )


def build_petition_docket_labels(
    *,
    entries: Sequence[QpTopicLabelEntry],
    texts: Mapping[str, QpText],
    reference: QpTopicPetitionDocketReference,
    labeler: str,
    prior: QpTopicPetitionDocketLabels | None = None,
    frame_rows: int | None = None,
) -> QpTopicPetitionDocketLabels:
    """Assemble the docket-only petition labels artifact, by :func:`build_labels`'s rules.

    The same two publication rules, measured against the docket-only petition
    reference block. Every row of this frame is ``docket-only``, so the stamp is
    the row type's own and ``texts`` carries each row's empty text: the shadow
    rules read a petition's questions and have nothing to fire on here.
    """
    accrued = _accrue(
        entries=entries,
        texts=texts,
        reference=reference,
        labeler=labeler,
        prior_entries=prior.entries if prior is not None else (),
        prior_batches=prior.batches if prior is not None else (),
        frame_rows=frame_rows,
        publish=lambda row: QpTopicPetitionDocketPublishedEntry(**row),
    )
    rows: list[QpTopicPetitionDocketPublishedEntry] = []
    for entry in accrued.entries:
        if not isinstance(entry, QpTopicPetitionDocketPublishedEntry):
            raise QpTopicError(f"{entry.case_id} is not a docket-only petition row")
        rows.append(entry)
    return QpTopicPetitionDocketLabels(
        labeler=labeler,
        cases=len(rows),
        agreement=accrued.agreement,
        shadow=accrued.shadow,
        batches=accrued.batches,
        entries=rows,
    )


@dataclass(frozen=True)
class _Accrued:
    """One batch measured and accrued onto its artifact's standing rows."""

    agreement: QpTopicAgreement
    shadow: QpTopicShadow
    batches: list[QpTopicBatchEntry]
    entries: list[QpTopicPublishedEntry]


def _accrue(
    *,
    entries: Sequence[QpTopicLabelEntry],
    texts: Mapping[str, QpText],
    reference: _Reference,
    labeler: str,
    prior_entries: Sequence[QpTopicPublishedEntry],
    prior_batches: Sequence[QpTopicBatchEntry],
    frame_rows: int | None,
    publish: Callable[[dict[str, object]], QpTopicPublishedEntry],
) -> _Accrued:
    """The measurement and accrual every labels artifact shares (see :func:`build_labels`).

    ``publish`` builds a published row from its fields, so each artifact stamps
    its own row type.
    """
    if frame_rows is not None and frame_rows < len(entries):
        # The batch is a subset of the frame it was cut from, so this is not a
        # thin frame but a count taken against some other scope or blob — and a
        # share computed from it would read as a measurement.
        raise QpTopicError(
            f"frame of {frame_rows} row(s) is under the {len(entries)} row(s) this batch "
            "labeled; the batch is drawn from the frame, so the count is not this frame's"
        )
    seen = Counter(entry.case_id for entry in entries)
    duplicates = sorted(case_id for case_id, count in seen.items() if count > 1)
    if duplicates:
        raise QpTopicError(f"duplicate case_id in the labels: {', '.join(duplicates)}")
    _check_reference_join(entries, reference)
    check_extract_join(entries, texts)

    fired = 0
    disagreements = 0
    for entry in entries:
        rule_label = shadow_label(texts[entry.case_id].text)
        if rule_label is None:
            continue
        fired += 1
        disagreements += rule_label != entry.label

    agreement = measure_agreement({e.case_id: e.label for e in entries}, reference)
    hand = {entry.case_id: entry for entry in reference.entries}
    carried = list(prior_entries)
    batch = max((row.batch for row in prior_batches), default=0) + 1

    published = {entry.case_id: entry for entry in carried}
    for entry in entries:
        standing = published.get(entry.case_id)
        adjudicated = hand.get(entry.case_id)
        if adjudicated is None:
            if standing is not None:
                raise QpTopicError(
                    f"{entry.case_id} already carries a published label from batch "
                    f"{standing.batch}: a non-reference row is labeled once, and the batch "
                    "this extract was derived from should have excluded it"
                )
            published[entry.case_id] = publish(
                {**entry.model_dump(), "source": "labeler", "batch": batch}
            )
        else:
            # The facets go with the label they belong to: the reference set
            # holds primaries only, so a reference row carries no secondary and
            # no vehicle flag rather than the labeler's, which nothing measured.
            # The docket number is the extract's spelling, not the reference
            # set's: the artifact stays keyed to the stored docket, which may
            # lack a capital-case marking the hand set was recorded with.
            published[entry.case_id] = publish(
                {
                    "case_id": entry.case_id,
                    "docket_number": entry.docket_number,
                    "label": adjudicated.label,
                    "source": "reference",
                    "batch": standing.batch if standing is not None else batch,
                }
            )

    superseded = 0
    for standing in carried:
        current = published[standing.case_id]
        if current == standing:
            continue
        if current.source != "reference":
            raise QpTopicError(
                f"{standing.case_id} would change from {standing.label} to {current.label} "
                "without a reference label behind it — published rows are immutable outside "
                "the reference set"
            )
        superseded += 1

    fresh = [row for row in published.values() if row.batch == batch]
    ledger = list(prior_batches)
    ledger.append(
        QpTopicBatchEntry(
            batch=batch,
            labeler=labeler,
            published=len(fresh),
            # Split out, because on the first batch every reference row is also
            # newly published and `published` would otherwise credit the labeler
            # with the hand set's rows.
            labeler_rows=sum(1 for row in fresh if row.source == "labeler"),
            measured=len(entries),
            agree=agreement.overall_agree,
            n=agreement.overall_n,
            floor=agreement.floor,
            fired=fired,
            disagreements=disagreements,
            superseded=superseded,
            frame_rows=frame_rows,
        )
    )
    return _Accrued(
        agreement=agreement,
        shadow=QpTopicShadow(texts=len(entries), fired=fired, disagreements=disagreements),
        batches=ledger,
        entries=sorted(published.values(), key=lambda row: row.case_id),
    )


def measure_replicate(
    *,
    entries: Sequence[QpTopicLabelEntry],
    texts: Mapping[str, QpText],
    reference: QpTopicReference | QpTopicApplicationReference,
    reference_sha256: str,
    prompt_sha256: str,
) -> tuple[QpTopicAgreement, QpTopicReplicate]:
    """Measure one reference-only replicate, without accruing anything.

    A replicate's extract is the frame's reference rows alone
    (``qp-corpus --reference-only``), so the joins :func:`build_labels` makes
    are made here too — duplicates, the two-key reference join, and the exact
    extract join — and one more: every extract row is a reference row, since a
    replicate that labeled anything else was handed a labeling batch. What comes
    back is the pooled agreement (the gate figures, which the run record carries
    and nothing enforces) and the item-level record
    :class:`~fedcourtsai.schemas.QpTopicReplicate` holds: which reference rows
    this run matched, how many it called ``unclassifiable``, and the per-kind
    split on the application block. No labels artifact is built, so a replicate
    cannot publish whatever it measures.
    """
    seen = Counter(entry.case_id for entry in entries)
    duplicates = sorted(case_id for case_id, count in seen.items() if count > 1)
    if duplicates:
        raise QpTopicError(f"duplicate case_id in the labels: {', '.join(duplicates)}")
    members = {entry.case_id for entry in reference.entries}
    strays = sorted(set(texts) - members)
    if strays:
        raise QpTopicError(
            f"a replicate extract holds reference rows alone; {len(strays)} row(s) are not in "
            f"the reference (e.g. {strays[:3]}) — this is a labeling batch, not a replicate"
        )
    _check_reference_join(entries, reference)
    check_extract_join(entries, texts)
    labels = {entry.case_id: entry.label for entry in entries}
    agreement = measure_agreement(labels, reference)
    hand: Sequence[_ReferenceEntry] = reference.entries
    ordered = sorted(hand, key=lambda entry: entry.case_id)
    matches = "".join(
        "-" if entry.case_id not in labels else "1" if labels[entry.case_id] == entry.label else "0"
        for entry in ordered
    )
    per_kind: list[QpTopicKindAgreement] = []
    if isinstance(reference, QpTopicApplicationReference):
        for kind in get_args(InputKind):
            rows = [
                entry
                for entry in reference.entries
                if entry.input_kind == kind and entry.case_id in labels
            ]
            per_kind.append(
                QpTopicKindAgreement(
                    input_kind=kind,
                    agree=sum(1 for entry in rows if labels[entry.case_id] == entry.label),
                    n=len(rows),
                )
            )
    replicate = QpTopicReplicate(
        reference_sha256=reference_sha256,
        prompt_sha256=prompt_sha256,
        reference_entries=len(ordered),
        matches=matches,
        unclassifiable=sum(1 for entry in ordered if labels.get(entry.case_id) == "unclassifiable"),
        per_input_kind=per_kind,
    )
    return agreement, replicate


def render_input_kind_split(
    labels: Mapping[str, str], reference: QpTopicApplicationReference
) -> str:
    """The application measurement split by ``input_kind``, beside the pooled block.

    The block over-weights ``application-text`` rows against the frame, so the
    pooled rate is neither a per-kind figure nor a frame estimate, and a weak
    reading on one kind can hide under a strong one on the other. Each kind is
    printed with its own ``n`` and the rate a constant labeler scores on it. The
    gate stays pooled: the ``application-text`` block is too small to carry a
    floor of its own.
    """
    lines = ["  by input_kind (agreement with the application reference block):"]
    for kind in get_args(InputKind):
        subset = [entry for entry in reference.entries if entry.input_kind == kind]
        part = measure_agreement(
            labels, QpTopicApplicationReference(cases=len(subset), entries=subset)
        )
        rate = "n/a" if part.overall_rate is None else f"{part.overall_rate:.1%}"
        floor = "n/a" if part.floor is None else f"{part.floor:.1%}"
        lines.append(
            f"    {kind:17s} {part.overall_agree}/{part.overall_n} ({rate}), floor {floor}"
        )
    return "\n".join(lines)


def render_agreement(
    agreement: QpTopicAgreement, *, against: str = "the v0 reference rater"
) -> str:
    """Render the measured agreement block a labeler run reports.

    The rate is always printed beside its ``n`` and never alone: an agreement
    number without its denominator is the shape of claim ``docs/qp-topic.md``
    exists to prevent.
    """
    rate = "n/a" if agreement.overall_rate is None else f"{agreement.overall_rate:.1%}"
    floor = "n/a" if agreement.floor is None else f"{agreement.floor:.1%}"
    lines = [
        f"  overall:   {agreement.overall_agree}/{agreement.overall_n} ({rate}) "
        f"vs {against} — agreement, not accuracy",
        f"  floor:     {floor} — what a constant labeler scores on the same entries",
        f"  uncovered: {agreement.uncovered} reference entr(ies) the labeler did not cover",
    ]
    for row in agreement.per_label:
        measured = "unmeasured in v0" if row.rate is None else f"{row.rate:.1%}"
        lines.append(f"    {row.label:38s} {row.agree}/{row.n} ({measured})")
    lines.append("  triangle (rows = reference, cols = " + ", ".join(TRIANGLE) + "):")
    for triangle_row in agreement.triangle:
        cells = " ".join(f"{count:3d}" for count in triangle_row.counts)
        lines.append(
            f"    {triangle_row.reference:24s} {cells}  other={triangle_row.other} "
            f"n={triangle_row.n}"
        )
    return "\n".join(lines)
