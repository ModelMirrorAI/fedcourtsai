"""The weekly email narrowed by choice: a condition per case, read back per reader."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import date, datetime, timedelta
from itertools import product
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from fedcourtsai import weekly_choices
from fedcourtsai.ai_activity import ACTIVITY_DIR
from fedcourtsai.ai_cases_update import (
    AiCasesUpdate,
    CaseIntro,
    StateCaseItems,
    capped,
    case_names,
    render_ai_cases_update,
)
from fedcourtsai.ai_watchlist import StateRegisterEntry
from fedcourtsai.buttondown import (
    API_KEY_ENV,
    NO_ARCHIVE,
    ButtondownError,
    post_draft_for_filter,
    same_audience,
)
from fedcourtsai.cli import app
from fedcourtsai.schemas import (
    AiCaseActivity,
    AiCaseActivityEntry,
    Disposition,
    EventKind,
    Moment,
    Stage,
)
from fedcourtsai.serialize import write_json
from fedcourtsai.weekly_choices import (
    AI_LIMIT,
    BIG_CUT,
    BIGGEST,
    EVERYTHING,
    HAS_AI,
    HAS_FORECASTS,
    LEVEL_KEYS,
    NO_AI,
    NO_TOPICS,
    NONE,
    TOPIC_EXTRA,
    TOPICS,
    TYPE_QUOTA,
    Atom,
    CaseBlock,
    ChoicesEmail,
    Condition,
    Reader,
    any_of,
    audience,
    audience_filter,
    build_choices_email,
    condition_text,
    email_parts,
    parse_condition,
    parse_reader,
    personas,
    render_choices_email,
    render_for,
    render_personas,
    simplify,
    template_problems,
    unreached,
)
from fedcourtsai.weekly_email import AI_CASES_TAG, FORECASTS_TAG

from .test_buttondown import FakeButtondown, _client, _no_sleep
from .test_court_update import _event, _outcome, _stakes
from .test_public_update import _base, _forecast, _week_of

runner = CliRunner()

TAG_IDS = {FORECASTS_TAG: "id_forecasts", AI_CASES_TAG: "id_ai"}
ARRIVAL = "evt-petition-arrival-disposition"
APPLICATION = "evt-motion-disposition"


def _early_in_a_week() -> datetime:
    """An instant inside the frozen window with two later days left in its ISO week.

    The frozen window opens on whatever weekday the newest registration was
    stamped, and a test that decides a case two days after its forecast needs
    both days in one week.
    """
    base = _base()
    late = base.isoweekday() - 5
    return base + timedelta(days=8 - base.isoweekday()) if late > 0 else base


def _levels(**levels: str) -> dict[str, str]:
    return {LEVEL_KEYS[Stage(name)]: level for name, level in levels.items()}


def _everything(*tags: str, topics: tuple[str, ...] | str | None = None) -> Reader:
    return Reader(
        frozenset(tags), _levels(cert=EVERYTHING, interim=EVERYTHING, merits=EVERYTHING), topics
    )


def _block(**changes: Any) -> CaseBlock:
    fields: dict[str, Any] = {
        "case_id": "scotus/1",
        "stage": Stage.cert,
        "caption": "Alpha v. Beta",
        "docket_number": None,
        "brief": None,
        "stakes": 0.9,
        "said": ("Newly filed",),
        "forecasts": (),
        "topic": "tax",
        "in_quota": True,
    }
    return CaseBlock(**{**fields, **changes})


def _filed(data: Path, docket: int, title: str, *, score: float | None, on: date) -> None:
    """A petition filed in the week, with one forecast carrying a stakes read."""
    _event(data, docket, title, ARRIVAL, moment=Moment.arrival, opened_at=on)
    if score is not None:
        _stakes(data, docket, score, ARRIVAL)


def _labels(monkeypatch: pytest.MonkeyPatch, petitions: Mapping[str, str]) -> None:
    labels = {Stage.cert: petitions, Stage.merits: petitions, Stage.interim: {}}
    monkeypatch.setattr(weekly_choices, "topic_labels", lambda _root: labels)


def _matches(filters: Mapping[str, Any], reader: Reader, tag_ids: Mapping[str, str]) -> bool:
    """Whether a filter tree selects ``reader``, read as its operators' names say."""
    names = {tag_id: name for name, tag_id in tag_ids.items()}

    def rule(leaf: Mapping[str, str]) -> bool:
        field, operator, value = leaf["field"], leaf["operator"], leaf["value"]
        if field == "subscriber.tags":
            return (names[value] in reader.tags) == (operator == "contains")
        key = field.removeprefix("subscriber.metadata.")
        stored = reader.topics if key == "topics" else (reader.levels or {}).get(key)
        if operator == "is_empty":
            return not stored
        if operator == "equals":
            return stored == value
        assert operator == "contains"
        return stored is not None and value in stored

    def group(node: Mapping[str, Any]) -> bool:
        results = [rule(leaf) for leaf in node["filters"]] + [group(g) for g in node["groups"]]
        return all(results) if node["predicate"] == "and" else any(results)

    return group(filters)


def _readers() -> list[Reader]:
    """A grid of readers: every level mix a block can tell apart, topics both ways, tags."""
    readers = []
    levels = [None, EVERYTHING, BIGGEST, NONE]
    topic_choices: list[tuple[str, ...] | str | None] = [
        None,
        (),
        "",
        ("tax",),
        "tax",
        ("tax", "immigration"),
        "tax,immigration",
        ("firearms",),
    ]
    tags = [(), (FORECASTS_TAG,), (AI_CASES_TAG,), (FORECASTS_TAG, AI_CASES_TAG)]
    for cert, interim, topics, carried in product(levels, levels, topic_choices, tags):
        stored = {
            LEVEL_KEYS[stage]: level
            for stage, level in ((Stage.cert, cert), (Stage.interim, interim))
            if level is not None
        }
        stored[LEVEL_KEYS[Stage.merits]] = NONE
        readers.append(Reader(frozenset(carried), stored, topics))
    return readers


def test_the_topics_are_the_fifteen_and_none_is_part_of_another() -> None:
    """Membership is asked with ``in``, which a comma-joined string answers by substring."""
    assert len(TOPICS) == 15
    assert "unclassifiable" not in TOPICS
    for one, other in product(TOPICS, TOPICS):
        assert one == other or one not in other, (one, other)


def test_a_condition_reads_back_as_written_and_nothing_else_parses() -> None:
    condition: Condition = simplify(
        [
            (Atom("level", "cert_level", EVERYTHING), Atom("topic", "tax")),
            (Atom("no-level", "cert_level"), NO_TOPICS, HAS_FORECASTS),
            (HAS_AI,),
            (NO_AI, Atom("level", "merits_level", BIGGEST)),
        ]
    )
    text = condition_text(condition)
    assert parse_condition(text) == condition
    assert " and " in text
    assert " or " in text
    for strange in (
        "subscriber.email",
        'subscriber.metadata.cert_level != "none"',
        '"tax" in subscriber.metadata.topics|default:""',
        'subscriber.metadata.cert_level == "Every Thing"',
        '"x" in subscriber.tags or',
        "not subscriber.tags",
        '("x" in subscriber.tags)',
    ):
        assert parse_condition(strange) is None, strange


def test_simplify_drops_an_alternative_a_shorter_one_implies_and_refuses_an_empty_one() -> None:
    wide = (Atom("level", "cert_level", EVERYTHING),)
    narrow = (*wide, Atom("topic", "tax"))
    assert simplify([narrow, wide, narrow]) == (wide,)
    assert any_of([(narrow,), (wide,)]) == (wide,)
    with pytest.raises(ValueError, match="everyone"):
        simplify([()])


def test_a_level_shows_everything_or_the_biggest_and_a_missing_one_reads_as_biggest() -> None:
    big, small = _block(stakes=BIG_CUT).condition(), _block(stakes=BIG_CUT - 0.01).condition()
    unrated = _block(stakes=None).condition()
    for level, sees_big, sees_small in (
        (EVERYTHING, True, True),
        (BIGGEST, True, False),
        (NONE, False, False),
        (None, True, False),
        ("", True, False),
        ("unheard-of", False, False),
    ):
        reader = Reader(levels={} if level is None else _levels(cert=level))
        assert reader.sees(big) is sees_big, level
        assert reader.sees(small) is sees_small, level
        assert reader.sees(unrated) is sees_small, level
    # Another type's level decides nothing here.
    assert not Reader(levels=_levels(cert=NONE, interim=EVERYTHING)).sees(big)


def test_topics_narrow_the_quota_and_reach_the_extras_whichever_way_they_are_stored() -> None:
    quota = _block(topic="tax").condition()
    extra = _block(topic="tax", in_quota=False).condition()
    unlabeled = _block(topic=None).condition()
    placed_nowhere = _block(topic="unclassifiable").condition()
    for topics, sees_quota, sees_extra, sees_unplaced in (
        (None, True, False, True),
        ((), True, False, True),
        ("", True, False, True),
        (("tax",), True, True, False),
        ("tax", True, True, False),
        (("immigration", "tax"), True, True, False),
        ("immigration,tax", True, True, False),
        (("immigration",), False, False, False),
        ("immigration", False, False, False),
    ):
        reader = _everything(topics=topics)
        assert reader.sees(quota) is sees_quota, topics
        assert reader.sees(extra) is sees_extra, topics
        assert reader.sees(unlabeled), topics
        assert reader.sees(placed_nowhere) is sees_unplaced, topics


def test_a_forecast_only_case_needs_the_tag_and_an_ai_case_shows_once() -> None:
    only_forecasts = _block(said=(), forecasts=("- New forecast.",)).condition()
    assert not _everything().sees(only_forecasts)
    assert _everything(FORECASTS_TAG).sees(only_forecasts)
    twice = _block(also_ai=True).condition()
    assert _everything().sees(twice)
    assert not _everything(AI_CASES_TAG).sees(twice)


def test_the_draft_carries_a_quota_per_type_and_two_more_per_topic(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = tmp_path / "data"
    base = _early_in_a_week()
    day = base.date()
    week = _week_of(day)
    # Ten petitions, rated 0.95 downward; the two lowest and one unrated carry a topic.
    for index in range(10):
        _filed(data, 100 + index, f"Petition {index} v. State", score=0.95 - index * 0.05, on=day)
    _filed(data, 200, "Unrated v. State", score=None, on=day)
    # One application: a type of its own, whose quota the petitions cannot use.
    _event(
        data,
        300,
        "Applicant v. State",
        APPLICATION,
        kind=EventKind.motion,
        stage=Stage.interim,
        moment=Moment.arrival,
        opened_at=day,
    )
    _labels(
        monkeypatch,
        {
            "scotus/100": "tax",
            "scotus/107": "tax",
            "scotus/108": "tax",
            "scotus/109": "tax",
            "scotus/200": "immigration",
        },
    )
    email = build_choices_email(data, week, None)
    by_stage = {section.stage: section for section in email.types}
    cert = by_stage[Stage.cert]
    ids = [block.case_id for block in cert.blocks]
    quota = [f"scotus/{100 + index}" for index in range(TYPE_QUOTA)]
    # The quota in ranking order, then tax's second case and the one immigration case.
    assert ids == [*quota, "scotus/107", "scotus/200"]
    assert [block.in_quota for block in cert.blocks] == [True] * TYPE_QUOTA + [False, False]
    assert cert.total == 11
    assert TOPIC_EXTRA == 2
    assert len(by_stage[Stage.interim].blocks) == 1
    assert by_stage[Stage.interim].total == 1

    body = render_choices_email(email)
    assert template_problems(body, [part.condition for part in email_parts(email)]) == []
    everything = render_for(body, _everything())
    assert everything.count("Petition ") == TYPE_QUOTA
    assert "This week 11 petitions had activity, more than this email lists." in everything
    assert "[fedcourts.ai](https://fedcourts.ai/updates/" in everything
    assert "applications had activity" not in everything
    assert "Applicant v. State" in everything
    assert "Unrated v. State" not in everything
    for stored in (("tax",), "tax"):
        tax = render_for(body, _everything(topics=stored))
        # Tax's quota case and its extra, and the quota's unlabeled cases.
        assert "Petition 0 v. State" in tax
        assert "Petition 7 v. State" in tax
        assert "Petition 8 v. State" not in tax
        assert "Petition 1 v. State" in tax
        assert tax == render_for(body, _everything(topics=("tax",)))
    assert "Unrated v. State" in render_for(body, _everything(topics=("immigration",)))
    biggest = render_for(body, Reader(levels=_levels(cert=BIGGEST, interim=NONE, merits=NONE)))
    assert biggest.count("Petition ") == sum(1 for i in range(TYPE_QUOTA) if 0.95 - i * 0.05 >= 0.6)
    assert "Applicant" not in biggest
    assert unreached(email) == []


def test_a_grant_leads_the_ranking_whatever_its_score(tmp_path: Path) -> None:
    data = tmp_path / "data"
    base = _early_in_a_week()
    day = base.date()
    week = _week_of(day)
    later = day + timedelta(days=2)
    assert _week_of(later) == week
    # More higher-rated petitions with only a filing than the quota holds.
    for index in range(TYPE_QUOTA + 1):
        _filed(data, 100 + index, f"Petition {index} v. State", score=0.9 - index * 0.01, on=day)
    # A denial and a grant, both rated below every one of them.
    _event(data, 201, "Denied v. State")
    _forecast(data, 201, at=base, probability=0.1, big_case_score=0.3)
    _outcome(data, 201, on=later)
    _event(data, 202, "Granted v. State")
    _forecast(data, 202, at=base, probability=0.1, big_case_score=0.2)
    _outcome(data, 202, on=later, disposition=Disposition.granted)

    email = build_choices_email(data, week, None)
    cert = next(section for section in email.types if section.stage == Stage.cert)
    ids = [block.case_id for block in cert.blocks if block.in_quota]

    # The grant is first and takes no higher-scored case's place: the quota is
    # the seven highest by score and the grant. The denial ranks by its score.
    assert ids[0] == "scotus/202"
    assert ids[1:] == [f"scotus/{100 + index}" for index in range(TYPE_QUOTA)]
    assert "scotus/201" not in ids and "scotus/107" not in ids
    shown = render_for(render_choices_email(email), _everything())
    assert "**Granted v. State** — Granted: the Court will hear the case." in shown
    assert "Denied v. State" not in shown
    assert "This week 10 petitions had activity, more than this email lists." in shown
    # A grant is one of the biggest whatever its score; a low-scored denial is not.
    biggest = render_for(
        render_choices_email(email),
        Reader(levels=_levels(cert=BIGGEST, interim=NONE, merits=NONE)),
    )
    assert "Granted v. State" in biggest and "Denied v. State" not in biggest


def test_the_cut_ai_section_does_not_call_the_state_courts_quiet() -> None:
    state = StateCaseItems(
        name="Fund v. Model Co.",
        category="government",
        court="S.F. Super. Ct.",
        why="An order sought against model development.",
        case_number="CGC-26-000001",
        url="https://court.example/case-information",
        entries=(StateRegisterEntry(date=date(2026, 11, 4), kind="complaint"),),
    )
    federal = tuple((f"Case {n}", "government", (_entry(f"Case {n}", n),)) for n in range(1, 4))
    quiet = AiCasesUpdate(
        start=date(2026, 11, 2),
        end=date(2026, 11, 8),
        cases=federal,
        followed=3,
        state_followed=1,
    )
    with_state = replace(quiet, state=(state,))

    # Every state case cut: no claim that the state courts were quiet.
    cut, left = capped(with_state, 3)
    assert left == 1 and "## State courts" not in render_ai_cases_update(cut)
    # A state case kept: its section.
    kept, _ = capped(with_state, 4)
    assert "Fund v. Model Co." in render_ai_cases_update(kept)
    # No state entry in the span: the quiet line survives the cut.
    still, _ = capped(quiet, 2)
    assert "No new entries this week in the 1 state court case" in render_ai_cases_update(still)


def test_forecast_lines_show_only_with_the_tag_and_counts_cover_the_whole_type(
    tmp_path: Path,
) -> None:
    data = tmp_path / "data"
    base = _early_in_a_week()
    day = base.date()
    week = _week_of(day)
    later = day + timedelta(days=2)
    assert _week_of(later) == week
    # Decided this week with a forecast made before it; and a forecast with no news.
    _event(data, 101, "Alpha v. Beta")
    _forecast(data, 101, at=base, probability=0.07, big_case_score=0.9)
    _outcome(data, 101, on=later, disposition=Disposition.granted)
    _event(data, 102, "Gamma v. Delta {{ subscriber.email }}")
    _forecast(data, 102, at=base, probability=0.4, big_case_score=0.2)
    _event(data, 103, "Epsilon v. Zeta")
    _outcome(data, 103, on=later)
    email = build_choices_email(data, week, None)
    body = render_choices_email(email)
    assert "{{" not in body  # a caption cannot write template syntax
    without = render_for(body, _everything())
    assert "**Alpha v. Beta** — Granted: the Court will hear the case." in without
    assert "Forecast" not in without
    assert "Gamma v. Delta" not in without
    assert "2 were decided this week: 1 denied, 1 granted or resolved another way." in without
    assert "committed to a public git ledger" not in without
    with_forecasts = render_for(body, _everything(FORECASTS_TAG))
    assert "- Forecast made in advance, when it was distributed for conference." in with_forecasts
    assert "Chance of a grant: Claude 7%" in with_forecasts
    # A forecast made and resolved in the week is listed once, as made in advance.
    assert with_forecasts.count("- New forecast when it was distributed for conference.") == 1
    assert "Gamma v. Delta" in with_forecasts
    assert "committed to a public git ledger" in with_forecasts
    assert "(GVR) counts as a grant" in with_forecasts
    # Biggest only: the granted case clears the cut, the forecast-only one does not.
    assert "Gamma" not in render_for(body, Reader(frozenset({FORECASTS_TAG})))


def test_every_reader_shown_something_is_addressed_and_no_one_else(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = tmp_path / "data"
    base = _early_in_a_week()
    day = base.date()
    _filed(data, 101, "Big Tax v. State", score=0.9, on=day)
    _filed(data, 102, "Small Tax v. State", score=0.1, on=day)
    _filed(data, 103, "Placed Nowhere v. State", score=0.8, on=day)
    _event(data, 104, "Forecast Only v. State")
    _forecast(data, 104, at=base, probability=0.4, big_case_score=0.7)
    _labels(
        monkeypatch,
        {"scotus/101": "tax", "scotus/102": "tax", "scotus/103": "unclassifiable"},
    )
    email = build_choices_email(data, _week_of(day), None)
    body = render_choices_email(email)
    readers = audience(email)
    filters = audience_filter(readers, TAG_IDS)
    sent = 0
    for reader in _readers():
        received = render_for(body, reader)
        assert bool(received) == reader.sees(readers), reader
        assert _matches(filters, reader, TAG_IDS) == bool(received), reader
        sent += bool(received)
    assert 0 < sent < len(_readers())
    # A reader is never sent a heading and footer alone.
    for reader in _readers():
        received = render_for(body, reader)
        assert not received or "v. State" in received, reader
    with pytest.raises(ValueError, match="no tag id given for scotus-predictions"):
        audience_filter(readers, {})


def test_a_body_that_is_not_the_expected_template_is_refused(tmp_path: Path) -> None:
    data = tmp_path / "data"
    day = _base().date()
    _filed(data, 101, "Alpha v. Beta", score=0.9, on=day)
    email = build_choices_email(data, _week_of(day), None)
    good = render_choices_email(email)
    expected = [part.condition for part in email_parts(email)]
    assert template_problems(good, expected) == []
    assert not good.lstrip().startswith("---")
    close = "{% endif %}"
    for broken, problem in (
        ("Shown to all.\n\n" + good, "outside every condition"),
        (good + "Shown to all.\n", "outside every condition"),
        (good.replace(close, "", 1) + close, "inside another"),
        (good.replace(close, "{% endfor %}", 1), "unexpected template tag"),
        (good.replace(' == "everything"', ' != "none"', 1), "does not write"),
        (good.replace("Alpha", "{{ subscriber.email }}", 1), "stray"),
        (good.replace("Alpha", "{# note #}", 1), "stray"),
        (good + "{% if not subscriber.metadata.topics %}\n\nMore.\n\n" + close, "not the"),
        (good.rsplit(close, 1)[0], "never closed"),
    ):
        found = template_problems(broken, expected)
        assert any(problem in line for line in found), (problem, found)
        if problem != "not the":
            # A well-formed block the renderer did not mean to write is the
            # template check's to catch; reading a body back refuses the rest.
            with pytest.raises(ValueError):
                render_for(broken, _everything())
    with pytest.raises(ValueError, match="no body"):
        render_choices_email(
            ChoicesEmail("2026-W41", date(2026, 10, 5), date(2026, 10, 11), (), None, None)
        )


def _entry(case: str, entry_id: int, kind: str = "ruling") -> AiCaseActivityEntry:
    return AiCaseActivityEntry(
        case=case,
        category="copyright",
        court="cand",
        docket_id=entry_id,
        docket_number=f"3:26-cv-{entry_id:05d}",
        entry_id=entry_id,
        entry_number=1,
        date_filed=date(2026, 10, 6),
        kind=kind,
        url=f"https://www.courtlistener.com/docket/{entry_id}/1/",
    )


def test_the_ai_section_is_cut_to_its_limit_and_counts_every_case() -> None:
    names = [f"Case {index} v. Lab" for index in range(AI_LIMIT + 2)]
    whole = AiCasesUpdate(
        start=date(2026, 10, 5),
        end=date(2026, 10, 11),
        cases=tuple(
            (name, "copyright", (_entry(name, 10 + index, "motion" if index == 0 else "ruling"),))
            for index, name in enumerate(names)
        ),
        followed=len(names),
        intros={name: CaseIntro(court="cand", why="Why.") for name in names},
    )
    # A ruling outranks a motion, so the first case, with only a motion, is met last.
    assert case_names(whole)[-1] == names[0]
    cut, left = capped(whole, AI_LIMIT)
    assert left == 2
    assert case_names(cut) == case_names(whole)[:AI_LIMIT]
    email = ChoicesEmail("2026-W41", whole.start, whole.end, (), None, (cut, whole, left))
    body = render_choices_email(email)
    ai_reader = Reader(frozenset({AI_CASES_TAG}), _levels(cert=NONE, interim=NONE, merits=NONE))
    received = render_for(body, ai_reader)
    assert "# AI cases in federal court" in received
    assert f"{AI_LIMIT + 1} rulings · 1 new filing" in received
    assert "2 more AI cases this week: [the daily records](" in received
    assert names[0] not in received
    assert render_for(body, _everything(FORECASTS_TAG)) == ""
    assert audience(email) == ((HAS_AI,),)
    assert unreached(email) == []


def test_a_court_case_the_ai_section_lists_shows_once(tmp_path: Path) -> None:
    data = tmp_path / "data"
    day = _base().date()
    week = _week_of(day)
    _filed(data, 101, "Lab v. Author", score=0.9, on=day)
    record = AiCaseActivity(day=day, rule="ai-activity-test", entries=[_entry("Author v. Lab", 5)])
    record = record.model_copy(
        update={"entries": [e.model_copy(update={"date_filed": day}) for e in record.entries]}
    )
    write_json(data / ACTIVITY_DIR / f"{day.isoformat()}.json", record)
    pairs = {"scotus/101": "Author v. Lab"}
    body = render_choices_email(build_choices_email(data, week, None, at_the_court=pairs))
    with_ai = render_for(body, _everything(AI_CASES_TAG))
    assert "Author v. Lab" in with_ai
    assert "Lab v. Author" not in with_ai
    assert "Supreme Court" not in with_ai.split("# AI cases")[0]
    assert "Lab v. Author" in render_for(body, _everything())
    # Unpaired, or paired with a case the section does not list, it shows in both.
    for other in (None, {"scotus/101": "Someone v. Else"}):
        plain = render_choices_email(build_choices_email(data, week, None, at_the_court=other))
        assert "Lab v. Author" in render_for(plain, _everything(AI_CASES_TAG))


def test_every_block_is_shown_to_some_persona_and_the_personas_render(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = tmp_path / "data"
    day = _base().date()
    _filed(data, 101, "Alpha v. Beta", score=0.9, on=day)
    _filed(data, 102, "Gamma v. Delta", score=0.1, on=day)
    _labels(monkeypatch, {"scotus/101": "tax", "scotus/102": "unclassifiable"})
    email = build_choices_email(data, _week_of(day), None)
    assert unreached(email) == []
    names = [name for name, _ in personas(email)]
    assert "No stored choices, forecasts on" in names
    assert "Everything, topic tax only, forecasts on" in names
    assert not any("topic immigration" in name for name in names)
    shown = render_personas(email)
    assert shown.count("<details>") == len(names)
    assert "{%" not in shown
    # A block under a condition no persona meets is named.
    hidden = Atom("level", "cert_level", "unheard-of")
    monkeypatch.setattr(CaseBlock, "condition", lambda _self: ((hidden,),))
    assert len(unreached(email)) == len(email_parts(email))


def test_a_reader_is_read_from_its_command_line_spelling() -> None:
    reader = parse_reader("cert=everything, interim=none,topics=tax+immigration,tags=ai-cases")
    assert reader == Reader(
        frozenset({AI_CASES_TAG}), _levels(cert=EVERYTHING, interim=NONE), ("tax", "immigration")
    )
    assert parse_reader("") == Reader()
    for bad in ("cert=most", "topics=taxes", "docket=cert", "merits"):
        with pytest.raises(ValueError):
            parse_reader(bad)


def test_a_filter_draft_is_addressed_as_sent_with_its_archive_off() -> None:
    filters = audience_filter(
        simplify([(HAS_AI,), (Atom("no-level", "cert_level"), NO_TOPICS)]), TAG_IDS
    )
    fake = FakeButtondown()
    with _client(fake) as client:
        draft = post_draft_for_filter(
            client, subject="S", body="B", filters=filters, sleep=_no_sleep
        )
        again = post_draft_for_filter(
            client, subject="S", body="B", filters=filters, sleep=_no_sleep
        )
        with pytest.raises(ButtondownError, match="front-matter"):
            post_draft_for_filter(client, subject="T", body="---\n", filters=filters)
    assert draft.created
    assert not again.created
    (payload,) = fake.posts()
    assert payload["filters"] == filters
    assert payload["archival_mode"] == NO_ARCHIVE
    assert payload["status"] == "draft"

    for untargeted in (
        {},
        {"filters": [], "groups": [], "predicate": "or"},
        {
            "filters": [],
            "groups": [{"filters": [], "groups": [], "predicate": "and"}],
            "predicate": "or",
        },
        {
            "filters": [{"field": "subscriber.tags", "operator": "contains", "value": ""}],
            "groups": [],
            "predicate": "and",
        },
        {
            "filters": [{"field": "", "operator": "is_empty", "value": ""}],
            "groups": [],
            "predicate": "and",
        },
        {"filters": filters["groups"][0]["filters"], "groups": [], "predicate": "either"},
    ):
        with _client(FakeButtondown()) as client, pytest.raises(ButtondownError, match="nothing"):
            post_draft_for_filter(client, subject="S", body="B", filters=untargeted)

    # The order Buttondown echoes a tree in is not compared; its content is.
    echoed = {**filters, "groups": list(reversed(filters["groups"]))}
    assert same_audience({"filters": echoed}, filters)
    dropped = {**filters, "groups": filters["groups"][:1]}
    assert not same_audience({"filters": dropped}, filters)
    joined = {**filters, "predicate": "and"}
    assert not same_audience({"filters": joined}, filters)
    with (
        _client(FakeButtondown(echo_filters=False)) as client,
        pytest.raises(ButtondownError, match="without a filter"),
    ):
        post_draft_for_filter(client, subject="S", body="B", filters=filters)
    other = FakeButtondown(
        emails=[{"id": "em_old", "subject": "S", "status": "draft", "filters": dropped}]
    )
    with _client(other) as client, pytest.raises(ButtondownError, match="not addressed"):
        post_draft_for_filter(client, subject="S", body="B", filters=filters)


def test_the_cli_renders_reads_back_and_posts_the_narrowed_email(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = tmp_path / "data"
    base = _early_in_a_week()
    day = base.date()
    week = _week_of(day)
    _filed(data, 101, "Alpha v. Beta", score=0.9, on=day)
    _event(data, 102, "Gamma v. Delta")
    _forecast(data, 102, at=base, probability=0.4, big_case_score=0.7)
    env = {"FEDCOURTS_DATA_ROOT": str(data), "FEDCOURTS_CONFIG_ROOT": str(tmp_path / "config")}

    template = runner.invoke(app, ["weekly-email", "--week", week, "--by-choices"], env=env)
    assert template.exit_code == 0, template.output
    assert '{% if subscriber.metadata.cert_level == "biggest"' in template.output

    reader = runner.invoke(
        app,
        ["weekly-email", "--week", week, "--by-choices", "--reader", "cert=everything"],
        env=env,
    )
    assert reader.exit_code == 0, reader.output
    assert "Alpha v. Beta" in reader.output
    assert "Gamma v. Delta" not in reader.output
    assert "{%" not in reader.output
    nobody = runner.invoke(
        app, ["weekly-email", "--week", week, "--by-choices", "--reader", "cert=none"], env=env
    )
    assert nobody.exit_code == 0
    assert "sent no email" in nobody.output
    shown = runner.invoke(
        app, ["weekly-email", "--week", week, "--by-choices", "--personas"], env=env
    )
    assert shown.exit_code == 0, shown.output
    assert "New sign-up: biggest only on each type, forecasts on" in shown.output
    for bad in (
        ["--reader", "cert=everything"],
        ["--by-choices", "--tags", "x"],
        ["--by-choices", "--reader", "cert=most"],
        ["--by-choices", "--reader", "cert=none", "--personas"],
    ):
        assert runner.invoke(app, ["weekly-email", "--week", week, *bad], env=env).exit_code == 2

    post = ["post-weekly-email", "--week", week, "--by-choices"]
    dry = runner.invoke(app, [*post, "--dry-run"], env=env)
    assert dry.exit_code == 0, dry.output
    assert dry.output.startswith("Subject: FedCourtsAI weekly update: ")
    ids = ["--forecasts-tag-id", "id_forecasts", "--ai-cases-tag-id", "id_ai"]
    no_key = runner.invoke(app, [*post, *ids], env=env)
    assert no_key.exit_code == 2
    assert API_KEY_ENV in no_key.output
    assert (
        runner.invoke(
            app, ["post-weekly-email", "--week", "2026-W01", "--by-choices"], env=env
        ).exit_code
        == 3
    )

    fake = FakeButtondown()
    monkeypatch.setattr(
        "fedcourtsai.cli.make_client",
        lambda _key: httpx.Client(
            base_url="https://api.buttondown.com/v1", transport=httpx.MockTransport(fake)
        ),
    )
    monkeypatch.setenv(API_KEY_ENV, "test-key")
    result = runner.invoke(app, [*post, *ids], env=env)
    assert result.exit_code == 0, result.output
    assert "created draft em_new" in result.output
    assert "narrowed by choice: 2 case block(s)" in result.output
    (payload,) = fake.posts()
    email = build_choices_email(data, week, None)
    assert payload["filters"] == audience_filter(audience(email), TAG_IDS)
    assert payload["body"] == render_choices_email(email)
    assert payload["archival_mode"] == NO_ARCHIVE

    # A block no persona is shown stops the post before any request.
    hidden = Atom("level", "cert_level", "unheard-of")
    monkeypatch.setattr(CaseBlock, "condition", lambda _self: ((hidden,),))
    refused = runner.invoke(app, [*post, *ids], env=env)
    assert refused.exit_code == 1
    assert "no persona is shown" in refused.output
    assert len(fake.posts()) == 1
