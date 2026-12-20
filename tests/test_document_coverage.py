"""Cert-stage document coverage: the reply, the invited brief, the appendix and its cut.

The selector arms for the petitioner's cert-stage reply, the Solicitor General's
invited brief and the separately linked appendix; the widened opposition arm; a
consolidation lead's preference for its own merits filings; and the
appendix-aware cut that keeps a filing's body whole and every appendix item's
opening.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Mapping
from datetime import date
from typing import Any

import pytest

from fedcourtsai.corpus import CaseDocument
from fedcourtsai.pipeline import documents as documents_module
from fedcourtsai.pipeline.cert_signals import sg_brief_date
from fedcourtsai.pipeline.documents import (
    APPENDIX_BEARING_KINDS,
    BIO_URL_JOIN,
    FETCHED_DOCUMENT_KINDS,
    KIND_APPENDIX,
    KIND_APPLICATION,
    KIND_APPLICATION_REPLY,
    KIND_APPLICATION_RESPONSE,
    KIND_BRIEF_IN_OPPOSITION,
    KIND_CERT_REPLY,
    KIND_DESCRIPTIONS,
    KIND_MERITS_BRIEF_PETITIONER,
    KIND_MERITS_REPLY_PETITIONER,
    KIND_MERITS_REPLY_RESPONDENT,
    KIND_PETITION,
    KIND_SG_INVITED_BRIEF,
    TEXT_COVERAGE_KINDS,
    _appendix_start,
    cut_filing_text,
    extract_filing_text,
    extract_pdf_text,
    fetch_case_documents,
    link_entry_dates,
    select_documents,
    unheld_document_kinds,
)
from fedcourtsai.provision import document_manifest, documents_before
from tests.test_documents import _doc_client, _entry, _pdf_pages

_PETITION_URL = "https://www.supremecourt.gov/DocketPDF/25/25-700/petition.pdf"
_APPENDIX_URL = "https://www.supremecourt.gov/DocketPDF/25/25-700/appendix.pdf"


def _petition_entry() -> dict[str, object]:
    return {
        "Date": "Jan 09 2026",
        "Text": "Petition for a writ of certiorari filed. (Response due February 12, 2026)",
        "Links": [
            {"Description": "Petition", "DocumentUrl": _PETITION_URL},
            {"Description": "Appendix", "DocumentUrl": _APPENDIX_URL},
            {
                "Description": "Proof of Service",
                "DocumentUrl": "https://www.supremecourt.gov/pos.pdf",
            },
        ],
    }


def _docket(*entries: Mapping[str, Any], number: str = "25-700") -> dict[str, Any]:
    return {"CaseNumber": f"{number} ", "ProceedingsandOrder": [_petition_entry(), *entries]}


def _kinds(payload: Mapping[str, Any]) -> dict[str, str]:
    return {ref.kind: ref.url for ref in select_documents(payload)}


_BIO = _entry(
    "Apr 09 2026",
    "Brief of respondent Coastal Freight Lines in opposition filed.",
    url="https://www.supremecourt.gov/bio.pdf",
)
_REPLY_URL = "https://www.supremecourt.gov/reply.pdf"
_INVITATION: dict[str, Any] = {
    "Date": "May 18 2026",
    "Text": "The Solicitor General is invited to file a brief in this case expressing the "
    + "views of the United States.",
    "Links": [],
}
_SG_URL = "https://www.supremecourt.gov/sg.pdf"


# --- the cert-stage reply ---------------------------------------------------------


@pytest.mark.parametrize(
    "words",
    [
        # Docket phrasings, verbatim in shape (25-828, 25-918, 25-1192).
        "Reply of petitioner Harbor Pilots Association filed.  (Distributed)",
        "Reply of petitioners Harbor Pilots Association, et al. filed.",
        "Reply brief of petitioner Acme Corp. filed.",
        "Reply of petitioner Acme Corp. to brief in opposition filed.",
        "Reply of petitioner Acme Corp. submitted.",
    ],
)
def test_the_cert_stage_reply_is_selected(words: str) -> None:
    refs = _kinds(_docket(_BIO, _entry("Apr 27 2026", words, url=_REPLY_URL)))
    assert refs[KIND_CERT_REPLY] == _REPLY_URL
    # It is not read as merits advocacy: no grant, no merits kind.
    assert KIND_MERITS_REPLY_PETITIONER not in refs


@pytest.mark.parametrize(
    "words",
    [
        # Collateral practice that shares the opening and would take the one slot.
        "Reply of petitioner Acme Corp. in support of motion to expedite filed.",
        "Reply of petitioner Acme Corp. in support of application for stay filed.",
        "Reply of petitioner Acme Corp. to response to motion for leave filed.",
        "Reply of petitioner Acme Corp. to response to application filed.",
        "Reply of petitioner Acme Corp. to the response to suggestion of mootness filed.",
        # A party siding with its opponent, an amicus, rehearing, supplemental.
        "Reply of petitioner Acme Corp. in support of respondents filed.",
        "Reply of amicus curiae Pilots Union in support of petitioner filed.",
        "Reply of petitioner Acme Corp. in support of petition for rehearing filed.",
        "Reply of petitioner Acme Corp. to supplemental brief filed.",
        # A reply to the petition is the respondent's, and not this kind.
        "Reply of respondent Coastal Freight Lines filed.",
    ],
)
def test_a_paper_that_is_not_the_cert_reply_is_not_selected(words: str) -> None:
    assert KIND_CERT_REPLY not in _kinds(
        _docket(_BIO, _entry("Apr 27 2026", words, url=_REPLY_URL))
    )


def _served(payload: dict[str, Any], **sides: list[str]) -> dict[str, Any]:
    """``payload`` with each side's counsel blocks naming the given parties."""
    for side, names in sides.items():
        payload[side] = [{"PartyName": name, "Attorney": "A. Lawyer"} for name in names]
    return payload


def _named_reply_docket(words: str, **sides: list[str]) -> dict[str, Any]:
    sides.setdefault("Petitioner", ["Acme Corp., et al."])
    sides.setdefault("Respondent", ["Coastal Freight Lines"])
    return _served(_docket(_BIO, _entry("Apr 27 2026", words, url=_REPLY_URL)), **sides)


@pytest.mark.parametrize(
    "words",
    [
        # The filing system's entry before the Clerk's review: the filer's
        # served name and no side word.
        "Reply of Acme Corp., et al. submitted.",
        "Reply brief of Acme Corp., et al. submitted.",
        "Reply of Acme Corp., et al. filed.  (Distributed)",
        "Reply of Acme Corp., et al. filed (April 27, 2026). VIDED.",
    ],
)
def test_a_reply_naming_the_petitioner_by_name_is_the_cert_reply(words: str) -> None:
    refs = _kinds(_named_reply_docket(words))
    assert refs[KIND_CERT_REPLY] == _REPLY_URL


def test_a_named_reply_reads_each_petitioner_block_on_its_own() -> None:
    payload = _named_reply_docket(
        "Reply of Jane Roe submitted.", Petitioner=["Acme Corp., et al.", "Jane Roe"]
    )
    assert _kinds(payload)[KIND_CERT_REPLY] == _REPLY_URL


@pytest.mark.parametrize(
    ("words", "sides"),
    [
        # The other side's paper under the same caption.
        ("Reply of Coastal Freight Lines submitted.", {}),
        # A name the docket serves on both sides places nothing.
        ("Reply of Acme Corp., et al. submitted.", {"Respondent": ["Acme Corp."]}),
        ("Reply of Acme Corp., et al. submitted.", {"Other": ["Acme Corp."]}),
        # A name inside a petitioner's, or holding one, is not that petitioner.
        ("Reply of Acme submitted.", {"Petitioner": ["Acme Holdings Group"]}),
        ("Reply of Acme Holdings Group submitted.", {"Petitioner": ["Acme Holdings"]}),
        # A filer the docket does not serve at all, and a docket serving nobody.
        ("Reply of Pilots Union submitted.", {}),
        ("Reply of Acme Corp., et al. submitted.", {"Petitioner": []}),
        # Collateral practice, and a paper the Clerk did not take.
        ("Reply of Acme Corp., et al. in support of motion to expedite filed.", {}),
        ("Reply of Acme Corp., et al. in support of request for more time filed.", {}),
        (
            "Reply of Acme Corp., et al. not accepted for filing. (Corrected version submitted)",
            {},
        ),
        ("Reply of Acme Corp., et al. in support submitted.", {}),
        ("Reply of Acme Corp., et al. filed (not accepted).", {}),
        ("Reply of Acme Corp., et al. submitted. (Rejected)", {}),
        # A side word that is not the petitioner's, even beside a petitioner's name.
        ("Reply of intervenor Acme Corp., et al. submitted.", {}),
        ("Reply of applicant Acme Corp., et al. submitted.", {}),
    ],
)
def test_a_named_reply_that_is_not_the_petitioners_is_not_selected(
    words: str, sides: dict[str, list[str]]
) -> None:
    assert KIND_CERT_REPLY not in _kinds(_named_reply_docket(words, **sides))


def test_a_named_reply_is_bounded_to_the_pending_petition() -> None:
    after_grant = _served(
        _docket(
            _BIO,
            {"Date": "Jun 01 2026", "Text": "Petition GRANTED.", "Links": []},
            _entry("Sep 01 2026", "Reply of Acme Corp. submitted.", url=_REPLY_URL),
        ),
        Petitioner=["Acme Corp."],
    )
    after_denial = _served(
        _docket(
            _BIO,
            {"Date": "Jun 01 2026", "Text": "Petition DENIED.", "Links": []},
            _entry("Jun 20 2026", "Reply of Acme Corp. submitted.", url=_REPLY_URL),
        ),
        Petitioner=["Acme Corp."],
    )
    assert KIND_CERT_REPLY not in _kinds(after_grant)
    assert KIND_CERT_REPLY not in _kinds(after_denial)


_NAMED_REPLY = _entry("Apr 27 2026", "Reply of Acme Corp. submitted.", url=_REPLY_URL)
_STAY_APPLICATION: dict[str, Any] = {
    "Date": "Mar 02 2026",
    "Text": "Application (25A900) for a stay, submitted to Justice Kagan.",
    "Links": [],
}


def test_a_named_reply_is_read_only_after_an_opposition() -> None:
    # The name says who filed, not what the paper answers: with no opposition
    # above it the entry is not placed.
    payload = _served(_docket(_NAMED_REPLY), Petitioner=["Acme Corp."])
    assert KIND_CERT_REPLY not in _kinds(payload)
    # The reply naming its side needs no such reading.
    sided = _docket(_entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL))
    assert _kinds(sided)[KIND_CERT_REPLY] == _REPLY_URL


def test_a_named_reply_on_a_docket_carrying_an_application_is_not_placed() -> None:
    # An applicant's reply to the response is entered the same way, so on a
    # docket with an application the name cannot say which paper this is.
    payload = _served(_docket(_STAY_APPLICATION, _BIO, _NAMED_REPLY), Petitioner=["Acme Corp."])
    assert KIND_CERT_REPLY not in _kinds(payload)
    # An application docket, which opens on the application and carries no petition.
    application_docket = _served(
        {
            "CaseNumber": "25A900 ",
            "ProceedingsandOrder": [
                _STAY_APPLICATION,
                _entry(
                    "Mar 09 2026",
                    "Response to application from respondent Coastal Freight Lines filed.",
                    url="https://www.supremecourt.gov/response.pdf",
                ),
                _NAMED_REPLY,
            ],
        },
        Petitioner=["Acme Corp."],
    )
    assert KIND_CERT_REPLY not in _kinds(application_docket)


def test_a_named_reply_survives_malformed_party_lists() -> None:
    payload = _docket(_BIO, _NAMED_REPLY)
    payload["Petitioner"] = "Acme Corp."
    assert KIND_CERT_REPLY not in _kinds(payload)
    payload["Petitioner"] = [{"Attorney": "A. Lawyer"}, "Acme Corp.", {"PartyName": "Acme Corp."}]
    payload["Respondent"] = None
    assert _kinds(payload)[KIND_CERT_REPLY] == _REPLY_URL


def test_the_named_reading_refuses_an_entry_too_long_to_be_one() -> None:
    words = "Reply of Acme Corp." + " " * 5000 + "submitted."
    assert KIND_CERT_REPLY not in _kinds(_named_reply_docket(words, Petitioner=["Acme Corp."]))


def test_a_named_reply_and_its_rewritten_entry_are_one_reply() -> None:
    # The Clerk's review rewrites the entry in place: the same link, read under
    # either wording, is one row at one link.
    submitted = _named_reply_docket("Reply of Acme Corp., et al. submitted.")
    rewritten = _named_reply_docket("Reply of petitioners Acme Corp., et al. filed.")
    assert _kinds(submitted)[KIND_CERT_REPLY] == _kinds(rewritten)[KIND_CERT_REPLY]


def test_a_reply_after_the_grant_is_the_merits_reply_not_the_cert_reply() -> None:
    payload = _docket(
        _BIO,
        _entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL),
        {"Date": "Jun 01 2026", "Text": "Petition GRANTED.", "Links": []},
        _entry(
            "Sep 01 2026",
            "Reply of petitioner Acme Corp. filed.",
            url="https://www.supremecourt.gov/merits-reply.pdf",
        ),
    )
    refs = _kinds(payload)
    assert refs[KIND_CERT_REPLY] == _REPLY_URL
    assert refs[KIND_MERITS_REPLY_PETITIONER] == "https://www.supremecourt.gov/merits-reply.pdf"


# --- the merits reply named by its filer alone, and the sur-reply -----------------

_GRANT: dict[str, Any] = {"Date": "Jun 01 2026", "Text": "Petition GRANTED.", "Links": []}
_MERITS_OPENING = _entry(
    "Jul 20 2026", "Brief for the petitioners filed.", url="https://www.supremecourt.gov/pet.pdf"
)
_MERITS_ANSWER = _entry(
    "Aug 19 2026",
    "Brief of respondent Coastal Freight Lines filed.  (Distributed)",
    url="https://www.supremecourt.gov/resp.pdf",
)
_MERITS_REPLY_URL = "https://www.supremecourt.gov/merits-reply.pdf"
_SUR_REPLY_URL = "https://www.supremecourt.gov/sur-reply.pdf"


def _named_merits_reply_docket(
    words: str, *above: Mapping[str, Any], **sides: list[str]
) -> dict[str, Any]:
    sides.setdefault("Petitioner", ["Acme Corp., et al."])
    sides.setdefault("Respondent", ["Coastal Freight Lines"])
    entries = above or (_MERITS_OPENING, _MERITS_ANSWER)
    reply = _entry("Sep 18 2026", words, url=_MERITS_REPLY_URL)
    return _served(_docket(_GRANT, *entries, reply), **sides)


@pytest.mark.parametrize(
    "words",
    [
        # The Clerk's entry on a case granted from an application: the
        # petitioner's served name and no side word.
        "Reply of Acme Corp., et al. filed.  (Distributed)",
        "Reply brief of Acme Corp., et al. filed.",
        "Reply of Acme Corp., et al. submitted.",
    ],
)
def test_a_reply_naming_the_petitioner_by_name_is_the_merits_reply(words: str) -> None:
    refs = _kinds(_named_merits_reply_docket(words))
    assert refs[KIND_MERITS_REPLY_PETITIONER] == _MERITS_REPLY_URL
    assert KIND_MERITS_REPLY_RESPONDENT not in refs
    assert KIND_CERT_REPLY not in refs


def test_a_named_merits_reply_is_read_on_a_docket_granted_from_an_application() -> None:
    # The application above the grant closes the cert-stage by-name reading
    # and not this one: the applicant's reply is spelled with "applicant".
    payload = _served(
        {
            "CaseNumber": "26-426 ",
            "ProceedingsandOrder": [
                _STAY_APPLICATION,
                _entry(
                    "Mar 09 2026",
                    "Reply of applicant Acme Corp., et al. filed.",
                    url="https://www.supremecourt.gov/applicant-reply.pdf",
                ),
                {
                    "Date": "Jun 01 2026",
                    "Text": "Application (25A900) for stay presented to Justice Kagan and by "
                    + "her referred to the Court is granted. The application is treated as a "
                    + "petition for a writ of certiorari before judgment, and the petition is "
                    + "granted.",
                    "Links": [],
                },
                _MERITS_OPENING,
                _MERITS_ANSWER,
                _entry("Sep 18 2026", "Reply of Acme Corp., et al. filed.", url=_MERITS_REPLY_URL),
            ],
        },
        Petitioner=["Acme Corp., et al."],
        Respondent=["Coastal Freight Lines"],
    )
    assert _kinds(payload)[KIND_MERITS_REPLY_PETITIONER] == _MERITS_REPLY_URL


@pytest.mark.parametrize(
    ("words", "sides"),
    [
        # The other side's paper under the same caption, and a name on both sides.
        ("Reply of Coastal Freight Lines filed.", {}),
        ("Reply of Acme Corp., et al. filed.", {"Respondent": ["Acme Corp."]}),
        ("Reply of Acme Corp., et al. filed.", {"Other": ["Acme Corp."]}),
        # A filer the docket does not serve, and a name inside a petitioner's.
        ("Reply of Pilots Union filed.", {}),
        ("Reply of Acme filed.", {"Petitioner": ["Acme Holdings Group"]}),
        # Collateral practice, and a paper the Clerk did not take.
        ("Reply of Acme Corp., et al. in support of motion for divided argument filed.", {}),
        ("Reply of Acme Corp., et al. not accepted for filing. (To be resubmitted)", {}),
        # A side word that is not the petitioner's.
        ("Reply of applicant Acme Corp., et al. filed.", {}),
        ("Reply of intervenor Acme Corp., et al. filed.", {}),
    ],
)
def test_a_named_merits_reply_that_is_not_the_petitioners_is_not_selected(
    words: str, sides: dict[str, list[str]]
) -> None:
    refs = _kinds(_named_merits_reply_docket(words, **sides))
    assert KIND_MERITS_REPLY_PETITIONER not in refs
    assert KIND_MERITS_REPLY_RESPONDENT not in refs


def test_a_named_merits_reply_is_read_only_below_the_brief_it_answers() -> None:
    # Before the respondent's brief a paper opening "Reply of" answers
    # something else: a response on a motion, most often.
    words = "Reply of Acme Corp., et al. filed."
    early = _named_merits_reply_docket(words, _MERITS_OPENING)
    assert KIND_MERITS_REPLY_PETITIONER not in _kinds(early)
    # A Court-appointed amicus's brief is the brief defending the judgment too,
    # and a respondent's brief posting no link is still the brief answered.
    amicus = _entry(
        "Aug 19 2026",
        "Brief of Court-appointed amicus curiae in support of the judgment below filed.",
        url="https://www.supremecourt.gov/amicus.pdf",
    )
    linkless: dict[str, Any] = {**_MERITS_ANSWER, "Links": []}
    for answer in (amicus, linkless):
        payload = _named_merits_reply_docket(words, _MERITS_OPENING, answer)
        assert _kinds(payload)[KIND_MERITS_REPLY_PETITIONER] == _MERITS_REPLY_URL


def test_a_named_merits_reply_does_not_displace_the_sided_one() -> None:
    sided = _entry(
        "Sep 10 2026",
        "Reply of petitioners Acme Corp., et al. filed.",
        url="https://www.supremecourt.gov/sided.pdf",
    )
    payload = _named_merits_reply_docket(
        "Reply of Acme Corp., et al. filed.", _MERITS_OPENING, _MERITS_ANSWER, sided
    )
    assert _kinds(payload)[KIND_MERITS_REPLY_PETITIONER] == "https://www.supremecourt.gov/sided.pdf"


def test_a_named_merits_reply_is_not_read_on_a_consolidation_lead() -> None:
    # A lead carries every member's filings, so a name on it places nothing.
    words = "Reply of Acme Corp., et al. filed.  VIDED."
    payload = {**_named_merits_reply_docket(words), "CaseNumber": "25-500 "}
    assert _kinds(payload)[KIND_MERITS_REPLY_PETITIONER] == _MERITS_REPLY_URL
    payload["ProceedingsandOrder"].insert(2, _LEAD_CONSOLIDATION)
    assert KIND_MERITS_REPLY_PETITIONER not in _kinds(payload)


def test_a_members_own_named_merits_reply_is_kept_over_its_leads() -> None:
    # A member's own entries are read against its own party lists, and the
    # kind it holds is not borrowed.
    member = {
        **_named_merits_reply_docket("Reply of Acme Corp., et al. filed."),
        "CaseNumber": "25-701 ",
    }
    lead = _served(
        _docket(
            _GRANT,
            _entry(
                "Sep 20 2026",
                "Reply of petitioners Acme Corp., et al. filed.  VIDED.",
                url="https://www.supremecourt.gov/lead-reply.pdf",
            ),
            number="25-500",
        ),
        Petitioner=["Acme Corp., et al."],
        Respondent=["Coastal Freight Lines"],
    )
    refs = {ref.kind: ref.url for ref in select_documents(member, lead=lead)}
    assert refs[KIND_MERITS_REPLY_PETITIONER] == _MERITS_REPLY_URL


def test_a_named_merits_reply_is_not_borrowed_from_a_lead() -> None:
    lead = _named_merits_reply_docket("Reply of Acme Corp., et al. filed.  VIDED.")
    member = _served(
        _docket(_GRANT, number="25-701"),
        Petitioner=["Acme Corp., et al."],
        Respondent=["Coastal Freight Lines"],
    )
    refs = {ref.kind for ref in select_documents(member, lead=lead)}
    assert KIND_MERITS_REPLY_PETITIONER not in refs


@pytest.mark.parametrize(
    "words",
    [
        "Sur-reply of respondents Coastal Freight Lines, et al. filed.  (Distributed)",
        "Surreply of respondent Coastal Freight Lines filed.",
        "Sur-reply brief for the respondents filed.",
    ],
)
def test_a_respondents_sur_reply_is_its_merits_reply(words: str) -> None:
    payload = _docket(
        _GRANT,
        _MERITS_OPENING,
        _MERITS_ANSWER,
        _entry("Sep 18 2026", "Reply of petitioner Acme Corp. filed.", url=_MERITS_REPLY_URL),
        _entry("Sep 28 2026", words, url=_SUR_REPLY_URL),
    )
    refs = _kinds(payload)
    assert refs[KIND_MERITS_REPLY_PETITIONER] == _MERITS_REPLY_URL
    assert refs[KIND_MERITS_REPLY_RESPONDENT] == _SUR_REPLY_URL


def test_a_sur_reply_does_not_displace_the_sides_reply() -> None:
    payload = _docket(
        _GRANT,
        _entry("Sep 18 2026", "Reply of respondent Coastal Freight Lines filed.", url=_REPLY_URL),
        _entry(
            "Sep 28 2026",
            "Sur-reply of respondent Coastal Freight Lines filed.",
            url=_SUR_REPLY_URL,
        ),
    )
    assert _kinds(payload)[KIND_MERITS_REPLY_RESPONDENT] == _REPLY_URL


@pytest.mark.parametrize(
    "words",
    [
        # Collateral practice under the same word, verbatim in shape (21-404, 21-5592).
        "Sur-reply in support of suggestion of mootness filed by respondents Washington, et al.",
        "Sur-reply letter regarding respondents lodging proposal filed by petitioner.",
        "Sur-reply of respondents in support of motion for divided argument filed.",
    ],
)
def test_a_sur_reply_on_collateral_practice_is_not_selected(words: str) -> None:
    payload = _docket(
        _GRANT, _MERITS_OPENING, _MERITS_ANSWER, _entry("Sep 28 2026", words, url=_SUR_REPLY_URL)
    )
    refs = _kinds(payload)
    assert KIND_MERITS_REPLY_PETITIONER not in refs
    assert KIND_MERITS_REPLY_RESPONDENT not in refs


def test_a_sur_reply_before_the_grant_is_no_merits_reply() -> None:
    payload = _docket(
        _BIO,
        _entry(
            "May 01 2026",
            "Sur-reply of respondent Coastal Freight Lines filed.",
            url=_SUR_REPLY_URL,
        ),
        _GRANT,
    )
    assert KIND_MERITS_REPLY_RESPONDENT not in _kinds(payload)


def test_the_grant_date_decides_where_docket_order_disagrees() -> None:
    # An entry listed before the grant but dated after it is merits-stage: the
    # date bound is what keeps it out of the cert row when the order misleads.
    payload = _docket(
        _BIO,
        _entry("Sep 01 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL),
        {"Date": "Jun 01 2026", "Text": "Petition GRANTED.", "Links": []},
    )
    refs = _kinds(payload)
    assert KIND_CERT_REPLY not in refs
    assert refs[KIND_MERITS_REPLY_PETITIONER] == _REPLY_URL


def test_a_reply_after_a_denial_is_not_the_cert_reply() -> None:
    # The denial disposes of the petition; a reply entered after it belongs to a
    # rehearing sequence, whatever it is called.
    payload = _docket(
        _BIO,
        {"Date": "Jun 01 2026", "Text": "Petition DENIED.", "Links": []},
        _entry("Jun 20 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL),
    )
    assert KIND_CERT_REPLY not in _kinds(payload)


_SECOND_REPLY_URL = "https://www.supremecourt.gov/second-reply.pdf"
_CALLED_FOR_RESPONSE = _entry(
    "May 13 2026",
    "Brief of respondent Harbor Drayage Co. in opposition filed.",
    url="https://www.supremecourt.gov/called-for.pdf",
)
_SECOND_REPLY = _entry(
    "May 27 2026", "Reply of petitioner Acme Corp. filed.", url=_SECOND_REPLY_URL
)


def _two_reply_docket() -> dict[str, Any]:
    """A reply to the first opposition, a called-for response, and the reply to that."""
    return _docket(
        _BIO,
        _entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL),
        _CALLED_FOR_RESPONSE,
        _SECOND_REPLY,
    )


def test_every_cert_reply_is_taken_in_docket_order() -> None:
    replies = [ref for ref in select_documents(_two_reply_docket()) if ref.kind == KIND_CERT_REPLY]
    assert [(ref.url, ref.entry_date) for ref in replies] == [
        (_REPLY_URL, "Apr 27 2026"),
        (_SECOND_REPLY_URL, "May 27 2026"),
    ]


def test_a_reply_entered_twice_at_one_link_is_one_reply() -> None:
    payload = _docket(
        _BIO,
        _entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL),
        _entry(
            "Apr 28 2026", "Reply of petitioner Acme Corp. filed. (Distributed)", url=_REPLY_URL
        ),
    )
    replies = [ref for ref in select_documents(payload) if ref.kind == KIND_CERT_REPLY]
    assert [ref.entry_date for ref in replies] == ["Apr 27 2026"]


def test_a_second_reply_after_the_denial_is_not_taken() -> None:
    payload = _docket(
        _BIO,
        _entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL),
        {"Date": "Jun 01 2026", "Text": "Petition DENIED.", "Links": []},
        _entry("Jun 20 2026", "Reply of petitioner Acme Corp. filed.", url=_SECOND_REPLY_URL),
    )
    replies = [ref for ref in select_documents(payload) if ref.kind == KIND_CERT_REPLY]
    assert [ref.url for ref in replies] == [_REPLY_URL]


def _fetch_replies(payload: Mapping[str, Any], stored_urls: dict[str, str]) -> list[CaseDocument]:
    served = {
        _PETITION_URL: _pdf_pages(["QUESTION PRESENTED Whether X. PARTIES TO THE Acme."]),
        "https://www.supremecourt.gov/bio.pdf": _pdf_pages(["Deny the petition."]),
        "https://www.supremecourt.gov/called-for.pdf": _pdf_pages(["Harbor also says deny."]),
        _REPLY_URL: _pdf_pages(["The opposition concedes the split."]),
        _SECOND_REPLY_URL: _pdf_pages(["Harbor raises no vehicle problem."]),
    }
    with _doc_client(served) as client:
        return fetch_case_documents(
            client,
            "scotus/9025000700",
            payload,
            stored_urls=stored_urls,
            char_cap=10_000,
            today=date(2026, 5, 28),
        )


def test_a_lone_cert_reply_is_stored_raw_at_its_own_link() -> None:
    # The row a docket with one reply has always held: no header, the entry's
    # own date, the link itself as the key.
    payload = _docket(
        _BIO, _entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL)
    )
    reply = next(d for d in _fetch_replies(payload, {}) if d.kind == KIND_CERT_REPLY)
    assert reply.url == _REPLY_URL
    assert reply.entry_date == "Apr 27 2026"
    assert reply.text == "The opposition concedes the split."
    # Held at that link, nothing is fetched again.
    assert KIND_CERT_REPLY not in unheld_document_kinds(
        select_documents(payload), {KIND_CERT_REPLY: _REPLY_URL}
    )


def test_two_cert_replies_are_one_row_cut_reply_by_reply() -> None:
    payload = _two_reply_docket()
    reply = next(d for d in _fetch_replies(payload, {}) if d.kind == KIND_CERT_REPLY)
    assert reply.url == BIO_URL_JOIN.join(sorted([_REPLY_URL, _SECOND_REPLY_URL]))
    assert reply.entry_date == "Apr 27 2026"  # the earliest, as the opposition's row is
    assert reply.text == (
        "=== Reply of petitioner Acme Corp. filed. (Apr 27 2026) ===\n"
        + "The opposition concedes the split."
        + "\n\n=== Reply of petitioner Acme Corp. filed. (May 27 2026) ===\n"
        + "Harbor raises no vehicle problem."
    )
    links = link_entry_dates(payload)
    # A cell placed between the two reads the first reply and not the second.
    (placed,) = documents_before([reply], date(2026, 5, 14), link_dates=links)
    assert "The opposition concedes the split." in placed.text
    assert "Harbor raises no vehicle problem." not in placed.text
    assert placed.url == _REPLY_URL
    assert placed.entry_date == "Apr 27 2026"
    # One placed before either reads none; one placed after both, the row as stored.
    assert documents_before([reply], date(2026, 4, 27), link_dates=links) == []
    assert documents_before([reply], date(2026, 5, 28), link_dates=links) == [reply]


def test_a_stored_first_reply_is_refetched_once_a_second_is_docketed() -> None:
    payload = _two_reply_docket()
    stored = {
        KIND_PETITION: _PETITION_URL,
        KIND_APPENDIX: _APPENDIX_URL,
        KIND_BRIEF_IN_OPPOSITION: BIO_URL_JOIN.join(
            sorted(
                [
                    "https://www.supremecourt.gov/bio.pdf",
                    "https://www.supremecourt.gov/called-for.pdf",
                ]
            )
        ),
        KIND_CERT_REPLY: _REPLY_URL,
    }
    assert unheld_document_kinds(select_documents(payload), stored) == [KIND_CERT_REPLY]
    fetched = _fetch_replies(payload, stored)
    assert [d.kind for d in fetched] == [KIND_CERT_REPLY]
    assert "Harbor raises no vehicle problem." in fetched[0].text


def test_the_cert_reply_is_taken_from_its_main_document_only() -> None:
    entry: dict[str, Any] = {
        "Date": "Apr 27 2026",
        "Text": "Reply of petitioner Acme Corp. filed.",
        "Links": [
            {"Description": "Certificate of Word Count", "DocumentUrl": "https://x.gov/wc.pdf"},
            {"Description": "Main Document", "DocumentUrl": _REPLY_URL},
        ],
    }
    assert _kinds(_docket(_BIO, entry))[KIND_CERT_REPLY] == _REPLY_URL
    entry["Links"] = entry["Links"][:1]
    assert KIND_CERT_REPLY not in _kinds(_docket(_BIO, entry))


# --- the Solicitor General's invited brief ----------------------------------------


@pytest.mark.parametrize(
    "words",
    [
        "Brief amicus curiae of United States filed.",  # 25-828
        "Brief for the United States as amicus curiae filed.",
        "Brief of the United States as Amicus Curiae filed.",
        "Brief amicus curiae of the United States submitted.",
        # The filer under its full name.
        "Brief amicus curiae of United States of America filed.",  # 25-1002
        "Brief amicus curiae of the United States of America filed.",
        "Brief for the United States of America as amicus curiae filed.",
    ],
)
def test_the_invited_brief_is_selected_after_the_invitation(words: str) -> None:
    payload = _docket(_BIO, _INVITATION, _entry("Sep 15 2026", words, url=_SG_URL))
    assert _kinds(payload)[KIND_SG_INVITED_BRIEF] == _SG_URL
    # The sg-brief moment opens at the entry the document is stored from.
    assert sg_brief_date(payload) == date(2026, 9, 15)


def test_the_invited_brief_needs_the_invitation_before_it() -> None:
    words = "Brief for the United States as amicus curiae filed."
    uninvited = _docket(_BIO, _entry("Sep 15 2026", words, url=_SG_URL))
    assert KIND_SG_INVITED_BRIEF not in _kinds(uninvited)
    assert sg_brief_date(uninvited) is None
    # Docket order, not presence: an invitation entered after the brief does
    # not reach back to it.
    late = _docket(_BIO, _entry("Sep 15 2026", words, url=_SG_URL), _INVITATION)
    assert KIND_SG_INVITED_BRIEF not in _kinds(late)
    assert sg_brief_date(late) is None


@pytest.mark.parametrize("disposition", ["Petition GRANTED.", "Petition DENIED."])
def test_the_invited_brief_is_bounded_by_the_disposition(disposition: str) -> None:
    # A denial dates no merits stage, so only the docket order bounds it.
    words = "Brief for the United States as amicus curiae filed."
    payload = _docket(
        _BIO,
        _INVITATION,
        {"Date": "Jun 01 2026", "Text": disposition, "Links": []},
        _entry("Sep 15 2026", words, url=_SG_URL),
    )
    assert KIND_SG_INVITED_BRIEF not in _kinds(payload)
    assert sg_brief_date(payload) is None


@pytest.mark.parametrize(
    "words",
    [
        # Amici whose names open with the same two words.
        "Brief amicus curiae of United States Conference of Catholic Bishops filed.",
        "Brief of United States Senators as amici curiae filed.",
        "Brief amici curiae of The Chamber of Commerce of the United States of America filed.",
        # The full name opening a longer one is still another filer.
        "Brief amicus curiae of United States of America Chamber of Commerce filed.",
        "Brief amicus curiae of United States of America Rugby Football Union filed.",
        # The United States under its full name as a party.
        "Brief for the United States of America in opposition filed.",
        "Brief of respondent United States of America in opposition filed.",
        # Any other amicus brief stays unselected.
        "Brief amicus curiae of Pilots Union filed.",
        # The United States as a party is the opposition, not the invited brief:
        # without "amicus" the entry is not read as the invited one.
        "Brief for the United States in opposition filed.",
        "Brief for the United States filed.",
        # A supplemental brief opens on its own word.
        "Supplemental brief of the United States as amicus curiae filed.",
    ],
)
def test_other_amicus_and_united_states_filings_are_not_the_invited_brief(words: str) -> None:
    payload = _docket(_BIO, _INVITATION, _entry("Sep 15 2026", words, url=_SG_URL))
    assert KIND_SG_INVITED_BRIEF not in _kinds(payload)
    assert sg_brief_date(payload) is None


def test_a_first_invited_brief_without_its_document_is_not_replaced() -> None:
    """The document and the moment are one entry: a later brief never stands in."""
    words = "Brief for the United States as amicus curiae filed."
    linkless = {"Date": "Sep 15 2026", "Text": words, "Links": []}
    payload = _docket(
        _BIO,
        _INVITATION,
        linkless,
        _entry("Oct 02 2026", words, url="https://www.supremecourt.gov/sg2.pdf"),
    )
    assert KIND_SG_INVITED_BRIEF not in _kinds(payload)
    assert sg_brief_date(payload) == date(2026, 9, 15)
    undated = _docket(
        _BIO,
        _INVITATION,
        _entry("", words, url=_SG_URL),
        _entry("Oct 02 2026", words, url="https://www.supremecourt.gov/sg2.pdf"),
    )
    assert _kinds(undated)[KIND_SG_INVITED_BRIEF] == _SG_URL
    assert sg_brief_date(undated) is None


def test_the_sg_brief_moment_opens_at_the_first_invited_brief() -> None:
    """A second United States amicus brief does not move the moment's date."""
    words = "Brief for the United States as amicus curiae filed."
    payload = _docket(
        _BIO,
        _INVITATION,
        _entry("Sep 15 2026", words, url=_SG_URL),
        _entry("Oct 02 2026", words, url="https://www.supremecourt.gov/sg2.pdf"),
    )
    assert _kinds(payload)[KIND_SG_INVITED_BRIEF] == _SG_URL
    assert sg_brief_date(payload) == date(2026, 9, 15)


def test_no_amicus_brief_reaches_the_opposition_row() -> None:
    payload = _docket(
        _BIO,
        _INVITATION,
        _entry("Sep 15 2026", "Brief amicus curiae of United States filed.", url=_SG_URL),
    )
    refs = select_documents(payload)
    assert [r.url for r in refs if r.kind == KIND_BRIEF_IN_OPPOSITION] == [
        "https://www.supremecourt.gov/bio.pdf"
    ]


# --- the opposition arm's other spellings ------------------------------------------


@pytest.mark.parametrize(
    "words",
    [
        "Brief for the Federal Respondents filed.",  # 26-93
        "Brief of Federal Respondents filed.",  # 25-1325
        "Brief for the respondents in opposition filed.",
        "Brief for respondent Coastal Freight Lines filed.",
        "Response of respondents Coastal Freight Lines, et al. filed.",  # 25-1325
        "Response to petition from respondent Coastal Freight Lines filed.",  # 26-104
        "Response from respondent Coastal Freight Lines submitted.",
    ],
)
def test_the_opposition_arm_reads_the_courts_other_spellings(words: str) -> None:
    refs = select_documents(_docket(_entry("Apr 09 2026", words, url="https://x.gov/opp.pdf")))
    assert [r.url for r in refs if r.kind == KIND_BRIEF_IN_OPPOSITION] == ["https://x.gov/opp.pdf"]


@pytest.mark.parametrize(
    "words",
    [
        "Response to motion to expedite consideration from respondent Coastal Freight "
        + "Lines filed.",  # 25-918
        "Response of respondent Coastal Freight Lines to motion for divided argument filed.",
        "Response to application (26A12) from respondent Coastal Freight Lines filed.",
        "Response of respondent Coastal Freight Lines to petition for rehearing filed.",
        "Response of respondent Coastal Freight Lines to letter of petitioner filed.",
        "Response of respondent Coastal Freight Lines to the order of the Court filed.",
        "Response of respondent Coastal Freight Lines to suggestion of mootness filed.",
        "Response to motion to extend the time to file a response from petitioner Acme "
        + "Corp. filed.",  # 25-901
        "Brief for the United States as amicus curiae filed.",
        "Brief amicus curiae of Pilots Union in support of respondents filed.",
        "Supplemental brief of respondent Coastal Freight Lines filed.",  # 25-828
    ],
)
def test_the_opposition_arm_refuses_collateral_responses(words: str) -> None:
    refs = select_documents(_docket(_entry("Apr 09 2026", words, url="https://x.gov/opp.pdf")))
    assert KIND_BRIEF_IN_OPPOSITION not in {r.kind for r in refs}


def test_a_respondents_brief_after_the_grant_stays_out_of_the_opposition() -> None:
    payload = _docket(
        {"Date": "Jun 01 2026", "Text": "Petition GRANTED.", "Links": []},
        _entry(
            "Aug 01 2026", "Brief for the Federal Respondents filed.", url="https://x.gov/m.pdf"
        ),
    )
    assert KIND_BRIEF_IN_OPPOSITION not in _kinds(payload)


# --- the separately linked appendix -----------------------------------------------


def test_the_petitions_own_appendix_link_is_selected() -> None:
    refs = select_documents(_docket(_BIO))
    assert [(r.kind, r.url) for r in refs][:2] == [
        (KIND_PETITION, _PETITION_URL),
        (KIND_APPENDIX, _APPENDIX_URL),
    ]
    appendix = next(r for r in refs if r.kind == KIND_APPENDIX)
    assert appendix.entry_date == "Jan 09 2026"
    assert appendix.description.startswith("Petition for a writ of certiorari filed.")


def test_an_applications_appendix_link_is_selected() -> None:
    payload: dict[str, Any] = {
        "ProceedingsandOrder": [
            {
                "Date": "Oct 02 2026",
                "Text": "Application (26A12) for a stay of the mandate, submitted to Justice "
                + "Kagan.",
                "Links": [
                    {"Description": "Main Document", "DocumentUrl": "https://x.gov/app.pdf"},
                    {"Description": "Appendix", "DocumentUrl": "https://x.gov/app-appx.pdf"},
                ],
            }
        ]
    }
    assert _kinds(payload) == {
        KIND_APPLICATION: "https://x.gov/app.pdf",
        KIND_APPENDIX: "https://x.gov/app-appx.pdf",
    }


def test_an_appendix_link_on_any_other_entry_is_not_selected() -> None:
    # A brief in opposition that posts its own appendix keeps it out of the
    # appendix kind: that row is the case-opening filing's.
    entry: dict[str, Any] = {
        "Date": "Apr 09 2026",
        "Text": "Brief of respondent Coastal Freight Lines in opposition filed.",
        "Links": [
            {"Description": "Main Document", "DocumentUrl": "https://x.gov/bio.pdf"},
            {"Description": "Appendix", "DocumentUrl": "https://x.gov/bio-appx.pdf"},
        ],
    }
    payload = {"ProceedingsandOrder": [entry]}
    assert KIND_APPENDIX not in _kinds(payload)


def test_the_new_kinds_are_fetched_kinds_in_provisioning_order() -> None:
    assert FETCHED_DOCUMENT_KINDS[:8] == (
        KIND_PETITION,
        KIND_APPLICATION,
        KIND_APPENDIX,
        KIND_APPLICATION_RESPONSE,
        KIND_APPLICATION_REPLY,
        KIND_BRIEF_IN_OPPOSITION,
        KIND_CERT_REPLY,
        KIND_SG_INVITED_BRIEF,
    )
    # Every kind a cell can be handed describes itself in the manifest.
    assert set(TEXT_COVERAGE_KINDS) <= set(KIND_DESCRIPTIONS)
    payload = _docket(
        _BIO,
        _entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL),
        _INVITATION,
        _entry("Sep 15 2026", "Brief amicus curiae of United States filed.", url=_SG_URL),
    )
    assert [r.kind for r in select_documents(payload)] == [
        KIND_PETITION,
        KIND_APPENDIX,
        KIND_BRIEF_IN_OPPOSITION,
        KIND_CERT_REPLY,
        KIND_SG_INVITED_BRIEF,
    ]


# --- a consolidation lead's own merits filings ------------------------------------

_LEAD_CONSOLIDATION: dict[str, Any] = {
    "Date": "Apr 06 2026",
    "Text": "Because the Court has consolidated these cases for briefing and oral argument, "
    + "future filings and activity in the cases will now be reflected on the docket of "
    + "No. 25-500.  Subsequent filings in these cases must therefore be submitted through "
    + "the electronic filing system in No. 25-500.",
    "Links": [],
}


def _lead(*entries: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "CaseNumber": "25-500 ",
        "Petitioner": [{"PartyName": "Harbor Pilots Association", "Attorney": "Ida Lund"}],
        "Respondent": [{"PartyName": "Coastal Freight Lines", "Attorney": "Omar Haddad"}],
        "ProceedingsandOrder": [
            {
                "Date": "Nov 03 2025",
                "Text": "Petition for a writ of certiorari filed.",
                "Links": [{"Description": "Petition", "DocumentUrl": "https://x.gov/lead-pet.pdf"}],
            },
            {"Date": "Apr 06 2026", "Text": "Petition GRANTED.", "Links": []},
            _LEAD_CONSOLIDATION,
            *entries,
        ],
    }


_MEMBER_BRIEF = _entry(
    "May 20 2026",
    "Brief of petitioners Bay Tug Owners filed (as to 25-501).",
    url="https://x.gov/member-pet.pdf",
)
_LEAD_OWN_BRIEF = _entry(
    "Jun 01 2026",
    "Brief of petitioners Harbor Pilots Association filed (as to 25-500).",
    url="https://x.gov/lead-own.pdf",
)


def test_a_lead_selects_its_own_merits_brief_over_a_members() -> None:
    refs = _kinds(_lead(_MEMBER_BRIEF, _LEAD_OWN_BRIEF))
    assert refs[KIND_MERITS_BRIEF_PETITIONER] == "https://x.gov/lead-own.pdf"


def test_a_lead_reads_its_own_filer_where_the_clerk_marked_nothing() -> None:
    unmarked_member = _entry(
        "May 20 2026", "Brief of petitioners Bay Tug Owners filed.", url="https://x.gov/m.pdf"
    )
    unmarked_own = _entry(
        "Jun 01 2026",
        "Brief of petitioners Harbor Pilots Association filed.",
        url="https://x.gov/own.pdf",
    )
    refs = _kinds(_lead(unmarked_member, unmarked_own))
    assert refs[KIND_MERITS_BRIEF_PETITIONER] == "https://x.gov/own.pdf"


def test_a_lead_falls_back_to_an_unplaceable_filing_but_never_a_members_marked_one() -> None:
    unplaceable = _entry(
        "Jun 01 2026", "Brief for the petitioner filed.", url="https://x.gov/u.pdf"
    )
    assert _kinds(_lead(_MEMBER_BRIEF, unplaceable))[KIND_MERITS_BRIEF_PETITIONER] == (
        "https://x.gov/u.pdf"
    )
    assert KIND_MERITS_BRIEF_PETITIONER not in _kinds(_lead(_MEMBER_BRIEF))


def test_an_unconsolidated_docket_keeps_its_first_match() -> None:
    # The preference is a lead's alone: a docket with no consolidation entry
    # reads first-match as before, marks and all.
    payload = _lead(_MEMBER_BRIEF, _LEAD_OWN_BRIEF)
    payload["ProceedingsandOrder"] = [
        e for e in payload["ProceedingsandOrder"] if e is not _LEAD_CONSOLIDATION
    ]
    assert _kinds(payload)[KIND_MERITS_BRIEF_PETITIONER] == "https://x.gov/member-pet.pdf"


# --- the appendix-aware cut -------------------------------------------------------


def _page(label: str, size: int, *, top: str = "") -> str:
    """A page of roughly ``size`` characters: ``top`` lines, then ``label`` repeated.

    ``label`` is unique per page in every test that counts pages, so a page is
    kept exactly when its whole text is in the output (:func:`_kept`).
    """
    filler = (label + " ") * (size // (len(label) + 1))
    return f"{top}\n{filler}" if top else filler


def _kept(text: str, pages: list[str]) -> int:
    """How many of ``pages`` survive the cut whole."""
    return sum(1 for page in pages if page in text)


def _notes(text: str) -> list[str]:
    return re.findall(r"\[pipeline note: [^\]]*\]", text)


def test_under_the_cap_the_text_is_every_page_joined() -> None:
    pages = ["Body one.", "Body two.", "APPENDIX", "1a\nOpinion below."]
    for whole in (False, True):
        assert cut_filing_text(pages, char_cap=10_000, whole_appendix=whole) == (
            "\n".join(pages),
            False,
        )


def _bound_petition(
    *, body_pages: int, items: list[tuple[str, int]]
) -> tuple[list[str], list[list[str]]]:
    """A petition: ``body_pages`` body pages, an APPENDIX divider, then ``items``.

    Each item is (title, pages of ~2,000 characters), headed "Appendix X" and
    titled on its first page. Returns every page, and each item's pages.
    """
    pages = [_page(f"body{n}", 2_000, top=str(n + 1)) for n in range(body_pages)]
    pages.append("APPENDIX")
    grouped: list[list[str]] = []
    for letter, (title, count) in zip("ABCDEFGH", items, strict=False):
        item = [_page(f"{letter}page0", 2_000, top=f"Appendix {letter}\n{title}")]
        item += [_page(f"{letter}page{k}", 2_000) for k in range(1, count)]
        grouped.append(item)
        pages.extend(item)
    return pages, grouped


def test_the_body_is_never_cut_for_the_appendix() -> None:
    pages, _ = _bound_petition(
        body_pages=20, items=[("Opinion of the Court of Appeals", 60), ("Order", 2)]
    )
    text, cut = cut_filing_text(pages, char_cap=80_000)
    assert cut
    assert len(text) <= 80_000
    body = "\n".join(pages[:20])
    assert text.startswith(body)  # every body page, whole
    # The cut is stated where it falls, in the appendix.
    notes = _notes(text)
    assert notes and all("appendix item" in note for note in notes)
    assert text.index(notes[0]) > len(body)


def _petition_with_front_matter(table: list[str]) -> tuple[list[str], int]:
    """A petition whose front matter ends in ``table`` pages; returns it and its body's end.

    Cover, questions and contents, then the table of appendices, a
    twenty-page body, an APPENDIX divider and two lettered items.
    """
    front = ["Cover", "i\nQUESTIONS PRESENTED", "ii\nTABLE OF CONTENTS", *table]
    body = [_page(f"body{n}", 2_000, top=str(n + 1)) for n in range(20)]
    appendix = ["APPENDIX"]
    for letter, title in (("A", "Opinion of the Court of Appeals"), ("I", "Reply")):
        appendix.append(_page(f"{letter}page0", 2_000, top=f"Appendix {letter}\n{title}"))
        appendix += [_page(f"{letter}page{k}", 2_000) for k in range(1, 30)]
    return [*front, *body, *appendix], len(front) + len(body)


_ONE_ENTRY_LAST_PAGE = [
    "vi\nTABLE OF APPENDICES\n"
    + "Appendix A — Opinion of the Court of Appeals ........ 1a\n"
    + "Appendix B — Order of the District Court ........ 50a",
    "vii\nAppendix I \u2013 Reply in Support of the\n"
    + " Motion for Summary Judgment ........ 154a",
]
_NO_LEADERS_FOLIO_AT_FOOT = [
    "Appendix D\nOrder, Office of the Superintendent    App.124a\n"
    + "Appendix E\nOrder, Court of Appeals    App.133a\nxlviii",
]


@pytest.mark.parametrize("table", [_ONE_ENTRY_LAST_PAGE, _NO_LEADERS_FOLIO_AT_FOOT])
def test_a_table_of_appendices_is_not_where_the_appendix_starts(table: list[str]) -> None:
    """The table's pages print the front matter's page number, so none starts the appendix.

    Two shapes the contents test alone lets through: a table's last page
    carrying one entry, and a table set with no leaders at all.
    """
    pages, body_end = _petition_with_front_matter(table)
    assert _appendix_start(pages) == body_end
    text, cut = cut_filing_text(pages, char_cap=80_000)
    assert cut
    body = "\n".join(pages[:body_end])
    assert text.startswith(body)  # the argument is kept whole
    notes = _notes(text)
    assert notes and text.index(notes[0]) > len(body)


def test_a_page_printing_an_appendix_folio_is_not_front_matter() -> None:
    """A stray roman letter at the foot of the appendix's first page does not hide its start."""
    pages = [_page(f"body{n}", 2_000, top=str(n + 1)) for n in range(5)]
    opening = "1a\nAppendix A\nOpinion of the Court of Appeals\nv"
    assert _appendix_start([*pages, opening, _page("Apage1", 2_000)]) == 5


def test_a_roman_numeral_inside_a_page_is_not_its_page_number() -> None:
    """Only a page's first two lines and its last are read for the number."""
    opening = "Appendix A\nOpinion of the Court of Appeals\nPart\nii\nof the opinion follows here."
    pages = [_page(f"body{n}", 2_000, top=str(n + 1)) for n in range(5)]
    assert _appendix_start([*pages, opening, _page("Apage1", 2_000)]) == 5


def test_every_appendix_item_keeps_its_opening() -> None:
    pages, (first, second, third) = _bound_petition(
        body_pages=10,
        items=[
            ("Opinion of the Court of Appeals", 50),
            ("Opinion of the District Court", 50),
            ("Order denying rehearing", 1),
        ],
    )
    # A one-page rehearing order runs about a thousand characters.
    order = "Appendix C\nOrder denying rehearing\nThe petition for rehearing is denied."
    pages[-1] = third[0] = order
    text, _ = cut_filing_text(pages, char_cap=60_000)
    for item in (first, second):
        assert item[0][:1_500] in text  # its opening
        assert _kept(text, item) < len(item)  # and not the whole of it
    # The order is kept whole beside two long opinions.
    assert order in text


def test_on_a_petition_the_first_decision_is_completed_first() -> None:
    # Rule 14.1(i) order: the judgment under review heads the appendix, so it is
    # the one the leftover budget completes.
    pages, (opinion, order) = _bound_petition(
        body_pages=5,
        items=[("Opinion of the Court of Appeals", 30), ("Order of the District Court", 8)],
    )
    text, _ = cut_filing_text(pages, char_cap=80_000)
    assert _kept(text, opinion) == len(opinion)
    assert order[0][:1_500] in text and _kept(text, order) < len(order)


def test_on_an_application_the_short_orders_are_kept_whole_first() -> None:
    # The application's appendix (26A458's shape): a long district-court opinion,
    # then the two short orders the application turns on.
    pages, (opinion, stay, appeal) = _bound_petition(
        body_pages=5,
        items=[
            ("Opinion and order of the District Court", 60),
            ("Order of the District Court denying injunction pending appeal", 5),
            ("Order of the Court of Appeals denying injunction pending appeal", 8),
        ],
    )
    as_application, _ = cut_filing_text(pages, char_cap=50_000, short_decisions_first=True)
    assert _kept(as_application, stay) == len(stay)
    assert _kept(as_application, appeal) == len(appeal)
    assert 0 < _kept(as_application, opinion) < len(opinion)
    # Read as a petition, the first opinion takes the budget instead.
    as_petition, _ = cut_filing_text(pages, char_cap=50_000)
    assert _kept(as_petition, appeal) < len(appeal)
    assert _kept(as_petition, opinion) > _kept(as_application, opinion)


def test_record_material_yields_to_the_decisions() -> None:
    pages, (complaint, opinion) = _bound_petition(
        body_pages=5,
        items=[("Complaint for declaratory relief", 30), ("Opinion of the Court of Appeals", 30)],
    )
    text, _ = cut_filing_text(pages, char_cap=50_000)
    assert _kept(text, opinion) > _kept(text, complaint)
    assert complaint[0][:1_500] in text  # the complaint keeps its opening


def test_the_appendix_index_places_its_items() -> None:
    # No "Appendix X" headings: the items are found by the folio the index names
    # and each page prints (25-918's separately linked appendix, in shape).
    index = "\n".join(
        [
            "APPENDIX TABLE OF CONTENTS",
            "Complaint of the plaintiffs .......... A1",
            "Opinion of the Court of Appeals .......... A11",
        ]
    )
    complaint = [_page(f"complaint{n}", 2_000, top=f"A{n}") for n in range(1, 11)]
    opinion = [_page(f"opinion{n}", 2_000, top=f"A{n}") for n in range(11, 21)]
    pages = [index, *complaint, *opinion]
    text, cut = cut_filing_text(pages, char_cap=25_000, whole_appendix=True)
    assert cut and len(text) <= 25_000
    # The opinion, read as a decision, is completed before the complaint; the
    # complaint keeps its opening.
    assert _kept(text, opinion) == len(opinion)
    assert complaint[0][:1_500] in text and _kept(text, complaint) < len(complaint)


def test_running_headers_split_an_appendix_without_headings() -> None:
    first = [
        _page(f"dist{n}", 2_000, top=f"ORDER ON MOTION FOR PRELIMINARY INJUNCTION - {n}")
        for n in range(1, 31)
    ]
    second = [
        _page(f"stay{n}", 2_000, top=f"ORDER ON EMERGENCY MOTION FOR STAY - {n}")
        for n in range(1, 4)
    ]
    pages = [*first, *second]
    text, _ = cut_filing_text(
        pages, char_cap=20_000, whole_appendix=True, short_decisions_first=True
    )
    assert _kept(text, second) == len(second)  # the short order, whole
    assert 0 < _kept(text, first) < len(first)


def test_a_filing_with_no_appendix_read_is_head_cut_with_a_note() -> None:
    pages = [_page(f"p{n}", 2_000) for n in range(20)]
    text, cut = cut_filing_text(pages, char_cap=10_000)
    assert cut and len(text) <= 10_000
    (note,) = _notes(text)
    assert "of this filing omitted" in note and "10,000-character" in note
    assert text.endswith(note)


def test_a_body_that_fills_the_cap_takes_the_appendix_with_it() -> None:
    pages, _ = _bound_petition(body_pages=10, items=[("Opinion", 5)])
    text, cut = cut_filing_text(pages, char_cap=15_000)
    assert cut and len(text) <= 15_000
    (note,) = _notes(text)
    assert "its appendix included" in note
    assert "Apage0" not in text


def test_the_filings_own_contents_page_is_not_its_appendix() -> None:
    # The table of contents lists the appendix items under the same headings,
    # with leaders; reading the start there would spend the body on the appendix.
    contents = "\n".join(
        [
            "TABLE OF CONTENTS",
            "Appendix A",
            "Opinion of the Court of Appeals ........ 1a",
            "Appendix B",
            "Order denying rehearing ........ 30a",
        ]
    )
    pages = [
        "cover",
        "QUESTION PRESENTED",
        "parties",
        contents,
        *(_page(f"body{n}", 2_000) for n in range(10)),
    ]
    pages += ["APPENDIX", *(_page("opinion", 2_000, top="Appendix A") for _ in range(30))]
    text, _ = cut_filing_text(pages, char_cap=40_000)
    assert "body9" in text  # the body survived whole
    assert documents_module._appendix_start(pages) == 14


@pytest.mark.parametrize(
    ("title", "decision"),
    [
        ("Opinion of the U.S. Court of Appeals for the Ninth Circuit", True),
        ("ORDER ON MOTION FOR PRELIMINARY INJUNCTION (DKT. NO. 36) - 1", True),
        ("Order Granting Motion to Intervene", True),
        ("District court order denying injunction pending appeal", True),
        ("Civil Judgment, United States District Court", True),
        ("Motion to vacate the order below", False),
        ("First Amended Complaint, United States District Court", False),
        ("Intervenor-Appellants' Opening Brief", False),
        ("Relevant Constitutional and Statutory Provisions", False),
    ],
)
def test_an_items_title_says_whether_it_is_a_decision(title: str, decision: bool) -> None:
    assert documents_module._AppendixItem(0, 1, title).is_decision is decision


def test_every_cut_stays_within_the_cap() -> None:
    for body_pages in (0, 5, 30, 70):
        for item_count in (1, 3, 8):
            pages, _ = _bound_petition(
                body_pages=body_pages, items=[(f"Order {n}", 7) for n in range(item_count)]
            )
            for cap in (10_000, 40_000, 150_000):
                for short in (False, True):
                    text, _ = cut_filing_text(pages, char_cap=cap, short_decisions_first=short)
                    assert len(text) <= cap


# --- extraction and the stored row ------------------------------------------------


def test_extract_filing_text_cuts_only_the_appendix_bearing_kinds() -> None:
    pages = [
        "Body " * 400,
        "APPENDIX",
        *(f"Appendix A\nOpinion {n} " + "x" * 3_000 for n in range(6)),
    ]
    pages = ["c", "q", "p", *pages]
    data = _pdf_pages(pages)
    plain = extract_pdf_text(data, char_cap=8_000)
    assert plain.truncated and "pipeline note" not in plain.text
    assert KIND_CERT_REPLY not in APPENDIX_BEARING_KINDS
    # The other kinds take the plain head cut, with the filing readers' note
    # over the fixture's three one-letter front pages.
    head_cut = extract_filing_text(data, kind=KIND_CERT_REPLY, char_cap=8_000)
    assert head_cut == extract_pdf_text(data, char_cap=8_000, note_unread=True)
    assert head_cut.truncated and head_cut.text.count("[pipeline note:") == 1
    cut = extract_filing_text(data, kind=KIND_PETITION, char_cap=8_000)
    assert cut.truncated and cut.pages == len(pages)
    assert "pipeline note" in cut.text and len(cut.text) <= 8_000
    assert ("Body " * 400).strip() in cut.text


def test_the_new_kinds_reach_the_stored_rows_and_the_manifest() -> None:
    payload = _docket(
        _BIO,
        _entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL),
        _INVITATION,
        _entry("Sep 15 2026", "Brief amicus curiae of United States filed.", url=_SG_URL),
    )
    long_appendix = [f"Appendix A\nOpinion page {n} " + "y" * 3_000 for n in range(10)]
    served = {
        _PETITION_URL: _pdf_pages(["QUESTION PRESENTED Whether X. PARTIES TO THE Acme."]),
        _APPENDIX_URL: _pdf_pages(long_appendix),
        "https://www.supremecourt.gov/bio.pdf": _pdf_pages(["Deny."]),
        _REPLY_URL: _pdf_pages(["The opposition misreads the record."]),
        _SG_URL: _pdf_pages(["The petition should be granted."]),
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000700",
            payload,
            stored_urls={},
            char_cap=12_000,
            today=date(2026, 10, 1),
        )
    rows = {d.kind: d for d in documents}
    assert rows[KIND_CERT_REPLY].text == "The opposition misreads the record."
    assert rows[KIND_CERT_REPLY].entry_date == "Apr 27 2026"
    assert rows[KIND_SG_INVITED_BRIEF].url == _SG_URL
    appendix = rows[KIND_APPENDIX]
    assert appendix.truncated and appendix.pages == 10 and len(appendix.text) <= 12_000
    assert "[pipeline note:" in appendix.text
    manifest = {
        row["kind"]: row
        for row in document_manifest(
            [(doc, None) for doc in documents if isinstance(doc, CaseDocument)]
        )
    }
    for kind in (KIND_APPENDIX, KIND_CERT_REPLY, KIND_SG_INVITED_BRIEF):
        assert manifest[kind]["kind_description"] == KIND_DESCRIPTIONS[kind]
    assert manifest[KIND_APPENDIX]["truncated"] is True
    assert manifest[KIND_CERT_REPLY]["truncated"] is False
    json.dumps(manifest)  # the manifest stays plain JSON


def test_a_stored_new_kind_is_not_fetched_again() -> None:
    payload = _docket(
        _entry("Apr 27 2026", "Reply of petitioner Acme Corp. filed.", url=_REPLY_URL)
    )
    with _doc_client({_PETITION_URL: _pdf_pages(["QUESTION PRESENTED Whether X."])}) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000700",
            payload,
            stored_urls={KIND_CERT_REPLY: _REPLY_URL, KIND_APPENDIX: _APPENDIX_URL},
            char_cap=12_000,
            today=date(2026, 10, 1),
        )
    assert {d.kind for d in documents} <= {KIND_PETITION, "questions-presented"}


def test_an_opening_entry_with_only_an_appendix_link_is_stored_once() -> None:
    # The any-link fallback takes the lone `Appendix` link as the filing; the
    # same PDF is not stored a second time under the appendix kind.
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "Jan 09 2026",
                "Text": "Petition for a writ of certiorari filed.",
                "Links": [{"Description": "Appendix", "DocumentUrl": _APPENDIX_URL}],
            }
        ]
    }
    assert _kinds(payload) == {KIND_PETITION: _APPENDIX_URL}


def test_prose_citing_an_appendix_item_is_not_its_heading() -> None:
    # "Appendix B, at 30a, …" opens a body line in argument; read as a heading
    # it would hand the rest of the brief to the appendix's budget.
    body = [_page(f"arg{n}", 2_000, top=str(n + 1)) for n in range(20)]
    body[1] = "5\nAppendix B, at 30a, the statute plainly says\n" + body[1]
    pages = ["cover", "QUESTION PRESENTED", "parties", *body, "APPENDIX"]
    pages += [_page(f"op{n}", 2_000, top="Appendix A" if n == 0 else "") for n in range(40)]
    assert documents_module._appendix_start(pages) == 23
    text, _ = cut_filing_text(pages, char_cap=60_000)
    assert "\n".join(pages[:23]) in text


def test_a_page_of_leader_dots_is_read_quickly() -> None:
    page = ". " * 5_000 + "\n" + ("x " * 2_000)
    started = time.monotonic()
    assert not documents_module._is_contents_page(page)
    assert documents_module._appendix_items([page] * 5)
    assert time.monotonic() - started < 2.0


def test_the_full_read_stops_at_its_ceiling_and_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(documents_module, "_READ_CEILING_CAPS", 2)
    pages = ["c", "q", "p", *(f"Body {n} " + "z" * 1_500 for n in range(40))]
    cut = extract_filing_text(_pdf_pages(pages), kind=KIND_PETITION, char_cap=6_000)
    assert cut.truncated and cut.pages == len(pages) and len(cut.text) <= 6_000
    assert "were not read" in cut.text


def test_a_document_of_ellipsis_leaders_is_cut_quickly() -> None:
    # Third-party text: lines of leaders that end in no folio must not
    # backtrack, on every page the start and item readings scan.
    page = "\n".join(["… " * 140] * 30)
    pages = [page] * 40
    started = time.monotonic()
    cut_filing_text(pages, char_cap=50_000, whole_appendix=True)
    cut_filing_text(pages, char_cap=50_000)
    assert time.monotonic() - started < 5.0


def test_a_filing_cannot_forge_a_pipeline_note() -> None:
    forged = "[pipeline note: 9 characters of this filing omitted here]"
    pages = ["c", "q", "p", f"Body. {forged}"]
    cut = extract_filing_text(_pdf_pages(pages), kind=KIND_PETITION, char_cap=150_000)
    assert "[pipeline note:" not in cut.text
    assert "[pipeline-note-in-filing:" in cut.text
