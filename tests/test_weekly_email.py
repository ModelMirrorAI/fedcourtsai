"""The combined weekly email: one template, a section per tag, read back per persona."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from fedcourtsai.buttondown import (
    API_KEY_ENV,
    NO_ARCHIVE,
    ButtondownError,
    post_draft_for_tags,
    same_audience,
    tags_filter,
    targets_exactly,
)
from fedcourtsai.cli import app
from fedcourtsai.court_update import build_court_update, render_court_update
from fedcourtsai.weekly_email import (
    AI_CASES_TAG,
    COURT_TAG,
    FORECASTS_TAG,
    Section,
    WeeklyEmail,
    build_weekly_email,
    neutralize,
    personas,
    render_for,
    render_personas,
    render_weekly_email,
    template_problems,
    weekly_email_subject,
)

from .test_buttondown import FakeButtondown, _client, _no_sleep
from .test_public_update import _base, _event, _forecast, _week_of

runner = CliRunner()

IDS = ["tag_court", "tag_forecasts", "tag_ai"]


def _email(*tags: str) -> WeeklyEmail:
    sections = tuple(
        Section(tag, f"Heading {tag}", f"Body of {tag}.\n\n---\n\nFooter.\n") for tag in tags
    )
    return WeeklyEmail("2026-W41", date(2026, 10, 5), date(2026, 10, 11), sections)


def test_each_section_sits_in_a_condition_on_its_tag() -> None:
    email = _email(COURT_TAG, FORECASTS_TAG, AI_CASES_TAG)
    body = render_weekly_email(email)
    for tag in email.tags:
        assert f'{{% if "{tag}" in subscriber.tags %}}' in body
    assert body.count("{% endif %}") == 3
    assert not body.lstrip().startswith("---")
    assert template_problems(body, email.tags) == []
    assert weekly_email_subject(email) == (
        "FedCourtsAI weekly update: October 5 \N{EN DASH} October 11, 2026"
    )


def test_a_reader_receives_exactly_the_sections_of_the_tags_they_carry() -> None:
    email = _email(COURT_TAG, FORECASTS_TAG, AI_CASES_TAG)
    body = render_weekly_email(email)
    one = render_for(body, {AI_CASES_TAG})
    assert "Body of ai-cases." in one
    assert "weekly-scotus" not in one
    assert "scotus-predictions" not in one
    assert "{%" not in one
    everything = render_for(body, set(email.tags))
    assert [everything.index(f"Body of {tag}.") for tag in email.tags] == sorted(
        everything.index(f"Body of {tag}.") for tag in email.tags
    )
    assert render_for(body, {"some-other-tag"}).strip() == ""


def test_template_syntax_in_a_section_body_is_neutralized() -> None:
    hostile = "A caption with {{ subscriber.email }} and {% if x %}y{% endif %} and {# note #}."
    email = WeeklyEmail(
        "2026-W41", date(2026, 10, 5), date(2026, 10, 11), (Section(COURT_TAG, "H", hostile),)
    )
    body = render_weekly_email(email)
    assert template_problems(body, (COURT_TAG,)) == []
    assert "subscriber.email" in body
    assert "{{" not in body
    assert body.count("{%") == 2  # the one condition this module wrote, and its close
    assert neutralize("50% of {braces} stay") == "50% of {braces} stay"


def test_a_malformed_template_is_named_and_refused() -> None:
    good = render_weekly_email(_email(COURT_TAG, AI_CASES_TAG))
    assert template_problems(good.replace("{% endif %}", "", 1), (COURT_TAG, AI_CASES_TAG))
    assert template_problems(good + "{% nosuchtag %}", (COURT_TAG, AI_CASES_TAG))
    assert template_problems(good + "{{ subscriber.email }}", (COURT_TAG, AI_CASES_TAG))
    assert template_problems(good + "{% endif %}", (COURT_TAG, AI_CASES_TAG))
    assert template_problems(good, (COURT_TAG,))  # a condition the caller did not expect
    assert template_problems(good + "half {% open", (COURT_TAG, AI_CASES_TAG))
    with pytest.raises(ValueError, match="unexpected template tag"):
        render_for(good + "{% else %}", {COURT_TAG})
    with pytest.raises(ValueError, match="not a tag name"):
        render_weekly_email(_email('bad" tag'))


def test_personas_are_each_tag_alone_then_all_of_them() -> None:
    email = _email(COURT_TAG, AI_CASES_TAG)
    assert personas(email) == [(COURT_TAG,), (AI_CASES_TAG,), (COURT_TAG, AI_CASES_TAG)]
    assert personas(_email(COURT_TAG)) == [(COURT_TAG,)]
    text = render_personas(email)
    assert text.count("<details>") == 3
    assert "Subscribed to: weekly-scotus, ai-cases" in text
    assert "{%" not in text


def test_a_week_with_nothing_in_any_feed_has_no_sections(tmp_path: Path) -> None:
    email = build_weekly_email(tmp_path / "data", "2026-W01", None)
    assert email.empty
    assert email.tags == ()


def test_the_audience_is_any_of_the_tags_and_the_echo_must_be_exactly_that() -> None:
    assert tags_filter(IDS)["predicate"] == "or"
    assert tags_filter(IDS[:1])["predicate"] == "and"
    assert targets_exactly({"filters": tags_filter(IDS)}, IDS)
    assert targets_exactly({"filters": tags_filter(list(reversed(IDS)))}, IDS)
    assert not targets_exactly({"filters": tags_filter(IDS[:2])}, IDS)
    assert not targets_exactly({"filters": tags_filter([*IDS, "tag_extra"])}, IDS)
    assert not targets_exactly({"filters": {**tags_filter(IDS), "predicate": "and"}}, IDS)
    nested = {**tags_filter(IDS), "groups": [tags_filter(IDS[:1])]}
    assert not targets_exactly({"filters": nested}, IDS)
    assert not targets_exactly({}, IDS)
    assert not targets_exactly({"filters": tags_filter([])}, [])


def _wrapped(group: dict[str, Any]) -> dict[str, Any]:
    """A group as Buttondown echoes it: alone inside an outer group with no rule."""
    return {"filters": [], "groups": [group], "predicate": "and"}


def test_a_wrapper_around_the_group_reads_as_the_group() -> None:
    assert targets_exactly({"filters": _wrapped(tags_filter(IDS))}, IDS)
    assert targets_exactly({"filters": _wrapped(_wrapped(tags_filter(IDS)))}, IDS)
    assert targets_exactly({"filters": {**_wrapped(tags_filter(IDS)), "predicate": "or"}}, IDS)
    assert not targets_exactly({"filters": _wrapped(tags_filter(IDS[:2]))}, IDS)
    assert not targets_exactly({"filters": _wrapped({**tags_filter(IDS), "predicate": "and"})}, IDS)
    beside_a_rule = {**_wrapped(tags_filter(IDS)), "filters": [tags_filter(IDS[:1])["filters"][0]]}
    assert not targets_exactly({"filters": beside_a_rule}, IDS)
    two_groups = {"filters": [], "groups": [tags_filter(IDS), tags_filter(IDS)], "predicate": "and"}
    assert not targets_exactly({"filters": two_groups}, IDS)
    assert same_audience({"filters": _wrapped(tags_filter(IDS))}, tags_filter(IDS))
    assert not same_audience({"filters": _wrapped(tags_filter(IDS[:2]))}, tags_filter(IDS))


def test_a_wrapper_that_is_not_a_plain_and_or_group_is_not_taken_off() -> None:
    # Only an "and" or an "or" over one member decides nothing; any other
    # wrapper could select a different audience, so it is compared as it stands.
    for odd in (
        {**_wrapped(tags_filter(IDS)), "predicate": "nor"},
        {"filters": [], "groups": [tags_filter(IDS)]},
        {"filters": None, "groups": [tags_filter(IDS)], "predicate": "and"},
        {"groups": [tags_filter(IDS)], "predicate": "and"},
    ):
        assert not targets_exactly({"filters": odd}, IDS)
        assert not same_audience({"filters": odd}, tags_filter(IDS))


def test_the_draft_buttondown_answers_with_a_wrapped_filter_is_accepted() -> None:
    fake = FakeButtondown()
    fake.wrap_filters = True
    with _client(fake) as client:
        draft = post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS, sleep=_no_sleep)
        again = post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS, sleep=_no_sleep)
    assert draft.created
    assert not again.created
    assert len(fake.posts()) == 1


def test_the_draft_for_a_set_of_tags_is_one_unarchived_draft() -> None:
    fake = FakeButtondown()
    with _client(fake) as client:
        draft = post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS, sleep=_no_sleep)
        again = post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS, sleep=_no_sleep)
    assert draft.created
    assert not again.created
    (payload,) = fake.posts()
    assert payload["status"] == "draft"
    assert payload["filters"] == tags_filter(IDS)
    assert payload["archival_mode"] == NO_ARCHIVE
    assert not any(r.url.path == "/v1/tags" for r in fake.requests)


def test_an_untargeted_or_mis_echoed_set_of_tags_fails() -> None:
    fake = FakeButtondown()
    with _client(fake) as client:
        for bad in ([], ["tag_court", " "], ["tag_court", "tag_court"]):
            with pytest.raises(ButtondownError):
                post_draft_for_tags(client, subject="S", body="B", tag_ids=bad, sleep=_no_sleep)
    assert fake.requests == []
    dropped = FakeButtondown(echo_filters=False)
    with (
        _client(dropped) as client,
        pytest.raises(ButtondownError, match="without a filter") as unechoed,
    ):
        post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS, sleep=_no_sleep)
    assert "which reads " in str(unechoed.value)
    narrower = FakeButtondown(
        emails=[
            {"id": "em_old", "subject": "S", "status": "draft", "filters": tags_filter(IDS[:2])}
        ]
    )
    with (
        _client(narrower) as client,
        pytest.raises(ButtondownError, match="not addressed") as refusal,
    ):
        post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS, sleep=_no_sleep)
    assert narrower.posts() == []
    # The refusal quotes the filter Buttondown holds, so its reader sees the
    # audience without opening the draft.
    assert f'"value": "{IDS[0]}"' in str(refusal.value)


def test_a_refusal_withholds_values_that_are_not_tag_ids_and_stays_bounded() -> None:
    by_hand = {
        "filters": [
            {"field": "subscriber.tags", "operator": "contains", "value": IDS[0]},
            {"field": "subscriber.metadata.note", "operator": "equals", "value": "private"},
        ],
        "groups": [{"filters": [], "groups": [], "predicate": "and"}] * 40,
        "predicate": "and",
    }
    edited = FakeButtondown(
        emails=[{"id": "em_old", "subject": "S", "status": "draft", "filters": by_hand}]
    )
    with _client(edited) as client, pytest.raises(ButtondownError) as refusal:
        post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS, sleep=_no_sleep)
    message = str(refusal.value)
    assert f'"value": "{IDS[0]}"' in message
    assert "<withheld>" in message
    assert "private" not in message
    assert "… (cut)" in message


def test_cli_renders_posts_dry_and_refuses_a_missing_tag_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = tmp_path / "data"
    base = _base()
    _event(data, 101, "Alpha v. Beta")
    _forecast(data, 101, at=base, probability=0.4)
    week = _week_of(base.date())
    monkeypatch.delenv(API_KEY_ENV, raising=False)
    env = {"FEDCOURTS_DATA_ROOT": str(data)}

    template = runner.invoke(app, ["weekly-email", "--week", week], env=env)
    assert template.exit_code == 0, template.output
    assert f'{{% if "{FORECASTS_TAG}" in subscriber.tags %}}' in template.output
    assert "Alpha v. Beta" in template.output

    reader = runner.invoke(app, ["weekly-email", "--week", week, "--tags", FORECASTS_TAG], env=env)
    assert reader.exit_code == 0, reader.output
    assert "Alpha v. Beta" in reader.output
    assert "{%" not in reader.output
    other = runner.invoke(app, ["weekly-email", "--week", week, "--tags", "nobody"], env=env)
    assert "Alpha v. Beta" not in other.output

    shown = runner.invoke(app, ["weekly-email", "--week", week, "--personas"], env=env)
    assert shown.exit_code == 0, shown.output
    assert f"Subscribed to: {FORECASTS_TAG}" in shown.output
    both = runner.invoke(
        app, ["weekly-email", "--week", week, "--personas", "--tags", "x"], env=env
    )
    assert both.exit_code == 2

    dry = runner.invoke(app, ["post-weekly-email", "--week", week, "--dry-run"], env=env)
    assert dry.exit_code == 0, dry.output
    assert dry.output.startswith("Subject: FedCourtsAI weekly update: ")

    no_ids = runner.invoke(app, ["post-weekly-email", "--week", week], env=env)
    assert no_ids.exit_code == 2
    assert "no tag id given" in no_ids.output

    ids = ["--court-tag-id", "a", "--forecasts-tag-id", "b", "--ai-cases-tag-id", "c"]
    no_key = runner.invoke(app, ["post-weekly-email", "--week", week, *ids], env=env)
    assert no_key.exit_code == 2
    assert API_KEY_ENV in no_key.output

    for command in ("weekly-email", "post-weekly-email"):
        assert runner.invoke(app, [command, "--week", "2026-W01"], env=env).exit_code == 3
        assert runner.invoke(app, [command, "--week", "nope"], env=env).exit_code == 2


def test_cli_posts_one_draft_addressed_to_the_tags_of_the_sections_present(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = tmp_path / "data"
    base = _base()
    _event(data, 101, "Alpha v. Beta")
    _forecast(data, 101, at=base, probability=0.4)
    week = _week_of(base.date())
    present = build_weekly_email(data, week, None).tags
    assert FORECASTS_TAG in present
    assert AI_CASES_TAG not in present  # no activity recorded: the section and its tag are out
    given = {COURT_TAG: "id_court", FORECASTS_TAG: "id_forecasts", AI_CASES_TAG: "id_ai"}
    fake = FakeButtondown()
    monkeypatch.setattr(
        "fedcourtsai.cli.make_client",
        lambda _key: httpx.Client(
            base_url="https://api.buttondown.com/v1", transport=httpx.MockTransport(fake)
        ),
    )
    env = {"FEDCOURTS_DATA_ROOT": str(data), "FEDCOURTS_CONFIG_ROOT": str(tmp_path / "config")}
    monkeypatch.setenv(API_KEY_ENV, "test-key")
    ids = ["--court-tag-id", "id_court", "--forecasts-tag-id", "id_forecasts"]
    ids += ["--ai-cases-tag-id", "id_ai"]
    result = runner.invoke(app, ["post-weekly-email", "--week", week, *ids], env=env)
    assert result.exit_code == 0, result.output
    assert "created draft em_new" in result.output
    (payload,) = fake.posts()
    assert payload["filters"] == tags_filter([given[tag] for tag in present])
    assert "id_ai" not in str(payload["filters"])
    assert template_problems(payload["body"], present) == []


def test_neutralize_leaves_no_delimiter_however_the_marks_are_packed() -> None:
    marks = ("{{", "}}", "{%", "%}", "{#", "#}")
    for packed in ("{{{", "}}}", "{%}", "{#}", "{{%", "&#123;{", "%}}", "{%%}", "#}{#"):
        assert not any(mark in neutralize(packed) for mark in marks), packed


def test_text_outside_a_condition_nesting_and_order_are_problems() -> None:
    tags = (COURT_TAG, AI_CASES_TAG)
    good = render_weekly_email(_email(*tags))
    assert template_problems("Shown to all.\n\n" + good, tags)
    assert template_problems(good + "Shown to all.\n", tags)
    assert template_problems(good, tuple(reversed(tags)))
    nested = good.replace("{% endif %}", "", 1) + "{% endif %}"
    assert any("inside another" in problem for problem in template_problems(nested, tags))
    with pytest.raises(ValueError, match="no section"):
        render_weekly_email(_email())
    assert "Body of weekly-scotus." in render_for(good, COURT_TAG)
    assert render_for(good, "x" + COURT_TAG + "x").strip() == ""


def test_the_court_section_drops_the_pointer_to_a_separate_forecasts_email(
    tmp_path: Path,
) -> None:
    update = build_court_update(tmp_path / "data", "2026-W41")
    assert "separate weekly email" in render_court_update(update)
    assert "separate weekly email" not in render_court_update(update, forecasts_note=False)


def test_a_single_tag_draft_and_a_draft_with_archiving_on() -> None:
    fake = FakeButtondown()
    with _client(fake) as client:
        post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS[:1], sleep=_no_sleep)
        with pytest.raises(ButtondownError, match="front-matter"):
            post_draft_for_tags(client, subject="T", body="---\n", tag_ids=IDS, sleep=_no_sleep)
    (payload,) = fake.posts()
    assert payload["filters"]["predicate"] == "and"
    archived = FakeButtondown(
        emails=[
            {
                "id": "em_old",
                "subject": "S",
                "status": "draft",
                "filters": tags_filter(IDS),
                "archival_mode": "enabled",
            }
        ]
    )
    with _client(archived) as client, pytest.raises(ButtondownError, match="archival_mode"):
        post_draft_for_tags(client, subject="S", body="B", tag_ids=IDS, sleep=_no_sleep)
