"""Petitions that raise the same question: a no-spend match on the stored QP text.

A cert cell sees a companion only where the docket links it as ``Vide``
(:mod:`.vide_links`). A petition that raises the same question without a link
is invisible to it, though it carries the hold and split signals a cert
forecast wants: a granted petition on the same question predicts a hold and a
GVR, and several pending petitions on it suggest a split worth resolving.

The QP topic labels (``docs/qp-topic.md``) are too broad to find those: one
topic spans well over a thousand petitions, and a petition docketed after the
labeling frame carries no label at all. The stored questions-presented text is
there from docketing, so this module matches on it directly.

**The match** is a TF-IDF cosine over the questions-presented texts: lowercased
words, with a short list of function words and the legal boilerplate every
question shares ("whether", "court", "petitioner") dropped, and the word pairs
adjacent once those are gone; any term found in more than :data:`MAX_DF_SHARE` of the texts
ignored, since a term that common carries no question. Weights are
``(1 + log tf) * idf`` with a smoothed ``idf``, L2-normalized, so a score is a
cosine in [0, 1]. Nothing is learned and nothing is stored: the index is
rebuilt from the texts on every read.

**The cut.** :func:`same_question_petitions` lists, for one petition and a
cutoff date, the other petitions docketed strictly before the cutoff whose
score is at least the threshold, each with its status as of the cutoff
(pending until its resolution date, its disposition once that date falls
before the cutoff). The cutoff is exclusive, the date rule every cell's
snapshot, documents and companions are cut by
(:func:`fedcourtsai.provision.moment_cutoff`), so a petition resolved on the
cutoff day itself reads as pending, and the list never carries an outcome the
cell's moment could not have seen. The index a list is read from weighs a term
by the texts docketed before the first day of the cutoff's month
(:meth:`QuestionFrame.index`), so a score does not move with anything filed
on or after the cutoff; the texts docketed between the month's first day and
the cutoff are listed but do not weigh. Counts and identifiers only: the
entries carry no filing text.

**How well it matches.** :func:`vide_agreement` measures the match against the
docket's own ``Vide`` links, which are a weak yardstick both ways: the Court
links petitions it considers together whether or not they raise one question,
and most same-question petitions carry no link. The default threshold of 0.5 is
chosen from an informal, unblinded single-grader reading of best-match pairs,
not from a precision estimate.

**What a cell reads.** :func:`cell_lists` builds one :class:`SameQuestionList`
per cert-stage cell of a round from one read of the frame, which is what the
predict plan job runs (``fedcourts same-question-lists``); provisioning stages a
cell's own list as ``record/same-question.json`` for a forward cell, behind the
harness boundary ``cert-same-question-list``
(:data:`fedcourtsai.provision.SAME_QUESTION_WITHHELD` holds it back when set).

**Decided cases on similar questions.** A merits cell wants a different list
from the same index: not the petitions waiting on its question, but the cases
the Court has decided whose question reads most like its own, each with what
the Court did to the judgment below. :func:`similar_decided_cases` ranks the
indexed cases the Court decided before the cutoff, after argument or with an
opinion (:data:`SIMILAR_METHODS`: an ordinary GVR says nothing about the
question it was held for), and keeps the best :data:`SIMILAR_LIMIT` that reach
:data:`SIMILAR_FLOOR`. The pool is the decided cases the index holds: those in
the labeling frame with a stored questions presented, which leaves out most
cases decided before the Court's docket carried the text. Each docket is its
own entry, so the members of a consolidated decision can take more than one
place on a list.

The floor is far below the same-question threshold because the two lists ask
different things. A petition raising the *same* question shares most of its
weighted terms with the listing one; a decided case on the same statute or
doctrine shares a few, and scores a fraction of what a companion petition
does. The floor is chosen from an informal, unblinded single-grader reading of
each pending merits case's best match: at the floor or above about half the
best matches were on the same doctrine or statute and nearly all the rest on a
neighbouring question in the same area of law, and below it about half were
unrelated. That reading is not a precision estimate, and it read best matches
only. The limit is a cap with no reading behind it: at the floor few cases
have more than three. A case scoring :data:`DEFAULT_THRESHOLD` or above is
left off: at that score it raises the cell's own question, so it is a
companion, and a companion decided on a docket of its own while the cell's row
still reads pending would hand the cell its own outcome. :func:`similar_census`
(``fedcourts similar-questions --census``) counts what each cut lists on the
corpus as it stands.

:func:`similar_cell_lists` builds one :class:`SimilarQuestionList` per
merits-stage cell; provisioning stages it as ``record/similar-questions.json``
for a forward cell unless :data:`fedcourtsai.provision.SIMILAR_QUESTION_WITHHELD`
is set. The predict prompt names the file, and the ``similar-question-list``
harness boundary dates the cells that read it. :func:`round_lists` builds a
round's lists of both kinds over one index per month.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import pairwise
from typing import Final

from pydantic import BaseModel, ConfigDict, Field

from .. import corpus
from ..schemas import (
    MeritsDecisionMethod,
    SameQuestionEntry,
    SameQuestionList,
    SameQuestionLists,
    SimilarQuestionEntry,
    SimilarQuestionList,
)
from .documents import questions_presented_extract
from .prefetch import prefetch_by_case
from .vide_links import vide_docket_numbers

#: A term in more than this share of the texts is ignored.
MAX_DF_SHARE: Final = 0.2

#: The default score a match must reach to be listed.
DEFAULT_THRESHOLD: Final = 0.5

#: The default number of matches listed for one petition.
DEFAULT_LIMIT: Final = 10

#: The least score a decided case must reach to be listed as a similar question.
SIMILAR_FLOOR: Final = 0.05

#: The most decided cases listed for one merits case.
SIMILAR_LIMIT: Final = 3

#: How a decided case must have been decided to be listed: after argument, or
#: with an opinion. A summary order (the ordinary GVR) and an unclassified
#: decision are left out.
SIMILAR_METHODS: Final = frozenset(
    [
        MeritsDecisionMethod.argued_signed.value,
        MeritsDecisionMethod.argued_per_curiam.value,
        MeritsDecisionMethod.summary_opinion.value,
        MeritsDecisionMethod.dig.value,
    ]
)

_WORD_RE = re.compile(r"[a-z0-9§]+(?:[.'][a-z0-9]+)*")

# Function words, and the words nearly every question presented carries, which
# say nothing about which question it is.
_STOPWORDS: Final = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "been",
        "but",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "for",
        "from",
        "had",
        "has",
        "have",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "may",
        "might",
        "must",
        "no",
        "not",
        "of",
        "on",
        "or",
        "other",
        "such",
        "than",
        "that",
        "the",
        "their",
        "then",
        "there",
        "these",
        "this",
        "those",
        "to",
        "under",
        "upon",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "whom",
        "whether",
        "will",
        "with",
        "would",
        "also",
        "any",
        "all",
        "only",
        "same",
        "so",
        "whose",
        "court",
        "courts",
        "circuit",
        "petitioner",
        "petitioners",
        "respondent",
        "respondents",
        "case",
        "cases",
        "question",
        "questions",
        "presented",
        "below",
        "held",
        "holding",
        "decision",
    ]
)


def terms(text: str) -> list[str]:
    """The words of ``text`` the match counts, and each pair adjacent once the rest are gone."""
    words = [w for w in _WORD_RE.findall(text.lower()) if len(w) > 1 and w not in _STOPWORDS]
    return words + [f"{a} {b}" for a, b in pairwise(words)]


@dataclass(frozen=True)
class Petition:
    """One petition the index holds: its identifiers, timing, and QP text."""

    case_id: str
    docket_number: str
    docketed: date | None
    resolved: date | None
    disposition: str | None
    text: str
    judgment: str | None = None
    decided: date | None = None
    method: str | None = None


def read_petitions(conn: corpus.ReadConnection) -> list[Petition]:
    """Every petition of the labeling frame with a stored questions-presented text.

    The frame is the QP labeling extract's (:func:`.documents.questions_presented_extract`):
    the live slice's modern discretionary-cert petitions. A petition's
    resolution date is its cert grant or denial, else its termination. A granted
    one carries its merits judgment, the day of it and how it was decided where
    the row holds them, which is what the similar-question list reads.
    """
    extract = questions_presented_extract(conn)
    rows = {row.case_id: row for row in corpus.iter_rows(conn, court="scotus", live_slice=True)}
    petitions = []
    for qp in extract.rows:
        row = rows.get(qp.case_id)
        if row is None:
            continue
        petitions.append(
            Petition(
                case_id=qp.case_id,
                docket_number=qp.docket_number,
                docketed=row.date_filed,
                resolved=row.date_cert_granted or row.date_cert_denied or row.date_decided,
                disposition=str(row.disposition) if row.disposition else None,
                text=qp.text,
                judgment=row.merits_judgment,
                decided=row.merits_decided,
                method=row.merits_decision_method,
            )
        )
    return petitions


def read_vide_links(
    conn: corpus.ReadConnection, case_ids: Sequence[str]
) -> dict[str, tuple[str, ...]]:
    """Each case's Vide-linked docket numbers, off its latest stored live snapshot."""
    links: dict[str, tuple[str, ...]] = {}
    with prefetch_by_case(
        sorted(case_ids),
        lambda case_id: corpus.latest_live_snapshot(conn, case_id),
        thread_name_prefix="same-question",
    ) as fetched:
        for case_id, snapshot in fetched:
            if snapshot is not None and (numbers := vide_docket_numbers(snapshot[1])):
                links[case_id] = numbers
    return links


class QuestionIndex:
    """TF-IDF vectors over a set of questions-presented texts, with an inverted index.

    ``weigh`` names the texts the term weights are counted over, all of them by
    default; a text outside it still gets a vector, weighted by the others.
    """

    def __init__(
        self,
        petitions: Sequence[Petition],
        *,
        max_df_share: float = MAX_DF_SHARE,
        counts: Mapping[str, Counter[str]] | None = None,
        weigh: Callable[[Petition], bool] | None = None,
    ):
        self.petitions: dict[str, Petition] = {p.case_id: p for p in petitions}
        counts = {
            p.case_id: counts[p.case_id] if counts is not None else Counter(terms(p.text))
            for p in petitions
        }
        df: Counter[str] = Counter()
        n = 0
        for case_id, bag in counts.items():
            if weigh is None or weigh(self.petitions[case_id]):
                df.update(bag.keys())
                n += 1
        # Below five texts a one-fifth ceiling drops every term; only a fixture is that small.
        ceiling = max_df_share * n
        idf = {t: math.log((n + 1) / (d + 1)) + 1 for t, d in df.items() if d <= ceiling}
        self.vectors: dict[str, dict[str, float]] = {}
        self.postings: dict[str, list[tuple[str, float]]] = defaultdict(list)
        for case_id, bag in counts.items():
            weights = {t: (1 + math.log(c)) * idf[t] for t, c in bag.items() if t in idf}
            norm = math.sqrt(sum(w * w for w in weights.values()))
            if not norm:
                continue
            vector = {t: w / norm for t, w in weights.items()}
            self.vectors[case_id] = vector
            for t, w in vector.items():
                self.postings[t].append((case_id, w))

    def scores(self, case_id: str) -> dict[str, float]:
        """Every other petition sharing a counted term with ``case_id``, by cosine."""
        vector = self.vectors.get(case_id)
        if vector is None:
            return {}
        out: dict[str, float] = defaultdict(float)
        for t, w in vector.items():
            for other, v in self.postings[t]:
                if other != case_id:
                    out[other] += w * v
        return dict(out)


class QuestionFrame:
    """The frame's texts, split into terms once, from which an index is built per month.

    A round's cells sit at many cutoffs, and an index over the frame takes
    seconds to build, so one index serves every cutoff in a calendar month: its
    term weights are counted over the texts docketed before the month began,
    and it holds a vector for every text docketed before the month ends, each
    weighted by those earlier texts alone. A list read from it at a cutoff in
    the month (:func:`same_question_petitions`) keeps only the texts docketed
    before the cutoff, so nothing it lists or weighs is filed on or after it.
    """

    def __init__(self, petitions: Sequence[Petition], *, max_df_share: float = MAX_DF_SHARE):
        self.petitions: dict[str, Petition] = {p.case_id: p for p in petitions}
        self.max_df_share = max_df_share
        self.counts: dict[str, Counter[str]] = {
            p.case_id: Counter(terms(p.text)) for p in petitions
        }
        self._last: tuple[date, QuestionIndex] | None = None

    def index(self, cutoff: date) -> QuestionIndex:
        """The index serving ``cutoff``: weighted as of its month's first day.

        A petition with no docketing date is left out, since it cannot be placed
        before any cutoff.
        """
        month = cutoff.replace(day=1)
        if self._last is None or self._last[0] != month:
            following = (month + timedelta(days=32)).replace(day=1)
            held = [
                p
                for p in self.petitions.values()
                if p.docketed is not None and p.docketed < following
            ]
            # Only the latest index is kept: each holds a vector per text, so a
            # round's months held at once would hold the frame many times.
            index = QuestionIndex(
                held,
                max_df_share=self.max_df_share,
                counts=self.counts,
                weigh=lambda p: p.docketed is not None and p.docketed < month,
            )
            self._last = (month, index)
        return self._last[1]


def status_on(petition: Petition, cutoff: date) -> str:
    """The petition's status as of ``cutoff``, exclusive: pending until it was resolved."""
    if petition.resolved is None or petition.resolved >= cutoff or petition.disposition is None:
        return "pending"
    return petition.disposition


def same_question_petitions(
    index: QuestionIndex,
    case_id: str,
    cutoff: date,
    *,
    threshold: float = DEFAULT_THRESHOLD,
    limit: int = DEFAULT_LIMIT,
) -> list[SameQuestionEntry]:
    """The petitions docketed before ``cutoff`` that score at least ``threshold``, best first.

    The cutoff is exclusive. A petition with no docketing date is left out,
    since it cannot be placed before the cutoff.
    """
    scored = []
    for other, score in index.scores(case_id).items():
        petition = index.petitions[other]
        if score < threshold or petition.docketed is None or petition.docketed >= cutoff:
            continue
        scored.append((score, petition))
    scored.sort(key=lambda pair: (-pair[0], pair[1].docket_number))
    return [
        SameQuestionEntry(
            docket_number=p.docket_number,
            case_id=p.case_id,
            score=round(min(score, 1.0), 4),
            docketed=p.docketed,
            status=status_on(p, cutoff),
        )
        for score, p in scored[:limit]
    ]


@dataclass(frozen=True)
class CellCutoff:
    """One cell a list is built for: its case, its event, and its exclusive cutoff."""

    case_id: str
    event_id: str
    cutoff: date


def listable(index: QuestionIndex, cell: CellCutoff) -> bool:
    """Whether the cell's own case has a text docketed before its cutoff to match on."""
    own = index.petitions.get(cell.case_id)
    return (
        own is not None
        and own.docketed is not None
        and own.docketed < cell.cutoff
        and cell.case_id in index.vectors
    )


def cell_lists(
    frame: QuestionFrame,
    cells: Iterable[CellCutoff],
    *,
    threshold: float = DEFAULT_THRESHOLD,
    limit: int = DEFAULT_LIMIT,
) -> SameQuestionLists:
    """Each cell's list, read from the index as of its own cutoff, in the order given.

    The cells are walked by cutoff, so each month's index is built once and
    dropped before the next (:meth:`QuestionFrame.index`). ``indexed`` counts
    the texts docketed before the cell's cutoff.
    """
    given = list(cells)
    out: dict[int, SameQuestionList] = {}
    for position, cell in sorted(enumerate(given), key=lambda pair: pair[1].cutoff):
        index = frame.index(cell.cutoff)
        petitions = (
            same_question_petitions(
                index, cell.case_id, cell.cutoff, threshold=threshold, limit=limit
            )
            if listable(index, cell)
            else None
        )
        out[position] = SameQuestionList(
            case_id=cell.case_id,
            event_id=cell.event_id,
            cutoff=cell.cutoff,
            threshold=threshold,
            indexed=sum(
                1
                for case_id in index.vectors
                if (docketed := index.petitions[case_id].docketed) is not None
                and docketed < cell.cutoff
            ),
            petitions=petitions,
        )
    return SameQuestionLists(lists=[out[position] for position in range(len(given))])


def decided_before(petition: Petition, cutoff: date) -> bool:
    """Whether ``petition`` is in the similar-question pool as of ``cutoff``, exclusive.

    Decided before the cutoff, after argument or with an opinion
    (:data:`SIMILAR_METHODS`), and docketed before it. A judgment with no date
    cannot be placed before any cutoff, so it is out.
    """
    return (
        petition.judgment is not None
        and petition.decided is not None
        and petition.decided < cutoff
        and petition.method in SIMILAR_METHODS
        and petition.docketed is not None
        and petition.docketed < cutoff
    )


def similar_decided_cases(
    index: QuestionIndex,
    case_id: str,
    cutoff: date,
    *,
    floor: float = SIMILAR_FLOOR,
    limit: int = SIMILAR_LIMIT,
) -> list[SimilarQuestionEntry]:
    """The cases decided before ``cutoff`` whose question scores at least ``floor``, best first.

    The cutoff is exclusive, so a case decided on the cutoff day is not listed:
    the list never carries a judgment the cell's moment could not have seen. A
    case scoring :data:`DEFAULT_THRESHOLD` or above is not listed either,
    whatever ``floor`` says: it raises the same question, which makes it a
    companion whose judgment may be the listing case's own.
    """
    scored = []
    for other, score in index.scores(case_id).items():
        p = index.petitions[other]
        if score < floor or score >= DEFAULT_THRESHOLD or not decided_before(p, cutoff):
            continue
        if p.judgment is None or p.decided is None:  # what `decided_before` admits has both
            continue
        scored.append((score, p.docket_number, p.case_id, p.judgment, p.decided))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [
        SimilarQuestionEntry(
            docket_number=number,
            case_id=other,
            score=round(min(score, 1.0), 4),
            judgment=judgment,
            decided=decided,
        )
        for score, number, other, judgment, decided in scored[:limit]
    ]


def similar_cell_lists(
    frame: QuestionFrame,
    cells: Iterable[CellCutoff],
    *,
    floor: float = SIMILAR_FLOOR,
    limit: int = SIMILAR_LIMIT,
) -> list[SimilarQuestionList]:
    """Each merits cell's similar-question list at its own cutoff, in the order given.

    Walked by cutoff as :func:`cell_lists` walks, one index per month.
    ``decided`` counts the pool as of the cell's cutoff, the cell's own case
    left out.
    """
    given = list(cells)
    out: dict[int, SimilarQuestionList] = {}
    for position, cell in sorted(enumerate(given), key=lambda pair: pair[1].cutoff):
        index = frame.index(cell.cutoff)
        pool = [
            decided
            for case_id in index.vectors
            if case_id != cell.case_id
            and decided_before(index.petitions[case_id], cell.cutoff)
            and (decided := index.petitions[case_id].decided) is not None
        ]
        out[position] = SimilarQuestionList(
            case_id=cell.case_id,
            event_id=cell.event_id,
            cutoff=cell.cutoff,
            floor=floor,
            limit=limit,
            decided=len(pool),
            earliest_decided=min(pool, default=None),
            cases=(
                similar_decided_cases(index, cell.case_id, cell.cutoff, floor=floor, limit=limit)
                if listable(index, cell)
                else None
            ),
        )
    return [out[position] for position in range(len(given))]


def round_lists(
    frame: QuestionFrame,
    cert_cells: Iterable[CellCutoff],
    merits_cells: Iterable[CellCutoff],
) -> SameQuestionLists:
    """A round's lists of both kinds, each in the order its cells were given.

    What :func:`cell_lists` and :func:`similar_cell_lists` return for the same
    cells. The two are walked one month at a time together, so a month that
    holds a cert cell's cutoff and a merits cell's builds its index once
    (:meth:`QuestionFrame.index` keeps the last month's alone).
    """
    cert = list(cert_cells)
    merits = list(merits_cells)
    lists: dict[int, SameQuestionList] = {}
    similar: dict[int, SimilarQuestionList] = {}
    months = sorted({cell.cutoff.replace(day=1) for cell in (*cert, *merits)})
    for month in months:
        cert_here = [i for i, cell in enumerate(cert) if cell.cutoff.replace(day=1) == month]
        merits_here = [i for i, cell in enumerate(merits) if cell.cutoff.replace(day=1) == month]
        lists.update(
            zip(cert_here, cell_lists(frame, [cert[i] for i in cert_here]).lists, strict=True)
        )
        similar.update(
            zip(
                merits_here,
                similar_cell_lists(frame, [merits[i] for i in merits_here]),
                strict=True,
            )
        )
    return SameQuestionLists(
        lists=[lists[i] for i in range(len(cert))],
        similar=[similar[i] for i in range(len(merits))],
    )


#: The scores the census counts neighbours at.
CENSUS_THRESHOLDS: Final = (0.5, 0.3, 0.2, 0.15, 0.1, 0.07, 0.05)

#: The best-N cuts the census counts neighbours at, each at the floor.
CENSUS_LIMITS: Final = (1, 3, 5)


@dataclass(frozen=True)
class MeritsPopulation:
    """The live slice's merits proceedings: how many are decided, and which are open."""

    judged: int
    pending: tuple[str, ...]


def read_merits_population(conn: corpus.ReadConnection, *, today: date) -> MeritsPopulation:
    """Count the rows carrying a merits judgment, and name the pending merits cases.

    Pending is a granted row whose merits proceeding is open
    (:func:`corpus.opens_merits_proceeding`) with neither a judgment nor a
    termination, and not stale (:func:`corpus.is_stale_unparsed_grant`): the
    most cases a forward merits cell can be minted for, since the predict scope
    and the open event are not asked. Both are read off the rows
    as stored now: ``today`` bounds staleness alone, so the population is not
    the one of an earlier day.
    """
    judged = 0
    pending = []
    for row in corpus.iter_rows(conn, court="scotus", live_slice=True):
        if row.merits_judgment is not None:
            judged += 1
        elif (
            corpus.opens_merits_proceeding(row)
            and row.merits_terminated is None
            and not corpus.is_stale_unparsed_grant(row, today=today)
        ):
            pending.append(row.case_id)
    return MeritsPopulation(judged=judged, pending=tuple(sorted(pending)))


class SimilarCensusCut(BaseModel):
    """How many pending merits cases one cut gives a list, and how many cases it lists."""

    model_config = ConfigDict(extra="forbid")

    cases: int = Field(ge=0, description="Pending merits cases with at least one decided case")
    listed: int = Field(ge=0, description="Decided cases listed across them")


class SimilarCensusBest(BaseModel):
    """One pending merits case's best decided match: identifiers and a score."""

    model_config = ConfigDict(extra="forbid")

    docket_number: str
    best: str | None = Field(description="The best-scoring decided case's docket number")
    score: float = Field(ge=0, le=1)


class SimilarCensus(BaseModel):
    """What the similar-question list would hold for every pending merits case, at several cuts."""

    model_config = ConfigDict(extra="forbid")

    judged: int = Field(
        ge=0, description="Live-slice rows carrying a merits judgment, as stored now"
    )
    judged_with_text: int = Field(
        ge=0,
        description="Of `judged`, indexed: in the labeling frame with a stored questions "
        "presented, docketed before the end of the cutoff's month",
    )
    decided: int = Field(
        ge=0,
        description="Of `judged_with_text`, decided before the cutoff after argument or with "
        "an opinion: the pool",
    )
    pending: int = Field(ge=0, description="Pending merits cases, as stored now")
    pending_with_text: int = Field(
        ge=0,
        description="Of `pending`, indexed with a stored questions presented docketed "
        "before the cutoff",
    )
    at_threshold: dict[str, SimilarCensusCut] = Field(
        description="By least score, with no limit on a list's length"
    )
    best_n: dict[str, SimilarCensusCut] = Field(
        description="By list length, each list held to the floor"
    )
    floor: float = Field(ge=0, le=1, description="The floor the `best_n` cuts are held to")
    best: list[SimilarCensusBest] = Field(
        description="Each pending case with a text, best score first"
    )


def similar_census(
    index: QuestionIndex,
    population: MeritsPopulation,
    cutoff: date,
    *,
    floor: float = SIMILAR_FLOOR,
) -> SimilarCensus:
    """Measure the similar-question list over the pending merits cases, as of ``cutoff``.

    Each cut is read through :func:`similar_decided_cases`, so it counts exactly
    what a list at that floor and limit holds. The pool and the scores are cut
    at ``cutoff``; the population is as stored now
    (:func:`read_merits_population`).
    """
    cell = [
        case_id
        for case_id in population.pending
        if listable(index, CellCutoff(case_id=case_id, event_id="", cutoff=cutoff))
    ]
    everything = max(len(index.vectors), 1)

    def cut(least: float, limit: int) -> SimilarCensusCut:
        kept = [
            len(similar_decided_cases(index, case_id, cutoff, floor=least, limit=limit))
            for case_id in cell
        ]
        return SimilarCensusCut(cases=sum(1 for n in kept if n), listed=sum(kept))

    best = []
    for case_id in cell:
        top = similar_decided_cases(index, case_id, cutoff, floor=0.0, limit=1)
        best.append(
            SimilarCensusBest(
                docket_number=index.petitions[case_id].docket_number,
                best=top[0].docket_number if top else None,
                score=top[0].score if top else 0.0,
            )
        )
    best.sort(key=lambda item: (-item.score, item.docket_number))
    with_text = [p for case_id, p in index.petitions.items() if case_id in index.vectors]
    return SimilarCensus(
        judged=population.judged,
        judged_with_text=sum(1 for p in with_text if p.judgment is not None),
        decided=sum(1 for p in with_text if decided_before(p, cutoff)),
        pending=len(population.pending),
        pending_with_text=len(cell),
        at_threshold={f"{least:g}": cut(least, everything) for least in CENSUS_THRESHOLDS},
        best_n={str(limit): cut(floor, limit) for limit in CENSUS_LIMITS},
        floor=floor,
        best=best,
    )


class VideAgreement(BaseModel):
    """How the match ranks the petitions the docket itself links as ``Vide``."""

    model_config = ConfigDict(extra="forbid")

    petitions: int = Field(ge=0, description="Indexed petitions")
    linked: int = Field(
        ge=0, description="Indexed petitions with at least one Vide link to another indexed one"
    )
    top1_linked: int = Field(ge=0, description="Of `linked`, whose best match is a Vide link")
    top5_linked: int = Field(ge=0, description="Of `linked`, with a Vide link in the best five")
    link_scores: dict[str, int] = Field(
        description="Each Vide link's score, counted from each linked end, bucketed by "
        "tenths (`0.9` holds [0.9, 1.0])"
    )
    top1_by_score: dict[str, list[int]] = Field(
        description="Every indexed petition's best match, bucketed by score: "
        "`[matches, of which Vide-linked]`, the linked share being a lower bound "
        "on the bucket's precision, since an unlinked match may raise the same question"
    )


def _bucket(score: float) -> str:
    return f"{min(math.floor(score * 10), 9) / 10:.1f}"


def vide_agreement(index: QuestionIndex, vide: Mapping[str, Iterable[str]]) -> VideAgreement:
    """Measure the match against the Vide links, keyed by case id to linked docket numbers."""
    by_number = {
        corpus.normalize_docket_number(p.docket_number) or p.docket_number: case_id
        for case_id, p in index.petitions.items()
    }
    linked = top1 = top5 = 0
    link_scores: Counter[str] = Counter()
    top1_by: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for case_id in sorted(index.vectors):
        partners = {
            by_number[n]
            for n in vide.get(case_id, ())
            if n in by_number and by_number[n] != case_id
        }
        ranked = sorted(
            index.scores(case_id).items(),
            key=lambda kv: (-kv[1], index.petitions[kv[0]].docket_number),
        )
        if ranked:
            best, best_score = ranked[0]
            bucket = top1_by[_bucket(best_score)]
            bucket[0] += 1
            bucket[1] += best in partners
        partners &= set(index.vectors)
        if not partners:
            continue
        linked += 1
        top1 += bool(ranked) and ranked[0][0] in partners
        top5 += any(other in partners for other, _ in ranked[:5])
        scores = dict(ranked)
        for partner in partners:
            link_scores[_bucket(scores.get(partner, 0.0))] += 1
    return VideAgreement(
        petitions=len(index.vectors),
        linked=linked,
        top1_linked=top1,
        top5_linked=top5,
        link_scores=dict(sorted(link_scores.items())),
        top1_by_score={k: v for k, v in sorted(top1_by.items())},
    )
