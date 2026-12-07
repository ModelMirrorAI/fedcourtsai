"""Bring forward the decision-below fill's next walk of named cases.

The fill (:func:`fedcourtsai.pipeline.decision_below.fill_decision_below`)
stores a case's ``decision-below`` and ``lower-court-docket`` rows as a reading
as of its ``decision_below_attempted_at`` stamp, and walks a stamped case again
only once the stamp is :data:`~fedcourtsai.pipeline.decision_below.RETRY_DAYS`
old. A stored reading the reader would now read differently therefore stands
until its stamp goes stale. This pass clears the stamp of each named case, so
the fill's rotation takes the case as never attempted, with the reader as it
then stands. A case the ledger forecasts or the salience selection holds
joins the head of the rotation and is walked within a window or two at the
fill's six cases a window; any other waits behind those and behind the newer
never-attempted rows of its tier. The pass asks CourtListener nothing and
writes no document: the fill does both, in the job that holds its token.

**The fill replaces a row it builds, and removes none.** A walk stores the
documents the reader now produces over the stored ones. Where the reader now
finds no opinion or no docket for a case, the stored row stays, and where the
walk's entries request faults the stored docket record is kept: a reading the
reader no longer produces is not taken out by this route.

**The cases are named, never derived.** Which stored readings a reader change
moves is found by reading the lower court's entries again, which is the fill's
own work, so the maintainer names the cases a comparison found.

**Only a case the fill still walks is cleared.** A named case the corpus does
not hold is ``missing``. One the rotation no longer takes
(:func:`~fedcourtsai.pipeline.decision_below.walked_by_fill`: cert denied, the
merits decided, or a lower court the fill does not join) is ``not_walked``: no
walk would follow, so its stamp is left as the record of its last one. One
with no stamp is ``unstamped``, already at the front of the rotation.

**The control is idempotence.** A second pass over the same cases finds each
``unstamped`` and reports ``total_changes = 0``. Once the fill has walked a
case again it carries a fresh stamp, so naming it again would clear that one
too: the pass is run once per comparison.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .. import corpus
from .decision_below import walked_by_fill

RereadState = Literal["clear", "unstamped", "not_walked", "missing"]


class RereadCase(BaseModel):
    """One named case and what the pass does with its stamp."""

    model_config = ConfigDict(extra="forbid")

    case_id: str
    docket_number: str | None = None
    attempted_at: date | None = Field(
        default=None, description="The fill stamp the case carried when the pass read it"
    )
    state: RereadState


class DecisionBelowRereadResult(BaseModel):
    """The pass's ledger: one line a named case, and the count an apply writes."""

    model_config = ConfigDict(extra="forbid")

    applied: bool
    cases: list[RereadCase]
    total_changes: int = Field(ge=0, description="Stamps the pass clears: the `clear` cases")
    refused: bool = Field(
        default=False, description="Whether an apply was refused for exceeding its bound"
    )


def reread_decision_below(
    conn: sqlite3.Connection,
    case_ids: Sequence[str],
    *,
    apply: bool,
    max_changes: int | None = None,
) -> DecisionBelowRereadResult:
    """Clear the fill stamp of each named case the fill still walks.

    One pass: the plan is the write set. An apply above ``max_changes`` writes
    nothing and reports ``refused``.
    """
    cases: list[RereadCase] = []
    for case_id in case_ids:
        row = corpus.get_row(conn, case_id)
        if row is None:
            cases.append(RereadCase(case_id=case_id, state="missing"))
            continue
        state: RereadState
        if not walked_by_fill(row):
            state = "not_walked"
        elif row.decision_below_attempted_at is None:
            state = "unstamped"
        else:
            state = "clear"
        cases.append(
            RereadCase(
                case_id=case_id,
                docket_number=row.docket_number,
                attempted_at=row.decision_below_attempted_at,
                state=state,
            )
        )
    clear = [case.case_id for case in cases if case.state == "clear"]
    refused = apply and max_changes is not None and len(clear) > max_changes
    if apply and not refused and clear:
        corpus.clear_decision_below_attempts(conn, clear)
    return DecisionBelowRereadResult(
        applied=apply and not refused, cases=cases, total_changes=len(clear), refused=refused
    )
