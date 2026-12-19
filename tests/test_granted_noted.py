"""The Granted & Noted list parser and its comparison with a lineup reading.

The fixture text is shaped the way the lists' text layers extract, one quirk
per Term: letter-spaced labels and names, ``&``-separated codes, jointly
written opinions, docket markers run into the number, and a consolidated case
printed as two entries joined by "(with No. …)".
"""

from __future__ import annotations

from datetime import date

from fedcourtsai.pipeline.granted_noted import (
    CHIEF,
    by_docket,
    disagreements,
    original_dockets,
    parse_granted_noted,
    summarize,
)
from fedcourtsai.pipeline.justices import bench_on
from fedcourtsai.pipeline.lineup import WritingKind

LIST = """SUPREME COURT OF THE UNITED STATES
GRANTED & NOTED LIST
OCTOBER TERM 2025 CASES FOR ARGUMENT
- 1 -
24-38  CFX LITTLE V. HECOX
   Court:  USCA-9     Granted:  7/3/25
   Argument Date:  1/13/26     Decided:  6/30/26 (with No. 24-43)
   Result:  REVERSED AND REMANDED—see opinion West Virginia v. B. P. J.,
      No. 24-43
24-43  CFX WEST VIRGINIA V. B. P. J.
   Court:  USCA-4     Granted:  7/3/25
   Argument Date:  1/13/26   Decided:  6/30/26 (with No. 24-38)
   Author:  J. Kavanaugh    Other:  Thomas (C); Gorsuch (C);
          Sotomayor (C/J/P, D/P);
          Jackson (C/J/P, D/P)
   Result:  REVERSED AND REMANDED
24-171#       CFX COX COMMUNICATIONS, INC. V. SONY MUSIC ENTERTAINMENT
   Court:  USCA-4     Granted:  6/30/25
   Argument Date:  12/1/25   Decided:  3/25/26
   Author:  J. Thomas    Other:  Sotomayor (C/J)
   Result:  REVERSED AND REMANDED
20-512)*
20-520)*
CFX
CFX
NCAA V. ALSTON
   A u t h o r : C h i e f J u s t i c e
   R e s u l t : AFFIRMED
  Decided: 6/21/21
Other: Breyer (C/P & C/J); Sotomayor & Kagan (D)
19-199 CFX TORRES V. MADRID
   Argument Date: 10/14/20   Decided: 3/25/21
 Author: J. Sotomayo r Other: Gorsuch (D - as to Part II)
   R e s u l t : VACATED
"""


def test_entries_groups_dates_and_authors_are_read() -> None:
    index = by_docket(parse_granted_noted(LIST))
    cox = index["24-171"]
    assert (cox.decided, cox.author) == (date(2026, 3, 25), "Thomas")
    assert cox.others == (("Sotomayor", WritingKind.concurrence_in_judgment),)

    alston = index["20-520"]
    assert alston.dockets == ("20-512", "20-520")
    assert alston.author == CHIEF
    assert set(alston.others) == {
        ("Breyer", WritingKind.concurrence_in_part),
        ("Sotomayor", WritingKind.dissent),
        ("Kagan", WritingKind.dissent),
    }


def test_a_case_decided_with_another_takes_that_entry() -> None:
    """The listing prints 24-43 alone; the list joins 24-38 to its opinion."""
    index = by_docket(parse_granted_noted(LIST))
    hecox = index["24-38"]
    assert hecox is index["24-43"]
    assert set(hecox.dockets) == {"24-38", "24-43"}
    assert hecox.author == "Kavanaugh"
    assert ("Jackson", WritingKind.concurrence_in_part_dissent_in_part) in hecox.others


def test_a_letter_spaced_name_resolves_and_a_qualified_code_is_a_problem() -> None:
    torres = by_docket(parse_granted_noted(LIST))["19-199"]
    assert torres.author == "Sotomayor"
    assert torres.others == ()
    assert torres.problems == ("Gorsuch's codes ['D-astoPartII'] name no known writing kind",)


def test_a_matching_reading_agrees_and_each_difference_is_named() -> None:
    entry = by_docket(parse_granted_noted(LIST))["24-43"]
    bench = bench_on(date(2026, 6, 30))
    reading = summarize(
        [
            (WritingKind.opinion_of_the_court, ("Kavanaugh",)),
            (WritingKind.concurrence, ("Thomas",)),
            (WritingKind.concurrence, ("Gorsuch",)),
            (WritingKind.concurrence_in_part_dissent_in_part, ("Sotomayor",)),
            (WritingKind.concurrence_in_part_dissent_in_part, ("Jackson",)),
        ]
    )
    assert disagreements(entry, reading, bench=bench, decided=date(2026, 6, 30)) == []
    wrong = summarize(
        [
            (WritingKind.opinion_of_the_court, ("Barrett",)),
            (WritingKind.dissent, ("Thomas",)),
        ]
    )
    found = disagreements(entry, wrong, bench=bench, decided=date(2026, 7, 1))
    assert "the list dates the decision 2026-06-30, the opinion 2026-07-01" in found
    assert "the list's author is Kavanaugh, the lineup's Barrett" in found
    assert "the lineup reads Thomas (dissent), the list does not" in found
    assert "the list prints Gorsuch (concurrence), the lineup does not" in found


def test_the_chief_justice_is_seated_at_comparison() -> None:
    entry = by_docket(parse_granted_noted(LIST))["20-512"]
    bench = bench_on(date(2021, 6, 21))
    reading = summarize(
        [
            (WritingKind.opinion_of_the_court, ("Roberts",)),
            (WritingKind.concurrence_in_part, ("Breyer",)),
            (WritingKind.dissent, ("Sotomayor", "Kagan")),
        ]
    )
    assert disagreements(entry, reading, bench=bench, decided=date(2021, 6, 21)) == []


def test_a_letter_spaced_decided_and_a_wrapped_with_are_read() -> None:
    text = (
        "19-1\n   D e c i d e d : 3 / 25 / 21 (with\n"
        + "   No.\n19-2)\n   A u t h o r : J. Thomas\n19-2 CFX X V. Y\n"
        + "   Decided: 3/25/21\n   Author: J. Thomas\n"
    )
    entries = parse_granted_noted(text)
    assert [e.dockets for e in entries] == [("19-1",), ("19-2",)]
    assert entries[0].decided == date(2021, 3, 25)
    assert entries[0].author == "Thomas"


def test_an_entry_with_no_decision_date_never_agrees() -> None:
    (entry,) = parse_granted_noted("20-1 CFX X V. Y\n   Author: J. Thomas\n")
    reading = summarize([(WritingKind.opinion_of_the_court, ("Thomas",))])
    found = disagreements(entry, reading, bench=bench_on(date(2021, 3, 1)), decided=None)
    assert "the list prints no decision date that could be read" in found
    assert "the opinion prints no decision date that could be read" in found


def test_the_grant_the_argument_and_the_case_codes_are_read() -> None:
    text = (
        "156, Orig. *  NEW YORK V. NEW JERSEY\n   Argument Date:  2/27/23\n"
        + "25-238)1 CFX VIRAMONTES V. COOK COUNTY\n25-566)2 CSY GRANT V. HIGGINS\n"
        + "   Court:  1USCA-7; 2USCA-2   Granted:  6/30/26\n   Argument Date:  12/2/26\n"
        + "24-109)  ATX LOUISIANA V. CALLAIS\n"
        + "   Court:  USDC-W. Dist., LA   Noted:  11/4/24\n   Argument Date:  3/24/25 (OT `24)\n"
        + "               Reargument Date:  10/15/25   Decided:  4/29/26\n"
        + "22-1 * CFX X V. Y\n   G r a n t e d :  1/13/23\n"
        + "   Argument Date:  2/27/23\n   Rescheduled Argument Date:  3/1/23\n"
        + "23-9 CFX P V. Q\n   Court:  USCA-4\n"
        + "22-51   ) CFX R V. S\n24-20  ) # CFX T V. U\n   Granted*:  1/13/23\n"
    )
    pair, appeal, moved, bare, spaced = parse_granted_noted(text)
    # A space before the parenthesis, a unanimity marker, a footnoted label.
    assert spaced.codes == (("22-51", "CFX"), ("24-20", "CFX"))
    assert spaced.granted == date(2023, 1, 13)
    assert pair.granted == date(2026, 6, 30)
    assert pair.argument == date(2026, 12, 2)
    assert pair.codes == (("25-238", "CFX"), ("25-566", "CSY"))
    # An appeal's probable jurisdiction is noted, and a reargument is the argument.
    assert (appeal.granted, appeal.argument) == (date(2024, 11, 4), date(2025, 10, 15))
    assert appeal.codes == (("24-109", "ATX"),)
    assert (moved.granted, moved.argument) == (date(2023, 1, 13), date(2023, 3, 1))
    assert (bare.granted, bare.argument) == (None, None)
    assert original_dockets(text) == ["156, Orig."]


def test_a_merged_entry_keeps_its_dates_and_every_code() -> None:
    text = (
        "24-43 CFX A V. B\n   Granted:  7/3/25\n   Decided:  6/30/26\n   Author:  J. Kagan\n"
        + "24-38 CFX C V. D\n   Granted:  7/3/25\n   Decided:  6/30/26 (with No. 24-43)\n"
    )
    merged = by_docket(parse_granted_noted(text))["24-38"]
    assert merged.dockets == ("24-43", "24-38")
    assert merged.granted == date(2025, 7, 3)
    assert merged.codes == (("24-43", "CFX"), ("24-38", "CFX"))


REARGUED = """24-109)  ATX LOUISIANA V. CALLAIS
24-110)  ATX ROBINSON V. CALLAIS
   Court:  USDC-W. Dist., LA   Noted:  11/4/24
   Argument Date:  3/24/25 (OT `24)
   Order:  6/27/25 \u2013 Cases restored to the calendar for reargument
         Other:  6/27/25 \u2013 Thomas (D)
               Reargument Date:  10/15/25   Decided:  4/29/26
   Author:  J. Alito     Other:  Thomas (C); Kagan (D)
   Result:  AFFIRMED AND REMANDED
"""


def test_a_writing_on_a_dated_order_is_not_a_writing_on_the_decision() -> None:
    """A reargued case prints the dissent from its restoring order under that order."""
    (entry,) = parse_granted_noted(REARGUED)
    assert entry.problems == ()
    assert entry.dockets == ("24-109", "24-110")
    assert entry.decided == date(2026, 4, 29) and entry.argument == date(2025, 10, 15)
    assert entry.author == "Alito"
    assert entry.others == (
        ("Thomas", WritingKind.concurrence),
        ("Kagan", WritingKind.dissent),
    )


def test_a_dated_other_does_not_swallow_the_lines_after_it() -> None:
    wrapped = REARGUED.replace(
        "   Author:  J. Alito     Other:  Thomas (C); Kagan (D)\n", "   Author:  J. Alito\n"
    )
    (entry,) = parse_granted_noted(wrapped)
    assert entry.problems == () and entry.others == () and entry.author == "Alito"


RESULT_AS_AUTHOR = """21-12 ATX FEDERAL ELECTION COMM'N V. TED CRUZ FOR SENATE
Court:  USDC-DC Juris Postponed:  9/30/21
   Argument Date: 1/19/22   Decided: 5/16/22
 Author: Chief Justice  Other: Kagan (D)
   Author: AFFIRMED
"""


def test_a_result_printed_under_the_author_label_names_no_author() -> None:
    (entry,) = parse_granted_noted(RESULT_AS_AUTHOR)
    assert entry.problems == ()
    assert entry.author == CHIEF
    assert entry.others == (("Kagan", WritingKind.dissent),)


def test_an_unknown_author_is_still_a_problem() -> None:
    for printed in ("J. Smith", "Affirmed", "X"):
        text = RESULT_AS_AUTHOR.replace("Author: AFFIRMED", f"Author: {printed}")
        (entry,) = parse_granted_noted(text)
        assert entry.problems == (f"the author {printed!r} is not on the roster",)


def test_capitals_that_name_an_author_are_read_and_a_lone_result_is_a_problem() -> None:
    (named,) = parse_granted_noted(RESULT_AS_AUTHOR.replace("Author: AFFIRMED", "Author: ALITO"))
    assert named.author == "Alito" and named.problems == ()
    (curiam,) = parse_granted_noted(
        RESULT_AS_AUTHOR.replace(" Author: Chief Justice  Other: Kagan (D)\n", "").replace(
            "AFFIRMED", "PER CURIAM"
        )
    )
    assert curiam.per_curiam and curiam.author is None and curiam.problems == ()
    (lone,) = parse_granted_noted(
        RESULT_AS_AUTHOR.replace(" Author: Chief Justice  Other: Kagan (D)\n", "")
    )
    assert lone.author is None
    assert lone.problems == ("the author 'AFFIRMED' is not on the roster",)


def test_a_dated_other_on_the_decisions_own_day_is_a_problem() -> None:
    same_day = REARGUED.replace("Other:  6/27/25", "Other:  4/29/26")
    (entry,) = parse_granted_noted(same_day)
    assert entry.problems == ("a dated other writing is not on an order before the decision",)
