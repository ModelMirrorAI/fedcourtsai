"""Petition-document provisioning: selection, extraction, fetch, cell layout."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import logging
import re
import threading
import time
from datetime import date
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from fedcourtsai import cli as cli_module
from fedcourtsai import corpus, supremecourt
from fedcourtsai.cli import app
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import documents as documents_module
from fedcourtsai.pipeline.documents import (
    _QP_END_RE,
    _QP_MIN_CHARS,
    BIO_URL_JOIN,
    CONTACT_PLACEHOLDER,
    KIND_APPENDIX,
    KIND_APPLICATION,
    KIND_BRIEF_IN_OPPOSITION,
    KIND_MERITS_BRIEF_PETITIONER,
    KIND_MERITS_BRIEF_RESPONDENT,
    KIND_MERITS_REPLY_PETITIONER,
    KIND_MERITS_REPLY_RESPONDENT,
    KIND_PETITION,
    KIND_QUESTIONS_PRESENTED,
    LEAD_DOCKET_ERROR,
    LEAD_DOCKET_UNSERVED,
    SCRUB_PASS_SHAPE,
    SCRUB_PASS_VALUE,
    THIN_PAGE_CHARS,
    THIN_PAGE_GAIN,
    UNREAD_RUN_PAGES,
    DocumentFetchLosses,
    LeadFetch,
    _appendix_start,
    _derived_questions_document,
    _is_bio_entry,
    _qp_change_reason,
    _qp_stored_is_fragment,
    backfill_questions_presented,
    bio_block_texts,
    carries_cut_note,
    combined_blocks,
    consolidation_lead,
    cut_combined_text,
    cut_filing_text,
    document_fetch_losses,
    document_text_coverage,
    extract_filing_text,
    extract_pdf_text,
    extract_questions_presented,
    fetch_case_documents,
    fetch_consolidation_lead,
    has_unread_pages_note,
    link_entry_dates,
    member_respondent_brief_date,
    merits_entry_matched,
    note_unread_pages,
    party_contact_values,
    questions_presented_extract,
    read_filing_pages,
    reset_document_fetch_losses,
    scrub_contact_details,
    select_documents,
    strip_unread_notes,
    unread_page_runs,
    unrepresented_sides,
    withholds_petitioner_block,
)
from fedcourtsai.pipeline.live import LiveDiscovery
from fedcourtsai.pipeline.merits_signals import (
    is_respondent_merits_brief,
    is_respondent_merits_brief_document,
    respondent_brief_date,
)
from fedcourtsai.pipeline.pull import PullQueues
from fedcourtsai.provision import CellRead, documents_before, place_at_moment, redact_snapshot
from fedcourtsai.supremecourt import SupremeCourtClient
from tests.conftest import FixtureCorpus, seed_prediction

runner = CliRunner()


def _pdf(text: str) -> bytes:
    """A minimal one-page PDF whose content stream draws ``text`` (no parens)."""
    return _pdf_pages([text])


def _pdf_pages(texts: list[str]) -> bytes:
    """A minimal PDF whose i-th page draws ``texts[i]`` (no parens).

    An empty string gives that page an empty content stream — a page pypdf
    extracts nothing from, which is what a scanned page looks like to the
    extractor and what the per-page OCR guard is exercised against.
    """
    font = 3 + 2 * len(texts)
    kids = " ".join(f"{3 + 2 * page} 0 R" for page in range(len(texts)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(texts)} >>".encode(),
    ]
    for page, text in enumerate(texts):
        stream = f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET".encode() if text else b""
        # One object per append rather than a list of them: the page dict and its
        # content stream are appended separately, so no missing comma can merge
        # two PDF objects into one. The `+` inside the dict joins its two halves.
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Contents {4 + 2 * page} 0 R ".encode()
            + f"/Resources << /Font << /F1 {font} 0 R >> >> >>".encode()
        )
        objects.append(
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream"
        )
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_at = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF".encode()
    )
    return bytes(out)


_PETITION_TEXT = (
    "QUESTION PRESENTED Whether the agency exceeded its statutory authority. "
    "PARTIES TO THE PROCEEDING Petitioner is Acme Corp."
)

_PAYLOAD = {
    "CaseNumber": "25-100 ",
    "QPLink": "../qp/25-00100qp.pdf",  # outcome artifact: must never be selected
    "ProceedingsandOrder": [
        {
            "Date": "Jun 01 2026",
            "Text": "Petition for a writ of certiorari filed. (Response due July 2, 2026)",
            "Links": [
                {
                    "Description": "Petition",
                    "DocumentUrl": "https://www.supremecourt.gov/petition.pdf",
                },
                {
                    "Description": "Appendix",
                    "DocumentUrl": "https://www.supremecourt.gov/appendix.pdf",
                },
            ],
        },
        {
            "Date": "Jul 01 2026",
            "Text": "Brief of respondents in opposition filed.",
            "Links": [
                {
                    "Description": "Main Document",
                    "DocumentUrl": "https://www.supremecourt.gov/bio.pdf",
                }
            ],
        },
        {"Date": "Jul 08 2026", "Text": "DISTRIBUTED for Conference of 9/29/2026."},
    ],
}


# --- selection --------------------------------------------------------------------


def test_select_documents_petition_and_bio_never_qplink() -> None:
    refs = select_documents(_PAYLOAD)
    assert [(r.kind, r.url) for r in refs] == [
        (KIND_PETITION, "https://www.supremecourt.gov/petition.pdf"),
        # The case-opening entry's own `Appendix` link, under its own kind.
        (KIND_APPENDIX, "https://www.supremecourt.gov/appendix.pdf"),
        (KIND_BRIEF_IN_OPPOSITION, "https://www.supremecourt.gov/bio.pdf"),
    ]
    assert all("qp" not in r.url for r in refs)  # QPLink leaks the outcome


def _opening_payload(entry_text: str, links: list[dict[str, str]]) -> dict[str, object]:
    """A docket whose only entry is ``entry_text``, carrying ``links``."""
    return {"ProceedingsandOrder": [{"Date": "Jun 01 2026", "Text": entry_text, "Links": links}]}


_PETITION_LINK = [
    {"Description": "Petition", "DocumentUrl": "https://www.supremecourt.gov/opening.pdf"}
]


@pytest.mark.parametrize(
    "entry_text",
    [
        # The Court's own wording for each filing that opens a cert-form docket,
        # verbatim off the dockets named in the walk that motivated the arm.
        "Petition for a writ of certiorari filed. (Response due July 2, 2026)",
        "Petition for a writ of certiorari before judgment filed.",  # 25-243, 25-1290
        "Petition for a writ of mandamus filed.",  # 25-1252, 25-1315, 26-40, 26-41
        # The extraordinary writs the Court pairs on one docket, and the bare
        # prohibition form beside them.
        "Petition for a writ of mandamus and/or prohibition filed.",
        "Petition for a writ of prohibition filed.",
        # The Clerk omits the article on the habeas form; a pattern requiring
        # "a writ" reads this docket as carrying no opening filing at all.
        "Petition for writ of habeas corpus filed.",  # 25-1345
        "Petition for a writ of certiorari and motion for leave to proceed "
        + "in forma pauperis filed.",
        "Petition for a writ of mandamus and/or prohibition and motion for leave "
        + "to proceed in forma pauperis filed.",
        "Conditional cross-petition for a writ of certiorari filed.",
    ],
)
def test_select_documents_takes_the_whole_case_opening_family(entry_text: str) -> None:
    refs = select_documents(_opening_payload(entry_text, _PETITION_LINK))
    # One kind for the family: they are the same document to every reader here —
    # the filing that asks the Court to take the case.
    assert [(r.kind, r.url) for r in refs] == [
        (KIND_PETITION, "https://www.supremecourt.gov/opening.pdf")
    ]


def test_select_documents_case_opening_arm_ignores_a_filing_about_the_petition() -> None:
    # The phrase also runs mid-sentence in a motion *about* the opening filing.
    # Docket order usually hides that — the real entry comes first — but not on
    # the docket shape this arm exists for, a Rule 34.6 filing whose own entry
    # carries no link, where the motion's PDF would be stored as the petition.
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "Jun 01 2026",
                "Text": "Petition for a writ of mandamus filed.",
                "Links": [],  # Rule 34.6: the Court posts nothing
            },
            {
                "Date": "Jul 01 2026",
                "Text": "Motion of petitioner to dismiss the petition for a writ "
                + "of mandamus filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/motion.pdf",
                    }
                ],
            },
        ]
    }
    assert select_documents(payload) == []


def test_select_documents_takes_a_jurisdictional_statement_by_its_own_label() -> None:
    # A direct appeal's opening filing posts as `Jurisdictional Statement`, not
    # `Petition`, and it can sit behind an appendix in the link list — so the
    # label has to be preferred rather than left to the first-link fallback.
    payload = _opening_payload(
        "Statement as to jurisdiction filed.",  # 25-845
        [
            {"Description": "Appendix", "DocumentUrl": "https://www.supremecourt.gov/appendix.pdf"},
            {
                "Description": "Jurisdictional Statement",
                "DocumentUrl": "https://www.supremecourt.gov/jurisdictional.pdf",
            },
        ],
    )
    refs = select_documents(payload)
    assert [(r.kind, r.url) for r in refs] == [
        (KIND_PETITION, "https://www.supremecourt.gov/jurisdictional.pdf"),
        (KIND_APPENDIX, "https://www.supremecourt.gov/appendix.pdf"),
    ]
    assert refs[0].description == "Jurisdictional Statement"


_APPLICATION_ENTRY = "Application (26A203) for a stay of the mandate, submitted to Justice Kagan."
_APPLICATION_LINK = [
    {"Description": "Main Document", "DocumentUrl": "https://www.supremecourt.gov/application.pdf"}
]


def test_select_documents_takes_the_application_as_its_own_kind() -> None:
    refs = select_documents(_opening_payload(_APPLICATION_ENTRY, _APPLICATION_LINK))
    # A distinct kind, not an overloaded petition: an application asks for
    # interim relief rather than review, and keying it apart is what lets the
    # coverage report measure an application docket against its own filing.
    assert [(r.kind, r.url) for r in refs] == [
        (KIND_APPLICATION, "https://www.supremecourt.gov/application.pdf")
    ]
    assert refs[0].description == _APPLICATION_ENTRY


@pytest.mark.parametrize(
    "entry_text",
    [
        # A disposing order over consolidated applications: it names no
        # submission, so the filing verb is what keeps it out.
        "Applications for stays (23A349, 23A350, 23A351, and 23A384) granted by the Court.",
        "Application (26A203) denied by Justice Kagan.",
        # A recital, not the application: the respondent's own filing carries
        # the number and (the day it lands, before the Clerk accepts it) the
        # verb, while its link is the response PDF.
        "Response to application (26A203) from respondent State of Texas submitted.",
        # The administrative family, which the arm reads out positively rather
        # than by exclusion. An extension of time first —
        "Application (25A410) to extend the time to file a petition for a writ of "
        + "certiorari from July 15, 2026 to September 13, 2026, submitted to Justice Alito.",
        # — then the Clerk's renewal wording for the same thing, which no plain
        # "extend the time" exclusion catches because `further` splits it,
        # and which is the commonest administrative shape on the docket.
        "Application (24A797) to extend further the time from June 11, 2025 to "
        + "July 11, 2025, submitted to Justice Kavanaugh.",
        # And the over-length requests, which are the same kind of covering ask
        # under wording an extension-shaped exclusion never reaches at all.
        "Application (25A118) to file petition for a writ of certiorari in excess "
        + "of page limits, submitted to Justice Gorsuch.",
        "Application (25A220) to file reply brief in excess of word limit, "
        + "submitted to The Chief Justice.",
        # An ask the interim classifier cannot read is not selected either: the
        # same reading keeps the docket out of the predict queue, so no cell
        # ever wants the document.
        "Application (26A300) concerning the matters described therein, "
        + "submitted to Justice Barrett.",
    ],
)
def test_select_documents_application_arm_excludes_non_submissions(entry_text: str) -> None:
    assert select_documents(_opening_payload(entry_text, _APPLICATION_LINK)) == []


@pytest.mark.parametrize(
    ("number", "selected"),
    [("26A41", False), ("27A41", True), ("27A41 *** CAPITAL CASE ***", True)],
)
def test_the_application_arm_reads_the_ask_the_docket_term_stores(
    number: str, selected: bool
) -> None:
    """From the OT2027 application Term the arm reads the widened ask, as ingest stores it.

    So a `27Annn` "for stay" application, which the predict queue admits on the
    widened kind, has its own filing fetched; an OT2026 one, which the queue
    keeps out on the registered kind, does not.
    """
    payload = _opening_payload(
        f"Application ({number.split(maxsplit=1)[0]}) for stay, submitted to Justice Kagan.",
        _APPLICATION_LINK,
    )
    payload["CaseNumber"] = f"{number} "
    refs = select_documents(payload)
    assert [r.kind for r in refs] == ([KIND_APPLICATION] if selected else [])


def test_select_documents_application_arm_takes_only_the_main_document() -> None:
    # An application entry posts its covering `Written Request` and `Proof of
    # Service` beside — or instead of — the filing. The any-link fallback the
    # other arms rely on would store the covering letter as the application's
    # text, so this arm takes the labelled link or nothing.
    letters_only = _opening_payload(
        _APPLICATION_ENTRY,
        [
            {
                "Description": "Written Request",
                "DocumentUrl": "https://www.supremecourt.gov/written-request.pdf",
            },
            {
                "Description": "Proof of Service",
                "DocumentUrl": "https://www.supremecourt.gov/service.pdf",
            },
        ],
    )
    assert select_documents(letters_only) == []

    with_filing = _opening_payload(
        _APPLICATION_ENTRY,
        [
            {
                "Description": "Written Request",
                "DocumentUrl": "https://www.supremecourt.gov/written-request.pdf",
            },
            {
                "Description": "Main Document",
                "DocumentUrl": "https://www.supremecourt.gov/application.pdf",
            },
        ],
    )
    assert [(r.kind, r.url) for r in select_documents(with_filing)] == [
        (KIND_APPLICATION, "https://www.supremecourt.gov/application.pdf")
    ]


def test_select_documents_application_arm_skips_an_earlier_administrative_entry() -> None:
    # First-match-wins is what makes the administrative exclusion load-bearing
    # rather than cosmetic: an extension letter filed before the real
    # application would otherwise win the docket and the substantive filing
    # would never be selected at all.
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "Jun 01 2026",
                "Text": "Application (24A797) to extend further the time from June 11, "
                + "2025 to July 11, 2025, submitted to Justice Kavanaugh.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/letter.pdf",
                    }
                ],
            },
            {"Date": "Jul 01 2026", "Text": _APPLICATION_ENTRY, "Links": _APPLICATION_LINK},
        ]
    }
    assert [(r.kind, r.url) for r in select_documents(payload)] == [
        (KIND_APPLICATION, "https://www.supremecourt.gov/application.pdf")
    ]


def test_select_documents_reads_the_renewal_form_off_its_own_ask() -> None:
    # The Clerk's renewal carries the filing verb, so `interim_signals` names it
    # explicitly to keep it out of the arrival date. Here it needs no naming:
    # the bare form states no ask, so the substantive gate declines it, while a
    # renewal that restates the ask is a real application entry. On a docket
    # carrying both a head entry and a refiling, docket order takes the head.
    renewal = "Application (26A118) refiled and submitted to Justice Alito."
    refiled_link = [
        {"Description": "Main Document", "DocumentUrl": "https://www.supremecourt.gov/refiled.pdf"}
    ]
    assert select_documents(_opening_payload(renewal, refiled_link)) == []

    restated = "Application (26A118) for a stay, refiled and submitted to Justice Alito."
    assert [
        (r.kind, r.url) for r in select_documents(_opening_payload(restated, refiled_link))
    ] == [(KIND_APPLICATION, "https://www.supremecourt.gov/refiled.pdf")]

    both = select_documents(
        {
            "ProceedingsandOrder": [
                {"Date": "Jun 01 2026", "Text": _APPLICATION_ENTRY, "Links": _APPLICATION_LINK},
                {"Date": "Jun 20 2026", "Text": restated, "Links": refiled_link},
            ]
        }
    )
    assert [r.url for r in both] == ["https://www.supremecourt.gov/application.pdf"]


def _bio_url(entry_text: str, *, links: list[dict[str, str]] | None = None) -> str | None:
    """Run select_documents over a petition + one candidate entry; the BIO url or None."""
    payload = {
        "ProceedingsandOrder": [
            _PAYLOAD["ProceedingsandOrder"][0],  # the petition entry
            {
                "Date": "Jul 15 2026",
                "Text": entry_text,
                "Links": links
                or [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/bio.pdf",
                    }
                ],
            },
        ]
    }
    refs = {r.kind: r.url for r in select_documents(payload)}
    return refs.get(KIND_BRIEF_IN_OPPOSITION)


@pytest.mark.parametrize(
    "entry_text",
    [
        # Real docket phrasings that the "filed ... in opposition" regex missed:
        "Brief of Scott Fuqua in opposition submitted.",  # 25-1108: submitted, not filed
        "Brief of respondent Washington filed.",  # 25-901: no "in opposition"
        "Brief of respondents Philip R. Taft Psy D and Associates, et al. filed.",  # 25-1128
        "Brief of respondents Bette Eakin, et al. in opposition filed.  VIDED.",  # 25-962
        # The Solicitor General's short form, with and without "in opposition":
        "Memorandum of respondent United States in opposition filed.",
        "Memorandum of Federal Respondents in opposition filed. VIDED.",
        "Memorandum of respondent United States filed.",
        "Memorandum for the United States filed.",  # 24-241
        "Memorandum for the United States in Opposition of United States submitted.",  # 26-5334
        "Memorandum of respondent Merrick B. Garland, Attorney General filed.",
    ],
)
def test_select_documents_recognizes_respondent_and_submitted_bios(entry_text: str) -> None:
    assert _bio_url(entry_text) == "https://www.supremecourt.gov/bio.pdf"


@pytest.mark.parametrize(
    "entry_text",
    [
        "Brief amicus curiae of the Cato Institute filed.",  # amicus, not a party BIO
        "Reply of petitioner Acme Corp. filed.",  # petitioner's reply
        "Supplemental brief of respondent Washington filed.",  # supplemental, not the BIO
        "Brief of respondent in support of the petition filed.",  # supports cert, not opposition
        "Waiver of right of respondent Berks County to respond filed.",  # a waiver, no brief
        "Memorandum of the United States as amicus curiae filed.",  # amicus, not a party
        "Memorandum of petitioner United States filed.",  # the petitioner's side
        # A memorandum about a side question, not the answer to the petition:
        "Memorandum of respondent United States in opposition to motion for leave filed.",
        "Memorandum of respondent United States in response to application filed.",
        "Memorandum of respondent United States in opposition to rehearing filed.",
        "Memorandum of petitioners responding to United States filed.",  # the plural
    ],
)
def test_select_documents_excludes_non_opposition_briefs(entry_text: str) -> None:
    assert _bio_url(entry_text) is None


def test_select_documents_returns_every_distinct_bio() -> None:
    # A multi-respondent petition draws a BIO from each respondent; all distinct
    # ones are returned (deduped by URL), in docket order — taking only the last
    # silently dropped the lead respondent's brief (scotus/73281002).
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "May 29 2026",
                "Text": "Brief of respondent Luzerne County in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/lead.pdf",
                    }
                ],
            },
            {
                "Date": "Jun 01 2026",
                "Text": "Brief of respondent Northampton County in opposition filed. VIDED.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/second.pdf",
                    }
                ],
            },
            {  # a duplicate link (same URL) is not double-counted
                "Date": "Jun 01 2026",
                "Text": "Brief of respondent Northampton County in opposition filed. VIDED.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/second.pdf",
                    }
                ],
            },
        ]
    }
    refs = select_documents(payload)
    assert [(r.kind, r.url) for r in refs] == [
        (KIND_BRIEF_IN_OPPOSITION, "https://www.supremecourt.gov/lead.pdf"),
        (KIND_BRIEF_IN_OPPOSITION, "https://www.supremecourt.gov/second.pdf"),
    ]


def test_the_federal_respondents_memorandum_joins_a_private_respondents_brief() -> None:
    # 26-430: a private respondent's brief and the Solicitor General's memorandum
    # for the federal respondents are both oppositions, combined in one row.
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "Oct 09 2026",
                "Text": "Brief of respondent Acme Corp. in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/private.pdf",
                    }
                ],
            },
            {
                "Date": "Oct 13 2026",
                "Text": "Memorandum of the federal respondents in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/federal.pdf",
                    },
                    {
                        "Description": "Proof of Service",
                        "DocumentUrl": "https://www.supremecourt.gov/service.pdf",
                    },
                ],
            },
        ]
    }
    refs = [(r.kind, r.url) for r in select_documents(payload)]
    assert refs == [
        (KIND_BRIEF_IN_OPPOSITION, "https://www.supremecourt.gov/private.pdf"),
        (KIND_BRIEF_IN_OPPOSITION, "https://www.supremecourt.gov/federal.pdf"),
    ]


def test_a_post_grant_memorandum_is_not_the_opposition() -> None:
    entry = "Memorandum of respondent United States filed."
    assert _is_bio_entry(entry, filed=date(2026, 9, 1), granted_on=date(2026, 10, 1))
    assert not _is_bio_entry(entry, filed=date(2026, 11, 1), granted_on=date(2026, 10, 1))


def test_fetch_case_documents_combines_multiple_bios() -> None:
    # Two respondents' opposition briefs combine into the one brief-in-opposition
    # document, each under its own header, so the cell reads all the opposition.
    payload = {
        "ProceedingsandOrder": [
            _PAYLOAD["ProceedingsandOrder"][0],  # petition
            {
                "Date": "Jun 01 2026",
                "Text": "Brief of respondents Bette Eakin, et al. in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/lead.pdf",
                    }
                ],
            },
            {
                "Date": "Jun 01 2026",
                "Text": "Brief of respondent Northampton County in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/second.pdf",
                    }
                ],
            },
        ]
    }
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf(
            "QUESTION PRESENTED Whether X. PARTIES TO THE Acme."
        ),
        "https://www.supremecourt.gov/lead.pdf": _pdf("Lead respondents say deny."),
        "https://www.supremecourt.gov/second.pdf": _pdf("Northampton also says deny."),
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    bios = [d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION]
    assert len(bios) == 1  # combined into one document
    assert "Lead respondents say deny." in bios[0].text
    assert "Northampton also says deny." in bios[0].text
    # Each block is headed by its docket entry text, so the respondents are named.
    assert "Bette Eakin" in bios[0].text and "Northampton County" in bios[0].text
    # Idempotency key is the canonical URL set, so an unchanged set is skipped.
    assert (
        bios[0].url
        == "https://www.supremecourt.gov/lead.pdf|https://www.supremecourt.gov/second.pdf"
    )
    stored = {
        KIND_BRIEF_IN_OPPOSITION: bios[0].url,
        KIND_PETITION: "https://www.supremecourt.gov/petition.pdf",
    }
    with _doc_client(served) as client:
        again = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls=stored,
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert [d.kind for d in again] == []  # nothing changed → nothing re-fetched


# The two same-day opposition shapes the live docket actually files, verbatim
# from the proceedings of scotus/73280426 (25-918) and scotus/73281674
# (25-1192). Each pair lands on a single day, so docket order is the only thing
# separating the lead brief from the second and no date can be read as a tie-
# break. The two pairs exercise different vocabulary, which is why both are
# here: 25-918 pairs a bare respondent's brief (no "in opposition" words, the
# form the Court's call for a response draws) with an explicit one, while
# 25-1192's federal brief spells "Brief of **Federal** respondent" — a shape
# `_BIO_RESPONDENT_BRIEF_RE` does not reach at all, since the word between "of"
# and "respondent" breaks its anchor, so that entry rides on the "in
# opposition" arm alone.
#
# "Brief of respondent Washington filed." is the same string on 25-918 and on
# its companion 25-901 (scotus/73280412), which files it as its only
# opposition.
_SAME_DAY_BIO_ENTRIES: tuple[tuple[str, str, str], ...] = (
    (
        "Jun 02 2026",
        "Brief of respondent Washington filed.",
        "https://www.supremecourt.gov/StateBOR.pdf",
    ),
    (
        "Jun 02 2026",
        "Brief of respondents Susan Soto Palmer, et al. in opposition filed.",
        "https://www.supremecourt.gov/palmer-bio.pdf",
    ),
)
_FEDERAL_BIO_ENTRIES: tuple[tuple[str, str, str], ...] = (
    (
        "Jun 17 2026",
        "Brief of Federal respondent in opposition filed.",
        "https://www.supremecourt.gov/federal-opp.pdf",
    ),
    (
        "Jun 17 2026",
        "Brief of respondent Newspaper Guild of Pittsburgh/CWA Local 38061 in opposition filed.",
        "https://www.supremecourt.gov/guild-bio.pdf",
    ),
)


def _same_day_bio_payload(entries: tuple[tuple[str, str, str], ...]) -> dict[str, object]:
    """A petition plus ``entries``, each a same-day opposition with one link."""
    return {
        "ProceedingsandOrder": [
            _PAYLOAD["ProceedingsandOrder"][0],  # petition
            *(
                {
                    "Date": entry_date,
                    "Text": text,
                    "Links": [{"Description": "Main Document", "DocumentUrl": url}],
                }
                for entry_date, text, url in entries
            ),
        ]
    }


@pytest.mark.parametrize("entries", [_SAME_DAY_BIO_ENTRIES, _FEDERAL_BIO_ENTRIES])
def test_select_documents_takes_both_same_day_oppositions(
    entries: tuple[tuple[str, str, str], ...],
) -> None:
    # Two oppositions filed the same day, in the vocabularies the live docket
    # mixes: neither arm of `_is_bio_entry` may take one of a pair and leave the
    # other, or a multi-respondent cell reads half its opposition and cannot
    # tell that it did.
    refs = select_documents(_same_day_bio_payload(entries))
    assert [(r.kind, r.url) for r in refs] == [
        (KIND_PETITION, "https://www.supremecourt.gov/petition.pdf"),
        (KIND_APPENDIX, "https://www.supremecourt.gov/appendix.pdf"),
        *((KIND_BRIEF_IN_OPPOSITION, url) for _date, _text, url in entries),
    ]


@pytest.mark.parametrize("entries", [_SAME_DAY_BIO_ENTRIES, _FEDERAL_BIO_ENTRIES])
def test_same_day_oppositions_both_reach_the_stored_record(
    entries: tuple[tuple[str, str, str], ...],
) -> None:
    # Selection is only half of it: both briefs have to survive the combination
    # into the one stored row, each under a header naming its filer, and the row
    # has to survive the moment cut that places it. Run on both pairs because
    # the entry text is what heads each block, so each pair pins its own
    # respondent naming.
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf(
            "QUESTION PRESENTED Whether X. PARTIES TO THE Acme."
        ),
        **{
            url: _pdf(f"Brief number {index} says deny.")
            for index, (_d, _t, url) in enumerate(entries)
        },
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _same_day_bio_payload(entries),
            stored_urls={},
            char_cap=150_000,
            today=date(2026, 7, 10),
        )
    bio = next(d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio.url == BIO_URL_JOIN.join(sorted(url for _d, _t, url in entries))
    assert bio.entry_date == entries[0][0]  # the earliest, and both share it
    assert bio.truncated is False
    assert bio.text.count("=== ") == len(entries)
    for index, (_date, text, _url) in enumerate(entries):
        assert f"Brief number {index} says deny." in bio.text
        assert text in bio.text  # the entry text heads the block, naming the filer
    # The whole row survives the cut a cell placed after the filing day makes.
    assert documents_before([bio], date(2026, 7, 1)) == [bio]


def test_a_cap_too_small_to_share_head_cuts_the_combined_opposition_and_says_so() -> None:
    # A cap too small to give each brief a printed page takes the plain head cut
    # over the docket-order join (`cut_combined_text`), so the LATER brief goes;
    # the row comes back `truncated`, which reaches the cell through
    # `documents.json`. A row missing its LEAD brief and reading untruncated was
    # not cut by the cap. The cut at a cap that can be shared is
    # tests/test_combined_cut.py's.
    entries = _SAME_DAY_BIO_ENTRIES
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf("QUESTION PRESENTED Whether X."),
        entries[0][2]: _pdf("Lead " + "brief " * 200),
        entries[1][2]: _pdf("Second respondent says deny."),
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _same_day_bio_payload(entries),
            stored_urls={},
            char_cap=300,
            today=date(2026, 7, 10),
        )
    bio = next(d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio.truncated is True
    assert entries[0][1] in bio.text  # the lead brief's header survives
    assert "Second respondent says deny." not in bio.text  # the tail is what goes
    assert bio.text.endswith("-character text cap]")  # and the cut says so
    assert len(bio.text) <= 300
    # Both briefs were fetched, so the key still records the whole set: the cap
    # is a content loss, not a fetch loss, and nothing will re-fetch for it.
    assert bio.url == BIO_URL_JOIN.join(sorted(url for _d, _t, url in entries))


def _two_bio_payload(second_date: str) -> dict[str, object]:
    """A petition plus two opposition briefs, the second filed on ``second_date``."""
    return {
        "ProceedingsandOrder": [
            _PAYLOAD["ProceedingsandOrder"][0],  # petition
            {
                "Date": "Jun 01 2026",
                "Text": "Brief of respondents Bette Eakin, et al. in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/lead.pdf",
                    }
                ],
            },
            {
                "Date": second_date,
                "Text": "Brief of respondent Northampton County in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/second.pdf",
                    }
                ],
            },
        ]
    }


def test_combined_bio_is_dated_by_its_earliest_brief_and_survives_a_later_cutoff() -> None:
    # The combined row is one document from the moment its first brief was
    # filed, and provisioning places the whole row by that one date. Dated at the
    # last constituent instead, a cutoff falling between the two drops the
    # opposition entirely — the lead respondent's brief with it.
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf(
            "QUESTION PRESENTED Whether X. PARTIES TO THE Acme."
        ),
        "https://www.supremecourt.gov/lead.pdf": _pdf("Lead respondents say deny."),
        "https://www.supremecourt.gov/second.pdf": _pdf("Northampton also says deny."),
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _two_bio_payload("Aug 20 2026"),
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 8, 25),
        )
    bio = next(d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio.entry_date == "Jun 01 2026"  # the earliest, not "Aug 20 2026"
    # The consequence the date exists for: a cell cut after the first filing
    # still reads the opposition — and, cut brief by brief, only the brief filed
    # before it.
    (placed,) = documents_before(
        [bio], date(2026, 7, 1), link_dates=link_entry_dates(_two_bio_payload("Aug 20 2026"))
    )
    assert "Lead respondents say deny." in placed.text
    assert "Northampton also says deny." not in placed.text
    # A cell placed after both reads the row as stored.
    assert documents_before([bio], date(2026, 8, 21)) == [bio]


def _cut_opposition_row() -> corpus.CaseDocument:
    """A stored two-brief opposition: the lead's of Aug 26, a co-respondent's of Oct 13."""
    return corpus.CaseDocument(
        case_id="scotus/9025000100",
        kind=KIND_BRIEF_IN_OPPOSITION,
        url="https://www.supremecourt.gov/lead.pdf|https://www.supremecourt.gov/late.pdf",
        entry_date="Aug 26 2026",
        fetched_at=date(2026, 10, 29),
        pages=40,
        truncated=True,
        text=(
            "=== Brief of respondent Irigoyen Farms, Inc. filed. (Aug 26 2026) ===\n"
            + "Deny the petition. " * 30
            + "\n\n=== Brief for respondent Walmart Inc. filed. (Oct 13 2026) ===\n"
            + "Walmart answers the call for a response. " * 10
            + "\n[pipeline note: 900 characters of this filing omitted here]"
        ),
    )


def _cut_opposition_payload() -> dict[str, object]:
    return {
        "ProceedingsandOrder": [
            {
                "Date": "Aug 26 2026",
                "Text": "Brief of respondent Irigoyen Farms, Inc. filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/lead.pdf",
                    }
                ],
            },
            {"Date": "Sep 10 2026", "Text": "Response Requested. (Due October 13, 2026)"},
            {
                "Date": "Oct 13 2026",
                "Text": "Brief for respondent Walmart Inc. filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/late.pdf",
                    }
                ],
            },
        ]
    }


def test_a_combined_opposition_is_cut_brief_by_brief_at_the_cutoff() -> None:
    # The call-for-response shape: one respondent filed early, the Court called
    # for a response, and the co-respondent's brief filed after the cutoff is the
    # called-for response itself. The cell keeps the lead brief and nothing in
    # the staged row — text, date, links, pages, cut flag — says a later brief
    # exists.
    row = _cut_opposition_row()
    (placed,) = documents_before(
        [row], date(2026, 9, 11), link_dates=link_entry_dates(_cut_opposition_payload())
    )
    assert placed.text == row.text.split("\n\n=== ")[0]
    assert "Walmart" not in placed.text
    assert placed.entry_date == "Aug 26 2026"
    assert placed.url == "https://www.supremecourt.gov/lead.pdf"
    assert placed.truncated is False  # the cut note was in the dropped brief
    assert 1 <= placed.pages < row.pages
    assert (placed.fetched_at, placed.ocr_derived) == (row.fetched_at, row.ocr_derived)


def test_a_cut_opposition_names_no_link_the_served_docket_does_not_date() -> None:
    # The stored key is sorted, so a link is named only where the docket as
    # served dates it before the cutoff; without the docket, none is.
    row = _cut_opposition_row()
    (placed,) = documents_before([row], date(2026, 9, 11))
    assert placed.url == ""
    assert "Walmart" not in placed.text


def test_an_opposition_row_no_later_brief_reaches_is_staged_as_stored() -> None:
    row = _cut_opposition_row()
    assert documents_before([row], date(2026, 10, 14)) == [row]
    assert documents_before([row], date(2026, 8, 26)) == []


def test_an_opposition_row_dated_by_its_latest_brief_keeps_the_earlier_one() -> None:
    # A row stored under the latest-constituent dating keeps that date until its
    # set of briefs changes; cut by parts, a cell between the two still reads
    # the lead brief rather than losing the whole opposition.
    row = _cut_opposition_row().model_copy(update={"entry_date": "Oct 13 2026"})
    (placed,) = documents_before([row], date(2026, 9, 11))
    assert placed.entry_date == "Aug 26 2026"
    assert "Deny the petition." in placed.text


def test_an_undated_constituent_is_placed_on_the_rows_fetch_date() -> None:
    row = _cut_opposition_row()
    row = row.model_copy(update={"text": row.text.replace(" (Oct 13 2026) ===", " ===")})
    assert "Walmart" not in documents_before([row], date(2026, 9, 11))[0].text
    assert documents_before([row], date(2026, 10, 30)) == [row]


def test_a_link_also_posted_on_a_later_entry_is_not_named_for_a_dropped_brief() -> None:
    # The late brief's link rides an early entry too; its text is dropped, and
    # so is its link, since one entry posting it falls after the cutoff.
    payload = _cut_opposition_payload()
    entries = payload["ProceedingsandOrder"]
    assert isinstance(entries, list)
    entries[1]["Links"] = [{"DocumentUrl": "https://www.supremecourt.gov/late.pdf"}]
    (placed,) = documents_before(
        [_cut_opposition_row()], date(2026, 9, 11), link_dates=link_entry_dates(payload)
    )
    assert placed.url == "https://www.supremecourt.gov/lead.pdf"


def test_link_entry_dates_keeps_every_date_and_skips_what_it_cannot_read() -> None:
    payload = {
        "ProceedingsandOrder": [
            "not an entry",
            {"Date": "2026", "Links": [{"DocumentUrl": "https://x/undated.pdf"}]},
            {"Date": "Aug 26 2026", "Links": [{"DocumentUrl": "https://x/a.pdf"}, "bad"]},
            {"Date": "Oct 13 2026", "Links": [{"DocumentUrl": "https://x/a.pdf"}]},
        ]
    }
    assert link_entry_dates(payload) == {
        "https://x/a.pdf": frozenset({date(2026, 8, 26), date(2026, 10, 13)})
    }


def test_a_header_cut_short_is_its_own_undated_constituent() -> None:
    # The plain head cut can stop inside a later header; the fragment, with the
    # cut note after it, must not ride on the brief before it.
    text = (
        "=== Brief of respondent Irigoyen Farms, Inc. filed. (Aug 26 2026) ===\n"
        + "Deny the petition.\n\n=== Brief for respondent Walmart Inc. fi\n"
        + "[pipeline note: 900 characters of these filings omitted here]"
    )
    blocks = combined_blocks(text)
    assert [block.entry_date for block in blocks] == ["Aug 26 2026", None]
    assert "\n\n".join(block.text for block in blocks) == text
    row = _cut_opposition_row().model_copy(update={"text": text})
    (placed,) = documents_before([row], date(2026, 9, 11))
    assert "Walmart" not in placed.text
    assert "these filings" not in placed.text


def test_combined_blocks_round_trip_the_stored_text() -> None:
    row = _cut_opposition_row()
    blocks = combined_blocks(row.text)
    assert [block.entry_date for block in blocks] == ["Aug 26 2026", "Oct 13 2026"]
    assert "\n\n".join(block.text for block in blocks) == row.text
    assert [block.cut for block in blocks] == [False, True]
    assert combined_blocks("A lone brief, stored raw.") == []


def test_combined_bio_is_dated_by_a_brief_it_actually_carries() -> None:
    # The date has to describe the text the row holds: with the lead brief
    # unfetchable, the row carries the later brief alone and must be placed at
    # the later date, or a cell cut before that filing would read it.
    with _doc_client(
        {"https://www.supremecourt.gov/second.pdf": _pdf("Northampton says deny.")}
    ) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _two_bio_payload("Aug 20 2026"),
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 8, 25),
        )
    bio = next(d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio.entry_date == "Aug 20 2026"
    assert documents_before([bio], date(2026, 7, 1)) == []


def test_combined_bio_falls_back_to_a_date_it_cannot_order() -> None:
    # A partial date ("2026") is not orderable — `cert_signals.entry_date`
    # refuses it rather than filling the missing components from today — so with
    # no constituent parseable the row keeps the first date string it was given
    # and is placed on `fetched_at`, exactly as an unparseable single brief is.
    served = {
        "https://www.supremecourt.gov/lead.pdf": _pdf("Lead respondents say deny."),
        "https://www.supremecourt.gov/second.pdf": _pdf("Northampton also says deny."),
    }
    payload = _two_bio_payload("Aug 20 2026")
    entries = payload["ProceedingsandOrder"]
    assert isinstance(entries, list)
    entries[1]["Date"] = "2026"  # the lead brief: a year, no day
    entries[2]["Date"] = ""  # the second: no date at all
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 8, 25),
        )
    bio = next(d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio.entry_date == "2026"
    assert documents_before([bio], date(2026, 8, 26)) == [bio]  # placed on fetched_at
    assert documents_before([bio], date(2026, 8, 25)) == []


def test_fetch_case_documents_retries_a_bio_that_failed_to_fetch() -> None:
    # A brief that 404s this poll (the rolling-window "missing document is
    # expected" case) must not be lost forever: the stored key records only the
    # briefs actually fetched, so the next poll re-fetches and self-heals.
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "Jun 01 2026",
                "Text": "Brief of respondents Bette Eakin, et al. in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/lead.pdf",
                    }
                ],
            },
            {
                "Date": "Jun 02 2026",
                "Text": "Brief of respondent Northampton County in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/second.pdf",
                    }
                ],
            },
        ]
    }
    # First poll: only the lead brief is fetchable.
    with _doc_client({"https://www.supremecourt.gov/lead.pdf": _pdf("Lead says deny.")}) as client:
        first = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    bio1 = next(d for d in first if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio1.url == "https://www.supremecourt.gov/lead.pdf"  # keyed on what was fetched
    assert "Northampton" not in bio1.text

    # Next poll: the second brief is now available. The partial stored key !=
    # the selected set, so the BIO re-fetches and picks up the missing brief.
    served = {
        "https://www.supremecourt.gov/lead.pdf": _pdf("Lead says deny."),
        "https://www.supremecourt.gov/second.pdf": _pdf("Northampton says deny too."),
    }
    with _doc_client(served) as client:
        second = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={KIND_BRIEF_IN_OPPOSITION: bio1.url},
            char_cap=10_000,
            today=date(2026, 7, 11),
        )
    bio2 = next(d for d in second if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert (
        bio2.url == "https://www.supremecourt.gov/lead.pdf|https://www.supremecourt.gov/second.pdf"
    )
    assert "Northampton says deny too." in bio2.text


# --- merits briefs, and the cert-stage bound on the opposition arm ------------------

# The cert grant in the Court's own words, and a petition entry before it. Nothing
# in a party's brief entry says which stage it belongs to, so these two are what
# every case below is read against.
_MERITS_PETITION_ENTRY = {
    "Date": "Dec 17 2025",
    "Text": "Petition for a writ of certiorari filed. (Response due January 21, 2026)",
    "Links": [
        {"Description": "Petition", "DocumentUrl": "https://www.supremecourt.gov/petition.pdf"}
    ],
}
_GRANT_ENTRY = {"Date": "Apr 06 2026", "Text": "Petition GRANTED.", "Links": []}


def _entry(date_: str, text: str, *, url: str, label: str = "Main Document") -> dict[str, object]:
    """One proceedings entry carrying a single link under ``label``."""
    return {"Date": date_, "Text": text, "Links": [{"Description": label, "DocumentUrl": url}]}


def _granted_payload(*entries: dict[str, object]) -> dict[str, object]:
    """A petition, the cert grant, then ``entries`` — a docket at the merits stage."""
    return {"ProceedingsandOrder": [_MERITS_PETITION_ENTRY, _GRANT_ENTRY, *entries]}


@pytest.mark.parametrize(
    "entry_text",
    [
        # Real post-grant docket phrasings. Not one of them says "on the merits":
        # that phrase rides the scheduling order, never the brief entry.
        "Brief of petitioner Floyd Johnson filed.",  # 25-735
        "Brief of petitioners Department of Labor, et al. filed.",  # 25-966
        "Brief of petitioners Xavier Becerra, Secretary of Health and Human Services, "
        + "et al. filed. VIDED.",
        "Brief of petitioners TikTok Inc. and ByteDance Ltd. filed (as to 24-656). (Distributed)",
        # The Court's own title form, naming no party, and the public copy of a
        # brief filed under seal.
        "Brief for the petitioner filed.",
        "Brief for petitioners Harbor Pilots Association, et al. filed.",
        "Redacted brief of petitioner Marisol Quintero filed.",
        "Redacted Brief for the Petitioner filed. (Distributed)",
    ],
)
def test_select_documents_takes_the_petitioner_merits_brief(entry_text: str) -> None:
    payload = _granted_payload(
        _entry("Jun 01 2026", entry_text, url="https://www.supremecourt.gov/brief.pdf")
    )
    refs = {r.kind: r.url for r in select_documents(payload)}
    assert refs.get(KIND_MERITS_BRIEF_PETITIONER) == "https://www.supremecourt.gov/brief.pdf"


@pytest.mark.parametrize(
    "entry_text",
    [
        "Brief of respondent United States filed.",
        "Brief of respondents Sony Music Entertainment, et al. filed.",
        "Brief of respondent filed.  (Distributed)",  # no party named at all
        "Brief of respondents Alliance for Hippocratic Medicine, et al. filed. "
        + "VIDED. (Distributed)",
        "Brief for the Respondents filed.",
        "Brief for respondent Lakeshore Shipping Company filed.",
        "Redacted brief of respondent Tomas Okafor filed.",
    ],
)
def test_select_documents_takes_the_respondent_merits_brief(entry_text: str) -> None:
    payload = _granted_payload(
        _entry("Sep 15 2026", entry_text, url="https://www.supremecourt.gov/brief.pdf")
    )
    refs = {r.kind: r.url for r in select_documents(payload)}
    assert refs.get(KIND_MERITS_BRIEF_RESPONDENT) == "https://www.supremecourt.gov/brief.pdf"
    # And the cert slot does not swallow it, which is what the bound is for.
    assert KIND_BRIEF_IN_OPPOSITION not in refs


@pytest.mark.parametrize(
    "entry_text",
    [
        "Brief amicus curiae of Pacific Legal Foundation filed.",  # an amicus, either side
        "Brief of amici curiae Kansas, et al. in support of petitioners filed.  VIDED.",
        "Reply of petitioner Acme Corp. filed.",  # the reply is its own entry family
        "Reply Brief of petitioner Acme Corp. filed. (Distributed)",
        "Brief of respondents Mi Familia Vota, et al. in support of petitioners filed.",
        "Brief of petitioner Acme Corp. in support of respondents filed.",
        "Motion for an extension of time to file the briefs on the merits filed.",
        # A filing *about* a sealed brief, which names the brief and the redacted
        # copy and is neither: the start anchor is what keeps it out.
        "Motion to file petitioner's brief on the merits under seal with redacted copies "
        + "filed by petitioner Marisol Quintero.",
        "Motion of respondent to file the brief for the respondent under seal filed.",
        "Brief for the United States filed.",  # names no side
        "Brief for the United States as amicus curiae supporting petitioners filed.",
        "Brief for the United States as respondent supporting petitioners filed.",
        "Redacted version of the joint appendix filed.",
    ],
)
def test_select_documents_merits_arms_exclude_non_adversarial_briefs(entry_text: str) -> None:
    payload = _granted_payload(
        _entry("Jun 01 2026", entry_text, url="https://www.supremecourt.gov/brief.pdf")
    )
    refs = {r.kind for r in select_documents(payload)}
    assert KIND_MERITS_BRIEF_PETITIONER not in refs
    assert KIND_MERITS_BRIEF_RESPONDENT not in refs


def test_select_documents_reads_one_respondent_phrasing_at_two_stages() -> None:
    # The same words twice: the cert-stage response the Court called for, and the
    # respondent's brief on the merits. Only the grant tells them apart.
    words = "Brief of respondent United States Congress filed."
    payload = {
        "ProceedingsandOrder": [
            _MERITS_PETITION_ENTRY,
            _entry("Mar 06 2026", words, url="https://www.supremecourt.gov/response.pdf"),
            _GRANT_ENTRY,
            _entry("Jul 13 2026", words, url="https://www.supremecourt.gov/merits.pdf"),
        ]
    }
    refs = {r.kind: r.url for r in select_documents(payload)}
    assert refs[KIND_BRIEF_IN_OPPOSITION] == "https://www.supremecourt.gov/response.pdf"
    assert refs[KIND_MERITS_BRIEF_RESPONDENT] == "https://www.supremecourt.gov/merits.pdf"


def test_select_documents_keeps_a_grant_day_opposition_brief() -> None:
    # A brief filed the day the petition was granted is the cert-stage one: the
    # order comes out of the conference that brief was already before.
    payload = {
        "ProceedingsandOrder": [
            _MERITS_PETITION_ENTRY,
            _entry(
                "Apr 06 2026",
                "Brief of respondent Washington in opposition filed.",
                url="https://www.supremecourt.gov/bio.pdf",
            ),
            _GRANT_ENTRY,
        ]
    }
    refs = {r.kind for r in select_documents(payload)}
    assert KIND_BRIEF_IN_OPPOSITION in refs
    assert KIND_MERITS_BRIEF_RESPONDENT not in refs


def test_select_documents_takes_no_merits_brief_without_a_grant() -> None:
    # No locatable grant, no merits stage — the entry stays the cert-stage
    # response rather than being mis-filed under a merits kind.
    payload = {
        "ProceedingsandOrder": [
            _MERITS_PETITION_ENTRY,
            _entry(
                "Jul 13 2026",
                "Brief of respondent United States Congress filed.",
                url="https://www.supremecourt.gov/response.pdf",
            ),
        ]
    }
    assert {r.kind for r in select_documents(payload)} == {
        KIND_PETITION,
        KIND_BRIEF_IN_OPPOSITION,
    }


def test_select_documents_merits_arms_take_the_main_document_only() -> None:
    # A merits-brief entry posts its certificate of word count and its proof of
    # service beside the filing; the first link is not the brief.
    payload = _granted_payload(
        _entry(
            "Jun 01 2026",
            "Brief of petitioner Floyd Johnson filed.",
            url="https://www.supremecourt.gov/service.pdf",
            label="Proof of Service",
        )
    )
    assert KIND_MERITS_BRIEF_PETITIONER not in {r.kind for r in select_documents(payload)}


def test_select_documents_takes_each_side_once_in_docket_order() -> None:
    payload = _granted_payload(
        _entry(
            "Jun 01 2026",
            "Brief of petitioner Floyd Johnson filed.",
            url="https://www.supremecourt.gov/one.pdf",
        ),
        _entry(  # the reprint that rides the joint appendix is not a second brief
            "Jun 20 2026",
            "Brief of petitioner Floyd Johnson (reprinted), per filing of joint appendix, filed.",
            url="https://www.supremecourt.gov/two.pdf",
        ),
    )
    refs = {r.kind: r.url for r in select_documents(payload)}
    assert refs[KIND_MERITS_BRIEF_PETITIONER] == "https://www.supremecourt.gov/one.pdf"


def test_fetch_case_documents_stores_each_merits_brief_under_its_own_kind() -> None:
    payload = _granted_payload(
        _entry(
            "Jun 01 2026",
            "Brief of petitioner Floyd Johnson filed.",
            url="https://www.supremecourt.gov/pet.pdf",
        ),
        _entry(
            "Jul 13 2026",
            "Brief of respondent United States Congress filed.",
            url="https://www.supremecourt.gov/resp.pdf",
        ),
    )
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf(
            "QUESTION PRESENTED Whether X. PARTIES TO THE Acme."
        ),
        "https://www.supremecourt.gov/pet.pdf": _pdf("Petitioner says reverse."),
        "https://www.supremecourt.gov/resp.pdf": _pdf("Respondent says affirm."),
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 20),
        )
    by_kind = {d.kind: d for d in documents}
    # One row per side, one URL each — no pipe-join, so each brief is extracted
    # under its own cap rather than sharing one with the other side's.
    assert by_kind[KIND_MERITS_BRIEF_PETITIONER].url == "https://www.supremecourt.gov/pet.pdf"
    assert by_kind[KIND_MERITS_BRIEF_RESPONDENT].url == "https://www.supremecourt.gov/resp.pdf"
    assert "Petitioner says reverse." in by_kind[KIND_MERITS_BRIEF_PETITIONER].text
    assert "Respondent says affirm." in by_kind[KIND_MERITS_BRIEF_RESPONDENT].text
    # Each is placed by its own filing date, so a grant-moment cell reads neither.
    assert [d.kind for d in documents_before(list(by_kind.values()), date(2026, 4, 7))] == [
        KIND_PETITION,
        KIND_QUESTIONS_PRESENTED,
    ]


# --- merits replies ---------------------------------------------------------------


@pytest.mark.parametrize(
    "entry_text",
    [
        # Real post-grant entries from cases carrying committed merits cells.
        "Reply of petitioner Michael Salazar filed.",
        "Reply of petitioners Winston R. Anderson, et al. filed.",
        "Reply of petitioner Floyd Johnson filed.  (Distributed)",
        "Reply Brief of petitioner Acme Corp. filed. (Distributed)",
        "Reply brief for the petitioner filed.",
        "Redacted reply brief of petitioner Marisol Quintero filed.",
    ],
)
def test_select_documents_takes_the_petitioner_merits_reply(entry_text: str) -> None:
    payload = _granted_payload(
        _entry("Aug 12 2026", entry_text, url="https://www.supremecourt.gov/reply.pdf")
    )
    refs = {r.kind: r.url for r in select_documents(payload)}
    assert refs.get(KIND_MERITS_REPLY_PETITIONER) == "https://www.supremecourt.gov/reply.pdf"


def test_select_documents_takes_the_respondent_merits_reply() -> None:
    payload = _granted_payload(
        _entry(
            "Aug 12 2026",
            "Reply of respondent New Jersey Transit Corporation filed.  VIDED. (Distributed)",
            url="https://www.supremecourt.gov/reply.pdf",
        )
    )
    refs = {r.kind: r.url for r in select_documents(payload)}
    assert refs.get(KIND_MERITS_REPLY_RESPONDENT) == "https://www.supremecourt.gov/reply.pdf"
    assert KIND_MERITS_BRIEF_RESPONDENT not in refs


def test_select_documents_takes_no_cert_stage_reply() -> None:
    """The bound that matters most: a reply to the BIO is worded identically.

    It is filed on a large share of all petitions, so an unbounded arm would
    store one as merits advocacy on almost every docket the Court ever sees.
    """
    payload = {
        "ProceedingsandOrder": [
            _MERITS_PETITION_ENTRY,
            _entry(
                "Mar 06 2026",
                "Reply of petitioner Michael Salazar filed.  (Distributed)",
                url="https://www.supremecourt.gov/cert-reply.pdf",
            ),
            _GRANT_ENTRY,
        ]
    }
    refs = {r.kind for r in select_documents(payload)}
    assert KIND_MERITS_REPLY_PETITIONER not in refs
    assert KIND_MERITS_REPLY_RESPONDENT not in refs


@pytest.mark.parametrize(
    "entry_text",
    [
        "Reply on motion to intervene filed. (Distributed)",
        "Reply in support of motion of Missouri, et al. to intervene filed.",
        # The partied collateral-motion form, which the anchor does reach: left
        # unselected so it cannot take the side's slot from its real reply.
        "Reply of petitioners in support of motion for divided argument filed.",
        "Reply of AT&T, Inc. and Verizon Communications Inc. filed (April 13, 2026).",
        "Reply letter (No. 21-1596) filed.",
        "Reply of respondent United States in support of petitioner filed.",
    ],
)
def test_select_documents_reply_arms_exclude_what_is_not_a_sides_reply(entry_text: str) -> None:
    payload = _granted_payload(
        _entry("Aug 12 2026", entry_text, url="https://www.supremecourt.gov/x.pdf")
    )
    refs = {r.kind for r in select_documents(payload)}
    assert KIND_MERITS_REPLY_PETITIONER not in refs
    assert KIND_MERITS_REPLY_RESPONDENT not in refs


def test_select_documents_reply_arms_take_the_main_document_only() -> None:
    # A reply posts its certificate of word count and proof of service beside the
    # filing, exactly as an opening brief does.
    payload = _granted_payload(
        _entry(
            "Aug 12 2026",
            "Reply of petitioner Floyd Johnson filed.",
            url="https://www.supremecourt.gov/wordcount.pdf",
            label="Certificate of Word Count",
        )
    )
    assert KIND_MERITS_REPLY_PETITIONER not in {r.kind for r in select_documents(payload)}


def test_fetch_case_documents_stores_the_reply_under_its_own_cap() -> None:
    """Four merits rows, four URLs, four cap budgets — nothing pipe-joined."""
    payload = _granted_payload(
        _entry(
            "Jun 01 2026",
            "Brief of petitioner Floyd Johnson filed.",
            url="https://www.supremecourt.gov/pet.pdf",
        ),
        _entry(
            "Jul 13 2026",
            "Brief of respondent United States Congress filed.",
            url="https://www.supremecourt.gov/resp.pdf",
        ),
        _entry(
            "Aug 12 2026",
            "Reply of petitioner Floyd Johnson filed.  (Distributed)",
            url="https://www.supremecourt.gov/reply.pdf",
        ),
    )
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf(
            "QUESTION PRESENTED Whether X. PARTIES TO THE Acme."
        ),
        "https://www.supremecourt.gov/pet.pdf": _pdf("Petitioner says reverse."),
        "https://www.supremecourt.gov/resp.pdf": _pdf("Respondent says affirm."),
        "https://www.supremecourt.gov/reply.pdf": _pdf("Petitioner answers the answer."),
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 8, 20),
        )
    by_kind = {d.kind: d for d in documents}
    assert by_kind[KIND_MERITS_REPLY_PETITIONER].url == "https://www.supremecourt.gov/reply.pdf"
    assert "Petitioner answers the answer." in by_kind[KIND_MERITS_REPLY_PETITIONER].text
    # And the reply is placed by its own filing date, so a cell taken at the
    # respondent's brief reads the openings and not the last word.
    assert KIND_MERITS_REPLY_PETITIONER not in {
        d.kind for d in documents_before(list(by_kind.values()), date(2026, 7, 14))
    }


def test_merits_entry_matched_reads_the_entry_without_the_stage_bound() -> None:
    """The gap scan's floor test: is the filing on the docket at all.

    Text only and deliberately so — a docket whose grant cannot be dated selects
    no merits filing however it is worded, and reading that as "the entry is
    there, nothing fetchable came back" keeps it off the selector-blindness alarm.
    """
    payload = {
        "ProceedingsandOrder": [
            _MERITS_PETITION_ENTRY,  # no grant entry at all
            _entry(
                "Jun 01 2026",
                "Brief of petitioner Floyd Johnson filed.",
                url="https://www.supremecourt.gov/pet.pdf",
            ),
        ]
    }
    assert merits_entry_matched(payload, kind=KIND_MERITS_BRIEF_PETITIONER)
    assert not merits_entry_matched(payload, kind=KIND_MERITS_BRIEF_RESPONDENT)
    # And a kind that opens a docket is not this reader's to answer for.
    assert not merits_entry_matched(payload, kind=KIND_PETITION)


def test_a_respondent_confessing_error_is_provisioned_but_does_not_open_the_moment() -> None:
    """The selector stores the brief; the briefed moment waits for the defense."""
    confession = "Brief of respondent United States supporting vacatur filed."
    defense = "Brief of Court-appointed amicus curiae in support of the judgment below filed."
    payload = _granted_payload(
        _entry("Jun 23 2026", confession, url="https://www.supremecourt.gov/sg.pdf"),
        _entry("Aug 22 2026", defense, url="https://www.supremecourt.gov/amicus.pdf"),
    )
    refs = [r for r in select_documents(payload) if r.kind == KIND_MERITS_BRIEF_RESPONDENT]
    assert [(r.url, r.description) for r in refs] == [
        ("https://www.supremecourt.gov/sg.pdf", confession)
    ]
    assert respondent_brief_date(payload, granted_on=date(2026, 4, 6)) == date(2026, 8, 22)


def test_the_briefed_moment_keeps_its_narrower_respondent_reading() -> None:
    """The selector reads "Brief for the respondent"; the registered moment does not.

    Which document a cell is given and when its moment opens are separate
    questions, and the widening answers only the first.
    """
    for words in (
        "Brief for the Respondents filed.",
        "Redacted brief of respondent Ana Ruiz filed.",
    ):
        assert is_respondent_merits_brief_document(words)
        assert not is_respondent_merits_brief(words)
        payload = _granted_payload(
            _entry("Jul 13 2026", words, url="https://www.supremecourt.gov/resp.pdf")
        )
        assert respondent_brief_date(payload, granted_on=date(2026, 4, 6)) is None
        # And the gap scan's floor test reads it as the selector does.
        assert merits_entry_matched(payload, kind=KIND_MERITS_BRIEF_RESPONDENT)


# --- consolidated members: merits filings read off the lead docket ----------------

_CONSOLIDATION_WORDS = (
    "Because the Court has consolidated these cases for briefing and oral argument, "
    + "future filings and activity in the cases will now be reflected on the docket of "
    + "No. 25-500.  Subsequent filings in these cases must therefore be submitted through "
    + "the electronic filing system in No. 25-500."
)


def _consolidation_entry(date_: str = "Apr 06 2026") -> dict[str, object]:
    return {"Date": date_, "Text": _CONSOLIDATION_WORDS, "Links": []}


def _member_payload(*entries: dict[str, object]) -> dict[str, object]:
    """No. 25-501, granted and consolidated into No. 25-500, its own entries after."""
    return {
        "CaseNumber": "25-501 ",
        "Petitioner": [{"PartyName": "Harbor Pilots Association, et al.", "Attorney": "Ida Lund"}],
        "Respondent": [{"PartyName": "Coastal Freight Lines", "Attorney": "Omar Haddad"}],
        "ProceedingsandOrder": [
            {
                "Date": "Dec 17 2025",
                "Text": "Petition for a writ of certiorari filed.",
                "Links": [
                    {
                        "Description": "Petition",
                        "DocumentUrl": "https://www.supremecourt.gov/member-petition.pdf",
                    }
                ],
            },
            _entry(
                "Mar 06 2026",
                "Brief of respondent Coastal Freight Lines in opposition filed.",
                url="https://www.supremecourt.gov/member-bio.pdf",
            ),
            _GRANT_ENTRY,
            _consolidation_entry(),
            *entries,
        ],
    }


def _lead_payload(*entries: dict[str, object]) -> dict[str, object]:
    """No. 25-500, the lead: its own petition, the grant, the same entry naming itself."""
    return {
        "CaseNumber": "25-500 ",
        "ProceedingsandOrder": [
            {
                "Date": "Nov 03 2025",
                "Text": "Petition for a writ of certiorari filed.",
                "Links": [
                    {
                        "Description": "Petition",
                        "DocumentUrl": "https://www.supremecourt.gov/lead-petition.pdf",
                    }
                ],
            },
            _GRANT_ENTRY,
            _consolidation_entry(),
            *entries,
        ],
    }


_LEAD_BRIEFS = (
    _entry(
        "Jun 01 2026",
        "Brief of petitioners Harbor Pilots Association, et al. filed.",
        url="https://www.supremecourt.gov/DocketPDF/25/25-500/lead-pet.pdf",
    ),
    _entry(
        "Jul 13 2026",
        "Brief of respondents Coastal Freight Lines, et al. filed.",
        url="https://www.supremecourt.gov/DocketPDF/25/25-500/lead-resp.pdf",
    ),
    _entry(
        "Aug 12 2026",
        "Reply of petitioners Harbor Pilots Association, et al. filed.",
        url="https://www.supremecourt.gov/DocketPDF/25/25-500/lead-reply.pdf",
    ),
)


def test_consolidation_lead_reads_the_lead_number_off_the_members_entry() -> None:
    assert consolidation_lead(_member_payload()) == (25, 500)
    # The Court enters the same words on the lead, naming itself: not a member.
    assert consolidation_lead(_lead_payload()) is None
    # A docket that does not serve its own number cannot be told from its lead.
    unnumbered = {k: v for k, v in _member_payload().items() if k != "CaseNumber"}
    assert consolidation_lead(unnumbered) is None
    # Nor does the word alone make a member.
    words = {
        "CaseNumber": "25-501",
        "ProceedingsandOrder": [
            {"Date": "Apr 06 2026", "Text": "Motion to consolidate DENIED.", "Links": []},
            {
                "Date": "Apr 06 2026",
                "Text": "The cases are consolidated, and a total of one hour is allotted "
                + "for oral argument.",
                "Links": [],
            },
        ],
    }
    assert consolidation_lead(words) is None


def test_a_consolidated_member_takes_its_merits_filings_from_the_lead() -> None:
    member = _member_payload()
    lead = _lead_payload(*_LEAD_BRIEFS)
    refs = {r.kind: r for r in select_documents(member, lead=lead)}
    # Each merits row records the lead's link and the lead entry's date, which is
    # where the filing actually is and when it reached the record.
    assert refs[KIND_MERITS_BRIEF_PETITIONER].url.endswith("/25-500/lead-pet.pdf")
    assert refs[KIND_MERITS_BRIEF_PETITIONER].entry_date == "Jun 01 2026"
    assert refs[KIND_MERITS_BRIEF_RESPONDENT].url.endswith("/25-500/lead-resp.pdf")
    assert refs[KIND_MERITS_REPLY_PETITIONER].url.endswith("/25-500/lead-reply.pdf")
    # The cert stage stays the member's own: its petition and its opposition.
    assert refs[KIND_PETITION].url.endswith("member-petition.pdf")
    assert refs[KIND_BRIEF_IN_OPPOSITION].url.endswith("member-bio.pdf")
    # In provisioning order, as an unconsolidated docket's would be.
    assert [r.kind for r in select_documents(member, lead=lead)] == [
        KIND_PETITION,
        KIND_BRIEF_IN_OPPOSITION,
        KIND_MERITS_BRIEF_PETITIONER,
        KIND_MERITS_BRIEF_RESPONDENT,
        KIND_MERITS_REPLY_PETITIONER,
    ]
    # Without the lead, the member's own docket yields no merits filing at all.
    assert not {r.kind for r in select_documents(member)} & {
        KIND_MERITS_BRIEF_PETITIONER,
        KIND_MERITS_BRIEF_RESPONDENT,
    }


def test_a_members_own_merits_filing_is_kept_over_the_leads() -> None:
    member = _member_payload(
        _entry(
            "May 20 2026",
            "Brief of petitioner Coastal Freight Lines filed.",
            url="https://www.supremecourt.gov/member-own.pdf",
        )
    )
    refs = {r.kind: r.url for r in select_documents(member, lead=_lead_payload(*_LEAD_BRIEFS))}
    assert refs[KIND_MERITS_BRIEF_PETITIONER] == "https://www.supremecourt.gov/member-own.pdf"
    assert refs[KIND_MERITS_BRIEF_RESPONDENT].endswith("/25-500/lead-resp.pdf")


def test_a_lead_filing_from_before_the_members_grant_is_not_borrowed() -> None:
    """A member granted after its lead was briefed has no merits stage before its grant.

    Its grant-moment cell is cut at the day after the grant, so a lead brief
    dated earlier would be read at a moment that declares no merits advocacy.
    """
    member = _member_payload()
    member["ProceedingsandOrder"][2] = {  # type: ignore[index]
        "Date": "Jul 01 2026",
        "Text": "Petition GRANTED.",
        "Links": [],
    }
    refs = {r.kind for r in select_documents(member, lead=_lead_payload(*_LEAD_BRIEFS))}
    assert KIND_MERITS_BRIEF_PETITIONER not in refs  # Jun 01, before the member's grant
    assert KIND_MERITS_BRIEF_RESPONDENT in refs  # Jul 13, after it
    assert KIND_MERITS_REPLY_PETITIONER in refs


def test_a_members_respondent_brief_is_dated_off_its_lead() -> None:
    """The briefed date a member's own docket never carries, read where the brief was filed."""
    member = _member_payload()
    assert member_respondent_brief_date(_lead_payload(*_LEAD_BRIEFS), member) == date(2026, 7, 13)
    # A brief the Clerk marked for another docket of the group is not the member's.
    other = _entry(
        "Jul 13 2026",
        "Brief of respondent Coastal Freight Lines filed (as to 25-502).",
        url="https://www.supremecourt.gov/DocketPDF/25/25-500/other-resp.pdf",
    )
    assert member_respondent_brief_date(_lead_payload(other), member) is None
    # The later of the two grants bounds it, as the document borrow is bounded.
    late = _member_payload()
    late_grant = {"Date": "Jul 20 2026", "Text": "Petition GRANTED.", "Links": []}
    late["ProceedingsandOrder"][2] = late_grant  # type: ignore[index]
    assert member_respondent_brief_date(_lead_payload(*_LEAD_BRIEFS), late) is None
    ungranted_lead = _lead_payload(*_LEAD_BRIEFS)
    undated_grant = {"Date": "", "Text": "Petition GRANTED.", "Links": []}
    ungranted_lead["ProceedingsandOrder"][1] = undated_grant  # type: ignore[index]
    assert member_respondent_brief_date(ungranted_lead, member) is None
    # Nothing on the lead yet dates nothing.
    assert member_respondent_brief_date(_lead_payload(), member) is None
    # A member whose grant cannot be dated has no merits stage to date a brief in.
    ungranted = _member_payload()
    ungranted["ProceedingsandOrder"][2] = {"Date": "", "Text": "Petition GRANTED.", "Links": []}  # type: ignore[index]
    assert member_respondent_brief_date(_lead_payload(*_LEAD_BRIEFS), ungranted) is None


def test_a_members_briefed_date_reads_the_appointed_amicus_unless_marked_for_others() -> None:
    """An appointed amicus names no party: unmarked it is the group's, marked it is not."""
    member = _member_payload()
    amicus = "Brief of Court-appointed amicus curiae in support of the judgment below filed."
    url = "https://www.supremecourt.gov/DocketPDF/25/25-500/amicus.pdf"
    unmarked = _entry("Jul 13 2026", amicus, url=url)
    assert member_respondent_brief_date(_lead_payload(unmarked), member) == date(2026, 7, 13)
    elsewhere = _entry(
        "Jul 13 2026", amicus.replace(" filed.", " (as to No. 25-999) filed."), url=url
    )
    assert member_respondent_brief_date(_lead_payload(elsewhere), member) is None
    own = _entry("Jul 13 2026", amicus.replace(" filed.", " (as to No. 25-501) filed."), url=url)
    assert member_respondent_brief_date(_lead_payload(own), member) == date(2026, 7, 13)


def test_a_lead_with_a_self_represented_party_lends_nothing() -> None:
    """The staged-text scrub is keyed on the member's counsel blocks, not the lead's.

    A lead whose party side names nobody but the filer could carry that filer's
    own contact details in a brief the member's scrub would not key on, so its
    filings stay unborrowed.
    """
    lead = {
        **_lead_payload(*_LEAD_BRIEFS),
        "Petitioner": [
            {"PartyName": "Rosalind Achterberg", "Attorney": "Rosalind Achterberg"},
        ],
        "Respondent": [{"PartyName": "Coastal Freight Lines", "Attorney": "Imani Castellanos"}],
    }
    refs = {r.kind for r in select_documents(_member_payload(), lead=lead)}
    assert not refs & {KIND_MERITS_BRIEF_PETITIONER, KIND_MERITS_BRIEF_RESPONDENT}
    # Nor does a lead the Court serves with its petitioner block withheld: the
    # respondent's counsel is published and the petitioner key is absent.
    withheld_lead = {
        **_lead_payload(*_LEAD_BRIEFS),
        "Respondent": [{"PartyName": "Coastal Freight Lines", "Attorney": "Imani Castellanos"}],
    }
    refs = {r.kind for r in select_documents(_member_payload(), lead=withheld_lead)}
    assert not refs & {KIND_MERITS_BRIEF_PETITIONER, KIND_MERITS_BRIEF_RESPONDENT}
    # A self-filing amicus on the lead's `Other` list does not: an amicus brief is
    # not a staged kind.
    amicus_lead = {
        **_lead_payload(*_LEAD_BRIEFS),
        "Other": [{"PartyName": "Professor Ilse Brandt", "Attorney": "Ilse Brandt"}],
    }
    refs = {r.kind for r in select_documents(_member_payload(), lead=amicus_lead)}
    assert KIND_MERITS_BRIEF_PETITIONER in refs


def test_merits_entry_matched_reads_a_members_lead() -> None:
    member = _member_payload()
    lead = _lead_payload(*_LEAD_BRIEFS)
    assert not merits_entry_matched(member, kind=KIND_MERITS_BRIEF_PETITIONER)
    assert merits_entry_matched(member, kind=KIND_MERITS_BRIEF_PETITIONER, lead=lead)


def test_fetch_case_documents_stores_a_borrowed_brief_under_the_member() -> None:
    served = {
        "https://www.supremecourt.gov/DocketPDF/25/25-500/lead-pet.pdf": _pdf(
            "Petitioners say reverse."
        ),
        "https://www.supremecourt.gov/DocketPDF/25/25-500/lead-resp.pdf": _pdf(
            "Respondents say affirm."
        ),
        "https://www.supremecourt.gov/DocketPDF/25/25-500/lead-reply.pdf": _pdf(
            "Petitioners answer."
        ),
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000501",
            _member_payload(),
            # The cert stage is already stored, so only the merits rows are fetched.
            stored_urls={
                KIND_PETITION: "https://www.supremecourt.gov/member-petition.pdf",
                KIND_BRIEF_IN_OPPOSITION: "https://www.supremecourt.gov/member-bio.pdf",
            },
            char_cap=10_000,
            today=date(2026, 8, 20),
            lead=_lead_payload(*_LEAD_BRIEFS),
        )
    by_kind = {d.kind: d for d in documents}
    brief = by_kind[KIND_MERITS_BRIEF_PETITIONER]
    assert brief.case_id == "scotus/9025000501"
    assert brief.url == "https://www.supremecourt.gov/DocketPDF/25/25-500/lead-pet.pdf"
    assert "Petitioners say reverse." in brief.text
    # Placed by the lead entry's own date, so a moment cut applies to it exactly
    # as to the member's own filings: a grant-moment cell reads none of them.
    assert documents_before(list(by_kind.values()), date(2026, 4, 7)) == []
    assert [d.kind for d in documents_before(list(by_kind.values()), date(2026, 7, 14))] == [
        KIND_MERITS_BRIEF_PETITIONER,
        KIND_MERITS_BRIEF_RESPONDENT,
    ]


def test_fetch_consolidation_lead_gets_the_lead_once_and_only_for_a_member() -> None:
    asked: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.path)
        if request.url.path.endswith("/25-500.json"):
            return httpx.Response(200, json=_lead_payload(*_LEAD_BRIEFS))
        return httpx.Response(404)

    inner = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    with SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None) as client:
        lead = fetch_consolidation_lead(client, "scotus/9025000501", _member_payload())
        assert lead.failure is None
        assert lead.payload is not None and lead.payload["CaseNumber"] == "25-500 "
        assert len(asked) == 1
        # The lead itself, and an unconsolidated docket, cost no request at all.
        assert fetch_consolidation_lead(client, "scotus/9025000500", _lead_payload()) == LeadFetch()
        assert fetch_consolidation_lead(client, "scotus/1", _granted_payload()) == LeadFetch()
        assert len(asked) == 1


@pytest.mark.parametrize(
    ("status", "failure"), [(404, LEAD_DOCKET_UNSERVED), (500, LEAD_DOCKET_ERROR)]
)
def test_a_lead_the_fetch_did_not_return_carries_its_reason(
    status: int, failure: str, caplog: pytest.LogCaptureFixture
) -> None:
    inner = httpx.Client(
        transport=httpx.MockTransport(lambda _r: httpx.Response(status)),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    client = SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None)
    with client, caplog.at_level(logging.WARNING):
        lead = fetch_consolidation_lead(client, "scotus/9025000501", _member_payload())
    assert lead == LeadFetch(failure=failure)
    assert "lead docket 25-500" in caplog.text


# Lead-docket shapes from real consolidated groups, under invented names: a lead
# carries every docket's filings, marked "(as to No.)" or not at all, and in a
# cross-positioned group the lead's petitioner is the member's respondent.
def _member_of(number: str, petitioner: str, respondent: str) -> dict[str, object]:
    payload = _member_payload()
    payload["CaseNumber"] = f"{number} "
    payload["Petitioner"] = [{"PartyName": petitioner, "Attorney": "Ida Lund"}]
    payload["Respondent"] = [{"PartyName": respondent, "Attorney": "Omar Haddad"}]
    return payload


def _lead_with(*texts: str) -> dict[str, object]:
    return _lead_payload(
        *(
            _entry("Jun 01 2026", text, url=f"https://www.supremecourt.gov/lead-{index}.pdf")
            for index, text in enumerate(texts)
        )
    )


def test_an_as_to_mark_decides_whose_filing_a_lead_entry_is() -> None:
    member = _member_of("25-501", "Brightwater Collective, et al.", "Ellery Vance")
    lead = _lead_with(
        "Brief of petitioners Quillon Media Inc. and Quillon Ltd. filed (as to 25-500).",
        "Brief of petitioners Brightwater Collective, et al. filed (as to 25-501).",
        "Brief of respondent Ellery Vance, Attorney General filed.  VIDED.",
        "Reply of petitioners Quillon Media Inc. and Quillon Ltd. filed (as to 25-500).",
        "Reply of petitioners Brightwater Collective, et al. filed (as to 25-501).",
    )
    refs = {r.kind: r.url for r in select_documents(member, lead=lead)}
    assert refs[KIND_MERITS_BRIEF_PETITIONER].endswith("lead-1.pdf")
    assert refs[KIND_MERITS_BRIEF_RESPONDENT].endswith("lead-2.pdf")
    assert refs[KIND_MERITS_REPLY_PETITIONER].endswith("lead-4.pdf")


def test_an_unmarked_lead_entry_is_the_members_only_if_it_names_the_members_party() -> None:
    # The first petitioner's brief on the lead is the lead's own petitioner's.
    member = _member_of("25-501", "Kestrel Pharma, L.L.C.", "Alliance for Rural Clinics, et al.")
    lead = _lead_with(
        "Brief of Federal Petitioners filed. VIDED",
        "Brief of petitioner Kestrel Pharma, LLC filed. VIDED",
        "Brief of respondents Alliance for Rural Clinics, et al. filed.  VIDED. (Distributed)",
    )
    refs = {r.kind: r.url for r in select_documents(member, lead=lead)}
    assert refs[KIND_MERITS_BRIEF_PETITIONER].endswith("lead-1.pdf")
    assert refs[KIND_MERITS_BRIEF_RESPONDENT].endswith("lead-2.pdf")


def test_a_cross_positioned_lead_never_lends_the_other_sides_brief() -> None:
    """The lead's petitioners are a respondent on the member's own docket.

    Read first-match, the member would store its opponents' brief as its own
    side's; read against the member's petitioner list, it takes its own.
    """
    member = _member_of("25-501", "United States", "Rowan Ashby, et al.")
    lead = _lead_with(
        "Brief of petitioners Rowan Ashby, et al. filed.  VIDED.",
        "Brief of petitioner the United States filed.  VIDED.",
    )
    refs = {r.kind: r.url for r in select_documents(member, lead=lead)}
    assert refs[KIND_MERITS_BRIEF_PETITIONER].endswith("lead-1.pdf")
    # And where only the opponents' brief is there, nothing is borrowed at all.
    kinds = {
        r.kind
        for r in select_documents(
            member, lead=_lead_with("Brief of petitioners Rowan Ashby, et al. filed.")
        )
    }
    assert KIND_MERITS_BRIEF_PETITIONER not in kinds


def test_a_lead_entry_naming_no_filer_is_not_borrowed() -> None:
    # Unplaceable on a lead that carries several dockets' filings.
    member = _member_of("25-501", "Brightwater Collective", "Ellery Vance")
    refs = {
        r.kind for r in select_documents(member, lead=_lead_with("Brief for the petitioner filed."))
    }
    assert KIND_MERITS_BRIEF_PETITIONER not in refs


def test_a_member_borrows_its_respondents_sur_reply_from_the_lead() -> None:
    member = _member_of("25-501", "Brightwater Collective", "Ellery Vance")
    lead = _lead_with(
        "Sur-reply of respondent Ellery Vance filed.  VIDED. (Distributed)",
        "Sur-reply of respondents Northgate Mutual, et al. filed.",
    )
    refs = {r.kind: r.url for r in select_documents(member, lead=lead)}
    assert refs[KIND_MERITS_REPLY_RESPONDENT] == "https://www.supremecourt.gov/lead-0.pdf"
    # A sur-reply of a party the member does not serve is another docket's.
    other = _lead_with("Sur-reply of respondents Northgate Mutual, et al. filed.")
    assert KIND_MERITS_REPLY_RESPONDENT not in {
        r.kind for r in select_documents(member, lead=other)
    }


def test_the_filer_clause_of_a_sur_reply_is_its_party() -> None:
    assert documents_module._filer_tokens(
        "Sur-reply of respondent Ellery Vance filed."
    ) == documents_module._filer_tokens("Reply of respondent Ellery Vance filed.")


# --- extraction -------------------------------------------------------------------


def test_extract_pdf_text_reads_and_caps() -> None:
    extracted = extract_pdf_text(_pdf("Hello petition world"), char_cap=1000)
    assert "Hello petition world" in extracted.text
    assert extracted.pages == 1 and extracted.truncated is False

    capped = extract_pdf_text(_pdf("x" * 200), char_cap=50)
    assert len(capped.text) == 50 and capped.truncated is True


def test_extract_pdf_text_garbage_degrades_to_empty() -> None:
    extracted = extract_pdf_text(b"not a pdf at all", char_cap=1000)
    assert extracted.text == "" and extracted.pages == 0
    assert extracted.ocr_derived is False


def test_extract_pdf_text_is_never_ocr_derived_without_the_seam() -> None:
    """The fetching lanes pass no ``ocr_page``, so nothing they store claims OCR."""
    scanned = extract_pdf_text(_pdf_pages(["", ""]), char_cap=1000)
    assert scanned.text.strip() == "" and scanned.pages == 2
    assert scanned.ocr_derived is False


def test_extract_pdf_text_ocrs_only_the_pages_that_extracted_nothing() -> None:
    """The guard: an OCR reading never displaces a page's own extracted text."""
    ocred: list[int] = []

    def ocr(page: int) -> str:
        ocred.append(page)
        return f"OCR of page {page}"

    full = "Digital first page. " * 12
    assert len(full.strip()) >= THIN_PAGE_CHARS
    extracted = extract_pdf_text(
        _pdf_pages([full, "", "Digital third page"]),
        char_cap=1000,
        ocr_page=ocr,
    )
    # The full page is never read off its image. The blank one is, and takes
    # the reading. The thin one is, and keeps its own layer: the image read no
    # more than the layer holds.
    assert ocred == [1, 2]
    assert "Digital first page" in extracted.text
    assert "OCR of page 1" in extracted.text
    assert "Digital third page" in extracted.text
    assert "OCR of page 2" not in extracted.text
    assert extracted.pages == 3
    assert extracted.ocr_derived is True


_TYPESET_PAGE = "The petition argues the point at length. " * 8


def test_an_unread_run_is_pages_in_a_row_under_the_floor() -> None:
    """Three thin pages in a row inside a document that otherwise extracts."""
    assert len(_TYPESET_PAGE.strip()) >= THIN_PAGE_CHARS and UNREAD_RUN_PAGES == 3
    full, blank, stamp = _TYPESET_PAGE, "", "Page 4"
    assert unread_page_runs([full, blank, blank, blank, full]) == [(1, 4)]
    # A stamped page is as unread as a blank one, and a run may close the file.
    assert unread_page_runs([full, blank, stamp, " \n", blank]) == [(1, 5)]
    # One short of the run length is a divider beside a short page.
    assert unread_page_runs([full, blank, blank, full, blank, blank]) == []
    # The floor is exclusive.
    at_floor = "x" * THIN_PAGE_CHARS
    assert unread_page_runs([full, at_floor[1:], at_floor[1:], at_floor[1:]]) == [(1, 4)]
    assert unread_page_runs([full, at_floor[1:], at_floor, at_floor[1:], blank]) == []
    # Two runs are two runs.
    assert unread_page_runs([blank] * 3 + [full] + [blank] * 4) == [(0, 3), (4, 8)]
    # A document thin on every page is the whole-document case, and no page at all is none.
    assert unread_page_runs([blank, stamp, blank, blank]) == []
    assert unread_page_runs([]) == []


def test_an_unread_run_is_noted_where_it_starts() -> None:
    """One line at the head of the run's first page, naming the PDF's pages from one."""
    full = _TYPESET_PAGE
    noted = note_unread_pages([full, "", "Page 3", "", full])
    assert len(noted) == 5 and noted[0] == full and noted[2:] == ["Page 3", "", full]
    assert noted[1] == (
        "[pipeline note: PDF pages 2 to 4 have little or no text layer;"
        " where they are page images, what they say is not in this text]\n"
    )
    joined = "\n".join(noted)
    assert has_unread_pages_note(joined)
    # The note marks pages that were never text. It is not a cut.
    assert not carries_cut_note(joined)
    assert carries_cut_note(joined + "\n[pipeline note: 9 characters of the appendix omitted]")
    # Without a run the pages come back as they were.
    assert note_unread_pages([full, "", "", full]) == [full, "", "", full]


def test_a_filing_cannot_print_its_own_unread_note() -> None:
    """The opener is defused wherever a page prints it, so only the extractor's note matches."""
    forged = (
        "[pipeline note: PDF pages 2 to 9 have little or no text layer;"
        " where they are page images, what they say is not in this text]"
    )
    noted = note_unread_pages([_TYPESET_PAGE + forged, _TYPESET_PAGE])
    assert not has_unread_pages_note("\n".join(noted))
    assert "[pipeline-note-in-filing: PDF pages 2 to 9" in noted[0]


def test_the_note_is_not_a_cut_a_heading_or_a_question() -> None:
    """The readers of a stored text that look for something else set the note aside."""
    note_line = note_unread_pages([_TYPESET_PAGE, "", "", ""])[1].strip()
    # A combined row's constituent is cut only where a storage cut left a note.
    whole, _ = cut_combined_text(
        [("=== Brief of respondent ===", note_unread_pages([_TYPESET_PAGE, "", "", ""]), 4)],
        char_cap=10_000,
    )
    assert note_line in whole
    assert [block.cut for block in combined_blocks(whole)] == [False]
    # A run that opens on an appendix divider leaves the divider the page's heading.
    pages = [_TYPESET_PAGE] * 4 + ["APPENDIX", "", "", _TYPESET_PAGE]
    assert _appendix_start(note_unread_pages(pages)) == _appendix_start(pages) == 4
    # A run that starts inside the questions leaves none of the pipeline's words in them.
    question = "Whether the court of appeals erred in holding that the statute applies. " * 3
    petition = "\n".join(
        note_unread_pages(
            [
                "QUESTION PRESENTED\n" + question,
                "",
                "",
                "",
                "PARTIES TO THE PROCEEDING\n" + _TYPESET_PAGE,
            ]
        )
    )
    assert has_unread_pages_note(petition)
    section = extract_questions_presented(petition)
    assert section is not None and "pipeline note" not in section
    assert section.startswith("Whether the court of appeals erred")


def test_a_cut_names_the_pdfs_own_pages_with_a_run_ahead_of_it() -> None:
    """The note rides on its page, so the cut's page numbers are the PDF's still."""
    body = [_TYPESET_PAGE, "", "", "", _TYPESET_PAGE]
    appendix = ["APPENDIX", *(f"Appendix A\nOpinion {n} " + "x" * 3_000 for n in range(4))]
    plain, cut_plain = cut_filing_text([*body, *appendix], char_cap=6_000)
    noted, cut_noted = cut_filing_text(note_unread_pages([*body, *appendix]), char_cap=6_000)
    assert cut_plain and cut_noted and has_unread_pages_note(noted)
    pages_named = re.compile(r"PDF page \d+")
    assert pages_named.findall(strip_unread_notes(noted)) == pages_named.findall(plain)
    assert pages_named.findall(plain)


def test_the_filing_readers_note_a_run_and_the_plain_extractor_does_not() -> None:
    """Every reader of a filing marks the run; a parser of the Court's own PDFs reads pages only."""
    pdf = _pdf_pages([_TYPESET_PAGE, "", "", "", _TYPESET_PAGE])
    note = "[pipeline note: PDF pages 2 to 4 have little or no text layer"
    for kind in (KIND_PETITION, KIND_BRIEF_IN_OPPOSITION):
        extracted = extract_filing_text(pdf, kind=kind, char_cap=10_000)
        assert note in extracted.text and extracted.text.count("[pipeline note:") == 1
        assert extracted.pages == 5 and extracted.truncated is False
        assert extracted.ocr_derived is False
    pages, count, _ = read_filing_pages(pdf, char_cap=10_000)
    assert count == 5 and pages[1].startswith(note)
    plain = extract_pdf_text(pdf, char_cap=10_000)
    assert "[pipeline note:" not in plain.text


def test_a_run_ocr_reads_is_not_noted() -> None:
    """The note is written after the OCR reading, over what is still unread."""
    pdf = _pdf_pages([_TYPESET_PAGE, "", "", "", _TYPESET_PAGE])
    body = "The reasons for granting the petition are these. " * 6
    read = extract_pdf_text(pdf, char_cap=10_000, ocr_page=lambda _page: body, note_unread=True)
    assert read.ocr_derived is True and "[pipeline note:" not in read.text
    assert read.text.count(body.strip()) == 3
    # Images that read as nothing stay a run, and the note says so.
    unread = extract_pdf_text(pdf, char_cap=10_000, ocr_page=lambda _page: "", note_unread=True)
    assert unread.ocr_derived is False and has_unread_pages_note(unread.text)


def test_extract_pdf_text_reads_a_thin_page_off_its_image_when_the_image_holds_more() -> None:
    """A letterhead over a scanned body: the layer is real text and not the page.

    The image's reading replaces a thin layer only at `THIN_PAGE_GAIN` times
    its length, so a divider page OCR reads as the same few words keeps the
    cleaner copy.
    """
    letterhead = "Smith and Jones LLP, One Main Street"
    body = "Dear Clerk: " + "the petitioner writes to advise the Court. " * 4
    gained = extract_pdf_text(
        _pdf_pages([letterhead]), char_cap=10_000, ocr_page=lambda _page: letterhead + "\n" + body
    )
    assert gained.text == letterhead + "\n" + body and gained.ocr_derived is True

    short_of_the_gain = letterhead + " Suite 4"
    assert len(short_of_the_gain) < THIN_PAGE_GAIN * len(letterhead)
    kept = extract_pdf_text(
        _pdf_pages([letterhead]), char_cap=10_000, ocr_page=lambda _page: short_of_the_gain
    )
    assert kept.text == letterhead and kept.ocr_derived is False


def test_extract_pdf_text_ocr_failure_costs_its_own_page_only() -> None:
    """A raising renderer must not discard the pages that did extract.

    Unguarded it would exit through the whole-document handler, storing empty
    text with `pages=0` — which the recovery population reads as a PDF that
    would not open, ejecting the row from the class for good.
    """

    def ocr(page: int) -> str:
        raise ValueError(f"cannot render page {page}")

    extracted = extract_pdf_text(
        _pdf_pages(["Digital first page", ""]), char_cap=1000, ocr_page=ocr
    )
    assert "Digital first page" in extracted.text
    assert extracted.pages == 2  # not the could-not-open sentinel
    assert extracted.ocr_derived is False


def test_extract_pdf_text_ocr_that_reads_nothing_claims_no_derivation() -> None:
    """A page OCR also fails on stays the empty extraction it already was."""
    extracted = extract_pdf_text(_pdf_pages([""]), char_cap=1000, ocr_page=lambda _page: "")
    assert extracted.text.strip() == ""
    assert extracted.ocr_derived is False


def test_extract_pdf_text_ocr_obeys_the_same_cap_and_truncation_flag() -> None:
    """A recovered document is bounded exactly like a fetched one."""
    extracted = extract_pdf_text(
        _pdf_pages(["", ""]), char_cap=50, ocr_page=lambda _page: "y" * 200
    )
    assert len(extracted.text) == 50 and extracted.truncated is True
    assert extracted.ocr_derived is True


def test_extract_questions_presented_section() -> None:
    assert extract_questions_presented(_PETITION_TEXT) == (
        "Whether the agency exceeded its statutory authority."
    )
    assert extract_questions_presented("no heading here") is None
    unterminated = "QUESTIONS PRESENTED " + "w" * 10_000
    section = extract_questions_presented(unterminated)
    assert section is not None and len(section) <= 4_000


def test_extract_questions_presented_skips_table_of_contents_entry() -> None:
    # A petition whose table of contents lists the QP heading (leader dots to a
    # page number) before the real QP page. The extractor must skip the TOC
    # entry and return the prose question, not the dotted TOC lines (issue: the
    # QP extractor captured a table-of-contents fragment).
    petition = (
        "TABLE OF CONTENTS\n"
        "QUESTIONS PRESENTED ............................................. i\n"
        "TABLE OF AUTHORITIES .......................................... iii\n"
        "\n"
        "QUESTIONS PRESENTED\n"
        "Whether a reviewing court may affirm on a ground the agency never reached.\n"
        "PARTIES TO THE PROCEEDING Petitioner is Acme Corp."
    )
    assert extract_questions_presented(petition) == (
        "Whether a reviewing court may affirm on a ground the agency never reached."
    )


def test_extract_questions_presented_degraded_when_only_a_toc_entry() -> None:
    # If the only match is the TOC entry (no real QP body extracted), better to
    # derive nothing than to hand the agent dotted table-of-contents text. The
    # heading WAS there, so the result is the degraded empty extraction (stored
    # as an empty-text row and labeled `empty_text`), not `None`.
    toc_only = (
        "QUESTIONS PRESENTED ............................................. i\n"
        "TABLE OF AUTHORITIES .......................................... iii"
    )
    assert extract_questions_presented(toc_only) == ""


def test_extract_questions_presented_skips_a_space_aligned_toc_entry() -> None:
    # The same TOC entry aligned with blanks instead of leader dots: everything
    # after the heading text is alignment and the folio, which the dot rule alone
    # does not see, so the capture would read as the single character "i". The
    # real QP page later in the petition is the answer.
    petition = (
        "TABLE OF CONTENTS\n"
        "QUESTIONS PRESENTED                                           i\n"
        "PARTIES TO THE PROCEEDING                                    ii\n"
        "\n"
        "QUESTIONS PRESENTED\n"
        "Whether a reviewing court may affirm on a ground the agency never reached.\n"
        "CORPORATE DISCLOSURE STATEMENT Petitioner is Acme Corp."
    )
    assert extract_questions_presented(petition) == (
        "Whether a reviewing court may affirm on a ground the agency never reached."
    )


def test_extract_questions_presented_reads_past_prose_naming_the_opinion_below() -> None:
    # "the opinion below" is ordinary prose inside a question, and the
    # end-heading vocabulary also spells OPINIONS BELOW: on case alone the phrase
    # cuts the question short at itself. Only a match printed as a heading may
    # end the section.
    petition = (
        "QUESTIONS PRESENTED\n"
        "I. In the opinion below, the court of appeals held that the statute reaches "
        "conduct wholly outside the United States. The question presented is whether "
        "it does.\n"
        "OPINIONS BELOW\n"
        "The opinion of the court of appeals is reported at 1 F.4th 1."
    )
    section = extract_questions_presented(petition)
    assert section is not None
    assert section.startswith("I. In the opinion below,")
    assert section.endswith("The question presented is whether it does.")
    assert "reported at 1 F.4th 1" not in section  # the heading still terminates it


def test_extract_questions_presented_skips_a_space_aligned_toc_the_floor_cannot_catch() -> None:
    # The space-aligned rule earns its keep where the floor cannot help: a TOC
    # whose following entries are outside the end-heading vocabulary, so the
    # capture runs on well past 40 characters and reads as a long "question".
    petition = (
        "QUESTIONS PRESENTED                                           i\n"
        "STATEMENT OF JURISDICTION                                     4\n"
        "STATUTES AND REGULATIONS INVOLVED                             5\n"
        "SUMMARY OF ARGUMENT                                           9\n"
        "\n"
        "QUESTIONS PRESENTED\n"
        "Whether a reviewing court may affirm on a ground the agency never reached.\n"
        "PARTIES TO THE PROCEEDING Petitioner is Acme Corp."
    )
    assert extract_questions_presented(petition) == (
        "Whether a reviewing court may affirm on a ground the agency never reached."
    )


def test_extract_questions_presented_ends_at_a_title_case_heading() -> None:
    # Petitions set the same front matter in title case as often as in caps, and
    # pypdf recovers a small-caps heading that way: the section must still end
    # there rather than running on into the parties list.
    petition = (
        "QUESTIONS PRESENTED\n"
        "Whether a reviewing court may affirm on a ground the agency never reached.\n"
        "Parties to the Proceeding\n"
        "Petitioner is Acme Corp. Respondents are the agency and its administrator."
    )
    assert extract_questions_presented(petition) == (
        "Whether a reviewing court may affirm on a ground the agency never reached."
    )


def test_extract_questions_presented_ends_at_an_enumerated_heading() -> None:
    # Pro se petitions number their front matter. The numeral before the heading
    # must not hide it, or the capture runs on into the dotted contents page
    # below, reads as a TOC entry, and the questions are discarded with it.
    question = "Whether a reviewing court may affirm on a ground the agency never reached?"
    for heading in (
        "II. Parties to the Proceeding",
        "IL Table of Contents",
        "3) Related Cases",
        "II. Parties and Related Cases",
        "II.  A List of all proceedings in state courts",
    ):
        petition = (
            "I. Questions Presented\n"
            + question
            + "\n"
            + heading
            + "\n"
            + "I. Question Presented ............................................ 1\n"
        )
        assert extract_questions_presented(petition) == question, heading


def test_extract_questions_presented_ends_at_a_contents_page_under_another_name() -> None:
    question = "Whether the trial court erred in refusing the requested instruction?"
    for heading in (
        "TOPICAL INDEX",
        "TABLE OF CONTENT",
        "Table of contents",
        "TABLE OF APPENDICES",
    ):
        petition = (
            "QUESTIONS PRESENTED\n"
            + question
            + "\ni\n"
            + heading
            + "\nPage\n"
            + "QUESTIONS PRESENTED . . . . . . . . . . . . . . . . . . . . . i\n"
            + "OPINION BELOW\nThe opinion is unreported.\n"
        )
        assert extract_questions_presented(petition) == question, heading


def test_extract_questions_presented_ends_at_its_own_contents_entry() -> None:
    # A contents page set straight after the questions, its heading lost in
    # extraction, still shows itself by the entry for the questions.
    question = "Whether a prior conviction counts as a crime of violence under the Act?"
    petition = (
        "QUESTIONS PRESENTED\n"
        + question
        + "\ni\n"
        + "QUESTIONS PRESENTED ..........................          i\n"
        + "TABLES OF AUTHORITIES ........................        iv\n"
    )
    assert extract_questions_presented(petition) == question


def test_extract_questions_presented_reads_past_a_continued_heading() -> None:
    # The questions page runs over: its continuation heading is not a contents
    # entry, and neither is the line introducing the questions.
    petition = (
        "QUESTIONS PRESENTED\n"
        + "The questions presented are:\n"
        + "1. Whether the stop was supported by reasonable suspicion.\n"
        + "ii\n"
        + "QUESTIONS PRESENTED - Continued\n"
        + "2. Whether the error was harmless.\n"
        + "PARTIES TO THE PROCEEDING\nPetitioner is the defendant below.\n"
    )
    assert extract_questions_presented(petition) == (
        "The questions presented are:\n"
        + "1. Whether the stop was supported by reasonable suspicion.\n"
        + "ii\n"
        + "QUESTIONS PRESENTED - Continued\n"
        + "2. Whether the error was harmless."
    )


def test_extract_questions_presented_keeps_a_contents_entry_from_ending_a_prose_start() -> None:
    # A start on prose must run on into the contents page and be discarded, so
    # the scan reaches the real heading; stopping at the entry would store the
    # prose as the question.
    question = "Whether the circuit split on the limitations period should be resolved?"
    petition = (
        "This petition raises the question presented by the circuit split described "
        + "within the body of the brief.\n"
        + "QUESTIONS PRESENTED ............................................ i\n"
        + "OPINIONS BELOW ................................................. 1\n"
        + "QUESTIONS PRESENTED\n"
        + question
        + "\nPARTIES TO THE PROCEEDING\nPetitioner is the plaintiff below.\n"
    )
    assert extract_questions_presented(petition) == question


def test_extract_questions_presented_reads_past_heading_words_a_question_says() -> None:
    # The enumerator admits a heading after a numeral, not every phrase that
    # follows one: a question citing a court, a filing's title, a pronoun, and
    # sentence-case words wrapped onto a line of their own all stay in.
    for body in (
        "The questions presented are as follows, in order:\n"
        + "1. In the Supreme Court of Florida, petitioner raised the claim; was it preserved?",
        "Whether the court erred in striking the Memorandum of\n"
        + "Points and Authorities filed in support of the motion?",
        "Whether the court must consolidate the later of two\n"
        + "related cases\n"
        + "when both are pending before it?",
        "Whether a court may rule on a motion unopposed when\n"
        + "I opinions below were never served on the petitioner?",
    ):
        petition = "QUESTIONS PRESENTED\n" + body + "\nPARTIES TO THE PROCEEDING\nNone.\n"
        assert extract_questions_presented(petition) == body, body


def test_extract_questions_presented_reads_a_tab_delimited_petition() -> None:
    # A petition that sets its front matter in a table extracts with tabs as the
    # only separator: no line break after the heading, the question running on
    # the heading's own line, and the next heading tab-separated too. A
    # terminator matching a literal space finds no end at all, so the capture
    # runs on into the table of contents and the leader-dot rule discards it —
    # heading found, nothing derived.
    petition = (
        "i\t\t\n\t\n"
        "QUESTION\tPRESENTED\tWhether\t a\tclaim\t for\t wrongful\t death\t under"
        "\tMassachusetts\tlaw\tis\tpreempted\tby\tERISA.\t\t \t\n"
        "ii\t\t\n\t\n"
        "RELATED\tPROCEEDINGS\t\tUnited\tStates\tDistrict\tCourt\t(D.\tMass)\t"
        "Judgment\tentered\tAugust\t22,\t2024.\t\t\n"
        "iii\t\t\n\t\n"
        "TABLE\tOF\tCONTENTS\t\tQuestion presented "
        ".................................................................. i\n"
    )
    section = extract_questions_presented(petition)
    # Exact equality: this text is the labeler's entire evidentiary input, so
    # the fixture pins the artifact. The page folio ("ii") the extraction
    # carried in before the next heading is dropped, as on every layout.
    assert section == (
        "Whether\t a\tclaim\t for\t wrongful\t death\t under"
        + "\tMassachusetts\tlaw\tis\tpreempted\tby\tERISA."
    )


def test_the_terminator_vocabulary_never_binds_on_a_literal_space() -> None:
    """The construction, not just the outcome: a phrase added to the vocabulary
    with a literal space would silently reintroduce the tab blind spot for that
    phrase alone, and every outcome test would keep passing."""
    assert " " not in _QP_END_RE.pattern
    # Representative separated spellings of vocabulary entries still terminate.
    for separated in (
        "PARTIES\tTO\tTHE\tPROCEEDING",
        "RELATED\nCASES",
        "TABLE\tOF\nAUTHORITIES",
        "LIST\tOF\tALL\tPARTIES",
    ):
        assert _QP_END_RE.search(separated), separated


def test_extract_questions_presented_reads_a_body_after_a_tab_run() -> None:
    # The blank-run folio rule fires only where alignment and a folio are ALL
    # that follows the heading on the line: a question opening after the same
    # run of tabs is a question, not a contents entry.
    petition = (
        "QUESTION\tPRESENTED\t\t\t\t"
        "Whether a reviewing court may affirm on a ground the agency never reached.\n"
        "PARTIES\tTO\tTHE\tPROCEEDING\tPetitioner is Acme Corp."
    )
    assert extract_questions_presented(petition) == (
        "Whether a reviewing court may affirm on a ground the agency never reached."
    )


def test_extract_questions_presented_skips_a_tab_aligned_toc_entry() -> None:
    # A table of contents aligns its folios with tab runs as readily as with
    # blanks, and the blank-run rule reads either: the entry stays a contents
    # capture — including where the following entries are outside the
    # end-heading vocabulary, so the floor cannot help — and the real QP page
    # later in the petition is the answer.
    petition = (
        "TABLE\tOF\tCONTENTS\n"
        "QUESTIONS\tPRESENTED\t\t\t\ti\n"
        "STATEMENT\tOF\tJURISDICTION\t\t\t4\n"
        "SUMMARY\tOF\tARGUMENT\t\t\t9\n"
        "\n"
        "QUESTIONS PRESENTED\n"
        "Whether a reviewing court may affirm on a ground the agency never reached.\n"
        "PARTIES TO THE PROCEEDING Petitioner is Acme Corp."
    )
    assert extract_questions_presented(petition) == (
        "Whether a reviewing court may affirm on a ground the agency never reached."
    )


def test_extract_questions_presented_ends_at_a_double_spaced_heading() -> None:
    # A justified caps heading extracts with the blanks the typesetting left
    # between its words; the parties list must not ride along on the question
    # because of them.
    petition = (
        "QUESTIONS PRESENTED\n"
        "Whether a reviewing court may affirm on a ground the agency never reached.\n"
        "PARTIES  TO  THE  PROCEEDING\n"
        "Petitioners were the defendants-appellants below."
    )
    assert extract_questions_presented(petition) == (
        "Whether a reviewing court may affirm on a ground the agency never reached."
    )


def test_extract_questions_presented_ends_at_a_heading_wrapped_mid_phrase() -> None:
    # The extraction puts a line break where the printed heading wrapped, in the
    # middle of the phrase. A caps heading is a heading wherever its words fall.
    petition = (
        "QUESTIONS PRESENTED\n"
        "Whether a reviewing court may affirm on a ground the agency never reached.\n"
        "RELATED\nCASES\n"
        "State v. Moehle, No. 2021-CF-4832 (Fla. 1st Cir. Ct.). Judgment entered 2021."
    )
    assert extract_questions_presented(petition) == (
        "Whether a reviewing court may affirm on a ground the agency never reached."
    )


def test_extract_questions_presented_keeps_a_quotation_that_elides() -> None:
    # A legal quotation elides with a four-dot ellipsis, which is dots in a run:
    # the leader-dot rule must be long enough that a question quoting a statute
    # is not read as a contents page.
    petition = (
        "QUESTIONS PRESENTED\n"
        'Whether 18 U.S.C. 924(c), which reaches "any person who . . . uses a firearm '
        '. . . ." during a crime of violence, requires proof that the defendant knew '
        "the weapon was operable.\n"
        "PARTIES TO THE PROCEEDING Petitioner is Acme Corp."
    )
    section = extract_questions_presented(petition)
    assert section is not None
    assert section.startswith("Whether 18 U.S.C. 924(c)")
    assert section.endswith("the weapon was operable.")


def test_extract_questions_presented_floors_a_fragment() -> None:
    # A capture under the length floor is a front-matter crumb, not a question:
    # the degraded empty extraction, never text that reads as the QP.
    fragment = "QUESTIONS PRESENTED\ni\nPARTIES TO THE PROCEEDING Petitioner is Acme Corp."
    assert extract_questions_presented(fragment) == ""
    # Absent heading and degraded capture stay distinguishable.
    assert extract_questions_presented("no heading here") is None


# --- fetch orchestration ----------------------------------------------------------


def _doc_client(served: dict[str, bytes]) -> SupremeCourtClient:
    def handler(request: httpx.Request) -> httpx.Response:
        key = str(request.url)
        if key in served:
            return httpx.Response(200, content=served[key])
        return httpx.Response(404)

    inner = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    return SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None)


def test_fetch_case_documents_fetches_extracts_and_derives_qp() -> None:
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf(
            "QUESTION PRESENTED Whether the agency exceeded its statutory authority. "
            "PARTIES TO THE PROCEEDING Acme."
        ),
        "https://www.supremecourt.gov/bio.pdf": _pdf("The petition should be denied because Y."),
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _PAYLOAD,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    by_kind = {d.kind: d for d in documents}
    assert set(by_kind) == {KIND_PETITION, KIND_BRIEF_IN_OPPOSITION, KIND_QUESTIONS_PRESENTED}
    assert "Whether the agency exceeded" in by_kind[KIND_PETITION].text
    assert by_kind[KIND_QUESTIONS_PRESENTED].text == (
        "Whether the agency exceeded its statutory authority."
    )
    assert by_kind[KIND_QUESTIONS_PRESENTED].pages == 0  # derived, not fetched
    assert "denied because Y" in by_kind[KIND_BRIEF_IN_OPPOSITION].text


def test_fetch_case_documents_skips_stored_urls_and_missing() -> None:
    served = {"https://www.supremecourt.gov/bio.pdf": _pdf("BIO text.")}
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _PAYLOAD,
            # Petition already stored at the same URL -> not re-fetched (and no
            # QP re-derivation); the BIO is new.
            stored_urls={KIND_PETITION: "https://www.supremecourt.gov/petition.pdf"},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert [d.kind for d in documents] == [KIND_BRIEF_IN_OPPOSITION]


def _failing_doc_client(*, unserved: set[str], raising: set[str]) -> SupremeCourtClient:
    """A client whose documents 404 or fail transport, per URL.

    The two silent-loss branches of the fetch path, produced apart: an unserved
    URL is the rolling-window miss (``get_document`` returns ``None``), a
    raising one a transport failure the client's own retry does not clear.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        key = str(request.url)
        if key in raising:
            raise httpx.ConnectError("upstream unreachable", request=request)
        if key in unserved:
            return httpx.Response(404)
        return httpx.Response(200, content=_pdf("Served."))

    inner = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    return SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None)


def test_a_lost_lead_opposition_leaves_one_header_where_two_were_selected(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The partial loss the all-failed case above does not reach: some selected
    # briefs fetch and some do not, so a row is written that is short of the
    # opposition the docket lists. Three things about it.
    #
    # It is counted twice over, and the two readings are different: the lost
    # brief is one `unavailable` document, and the case is one `bio-partial` —
    # the outcome reason, which is what a reader of a window summary wants, the
    # way `bio-empty` is for the all-failed case. The per-document count alone
    # cannot say a row was stored anyway.
    #
    # The stored row does carry one trace, and it is the only one: `single` is
    # read off the SELECTED refs before the fetch loop, so a 2-selected /
    # 1-fetched row keeps its per-brief header while a genuine lone opposition
    # is stored raw. Exactly one `=== ` block therefore means "more than one
    # brief was selected and one of them was lost" — the invariant pinned here,
    # because computing `single` off `fetched_refs` instead would erase it.
    #
    # The idempotency key records the set actually fetched, so the short key
    # differs from the selected set and the next fetch for this case re-tries
    # the missing brief — for as long as some lane still fetches for the case.
    entries = _SAME_DAY_BIO_ENTRIES
    lead_url = entries[0][2]
    reset_document_fetch_losses()
    client = _failing_doc_client(unserved={lead_url}, raising=set())
    with client, caplog.at_level(logging.WARNING, logger="fedcourtsai.pipeline.documents"):
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _same_day_bio_payload(entries),
            stored_urls={},
            char_cap=150_000,
            today=date(2026, 7, 10),
        )
    bio = next(d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio.url == entries[1][2]  # the short key, so the next fetch re-tries
    assert bio.truncated is False  # not a cap cut, and nothing else says so
    assert bio.text.startswith("=== ")
    assert bio.text.count("=== ") == 1  # the one trace a partial row carries
    assert entries[0][1] not in bio.text  # the lead respondent is not named
    assert entries[1][1] in bio.text
    losses = document_fetch_losses()
    assert losses.unavailable == 1
    assert losses.bio_partial == 1  # the outcome: a row stored, short of the docket
    assert losses.bio_empty == 0  # not empty — the two name opposite sides of one test
    assert losses.records == 2
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert lead_url in logged
    # The shortfall, in the run log, sized: without the two counts the line says
    # only that something was lost on this case.
    assert "bio-partial" in logged
    assert "2 selected brief(s), 1 fetched" in logged
    assert logged.count("scotus/9025000100") == 2  # the document and the case
    reset_document_fetch_losses()


def test_a_lone_opposition_is_stored_without_a_header() -> None:
    # The other half of the invariant above: one selected brief is stored raw,
    # so no `=== ` block means one brief was ever selected. Without this the
    # header test pins nothing — a row with one header would be ambiguous.
    #
    # And nothing is lost, so nothing is counted: a case with one respondent is
    # not a case that lost a brief, and `bio-partial` must not read it as one.
    entries = _SAME_DAY_BIO_ENTRIES[:1]
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf("QUESTION PRESENTED Whether X."),
        "https://www.supremecourt.gov/appendix.pdf": _pdf("APPENDIX Opinion below."),
        entries[0][2]: _pdf("Only respondent says deny."),
    }
    reset_document_fetch_losses()
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _same_day_bio_payload(entries),
            stored_urls={},
            char_cap=150_000,
            today=date(2026, 7, 10),
        )
    bio = next(d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio.text == "Only respondent says deny."
    assert "=== " not in bio.text
    assert document_fetch_losses().records == 0
    reset_document_fetch_losses()


def test_a_fully_fetched_opposition_pair_records_no_partial_loss() -> None:
    # The upper bound on the reason: every selected brief fetched, so the stored
    # row IS the docket's opposition and nothing was lost. A `bio-partial` fired
    # on the ordinary multi-respondent case would make the count an alarm that
    # is always on, which is the same as no alarm.
    entries = _SAME_DAY_BIO_ENTRIES
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf("QUESTION PRESENTED Whether X."),
        "https://www.supremecourt.gov/appendix.pdf": _pdf("APPENDIX Opinion below."),
        **{url: _pdf(f"Brief {index} says deny.") for index, (_d, _t, url) in enumerate(entries)},
    }
    reset_document_fetch_losses()
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            _same_day_bio_payload(entries),
            stored_urls={},
            char_cap=150_000,
            today=date(2026, 7, 10),
        )
    bio = next(d for d in documents if d.kind == KIND_BRIEF_IN_OPPOSITION)
    assert bio.text.count("=== ") == 2  # both briefs, each under its own header
    losses = document_fetch_losses()
    assert losses.bio_partial == 0
    assert losses.records == 0
    reset_document_fetch_losses()


def test_fetch_losses_render_one_reason_set_for_every_lane() -> None:
    # The reasons are rendered once, on the record itself, because two lanes
    # report them — the document back-fill's ledger and the live window's loss
    # block — and a reason listed by one and not the other is a loss that is
    # durable in one lane and silent in the other. Keys are the reason strings
    # the fetch path records under, so the rendering cannot drift from them.
    losses = DocumentFetchLosses(unavailable=2, bio_partial=1)
    assert losses.by_reason == {
        "http-error": 0,
        "unavailable": 2,
        "off-host": 0,
        "bio-empty": 0,
        "bio-partial": 1,
        "not-selected": 0,
    }
    # Zero-filled and always present: an unlisted reason reads as an omitted one.
    assert set(DocumentFetchLosses().by_reason) == set(losses.by_reason)
    # And the drift the rendering forbids, pinned rather than described: a field
    # added to the record but forgotten in `by_reason` — or in `records` — is the
    # one way a reason can reach one surface and not the other. Distinct powers
    # of two, so the sum identifies WHICH field went missing, not merely that one
    # did. The literal dict above is the naming; this is the coverage.
    every = {
        field.name: 1 << index
        for index, field in enumerate(dataclasses.fields(DocumentFetchLosses))
    }
    full = DocumentFetchLosses(**every)
    assert len(full.by_reason) == len(every)
    assert sum(full.by_reason.values()) == sum(every.values()) == full.records
    # The gloss the step-summary block renders covers every reason, so no row on
    # the durable surface loses its "What it means" cell to a rename.
    assert set(cli_module._FETCH_LOSS_GLOSS) == set(full.by_reason)


def test_live_poll_reports_the_window_s_fetch_losses(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # The lane where these losses are incurred has to report them: the live
    # poller runs the ordinary provisioning fetch, and the record the fetch
    # itself leaves — a process counter and one warning — dies with the runner,
    # so a window that does not print the counts is a window whose losses leave
    # nothing.
    #
    # Driven through the real fetch path rather than by seeding the counter: what
    # is being pinned is that a partial opposition incurred inside the poll
    # reaches the window's durable surface, and a seeded count would pass over a
    # recorder that never fired.
    entries = _SAME_DAY_BIO_ENTRIES
    lead_url = entries[0][2]

    def _fake_poll(*args: object, **kwargs: object) -> tuple[PullQueues, LiveDiscovery]:
        with _failing_doc_client(unserved={lead_url}, raising=set()) as client:
            fetch_case_documents(
                client,
                "scotus/9025000100",
                _same_day_bio_payload(entries),
                stored_urls={},
                char_cap=150_000,
                today=date(2026, 7, 10),
            )
        return PullQueues(), LiveDiscovery()

    summary = tmp_path / "step-summary.md"
    summary.write_text("")
    monkeypatch.setattr(cli_module, "live_poll_all", _fake_poll)
    monkeypatch.setattr(cli_module, "evaluate_backlog", lambda *a, **k: None)
    monkeypatch.setattr(cli_module, "_refresh_term_calendar", lambda *a, **k: None)
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    result = runner.invoke(
        app,
        [
            "live-poll",
            *("--out", str(tmp_path / "p.json")),
            *("--evaluate-out", str(tmp_path / "e.json")),
            *("--unrecorded-out", str(tmp_path / "u.json")),
        ],
    )
    assert result.exit_code == 0, result.output
    # Every reason, zero-filled, so an unlisted one is never an omitted one.
    for reason in ("http-error", "unavailable", "off-host", "bio-empty", "not-selected"):
        assert reason in result.output
    assert "bio-partial: 1" in result.output
    # And the durable half: the step summary outlives the run log.
    rolled = summary.read_text()
    assert "document fetch losses" in rolled
    assert "| `bio-partial` | 1 |" in rolled
    assert "| `unavailable` | 1 |" in rolled
    assert "| `bio-empty` | 0 |" in rolled


def test_live_poll_reports_a_clean_window_without_touching_the_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # A window that lost nothing still says so on stdout — silence would be the
    # same reading as a lane that never reported — but it writes no summary
    # block, so the surface a maintainer scans carries losses and nothing else.
    def _fake_poll(*args: object, **kwargs: object) -> tuple[PullQueues, LiveDiscovery]:
        return PullQueues(), LiveDiscovery()

    summary = tmp_path / "step-summary.md"
    summary.write_text("")
    monkeypatch.setattr(cli_module, "live_poll_all", _fake_poll)
    monkeypatch.setattr(cli_module, "evaluate_backlog", lambda *a, **k: None)
    monkeypatch.setattr(cli_module, "_refresh_term_calendar", lambda *a, **k: None)
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    result = runner.invoke(
        app,
        [
            "live-poll",
            *("--out", str(tmp_path / "p.json")),
            *("--evaluate-out", str(tmp_path / "e.json")),
            *("--unrecorded-out", str(tmp_path / "u.json")),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Document fetch losses (0 record(s))" in result.output
    assert summary.read_text() == ""


def test_fetch_case_documents_records_every_dropped_document(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The provisioning gap has to be diagnosable rather than silent: each skip
    # is counted by reason and warned into the run log, so a case that reaches
    # prediction with no petition carries the route it took instead of only the
    # fact that it has none.
    payload = {
        "ProceedingsandOrder": [
            _PAYLOAD["ProceedingsandOrder"][0],  # petition
            {
                "Date": "Jun 01 2026",
                "Text": "Brief of respondents Bette Eakin, et al. in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/lead.pdf",
                    }
                ],
            },
            {
                "Date": "Jun 02 2026",
                "Text": "Brief of respondent Northampton County in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/second.pdf",
                    }
                ],
            },
        ]
    }
    reset_document_fetch_losses()
    client = _failing_doc_client(
        unserved={
            "https://www.supremecourt.gov/petition.pdf",
            "https://www.supremecourt.gov/appendix.pdf",
            "https://www.supremecourt.gov/second.pdf",
        },
        raising={"https://www.supremecourt.gov/lead.pdf"},
    )
    with client, caplog.at_level(logging.WARNING, logger="fedcourtsai.pipeline.documents"):
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert documents == []  # unchanged: recording is not a control-flow change
    losses = document_fetch_losses()
    assert losses.unavailable == 3  # the petition, its appendix and the second brief
    assert losses.http_error == 1  # the lead brief's transport failure
    # A case count, not a third per-brief one: every selected brief failed, so
    # the docket lists an opposition the corpus will not hold.
    assert losses.bio_empty == 1
    assert losses.records == 5
    # And the run log carries it, which is the half that survives an ephemeral
    # runner — nothing there reads a counter.
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "https://www.supremecourt.gov/petition.pdf" in logged
    assert "unavailable" in logged and "http-error" in logged
    assert "2 selected brief(s), none fetched" in logged
    assert logged.count("scotus/9025000100") == 5

    # The counter is a record of one pass, not a running total across them.
    reset_document_fetch_losses()
    assert document_fetch_losses().records == 0


def test_fetch_case_documents_records_an_off_host_redirect(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A link that resolves off supremecourt.gov is its own loss, not a transport
    # failure: the client refuses the hop unfollowed, so no document is stored
    # and the ledger says why — a document whose bytes would have come from a
    # host the channel is not scoped to, which reads differently from an
    # upstream that failed to serve and is not repaired by re-attempting it.
    court_url = "https://www.supremecourt.gov/DocketPDF/25/25-100/petition.pdf"
    off_host = "https://evil.example/petition.pdf"
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "May 01 2026",
                "Text": "Petition for a writ of certiorari filed.",
                "Links": [{"Description": "Petition", "DocumentUrl": court_url}],
            }
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == court_url  # the off-host URL is never fetched
        return httpx.Response(302, headers={"Location": off_host})

    inner = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    reset_document_fetch_losses()
    client = SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None)
    with client, caplog.at_level(logging.WARNING, logger="fedcourtsai.pipeline.documents"):
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert documents == []
    losses = document_fetch_losses()
    assert losses.off_host == 1
    assert losses.http_error == 0  # counted apart, though the refusal is one
    assert losses.records == 1
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "off-host" in logged
    assert off_host in logged  # where the hop pointed, which is the diagnosis
    reset_document_fetch_losses()


def test_fetch_case_documents_records_a_link_that_is_not_on_the_court_host(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The same loss by the other route: `DocumentUrl` is upstream text and can
    # name any host, so a link that was never the Court's is refused before the
    # request rather than fetched and filed. Nothing reaches the transport.
    off_host = "https://evil.example/petition.pdf"
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "May 01 2026",
                "Text": "Petition for a writ of certiorari filed.",
                "Links": [{"Description": "Petition", "DocumentUrl": off_host}],
            }
        ]
    }
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        return httpx.Response(200, content=_pdf("Not the Court's petition."))

    inner = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    reset_document_fetch_losses()
    client = SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None)
    with client, caplog.at_level(logging.WARNING, logger="fedcourtsai.pipeline.documents"):
        documents = fetch_case_documents(
            client,
            "scotus/9025000100",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert documents == []
    assert requested == []
    losses = document_fetch_losses()
    assert losses.off_host == 1
    assert losses.records == 1
    assert off_host in "\n".join(record.getMessage() for record in caplog.records)
    reset_document_fetch_losses()


def test_fetch_case_documents_keeps_one_loss_to_one_log_line(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A `DocumentUrl` has passed no parser by the time it is logged, and the
    # runner reads a log line as a command. One record stays one line, whatever
    # upstream put in the string.
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "May 01 2026",
                "Text": "Petition for a writ of certiorari filed.",
                "Links": [
                    {
                        "Description": "Petition",
                        "DocumentUrl": "https://evil.example/a.pdf\n::add-mask::secret",
                    }
                ],
            }
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover - never called
        raise AssertionError("the refused URL must not be requested")

    inner = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    reset_document_fetch_losses()
    client = SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None)
    with client, caplog.at_level(logging.WARNING, logger="fedcourtsai.pipeline.documents"):
        assert (
            fetch_case_documents(
                client,
                "scotus/9025000100",
                payload,
                stored_urls={},
                char_cap=10_000,
                today=date(2026, 7, 10),
            )
            == []
        )
    assert document_fetch_losses().off_host == 1
    assert [record.getMessage() for record in caplog.records if "\n" in record.getMessage()] == []
    reset_document_fetch_losses()


def test_fetch_case_documents_records_nothing_on_a_clean_fetch() -> None:
    # The counter must stay a signal: a pass that lost nothing records nothing,
    # including the idempotency skips, which are not losses.
    reset_document_fetch_losses()
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf(
            "QUESTION PRESENTED Whether X. PARTIES TO THE Acme."
        ),
        "https://www.supremecourt.gov/bio.pdf": _pdf("The petition should be denied."),
        "https://www.supremecourt.gov/appendix.pdf": _pdf("APPENDIX Opinion below."),
    }
    with _doc_client(served) as client:
        fetch_case_documents(
            client,
            "scotus/9025000100",
            _PAYLOAD,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert document_fetch_losses().records == 0


def test_fetch_case_documents_records_a_docket_that_selected_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The pre-selection loss: the four fetch reasons are raised inside the
    # loops over `select_documents`' output, so a docket the pass was asked
    # about and selected nothing on leaves no trace among them — which would
    # leave a case that reaches prediction with no document indistinguishable
    # from one that was never provisioned.
    reset_document_fetch_losses()
    payload = {
        "ProceedingsandOrder": [
            {"Date": "Jun 01 2026", "Text": "DISTRIBUTED for Conference of 9/29/2026."}
        ]
    }
    with (
        _doc_client({}) as client,
        caplog.at_level(logging.WARNING, logger="fedcourtsai.pipeline.documents"),
    ):
        documents = fetch_case_documents(
            client,
            "scotus/9026000014",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert documents == []
    losses = document_fetch_losses()
    assert losses.not_selected == 1
    # Disjoint from the post-selection reasons by construction: nothing was
    # selected, so nothing could fail.
    assert (losses.http_error, losses.unavailable, losses.bio_empty) == (0, 0, 0)
    assert losses.records == 1
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "not-selected" in logged and "scotus/9026000014" in logged


def test_fetch_case_documents_records_a_rule_34_6_paper_filing_once() -> None:
    # The Court's Rule 34.6 dockets carry the opening entry the pattern matches
    # with no links at all, because no PDF is published. The entry produces no
    # ref, so the case records the one pre-selection loss and no per-document
    # one — the floor must not be double-counted as a fetch failure too.
    reset_document_fetch_losses()
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "Jun 01 2026",
                "Text": "Petition for a writ of certiorari filed.",
                "Links": [],
            },
            {
                "Date": "Jun 01 2026",
                "Text": "Pursuant to Rule 34.6 and Paragraph 9 of the Guidelines for the "
                + "Submission of Documents to the Supreme Court's Electronic Filing System, "
                + "filings in this case are not posted.",
                "Links": [],
            },
        ]
    }
    assert select_documents(payload) == []
    with _doc_client({}) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9026000030",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert documents == []
    losses = document_fetch_losses()
    assert losses.not_selected == 1
    assert losses.records == 1  # one record for the case, not one per empty entry


def test_fetch_case_documents_derives_no_questions_from_an_application() -> None:
    # The questions-presented section is a petition convention; an application
    # for interim relief fronts no such heading, and a row derived from one
    # would enter the labeling extract as a question this case presents. So the
    # derivation stays keyed on the petition even where the application's text
    # happens to spell the heading.
    reset_document_fetch_losses()
    payload = _opening_payload(_APPLICATION_ENTRY, _APPLICATION_LINK)
    served = {
        "https://www.supremecourt.gov/application.pdf": _pdf(
            "QUESTION PRESENTED Whether the mandate should be stayed. "
            "PARTIES TO THE PROCEEDING Acme Corp."
        )
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/9526000203",
            payload,
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    assert [d.kind for d in documents] == [KIND_APPLICATION]
    assert "mandate should be stayed" in documents[0].text
    assert document_fetch_losses().records == 0


# --- corpus storage + cell provisioning --------------------------------------------


def test_documents_roundtrip_latest_wins(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    first = corpus.CaseDocument(
        case_id="scotus/1",
        kind=KIND_BRIEF_IN_OPPOSITION,
        url="https://www.supremecourt.gov/bio.pdf",
        fetched_at=date(2026, 7, 9),
        text="old",
    )
    replacement = first.model_copy(
        update={"url": "https://www.supremecourt.gov/bio2.pdf", "text": "new"}
    )
    with corpus.connect(db) as conn:
        corpus.upsert_documents(conn, [first])
        corpus.upsert_documents(conn, [replacement])
        stored = corpus.documents_for_case(conn, "scotus/1")
        assert corpus.documents_for_case(conn, "scotus/2") == []
    assert len(stored) == 1
    assert stored[0].text == "new" and stored[0].url == "https://www.supremecourt.gov/bio2.pdf"


def test_the_document_existence_probe_agrees_with_the_full_read(tmp_path: Path) -> None:
    """`has_documents_for_case` answers the same question `documents_for_case`
    answers by truth of an empty list, without materializing the text. Pinned as
    agreement rather than in isolation, because a probe that drifted from the read
    would silently change what the predict backlog treats as provisioned."""
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        assert corpus.has_documents_for_case(conn, "scotus/1") is False
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/1",
                    kind=KIND_BRIEF_IN_OPPOSITION,
                    url="https://www.supremecourt.gov/bio.pdf",
                    fetched_at=date(2026, 7, 9),
                    text="stored",
                )
            ],
        )
        for case_id in ("scotus/1", "scotus/2"):
            assert corpus.has_documents_for_case(conn, case_id) == bool(
                corpus.documents_for_case(conn, case_id)
            )
        assert corpus.has_documents_for_case(conn, "scotus/1") is True


def test_the_document_existence_probe_reads_a_documentless_blob_as_empty(tmp_path: Path) -> None:
    """A remote blob packed before the documents table existed reads as "no
    documents" rather than failing — the same degradation `documents_for_case`
    gives, which a ranged cell depends on."""
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        conn.execute("DROP TABLE documents")
        conn.commit()
        assert corpus.has_documents_for_case(conn, "scotus/1") is False
        assert corpus.documents_for_case(conn, "scotus/1") == []


def test_provision_snapshot_materializes_documents(fixture_corpus: FixtureCorpus) -> None:
    db = corpus.corpus_db_path(fixture_corpus.corpus_root)
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind=KIND_QUESTIONS_PRESENTED,
                    url="https://www.supremecourt.gov/petition.pdf",
                    fetched_at=date(2026, 7, 10),
                    text="Whether X.",
                )
            ],
        )
    result = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])
    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert paths.document(KIND_QUESTIONS_PRESENTED).read_text() == "Whether X.\n"
    manifest = json.loads(paths.documents_manifest.read_text())
    assert manifest[0]["kind"] == KIND_QUESTIONS_PRESENTED
    assert "text" not in manifest[0]  # metadata only; the text lives in its own file
    assert manifest[0]["empty_text"] is False  # real extracted text is present


def test_provision_snapshot_flags_a_blank_extraction(fixture_corpus: FixtureCorpus) -> None:
    # A scanned filing with no text layer extracts to whitespace: pages/truncated
    # alone would read as usable, so the manifest must carry empty_text=true so the
    # cell tells "document present but unextractable" apart from "document absent".
    db = corpus.corpus_db_path(fixture_corpus.corpus_root)
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind=KIND_PETITION,
                    url="https://www.supremecourt.gov/scanned.pdf",
                    fetched_at=date(2026, 7, 10),
                    pages=10,
                    text="   \n  \n",  # scanned, no text layer -> whitespace only
                )
            ],
        )
    result = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])
    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    entry = next(
        e for e in json.loads(paths.documents_manifest.read_text()) if e["kind"] == KIND_PETITION
    )
    assert entry["empty_text"] is True and entry["pages"] == 10


def test_provision_snapshot_carries_the_ocr_derivation_marker(
    fixture_corpus: FixtureCorpus,
) -> None:
    # Text a recovery pass read off the page images is a lossy derivation of the
    # filing, not the filed words; a manifest that dropped the marker would
    # present it to the cell as a clean extraction.
    db = corpus.corpus_db_path(fixture_corpus.corpus_root)
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind=KIND_PETITION,
                    url="https://www.supremecourt.gov/scanned.pdf",
                    fetched_at=date(2026, 7, 10),
                    pages=10,
                    ocr_derived=True,
                    text="QUESTIONS PRESENTED\nWhether the scan was readable.",
                ),
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind=KIND_BRIEF_IN_OPPOSITION,
                    url="https://www.supremecourt.gov/bio.pdf",
                    fetched_at=date(2026, 7, 10),
                    pages=8,
                    text="The petition should be denied.",
                ),
            ],
        )
    result = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])
    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    manifest = json.loads(paths.documents_manifest.read_text())
    marked = {entry["kind"]: entry["ocr_derived"] for entry in manifest}
    assert marked[KIND_PETITION] is True
    # Per document, not per cell: the untouched brief still reads as extracted.
    assert marked[KIND_BRIEF_IN_OPPOSITION] is False


def test_redact_snapshot_strips_qplink() -> None:
    # The /qp/ page is generated at grant time; the key's presence leaks the outcome.
    assert "QPLink" not in redact_snapshot({"QPLink": "../qp/x.pdf", "CaseNumber": "25-1 "})


def test_select_documents_real_bio_caption_and_amicus_excluded() -> None:
    # The real entry names every respondent (62 chars between "Brief" and
    # "in opposition" on Loper Bright); an amicus "in opposition" never selects.
    payload = {
        "ProceedingsandOrder": [
            {
                "Date": "Jan 20 2023",
                "Text": "Brief amici curiae of States in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/amicus.pdf",
                    }
                ],
            },
            {
                "Date": "Feb 15 2023",
                "Text": "Brief of respondents Gina Raimondo, Secretary of Commerce, "
                "et al. in opposition filed.",
                "Links": [
                    {
                        "Description": "Main Document",
                        "DocumentUrl": "https://www.supremecourt.gov/bio.pdf",
                    },
                    {
                        "Description": "Certificate of Word Count",
                        "DocumentUrl": "https://www.supremecourt.gov/cert.pdf",
                    },
                ],
            },
        ]
    }
    refs = select_documents(payload)
    assert [(r.kind, r.url) for r in refs] == [
        (KIND_BRIEF_IN_OPPOSITION, "https://www.supremecourt.gov/bio.pdf")
    ]


# --- backfill: re-deriving stored questions presented --------------------------------

_HONEST_QP = "Whether a reviewing court may affirm on a ground the agency never reached."
# What a pre-guard extraction stored: the petition's own contents entry.
_STALE_TOC_QP = (
    "QUESTIONS PRESENTED ............................................. i\n"
    "TABLE OF AUTHORITIES .......................................... iii"
)
_HONEST_PETITION = (
    "QUESTIONS PRESENTED ............................................. i\n"
    "QUESTIONS PRESENTED\n" + _HONEST_QP + "\nPARTIES TO THE PROCEEDING Acme Corp."
)


def _petition_document(case_id: str, text: str, *, pages: int = 40) -> corpus.CaseDocument:
    return corpus.CaseDocument(
        case_id=case_id,
        kind=KIND_PETITION,
        url=f"https://www.supremecourt.gov/{case_id.rsplit('/', 1)[-1]}.pdf",
        entry_date="Jun 01 2026",
        fetched_at=date(2026, 6, 2),
        pages=pages,
        text=text,
    )


def _bio_document(case_id: str, text: str) -> corpus.CaseDocument:
    return corpus.CaseDocument(
        case_id=case_id,
        kind=KIND_BRIEF_IN_OPPOSITION,
        url=f"https://www.supremecourt.gov/{case_id.rsplit('/', 1)[-1]}-bio.pdf",
        entry_date="Jul 01 2026",
        fetched_at=date(2026, 7, 2),
        pages=20,
        text=text,
    )


def _application_document(case_id: str, text: str) -> corpus.CaseDocument:
    return corpus.CaseDocument(
        case_id=case_id,
        kind=KIND_APPLICATION,
        url=f"https://www.supremecourt.gov/{case_id.rsplit('/', 1)[-1]}-application.pdf",
        entry_date="Jun 01 2026",
        fetched_at=date(2026, 6, 2),
        pages=45,
        text=text,
    )


def _stored_qp(case_id: str, text: str) -> corpus.CaseDocument:
    return corpus.CaseDocument(
        case_id=case_id,
        kind=KIND_QUESTIONS_PRESENTED,
        url=f"https://www.supremecourt.gov/{case_id.rsplit('/', 1)[-1]}.pdf",
        entry_date="Jun 01 2026",
        fetched_at=date(2026, 6, 2),
        text=text,
    )


def _seed_qp_backfill_corpus(corpus_root: Path) -> Path:
    """Four petitions covering every class the backfill separates.

    - scotus/1: a stale dot-leader TOC capture stored over a derivable QP.
    - scotus/2: the same petition, stored honestly -> unchanged.
    - scotus/3: a body truncated at the prose phrase "the opinion below".
    - scotus/4: petition text but no stored QP row at all -> derived anew.
    """
    db = corpus.corpus_db_path(corpus_root)
    prose = (
        "QUESTIONS PRESENTED\n"
        "I. In the opinion below, the court of appeals held that the statute reaches "
        "conduct wholly outside the United States.\n"
        "OPINIONS BELOW\nThe opinion is reported at 1 F.4th 1."
    )
    truncated = "I. In the"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                # `last_live_polled` puts the row in the live slice — the channel
                # that stores documents, and the backfill's population.
                corpus.CorpusRow(
                    case_id=f"scotus/{n}",
                    court="scotus",
                    docket_number=f"25-{n}",
                    last_live_polled=date(2026, 6, 2),
                )
                for n in (1, 2, 3, 4)
            ],
        )
        corpus.upsert_documents(
            conn,
            [
                _petition_document("scotus/1", _HONEST_PETITION),
                _stored_qp("scotus/1", _STALE_TOC_QP),
                _petition_document("scotus/2", _HONEST_PETITION),
                _stored_qp("scotus/2", _HONEST_QP),
                _petition_document("scotus/3", prose),
                _stored_qp("scotus/3", truncated),
                _petition_document("scotus/4", _HONEST_PETITION),
            ],
        )
    return db


def _stored_qp_text(db: Path, case_id: str) -> str | None:
    with corpus.connect(db) as conn:
        found = {d.kind: d for d in corpus.documents_for_case(conn, case_id)}
    document = found.get(KIND_QUESTIONS_PRESENTED)
    return None if document is None else document.text


def test_backfill_questions_presented_classifies_every_change(tmp_path: Path) -> None:
    db = _seed_qp_backfill_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        result = backfill_questions_presented(conn, apply=False)
    assert result.petitions == 4
    assert result.unchanged == 1  # scotus/2, already what the extractor derives
    assert result.updated == 3
    assert result.changes == {
        "scotus/1": "stale-toc-fragment",
        "scotus/3": "prose-terminator-fragment",
        "scotus/4": "derived-anew",
    }
    assert result.reasons == {
        "derived-anew": 1,
        "prose-terminator-fragment": 1,
        "stale-toc-fragment": 1,
    }
    # A dry run writes nothing at all.
    assert _stored_qp_text(db, "scotus/1") == _STALE_TOC_QP
    assert _stored_qp_text(db, "scotus/4") is None


class _DictReadSource:
    """A payload read source over a dict — just enough of the Protocol to
    serve document reads, the one method the backfill exercises. Records the
    thread each read ran on, so a test can pin the fetch schedule (the serial
    warm-up read, then the pool) and that no case is fetched twice."""

    def __init__(self, documents: dict[str, list[corpus.CaseDocument]]) -> None:
        self._documents = documents
        self.read_threads: dict[str, list[int]] = {}
        self._lock = threading.Lock()

    def latest_snapshot(self, case_id: str) -> tuple[date, dict[str, object]] | None:
        return None

    def snapshot_at(self, case_id: str, *, before: date) -> tuple[date, dict[str, object]] | None:
        return None

    def latest_live_snapshot(self, case_id: str) -> tuple[date, dict[str, object]] | None:
        return None

    def documents_for_case(self, case_id: str) -> list[corpus.CaseDocument]:
        with self._lock:
            self.read_threads.setdefault(case_id, []).append(threading.get_ident())
        return self._documents.get(case_id, [])

    def has_documents(self, case_id: str) -> bool:
        return bool(self._documents.get(case_id))

    def document_urls(self, case_id: str) -> dict[str, str]:
        return {d.kind: d.url for d in self._documents.get(case_id, [])}

    def truncated_document_bytes(self, case_id: str) -> dict[str, int]:
        return {
            d.kind: len(d.text.encode()) for d in self._documents.get(case_id, []) if d.truncated
        }

    def opinion_text(self, case_id: str) -> str | None:
        return None


def test_backfill_marks_a_qp_derived_from_recovered_petition_text(tmp_path: Path) -> None:
    """A QP row cut out of an OCR reading is an OCR reading.

    The follow-on a text recovery owes: the petition carries the derivation
    marker, so the row derived from it must too — on the derived-anew branch (no
    stored QP, the shape a recovered petition leaves, since a QP row is written
    only where the petition had text) and on the re-derive branch alike.
    """
    db = corpus.corpus_db_path(tmp_path / "corpus")
    recovered = [
        _petition_document(f"scotus/{n}", _HONEST_PETITION).model_copy(update={"ocr_derived": True})
        for n in (1, 2)
    ]
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=f"scotus/{n}",
                    court="scotus",
                    docket_number=f"25-{n}",
                    last_live_polled=date(2026, 6, 2),
                )
                for n in (1, 2)
            ],
        )
        # scotus/1 holds no QP row; scotus/2 holds a stale one to re-derive over.
        corpus.upsert_documents(conn, [*recovered, _stored_qp("scotus/2", "a stale capture")])
        result = backfill_questions_presented(conn, apply=True)
    assert result.updated == 2
    with corpus.connect(db) as conn:
        for case_id in ("scotus/1", "scotus/2"):
            derived = {d.kind: d for d in corpus.documents_for_case(conn, case_id)}[
                KIND_QUESTIONS_PRESENTED
            ]
            assert derived.text  # something was derived at all
            assert derived.ocr_derived is True


def test_backfill_reads_the_content_store_concurrently_and_identically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The offloaded branch serves document reads from the registered source —
    the first case on the calling thread (the warm-up that constructs a lazy
    client before the pool exists), the rest on worker threads, one read per
    case — and its result is identical to the serial SQLite pass: same counts,
    same ledger, same ordering. The rows stay in SQLite either way (the
    candidate walk is metadata); only the payload reads move."""
    db = _seed_qp_backfill_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        serial = backfill_questions_presented(conn, apply=False)
        stored = {
            f"scotus/{n}": corpus.documents_for_case(conn, f"scotus/{n}") for n in (1, 2, 3, 4)
        }
    monkeypatch.setenv("FEDCOURTS_CORPUS_SPLIT", "1")
    source = _DictReadSource(stored)
    # Save/restore the registered source around the swap; the read of the
    # private registry is the only way to put back the casestore singleton it
    # registers at import (there is no public getter).
    previous = corpus._READ_SOURCE.get("source")
    corpus.set_payload_read_source(source)
    try:
        assert corpus.payload_reads_offloaded()
        with corpus.connect(db) as conn:
            offloaded = backfill_questions_presented(conn, apply=False)
    finally:
        corpus.set_payload_read_source(previous)
    assert offloaded == serial
    assert offloaded.updated == 3
    # One read per case — the pool never duplicates a fetch.
    assert sorted(source.read_threads) == sorted(stored)
    assert all(len(idents) == 1 for idents in source.read_threads.values())
    # The warm-up read runs on the calling thread; the tail runs off it.
    first_case = next(iter(source.read_threads))
    assert source.read_threads[first_case] == [threading.get_ident()]
    tail_idents = {
        idents[0] for case_id, idents in source.read_threads.items() if case_id != first_case
    }
    assert threading.get_ident() not in tail_idents


def test_labeling_extract_reads_the_content_store_under_the_split(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The split writer leaves the blob's `documents` table empty and the store
    # is the system of record for it, so the labeling extract has to serve its
    # texts through the registered read source. A pass that ran SQL of its own
    # over `documents` would report an empty extract against a split blob —
    # which is the failure this shape exists to prevent, so the test empties the
    # table rather than trusting the source to shadow it.
    db = _seed_qp_backfill_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        stored = {
            f"scotus/{n}": corpus.documents_for_case(conn, f"scotus/{n}") for n in (1, 2, 3, 4)
        }
        with conn:
            conn.execute("DELETE FROM documents")
        assert questions_presented_extract(conn).rows == []

    monkeypatch.setenv("FEDCOURTS_CORPUS_SPLIT", "1")
    source = _DictReadSource(stored)
    previous = corpus._READ_SOURCE.get("source")
    corpus.set_payload_read_source(source)
    try:
        with corpus.connect(db) as conn:
            extract = questions_presented_extract(conn)
    finally:
        corpus.set_payload_read_source(previous)

    # scotus/4 has a petition but no stored questions-presented row, so it is
    # outside the QP-bearing population rather than a skip.
    assert [row.case_id for row in extract.rows] == ["scotus/1", "scotus/2", "scotus/3"]
    assert extract.skipped == 0
    assert extract.rows[1].text == _HONEST_QP
    # One read per scoped case, the store's own — never the emptied blob.
    assert sorted(source.read_threads) == sorted(stored)


def test_backfill_questions_presented_floors_a_stored_fragment(tmp_path: Path) -> None:
    # A stored row the current extractor would no longer produce, and cannot
    # replace either: the rewrite is the honest empty text, not the fragment.
    db = corpus.corpus_db_path(tmp_path / "corpus")
    toc_only = "QUESTIONS PRESENTED                                          i\nTABLE OF CONTENTS"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/9", court="scotus", last_live_polled=date(2026, 6, 2)
                )
            ],
        )
        corpus.upsert_documents(
            conn,
            [_petition_document("scotus/9", toc_only), _stored_qp("scotus/9", "i")],
        )
        result = backfill_questions_presented(conn, apply=True)
    assert result.changes == {"scotus/9": "below-floor"}
    assert _stored_qp_text(db, "scotus/9") == ""


def test_backfill_questions_presented_refuses_to_empty_a_full_length_question(
    tmp_path: Path,
) -> None:
    # The stored row is a whole question; this pass derives nothing from the
    # petition text it can see. That is as likely a misjudged extraction as a bad
    # row, so it is reported and left alone — the write a sweep does not make.
    db = corpus.corpus_db_path(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/11", court="scotus", last_live_polled=date(2026, 6, 2)
                )
            ],
        )
        corpus.upsert_documents(
            conn,
            [
                # Petition text with no QP heading at all -> nothing to derive.
                _petition_document("scotus/11", "PARTIES TO THE PROCEEDING Acme Corp."),
                _stored_qp("scotus/11", _HONEST_QP),
            ],
        )
        result = backfill_questions_presented(conn, apply=True)
    assert result.refused == ["scotus/11"]
    assert result.changes == {} and result.updated == 0
    assert _stored_qp_text(db, "scotus/11") == _HONEST_QP


def test_qp_stored_fragment_table() -> None:
    # The helper's whole truth table, so a strip-rule change cannot silently
    # move the refusal boundary: junk-throughout shapes read as fragments
    # (heal), anything question-sized after stripping does not (refuse).
    question = "Whether a claim for wrongful death under state law is preempted by ERISA."
    assert len(question) >= _QP_MIN_CHARS
    fragment_shapes = [
        "." * 42 + "i",  # pure dot leader
        "." * 42 + "i\n" + "." * 50 + "ii",  # a leader block
        "QUESTION PRESENTED\n      i\nTABLE OF AUTHORITIES\n      iii",  # folio on its own line
    ]
    protected_shapes = [
        question + "\nRELATED PROCEEDINGS      ii\n",  # question + trailing TOC residue
        # A single-line question quoting a statute through a long elision:
        # prose around dots, never a leader — the run strips, the line stays.
        'Whether the phrase "any person . . . . . . . . who violates" the statute '
        "reaches an authorized user who misuses access.",
        # No TOC shape at all: trailing padding is not stripping, so the
        # entry condition never fires and the refusal holds.
        question + "\n\n\n",
    ]
    for shape in fragment_shapes:
        assert _qp_stored_is_fragment(shape), shape[:60]
    for shape in protected_shapes:
        assert not _qp_stored_is_fragment(shape), shape[:60]


def test_backfill_heals_a_toc_fragment_however_long_over_the_floor(tmp_path: Path) -> None:
    # A stored dot-leader run clears the character floor by counting the dots
    # — 43 characters of leader and a folio is not a question, and the refusal
    # must not freeze it. The fragment test (not the change classifier — they
    # ask different questions) lifts the refusal, and the heal that empties a
    # full-length value carries its own reason class so the dry-run ledger
    # shows the emptied subset apart.
    long_leader = "." * 42 + "i"
    assert len(long_leader) >= _QP_MIN_CHARS  # over the floor: the refusal's trigger shape
    db = corpus.corpus_db_path(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/12", court="scotus", last_live_polled=date(2026, 6, 2)
                )
            ],
        )
        corpus.upsert_documents(
            conn,
            [
                # No QP heading in the visible text -> the extractor derives
                # nothing; the stored fragment must heal, not survive refused.
                _petition_document("scotus/12", "PARTIES TO THE PROCEEDING Acme Corp."),
                _stored_qp("scotus/12", long_leader),
            ],
        )
        result = backfill_questions_presented(conn, apply=True)
    assert result.refused == []
    assert result.changes == {"scotus/12": "toc-junk-emptied"}
    assert _stored_qp_text(db, "scotus/12") == ""


def test_backfill_keeps_refusing_a_question_with_trailing_toc_residue(tmp_path: Path) -> None:
    # The mixed shape the fragment test must not swallow: a genuine stored
    # question whose old extraction also captured a trailing contents line.
    # Line-wise it classifies as a stale fragment, but stripping the
    # TOC-shaped lines leaves a question-sized text — so the refusal holds
    # and the question survives.
    mixed = (
        "Whether a claim for wrongful death under state law is preempted by "
        "ERISA where the plan is self-funded.\n"
        "RELATED PROCEEDINGS      ii\n"
    )
    db = corpus.corpus_db_path(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/13", court="scotus", last_live_polled=date(2026, 6, 2)
                )
            ],
        )
        corpus.upsert_documents(
            conn,
            [
                _petition_document("scotus/13", "PARTIES TO THE PROCEEDING Acme Corp."),
                _stored_qp("scotus/13", mixed),
            ],
        )
        result = backfill_questions_presented(conn, apply=True)
    assert result.refused == ["scotus/13"]
    assert result.changes == {} and result.updated == 0
    assert _stored_qp_text(db, "scotus/13") == mixed


def test_degraded_extraction_provisions_as_an_empty_text_document(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The seam the tri-state exists for: a petition whose QP heading yields
    # nothing usable stores an empty-text row, and provisioning labels it
    # `empty_text` — "we derived nothing", never a fragment reading as the
    # question.
    served = {
        "https://www.supremecourt.gov/petition.pdf": _pdf(
            "QUESTIONS PRESENTED i TABLE OF CONTENTS Petitioner is Acme Corp."
        )
    }
    with _doc_client(served) as client:
        documents = fetch_case_documents(
            client,
            "scotus/305",
            {"ProceedingsandOrder": [_PAYLOAD["ProceedingsandOrder"][0]]},
            stored_urls={},
            char_cap=10_000,
            today=date(2026, 7, 10),
        )
    by_kind = {d.kind: d for d in documents}
    assert by_kind[KIND_QUESTIONS_PRESENTED].text == ""
    db = corpus.corpus_db_path(fixture_corpus.corpus_root)
    with corpus.connect(db) as conn:
        corpus.upsert_documents(conn, documents)
    result = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])
    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    entry = next(
        e
        for e in json.loads(paths.documents_manifest.read_text())
        if e["kind"] == KIND_QUESTIONS_PRESENTED
    )
    assert entry["empty_text"] is True


def test_backfill_questions_presented_cli_dry_run_then_apply(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = _seed_qp_backfill_corpus(tmp_path / "corpus")
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    dry = runner.invoke(app, ["backfill-questions-presented"])
    assert dry.exit_code == 0, dry.output
    assert "dry-run" in dry.output and "would rewrite 3" in dry.output
    assert "scotus/1: stale-toc-fragment" in dry.output
    stale = _stored_qp_text(db, "scotus/1")
    assert stale is not None and stale.startswith("QUESTIONS PRESENTED ...")

    applied = runner.invoke(app, ["backfill-questions-presented", "--apply"])
    assert applied.exit_code == 0, applied.output
    assert "applied" in applied.output and "rewrote 3" in applied.output
    assert _stored_qp_text(db, "scotus/1") == _HONEST_QP
    assert _stored_qp_text(db, "scotus/2") == _HONEST_QP  # the honest row is untouched
    prose = _stored_qp_text(db, "scotus/3")
    assert prose is not None and prose.startswith("I. In the opinion below,")
    assert _stored_qp_text(db, "scotus/4") == _HONEST_QP

    again = runner.invoke(app, ["backfill-questions-presented"])
    assert again.exit_code == 0, again.output
    assert "would rewrite 0" in again.output  # idempotent


def test_backfill_questions_presented_cli_fails_loud(tmp_path: Path) -> None:
    absent = runner.invoke(
        app,
        ["backfill-questions-presented"],
        env={"FEDCOURTS_CORPUS_ROOT": str(tmp_path / "absent")},
    )
    assert absent.exit_code == 1

    # A corpus holding no petition text at all is the wrong blob, not a converged one.
    empty_root = tmp_path / "empty"
    with corpus.connect(corpus.corpus_db_path(empty_root)):
        pass  # schema only, no rows
    empty = runner.invoke(
        app, ["backfill-questions-presented"], env={"FEDCOURTS_CORPUS_ROOT": str(empty_root)}
    )
    assert empty.exit_code == 1
    assert "wrong blob" in empty.output


def _seed_text_coverage_corpus(corpus_root: Path) -> Path:
    """Eight SCOTUS rows spanning every cut and every caveat the measure reports.

    - scotus/10: paid modern-cert, a scanned filing — the petition and the
      questions-presented row derived from it both read back empty.
    - scotus/11: paid modern-cert, every document carrying text.
    - scotus/12: an IFP serial, so outside the scored segment, with an empty
      brief in opposition — the second fetched kind, counted apart.
    - scotus/13: documents but no `last_live_polled`, so outside the live slice
      the walk frames on — present precisely to prove it is not counted.
    - scotus/14: distributed but holding no documents at all — the other
      failure mode, which no extraction fix reaches.
    - scotus/15: an empty petition stored with zero pages, which is the
      could-not-open branch rather than a scan.
    - scotus/16: an interim application docket, distributed and queued and
      holding nothing — measured against its own primary document, so it is a
      gap on the application count and never on the petition one.
    - scotus/17: the same docket form holding its application, which is what a
      complete application docket looks like — it must leave the application
      gap entirely rather than sit in it forever as a floor.
    """
    db = corpus.corpus_db_path(corpus_root)
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=f"scotus/{n}",
                    court="scotus",
                    docket_number=docket,
                    last_live_polled=polled,
                    # The two denominators the missing-document count reports
                    # over: distribution is the wide stock (a case can have been
                    # distributed long before anything fetched for it), the
                    # queue stamp the narrow, decision-relevant one.
                    distribution_count=distributions,
                    predict_queued_at=queued,
                )
                for n, docket, polled, distributions, queued in (
                    (10, "25-10", date(2026, 6, 2), 1, date(2026, 6, 3)),
                    (11, "25-11", date(2026, 6, 2), 1, None),
                    # At/above IFP_SERIAL_BASE: modern-cert in form, in forma pauperis.
                    (12, "25-9001", date(2026, 6, 2), 2, None),
                    (13, "25-13", None, 1, None),
                    # Distributed and queued, but holding nothing to read.
                    (14, "25-14", date(2026, 6, 2), 1, date(2026, 6, 3)),
                    (15, "25-15", date(2026, 6, 2), 1, None),
                    # An application, not a cert petition: its primary document
                    # is the application, so that is what it is measured on.
                    (16, "26A245", date(2026, 6, 2), 1, date(2026, 6, 3)),
                    (17, "26A246", date(2026, 6, 2), 1, date(2026, 6, 3)),
                )
            ],
        )
        corpus.upsert_documents(
            conn,
            [
                # Whitespace-only, not absent: a legible scan with no text layer
                # extracts to exactly this, which is what the measurement counts.
                _petition_document("scotus/10", "   \n\n"),
                _stored_qp("scotus/10", ""),
                _petition_document("scotus/11", _HONEST_PETITION),
                _stored_qp("scotus/11", _HONEST_QP),
                _bio_document("scotus/11", "The petition should be denied."),
                _petition_document("scotus/12", _HONEST_PETITION),
                _bio_document("scotus/12", ""),
                _petition_document("scotus/13", ""),
                _petition_document("scotus/15", "", pages=0),
                _application_document("scotus/17", "Applicants seek a stay of the mandate."),
            ],
        )
    return db


def test_document_text_coverage_reads_an_unmigrated_blob_without_changing_it(
    tmp_path: Path,
) -> None:
    # `corpus-info --text-coverage` reads through a non-migrating connection, so
    # a pulled blob that predates the code must still be read, column gaps and
    # all, and must come out byte-identical.
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        conn.execute("ALTER TABLE cases DROP COLUMN capital_case")
        conn.execute("ALTER TABLE documents DROP COLUMN ocr_derived")
        conn.execute("DROP TABLE opinions")
        conn.commit()
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    with corpus.connect_readonly(db, backend="local", migrate=False) as conn:
        coverage = document_text_coverage(conn, tmp_path / "data")
    assert coverage.offloaded is False
    assert coverage.kind_totals(KIND_PETITION) == (4, 2)
    assert coverage.kind_totals(KIND_BRIEF_IN_OPPOSITION) == (2, 1)
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before


def test_document_text_coverage_counts_empty_text_by_kind_and_segment(tmp_path: Path) -> None:
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        coverage = document_text_coverage(conn, tmp_path / "data")

    # scotus/13 carries an empty petition but no live-slice stamp: documents
    # reach the corpus on that channel only, so counting it would import a row
    # the pipeline can never provision a cell from.
    assert coverage.cases == 7
    assert coverage.cases_read == 5  # scotus/14 and scotus/16 served nothing
    assert coverage.offloaded is False
    # The petition cut, which is the one a scanning decision reads.
    assert coverage.kind_totals(KIND_PETITION) == (4, 2)
    assert coverage.kind_totals(KIND_APPLICATION) == (1, 0)
    assert coverage.kind_totals(KIND_BRIEF_IN_OPPOSITION) == (2, 1)
    assert coverage.kind_totals(KIND_QUESTIONS_PRESENTED) == (2, 1)

    cuts = {(cut.segment, cut.kind): (cut.documents, cut.empty) for cut in coverage.cuts}
    assert cuts[("scored", KIND_PETITION)] == (3, 2)
    assert cuts[("scored", KIND_QUESTIONS_PRESENTED)] == (2, 1)
    assert cuts[("rest", KIND_PETITION)] == (1, 0)
    # Zero-filled: a cut nothing was read for is reported, never omitted.
    assert cuts[("rest", KIND_QUESTIONS_PRESENTED)] == (0, 0)
    assert cuts[("scored", KIND_BRIEF_IN_OPPOSITION)] == (1, 0)
    assert cuts[("rest", KIND_BRIEF_IN_OPPOSITION)] == (1, 1)

    # The two counts that keep the empty share from being read as the whole
    # problem: a distributed case with nothing stored, and an empty petition
    # that is a failed open rather than a scan.
    # The wide count stays petition-keyed and unfiltered, so both application
    # dockets are in it — including scotus/17, which holds its own document.
    assert coverage.distributed == 7
    assert coverage.distributed_without_petition == 3
    # The narrow denominator is form-keyed: of the four queued rows, scotus/14
    # is the cert-form gap, scotus/16 the application-form one, and scotus/17
    # is complete — its application stored, so it leaves the count rather than
    # sitting in it as a floor.
    assert coverage.queued == 4
    # Each gap against the population it drains from; the two form denominators
    # partition the queue, so neither number is a share of the other's rows.
    assert (coverage.queued_cert_forms, coverage.queued_application_forms) == (2, 2)
    assert coverage.queued_without_petition == 1
    assert coverage.queued_without_application == 1
    assert coverage.unopened_petitions == 1

    # The triage list an extraction fix would work from: case_ids in walk order,
    # kinds in read order.
    assert coverage.empty_documents == {
        "scotus/10": [KIND_PETITION, KIND_QUESTIONS_PRESENTED],
        "scotus/12": [KIND_BRIEF_IN_OPPOSITION],
        "scotus/15": [KIND_PETITION],
    }
    # And the two ledgers, for the mode no extraction fix reaches: each docket
    # form's gap named against its own primary document, kept apart because a
    # repair works one at a time.
    assert coverage.queued_without_petition_cases == ["scotus/14"]
    assert coverage.queued_without_application_cases == ["scotus/16"]


def test_document_text_coverage_separates_the_structural_floor_from_the_backlog(
    tmp_path: Path,
) -> None:
    """Of each gap, how much no fetch reaches — and what deliberately stays out.

    Without the annotation the residue a successful back-fill leaves reads as an
    unexplained provisioning gap forever. The line it draws is the one that
    matters: a docket carrying the opening entry with *no link* behind it is a
    paper filing the Court posted no PDF for and is a floor, while one matching
    *no entry at all* is a filing shape the selector cannot see — a defect, which
    must stay in the unexplained remainder rather than being absorbed as a floor.
    """
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    paper = {
        "ProceedingsandOrder": [
            {"Text": "Petition for a writ of certiorari filed.", "Date": "Jun 01 2026"}
        ]
    }
    with corpus.connect(db) as conn:
        # scotus/14 is the queued cert-form gap: its docket carries the entry and
        # posts nothing behind it, which is the floor.
        corpus.upsert_snapshot(conn, "scotus/14", date(2026, 6, 2), paper)
        # scotus/16 is the queued application-form gap, and its stored payload
        # matches no submission entry at all — the shape that is not a floor.
        corpus.upsert_snapshot(conn, "scotus/16", date(2026, 6, 2), {"ProceedingsandOrder": []})
        conn.commit()
        floored = document_text_coverage(conn, tmp_path / "data")
    assert (floored.queued_without_petition, floored.queued_without_application) == (1, 1)
    assert floored.queued_without_petition_floor == 1
    assert floored.queued_without_application_floor == 0

    # And the link case, which is neither: the back-fill drains it, so counting
    # it as a floor would report a recoverable case as permanent.
    linked = {
        "ProceedingsandOrder": [
            {
                "Text": "Petition for a writ of certiorari filed.",
                "Date": "Jun 01 2026",
                "Links": [{"Description": "Petition", "DocumentUrl": "https://x/p.pdf"}],
            }
        ]
    }
    with corpus.connect(db) as conn:
        corpus.upsert_snapshot(conn, "scotus/14", date(2026, 6, 3), linked)
        conn.commit()
        drainable = document_text_coverage(conn, tmp_path / "data")
    assert drainable.queued_without_petition == 1
    assert drainable.queued_without_petition_floor == 0


def test_document_text_coverage_claims_no_floor_for_a_case_it_cannot_read(
    tmp_path: Path,
) -> None:
    """No stored snapshot is an unread case, not a floor — the corpus cannot say."""
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        coverage = document_text_coverage(conn, tmp_path / "data")
    assert coverage.queued_without_petition == 1
    assert (coverage.queued_without_petition_floor, coverage.queued_without_application_floor) == (
        0,
        0,
    )


def test_document_text_coverage_counts_a_stamp_free_mint_in_the_queued_denominator(
    tmp_path: Path,
) -> None:
    """A case predicted with no `predict_queued_at` still counts, off the ledger.

    Only the pull/live lane stamps the column; a schedule-driven backlog
    derivation writes no stamp — the corpus of record is writable only from the
    writer jobs — and records its mint as the committed prediction alone. Taken
    off the stamp, the denominator a provisioning repair is planned against
    would shrink as that lane takes over, and shrink *selectively*: the rows it
    dropped would be exactly the ones no lane stamped, so a gap on them would
    leave the figure rather than be reported.
    """
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    data_root = tmp_path / "data"
    # A live-slice row with no stamp and no documents at all: the class the
    # stamp alone cannot see, and the one whose absent petition is a real gap.
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/17",
                    court="scotus",
                    docket_number="25-17",
                    last_live_polled=date(2026, 6, 2),
                    distribution_count=1,
                    predict_queued_at=None,
                )
            ],
        )
    seed_prediction(data_root, "scotus", 17, "evt-petition-disposition")
    # And one on a stamped case, to show the union does not double-count.
    seed_prediction(data_root, "scotus", 10, "evt-petition-disposition")

    with corpus.connect(db) as conn:
        coverage = document_text_coverage(conn, data_root)

    # 3 stamped + scotus/17 from the ledger; scotus/10 is in both and counted once.
    assert coverage.queued == 4
    # scotus/17 holds no petition and is not an application form, so it joins the
    # gap the repair works from — which is the whole point of counting it.
    assert coverage.queued_without_petition == 2
    assert coverage.queued_without_petition_cases == ["scotus/14", "scotus/17"]
    assert coverage.queued_application_forms == 1


def test_document_text_coverage_ignores_a_prediction_outside_the_walked_slice(
    tmp_path: Path,
) -> None:
    """The ledger widens the denominator, it does not redefine the frame.

    Documents reach the corpus on the live channel only, so the walk is framed
    on the live slice; a prediction committed for a row outside it must not drag
    that row into a count taken over the walked population, or the denominator
    stops matching the numerator.
    """
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    data_root = tmp_path / "data"
    # scotus/13 has documents but no `last_live_polled`: outside the slice.
    seed_prediction(data_root, "scotus", 13, "evt-petition-disposition")

    with corpus.connect(db) as conn:
        coverage = document_text_coverage(conn, data_root)

    assert coverage.cases == 7
    assert coverage.queued == 4


def test_document_text_coverage_reach_counts_only_the_counted_kinds(tmp_path: Path) -> None:
    # `cases_read` is the population the cuts are computed over, so a case
    # serving only an uncounted kind must not inflate it — otherwise the reach
    # line silently stops describing the table the moment a new kind is stored.
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/14",
                    kind="reply",
                    url="https://www.supremecourt.gov/14-reply.pdf",
                    entry_date="Jul 01 2026",
                    fetched_at=date(2026, 7, 2),
                    pages=8,
                    text="Reply text.",
                )
            ],
        )
        coverage = document_text_coverage(conn, tmp_path / "data")
    assert coverage.cases_read == 5
    # And it is still counted as a distributed case holding no petition.
    assert coverage.distributed_without_petition == 3


def _set_keyed_bio(case_id: str, *bodies: str) -> corpus.CaseDocument:
    """A multi-respondent opposition, stored the way the combiner writes one."""
    stem = case_id.rsplit("/", 1)[-1]
    urls = [f"https://www.supremecourt.gov/{stem}-bio-{n}.pdf" for n in range(len(bodies))]
    blocks = [
        f"=== Brief of respondent {n} in opposition filed. (Jul 0{n + 1} 2026) ===\n{body}"
        for n, body in enumerate(bodies)
    ]
    return corpus.CaseDocument(
        case_id=case_id,
        kind=KIND_BRIEF_IN_OPPOSITION,
        url=BIO_URL_JOIN.join(sorted(urls)),
        entry_date="Jul 01 2026",
        fetched_at=date(2026, 7, 2),
        pages=40,
        text="\n\n".join(blocks),
    )


def test_bio_block_texts_strips_the_per_brief_headers() -> None:
    combined = _set_keyed_bio("scotus/1", "Deny the petition.", "  \n").text
    assert [body.strip() for body in bio_block_texts(combined)] == ["Deny the petition.", ""]
    # A lone opposition is stored raw, with no header: one body, the whole text.
    assert bio_block_texts("Deny the petition.") == ["Deny the petition."]


def test_document_text_coverage_sizes_the_heading_only_oppositions(tmp_path: Path) -> None:
    """A multi-respondent opposition of scans reads as covered; this sizes it.

    Its per-brief headings are text, so the `empty_text` test never fires on it,
    and its key is a set rather than a URL, so OCR recovery never reaches it.
    The count reads it body by body instead.
    """
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn,
            [
                # Queued, and every brief a scan: the residual the issue names.
                _set_keyed_bio("scotus/10", "", "  \n"),
                # Both briefs carry text: a set key, and nothing missing.
                _set_keyed_bio("scotus/11", "Deny.", "Deny as well."),
                # One brief read, one a scan.
                _set_keyed_bio("scotus/15", "Deny.", ""),
                # A group of two that fetched one: a single link, but still the
                # header, and the one brief a scan.
                _set_keyed_bio("scotus/12", "  ").model_copy(
                    update={"url": "https://www.supremecourt.gov/12-bio-0.pdf"}
                ),
            ],
        )
        coverage = document_text_coverage(conn, tmp_path / "data")
    assert coverage.combined_oppositions == 4
    assert coverage.heading_only_oppositions == 2
    assert coverage.heading_only_oppositions_queued == 1
    assert coverage.partly_empty_oppositions == 1
    assert coverage.partly_empty_oppositions_queued == 0
    assert coverage.heading_only_opposition_cases == ["scotus/10", "scotus/12"]
    assert coverage.partly_empty_opposition_cases == ["scotus/15"]
    # Still covered by the per-kind test, which is why it needs its own count.
    assert "scotus/10" in coverage.empty_documents
    assert KIND_BRIEF_IN_OPPOSITION not in coverage.empty_documents["scotus/10"]


@pytest.mark.reads_data
def test_corpus_info_text_coverage_prints_the_heading_only_oppositions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        corpus.upsert_documents(
            conn, [_set_keyed_bio("scotus/11", "", ""), _set_keyed_bio("scotus/10", "Deny.", "")]
        )
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    result = runner.invoke(app, ["corpus-info", "--text-coverage"])
    assert result.exit_code == 0, result.output
    assert (
        "(1 of 2 combined multi-respondent brief(s) in opposition carry nothing beyond "
        "their "
        "per-brief headings, 0 of them on a queued-or-predicted case, and 1 more "
        "carry some briefs with no text, 1 of them on a queued-or-predicted case."
    ) in result.stdout
    # Joined to the empty-text ledger under its own label, so the case count
    # there takes it in and no new header reaches the run summary.
    assert "empty text (4 case(s)):" in result.stdout
    assert "scotus/11: brief-in-opposition (headings only)" in result.stdout
    assert (
        "scotus/10: petition, questions-presented, brief-in-opposition (some briefs empty)"
        in result.stdout
    )


def test_document_text_coverage_share_is_none_over_an_unread_cut(tmp_path: Path) -> None:
    db = _seed_text_coverage_corpus(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        coverage = document_text_coverage(conn, tmp_path / "data")
    by_cut = {(cut.segment, cut.kind): cut for cut in coverage.cuts}
    # None, not 0.0: a cut nothing was read for must never report as one
    # measured at zero — the same reason every printed line carries its own
    # denominator.
    assert by_cut[("rest", KIND_QUESTIONS_PRESENTED)].share is None
    assert by_cut[("scored", KIND_QUESTIONS_PRESENTED)].share == 0.5


@pytest.mark.reads_data
def test_corpus_info_text_coverage_is_opt_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_text_coverage_corpus(tmp_path / "corpus")
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))

    plain = runner.invoke(app, ["corpus-info"])
    assert plain.exit_code == 0, plain.output
    # The default stays the cheap vintage report: no per-case document read.
    assert "text coverage" not in plain.stdout

    measured = runner.invoke(app, ["corpus-info", "--text-coverage"])
    assert measured.exit_code == 0, measured.output
    # The petition leads, never a pooled total over kinds that fail differently.
    assert "text coverage: 2 of 4 stored petition(s) carry no text (50.00%)" in measured.stdout
    assert "1 with pages but no text layer, 1 a PDF the extractor could not open" in measured.stdout
    # The other failure mode, printed beside the first rather than left to a
    # reader to notice it is missing.
    assert "missing documents: 3 of 7 distributed case(s) hold no petition row" in measured.stdout
    # Each gap against its own form's denominator, never against the whole
    # queue: a filtered numerator over an unfiltered denominator is a share of
    # nothing in particular, and a number that drains needs its population.
    assert "and 1 of 2 queued-or-predicted cert-form case(s)" in measured.stdout
    assert (
        "1 of 2 queued interim application docket(s) hold no application document"
        in measured.stdout
    )
    assert "The two form counts partition the 4 queued-or-predicted case(s)." in measured.stdout
    # And the widened kind travels with the figure it qualifies.
    assert "`petition` is the case-opening filing on any cert-form docket" in measured.stdout
    # A reach count, said to be one.
    assert (
        "text frame: the pass read documents for 5 of the 7 live-slice case(s)" in measured.stdout
    )
    assert "a reach count, not a failure rate" in measured.stdout
    # The kind column is sized from the data, so the widest kind sets the padding.
    assert "scored petition                      n=3 empty=2 (66.67%)" in measured.stdout
    assert "rest   brief-in-opposition           n=1 empty=1 (100.00%)" in measured.stdout
    assert "rest   questions-presented           n=0 empty=0 (-)" in measured.stdout
    # A granted case's merits briefs are counted like every other fetched kind,
    # and read as an empty cut rather than a measured zero where none is stored.
    assert "scored merits-brief-petitioner       n=0 empty=0 (-)" in measured.stdout
    assert "rest   merits-brief-respondent       n=0 empty=0 (-)" in measured.stdout
    assert "scored merits-amicus-united-states   n=0 empty=0 (-)" in measured.stdout
    assert "scored merits-brief-appointed-amicus n=0 empty=0 (-)" in measured.stdout
    # The questions-presented zero is structural, and the report says so.
    assert "structurally unable to carry a scan" in measured.stdout
    assert "empty text (3 case(s)):" in measured.stdout
    assert "scotus/10: petition, questions-presented" in measured.stdout
    assert "scotus/12: brief-in-opposition" in measured.stdout
    assert "scotus/15: petition" in measured.stdout
    # The second ledger: the queued gap enumerated, so a store-configured run
    # names the cases a provisioning repair would be designed against — and the
    # application docket is not among them.
    assert "no petition, queued (1 case(s)):" in measured.stdout
    queued_ledger = measured.stdout.split("no petition, queued (1 case(s)):")[1]
    assert queued_ledger.splitlines()[1].strip() == "scotus/14"
    # The application docket is not in the petition ledger; it has its own, and
    # the complete one (scotus/17) is in neither.
    assert "no application, queued (1 case(s)):" in measured.stdout
    application_ledger = measured.stdout.split("no application, queued (1 case(s)):")[1]
    assert application_ledger.splitlines()[1].strip() == "scotus/16"
    assert "scotus/17" not in measured.stdout


@pytest.mark.reads_data
def test_corpus_info_text_coverage_caveats_a_blob_only_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The dev-checkout shape: no content store configured, so the payload reads
    # come off the blob. Under the corpus split that is an undercount, and the
    # report has to say so rather than let the number read as the system's.
    _seed_text_coverage_corpus(tmp_path / "corpus")
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    result = runner.invoke(app, ["corpus-info", "--text-coverage"])
    assert result.exit_code == 0, result.output
    assert "text source: this blob's own tables" in result.stdout
    assert "every count below is the blob's own and undercounts the system" in result.stdout
    # And the caveat comes first: the lines under it assert absence, which must
    # not be read before the line saying whether presence was visible at all.
    lines = [line for line in result.stdout.splitlines() if line.startswith(("text ", "missing "))]
    assert lines[0].startswith("text source:")


@pytest.mark.reads_data
def test_corpus_info_text_coverage_self_limits_when_the_store_serves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Corpus-split on with no store transport built: every payload read comes
    # back empty. The counts are then honest zeros over a population the pass
    # never saw, which only the served fraction distinguishes from a corpus
    # whose petitions all carry text.
    _seed_text_coverage_corpus(tmp_path / "corpus")
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    monkeypatch.setenv("FEDCOURTS_CORPUS_SPLIT", "1")
    monkeypatch.delenv("FEDCOURTS_CASESTORE_URL", raising=False)
    monkeypatch.delenv("CASESTORE_URL", raising=False)
    result = runner.invoke(app, ["corpus-info", "--text-coverage"])
    assert result.exit_code == 0, result.output
    assert "text coverage: 0 of 0 stored petition(s) carry no text (-)" in result.stdout
    assert "text frame: the pass read documents for 0 of the 7 live-slice case(s)" in result.stdout
    # Every distributed case reads as holding no petition, which is the loudest
    # form the self-limit takes: nothing was readable, and the report says it in
    # the count a reader is most likely to act on. The application dockets still
    # come out of the petition count — the form split is read off the docket
    # number, so it holds whether or not a document was served — and both land
    # in the application count, including the one whose document exists but was
    # not served.
    assert "missing documents: 7 of 7 distributed case(s)" in result.stdout
    # Both gaps read fully open, each against its own denominator: the form
    # split survives the degradation because it is read off the docket number,
    # while every document presence check answers false.
    assert "and 2 of 2 queued-or-predicted cert-form case(s)" in result.stdout
    assert (
        "2 of 2 queued interim application docket(s) hold no application document" in result.stdout
    )
    assert "text source: the per-case content store" in result.stdout


# --- Contact-detail scrub ---------------------------------------------------


@pytest.mark.parametrize(
    "detail",
    [
        "jane.doe@example.com",
        "j.doe99@mail.example.co.uk",
        "JANE_DOE+scotus@example.org",
    ],
)
def test_the_scrub_withholds_an_email_address(detail: str) -> None:
    scrubbed = scrub_contact_details(f"Respectfully submitted,\nJane Doe\n{detail}\n")

    assert detail not in scrubbed.text
    assert CONTACT_PLACEHOLDER in scrubbed.text
    assert scrubbed.replacements == 1
    # The placeholder stands where the detail did, so the signature block still
    # reads as a signature block.
    assert scrubbed.text.startswith("Respectfully submitted,\nJane Doe\n")


@pytest.mark.parametrize(
    "detail",
    [
        "(202) 555-0147",
        "(202)555-0147",
        "(202) 555 0147",
        "202-555-0147",
        "202.555.0147",
        "+1 202-555-0147",
        "1-800-555-0147",
    ],
)
def test_the_scrub_withholds_a_telephone_number(detail: str) -> None:
    scrubbed = scrub_contact_details(f"Telephone: {detail}")

    assert scrubbed.text == f"Telephone: {CONTACT_PLACEHOLDER}"
    assert scrubbed.replacements == 1


@pytest.mark.parametrize(
    "detail",
    [
        "1234 Maple Street",
        "1234 Maple St.",
        "1234 42nd Street",
        "88 North Cascade Avenue, Apt. 4B",
        "700 Grand Ridge Road",
        "17 Willow Lane #3",
        # A street that shares its name with a reporter, set as an address.
        "350 Ohio St.",
        "12 W Ohio St. Apt 4",
        "350 Ohio St. 4B",
        "1200 W Ohio St. 3d Floor",
        "350 Ohio St. 200",
        "401 N Ohio St. 1200, Columbus OH",
        "P.O. Box 4417",
        "PO Box 4417",
    ],
)
def test_the_scrub_withholds_a_mailing_address(detail: str) -> None:
    scrubbed = scrub_contact_details(f"{detail}\nHouston, Texas\n")

    assert detail not in scrubbed.text
    assert scrubbed.replacements == 1
    assert scrubbed.text.endswith("\nHouston, Texas\n")


def test_the_scrub_counts_every_detail_it_withheld() -> None:
    # The count is what the manifest carries, so a document with several details
    # in one block has to report all of them rather than "scrubbed".
    # Three details, four lines: the street address and the unit after it are
    # one detail, the telephone and the email one each.
    block = (
        "Jane Doe, Petitioner Pro Se\n"
        + "1234 Maple Street, Apt. 4B\n"
        + "Houston, TX\n"
        + "(713) 555-0147\n"
        + "jane.doe@example.com\n"
    )

    scrubbed = scrub_contact_details(block)

    assert scrubbed.replacements == 3
    assert "Jane Doe, Petitioner Pro Se" in scrubbed.text


@pytest.mark.parametrize(
    "survivor",
    [
        # A docket number, in both the paid and the IFP spellings.
        "No. 25-1222",
        "No. 25-5001",
        # The lower court's docket number.
        "No. 1:21-cv-00345-ABC",
        # Dates, in the two spellings a filing uses.
        "Filed 2026-09-21",
        "Filed September 21, 2026",
        # Reporter citations.
        "Roe v. Wade, 410 U.S. 113, 153 (1973)",
        "Brady v. Maryland, 373 U.S. 83 (1963)",
        "28 U.S.C. 1254(1)",
        # The Ohio State Reports, in each series and spacing.
        "State v. Doe, 123 Ohio St. 3d 456 (2010)",
        "Smith v. Jones, 98 Ohio St.2d 12, 15 (1964)",
        "Brown v. Board, 1 Ohio St. 3 (1852)",
        "Note, 75 Ohio St. L.J. 123 (2014)",
        # The court's own address line, which carries no street number.
        "Supreme Court of the United States, Washington, D.C. 20543",
        # A page and word count from a certificate of compliance.
        "This petition contains 8,142 words and 22 pages.",
        # The institution, which shares a word with a street type the scrub
        # deliberately does not carry.
        "The 2019 Supreme Court decision",
        "Pl. Br. 14",
    ],
)
def test_the_scrub_leaves_everything_that_is_not_a_contact_detail(survivor: str) -> None:
    scrubbed = scrub_contact_details(survivor)

    assert scrubbed.text == survivor
    assert scrubbed.replacements == 0


def test_the_scrub_of_text_with_nothing_to_withhold_is_the_identity() -> None:
    text = "QUESTION PRESENTED\n\nWhether the court of appeals erred.\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text
    assert scrubbed.replacements == 0


@pytest.mark.parametrize(
    "detail",
    [
        # A blank on either side of the sign, or both.
        "jane.doe @ example.com",
        "jane.doe@ example.com",
        "jane.doe @example.com",
        # A blank beside a dot of the domain, the commonest OCR split.
        "jane.doe@example. com",
        "jane.doe@example .com",
        "jd@mail. example. org",
        # The local part spelled letter by letter, and an initial split off it.
        "j o h n @ example.com",
        "j doe@example.com",
        # The obfuscated spellings a filer writes by hand.
        "jane.doe(at)example.com",
        "jane.doe [at] example [dot] com",
        # `corn`, the scan's reading of `com`.
        "jane.doe@example. corn",
        "JANE.DOE@EXAMPLE. COM",
    ],
)
def test_the_scrub_withholds_an_ocr_fragmented_email_address(detail: str) -> None:
    scrubbed = scrub_contact_details(f"Respectfully submitted,\nJane Doe\n{detail}\n")

    assert scrubbed.text == f"Respectfully submitted,\nJane Doe\n{CONTACT_PLACEHOLDER}\n"
    assert scrubbed.replacements == 1


@pytest.mark.parametrize(
    "survivor",
    [
        # The pin cite a brief writes with the same sign: the label after it is
        # a page number, never a domain.
        "Roe v. Wade, 410 U.S. @ 153 (1973)",
        "Brady, 373 U.S. @ 87. Co-defendants were tried separately.",
        "Id. @ 45. See also Giglio v. United States, 405 U.S. 150 (1972).",
        # A sentence break after an address-like run must not read as a domain:
        # the top-level label after a gap comes off a closed list.
        "He wrote to the clerk @ the Court. The clerk did not answer.",
        "petitioner @ his home. Us marshals arrived.",
        # Statutes, section symbols and the abbreviations legal prose is made of.
        "18 U.S.C. § 3582(c)(1)(A)(i)",
        "42 U.S.C. §§ 1983, 1985(3)",
        "Fed. R. Civ. P. 12(b)(6); Sup. Ct. R. 14.1(a)",
        "the U.S. Court of Appeals for the D.C. Circuit",
        # Docket numbers, the Court's and the lower court's.
        "No. 25-5001",
        "No. 2:24-cv-01234-JLR (W.D. Wash.)",
        # URLs a brief cites, which carry dots and domains but no sign.
        "https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/"
        + "25-5001.html",
        "Available at www.uscourts.gov/rules-policies (last visited May 1, 2026).",
    ],
)
def test_the_fragmented_email_shape_leaves_legal_text_alone(survivor: str) -> None:
    scrubbed = scrub_contact_details(survivor)

    assert scrubbed.text == survivor
    assert scrubbed.replacements == 0


@pytest.mark.parametrize(
    ("text", "values", "expected"),
    [
        # A value ending before the unit the street pattern takes with it: the
        # two matches merge, and the unit is withheld with the rest.
        (
            "Write 123 Main St Apt 4B, Austin",
            ("123 Main St",),
            f"Write {CONTACT_PLACEHOLDER}, Austin",
        ),
        # A second-level country domain: the fragmented pattern stops at the
        # listed `.co`, the contiguous one runs on to `.nz`, and the union goes.
        ("Email: jane@mail.co.nz\n", (), f"Email: {CONTACT_PLACEHOLDER}\n"),
        ("Email: jane@mail.com.au\n", (), f"Email: {CONTACT_PLACEHOLDER}\n"),
    ],
)
def test_overlapping_matches_are_withheld_as_their_union(
    text: str, values: tuple[str, ...], expected: str
) -> None:
    scrubbed = scrub_contact_details(text, values)

    assert scrubbed.text == expected
    assert scrubbed.replacements == 1


@pytest.mark.parametrize(
    "text",
    [
        "Respectfully submitted,\nJane Doe\n1234 Maple Street, Apt. 4B\n(713) 555-0147\n"
        + "jane.doe@example.com\nP.O. Box 4417\n",
        "Served on counsel at 700 Grand Ridge Road and j.doe99@mail.example.co.uk.\n",
        "Write 123 Main St Apt 4B, Austin; call 202-555-0147 or (202) 555-0100.\n",
    ],
)
def test_the_scrub_withholds_everything_any_single_shape_would(text: str) -> None:
    # Every shape pattern's own matches, taken alone, must be inside what the
    # combined scrub withholds — with and without values to key on — so adding a
    # pattern or a pass can only ever widen what is withheld.
    for values in ((), ("123 Main St", "jane.doe@example.com")):
        scrubbed = scrub_contact_details(text, values).text
        for pattern in documents_module._CONTACT_PATTERNS:
            for match in pattern.finditer(text):
                assert match.group(0) not in scrubbed


def test_a_listed_top_level_label_must_end_its_word() -> None:
    # The sign glued between two runs is withheld as the address it is, but the
    # `Co` of the next sentence is not read as its top-level label.
    text = "Contact j.doe@mail. Co-counsel filed the reply."

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Contact {CONTACT_PLACEHOLDER}. Co-counsel filed the reply."


def test_a_withheld_span_gives_back_every_line_boundary_it_held() -> None:
    # A page break in OCR text and the `\r` of a CRLF are line boundaries too.
    text = "a\r\n1234 Maple\fStreet Apt 4\r\nz"

    scrubbed = scrub_contact_details(text, ("1234 Maple Street Apt 4",))

    assert scrubbed.text == f"a\r\n{CONTACT_PLACEHOLDER}\f\r\nz"
    assert len(scrubbed.text.splitlines()) == len(text.splitlines())


def test_a_phone_field_listing_two_numbers_keys_on_each() -> None:
    values = party_contact_values(
        {"Petitioner": [{"PartyName": "Jane Doe", "Phone": "713-555-0147; 713-555-0148"}]},
        ("Petitioner",),
    )

    assert values == ("713-555-0147", "713-555-0148")
    scrubbed = scrub_contact_details("Call 713 555 0148 or 713 555 0147.", values)
    assert scrubbed.text == f"Call {CONTACT_PLACEHOLDER} or {CONTACT_PLACEHOLDER}."


def test_the_shape_pass_alone_says_so() -> None:
    # With no values to key on, only the shape pass ran — which the manifest
    # carries, so a shape-only scrub is not read as the complete one.
    scrubbed = scrub_contact_details("Whether the court of appeals erred.")

    assert scrubbed.passes == (SCRUB_PASS_SHAPE,)


def test_the_value_pass_withholds_an_email_split_across_a_line() -> None:
    # No shape pattern may take a line break, so an address the extractor broke
    # after its dot is out of the shape pass's reach. The filer's own value is
    # not: it is found across the break, and the break itself is put back after
    # the placeholder so the document keeps its line count.
    text = "Respectfully submitted,\nE-mail: jane.doe@example.\ncom\nJane Doe\n"

    scrubbed = scrub_contact_details(text, ("jane.doe@example.com",))

    assert scrubbed.text == (
        "Respectfully submitted,\nE-mail: " + CONTACT_PLACEHOLDER + "\n\nJane Doe\n"
    )
    assert scrubbed.text.count("\n") == text.count("\n")
    assert scrubbed.replacements == 1
    assert scrubbed.passes == (SCRUB_PASS_VALUE, SCRUB_PASS_SHAPE)


@pytest.mark.parametrize(
    ("value", "spelled"),
    [
        # A value the shape pass would take only in part: the whole of it goes.
        ("jdoe@example.com", "j doe@example.com"),
        ("jane.doe@example.com", "jane. doe @ exam ple.com"),
        # A telephone number in the blank-separated spelling no shape reads.
        ("(713) 555-0147", "(713) 555 0147"),
        ("713-555-0147", "7135550147"),
        # A street address broken across two lines, and one outside the shape
        # pass's street-type list.
        ("1234 Maple Street, Apt. 4B", "1234 Maple\nStreet, Apt 4B"),
        ("Coffield Unit, 2661 FM 2054", "Coffield Unit\n2661 FM 2054"),
    ],
)
def test_the_value_pass_withholds_the_filers_own_values_however_spelled(
    value: str, spelled: str
) -> None:
    text = f"Jane Doe, Petitioner Pro Se\n{spelled}\nTennessee Colony, Texas\n"

    scrubbed = scrub_contact_details(text, (value,))

    assert scrubbed.text == (
        "Jane Doe, Petitioner Pro Se\n"
        + CONTACT_PLACEHOLDER
        + "\n" * spelled.count("\n")
        + "\nTennessee Colony, Texas\n"
    )


@pytest.mark.parametrize(
    "value",
    [
        # Below each value's floor: too little of its own to be specific.
        "55-0147",
        "General Delivery",
        "Box 12",
        "not-an-email",
    ],
)
def test_the_value_pass_keys_on_nothing_below_its_floor(value: str) -> None:
    text = "Mail General Delivery, Box 12, not-an-email, 55-0147.\n"

    scrubbed = scrub_contact_details(text, (value,))

    assert scrubbed.passes == (SCRUB_PASS_SHAPE,)
    assert "General Delivery" in scrubbed.text


def test_the_value_pass_leaves_legal_text_around_the_value_alone() -> None:
    text = (
        "Roe v. Wade, 410 U.S. 113 (1973); 28 U.S.C. § 1254(1).\n"
        + "Jane Doe, 1234 Maple Street\n"
        + "No. 25-5001\n"
    )

    scrubbed = scrub_contact_details(text, ("1234 Maple Street", "713-555-0147", "j@x.com"))

    assert scrubbed.text == (
        "Roe v. Wade, 410 U.S. 113 (1973); 28 U.S.C. § 1254(1).\n"
        + f"Jane Doe, {CONTACT_PLACEHOLDER}\n"
        + "No. 25-5001\n"
    )


def test_the_contact_values_are_read_off_every_petitioner_side_block() -> None:
    payload = {
        "Petitioner": [
            {
                "PartyName": "Jane Doe",
                "Attorney": "Jane Doe",
                "Email": "jane.doe@example.com; jd@example.org",
                "Phone": "713-555-0147",
                "Address": "1234 Maple Street",
                "City": "Houston",
            },
            {"PartyName": "John Roe", "Attorney": "John Roe", "Phone": "713-555-0147"},
            {"PartyName": "Richard Roe", "Email": None, "Phone": "  "},
        ],
        "Respondent": [{"PartyName": "Texas", "Email": "counsel@oag.example.gov"}],
    }

    assert party_contact_values(payload, ("Petitioner",)) == (
        "jane.doe@example.com",
        "jd@example.org",
        "713-555-0147",
        "1234 Maple Street",
    )


def test_a_payload_serving_no_petitioner_block_has_no_contact_values() -> None:
    assert party_contact_values({"docket_entries": []}, ("Petitioner", "Respondent")) == ()


# A counselled petition answered by a respondent filing in person.
_PRO_SE_RESPONDENT_DOCKET: dict[str, object] = {
    "Petitioner": [
        {
            "PartyName": "Cascade School District",
            "Attorney": "Kannon K. Shanmugam",
            "Email": "ks@firm.example.com",
            "Phone": "202-555-0100",
        }
    ],
    "Respondent": [
        {
            "PartyName": "Richard Roe",
            "Attorney": "Richard Roe",
            "Email": "rroe.respondent@example.com",
            "Phone": "(936) 555-0199",
            "Address": "Route 2, 4417 County Road 12",
        }
    ],
}


def test_the_contact_values_are_read_off_the_self_represented_sides_only() -> None:
    sides = unrepresented_sides(_PRO_SE_RESPONDENT_DOCKET)

    assert sides == ("Respondent",)
    assert party_contact_values(_PRO_SE_RESPONDENT_DOCKET, sides) == (
        "rroe.respondent@example.com",
        "(936) 555-0199",
        "Route 2, 4417 County Road 12",
    )
    # Both sides named: side order, then block order.
    assert party_contact_values(_PRO_SE_RESPONDENT_DOCKET, ("Petitioner", "Respondent"))[:2] == (
        "ks@firm.example.com",
        "202-555-0100",
    )


def test_the_value_pass_withholds_a_self_represented_respondents_own_values() -> None:
    # The opposition spells each of the respondent's details so only the value
    # pass reaches it: an email broken after its dot, a digits-only number, and
    # an address over two lines outside the street-type list. The counselled
    # petitioner's number, in the blank-separated spelling no shape reads, is
    # not keyed on and survives.
    text = (
        "Respondent opposes the petition.\n"
        + "Richard Roe, Respondent Pro Se\n"
        + "Route 2\n"
        + "4417 County Road 12\n"
        + "Tel. 9365550199\n"
        + "E-mail: rroe.respondent@example.\n"
        + "com\n"
        + "Petitioner's counsel: 202 555 0100\n"
    )
    values = party_contact_values(
        _PRO_SE_RESPONDENT_DOCKET, unrepresented_sides(_PRO_SE_RESPONDENT_DOCKET)
    )

    scrubbed = scrub_contact_details(text, values)

    assert scrubbed.passes == (SCRUB_PASS_VALUE, SCRUB_PASS_SHAPE)
    assert scrubbed.text == (
        "Respondent opposes the petition.\n"
        + "Richard Roe, Respondent Pro Se\n"
        + CONTACT_PLACEHOLDER
        + "\n\n"
        + f"Tel. {CONTACT_PLACEHOLDER}\n"
        + f"E-mail: {CONTACT_PLACEHOLDER}\n\n"
        + "Petitioner's counsel: 202 555 0100\n"
    )


def test_the_document_scrub_is_idempotent() -> None:
    # The placeholder carries no shape and no value, so a second pass over
    # staged text finds nothing: the text is a fixed point.
    values = party_contact_values(_PRO_SE_RESPONDENT_DOCKET, ("Petitioner", "Respondent"))
    text = (
        "Richard Roe\nRoute 2\n4417 County Road 12\n(936) 555-0199\nrroe.respondent@example.com\n"
    )

    once = scrub_contact_details(text, values)
    twice = scrub_contact_details(once.text, values)

    assert once.replacements > 0
    assert twice.text == once.text
    assert twice.replacements == 0


def test_a_docket_naming_counsel_for_the_petitioner_reads_represented() -> None:
    payload = {
        "Petitioner": [
            {"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"},
        ],
        "Respondent": [{"PartyName": "United States", "Attorney": "D. John Sauer"}],
    }

    assert unrepresented_sides(payload) == ()


def test_a_petitioner_served_as_their_own_attorney_reads_unrepresented() -> None:
    # The upstream convention: a self-represented party is served with its own
    # name in the attorney field. The docket JSON never says "pro se".
    payload = {
        "Petitioner": [{"PartyName": "John Edward Kuplen", "Attorney": "John Edward Kuplen"}]
    }

    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize(
    ("party", "attorney"),
    [
        ("Leo Kramer, et ux.", "Leo Kramer"),
        ("Kevin Cichowski, et al.", "Kevin Cichowski"),
        ("Zhi Guo, aka Han Gao", "Zhi  Guo"),
        ("Raymond H. Pierson", "Raymond H. Pierson III"),
        ("Delaney E. Smith", "Delaney E. Smith Jr."),
    ],
)
def test_the_caption_suffixes_a_party_carries_do_not_hide_self_representation(
    party: str, attorney: str
) -> None:
    # The two sides are served from different fields and are spelled differently:
    # the party carries the caption's joinder and alias tags, the attorney a
    # generational suffix. Neither is part of the name being compared.
    payload = {"Petitioner": [{"PartyName": party, "Attorney": attorney}]}

    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize(
    "payload",
    [
        {"Petitioner": [{"PartyName": "Jane Doe", "Attorney": None}]},
        {"Petitioner": [{"PartyName": "Jane Doe", "Attorney": "   "}]},
        {"Petitioner": [{"PartyName": "Jane Doe"}]},
    ],
)
def test_a_served_block_naming_no_attorney_reads_unrepresented(
    payload: dict[str, object],
) -> None:
    # A block that was served and names nobody says the same thing the
    # self-naming block says: there is no one on this docket to write to but the
    # party.
    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"Petitioner": []},
        {"Petitioner": None},
        {"Petitioner": ["not a block"]},
        {"Respondent": [{"PartyName": "United States", "Attorney": "D. John Sauer"}]},
    ],
)
def test_a_payload_serving_no_petitioner_block_reads_represented(
    payload: dict[str, object],
) -> None:
    # An absent block is **unknown**, not unrepresented, and the scrub fires on
    # evidence rather than on the absence of it. Reading a missing block as
    # self-representation would scrub on the strength of a payload shape — a
    # CourtListener docket names nobody because it has nowhere to — which is a
    # far wider change to what cells read than the fact it acts on.
    assert unrepresented_sides(payload) == ()


# The Court's own docket for a pseudonymous self-represented petitioner: the
# respondent side's counsel list and its heading are served, the petitioner
# key is not there at all.
_WITHHELD_PETITIONER_DOCKET: dict[str, object] = {
    "CaseNumber": "25-1300 ",
    "PetitionerTitle": "John Doe, Petitioner",
    "RespondentTitle": "Agency Roe, Respondent",
    "AttorneyHeaderRespondent": "Attorneys for Respondent",
    "Respondent": [
        {"PartyName": "Agency Roe", "Attorney": "D. John Sauer", "Email": "sg@example.gov"}
    ],
    "ProceedingsandOrder": [{"Date": "Jun 01 2026", "Text": "Petition for a writ filed."}],
}


@pytest.mark.parametrize(
    "payload",
    [
        _WITHHELD_PETITIONER_DOCKET,
        # The heading alone marks the respondent's counsel list as served.
        {k: v for k, v in _WITHHELD_PETITIONER_DOCKET.items() if k != "Respondent"},
        # And the list alone, without its heading.
        {k: v for k, v in _WITHHELD_PETITIONER_DOCKET.items() if k != "AttorneyHeaderRespondent"},
        # Key presence is what is tested, not a populated list: the error this
        # admits is an over-scrub, never a filer's details staged.
        {"ProceedingsandOrder": [], "Respondent": []},
    ],
)
def test_a_court_docket_withholding_the_petitioner_block_reads_unrepresented(
    payload: dict[str, object],
) -> None:
    # The Court publishes counsel for this docket and leaves the petitioner's
    # own block off: that is how it serves a pseudonymous self-represented
    # filer, and it is evidence about the docket rather than a payload shape.
    assert withholds_petitioner_block(payload)
    assert unrepresented_sides(payload) == ("Petitioner",)
    # No block served, so no value to key the value pass on: the shape pass
    # alone runs, and the respondent's counsel is never keyed on.
    assert party_contact_values(payload, unrepresented_sides(payload)) == ()


@pytest.mark.parametrize(
    "payload",
    [
        # The CourtListener REST shape: no counsel lists anywhere, whatever else
        # it serves.
        {"id": 305, "docket_number": "25-1300", "docket_entries": [{"id": 1}]},
        {
            "id": 305,
            "docket_entries": [{"id": 1}],
            "Respondent": [{"PartyName": "Agency Roe", "Attorney": "D. John Sauer"}],
        },
        # The Court's shape serving no counsel list on either side.
        {
            k: v
            for k, v in _WITHHELD_PETITIONER_DOCKET.items()
            if k not in {"Respondent", "AttorneyHeaderRespondent"}
        },
        # The petitioner key served, empty or null: served, so read as nothing.
        {**_WITHHELD_PETITIONER_DOCKET, "Petitioner": []},
        {**_WITHHELD_PETITIONER_DOCKET, "Petitioner": None},
        # Served with counsel: represented, as ever.
        {
            **_WITHHELD_PETITIONER_DOCKET,
            "Petitioner": [{"PartyName": "John Doe", "Attorney": "Paul D. Clement"}],
        },
    ],
)
def test_only_the_courts_docket_withholding_the_petitioner_key_reads_so(
    payload: dict[str, object],
) -> None:
    assert not withholds_petitioner_block(payload)
    assert "Petitioner" not in unrepresented_sides(payload)


def test_a_withheld_petitioner_block_keeps_the_other_lists_readings() -> None:
    # The withheld block adds the petitioner side; a self-represented respondent
    # or amicus served on the same docket still reads, in list order.
    payload = {
        **_WITHHELD_PETITIONER_DOCKET,
        "Respondent": [{"PartyName": "Richard Roe", "Attorney": "Richard Roe"}],
        "Other": [{"PartyName": "Prof. Ann Major", "Attorney": "Ann Major"}],
    }

    assert unrepresented_sides(payload) == ("Petitioner", "Respondent", "Other")


@pytest.mark.parametrize(
    "survivor",
    [
        # A page number ending one line and a street type opening the next: two
        # facts, and a scrub that joined them would take the line break with it.
        "page 12\nThe Ninth Circuit Way held",
        "filed 1234\nMaple Street",
        # An appendix index, and the shape an OCR'd column of one comes out as:
        # 3-3-4 runs of blank-separated digits, which is why the blank-separated
        # telephone spelling is not read at all.
        "Pet. App. 100 101 1023",
        "the 100 200 3000 series",
        "Appendix\n12 101 1023\n13 102 1024\n",
        # A 3-3-4 line of its own past the opening, where an index column sets it.
        "x" * documents_module.OPENING_WINDOW_CHARS + "\n202 555 0147\n",
        # A statute cite whose section number precedes a word that is elsewhere
        # a street type.
        "28 U. S. C. 2254 Way",
        # The doctor a medical or disability petition names on every page.
        "Exhibit 12 Report Dr. Smith",
    ],
)
def test_the_scrub_leaves_the_shapes_an_extracted_filing_is_full_of(survivor: str) -> None:
    # The cost of a false positive here is legal text silently gone from the
    # input of the cells this exists to protect — and pro se filings are
    # disproportionately the scanned ones, so the OCR shapes matter most.
    scrubbed = scrub_contact_details(survivor)

    assert scrubbed.text == survivor
    assert scrubbed.replacements == 0


# The shapes below are the ones a scanned self-represented caption leaves
# (scotus/9026000314 among them), each spelled with synthetic values.


@pytest.mark.parametrize(
    "detail",
    [
        # The opening parenthesis read as a letter, a bracket or a bar glued to
        # the area code, or dropped: the closing one is the evidence.
        "C202) 555-0147",
        "[202) 555-0147",
        "|202) 555-0147",
        "202) 555-0147",
        # Blanks inside the parentheses and around the separators.
        "( 202 ) 555 - 0147",
        "202 - 555 - 0147",
        # A letter read for a digit.
        "2O2-555-O147",
        "(2l2) 555-0l47",
        # A blank-separated area code before a punctuated number.
        "202 555-0147",
        # A blank-separated number alone on its line on the opening.
        "202 555 0147",
        # A letter glued to the house number, a caption set in capitals, and a
        # street name's lower-case connectors.
        "1234B Maple Rd.",
        "1234 MAPLE STREET",
        "99 Rue de la Paix Avenue",
        "1234 Calle del Sol Way",
        # A box with a comma, dash or zero for the initials' dots, spelled out,
        # set in capitals, or with the initials lost.
        "P.0. Box 4417",
        "P.O, Box 4417",
        "P.O.- Box 4417",
        "Post Office Box 4417",
        "PO BOX 4417",
        "Box 4417",
        # A box named by its three initials, plain, dotted, or with a zero.
        "POB 4417",
        "P.O.B. 4417",
        "P. O. B. #4417",
        "P0B 4417",
        # A domain broken by a blank, its dot dropped or misread, `c0m`.
        "jane.doe@g mail .com",
        "jane.doe@mail:com",
        "jane.doe@mailcom",
        "jane.doe@mail,com",
        "jdoe99@mail-Com",
        "jane.doe@example.c0m",
    ],
)
def test_the_scrub_withholds_the_shapes_a_scanned_caption_leaves(detail: str) -> None:
    text = f"Jane Doe, Petitioner Pro Se\n{detail}\nHouston, TX 77002\n"

    scrubbed = scrub_contact_details(text)

    # A street address or box takes the "City, State ZIP" line below it with
    # it; a telephone number or an email does not.
    mailing = detail in {
        "1234B Maple Rd.",
        "1234 MAPLE STREET",
        "99 Rue de la Paix Avenue",
        "1234 Calle del Sol Way",
        "P.0. Box 4417",
        "P.O, Box 4417",
        "P.O.- Box 4417",
        "Post Office Box 4417",
        "PO BOX 4417",
        "Box 4417",
        "POB 4417",
        "P.O.B. 4417",
        "P. O. B. #4417",
        "P0B 4417",
    }
    city = CONTACT_PLACEHOLDER if mailing else "Houston, TX 77002"
    assert scrubbed.text == (f"Jane Doe, Petitioner Pro Se\n{CONTACT_PLACEHOLDER}\n{city}\n")
    assert scrubbed.replacements == (2 if mailing else 1)
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Phone: 202 555 0147", f"Phone: {CONTACT_PLACEHOLDER}"),
        ("Tel. 202 555 0147 (cell)", f"Tel. {CONTACT_PLACEHOLDER} (cell)"),
        ("Fax 202  555  0147", f"Fax {CONTACT_PLACEHOLDER}"),
    ],
)
def test_a_labelled_blank_separated_number_is_withheld_and_its_label_kept(
    line: str, expected: str
) -> None:
    scrubbed = scrub_contact_details(line)

    assert scrubbed.text == expected


@pytest.mark.parametrize(
    "survivor",
    [
        # A statute named by its title number: `of the` is no street connector.
        "Title 23 of the Federal Highway Act",
        # A capitalized citation spells the circuit as a capital `CIR`.
        "SMITH V. JONES, 123 F.3D 456 (5TH CIR. 2019)",
        # Prose about a street rather than an address.
        "He lived 3 blocks down the street.",
        # A pin cite glued to its sign has a page number, never a domain.
        "Id.@45",
        "Roe v. Wade, 410 U.S. @ 153 (1973)",
        # A box without a number, and a box spelled in prose.
        "Box A of the form",
        "the box 12 inches wide",
    ],
)
def test_the_widened_shapes_leave_legal_text_alone(survivor: str) -> None:
    scrubbed = scrub_contact_details(survivor)

    assert scrubbed.text == survivor
    assert scrubbed.replacements == 0


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # A letter-for-digit reading never opens a match inside a word.
        ("Call the school 555-1234", "Call the school 555-1234"),
        ("Pool 123-4567", "Pool 123-4567"),
        # A one-letter word before the number is a word, not the parenthesis.
        ("a 202) 555-0147", f"a {CONTACT_PLACEHOLDER}"),
        ("see I 202) 555-0147", f"see I {CONTACT_PLACEHOLDER}"),
        # A docket or index number after `No.` in the blank-then-hyphen spelling.
        ("Smith v. Jones, No. 123 456-2019 (Tex. App.)", None),
        ("Index No 123 456-2019", None),
        # The prison-mailbox rule names the box with no number.
        ("he placed it in the post office box at the prison", None),
        ("P.O. Box was empty", None),
        # A box's initials with no number behind them, or set apart as a list.
        ("the POB was empty", None),
        ("POB, the applicant's place of birth", None),
        ("Exhibits P, O, B 12", None),
        ("P O B 12", None),
        ("see POBA 12", None),
        # The initials closing a clause or a sentence before a number, as a
        # survey's point of beginning does, and in lower case.
        ("to the P.O.B.; 2) thence east", None),
        ("returning to the POB, 12.5 acres", None),
        ("to the POB. 3 witnesses", None),
        ("at p. 0b 12", None),
        ("pob 4417", None),
        # A colon is read for a domain's dot only set hard between its labels.
        ("the court @ trial: me", None),
    ],
)
def test_the_widened_shapes_stop_where_prose_starts(text: str, expected: str | None) -> None:
    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (text if expected is None else expected)


def test_a_capitals_street_shape_is_read_on_the_opening_alone() -> None:
    heading = "THE 2 CASES ARE ALIKE IN EVERY WAY"
    far = "x" * documents_module.OPENING_WINDOW_CHARS + f"\n{heading}\n"

    assert scrub_contact_details(far).text == far
    # On the opening the same capitals are a caption's address line.
    assert scrub_contact_details("1234 MAPLE STREET\n").text == f"{CONTACT_PLACEHOLDER}\n"


def test_a_line_straddling_the_opening_is_read_whole() -> None:
    # A line opening just before the window's edge and running past it is a
    # longer number, not a telephone number cut at the edge.
    text = "x" * (documents_module.OPENING_WINDOW_CHARS - 13) + "\n123 456 78901234\n"

    assert scrub_contact_details(text).text == text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("call a 202 555 0147 now", f"call a {CONTACT_PLACEHOLDER} now"),
        ("Exhibit B 2025550147", f"Exhibit B {CONTACT_PLACEHOLDER}"),
    ],
)
def test_the_value_pass_leaves_a_one_letter_word_before_the_number(
    text: str, expected: str
) -> None:
    scrubbed = scrub_contact_details(text, ("(202) 555-0147",), shape=False)

    assert scrubbed.text == expected


def test_the_value_pass_reads_through_a_letter_a_scan_glued_to_the_number() -> None:
    # A served telephone number whose parenthesis the scan read as a letter set
    # against the digits: only a digit beside the run makes it another number.
    text = "Jane Doe\nA2025550147\nTel2025550147\n"

    scrubbed = scrub_contact_details(text, ("(202) 555-0147",), shape=False)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\nTel{CONTACT_PLACEHOLDER}\n"


def test_the_value_pass_does_not_take_a_number_inside_a_longer_one() -> None:
    text = "Account 120255501470\n"

    scrubbed = scrub_contact_details(text, ("202-555-0147",), shape=False)

    assert scrubbed.text == text


@pytest.mark.parametrize(
    ("residual", "shape"),
    [
        # A slash-separated number, and a blank-separated one beside a name.
        ("713/555/0147", "phone"),
        ("Jane Doe 713 555 0147", "phone"),
        # A street name set in lower case.
        ("1234 maple Street", "street"),
        # A box number in lower case.
        ("box 4417", "box"),
        # An address with a blank before its sign and no domain dot.
        ("jane.doe @mail", "email"),
        # A domain whose local part a line break took away.
        ("jane.doe\n@mail.example.com", "email"),
    ],
)
def test_a_contact_shape_the_scrub_leaves_on_the_opening_is_a_residual(
    residual: str, shape: str
) -> None:
    text = f"Jane Doe, Petitioner Pro Se\n{residual}\n\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert [name for name, _ in documents_module.contact_residual_matches(scrubbed.text)] == [shape]
    assert scrubbed.residuals == 1
    assert not scrubbed.clean


# A self-represented cover page's mailing block with its street type
# abbreviated (scotus/9026000545's layout; the address is invented).
_ABBREVIATED_COVER = (
    "JOHN Q. PUBLIC, Petitioner Pro Se\n"
    + "4521 Bramblewood Dr\n"
    + "Springfield, IL 62704\n"
    + "\nQUESTIONS PRESENTED\n"
)
_WITHHELD_COVER = (
    "JOHN Q. PUBLIC, Petitioner Pro Se\n"
    + f"{CONTACT_PLACEHOLDER}\n"
    + f"{CONTACT_PLACEHOLDER}\n"
    + "\nQUESTIONS PRESENTED\n"
)


@pytest.mark.parametrize(
    "value",
    [
        # The docket spells the street type out where the filing abbreviates it.
        "4521 Bramblewood Drive",
        "4521 Bramblewood Dr.",
        "4521 BRAMBLEWOOD DRIVE",
    ],
)
def test_the_value_pass_reads_a_street_type_in_either_spelling(value: str) -> None:
    # The value pass alone, so the shape pass's mailing block cannot stand in.
    scrubbed = scrub_contact_details(_ABBREVIATED_COVER, (value,), shape=False)

    assert scrubbed.text == _ABBREVIATED_COVER.replace("4521 Bramblewood Dr", CONTACT_PLACEHOLDER)
    assert scrubbed.replacements == 1


def test_the_value_pass_reads_an_abbreviated_value_spelled_out() -> None:
    text = "Jane Doe\n88 North Cascade Avenue, Apartment 4B\n"

    scrubbed = scrub_contact_details(text, ("88 North Cascade Ave, Apt 4B",), shape=False)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\n"


def test_a_street_type_spelling_does_not_match_a_different_street_type() -> None:
    scrubbed = scrub_contact_details(_ABBREVIATED_COVER, ("4521 Bramblewood St",), shape=False)

    assert scrubbed.text == _ABBREVIATED_COVER


@pytest.mark.parametrize("suffix", ["Dr", "Dr.", "Ct", "Ct.", "Pl", "PL.", "DR"])
def test_a_mailing_block_ending_on_an_abbreviation_is_withheld(suffix: str) -> None:
    text = _ABBREVIATED_COVER.replace("Bramblewood Dr", f"Bramblewood {suffix}")

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == _WITHHELD_COVER
    assert scrubbed.replacements == 2
    assert scrubbed.residuals == 0
    assert scrubbed.clean


@pytest.mark.parametrize(
    "survivor",
    [
        # The title, the court and the plaintiff, with no city line below.
        "Dr. Smith examined him on 12 Dr. Jones's referral.\nHe testified.",
        "In 1983 Smith Ct. held otherwise.\nSpringfield is in Illinois.",
        "See 12 Pl. Br. 14.\nSpringfield, IL 62704",
        # An abbreviation line with a city line that is not directly below it.
        "4521 Bramblewood Dr\n\nSpringfield, IL 62704",
        # The Court's own address line on its own.
        "Supreme Court of the United States\nWashington, D.C. 20543",
        # A reporter cite broken before its page, over an address line.
        "See 141 S. Ct\nWashington, DC 20001",
        # A line ending on a number and a capitalized word that names no state.
        "Id. at 12 Smith Dr.\nMoreover Tex 12345",
    ],
)
def test_an_abbreviation_outside_a_mailing_block_is_left_alone(survivor: str) -> None:
    scrubbed = scrub_contact_details(survivor)

    assert scrubbed.text == survivor
    assert scrubbed.replacements == 0


@pytest.mark.parametrize(
    "street",
    ["1234 Maple Street", "1234 Maple Street, Apt. 4B", "1 First Street, N.E.", "P.O. Box 4417"],
)
def test_the_city_line_below_a_withheld_street_is_withheld_on_its_own(street: str) -> None:
    text = f"Jane Doe\n{street}\nWashington, D.C. 20543-0001\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    lines = scrubbed.text.split("\n")
    assert lines[1].startswith(CONTACT_PLACEHOLDER)
    assert lines[2] == CONTACT_PLACEHOLDER
    assert lines[3] == "QUESTION PRESENTED"
    assert scrubbed.replacements == 2


def test_a_mailing_block_in_an_appendix_letter_is_withheld_line_by_line() -> None:
    # A clerk's letter reproduced deep in an appendix: the addressee's street
    # name carries a typographic apostrophe and the unit sits on its own line.
    letter = (
        "OFFICE OF THE CLERK\nCLERK 500 S. EXAMPLE PLACE,\nSuite 115\n"
        "SPRINGFIELD, ST 00000\nOctober 15, 2025\nMr. John Roe\n"
        "1000 Brook\u2019s Lane\nSuite 12\nSpringfield, IL 62701\nNo. 00-00000\n"
    )
    text = "x" * (2 * documents_module.OPENING_WINDOW_CHARS) + "\n" + letter

    scrubbed = scrub_contact_details(text)

    lines = scrubbed.text.split("\n")[-11:]
    assert (
        lines
        == [
            "OFFICE OF THE CLERK",
            # The clerk's block, a street address in capitals with a city line
            # below it, is withheld as any other mailing block is.
            f"CLERK {CONTACT_PLACEHOLDER},",
            CONTACT_PLACEHOLDER,
            CONTACT_PLACEHOLDER,
            "October 15, 2025",
            "Mr. John Roe",
            CONTACT_PLACEHOLDER,
            CONTACT_PLACEHOLDER,
            CONTACT_PLACEHOLDER,
            "No. 00-00000",
            "",
        ][-11:]
    )
    assert scrubbed.replacements == 6


@pytest.mark.parametrize("apostrophe", ["'", "\u2019"])
def test_a_street_name_with_an_apostrophe_is_withheld(apostrophe: str) -> None:
    text = f"Jane Doe\n12 O{apostrophe}Malley{apostrophe}s Way\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\nQUESTION PRESENTED\n"


@pytest.mark.parametrize(
    "block",
    [
        "88 N. QUAIL HOLLOW CIRCLE, STE. 4\nRIVERTON NV 89000",
        "12 ASPEN DR., # 3\nHILLTOWN, N.J. 07000",
        "1000 MAPLE STREET\nSUITE 12\nHOUSTON, TX 77002",
        "1234 MAPLE STREET NW\nWASHINGTON, DC 20001",
    ],
)
def test_a_capitals_mailing_block_past_the_opening_is_withheld(block: str) -> None:
    text = "x" * (2 * documents_module.OPENING_WINDOW_CHARS) + "\nJOHN ROE\n" + block + "\n"

    scrubbed = scrub_contact_details(text)
    scrubbed_tail = scrubbed.text.split("\n")[-(block.count("\n") + 2) :]

    # A compass quadrant after the street stays, as it does on the opening.
    assert [line.removesuffix(" NW") for line in scrubbed_tail] == [CONTACT_PLACEHOLDER] * (
        block.count("\n") + 1
    ) + [""]


def test_a_capitals_street_past_the_opening_without_a_city_line_is_left_alone() -> None:
    text = "x" * (2 * documents_module.OPENING_WINDOW_CHARS) + "\n1000 MAPLE STREET\nNEXT\n"

    assert scrub_contact_details(text).text == text


@pytest.mark.parametrize(
    "between",
    [
        # A unit line under something that is not a withheld street.
        "Jane Doe\nSuite 200\nHouston, TX 77002\n",
        # A line that only opens like a unit.
        "1234 Maple Street\nRoom 5 was empty\nHouston, TX 77002\n",
        # A word that only opens with a unit word.
        "1234 Maple Street\nNotes\nHouston, TX 77002\n",
    ],
)
def test_a_unit_line_outside_a_mailing_block_is_left_alone(between: str) -> None:
    scrubbed = scrub_contact_details(between)

    assert scrubbed.text.endswith("\nHouston, TX 77002\n")


def test_a_mailing_block_with_crlf_line_ends_is_withheld_line_by_line() -> None:
    text = _ABBREVIATED_COVER.replace("\n", "\r\n")

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == _WITHHELD_COVER.replace("\n", "\r\n")
    assert scrubbed.replacements == 2


@pytest.mark.parametrize(
    "text",
    [
        "Word" + " " * 150_000 + "x\n",
        "1 Ab Dr" + " " * 150_000 + "\n",
        "1234 Maple St" + " " * 150_000 + "\nx",
        "x" * 7_000 + "\n1234 MAPLE STREET" + " " * 150_000 + "\nx",
        "1234 Maple Street\nSuite" + " " * 150_000 + "1\nx",
        "1 AB DR," + " " * 150_000 + "#1\nx",
    ],
    ids=["city-line", "abbreviated-street", "street-unit", "capitals-block", "unit-line", "hash"],
)
def test_the_mailing_block_shapes_scan_a_run_of_blanks_in_linear_time(text: str) -> None:
    # A blank run at the document cap that is not a city line fails in one pass.
    start = time.perf_counter()
    scrub_contact_details(text)

    assert time.perf_counter() - start < 5.0


def test_the_city_line_below_a_withheld_address_value_is_withheld() -> None:
    text = "Jane Doe\n2661 FM 2054\nTennessee Colony, TX 75884\n"

    scrubbed = scrub_contact_details(text, ("2661 FM 2054",))

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\n{CONTACT_PLACEHOLDER}\n"


@pytest.mark.parametrize(
    "city",
    [
        # A two-word city, the state spelled out, a ZIP+4 and a scan's stray mark.
        "Cedar Hollow, Vermont 05999-0001 ?",
        "Cedar Hollow, VT 05999 . _",
        "CEDAR HOLLOW, NEW HAMPSHIRE 03999-0001 -",
        # A comma between the state and the ZIP code, and the `+4` as a scan
        # or a filer's own typing sets it off.
        "Cedar Hollow, Vermont, 05999",
        "Cedar Hollow, VT. 05999 - 0001",
        "Cedar Hollow, VT., 05999",
        "Cedar Hollow, VT 05999\u20190001",
        "Cedar Hollow, VT 05999*0001",
        # A mark the scan set before the city.
        "\u25a0 Cedar Hollow, VT 05999",
    ],
)
def test_the_city_line_is_withheld_with_scan_marks_after_its_zip_code(city: str) -> None:
    text = f"Jane Doe\n1234 Maple Street\n{city}\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (
        f"Jane Doe\n{CONTACT_PLACEHOLDER}\n{CONTACT_PLACEHOLDER}\nQUESTION PRESENTED\n"
    )
    assert scrubbed.replacements == 2
    assert scrubbed.clean


@pytest.mark.parametrize(
    "below",
    [
        # A word after the ZIP code and a lower-case city are each past the
        # scrub's city-line shapes.
        "Cedar Hollow, Vermont 05999-0001 USA",
        "cedar hollow, vermont 05999 - 0001",
        "Suite 12\nCedar Hollow Vermont 05999 Tel",
    ],
)
def test_a_postal_code_line_left_below_a_withheld_line_is_a_residual(below: str) -> None:
    text = f"Jane Doe\n1234 Maple Street\n{below}\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\n{below}\nQUESTION PRESENTED\n"
    assert [name for name, _ in documents_module.contact_residual_matches(scrubbed.text)] == [
        "city-line"
    ]
    assert scrubbed.residuals == 1
    assert not scrubbed.clean


def test_a_postal_code_line_below_a_street_line_ending_on_a_quadrant_is_a_residual() -> None:
    text = "Jane Doe\n1234 Maple Street, N.E.\nCedar Hollow, VT 05999 USA\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}, N.E.\nCedar Hollow, VT 05999 USA\n"
    assert scrubbed.residuals == 1


@pytest.mark.parametrize(
    "below",
    [
        # The city line the scrub leaves below a telephone number on purpose.
        "Houston, TX 77002",
        # A docket number and a five-digit figure with no state before it.
        "No. 23-12345",
        "Petitioner paid 12345 dollars",
        # Two capitals that are no state's postal code.
        "See 42 US 12345 (1990)",
    ],
)
def test_a_line_below_a_withheld_line_that_is_no_postal_code_line_is_no_residual(
    below: str,
) -> None:
    text = f"Jane Doe\n(713) 555-0147\n{below}\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\n{below}\nQUESTION PRESENTED\n"
    assert scrubbed.residuals == 0


def test_the_postal_code_residual_scans_state_dense_lines_in_linear_time() -> None:
    line = "A.B. Texas NY " * 6
    text = f"{CONTACT_PLACEHOLDER}\n{line}\n" * 4_000
    start = time.perf_counter()
    documents_module.residual_shape_matches(text)

    assert time.perf_counter() - start < 5.0


@pytest.mark.parametrize(
    ("street", "gap"),
    [
        ("1234 Maple Street", "\n\n"),
        ("1234 Maple Street", "\n\n\n"),
        ("1234 Maple Street", "\r\n \t\r\n"),
        ("1 First Street, N.E.", "\n\n"),
        ("P.O. Box 4417", "\n\n"),
    ],
)
def test_the_city_line_of_a_double_spaced_mailing_block_is_withheld(street: str, gap: str) -> None:
    # A double-spaced signature block sets a blank line between its lines.
    text = f"Jane Doe{gap}{street}{gap}Cedar Hollow, VT 05999{gap}QUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    lines = [line for line in scrubbed.text.splitlines() if line.strip()]
    assert lines[1].startswith(CONTACT_PLACEHOLDER)
    assert lines[2:] == [CONTACT_PLACEHOLDER, "QUESTION PRESENTED"]
    assert scrubbed.text.count(gap) == 3
    assert scrubbed.replacements == 2
    assert scrubbed.residuals == 0


def test_the_unit_line_of_a_double_spaced_mailing_block_is_withheld_with_its_city_line() -> None:
    text = "Jane Doe\n\n1234 Maple Street\n\nSuite 12\n\nCedar Hollow, VT 05999\n\nx\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == "Jane Doe\n\n" + f"{CONTACT_PLACEHOLDER}\n\n" * 3 + "x\n"
    assert scrubbed.replacements == 3


def test_a_double_spaced_mailing_block_opening_the_text_with_crlf_line_ends_is_withheld() -> None:
    text = "1234 Maple Street\r\n\r\n\r\nSuite 12\r\n\r\n\r\nCedar Hollow, VT 05999"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == "\r\n\r\n\r\n".join([CONTACT_PLACEHOLDER] * 3)


@pytest.mark.parametrize(
    "above",
    [
        # No withheld line above it: a court's own address, double-spaced.
        "Office of the Clerk\n\nCedar County Courthouse\n\n",
        # A line of anything else between the street line and the city line.
        "1234 Maple Street\n\nCedar County Courthouse\n\n",
        "1234 Maple Street\nRoom 5 was empty\n\n",
        # More blank lines than one block holds.
        "1234 Maple Street" + "\n" * (documents_module.MAILING_BLOCK_BLANK_LINES + 2),
        # A unit line that is not under a withheld line.
        "Jane Doe\n\nSuite 200\n\n",
        # A caption's docket number, which reads as a unit only where no
        # blank line sits beside it.
        "1234 Maple Street\n\nNo. 24-5678\n\n",
        "1234 Maple Street\nNo. 24-5678\n\n",
        # A page break between the two lines.
        "1234 Maple Street\n\f\n",
        # Nothing above it at all.
        "\n\n",
        # A telephone number, below which a city line is left on purpose.
        "(713) 555-0147\n\n",
    ],
)
def test_a_blank_separated_city_line_outside_a_mailing_block_is_left_alone(above: str) -> None:
    text = f"{above}Cedar Hollow, VT 05999\n\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text.endswith("Cedar Hollow, VT 05999\n\nQUESTION PRESENTED\n")
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    "below",
    [
        "\nCedar Hollow, Vermont 05999-0001 USA",
        "\n\ncedar hollow, vermont 05999 - 0001",
        "\nSuite 12\n\nCedar Hollow Vermont 05999 Tel",
    ],
)
def test_a_postal_code_line_left_below_blank_lines_under_a_withheld_line_is_a_residual(
    below: str,
) -> None:
    text = f"Jane Doe\n\n1234 Maple Street\n{below}\n\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text.replace("1234 Maple Street", CONTACT_PLACEHOLDER)
    assert [name for name, _ in documents_module.contact_residual_matches(scrubbed.text)] == [
        "city-line"
    ]
    assert scrubbed.residuals == 1


@pytest.mark.parametrize(
    "below",
    [
        # Past the block's gap.
        "\n" * (documents_module.MAILING_BLOCK_BLANK_LINES + 1) + "Cedar Hollow, VT 05999 USA",
        # A line of anything else in between.
        "\nQUESTION PRESENTED\n\nCedar Hollow, VT 05999 USA",
        # No postal-code line at all.
        "\nPetitioner paid 12345 dollars",
    ],
)
def test_a_line_past_the_gap_under_a_withheld_line_is_no_residual(below: str) -> None:
    text = f"Jane Doe\n\n1234 Maple Street\n{below}\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text.replace("1234 Maple Street", CONTACT_PLACEHOLDER)
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    "address",
    [
        "1234 Maple Street, Cedar Hollow, VT 05999",
        # A unit in words the unit list does not hold, named by its number.
        "1234 Maple Street, Lot 52, Cedar Hollow, VT 05999",
        "1234 Maple Street Space 14 Cedar Hollow VT 05999",
        "1234 Maple Street, #52, Cedar Hollow, Vermont 05999-0001",
        # A unit the street shape takes itself, and a compass quadrant.
        "1234 Maple Street, Apt 4B, Cedar Hollow, VT 05999",
        "1234 Maple Street, N.E., Lot 52, Cedar Hollow, VT. 05999",
        "P.O. Box 4417, Cedar Hollow, VT 05999",
        "1234 Maple Street, 12th Floor, Cedar Hollow, VT 05999",
        "P.O. BOX 4417, CAPITOL STATION, CEDAR HOLLOW, VERMONT 05999",
        # A box named by its initials, with the city, state and ZIP behind it.
        "POB 441712, CEDAR HOLLOW, VT 05999",
        # A state as initials behind a quadrant, and a city opening on a
        # compass letter.
        "1234 Maple Ave., N.W., Washington, D. C. 20530-0001",
        "1234 Maple Street, N. Cedar Hollow, VT 05999",
    ],
)
def test_an_address_written_on_one_line_is_withheld_whole(address: str) -> None:
    text = f"Jane Doe\n{address}\n\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\n\nQUESTION PRESENTED\n"
    assert scrubbed.replacements == 1
    assert scrubbed.residuals == 0


def test_the_rest_of_a_one_line_address_behind_an_address_value_is_withheld() -> None:
    # The docket's value holds the street alone, in a spelling the shape pass
    # does not read; the filing sets the unit, city, state and ZIP after it.
    text = "Jane Doe\n1234 maple dr, Lot 52, Cedar Hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text, ("1234 Maple Drive",))

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\n"
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    "line",
    ["POB 441712", "P.O.B. 441712", "P. O. B. #441712", "pob441712", "P0B 441-712"],
)
def test_the_value_pass_reads_a_box_value_under_its_initials(line: str) -> None:
    # The docket spells the box out; the filing abbreviates it to its initials.
    text = f"Jane Doe\n{line}\nfiled it\n"

    scrubbed = scrub_contact_details(text, ("P.O. Box 441712",), shape=False)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\nfiled it\n"
    assert scrubbed.replacements == 1


@pytest.mark.parametrize(
    "line",
    [
        # Another box's number, the number inside a longer one, and initials
        # that only open a longer word.
        "POB 441713",
        "POB 4417129",
        "POBA 441712",
        "the POB was empty",
    ],
)
def test_the_value_pass_reads_a_box_value_under_its_initials_by_its_number_alone(
    line: str,
) -> None:
    text = f"Jane Doe\n{line}\n"

    scrubbed = scrub_contact_details(text, ("P.O. Box 441712",), shape=False)

    assert scrubbed.text == text
    assert scrubbed.replacements == 0


@pytest.mark.parametrize(
    ("value", "line"),
    [
        # A number below the floor, initials set apart as a list, and a value
        # that only opens like a box.
        ("Post Office Box 7", "see p. 0b 7 of the record"),
        ("PO Box 441", "POB 441"),
        ("P.O. Box 441712", "Exhibits P, O, B 441712"),
        ("Box Elder Road 1200", "POB Elder Road 1200"),
        ("PO Boxwood Lane 1200", "POB 1200"),
    ],
)
def test_the_value_pass_adds_no_initials_reading_below_its_floor_or_off_a_box(
    value: str, line: str
) -> None:
    scrubbed = scrub_contact_details(f"Jane Doe\n{line}\n", (value,), shape=False)

    assert scrubbed.text == f"Jane Doe\n{line}\n"


def test_a_box_value_that_goes_on_to_its_city_is_read_under_its_initials_by_the_number() -> None:
    text = "Jane Doe\nPOB 4417\nfiled it\n"

    scrubbed = scrub_contact_details(text, ("PO Box 4417, Cedar Hollow, VT 05999",), shape=False)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\nfiled it\n"


def test_a_box_by_its_initials_takes_nothing_from_a_box_spelled_out_behind_it() -> None:
    # The initials pattern is matched beside the box pattern, never in its
    # place, so a box the scrub withheld without it is withheld with it.
    text = "see POB 1987-Box 4417, Cedar Hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"see {CONTACT_PLACEHOLDER}\n"
    assert scrubbed.residuals == 0


def test_a_box_value_under_its_initials_takes_its_one_line_tail_with_it() -> None:
    text = "Jane Doe\nPOB 441712, CEDAR HOLLOW, VT 05999\n\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text, ("P.O. Box 441712",))

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\n\nQUESTION PRESENTED\n"
    assert scrubbed.replacements == 1
    assert scrubbed.passes == ("value", "shape")
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    "box",
    [
        "pob #4417",
        "P O B 4417",
        "P, O. B: 4417",
        "P-O-B 4417",
        "POB No. 4417",
        "POB - 4417",
        "POB, 4417",
    ],
)
def test_a_box_named_by_its_initials_is_a_residual_shape(box: str) -> None:
    # None of these spellings is withheld, so each is what the detector is for.
    scrubbed = scrub_contact_details(f"Jane Doe\n{box}\n")

    assert scrubbed.replacements == 0
    assert [name for name, _ in documents_module.contact_residual_matches(scrubbed.text)] == ["box"]


@pytest.mark.parametrize("line", ["the POB was empty", "POBA 12", "stop ob 12", "pp. 0-12"])
def test_initials_that_name_no_numbered_box_are_no_residual(line: str) -> None:
    assert documents_module.contact_residuals(f"Jane Doe\n{line}\n") == 0


def test_a_one_line_address_behind_a_value_broken_across_lines_keeps_its_line_count() -> None:
    text = "lives at 1234 Maple\nDrive, Lot 52, Cedar Hollow, VT 05999\nnext\n"

    scrubbed = scrub_contact_details(text, ("1234 Maple Drive",))

    assert scrubbed.text == f"lives at {CONTACT_PLACEHOLDER}\n\nnext\n"
    assert scrubbed.replacements == 1


def test_the_value_pass_alone_takes_no_one_line_tail() -> None:
    text = "Jane Doe\n1234 Maple Street, Cedar Hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text, ("1234 Maple Street",), shape=False)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}, Cedar Hollow, VT 05999\n"


@pytest.mark.parametrize(
    ("after", "kept"),
    [
        (", by mail.", ", by mail."),
        # A sentence ending on the ZIP code keeps the number opening the next.
        (". 2019 was the year.", ". 2019 was the year."),
        # A telephone number after it is a detail of its own.
        (" (802) 555-0147", f" {CONTACT_PLACEHOLDER}"),
    ],
)
def test_a_line_keeps_what_follows_a_one_line_address(after: str, kept: str) -> None:
    text = f"She was served at 1234 Maple Street, Cedar Hollow, VT 05999{after}\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"She was served at {CONTACT_PLACEHOLDER}{kept}\n"
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    "tail",
    [
        # Two capitals that are no postal code.
        ", See RE 12345 and following.",
        # The ZIP code on the next line, and a page break before the city.
        ", Cedar Hollow, VT\n05999",
        ",\x0cCedar Hollow, VT 05999",
    ],
)
def test_a_tail_the_one_line_shape_does_not_read_is_left(tail: str) -> None:
    text = f"She lived at 1234 Maple Street{tail}\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text.replace("1234 Maple Street", CONTACT_PLACEHOLDER)


@pytest.mark.parametrize(
    "debris",
    [
        # The stray characters a scan sets behind a street address.
        " 9 Ab 9 ( XYZabcde 9ABCDEFg",
        " ~~ |",
        # A unit in a word the unit list does not hold, and a sentence that
        # runs on to the end of the line.
        ", Lot 52",
        " until she moved to",
    ],
)
@pytest.mark.parametrize("address", ["1234 Maple Street", "P.O. Box 4417", "POB 4417"])
def test_the_city_line_below_a_line_holding_a_withheld_address_is_withheld(
    address: str, debris: str
) -> None:
    text = f"Jane Doe\n{address}{debris}\nCedar Hollow, VT 05999\nPetitioner\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (
        f"Jane Doe\n{CONTACT_PLACEHOLDER}{debris}\n{CONTACT_PLACEHOLDER}\nPetitioner\n"
    )
    assert scrubbed.replacements == 2
    assert scrubbed.residuals == 0


def test_the_city_line_below_an_address_value_with_scan_debris_is_withheld() -> None:
    # The value pass withholds the street; the line does not end on it.
    text = "Jane Doe\n12345 Oak Ridge Ln 9 Ab 9 ( XYZabcde\nCedar Hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text, ("12345 Oak Ridge Lane",))

    assert scrubbed.text == (
        f"Jane Doe\n{CONTACT_PLACEHOLDER} 9 Ab 9 ( XYZabcde\n{CONTACT_PLACEHOLDER}\n"
    )
    assert scrubbed.passes == ("value", "shape")
    assert scrubbed.residuals == 0


def test_a_block_with_scan_debris_on_its_street_line_is_read_past_blank_and_unit_lines() -> None:
    text = "Jane Doe\n1234 Maple Street ~ |\n\nSuite 12\n\nCedar Hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (
        f"Jane Doe\n{CONTACT_PLACEHOLDER} ~ |\n\n{CONTACT_PLACEHOLDER}\n\n{CONTACT_PLACEHOLDER}\n"
    )


@pytest.mark.parametrize(
    "above",
    [
        # A withheld telephone number or email with words behind it, a line
        # with no detail on it, and a street two lines up with prose between.
        "Tel. (802) 555-0147 evenings",
        "jane.doe@example.com (preferred)",
        "Clerk of the Court",
        "1234 Maple Street\nwas where she lived, not",
    ],
)
def test_the_city_line_below_a_line_holding_no_withheld_address_is_left(above: str) -> None:
    text = f"Jane Doe\n{above}\nCedar Hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text.endswith("\nCedar Hollow, VT 05999\n")


def test_a_street_line_with_scan_debris_leaves_the_line_below_that_is_no_city_line() -> None:
    text = "Jane Doe\n1234 Maple Street ~ |\nappeals from the judgment below.\n"

    scrubbed = scrub_contact_details(text)

    assert (
        scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER} ~ |\nappeals from the judgment below.\n"
    )
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    "below",
    [
        # A word after the ZIP code, and a city in lower case: lines the
        # scrub's city-line shape does not read.
        "Cedar Hollow, VT 05999 USA",
        "cedar hollow, VT 05999",
    ],
)
def test_a_postal_code_line_below_a_withheld_line_with_scan_debris_is_a_residual(
    below: str,
) -> None:
    text = f"Jane Doe\n1234 Maple Street ~ | 9Ab\n{below}\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER} ~ | 9Ab\n{below}\n"
    assert [name for name, _ in documents_module.contact_residual_matches(scrubbed.text)] == [
        "city-line"
    ]


@pytest.mark.parametrize(("rest", "counted"), [(120, 1), (121, 0)])
def test_the_rest_of_a_placeholder_line_is_read_to_a_bounded_length(
    rest: int, counted: int
) -> None:
    text = f"{CONTACT_PLACEHOLDER}{'x' * rest}\ncedar hollow, VT 05999\n"

    assert documents_module.contact_residuals(text) == counted


def test_a_postal_code_line_below_a_line_holding_two_placeholders_is_counted_once() -> None:
    text = f"{CONTACT_PLACEHOLDER} and {CONTACT_PLACEHOLDER} x\ncedar hollow, VT 05999\n"

    assert documents_module.contact_residuals(text) == 1


def test_the_city_line_below_a_street_line_with_scan_debris_and_a_crlf_is_withheld() -> None:
    text = "Jane Doe\r\n1234 Maple Street ~ |\r\nCedar Hollow, VT 05999\r\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (f"Jane Doe\r\n{CONTACT_PLACEHOLDER} ~ |\r\n{CONTACT_PLACEHOLDER}\r\n")


@pytest.mark.parametrize(
    ("street_line", "below", "kept"),
    [
        # A service list in two columns read across them: the line below the
        # filer's street opens on the other column's words.
        (
            "Pat Roe Counsel 1234 Maple Street VT",
            "Office Annex B - Elm Fork, NH Cedar Hollow, VT 05999",
            "Office Annex B - Elm Fork, ",
        ),
        ("1234 Maple Street", "Clerk of the Court; Cedar Hollow, VT 05999", "Clerk of the Court; "),
        # A second comma in the city: the words behind it are the city read.
        ("1234 Maple Street", "Cedar Hollow, Upper Township, VT 05999", "Cedar Hollow, "),
        (
            "P.O. Box 4417",
            "served by mail on Cedar Hollow, Vermont 05999-1234 .",
            "served by mail on ",
        ),
        ("POB 4417", "respondent's counsel, at Cedar Hollow VT 05999", "respondent's counsel, at "),
    ],
)
def test_a_city_and_zip_code_ending_the_line_below_a_withheld_address_are_withheld(
    street_line: str, below: str, kept: str
) -> None:
    text = f"Jane Doe\n{street_line}\n{below}\nPetitioner\n"

    scrubbed = scrub_contact_details(text)

    # The marks a scan sets behind the ZIP code stay where they are.
    marks = below[len(below.rstrip(" .")) :]
    assert scrubbed.text.split("\n")[2] == f"{kept}{CONTACT_PLACEHOLDER}{marks}"
    assert scrubbed.text.endswith("\nPetitioner\n")
    assert scrubbed.replacements == 2
    assert scrubbed.residuals == 0


def test_both_columns_city_lines_read_across_onto_one_line_are_withheld() -> None:
    text = (
        "Jane Doe Pat Roe\n1234 Maple Street 77 Birch Avenue\n"
        "Cedar Hollow, VT 05999  Elm Fork, NH 03999\nPetitioner Respondent\n"
    )

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text.split("\n")[2] == f"{CONTACT_PLACEHOLDER}  {CONTACT_PLACEHOLDER}"
    assert scrubbed.residuals == 0


@pytest.mark.parametrize("unit", ["Suite 4800", "# 12B,", "Lot 52", "12th Floor,"])
def test_a_unit_opening_the_line_of_a_wrapped_address_is_withheld_with_its_city(unit: str) -> None:
    text = f"Jane Doe, 1234 Maple Street,\n{unit} Cedar Hollow, VT 05999\nPetitioner\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (
        f"Jane Doe, {CONTACT_PLACEHOLDER},\n{CONTACT_PLACEHOLDER}\nPetitioner\n"
    )


def test_a_pleading_line_number_before_a_city_ending_its_line_is_kept() -> None:
    text = "14 P.O. Box 4417\n15 Cedar Hollow, VT 05999\n16 Petitioner\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (f"14 {CONTACT_PLACEHOLDER}\n15 {CONTACT_PLACEHOLDER}\n16 Petitioner\n")


@pytest.mark.parametrize(
    ("below", "left"),
    [
        # A city the line-end reading does not take, set far before the one
        # it does: its state and ZIP code go, so no postal code stays on the
        # line for the detector to miss behind the placeholder.
        (
            "cedar hollow, VT 05999                    Elm Fork, NH 03999",
            f"cedar hollow, {CONTACT_PLACEHOLDER}                    {CONTACT_PLACEHOLDER}",
        ),
        (
            "San Jos\u00e9, CA 95112                  Elm Fork, NH 03999",
            f"San Jos\u00e9, {CONTACT_PLACEHOLDER}                  {CONTACT_PLACEHOLDER}",
        ),
    ],
)
def test_a_state_and_zip_code_left_before_a_line_ending_city_are_withheld(
    below: str, left: str
) -> None:
    text = f"Jane Doe\n1234 Maple Street\n{below}\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\n{left}\n"
    assert scrubbed.residuals == 0


def test_a_city_and_zip_code_ending_a_line_are_withheld_past_a_blank_line_and_a_crlf() -> None:
    text = "Jane Doe\r\n1234 Maple Street\r\n\r\nOffice Annex - Cedar Hollow, VT 05999\r\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (
        f"Jane Doe\r\n{CONTACT_PLACEHOLDER}\r\n\r\nOffice Annex - {CONTACT_PLACEHOLDER}\r\n"
    )


def test_a_city_and_zip_code_ending_the_line_below_an_address_value_are_withheld() -> None:
    text = "Jane Doe\n12345 Oak Ridge Ln\nOffice Annex - Cedar Hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text, ("12345 Oak Ridge Lane",))

    assert scrubbed.text == (
        f"Jane Doe\n{CONTACT_PLACEHOLDER}\nOffice Annex - {CONTACT_PLACEHOLDER}\n"
    )


@pytest.mark.parametrize(
    ("above", "below"),
    [
        # No withheld street or box on the line above.
        ("Clerk of the Court", "Office Annex - Cedar Hollow, VT 05999"),
        ("Tel. (802) 555-0147", "Office Annex - Cedar Hollow, VT 05999"),
        # Two capitals that are no postal code, and a reporter's page.
        ("1234 Maple Street", "the panel relied on Roe, 42 US 12345"),
        ("1234 Maple Street", "as held in Cedar Hollow, XQ 05999"),
        # A line of words between the two ends the block.
        ("1234 Maple Street\nwas her address until", "she moved to Cedar Hollow, VT 05999"),
    ],
)
def test_a_city_and_zip_code_ending_a_line_are_left_outside_a_mailing_block(
    above: str, below: str
) -> None:
    text = f"Jane Doe\n{above}\n{below}\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text.endswith(f"\n{below}\n")


def test_a_line_ending_on_a_city_and_zip_code_far_below_a_street_is_left() -> None:
    text = "1234 Maple Street\n\n\n\nOffice Annex - Cedar Hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"{CONTACT_PLACEHOLDER}\n\n\n\nOffice Annex - Cedar Hollow, VT 05999\n"


def test_many_streets_above_long_lines_cost_time_linear_in_the_text() -> None:
    line = "1234 Maple Street\n" + "Word " * 400 + "Cedar Hollow, VT 0599\n"
    text = line * 300
    start = time.perf_counter()

    scrub_contact_details(text)

    assert time.perf_counter() - start < 5.0


@pytest.mark.parametrize(
    "line",
    [
        "To: jdoe example.com",
        "To: jdoe  example.com",
        "To: jdoe\xa0example.com",
        "To: jdoe example .com",
        "To: JDoe Example.Com",
        "To: jdoe example,com",
        # The spellings read before, with the sign in place.
        "To: jdoe@example.com",
        "To: jdoe @example.com",
    ],
)
def test_the_value_pass_reads_an_email_value_whose_at_sign_is_a_blank(line: str) -> None:
    text = f"From: the clerk\n{line}\nSubject: filing\n"

    scrubbed = scrub_contact_details(text, ("jdoe@example.com",), shape=False)

    assert scrubbed.text == f"From: the clerk\nTo: {CONTACT_PLACEHOLDER}\nSubject: filing\n"
    assert scrubbed.replacements == 1


@pytest.mark.parametrize(
    "line",
    [
        # No blank where the sign was, a line break there, another local part
        # or domain, the value inside longer words, and three words with no
        # mark between the domain's labels.
        "To: jdoeexample.com",
        "To: jdoe\nexample.com",
        "To: jroe example.com",
        "To: jdoe example.org",
        "To: xjdoe example.com",
        "To: jdoe example.community",
        "To: jdoe example com",
        # A blank behind the mark, another mark, and four blanks for the sign.
        "To: jdoe example. com",
        "To: jdoe example, com",
        "To: jdoe example-com",
        "To: jdoe    example.com",
        "To: jdoe at example.com",
    ],
)
def test_the_blank_at_sign_reading_keys_on_the_whole_value(line: str) -> None:
    text = f"{line}\n"

    scrubbed = scrub_contact_details(text, ("jdoe@example.com",), shape=False)

    assert scrubbed.text == text
    assert scrubbed.replacements == 0


@pytest.mark.parametrize(
    ("value", "line"),
    [
        # Too few letters and digits in all, a one-letter local part, a
        # domain with no dot, and a firm's name read as three words.
        ("al@ab.io", "al ab.io"),
        ("j@example.com", "j example.com"),
        ("jdoe@localhost", "jdoe localhost"),
        ("bob@jones.law", "Bob Jones Law"),
        # A filer's name in prose, with a mark and a blank before the word
        # the top-level label spells.
        ("bob@jones.law", "Bob Jones, Law Clerk"),
        ("john@smith.co", "John Smith & Co."),
        ("john@smith.co", "John Smith, Co-Petitioner"),
        ("jane@doe.us", "Jane Doe (US citizen)"),
        ("mary@roe.me", "Mary Roe. Me and my"),
    ],
)
def test_the_value_pass_adds_no_blank_at_sign_reading_below_its_floor(
    value: str, line: str
) -> None:
    scrubbed = scrub_contact_details(f"see {line} there\n", (value,), shape=False)

    assert scrubbed.text == f"see {line} there\n"


@pytest.mark.parametrize(
    ("value", "text", "scrubbed_text"),
    [
        # A local part that is also a label of its domain: the blank reading
        # starts ahead of the address and ends inside it.
        ("net@net.net", "net net.net@net.net", CONTACT_PLACEHOLDER),
        (
            "com@example.com",
            "see com example.com@example.com now",
            f"see {CONTACT_PLACEHOLDER} now",
        ),
    ],
)
def test_the_blank_at_sign_reading_takes_nothing_from_the_value_set_beside_it(
    value: str, text: str, scrubbed_text: str
) -> None:
    # The two readings are matched as patterns of their own and merged, so
    # the address with its sign is withheld whole whatever stands before it.
    scrubbed = scrub_contact_details(text, (value,), shape=False)

    assert scrubbed.text == scrubbed_text
    assert scrubbed.replacements == 1


def test_the_shape_pass_reads_no_email_whose_at_sign_is_a_blank() -> None:
    # Without the docket's value the spelling is a word and a web address.
    text = "the notice at uscourts example.com was served\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    "line",
    [
        "Email: jdoe example.com",
        "E-mail address: j.doe mail.example.org",
        "EMAIL : jdoe example.com",
    ],
)
def test_a_labelled_email_whose_at_sign_is_a_blank_is_a_residual_shape(line: str) -> None:
    scrubbed = scrub_contact_details(f"Jane Doe\n{line}\n")

    assert scrubbed.replacements == 0
    assert [name for name, _ in documents_module.contact_residual_matches(scrubbed.text)] == [
        "email"
    ]


@pytest.mark.parametrize(
    "line",
    [
        # No label, no colon behind it, no dotted domain, and a domain on a
        # top-level label the email shapes do not read.
        "To: jdoe example.com",
        "by email from example.com",
        "Email: served on counsel of record",
        "Email: jdoe example.pdf",
        "Email: example.com",
        "Email: see www.supremecourt.gov for the rules",
    ],
)
def test_an_unlabelled_word_and_web_address_is_no_residual(line: str) -> None:
    assert documents_module.contact_residuals(f"Jane Doe\n{line}\n") == 0


@pytest.mark.parametrize(
    "tail",
    [
        # Words between the street and the city.
        ", in the town of Cedar Hollow, VT 05999",
        # A city in lower case.
        ", Lot 52, cedar hollow, Vermont 05999",
        # A second unit.
        ", Lot 52, Bldg 3, Cedar Hollow, VT 05999",
    ],
)
def test_a_postal_code_left_on_a_withheld_line_is_a_residual(tail: str) -> None:
    text = f"Jane Doe\n1234 Maple Street{tail}\n\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text.replace("1234 Maple Street", CONTACT_PLACEHOLDER)
    assert [name for name, _ in documents_module.contact_residual_matches(scrubbed.text)] == [
        "city-line"
    ]
    assert scrubbed.residuals == 1


def test_a_postal_code_behind_a_withheld_telephone_number_is_left_and_counted() -> None:
    # The tail is withheld behind a street address or box alone; the
    # placeholder does not say which detail it stands for, so the detector
    # counts a state and ZIP code behind any of them.
    text = "Jane Doe\n(713) 555-0147, Houston, TX 77002\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}, Houston, TX 77002\n"
    assert scrubbed.residuals == 1


@pytest.mark.parametrize(
    "line",
    [
        # No state and ZIP code behind the withheld street.
        "1234 Maple Street, Lot 52",
        "1234 Maple Street was sold for 12345 dollars",
        # Two capitals that are no state, as a reporter is cited.
        "1234 Maple Street, 42 US 12345",
        # The state and ZIP code stand before the withheld detail.
        "Houston, TX 77002, (713) 555-0147",
        # A code section cited after a withheld detail.
        "(713) 555-0147 see 42 U.S.C. 12101 and the ADA",
    ],
)
def test_a_withheld_line_with_no_postal_code_behind_it_is_no_residual(line: str) -> None:
    scrubbed = scrub_contact_details(f"Jane Doe\n{line}\n")

    assert scrubbed.replacements == 1
    assert scrubbed.text.startswith(f"Jane Doe\n{CONTACT_PLACEHOLDER}") or scrubbed.text.endswith(
        f"{CONTACT_PLACEHOLDER}\n"
    )
    assert scrubbed.residuals == 0


def test_two_withheld_details_before_one_postal_code_count_once() -> None:
    text = "1234 Maple Street; (713) 555-0147; cedar hollow, VT 05999\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (
        f"{CONTACT_PLACEHOLDER}; {CONTACT_PLACEHOLDER}; cedar hollow, VT 05999\n"
    )
    assert scrubbed.residuals == 1


def test_the_one_line_tail_shapes_scan_long_withheld_lines_in_linear_time() -> None:
    line = f"1234 Maple Street, {'Lot 5 ' * 40}{'Cedar ' * 40}\n"
    scrubbed_line = f"{CONTACT_PLACEHOLDER}, {'Cedar Hollow, VT ' * 40}\n"
    start = time.perf_counter()
    scrub_contact_details(line * 2_000)
    documents_module.residual_shape_matches(scrubbed_line * 2_000)

    assert time.perf_counter() - start < 5.0


def test_the_blank_gap_shapes_scan_runs_of_blank_lines_in_linear_time() -> None:
    blanks = (" " * 40 + "\n") * 3
    text = (f"{CONTACT_PLACEHOLDER}\n{blanks}Cedar Hollow, VT 05999\n{blanks}") * 4_000
    start = time.perf_counter()
    scrub_contact_details("1234 Maple Street\n" + text)
    documents_module.residual_shape_matches(text)

    assert time.perf_counter() - start < 5.0


@pytest.mark.parametrize(
    "address",
    [
        # The sign read as a letter or two, or dropped; the dot kept, dropped
        # or read as a comma.
        "jdoe7Ogmail.com",
        "jane.doeQgmail.com",
        "jdoeffiyahoo.com",
        "JDOEHOTMAIL.COM",
        "jdoe7gmailcom",
        "jane_doecomcast,net",
        "jdoeiaaol.com",
    ],
)
def test_an_address_on_a_mail_provider_with_its_sign_lost_is_withheld_anywhere(
    address: str,
) -> None:
    text = f"The clerk wrote to <{address}> on the day the order issued.\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text.replace(address, CONTACT_PLACEHOLDER)
    assert scrubbed.replacements == 1


@pytest.mark.parametrize(
    "line",
    [
        # A web address on a provider's domain, a subdomain of one, and words
        # that end as a provider's name and a label do.
        "see https://mail.yahoo.com/d/folders/1 (last visited May 1)",
        "see www.gmail.com and finance.yahoo.com/news for the report",
        "printed from outlook.live.com/mail/0/inbox on that day",
        "the Whatcom County court and the telecom carrier",
        "Roe v. Yahoo.com, Inc., and Doe v. Hotmail.com",
        "a gmail.com account and an aol.com account",
        "quoting //x.example/jdoegmail.com/page",
    ],
)
def test_a_provider_domain_that_is_no_signless_address_is_left(line: str) -> None:
    text = f"{line}\n"

    assert scrub_contact_details(text).text == text


@pytest.mark.parametrize(("run", "withheld"), [(64, True), (65, False)])
def test_a_run_longer_than_a_local_part_before_a_provider_domain_is_left(
    run: int, withheld: bool
) -> None:
    text = f"{'a' * run}gmail.com\n"

    assert (scrub_contact_details(text).text != text) is withheld


@pytest.mark.parametrize("label", ["Email:", "E-mail:", "mailto:"])
def test_a_signless_address_set_hard_behind_a_label_and_its_colon_is_withheld(label: str) -> None:
    text = f"{label}jdoe7Ogmail.com\n"

    assert scrub_contact_details(text).text == f"{label}{CONTACT_PLACEHOLDER}\n"


_WITHHELD_BLOCK = "Jane Doe\n1234 Maple Street\nCedar Hollow, VT 05999\n(802) 555-0147\n"
_WITHHELD_BLOCK_SCRUBBED = "Jane Doe\n" + f"{CONTACT_PLACEHOLDER}\n" * 3


@pytest.mark.parametrize(
    ("line", "kept"),
    [
        ("\u00bbjdoe7dopmiailcom", "\u00bb{}"),
        ("jdoe7examplecom", "{}"),
        ("janedoeatexamplecom", "{}"),
        ("jdoe.example.org", "{}"),
        ("  JaneDoeLaw.com .", "  {} ."),
    ],
)
@pytest.mark.parametrize("gap", ["", "\n", "\n\u2014\n\n", "_\n"])
def test_a_one_word_line_ending_on_a_mail_label_under_a_withheld_block_is_withheld(
    line: str, kept: str, gap: str
) -> None:
    text = f"{_WITHHELD_BLOCK}{gap}{line}\n\nRequest for oral argument\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == (
        f"{_WITHHELD_BLOCK_SCRUBBED}{gap}{kept.format(CONTACT_PLACEHOLDER)}"
        "\n\nRequest for oral argument\n"
    )
    assert scrubbed.replacements == 4


@pytest.mark.parametrize(
    "line",
    [
        # A word of prose, a short undotted word, a web address by its
        # opening, and two words.
        "Internet",
        "telecom",
        "Intercom",
        "www.janedoelaw.com",
        "see janedoelaw.com",
    ],
)
def test_a_line_under_a_withheld_block_that_is_no_address_word_is_left(line: str) -> None:
    text = f"{_WITHHELD_BLOCK}{line}\n"

    assert scrub_contact_details(text).text == f"{_WITHHELD_BLOCK_SCRUBBED}{line}\n"


@pytest.mark.parametrize(
    "above",
    [
        # No withheld line above; a withheld detail with words beside it; a
        # line of words between; and a gap past the block's reach.
        "Jane Doe\nPetitioner\n",
        "Jane Doe\nTel. (802) 555-0147 evenings\n",
        "Jane Doe\nreached at (802) 555-0147\n",
        f"{_WITHHELD_BLOCK}Petitioner, pro se\n",
        f"{_WITHHELD_BLOCK}\n\n\n\n\n",
    ],
)
def test_a_one_word_line_outside_a_withheld_block_is_left(above: str) -> None:
    text = f"{above}jdoe7examplecom\n"

    assert scrub_contact_details(text).text.endswith("jdoe7examplecom\n")


@pytest.mark.parametrize("label", ["Tel. ", "Phone: ", "telephone ", "Fax # "])
def test_a_one_word_line_under_a_labelled_withheld_line_is_withheld(label: str) -> None:
    text = f"Jane Doe\n{label}(802) 555-0147\njdoe7examplecom\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{label}{CONTACT_PLACEHOLDER}\n{CONTACT_PLACEHOLDER}\n"


@pytest.mark.parametrize(("gap", "withheld"), [(4, True), (5, False)])
def test_the_gap_above_a_one_word_line_is_bounded(gap: int, withheld: bool) -> None:
    text = f"(802) 555-0147\r\n{'\r\n' * gap}jdoe7examplecom"

    assert scrub_contact_details(text).text.endswith(
        CONTACT_PLACEHOLDER if withheld else "jdoe7examplecom"
    )


def test_many_withheld_lines_above_one_word_lines_cost_time_linear_in_the_text() -> None:
    text = "(802) 555-0147\n-\n-\n-\n-\njdoe7examplecom\n" * 40_000
    start = time.perf_counter()

    scrub_contact_details(text)

    assert time.perf_counter() - start < 10.0


def test_the_signless_email_readings_cost_time_linear_in_the_text() -> None:
    text = ("x" * 60 + "gmail.com " + "jdoe7examplecom\n" + "-\n" * 6) * 4_000
    start = time.perf_counter()

    scrub_contact_details("1234 Maple Street\n" + text)

    assert time.perf_counter() - start < 5.0


def test_a_sentence_running_on_after_five_digits_is_no_city_line() -> None:
    # A `Ct` line is an address only above a city line, and a line that goes
    # on in words after its five digits is not one.
    text = "see 141 Foo Ct.\nBar, Ohio 12345 was the figure the panel used.\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text
    assert scrubbed.residuals == 0


def test_the_city_line_below_a_telephone_number_is_left_alone() -> None:
    text = "Jane Doe\n(713) 555-0147\nHouston, TX 77002\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == f"Jane Doe\n{CONTACT_PLACEHOLDER}\nHouston, TX 77002\n"


def test_a_mailing_block_the_scrub_leaves_is_a_residual() -> None:
    # A street name in lower case is out of the shape pass's reach; with the
    # city line below it, the block still counts against a clean pass.
    text = _ABBREVIATED_COVER.replace("Bramblewood", "bramblewood")

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text
    assert [name for name, _ in documents_module.contact_residual_matches(text)] == ["street"]
    assert scrubbed.residuals == 1
    assert not scrubbed.clean


def test_an_ohio_reporter_citation_opening_a_line_is_not_a_residual() -> None:
    text = "Jane Doe, Petitioner Pro Se\n123 Ohio St. 3d 456 (2010).\n\nQUESTION PRESENTED\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.text == text
    assert scrubbed.residuals == 0


@pytest.mark.parametrize(
    "text",
    [
        # A long run of address characters ending on a sign with no domain.
        "a.b." * 37_500 + "@",
        # A sign before a long run of hyphenated domain characters, no dot.
        "a@" + "a-" * 74_999,
        "a-" * 74_999 + "@",
    ],
    ids=["dotted-local-part", "hyphenated-domain", "hyphenated-local-part"],
)
def test_the_email_shape_scans_a_hostile_document_in_linear_time(text: str) -> None:
    # One garbled filing at the document cap must not stall a cell's provisioning.
    start = time.perf_counter()
    scrub_contact_details(text)

    assert time.perf_counter() - start < 5.0


def test_a_residual_in_the_middle_of_a_document_is_not_read() -> None:
    window = documents_module.OPENING_WINDOW_CHARS
    text = "x" * window + "\n713/555/0147\n" + "y" * window

    scrubbed = scrub_contact_details(text)

    assert scrubbed.residuals == 0
    assert scrubbed.clean


def test_a_residual_on_the_closing_is_read() -> None:
    # The signature block and a bundled proof of service sit at the end.
    window = documents_module.OPENING_WINDOW_CHARS
    text = "x" * (2 * window) + "\nRespectfully submitted,\n713/555/0147\n"

    scrubbed = scrub_contact_details(text)

    assert scrubbed.residuals == 1
    assert not scrubbed.clean


def test_the_residual_detector_runs_only_where_the_shape_pass_did() -> None:
    # A value-only scrub (an amicus-only docket) stages counsel's filings, whose
    # professional details the shape pass is deliberately not run over.
    scrubbed = scrub_contact_details("Counsel\n713/555/0147\n", ("jd@example.com",), shape=False)

    assert scrubbed.passes == (SCRUB_PASS_VALUE,)
    assert scrubbed.residuals == 0


def test_a_scrubbed_caption_leaves_no_residual() -> None:
    # Placeholders carry none of the residual shapes, so a caption the scrub
    # withheld in full reads clean.
    block = (
        "Jane Doe, Petitioner Pro Se\n"
        + "1234B Maple Rd.\n"
        + "Houston, TX 77002\n"
        + "C713) 555-0147\n"
        + "jane.doe@g mail .com\n"
    )

    scrubbed = scrub_contact_details(block)

    # The street line, the city line below it, the telephone and the email.
    assert scrubbed.replacements == 4
    assert scrubbed.residuals == 0
    assert scrubbed.clean


@pytest.mark.parametrize(
    "survivor",
    [
        # Reporter citations: a pin cite and year after the volume and page.
        "Roe v. Wade, 410 U.S. 113, 153 (1973)",
        # Case numbers run together or split six-and-four.
        "No. 123456/2020",
        "No. 2025550147",
        "Index No. 123456-2020",
        # A party named Lane, a state statute, and a circuit, mid-line.
        "See Smith v. Lane, 123 F.3d 456 (5th Cir. 2019); Fla. St. 123.45",
        # The pin cite written with the sign.
        "He wrote to the clerk @ the Court.",
        "42 U.S.C. § 1983; 28 U.S.C. 1254(1)",
    ],
)
def test_the_residual_detector_leaves_legal_text_alone(survivor: str) -> None:
    assert documents_module.contact_residuals(survivor) == 0


def test_no_scrub_ever_spans_a_line_break() -> None:
    # The structural guarantee, stated as a property rather than as cases: the
    # staged text keeps its line count whatever was withheld from it.
    block = (
        "IN THE SUPREME COURT OF THE UNITED STATES\n"
        + "No. 25-1222\n"
        + "Jane Doe, Petitioner Pro Se\n"
        + "1234 Maple Street, Apt. 4B\n"
        + "Houston, TX 77002\n"
        + "(713) 555-0147\n"
        + "jane.doe@example.com\n"
        + "P.O. Box 4417\n"
    )

    scrubbed = scrub_contact_details(block)

    assert scrubbed.replacements == 5
    assert scrubbed.text.count("\n") == block.count("\n")
    assert [line.strip() == "" for line in scrubbed.text.splitlines()] == [
        line.strip() == "" for line in block.splitlines()
    ]


def test_a_courtlistener_shaped_payload_is_unknown_rather_than_unrepresented() -> None:
    # The snapshots key space holds two payload shapes, and provisioning reads
    # whichever the case has. A CourtListener REST docket carries no counsel
    # blocks anywhere, so it names nobody because it has nowhere to — which is
    # not a reading about representation and must not stage a scrub.
    payload = {
        "id": 305,
        "docket_number": "24-12",
        "docket_entries": [{"id": 1, "description": "Petition for writ of certiorari filed."}],
    }

    assert unrepresented_sides(payload) == ()


def test_one_self_represented_co_petitioner_is_enough_to_scrub() -> None:
    # Any one qualifying block: a docket carrying a represented co-petitioner
    # beside a self-represented one still stages that filer's own details.
    payload = {
        "Petitioner": [
            {"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"},
            {"PartyName": "Jane Doe", "Attorney": "Jane Doe"},
        ]
    }

    assert unrepresented_sides(payload) == ("Petitioner",)


def test_a_party_and_their_own_attorney_compare_equal_in_either_name_order() -> None:
    # The two fields are served from different halves of the record, so a
    # caption-order spelling against a natural-order one must not read as
    # representation — that is the one error direction the scrub is designed
    # against.
    payload = {"Petitioner": [{"PartyName": "Doe, Jane", "Attorney": "Jane Doe"}]}

    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize(
    ("party", "attorney"),
    [
        # The shapes an incarcerated filer's two name fields actually take: a
        # middle name on one side only, an initial against a full middle name,
        # and a middle token missing altogether.
        ("Bryon K. Creech", "Bryon Keith Creech"),
        ("Jess Richard Smith", "Jess R. Smith"),
        ("Terry Lee", "Terry Antonio Lee"),
    ],
)
def test_a_middle_name_on_one_side_does_not_hide_self_representation(
    party: str, attorney: str
) -> None:
    payload = {"Petitioner": [{"PartyName": party, "Attorney": attorney}]}

    assert unrepresented_sides(payload) == ("Petitioner",)


_CAPTIONED_PARTIES = (
    "In re Jane Doe",
    "In re: Jane Doe",
    "IN RE  Jane Q. Doe",
    "In the Matter of Jane Doe",
    "in the matter of: Jane Doe",
    "Ex parte Jane Doe",
    "Ex Parte, Jane Doe",
)


@pytest.mark.parametrize("party", _CAPTIONED_PARTIES)
def test_a_captioned_petitioner_served_as_their_own_attorney_reads_unrepresented(
    party: str,
) -> None:
    # A filer appearing in person on an application or a writ is captioned
    # rather than named, and the attorney field carries the bare name: the
    # caption words are not the first name.
    payload = {
        "Petitioner": [{"PartyName": party, "Attorney": "Jane Doe"}],
        "Respondent": [{"PartyName": "United States", "Attorney": "D. John Sauer"}],
    }

    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize("party", ["In re Richard Roe", "In the Matter of Richard Roe"])
def test_a_captioned_respondent_served_as_their_own_attorney_reads_unrepresented(
    party: str,
) -> None:
    payload = {
        "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
        "Respondent": [{"PartyName": party, "Attorney": "Richard A. Roe"}],
    }

    assert unrepresented_sides(payload) == ("Respondent",)


def test_a_captioned_amicus_in_its_own_name_keys_the_value_pass() -> None:
    payload = {
        "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
        "Other": [
            {
                "PartyName": "Ex parte Jane Scholar",
                "Attorney": "Jane Scholar",
                "Email": "jscholar@law.example.edu",
                "Phone": "(555) 555-0142",
            }
        ],
    }
    sides = unrepresented_sides(payload)

    assert sides == ("Other",)
    assert party_contact_values(payload, sides) == (
        "jscholar@law.example.edu",
        "(555) 555-0142",
    )


@pytest.mark.parametrize(
    ("party", "attorney"),
    [
        # The caption is cut and the names still differ: counsel for the filer.
        ("In re Jane Doe", "Ann Counsel"),
        ("In the Matter of Jane Doe", "Jane Counsel"),
        ("Ex parte Jane Doe", "Mary Doe"),
        # A name that begins with the caption's letters is a name, not a caption.
        ("Inez Doe", "Jane Doe"),
    ],
)
def test_a_caption_does_not_make_a_different_person_read_unrepresented(
    party: str, attorney: str
) -> None:
    payload = {"Petitioner": [{"PartyName": party, "Attorney": attorney}]}

    assert unrepresented_sides(payload) == ()


def test_a_name_beginning_with_the_caption_letters_still_compares_as_itself() -> None:
    payload = {"Petitioner": [{"PartyName": "Inez Doe", "Attorney": "Inez M. Doe"}]}

    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize(
    ("raw", "tokens"),
    [
        ("In re Jane Doe", {"jane", "doe"}),
        ("In re. Doe", {"doe"}),
        ("Ex Parte Young", {"young"}),
        # Whole words only: these begin with the caption's letters and keep them.
        ("Inre Doe", {"inre", "doe"}),
        ("In Rex Doe", {"in", "doe"}),
        ("Inez Doe", {"inez", "doe"}),
        # A caption with no name after it is not cut down to nothing.
        ("In re", {"in", "re"}),
        ("Ex parte", {"ex", "parte"}),
    ],
)
def test_the_caption_cut_takes_whole_leading_words_ahead_of_a_name(
    raw: str, tokens: set[str]
) -> None:
    assert documents_module._comparable_name(raw) == frozenset(tokens)


_TITLED_SELF_FILERS = (
    # A title or honorific ahead of the name, a tail behind it, or both.
    ("Professor Jane Q. Scholar", "Jane Scholar"),
    ("Prof. Jane Scholar", "Jane Q. Scholar"),
    ("Hon. Jane Scholar (Ret.)", "Jane Scholar"),
    ("The Honorable Jane Scholar (ret.)", "Jane Scholar"),
    ("Dr. Jane Scholar", "Jane Scholar"),
    ("Judge Jane Scholar (Retired)", "Jane Scholar"),
    ("Justice Jane Scholar (Ret.)", "Jane Scholar"),
    ("Former Judge Jane Scholar", "Jane Scholar"),
    ("Professor Emeritus Jane Scholar", "Jane Scholar"),
    ("Ms. Jane Scholar", "Jane Scholar"),
    ("Jane Scholar, Professor of Law", "Jane Scholar"),
    ("Jane Scholar, Esq.", "Jane Q. Scholar"),
    ("Jane Scholar, Ph.D.", "Jane Scholar"),
    ("Professor Jane Scholar, et al.", "Jane Scholar"),
    # A joinder: the attorney is one of the people the block names.
    ("Jane Scholar and John Roe", "Jane Scholar"),
    ("John Roe and Jane Scholar", "Jane Q. Scholar"),
    ("John Roe & Jane Scholar", "Jane Scholar"),
    ("Professors John Roe and Jane Scholar", "Jane Scholar"),
    ("Professor Jane Scholar and Example University Law Center", "Jane Scholar"),
    ("Example Institute and Professor Jane Scholar", "Jane Scholar"),
    ("Hon. John Roe (Ret.), and Law Professors Mary Major and Jane Scholar", "Jane R. Scholar"),
)


@pytest.mark.parametrize(("party", "attorney"), _TITLED_SELF_FILERS)
def test_a_titled_or_joined_amicus_in_its_own_name_keys_the_value_pass(
    party: str, attorney: str
) -> None:
    payload = {
        "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
        "Other": [
            {
                "PartyName": party,
                "Attorney": attorney,
                "Email": "jscholar@law.example.edu",
                "Phone": "(555) 555-0142",
            }
        ],
    }
    sides = unrepresented_sides(payload)

    assert sides == ("Other",)
    assert party_contact_values(payload, sides) == (
        "jscholar@law.example.edu",
        "(555) 555-0142",
    )


@pytest.mark.parametrize(
    ("party", "attorney"),
    [
        ("Professor Jane Doe", "Jane Doe"),
        ("Jane Doe and John Roe", "John Roe"),
        ("Hon. Jane Doe (Ret.)", "Jane Doe"),
    ],
)
def test_a_titled_or_joined_petitioner_in_their_own_name_reads_unrepresented(
    party: str, attorney: str
) -> None:
    payload = {
        "Petitioner": [{"PartyName": party, "Attorney": attorney}],
        "Respondent": [{"PartyName": "United States", "Attorney": "D. John Sauer"}],
    }

    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize("party", ["Dr. Richard Roe", "Richard Roe and Jane Doe"])
def test_a_titled_or_joined_respondent_in_their_own_name_reads_unrepresented(
    party: str,
) -> None:
    payload = {
        "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
        "Respondent": [{"PartyName": party, "Attorney": "Richard A. Roe"}],
    }

    assert unrepresented_sides(payload) == ("Respondent",)


@pytest.mark.parametrize(
    ("party", "attorney"),
    [
        # The title is cut and the names still differ: counsel for the filer.
        ("Professor Jane Doe", "Ann Counsel"),
        ("Hon. Jane Doe (Ret.)", "Mary Doe"),
        # A joinder none of whose people is the attorney.
        ("Jane Doe and John Roe", "Mary Major"),
        # Two people sharing a surname are still two people.
        ("Law Professors Paul Quill and Mary Major", "Daniel R. Quill"),
        # An organisation named for a person is not that person's namesake.
        ("Family Policy Foundation and The Hartwell Center", "Walter Hartwell"),
        # Names and organisations that merely begin with a title's letters.
        ("Drake Smith", "Dr. Smith"),
        ("Drake Smith", "Ake Smith"),
        ("Justiceville Doe", "Ville Doe"),
        ("Honda Doe Foundation", "Doe Foundation"),
        ("Professorial Society of Doe", "Society Doe"),
    ],
)
def test_a_title_or_joinder_does_not_make_a_different_person_read_unrepresented(
    party: str, attorney: str
) -> None:
    payload = {
        "Petitioner": [{"PartyName": party, "Attorney": attorney}],
        "Other": [{"PartyName": party, "Attorney": attorney}],
    }

    assert unrepresented_sides(payload) == ()


@pytest.mark.parametrize(
    ("party", "attorney"),
    [
        # Every pair that compared equal on the served reduction still does.
        ("Doe, Jane", "Jane Doe"),
        ("Judge, Mary", "Mary Judge"),
        ("In re Jane Doe", "Jane Doe"),
        ("Jane Doe, et al.", "Jane Q. Doe"),
        ("Raymond H. Pierson", "Raymond H. Pierson II"),
        ("Professor", "Professor"),
    ],
)
def test_a_pair_equal_on_the_served_reduction_still_reads_unrepresented(
    party: str, attorney: str
) -> None:
    payload = {"Petitioner": [{"PartyName": party, "Attorney": attorney}]}

    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize(
    ("raw", "readings"),
    [
        ("Professor Jane Doe", [{"professor", "doe"}, {"jane", "doe"}]),
        ("The Hon. Jane Doe", [{"the", "doe"}, {"jane", "doe"}]),
        ("Jane Doe, Esq.", [{"jane", "esq"}, {"jane", "doe"}]),
        # Whole words ahead of a name only: these keep their letters.
        ("Drake Smith", [{"drake", "smith"}]),
        ("Judge, Mary", [{"judge", "mary"}]),
        # One reading per person, and no added one spanning two of them: the
        # served reduction ({jane, roe}) is kept as it always was.
        (
            "Jane Doe and John Roe",
            [{"jane", "roe"}, {"jane", "doe"}, {"john", "roe"}],
        ),
        # A lone token adds no reading of its own.
        ("Doe, Jane", [{"doe", "jane"}]),
    ],
)
def test_the_title_and_joinder_readings(raw: str, readings: list[set[str]]) -> None:
    assert documents_module._name_readings(raw, joinder=True) == frozenset(
        frozenset(r) for r in readings
    )


def test_a_prisoner_register_number_reads_unrepresented_on_its_own() -> None:
    # Upstream's own positive marker for a party writing from an institution,
    # taken whatever the attorney field says: the population whose filings carry
    # a personal address most reliably, and whose two name fields agree least.
    payload = {
        "Petitioner": [
            {
                "PartyName": "Alberto Granados",
                "Attorney": "Elena A. Paremsky",
                "PrisonerId": "#A76-1485",
            }
        ]
    }

    assert unrepresented_sides(payload) == ("Petitioner",)


@pytest.mark.parametrize("empty", ["", "   ", None])
def test_an_empty_prisoner_field_is_not_a_register_number(empty: str | None) -> None:
    payload = {
        "Petitioner": [
            {
                "PartyName": "Cascade School District",
                "Attorney": "Kannon K. Shanmugam",
                "PrisonerId": empty,
            }
        ]
    }

    assert unrepresented_sides(payload) == ()


def test_two_different_people_still_read_as_representation() -> None:
    # What the first/last reduction must keep separating, or the predicate would
    # answer True on every docket and stop being a reading at all.
    payload = {"Petitioner": [{"PartyName": "Silas Salyers", "Attorney": "Elena A. Paremsky"}]}

    assert unrepresented_sides(payload) == ()


@pytest.mark.parametrize(
    "block",
    [
        # The same three arms, read off a respondent-side block.
        {"PartyName": "Richard Roe", "Attorney": "Richard Roe"},
        {"PartyName": "Roe, Richard", "Attorney": "Richard A. Roe"},
        {"PartyName": "Richard Roe"},
        {"PartyName": "Richard Roe", "Attorney": "Ann Counsel", "PrisonerId": "#A76-1485"},
    ],
)
def test_a_self_represented_respondent_reads_on_the_respondent_side(
    block: dict[str, object],
) -> None:
    payload = {
        "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
        "Respondent": [{"PartyName": "State of Texas", "Attorney": "Ann Counsel"}, block],
    }

    assert unrepresented_sides(payload) == ("Respondent",)


def test_both_sides_self_represented_read_in_side_order() -> None:
    payload = {
        "Respondent": [{"PartyName": "Richard Roe", "Attorney": "Richard Roe"}],
        "Petitioner": [{"PartyName": "Jane Doe", "Attorney": "Jane Doe"}],
    }

    assert unrepresented_sides(payload) == ("Petitioner", "Respondent")


@pytest.mark.parametrize(
    "block",
    [
        # Self-naming and no attorney named: the two arms the `Other` list asks.
        {"PartyName": "Jane Scholar", "Attorney": "Jane Q. Scholar"},
        {"PartyName": "Scholar, Jane"},
    ],
)
def test_an_amicus_filing_in_its_own_name_reads_on_the_other_list(
    block: dict[str, object],
) -> None:
    payload = {
        "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
        "Other": [{"PartyName": "Example Chamber of Commerce", "Attorney": "Ann Counsel"}, block],
    }

    assert unrepresented_sides(payload) == ("Other",)


def test_the_register_number_arm_is_not_asked_of_the_other_list() -> None:
    # `PrisonerId` on an `Other` block holds free text — an address-shaped
    # string or a phrase on an organisation served with separate counsel — not
    # a register number, so it does not make the block read as self-represented.
    payload = {
        "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
        "Other": [
            {
                "PartyName": "Example Association for Liberty",
                "Attorney": "Ann B. Advocate",
                "PrisonerId": "1234 Sample Drive, Suite 000-000",
            }
        ],
    }

    assert unrepresented_sides(payload) == ()


def test_all_three_lists_read_in_order() -> None:
    payload = {
        "Other": [{"PartyName": "Jane Scholar", "Attorney": "Jane Scholar"}],
        "Respondent": [{"PartyName": "Richard Roe", "Attorney": "Richard Roe"}],
        "Petitioner": [{"PartyName": "Jane Doe", "Attorney": "Jane Doe"}],
    }

    assert unrepresented_sides(payload) == ("Petitioner", "Respondent", "Other")


def test_the_amicus_values_are_read_off_the_qualifying_blocks_only() -> None:
    # The `Other` list's blocks are unrelated filers, not co-parties: a
    # represented amicus's counsel is not keyed on beside a self-represented one.
    payload = {
        "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
        "Other": [
            {
                "PartyName": "Example Chamber of Commerce",
                "Attorney": "Ann Counsel",
                "Email": "counsel@firm.example.com",
                "Phone": "(555) 555-0177",
            },
            {
                "PartyName": "Jane Scholar",
                "Attorney": "Jane Scholar",
                "Email": "jscholar@law.example.edu",
                "Phone": "(555) 555-0142",
                "Address": "100 Campus Drive",
            },
        ],
    }
    sides = unrepresented_sides(payload)

    assert sides == ("Other",)
    assert party_contact_values(payload, sides) == (
        "jscholar@law.example.edu",
        "(555) 555-0142",
        "100 Campus Drive",
    )


def test_the_value_pass_alone_leaves_every_shape_it_was_not_keyed_on() -> None:
    # `shape=False`: the amicus's own values go, however the scan broke them,
    # and a counsel block's address and number — shapes only the shape pass
    # reads — survive, as does a citation the shape pass would misread.
    text = (
        "Counsel of Record\n"
        + "1000 Maine Avenue SW\n"
        + "(202) 555-0100\n"
        + "(citing 16 Front St., L.L.C. v. Example)\n"
        + "Amicus: jscholar@law.example.\n"
        + "edu\n"
    )

    scrubbed = scrub_contact_details(text, ("jscholar@law.example.edu",), shape=False)
    both = scrub_contact_details(text, ("jscholar@law.example.edu",))

    assert scrubbed.passes == (SCRUB_PASS_VALUE,)
    assert scrubbed.replacements == 1
    assert scrubbed.text == (
        "Counsel of Record\n"
        + "1000 Maine Avenue SW\n"
        + "(202) 555-0100\n"
        + "(citing 16 Front St., L.L.C. v. Example)\n"
        + f"Amicus: {CONTACT_PLACEHOLDER}\n\n"
    )
    # The default runs both passes.
    assert both.passes == (SCRUB_PASS_VALUE, SCRUB_PASS_SHAPE)
    assert "1000 Maine Avenue SW" not in both.text


def test_the_value_pass_alone_with_nothing_to_key_on_runs_nothing() -> None:
    scrubbed = scrub_contact_details("Tel. (202) 555-0100\n", ("General Delivery",), shape=False)

    assert scrubbed.passes == ()
    assert scrubbed.replacements == 0
    assert scrubbed.text == "Tel. (202) 555-0100\n"


def test_party_values_come_first_then_the_qualifying_amicus_values() -> None:
    # A self-represented petitioner beside a qualifying and a represented
    # amicus: the party side's values, then the qualifying amicus's alone, with
    # a value repeated across lists kept once.
    payload = {
        "Petitioner": [
            {"PartyName": "Jane Doe", "Attorney": "Jane Doe", "Email": "shared@example.com"}
        ],
        "Other": [
            {"PartyName": "Example Chamber", "Attorney": "Ann Counsel", "Email": "ac@example.com"},
            {
                "PartyName": "Jane Scholar",
                "Attorney": "Jane Scholar",
                "Email": "shared@example.com",
                "Phone": "(555) 555-0142",
            },
        ],
    }
    sides = unrepresented_sides(payload)

    assert sides == ("Petitioner", "Other")
    assert party_contact_values(payload, sides) == ("shared@example.com", "(555) 555-0142")


def test_a_filer_named_only_by_a_generic_word_is_not_placed() -> None:
    # "Federal Petitioners" leaves {federal}, a subset of any "Federal …" party.
    member = _member_of("25-501", "Federal Maritime Commission", "Ellery Vance")
    refs = {
        r.kind
        for r in select_documents(member, lead=_lead_with("Brief of Federal Petitioners filed."))
    }
    assert KIND_MERITS_BRIEF_PETITIONER not in refs
    # An exact name still is, however generic its words.
    member = _member_of("25-501", "United States", "Ellery Vance")
    refs = {
        r.kind
        for r in select_documents(
            member, lead=_lead_with("Brief of petitioner the United States filed.")
        )
    }
    assert KIND_MERITS_BRIEF_PETITIONER in refs


def test_a_joint_as_to_mark_still_reads_the_filer() -> None:
    member = _member_of("25-501", "Brightwater Collective", "Ellery Vance")
    joint_other = "Brief of petitioners Quillon Media Inc. filed (as to 25-500 and 25-501)."
    joint_own = "Brief of petitioners Brightwater Collective filed (as to 25-500 and 25-501)."
    assert KIND_MERITS_BRIEF_PETITIONER not in {
        r.kind for r in select_documents(member, lead=_lead_with(joint_other))
    }
    assert KIND_MERITS_BRIEF_PETITIONER in {
        r.kind for r in select_documents(member, lead=_lead_with(joint_own))
    }


def test_a_member_with_no_datable_grant_spends_no_lead_get() -> None:
    member = _member_payload()
    member["ProceedingsandOrder"] = [  # the consolidation entry, and no grant
        _consolidation_entry()
    ]
    inner = httpx.Client(
        transport=httpx.MockTransport(lambda _r: pytest.fail("no request expected")),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    with SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None) as client:
        assert fetch_consolidation_lead(client, "scotus/9025000501", member) == LeadFetch()


def test_select_documents_reads_the_adverse_brief_past_a_partial_support_filer() -> None:
    # 25-1017's shape: aligned respondents file on the petitioner's schedule,
    # one of them "in partial support", and the adverse respondent files later.
    aligned = [
        _entry(
            "Aug 28 2026",
            "Brief of respondent United States in support of petitioner filed.",
            url="https://www.supremecourt.gov/us.pdf",
        ),
        _entry(
            "Aug 28 2026",
            "Brief of respondents Arizona, et al. in partial support of petitioner filed.",
            url="https://www.supremecourt.gov/arizona.pdf",
        ),
    ]
    before = {r.kind: r.url for r in select_documents(_granted_payload(*aligned))}
    assert KIND_MERITS_BRIEF_RESPONDENT not in before
    adverse = _entry(
        "Oct 13 2026",
        "Brief of respondents Coalition for Fair Maps, et al. filed.",
        url="https://www.supremecourt.gov/adverse.pdf",
    )
    after = {r.kind: r.url for r in select_documents(_granted_payload(*aligned, adverse))}
    assert after[KIND_MERITS_BRIEF_RESPONDENT] == "https://www.supremecourt.gov/adverse.pdf"


def test_a_consolidated_member_borrows_no_partial_support_brief_as_the_respondents() -> None:
    lead = _lead_payload(
        _entry(
            "Jun 01 2026",
            "Brief of petitioners Harbor Pilots Association, et al. filed.",
            url="https://www.supremecourt.gov/DocketPDF/25/25-500/lead-pet.pdf",
        ),
        _entry(
            "Jun 01 2026",
            # The member's own respondent, so only the exclusion keeps it out.
            "Brief of respondent Coastal Freight Lines in partial support of petitioners filed.",
            url="https://www.supremecourt.gov/DocketPDF/25/25-500/lead-partial.pdf",
        ),
    )
    refs = {r.kind: r.url for r in select_documents(_member_payload(), lead=lead)}
    assert refs[KIND_MERITS_BRIEF_PETITIONER].endswith("/25-500/lead-pet.pdf")
    assert KIND_MERITS_BRIEF_RESPONDENT not in refs


def test_extract_questions_presented_reads_a_split_small_caps_heading() -> None:
    # pypdf recovers a small-caps "QUESTIONS" with the plural's "S" set apart. The
    # old start rule missed the heading and opened at a later argument heading
    # that merely spells the phrase, capturing argument text as the questions.
    petition = (
        "PETITION FOR A WRIT OF CERTIORARI\n(I)\n"
        "QUESTION S PRESENTED\n"
        "1. Whether Section 11(a) requires disclosure of interim financial data.\n"
        "PARTIES TO THE PROCEEDING\nPetitioners are the issuer and its underwriters.\n"
        "ARGUMENT\n"
        "A. The Questions Presented In This Case Are Exceptionally Important.\n"
        "The decision below creates a disclosure duty no other circuit recognizes.\n"
    )
    assert extract_questions_presented(petition) == (
        "1. Whether Section 11(a) requires disclosure of interim financial data."
    )


def test_extract_questions_presented_reads_a_questions_to_review_heading() -> None:
    petition = (
        "Counsel for Petitioner\n"
        "Questions to Review\n"
        "Does lack of objective criteria leave the statutory factors void for vagueness?\n"
        "1\n"
        "Parties to the Proceeding\nPetitioner is the father.\n"
    )
    assert extract_questions_presented(petition) == (
        "Does lack of objective criteria leave the statutory factors void for vagueness?"
    )


def test_extract_questions_presented_ignores_questions_for_review_said_in_prose() -> None:
    # Only a heading opens the section on the review wording: prose says it too.
    petition = (
        "The petition raises questions for review that the circuits have split on, "
        + "and the decision below deepened that split considerably.\n"
        + "OPINIONS BELOW\nThe opinion is reported at 1 F.4th 1.\n"
    )
    assert extract_questions_presented(petition) is None


def test_extract_questions_presented_ignores_an_argument_heading_on_the_review_words() -> None:
    # An argument heading shouts the review wording; it does not stand alone on
    # its line, so it opens no section.
    petition = (
        "REASONS FOR GRANTING THE PETITION\n"
        "I. THIS CASE PRESENTS IMPORTANT QUESTIONS FOR REVIEW\n"
        "The circuits are divided on the standard, and the division is entrenched.\n"
    )
    assert extract_questions_presented(petition) is None


def test_extract_questions_presented_ignores_a_sentence_opening_on_the_review_words() -> None:
    petition = (
        "Questions for Review of this kind arise often in the lower courts, "
        + "and this one is cleanly presented.\n"
        + "OPINIONS BELOW\nThe opinion is reported at 1 F.4th 1.\n"
    )
    assert extract_questions_presented(petition) is None


def test_qp_change_reason_sets_mechanical_trims_apart() -> None:
    question = "Whether the agency exceeded its statutory authority under the Act?"
    assert _qp_change_reason(question + "\nii", question) == "trim-only"
    assert _qp_change_reason("FOR REVIEW\n" + question, question) == "trim-only"
    assert _qp_change_reason("FOR REVIEW\n" + question + "\n 12 ", question) == "trim-only"
    # A trim that also changes the words is not mechanical.
    assert _qp_change_reason(question + "\nii", question[:-1] + ".") == "other-change"


def test_extract_questions_presented_drops_the_heading_tail_and_a_trailing_folio() -> None:
    petition = (
        "QUESTIONS PRESENTED FOR REVIEW\n"
        "When a taking occurs under authority later struck down, does retention of "
        + "the property without due process violate the Fifth Amendment?\n"
        + "  \nii\n"
        + "PARTIES TO THE PROCEEDING\nPetitioner is the landowner.\n"
    )
    assert extract_questions_presented(petition) == (
        "When a taking occurs under authority later struck down, does retention of "
        + "the property without due process violate the Fifth Amendment?"
    )


def test_a_questions_presented_row_at_the_cap_is_marked_truncated() -> None:
    petition = _petition_document("scotus/9", "QUESTIONS PRESENTED\n" + "Whether x. " * 600)
    questions = extract_questions_presented(petition.text)
    assert questions is not None and len(questions) >= 3_990
    derived = _derived_questions_document(petition, questions, fetched_at=date(2026, 6, 2))
    assert derived.truncated is True
    brief = _petition_document(
        "scotus/10", "QUESTIONS PRESENTED\nWhether the agency exceeded its authority.\n"
    )
    short = _derived_questions_document(
        brief, "Whether the agency exceeded its authority.", fetched_at=date(2026, 6, 2)
    )
    assert short.truncated is False


def test_backfill_questions_presented_sets_a_missing_cap_mark(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    long_text = "QUESTIONS PRESENTED\n" + "Whether x. " * 600
    capped = extract_questions_presented(long_text)
    assert capped is not None
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/9",
                    court="scotus",
                    docket_number="25-9",
                    last_live_polled=date(2026, 6, 2),
                )
            ],
        )
        corpus.upsert_documents(
            conn, [_petition_document("scotus/9", long_text), _stored_qp("scotus/9", capped)]
        )
        dry = backfill_questions_presented(conn, apply=False)
        assert dry.changes == {"scotus/9": "cap-mark"}
        backfill_questions_presented(conn, apply=True)
        again = backfill_questions_presented(conn, apply=False)
    assert again.updated == 0
    with corpus.connect(db) as conn:
        stored = {d.kind: d for d in corpus.documents_for_case(conn, "scotus/9")}
    row = stored[KIND_QUESTIONS_PRESENTED]
    assert row.truncated is True and row.text == capped


def test_backfill_questions_presented_marks_a_rewritten_row_that_is_capped(
    tmp_path: Path,
) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    long_text = "QUESTIONS PRESENTED\n" + "Whether x. " * 600
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/9",
                    court="scotus",
                    docket_number="25-9",
                    last_live_polled=date(2026, 6, 2),
                )
            ],
        )
        corpus.upsert_documents(
            conn,
            [
                _petition_document("scotus/9", long_text),
                _stored_qp("scotus/9", "Whether x. Whether x. Whether x. Whether x."),
            ],
        )
        backfill_questions_presented(conn, apply=True)
    with corpus.connect(db) as conn:
        stored = {d.kind: d for d in corpus.documents_for_case(conn, "scotus/9")}
    row = stored[KIND_QUESTIONS_PRESENTED]
    assert row.truncated is True and row.text == extract_questions_presented(long_text)


def test_a_call_for_response_cell_is_staged_the_lead_brief_alone() -> None:
    # Through the placement every provisioner calls, which dates the row's links
    # off the docket and stages the lead brief alone.
    payload = {"CaseNumber": "25-1421", **_cut_opposition_payload()}
    row = _cut_opposition_row()
    placement = place_at_moment(
        "scotus/9025000100",
        "evt-order-call-for-response-disposition",
        date(2026, 9, 11),
        CellRead(
            latest=(date(2026, 10, 29), payload),
            documents=[row],
            events=[],
            row=None,
            cutoff=date(2026, 9, 11),
            dated=None,
        ),
        payload=payload,
        snapshot_date=date(2026, 10, 29),
        documents=[row],
    )
    (staged,) = placement.documents
    assert "Walmart" not in staged.text
    assert staged.url == "https://www.supremecourt.gov/lead.pdf"
