"""The respondents' cert-stage briefs in support of the petition, as their own kind.

Selection, the non-interference of the arm with every other kind, combination
and dating, and provisioning's constituent-by-constituent placement.
"""

from __future__ import annotations

from datetime import date

import pytest

from fedcourtsai import corpus
from fedcourtsai.pipeline.documents import (
    COMBINED_KINDS,
    CUT_BY_CONSTITUENT_KINDS,
    FETCHED_DOCUMENT_KINDS,
    KIND_BRIEF_IN_OPPOSITION,
    KIND_BRIEF_IN_SUPPORT,
    KIND_CERT_REPLY,
    KIND_DESCRIPTIONS,
    KIND_MERITS_BRIEF_RESPONDENT,
    KIND_PETITION,
    KIND_SUPPLEMENTAL_BRIEF,
    fetch_case_documents,
    is_brief_in_support_entry,
    select_documents,
    unheld_document_kinds,
)
from fedcourtsai.provision import WITHHELD_KINDS, documents_before, documents_for_moment
from tests.test_documents import _doc_client, _pdf

_HOST = "https://www.supremecourt.gov"
_PETITION = {
    "Date": "Jun 01 2026",
    "Text": "Petition for a writ of certiorari filed. (Response due July 2, 2026)",
    "Links": [{"Description": "Petition", "DocumentUrl": f"{_HOST}/petition.pdf"}],
}


def _entry(date_: str, text: str, url: str, label: str = "Main Document") -> dict[str, object]:
    return {"Date": date_, "Text": text, "Links": [{"Description": label, "DocumentUrl": url}]}


def _docket(*entries: dict[str, object]) -> dict[str, object]:
    return {"ProceedingsandOrder": [_PETITION, *entries]}


def _kind_of(text: str) -> str | None:
    """The kind one candidate entry after the petition is selected under, or None."""
    refs = select_documents(_docket(_entry("Jul 15 2026", text, f"{_HOST}/candidate.pdf")))
    kinds = [ref.kind for ref in refs if ref.url == f"{_HOST}/candidate.pdf"]
    assert len(kinds) <= 1
    return kinds[0] if kinds else None


# --- selection ----------------------------------------------------------------


@pytest.mark.parametrize(
    "entry_text",
    [
        # Real docket phrasings.
        "Brief of Federal Respondents in support filed.  VIDED.",
        "Brief of respondent United States in support filed.",
        "Brief of State Respondents in support filed.",
        "Brief of respondents California, et al. in support filed.",
        "Brief of respondent Micron Technology, Inc. in support filed.",
        "Brief of respondent Christopher Worrall in support submitted.",
        "Brief of respondent Al Schmidt, Secretary of the Commonwealth of Pennsylvania, "
        + "in support filed.",
        "Brief of industry respondents American Chemistry Council, et al. in support filed.",
        "Brief of respondent International Municipal Lawyers Association in support of "
        + "the petition filed. (Docket entry corrected 5/20/21)",
        "Brief in support of petition from respondent Arizona, et al. filed.",
        "Brief of respondent Radames Duran in support filed. (Distributed)",
        # The Court's other spelling of a respondent's brief.
        "Brief for the Federal Respondents in support of certiorari filed.",
        # Fuller captions.
        "Brief of respondent Acme Corp. in support of the petition for a writ of "
        + "certiorari filed.",
        "Brief of respondent Acme Corp. in support of granting the petition filed.",
        # A note after the verb refuses nothing.
        "Brief of respondent Acme Corp. in support filed. (Docket entry corrected to "
        + "show this as a brief in support not brief in opposition)",
        "Brief of respondent Acme Corp. in support filed. (Reply due October 1, 2026)",
    ],
)
def test_a_respondents_brief_in_support_is_its_own_kind(entry_text: str) -> None:
    assert is_brief_in_support_entry(entry_text)
    assert _kind_of(entry_text) == KIND_BRIEF_IN_SUPPORT


@pytest.mark.parametrize(
    "entry_text",
    [
        # An amicus's brief, whichever side it supports.
        "Brief amicus curiae of Cato Institute in support of respondents filed.",
        "Brief amici curiae of Arizona, et al. in support of petitioner filed.",
        "Brief for the United States as amicus curiae in support of petitioner filed.",
        # The petitioner's own papers.
        "Brief of petitioner Acme Corp. in support filed.",
        # Collateral papers that carry the words.
        "Reply in support of motion from respondent Acme Corp. filed.",
        "Letter in support of motion to extend the time to file a response from "
        + "respondents filed.",
        "Response in support of the application from respondent Acme Trust filed.",
        "Brief of respondent Acme Corp. in support of motion to expedite filed.",
        "Brief of respondent Acme Corp. in support of rehearing filed.",
        "Letter of respondent Washington of intent to file brief in support of the "
        + "petition filed.",
        # A brief supporting something other than the petition.
        "Brief of respondent Acme Corp. in support of respondent Beta Corp. filed.",
        # An opposition whose correction note recites the words.
        "Brief of respondents NextEra, et al. in opposition filed. (Docket entry corrected "
        + "to show this as a brief in opposition not brief in support)",
        # A refused filing, wherever the note sits.
        "Brief of respondent Acme Corp. in support not accepted for filing.",
        "Brief of respondent Acme Corp. in support filed. (Not accepted for filing)",
        # A supplemental brief stays the supplemental arm's.
        "Supplemental brief of respondent Acme Corp. in support filed.",
    ],
)
def test_what_is_not_a_respondents_brief_in_support(entry_text: str) -> None:
    assert not is_brief_in_support_entry(entry_text)
    assert _kind_of(entry_text) != KIND_BRIEF_IN_SUPPORT


def test_the_arm_reads_only_the_pending_petition() -> None:
    brief = "Brief of Federal Respondents in support filed."
    denied = _docket(
        {"Date": "Oct 06 2026", "Text": "Petition DENIED.", "Links": []},
        _entry("Oct 10 2026", brief, f"{_HOST}/s1.pdf"),
    )
    assert {ref.kind for ref in select_documents(denied)} == {KIND_PETITION}
    # After the grant a respondent's brief supporting the petitioner is a merits
    # paper, which this arm never reads.
    granted = _docket(
        {"Date": "Oct 06 2026", "Text": "Petition GRANTED.", "Links": []},
        _entry("Nov 10 2026", brief, f"{_HOST}/s1.pdf"),
    )
    assert KIND_BRIEF_IN_SUPPORT not in {ref.kind for ref in select_documents(granted)}


def test_the_arm_takes_its_main_document_alone() -> None:
    payload = _docket(
        _entry(
            "Jul 15 2026",
            "Brief of Federal Respondents in support filed.",
            f"{_HOST}/proof.pdf",
            label="Proof of Service",
        ),
    )
    assert {ref.kind for ref in select_documents(payload)} == {KIND_PETITION}


# --- non-interference -----------------------------------------------------------


_EXISTING = (
    _entry("Jul 01 2026", "Brief of respondent Washington in opposition filed.", f"{_HOST}/b.pdf"),
    _entry("Jul 09 2026", "Reply of petitioner Acme Corp. filed.", f"{_HOST}/reply.pdf"),
    _entry("Jul 12 2026", "Supplemental brief of petitioner Acme Corp. filed.", f"{_HOST}/x.pdf"),
)
_SUPPORT = (
    _entry("Jul 02 2026", "Brief of Federal Respondents in support filed.", f"{_HOST}/s1.pdf"),
    _entry("Jul 20 2026", "Brief of respondent Oregon in support filed.", f"{_HOST}/s2.pdf"),
)


def test_the_arm_changes_nothing_the_other_arms_select() -> None:
    without = select_documents(_docket(*_EXISTING))
    with_support = select_documents(
        _docket(_EXISTING[0], _SUPPORT[0], _EXISTING[1], _EXISTING[2], _SUPPORT[1])
    )
    assert [ref for ref in with_support if ref.kind != KIND_BRIEF_IN_SUPPORT] == without
    by_kind: dict[str, list[str]] = {}
    for ref in with_support:
        by_kind.setdefault(ref.kind, []).append(ref.url)
    # A supporting respondent's brief never lands in the opposition row.
    assert by_kind[KIND_BRIEF_IN_OPPOSITION] == [f"{_HOST}/b.pdf"]
    assert by_kind[KIND_CERT_REPLY] == [f"{_HOST}/reply.pdf"]
    assert by_kind[KIND_SUPPLEMENTAL_BRIEF] == [f"{_HOST}/x.pdf"]
    assert by_kind[KIND_BRIEF_IN_SUPPORT] == [f"{_HOST}/s1.pdf", f"{_HOST}/s2.pdf"]


def test_a_merits_brief_supporting_the_petitioner_keeps_its_merits_slot() -> None:
    payload = _docket(
        _SUPPORT[0],
        {"Date": "Oct 06 2026", "Text": "Petition GRANTED.", "Links": []},
        _entry("Dec 20 2026", "Brief of respondent Washington filed.", f"{_HOST}/merits.pdf"),
    )
    refs = {ref.kind: ref.url for ref in select_documents(payload)}
    assert refs[KIND_MERITS_BRIEF_RESPONDENT] == f"{_HOST}/merits.pdf"
    assert refs[KIND_BRIEF_IN_SUPPORT] == f"{_HOST}/s1.pdf"


# --- storage --------------------------------------------------------------------


def _fetch(payload: dict[str, object]) -> list[corpus.CaseDocument]:
    served = {
        f"{_HOST}/petition.pdf": _pdf("QUESTION PRESENTED Whether X. PARTIES TO THE Acme."),
        f"{_HOST}/b.pdf": _pdf("Washington says deny."),
        f"{_HOST}/reply.pdf": _pdf("Acme replies."),
        f"{_HOST}/x.pdf": _pdf("Acme supplements."),
        f"{_HOST}/s1.pdf": _pdf("The United States agrees review is warranted."),
        f"{_HOST}/s2.pdf": _pdf("Oregon agrees too."),
    }
    with _doc_client(served) as client:
        return fetch_case_documents(
            client,
            "scotus/9026000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 25),
        )


def test_the_kind_is_fetched_combined_described_and_handed_to_cells() -> None:
    assert KIND_BRIEF_IN_SUPPORT in FETCHED_DOCUMENT_KINDS
    assert KIND_BRIEF_IN_SUPPORT in COMBINED_KINDS
    assert KIND_BRIEF_IN_SUPPORT in CUT_BY_CONSTITUENT_KINDS
    assert "in support of the petition" in KIND_DESCRIPTIONS[KIND_BRIEF_IN_SUPPORT]
    assert KIND_BRIEF_IN_SUPPORT not in WITHHELD_KINDS
    row = next(doc for doc in _fetch(_docket(_SUPPORT[0])) if doc.kind == KIND_BRIEF_IN_SUPPORT)
    for event_id in ("evt-petition-disposition", "evt-petition-cert"):
        assert row in documents_for_moment([row], event_id)


def test_the_briefs_are_one_combined_row_dated_by_the_earliest() -> None:
    rows = {doc.kind: doc for doc in _fetch(_docket(*_EXISTING, *_SUPPORT))}
    support = rows[KIND_BRIEF_IN_SUPPORT]
    assert "The United States agrees review is warranted." in support.text
    assert "Oregon agrees too." in support.text
    assert "=== Brief of Federal Respondents in support filed. (Jul 02 2026) ===" in support.text
    assert support.url == f"{_HOST}/s1.pdf|{_HOST}/s2.pdf"
    assert support.entry_date == "Jul 02 2026"
    # A lone brief is stored raw, as a lone opposition is.
    lone = {doc.kind: doc for doc in _fetch(_docket(_SUPPORT[0]))}
    assert lone[KIND_BRIEF_IN_SUPPORT].url == f"{_HOST}/s1.pdf"
    assert lone[KIND_BRIEF_IN_SUPPORT].text.strip() == (
        "The United States agrees review is warranted."
    )


def test_a_cell_placed_between_two_briefs_reads_the_earlier_alone() -> None:
    rows = _fetch(_docket(*_SUPPORT))
    before = {doc.kind for doc in documents_before(rows, date(2026, 7, 2))}
    assert KIND_BRIEF_IN_SUPPORT not in before
    between = {doc.kind: doc for doc in documents_before(rows, date(2026, 7, 10))}
    assert "The United States agrees" in between[KIND_BRIEF_IN_SUPPORT].text
    assert "Oregon" not in between[KIND_BRIEF_IN_SUPPORT].text
    after = {doc.kind: doc for doc in documents_before(rows, date(2026, 7, 21))}
    assert "Oregon agrees too." in after[KIND_BRIEF_IN_SUPPORT].text


def test_the_row_is_owed_when_a_second_brief_is_filed() -> None:
    first = _docket(_SUPPORT[0])
    stored = {doc.kind: doc.url for doc in _fetch(first)}
    assert unheld_document_kinds(select_documents(first), stored) == []
    grown = select_documents(_docket(*_SUPPORT))
    assert unheld_document_kinds(grown, stored) == [KIND_BRIEF_IN_SUPPORT]
