"""The merits reference lines: the prior disturbed rate, cut on two facts fixed at the grant.

A merits cell's skill is scored against one number, the statpack merits
section's disturbed rate over the grant Terms before its own
(:func:`fedcourtsai.pipeline.base_rates.merits_base_rate`). This module owns
the registered rule that cuts that population two ways and turns each cut into
a no-model forecast (``docs/freeze-record.md`` dates the registration, and
``metrics/README.md`` carries the reading rule):

- **The court below** (:func:`court_below_class`): each federal court of
  appeals by its id, ``district`` for a United States district court,
  ``other-federal`` for any other court of the United States, ``state`` for
  every other named court, and ``unknown`` where the row carries no court name
  and no court of appeals' id.
- **The United States** (:func:`united_states_side`): which side of the caption
  the federal government is on under ``party-v1``, the composition of the
  caption rule the statpack's interim applicant table reads
  (``caption-v2``) over both caption halves: ``petitioner``, ``respondent``,
  ``both`` or ``none``. It reads the caption only, so an amicus brief of the
  United States is not in it.

**The fit** (:func:`fit_rows`) is the population the statpack's merits section
counts as parsed, the same rows under the same guards, counted per grant Term,
per Term the judgment was handed down in, and per class. **The forecast**
(:func:`forecast`) for a case granted in one Term and forecast in another is
its class's disturbed share over the judgments of grant Terms strictly before
its own that were handed down in a Term strictly before the forecast's, inside
the lookback window. The decision-Term condition is what keeps the line from
reading a judgment handed down after the forecast it is compared with: a grant
Term's cases are still being decided through the following Term. Where the
class's pool holds fewer than :data:`MERITS_CUTS_MIN_PARSED` judgments the
forecast is the unsplit rate over the same judgments, and where the unsplit
pool is itself below the minimum there is no forecast.

The fit is a committed artifact, ``metrics/merits-cuts.json``
(:class:`~fedcourtsai.schemas.MeritsCutsFit`), written by ``fedcourts
statpack`` beside the statpack from the same corpus read. It is a separate
file, and the statpack model carries none of it, so the statpack's digest and
every anchor frozen against it are untouched. Beside the counts it lists every
merits-opening docket's two classes, decided or pending, which is how the
leaderboard, which reads no corpus, classes an event's case. No cell is handed
the fit and no prompt names it.

**The file is an oracle for a replayed case.** A docket's place on the list
discloses its grant, and a class's counts for one grant Term are thin enough
to state a docket's judgment where the class is all one way. A forward cell
reads nothing from it about its own case: a pending petition is not on the
list, and a pending merits case has no judgment in the counts. ``run-backtest``
removes the file from the tree its replay cells run in.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import corpus
from .analytics import _JUDGMENT_VALUES, _judgment_rode_its_grant_order
from .pipeline.ingest import live_lower_court_id
from .pipeline.judgment import judgment_disturbed
from .pipeline.party import PARTY_RULE_VERSION, party_annotations
from .schemas import Judgment, MeritsCut, MeritsCutCase, MeritsCutCell, MeritsCutsFit
from .supremecourt import october_term_year

#: The registered rule's name. A change to a class rule, the pool or the
#: fallback is a new name, never an edit to this one.
MERITS_CUTS_RULE: Final = "merits-cuts-v1"

#: The court-below class rule's name.
COURT_BELOW_RULE: Final = "court-below-v1"

#: Parsed judgments a class's pool must hold before its rate is used, and the
#: unsplit pool before any forecast is made: the merits base rate's own floor
#: (:data:`fedcourtsai.pipeline.base_rates.MERITS_BASE_RATE_MIN_PARSED`).
MERITS_CUTS_MIN_PARSED: Final = 30

MERITS_CUTS: Final[tuple[MeritsCut, ...]] = ("court_below", "united_states")

#: The federal courts of appeals, each its own class.
_CIRCUITS: Final = frozenset({*(f"ca{n}" for n in range(1, 12)), "cadc", "cafc"})

MeritsCutBasis = Literal["class", "unsplit-fallback"]


def court_below_class(row: corpus.CorpusRow) -> str:
    """The class of the court a row's case came from, under :data:`COURT_BELOW_RULE`."""
    court = row.originating_court or live_lower_court_id(row.originating_court_name)
    if court in _CIRCUITS:
        return str(court)
    name = (row.originating_court_name or "").strip().lower()
    if not name:
        return "unknown"
    if name.startswith("united states district court"):
        return "district"
    if name.startswith("united states"):
        return "other-federal"
    return "state"


def united_states_side(row: corpus.CorpusRow) -> str:
    """The caption side the federal government is on, under ``party-v1``."""
    return str(party_annotations(row, None).federal_party)


def fit_rows(rows: Iterable[corpus.CorpusRow]) -> tuple[list[MeritsCutCell], list[MeritsCutCase]]:
    """The fit's cells and case list over ``rows``.

    The population is the statpack merits section's
    (``analytics._accumulate_scotus_terms``): a row whose grant opens a merits
    proceeding, less a row whose parsed judgment rode its own grant order.
    Every such row is listed with its classes; the ones with a parsed, dated
    judgment are counted.
    """
    counts: dict[tuple[int, int, MeritsCut, str], list[int]] = defaultdict(lambda: [0, 0])
    cases: list[MeritsCutCase] = []
    for row in rows:
        if not corpus.opens_merits_proceeding(row) or row.date_cert_granted is None:
            continue
        if _judgment_rode_its_grant_order(row):
            continue
        term = october_term_year(row.date_cert_granted)
        keys: dict[MeritsCut, str] = {
            "court_below": court_below_class(row),
            "united_states": united_states_side(row),
        }
        cases.append(
            MeritsCutCase(
                case_id=row.case_id,
                term=term,
                court_below=keys["court_below"],
                united_states=keys["united_states"],
            )
        )
        value = row.merits_judgment
        if value is None or value not in _JUDGMENT_VALUES or row.merits_decided is None:
            continue
        disturbed = int(judgment_disturbed(Judgment(value)))
        decided_term = october_term_year(row.merits_decided)
        for cut in MERITS_CUTS:
            cell = counts[(term, decided_term, cut, keys[cut])]
            cell[0] += 1
            cell[1] += disturbed
    cells = [
        MeritsCutCell(
            term=term,
            decided_term=decided_term,
            cut=cut,
            key=key,
            parsed=cell[0],
            disturbed=cell[1],
        )
        for (term, decided_term, cut, key), cell in sorted(
            counts.items(), key=lambda item: (-item[0][0], -item[0][1], item[0][2], item[0][3])
        )
    ]
    return cells, sorted(cases, key=lambda case: case.case_id)


def build_fit(rows: Iterable[corpus.CorpusRow]) -> MeritsCutsFit:
    """The fit over ``rows``, as ``fedcourts statpack`` commits it."""
    cells, cases = fit_rows(rows)
    return MeritsCutsFit(
        rule=MERITS_CUTS_RULE,
        court_below_rule=COURT_BELOW_RULE,
        party_rule=PARTY_RULE_VERSION,
        min_parsed=MERITS_CUTS_MIN_PARSED,
        cells=cells,
        cases=cases,
    )


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class MeritsCutPool(_Model):
    """One class's pool under one cut, beside the unsplit pool over the same judgments."""

    cut: MeritsCut
    key: str
    terms: list[int] = Field(description="Grant Terms that contributed to the class, recent first")
    parsed: int = Field(ge=0)
    disturbed: int = Field(ge=0)
    rate: float | None = Field(description="Disturbed share of the class; null where it is empty")
    unsplit_parsed: int = Field(ge=0)
    unsplit_disturbed: int = Field(ge=0)
    unsplit_rate: float | None = Field(
        description="Every class of the cut pooled over the same Terms; null where empty"
    )
    meets_minimum: bool


def pool(
    fit: MeritsCutsFit,
    *,
    cut: MeritsCut,
    key: str,
    grant_term: int,
    forecast_term: int,
    lookback_terms: int,
) -> MeritsCutPool:
    """One class of one cut as a forecast made in ``forecast_term`` may pool it.

    A cell contributes where its grant Term is strictly before ``grant_term``
    and no older than ``grant_term - lookback_terms`` (``0`` is no window), and
    its decision Term is strictly before ``forecast_term``.
    """
    oldest = grant_term - lookback_terms if lookback_terms > 0 else None
    terms: set[int] = set()
    parsed = disturbed = unsplit_parsed = unsplit_disturbed = 0
    for cell in fit.cells:
        if cell.cut != cut or cell.term >= grant_term or cell.decided_term >= forecast_term:
            continue
        if oldest is not None and cell.term < oldest:
            continue
        unsplit_parsed += cell.parsed
        unsplit_disturbed += cell.disturbed
        if cell.key == key:
            terms.add(cell.term)
            parsed += cell.parsed
            disturbed += cell.disturbed
    return MeritsCutPool(
        cut=cut,
        key=key,
        terms=sorted(terms, reverse=True),
        parsed=parsed,
        disturbed=disturbed,
        rate=disturbed / parsed if parsed else None,
        unsplit_parsed=unsplit_parsed,
        unsplit_disturbed=unsplit_disturbed,
        unsplit_rate=unsplit_disturbed / unsplit_parsed if unsplit_parsed else None,
        meets_minimum=parsed >= fit.min_parsed,
    )


class MeritsCutForecast(_Model):
    """One cut's forecast for one event, with what it was pooled from."""

    rate: float = Field(ge=0.0, le=1.0, description="The reference probability of a disturbance")
    unsplit_rate: float = Field(ge=0.0, le=1.0, description="The unsplit rate over the same pool")
    basis: MeritsCutBasis
    key: str
    parsed: int = Field(ge=0, description="Parsed judgments in the class's pool, on either basis")


def forecast(
    fit: MeritsCutsFit,
    *,
    cut: MeritsCut,
    key: str,
    grant_term: int,
    forecast_term: int,
    lookback_terms: int,
) -> MeritsCutForecast | None:
    """The cut's forecast for a case of class ``key``, or ``None`` with no unsplit pool.

    The class's rate where its pool meets the fit's minimum, the unsplit rate
    where it does not, and nothing where the unsplit pool is itself below the
    minimum: a line is never drawn from a pool the merits base rate would
    refuse.
    """
    pooled = pool(
        fit,
        cut=cut,
        key=key,
        grant_term=grant_term,
        forecast_term=forecast_term,
        lookback_terms=lookback_terms,
    )
    if pooled.unsplit_rate is None or pooled.unsplit_parsed < fit.min_parsed:
        return None
    if pooled.rate is None or not pooled.meets_minimum:
        return MeritsCutForecast(
            rate=pooled.unsplit_rate,
            unsplit_rate=pooled.unsplit_rate,
            basis="unsplit-fallback",
            key=key,
            parsed=pooled.parsed,
        )
    return MeritsCutForecast(
        rate=pooled.rate,
        unsplit_rate=pooled.unsplit_rate,
        basis="class",
        key=key,
        parsed=pooled.parsed,
    )


def pools(
    fit: MeritsCutsFit, *, grant_term: int, forecast_term: int, lookback_terms: int
) -> list[MeritsCutPool]:
    """Every class of both cuts that the fit holds, pooled for one grant and forecast Term."""
    keys = sorted({(cell.cut, cell.key) for cell in fit.cells})
    return [
        pool(
            fit,
            cut=cut,
            key=key,
            grant_term=grant_term,
            forecast_term=forecast_term,
            lookback_terms=lookback_terms,
        )
        for cut, key in keys
    ]
