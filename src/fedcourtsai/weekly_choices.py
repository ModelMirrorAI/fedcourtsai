"""The weekly email narrowed to each reader's choices: one template, a condition per case.

The combined weekly email (:mod:`fedcourtsai.weekly_email`) shows a whole feed
or hides it. This module writes the same week as case blocks, each inside a
template condition on what the recipient chose, so one draft renders as a
different email for each reader while the pipeline still writes one draft and
reads no subscriber.

**What a reader chooses**, and where Buttondown holds it:

* a level for each docket type, petitions for review (cert), emergency
  applications (interim) and argued cases (merits): ``everything``,
  ``biggest`` or ``none``, one single-valued metadata field per type
  (:data:`LEVEL_KEYS`);
* any of the fifteen topics (:data:`TOPICS`), one multi-valued metadata field
  (:data:`TOPICS_KEY`), where no topic chosen means no narrowing by topic;
* the AI-cases section, on or off, by the tag the AI-cases update already uses;
* the models' forecasts, on or off, by the tag the forecasts update already uses.

**What the draft carries.** For each docket type, the cases with something to
show in the week (a decision, another action by the Court, a new filing, or a
forecast) are ranked with the cases the Court decided other than the usual way
first (a grant, a reversal: :attr:`fedcourtsai.court_update.Decision.usual`),
then by the mean ``big_case_score`` of their counted forward forecasts
(:func:`fedcourtsai.court_update.case_stakes`), highest first, a case no model
rated last. The type's quota is the :data:`TYPE_QUOTA` highest by score, and
with them the first :data:`TYPE_QUOTA` of the cases decided other than the
usual way, so a grant is never left out for a higher score and never takes a
higher-scored case's place; a week of many such decisions carries up to twice
:data:`TYPE_QUOTA` for the type. Room one type leaves unused is not given to
another. Past the quota the draft
also carries, for each topic, the first :data:`TOPIC_EXTRA` cases of that topic
in the same ranking where the quota does not already hold them, so a reader who
chose one topic is shown its cases whenever the week has any. The AI-cases
section is the AI-cases update cut to its first :data:`AI_LIMIT` cases
(:func:`fedcourtsai.ai_cases_update.capped`). A docket type with more cases
than its quota ends with a line giving the week's count for the type beside a
link, and the AI-cases section with a line counting the cases its cut left
out. Every reader's email is a subset of the draft, so the limits bound what
is sent, not a count per reader. Only Supreme Court cases under one of the
three docket types are carried: a forecast on any other court's case, or on an
event whose stage is none of the three, is in no block.

**Which blocks a reader sees.**

* *Level.* ``everything`` shows every block of the type; ``biggest`` shows
  the blocks whose score is at least :data:`BIG_CUT`, and every case the
  Court decided in the week other than the usual way. A reader with no
  stored level for a type reads as ``biggest``, the level a new sign-up
  starts at, so a missing value never silently hides a type. That holds for
  every subscriber the draft could reach, whatever tags they carry, so the
  levels have to be stored before this email is first sent. A stored value
  that is none of the three shows nothing of the type.
* *Topic.* A reader with no topic chosen sees the quota. A reader with topics
  sees the blocks of those topics, from the quota and from the per-topic
  extras. A case's topic is its committed label: the petition's for cert and
  merits, the application's for interim (``docs/qp-topic.md``). A quota case
  with **no label yet** is shown whatever topics the reader chose, since the
  labels arrive in weekly batches and a new case would otherwise be dropped
  for every reader who chose a topic. A case labeled ``unclassifiable`` has
  been read and placed under none of the fifteen, so it is shown only to
  readers with no topic chosen.
* *Forecasts.* A block's forecast lines are a second condition, the block's
  own and the forecasts tag, so "what happened" and "with forecasts" are one
  block. A case whose only item in the week is a forecast is shown only with
  the tag.
* *Once.* A Supreme Court case that the AI-cases section also lists is hidden
  from its docket type for a reader carrying the AI-cases tag. Which cases
  those are is given to :func:`build_choices_email`; no committed record
  links a watchlist case to its petition, so the commands give none.
* *Counts.* A type's count of the week's decisions is taken over every case of
  the type the ledger follows, and says so: a template cannot count the blocks
  one reader sees.

**Only conditions this module can read back are written.** Buttondown accepts
a malformed template when a draft is created and can deliver an unknown tag as
literal text. So every condition is flat (no block inside another), is a list
of alternatives each of which is a list of the six tests :class:`Atom` names,
and :func:`template_problems` re-reads the finished body against the conditions
the renderer meant to write. Text between the conditions is neutralized
(:func:`fedcourtsai.weekly_email.neutralize`). The tests are written so the
email is the same whether Buttondown stores the chosen topics as a list or as
one comma-joined string: membership is asked with ``in``, which matches a whole
element of a list and a substring of a string, and no topic slug is a substring
of another.

**A reader with nothing to see gets no email.** The draft's audience is the
subscribers for whom at least one condition holds, written as Buttondown's
recipient filter from the same conditions (:func:`audience_filter`).

**What a reader gets is read from personas.** :func:`render_for` evaluates the
body for one reader's choices, :func:`personas` names the readers a reviewer
reads, and :func:`unreached` lists any block no persona is shown, which the
posting command refuses.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import product
from pathlib import Path
from typing import Any, Final, Literal

from .ai_cases_update import (
    AiCasesUpdate,
    build_ai_cases_update,
    capped,
    case_names,
    render_ai_cases_update,
)
from .ai_watchlist import AiWatchlist
from .analytics import DEFAULT_REPO_TREE_URL
from .court_update import (
    ACTION_HEADING,
    COUNT_LABEL,
    CourtUpdate,
    build_court_update,
    case_stakes,
    in_brief,
)
from .court_update import FOOTER as COURT_FOOTER
from .pipeline import qp_topics
from .public_update import (
    CHANCE_OF,
    MOMENT_WORDS,
    REPO_TREE_URL,
    STAGE_NOTE,
    EventItem,
    PublicUpdate,
    build_public_update,
    display_name,
    escape_text,
    percent,
    site_update_url,
    week_bounds,
)
from .public_update import FOOTER as FORECASTS_FOOTER
from .schemas import (
    QP_TOPIC_LABELS,
    QpTopicApplicationLabels,
    QpTopicLabels,
    QpTopicPetitionDocketLabels,
    Stage,
)
from .serialize import read_model
from .supremecourt import docket_page_url
from .weekly_email import AI_CASES_TAG, FORECASTS_TAG, neutralize

#: The docket types a reader sets a level for, in the order their sections appear.
TYPES: Final = (Stage.merits, Stage.interim, Stage.cert)

#: The metadata field holding a reader's level for each docket type.
LEVEL_KEYS: Final[dict[Stage, str]] = {
    Stage.cert: "cert_level",
    Stage.interim: "interim_level",
    Stage.merits: "merits_level",
}

#: The metadata field holding the topics a reader chose.
TOPICS_KEY: Final = "topics"

EVERYTHING: Final = "everything"
BIGGEST: Final = "biggest"
NONE: Final = "none"

#: The values a level field takes: the option ids of its dropdown.
LEVELS: Final = (EVERYTHING, BIGGEST, NONE)

#: The label a case reads as when it was placed under none of the topics.
UNCLASSIFIABLE: Final = "unclassifiable"

#: The topics a reader can choose: the option ids of the multi-select.
TOPICS: Final[tuple[str, ...]] = tuple(
    label for label in QP_TOPIC_LABELS if label != UNCLASSIFIABLE
)

#: How many cases of one docket type the draft carries before the per-topic extras.
TYPE_QUOTA: Final = 7

#: How many cases of each topic, per docket type, the draft carries past the quota.
TOPIC_EXTRA: Final = 2

#: How many cases the AI-cases section carries.
AI_LIMIT: Final = 5

#: The score at or above which a case is one of the "biggest".
BIG_CUT: Final = 0.6

_TYPE_HEADING: Final[dict[Stage, str]] = {
    Stage.merits: "Argued cases",
    Stage.interim: "Emergency applications",
    Stage.cert: "Petitions for review",
}

_TYPE_NOUN: Final[dict[Stage, tuple[str, str]]] = {
    Stage.merits: ("argued case", "argued cases"),
    Stage.interim: ("emergency application", "emergency applications"),
    Stage.cert: ("petition", "petitions"),
}

_SCOTUS_HEADING: Final = "This week at the Supreme Court"
_AI_HEADING: Final = "AI cases in federal court"

_FILED: Final = "Newly filed"

#: Where the AI-cases records the section was cut from are public.
_AI_RECORDS_URL: Final = f"{DEFAULT_REPO_TREE_URL}/data/ai-cases/activity"

_SLUG: Final = r"[a-z0-9][a-z0-9-]*"
_KEY: Final = r"[a-z][a-z0-9_]*"

AtomKind = Literal["tag", "no-tag", "level", "no-level", "topic", "no-topics"]


@dataclass(frozen=True, order=True)
class Atom:
    """One test of a reader's choices, in one of six forms.

    ``tag`` and ``no-tag`` ask whether the reader carries the tag named
    ``key``; ``level`` asks whether the metadata field ``key`` equals
    ``value``, and ``no-level`` whether it holds nothing; ``topic`` asks
    whether the topic ``key`` is among the reader's topics, and ``no-topics``
    whether the reader chose none.
    """

    kind: AtomKind
    key: str = ""
    value: str = ""

    def text(self) -> str:
        """The test as the template spells it."""
        if self.kind == "tag":
            return f'"{self.key}" in subscriber.tags'
        if self.kind == "no-tag":
            return f'"{self.key}" not in subscriber.tags'
        if self.kind == "level":
            return f'subscriber.metadata.{self.key} == "{self.value}"'
        if self.kind == "no-level":
            return f"not subscriber.metadata.{self.key}"
        if self.kind == "topic":
            return f'"{self.key}" in subscriber.metadata.{TOPICS_KEY}'
        return f"not subscriber.metadata.{TOPICS_KEY}"


_ATOM_FORMS: Final[tuple[tuple[AtomKind, re.Pattern[str]], ...]] = (
    ("tag", re.compile(rf'"(?P<key>{_SLUG})" in subscriber\.tags')),
    ("no-tag", re.compile(rf'"(?P<key>{_SLUG})" not in subscriber\.tags')),
    ("level", re.compile(rf'subscriber\.metadata\.(?P<key>{_KEY}) == "(?P<value>{_SLUG})"')),
    ("topic", re.compile(rf'"(?P<key>{_SLUG})" in subscriber\.metadata\.{TOPICS_KEY}')),
    ("no-topics", re.compile(rf"not subscriber\.metadata\.{TOPICS_KEY}")),
    ("no-level", re.compile(rf"not subscriber\.metadata\.(?P<key>{_KEY})")),
)

#: A condition: the reader is shown the block when every test of any one
#: alternative holds. The template engine reads "and" before "or", so the flat
#: spelling means exactly this.
Condition = tuple[tuple[Atom, ...], ...]

HAS_FORECASTS: Final = Atom("tag", FORECASTS_TAG)
HAS_AI: Final = Atom("tag", AI_CASES_TAG)
NO_AI: Final = Atom("no-tag", AI_CASES_TAG)
NO_TOPICS: Final = Atom("no-topics")


def simplify(alternatives: Iterable[Iterable[Atom]]) -> Condition:
    """The same condition with each alternative sorted, and none repeated or implied.

    An alternative whose tests all appear in a longer one makes the longer one
    redundant, so only the shorter is kept. The result is in one fixed order,
    so the same choices always spell the same condition.
    """
    terms = sorted({tuple(sorted(set(term))) for term in alternatives}, key=lambda t: (len(t), t))
    kept: list[tuple[Atom, ...]] = []
    for term in terms:
        if not term:
            raise ValueError("a condition with an alternative that tests nothing shows to everyone")
        if not any(set(shorter) <= set(term) for shorter in kept):
            kept.append(term)
    return tuple(sorted(kept))


def any_of(conditions: Iterable[Condition]) -> Condition:
    """The condition that holds when any of ``conditions`` does."""
    return simplify(term for condition in conditions for term in condition)


def with_atom(condition: Condition, atom: Atom) -> Condition:
    """The condition that holds when ``condition`` does and ``atom`` does."""
    return simplify((*term, atom) for term in condition)


def condition_text(condition: Condition) -> str:
    """The condition as it stands inside the template's ``if`` tag."""
    return " or ".join(" and ".join(atom.text() for atom in term) for term in condition)


def parse_condition(text: str) -> Condition | None:
    """The condition ``text`` spells, or ``None`` when it is not one this module writes."""
    terms: list[tuple[Atom, ...]] = []
    for alternative in text.split(" or "):
        atoms: list[Atom] = []
        for test in alternative.split(" and "):
            for kind, form in _ATOM_FORMS:
                found = form.fullmatch(test)
                if found is not None:
                    groups = found.groupdict()
                    atoms.append(Atom(kind, groups.get("key", ""), groups.get("value", "")))
                    break
            else:
                return None
        terms.append(tuple(atoms))
    return tuple(terms)


@dataclass(frozen=True)
class Reader:
    """One subscriber's choices, as the template sees them."""

    tags: frozenset[str] = frozenset()
    #: Metadata field to level, for the fields that hold one.
    levels: Mapping[str, str] | None = None
    #: The chosen topics: a list, or the one comma-joined string a form input
    #: may store instead. ``None`` is a reader with no such field.
    topics: tuple[str, ...] | str | None = None

    def holds(self, atom: Atom) -> bool:
        """Whether one test holds for this reader, as the template engine decides it."""
        if atom.kind == "tag":
            return atom.key in self.tags
        if atom.kind == "no-tag":
            return atom.key not in self.tags
        level = (self.levels or {}).get(atom.key)
        if atom.kind == "level":
            return level == atom.value
        if atom.kind == "no-level":
            return not level
        if atom.kind == "topic":
            return self.topics is not None and atom.key in self.topics
        return not self.topics

    def sees(self, condition: Condition) -> bool:
        """Whether the reader is shown a block under ``condition``."""
        return any(all(self.holds(atom) for atom in term) for term in condition)


@dataclass(frozen=True)
class Part:
    """One conditional piece of the body: the condition, and the Markdown it shows."""

    condition: Condition
    markdown: str
    #: What the piece is, for a reviewer told that no persona reaches it.
    label: str


@dataclass(frozen=True)
class CaseBlock:
    """One case under one docket type, as the draft carries it."""

    case_id: str
    stage: Stage
    caption: str
    docket_number: str | None
    brief: str | None
    #: The score the ranking uses: the mean ``big_case_score`` of the case's counted
    #: forward forecasts. Never shown.
    stakes: float | None
    #: What the Court did or received in the week, in the reader's words.
    #: Empty for a case whose only item is a forecast.
    said: tuple[str, ...]
    #: The forecast lines, each one event's forecasts.
    forecasts: tuple[str, ...]
    #: The case's committed topic label, ``None`` where it has none yet.
    topic: str | None
    #: Whether the case is in its type's quota, not carried only as a topic's extra.
    in_quota: bool
    #: Whether the AI-cases section of the same email lists the case.
    also_ai: bool = False
    #: Whether the Court decided the case in the week other than the type's
    #: usual way (a grant, a reversal).
    unusual: bool = False

    @property
    def big(self) -> bool:
        """Whether a reader on ``biggest`` is shown the case.

        A grant or a reversal is one of the biggest whatever its score.
        """
        return self.unusual or (self.stakes is not None and self.stakes >= BIG_CUT)

    def condition(self) -> Condition:
        """Who is shown the block (the rules in the module docstring)."""
        key = LEVEL_KEYS[self.stage]
        levels: list[tuple[Atom, ...]] = [(Atom("level", key, EVERYTHING),)]
        if self.big:
            levels += [(Atom("level", key, BIGGEST),), (Atom("no-level", key),)]
        topics: list[tuple[Atom, ...]]
        if self.topic is None:
            topics = [()]
        elif self.topic == UNCLASSIFIABLE:
            topics = [(NO_TOPICS,)]
        else:
            topics = [(Atom("topic", self.topic),)]
            if self.in_quota:
                topics.append((NO_TOPICS,))
        extra: tuple[Atom, ...] = ()
        if not self.said:
            extra += (HAS_FORECASTS,)
        if self.also_ai:
            extra += (NO_AI,)
        return simplify((*level, *topic, *extra) for level, topic in product(levels, topics))


@dataclass(frozen=True)
class TypeSection:
    """One docket type's part of the draft."""

    stage: Stage
    blocks: tuple[CaseBlock, ...]
    #: How many of the type's cases had something to show in the week,
    #: whether or not the draft carries them.
    total: int
    #: The week's decisions of the type over every case the ledger follows:
    #: how many, and how many of them were the type's usual one.
    decided: int
    usual: int


@dataclass(frozen=True)
class ChoicesEmail:
    """One week's email, narrowed by choice, ready to render."""

    week: str
    start: date  # Monday
    end: date  # Sunday, inclusive
    types: tuple[TypeSection, ...]
    next_conference: date | None
    #: The AI-cases section's cut update, the whole update its count is taken
    #: over, and how many cases the cut left out. ``None`` in a quiet week.
    ai_cases: tuple[AiCasesUpdate, AiCasesUpdate, int] | None

    @property
    def empty(self) -> bool:
        """No case block and no AI-cases section: a week with no email."""
        return not self.types and self.ai_cases is None


def topic_labels(data_root: Path) -> dict[Stage, Mapping[str, str]]:
    """Each docket type's case-to-topic labels, from the committed labels files.

    Cert and merits read the petition labels, from the questions presented
    where the petition has such a label and from its docket otherwise, and
    interim reads the application labels. A file that is absent, or records a
    run below its publication gate, contributes no label, so its cases read as
    not yet labeled.
    """

    def labels_of(
        path: Path,
        model: type[QpTopicLabels | QpTopicApplicationLabels | QpTopicPetitionDocketLabels],
    ) -> dict[str, str]:
        if not path.is_file():
            return {}
        read = read_model(path, model)
        if not read.agreement.gate_passed:
            return {}
        return {entry.case_id: entry.label for entry in read.entries}

    frames = [
        # Read first, so a label read from the questions presented replaces one
        # read from the same petition's docket.
        labels_of(qp_topics.petition_docket_labels_path(data_root), QpTopicPetitionDocketLabels),
        labels_of(qp_topics.labels_path(data_root), QpTopicLabels),
        labels_of(qp_topics.application_labels_path(data_root), QpTopicApplicationLabels),
    ]
    petitions = {**frames[0], **frames[1]}
    applications = frames[2]
    return {Stage.cert: petitions, Stage.merits: petitions, Stage.interim: applications}


def _forecast_line(item: EventItem, lead: str, repo_url: str) -> str:
    when = MOMENT_WORDS.get(item.moment) if item.moment is not None else None
    chance = CHANCE_OF.get(item.stage, "the outcome") if item.stage is not None else "the outcome"
    numbers = " · ".join(
        f"{display_name(forecast.predictor_id)} {percent(forecast.probability)}"
        for forecast in item.forecasts
    )
    return (
        f"- {lead}{f' {when}' if when else ''}. Chance of {chance}: {numbers} "
        f"([ledger]({repo_url}/{item.event_path}))"
    )


@dataclass
class _Found:
    """What the week holds on one case under one docket type, while it is collected."""

    caption: str
    docket_number: str | None
    brief: str | None
    decided: list[str]
    actions: list[str]
    filed: bool
    forecasts: list[str]
    #: Whether a decision of the week is other than the type's usual one (a
    #: grant, a reversal), which a reader should not miss for a higher score.
    unusual: bool = False


def _rank(case_id: str, found: _Found, stakes: Mapping[str, float]) -> tuple[Any, ...]:
    score = stakes.get(case_id)
    return (not found.unusual, score is None, -(score or 0.0), found.caption.casefold(), case_id)


def _type_sections(
    data_root: Path,
    court: CourtUpdate,
    forecasts: PublicUpdate,
    stakes: Mapping[str, float],
    labels: Mapping[Stage, Mapping[str, str]],
    also_ai: Collection[str],
    repo_url: str,
) -> tuple[TypeSection, ...]:
    found: dict[tuple[str, Stage], _Found] = {}

    def at(case_id: str, stage: Stage, caption: str, number: str | None) -> _Found:
        key = (case_id, stage)
        if key not in found:
            docket_id = int(case_id.split("/", 1)[1])
            brief = in_brief(data_root, docket_id, court.end)
            found[key] = _Found(caption, number, brief, [], [], False, [])
        return found[key]

    for decision in court.decisions:
        case = decision.case
        if decision.stage in TYPES:
            held = at(case.case_id, decision.stage, case.caption, case.docket_number)
            held.decided.append(decision.words)
            held.unusual = held.unusual or not decision.usual
    for moment, heading in ACTION_HEADING.items():
        for action in court.actions:
            case = action.case
            if action.moment == moment and action.stage in TYPES:
                at(case.case_id, action.stage, case.caption, case.docket_number).actions.append(
                    heading
                )
    for filing in court.filings:
        case = filing.case
        if filing.stage in TYPES:
            at(case.case_id, filing.stage, case.caption, case.docket_number).filed = True
    resolved = {(item.case_id, item.event_id) for item in forecasts.resolved}
    listed = [(item, "Forecast made in advance,") for item in forecasts.resolved] + [
        (item, "New forecast")
        for item in forecasts.new
        if (item.case_id, item.event_id) not in resolved
    ]
    for item, lead in listed:
        if item.stage in TYPES and item.case_id.startswith("scotus/"):
            at(item.case_id, item.stage, item.caption, item.docket_number).forecasts.append(
                _forecast_line(item, lead, repo_url)
            )

    sections: list[TypeSection] = []
    for stage in TYPES:
        ranked = sorted(
            (
                (case_id, held)
                for (case_id, held_stage), held in found.items()
                if held_stage == stage
            ),
            key=lambda pair: _rank(pair[0], pair[1], stakes),
        )
        if not ranked:
            continue
        by_score = sorted(ranked, key=lambda pair: _rank(pair[0], pair[1], stakes)[1:])
        decided_unusually = [case_id for case_id, held in ranked if held.unusual]
        quota = {case_id for case_id, _ in by_score[:TYPE_QUOTA]}
        quota.update(decided_unusually[:TYPE_QUOTA])
        carried = set(quota)
        for topic in TOPICS:
            of_topic = [case_id for case_id, _ in ranked if labels[stage].get(case_id) == topic]
            carried.update(of_topic[:TOPIC_EXTRA])
        blocks = tuple(
            CaseBlock(
                case_id=case_id,
                stage=stage,
                caption=held.caption,
                docket_number=held.docket_number,
                brief=held.brief,
                stakes=stakes.get(case_id),
                said=tuple(held.decided + held.actions + ([_FILED] if held.filed else [])),
                forecasts=tuple(held.forecasts),
                topic=labels[stage].get(case_id),
                in_quota=case_id in quota,
                also_ai=case_id in also_ai,
                unusual=held.unusual,
            )
            for case_id, held in ranked
            if case_id in carried
        )
        decisions = [d for d in court.decisions if d.stage == stage]
        sections.append(
            TypeSection(
                stage=stage,
                blocks=blocks,
                total=len(ranked),
                decided=len(decisions),
                usual=sum(1 for d in decisions if d.usual),
            )
        )
    return tuple(sections)


def build_choices_email(
    data_root: Path,
    week: str,
    watchlist: AiWatchlist | None,
    *,
    repo_url: str = REPO_TREE_URL,
    at_the_court: Mapping[str, str] | None = None,
) -> ChoicesEmail:
    """Collect one ISO week's case blocks and AI-cases section from the committed data.

    ``at_the_court`` maps a Supreme Court case id to the watchlist case it is
    the petition of. A case in it is hidden from its docket type for a reader
    carrying the AI-cases tag, in a week whose AI-cases section lists that
    watchlist case. The pairs are the caller's to give: the watchlist never
    names a Supreme Court docket, and no committed record links the two.
    """
    start, end = week_bounds(week)
    whole = build_ai_cases_update(data_root, start, end, watchlist)
    ai_cases: tuple[AiCasesUpdate, AiCasesUpdate, int] | None = None
    also_ai: set[str] = set()
    if not whole.empty:
        cut, left = capped(whole, AI_LIMIT)
        ai_cases = (cut, whole, left)
        listed = set(case_names(cut))
        also_ai = {case_id for case_id, name in (at_the_court or {}).items() if name in listed}
    court = build_court_update(data_root, week)
    types = _type_sections(
        data_root,
        court,
        build_public_update(data_root, week),
        case_stakes(data_root),
        topic_labels(data_root),
        also_ai,
        repo_url,
    )
    return ChoicesEmail(
        week=week,
        start=start,
        end=end,
        types=types,
        next_conference=court.next_conference if types else None,
        ai_cases=ai_cases,
    )


def choices_email_subject(email: ChoicesEmail) -> str:
    """The email's subject: the combined weekly email's, one per ISO week."""
    start, end = email.start, email.end
    span = f"{start:%B} {start.day} \N{EN DASH} {end:%B} {end.day}, {end.year}"
    return f"FedCourtsAI weekly update: {span}"


def _case_paragraph(block: CaseBlock) -> str:
    number = f" (No. {block.docket_number})" if block.docket_number else ""
    happened = f" — {'; '.join(block.said)}." if block.said else "."
    brief = f" {escape_text(block.brief)}" if block.brief else ""
    url = docket_page_url(block.docket_number) if block.docket_number else None
    link = f" ([docket]({url}))" if url else ""
    return f"**{escape_text(block.caption)}**{number}{happened}{brief}{link}"


def _count_line(section: TypeSection) -> str | None:
    labels = COUNT_LABEL.get(section.stage)
    if labels is None or not section.decided:
        return None
    singular = _TYPE_NOUN[section.stage][0]
    verb = "was" if section.decided == 1 else "were"
    return (
        f"Across every {singular} FedCourtsAI follows, {section.decided} {verb} decided this "
        f"week: {section.usual} {labels[0]}, {section.decided - section.usual} {labels[1]}."
    )


def _total_line(section: TypeSection, url: str) -> str:
    """How many cases the type had in the week, for a type the quota cut."""
    nouns = _TYPE_NOUN[section.stage]
    return (
        f"This week {section.total} {nouns[1]} had activity, more than this email lists. "
        f"The week's forecasts are all on [fedcourts.ai]({url})."
    )


def _left_out_line(count: int) -> str:
    noun = "AI case" if count == 1 else "AI cases"
    return f"{count} more {noun} this week: [the daily records]({_AI_RECORDS_URL})."


def email_parts(email: ChoicesEmail) -> list[Part]:
    """The body's conditional pieces, in order.

    Every piece is one flat condition and the Markdown it shows. A heading or
    footer that belongs to several blocks carries the condition that holds
    when any of them is shown, so no reader gets a heading over nothing.
    """
    if email.empty:
        raise ValueError("a weekly email with no case and no AI-cases section has no body")
    parts: list[Part] = []
    court_conditions: list[Condition] = []
    forecast_conditions: list[Condition] = []
    cert_forecasts = False
    type_parts: list[Part] = []
    for section in email.types:
        heading = _TYPE_HEADING[section.stage]
        conditions = [block.condition() for block in section.blocks]
        shown = any_of(conditions)
        court_conditions.append(shown)
        count = _count_line(section)
        opening = f"## {heading}" + (f"\n\n{count}" if count else "")
        type_parts.append(Part(shown, opening, f"the heading of {heading}"))
        for block, condition in zip(section.blocks, conditions, strict=True):
            where = f"{block.caption} under {heading}"
            paragraph = _case_paragraph(block)
            lines = "\n".join(block.forecasts)
            with_forecasts = with_atom(condition, HAS_FORECASTS)
            if not block.forecasts:
                type_parts.append(Part(condition, paragraph, where))
            elif with_forecasts == condition:
                type_parts.append(Part(condition, f"{paragraph}\n\n{lines}", where))
            else:
                type_parts.append(Part(condition, paragraph, where))
                type_parts.append(Part(with_forecasts, lines, f"the forecasts on {where}"))
            if block.forecasts:
                forecast_conditions.append(with_forecasts)
                cert_forecasts = cert_forecasts or section.stage == Stage.cert
        if section.total > sum(1 for block in section.blocks if block.in_quota):
            line = _total_line(section, site_update_url(email.week))
            type_parts.append(Part(shown, line, f"the week's count under {heading}"))
    if email.types:
        any_court = any_of(court_conditions)
        parts.append(Part(any_court, f"# {_SCOTUS_HEADING}", "the Supreme Court heading"))
        parts += type_parts
        closing: list[str] = []
        if email.next_conference is not None:
            day = email.next_conference
            closing.append(
                f"The Court's next scheduled conference is {day:%A}, {day:%B} {day.day}, "
                f"{day.year}."
            )
        closing += ["---", COURT_FOOTER]
        parts.append(Part(any_court, "\n\n".join(closing), "the Supreme Court footer"))
        if forecast_conditions:
            note = STAGE_NOTE.get(Stage.cert, "") if cert_forecasts else ""
            parts.append(
                Part(any_of(forecast_conditions), FORECASTS_FOOTER + note, "the forecasts footer")
            )
    if email.ai_cases is not None:
        cut, whole, left = email.ai_cases
        left_out = _left_out_line(left) if left else None
        body = render_ai_cases_update(cut, title=False, counted=whole, note=left_out).strip("\n")
        parts.append(Part(((HAS_AI,),), f"# {_AI_HEADING}\n\n{body}", "the AI-cases section"))
    return parts


_OPEN: Final = "{{% if {condition} %}}"
_CLOSE: Final = "{% endif %}"
_ANY_TAG: Final = re.compile(r"\{%.*?%\}", re.DOTALL)
_IF_TAG: Final = re.compile(r"^\{% if (.+) %\}$")
_STRAY_MARKS: Final = ("{{", "}}", "{%", "%}", "{#", "#}")


def render_choices_email(email: ChoicesEmail) -> str:
    """The email body: every piece inside its condition.

    Raises :class:`ValueError` when the finished body is not the template this
    module means to write (:func:`template_problems`), so a caller cannot post
    one that would reach a reader broken.
    """
    parts = email_parts(email)
    lines: list[str] = []
    for part in parts:
        lines += [
            _OPEN.format(condition=condition_text(part.condition)),
            "",
            neutralize(part.markdown).strip("\n"),
            "",
            _CLOSE,
            "",
        ]
    body = "\n".join(lines)
    problems = template_problems(body, [part.condition for part in parts])
    if problems:
        raise ValueError("the weekly email's template is malformed: " + "; ".join(problems))
    return body


def _conditions(body: str) -> tuple[list[Condition | None], list[str]]:
    """Each ``if`` tag's condition in ``body``, in order, and the structural problems found."""
    problems: list[str] = []
    conditions: list[Condition | None] = []
    open_now = False
    position = 0
    for found in _ANY_TAG.finditer(body):
        text = found.group(0)
        if not open_now and body[position : found.start()].strip():
            problems.append("text outside every condition")
        position = found.end()
        opening = _IF_TAG.match(text)
        if opening is not None:
            if open_now:
                problems.append("a condition opens inside another")
            open_now = True
            condition = parse_condition(opening.group(1))
            if condition is None:
                problems.append(f"a condition this module does not write: {text[:80]!r}")
            conditions.append(condition)
        elif text == _CLOSE:
            if not open_now:
                problems.append("a closing tag with no condition open")
            open_now = False
        else:
            problems.append(f"an unexpected template tag: {text[:60]!r}")
    if open_now:
        problems.append("the last condition is never closed")
    elif body[position:].strip():
        problems.append("text outside every condition")
    return conditions, problems


def template_problems(body: str, expected: Sequence[Condition]) -> list[str]:
    """Each way ``body`` departs from one closed, flat block per condition in ``expected``.

    The body may hold only ``if`` tags spelling conditions of the six tests
    this module writes, each closed before the next opens, in the expected
    order, with no other template syntax anywhere (no variable, no comment, no
    filter, no half-written delimiter) and no text outside the conditions,
    which every reader would be shown.
    """
    conditions, problems = _conditions(body)
    if conditions != list(expected):
        problems.append(f"{len(conditions)} condition(s) that are not the {len(expected)} expected")
    rest = _ANY_TAG.sub("", body)
    problems += [f"a stray {mark!r}" for mark in _STRAY_MARKS if mark in rest]
    return problems


def render_for(body: str, reader: Reader) -> str:
    """What ``reader`` receives from ``body``; the empty string when no block shows.

    Evaluates only the conditions this module writes, so it is a reading aid
    for a body :func:`template_problems` passes, not a template engine.
    Raises :class:`ValueError` on a body that does not pass.
    """
    conditions, problems = _conditions(body)
    checked = [condition for condition in conditions if condition is not None]
    problems = problems or template_problems(body, checked)
    if problems:
        raise ValueError("; ".join(problems))
    kept: list[str] = []
    position = 0
    showing = False
    pending = iter(checked)
    for found in _ANY_TAG.finditer(body):
        if showing:
            kept.append(body[position : found.start()])
        showing = found.group(0) != _CLOSE and reader.sees(next(pending))
        position = found.end()
    text = re.sub(r"\n{3,}", "\n\n", "".join(kept)).strip("\n")
    return f"{text}\n" if text else ""


def audience(email: ChoicesEmail) -> Condition:
    """Who the email is addressed to: every reader shown at least one piece."""
    return any_of(part.condition for part in email_parts(email))


def audience_filter(condition: Condition, tag_ids: Mapping[str, str]) -> dict[str, Any]:
    """Buttondown's recipient filter for the subscribers ``condition`` holds for.

    One "and" group per alternative, joined by "or". ``tag_ids`` gives the
    Buttondown id of each tag a test names, the form a tag filter takes.
    Raises :class:`ValueError` on a tag with no id, since a filter without the
    rule would address readers the template hides the email from.
    """

    def rule(atom: Atom) -> dict[str, Any]:
        if atom.kind in ("tag", "no-tag"):
            tag = tag_ids.get(atom.key, "").strip()
            if not tag:
                raise ValueError(f"no tag id given for {atom.key}")
            operator = "contains" if atom.kind == "tag" else "not_contains"
            return {"field": "subscriber.tags", "operator": operator, "value": tag}
        if atom.kind == "level":
            field = f"subscriber.metadata.{atom.key}"
            return {"field": field, "operator": "equals", "value": atom.value}
        if atom.kind == "no-level":
            field = f"subscriber.metadata.{atom.key}"
            return {"field": field, "operator": "is_empty", "value": ""}
        field = f"subscriber.metadata.{TOPICS_KEY}"
        if atom.kind == "topic":
            return {"field": field, "operator": "contains", "value": atom.key}
        return {"field": field, "operator": "is_empty", "value": ""}

    groups = [
        {"filters": [rule(atom) for atom in term], "groups": [], "predicate": "and"}
        for term in condition
    ]
    return {"filters": [], "groups": groups, "predicate": "or"}


def _levels(level: str, *types: Stage) -> dict[str, str]:
    """Every type at ``none`` except ``types`` (all of them when none is named), at ``level``."""
    chosen = types or TYPES
    return {LEVEL_KEYS[stage]: (level if stage in chosen else NONE) for stage in TYPES}


def personas(email: ChoicesEmail) -> list[tuple[str, Reader]]:
    """The readers a reviewer reads, each a name and its choices.

    The no-choices reader, the new sign-up's starting choices, everything with
    and without forecasts and the AI-cases section, each docket type alone at
    ``everything`` and at ``biggest``, each topic the week's blocks carry
    alone, and the AI-cases section alone.
    """
    forecasts = frozenset({FORECASTS_TAG})
    both = frozenset({FORECASTS_TAG, AI_CASES_TAG})
    readers: list[tuple[str, Reader]] = [
        ("No stored choices, forecasts on", Reader(forecasts)),
        (
            "New sign-up: biggest only on each type, forecasts on",
            Reader(forecasts, _levels(BIGGEST)),
        ),
        ("Everything, forecasts on, AI cases on", Reader(both, _levels(EVERYTHING))),
        ("Everything, forecasts off, AI cases off", Reader(frozenset(), _levels(EVERYTHING))),
    ]
    for section in email.types:
        heading = _TYPE_HEADING[section.stage]
        for level in (EVERYTHING, BIGGEST):
            readers.append(
                (
                    f"{heading} only, {level}, forecasts on",
                    Reader(forecasts, _levels(level, section.stage)),
                )
            )
    carried = {block.topic for section in email.types for block in section.blocks}
    for topic in TOPICS:
        if topic in carried:
            readers.append(
                (
                    f"Everything, topic {topic} only, forecasts on",
                    Reader(forecasts, _levels(EVERYTHING), (topic,)),
                )
            )
    if email.ai_cases is not None:
        readers.append(("AI cases only", Reader(frozenset({AI_CASES_TAG}), _levels(NONE))))
    return readers


def unreached(email: ChoicesEmail) -> list[str]:
    """The pieces of the body that no persona is shown, by what each is."""
    readers = [reader for _, reader in personas(email)]
    return [
        part.label
        for part in email_parts(email)
        if not any(reader.sees(part.condition) for reader in readers)
    ]


def render_personas(email: ChoicesEmail) -> str:
    """The email as each persona receives it, one collapsed block per persona.

    Markdown for a run summary or a terminal: the reviewer opens the block for
    a kind of subscriber and reads that subscriber's email.
    """
    body = render_choices_email(email)
    lines = [f"### What each kind of subscriber receives: {choices_email_subject(email)}", ""]
    for name, reader in personas(email):
        rendered = render_for(body, reader).rstrip("\n")
        lines += [
            f"<details><summary>{name}</summary>",
            "",
            rendered or "*No email this week: nothing this reader chose had activity.*",
            "",
            "</details>",
            "",
        ]
    return "\n".join(lines)


def parse_reader(spec: str) -> Reader:
    """A reader from a command-line spelling of their choices.

    Comma-separated ``name=value`` pairs: ``cert``, ``interim`` and ``merits``
    take a level, and ``topics`` and ``tags`` take names joined by ``+``. A
    name left out is a choice the reader never stored. Raises
    :class:`ValueError` on a name, a level or a topic that is not one of these.
    """
    levels: dict[str, str] = {}
    topics: tuple[str, ...] | None = None
    tags: frozenset[str] = frozenset()
    types = {stage.value: stage for stage in TYPES}
    for pair in (piece.strip() for piece in spec.split(",") if piece.strip()):
        name, _, value = pair.partition("=")
        values = tuple(v.strip() for v in value.split("+") if v.strip())
        if name in types:
            if value not in LEVELS:
                raise ValueError(f"{name} takes one of {', '.join(LEVELS)}, not {value!r}")
            levels[LEVEL_KEYS[types[name]]] = value
        elif name == "topics":
            unknown = [topic for topic in values if topic not in TOPICS]
            if unknown:
                raise ValueError(f"not a topic: {', '.join(unknown)}")
            topics = values
        elif name == "tags":
            tags = frozenset(values)
        else:
            raise ValueError(f"not a choice: {name!r} (cert, interim, merits, topics, tags)")
    return Reader(tags, levels or None, topics)
