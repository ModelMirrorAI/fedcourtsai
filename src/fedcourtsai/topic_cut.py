"""Every forecast cut by its case's topic, across the cert, interim and merits moments.

``fedcourts topic-cut`` reads this. It joins each committed forecast to its
case's topic label and reports, per topic and per forecast moment (the
``stage@moment`` key every board aggregates on), how many forecasts there are,
how many are scored, and each predictor's record under the board's own process
scope and strata (:func:`fedcourtsai.leaderboard.aggregate_stratum`).

**The join key depends on the forecast's stage.** A cert or merits forecast
takes the petition's questions-presented label (``qp-topic-v0``,
``data/qp-topics/qp-topics.json``); an interim forecast takes its
application's label (``qp-topic-v1``, ``data/qp-topics/qp-topics-applications.json``).
Both are keyed by ``case_id``. A cert or merits forecast whose petition holds
no questions-presented label takes the label read from its docket where one
exists (``qp-topic-v2``, ``data/qp-topics/qp-topics-petition-dockets.json``),
and is reported in rows of that frame's own, beside the question-presented
rows and never added to them: the two labels are read from different inputs.
A forecast whose case carries no label — the
case sits outside the labeling frame (a docket newer than the frame's vintage,
or outside its scope), the frame is not yet fully labeled, or its frame's
artifact is missing or below the gate — is reported in the :data:`UNLABELED`
bucket beside every topic, never dropped, so each moment's topic rows sum to
its whole forecast population, and each moment's labeled share is reported
beside the rows, with the docket-read count apart from it
(:class:`~fedcourtsai.schemas.TopicCutMoment`).

**Descriptive only.** Nothing is scored on topic and no board conditions on it:
there is no rank, no paired figure and no topic baseline here, only the
board's own per-stratum record re-read over each topic's cells. Every cell
carries its frame's scope string, because a per-topic figure lifted out of the
report must keep the coverage caveat with it: labels are agreement with a
reference block rather than accuracy, the unlabeled forecasts are not a random
remainder, and a record's Brier skill is scored against the band's base rate,
not the topic's (``docs/qp-topic.md``).

Read-only over the committed ledger and the labels artifacts; it reads no
corpus and writes nothing itself.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .integrity import FORWARD, PROCEDURAL, RETROSPECTIVE, StratifiedCell
from .leaderboard import (
    CellFacts,
    CellSkill,
    VoteScore,
    aggregate_stratum,
    stage_moment_key,
)
from .paths import CasePaths
from .pipeline import qp_topics
from .schemas import (
    Evaluation,
    PredictableEvent,
    QpTopicApplicationLabels,
    QpTopicLabels,
    QpTopicPetitionDocketLabels,
    Stage,
    TopicCut,
    TopicCutCell,
    TopicCutFrame,
    TopicCutMoment,
    TopicCutRecord,
)
from .serialize import read_model
from .store import EvaluationKey, iter_predicted_events, normalized_moment, normalized_stage

#: The bucket a forecast whose case carries no topic label is reported in.
UNLABELED = "unlabeled"

TopicFrame = Literal["petitions", "petition-dockets", "applications"]

_Artifact = QpTopicLabels | QpTopicApplicationLabels | QpTopicPetitionDocketLabels

#: Each frame's vocabulary, as its cells and its scope string name it.
_VOCABULARY: dict[TopicFrame, Literal["qp-topic-v0", "qp-topic-v1", "qp-topic-v2"]] = {
    "petitions": "qp-topic-v0",
    "petition-dockets": "qp-topic-v2",
    "applications": "qp-topic-v1",
}


def frame_for(stage: Stage | None) -> TopicFrame | None:
    """Which labels frame a forecast of ``stage`` joins first: petitions or applications.

    Cert and merits forecasts are forecasts of a petition, so they take its
    questions-presented label; an interim forecast is a forecast of an
    application. A stage-less forecast has no frame and is always unlabeled.
    A petition with no questions-presented label falls to the docket-read
    frame, which :func:`_topic` decides case by case.
    """
    # Compared by value: the record models store the stage as its string.
    if stage in (Stage.cert, Stage.merits):
        return "petitions"
    if stage == Stage.interim:
        return "applications"
    return None


@dataclass(frozen=True)
class _FrameLabels:
    """One frame's labels, and the scope string every cell it backs carries."""

    frame: TopicFrame
    labels: Mapping[str, str]
    record: TopicCutFrame


def _scope(
    frame: TopicFrame,
    artifact: _Artifact | None,
    why_absent: str,
) -> str:
    if artifact is None:
        return (
            f"No {frame} topic labels are read ({why_absent}), so no forecast carries a label "
            "under this frame; no topic share can be stated from it."
            if frame != "petition-dockets"
            else f"No docket-read petition topic labels are read ({why_absent}), so no "
            "forecast is reported under this frame."
        )
    agreement = artifact.agreement
    rate = "n/a" if agreement.overall_rate is None else f"{agreement.overall_rate:.1%}"
    floor = "n/a" if agreement.floor is None else f"{agreement.floor:.1%}"
    newest = artifact.batches[-1] if artifact.batches else None
    frame_rows = (
        f"{newest.frame_rows} rows in the labeling frame at the newest batch's vintage"
        if newest is not None and newest.frame_rows is not None
        else "a labeling frame the newest batch did not count"
    )
    vocabulary = {
        "petitions": "qp-topic-v0 petition",
        "petition-dockets": "qp-topic-v2 docket-read petition",
        "applications": "qp-topic-v1 application",
    }[frame]
    source = {
        "petitions": "read from the questions presented alone",
        "petition-dockets": "read from the caption, court below and pre-decision docket "
        "entries of petitions that hold no stored questions, so `unclassifiable` measures "
        "thin dockets as much as subject. These rows are reported apart from the "
        "question-presented rows and are never added to them: the two are read from "
        "different inputs, nothing measures whether a docket-read label is the label the "
        "questions would have drawn, and a case labeled both ways is counted under its "
        "question-presented label alone. The reference block's raters are instances of the "
        "labeler's own model, so the agreement figure is the publication gate's reading and "
        "is not quotable. How much a docket holds before the Court acts tracks how the "
        "petition fared, and a docket-read label can rest on entries later than the forecast, "
        "so a record on these rows, the `unclassifiable` one above all, reads docket "
        "thickness as much as the predictor",
        "applications": "read from the stored application text where provisioned and from "
        "the caption, court below and pre-decision docket entries otherwise, so "
        "`unclassifiable` measures thin dockets as much as subject",
    }[frame]
    remainder = (
        "A cert or merits forecast with neither label is in the petition frame's unlabeled "
        "row, and the labeling frame is filled newest Term first, so which forecasts carry a "
        "docket-read label is not random either."
        if frame == "petition-dockets"
        else "A forecast is unlabeled when its "
        "case sits outside the labeling frame (a docket newer than the frame's vintage, or "
        "outside its scope), so the unlabeled row is not a random remainder: the newest "
        "forecasts are the likeliest to be in it."
    )
    beside = "docket-read count" if frame == "petition-dockets" else "labeled share"
    return (
        f"{vocabulary} labels: {artifact.cases} labeled case(s) of {frame_rows}, "
        f"{source}. Labels are agreement with the frame's reference block "
        f"({agreement.overall_agree}/{agreement.overall_n}, {rate}, against a "
        f"{floor} constant-labeler floor), not accuracy. {remainder} "
        "A topic's share is a share of the labeled "
        "forecasts of this salience-selected ledger, not of the docket; read it beside the "
        f"moment's {beside}. A record's Brier skill is scored against the band's base "
        "rate, not the topic's, so a per-topic skill figure measures the topic's rate as "
        "much as the predictor. Descriptive only: nothing is scored on topic."
    )


def _frame(data_root: Path, frame: TopicFrame) -> _FrameLabels:
    path = {
        "petitions": qp_topics.labels_path,
        "petition-dockets": qp_topics.petition_docket_labels_path,
        "applications": qp_topics.application_labels_path,
    }[frame](data_root)
    artifact: _Artifact | None = None
    why_absent = "no labels artifact is committed"
    if path.is_file():
        read: _Artifact
        if frame == "applications":
            read = read_model(path, QpTopicApplicationLabels)
        elif frame == "petition-dockets":
            read = read_model(path, QpTopicPetitionDocketLabels)
        else:
            read = read_model(path, QpTopicLabels)
        # Re-read rather than assumed from the file's existence, as the docket
        # pack does: the artifact records the flag either way.
        if read.agreement.gate_passed:
            artifact = read
        else:
            why_absent = "its labels artifact records a run below the publication gate"
    labels = {e.case_id: e.label for e in artifact.entries} if artifact is not None else {}
    return _FrameLabels(
        frame=frame,
        labels=labels,
        record=TopicCutFrame(
            frame=frame,
            vocabulary=_VOCABULARY[frame],
            labeler=artifact.labeler if artifact is not None else None,
            labeled_cases=artifact.cases if artifact is not None else 0,
            agreement_agree=artifact.agreement.overall_agree if artifact is not None else None,
            agreement_n=artifact.agreement.overall_n if artifact is not None else None,
            scope=_scope(frame, artifact, why_absent),
        ),
    )


@dataclass
class _Tally:
    """One (moment, frame, topic) cell's forecast count, filled before the scored cells join."""

    events: set[tuple[str, str]]
    cells: int


_Key = tuple[str, TopicFrame | None, str]


def _forecasts(data_root: Path, frames: dict[TopicFrame, _FrameLabels]) -> dict[_Key, _Tally]:
    """Every committed forecast's (moment, frame, topic) key, counted by event and predictor.

    A forecast cell is one predictor's prediction of one event, however many
    runs it holds; the count is of committed forecasts whatever their process
    version, scored or not.
    """
    tallies: dict[_Key, _Tally] = defaultdict(lambda: _Tally(set(), 0))
    for ref in iter_predicted_events(data_root):
        court, docket = ref.case_id.split("/", 1)
        event_dir = CasePaths(data_root, court, int(docket)).base / "events" / ref.event_id
        event_file = event_dir / "event.yaml"
        stage: Stage | None = None
        moment = None
        if event_file.is_file():
            event = read_model(event_file, PredictableEvent)
            stage = normalized_stage(event.kind, event.stage)
            moment = normalized_moment(stage, event.moment)
        # An event with no event.yaml has no stage: it lands in the stage-less,
        # unlabeled row rather than being dropped from the population.
        key = stage_moment_key(stage, moment)
        tally = tallies[(key, *_topic(ref.case_id, stage, frames))]
        tally.events.add((ref.case_id, ref.event_id))
        predictors = event_dir / "predictions"
        # A predictor directory holding only a failed attempt is not a forecast.
        tally.cells += sum(
            1 for p in predictors.iterdir() if p.is_dir() and any(p.glob("*/prediction.json"))
        )
    return tallies


def _topic(
    case_id: str, stage: Stage | None, frames: dict[TopicFrame, _FrameLabels]
) -> tuple[TopicFrame | None, str]:
    """The frame and topic one forecast is reported under.

    The stage's own frame where it labels the case. A petition it does not
    label takes its docket-read label under the docket-read frame, so the
    label read from the questions wins where both exist and a docket-read row
    never shares a cell with a question-presented one. With neither, the
    forecast is unlabeled under the stage's own frame.
    """
    frame = frame_for(stage)
    if frame is None:
        return None, UNLABELED
    label = frames[frame].labels.get(case_id)
    if label is None and frame == "petitions":
        docket_read = frames["petition-dockets"].labels.get(case_id)
        if docket_read is not None:
            return "petition-dockets", docket_read
    return frame, label if label is not None else UNLABELED


def build_topic_cut(
    data_root: Path,
    cells: list[StratifiedCell],
    *,
    process_scope: Literal["frozen", "all"],
    skills: dict[EvaluationKey, CellSkill],
    facts: dict[EvaluationKey, CellFacts] | None = None,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None = None,
) -> TopicCut:
    """The per-topic, per-moment forecast cut over ``cells`` (one stratify pass).

    ``cells`` and the per-cell maps are the caller's, built exactly as the
    leaderboard builds them for ``process_scope``; this joins topics onto them
    and re-reads each predictor's record per (moment, frame, topic, stratum). The
    forecast counts read the ledger directly and are scope-free: they count
    every committed forecast, so the scored count beside them says how much of
    the population the scoped record covers.
    """
    frames: dict[TopicFrame, _FrameLabels] = {
        "petitions": _frame(data_root, "petitions"),
        "petition-dockets": _frame(data_root, "petition-dockets"),
        "applications": _frame(data_root, "applications"),
    }
    tallies = _forecasts(data_root, frames)
    scored: dict[_Key, dict[str, dict[str, list[Evaluation]]]] = defaultdict(
        lambda: defaultdict(lambda: {FORWARD: [], RETROSPECTIVE: [], PROCEDURAL: []})
    )
    for evaluation, stratum, stage, moment in cells:
        key = (stage_moment_key(stage, moment), *_topic(evaluation.case_id, stage, frames))
        scored[key][evaluation.predictor_id][stratum].append(evaluation)
    out: list[TopicCutCell] = []
    # A moment's question-presented (or application) rows first, its docket-read
    # rows after them, each run in topic order.
    order = {None: 0, "petitions": 0, "applications": 0, "petition-dockets": 1}
    for key in sorted(set(tallies) | set(scored), key=lambda k: (k[0], order[k[1]], k[2])):
        moment_key, frame, topic = key
        tally = tallies.get(key, _Tally(set(), 0))
        predictors = scored.get(key, {})
        records = [
            TopicCutRecord(
                predictor_id=predictor_id,
                events_scored=len(
                    {(ev.case_id, ev.event_id) for evs in strata.values() for ev in evs}
                ),
                forward=aggregate_stratum(strata[FORWARD], skills, facts, vote_scores=vote_scores),
                retrospective=aggregate_stratum(
                    strata[RETROSPECTIVE], skills, facts, vote_scores=vote_scores
                ),
                procedural=aggregate_stratum(
                    strata[PROCEDURAL], skills, facts, vote_scores=vote_scores
                ),
            )
            for predictor_id, strata in sorted(predictors.items())
        ]
        strata_events = {
            stratum: len(
                {
                    (ev.case_id, ev.event_id)
                    for strata in predictors.values()
                    for ev in strata[stratum]
                }
            )
            for stratum in (FORWARD, RETROSPECTIVE, PROCEDURAL)
        }
        out.append(
            TopicCutCell(
                moment=moment_key,
                frame=frame,
                topic=topic,
                forecast_events=len(tally.events),
                forecast_cells=tally.cells,
                events_scored=len(
                    {
                        (ev.case_id, ev.event_id)
                        for strata in predictors.values()
                        for evs in strata.values()
                        for ev in evs
                    }
                ),
                forward_events=strata_events[FORWARD],
                retrospective_events=strata_events[RETROSPECTIVE],
                procedural_events=strata_events[PROCEDURAL],
                scope=frames[frame].record.scope
                if frame is not None
                else "A forecast with no stage joins no topic frame, so it is unlabeled.",
                records=records,
            )
        )
    moments: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for cell in out:
        moments[cell.moment][0] += cell.forecast_events
        if cell.frame == "petition-dockets":
            moments[cell.moment][2] += cell.forecast_events
        elif cell.topic != UNLABELED:
            moments[cell.moment][1] += cell.forecast_events
    return TopicCut(
        process_scope=process_scope,
        frames=[
            frames["petitions"].record,
            frames["petition-dockets"].record,
            frames["applications"].record,
        ],
        moments=[
            TopicCutMoment(
                moment=key,
                forecast_events=total,
                labeled_events=labeled,
                docket_read_events=docket_read,
            )
            for key, (total, labeled, docket_read) in sorted(moments.items())
        ],
        cells=out,
    )
