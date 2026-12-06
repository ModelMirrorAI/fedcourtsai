"""One weekly email for the whole list, each section shown to the readers who chose it.

The Court update, the forecasts update and the AI-cases update each have a
renderer of their own and a Buttondown tag a subscriber ticks to receive it.
This module composes the three bodies into **one** email body whose sections
are wrapped in a template condition on the recipient's tags, so a reader who
ticked every box gets one email a week rather than three, and a reader who
ticked one gets exactly that feed's section. The section renderers stay the
source of each section's content; nothing here restates a case.

Buttondown evaluates the body as a template for each recipient, which shapes
four rules:

* **The pipeline writes one draft and never reads the list.** Which sections a
  reader sees is decided by Buttondown from that reader's tags when the email
  is sent. The conditions name tags, the only subscriber fact used.
* **Only this module writes this body's template syntax.** A section's body is rendered
  from committed data and model-written sentences, so every template delimiter
  in it is neutralized (:func:`neutralize`) before the conditions go around
  it. Buttondown accepts a malformed template when a draft is created and can
  deliver an unknown tag as literal text, so :func:`template_problems` checks
  the finished body here: it holds exactly the expected condition blocks, each
  closed, and no other template syntax.
* **A section with nothing to say is left out, and so is its audience.** The
  email is addressed to the subscribers carrying the tag of at least one
  section it holds (:attr:`WeeklyEmail.tags`), so no reader receives an email
  whose every section is hidden from them. A quiet week on the AI watchlist
  leaves that section out rather than sending a note that nothing happened,
  and a week with no section at all makes no email.
* **What a reader gets is read from personas.** The person pressing send sees
  the template, not each rendering, so :func:`render_for` evaluates the body
  for a given set of tags, exactly the conditions this module writes, and
  :func:`render_personas` lays out the rendering for each tag alone and for all
  of them.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Final

from .ai_cases_update import build_ai_cases_update, render_ai_cases_update
from .ai_watchlist import AiWatchlist
from .court_update import build_court_update, render_court_update
from .public_update import EMAIL_TOP, build_public_update, render_public_update, week_bounds

#: The tag a subscriber ticks for each section, by the name Buttondown shows.
COURT_TAG: Final = "weekly-scotus"
FORECASTS_TAG: Final = "scotus-predictions"
AI_CASES_TAG: Final = "ai-cases"

#: Every section's tag, in the order the sections appear.
SECTION_TAGS: Final = (COURT_TAG, FORECASTS_TAG, AI_CASES_TAG)

_HEADINGS: Final = {
    COURT_TAG: "This week at the Supreme Court",
    FORECASTS_TAG: "Supreme Court forecasts",
    AI_CASES_TAG: "AI cases in federal court",
}

#: A tag name this module will write into a condition: nothing that could end
#: the quoted string or the template tag around it.
_TAG_NAME: Final = re.compile(r"^[a-z0-9][a-z0-9-]*$")

_OPEN: Final = '{{% if "{tag}" in subscriber.tags %}}'
_CLOSE: Final = "{% endif %}"

#: Any template tag, and the one opening form this module writes.
_ANY_TAG: Final = re.compile(r"\{%.*?%\}", re.DOTALL)
_OPEN_TAG: Final = re.compile(r'^\{% if "([a-z0-9][a-z0-9-]*)" in subscriber\.tags %\}$')

#: What is left after every well-formed tag is taken out and must not be there.
_STRAY_MARKS: Final = ("{{", "}}", "{%", "%}", "{#", "#}")


@dataclass(frozen=True)
class Section:
    """One feed's part of the email: the tag that shows it, and its Markdown."""

    tag: str
    heading: str
    body: str


@dataclass(frozen=True)
class WeeklyEmail:
    """One week's combined email, ready to render."""

    week: str
    start: date  # Monday
    end: date  # Sunday, inclusive
    sections: tuple[Section, ...]

    @property
    def empty(self) -> bool:
        """No feed had anything to report: a week with no email."""
        return not self.sections

    @property
    def tags(self) -> tuple[str, ...]:
        """The tags of the sections present, which is the email's audience."""
        return tuple(section.tag for section in self.sections)


def build_weekly_email(data_root: Path, week: str, watchlist: AiWatchlist | None) -> WeeklyEmail:
    """Compose the week's sections from the three feeds, leaving out a quiet one."""
    start, end = week_bounds(week)
    sections: list[Section] = []
    court = build_court_update(data_root, week)
    if not court.empty:
        body = render_court_update(court, title=False, forecasts_note=False)
        sections.append(Section(COURT_TAG, _HEADINGS[COURT_TAG], body))
    forecasts = build_public_update(data_root, week)
    if not forecasts.empty:
        body = render_public_update(forecasts, title=False, top=EMAIL_TOP)
        sections.append(Section(FORECASTS_TAG, _HEADINGS[FORECASTS_TAG], body))
    ai_cases = build_ai_cases_update(data_root, start, end, watchlist)
    if not ai_cases.empty:
        body = render_ai_cases_update(ai_cases, title=False)
        sections.append(Section(AI_CASES_TAG, _HEADINGS[AI_CASES_TAG], body))
    return WeeklyEmail(week=week, start=start, end=end, sections=tuple(sections))


def weekly_email_subject(email: WeeklyEmail) -> str:
    """The email's subject: one per ISO week."""
    start, end = email.start, email.end
    span = f"{start:%B} {start.day} \N{EN DASH} {end:%B} {end.day}, {end.year}"
    return f"FedCourtsAI weekly update: {span}"


def neutralize(text: str) -> str:
    """Rewrite every template delimiter in ``text`` so it reads as plain characters.

    A brace next to a brace, a percent sign or a number sign is replaced by its
    character reference, which Markdown renders as the brace it stands for
    (outside a code span, where it stays as written) and the template engine
    does not read as syntax.
    """
    text = re.sub(r"\{(?=[{%#])", "&#123;", text)
    return re.sub(r"(?<=[}%#])\}", "&#125;", text)


def render_weekly_email(email: WeeklyEmail) -> str:
    """The email body: each section inside a condition on its tag.

    Raises :class:`ValueError` when the finished body is not the template this
    module means to write (:func:`template_problems`), so a caller cannot post
    one that would reach a reader broken.
    """
    if email.empty:
        raise ValueError("a weekly email with no section has no body")
    lines: list[str] = []
    for section in email.sections:
        if not _TAG_NAME.match(section.tag):
            raise ValueError(f"{section.tag!r} is not a tag name a condition can carry")
        lines += [
            _OPEN.format(tag=section.tag),
            "",
            f"# {section.heading}",
            "",
            neutralize(section.body).strip("\n"),
            "",
            _CLOSE,
            "",
        ]
    body = "\n".join(lines)
    problems = template_problems(body, email.tags)
    if problems:
        raise ValueError("the weekly email's template is malformed: " + "; ".join(problems))
    return body


def template_problems(body: str, tags: Sequence[str]) -> list[str]:
    """Each way ``body`` departs from one closed condition block per tag in ``tags``.

    The body may hold only the opening form this module writes and its closing
    tag, alternating, one pair per expected tag in order, no other template
    syntax anywhere (no variable, no comment, no half-written delimiter), and
    no text outside the conditions, which every reader would be shown.
    """
    problems: list[str] = []
    opened: str | None = None
    seen: list[str] = []
    position = 0
    for found in _ANY_TAG.finditer(body):
        text = found.group(0)
        if opened is None and body[position : found.start()].strip():
            problems.append("text outside every condition")
        position = found.end()
        opening = _OPEN_TAG.match(text)
        if opening is not None:
            if opened is not None:
                problems.append(f"a condition on {opening.group(1)!r} opens inside another")
            opened = opening.group(1)
            seen.append(opened)
        elif text == _CLOSE:
            if opened is None:
                problems.append("a closing tag with no condition open")
            opened = None
        else:
            problems.append(f"an unexpected template tag: {text[:60]!r}")
    if opened is not None:
        problems.append(f"the condition on {opened!r} is never closed")
    elif body[position:].strip():
        problems.append("text outside every condition")
    if seen != list(tags):
        problems.append(f"conditions on {seen}, expected {list(tags)}")
    rest = _ANY_TAG.sub("", body)
    problems += [f"a stray {mark!r}" for mark in _STRAY_MARKS if mark in rest]
    return problems


def render_for(body: str, tags: Collection[str]) -> str:
    """What a reader carrying ``tags`` receives from ``body``.

    Evaluates only the conditions this module writes, so it is a reading aid
    for a body :func:`template_problems` passes, not a template engine.
    Raises :class:`ValueError` on a body that does not pass.
    """
    tags = frozenset([tags] if isinstance(tags, str) else tags)
    declared = [m.group(1) for m in map(_OPEN_TAG.match, _ANY_TAG.findall(body)) if m is not None]
    problems = template_problems(body, declared)
    if problems:
        raise ValueError("; ".join(problems))
    kept: list[str] = []
    position = 0
    showing = True
    for found in _ANY_TAG.finditer(body):
        if showing:
            kept.append(body[position : found.start()])
        opening = _OPEN_TAG.match(found.group(0))
        showing = opening.group(1) in tags if opening is not None else True
        position = found.end()
    kept.append(body[position:])
    return re.sub(r"\n{3,}", "\n\n", "".join(kept)).strip("\n") + "\n"


def personas(email: WeeklyEmail) -> list[tuple[str, ...]]:
    """The tag sets a reviewer reads: each section's tag alone, then all of them."""
    alone = [(tag,) for tag in email.tags]
    return alone + ([email.tags] if len(email.tags) > 1 else [])


def render_personas(email: WeeklyEmail) -> str:
    """The email as each persona receives it, one collapsed block per persona.

    Markdown for a run summary or a terminal: the reviewer opens the block for
    a kind of subscriber and reads that subscriber's email.
    """
    body = render_weekly_email(email)
    lines = [f"### What each kind of subscriber receives: {weekly_email_subject(email)}", ""]
    for persona in personas(email):
        lines += [
            f"<details><summary>Subscribed to: {', '.join(persona)}</summary>",
            "",
            render_for(body, persona).rstrip("\n"),
            "",
            "</details>",
            "",
        ]
    return "\n".join(lines)
