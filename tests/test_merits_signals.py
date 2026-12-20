"""The merits-docket signal readers."""

from __future__ import annotations

from datetime import date

import pytest

from fedcourtsai.pipeline.merits_signals import (
    is_appointed_amicus_merits_brief,
    is_petitioner_merits_brief,
    is_petitioner_merits_reply,
    is_respondent_merits_brief,
    is_respondent_merits_brief_document,
    is_respondent_merits_reply,
    respondent_brief_date,
)

GRANT = date(2025, 3, 4)


def _docket(*entries: tuple[str, str]) -> dict[str, object]:
    return {"ProceedingsandOrder": [{"Date": d, "Text": t} for d, t in entries]}


def test_the_respondents_merits_brief_is_read_from_its_entry() -> None:
    payload = _docket(
        ("Mar 4 2025", "Petition GRANTED."),
        ("Jun 2 2025", "Brief of respondent Penny Clarkston filed. (Distributed)"),
    )
    assert respondent_brief_date(payload, granted_on=GRANT) == date(2025, 6, 2)


def test_a_qualified_respondent_group_still_reads() -> None:
    # The Court writes "Brief of State respondents filed" where a case has
    # several respondent groups; requiring the bare noun would drop those.
    for text in ("Brief of State respondents filed.", "Brief of  NAACP respondents  filed."):
        assert respondent_brief_date(_docket(("Jun 2 2025", text)), granted_on=GRANT) == date(
            2025, 6, 2
        )


def test_the_cert_stage_brief_in_opposition_is_not_a_merits_brief() -> None:
    # Same shape, same words, different stage — and it is the single most
    # likely thing to be mistaken for this signal.
    before = _docket(("Feb 1 2025", "Brief of respondent Acme Corp. in opposition filed."))
    assert respondent_brief_date(before, granted_on=GRANT) is None
    # Even filed after the grant (a supplemental BIO, a rehearing opposition).
    after = _docket(("Jun 2 2025", "Brief of respondent Acme Corp. in opposition filed."))
    assert respondent_brief_date(after, granted_on=GRANT) is None


def test_an_amicus_supporting_the_respondent_is_not_the_respondent() -> None:
    payload = _docket(("Jun 2 2025", "Brief amicus curiae of Cato Institute filed."))
    assert respondent_brief_date(payload, granted_on=GRANT) is None


def test_a_respondent_supporting_the_petitioner_is_not_the_adversarial_brief() -> None:
    # A real merits brief, but not the moment being named: the opposing
    # argument is still to come, sometimes from a Court-appointed amicus.
    payload = _docket(
        ("Jun 2 2025", "Brief of respondent Steven Aiello in support of petitioner filed."),
        ("Jul 8 2025", "Brief of respondent Latrice Saxon filed."),
    )
    assert respondent_brief_date(payload, granted_on=GRANT) == date(2025, 7, 8)


def test_a_respondent_in_partial_support_of_the_petitioner_is_not_the_adversarial_brief() -> None:
    # A multi-respondent docket: the aligned respondents all file on the
    # petitioner's schedule, one of them "in partial support", and the adverse
    # respondent's brief comes later. Only that later brief opens the moment.
    text = "Brief of respondents Arizona, et al. in partial support of petitioner filed."
    assert not is_respondent_merits_brief(text)
    assert not is_respondent_merits_brief_document(text)
    payload = _docket(
        ("Jun 2 2025", "Brief of respondent United States in support of petitioner filed."),
        ("Jun 2 2025", "Brief of respondents Acme Corp., et al. in support of petitioner filed."),
        ("Jun 2 2025", text),
        ("Jul 8 2025", "Brief of respondent Latrice Saxon filed."),
    )
    assert respondent_brief_date(payload, granted_on=GRANT) == date(2025, 7, 8)


def test_a_petitioner_in_partial_support_of_the_respondent_is_not_its_own_brief() -> None:
    # The mirror, so one side is not read more loosely than the other.
    text = "Brief of petitioner Acme Corp. in partial support of respondents filed."
    assert not is_petitioner_merits_brief(text)


@pytest.mark.parametrize(
    "text",
    [
        "Brief of respondents Arizona, et al. in partial support of the petitioners filed.",
        "Reply of respondents Arizona, et al. in partial support of petitioner filed.",
        "Reply of petitioner Acme Corp. in partial support of respondents filed.",
    ],
)
def test_partial_support_is_excluded_from_the_arms_of_its_filers_side(text: str) -> None:
    # The reply arms and the "the petitioners" spelling read the same exclusion.
    # Each text is pinned by its own side's arms; the other side's arms already
    # refuse it at the party anchor, so those asserts guard no exclusion.
    assert not is_petitioner_merits_brief(text)
    assert not is_respondent_merits_brief(text)
    assert not is_respondent_merits_brief_document(text)
    assert not is_petitioner_merits_reply(text)
    assert not is_respondent_merits_reply(text)


@pytest.mark.parametrize(
    "text",
    [
        # Real docket phrasings, from 17-1606, 18-7739, 18-916, 20-18 and 17-773.
        "Brief of respondent in support of reversal and remand filed.",
        "Brief of respondent United States supporting vacatur filed.",
        "Brief of  Federal Respondent supporting reversal filed.",
        "Brief of respondent State of California in support of vacatur filed.",
        "Brief of respondent United States Supporting Vacatur filed. (Corrected).",
        # A partial confession, in each spelling of the part. The first is a
        # real docket phrasing, from 25-1017.
        "Brief of respondents Arizona, et al. in partial support of reversal filed.",
        "Brief of respondent State of California in partial support of vacatur filed.",
        "Brief of respondent United States in partial support of the reversal filed.",
        "Brief of respondent United States partially supporting reversal filed.",
        "Brief of respondents Arizona, et al. partially supporting vacatur filed.",
        "Brief of respondent United States supporting reversal in part and affirmance "
        + "in part filed.",
    ],
)
def test_a_respondent_confessing_error_does_not_date_the_briefed_moment(text: str) -> None:
    # The opposing argument is still to come, so the moment refuses it; the
    # selector still gives a cell the brief, as the respondent's.
    assert not is_respondent_merits_brief(text)
    assert is_respondent_merits_brief_document(text)
    assert respondent_brief_date(_docket(("Jun 2 2025", text)), granted_on=GRANT) is None


def test_a_confession_of_error_is_dated_by_the_appointed_amicus_brief() -> None:
    payload = _docket(
        (
            "Mar 20 2025",
            "John Doe, Esquire, is invited to brief and argue this case, as amicus "
            + "curiae, in support of the judgment below.",
        ),
        ("Jun 2 2025", "Brief of petitioner Holsey Ellingburg, Jr. filed."),
        ("Jun 2 2025", "Brief of respondent United States supporting vacatur filed."),
        (
            "Aug 22 2025",
            "Brief of Court-appointed amicus curiae in support of the judgment below filed.",
        ),
    )
    assert respondent_brief_date(payload, granted_on=GRANT) == date(2025, 8, 22)


def test_a_confession_of_error_is_dated_by_the_adverse_co_respondent() -> None:
    payload = _docket(
        ("Jun 2 2025", "Brief of respondent Barclays Capital Inc. in support of vacatur filed."),
        ("Jul 8 2025", "Brief of respondent Moab Partners, L.P. filed. (Distributed)"),
    )
    assert respondent_brief_date(payload, granted_on=GRANT) == date(2025, 7, 8)


def test_a_partial_confession_is_dated_by_the_adverse_co_respondent() -> None:
    # The 25-1017 shape: aligned respondents file on the petitioner's schedule,
    # one of them "in partial support of reversal", and the respondents
    # defending the judgment file weeks later.
    payload = _docket(
        ("Jun 2 2025", "Brief of petitioner Acme Corp. filed."),
        ("Jun 2 2025", "Brief of respondent United States in support of petitioner filed."),
        (
            "Jun 2 2025",
            "Brief of respondents Arizona, et al. in partial support of reversal filed.",
        ),
        ("Jul 8 2025", "Brief of respondents Mi Familia Vota, et al. filed. (Distributed)"),
    )
    assert respondent_brief_date(payload, granted_on=GRANT) == date(2025, 7, 8)


@pytest.mark.parametrize(
    "text",
    [
        "Brief of respondent United States in support of partial reversal filed.",
        "Brief of respondent United States supporting partial vacatur filed.",
        "Brief of respondent United States supporting affirmance in part and reversal "
        + "in part filed.",
    ],
)
def test_a_partial_confession_spelled_apart_from_the_relief_still_dates_the_moment(
    text: str,
) -> None:
    # The stated residual: the pattern reads the support phrase only where it
    # runs straight into the relief.
    assert is_respondent_merits_brief(text)


def test_an_appointed_amicus_partly_confessing_error_does_not_date_the_moment() -> None:
    text = "Brief of Court-appointed amicus curiae in partial support of reversal filed."
    assert not is_appointed_amicus_merits_brief(text)


@pytest.mark.parametrize(
    "text",
    [
        "Brief of Court-appointed amicus curiae in support of the judgment below filed.",
        "Brief amicus curiae of Court-appointed amicus curiae in support of the judgment "
        + "below filed.",
        "Brief of  Court-appointed amicus curiae in support of the judgment below filed.",
        "Brief of Court-appointed amicus curiae filed. VIDED",
    ],
)
def test_the_appointed_amicus_brief_dates_the_moment(text: str) -> None:
    # Where no party defends the judgment, the appointed amicus is the opposing side.
    assert is_appointed_amicus_merits_brief(text)
    assert respondent_brief_date(_docket(("Jun 2 2025", text)), granted_on=GRANT) == date(
        2025, 6, 2
    )


@pytest.mark.parametrize(
    "text",
    [
        "Brief amicus curiae of Cato Institute filed.",
        "Brief of amici curiae Former Judges in support of respondent filed.",
        "Motion for an extension of time to file the brief on the merits of Court-appointed "
        + "amicus curiae in support of the judgment below filed.",
        "Motion of the Court-appointed amicus curiae for an extension of time filed.",
        # Appointed to argue the petitioner's side, it leaves the defense unfiled.
        "Brief of Court-appointed amicus curiae in support of petitioner filed.",
        "Brief of Court-appointed amicus curiae supporting vacatur filed.",
    ],
)
def test_an_ordinary_amicus_or_a_filing_about_the_appointed_one_dates_nothing(text: str) -> None:
    assert not is_appointed_amicus_merits_brief(text)
    assert respondent_brief_date(_docket(("Jun 2 2025", text)), granted_on=GRANT) is None


def test_an_appointed_amicus_brief_before_the_grant_never_qualifies() -> None:
    text = "Brief of Court-appointed amicus curiae in support of the judgment below filed."
    assert respondent_brief_date(_docket(("Mar 4 2025", text)), granted_on=GRANT) is None


def test_entries_at_or_before_the_grant_never_qualify() -> None:
    same_day = _docket(("Mar 4 2025", "Brief of respondent Acme Corp. filed."))
    assert respondent_brief_date(same_day, granted_on=GRANT) is None


def test_without_a_grant_date_there_is_no_merits_proceeding_to_brief() -> None:
    payload = _docket(("Jun 2 2025", "Brief of respondent Acme Corp. filed."))
    assert respondent_brief_date(payload, granted_on=None) is None


def test_an_undated_entry_is_skipped_rather_than_guessed() -> None:
    payload = {"ProceedingsandOrder": [{"Text": "Brief of respondent Acme Corp. filed."}]}
    assert respondent_brief_date(payload, granted_on=GRANT) is None


def test_the_first_qualifying_brief_wins() -> None:
    payload = _docket(
        ("Jun 2 2025", "Brief of respondent A filed."),
        ("Jul 8 2025", "Brief of respondent B filed."),
    )
    assert respondent_brief_date(payload, granted_on=GRANT) == date(2025, 6, 2)


@pytest.mark.parametrize(
    "text",
    [
        "Brief of petitioner Floyd Johnson filed.",
        "Brief of petitioners Department of Labor, et al. filed.",
        "Brief of petitioners Kousisis, et al. filed.",
        "Brief of the petitioner filed.  (Distributed)",
        "Brief of petitioners Federal Communications Commission, et al. filed. VIDED.",
    ],
)
def test_the_petitioners_merits_brief_reads_off_its_entry(text: str) -> None:
    assert is_petitioner_merits_brief(text)


@pytest.mark.parametrize(
    "text",
    [
        "Brief amicus curiae of Institute for Justice filed.",  # the anchor refuses it
        "Brief of amici curiae Kansas, et al. in support of petitioners filed.",
        "Brief of petitioner Acme Corp. in support of respondents filed.",
        "Brief of petitioner Acme Corp. in opposition filed.",
        "Reply of petitioner Acme Corp. filed.",  # the reply is its own entry family
        "Reply Brief of petitioner Acme Corp. filed. (Distributed)",
        "Motion of petitioner to dismiss the petition filed.",
        "Brief of respondent Acme Corp. filed.",  # the other side
    ],
)
def test_the_petitioner_predicate_refuses_everything_else(text: str) -> None:
    assert not is_petitioner_merits_brief(text)


def test_the_two_side_predicates_never_take_the_same_entry() -> None:
    # Whatever else they disagree about, no entry is both sides' brief — which is
    # what lets the document selector run them as two arms of one chain.
    for text in (
        "Brief of petitioner Floyd Johnson filed.",
        "Brief of respondent United States filed.",
        "Brief of respondents Mi Familia Vota, et al. in support of petitioners filed.",
        "Brief amicus curiae of Cato Institute filed.",
    ):
        assert not (is_petitioner_merits_brief(text) and is_respondent_merits_brief(text))


def test_filings_that_merely_mention_a_respondent_do_not_match() -> None:
    # The start anchor is what separates the brief from the rest of the docket.
    for text in (
        "Blanket Consent filed by Respondent, Texas",
        "Motion for divided argument filed by respondents.",
        "Motion of respondent for leave to file the joint appendix under seal filed.",
        "Record received from the United States Court of Appeals for the Ninth Circuit.",
    ):
        assert respondent_brief_date(_docket(("Jun 2 2025", text)), granted_on=GRANT) is None


# --- the reply on the merits -------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        # Real post-grant docket entries, each one the reply on a case carrying
        # committed merits cells.
        "Reply of petitioner Michael Salazar filed.",
        "Reply of petitioners Winston R. Anderson, et al. filed.",
        "Reply of petitioner Floyd Johnson filed.  (Distributed)",
        # The Clerk's other shapes: the collective caption, the unnamed party,
        # and the "Reply Brief" spelling.
        "Reply of Federal Petitioners filed.  VIDED. (Distributed)",
        "Reply of petitioner filed.  (Distributed)",
        "Reply Brief of petitioner Acme Corp. filed. (Distributed)",
    ],
)
def test_the_petitioners_reply_is_read_from_its_entry(text: str) -> None:
    assert is_petitioner_merits_reply(text)
    assert not is_respondent_merits_reply(text)


@pytest.mark.parametrize(
    ("text", "respondent"),
    [
        # A sur-reply the Court's briefing schedule allowed is that side's reply.
        ("Sur-reply of respondents City of Springfield, Ohio, et al. filed.  (Distributed)", True),
        ("Surreply of respondent Coastal Freight Lines filed.", True),
        ("Sur reply brief for the respondents filed.", True),
        ("Sur-reply of petitioner Acme Corp. filed.", False),
    ],
)
def test_a_sur_reply_is_read_as_the_sides_reply(text: str, respondent: bool) -> None:
    assert is_respondent_merits_reply(text) is respondent
    assert is_petitioner_merits_reply(text) is not respondent


def test_the_respondents_reply_is_read_on_the_same_terms() -> None:
    # The rarer side — a cross-petition, or a judgment the Court appointed an
    # amicus to defend — read rather than left out, so neither side is reached
    # more loosely than the other.
    text = "Reply of respondent New Jersey Transit Corporation filed.  VIDED. (Distributed)"
    assert is_respondent_merits_reply(text)
    assert not is_petitioner_merits_reply(text)


@pytest.mark.parametrize(
    "text",
    [
        # A reply on a collateral motion is not merits advocacy. The unpartied
        # forms fall outside the anchor; the partied one satisfies it word for
        # word and is excluded explicitly, because each arm closes on its first
        # match and a motion reply would take the side's slot from its real one.
        "Reply on motion to intervene filed. (Distributed)",
        "Reply in support of motion of Missouri, et al. to intervene filed.",
        "Reply of petitioners in support of motion for divided argument filed.",
        "Reply of respondent in support of motion to expedite consideration filed.",
        "Reply of petitioner in support of application for a stay filed.",
        # Recorded under the filer's name with no side word: unreachable by
        # any party-word anchor, so the text alone places nothing.
        "Reply of AT&T, Inc. and Verizon Communications Inc. filed (April 13, 2026).",
        "Reply letter (No. 21-1596) filed.",
        # A sur-reply on collateral practice, in the Clerk's spellings.
        "Sur-reply in support of suggestion of mootness filed by respondents Washington, et al.",
        "Sur-reply letter regarding respondents lodging proposal filed by petitioner.",
        "Sur-reply of respondents in support of motion for divided argument filed.",
        # A party replying in support of its opponent is real advocacy, but not
        # that side's own — excluded on the same reading its brief is.
        "Reply of respondent United States in support of petitioner filed.",
        # And the amicus, which the anchor refuses before any exclusion is read.
        "Reply brief amicus curiae of Cato Institute filed.",
    ],
)
def test_entries_that_are_not_a_sides_own_merits_reply(text: str) -> None:
    assert not is_petitioner_merits_reply(text)
    assert not is_respondent_merits_reply(text)


def test_the_opening_brief_and_the_reply_are_never_the_same_entry() -> None:
    # The four predicates are four arms of one chain in the document selector, so
    # no entry may satisfy two of them.
    for text in (
        "Brief of petitioner Floyd Johnson filed.",
        "Brief of respondent United States filed.",
        "Reply of petitioner Floyd Johnson filed.",
        "Reply of respondent New Jersey Transit Corporation filed.",
    ):
        matched = [
            is_petitioner_merits_brief(text),
            is_respondent_merits_brief(text),
            is_petitioner_merits_reply(text),
            is_respondent_merits_reply(text),
        ]
        assert sum(matched) == 1


def test_the_confession_of_error_reply_is_still_a_reply() -> None:
    # "in support of reversal" / "in support of vacatur" is a respondent agreeing
    # with the petitioner on the outcome — real merits advocacy, and not the
    # collateral-motion shape the exclusion above is aimed at.
    for text in (
        "Reply of respondents in support of reversal filed.",
        "Reply of respondent United States in support of vacatur filed.",
        # The partial spellings are replies on the same reading.
        "Reply of respondents Arizona, et al. in partial support of reversal filed.",
        "Reply of respondent United States partially supporting vacatur filed.",
    ):
        assert is_respondent_merits_reply(text)


def test_a_reply_carries_no_merits_moment() -> None:
    # The milestone this module dates is the respondent's opening brief; a reply
    # is a document the selector fetches, never a moment.
    payload = _docket(
        ("Mar 4 2025", "Petition GRANTED."),
        ("Jun 2 2025", "Reply of respondent Penny Clarkston filed."),
    )
    assert respondent_brief_date(payload, granted_on=GRANT) is None
