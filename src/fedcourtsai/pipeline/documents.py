"""Filed-document selection and text extraction for predict inputs.

The input-richness half of the live-sources design: the docket JSON links every
filed PDF, and the questions presented plus the petition/BIO are the signals
cert prediction actually turns on. What is selected is keyed on the **filing**,
not on the docket form: the case-opening filing of a cert-form docket (a
petition for certiorari, certiorari before judgment, mandamus or habeas corpus,
or a direct appeal's statement as to jurisdiction — one ``petition`` kind, one
role), the ``application`` an interim docket is opened by, the appendix either
posts under its own link, every non-amicus brief in opposition, the
petitioner's cert-stage reply, the Solicitor General's invited brief, each
side's brief on the merits once the petition is granted, and each party's
supplemental briefs and letters to the Clerk while the petition is pending,
the United States' amicus brief on the merits, and a Court-appointed amicus's
brief on the merits. Everything here
is **pipeline-side** —
documents are fetched and text-extracted at ingest time (the live poller, on
the same distribution transition that queues prediction), stored in the
access-gated corpus, and materialized into the cell's gitignored ``record/``
path at provisioning — so the snapshot rule holds, every predictor in a
fan-out reads identical content, and agents never fetch.

Two findings shape the selection (docs/live-sources.md plus a live
check at implementation):

- **``QPLink`` is an outcome artifact, never an input.** The ``/qp/`` page is
  generated when certiorari is *granted* and opens with the grant order — its
  very presence leaks the outcome (it was present on 1/64 probed records: the
  granted one). The questions presented are instead derived from the petition
  PDF itself, whose QP page fronts the filing.
- **Document links are a rolling window** (~OT2021+), so fetching happens near
  filing time and a missing document is an expected condition.

Only :func:`fetch_case_documents` and :func:`fetch_consolidation_lead` — the
one extra docket GET a consolidated member's merits filings need — touch the
network (through the polite
:class:`~fedcourtsai.supremecourt.SupremeCourtClient`); selection, extraction,
and the QP derivation are pure and tested offline. Extraction is pure *at its
default*: :func:`extract_pdf_text` takes an optional :data:`OcrPage` seam, and
the one effectful implementation — a tesseract call over a rendered page — is
injected by the recovery pass and its standing sweep alone, so no other caller
of this module carries that dependency. Because the derivation is
pure, it can also be re-run over text already stored —
:func:`backfill_questions_presented`, the convergence sweep that carries an
extractor fix onto the rows an unchanged petition URL would otherwise freeze.
"""

from __future__ import annotations

import bisect
import dataclasses
import io
import itertools
import logging
import re
import sqlite3
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from .. import corpus

# The git ledger's own record of which cases hold a committed prediction, for
# the text-coverage denominator. `matrix`'s import closure does not reach
# `pipeline` at all, so the import closes no cycle — stated as the property
# rather than as a list of modules, which the next import would falsify.
from ..matrix import predicted_case_ids
from ..supremecourt import OffHostFetch, SupremeCourtClient, parse_scotus_docket_number

# `_scored_segment` is the salience gate's paid modern-cert predicate, imported
# rather than restated: the censuses cut their frames with it, and `caption` is
# where the non-`analytics` definition lives (a test pins the two equal). The
# import direction is safe — `caption` reaches only `corpus`, `schemas`, and
# `supremecourt`, so nothing here closes a cycle.
from .caption import _scored_segment

# Two readings off the same leaf module, for the two questions this module has
# to answer about a date.
#
# Where this docket's cert stage ends, read off the payload the selector was
# handed rather than taken as an argument: the grant date is derivable from the
# selector's own input, and a parameter would leave each of three callers free
# to forget it.
#
# And the strict entry-date parse provisioning places a document by, imported so
# the date this module *writes* onto a combined row, and the order it chooses it
# in, are decided under the same reading that later places the row against a
# moment cutoff (:func:`fedcourtsai.provision.documents_before`).
#
# `cert_signals` is a leaf — it reaches only `schemas` — so neither import
# closes a cycle; `ingest`, which holds the same grant reading for the corpus
# row, would.
#
# The disposition reading bounds the cert-stage reply in docket order: the first
# entry carrying a machine-readable cert disposition closes it. The Solicitor
# General's invited brief is located by `cert_signals` itself, between the CVSG
# entry and that same disposition, because the sg-brief moment is dated off the
# same entry.
from .cert_signals import (
    cert_grant_date,
    direct_appeal_exit_gates,
    is_direct_appeal_docket,
    is_sg_invited_brief_entry,
    match_disposition_signal,
    sg_invited_brief_position,
)
from .cert_signals import entry_date as _parse_entry_date

# The interim lane's own reading of what an application asks for. Imported
# rather than restated so the selector fetches exactly the class the predict
# queue admits (:func:`interim_signals.is_predictable_application`), and so a
# change to either moves both. The import direction is safe — `interim_signals`
# reaches only `schemas` and `cert_signals`, neither of which reaches here.
from .interim_signals import ApplicationKind, application_kind_for_term, is_response_filed_entry

# The merits lane's reading of which entry is each side's brief. Imported rather
# than restated so the selector fetches exactly the filing the merits signal
# names, and so a change to the reading moves both. Leaf module, like the two
# above it.
#
# One respondent-side difference, stated where it is imported: the selector reads
# :func:`~merits_signals.is_respondent_merits_brief_document`, the briefed
# moment's predicate plus "Brief for the respondent …" and a leading "Redacted",
# while the moment itself keeps the narrower reading. Which document a cell is
# given and when its moment opens are separate questions, and widening the
# second is a moment change rather than a selector one. The same split runs the
# other way for a respondent confessing error: the selector stores that brief,
# and the moment is dated by the brief that defends the judgment.
from .merits_signals import (
    is_appointed_amicus_merits_brief,
    is_petitioner_merits_brief,
    is_petitioner_merits_reply,
    is_respondent_merits_brief_document,
    is_respondent_merits_reply,
    respondent_brief_date,
)
from .osg_urls import is_osg_url
from .prefetch import prefetch_by_case

logger = logging.getLogger(__name__)

# Document kinds, in provisioning order. `questions_presented` is derived from
# the petition text rather than fetched (see the module docstring).
#
# `petition` is the **case-opening filing on a cert-form docket**, not only a
# petition for a writ of certiorari: the Court opens a cert-form docket on any
# of the family :data:`_CASE_OPENING_ENTRY_RE` matches, and all of them are the
# same document to every reader here — the one that asks the Court to take the
# case, fronting the questions presented under the same rules (Rule 14.1(a) for
# certiorari, Rule 20.2 for an extraordinary writ, Rule 18.3 for a direct
# appeal's jurisdictional statement). A kind per writ would fracture
# :data:`TEXT_COVERAGE_KINDS`, the questions-presented derivation, and the cell
# manifest across seven names for one role.
#
# `application` is the separate kind, because an application is a different ask
# on a different docket form: it seeks interim relief rather than review, it
# carries no questions-presented section, and keying it apart is what lets the
# coverage report's application-form count read as a gap that drains rather
# than a floor that cannot.
#
# The four merits filings are kept **per side and per round**, and each row
# holds one URL. A granted case's two opening briefs are the adversarial pair —
# the argument and the answer to it — and the replies are the last word on each;
# pooling any of them under one kind would mean either dropping one or
# pipe-joining several into a single capped extraction, where the later filing's
# text is cut by however long the earlier one ran. One row apiece gives each
# filing its own cap budget and lets a reader ask for the one it wants.
#
# The reply is its own kind rather than an extension of the brief's, because it
# is a different document doing a different job: the opening brief states a
# side's case, the reply answers what the other side actually argued. A cell
# reading only the openings sees two theories that never meet.
#
# Four cert-stage kinds sit beside the opposition. The appendix and the invited
# brief are one row at one URL each, for the reason the merits kinds are; the
# reply and the brief in support are combined rows, as the opposition is:
#
# - `appendix` is the **separately linked appendix** to the case-opening filing
#   or the application — the PDF the entry posts under its own `Appendix` link,
#   which carries the opinions and orders below. A petition whose appendix is
#   bound into the same PDF keeps it inside the `petition` row; the two routes
#   are cut by the same appendix-aware rule (:func:`cut_filing_text`).
# - `cert-reply` is the **petitioner's reply at the cert stage** — the Rule 15.6
#   reply to the opposition, the one filing that answers the opposition's
#   vehicle and preservation objections. Spelled word for word like the merits
#   reply, so the two are told apart by the grant date alone. Every one in
#   docket order, combined into one row: a respondent whose response is filed
#   after the first reply draws a second, and a row holding one reply beside
#   two oppositions would leave the later opposition unanswered.
# - `brief-in-support` is a **respondent's cert-stage brief in support of the
#   petition**: the brief of a respondent that agrees the Court should take the
#   case, which the opposition row refuses by its wording. A respondent aligned
#   with the petitioner below files one, and so does the Solicitor General for
#   federal respondents who acquiesce in certiorari. Every one in docket order,
#   combined into one row.
# - `sg-invited-brief` is the **Solicitor General's invited brief**: the brief for
#   the United States as amicus curiae filed after the Court called for the
#   views of the Solicitor General. The one cert-stage amicus filing any arm
#   takes, because it is the Court's own request and the filing that most often decides an
#   invited petition; every other cert-stage amicus brief stays unselected.
#
# Two merits-stage amicus kinds sit beside the merits filings:
#
# - `merits-amicus-united-states` is the **United States' amicus brief on the
#   merits**: the first brief for the United States as amicus curiae filed
#   after the grant, read by the invited brief's own entry anchor
#   (:func:`cert_signals.is_sg_invited_brief_entry`) on the other side of the
#   grant, and by the caption that names the supported side after the filer
#   (:func:`is_united_states_merits_amicus_entry`). It states the federal
#   government's position on the judgment, which no party brief does where the
#   United States is not a party.
# - `merits-brief-appointed-amicus` is the **merits brief of a Court-appointed
#   amicus**: the first one filed after the grant, read by the anchor that
#   dates the briefed moment from it (:func:`merits_signals.is_appointed_amicus_merits_brief`).
#   The Court appoints an amicus where no party will defend the judgment below,
#   usually because the respondent has confessed error, so this brief is the
#   only one on the judgment's side; without it a cell reads two briefs for
#   vacatur and none against.
#
# Two interim kinds sit beside the application, one row at one URL each:
#
# - `application-response` is the **respondent's response to the application**:
#   the first "Response to application … filed." entry in docket order, read by
#   the same anchor that dates the interim response-filed moment
#   (:func:`~fedcourtsai.pipeline.interim_signals.is_response_filed_entry`), so
#   the document that opens that moment and the moment's own date are read off
#   the same entry. The first one only, because it is the one that opens the
#   moment; a later respondent's response is a known loss, as a later respondent
#   group's merits brief is.
# - `application-reply` is the **applicant's reply** to that response ("Reply of
#   applicant … filed."): the last word before the Justice or the Court acts.
#
# Two further cert-stage kinds are **combined** rows, like the opposition, because
# a docket can carry several of each and every one is the same role:
#
# - `supplemental-brief` is a party's **Rule 15.8 supplemental brief**: the paper
#   either side files while the petition is pending to call new matter to the
#   Court's attention — an intervening decision, new legislation, a change of
#   position. Every one in docket order, combined into one row.
# - `party-letter` is a **party's letter to the Clerk**: the filing that carries a
#   suggestion of mootness, a settlement, a withdrawal or the notice of an
#   intervening decision. Every one in docket order, combined into one row.
#
# Both are dated by their *latest* constituent rather than their earliest
# (:func:`_combine_documents`), where the opposition and the reply are dated by
# their earliest and cut filing by filing (:data:`CUT_BY_CONSTITUENT_KINDS`),
# as the brief in support is.
KIND_PETITION = "petition"
KIND_APPLICATION = "application"
KIND_APPLICATION_RESPONSE = "application-response"
KIND_APPLICATION_REPLY = "application-reply"
KIND_APPENDIX = "appendix"
KIND_BRIEF_IN_OPPOSITION = "brief-in-opposition"
KIND_CERT_REPLY = "cert-reply"
KIND_BRIEF_IN_SUPPORT = "brief-in-support"
KIND_SG_INVITED_BRIEF = "sg-invited-brief"
KIND_MERITS_BRIEF_PETITIONER = "merits-brief-petitioner"
KIND_MERITS_BRIEF_RESPONDENT = "merits-brief-respondent"
KIND_MERITS_REPLY_PETITIONER = "merits-reply-petitioner"
KIND_MERITS_REPLY_RESPONDENT = "merits-reply-respondent"
KIND_MERITS_AMICUS_UNITED_STATES = "merits-amicus-united-states"
KIND_MERITS_BRIEF_APPOINTED_AMICUS = "merits-brief-appointed-amicus"
KIND_SUPPLEMENTAL_BRIEF = "supplemental-brief"
KIND_PARTY_LETTER = "party-letter"
KIND_QUESTIONS_PRESENTED = "questions-presented"
# The transcript of the oral argument, which no docket entry links: the Court
# lists it on a per-Term page (:func:`fedcourtsai.supremecourt.parse_transcript_listing`),
# so it is fetched by the live poll's transcript pass rather than selected here,
# and dated by the argument day the list gives.
KIND_ARGUMENT_TRANSCRIPT = "argument-transcript"
# The decision a cert petition asks the Court to review, and the lower court's
# docket around it, which no SCOTUS docket entry links: read from CourtListener
# by the decision-below fill (:mod:`fedcourtsai.pipeline.decision_below`) for a
# petition from a federal court of appeals, and dated by the judgment below.
# The opinion is upstream's extracted text; the docket row is a short record
# the fill writes, the en banc reading among it text-derived.
KIND_DECISION_BELOW = "decision-below"
KIND_LOWER_COURT_DOCKET = "lower-court-docket"
# The kinds that fill stores, which are not the docket's own filings: holding
# them says nothing about whether the live poll provisioned the docket.
LOWER_COURT_KINDS: frozenset[str] = frozenset({KIND_DECISION_BELOW, KIND_LOWER_COURT_DOCKET})


def holds_docket_documents(conn: corpus.ReadConnection, case_id: str) -> bool:
    """Whether the case has a stored document of the docket's own, the fill's kinds aside.

    The question a reader means by "has this case been provisioned": the
    decision-below fill stores its kinds ahead of the docket's filings, often on
    a case the live poll has not provisioned yet, so a bare existence probe
    would read its rows as provisioning. One manifest read under the corpus
    split, as :func:`fedcourtsai.corpus.has_documents_for_case` is.
    """
    return bool(set(corpus.document_urls_for_case(conn, case_id)) - LOWER_COURT_KINDS)


# The separator a combined row joins its constituents' links with. Named because
# three readers turn on it: the row is rebuilt from the same join to compare
# against the stored key, the key is written with it, and the OCR recovery pass
# tests a stored URL for it — a row carrying more than one link is a set key
# rather than a link, and never a URL to GET back.
BIO_URL_JOIN = "|"

# The kinds stored as one row combining every filing the selector returns under
# them (:func:`_combine_documents`), keyed by the set of their links
# (:func:`combined_set_key`). Every other fetched kind is one filing at one URL.
COMBINED_KINDS: tuple[str, ...] = (
    KIND_BRIEF_IN_OPPOSITION,
    KIND_CERT_REPLY,
    KIND_BRIEF_IN_SUPPORT,
    KIND_SUPPLEMENTAL_BRIEF,
    KIND_PARTY_LETTER,
)

# The combined kinds provisioning places **constituent by constituent**
# (:func:`fedcourtsai.provision.documents_before`): the opposition and the
# petitioner's replies to it, which are filed in answer to one another, so a
# cell placed between two of them reads the earlier and not the later, and the
# respondents' briefs in support, each a party's whole position, so a cell
# placed after the first reads it without waiting on the last. Their
# row is dated by its earliest constituent; the other combined kinds are dated
# by their latest and placed whole (:func:`_combine_documents`).
CUT_BY_CONSTITUENT_KINDS: frozenset[str] = frozenset(
    {KIND_BRIEF_IN_OPPOSITION, KIND_CERT_REPLY, KIND_BRIEF_IN_SUPPORT}
)

# The proceedings entry whose link carries the case-opening filing on a
# cert-form docket, in the Court's own words. Seven entry shapes open one:
#
#   "Petition for a writ of certiorari filed."
#   "Petition for a writ of certiorari before judgment filed."
#   "Petition for a writ of mandamus filed."
#   "Petition for a writ of mandamus and/or prohibition filed."
#   "Petition for a writ of prohibition filed."
#   "Petition for writ of habeas corpus filed."   <- no "a", the Clerk's spelling
#   "Statement as to jurisdiction filed."         <- a direct appeal
#
# The article is optional because the habeas form omits it; the writ vocabulary
# is closed rather than `\w+` because "petition for a writ of ... filed" also
# spells the front of an amicus entry supporting one, and a closed list keeps
# the widening to the shapes actually read off the docket. The `and motion`
# clause is the in-forma-pauperis pairing ("Petition for a writ of certiorari
# and motion for leave to proceed in forma pauperis filed."), which rides on
# every writ.
#
# Anchored at the entry's start, because the phrase also appears mid-sentence in
# a filing *about* the petition: "Motion of petitioner to dismiss the petition
# for a writ of mandamus filed." Docket order usually saves an unanchored
# reading — the real opening entry comes first — but not on the one docket shape
# this arm exists for, a Rule 34.6 filing whose opening entry carries no link,
# where the motion's PDF would then be stored as the petition. The cross-petition
# alternative keeps its own opening entry matchable for the same reason.
_CASE_OPENING_ENTRY_RE = re.compile(
    r"^\s*(?:conditional cross-)?petition for (?:a )?writ of"
    r" (?:certiorari(?: before judgment)?|mandamus(?: and/or prohibition)?"
    r"|prohibition|habeas corpus)"
    r"(?: and motion\b[^.]*)? filed"
    r"|^\s*statement as to jurisdiction filed",
    re.IGNORECASE,
)
# The link labels a case-opening entry carries, most specific first: every writ
# form posts its PDF as `Petition`, while a direct appeal's
# jurisdictional statement posts as `Jurisdictional Statement`. Both are named
# rather than left to the any-link fallback, so an entry that also carries an
# appendix or a motion link still yields the filing itself.
_CASE_OPENING_LINK_LABELS = ("petition", "jurisdictional statement")
# The application's own submission entry, on an application-form docket or on a
# cert docket an interim application was filed into:
#
#   "Application (26A203) for a stay of the mandate, submitted to Justice Kagan."
#
# Anchored the way `interim_signals.application_arrival_date` anchors: the
# number in its parentheses, then the filing verb within a bounded span. The
# verb is what keeps a *disposing* order out — "Applications for stays (23A349,
# 23A350) granted by the Court." names no submission — and the number is what
# keeps the ask clause readable for the extension test below.
#
# One thing this anchors that the arrival rule does not, and it has to: the
# entry's own **opening**, in `_RESPONSE_FILED_RE`'s idiom. The arrival rule is
# reading dates off entries it has already decided are the application's; a
# selector reads every entry on the docket, where "Response to application
# (26A203) … submitted" recites the number and carries the verb while linking
# the *respondent's* PDF. Requiring the entry to begin with an application
# number is what keeps a recital from being stored as the application.
# The plural disposing form is excluded twice over by it: "Applications for
# stays (23A349…" puts an `s` where the parenthesis has to be.
#
# Any A-number rather than the docket's own, which is the other place this
# differs from the arrival rule: that rule is dating *this* docket's stage and
# must not borrow a companion's entry, while a selector is asked only whether
# the entry it is looking at is an application being submitted. A cert docket
# carrying an interim application under its own separate A-number is exactly the
# case a docket-number anchor would miss.
_APPLICATION_ENTRY_RE = re.compile(
    r"^\s*application\s*\(\s*\d{2}A\d+\s*\).{0,200}?\bsubmitted\b", re.IGNORECASE
)
# A respondent's brief opposing the petition, as it reads on the docket. Two
# phrasings appear: the explicit "... in opposition ...", and — once the Court
# has called for a response — the bare "Brief of respondent(s) X ...". Both post
# as "filed" or, the day they land (before the Clerk formally accepts them),
# "submitted"; matching only "filed ... in opposition" systematically missed
# both a just-submitted BIO and a respondent's response brief that omits the
# "in opposition" words. Amicus / petitioner / reply / supplemental / in-support
# briefs are not oppositions.
#
# The respondent's-brief reading takes the Court's other spellings of the same
# filing, start-anchored the way the merits selector's opening is
# (:data:`merits_signals._BRIEF_DOCUMENT_OPENING`): "Brief **for** the
# respondent(s) …", and up to three words between the preposition and the party
# word — "Brief of Federal Respondents filed.", "Brief for the Federal
# Respondents filed.", "Brief of State respondents in opposition filed." The
# anchor is what keeps an amicus out before the exclusion is consulted: "Brief
# for the United States as amicus curiae" names no respondent, and "Brief amicus
# curiae of … in support of respondents" opens on "amicus".
#
# A respondent's **response** is the third shape, entered without the word
# "brief" at all: "Response of respondents … filed." and "Response to petition
# from respondent … filed." Anchored at the entry's start and kept off the
# collateral responses that share the opening — to a motion, to an application,
# to a rehearing petition, to a letter, an order or a suggestion of mootness —
# because those are papers about a side question, and the opposition row is one
# combined document a cell reads as the respondent's whole answer to the
# petition.
#
# A respondent's **memorandum** is the fourth: the short form the Solicitor
# General files for the federal respondents in place of a full brief, with or
# without the words "in opposition" — "Memorandum of respondent United States
# filed.", "Memorandum of Federal Respondents in opposition filed.",
# "Memorandum for the United States filed." It is the same answer to the
# petition, whether it opposes or suggests a hold or a remand, and often the
# most telling one at the cert stage. It takes the response's start anchor (up
# to three words between the preposition and the party word, which may be
# "United States" itself, the respondent the Solicitor General names) and the
# response's collateral exclusions: a memorandum about a motion or an
# application is about a side question. The common exclusion keeps out the
# United States as amicus and a memorandum worded "in support of" the
# petition, as it does a brief so worded, and a memorandum naming the
# petitioners anywhere is refused (:data:`_BIO_MEMORANDUM_PETITIONER_RE`),
# since the common exclusion reads only the singular. One residual is
# accepted: "Memorandum for the United States filed." names no side, so on a
# docket the Solicitor General petitioned it would read as the opposition. The
# Solicitor General answers as respondent in that form and files a
# petitioner's papers as a petition, a reply or a supplemental brief; no stored
# memorandum of that form sits on a docket where the United States is the
# petitioner.
_BIO_VERB_RE = re.compile(r"\b(?:filed|submitted)\b", re.IGNORECASE)
_BIO_OPPOSITION_RE = re.compile(r"\bin opposition\b", re.IGNORECASE)
_BIO_RESPONDENT_BRIEF_RE = re.compile(
    r"\bbrief\s+of\s+respondents?\b"
    r"|^\s*(?:redacted\s+)?brief\s+(?:of|for)\s+(?:the\s+)?(?:\S+\s+){0,3}?respondents?\b",
    re.IGNORECASE,
)
_BIO_RESPONSE_RE = re.compile(
    r"^\s*response\s+(?:of|from)\s+(?:the\s+)?(?:\S+\s+){0,3}?respondents?\b"
    r"|^\s*response\s+to\s+(?:the\s+)?petition\b",
    re.IGNORECASE,
)
_BIO_MEMORANDUM_RE = re.compile(
    r"^\s*memorandum\s+(?:of|for|from)\s+(?:the\s+)?(?:\S+\s+){0,3}?"
    r"(?:respondents?|united\s+states)\b",
    re.IGNORECASE,
)
_BIO_MEMORANDUM_PETITIONER_RE = re.compile(r"\bpetitioners?\b", re.IGNORECASE)
_BIO_RESPONSE_EXCLUDE_RE = re.compile(
    r"\bmotion\b|\bapplication\b|\brehearing\b|\bletter\b|\border\b"
    r"|\bsuggestion\b|\bmootness\b",
    re.IGNORECASE,
)
_BIO_EXCLUDE_RE = re.compile(
    r"\bamic|\breply\b|\bsupplement|\bpetitioner\b|\bin support\b", re.IGNORECASE
)


def _is_bio_entry(text: str, *, filed: date | None, granted_on: date | None) -> bool:
    """Whether an entry is a respondent's **cert-stage** brief in opposition.

    Requires a filed/submitted brief that is either explicitly "in opposition"
    or a respondent's brief (the response the Court called for), and is not an
    amicus, petitioner, reply, supplemental, or in-support brief — or a
    respondent's **response** to the petition (:data:`_BIO_RESPONSE_RE`), which
    the Clerk enters without the word "brief", and which is not a response to a
    motion, an application, a rehearing petition, a letter or an order — or a
    respondent's **memorandum** (:data:`_BIO_MEMORANDUM_RE`), the Solicitor
    General's short form, under the same exclusions.

    Bounded to the cert stage, because the words alone cannot see the stage. Once
    the Court has called for a response the respondent's cert-stage filing reads
    "Brief of respondent United States Congress filed." — and so does that same
    respondent's brief **on the merits** four months later, since the Court puts
    "on the merits" on the scheduling order and never on the brief entry. Without
    the bound the merits brief lands in the cert slot, is pipe-joined into the
    combined opposition row, and is truncated against the cert briefs beside it;
    with it, the merits arms take that filing under its own kind.

    An entry the bound cannot judge — no readable grant on the docket, or an
    entry with no fully specified date — stays *in*. Losing the opposition is the
    worse error for a cert-stage cell, and the merits arms refuse the same
    unjudgeable entry (:func:`_is_post_grant`), so the two never both take one.

    One class the bound drops rather than re-routes, stated because it is a
    loss and not a hand-off: a post-grant filing that is itself opposition-shaped
    — a supplemental brief in opposition, or an opposition to a petition for
    rehearing — fails this arm on the date and the merits arm on its own "in
    opposition" exclusion, so nothing selects it. That is the accepted reading:
    both are filings of a stage no cell is placed at, and admitting them to the
    cert row would date that row after the grant.
    """
    if _is_post_grant(filed, granted_on):
        return False
    if not _BIO_VERB_RE.search(text) or _BIO_EXCLUDE_RE.search(text):
        return False
    if _BIO_MEMORANDUM_RE.search(text):
        return not (
            _BIO_RESPONSE_EXCLUDE_RE.search(text) or _BIO_MEMORANDUM_PETITIONER_RE.search(text)
        )
    if _BIO_RESPONSE_RE.search(text):
        return not _BIO_RESPONSE_EXCLUDE_RE.search(text)
    if "brief" not in text.lower():
        return False
    return bool(_BIO_OPPOSITION_RE.search(text) or _BIO_RESPONDENT_BRIEF_RE.search(text))


# A respondent's cert-stage brief **in support of the petition**, as the Clerk
# enters it:
#
#   "Brief of respondent United States in support filed."
#   "Brief of Federal Respondents in support filed. VIDED."
#   "Brief of respondents California, et al. in support filed."
#   "Brief of respondent <name> in support of the petition filed."
#   "Brief in support of petition from respondent Arizona, et al. filed."
#
# The opening is the opposition's own respondent's-brief anchor, so an amicus
# ("Brief amicus curiae of … in support of respondents") never reaches the
# test, and "in support" has to be the brief's own caption: directly before
# the verb, or before it with only "of the petition" (with or without "for a
# writ of certiorari"), "of certiorari", "of granting the petition" or "of
# the petitioner(s)" between. That is what keeps out the collateral papers
# that carry the words (a reply or a letter "in support of motion …", a
# response "in support of the application"), a brief in support of anything
# else, and an opposition whose correction note recites them ("… in opposition
# filed. (Docket entry corrected to show this as a brief in opposition not
# brief in support)"). The exclusions read the entry up to that verb alone,
# so the Clerk's notes after it ("(Reply due …)", a correction note naming
# the opposition) refuse nothing.
_SUPPORT_CAPTION = (
    r"\bin\s+support(?:\s+of\s+(?:granting\s+)?(?:the\s+)?"
    + r"(?:petition(?:ers?)?(?:\s+for\s+(?:a\s+)?writ\s+of\s+certiorari)?|certiorari)\b)?"
)
_SUPPORT_BRIEF_RE = re.compile(
    r"^\s*(?:redacted\s+)?brief\s+(?:of|for)\s+(?:the\s+)?(?:\S+\s+){0,3}?respondents?\b"
    + r".*?"
    + _SUPPORT_CAPTION
    + r"\s*,?\s+(?:filed|submitted)\b"
    + r"|^\s*(?:redacted\s+)?brief\s+"
    + _SUPPORT_CAPTION
    + r"\s+from\s+(?:the\s+)?(?:\S+\s+){0,3}?respondents?\b.*?\s(?:filed|submitted)\b",
    re.IGNORECASE,
)
_SUPPORT_BRIEF_EXCLUDE_RE = re.compile(
    r"\bamic|\breply\b|\bsupplement|\bin\s+opposition\b|\bmotion\b|\bapplication\b"
    + r"|\brehearing\b",
    re.IGNORECASE,
)
_SUPPORT_BRIEF_REFUSED_RE = re.compile(r"\bnot\s+accepted\b", re.IGNORECASE)


def is_brief_in_support_entry(text: str) -> bool:
    """Whether an entry is a respondent's cert-stage brief in support of the petition.

    A respondent's brief captioned "in support" (:data:`_SUPPORT_BRIEF_RE`):
    the filing of a respondent that agrees certiorari should be granted, which
    the opposition arm refuses on those words (:func:`_is_bio_entry`). Text
    alone: the selector supplies the stage, before the grant and before the
    first disposition entry, where the same respondent's merits brief
    supporting the petitioner is the merits arms' to read.
    """
    caption = _SUPPORT_BRIEF_RE.search(text)
    return (
        caption is not None
        and _SUPPORT_BRIEF_EXCLUDE_RE.search(text[: caption.end()]) is None
        # A filing the Clerk did not accept is refused wherever the note sits.
        and _SUPPORT_BRIEF_REFUSED_RE.search(text) is None
    )


# The United States' merits amicus brief under the caption that names the side
# it supports straight after the filer:
#
#   "Brief amicus curiae of United States supporting vacatur filed."
#   "Brief amicus curiae of United States in support of neither party filed."
#
# The invited brief's anchor (:func:`cert_signals.is_sg_invited_brief_entry`)
# stops at the filer's name and admits only "as …", the verb, a parenthesis,
# punctuation or the end of the text after it, which is what keeps out an
# amicus whose name opens with the same words; this one admits only
# "supporting" or "in support of" there, so "United States Conference of
# Catholic Bishops … supporting petitioners" is still not the government. Both
# read the filer under its full name as well, "United States of America". The
# singular "amicus" is deliberate: the United States files alone, and "amici
# curiae of United States Senators" does not. An entry saying the brief was
# "not accepted" for filing is refused whatever follows, since the note beside
# it may itself say a corrected brief will be filed. It is the merits arm's
# own, because the shared anchor also locates the invited brief and dates the
# cert stage's sg-brief moment, and neither may move.
_US_AMICUS_SUPPORTING_RE = re.compile(
    r"^\s*brief\s+amicus\s+curiae\s+of\s+(?:the\s+)?united\s+states(?:\s+of\s+america)?\s+"
    + r"(?:supporting|in\s+support\s+of)\b(?!.*\bnot\s+accepted\b)"
    + r".*\b(?:filed|submitted)\b",
    re.IGNORECASE,
)


def is_united_states_merits_amicus_entry(text: str) -> bool:
    """Whether an entry is a brief for the United States as amicus curiae on the merits.

    Read under the invited brief's anchor, or under the caption that puts the
    supported side after "of United States" (:data:`_US_AMICUS_SUPPORTING_RE`).
    Text alone: the merits arm supplies the post-grant bound.
    """
    return is_sg_invited_brief_entry(text) or _US_AMICUS_SUPPORTING_RE.search(text) is not None


def _is_post_grant(filed: date | None, granted_on: date | None) -> bool:
    """Whether an entry belongs to the merits stage: filed after the cert grant.

    Strictly after, so a brief filed **on** the grant day stays cert-stage: the
    order comes out of the conference the brief was already before, and the
    Clerk dates both to the same day.

    Both dates are required. A docket whose grant this reader cannot locate —
    ungranted, or granted in words :func:`cert_signals.cert_grant_date` does not
    parse — has no locatable merits stage, and an entry with no fully specified
    date cannot be placed on either side of it. Answering ``False`` there costs a
    merits document that is not fetched; answering ``True`` would cost a
    cert-stage cell its opposition brief, mis-filed under a merits kind.
    """
    return granted_on is not None and filed is not None and filed > granted_on


# The petitioner's **cert-stage reply** — the Rule 15.6 reply to the brief in
# opposition, as the Clerk enters it:
#
#   "Reply of petitioner The GEO Group, Inc. filed.  (Distributed)"
#   "Reply of petitioners Jose Trevino, et al. filed."
#   "Reply brief of petitioner Acme Corp. filed."
#
# The opening is the merits reply's (:data:`merits_signals._REPLY_OPENING`)
# less the sur-reply, which the cert stage has no slot for, on
# purpose: the two filings are spelled word for word alike, and what separates
# them is the stage, which this arm reads as the merits arms do — off the grant
# date (:func:`_is_post_grant`) — plus the docket order of the disposition, so a
# reply filed after a denial (a rehearing paper) is not read as the reply to the
# opposition. Unlike the merits reply, "in opposition" is **not** an exclusion
# here: "Reply of petitioner to brief in opposition filed." is exactly this
# filing.
#
# Excluded: any reply naming a motion, an application, a letter or a suggestion
# of mootness — collateral practice, which would otherwise take the side's one
# slot whether it is "in support of" the paper or "to the response to" it — a
# reply supporting
# the other side, an amicus's reply, and the rehearing and supplemental papers.
_CERT_REPLY_RE = re.compile(
    r"^\s*(?:redacted\s+)?reply\s+(?:brief\s+)?(?:of|for)\s+(?:the\s+)?(?:\S+\s+){0,3}?petitioners?\b",
    re.IGNORECASE,
)
_CERT_REPLY_EXCLUDE_RE = re.compile(
    r"\bamic(?:us|i)\b|\brehearing\b|\bsupplement"
    r"|\bmotion\b|\bapplication\b|\bletter\b|\bsuggestion\b|\bmootness\b"
    r"|\bin\s+support\s+of\s+(?:the\s+)?respondents?\b"
    r"|\bsupporting\s+(?:the\s+)?respondents?\b",
    re.IGNORECASE,
)

# The same reply as the Court's electronic filing system enters it, before the
# Clerk has reviewed the paper — and on some dockets for good, since not every
# such entry is rewritten:
#
#   "Reply of Jane Roe submitted."
#   "Reply of Acme Corp., et al. submitted."
#
# The entry names the filer and no side, so the side is read off the docket: the
# filer clause, everything between the opening and the verb, must name a party
# the docket serves under ``Petitioner`` and none it serves under ``Respondent``
# or ``Other`` (:func:`_names_petitioner_alone`). The names are compared as
# whole token sets (:func:`_name_tokens`: side words, connectives and entity
# suffixes dropped, order ignored), never one inside the other, because the filing system copies
# the party's served name into the entry: a looser match would buy no reply and
# would admit a respondent whose name contains a petitioner's. That comparison
# is what keeps out the other side's paper under the same caption ("Reply of
# California submitted.", where California is the respondent) and a movant's.
#
# The whole entry is the caption, the name and the verb, with nothing after the
# verb but the Clerk's tails (a parenthesis, "VIDED"). A reply "in support of"
# a named paper is therefore out, since the paper's name would fall inside the
# filer's, and "in support" is refused by word as well; so is an entry the Clerk did not
# take ("not accepted", "rejected"), wherever the note sits. An entry naming
# any side word is not this arm's: the petitioner's is the reading above, and
# another side's is not the petitioner's reply. An entry longer than
# :data:`_NAMED_REPLY_MAX_CHARS` is not read: a caption, a name and a verb are
# short, and the bound keeps the lazy name group linear.
#
# The name says who filed and not what the paper answers, so the caller opens
# this reading only where the answer can be nothing else
# (:func:`_select_own`): at the cert stage after an opposition has been read
# on the docket, and on a docket carrying no application, whose response draws
# a reply entered the same way; after the grant below the respondent's brief
# on the merits or a Court-appointed amicus's, on a docket that is not a
# consolidation lead. An application above the grant does not close the merits
# reading: the entry must be dated after the grant and sit below the brief it
# answers, which an applicant's reply to the response cannot.
_NAMED_REPLY_RE = re.compile(
    r"^\s*(?:redacted\s+)?reply\s+(?:brief\s+)?(?:of|for)\s+(?P<filer>.+?)\s+"
    + r"(?:filed|submitted)\b(?:\s*[.,;]|\s*\([^)]*\)|\s*vided\b)*\s*$",
    re.IGNORECASE | re.DOTALL,
)
_NAMED_REPLY_REFUSED_RE = re.compile(
    r"\b(?:petitioners?|respondents?|appellants?|appellees?|applicants?|intervenors?"
    + r"|movants?|amic(?:us|i))\b"
    + r"|\bin\s+support\b|\bnot\s+accepted\b|\breject",
    re.IGNORECASE,
)
_NAMED_REPLY_MAX_CHARS = 400


# The applicant's **reply** to the response to an application, as the Clerk
# enters it:
#
#   "Reply of applicant Ryan Thornell, et al. filed."
#   "Reply of applicant U.S. Department of Homeland Security, et al. filed."
#
# Start-anchored on the reply opening and the party word, the way the cert-stage
# reply is on "petitioner", and requiring the filing verb. The party word is what
# keeps it apart from every other reply arm: those name a petitioner or a
# respondent, and an applicant files on an application alone. Excluded: an
# amicus's reply, replies on the collateral motion practice that rides an
# application docket, and any reply naming a petitioner ("Reply of petitioner
# and applicant …"), which on a cert docket is the cert-stage reply's to take.
_APPLICATION_REPLY_RE = re.compile(
    r"^\s*(?:redacted\s+)?reply\s+(?:brief\s+)?(?:of|for|from)\s+(?:the\s+)?(?:\S+\s+){0,3}?applicants?\b",
    re.IGNORECASE,
)
_APPLICATION_REPLY_EXCLUDE_RE = re.compile(
    r"\bamic(?:us|i)\b|\bmotion\b|\bpetitioners?\b", re.IGNORECASE
)


def _is_application_reply_entry(text: str) -> bool:
    """Whether an entry is the applicant's reply on an interim application."""
    return bool(
        _APPLICATION_REPLY_RE.search(text)
        and _BIO_VERB_RE.search(text)
        and not _APPLICATION_REPLY_EXCLUDE_RE.search(text)
    )


def _party_name_tokens(payload: Mapping[str, Any], side: str) -> set[frozenset[str]]:
    """The name tokens of each party ``payload`` serves under ``side``, nameless blocks dropped."""
    names = {
        _name_tokens(str(block.get("PartyName") or "")) for block in _served_blocks(payload, side)
    }
    names.discard(frozenset())
    return names


def _names_petitioner_alone(text: str, payload: Mapping[str, Any]) -> bool:
    """Whether a reply entry naming no side names a petitioner of this docket.

    The reading :data:`_NAMED_REPLY_RE` describes: the filer clause's name
    tokens equal those of a party served under ``Petitioner`` and of none
    served under ``Respondent`` or ``Other``. A name the docket serves on both
    sides places nothing, and neither does a docket serving no petitioner
    block: the reply is then left unstored, which the coverage report can see,
    where a reply stored under the wrong side's label could not be told from
    the petitioner's own.
    """
    if len(text) > _NAMED_REPLY_MAX_CHARS or _NAMED_REPLY_REFUSED_RE.search(text):
        return False
    match = _NAMED_REPLY_RE.search(text)
    if match is None:
        return False
    filer = _name_tokens(match.group("filer"))
    if not filer or filer not in _party_name_tokens(payload, "Petitioner"):
        return False
    return not any(
        filer in _party_name_tokens(payload, side) for side in ("Respondent", OTHER_LIST)
    )


def _is_cert_reply_entry(
    text: str,
    *,
    filed: date | None,
    granted_on: date | None,
    named_against: Mapping[str, Any] | None = None,
) -> bool:
    """Whether an entry is the petitioner's reply at the **cert** stage.

    The text reading (:data:`_CERT_REPLY_RE`), or, where the caller passes the
    docket as ``named_against``, for an entry that names its filer and no side
    the docket's own party lists (:func:`_names_petitioner_alone`); bounded to
    the cert stage the way
    :func:`_is_bio_entry` is: a reply filed after the grant is the merits reply,
    which the merits arms take under their own kind. An entry the bound cannot
    judge stays in, for the reason the opposition does — the merits arm refuses
    the same entry, so the two never both take one. The caller adds the
    docket-order half: nothing after the first disposition entry is read here.
    """
    if _is_post_grant(filed, granted_on) or not _BIO_VERB_RE.search(text):
        return False
    if _CERT_REPLY_EXCLUDE_RE.search(text):
        return False
    if _CERT_REPLY_RE.search(text):
        return True
    return named_against is not None and _names_petitioner_alone(text, named_against)


# A **direct appeal's answer papers**. On a mandatory-jurisdiction appeal there
# is no brief in opposition and no cert reply: the appellee answers the
# jurisdictional statement with a motion (Rule 18.6), and the appellant
# answers the motion (Rule 18.8):
#
#   "Motion to dismiss or affirm filed by appellees Golden Bethune-Hill, et al."
#   "Motion to affirm filed by appellees Common Cause, et al."
#   "Motion to affirm or dismiss filed by appellees Ted Cruz For Senate, et al."
#   "Motion to dismiss filed by State Appellees."
#   "Motion to affirm filed by intervenors-appellees Alliance for Retired Americans, et al."
#
#   "Opposition to motion to dismiss or affirm of appellants … filed."
#   "Opposition to appellees' motions to dismiss or affirm from appellants … filed."
#   "Brief opposing motion to affirm from appellants … filed."
#   "Response to motion to dismiss from appellants … filed."
#   "Opposition to motion of appellants Linda Lamone, et al. filed."
#   "Reply of appellant Donald J. Trump, President of the United States, et al. filed."
#
# They are the same two papers a cert cell reads, the other side's whole answer
# and the last word on it, so the motion joins the combined opposition row and
# the appellant's answer is stored as the cert-stage reply. The caller opens
# both readings only where the docket's entries name the direct appeal's own
# papers (:func:`cert_signals.is_direct_appeal_docket`), which is what keeps a
# Rule 46 motion to dismiss, or a respondent's motion to dismiss the writ as
# improvidently granted, out of an ordinary petition's opposition row. That
# test reads entry text, so a petition whose entries mention a jurisdictional
# statement is open to both, and the appellee filer clause is what such a
# docket would still have to carry.
#
# The **motion** opens the entry, asks to dismiss or to affirm, and is filed by
# an appellee: the filer clause ("of", "by" or "from", the party word within
# three words, "intervenors-appellees" read as one) is required, so an
# appellant's own motion to dismiss its appeal is not the answer to it. A
# ruling on the motion ("Motion to affirm GRANTED.") carries no filer clause
# and is refused by word as well, and so are a motion the Clerk did not accept
# and a motion to dismiss that names a side question (an application, an
# intervention, a rehearing petition).
#
# The **appellant's answer** opens on "opposition", "response", "reply", or a
# brief or memorandum "in opposition" or "opposing", and is filed by an
# appellant. Where it names a motion, the motion is the one to dismiss or
# affirm, or is named bare ("Opposition to motion of appellants …"): a paper
# naming any other motion (to expedite, for leave, to intervene, for divided
# argument) is collateral practice, and so is a response to an order or to a
# suggestion of mootness. A paper whose own opening names an appellee as its
# filer ("Reply of appellees to opposition of appellants …") is the other
# side's, as a motion opening on an appellant is. The caller adds the order: it is read only
# after an appellee's motion on the same docket, before the Court notes
# jurisdiction, and before the first disposition entry.
_APPEAL_ANSWER_RE = re.compile(
    r"^\s*motions?\s+(?:(?:of|by|from)\s+[^.;]{1,120}?\s+)?to\s+(?:dismiss|affirm)\b",
    re.IGNORECASE,
)
_APPEAL_ANSWER_FILER_RE = re.compile(
    r"\b(?:of|by|from)\s+(?:the\s+)?(?:\S+\s+){0,3}?(?:[\w-]+-)?appellees?\b", re.IGNORECASE
)
_APPEAL_ANSWER_EXCLUDE_RE = re.compile(
    r"\bgranted\b|\bdenied\b|\bwithdrawn\b|\bnot\s+accepted\b|\bamic(?:us|i)\b"
    r"|\bapplication\b|\bintervene|\brehearing\b|\bcomplaint\b"
    r"|^\s*motions?\s+(?:of|by|from)\s+(?:the\s+)?(?:\S+\s+){0,3}?(?:[\w-]+-)?appellants?\b",
    re.IGNORECASE,
)
_APPEAL_REPLY_RE = re.compile(
    r"^\s*(?:(?:brief|memorandum)\b(?=.*\b(?:in\s+opposition|opposing)\b)"
    r"|opposition\b|response\b|reply\b)",
    re.IGNORECASE,
)
_APPEAL_REPLY_FILER_RE = re.compile(
    r"\b(?:of|by|from|for)\s+(?:the\s+)?(?:\S+\s+){0,3}?(?:[\w-]+-)?appellants?\b", re.IGNORECASE
)
_APPEAL_REPLY_MOTION_RE = re.compile(r"\bmotions?\b", re.IGNORECASE)
_APPEAL_REPLY_SUBJECT_RE = re.compile(
    r"\bmotions?\s+(?:(?:of|by|from)\s+[^.;]{1,120}?\s+)?to\s+(?:dismiss|affirm)\b"
    r"|\bmotions?\s+(?:of|from|filed\b)",
    re.IGNORECASE,
)
_APPEAL_REPLY_EXCLUDE_RE = re.compile(
    r"\bamic(?:us|i)\b|\brehearing\b|\bsupplement|\bapplication\b|\bletter\b"
    r"|\bnot\s+accepted\b|\bexpedite|\bleave\b|\bintervene|\bstay\b|\bargument\b"
    r"|\border\b|\bsuggestion\b|\bmootness\b"
    r"|^\s*(?:\S+\s+){1,3}?(?:of|by|from|for)\s+(?:the\s+)?(?:\S+\s+){0,3}?(?:[\w-]+-)?appellees?\b",
    re.IGNORECASE,
)


def _is_appeal_answer_entry(text: str) -> bool:
    """Whether an entry is an appellee's motion to dismiss or affirm, docket and stage aside.

    The caller reads it only on a direct-appeal docket and bounds it to the
    stage the way the opposition is bounded (:func:`_is_post_grant`, with the
    noting of probable jurisdiction standing where the grant does).
    """
    return bool(
        _APPEAL_ANSWER_RE.search(text)
        and _APPEAL_ANSWER_FILER_RE.search(text)
        and _BIO_VERB_RE.search(text)
        and not _APPEAL_ANSWER_EXCLUDE_RE.search(text)
    )


def _is_appeal_reply_entry(text: str) -> bool:
    """Whether an entry is the appellant's answer to a motion to dismiss or affirm.

    Docket, stage and order aside: the caller reads it only on a direct-appeal
    docket, after an appellee's motion, before jurisdiction is noted and before
    the first disposition entry.
    """
    if not (
        _APPEAL_REPLY_RE.search(text)
        and _APPEAL_REPLY_FILER_RE.search(text)
        and _BIO_VERB_RE.search(text)
    ):
        return False
    if _APPEAL_REPLY_EXCLUDE_RE.search(text):
        return False
    return not _APPEAL_REPLY_MOTION_RE.search(text) or bool(_APPEAL_REPLY_SUBJECT_RE.search(text))


# The party word the two combined cert-stage arms below read a filer by: either
# side of a cert-form docket, a direct appeal's appellant and appellee included.
# An applicant is not one — those arms are cert-stage and an application has no
# cert stage — and neither is a filer the Clerk names without a party word
# ("Supplemental brief of United States filed.", "Letter of Comcast Corporation,
# et al. submitted."), which no reading of the entry alone can tell from an
# amicus. Both are known losses rather than guesses.
_PARTY_WORD = r"(?:petitioners?|respondents?|appellants?|appellees?)\b"

# A party's **Rule 15.8 supplemental brief**, as the Clerk enters it:
#
#   "Supplemental brief of petitioner Graham Schiff filed. (Distributed)"
#   "Supplemental brief of respondents City of New York, et al. filed."
#   "Second supplemental brief of petitioner Kevin Byrd filed."
#   "Supplemental reply letter brief of respondents Township of Scott … filed."
#   "Letter brief of petitioner … filed."
#   "Supplemental response filed by petitioner Goldman Sachs Bank USA … ."
#   "Supplemental reply of appellant Louisiana filed."
#   "Response to supplemental brief filed by respondents Bryan Collier, et al."
#
# Start-anchored on the "supplemental … brief" opening, an ordinal allowed in
# front and a "reply" or "letter" allowed inside — or on a bare "letter brief",
# the form the Court asks for when it wants new matter briefed short, which is
# the same paper under a shorter caption; or on "supplemental response",
# "supplemental reply" or "response to … supplemental brief", the captions a
# party's answer to the other side's supplemental brief carries, which is the
# same Rule 15.8 paper from the other side — then the filer clause ("of", "for",
# "from", "by" or "on behalf of", a "filed" allowed in front of it, since the
# Clerk sometimes writes the verb before the filer) and a party word within
# three words, the way the opposition's respondent reading is. The anchor is
# what keeps a filing *about* a supplemental brief out: "Motion of respondent
# for leave to file a supplemental brief under seal" and "Motion … for leave to
# file a petition … with the supplemental appendix" open on "Motion". Excluded
# besides: an amicus's supplemental brief (the Solicitor General's "Supplemental
# letter brief of United States as amicus curiae" among them), supplemental
# papers on rehearing, a filing the Clerk did not accept, and anything naming a
# motion.
_SUPPLEMENTAL_BRIEF_RE = re.compile(
    r"^\s*(?:(?:(?:second|third|fourth|fifth)\s+)?supplemental\s+"
    r"(?:(?:reply\s+)?(?:letter\s+)?brief|response|reply)|letter\s+brief"
    r"|response\s+to\s+(?:the\s+)?(?:\S+\s+){0,2}?supplemental\s+(?:letter\s+)?brief)\s+"
    r"(?:filed\s+)?(?:of|for|from|by|on\s+behalf\s+of)\s+(?:the\s+)?(?:\S+\s+){0,3}?" + _PARTY_WORD,
    re.IGNORECASE,
)
_SUPPLEMENTAL_BRIEF_EXCLUDE_RE = re.compile(
    r"\bamic(?:us|i)\b|\brehearing\b|\bnot\s+accepted\b|\bmotion\b", re.IGNORECASE
)

# A party's **letter to the Clerk**, as the Clerk enters it — a wide family,
# because a letter is the form counsel uses for whatever has no rule of its own:
#
#   "Letter of petitioner United States advising the Court of newly enacted
#    legislation filed."
#   "Letter from counsel for respondent filed."
#   "Letter of June 4, 2019 on behalf of respondents filed. (Distributed)"
#   "Letter to Clerk from petitioner submitted."
#   "Letter of petitioner citing supplemental authority filed."
#
# Three conditions, then a rule for what is out. The entry **opens** on
# "Letter" (or "Supplemental letter"), so a filing that only mentions one —
# "Response to letter …", "Corporate Disclosure Letter …", "Rule 12.6 letter of
# …" — is not read as one; the **filer** is a party, read anywhere in the entry
# ("of", "from", "by" or "on behalf of", optionally "counsel for", and the party
# word within two words, so a dated or addressed opening still reads); and the
# Clerk took it in — filed, submitted or received, the last spelled both ways
# the docket spells it.
#
# What is out is the letter that **changes no question before the Court, only
# when or how it is handled**, which is a rule rather than a list of shapes: the
# substantive letters (mootness, settlement, withdrawal, an intervening decision
# or law, a change of position) are the ones that can move a forecast, and the
# procedural ones are routine on nearly every docket and would bury them. Read
# off the entry as: a waiver ("Letter waiving the 14-day waiting period …", a
# waiver of the right to respond), a request about time (an extension of time,
# extending the time, more or additional time), the scheduling of distribution
# (its schedule or date, the distribution of the petition, distributing it for a
# conference, deferring or postponing it), a consent to
# amicus filings (a
# blanket consent, or any letter naming an amicus, which also keeps an amicus's
# own letter out), a corporate-disclosure or Rule 12.6 / Rule 35.3 notice (a
# party below disclaiming interest, a public officer's substitution), a letter
# about a motion pending here (in response or reply to it, in opposition to or
# support of it, withdrawing it) or about a rehearing petition, a letter from the
# Clerk, one the Clerk did not accept, and a "letter brief", which the
# supplemental-brief arm takes. Each procedural reading is a phrase rather than
# a bare word, so a substantive letter that only mentions one — a court below
# that "extended" an injunction, granted a "motion" to dismiss as moot — still
# reads as the letter it is.
_PARTY_LETTER_RE = re.compile(r"^\s*(?:supplemental\s+)?letter\b", re.IGNORECASE)
_PARTY_LETTER_FILER_RE = re.compile(
    r"\b(?:of|from|by|on\s+behalf\s+of)\s+(?:the\s+)?(?:counsel\s+(?:for|of)\s+(?:the\s+)?)?"
    r"(?:\S+\s+){0,2}?" + _PARTY_WORD,
    re.IGNORECASE,
)
_PARTY_LETTER_VERB_RE = re.compile(r"\b(?:filed|submitted|rec(?:ei|ie)ved)\b", re.IGNORECASE)
_PARTY_LETTER_EXCLUDE_RE = re.compile(
    r"\bwaiv|\bextension\s+of\s+(?:the\s+)?time\b|\bextend(?:ing)?\s+(?:the\s+)?time\b"
    r"|\bdistribution\s+(?:schedule|date)\b|\bdistribution\s+of\s+the\s+petition\b"
    r"|\b(?:defer|delay|postpon)\w*\s+(?:the\s+)?distribution\b"
    r"|\bdistribut\w*\s+for\s+(?:the\s+)?conference\b|\b(?:additional|more)\s+time\b"
    r"|\bamic(?:us|i)\b|\bblanket\s+consent\b"
    r"|\bdisclosure\b|\b12\.6\b|\b35\.3\b"
    r"|\b(?:response|reply|opposition|support)\s+(?:to|of)\s+(?:the\s+)?(?:\S+\s+){0,2}?motion\b"
    r"|\bwithdraw\w*\s+(?:the\s+|its\s+|their\s+)?(?:\S+\s+)?motion\b"
    r"|\brehearing\b|\bfrom\s+(?:the\s+)?clerk\b|\bnot\s+accepted\b"
    r"|\bletter\s+brief\b",
    re.IGNORECASE,
)


def _is_supplemental_brief_entry(text: str) -> bool:
    """Whether an entry is a party's supplemental brief, stage aside.

    The caller adds the stage: these are cert-stage papers, read before the
    grant and before the first disposition entry, as the cert-stage reply is.
    """
    return bool(
        _SUPPLEMENTAL_BRIEF_RE.search(text)
        and _BIO_VERB_RE.search(text)
        and not _SUPPLEMENTAL_BRIEF_EXCLUDE_RE.search(text)
    )


def _is_party_letter_entry(text: str) -> bool:
    """Whether an entry is a party's substantive letter to the Clerk, stage aside.

    The caller adds the stage, as it does for the supplemental brief.
    """
    return bool(
        _PARTY_LETTER_RE.search(text)
        and _PARTY_LETTER_FILER_RE.search(text)
        and _PARTY_LETTER_VERB_RE.search(text)
        and not _PARTY_LETTER_EXCLUDE_RE.search(text)
    )


# Where the questions-presented section of a petition ends: the next standard
# front-matter heading. Petitions front the QP page, so the section runs from
# the QUESTION(S) PRESENTED heading to the first of these that is *set as a
# heading* (:func:`_is_heading_match`), not merely spelled like one.
#
# The words of a phrase are joined by `\s+`, never a literal space, because a
# printed heading's words are separated by whatever the layout left between
# them and the extraction preserves that: one space, the extra blanks a
# justified caps line extracts with ("PARTIES  TO  THE  PROCEEDING"), a run of
# TABS where the filing sets its front matter in a table — some petitions
# extract with tabs as their only separator, no line break after the heading
# and the question running on the heading's own line — or a line break the
# printed heading wrapped at ("RELATED\nCASES"). A literal space reads every
# one of those as no terminator at all, and the cost is not a long section: the
# capture runs past the front matter into the table of contents, where the
# leader-dot rule discards it, so the heading is found and nothing is derived.
# Widening the separator shortens sections in practice (every corpus change it
# produced was a strict prefix of the old value); it is NOT shorten-only by
# construction — a new match rejected as a heading can consume span that hides
# a later old-accepted one — but that path degrades to an over-capture, never a
# fragment, which the section-end docstring already declares tolerated.
# Authoring constraint for the phrase tuple: word sequences whose only regex
# constructs are (?:...) groups, escaped literals and a `?` on a letter — the blanket
# space-to-\s+ rewrite below would corrupt a space inside a character class.
# `QUESTION\s?S?`: pypdf can recover a small-caps "QUESTIONS" with the plural's
# "S" set apart ("QUESTION S PRESENTED"), and the singular and plural headings
# are otherwise the same rule. A heading's "FOR REVIEW" tail is part of the
# heading, not the first words of the section.
_QP_START_RE = re.compile(r"QUESTION\s?S?\s+PRESENTED(?:\s+FOR\s+REVIEW\b)?", re.IGNORECASE)
# The other wording a petition heads the page with ("Questions to Review",
# "Question for Review"). Unlike the start rule above, ordinary prose says these
# words too, and an argument heading shouts them ("THIS CASE PRESENTS IMPORTANT
# QUESTIONS FOR REVIEW"), so a match opens the section only where it stands
# alone on its line (:func:`_qp_starts`).
_QP_REVIEW_HEADING_RE = re.compile(r"QUESTIONS?\s+(?:TO|FOR)\s+REVIEW", re.IGNORECASE)
# A page folio left alone on the section's last line, the page break the
# extraction carried in before the next heading ("ii", "1"): a print artifact,
# never part of a question. Its known bound: a genuine last line that is only a
# short number ("U.S.S.G. §" broken before "1") loses that line, which a question
# ending on its "?" never has.
_QP_TRAILING_FOLIO_RE = re.compile(r"\n[ \t]*(?:[ivx]{1,6}|\d{1,3})[ \t]*\Z", re.IGNORECASE)
# The front-matter headings that close the section. The table of contents runs
# under several names ("Table of Content", "Topical Index"), and a pro se
# petition often heads its authorities "Points and Authorities" and its
# appendix list "Table of Appendices"; each of those otherwise lets the capture
# run into the dotted list beneath, which the TOC test then reads as a
# contents page and discards along with the questions above it.
_QP_END_PHRASES = (
    "PARTIES TO THE PROCEEDING",
    "CORPORATE DISCLOSURE",
    r"RULE 29\.6",
    "RELATED (?:CASES|PROCEEDINGS)",
    "TABLES? OF CONTENTS?",
    "TOPICAL INDEX",
    "TABLES? OF AUTHORITIES",
    "POINTS AND AUTHORITIES",
    "TABLE OF APPENDI(?:X|CES)",
    "LIST OF (?:ALL )?(?:PARTIES|PROCEEDINGS)",
    "OPINIONS? BELOW",
    "IN THE SUPREME COURT",
)
_QP_END_RE = re.compile(
    "|".join(phrase.replace(" ", r"\s+") for phrase in _QP_END_PHRASES), re.IGNORECASE
)
# Title case as a petition sets a heading: a capitalized first word, then
# capitalized words and the lower-case function words that stay small in a title
# ("Parties to the Proceeding", "Table of Authorities"). Used with the position
# test in :func:`_is_heading_match`.
_QP_TITLE_CASE_RE = re.compile(
    r"[A-Z][A-Za-z0-9.]*(?:\s+(?:of|to|the|in|and|for|a|an)\b|\s+[A-Z0-9][A-Za-z0-9.]*)*"
)
# What may stand before a heading on its line and still leave it set as one: the
# number or letter a petition enumerates its front matter with ("II. Parties to
# the Proceeding", "3) Related Cases", "Ia."), as the extraction recovers it —
# "IL" is "II." read off the page — then the article a heading sometimes opens
# on ("A List of ...") or the words a related-cases heading is extended with
# ("Statement of Related Proceedings", "Parties and Related Cases"). Those words
# are a lead-in here rather than part of the phrase above, so that "PARTIES and
# RELATED CASES" still ends the section on its all-caps tail. A short word
# can pass for the letter form ("I", "No."), so this is a position test and not
# a heading test on its own: :func:`_is_heading_match` still asks the words
# after it to be set as a heading.
_QP_HEADING_ENUMERATOR_RE = re.compile(
    r"\s*(?:(?:[IVXL]{1,5}|\d{1,2}|[A-Z])(?:[a-z]?[.)])?\s*)?"
    + r"(?:A\s+|(?i:statement\s+of|parties\s+and)\s+)?"
)
# The roman-numeral form of that enumerator, with its period (the pronoun "I"
# opens lines too), or "IL", the "II." the extraction misreads: after it the
# heading counts in any case, because a petition that numbers its front matter
# sets the words after the numeral as it pleases ("II. List of all proceedings
# in state courts").
_QP_ROMAN_ENUMERATOR_RE = re.compile(r"\s*(?:[IVX]{1,5}\.|IL\.?)\s+(?:A\s+)?")
# Two phrases a question says in title case as a name rather than a heading: the
# caption, which a question cites as a court ("1. In the Supreme Court of
# Florida, ..."), and the title of a filing ("Memorandum of / Points and
# Authorities"). Out of caps, the caption counts only where it opens its line
# outright, as it always has, and the filing title only alone on its line.
_QP_CAPTION_RE = re.compile(r"IN\s+THE\s+SUPREME\s+COURT", re.IGNORECASE)
_QP_FILING_TITLE_RE = re.compile(r"POINTS\s+AND\s+AUTHORITIES", re.IGNORECASE)
# A QP section beyond this is a parsing miss, not a question (they run a page).
_QP_MAX_CHARS = 4_000
# Below this a capture is a front-matter crumb, not a question. The crumbs the
# scan lands on — a table-of-contents folio ("i"), a numbered heading stub ("I.
# In the") — run one to fifteen characters; a real QP page runs hundreds, and
# its shortest legitimate shape is the bare overrule question ("Whether Roe v.
# Wade should be overruled." — 40 characters). 40 is therefore a judgment on
# where to cut, not a measured boundary: it clears every observed crumb by a
# wide margin, and the questions it can cost are the handful pitched shorter
# still ("Whether Chevron should be overruled." — 36). That trade is the right
# way round because a capture under the floor degrades to the *empty*
# extraction, which the manifest labels as such and the labeling extract skips,
# while a fragment stored as text reads to every consumer as the question.
_QP_MIN_CHARS = 40
# A captured section that is really a table-of-contents entry, in the two forms
# a TOC aligns its page numbers. A petition's own TOC lists "QUESTIONS
# PRESENTED" with a page reference, so matching that entry instead of the real
# heading captures the TOC instead of the questions.
#
# Leader dots (to a page number): pypdf preserves them, and a genuine QP body —
# prose — never carries a run of them, so the run is the reliable tell.
# Tolerates the spaced form (". . . .") some fonts extract to, which is also why
# the run has to be long: a legal quotation elides with a four-dot ellipsis
# (". . . ."), so a shorter bound reads a question quoting a statute as a
# contents page. A printed leader runs the width of the line — dozens of dots —
# so eight is far below any real leader and far above any ellipsis.
_QP_TOC_RE = re.compile(r"(?:\.\s*){8,}")
# Space alignment: the same entry set flush-right with blanks instead of dots,
# which leaves the capture (everything *after* the heading text) as nothing but
# alignment and the folio the entry points at — roman in the front matter,
# arabic in the body. Bounded the way the dot rule bounds itself: a run of
# blanks no word spacing produces, and then the folio must be all that is left
# of the line. A real QP page cannot look like this — its heading is followed by
# the question, not by a bare number — so the rule stays a TOC discriminator
# rather than a page filter.
_QP_TOC_FOLIO = r"[ \t]{3,}(?:[ivx]{1,6}|\d{1,3})[ \t]*"
_QP_TOC_SPACES_RE = re.compile(rf"\A{_QP_TOC_FOLIO}(?:\n|\Z)", re.IGNORECASE)
# The same shape seen from the other side, for classifying an *already stored*
# QP text (whose leading alignment has long since been stripped): a line of the
# stored value that ends heading-text, blanks, folio is TOC residue. Folios only
# in the case front matter prints them — lower-case roman — because here a
# capitalized token *does* follow text on the line, and upper-case roman would
# read a justified line ending "under Title   VII" as a contents entry.
_QP_TOC_LINE_RE = re.compile(rf"\S{_QP_TOC_FOLIO}(?:\n|\Z)")


@dataclass(frozen=True)
class DocumentRef:
    """One fetchable filed document, selected from the docket JSON."""

    kind: str
    url: str
    entry_date: str | None
    description: str


@dataclass(frozen=True)
class ExtractedText:
    """The text recovered from one PDF, and how it was arrived at."""

    text: str
    pages: int
    truncated: bool
    ocr_derived: bool = False
    """Whether any page's text came from OCR rather than the PDF's text layer."""


# The OCR seam: a page index into the same PDF's `reader.pages` order (0-based)
# -> the text OCR read off that page's rendered image, or "" where it read
# nothing. Injected rather than imported so the extractor — which every fetching
# lane calls — carries no OCR dependency; only the recovery pass, whose own step
# installs tesseract, supplies one. An implementation should own its failures
# and return "" rather than raise; the extractor enforces that either way, since
# a raising renderer must cost its own page, never the digital pages beside it.
OcrPage = Callable[[int], str]

# The text-layer floor, in characters on one page, under which a page counts as
# an image the layer does not carry. A filing set as a scan often still has a
# little text on each page: a letterhead above a scanned letter body, a page
# stamp, a filing banner. Such a page is not blank, so "no text at all" misses
# it. The floor does two jobs with one number. Per page, it is where the
# extractor asks a supplied OCR seam for a second reading (`_read_pages`). Per
# document, as an average over its pages, it is where a stored row joins the
# OCR recovery class (`ocr_recovery.is_thin_text`).
#
# Sized on the stored documents of the index blob of 2026-11-10 (sha a5137ed9),
# live slice, fetched kinds, rows with pages and one link and not cut at the
# cap (37,707 rows): 1,015 have no text; 232 have some and average under 200
# characters a page; 137 average 200 to 300; 267 average 300 to 400; and
# typeset pages run past 1,000. A sample of the Court's own PDFs under 200 was
# blank or image pages throughout, with at most a few pages of real text each;
# from 200 to 300 it was mixed; and from 300 up it was mostly short petitions
# with a little text on every page, a real layer OCR adds nothing to. The floor
# sits at the low end of that, where a row in the class is a scan.
THIN_PAGE_CHARS = 200

# How many times longer than a thin page's own text layer an OCR reading must
# be before it replaces that layer.
THIN_PAGE_GAIN = 2

# How many consecutive pages under the floor make a run the extractor marks as
# unread (`unread_page_runs`). A filing set in two passes can carry a text layer
# on its front matter and its appendix and none on the pages between, so the
# document's average clears the floor while its argument is page images. One
# thin page is a divider or a signature page, and two are a divider beside a
# short page, in filings that are otherwise typeset; from three in a row the
# pages are images.
#
# Sized on a page-by-page reading of the Court's own PDFs for stored rows of the
# index blob of 2026-11-13 (sha 513cff96), by text-layer character counts and
# no stored text; `docs/freeze-record.md` carries the count under this
# constant's name.
UNREAD_RUN_PAGES = 3

# How every note the pipeline writes into a stored text opens; a filing
# printing it is defused.
_CUT_NOTE_OPENER = "[pipeline note:"
# The opener as a filing's own text keeps it once defused.
_DEFUSED_NOTE_OPENER = "[pipeline-note-in-filing:"
# The note an unread run leaves where the run starts. Matched whole, opener to
# closing bracket, so a stored row is read as carrying one only where the
# extractor wrote it.
_UNREAD_NOTE_RE = re.compile(
    r"\[pipeline note: PDF pages (\d+) to (\d+) have little or no text layer;"
    r" where they are page images, what they say is not in this text\]"
)


def unread_page_runs(pages: Sequence[str]) -> list[tuple[int, int]]:
    """The ``[start, end)`` runs of consecutive pages a text layer does not carry.

    A page is under the floor where its stripped text is shorter than
    :data:`THIN_PAGE_CHARS`, and a run is :data:`UNREAD_RUN_PAGES` or more such
    pages in a row. Runs are read only in a document that otherwise extracts,
    one with a page at or over the floor: a filing thin on every page is the
    whole-document case, which the recovery class takes on its average and
    provisioning stamps where it is empty.
    """
    thin = [len(page.strip()) < THIN_PAGE_CHARS for page in pages]
    if all(thin):
        return []
    runs: list[tuple[int, int]] = []
    start: int | None = None
    for index, is_thin in enumerate([*thin, False]):
        if is_thin and start is None:
            start = index
        elif not is_thin and start is not None:
            if index - start >= UNREAD_RUN_PAGES:
                runs.append((start, index))
            start = None
    return runs


def _unread_note(start: int, end: int) -> str:
    """The note for the unread run ``[start, end)``, naming its PDF pages from one."""
    return (
        f"{_CUT_NOTE_OPENER} PDF pages {start + 1} to {end} have little or no text layer;"
        " where they are page images, what they say is not in this text]"
    )


def note_unread_pages(pages: Sequence[str]) -> list[str]:
    """``pages`` with a note opening each unread run (:func:`unread_page_runs`).

    The note is its own line at the head of the run's first page, so the page
    list keeps its length and every later reading of it by page index, the
    appendix-aware cut among them, still names the PDF's own pages. Whatever
    the run's pages do carry stays under the note. A filing's own text cannot
    pass for a note: the opener is defused wherever a page prints it.
    """
    noted = [page.replace(_CUT_NOTE_OPENER, _DEFUSED_NOTE_OPENER) for page in pages]
    for start, end in unread_page_runs(noted):
        noted[start] = f"{_unread_note(start, end)}\n{noted[start]}"
    return noted


def has_unread_pages_note(text: str) -> bool:
    """Whether a stored text carries the extractor's unread-run note."""
    return _UNREAD_NOTE_RE.search(text) is not None


def strip_unread_notes(text: str) -> str:
    """``text`` without the extractor's unread-run notes."""
    return _UNREAD_NOTE_RE.sub("", text)


def carries_cut_note(text: str) -> bool:
    """Whether a stored text carries a note a storage cut left in it.

    Every pipeline note shares one opener, and the unread-run note marks pages
    that were never text, not a cut, so it is set aside before the opener is
    looked for.
    """
    return _CUT_NOTE_OPENER in strip_unread_notes(text)


def _entry_link(
    entry: Mapping[str, Any], *, prefer: tuple[str, ...], fallback: bool = True
) -> tuple[str, str] | None:
    """(url, description) of the first preferred link on an entry, else its first.

    ``prefer`` is a label list in preference order, matched case-insensitively
    against the link's ``Description``, because one entry family can post its
    filing under more than one label — a cert petition as ``Petition``, a direct
    appeal's opening filing as ``Jurisdictional Statement``. The any-link
    fallback keeps an unforeseen label fetchable rather than dropping the entry,
    which is why the list is a preference and not a filter.

    ``fallback=False`` makes it a filter, for the two callers whose entries carry
    links that are reliably *not* the filing. An application entry posts
    ``Written Request`` and ``Proof of Service`` beside (or instead of) its
    ``Main Document``, and taking the first link there stores a covering letter
    as the application's text; a merits brief posts its certificate of word
    count and proof of service the same way. Both fail in the direction the
    coverage report can see — an absent row — where a mislabelled one would be
    invisible to every consumer.
    """
    links = [link for link in entry.get("Links") or [] if isinstance(link, Mapping)]
    for label in prefer:
        for link in links:
            if str(link.get("Description", "")).strip().lower() == label:
                url = str(link.get("DocumentUrl") or "").strip()
                if url:
                    return url, str(link.get("Description", ""))
    if not fallback:
        return None
    for link in links:
        url = str(link.get("DocumentUrl") or "").strip()
        if url:
            return url, str(link.get("Description", ""))
    return None


def _application_term(payload: Mapping[str, Any]) -> int | None:
    """The application Term a live payload's own number carries, or ``None``."""
    return corpus.scotus_application_term_year(str(payload.get("CaseNumber") or ""))


def _is_application_entry(text: str, term: int | None) -> bool:
    """Whether an entry is an application's own submission, seeking relief.

    Two conditions, and the second is a **positive** test rather than an
    exclusion list. The entry must be a submission
    (:data:`_APPLICATION_ENTRY_RE`), and its ask must read *substantive* to
    :func:`~fedcourtsai.pipeline.interim_signals.application_kind_for_term` at
    the docket's own Term (``term``) — the reading ingest stores as
    ``application_kind``, which the predicate
    :func:`~fedcourtsai.pipeline.interim_signals.is_predictable_application`
    gates the interim predict queue on, so the selector fetches exactly the
    class that mints cells and nothing else.

    The alternative — "any submission that is not an extension of time" — is
    what the docket defeats. The Clerk writes renewals as "Application (24A797)
    **to extend further the time** from June 11 to July 11, submitted to Justice
    Kavanaugh", which no plain extension phrase catches, and the administrative
    family is wider than extensions anyway: leave to file a brief "in excess of
    the word limit" is the same kind of covering request. Each one selected is a
    wasted fetch, a lawyer's letter in the cell's ``record/documents/``, and a
    row on a coverage report whose kind then means two things. Reading the ask
    positively bounds the arm by what the interim stage can actually forecast.

    An ask the classifier cannot read (``unknown``) is not selected. That is the
    conservative direction and it costs no cell: the same reading keeps the
    docket out of the predict queue, so nothing is ever minted that would have
    wanted the document.

    The Clerk's **renewal** form falls out of the same rule rather than needing
    its own exclusion, which is where this differs from the arrival-date rule
    (``interim_signals._APPLICATION_RENEWAL_RE`` names it explicitly).
    "Application (26A118) refiled and submitted to Justice Alito." states no
    ask, so it reads ``unknown`` and is not selected on its own; a renewal that
    *does* restate the ask is, and on a docket carrying both, docket order takes
    the head entry first anyway. The arrival rule has to name the form because
    it is dating a stage and a renewal postdates the application's own first
    denial; a selector that already refuses an unreadable ask inherits the
    protection.
    """
    return (
        _APPLICATION_ENTRY_RE.search(text) is not None
        and application_kind_for_term([text], term) is ApplicationKind.substantive
    )


def select_documents(
    payload: Mapping[str, Any], *, lead: Mapping[str, Any] | None = None
) -> list[DocumentRef]:
    """The fetchable predict-input documents on one docket JSON (pure).

    ``lead`` is the lead docket's JSON where this docket is a **consolidated
    member** (:func:`consolidation_lead`): once the Court consolidates cases
    for briefing and argument, every later filing is entered on the lead
    docket alone, so a member's own JSON never shows the merits briefs written
    for it. A merits kind the member's own docket does not yield is then taken
    from the lead's (:func:`_lead_merits_refs`); the member's own filings, and
    every cert-stage kind, stay the member's. Without ``lead`` this reads one
    docket, as follows — and where that docket is itself a consolidation
    **lead**, its merits kinds prefer the filings made for the lead over a
    member's (:func:`_select_lead_own`).

    Seventeen arms, all entry-keyed rather than form-keyed — the payload says which
    filings it carries, and nothing here needs to be told the docket's form. Twelve
    of them are additionally **stage**-keyed, on the grant date read off the same
    payload (:func:`cert_signals.cert_grant_date`), because the cert stage and the
    merits stage spell a party's brief and a party's reply identically and only
    the date separates them; five read the stage in docket order as well, before
    the first disposition entry (and the invited brief after the Court's call for
    the Solicitor General's views).

    - The **case-opening filing** (:data:`_CASE_OPENING_ENTRY_RE`), stored as
      ``petition``: the ordinary cert petition, a petition for certiorari
      before judgment, for mandamus, for prohibition, or for habeas corpus, and
      a direct appeal's statement as to jurisdiction. One per docket, the first
      in docket order, taken from the entry's own ``Petition`` or
      ``Jurisdictional Statement`` link.
    - The **application** (:func:`_is_application_entry`), stored as
      ``application``: the entry submitting an application for **substantive**
      interim relief to a Justice, taken from its ``Main Document`` link and
      from no other. One per docket, the first in
      docket order — an application docket has one application, and a
      later entry naming the number is reciting it. Selected on a cert docket
      too where an interim application was filed into one, which is the right
      reading: the filing is real and the cell should read it. An
      administrative application — more time, more pages — is not selected.
    - The **response to the application**
      (:func:`~fedcourtsai.pipeline.interim_signals.is_response_filed_entry`),
      stored as ``application-response``: the first "Response to application …
      filed." entry, from its ``Main Document`` link alone — the entry that
      dates the interim response-filed moment, so that moment's cell holds the
      filing that opened it, and a cell cut before it never does.
    - The **applicant's reply** (:func:`_is_application_reply_entry`), stored as
      ``application-reply``: the first "Reply of applicant … filed." entry, from
      its ``Reply`` link — the label the Clerk posts it under — or its ``Main
      Document`` link, and from no other.
    - The **separately linked appendix** (:func:`_appendix_ref`), stored as
      ``appendix``: the ``Appendix`` link the case-opening or application entry
      posts beside the filing itself, and no other link. One per docket, the
      first in docket order. Its text is cut by the appendix-aware rule
      (:func:`cut_filing_text`), so a long appendix keeps the opening of every
      opinion and order it carries.
    - **Every** non-amicus brief in opposition filed at the **cert stage**
      (:func:`_is_bio_entry`) — a petition with multiple respondents draws a BIO
      from each, and taking only the last silently dropped the lead respondent's
      (the most predictive one) whenever a secondary respondent filed later. All
      distinct-URL BIOs are returned, in docket order;
      :func:`fetch_case_documents` combines them into the single
      ``brief-in-opposition`` document. A respondent's brief is read in the
      Court's "Brief for the respondent(s)", "Response of respondent(s)" and
      Solicitor General's "Memorandum of respondent United States" spellings
      as well (:func:`_is_bio_entry`). On a **direct appeal**
      (:func:`cert_signals.is_direct_appeal_docket`) every appellee's **motion
      to dismiss or affirm** (:func:`_is_appeal_answer_entry`) joins the same
      row, from its ``Main Document`` link alone: it is the answer to the
      jurisdictional statement, read before jurisdiction is noted and before
      any disposition entry.
    - **Every** **cert-stage reply of the petitioner**
      (:func:`_is_cert_reply_entry`), stored as ``cert-reply``: each reply of
      the petitioner filed before the grant and before any disposition entry,
      from its ``Main Document`` link alone, distinct URLs in docket order,
      combined by :func:`fetch_case_documents` into the one row. A petition
      ordinarily draws one; a respondent whose response is filed after it
      can draw a second. An entry naming its filer and no side ("Reply of
      <name> submitted.", the filing system's wording before the Clerk's
      review) is the petitioner's where the docket serves that name under
      ``Petitioner`` alone (:func:`_names_petitioner_alone`), read only after
      an opposition and on a docket with no application. The merits reply
      arm below reads the same words
      after the grant; the date is the only thing between them. On a direct
      appeal the **appellant's answer to the motion to dismiss or affirm**
      (:func:`_is_appeal_reply_entry`) is stored under the same kind: the
      first one after an appellee's motion, on the same bounds. A direct
      appeal's row holds one paper under either reading, where a petition's
      replies are all taken, because that reading opens on
      "opposition", "response" or "reply" alike and a second paper matching
      it is as likely collateral as a second answer.
    - The **Solicitor General's invited brief**
      (:func:`cert_signals.sg_invited_brief_position`), stored as
      ``sg-invited-brief``: the first brief for the United States as amicus
      curiae entered after the Court's invitation
      (:data:`cert_signals.CVSG_RE`) and before any disposition entry, from its
      ``Main Document`` link alone — the entry the sg-brief moment is dated
      from. A first brief posting no such link stores nothing; a later one is
      never taken in its place. No other cert-stage amicus brief is selected by
      any arm.
    - The **petitioner's brief on the merits**
      (:func:`merits_signals.is_petitioner_merits_brief`) and the
      **respondent's** (:func:`~merits_signals.is_respondent_merits_brief_document`),
      stored as ``merits-brief-petitioner`` and ``merits-brief-respondent``: one
      per side, the first in docket order after the grant, each from its own
      ``Main Document`` link and from no other — a merits-brief entry posts its
      certificate of word count and proof of service beside the filing. Per side
      and never combined, so each brief carries one URL and its own extraction
      cap. The first in docket order whose entry posts that link is the opening
      brief; the reprint that rides the joint appendix is passed over
      because the opening brief precedes it — where the opening brief's own entry
      posts no ``Main Document``, the reprint fills the side instead, which is
      the right degradation. **One per side is the accepted residual**, and it
      differs from the opposition arm deliberately: a case with several
      respondent groups files several merits briefs, and only the first is
      stored. Combining them is what the per-side kinds exist to avoid, so the
      later groups' briefs are a known loss rather than an oversight.
    - The **petitioner's reply on the merits**
      (:func:`merits_signals.is_petitioner_merits_reply`) and the
      **respondent's** (:func:`~merits_signals.is_respondent_merits_reply`),
      stored as ``merits-reply-petitioner`` and ``merits-reply-respondent``: a
      separate entry family ("Reply [Brief] of/for …") the brief anchors never reach,
      read on exactly the terms those arms are — one per side, the first in
      docket order after the grant, ``Main Document`` only, and the same
      post-grant bound. That bound does more work here than anywhere else in this
      function: the *cert*-stage reply to a brief in opposition is spelled word
      for word the same and is a routine filing, so an unbounded arm would store
      a reply to the BIO as merits advocacy across a large part of the docket
      stock. Under Rule 25.3 the petitioner is the side that ordinarily
      replies; the respondent arm reaches the postures where the last word is its
      own — a cross-petition, a case the Court appointed an amicus to defend
      the judgment in, or a **sur-reply** the Court's amended briefing schedule
      allows ("Sur-reply of respondents … filed."), which is read as that
      side's reply and takes the slot only where no reply of the side holds it.
      Neither reading is closed at the merits judgment, as the sided one is
      not: a reply filed after it takes a slot still empty.
      A petitioner's reply whose entry **names the filer and no side** ("Reply
      of Department of Homeland Security, et al. filed.", as on a case granted
      from an application) is read by name
      (:func:`_names_petitioner_alone`): the filer clause must equal a party
      the docket serves under ``Petitioner`` and none it serves under
      ``Respondent`` or ``Other``, and the entry must sit below the respondent's
      merits brief or a Court-appointed amicus's. Read on a docket's own
      entries only: a consolidation lead's side-less reply, and a respondent's,
      stay unread.
    - The **United States' amicus brief on the merits**
      (:func:`is_united_states_merits_amicus_entry`, after the grant), stored
      as ``merits-amicus-united-states``: the first such entry in docket order
      after the grant whose entry posts a ``Main Document`` link, from that link
      alone — the merits arms' own terms. The entry anchor is the invited
      brief's, widened for this arm alone to the caption that names the
      supported side after the filer, so "Brief for the United States as amicus
      curiae supporting petitioners filed.", "Brief amicus curiae of United
      States filed." and "Brief amicus curiae of United States supporting
      vacatur filed." are read and an amicus whose name opens with the same
      words is not; the post-grant bound is what keeps the invited brief, filed
      before the grant, under its own kind. It follows every party arm, and the
      three arms after it read only pre-grant entries, so an entry any other arm
      reads is never offered to it and no other kind's selection moves.
    - The **Court-appointed amicus's brief on the merits**
      (:func:`merits_signals.is_appointed_amicus_merits_brief`, after the
      grant), stored as ``merits-brief-appointed-amicus``: the first such entry
      in docket order after the grant whose entry posts a ``Main Document``
      link, from that link alone — the merits arms' own terms, read by the
      anchor that dates the briefed moment from the same entry. An appointed
      amicus arguing the petitioner's side is refused, as that anchor refuses
      it. It follows the United States' arm, and no earlier arm reads an
      appointed amicus's brief, so no other kind's selection moves. Every
      other merits-stage amicus brief stays unselected.
    - **Every** party's **supplemental brief** filed while the petition is
      pending (:func:`_is_supplemental_brief_entry`), and **every** party's
      **letter** to the Clerk that bears on the case rather than on its
      handling (:func:`_is_party_letter_entry`), stored as
      ``supplemental-brief`` and ``party-letter``: each from its ``Main
      Document`` link alone, distinct URLs in docket order, read before the
      grant and before the first disposition entry, and combined by
      :func:`fetch_case_documents` into one row per kind. Read by the last two
      arms of the chain, so no entry an earlier arm takes reaches them.
    - **Every** respondent's **cert-stage brief in support of the petition**
      (:func:`is_brief_in_support_entry`), stored as ``brief-in-support``:
      each from its ``Main Document`` link alone, distinct URLs in docket
      order, read before the grant and before the first disposition entry,
      and combined by :func:`fetch_case_documents` into the one row. The
      opposition arm refuses these entries on the words "in support", and
      this arm sits after every arm but the two above, which refuse them too
      (neither is a supplemental brief or a letter), so no other kind's
      selection moves.

    ``QPLink`` is deliberately never selected: it is generated at grant time and
    leaks the outcome; the questions presented are derived from the petition
    text instead (:func:`extract_questions_presented`).
    """
    # A docket's own entries are read against its own party lists, so the
    # merits reply's by-name reading opens on them. A consolidation lead
    # carries every member's filings, and a name on it places nothing.
    if lead is None:
        return (
            _select_lead_own(payload)
            if _is_consolidation_lead(payload)
            else _select_own(payload, merits_reply_by_name=True)
        )
    own = _select_own(payload, merits_reply_by_name=True)
    held = {ref.kind for ref in own}
    borrowed = [ref for ref in _lead_merits_refs(lead, member=payload) if ref.kind not in held]
    if not borrowed:
        return own
    order = {kind: index for index, kind in enumerate(FETCHED_DOCUMENT_KINDS)}
    # Stable on the provisioning order, so a borrowed brief sits where the
    # member's own would have: the opposition briefs share one kind and keep
    # their docket order among themselves.
    return sorted([*own, *borrowed], key=lambda ref: order[ref.kind])


def _select_own(  # noqa: PLR0912,PLR0915 - one arm per kind
    payload: Mapping[str, Any], *, merits_reply_by_name: bool = False
) -> list[DocumentRef]:
    """:func:`select_documents` over one docket's own entries.

    ``merits_reply_by_name`` opens the petitioner's merits reply to an entry
    that names its filer and no side (:func:`_names_petitioner_alone`). The
    caller sets it only where ``payload`` is one docket's own entries and
    party lists, never a consolidation lead's.
    """
    granted_on = cert_grant_date(payload)
    petition: DocumentRef | None = None
    application: DocumentRef | None = None
    appendix: DocumentRef | None = None
    cert_replies: list[DocumentRef] = []
    seen_reply_urls: set[str] = set()
    sg_brief: DocumentRef | None = None
    merits_petitioner: DocumentRef | None = None
    merits_respondent: DocumentRef | None = None
    reply_petitioner: DocumentRef | None = None
    reply_respondent: DocumentRef | None = None
    amicus_united_states: DocumentRef | None = None
    appointed_amicus: DocumentRef | None = None
    application_response: DocumentRef | None = None
    application_reply: DocumentRef | None = None
    bios: list[DocumentRef] = []
    seen_bio_urls: set[str] = set()
    support_briefs: list[DocumentRef] = []
    seen_support_urls: set[str] = set()
    supplemental_briefs: list[DocumentRef] = []
    party_letters: list[DocumentRef] = []
    seen_combined_urls: set[str] = set()
    # Docket-order stage marker for the reply arm: whether the petition has been
    # disposed of, updated *after* an entry is read, so the entry that disposes
    # of the petition is itself never a filing here.
    disposed = False
    # The invited brief is located once, by the parse that also dates the
    # sg-brief moment, so the stored document and the moment are one entry.
    # Positions count the mapping entries alone, as `proceedings_entries` does.
    sg_position = sg_invited_brief_position(payload)
    term = _application_term(payload)
    # A direct appeal's answer papers are read only on a docket that carries
    # the appeal's own papers, and the appellant's answer only once an
    # appellee's motion has been read above it.
    texts = [
        str(entry.get("Text") or "")
        for entry in payload.get("ProceedingsandOrder") or []
        if isinstance(entry, Mapping)
    ]
    direct_appeal = is_direct_appeal_docket(texts)
    # A direct appeal's summary exits (an affirmance, a dismissal for want of
    # jurisdiction) dispose of it as a denial does a petition, and are read
    # only where the docket-level gate opens them: all closed on a petition.
    exit_gates = direct_appeal_exit_gates(texts)
    appeal_answered = False
    # Whether an application entry has been read, link or no link: it closes
    # the cert-stage reply's by-name reading for the rest of the docket.
    application_seen = False
    # Whether the respondent's brief on the merits, or a Court-appointed
    # amicus's, has been read after the grant, link or no link: the
    # petitioner's merits reply answers it, so the by-name reading of that
    # reply opens only below it.
    merits_answered = False
    position = -1
    for entry in payload.get("ProceedingsandOrder") or []:
        if not isinstance(entry, Mapping):
            continue
        position += 1
        text = str(entry.get("Text") or "")
        entry_date = str(entry.get("Date") or "") or None
        filed = _parse_entry_date(entry_date)
        # Read ahead of the opposition arm, which would otherwise take an
        # appellant's "Brief in opposition to motion to affirm" into the
        # appellees' row. A second answer is dropped rather than left to it.
        appeal_reply = (
            appeal_answered
            and not disposed
            and not _is_post_grant(filed, granted_on)
            and _is_appeal_reply_entry(text)
        )
        if petition is None and _CASE_OPENING_ENTRY_RE.search(text):
            found = _entry_link(entry, prefer=_CASE_OPENING_LINK_LABELS)
            if found is not None:
                petition = DocumentRef(KIND_PETITION, found[0], entry_date, found[1])
            appendix = appendix or _appendix_ref(entry, entry_date, filing=petition)
        elif application is None and _is_application_entry(text, term):
            application_seen = True
            # No any-link fallback here: an application entry's other links are
            # the covering `Written Request` and `Proof of Service`, which are
            # not the filing (:func:`_entry_link`).
            found = _entry_link(entry, prefer=("main document",), fallback=False)
            if found is not None:
                # The entry text, not the generic "Main Document" label: it
                # names the ask and the Justice it went to, which is what a
                # reader of the manifest needs to know the document is.
                application = DocumentRef(KIND_APPLICATION, found[0], entry_date, text.strip())
            appendix = appendix or _appendix_ref(entry, entry_date, filing=application)
        elif application_response is None and is_response_filed_entry(text):
            application_response = _merits_filing_ref(entry, KIND_APPLICATION_RESPONSE, entry_date)
        elif application_reply is None and _is_application_reply_entry(text):
            # The Clerk posts an applicant's reply under a `Reply` link rather
            # than `Main Document`; both are named and nothing else is taken,
            # since the entry's other link is its proof of service. A link that
            # is the application's own PDF is not the reply — the docket has
            # been seen to post one under the reply's label — and one PDF is
            # one row.
            found = _entry_link(entry, prefer=("reply", "main document"), fallback=False)
            if found is not None and (application is None or found[0] != application.url):
                application_reply = DocumentRef(
                    KIND_APPLICATION_REPLY, found[0], entry_date, text.strip()
                )
        elif appeal_reply:
            if not cert_replies:
                _add_distinct(
                    cert_replies,
                    seen_reply_urls,
                    _merits_filing_ref(entry, KIND_CERT_REPLY, entry_date),
                )
        elif _is_bio_entry(text, filed=filed, granted_on=granted_on):
            # On a direct appeal an opposition-worded brief is an answer to
            # the jurisdictional statement too, so the appellant's reply to it
            # is read.
            appeal_answered = appeal_answered or direct_appeal
            found = _entry_link(entry, prefer=("main document",))
            if found is not None and found[0] not in seen_bio_urls:
                seen_bio_urls.add(found[0])
                # Carry the docket entry text (it names the respondent) as the
                # description, not the generic "Main Document" link label — it
                # heads this brief's block in the combined BIO document.
                bios.append(
                    DocumentRef(KIND_BRIEF_IN_OPPOSITION, found[0], entry_date, text.strip())
                )
        elif (
            direct_appeal
            and not disposed
            and not _is_post_grant(filed, granted_on)
            and _is_appeal_answer_entry(text)
        ):
            # The appellee's motion to dismiss or affirm is the appeal's
            # opposition: it joins the combined row on the opposition's own
            # terms, from its `Main Document` link alone, since a motion entry
            # posts its certificates beside the filing.
            appeal_answered = True
            answer = _merits_filing_ref(entry, KIND_BRIEF_IN_OPPOSITION, entry_date)
            if answer is not None and answer.url not in seen_bio_urls:
                seen_bio_urls.add(answer.url)
                bios.append(answer)
        elif (
            not (direct_appeal and cert_replies)
            and not disposed
            and _is_cert_reply_entry(
                text,
                filed=filed,
                granted_on=granted_on,
                # A reply naming its filer alone is read as the answer to the
                # opposition only where it can answer nothing else.
                named_against=payload if bios and not application_seen else None,
            )
        ):
            # One on a direct appeal, whichever reading takes it.
            # Every one, as the opposition arm takes every respondent's brief:
            # a respondent whose response is filed after the first reply can
            # draw a second, and the row that holds both oppositions holds
            # both answers.
            _add_distinct(
                cert_replies,
                seen_reply_urls,
                _merits_filing_ref(entry, KIND_CERT_REPLY, entry_date),
            )
        elif position == sg_position:
            sg_brief = _merits_filing_ref(entry, KIND_SG_INVITED_BRIEF, entry_date)
        elif (
            merits_petitioner is None
            and _is_post_grant(filed, granted_on)
            and is_petitioner_merits_brief(text)
        ):
            merits_petitioner = _merits_filing_ref(entry, KIND_MERITS_BRIEF_PETITIONER, entry_date)
        elif (
            merits_respondent is None
            and _is_post_grant(filed, granted_on)
            and is_respondent_merits_brief_document(text)
        ):
            merits_respondent = _merits_filing_ref(entry, KIND_MERITS_BRIEF_RESPONDENT, entry_date)
        elif (
            reply_petitioner is None
            and _is_post_grant(filed, granted_on)
            and (
                is_petitioner_merits_reply(text)
                # A reply naming its filer alone is read as the answer to the
                # respondent's brief only below that brief, where a paper
                # opening "Reply of" and running straight to its verb has
                # little else to answer.
                or (
                    merits_reply_by_name
                    and merits_answered
                    and _names_petitioner_alone(text, payload)
                )
            )
        ):
            reply_petitioner = _merits_filing_ref(entry, KIND_MERITS_REPLY_PETITIONER, entry_date)
        elif (
            reply_respondent is None
            and _is_post_grant(filed, granted_on)
            and is_respondent_merits_reply(text)
        ):
            reply_respondent = _merits_filing_ref(entry, KIND_MERITS_REPLY_RESPONDENT, entry_date)
        elif (
            amicus_united_states is None
            and _is_post_grant(filed, granted_on)
            and is_united_states_merits_amicus_entry(text)
        ):
            amicus_united_states = _merits_filing_ref(
                entry, KIND_MERITS_AMICUS_UNITED_STATES, entry_date
            )
        elif (
            appointed_amicus is None
            and _is_post_grant(filed, granted_on)
            and is_appointed_amicus_merits_brief(text)
        ):
            appointed_amicus = _merits_filing_ref(
                entry, KIND_MERITS_BRIEF_APPOINTED_AMICUS, entry_date
            )
        # A respondent's brief in support of the petition, which the opposition
        # arm above refuses on its wording. After every other arm's reading,
        # so it takes only an entry none of them does.
        elif (
            not disposed
            and not _is_post_grant(filed, granted_on)
            and is_brief_in_support_entry(text)
        ):
            _add_distinct(
                support_briefs,
                seen_support_urls,
                _merits_filing_ref(entry, KIND_BRIEF_IN_SUPPORT, entry_date),
            )
        # The last two combined cert-stage arms close the chain, so an entry
        # any arm above takes never reaches them and they cannot change what
        # those arms select. Bounded to the pending petition on both readings
        # the cert-stage reply is — before the grant, and before the first
        # disposition entry in docket order.
        elif not disposed and not _is_post_grant(filed, granted_on):
            kind = (
                KIND_SUPPLEMENTAL_BRIEF
                if _is_supplemental_brief_entry(text)
                else KIND_PARTY_LETTER
                if _is_party_letter_entry(text)
                else None
            )
            combined = None if kind is None else _merits_filing_ref(entry, kind, entry_date)
            if combined is not None and combined.url not in seen_combined_urls:
                seen_combined_urls.add(combined.url)
                group = supplemental_briefs if kind == KIND_SUPPLEMENTAL_BRIEF else party_letters
                group.append(combined)
        disposed = disposed or (
            match_disposition_signal(text, direct_appeal_exit=exit_gates[position]) is not None
        )
        merits_answered = merits_answered or (
            _is_post_grant(filed, granted_on)
            and (
                is_respondent_merits_brief_document(text) or is_appointed_amicus_merits_brief(text)
            )
        )
    return [
        ref
        for ref in (
            petition,
            application,
            appendix,
            application_response,
            application_reply,
            *bios,
            *cert_replies,
            sg_brief,
            *support_briefs,
            merits_petitioner,
            merits_respondent,
            reply_petitioner,
            reply_respondent,
            amicus_united_states,
            appointed_amicus,
            *supplemental_briefs,
            *party_letters,
        )
        if ref is not None
    ]


def _appendix_ref(
    entry: Mapping[str, Any], entry_date: str | None, *, filing: DocumentRef | None
) -> DocumentRef | None:
    """The separately linked appendix on a case-opening or application entry, or ``None``.

    The entry's own ``Appendix`` link and no other — a filter, not a preference
    (:func:`_entry_link`), because every other link on these entries is either
    the filing itself, already taken under its own kind, or a compliance paper.
    The description is the entry's text, which says what the appendix is
    appended to.

    ``None`` too where that link is the ``filing`` the entry was just read for:
    an opening entry that posts only its ``Appendix`` link has had it taken as
    the petition by the any-link fallback, and one PDF is one row.
    """
    found = _entry_link(entry, prefer=("appendix",), fallback=False)
    if found is None or (filing is not None and filing.url == found[0]):
        return None
    return DocumentRef(KIND_APPENDIX, found[0], entry_date, str(entry.get("Text") or "").strip())


def _add_distinct(group: list[DocumentRef], seen: set[str], ref: DocumentRef | None) -> None:
    """Append ``ref`` to a combined kind's ``group`` unless absent or already held by link."""
    if ref is not None and ref.url not in seen:
        seen.add(ref.url)
        group.append(ref)


def _merits_filing_ref(
    entry: Mapping[str, Any], kind: str, entry_date: str | None
) -> DocumentRef | None:
    """One party filing from its ``Main Document`` link, or ``None``.

    Each side's merits brief and reply, and the cert-stage reply, a respondent's
    brief in support of the petition, the Solicitor General's invited brief, and
    each supplemental brief and party letter, which post the same companion
    papers.

    No any-link fallback, for the reason the application arm has none: a merits
    filing posts its certificate of word count and its proof of service on the
    same entry, and taking the first link would store a one-page compliance
    letter as the brief. A filing whose main document is not labelled is left
    unfetched rather than replaced by a paper about it.

    The description is the entry's own text, which names the party — "Brief of
    petitioners Department of Labor, et al. filed." — where the link label says
    only "Main Document".
    """
    found = _entry_link(entry, prefer=("main document",), fallback=False)
    if found is None:
        return None
    return DocumentRef(kind, found[0], entry_date, str(entry.get("Text") or "").strip())


# The merits kinds, which are the ones a consolidated member reads off its lead
# docket. All four rather than the briefs alone: the consolidation entry moves
# *every* later filing to the lead, so a member's replies are there too, and a
# member read for its opening briefs and not its last word would read the two
# theories without the answer to either.
MERITS_KINDS: tuple[str, ...] = (
    KIND_MERITS_BRIEF_PETITIONER,
    KIND_MERITS_BRIEF_RESPONDENT,
    KIND_MERITS_REPLY_PETITIONER,
    KIND_MERITS_REPLY_RESPONDENT,
)

# The merits amicus kinds: the United States' brief and a Court-appointed
# amicus's, in selection order.
MERITS_AMICUS_KINDS: tuple[str, ...] = (
    KIND_MERITS_AMICUS_UNITED_STATES,
    KIND_MERITS_BRIEF_APPOINTED_AMICUS,
)

# What a consolidated member borrows off its lead: the merits filings, and the
# merits amicus briefs, which consolidation moves to the lead with them. An
# amicus brief names no party, so the side attribution that cuts the party
# filings to the member's own (:func:`_filed_for_member`) does not reach it; it
# is borrowed as the group's unless the Clerk marks it "(as to No.)" for other
# dockets only (:func:`_without_amicus_marked_for_others`).
LEAD_BORROWED_KINDS: tuple[str, ...] = (*MERITS_KINDS, *MERITS_AMICUS_KINDS)

# The Court's consolidation entry, entered on every docket of the group, the
# lead's own included:
#
#   "Because the Court has consolidated these cases for briefing and oral
#    argument, future filings and activity in the cases will now be reflected on
#    the docket of No. 24-20.  Subsequent filings in these cases must therefore
#    be submitted through the electronic filing system in No. 24-20."
#
# Keyed on the clause that names where the filings go, rather than on
# "consolidated" alone, because that word also rides orders that consolidate
# nothing for filing purposes ("The motion to consolidate is denied.", a
# consolidated oral argument for cases still briefed apart). The number is the
# modern Term form only: the lead is fetched from the same endpoint the member
# was, which serves no other.
_CONSOLIDATION_LEAD_RE = re.compile(
    r"\bfuture\s+filings\s+and\s+activity\s+in\s+the\s+cases\s+will\s+now\s+be"
    r"\s+reflected\s+on\s+the\s+docket\s+of\s+No\.\s*(\d{2}-\d{1,5})\b",
    re.IGNORECASE,
)


def consolidation_lead(payload: Mapping[str, Any]) -> tuple[int, int] | None:
    """The ``(term, serial)`` of the lead docket a consolidated member files on, or ``None``.

    Read off the docket's own consolidation entry (:data:`_CONSOLIDATION_LEAD_RE`)
    rather than the Court's Granted & Noted list
    (:mod:`~fedcourtsai.pipeline.granted_noted`): the entry is on the payload the
    caller already holds, it names the lead explicitly where the list prints the
    group without saying which docket carries it, and it is entered the day the
    Court consolidates rather than once a Term's list is next republished.

    ``None`` on the lead itself — the Court enters the same words there, naming
    its own number — and on a docket whose own ``CaseNumber`` is not served,
    since a member that cannot be told from its lead could otherwise be sent to
    re-read itself. One hop only: the number named is the docket the filings are
    on, so nothing here follows a lead to a further lead.
    """
    own = parse_scotus_docket_number(str(payload.get("CaseNumber") or ""))
    if own is None:
        return None
    for entry in payload.get("ProceedingsandOrder") or []:
        if not isinstance(entry, Mapping):
            continue
        found = _CONSOLIDATION_LEAD_RE.search(str(entry.get("Text") or ""))
        if found is None:
            continue
        lead = parse_scotus_docket_number(found.group(1))
        if lead is None or lead == own:
            return None
        return lead
    return None


LEAD_DOCKET_ERROR = "docket-error"
"""A consolidated member's lead docket failed transport-side after the client's retry."""
LEAD_DOCKET_UNSERVED = "docket-unserved"
"""A consolidated member's lead docket came back 404."""


@dataclass(frozen=True)
class LeadFetch:
    """What :func:`fetch_consolidation_lead` found: the lead's JSON, or why there is none.

    ``payload`` and ``failure`` are both ``None`` on a docket that is not a
    consolidated member, which costs no request at all.
    """

    payload: Mapping[str, Any] | None = None
    failure: str | None = None


def fetch_consolidation_lead(
    client: SupremeCourtClient, case_id: str, payload: Mapping[str, Any]
) -> LeadFetch:
    """The lead docket's JSON where ``payload`` is a consolidated member.

    One paced GET through the same client and the same endpoint as the member's
    own docket, and only where :func:`consolidation_lead` names a lead and the
    member's own grant can be dated — an unconsolidated docket, and a member
    that could borrow nothing, cost no request. Fetched fresh rather than read from the
    corpus for the reason the back-fill fetches the member fresh: the question is
    which links the Court serves now.

    A lead the fetch did not return is warned into the run log and carries its
    reason (:data:`LEAD_DOCKET_ERROR`, :data:`LEAD_DOCKET_UNSERVED`), so the
    back-fill can count it as the docket loss it is rather than as a selector
    that read nothing. Its payload is ``None`` either way: the member's own
    documents are still selected and stored, and the merits kinds it would have
    borrowed are not there this pass.
    """
    lead = consolidation_lead(payload)
    if lead is None or cert_grant_date(payload) is None:
        # A member whose grant cannot be dated borrows nothing
        # (:func:`_lead_merits_refs`), so the GET would buy nothing.
        return LeadFetch()
    term, serial = lead
    try:
        served = client.get_docket(term, serial, form="cert")
    except httpx.HTTPError as exc:
        logger.warning(
            "documents: lead docket %02d-%d for consolidated %s not fetched: %s",
            term,
            serial,
            case_id,
            one_log_line(str(exc)),
        )
        return LeadFetch(failure=LEAD_DOCKET_ERROR)
    if served is None:
        logger.warning(
            "documents: lead docket %02d-%d for consolidated %s is not served",
            term,
            serial,
            case_id,
        )
        return LeadFetch(failure=LEAD_DOCKET_UNSERVED)
    return LeadFetch(payload=served)


# A lead-docket entry the Clerk marks as filed in one docket of the group:
# "Brief of petitioners TikTok Inc. and ByteDance Ltd. filed (as to 24-656).",
# "Brief of respondent Northern Arapaho Tribe (as to 23-253) filed." The
# parenthesis may name more than one number.
_AS_TO_RE = re.compile(r"\(\s*as\s+to\s+([^)]*)\)", re.IGNORECASE)
_DOCKET_NUMBER_RE = re.compile(r"\b\d{2}-\d{1,5}\b")
# The filer clause of a merits entry: what follows the opening ("Brief of",
# "Brief for the", "Reply Brief of", "Sur-reply of", a leading "Redacted") up to
# the verb or the first parenthesis. The side word inside it is dropped with the
# stopwords below.
_FILER_OPENING_RE = re.compile(
    r"^\s*(?:redacted\s+)?(?:(?:sur[-\s]?)?reply\s+)?(?:brief\s+)?(?:of|for)\s+", re.IGNORECASE
)
_FILER_END_RE = re.compile(r"\bfiled\b|\bsubmitted\b|\(", re.IGNORECASE)
# Words that say nothing about *which* party filed: the side words, the
# Clerk's tails, articles and entity suffixes. Everything else is a name token.
_FILER_STOPWORDS = frozenset(
    {
        "a", "al", "an", "and", "co", "corp", "corporation", "et", "inc", "llc",
        "ltd", "limited", "of", "the", "petitioner", "petitioners", "respondent",
        "respondents", "in", "support",
    }
)  # fmt: skip


# Name tokens shared by too many parties to place a filing on their own: a
# subset match resting on these alone is not one (an exact match still is, so
# "the United States" reads as "United States").
_GENERIC_NAME_TOKENS = frozenset(
    {"federal", "state", "states", "united", "government", "city", "county", "commonwealth"}
)


def _name_tokens(text: str) -> frozenset[str]:
    """The casefolded name tokens of a party name or a filer clause.

    Periods are removed before splitting, so "L.L.C." and "LLC", "Merrick B." and
    "Merrick B" read alike, and every other non-alphanumeric run splits.
    """
    words = re.split(r"[^0-9a-z]+", text.casefold().replace(".", ""))
    return frozenset(word for word in words if word and word not in _FILER_STOPWORDS)


def _filer_tokens(text: str) -> frozenset[str]:
    """The name tokens of the filer a merits entry names, empty where it names none."""
    rest = _FILER_OPENING_RE.sub("", text, count=1)
    end = _FILER_END_RE.search(rest)
    return _name_tokens(rest[: end.start()] if end else rest)


def _filed_for_member(
    text: str, *, side: str, member: Mapping[str, Any], member_number: tuple[int, int]
) -> bool:
    """Whether a lead-docket merits entry is the member's own side's filing.

    A lead docket carries the filings of **every** docket in the group, so the
    first petitioner's brief on it is often another member's petitioner — or,
    where the group is cross-positioned, a party that is the member's
    *respondent* — and a first-match selection would store it as the member's
    own side. Two readings decide, the Clerk's own first:

    - **An "(as to No.)" mark** belongs to the member when it names the
      member's own number and no other; a mark naming several dockets is a
      joint filing whose filer is read as below too, and a mark naming only
      other dockets is never the member's.
    - **Otherwise the filer named**: the entry's filer clause must name a party
      on the member's own ``side`` list (``Petitioner`` for a petitioner-side
      kind, ``Respondent`` for a respondent-side one) — the two names' tokens
      equal, or one a subset of the other sharing a distinguishing word (not
      only "Federal", "State", "United" and the like), so
      "the United States" reads as "United States" and "Merrick B. Garland,
      Attorney General" as "Garland, Merrick". An entry naming no filer at all
      ("Brief for the petitioner filed.") cannot be placed on a lead and is not
      the member's.

    Failing both, the entry is not borrowed: a brief stored under the wrong
    side's label is read by a cell as the member's own argument, which is worse
    than the absent row the coverage report can see.
    """
    marked = _AS_TO_RE.search(text)
    if marked is not None:
        named = {parse_scotus_docket_number(n) for n in _DOCKET_NUMBER_RE.findall(marked.group(1))}
        if member_number not in named:
            return False
        if len(named) == 1:
            return True
        # A joint filing marked for several dockets: its co-filers may be
        # parties on another docket alone, so the filer is read as well.
    filer = _filer_tokens(text)
    if not filer:
        return False
    for block in _served_blocks(member, side):
        party = _name_tokens(str(block.get("PartyName") or ""))
        if not party:
            continue
        if filer == party:
            return True
        # A subset match must rest on a distinguishing word: "Federal
        # Petitioners" leaves {federal}, which every "Federal …" party contains.
        nested = filer.issubset(party) or party.issubset(filer)
        if nested and (filer & party) - _GENERIC_NAME_TOKENS:
            return True
    return False


# Which side's party list a merits-entry predicate reads the filer against.
_MERITS_ENTRY_SIDES: tuple[tuple[Callable[[str], bool], str], ...] = (
    (is_petitioner_merits_brief, "Petitioner"),
    (is_petitioner_merits_reply, "Petitioner"),
    (is_respondent_merits_brief_document, "Respondent"),
    (is_respondent_merits_reply, "Respondent"),
)


def _lead_for_member(lead: Mapping[str, Any], member: Mapping[str, Any]) -> dict[str, Any] | None:
    """The lead docket with the merits entries that are not the member's own removed.

    Every other entry is kept — the grant entry above all, which dates the
    lead's merits stage. ``None`` where the member serves no number of its own.
    """
    member_number = parse_scotus_docket_number(str(member.get("CaseNumber") or ""))
    if member_number is None:
        return None
    return _merits_entries_kept(
        lead,
        lambda text, sides: any(
            _filed_for_member(text, side=side, member=member, member_number=member_number)
            for side in sides
        ),
    )


def member_respondent_brief_date(lead: Mapping[str, Any], member: Mapping[str, Any]) -> date | None:
    """When a consolidated member's own respondent filed its merits brief on the lead.

    :func:`~fedcourtsai.pipeline.merits_signals.respondent_brief_date` over the
    lead's entries cut to the member's own filings (:func:`_lead_for_member`),
    bounded by the later of the member's grant and the lead's, as the document
    borrow is: the same parse that dates an unconsolidated case's briefed
    moment, read where consolidation moved the filing, and a Court-appointed
    amicus's brief with it unless the Clerk marks it for other dockets. ``None`` where the member
    serves no number, either grant cannot be dated, or no attributed brief is on
    the lead yet. Unlike the document borrow, a self-represented party on the
    lead does not refuse it: that guard keeps a filer's contact details out of
    staged text, and a date carries none.
    """
    own_filings = _lead_for_member(lead, member)
    member_granted_on = cert_grant_date(member)
    lead_granted_on = cert_grant_date(lead)
    member_number = parse_scotus_docket_number(str(member.get("CaseNumber") or ""))
    if (
        own_filings is None
        or member_granted_on is None
        or lead_granted_on is None
        or member_number is None
    ):
        return None
    # A Court-appointed amicus names no party, so the side filter above keeps it
    # for every member. One the Clerk marks "(as to No.)" for other dockets
    # defends their judgment, not this member's, and is dropped; an unmarked one
    # is read as the group's.
    own_filings = {
        **own_filings,
        "ProceedingsandOrder": [
            entry
            for entry in own_filings.get("ProceedingsandOrder") or []
            if not (
                isinstance(entry, Mapping)
                and is_appointed_amicus_merits_brief(text := str(entry.get("Text") or ""))
                and _marked_for_others(text, member_number)
            )
        ],
    }
    return respondent_brief_date(own_filings, granted_on=max(member_granted_on, lead_granted_on))


def _merits_entries_kept(
    docket: Mapping[str, Any], keep: Callable[[str, set[str]], bool]
) -> dict[str, Any]:
    """``docket`` with every merits-shaped entry ``keep`` refuses removed.

    ``keep`` is handed the entry text and the sides the merits predicates read
    it as (:data:`_MERITS_ENTRY_SIDES`); an entry no merits predicate reads is
    kept untouched, so the grant entry and every cert-stage filing survive.
    """
    kept: list[Any] = []
    for entry in docket.get("ProceedingsandOrder") or []:
        if isinstance(entry, Mapping):
            text = str(entry.get("Text") or "")
            sides = {side for predicate, side in _MERITS_ENTRY_SIDES if predicate(text)}
            if sides and not keep(text, sides):
                continue
        kept.append(entry)
    return {**docket, "ProceedingsandOrder": kept}


def _is_consolidation_lead(payload: Mapping[str, Any]) -> bool:
    """Whether this docket is the **lead** of a consolidated group.

    The Court enters the same consolidation entry on every docket of the group
    (:data:`_CONSOLIDATION_LEAD_RE`), the lead's own included, naming the lead's
    number; a docket whose entry names itself is the lead. A docket that serves
    no number of its own is not read as one.
    """
    own = parse_scotus_docket_number(str(payload.get("CaseNumber") or ""))
    if own is None:
        return False
    for entry in payload.get("ProceedingsandOrder") or []:
        if not isinstance(entry, Mapping):
            continue
        found = _CONSOLIDATION_LEAD_RE.search(str(entry.get("Text") or ""))
        if found is not None:
            return parse_scotus_docket_number(found.group(1)) == own
    return False


def _select_lead_own(payload: Mapping[str, Any]) -> list[DocumentRef]:
    """:func:`_select_own` on a consolidation lead, preferring the lead's own merits filings.

    A lead docket carries every member's merits filings, so a first-match
    selection over it can store a member's brief as the lead's own — and, where
    the group is cross-positioned, as the wrong side's. The member's attribution
    (:func:`_filed_for_member`) is applied in reverse, with the lead as its own
    member, in two tiers per merits kind:

    - **Attributed to the lead** — an "(as to No.)" mark naming the lead, or a
      filer clause naming a party on the lead's own side list — is taken first.
    - Failing that, any entry **not marked for other dockets only**: an
      unmarked filing that names no placeable filer ("Brief for the petitioner
      filed.") is most often the lead's own, and the lead has nowhere else to
      read its briefs from. An entry the Clerk marked for a member alone is
      never the lead's.

    Every non-merits kind is the plain selection's: the cert-stage filings on a
    lead are its own, entered before the consolidation. The two merits amicus
    kinds (:data:`MERITS_AMICUS_KINDS`) are the plain selection's too, over the
    lead's entries less the ones the Clerk marked for other dockets only
    (:func:`_without_amicus_marked_for_others`).
    """
    plain = _select_own(payload)
    number = parse_scotus_docket_number(str(payload.get("CaseNumber") or ""))
    if number is None:
        return plain
    attributed = _select_own(
        _merits_entries_kept(
            payload,
            lambda text, sides: any(
                _filed_for_member(text, side=side, member=payload, member_number=number)
                for side in sides
            ),
        )
    )
    unmarked_or_own = _select_own(
        _merits_entries_kept(payload, lambda text, _sides: not _marked_for_others(text, number))
    )
    merits: dict[str, DocumentRef] = {}
    for ref in (*unmarked_or_own, *attributed):
        if ref.kind in MERITS_KINDS:
            merits[ref.kind] = ref  # the attributed tier, read second, wins
    return [
        *(ref for ref in plain if ref.kind not in LEAD_BORROWED_KINDS),
        *(merits[kind] for kind in MERITS_KINDS if kind in merits),
        *_amicus_refs(payload, number),
    ]


def _without_amicus_marked_for_others(
    docket: Mapping[str, Any], number: tuple[int, int]
) -> dict[str, Any]:
    """``docket`` without the merits amicus entries marked for other dockets only.

    The amicus counterpart of the side attribution: a brief the Clerk marks
    "(as to No.)" for other members of the group argues their case, not this
    docket's, and an unmarked one is read as the group's. Every other entry is
    kept untouched.
    """
    return {
        **docket,
        "ProceedingsandOrder": [
            entry
            for entry in docket.get("ProceedingsandOrder") or []
            if not (
                isinstance(entry, Mapping)
                and (
                    is_united_states_merits_amicus_entry(text := str(entry.get("Text") or ""))
                    or is_appointed_amicus_merits_brief(text)
                )
                and _marked_for_others(text, number)
            )
        ],
    }


def _amicus_refs(docket: Mapping[str, Any], number: tuple[int, int]) -> list[DocumentRef]:
    """The merits amicus briefs a group docket reads as ``number``'s, if any.

    The selection over the docket less the amicus entries marked for other
    dockets only, kept to the merits amicus kinds, so the cut cannot move any
    other kind's selection — the invited brief's position among them.
    """
    return [
        ref
        for ref in _select_own(_without_amicus_marked_for_others(docket, number))
        if ref.kind in MERITS_AMICUS_KINDS
    ]


def _marked_for_others(text: str, number: tuple[int, int]) -> bool:
    """Whether an entry carries an "(as to No.)" mark that does not name ``number``."""
    marked = _AS_TO_RE.search(text)
    if marked is None:
        return False
    named = {parse_scotus_docket_number(n) for n in _DOCKET_NUMBER_RE.findall(marked.group(1))}
    return number not in named


def _lead_merits_refs(lead: Mapping[str, Any], *, member: Mapping[str, Any]) -> list[DocumentRef]:
    """The merits filings a consolidated member reads off its lead docket.

    The lead's own selection (:func:`_select_own`) over the lead's entries **cut
    to the member's own filings** (:func:`_filed_for_member`, and for the merits
    amicus kinds :func:`_without_amicus_marked_for_others`), and then to
    :data:`LEAD_BORROWED_KINDS`: the same anchors, the lead's own post-grant bound, the
    ``Main Document`` link alone. Each ref keeps the lead's link and the lead's
    entry date, so the stored row records the URL it actually came from, and a
    moment cut places it by the day it reached the record.

    Two further conditions, each the conservative side of a question the
    member's own docket cannot answer:

    - **After the member's own grant.** A member granted after its lead was
      briefed would otherwise borrow a brief filed before the member had a
      merits stage, and its grant-moment cell — cut at the day after the grant —
      would read merits advocacy that moment does not declare. A member whose
      grant this reader cannot date borrows nothing, the same refusal the
      merits arms make on its own docket (:func:`_is_post_grant`).
    - **No self-represented party on the lead.** The contact scrub that runs
      over staged documents is keyed on the *member's* counsel blocks, since
      provisioning reads one case's snapshot; a lead whose party side names
      nobody but the filer, or whose petitioner block the Court withholds
      (:func:`unrepresented_sides`), could carry that
      filer's own address and telephone in a brief the member's scrub would
      not key on. Such a lead lends nothing, and the run log says so. The
      ``Other`` list does not trigger it: the only amicus briefs selected are
      the United States' and a Court-appointed amicus's, each filed by counsel.
    """
    if any(side in COUNSEL_SIDES for side in unrepresented_sides(lead)):
        logger.warning(
            "documents: lead docket %s names a self-represented party; "
            "its merits filings are not borrowed",
            one_log_line(str(lead.get("CaseNumber") or "").strip()),
        )
        return []
    own_filings = _lead_for_member(lead, member)
    member_number = parse_scotus_docket_number(str(member.get("CaseNumber") or ""))
    if own_filings is None or member_number is None:
        return []
    member_granted_on = cert_grant_date(member)
    return [
        ref
        for ref in (
            *(ref for ref in _select_own(own_filings) if ref.kind in MERITS_KINDS),
            *_amicus_refs(own_filings, member_number),
        )
        if _is_post_grant(_parse_entry_date(ref.entry_date), member_granted_on)
    ]


def primary_entry_matched(payload: Mapping[str, Any], *, kind: str) -> bool:
    """Whether the docket carries the entry that opens it, link or no link.

    :func:`select_documents` answers *what is fetchable*, which collapses two
    very different dockets onto the same empty list: one whose opening filing is
    on the docket with no PDF posted behind it — a Rule 34.6 paper filing, where
    the Court served nothing and no repair reaches it — and one carrying no such
    entry at all, which on a modern docket means the selector has no arm for the
    filing type. Only the second is a defect. This is the same entry test the
    selector's two primary arms apply, with the link requirement dropped, so a
    caller can tell them apart; it reads nothing about the opposition briefs,
    which open no case.

    ``kind`` is the docket form's primary document (:data:`KIND_PETITION` or
    :data:`KIND_APPLICATION`); any other kind matches nothing, since no other
    kind opens a docket.
    """
    term = _application_term(payload)
    for entry in payload.get("ProceedingsandOrder") or []:
        if not isinstance(entry, Mapping):
            continue
        text = str(entry.get("Text") or "")
        if kind == KIND_PETITION and _CASE_OPENING_ENTRY_RE.search(text):
            return True
        if kind == KIND_APPLICATION and _is_application_entry(text, term):
            return True
    return False


# Which text predicate reads each merits kind, for the floor test below. The
# selector's own arms, keyed by the kind they store, so a docket is measured
# against exactly what would have selected it.
_MERITS_ENTRY_PREDICATES: dict[str, Callable[[str], bool]] = {
    KIND_MERITS_BRIEF_PETITIONER: is_petitioner_merits_brief,
    KIND_MERITS_BRIEF_RESPONDENT: is_respondent_merits_brief_document,
    KIND_MERITS_REPLY_PETITIONER: is_petitioner_merits_reply,
    KIND_MERITS_REPLY_RESPONDENT: is_respondent_merits_reply,
}


def merits_entry_matched(
    payload: Mapping[str, Any], *, kind: str, lead: Mapping[str, Any] | None = None
) -> bool:
    """Whether the docket carries this side's merits filing, link or no link.

    :func:`primary_entry_matched`'s counterpart for the merits kinds, and it
    exists for the same caller and the same reason: a gap-scanning pass has to
    tell a docket the Court posted no PDF on from a docket whose filing the
    selector has no arm for, and selection alone collapses the two.

    **Text only** — the post-grant bound the selector applies is deliberately
    *not* re-applied here, and that is the safe direction rather than a
    shortcut. A docket whose grant this reader cannot date selects no merits
    filing however the entries are worded, and answering ``True`` on the entry
    text alone files that case under "the entry is there, nothing fetchable came
    back" rather than under the selector-blindness alarm, which is what it is.
    A wording the anchors genuinely miss still falls through to that alarm,
    because no entry matches the text either.

    ``lead`` is a consolidated member's lead docket (:func:`consolidation_lead`),
    read on the same text-only terms: the member's filings are entered there, so
    a member whose briefs are on its lead has the entry, and reads ``True``
    rather than raising the alarm for a filing shape that is not missing. The
    lead is read whole here, not cut to the member's own filings
    (:func:`_filed_for_member`): an entry another docket of the group filed is
    still the filing shape the selector reads, so a member that borrows nothing
    from it is a floor, not a blind spot.

    ``kind`` is one of the four merits kinds; any other matches nothing.
    """
    predicate = _MERITS_ENTRY_PREDICATES.get(kind)
    if predicate is None:
        return False
    for docket in (payload,) if lead is None else (payload, lead):
        for entry in docket.get("ProceedingsandOrder") or []:
            if not isinstance(entry, Mapping):
                continue
            if predicate(str(entry.get("Text") or "")):
                return True
    return False


def _read_pages(
    reader: PdfReader,
    *,
    ocr_page: OcrPage | None,
    stop_at: int | None,
    page_tolerant: bool = False,
) -> tuple[list[str], bool, bool]:
    """Each page's text in order, whether reading stopped early, and whether OCR contributed.

    ``stop_at`` stops reading once the running total reaches it — the plain
    extractor's economy, since nothing past its cap is kept. ``page_tolerant``
    makes a page that fails to extract cost that page alone (read as blank)
    rather than the whole document: the appendix-aware cut reads far past the
    cap, and a defect on a late page the head cut never reached must not now
    empty the row.
    """
    parts: list[str] = []
    total = 0
    ocr_derived = False
    for index, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except (PyPdfError, ValueError, TypeError, KeyError, AttributeError):
            if not page_tolerant:
                raise
            text = ""
        layer_chars = len(text.strip())
        if ocr_page is not None and layer_chars < THIN_PAGE_CHARS:
            try:
                recovered = ocr_page(index)
            except Exception:  # broad by design: see below
                # A renderer or OCR failure costs its own page and nothing
                # else. Outside this guard the same raise would exit through
                # the caller's whole-document handler, discarding every digital
                # page that did extract and storing `pages=0` — which the
                # recovery population reads as "a PDF that would not open",
                # ejecting the row from the class permanently.
                recovered = ""
            # A blank page takes any reading. A thin one keeps its text layer
            # unless the image reads at least `THIN_PAGE_GAIN` times as long: a
            # divider or a signature page reads off its image as the same few
            # words, and the layer is the cleaner copy of them.
            if recovered.strip() and len(recovered.strip()) >= THIN_PAGE_GAIN * layer_chars:
                text = recovered
                ocr_derived = True
        parts.append(text)
        total += len(text)
        if stop_at is not None and total >= stop_at:
            return parts, True, ocr_derived
    return parts, False, ocr_derived


def extract_pdf_text(
    data: bytes, *, char_cap: int, ocr_page: OcrPage | None = None, note_unread: bool = False
) -> ExtractedText:
    """Extract a PDF's text with pypdf, capped at ``char_cap`` characters.

    SCOTUS filings are born-digital under the 2017 e-filing mandate, so plain
    text extraction is reliable; a scanned paper filing (some IFP petitions)
    yields little or nothing — recorded as empty text, never a crash. The cap
    bounds corpus growth (petitions run 30-300 pages); truncation is flagged so
    provisioning can say so to the reading agent.

    With an ``ocr_page`` supplied — the recovery pass's lane, never a fetching
    one — a page whose own extraction is blank or thin (under
    :data:`THIN_PAGE_CHARS`) is read off its image as well. A blank page takes
    whatever the image reads. A thin page keeps its text layer unless the image
    reads at least :data:`THIN_PAGE_GAIN` times as long, which is the page whose
    layer holds a letterhead or a page stamp over a scanned body. Running it per
    page is what keeps a mostly-digital filing with a few scanned exhibit pages
    honest, since a page that *did* extract in full is never overwritten by a
    lossier reading of it. The cap
    and the truncation flag bound the result identically either way, so a
    recovered document is bounded like a plain-cut fetched one, and
    ``ocr_derived`` is set only where OCR actually contributed text. A raising
    ``ocr_page`` costs its own page and no more.

    With ``note_unread`` — the filing readers' setting, and never the one a
    parser of the Court's own orders and opinions takes — each run of pages the
    text layer does not carry is marked where it starts
    (:func:`note_unread_pages`), after any OCR reading, so a page the image
    did yield is not in a run. Off, the text is the pages joined and nothing
    else.

    A plain head cut: the text runs to the cap and stops. The filings that carry
    an appendix are read through :func:`extract_filing_text` instead, which cuts
    the appendix rather than the filing.
    """
    try:
        reader = PdfReader(io.BytesIO(data))
        parts, truncated, ocr_derived = _read_pages(reader, ocr_page=ocr_page, stop_at=char_cap)
        if note_unread:
            parts = note_unread_pages(parts)
        joined = "\n".join(parts)
        if len(joined) > char_cap:
            joined = joined[:char_cap]
            truncated = True
        return ExtractedText(
            text=joined,
            pages=len(reader.pages),
            truncated=truncated,
            ocr_derived=ocr_derived,
        )
    except (PyPdfError, ValueError, TypeError):
        return ExtractedText(text="", pages=0, truncated=False)


# A transcript's page furniture, one stripped line at a time: the margin line
# numbers and the page number (bare integers), the reporter's running footer and
# the review header every page repeats, and the dashed rules of the cover. Kept
# out because they are a third of the extracted text and none of the argument.
_TRANSCRIPT_FURNITURE_RE = re.compile(
    r"\d{1,3}|heritage reporting corporation|official - subject to final review|(?:- )+-",
    re.IGNORECASE,
)
# The reporter's closing line. Everything after the last one is the word index,
# which lists every word with its page and line references and reads as noise.
_TRANSCRIPT_CLOSE_RE = re.compile(
    r"\(\s*whereupon,[^)]*?\bwas\s+submitted\.?\s*\)", re.IGNORECASE | re.DOTALL
)


def clean_transcript_text(text: str) -> str:
    """An argument transcript's extracted text without its furniture or word index.

    Cut after the reporter's last closing line, where the argument ends, then
    each line has its whitespace collapsed and a line that is page furniture
    (:data:`_TRANSCRIPT_FURNITURE_RE`) or blank is dropped. A transcript without
    the closing line keeps its index rather than losing argument to a guess.
    """
    closes = list(_TRANSCRIPT_CLOSE_RE.finditer(text))
    if closes:
        text = text[: closes[-1].end()]
    kept: list[str] = []
    for line in text.splitlines():
        stripped = " ".join(line.split())
        if stripped and not _TRANSCRIPT_FURNITURE_RE.fullmatch(stripped):
            kept.append(stripped)
    return "\n".join(kept)


#: How many document caps an argument transcript's stored text may run to. The
#: transcript is the one stored document with no part a cut can spare: the
#: rebuttal closes it, so a head cut at the document cap drops the rebuttal
#: from exactly the long arguments, the consolidated and divided ones. It is
#: one row a case and bounded by the argument's length. Cleaned, a transcript
#: runs to about 820 characters a page, so twice the cap is some 360 pages.
TRANSCRIPT_CAP_MULTIPLE = 2


def text_cap_for_kind(kind: str, char_cap: int) -> int:
    """The most characters a stored row of ``kind`` keeps under the document cap ``char_cap``.

    The document cap itself for every kind but the argument transcript, which
    keeps :data:`TRANSCRIPT_CAP_MULTIPLE` times it.
    """
    return char_cap * TRANSCRIPT_CAP_MULTIPLE if kind == KIND_ARGUMENT_TRANSCRIPT else char_cap


def extract_transcript_text(data: bytes, *, char_cap: int) -> ExtractedText:
    """Extract an argument transcript's text, cleaned, under the transcript's own cap.

    ``char_cap`` is the document cap. The whole transcript is read (up to
    :data:`_READ_CEILING_CAPS` times it) before :func:`clean_transcript_text`,
    because the furniture it removes is what would otherwise spend the cap: an
    hour's argument fits once its line numbers and index are gone. The cleaned
    text is kept up to the transcript's cap (:func:`text_cap_for_kind`), some
    360 pages, so a long argument keeps its rebuttal; what is still over that
    is head-cut and flagged, as any other plain-cut document is.
    """
    raw = extract_pdf_text(data, char_cap=char_cap * _READ_CEILING_CAPS)
    text = clean_transcript_text(raw.text)
    truncated = raw.truncated
    cap = text_cap_for_kind(KIND_ARGUMENT_TRANSCRIPT, char_cap)
    if len(text) > cap:
        text = text[:cap]
        truncated = True
    return ExtractedText(
        text=text, pages=raw.pages, truncated=truncated, ocr_derived=raw.ocr_derived
    )


# --- Appendix-aware cut -----------------------------------------------------
#
# The filings that carry the opinions and orders below — the case-opening filing
# and the application, whose appendix is often bound into the same PDF, and the
# separately linked appendix itself — are cut by a different rule from the plain
# head cut, because what a head cut loses there is the wrong half. On a petition
# with a bound appendix the cap almost always lands inside the appendix, and a
# head cut keeps the appendix's front while dropping its back: every item after
# the first long opinion, and with them the short lower-court orders an
# application so often turns on. The rule, per document:
#
# 1. **Under the cap, nothing changes**: the text is every page joined, exactly
#    the plain extractor's output.
# 2. **The filing's own body is never cut for its appendix.** The body — every
#    page before the appendix starts (:func:`_appendix_start`) — is kept whole,
#    and only the appendix pays for the overflow. A body that alone fills the
#    cap is head-cut, the appendix going with the rest.
# 3. **The appendix is cut item by item** (:func:`_appendix_items`, read off the
#    appendix's own index, its "Appendix A/B/…" headings, or its running
#    headers), and the budget the body leaves is spent in passes
#    (:func:`_item_budgets`): every item's opening first, so nothing the
#    appendix carries is lost outright; then the **court decisions** — opinions,
#    orders, judgments — before record material, in appendix order. On a
#    petition that order is the one Rule 14.1(i) sets, the judgment under review
#    first, so the opinion a cert cell most needs is completed first. On an
#    **application** the decisions are completed shortest first instead, each
#    whole while it fits: an application's appendix reproduces the orders
#    below, the one under review is as often the last and shortest as the
#    first, and a two-page stay order must not be lost behind the sixty-page
#    opinion printed before it. An appendix with one item, or none read,
#    degrades to the head cut.
# 4. **Every cut is stated in the text**, on its own line, as a pipeline note
#    naming how much was omitted and from which PDF pages — so a reader meets
#    the gap where it is, not only as a `truncated` flag in the manifest.
#
# The cap stays one per row (`document_text_cap`): a separately linked appendix
# is its own row under its own cap, exactly as each merits filing is, while a
# bound appendix shares its petition's row and so only ever gets what the body
# leaves.

#: The kinds :func:`extract_filing_text` reads with the appendix-aware cut.
APPENDIX_BEARING_KINDS: frozenset[str] = frozenset({KIND_PETITION, KIND_APPLICATION, KIND_APPENDIX})

# The appendix of a petition or an application is never read as starting on its
# first three pages: the cover, the questions presented and the front matter sit
# there.
_APPENDIX_MIN_BODY_PAGES = 3
# How many non-blank lines at the top of a page are read for a heading.
_TOP_LINES = 4
# A heading is a short line; anything longer is prose that happens to open so.
_HEADING_MAX_CHARS = 100
# How many pages at the front of an appendix are read for its own index.
_INDEX_PAGES = 5
# A contents entry is one printed line; a longer one is never matched, which
# also bounds the leader pattern's backtracking on a page of dots.
_INDEX_LINE_MAX_CHARS = 300
# The appendix's opening page, read off one of its top lines: the bare
# "APPENDIX" divider, the appendix's own contents page, or the first folio
# ("1a", "App. 1", "App-1", "A1").
_APPENDIX_START_LINE_RE = re.compile(
    r"appendix|appendices|table\s+of\s+appendices|index\s+to\s+(?:the\s+)?appendix"
    r"|appendix\s+(?:table\s+of\s+)?contents|1\s*a|a\s*-?\s*1|app(?:endix)?\s*[.-]?\s*1",
    re.IGNORECASE,
)
# An item's own heading inside the appendix: "Appendix A", "APPENDIX B — Order
# of the …". A comma or a period after the letter is prose citing the appendix
# ("Appendix B, at 30a, the statute …"), not a heading. The letter is
# captured, because a printer that runs the heading on every page of an item
# starts a new item only where the letter changes.
_APPENDIX_ITEM_LINE_RE = re.compile(
    r"appendix\s+([a-z]{1,2})(?:\s*[-\u2013\u2014:]\s*.*)?", re.IGNORECASE
)
# An appendix folio as printed, in the shapes the Court's printers use: "1a",
# "App. 1", "App-1", "Pet. App. 12a", "A31". Always carries a letter — a bare
# number is a body page number, or a pleading paper's line number, and would
# match anything.
_FOLIO_TOKEN = (
    r"(?:pet\.?\s*)?(?:app(?:endix)?\.?\s*[-.]?\s*)?[a-z]{0,2}\s*-?\s*\d{1,4}\s*[a-z]{0,2}"
)
_FOLIO_TOKEN_RE = re.compile(_FOLIO_TOKEN, re.IGNORECASE)
# An index entry's last line: the title's tail, a leader of dots or ellipses,
# and the folio the item starts on.
# The leader is possessive, and a line is matched only once its tail reads as a
# folio (:func:`_index_entry`): filings are third-party text, and a page of
# leaders that end in nothing must cost a linear scan, not a backtracking one.
_INDEX_ENTRY_RE = re.compile(
    rf"(?P<title>.*?)(?:[.\u2026]\s*){{3,}}+\s*(?P<folio>{_FOLIO_TOKEN})\s*$", re.IGNORECASE
)
_INDEX_TAIL_RE = re.compile(r"[.\u2026]\s*[a-z.\s-]{0,12}\d{1,4}\s*[a-z]{0,2}\s*$", re.IGNORECASE)
# A line that is only a page number — an appendix folio, or an arabic or roman
# one — and so says nothing about which item the page belongs to.
_FOLIO_LINE_RE = re.compile(rf"{_FOLIO_TOKEN}|\d{{1,4}}|[ivxlc]{{1,7}}", re.IGNORECASE)
# A front-matter page number as printed: a lower-case roman numeral up to
# ninety-nine, on a line of its own. A filing numbers its tables in roman
# numerals and its appendix in lettered folios ("1a"), so a page that prints
# one and no lettered folio is the brief's own front matter, or an index page
# inside the appendix, and never the appendix's first page of text. Only the
# appendix start reads it; the item readings inside the appendix do not.
_FRONT_MATTER_FOLIO_RE = re.compile(r"(?=[ivxl])(?:x[cl]|l?x{0,3})(?:i[xv]|v?i{0,3})")
# How many of a page's first non-blank lines are read for that number; its last
# one is read too, for a printer that sets the number at the foot.
_FOLIO_TOP_LINES = 2
# A court decision, read off an item's title: an opinion, an order, a judgment
# and their kin, or a court's own caption — and not a party's paper that names
# one ("Motion to vacate the order", "First Amended Complaint, United States
# District Court …"). Whichever word comes first decides, so "Order on motion
# for preliminary injunction" is the court's and "Motion for an order" is not.
_DECISION_WORD_RE = re.compile(
    r"\b(?:opinion|order|judgment|memorandum|decision|ruling|mandate|findings"
    r"|per\s+curiam|court\s+of\s+appeals|district\s+court|supreme\s+court)\b",
    re.IGNORECASE,
)
_PAPER_WORD_RE = re.compile(
    r"\b(?:complaint|motion|brief|answer|petition|notice|transcript|declaration"
    r"|affidavit|exhibit|excerpts?|letter|stipulation)\b",
    re.IGNORECASE,
)
# Running-header items are read only where the appendix sets running headers at
# all: at least this share of its consecutive pages must share a header, or the
# "header" is just each page's first line of prose and every page would read as
# a new item.
_HEADER_CONSISTENCY = 0.5
# What every item keeps before any is completed: about a printed page.
_ITEM_OPENING = 2_000
# Room left for one cut note, so the notes never push a row over its cap.
# (A cap below this is not a cap a cut can honour; the configured floor is 1,000.)
_CUT_NOTE_RESERVE = 240
# How far past the cap the full-document read goes before it stops.
_READ_CEILING_CAPS = 10


@dataclass(frozen=True)
class _AppendixItem:
    """One item of an appendix: its ``[start, end)`` page range and how it is titled."""

    start: int
    end: int
    title: str

    @property
    def is_decision(self) -> bool:
        """Whether the title reads as a court's decision rather than a party's paper."""
        decision = _DECISION_WORD_RE.search(self.title)
        if decision is None:
            return False
        paper = _PAPER_WORD_RE.search(self.title)
        return paper is None or decision.start() < paper.start()


def _top_lines(page: str, count: int = _TOP_LINES) -> list[str]:
    """The first ``count`` non-blank lines of a page, whitespace collapsed.

    The extractor's unread-run note is not one of the page's lines.
    """
    lines: list[str] = []
    for raw in page.splitlines():
        line = " ".join(raw.split())
        if line and _UNREAD_NOTE_RE.fullmatch(line) is None:
            lines.append(line)
            if len(lines) == count:
                break
    return lines


def _is_heading(line: str) -> bool:
    """Whether a top line is short and carries no contents-page leader."""
    return len(line) <= _HEADING_MAX_CHARS and not _QP_TOC_RE.search(line)


def _index_entry(line: str) -> re.Match[str] | None:
    """``line`` read as an index entry (title, leader, folio), or ``None``."""
    if len(line) > _INDEX_LINE_MAX_CHARS or not _INDEX_TAIL_RE.search(line):
        return None
    return _INDEX_ENTRY_RE.fullmatch(line)


def _is_contents_page(page: str) -> bool:
    """Whether a page is a contents page: two or more lines ending in a leader and a folio."""
    hits = 0
    for raw in page.splitlines():
        if len(raw) > _INDEX_LINE_MAX_CHARS:
            continue
        if _index_entry(" ".join(raw.split())) or _QP_TOC_RE.search(raw):
            hits += 1
            if hits >= 2:
                return True
    return False


def _is_front_matter_page(page: str) -> bool:
    """Whether a page prints a front-matter page number (:data:`_FRONT_MATTER_FOLIO_RE`).

    Read off the page's first :data:`_FOLIO_TOP_LINES` non-blank lines and its
    last one, where a printer sets the number. A page that also prints a
    lettered appendix folio (:func:`_page_folios`) is an appendix page whatever
    else it carries, so a stray "i" or "v" at its foot does not make it front
    matter.
    """
    lines = [line for raw in page.splitlines() if (line := " ".join(raw.split()))]
    lines = [line for line in lines if _UNREAD_NOTE_RE.fullmatch(line) is None]
    printed = [*lines[:_FOLIO_TOP_LINES], *lines[-1:]]
    if not any(_FRONT_MATTER_FOLIO_RE.fullmatch(line) for line in printed):
        return False
    return not _page_folios(page)


def _appendix_start(pages: Sequence[str]) -> int | None:
    """The index of the page a bound appendix starts on, or ``None`` where none is read.

    The first page from the fourth on whose top lines carry an appendix opening
    (:data:`_APPENDIX_START_LINE_RE`) or an item heading
    (:data:`_APPENDIX_ITEM_LINE_RE`), set as a heading — and which is neither a
    contents page nor a front-matter page (:func:`_is_front_matter_page`): the
    filing's own table of contents and its table of appendices list the
    appendix items under the same headings, and a start read there would hand
    the whole brief to the appendix's budget. The contents test alone misses a
    table's last page that carries a single entry, and a table set without
    leaders; both print the front matter's roman page number. A filing where
    none is read is cut as one body, which is the plain head cut with its note.
    """
    for index in range(_APPENDIX_MIN_BODY_PAGES, len(pages)):
        page = pages[index]
        if _is_contents_page(page) or _is_front_matter_page(page):
            continue
        for line in _top_lines(page):
            if _is_heading(line) and (
                _APPENDIX_START_LINE_RE.fullmatch(line) or _APPENDIX_ITEM_LINE_RE.fullmatch(line)
            ):
                return index
    return None


def _folio_key(token: str) -> str:
    """A folio token reduced to its letters and digits, so "App. 12" and "App-12" agree."""
    return re.sub(r"[^a-z0-9]", "", token.lower())


def _page_folios(page: str) -> set[str]:
    """The appendix folios a page prints on a line of their own, as :func:`_folio_key` keys."""
    keys: set[str] = set()
    for raw in page.splitlines():
        line = " ".join(raw.split())
        if line and len(line) <= 16 and _FOLIO_TOKEN_RE.fullmatch(line):
            key = _folio_key(line)
            if any(ch.isalpha() for ch in key) and any(ch.isdigit() for ch in key):
                keys.add(key)
    return keys


def _index_entries(pages: Sequence[str]) -> tuple[list[tuple[str, str]], int]:
    """The appendix index's ``(title, folio key)`` entries, and the page after the index.

    Read off the appendix's first :data:`_INDEX_PAGES` pages that are contents
    pages (:func:`_is_contents_page`): each entry is the lines up to one ending
    in a leader and a folio, and an entry whose folio carries no letter is left
    out, since no page can be matched to it (:func:`_page_folios`).
    """
    entries: list[tuple[str, str]] = []
    index_end = 0
    for number, page in enumerate(pages[:_INDEX_PAGES]):
        if not _is_contents_page(page):
            continue
        index_end = number + 1
        words: list[str] = []
        for raw in page.splitlines():
            line = " ".join(raw.split())
            found = _index_entry(line) if line else None
            if found is None:
                words.extend([line] if line else [])
                continue
            key = _folio_key(found.group("folio"))
            if any(ch.isalpha() for ch in key):
                entries.append((" ".join([*words, found.group("title")]).strip(), key))
            words = []
    return entries, index_end


def _index_items(pages: Sequence[str]) -> list[_AppendixItem] | None:
    """The items the appendix's own index names, placed by the folio each page prints.

    Each entry (:func:`_index_entries`) is placed on the first page after the
    index printing that folio on a line of its own, in index order. ``None``
    unless at least two entries are placed — an index the pages cannot be
    matched to says nothing usable about where items start. Pages before the
    first placed entry — the divider, the index itself, and any item whose
    first page prints no folio — are an item of their own, titled by its top
    lines and by the entries placed nowhere before it.
    """
    entries, cursor = _index_entries(pages)
    folios = [_page_folios(page) for page in pages]
    starts: list[tuple[int, str]] = []
    # Entries placed nowhere before the first placed one: their item is printed
    # before it, inside the leading item, which they title alongside the index.
    unplaced_lead: list[str] = []
    for title, key in entries:
        placed = next((n for n in range(cursor, len(pages)) if key in folios[n]), None)
        if placed is None:
            if not starts:
                unplaced_lead.append(title)
            continue
        if not starts or placed > starts[-1][0]:
            starts.append((placed, title))
        cursor = placed
    if len(starts) < 2:
        return None
    items: list[_AppendixItem] = []
    if starts[0][0] > 0:
        lead_title = " ".join([*_top_lines(pages[0]), *unplaced_lead])
        items.append(_AppendixItem(0, starts[0][0], lead_title))
    ends = [number for number, _ in starts[1:]] + [len(pages)]
    items.extend(
        _AppendixItem(number, end, title) for (number, title), end in zip(starts, ends, strict=True)
    )
    return items


def _header_family(page: str) -> str:
    """A page's running header reduced to its letters, or ``""`` where it shows none."""
    for line in _top_lines(page):
        if _FOLIO_LINE_RE.fullmatch(line):
            continue
        return re.sub(r"[^a-z]", "", line.lower())
    return ""


def _item_letter(page: str) -> str | None:
    """The letter of an "Appendix X" heading in a page's top lines, if any."""
    if _is_contents_page(page):
        return None
    for line in _top_lines(page):
        found = _APPENDIX_ITEM_LINE_RE.fullmatch(line)
        if found is not None and _is_heading(line):
            return found.group(1).upper()
    return None


def _appendix_items(pages: Sequence[str]) -> list[_AppendixItem]:
    """The appendix's items, in page order, covering every page.

    Three readings, the most explicit first:

    - the appendix's **own index** (:func:`_index_items`), which names every
      item and the folio it starts on;
    - else its **item headings**, an item starting wherever the letter differs
      from the last one seen ("Appendix A" … "Appendix B"), so a heading the
      printer repeats on every page of one item starts it once;
    - and only where it prints neither, a **running header** that changes and
      holds on the next page — the shape of an appendix that reproduces each
      order under its own court header — read only where the appendix keeps
      running headers at all (:data:`_HEADER_CONSISTENCY`).

    An item read the last two ways is titled by its first page's top lines.
    """
    if not pages:
        return []
    indexed = _index_items(pages)
    if indexed is not None:
        return indexed
    letters = [_item_letter(page) for page in pages]
    starts = [0]
    if any(letters):
        current = letters[0]
        for index in range(1, len(pages)):
            if letters[index] is not None and letters[index] != current:
                current = letters[index]
                starts.append(index)
    else:
        families = [_header_family(page) for page in pages]
        pairs = len(pages) - 1
        steady = sum(1 for i in range(pairs) if families[i] and families[i] == families[i + 1])
        if pairs > 0 and steady / pairs >= _HEADER_CONSISTENCY:
            starts.extend(
                index
                for index in range(1, len(pages) - 1)
                if families[index]
                and families[index] != families[index - 1]
                and families[index + 1] == families[index]
            )
    ends = [*starts[1:], len(pages)]
    return [
        _AppendixItem(start, end, " ".join(_top_lines(pages[start])))
        for start, end in zip(starts, ends, strict=True)
    ]


def _item_budgets(
    items: Sequence[_AppendixItem],
    lengths: Sequence[int],
    budget: int,
    *,
    short_decisions_first: bool,
) -> list[int]:
    """How many characters each appendix item keeps, out of ``budget``.

    Passes, each spending only what the last one left:

    1. **Every item's opening**, up to :data:`_ITEM_OPENING`, in appendix
       order — so no item is lost outright while the budget lasts.
    2. With ``short_decisions_first`` (an application), **the court decisions
       shortest first**, each completed whole while it fits.
    3. **The rest in appendix order**, decisions before the other items, each
       completed as far as the budget reaches.
    """
    kept = [0] * len(items)
    remaining = budget

    def grant(index: int, up_to: int) -> None:
        nonlocal remaining
        extra = min(up_to - kept[index], remaining)
        if extra > 0:
            kept[index] += extra
            remaining -= extra

    for index in range(len(items)):
        grant(index, min(lengths[index], _ITEM_OPENING))
    decisions = [index for index, item in enumerate(items) if item.is_decision]
    if short_decisions_first:
        for index in sorted(decisions, key=lambda i: lengths[i]):
            if lengths[index] - kept[index] <= remaining:
                grant(index, lengths[index])
    decided = set(decisions)
    others = [index for index in range(len(items)) if index not in decided]
    for index in [*decisions, *others]:
        grant(index, lengths[index])
    return kept


def _clean_cut(text: str, limit: int) -> int:
    """Where to cut ``text`` at or under ``limit``: the last line break near it, else the limit."""
    newline = text.rfind("\n", 0, limit)
    return newline if newline >= limit * 0.9 else limit


def _cut_note(*, omitted: int, first_page: int, last_page: int, cap: int, what: str) -> str:
    """The one-line note a cut leaves in the text, naming what was left out."""
    through = "its end" if first_page == last_page else f"the end of PDF page {last_page}"
    return (
        f"{_CUT_NOTE_OPENER} {omitted:,} characters of {what} omitted here, from part-way"
        f" through PDF page {first_page} to {through}, to fit the {cap:,}-character text cap]"
    )


def _cut_span(
    pages: Sequence[str], start: int, end: int, limit: int, *, cap: int, what: str
) -> str:
    """Pages ``[start, end)`` joined, head-cut to ``limit`` with a note where they overflow.

    The note is not counted in ``limit``; the caller leaves
    :data:`_CUT_NOTE_RESERVE` for it.
    """
    text = "\n".join(pages[start:end])
    if len(text) <= limit:
        return text
    cut = _clean_cut(text, max(limit, 0))
    # The page the cut falls on: the last page starting at or before it.
    position = 0
    cut_page = start
    for index in range(start, end):
        if position > cut:
            break
        cut_page = index
        position += len(pages[index]) + 1
    note = _cut_note(
        omitted=len(text) - cut, first_page=cut_page + 1, last_page=end, cap=cap, what=what
    )
    return f"{text[:cut]}\n{note}"


def cut_filing_text(
    pages: Sequence[str],
    *,
    char_cap: int,
    whole_appendix: bool = False,
    short_decisions_first: bool = False,
) -> tuple[str, bool]:
    """A filing's page texts joined and cut to ``char_cap`` by the appendix-aware rule.

    ``whole_appendix`` reads the whole document as appendix — the separately
    linked ``appendix`` kind; otherwise the appendix is looked for inside it
    (:func:`_appendix_start`). ``short_decisions_first`` is the application's
    ordering of its decisions (:func:`_item_budgets`). Returns the text and
    whether anything was cut. The rule, and why, is stated above
    :data:`APPENDIX_BEARING_KINDS`.
    """
    joined = "\n".join(pages)
    if len(joined) <= char_cap:
        return joined, False
    head_cut = char_cap - 1 - _CUT_NOTE_RESERVE
    start = 0 if whole_appendix else _appendix_start(pages)
    if start is None:
        return _cut_span(pages, 0, len(pages), head_cut, cap=char_cap, what="this filing"), True
    body = "\n".join(pages[:start])
    # What the appendix may spend: the cap less the body and the line break
    # joining the two (none where there is no body).
    budget = char_cap - (len(body) + 1 if start else 0)
    items = [
        _AppendixItem(item.start + start, item.end + start, item.title)
        for item in _appendix_items(pages[start:])
    ]
    # Each item may carry a note and is joined to the next by a line break.
    usable = budget - len(items) * (1 + _CUT_NOTE_RESERVE)
    if usable < min(len(items), 1) * _ITEM_OPENING:
        # The body leaves the appendix nothing worth keeping: a head cut, the
        # appendix going with everything past the cap.
        what = "this filing, its appendix included,"
        return _cut_span(pages, 0, len(pages), head_cut, cap=char_cap, what=what), True
    lengths = [len("\n".join(pages[item.start : item.end])) for item in items]
    kept = _item_budgets(items, lengths, usable, short_decisions_first=short_decisions_first)
    pieces = [
        _cut_span(pages, item.start, item.end, share, cap=char_cap, what="this appendix item")
        for item, share in zip(items, kept, strict=True)
        if share > 0
    ]
    omitted = [item for item, share in zip(items, kept, strict=True) if share == 0]
    if omitted:
        pieces.append(
            _cut_note(
                omitted=sum(lengths[items.index(item)] for item in omitted),
                first_page=omitted[0].start + 1,
                last_page=len(pages),
                cap=char_cap,
                what=f"{len(omitted)} more appendix item(s)",
            )
        )
    return "\n".join([body, *pieces] if start else pieces), True


def extract_filing_text(data: bytes, *, kind: str, char_cap: int) -> ExtractedText:
    """Extract one fetched filing's text under the cut its ``kind`` takes.

    The appendix-bearing kinds (:data:`APPENDIX_BEARING_KINDS`) read every page
    and are cut by :func:`cut_filing_text`; every other kind takes the plain
    head cut (:func:`extract_pdf_text`).

    The fetching lanes read through here. The OCR recovery pass does not, and
    deliberately: the appendix-aware cut reads every page, which on a scanned
    filing means recognizing every page, and a long scan would then spend its
    whole document budget and be discarded as a partial reading on every pass —
    where the head cut stops recognizing at the cap and stores what it read. A
    recovered row is therefore head-cut, and its text says nothing of an
    appendix.

    Reading stops at :data:`_READ_CEILING_CAPS` times the cap: past that the
    pages read are already far more than any row keeps, and a filing hundreds
    of pages longer costs no more. Where it stops, the cut is made over the
    pages read and one more note names the pages never read.
    """
    if kind not in APPENDIX_BEARING_KINDS:
        return extract_pdf_text(data, char_cap=char_cap, note_unread=True)
    try:
        reader = PdfReader(io.BytesIO(data))
        parts, stopped, ocr_derived = _read_pages(
            reader,
            ocr_page=None,
            stop_at=char_cap * _READ_CEILING_CAPS,
            page_tolerant=True,
        )
        # A filing's own text cannot pass for a pipeline note: the bracketed
        # opener is defused wherever the filing itself prints it, and each
        # unread run is marked where it starts.
        parts = note_unread_pages(parts)
        total_pages = len(reader.pages)
        stopped = stopped and len(parts) < total_pages
        text, truncated = cut_filing_text(
            parts,
            char_cap=char_cap - (_CUT_NOTE_RESERVE + 1 if stopped else 0),
            whole_appendix=kind == KIND_APPENDIX,
            short_decisions_first=kind == KIND_APPLICATION,
        )
        if stopped:
            unread = (
                f"[pipeline note: PDF pages {len(parts) + 1} to {total_pages} were not read;"
                f" the pages before them already exceed the {char_cap:,}-character text cap"
                f" {_READ_CEILING_CAPS} times over]"
            )
            text, truncated = f"{text}\n{unread}", True
        return ExtractedText(
            text=text, pages=total_pages, truncated=truncated, ocr_derived=ocr_derived
        )
    except (PyPdfError, ValueError, TypeError):
        return ExtractedText(text="", pages=0, truncated=False)


# --- Combined-row cut ---------------------------------------------------------
#
# A combined row (:data:`COMBINED_KINDS`) of two or more filings shares one cap,
# and a cut over the joined text spends it in docket order: the first
# respondent's appendix is kept before the second respondent's argument is
# reached. The rule, per row:
#
# 1. **Under the cap, nothing changes**: every filing's pages joined under its
#    header, as the plain extractor joins them.
# 2. **Every filing's own body is kept before any appendix.** Each filing is
#    split where its bound appendix starts (:func:`_appendix_start`). Where the
#    bodies fit together, each is kept whole and the appendices share what is
#    left; where they do not, every appendix is left out and the bodies share the
#    cap.
# 3. **A share is fair, not first-come**: the budget is split evenly, and a
#    filing shorter than its even share keeps all of it and passes the rest on
#    (:func:`_fair_shares`), so a short letter is never cut for a long brief
#    filed before it.
# 4. **Every cut is stated in the text** inside the filing it falls in, on its
#    own line, as the appendix-aware cut states its own.
#
# A cap too small to give every filing about a printed page takes the plain head
# cut over the joined text instead, with one note at the end. A group of one
# selected filing is stored raw under the plain head cut, which keeps its body
# ahead of its appendix already; a group of two or more of which one was fetched
# is cut by the rule above, as one filing under its header.

#: What one filing of a combined row is read as: its header line, the page
#: texts read, and its page count (more than the pages read where reading stopped
#: at the ceiling).
CombinedFiling = tuple[str, Sequence[str], int]


def read_filing_pages(data: bytes, *, char_cap: int) -> tuple[list[str], int, bool]:
    """A filing's page texts, its page count, and whether OCR contributed.

    Read as the appendix-aware cut reads (:func:`extract_filing_text`): every
    page up to :data:`_READ_CEILING_CAPS` times the cap, a page that fails to
    extract read as blank, and the cut note's opener defused wherever the filing
    prints it. A PDF that will not open reads as no pages.
    """
    try:
        reader = PdfReader(io.BytesIO(data))
        parts, _, ocr_derived = _read_pages(
            reader, ocr_page=None, stop_at=char_cap * _READ_CEILING_CAPS, page_tolerant=True
        )
        return note_unread_pages(parts), len(reader.pages), ocr_derived
    except (PyPdfError, ValueError, TypeError):
        return [], 0, False


def _fair_shares(lengths: Sequence[int], budget: int) -> list[int]:
    """Split ``budget`` over ``lengths`` evenly, a shorter one passing on what it leaves."""
    shares = [0] * len(lengths)
    remaining = max(budget, 0)
    order = sorted(range(len(lengths)), key=lambda index: lengths[index])
    for position, index in enumerate(order):
        share = min(lengths[index], remaining // (len(order) - position))
        shares[index] = share
        remaining -= share
    return shares


def cut_combined_text(filings: Sequence[CombinedFiling], *, char_cap: int) -> tuple[str, bool]:
    """A combined row's text over ``filings``, cut to ``char_cap`` filing by filing.

    Each filing is its header line, its page texts and its page count
    (:data:`CombinedFiling`). Returns the text and whether anything was cut. The
    rule, and why, is stated above :data:`CombinedFiling`.
    """
    whole = "\n\n".join(f"{header}\n" + "\n".join(pages) for header, pages, _ in filings)
    if len(whole) <= char_cap:
        return whole, False
    count = len(filings)
    # The headers, their line breaks and the blank line between two filings,
    # then room for up to three notes a filing: its body's cut, its appendix's,
    # and the pages never read.
    fixed = sum(len(header) + 1 for header, _, _ in filings) + 2 * (count - 1)
    usable = char_cap - fixed - count * 3 * (_CUT_NOTE_RESERVE + 2)
    if usable < count * _ITEM_OPENING:
        # Too many filings for the cap to give each a printed page: the plain
        # head cut over the joined text, its cut stated at the end.
        cut = _clean_cut(whole, max(char_cap - 1 - _CUT_NOTE_RESERVE, 0))
        note = (
            f"{_CUT_NOTE_OPENER} {len(whole) - cut:,} characters of these filings omitted"
            f" here, to the end of the last, to fit the {char_cap:,}-character text cap]"
        )
        return f"{whole[:cut]}\n{note}"[:char_cap], True
    splits = [_appendix_start(pages) for _, pages, _ in filings]
    ends = [
        len(pages) if start is None else start
        for (_, pages, _), start in zip(filings, splits, strict=True)
    ]
    bodies = [len("\n".join(pages[:end])) for (_, pages, _), end in zip(filings, ends, strict=True)]
    appendices = [
        len("\n".join(pages[end:])) if end < len(pages) else 0
        for (_, pages, _), end in zip(filings, ends, strict=True)
    ]
    if sum(bodies) <= usable:
        body_shares = bodies
        appendix_shares = _fair_shares(appendices, usable - sum(bodies))
    else:
        body_shares = _fair_shares(bodies, usable)
        appendix_shares = [0] * count
    blocks: list[str] = []
    for (header, pages, total), end, body_share, appendix_share, appendix in zip(
        filings, ends, body_shares, appendix_shares, appendices, strict=True
    ):
        pieces = [_cut_span(pages, 0, end, body_share, cap=char_cap, what="this filing")]
        if end < len(pages):
            if appendix_share > 0:
                pieces.append(
                    _cut_span(
                        pages,
                        end,
                        len(pages),
                        appendix_share,
                        cap=char_cap,
                        what="this filing's appendix",
                    )
                )
            else:
                pieces.append(
                    f"{_CUT_NOTE_OPENER} this filing's appendix, PDF pages {end + 1} to"
                    f" {len(pages)} ({appendix:,} characters), omitted here so every filing's"
                    f" own text fits the {char_cap:,}-character text cap]"
                )
        if len(pages) < total:
            pieces.append(
                f"{_CUT_NOTE_OPENER} PDF pages {len(pages) + 1} to {total} of this filing were"
                f" not read; the pages before them already exceed the {char_cap:,}-character"
                f" text cap {_READ_CEILING_CAPS} times over]"
            )
        blocks.append(f"{header}\n" + "\n".join(pieces))
    # The reserve above leaves room for every note, so this slice never bites; it
    # is the safety net that keeps a row at the cap whatever a future note says.
    return "\n\n".join(blocks)[:char_cap], True


# --- Contact-detail scrub ---------------------------------------------------
#
# A cell's prose lands in the public git ledger, so the text staged for it is a
# republication surface as well as an input. Most of what it carries is
# institutional — counsel of record, a firm, a clerk's office — but a **pro se**
# filer signs in person, and the caption and signature block of such a filing
# carry that individual's own email, telephone and home or mailing address. The
# filing is public; re-publishing the contact details out of it, aggregated with
# whatever else the filing says about the person, is a different act. The scrub
# below removes the shapes those details take from the staged text alone: the
# source PDF and the stored corpus row are untouched, and the cell manifest
# records that the text it names was scrubbed and by how many replacements.
#
# Every replacement is the same fixed token, so the document's structure — line
# breaks, the signature block's shape, the sentence a detail sat in — survives a
# scrub intact and a reading agent sees that something was withheld rather than
# that a line was missing. No pattern below may span a newline, which is what
# makes that structural claim true rather than aspirational: every intra-detail
# gap is spelled `[ \t]`, never `\s`. A detail broken across two lines by the
# extractor is therefore missed rather than taken along with the line break —
# the cheaper of the two errors, since the other one silently deletes the line
# a reader would use to notice.

CONTACT_PLACEHOLDER = "[contact detail withheld]"
"""The fixed token every scrubbed contact detail is replaced by."""

OPENING_WINDOW_CHARS = 6_000
"""A document's opening: the characters holding its cover page and caption.

Where a self-represented filer's caption sets their address and telephone
number. The opening-only shapes and the residual detector read this much.
"""

# An address local part followed by a dotted domain. Deliberately narrower than
# the addressing RFCs allow (no quoted local parts, no bare-IP domains): the
# targets are the addresses people sign filings with, and a wider pattern buys
# nothing but false positives over legal prose. Every run is bounded at the
# RFC limits (a 64-character local part, 63-character labels) and the domain at
# nine labels before the top-level one: unbounded, a long run of address
# characters with an `@` and no domain behind it costs time quadratic in its
# length, and one garbled filing at the document cap then stalls its cell's
# provisioning for half a minute. A string past those bounds is not an address
# anyone signs with, and this shape leaves it.
_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?){0,8}\.[A-Za-z]{2,63}\b"
)

# The same address as a scanned page's text layer spells it: OCR sets a blank on
# either side of the `@` or of a dot (`name @mail.com`, `name@mail. com`),
# reads a dot of the domain as a colon (`name@mail:com`), spaces out a short
# local part letter by letter, and an obfuscating filer
# writes the sign as `(at)` or the dot as `(dot)`. Every gap is at most two
# blanks or tabs and never a line break, so the no-newline rule above holds here
# too. What keeps the wider shape off legal prose is its two ends. The domain's
# first label must carry a letter, which is what separates an address from the
# pin cite a brief writes with the same sign (`410 U.S. @ 153`). And once a gap
# is allowed before the top-level label, that label is read off a closed list of
# the ones filers use — including `corn` and `c0m`, the scan's misreadings of `com` —
# rather than as any run of letters, since "name@mail. The court held" must not
# take the next sentence's first word — and it must end the word it is, so the
# `Co` of a following "Co-counsel" is not read as one. The leading run of single
# characters is the letter-by-letter local part (`j o h n@…`, and the `j doe@…`
# a scan makes of an initial); it may take a run of single-character tokens
# standing before an address with it — in prose, a lone article — which is the
# whole of its cost.
_EMAIL_GAP = r"[ \t]{0,2}"
_EMAIL_AT = rf"(?:{_EMAIL_GAP}@{_EMAIL_GAP}|[ \t]{{0,2}}[(\[{{][ \t]?at[ \t]?[)\]}}][ \t]{{0,2}})"
_EMAIL_DOT = (
    rf"(?:{_EMAIL_GAP}\.{_EMAIL_GAP}|:|[ \t]{{0,2}}[(\[{{][ \t]?dot[ \t]?[)\]}}][ \t]{{0,2}})"
)
_EMAIL_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
_EMAIL_TLDS = "com|corn|c0m|net|org|edu|gov|mil|us|info|biz|io|co|me|law|uk|ca"
_FRAGMENTED_EMAIL_RE = re.compile(
    r"(?<![\w.%+-])"
    r"(?:[A-Za-z0-9][ \t]){0,24}"
    r"[A-Za-z0-9._%+-]{1,64}"
    rf"{_EMAIL_AT}"
    r"(?=[0-9-]{0,62}[A-Za-z])"
    rf"{_EMAIL_LABEL}(?:{_EMAIL_DOT}{_EMAIL_LABEL}){{0,4}}"
    rf"{_EMAIL_DOT}(?:{_EMAIL_TLDS})(?![\w-])",
    re.IGNORECASE,
)

# The domain as a scan breaks it with a blank inside a label (`name@g mail.com`,
# `name@ya hoo. com`). Read only with the sign set hard against the domain, which
# is how the break presents: an `@` with a blank after it opens a phrase as often
# as a domain ("petitioner @ his home. Us marshals"), and the closed list of
# top-level labels is what the rest leans on.
_SPACED_DOMAIN_EMAIL_RE = re.compile(
    r"(?<![\w.%+-])[A-Za-z0-9._%+-]{1,64}[ \t]{0,2}@"
    rf"(?=[A-Za-z]){_EMAIL_LABEL}[ \t]{_EMAIL_LABEL}"
    rf"{_EMAIL_DOT}(?:{_EMAIL_TLDS})(?![\w-])",
    re.IGNORECASE,
)

# An address whose domain the scan mangled past any dotted reading — the dot
# dropped (`name@mailcom`), read as a comma or a hyphen (`name@mail,com`,
# `name@mail-Com`), or the top-level label lost. Read only with the sign set
# hard between two runs of letters or digits, which legal prose never writes:
# a pin cite puts a blank and a page number after its sign (`410 U.S. @ 153`).
_GLUED_EMAIL_RE = re.compile(
    r"(?<![\w.%+-])[A-Za-z0-9._%+-]{2,64}@[A-Za-z][A-Za-z0-9-]{1,62}"
    r"(?:[.,:-][A-Za-z0-9-]{2,62}){0,4}"
)

# A North American telephone number, in the two spellings that carry their own
# evidence of being one. Either the area code is **closed by a parenthesis**,
# which no other figure in a filing is, or the two separators are punctuation
# and the **same** punctuation — `202-555-0147`, `202.555.0147` — which a run of
# unrelated numbers has no reason to be, or the exchange and line number are
# joined by punctuation after a blank-separated area code (`202 555-0147`), the
# spelling a scan makes of a parenthesis it dropped — save after `No.`, where
# the same digits are a docket or index number (`No. 123 456-2019`). The blank-separated spelling
# (`202 555 0147`) is deliberately not read: an appendix index, a table of
# authorities and an OCR'd column all emit 3-3-4 runs of blank-separated digits,
# and the population this scrub runs over is disproportionately the scanned one,
# so that arm would delete legal text from exactly the cells it exists to
# protect. A `+1` prefix is accepted ahead of the punctuated spelling, where the
# prefix itself is the evidence.
#
# A scan's text layer reworks both spellings, and each rework is read: a blank
# on either side of a separator or inside the parentheses (`( 202 ) 555 - 0147`),
# the opening parenthesis read as a bracket, a bar or a letter glued to the area
# code (`C202) 555-0147`) or dropped altogether — the closing one is what the
# arm keys on — and a digit read as the letter it resembles (`O` or `o` for a
# zero, `I` or `l` for a one). The letter readings are kept honest by a count:
# a match must still hold at least `_MIN_PHONE_SHAPE_DIGITS` real digits, which
# no run of words in telephone shape does, and a match may not open on a letter
# that continues a word (`_PHONE_START`). The digit/hyphen guards on either
# side keep the match out of the middle of a longer number, so a docket number
# (`23-1234`), an ISO date (`2026-09-21`) and a ZIP+4 (`20543-0001`) are all
# structurally unable to match.
_PHONE_DIGIT = "[0-9OoIl]"
_PHONE_SEP_GAP = r"[ \t]{0,2}"
_PHONE_OPEN = r"(?:[(\[{|][ \t]?|(?<![A-Za-z])[A-Za-z])"
# A match never opens inside a word: its first character is a digit not set
# after a digit or hyphen, or a letter (a digit's reading or the parenthesis's)
# not set after another letter — so "school 555-1234" is not read as a number
# from its `ool`.
_PHONE_START = r"(?<![\d-])(?!(?<=[A-Za-z])[A-Za-z])"
_PHONE_RE = re.compile(
    rf"{_PHONE_START}"
    r"(?:"
    rf"(?:{_PHONE_OPEN})?{_PHONE_DIGIT}{{3}}[ \t]?[)\]}}]"
    rf"{_PHONE_SEP_GAP}[.-]?{_PHONE_SEP_GAP}{_PHONE_DIGIT}{{3}}"
    rf"{_PHONE_SEP_GAP}[.-]?{_PHONE_SEP_GAP}{_PHONE_DIGIT}{{4}}"
    rf"|(?:\+?1[ .-])?{_PHONE_DIGIT}{{3}}[ \t]?([.-])[ \t]?{_PHONE_DIGIT}{{3}}"
    rf"[ \t]?\1[ \t]?{_PHONE_DIGIT}{{4}}"
    rf"|(?<!No\.[ \t])(?<!No[ \t])(?<!No\.)"
    rf"{_PHONE_DIGIT}{{3}}[ \t]{_PHONE_DIGIT}{{3}}[ \t]?[.-][ \t]?{_PHONE_DIGIT}{{4}}"
    r")"
    r"(?![\d-])"
)
_MIN_PHONE_SHAPE_DIGITS = 7

# The blank-separated spelling, read only where the text itself says it is a
# telephone number: after a telephone label on the same line (`Phone:`,
# `Tel.`, `Cell`, `Fax`), or standing as a line on its own **on the document's
# opening** (`OPENING_WINDOW_CHARS`), which is where a caption sets it. A line
# of its own further in is left alone, since that is the shape an OCR'd index
# column comes out as. Only the number is withheld (the `num` group), so the
# label stays and the line still reads as the line it was.
_PHONE_BLANKED = (
    rf"{_PHONE_DIGIT}{{3}}[ \t]{{1,2}}{_PHONE_DIGIT}{{3}}[ \t]{{1,2}}{_PHONE_DIGIT}{{4}}"
)
_LABELLED_PHONE_RE = re.compile(
    r"(?i:\b(?:tel|telephone|phone|ph|cell|mobile|fax)\b)[^\d\n]{0,16}?"
    rf"(?P<num>{_PHONE_BLANKED})(?![\w-])"
)
_LINE_PHONE_RE = re.compile(rf"^[ \t]*(?P<num>{_PHONE_BLANKED})[ \t]*$", re.MULTILINE)

# A post-office box, the mailing address a filer with no fixed street address
# signs with. The literal words carry the shape, in every spelling a scan
# leaves them — a blank inside the initials (`P. O. Box`),
# the `O` read as a zero (`P.0. Box`), a comma, semicolon or dash for a dot
# (`P.O, Box`, `P.O.- Box`), an underline run into the initials, and the words
# spelled out (`Post Office Box`). A capitalized `Box` and a number is read
# without the initials too, which is how a rural route (`RR 2 Box 14`) and a
# scan that lost them (`Box 4417`) spell it; its cost is a form's numbered box
# ("Box 12 of the W-2") on a self-represented docket. The box itself must
# carry a digit: the words alone are prose as often as an address (the
# prison-mailbox rule's "placed it in the post office box").
_PO_BOX_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:"
    r"(?i:(?:P[ \t]?[.,;]?[ \t]?[O0]|Post[ \t]+Office)[ \t]*[.,;:_-]{0,2}[ \t]*Box)"
    r"[ \t]*#?[ \t]*(?=[\w-]*\d)[\w-]+"
    r"|(?:Box|BOX)[ \t]*#?[ \t]*\d[\w-]*"
    r")"
)

# A box named by its three initials and a number (`POB 4417`), a pattern of
# its own so that it can only add to what the box pattern withholds. The
# initials are capitals, the `O` read as a zero too, set plain (`POB`, with
# no dot after them, since "the POB. 3 witnesses" ends a sentence) or each
# with its dot and an optional blank behind it (`P.O.B. 4417`,
# `P. O. B. 4417`, the last dot optional); a colon may follow. A comma, a
# dash or a blank alone between or after the letters is not read, since three
# capitals set apart are a list of exhibits as often as a box, and a comma
# after them opens the next clause. Its cost is the same initials standing
# for something else before a number: a place of birth and its year, or a
# survey's point of beginning in a metes-and-bounds description
# (`P.O.B. 2.`).
_POB_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:P[O0]B|P\.[ \t]?[O0]\.[ \t]?B\.?)(?![A-Za-z]):?"
    r"[ \t]*+#?[ \t]*+(?=[\w-]{0,40}\d)[\w-]+"
)

# The street types an address line ends on. Three common abbreviations are
# deliberately absent, because in *these* documents the word is overwhelmingly
# not naming a street at all: `Ct.` is the institution every filing is addressed
# to, `Pl.` is the standard short form of "Plaintiff", and `Dr.` is a doctor —
# which a medical or disability petition names on every page. Their absence
# costs a street address spelled with one of them on a line of its own, and buys
# immunity from three words this corpus is made of. `Drive` spelled out stays,
# since nothing else spells it that way. The three are read only as the first
# line of a mailing block, where a "City, State ZIP" line follows directly
# (`_SHORT_SUFFIX_STREET_RE`): neither the title nor the court opens a line on a
# house number with a ZIP code on the next.
# Each is read as written everywhere, and in capitals on the document's
# opening alone (`OPENING_WINDOW_CHARS`): a caption sets its lines in capitals
# (`1234 MAPLE STREET`), but further in a heading set in capitals reads the
# same way ("THE 2 CASES ARE ALIKE IN EVERY WAY"), so past the opening a
# street in capitals is read only as the first line of a mailing block, with
# a "City, State ZIP" line below it or below a unit line under it
# (`_CAPITAL_BLOCK_STREET_RE`). The match stays
# case-sensitive otherwise, so "3 blocks down the street" is not an address.
# `CIR` is the one capital form left out even on the opening: a citation set
# in capitals spells the circuit that way ("(5TH CIR. 2019)").
_STREET_SUFFIX_WORDS = (
    "Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Circle|Cir|"
    "Way|Place|Parkway|Pkwy|Highway|Hwy|Square|Trail|Trl|Plaza"
)
_STREET_SUFFIXES = _STREET_SUFFIX_WORDS
_STREET_CAPITAL_SUFFIXES = "|".join(
    word.upper() for word in _STREET_SUFFIX_WORDS.split("|") if word != "Cir"
)

# A house number, at least one name token, and a street type — with an optional
# unit designator after it, all on one line. The name token is required (an
# address is never a bare number and a street type), which is what keeps the
# pattern off a year or a page count that happens to precede a capitalized word.
# The token **immediately before** the street type is required to be a word or
# an ordinal rather than a bare number, which is the difference between "1234
# 42nd Street" and a statute cite whose section number happens to be followed by
# one of these words. Every gap is `[ \t]`, so a match cannot reach across a
# line break and take one with it — a page number ending one line and a street
# type opening the next is two facts, not an address. Each name token is length
# bounded, which no street name notices and which keeps the backtracking linear
# on the punctuation-dense runs an OCR'd page emits — the population this scrub
# runs over is disproportionately the scanned one, so an unbounded token is a
# stall waiting for its input. The house number is read as a scan leaves it: a
# letter glued to it, whether the address's own (`1234B`) or a stray mark the
# scan set against the digits, and a digit read as the letter it resembles
# (`12O4`) — it must still open on a digit, and an ordinal (`1st`) is not a
# house number because the letter must end the token — and at the start of a
# line, behind the stray dot or dash a scan sets there. Between the house number
# and the street type, the lower-case connectors street names carry (`de`, `la`,
# `del`, `van`) are read as part of the name; `of` and `the` are not, since
# "Title 23 of the Federal Highway Act" would then read as an address.
_STREET_CONNECTORS = "(?:de|del|la|las|los|el|du|des|da|van|von|der)"

# The Ohio State Reports cite as a volume, `Ohio St.`, an optional series and a
# page (`123 Ohio St. 3d 456`, `98 Ohio St.2d 12`, `1 Ohio St. 3 (1852)`), and
# the Ohio State Law Journal as `75 Ohio St. L.J. 123`, which is a street
# address's shape to the letter. With a series or the journal's `L.J.`, a page
# of one to four digits standing as a word of its own and not followed by a
# capitalized word reads as the citation; an address line goes on to a
# lettered unit (`4B`) or a word (`3d Floor`). Without one, the page must be
# followed by a pin cite or a parenthesis (`1 Ohio St. 3, 5`, `1 Ohio St. 3
# (1852)`), since a bare number there is as often an address's suite
# (`350 Ohio St. 200`). The final name token is never read as `Ohio` where
# such a citation follows.
_OHIO_SERIES = r"[ \t]*(?:[23]d|L\.[ \t]?J\.)"
_OHIO_REPORTER = (
    r"(?!(?i:Ohio[ \t]+St\.)(?:"
    rf"{_OHIO_SERIES}[ \t]+\d{{1,4}}(?![\w-])(?![ \t]+[A-Z][a-z])"
    r"|[ \t]+\d{1,4}(?=[ \t]*\(|,[ \t]*\d)"
    r"))"
)


# A "City, State ZIP" line, the whole of its line: up to four city words, an
# optional comma, the state as a two-letter code, as initials (`D.C.`) or
# spelled out by name, and a five-digit ZIP with an optional `+4`. The line is
# read as a scan and a filer's own typing leave it: one or two marks before
# the city (a bullet, a speck), a comma, a dot or both between the state and
# the ZIP code, a `+4` whose hyphen has a blank on either side of it or is
# read as an apostrophe, an asterisk or a dot, and up to three marks that are
# neither letters nor digits after the ZIP code, each behind any blanks (a
# speck read as `?` or `.`). A word or a number after it is another line's
# shape.
# On its own the line is left alone, since the Court's own address line is set
# the same way; it is withheld only as the line below a line holding a
# withheld street address or box (whatever that line goes on to, a scan's
# stray characters behind the address included), directly or past the few
# blank lines a double-spaced filing sets between the two
# (`_city_line_spans`), and directly
# below one it is what makes a street line ending on `Dr`, `Ct` or `Pl` an
# address (`_SHORT_SUFFIX_STREET_RE`). A city, state and ZIP code behind a
# withheld street address or box on the same line are read by a shape of
# their own (`_ADDRESS_TAIL_RE`).
# Every gap is `[ \t]`, so the line never reaches past its own line break.
_STATE_NAMES = (
    "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|"
    "District of Columbia|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|"
    "Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|"
    "Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|"
    "North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Puerto Rico|"
    "Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|"
    "Washington|West Virginia|Wisconsin|Wyoming"
)
_STATE_CODES = (
    "AL|AK|AZ|AR|CA|CO|CT|DE|DC|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|"
    "NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|PR|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY"
)
_ZIP_CODE = r"\d{5}(?:[ \t]?[-'\u2019*.][ \t]?\d{4})?"
_CITY_LINE_TAIL = r"(?:[ \t]*+(?:[^\w\s]|_)){0,3}+[ \t]*+\r?$"
# Every blank run is possessive, so a line of blanks that is not a city line
# fails in one pass rather than retrying each way of splitting the run.
_CITY_WORDS = r"[A-Z][A-Za-z'\u2019.-]{0,30}+(?:[ \t]++[A-Za-z][A-Za-z'\u2019.-]{0,30}+){0,3}"
_STATE_INITIALS_OR_NAME = rf"[A-Z]\.[ \t]?[A-Z]\.|(?i:{_STATE_NAMES.replace(' ', r'[ \t]+')})"
_CITY_LINE = (
    r"[ \t]*+(?:(?:[^\w\s]|_)[ \t]*+){0,2}+"
    rf"{_CITY_WORDS}[ \t]*+,?[ \t]*+"
    rf"(?:[A-Z]{{2}}|{_STATE_INITIALS_OR_NAME})[.,]{{0,2}}+"
    rf"[ \t]++{_ZIP_CODE}{_CITY_LINE_TAIL}"
)
_CITY_LINE_RE = re.compile(rf"^{_CITY_LINE}", re.MULTILINE)

# A city, a state and a ZIP code ending a line that opens on other text: a
# service list set in two columns is read across them, so the line below a
# filer's withheld street address opens on the other column's words and ends
# on the filer's city line, and an address that wraps sets its suite on the
# line with its city. It is withheld, from the city to the ZIP code (the
# marks a scan sets behind it stay), only on the line below a line holding a
# withheld street address or box
# (`_city_line_end_spans`). The line's opening is not the city's, so the shape is
# read more narrowly than the city line, which owns its whole line: the state
# is a postal code, initials or a name, never any two capitals, and the city
# is the words set directly before it, four at most and the first of them
# capitalised, which can take up to three of the other column's words with
# them where no comma or other separating mark stands between the two (a
# dot, an apostrophe or a hyphen inside a word is part of the word).
# On a line that ends so, a city, a state and a ZIP code set earlier
# on it (`_CITY_ZIP_RE`: the other column's city line, read across with this
# one) are withheld too, each as a span of its own, and so is a unit that is
# all the line holds before the city (`_UNIT_OPENING_RE`, the one-line tail's
# reading of a unit). A state and a ZIP code left earlier on the line behind a
# city none of that reads (one in lower case, or spelled past plain letters)
# are withheld too (`_STATE_ZIP_RE`), so the placeholder set at the line's end
# never pushes a postal code out of the residual detector's reach. A line that
# goes on in words past its last ZIP code is left whole, as a city line that
# does is.
_CITY_ZIP = (
    rf"(?<![\w'\u2019.-]){_CITY_WORDS}[ \t]*+,?[ \t]*+"
    rf"(?:(?:{_STATE_CODES})|{_STATE_INITIALS_OR_NAME})[.,]{{0,2}}+"
    rf"[ \t]++{_ZIP_CODE}"
)
_CITY_ZIP_RE = re.compile(rf"{_CITY_ZIP}(?![\w-])")
_CITY_LINE_END_RE = re.compile(rf"(?P<city>{_CITY_ZIP}){_CITY_LINE_TAIL}", re.MULTILINE)

# A mailing block's unit set on a line of its own between the street line and
# the city line (`Suite 12`, `Apt. 4B`, `# 12`), the whole of its line. It is
# withheld, with the city line below it, only where the line above it (past
# any blank lines of a double-spaced block) holds a withheld street address
# or box (`_city_line_spans`): on its own a line
# reading `Room 5` is as often a heading or a caption's courtroom.
_UNIT_WORDS = (
    "Apt|Apartment|Suite|Ste|Unit|Floor|Fl|Rm|Room|No|APT|APARTMENT|SUITE|STE|UNIT|FLOOR|ROOM"
)
_UNIT_LINE = rf"[ \t]*+(?:(?:{_UNIT_WORDS})\b\.?[ \t]*+#?|#)[ \t]*+[\w-]{{1,8}}[ \t.,]*+"
_UNIT_LINE_RE = re.compile(rf"{_UNIT_LINE}\r?\Z")

# The blank lines a mailing block may hold between two of its lines and still
# be read as one block: a double- or triple-spaced filing sets one or two
# between its street line and its city line. A wider gap is a new block, and
# the city line under it is left alone as a city line on its own is.
# A unit line reading `No. 12` is also how a caption sets a docket number, so
# it is a unit only with the street line and the city line directly beside it,
# never across a blank line.
MAILING_BLOCK_BLANK_LINES = 2
_NUMBER_UNIT_LINE_RE = re.compile(r"[ \t]*+No\b")
_BLOCK_BLANK_LINES = rf"(?:[ \t]*+\r?\n){{0,{MAILING_BLOCK_BLANK_LINES}}}+"

# An address written on one line: what follows a withheld street address or
# box on the same line and is withheld with it (`_address_tail_spans`). Behind
# punctuation and a compass quadrant (`N.E.`), an optional unit and then a
# city, a state and a ZIP code. The unit is a unit word with its designator
# (`Apt B`), any one word with a designator carrying a digit (`Lot 52`,
# `Space 14`: a filer names the unit in more words than the list holds, and
# the digit is what keeps a city's first word out), `#` and a designator, a
# numbered floor (`12th Floor`), or a named postal station (`Capitol
# Station`, which a box at a state capital's courts carries). The tail can
# end mid-sentence, so it is
# read more narrowly than the city line, which owns its whole line: the state
# is a postal code, initials or a name, never any two capitals (`Appeal No.
# CA 12345` set after a street is still a state code's shape, and is taken),
# and a `+4` is set off by a hyphen or the mark a scan reads one as, or by a
# dot with no blank beside it, so a sentence ending on the ZIP code keeps the
# number that opens the next. The ZIP code must end its token; what follows
# it on the line is left, so a sentence that goes on past an address keeps
# its words.
_TAIL_UNIT = (
    rf"(?:(?:{_UNIT_WORDS})\b\.?[ \t]*+#?[ \t]*+[\w-]{{1,8}}"
    r"|\d{1,3}(?:st|nd|rd|th)[ \t]++(?:Floor|Fl|FLOOR)\b\.?"
    r"|[A-Z][A-Za-z]{1,20}[ \t]++(?:Station|STATION)\b"
    r"|[A-Za-z]{1,12}\b\.?[ \t]*+#?[ \t]*+(?=[\w-]{0,7}\d)[\w-]{1,8}"
    r"|#[ \t]*+[\w-]{1,8})"
)
_UNIT_OPENING_RE = re.compile(rf"[ \t]*+{_TAIL_UNIT}(?![\w-])[ \t.,]*+")
_TAIL_ZIP_CODE = r"\d{5}(?:[ \t]?[-'\u2019*][ \t]?\d{4}|\.\d{4})?"
_ADDRESS_TAIL_RE = re.compile(
    r"[ \t.,]*+(?:(?:[NS]\.?[ \t]?[EW]\.?|[NSEW]\.?)(?![\w])[ \t.,]*+)?"
    rf"(?:{_TAIL_UNIT}(?![\w-])[ \t]*+[.,]?[ \t]*+)?"
    rf"{_CITY_WORDS}[ \t]*+,?[ \t]*+"
    rf"(?:(?:{_STATE_CODES})|{_STATE_INITIALS_OR_NAME})[.,]{{0,2}}+"
    rf"[ \t]++{_TAIL_ZIP_CODE}(?![\w-])"
)

# What follows a street line for it to open a mailing block: a "City, State
# ZIP" line directly below it, or below a unit line directly below it, with
# only punctuation and a compass quadrant (`N.E.`) left on the street line.
_BLOCK_TAIL = (
    r"(?=[ \t.,]*+(?:(?:[NS]\.?[ \t]?[EW]\.?|[NSEW]\.?)(?![\w])[ \t.,]*+)?\r?\n"
    rf"(?:{_UNIT_LINE}\r?\n)?{_CITY_LINE})"
)


def _street_pattern(
    suffixes: str, tail: str = "", name: str = r"[A-Z][\w'\u2019.-]{0,40}"
) -> re.Pattern[str]:
    """The street-address shape ending on ``name`` and one of ``suffixes``, then ``tail``.

    The unit's blank runs are possessive, so a ``tail`` that fails does not
    send the match back through every split of a long run of blanks.
    """
    return re.compile(
        r"(?:(?<![\w.-])|(?<=^[.-]))\d[0-9OoIl]{0,5}[A-Za-z]?[ \t]+"
        rf"(?:(?:[A-Z0-9][\w'\u2019.-]{{0,40}}|{_STREET_CONNECTORS})[ \t]+){{0,4}}"
        rf"{_OHIO_REPORTER}(?:{name}|\d{{1,3}}(?:st|nd|rd|th))[ \t]+"
        rf"(?:{suffixes})\b\.?"
        rf"(?:[ \t]*+,?[ \t]*+(?:{_UNIT_WORDS})"
        r"\.?[ \t]*+[\w-]+"
        rf"|[ \t]*+,?[ \t]*+#[ \t]*+[\w-]+)?{tail}",
        re.MULTILINE,
    )


_STREET_RE = _street_pattern(_STREET_SUFFIXES)
_CAPITAL_STREET_RE = _street_pattern(_STREET_CAPITAL_SUFFIXES)
# A street set in capitals past the opening is read only as the first line of
# a mailing block (`_BLOCK_TAIL`): a letter reproduced in an appendix sets its
# addressee's block that way, and a heading set in capitals has no city line
# below it.
_CAPITAL_BLOCK_STREET_RE = _street_pattern(_STREET_CAPITAL_SUFFIXES, _BLOCK_TAIL)
# The three abbreviations the street types leave out, read only as the first
# line of a mailing block (`_BLOCK_TAIL`). The street's name before them is a
# word of two letters or more, so a reporter cite broken before its page
# (`141 S. Ct`) is not read as one.
_SHORT_SUFFIX_STREET_RE = _street_pattern(
    "Dr|Ct|Pl|DR|CT|PL",
    _BLOCK_TAIL,
    name=r"[A-Z][A-Za-z][\w'\u2019.-]{0,39}",
)

# An email address whose `@` the scan lost, which no shape above reads, since
# each anchors on the sign. Two readings, neither needing one.
#
# The first is an address on a mail provider's domain with its local part
# set hard against the provider's name: the `@` read as a letter or two
# (`jdoeOgmail.com`, `jdoeffiyahoo.com`) or dropped (`jdoegmail.com`), the
# dot before the top-level label kept, dropped or read as a comma. It is read
# anywhere in the text (`_signless_email_spans`). The providers are a closed
# list of the mail domains filers sign with whose names prose does not end
# words on; the local part is the run of address characters before the name,
# two or more and sixty-four at most, ending on a letter, a digit or one of
# `_%+-` (a dot there is a web address's subdomain, `mail.yahoo.com`), not
# opening on `www` or a URL's scheme with a mark behind it, and not set behind
# an `@` or a slash. A domain with a slash or an `@` behind it is left.
#
# The second is one word on a line of its own in a contact block
# (`_block_email_spans`): a filer's caption or signature block sets the email
# on its own line under the address and telephone number, and with the line
# above it withheld whole a word ending on `com`, `net` or `org` there is the
# address, whatever the scan made of the rest of it (`jdoe7gmailcom`). The
# line holds one run of address characters of nine or more, with up to two
# marks on either side, and ends on one of the three labels behind a dot, or
# with no dot where the word is twelve characters or longer or holds a digit
# (no word of prose a caption sets alone is either). Above it, past no more
# than `BLOCK_EMAIL_GAP_LINES` lines that are blank or hold only marks (three
# at most), a line must be withheld whole: nothing on it but withheld spans,
# blanks and commas, behind at most a contact label (`Tel.`, `Phone:`). A
# firm's or a court's web address set the same way under a withheld block is
# withheld with it, unless it opens on `www` or a URL's scheme.
_MAIL_PROVIDERS = (
    "gmail|yahoo|hotmail|outlook|icloud|comcast|sbcglobal|bellsouth|ymail|aol|"
    "protonmail|verizon|earthlink|msn"
)
_PROVIDER_DOMAIN_RE = re.compile(rf"(?:{_MAIL_PROVIDERS})[.,]?(?:com|net)(?![\w/@])", re.IGNORECASE)
_SIGNLESS_LOCAL_RE = re.compile(r"[A-Za-z0-9._%+-]{2,65}\Z")
_SIGNLESS_LOCAL_MIN = 2
_SIGNLESS_LOCAL_MAX = 64
_URL_OPENING_RE = re.compile(r"(?:www|https?)(?![A-Za-z0-9])", re.IGNORECASE)
BLOCK_EMAIL_GAP_LINES = 4
_BLOCK_EMAIL_LINE_RE = re.compile(
    r"^[ \t]*+(?:(?:[^\w\s]|_)[ \t]*+){0,2}+"
    r"(?P<num>[A-Za-z0-9][A-Za-z0-9._%+-]{5,60}(?:com|net|org))"
    r"[ \t]*+(?:(?:[^\w\s]|_)[ \t]*+){0,2}+\r?$",
    re.MULTILINE | re.IGNORECASE,
)
_BLOCK_EMAIL_UNDOTTED_MIN = 12
_MARK_LINE_RE = re.compile(r"[ \t]*+(?:(?:[^\w\s]|_)[ \t]*+){0,3}+\r?\Z")
_CONTACT_LABEL_RE = re.compile(
    r"[ \t]*+(?:tel(?:ephone)?|phone|ph|cell|mobile|fax|e-?mail|addr(?:ess)?)"
    r"(?![A-Za-z])[ \t]*+[.:#]{0,2}+[ \t]*+",
    re.IGNORECASE,
)

# Every pattern here, and every value pattern below, is matched against the
# **original** text, and overlapping matches are merged into one withheld span
# before anything is replaced. Running them one after another instead would let
# a shorter match that lands first cut a detail in two — a value ending before
# the unit the street pattern would have taken with it, the fragmented pattern
# stopping at `.co` of `.co.nz` — and leave the remainder outside every later
# pattern's reach. Matched together, what the scrub withholds is a superset of
# what any one pattern would, by construction.
_CONTACT_PATTERNS: tuple[re.Pattern[str], ...] = (
    _EMAIL_RE,
    _FRAGMENTED_EMAIL_RE,
    _SPACED_DOMAIN_EMAIL_RE,
    _GLUED_EMAIL_RE,
    _PHONE_RE,
    _LABELLED_PHONE_RE,
    _LINE_PHONE_RE,
    _PO_BOX_RE,
    _POB_RE,
    _STREET_RE,
    _CAPITAL_STREET_RE,
    _CAPITAL_BLOCK_STREET_RE,
    _SHORT_SUFFIX_STREET_RE,
)

# The shapes a "City, State ZIP" line is withheld below (`_city_line_spans`).
_ADDRESS_PATTERNS: frozenset[re.Pattern[str]] = frozenset(
    {
        _PO_BOX_RE,
        _POB_RE,
        _STREET_RE,
        _CAPITAL_STREET_RE,
        _CAPITAL_BLOCK_STREET_RE,
        _SHORT_SUFFIX_STREET_RE,
    }
)

# The telephone shapes whose letter-for-digit readings are kept honest by a
# count of real digits (`_MIN_PHONE_SHAPE_DIGITS`).
_DIGIT_COUNTED: frozenset[re.Pattern[str]] = frozenset(
    {_PHONE_RE, _LABELLED_PHONE_RE, _LINE_PHONE_RE}
)

# The shapes read on the document's opening alone.
_OPENING_ONLY: frozenset[re.Pattern[str]] = frozenset({_LINE_PHONE_RE, _CAPITAL_STREET_RE})

# The email shapes that cannot match without a sign to anchor on.
_ANCHORED_EMAIL_PATTERNS: frozenset[re.Pattern[str]] = frozenset(
    {_FRAGMENTED_EMAIL_RE, _SPACED_DOMAIN_EMAIL_RE, _GLUED_EMAIL_RE}
)

# The fragmented-email shape needs a sign to anchor on, and its letter-spaced
# prefix is the one part of it whose cost grows with the text rather than with
# the address. A document carrying neither an `@` nor an `(at)` spelling cannot
# hold a match, so the pattern is not run over it at all.
_EMAIL_ANCHOR_RE = re.compile(r"@|[(\[{][ \t]?at[ \t]?[)\]}]", re.IGNORECASE)

# --- The value-keyed pass ---------------------------------------------------
#
# The shapes above find what a contact detail looks like; the docket also says
# what a self-represented side's details *are*. A counsel block carries its
# `Email`, `Phone` and `Address` — upstream's copy of the strings the
# filing's caption and signature block print — so the scrub can look for those
# values themselves, in whatever spelling a scan made of them. Each value is
# reduced to its significant characters (letters and digits, and an email's
# `@`), and the text is searched for that sequence with up to three
# non-alphanumeric characters allowed between any two of them: blanks, stray
# punctuation, and a **line break**. That last is what reaches `name@mail.` /
# `com` split across two lines, which no shape pattern may take. The line
# structure survives anyway, because a withheld span is replaced by the
# placeholder followed by every line break the span held, so the document keeps
# its line count and a reader still sees where each line was.
#
# A value is keyed on only where it carries enough of its own to be specific: an
# email must contain its `@`, a telephone number at least ten digits, and a
# street address at least one digit and eight significant characters. Below
# those floors a value — a bare "General Delivery", a four-digit extension — is
# the kind of string legal prose can repeat, and the shape pass is left to it —
# where the shape pass runs at all: on a docket scrubbed by the value pass alone
# (see `scrub_contact_details`), a value below its floor is not withheld.
#
# An email value is also read where the scan set a blank for its `@`
# (`jdoe example.com` for the docket's `jdoe@example.com`): the local part,
# one to three blanks where the `@` was, then the domain with a dot or a comma
# set hard between each two of its labels (`_blank_at_email_pattern`). No
# shape-pass pattern may read that spelling, since a word, a blank and a
# dotted word is prose as often as an address; keyed on the docket's own
# value it is specific, and it is added, as a pattern of its own beside the
# value's, only where the value has `_MIN_BLANK_AT_EMAIL_CHARS` letters and
# digits or more, two of them before the `@`, and a dotted domain. A scan
# that dropped the `@` and left no blank, set a line break or another mark
# there, or spelled it `at`, is not read.

_VALUE_GAP = r"[\W_]{0,3}"
# Every character a line split reads as a boundary — a page break in OCR text
# and the `\r` of a CRLF included — so a withheld span gives back each of them.
_LINE_BOUNDARIES = frozenset("\n\r\f\v\x1c\x1d\x1e\x85\u2028\u2029")
_VALUE_FIELDS = ("Email", "Phone", "Address")
_MIN_PHONE_DIGITS = 10
_MIN_ADDRESS_CHARS = 8
_MIN_BLANK_AT_EMAIL_CHARS = 8
_MIN_BLANK_AT_LOCAL_CHARS = 2

SCRUB_PASS_SHAPE = "shape"
"""The pass that withholds every contact-detail shape the patterns above name."""

SCRUB_PASS_VALUE = "value"
"""The pass that withholds the self-represented sides' own contact values."""

COUNSEL_SIDES: tuple[str, ...] = ("Petitioner", "Respondent")
"""The payload keys holding a party side's counsel blocks, which the scrubs read."""

OTHER_LIST = "Other"
"""The payload key holding the amicus and other non-party filers' counsel blocks."""

SCRUBBED_LISTS: tuple[str, ...] = (*COUNSEL_SIDES, OTHER_LIST)
"""Every counsel-block list the scrubs read: both party sides, then the ``Other`` list."""


def party_contact_values(payload: Mapping[str, Any], sides: Sequence[str]) -> tuple[str, ...]:
    """The contact values served on the counsel blocks of each of ``sides``.

    Every block's ``Email`` (each address, where the field lists several),
    ``Phone`` and ``Address`` on each named list, in list and block order and
    without repeats — the values the value-keyed pass looks for. The caller
    passes the lists :func:`unrepresented_sides` reads as self-represented, so a
    represented side's counsel is never keyed on. Within a named party side
    every block is read rather than only the self-represented one: a
    represented co-party's counsel loses only professional details, which is
    the trade the trigger already makes. The ``Other`` list is the exception:
    its blocks are unrelated filers rather than co-parties, so only the blocks
    that qualify there — the ones the snapshot scrub withholds — are read, and a
    represented amicus's counsel is never keyed on. A payload serving no block
    on a named list — the CourtListener REST shape — yields nothing, and the
    scrub is then the shape pass alone where it runs one, and nothing on a
    docket scrubbed by the value pass alone.
    """
    values: list[str] = []
    for block in (
        block
        for side in sides
        for block in _served_blocks(payload, side)
        if side != OTHER_LIST or _block_qualifies(block, side)
    ):
        for field in _VALUE_FIELDS:
            value = block.get(field)
            if not isinstance(value, str):
                continue
            # A block can list more than one address in its `Email` field, or
            # more than one number in its `Phone` field; each is a value of its
            # own, since the filing need not print them together.
            if field == "Email":
                parts = re.split(r"[;,\s]+", value)
            elif field == "Phone":
                parts = re.split(r"[;,/]+", value)
            else:
                parts = [value]
            for part in (p.strip() for p in parts):
                if part and part not in values:
                    values.append(part)
    return tuple(values)


# The street-type and unit words a docket's `Address` value and the filing it
# copies may spell differently — the docket "Drive", the cover page "Dr" — each with the
# spellings that name the same type. An address value's street-type word is
# matched as any of its spellings, so the value pass reads the filing's line
# whichever one it chose; a trailing period sits in the gap after it like any
# other punctuation. A spelling here never widens the shape pass: it applies
# to the docket's own value alone, which is specific to the filer by its
# house number and name.
_STREET_TYPE_SPELLINGS: tuple[tuple[str, ...], ...] = (
    ("street", "st"),
    ("avenue", "ave", "av"),
    ("road", "rd"),
    ("boulevard", "blvd"),
    ("lane", "ln"),
    ("drive", "dr"),
    ("court", "ct"),
    ("place", "pl"),
    ("circle", "cir"),
    ("parkway", "pkwy"),
    ("highway", "hwy"),
    ("square", "sq"),
    ("trail", "trl"),
    ("terrace", "ter"),
    ("plaza", "plz"),
    ("apartment", "apt"),
    ("suite", "ste"),
)
_STREET_TYPE_VARIANTS: dict[str, tuple[str, ...]] = {
    spelling: spellings for spellings in _STREET_TYPE_SPELLINGS for spelling in spellings
}
# A run of an address value's significant characters (letters and digits).
_ADDRESS_TOKEN_RE = re.compile(r"[^\W_]+")
# An address value that opens on a post-office box (the words, `Box` alone,
# or the three initials), and the box's own number, its first token carrying
# a digit. The value pass reads such a value under the initials too
# (`POB 4417` for the docket's `P.O. Box 4417`), keyed on the number and not
# on the rest of the value, so a value that goes on to the city is read where
# the filing sets the box on a line of its own. The initials are read plain
# or dotted, in either case, never set apart by a comma or a blank alone; and
# the reading is added only for a number of `_MIN_BOX_NUMBER_CHARS` or more
# letters and digits, the value pass's own floor less one for the two letters
# the abbreviation drops. A box behind an institution's name in the value has
# no such reading.
_BOX_VALUE_RE = re.compile(
    r"[\W_]*+(?i:(?:(?:P[\W_]*+[O0]|Post[\W_]++Office)[\W_]*+)?Box|P[\W_]*+[O0][\W_]*+B)"
    r"(?![A-Za-z])[\W_]*+(?P<number>[^\W_]*\d[^\W_]*(?:-[^\W_]+)*)"
)
_BOX_VALUE_INITIALS = r"p\.?[ \t]?[o0]\.?[ \t]?b\.?"
_MIN_BOX_NUMBER_CHARS = 4


def _address_token_pattern(token: str) -> str:
    """One token of an address value, as the fragment-tolerant run of its characters.

    A street-type word (`_STREET_TYPE_SPELLINGS`) matches any of its spellings.
    """
    spellings = _STREET_TYPE_VARIANTS.get(token.lower(), (token,))
    runs = [_VALUE_GAP.join(re.escape(ch) for ch in spelling) for spelling in spellings]
    return runs[0] if len(runs) == 1 else "(?:" + "|".join(runs) + ")"


def _blank_at_email_pattern(value: str) -> re.Pattern[str] | None:
    """An email value as a scan spells it with a blank for the `@`, or None.

    A pattern of its own beside the value's (`_value_pattern`), never an
    alternative inside it: both are matched over the original text and their
    spans merged, so this reading can only add to what the value's own
    withholds. It reads the local part's letters and digits as the value pass
    reads them, one to three blanks where the `@` was, then the domain's
    labels with a dot or a comma set hard between each two, or a dot behind
    one blank (`example .com`). A blank after the mark is not read, and no
    other mark is: `Jane Doe. Us` and `John Smith, Co-Petitioner` are a
    filer's name in prose. None where the value has more than one `@`, a
    local part under `_MIN_BLANK_AT_LOCAL_CHARS` letters and digits, a domain
    with no dot, or fewer than `_MIN_BLANK_AT_EMAIL_CHARS` letters and digits
    in all: below those a word, a blank and a dotted word is too short to be
    the filer's alone.
    """
    local, at, domain = value.partition("@")
    if not at or "@" in domain:
        return None
    local_chars = [ch for ch in local if ch.isalnum()]
    labels = [[ch for ch in label if ch.isalnum()] for label in domain.split(".")]
    labels = [label for label in labels if label]
    if (
        len(local_chars) < _MIN_BLANK_AT_LOCAL_CHARS
        or len(labels) < 2
        or len(local_chars) + sum(len(label) for label in labels) < _MIN_BLANK_AT_EMAIL_CHARS
    ):
        return None
    run = _VALUE_GAP.join(re.escape(ch) for ch in local_chars)
    dotted = r"(?:[.,]|[ \t]\.)".join(
        _VALUE_GAP.join(re.escape(ch) for ch in label) for label in labels
    )
    return re.compile(
        rf"(?<![A-Za-z0-9]){run}[ \t\xa0]{{1,3}}{dotted}(?![A-Za-z0-9])", re.IGNORECASE
    )


def _value_pattern(value: str) -> re.Pattern[str] | None:
    """The fragment-tolerant pattern for one contact value, or None below its floor."""
    if "@" in value:
        significant = [ch for ch in value if ch.isalnum() or ch == "@"]
        if "@" not in significant or len(significant) < 3:
            return None
    else:
        significant = [ch for ch in value if ch.isalnum()]
        digits = sum(ch.isdigit() for ch in significant)
        if digits == len(significant):
            if digits < _MIN_PHONE_DIGITS:
                return None
        elif not digits or len(significant) < _MIN_ADDRESS_CHARS:
            return None
    if "@" in value or all(ch.isdigit() for ch in significant):
        body = _VALUE_GAP.join(re.escape(ch) for ch in significant)
    else:
        body = _VALUE_GAP.join(_address_token_pattern(t) for t in _ADDRESS_TOKEN_RE.findall(value))
        box = _BOX_VALUE_RE.match(value)
        if box is not None:
            number = [ch for ch in box.group("number") if ch.isalnum()]
            if len(number) >= _MIN_BOX_NUMBER_CHARS:
                digits_run = _VALUE_GAP.join(re.escape(ch) for ch in number)
                body = f"(?:{body}|{_BOX_VALUE_INITIALS}{_VALUE_GAP}{digits_run})"
    if all(ch.isdigit() for ch in significant):
        # A telephone number's parenthesized area code or `+` opens on
        # punctuation the significant characters leave out; take it with the
        # number — and the bracket, bar or lone letter a scan reads that
        # parenthesis as, glued to the area code. Only a digit beside the run
        # makes it a different number, so a letter there is no boundary.
        lead = r"(?:[(+\[{|][ \t]?|(?<![A-Za-z])[A-Za-z](?=\d))?"
        return re.compile(rf"(?<!\d){lead}{body}(?!\d)")
    return re.compile(rf"(?<![A-Za-z0-9]){body}(?![A-Za-z0-9])", re.IGNORECASE)


@dataclass(frozen=True)
class ScrubbedText:
    """Staged text with contact details withheld, how many were, and by which passes.

    ``residuals`` is what :func:`contact_residuals` still finds on the opening
    and closing of the scrubbed text where the shape pass ran — zero where it did not run,
    since the detector's shapes are the shape pass's own question.
    """

    text: str
    replacements: int
    passes: tuple[str, ...] = (SCRUB_PASS_SHAPE,)
    residuals: int = 0

    @property
    def clean(self) -> bool:
        """Whether the scrub left nothing contact-shaped on the opening and closing it checks."""
        return self.residuals == 0


# --- The residual detector -------------------------------------------------
#
# The shape pass is tuned for precision: every pattern above is narrow enough to
# run over a whole filing without deleting legal prose. That makes it the wrong
# instrument for saying the scrub *worked*, because a detail in a spelling it
# does not read is simply absent from its count. So the scrubbed text is read a
# second time, by looser shapes that only **detect**: anything still on the
# opening of the document — the cover page, where a self-represented filer's
# caption sets their address and telephone number — or on its closing, where
# the signature block and a bundled proof of service sit, that is telephone-,
# street-, box- or email-shaped under a wider reading, a postal-code line
# the scrub's city-line shape left below a withheld line, or a state and a ZIP
# code left behind a placeholder on its line. Nothing it finds is
# withheld (the looser shapes would cost legal text the scrub keeps); a document
# with a residual is recorded as **not** contact-scrubbed. A clean reading is a
# claim about those two stretches alone, and only where the shape pass ran: the
# middle of a document is not read, and a document scrubbed by the value pass
# alone is never read by the detector at all.
#
# The wider readings, each a superset of its scrub pattern's where both read:
# a telephone number in any 3-3-4 grouping whose separators are blanks, dots,
# hyphens or a slash, under the same letter-for-digit readings — but never run
# together, since a ten-digit or six-and-four-digit case number reads that way,
# and never with a comma or a parenthesis between the last two groups, which is
# how a reporter citation's pin cite and year read; a street address opening its
# line whose name tokens are lower case (opening the line, because mid-line a
# citation such as "… v. Lane" or "Fla. St." takes the same shape, and without
# the abbreviation `Cir`, which is a circuit), and one ending on `Dr`, `Ct` or
# `Pl` with a "City, State ZIP" line directly below it, which is the only
# reading of a city line on its own that it counts, since the Court's own
# address line is set that way; a state and a ZIP code on a line below a
# withheld line, directly or past the blank lines of a double-spaced block,
# that the scrub's city-line shape does not read (a word
# after the ZIP code, a city in lower case), which below a withheld street or
# box is a mailing block's second line the scrub took the first of, whatever
# the withheld line goes on to behind its placeholder; a state
# and a ZIP code after a placeholder on the placeholder's own line, which is
# the rest of an address written on one line;
# `box` and a number in any case, or a box's three initials and a number in
# any case, with up to three blanks or marks between the initials and a mark,
# a dash or `No.` before the number; and an `@` with two letters or digits on
# one side of it and two letters on the other, a blank allowed on one side
# only (OCR noise sets a lone `@` between single characters), or opening a
# dotted domain whose local part a line break took away, or read as a blank
# behind an email label and its colon. The opening is the first
# `OPENING_WINDOW_CHARS` characters, which holds the cover page and the
# questions presented on every petition shape; the closing is as many at the
# end, not overlapping the opening.


_RESIDUAL_PHONE_RE = re.compile(
    rf"(?<![\w-])(?:{_PHONE_OPEN})?{_PHONE_DIGIT}{{3}}"
    rf"(?:[)\]}}][ \t./-]{{0,3}}|[ \t./-]{{1,3}})"
    rf"{_PHONE_DIGIT}{{3}}[ \t./-]{{1,3}}{_PHONE_DIGIT}{{4}}(?![\w-])"
)
_RESIDUAL_STREET_SUFFIX_WORDS = "|".join(
    word for word in _STREET_SUFFIX_WORDS.split("|") if word != "Cir"
)
_RESIDUAL_STREET_RE = re.compile(
    r"^[^\w\n]{0,3}\d[0-9OoIl]{0,5}[A-Za-z]?[ \t]+"
    r"(?:[A-Za-z][\w'\u2019.-]{0,40}[ \t]+){0,4}"
    rf"{_OHIO_REPORTER}(?:[A-Za-z][\w'\u2019.-]{{0,40}}|\d{{1,3}}(?:st|nd|rd|th))[ \t]+"
    rf"(?:{_RESIDUAL_STREET_SUFFIX_WORDS}|{_RESIDUAL_STREET_SUFFIX_WORDS.upper()})\b",
    re.MULTILINE,
)
# A street line ending on one of the abbreviations the street types leave out
# (`Dr`, `Ct`, `Pl`), with a "City, State ZIP" line directly below it: the
# mailing block the scrub withholds as `_SHORT_SUFFIX_STREET_RE`, with its name
# words in any case.
_RESIDUAL_SHORT_SUFFIX_STREET_RE = re.compile(
    r"^[^\w\n]{0,3}\d[0-9OoIl]{0,5}[A-Za-z]?[ \t]+"
    r"(?:[A-Za-z][\w'\u2019.-]{0,40}[ \t]+){0,4}"
    r"(?:[A-Za-z][A-Za-z][\w'\u2019.-]{0,39}|\d{1,3}(?:st|nd|rd|th))[ \t]+"
    r"(?:Dr|Ct|Pl|DR|CT|PL)\b[^\n]{0,40}+\n"
    rf"{_CITY_LINE}",
    re.MULTILINE,
)
# A postal-code line the scrub left below a line holding a withheld detail
# (whatever the line goes on to behind it, up to a bounded length; a line
# holding several is counted once), or below a unit line
# under one, directly or past the blank lines of a double-spaced block
# (`MAILING_BLOCK_BLANK_LINES`): a state, then a ZIP code as the city line reads it, anywhere
# on a line of bounded length, whatever else the scan set before or after it.
# The state is one of the postal codes, initials, or a name; any two capitals
# would count a reporter (`42 US 12345`). A line the scrub's own city-line
# shape reads is not counted: one of those survives chiefly below a withheld
# telephone number or email, where the scrub leaves it on purpose. The
# placeholder does not say which detail it stands for, so the line below a
# withheld telephone number or email is read too.
# The rest of a line behind a placeholder, of bounded length: what a scan or
# a sentence set after the withheld detail before the line ends.
_LINE_REST = r"[^\n]{0,120}+"
_RESIDUAL_STATE = (
    rf"(?:(?<![A-Za-z])(?:{_STATE_CODES})|[A-Z]\.[ \t]?[A-Z]\."
    rf"|(?<![A-Za-z])(?i:{_STATE_NAMES.replace(' ', r'[ \t]+')}))"
)
_STATE_ZIP_RE = re.compile(rf"{_RESIDUAL_STATE}[.,]{{0,2}}+[ \t]++{_ZIP_CODE}(?![\w-])")
_RESIDUAL_CITY_LINE_RE = re.compile(
    rf"{re.escape(CONTACT_PLACEHOLDER)}"
    rf"{_LINE_REST}\n"
    rf"{_BLOCK_BLANK_LINES}"
    rf"(?:{_UNIT_LINE}\r?\n{_BLOCK_BLANK_LINES})?"
    rf"(?!{_CITY_LINE})"
    rf"[^\n]{{0,80}}?{_RESIDUAL_STATE}[.,]{{0,2}}+[ \t]++"
    rf"{_ZIP_CODE}(?![\w-])[^\n]{{0,40}}+$",
    re.MULTILINE,
)
# A state and a ZIP code left after a placeholder on the same line (no line
# feed between them): the rest of an address written on one line (a unit, a
# city, a state and a ZIP code behind the withheld street) where the scrub's
# one-line tail (`_ADDRESS_TAIL_RE`) did not read it. The state does not
# continue a dotted abbreviation, so a code section cited after a withheld
# detail (`42 U.S.C. 12101`) is not one. A line holding two placeholders
# before the state is counted once; a postal code on a line that also sits
# below a withheld line is counted by both city-line shapes.
_RESIDUAL_LINE_TAIL_RE = re.compile(
    rf"{re.escape(CONTACT_PLACEHOLDER)}"
    rf"[^\n]{{0,80}}?(?<![A-Za-z.]){_RESIDUAL_STATE}[.,]{{0,2}}+[ \t]++{_ZIP_CODE}(?![\w-])"
)
_RESIDUAL_BOX_RE = re.compile(
    r"\bbox[ \t]*#?[ \t]*\d+"
    r"|\bp[ \t.,;:/_-]{0,3}[o0][ \t.,;:/_-]{0,3}b(?![a-z])[ \t\xa0.,;:_-]{0,4}"
    r"(?:(?:no|num|number)\b\.?[ \t\xa0]*)?#?[ \t\xa0]*\d+",
    re.IGNORECASE,
)
_RESIDUAL_EMAIL_RE = re.compile(
    r"[A-Za-z0-9]{2}[ \t]?@[A-Za-z]{2}|[A-Za-z0-9]{2}@[ \t]?[A-Za-z]{2}"
    r"|(?<!\S)@[ \t]?[A-Za-z][\w-]*[ \t]?\.[ \t]?[A-Za-z]"
)
# An address whose `@` the scan read as a blank, counted only where the text
# labels it: `Email` or `E-mail`, `address` after either or not, a colon, and
# then a local part, one to three blanks and a dotted domain ending on one of
# the top-level labels the email shapes read, never opening on `www.`.
# Without the label and its colon the spelling is a word and a web address,
# which prose sets side by side.
_RESIDUAL_LABELLED_EMAIL_RE = re.compile(
    r"(?i:\be-?mail(?:[ \t]+address)?)[ \t]*+:[ \t]*+"
    r"[A-Za-z0-9][A-Za-z0-9._%+-]{1,63}[ \t]{1,3}"
    rf"(?!(?i:www)\.)(?:{_EMAIL_LABEL}\.){{1,4}}(?i:{_EMAIL_TLDS})(?![\w-])"
)

RESIDUAL_SHAPES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("phone", _RESIDUAL_PHONE_RE),
    ("street", _RESIDUAL_STREET_RE),
    ("street", _RESIDUAL_SHORT_SUFFIX_STREET_RE),
    ("city-line", _RESIDUAL_CITY_LINE_RE),
    ("city-line", _RESIDUAL_LINE_TAIL_RE),
    ("box", _RESIDUAL_BOX_RE),
    ("email", _RESIDUAL_EMAIL_RE),
    ("email", _RESIDUAL_LABELLED_EMAIL_RE),
)
"""The residual detector's shapes, by name — what a census may count by."""


def _withheld_span(match: re.Match[str]) -> tuple[int, int]:
    """The span a match withholds: its ``num`` group where it names one, else all of it."""
    return match.span("num") if "num" in match.re.groupindex else match.span()


def _phone_digits_ok(match: re.Match[str]) -> bool:
    """Whether a telephone-shaped match holds enough real digits to be a number."""
    start, end = _withheld_span(match)
    return sum(ch.isdigit() for ch in match.string[start:end]) >= _MIN_PHONE_SHAPE_DIGITS


def residual_shape_matches(
    text: str, start: int = 0, end: int | None = None
) -> list[tuple[str, re.Match[str]]]:
    """Every residual-shaped match in ``text[start:end]``, by shape name, at text offsets."""
    stop = len(text) if end is None else end
    found: list[tuple[str, re.Match[str]]] = []
    for name, pattern in RESIDUAL_SHAPES:
        for match in pattern.finditer(text, start, stop):
            if pattern is _RESIDUAL_PHONE_RE and not _phone_digits_ok(match):
                continue
            found.append((name, match))
    return found


def contact_residual_matches(text: str) -> list[tuple[str, re.Match[str]]]:
    """Every residual-shaped match on the opening or closing of ``text``, by shape name.

    Read over a scrubbed text, this is what the scrub left that still looks
    like a contact detail on the two stretches a filer's own details sit on:
    the opening (``OPENING_WINDOW_CHARS``) and the closing, the same number of
    characters at the end and not overlapping the opening, which holds the
    signature block and a bundled proof of service. See the section comment
    above. The placeholder carries none of the shapes, so withheld spans never
    count.
    """
    closing = max(OPENING_WINDOW_CHARS, len(text) - OPENING_WINDOW_CHARS)
    return residual_shape_matches(text, 0, OPENING_WINDOW_CHARS) + residual_shape_matches(
        text, closing
    )


def contact_residuals(text: str) -> int:
    """How many residual-shaped matches the opening and closing of ``text`` hold."""
    return len(contact_residual_matches(text))


def _merged_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Overlapping match spans merged into the withheld spans they jointly cover."""
    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _city_line_spans(text: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """The "City, State ZIP" lines below a line holding one of ``spans``.

    ``spans`` are the withheld street addresses and boxes. A mailing block's
    second line carries the filer's city and ZIP code, and is withheld with the
    line above it where one of them ends on that line, whatever the line goes
    on to after it: punctuation, a compass quadrant, or the stray characters a
    scan sets behind a street address. Where the block sets its unit on a line
    of its own between the two (`_UNIT_LINE_RE`), the unit line and the city
    line below it are both withheld. A double-spaced filing sets blank lines
    between the lines of its block, so "the line above" is the nearest line
    that is not blank, no more than `MAILING_BLOCK_BLANK_LINES` blank lines
    up; a line of anything else between the two ends the block, a page break's
    form feed included, and a unit line reading `No. 12` is one only with no
    blank line on either side of it, since a caption's docket number is set
    that way. Each is withheld as a span of its own, so the block's lines each
    keep a placeholder rather than one spanning the line break. A city line
    under anything else is left alone, since the Court's own address line is
    set the same way with no street line above it; under a court or clerk
    street address it is withheld like any other, and so is one under a
    sentence that names a street address and runs on to the end of its line.
    """
    found: list[tuple[int, int]] = []

    def holds_withheld(line_start: int, line_end: int) -> bool:
        return any(line_start < end <= line_end for _, end in spans)

    def trimmed(line_start: int, line_end: int) -> tuple[int, int]:
        # A line's leading and trailing blanks stay, as a shape match's do.
        line = text[line_start:line_end]
        lead = len(line) - len(line.lstrip(" \t"))
        return line_start + lead, line_start + len(line.rstrip(" \t\r"))

    def line_above(line_start: int) -> tuple[int, int] | None:
        # The nearest line above that is not blank, within the block's gap.
        for _ in range(MAILING_BLOCK_BLANK_LINES + 1):
            if line_start == 0:
                return None
            above_end = line_start - 1
            above_start = text.rfind("\n", 0, above_end) + 1
            if text[above_start:above_end].strip(" \t\r"):
                return above_start, above_end
            line_start = above_start
        return None

    for match in _CITY_LINE_RE.finditer(text):
        line_start = match.start()
        above = line_above(line_start)
        if above is None:
            continue
        if holds_withheld(*above):
            found.append(trimmed(line_start, line_start + len(match.group())))
        elif _UNIT_LINE_RE.match(text, *above):
            street = line_above(above[0])
            if street is None or not holds_withheld(*street):
                continue
            adjacent = street[1] == above[0] - 1 and above[1] == line_start - 1
            if adjacent or not _NUMBER_UNIT_LINE_RE.match(text, *above):
                found.append(trimmed(*above))
                found.append(trimmed(line_start, line_start + len(match.group())))
    return found


def _city_line_end_spans(text: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """A city, a state and a ZIP code ending the line below a line holding one of ``spans``.

    ``spans`` are the withheld street addresses and boxes. The line below the
    line one of them ends on (the nearest line that is not blank, no more
    than `MAILING_BLOCK_BLANK_LINES` blank lines down) that is no city line
    of its own, but ends on a city, a state and a ZIP code behind other text
    (`_CITY_LINE_END_RE`: a two-column list read across its columns, a
    wrapped address), is withheld from the city to the ZIP code. A city, a state
    and a ZIP code set earlier on that line are withheld as spans of their
    own, and a unit that is all the line holds before the city goes with it,
    so the line then keeps one placeholder. A state and a ZIP code left
    earlier on the line behind a city none of that reads are withheld too
    (`_STATE_ZIP_RE`), so no postal code stays on a line the reading touched.
    """
    found: list[tuple[int, int]] = []
    seen: set[int] = set()
    for _, end in spans:
        line_end = text.find("\n", end)
        below: tuple[int, int] | None = None
        for _ in range(MAILING_BLOCK_BLANK_LINES + 1):
            if line_end == -1 or line_end >= len(text):
                break
            start = line_end + 1
            line_end = text.find("\n", start)
            stop = len(text) if line_end == -1 else line_end
            if text[start:stop].strip(" \t\r"):
                below = (start, stop)
                break
        if below is None or below[0] in seen:
            continue
        seen.add(below[0])
        if _CITY_LINE_RE.match(text, *below):
            continue
        ending = _CITY_LINE_END_RE.search(text, *below)
        if ending is None:
            continue
        line = text[below[0] : below[1]]
        lead = len(line) - len(line.lstrip(" \t"))
        opening = _UNIT_OPENING_RE.match(text, below[0], ending.start())
        if opening is not None and opening.end() == ending.start():
            found.append((below[0] + lead, ending.end("city")))
            continue
        found.append(ending.span("city"))
        found.extend(m.span() for m in _STATE_ZIP_RE.finditer(text, below[0], ending.start()))
        found.extend(m.span() for m in _CITY_ZIP_RE.finditer(text, below[0], ending.start()))
    return found


def _signless_email_spans(text: str) -> list[tuple[int, int]]:
    """Addresses on a mail provider's domain whose `@` the scan lost.

    Each is the provider's domain (`_PROVIDER_DOMAIN_RE`) with the run of
    address characters set hard before it: see the comment on
    `_MAIL_PROVIDERS` for what that run must be. Withheld from the run's
    start to the domain's end.
    """
    found: list[tuple[int, int]] = []
    for match in _PROVIDER_DOMAIN_RE.finditer(text):
        floor = max(0, match.start() - _SIGNLESS_LOCAL_MAX - 1)
        run = _SIGNLESS_LOCAL_RE.search(text, floor, match.start())
        if run is None or len(run.group()) > _SIGNLESS_LOCAL_MAX:
            continue  # no run, or one longer than any local part
        local = run.group().lstrip("._%+-")
        start = match.start() - len(local)
        if len(local) < _SIGNLESS_LOCAL_MIN or local[-1] == ".":
            continue
        if run.start() > 0 and text[run.start() - 1] in "@/":
            continue
        if _URL_OPENING_RE.match(text, start):
            continue
        found.append((start, match.end()))
    return found


def _block_email_spans(text: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """A one-word line ending on a mail domain's label, under a withheld line.

    ``spans`` are the merged withheld spans. See the comment on
    `_MAIL_PROVIDERS`: the word is withheld where, past no more than
    `BLOCK_EMAIL_GAP_LINES` lines that are blank or hold only marks, the
    nearest line above is withheld whole (nothing on it but withheld spans,
    blanks and commas, behind at most a contact label).
    """
    if not spans:
        return []
    starts = [start for start, _ in spans]

    def withheld_whole(line_start: int, line_end: int) -> bool:
        label = _CONTACT_LABEL_RE.match(text, line_start, line_end)
        cursor = line_start if label is None else label.end()
        index = max(0, bisect.bisect_right(starts, line_start) - 1)
        covered = False
        while index < len(spans) and spans[index][0] < line_end:
            start, end = spans[index]
            index += 1
            if end <= cursor:
                continue
            if text[cursor : max(cursor, start)].strip(" \t,\r"):
                return False
            covered = True
            cursor = max(cursor, end)
        return covered and not text[cursor:line_end].strip(" \t,\r")

    found: list[tuple[int, int]] = []
    for match in _BLOCK_EMAIL_LINE_RE.finditer(text):
        word = match.group("num")
        dotted = word[-4] == "."
        if not (
            dotted or len(word) >= _BLOCK_EMAIL_UNDOTTED_MIN or any(ch.isdigit() for ch in word)
        ):
            continue
        if _URL_OPENING_RE.match(word):
            continue
        line_start = match.start()
        for _ in range(BLOCK_EMAIL_GAP_LINES + 1):
            if line_start == 0:
                break
            above_end = line_start - 1
            above_start = text.rfind("\n", 0, above_end) + 1
            if withheld_whole(above_start, above_end):
                found.append(match.span("num"))
                break
            if not _MARK_LINE_RE.match(text, above_start, above_end):
                break
            line_start = above_start
    return found


def _address_tail_spans(text: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """The rest of an address written on one line, behind each of ``spans``.

    ``spans`` are the withheld street addresses and boxes. Where the filing
    sets the whole address on one line, what follows the street on that line
    (an optional unit, then the city, state and ZIP code: `_ADDRESS_TAIL_RE`)
    is withheld with it. Each is returned as one span from the street's start
    to the ZIP code's end, so the line keeps a single placeholder.
    """
    found: list[tuple[int, int]] = []
    for start, end in spans:
        tail = _ADDRESS_TAIL_RE.match(text, end)
        if tail is not None:
            found.append((start, tail.end()))
    return found


def scrub_contact_details(
    text: str, values: tuple[str, ...] = (), *, shape: bool = True
) -> ScrubbedText:
    """Replace every contact detail in ``text`` with the fixed placeholder.

    Two passes, matched together against the original text (see the comment on
    the pattern list for why together). The **value-keyed** pass looks for each
    of ``values`` — the self-represented sides' own contact strings, from
    :func:`party_contact_values` — wherever the text spells it, however a
    scan fragmented it, line breaks included (see the section comment above). It
    runs only where a value clears its floor, and ``passes`` says whether it
    did. ``shape=False`` runs the value pass alone — the caller's choice on a
    docket read as self-represented on its ``Other`` list alone, whose amici's
    own briefs are not staged (the only amicus kinds selected are the United
    States' and a Court-appointed amicus's, each filed by counsel): there the
    staged filings are counsel's, and the shape pass would cost their text its
    misreads of legal prose (a case name led by a street number, a regulation
    number in telephone shape).
    ``passes`` is then ``("value",)``, or empty where no value cleared its floor
    and nothing ran.

    The **shape** pass matches five kinds of detail: an email address in its
    contiguous spelling and as OCR fragments it (a blank beside the `@` or a
    dot, a letter-spaced local part, `(at)` / `(dot)`, a blank inside a domain
    label, a domain whose dot was dropped or misread; and, with the sign
    lost, an address set hard against a mail provider's domain anywhere in
    the text and a one-word line ending on `com`, `net` or `org` under a line
    withheld whole: `_signless_email_spans`, `_block_email_spans`), a North American
    telephone number (with the parenthesis, separator and letter-for-digit
    readings a scan makes, and the blank-separated spelling where a label or a
    line of its own says what it is), a post-office box, and a street address
    (house number, name, street type, and any unit after it), with the "City,
    State ZIP" line below a line holding a withheld street address or
    box (whatever the line goes on to behind it), or below a unit line
    (`Suite 12`) below one, which is then
    withheld too, each read directly below or past the one or two blank lines
    of a double-spaced block — each withheld as a span of its own, so each
    line keeps its placeholder. A city, a state and a ZIP code that end the
    line below a line holding a withheld street address or box, behind other
    text on it (the other column of a list read across its columns), are
    withheld from the city to the ZIP code. Where the address is written on one line, the
    rest of it behind the withheld street address or box (an optional unit,
    then the city, state and ZIP code) is withheld in the same span
    (`_address_tail_spans`).
    Nothing else is a target — a
    docket number, a date, a pin cite and a reporter citation all lack the
    shapes above, which is why the patterns are anchored on what a contact
    detail has and legal prose does not rather than on where in the document it
    sits. No shape pattern's match spans a newline (the `Dr`/`Ct`/`Pl` street
    shape and the capitals street past the opening look past one or two, to
    a unit line and the city line below, but stop at them).

    Overlapping matches from either pass are merged, and each merged span is
    replaced once, by the placeholder followed by every line boundary the span
    held — so ``replacements`` counts withheld spans rather than pattern
    matches, and the document keeps its line count.

    A court or clerk address is scrubbed exactly as a party's is where it is
    written with a street number, and survives where it is not (the Court's own
    cover-page line carries no street number). Separating an institutional
    street address from a personal one would need a directory of court
    addresses, and the simpler rule costs only a line of boilerplate a cell has
    no use for. The same holds one side over: on a pro se docket a filing by the
    other side's represented counsel is scrubbed too, withholding professional
    contact details that were never the concern — acceptable, because the
    alternative is a per-document reading of who signed it.

    **What it does not reach**, stated so the scrub is not read as a covered
    surface: under the shape pass alone, a detail the extractor broke across two
    lines and an email whose local part the scan split mid-word; a telephone
    number written with a slash, with no separators at all, or blank-separated
    with no label beside it; a street name in lower case; a street line ending
    on `Dr`, `Ct` or `Pl` with no "City, State ZIP" line directly below it,
    since those words are a doctor, the court and a plaintiff far more often
    than a street type; a city/state/ZIP line under anything but a withheld
    street address or box, which is left alone because the two-letter state
    and five-digit ZIP shape is also how the Court's own address line is set;
    a city line more than `MAILING_BLOCK_BLANK_LINES` blank lines below a
    withheld street address or box;
    a city line below a withheld one with a word after its ZIP code or its
    city in lower case, and the city, state and ZIP code behind a withheld
    detail on the same line where words stand between the two, the city is
    in lower case or the detail is a telephone number or an email, each of
    which the residual detector counts; a one-line address whose street is
    set in capitals past the opening, which it counts as a street where the
    line opens on it; one whose street ends on `Dr`, `Ct` or `Pl`, whose
    state is two capitals that are no postal code or a code in lower case,
    or whose ZIP code the line break took, none of which it
    counts; a city line whose `+4` is set off by a blank alone, which it
    counts below a withheld line; a city line whose
    state code is in lower case, a city and ZIP code ending the line below a
    withheld address behind other text where the state is two capitals that
    are no postal code, and what stands before a city withheld at the end
    of its line (a suite or box number that wrapped onto it), none of which
    it counts;
    and an incarcerated filer's register number beside an institution name,
    which has no shape at all. The value-keyed pass
    closes the first two for the values the docket serves, and only those: a
    spelling that drops or substitutes a character of a value is still missed
    (save an email's `@` read as a blank, which it reads for a value long
    enough to be specific; with no such value the detector counts that
    spelling behind an email label and its colon alone, and an `@` dropped
    with no blank left, set as a line break or another mark, or spelled
    `at`, is read only by the shape pass's two sign-less readings: on a mail
    provider's domain, or alone on its line under a withheld one), as is a
    detail the docket does not carry. The
    scrub narrows what reaches the ledger; it does not make a filing anonymous.

    Where the shape pass ran, ``residuals`` counts what the looser residual
    detector (:func:`contact_residuals`) still finds on the scrubbed text's
    opening and closing, which is how most of the misses above show up there: a
    caller records a document with a residual as not scrubbed
    (:attr:`ScrubbedText.clean`). A clean result says nothing about the
    middle of the document, and nothing at all where the value pass ran alone.
    """
    keyed = [(v, p) for v, p in ((v, _value_pattern(v)) for v in values) if p is not None]
    patterns = [p for _, p in keyed]
    # An email value's blank-for-`@` spelling, matched beside the value's own
    # pattern so the two can only add to each other.
    patterns += [p for p in (_blank_at_email_pattern(v) for v, _ in keyed) if p is not None]
    # The patterns whose match is a street line a city line can sit below: the
    # street and box shapes, and every value that is neither an email nor a
    # run of telephone digits (a number with a lettered extension counts, which
    # can only widen what is withheld).
    addresses = set(_ADDRESS_PATTERNS) | {
        p for v, p in keyed if "@" not in v and not all(ch.isdigit() for ch in v if ch.isalnum())
    }
    passes = ((SCRUB_PASS_VALUE,) if patterns else ()) + ((SCRUB_PASS_SHAPE,) if shape else ())
    if shape:
        anchored = _EMAIL_ANCHOR_RE.search(text) is not None
        patterns += [p for p in _CONTACT_PATTERNS if anchored or p not in _ANCHORED_EMAIL_PATTERNS]
    matched = [
        (p, _withheld_span(m))
        for p in patterns
        for m in p.finditer(text)
        # An opening-only shape keeps the matches that start on the opening,
        # read over the whole text so a line straddling the window's edge is
        # matched as the line it is, not as its cut.
        if (p not in _OPENING_ONLY or m.start() < OPENING_WINDOW_CHARS)
        and (p not in _DIGIT_COUNTED or _phone_digits_ok(m))
    ]
    withheld = [span for _, span in matched]
    if shape:
        streets = [span for p, span in matched if p in addresses]
        withheld += _city_line_spans(text, streets)
        withheld += _city_line_end_spans(text, streets)
        withheld += _address_tail_spans(text, streets)
        withheld += _signless_email_spans(text)
        withheld += _block_email_spans(text, _merged_spans(withheld))
    spans = _merged_spans(withheld)
    parts: list[str] = []
    cursor = 0
    for start, end in spans:
        parts.append(text[cursor:start])
        breaks = "".join(ch for ch in text[start:end] if ch in _LINE_BOUNDARIES)
        parts.append(CONTACT_PLACEHOLDER + breaks)
        cursor = end
    parts.append(text[cursor:])
    scrubbed = "".join(parts)
    return ScrubbedText(
        text=scrubbed,
        replacements=len(spans),
        passes=passes,
        residuals=contact_residuals(scrubbed) if shape else 0,
    )


# --- Who signed the filing --------------------------------------------------
#
# The docket JSON names, per side, the attorney appearing for each party — and
# a self-represented party is served as its **own** attorney, the same name in
# `PartyName` and `Attorney`. There is no `pro se` string anywhere in the
# upstream record, so that self-naming is the marker, read off a **served**
# block: a block naming no attorney says the same thing, but a payload carrying
# no block on a side at all says nothing about that side, and is read as
# nothing — save the Court's own docket withholding the petitioner key
# outright, which is how it serves a pseudonymous self-represented filer
# (`withholds_petitioner_block`).

# A party is served with suffixes an attorney name never carries — the joinder
# tags a caption uses for a group of petitioners, and an alias clause. Cut the
# name at the first of them so a party and their own attorney compare equal.
_PARTY_SUFFIX_RE = re.compile(r",\s*(?:et\s+al|et\s+ux|et\s+vir|aka|a/k/a)\b.*\Z", re.IGNORECASE)
# Generational suffixes are served on one side and not the other ("Raymond H.
# Pierson" the party, "Raymond H. Pierson II" the attorney), so they are noise
# in the comparison rather than part of the name.
_NAME_TAIL_RE = re.compile(r"[,\s]+(?:jr|sr|i{1,3}|iv|v|vi)\.?\Z", re.IGNORECASE)
# A filer appearing in person on an application or an extraordinary writ is
# often captioned rather than named ("In re Jane Doe", "In the Matter of Jane
# Doe", "Ex parte Jane Doe") while the attorney field carries the bare name, so
# the caption words would otherwise stand in for the first name. Only whole
# leading words are cut, and only ahead of a name, so a name that merely begins
# with the same letters ("Inez") is untouched.
_CAPTION_PREFIX_RE = re.compile(
    r"\A\s*(?:in\s+re|in\s+the\s+matter\s+of|ex\s+parte)\b[\s:.,]*(?=\w)", re.IGNORECASE
)
# An individual filing in their own name — in practice a law professor or a
# retired judge filing as amicus — is served under a title or honorific the
# attorney field leaves off ("Professor Jane Doe", "The Hon. Jane Doe (Ret.)",
# "Jane Doe, Esq.", "Justice Jane Doe (Ret.)", "Professor Emeritus Jane Doe"),
# so the title would otherwise take the first name's place,
# or the tail the last name's. A leading title is cut only where it is a whole
# word followed by a blank and a name, so a name or an organisation that merely
# begins with the same letters ("Drake", "Honda", "Professorial") is untouched,
# and a caption-order surname ("Judge, Mary") is not read as a title.
_TITLE_PREFIX_RE = re.compile(
    r"\A\s*(?:the\s+)?(?:former\s+|retired\s+)?"
    r"(?:hon|honorable|honourable|judge|justice|dr|doctor|prof|professors?"
    r"|law\s+professors?|mr|mrs|ms)\b\.?(?:\s+emerit(?:us|a|i))?\s+(?=\w)",
    re.IGNORECASE,
)
_TITLE_TAIL_RE = re.compile(
    r"[,\s]+(?:\(\s*ret(?:\.|ired)?\s*\)|esq\.?|esquire|ph\.?\s?d\.?|m\.?d\.?)\s*\Z",
    re.IGNORECASE,
)
# A block can name several filers jointly ("Jane Doe and John Roe", "Professors
# Jane Doe, John Roe, and Mary Major") with one of them as the attorney. The
# party name is split on the commas and the whole-word conjunctions between
# them, and each person is compared on their own. Splitting on every comma also
# parts a name from a description served after it ("Jane Doe, APC", "Jane Doe,
# Professor of Law"), so the name is compared on its own there too.
_JOINDER_SPLIT_RE = re.compile(r"\s*,\s*(?:and\s+|&\s*)?|\s+(?:and|&)\s+", re.IGNORECASE)


def _comparable_name(raw: Any) -> frozenset[str]:
    """A party or attorney name reduced to its first and last tokens, unordered.

    Both reductions answer an observed spelling difference, and both err the one
    way this comparison may err — toward reading the two sides as the same
    person, since the opposite reading leaves a self-represented filer's staged
    text unscrubbed. **The middle is dropped** because the two fields are filled
    from different halves of the record and disagree there constantly: over the
    pulled blob at the `2026-09-20` pull stamp, 86 petitioner-side blocks
    carrying a prisoner register number — an incarcerated filer, appearing for
    himself — differ between `PartyName` and `Attorney` by a middle name present
    on one side only, a middle initial against a full middle name, or a middle
    token missing altogether ("Jess Richard Smith" against "Jess R. Smith"), and
    by nothing else. **The order is dropped** because a caption-order spelling
    ("Doe, Jane") against a natural-order one costs the same error for the same
    reason. A leading caption ("In re", "In the Matter of", "Ex parte") is cut
    before either reduction, since the caption words would otherwise take the
    first name's place. What the pair still separates is two different people,
    which is what it is for. Titles and joinders are read around this reduction,
    not inside it (:func:`_name_readings`).
    """
    if not isinstance(raw, str):
        return frozenset()
    name = _CAPTION_PREFIX_RE.sub("", raw)
    name = _PARTY_SUFFIX_RE.sub("", name)
    name = _NAME_TAIL_RE.sub("", name)
    tokens = re.sub(r"[\s.,]+", " ", name).casefold().split()
    return frozenset(tokens[:1] + tokens[-1:])


def _untitled(name: str) -> str:
    """``name`` with leading titles and trailing honorific tails cut, each repeatedly."""
    previous = None
    while previous != name:
        previous = name
        name = _TITLE_PREFIX_RE.sub("", name)
        name = _TITLE_TAIL_RE.sub("", name)
    return name


def _name_readings(raw: Any, *, joinder: bool) -> frozenset[frozenset[str]]:
    """Every reduction of ``raw`` the self-naming comparison may match on.

    Always :func:`_comparable_name` of the name as served, so a pair that
    compared equal on that reduction still does. Beside it, the reduction with
    titles and honorific tails cut (:func:`_untitled`) — or, with ``joinder``,
    which the party side asks and the attorney side does not, the reduction of
    each person the joinder names, each with its own titles cut, and never one
    spanning two of them. An added reading counts only where it keeps two
    distinct tokens, so a lone surname or a stray fragment of a list never
    stands in for a person.
    """
    whole = _comparable_name(raw)
    if not isinstance(raw, str):
        return frozenset({whole})
    name = _untitled(_PARTY_SUFFIX_RE.sub("", _CAPTION_PREFIX_RE.sub("", raw)))
    pieces = _JOINDER_SPLIT_RE.split(name) if joinder else [name]
    added = (_comparable_name(_untitled(piece)) for piece in pieces)
    return frozenset({whole, *(reading for reading in added if len(reading) >= 2)})


def unrepresented_sides(payload: Mapping[str, Any]) -> tuple[str, ...]:
    """The counsel-block lists whose served blocks name nobody but the filer.

    The question both contact scrubs key on, answered from the docket's own
    counsel blocks and only from them, save the one withheld-block reading
    below, which is read off the payload's keys: each of :data:`SCRUBBED_LISTS` — the
    petitioner side, the respondent side and the ``Other`` list — on which some
    served block names nobody to write to but the filer itself, in
    :data:`SCRUBBED_LISTS` order. A list whose blocks all name an attorney who
    is a different person is absent, and so is a list the payload carries no
    block for. The docket is scrubbed where the result is non-empty.

    That last arm is the one worth stating positively: an absent or empty side
    list is **unknown**, not unrepresented. The snapshots key space holds two
    payload shapes, and the other one — a CourtListener REST docket, which
    carries ``docket_entries`` and no counsel blocks anywhere — names nobody
    because it has nowhere to, not because nobody is named. Reading that as
    self-representation would scrub the majority of every cohort on the
    strength of a payload shape, which is a far wider change to what cells read
    than the fact it is trying to act on. The same holds for a respondent who
    has not appeared: a respondent side the payload serves no block for reads
    nothing, and no served block leaves ``Attorney`` blank (see the second arm
    below), so a docket whose opposition has not been filed is not read as
    self-represented on that side. So the scrub fires on
    evidence rather than on the absence of it, and a docket whose counsel the
    corpus does not carry is left exactly as filed.

    One absence is evidence, and it is read as such: a **withheld petitioner
    block** (:func:`withholds_petitioner_block`). A supremecourt.gov docket
    that carries the respondent's counsel key but no ``Petitioner`` key at all
    is the Court leaving a pseudonymous self-represented filer's own block off
    the public record: the docket has a place to name petitioner's counsel
    and names nobody there. That docket reads ``Petitioner``. Key presence is
    what is tested, not a populated list, so the reading errs toward
    scrubbing. With no block
    served there is no served value to key on, so the document scrub is the
    shape pass alone and the staged snapshot has no petitioner block to
    withhold. An empty ``Petitioner`` list is not this case: the key is served,
    and an empty list is read as nothing, as above.

    Three arms make a block qualify, all of them positive readings of a served
    block, and they are the same on either side:

    - **Self-naming.** ``Attorney`` and ``PartyName`` are the same person. The
      docket JSON never says "pro se" — this is upstream's spelling of it, and
      over the pulled blob at the ``2026-09-20`` pull stamp 3,134 of the 16,838
      SCOTUS rows carrying a petitioner-side block are spelled that way.
    - **No attorney named.** The block is served with ``Attorney`` empty or
      absent. No payload stored in the pulled blob spells it this way on
      either side — at the ``2026-09-29`` pull stamp none of the 3,474
      petitioner- and respondent-side blocks across the 3,073 snapshots the
      blob itself holds (the rest live in the per-case content store) leaves
      the field blank; upstream repeats the party's name instead — but a
      block naming nobody is the same fact as a block naming the party, so it
      is read the same.
    - **A prisoner register number.** ``PrisonerId`` on the block is upstream's
      own positive marker for an incarcerated party writing from an institution:
      the population whose filings carry a personal address most reliably, and
      whose two name fields agree on it least. Taken whatever the attorney field
      says, so the small number of incarcerated parties who do have counsel are
      scrubbed too — that costs the counsel's professional details and nothing
      else, which is the trade this predicate already makes.

    Read off the **payload** rather than the corpus row, because that is what
    provisioning has in hand under every backend — the casestore source serves a
    case's snapshot and documents and no row at all — and because the payload is
    what the cell itself reads. On a placed cell the blocks read are whichever
    the placement served: point-in-time on a ``dated`` snapshot, as at the pull
    on a ``truncated`` one, since the counsel blocks are undated and survive the
    cut.

    Any one qualifying block is enough for its side — a docket carrying a
    represented co-petitioner beside a self-represented one still stages that
    filer's details, so the scrub runs.

    The ``Other`` list — amici and other non-party filers — is read too, last
    in :data:`SCRUBBED_LISTS` order, on the first two arms only. An amicus
    served as its own attorney (in practice an individual lawyer, law
    professor or retired judge) is served exactly as a self-represented party
    is, and withholding its contact keys costs a cell nothing. The name
    comparison is the party sides' own, and it reads through the shapes amici
    are served under: a leading title or honorific ("Professor", "Hon.",
    "Dr.") and a trailing one ("(Ret.)", "Esq.") are cut, and a joinder
    ("Jane Doe and John Roe", "Professors Jane Doe, John Roe and Mary Major")
    is compared person by person, so the block qualifies where its attorney is
    any one of the people it names (see :func:`_name_readings`). The
    register-number arm is not
    asked there, because ``PrisonerId`` on an ``Other`` block is not a register
    number: over the pulled blob at the ``2026-09-29`` pull stamp every one of
    the 7 populated values on that list is an address-shaped string or a
    phrase, each on an organisation served with separate counsel, while every
    petitioner-side value is a register number. Read there, the arm would take
    a represented organisation for an incarcerated filer.
    """
    return tuple(
        side
        for side in SCRUBBED_LISTS
        if any(_block_qualifies(block, side) for block in _served_blocks(payload, side))
        or (side == "Petitioner" and withholds_petitioner_block(payload))
    )


def withholds_petitioner_block(payload: Mapping[str, Any]) -> bool:
    """Whether a supremecourt.gov docket serves its counsel lists but withholds the petitioner's.

    Three facts, all read off which keys the payload carries and never off
    their values: it is the Court's own docket shape (``ProceedingsandOrder``,
    the key that tells a supremecourt.gov payload from a CourtListener REST
    one, which carries ``docket_entries`` instead); it carries the respondent
    side's counsel key (``Respondent``, or its ``AttorneyHeaderRespondent``
    heading), so the Court published a counsel section for this docket; and it
    carries **no** ``Petitioner`` key. Presence alone is tested, so an empty
    ``Respondent`` list or ``ProceedingsandOrder`` list still reads True: the
    error that admits is an over-scrub, which costs counsel's professional
    details, never a filer's own.
    That is how the Court serves a pseudonymous self-represented petitioner: the
    filer's block, which would name the filer as its own attorney, is left off,
    and every other part of the docket is served as usual. A docket with
    counsel names petitioner's counsel there. A ``Petitioner`` key served empty
    or malformed is not this shape and reads False.
    """
    return (
        "ProceedingsandOrder" in payload
        and ("Respondent" in payload or "AttorneyHeaderRespondent" in payload)
        and "Petitioner" not in payload
    )


def _served_blocks(payload: Mapping[str, Any], side: str) -> list[Mapping[str, Any]]:
    """The counsel blocks ``payload`` serves under ``side``, malformed entries dropped."""
    served = payload.get(side)
    if not isinstance(served, list):
        return []
    return [block for block in served if isinstance(block, Mapping)]


def _block_qualifies(block: Mapping[str, Any], side: str) -> bool:
    """Whether one block on ``side`` reads as self-represented, with that list's arms."""
    return _block_names_nobody_else(block, register_number_arm=side != OTHER_LIST)


def _block_names_nobody_else(block: Mapping[str, Any], *, register_number_arm: bool) -> bool:
    """Whether one counsel block names nobody but its party.

    ``register_number_arm`` asks the prisoner register-number arm; it is off on
    the ``Other`` list, where ``PrisonerId`` is not a register number (see
    :func:`unrepresented_sides`).
    """
    if register_number_arm and str(block.get("PrisonerId") or "").strip():
        return True
    if not _comparable_name(block.get("Attorney")):
        return True
    attorney = _name_readings(block.get("Attorney"), joinder=False)
    return not attorney.isdisjoint(_name_readings(block.get("PartyName"), joinder=True))


# --- The staged snapshot's counsel blocks -----------------------------------
#
# The snapshot staged beside the documents is the upstream payload, and on a
# docket the scrub above runs over, a self-represented filer's counsel block —
# petitioner side, respondent side or the `Other` list of amici — carries the
# filer's own contact details as labelled keys — a more quotable form of what
# the documents' signature blocks print, plus a prisoner register number no
# shape could match. The same withholding is applied to that copy: on every
# block of any of those lists that names nobody but the filer (the block-level
# half of the predicate above, with that list's arms), each populated contact
# key is replaced by the fixed placeholder.
#
# What is kept is what anything downstream reads. `PartyName` and `Attorney`
# stay, since the predicate itself compares them and a cell names the party
# from them. `State` stays: a two-letter state names no one. `Title` is
# withheld with the contact keys: nothing reads it, and on a self-represented
# block it is free text that can carry an inmate number upstream filed there
# rather than under `PrisonerId`. `PrisonerId` keeps
# its **presence** — the populated value becomes a fixed marker rather than
# being blanked — because a register number on the block is upstream's own
# marker for an incarcerated filer, which the predicate's third arm reads and a
# cell may reason from; only the number itself, the personal datum, is
# withheld. On the `Other` list the key holds no register number, so a
# populated one on a qualifying block there is withheld with the contact
# placeholder rather than marked. An empty key stays empty, so absence still
# reads as absence.

SNAPSHOT_CONTACT_FIELDS: tuple[str, ...] = ("Address", "City", "Zip", "Phone", "Email", "Title")
"""The counsel-block keys whose populated values the staged snapshot withholds."""

REGISTER_NUMBER_WITHHELD = "[register number withheld]"
"""The fixed marker a withheld ``PrisonerId`` carries, keeping its presence."""


@dataclass(frozen=True)
class ScrubbedSnapshot:
    """A staged snapshot with self-represented filers' contact keys withheld."""

    payload: dict[str, Any]
    blocks: int
    fields: int


def scrub_snapshot_contacts(payload: Mapping[str, Any]) -> ScrubbedSnapshot:
    """``payload`` with each self-represented block's contacts withheld.

    Returns a copy: the caller's payload — the one the trigger, the cell context
    and the document scrub read — is never mutated. Only the counsel-block lists
    (:data:`SCRUBBED_LISTS`: both party sides and the ``Other`` list) are
    rebuilt, and within them only a qualifying block is a new object; every
    other key and block — a represented party's counsel, a represented amicus —
    is the object the payload served. ``blocks`` counts the blocks that had
    anything withheld and ``fields`` the values withheld, the register number
    included. A payload serving no counsel block is returned as an equal copy
    with both counts zero. The staged payload is a fixed point — scrubbing it
    again changes nothing, since the kept name fields and the register number's
    marker keep each block qualifying and the placeholders are what a second
    pass would write — but the counts are meant for a payload as served: run
    over an already-scrubbed copy they would count the placeholders again.

    The selection is the block-level predicate's, with each list's arms, so a
    party-side block carrying a register number is scrubbed whatever its
    ``Attorney`` says — the few counselled incarcerated parties lose their
    counsel's professional details, the trade the document scrub already makes.
    An ``Other`` block qualifies only by naming nobody but its filer, since the
    register-number arm is not asked there; a populated ``PrisonerId`` on a
    qualifying one is withheld with the contact placeholder.
    """
    staged = dict(payload)
    touched = 0
    withheld = 0
    for side in SCRUBBED_LISTS:
        served = payload.get(side)
        if not isinstance(served, list):
            continue
        # On the `Other` list `PrisonerId` is not a register number, so a
        # populated one there is withheld as the free text it is, not marked.
        prisoner_marker = REGISTER_NUMBER_WITHHELD if side != OTHER_LIST else CONTACT_PLACEHOLDER
        rebuilt: list[Any] = []
        for block in served:
            if not isinstance(block, Mapping) or not _block_qualifies(block, side):
                rebuilt.append(block)
                continue
            staged_block = dict(block)
            count = 0
            for field in SNAPSHOT_CONTACT_FIELDS:
                if str(staged_block.get(field) or "").strip():
                    staged_block[field] = CONTACT_PLACEHOLDER
                    count += 1
            if str(staged_block.get("PrisonerId") or "").strip():
                staged_block["PrisonerId"] = prisoner_marker
                count += 1
            touched += 1 if count else 0
            withheld += count
            rebuilt.append(staged_block)
        staged[side] = rebuilt
    return ScrubbedSnapshot(payload=staged, blocks=touched, fields=withheld)


def _is_toc_capture(capture: str) -> bool:
    """Whether a raw capture is a table-of-contents entry rather than a QP body.

    Both alignments a TOC uses — leader dots, and blanks to a flush-right folio
    (see the two regexes). Read the *raw* capture, before stripping: the blank
    run is the space form's evidence.
    """
    return bool(_QP_TOC_RE.search(capture) or _QP_TOC_SPACES_RE.match(capture))


def _is_heading_match(text: str, match: re.Match[str]) -> bool:
    """Whether an end-heading match is set as a heading rather than said in prose.

    Two ways a petition sets one, and the test takes either. **All caps** counts
    wherever it lands, since nothing in a question body shouts a front-matter
    heading's exact words. **Otherwise the match must open its line** — the
    position a heading occupies, past any enumerator the front matter is
    numbered with (:data:`_QP_HEADING_ENUMERATOR_RE`) — and then be set in title
    case, follow a roman numeral, or stand alone on the line with a capital
    first letter. Position alone cannot separate "Opinions Below" the heading
    from a sentence that opens on the same words, since extracted line breaks
    fall wherever the PDF put them, and case alone cannot either; a heading in
    sentence case ("Table of contents") still shows itself by having the line to
    itself. The caption and a filing's title take the stricter reading
    :data:`_QP_CAPTION_RE` describes.
    """
    span = match.group()
    if span == span.upper():
        return True
    line_start = text.rfind("\n", 0, match.start()) + 1
    prefix = text[line_start : match.start()]
    line_end = text.find("\n", match.end())
    alone = not text[match.end() : len(text) if line_end == -1 else line_end].strip()
    if _QP_CAPTION_RE.fullmatch(span):
        return not prefix.strip() and bool(_QP_TITLE_CASE_RE.fullmatch(span))
    if not _QP_HEADING_ENUMERATOR_RE.fullmatch(prefix):
        return False  # said mid-sentence: "the opinion below", "the related cases"
    if _QP_FILING_TITLE_RE.fullmatch(span):
        return alone
    if _QP_TITLE_CASE_RE.fullmatch(span) or _QP_ROMAN_ENUMERATOR_RE.fullmatch(prefix):
        return True
    return alone and span[:1].isupper()


def _opens_as_heading(text: str, match: re.Match[str]) -> bool:
    """Whether a QUESTIONS PRESENTED start is set as a heading, not said in prose.

    All caps, or opening its line past any enumerator — the two ways
    :func:`_is_heading_match` reads a heading's position, without its case test,
    since the start phrase is never ordinary title-case prose.
    """
    span = match.group()
    if span == span.upper():
        return True
    line_start = text.rfind("\n", 0, match.start()) + 1
    return bool(_QP_HEADING_ENUMERATOR_RE.fullmatch(text[line_start : match.start()]))


def _is_toc_entry(text: str, match: re.Match[str]) -> bool:
    """Whether a QUESTIONS PRESENTED match inside a section is a contents line.

    The rest of its line read as a capture (:func:`_is_toc_capture`): leader
    dots, or blanks to a folio. A petition that sets its contents page straight
    after the questions, with no contents heading the extraction kept, shows the
    page by this entry alone. Only the entry ends the section: the same words
    also head a questions page's continuation ("Questions Presented —
    Continued") and the line that introduces the questions themselves
    ("The questions presented are:"), and neither is a contents line.
    """
    line_end = text.find("\n", match.end())
    line_end = len(text) if line_end == -1 else line_end
    return _is_toc_capture(text[match.end() : line_end + 1])


def _qp_section_end(rest: str, *, contents_entry_ends: bool) -> int | None:
    """Where the questions-presented section ends in ``rest``, or ``None``.

    The first end-heading match that is set as a heading
    (:func:`_is_heading_match`), or, where ``contents_entry_ends``, the first
    contents entry for the section itself (:func:`_is_toc_entry`), whichever
    comes first. The caller allows the entry only under a start set as a
    heading: a start on prose ("raises the question presented by ...") must run
    on into the contents page and be discarded as a TOC capture, not stop short
    of it and store the prose as the question. The vocabulary is
    matched case-insensitively —
    it has to be, since pypdf recovers a small-caps heading in whatever case the
    font stored — and several of its alternatives are also ordinary English:
    "the opinion below", "corporate disclosure", "related proceedings", "in the
    Supreme Court". Taking the first match outright therefore cuts a question
    short at the phrase inside it; walking on to the first match that is *set*
    as a heading keeps prose out of the terminator. A heading the extraction
    flattens past recognition costs an over-capture — the section runs to the
    next heading, or to the length cap — never a fragment, which is the failure
    that matters. An enumerated heading ends the section at its line's start,
    so the numeral ("II.") stays out of the questions.
    """
    heading = next((m for m in _QP_END_RE.finditer(rest) if _is_heading_match(rest, m)), None)
    entry = (
        next((m for m in _QP_START_RE.finditer(rest) if _is_toc_entry(rest, m)), None)
        if contents_entry_ends
        else None
    )
    ends = [m for m in (heading, entry) if m is not None]
    if not ends:
        return None
    first = min(ends, key=lambda m: m.start())
    line_start = rest.rfind("\n", 0, first.start()) + 1
    if _QP_HEADING_ENUMERATOR_RE.fullmatch(rest[line_start : first.start()]):
        return line_start
    return first.start()


def extract_questions_presented(petition_text: str) -> str | None:
    """The questions-presented section of a petition's text.

    Petitions front the QP page (Rule 14.1(a)), so the section runs from the
    QUESTION(S) PRESENTED heading to the next standard front-matter heading.
    But a petition's own table of contents lists that heading too, and matching
    the TOC entry captures the TOC lines instead of the questions — so scan
    *every* occurrence and return the first capture that reads as a question
    body: not a TOC entry (:func:`_is_toc_capture`), and at least
    :data:`_QP_MIN_CHARS` long, the floor below which a capture is a
    front-matter crumb. Length-capped at the other end too: a runaway match
    means the end-heading regex missed, and a 4-page "question" would only bury
    the signal it exists to surface.

    Three results, and the third is the point of the distinction: the section
    when one survives; ``None`` when the petition names no QUESTION(S) PRESENTED
    heading at all (nothing to derive, so no row is stored); and the **empty
    string** when the heading is there but no capture under it is usable — a
    degraded extraction, stored as an empty-text row so the documents manifest's
    ``empty_text`` flag labels it exactly as it labels a scanned filing with no
    text layer. A fragment stored as text reads to every downstream consumer as
    the questions this case presents.
    """
    return _extract_questions_presented(petition_text)[0]


def questions_presented_capped(petition_text: str) -> bool:
    """Whether the section :func:`extract_questions_presented` returns was cut at the cap.

    True where the section ran on past :data:`_QP_MAX_CHARS` — no end heading
    within reach, or a terminated section that long — so the stored text ends
    mid-question and its row is marked ``truncated``.
    """
    return _extract_questions_presented(petition_text)[1]


def _extract_questions_presented(petition_text: str) -> tuple[str | None, bool]:
    """The section and whether it was cut at the cap; see :func:`extract_questions_presented`.

    The extractor's unread-run notes are taken out first: a run that starts
    inside the section would otherwise leave the pipeline's line among the
    questions.
    """
    petition_text = strip_unread_notes(petition_text)
    heading_seen = False
    for start in _qp_starts(petition_text):
        heading_seen = True
        rest = petition_text[start.end() :]
        end = _qp_section_end(rest, contents_entry_ends=_opens_as_heading(petition_text, start))
        capped = end is None and len(rest) > _QP_MAX_CHARS
        capture = rest[:end] if end is not None else rest[:_QP_MAX_CHARS]
        if _is_toc_capture(capture):
            continue  # a TOC entry, dotted or space-aligned — not the questions body
        section = _QP_TRAILING_FOLIO_RE.sub("", capture.rstrip()).strip()
        if len(section) < _QP_MIN_CHARS:
            continue  # an empty capture or a front-matter crumb
        return section[:_QP_MAX_CHARS], capped or len(section) > _QP_MAX_CHARS
    return ("" if heading_seen else None), False


def _qp_starts(petition_text: str) -> list[re.Match[str]]:
    """Every place a questions-presented section may open, in text order.

    The QUESTION(S) PRESENTED phrase wherever it falls, as the scan has always
    read it, plus a "Questions to/for Review" heading where it stands alone on
    its line. :func:`_is_heading_match` is the wrong test here: its all-caps
    branch holds for an end heading, whose words no question body shouts, but an
    argument heading does shout these, and a title-case sentence can open a line
    on them. An alternative heading overlapping a start already taken is dropped.
    """
    starts = list(_QP_START_RE.finditer(petition_text))
    taken = [(m.start(), m.end()) for m in starts]
    for match in _QP_REVIEW_HEADING_RE.finditer(petition_text):
        line_start = petition_text.rfind("\n", 0, match.start()) + 1
        line_end = petition_text.find("\n", match.end())
        line_end = len(petition_text) if line_end == -1 else line_end
        if petition_text[line_start : match.start()].strip():
            continue
        if petition_text[match.end() : line_end].strip():
            continue
        if any(a < match.end() and match.start() < b for a, b in taken):
            continue
        starts.append(match)
    return sorted(starts, key=lambda m: m.start())


# The ways a selected document produces no stored row. A missing document is an
# expected condition here (the upstream link window is a rolling one), which is
# exactly why the skips have to be *recorded*: undifferentiated, a link the
# upstream did not serve and a transport failure leave the same trace — none —
# and the population that reaches prediction with no petition is then a count
# with no route attached to it. The reasons are kept apart because their repairs
# differ: a transport failure is worth re-attempting on the same URL, and a link
# that was not served is worth chasing to a different one.
FETCH_LOSS_HTTP_ERROR = "http-error"
FETCH_LOSS_UNAVAILABLE = "unavailable"
# The link was not HTTPS on the Court's own host — the `DocumentUrl` itself, or
# a redirect it answered with — and the client refused it unrequested
# (`supremecourt.OffHostFetch`). Apart from `http-error` because it is not an
# upstream failing to serve and no re-attempt repairs it — it is a document that
# would have been filed as evidence with bytes from another origin, so a single
# occurrence is worth a maintainer's reading where a transport failure is
# routine.
FETCH_LOSS_OFF_HOST = "off-host"
FETCH_LOSS_BIO_EMPTY = "bio-empty"
# The partial of `bio-empty`, and the outcome the three per-document reasons
# above cannot express. A multi-respondent case whose opposition briefs were all
# selected and only *some* fetched still stores a `brief-in-opposition` row, and
# the per-brief reason that shortened it — one `unavailable` or `http-error`
# among however many the pass recorded — cannot say the row it shortened was
# stored anyway. That is a different outcome from a document lost outright: the
# case ends the pass holding an opposition a reader takes for the whole of it,
# and the stored row is byte-indistinguishable from a genuine lone respondent's
# except for the per-brief header a partial keeps
# (:func:`_combine_documents`). Recorded per case, with the selected and
# fetched counts in the detail, so the shortfall is attributable rather than
# inferred from a header count after the fact.
FETCH_LOSS_BIO_PARTIAL = "bio-partial"
# The last reason is one step earlier than the five above, and it is the one
# loss they cannot see: they are raised inside the loops over
# `select_documents`' output, so a docket the pass was *asked* to fetch for and
# selected nothing on leaves no trace among them — and a case that reaches
# prediction with no document then looks exactly like a case that was never
# provisioned. Recorded per case, at the one place that knows selection came
# back empty.
FETCH_LOSS_NOT_SELECTED = "not-selected"
# What `not-selected` names in the log line's kind slot. Not a stored kind:
# selection produced no kind at all, so the line names the role the case ends
# without rather than a document that was chosen and then lost.
_NOT_SELECTED_KIND = "the primary document"


@dataclass(frozen=True)
class DocumentFetchLosses:
    """What a fetch pass lost, by reason — documents for three of them, cases for three.

    ``http_error`` is a transport failure the client's own retry did not clear;
    ``unavailable`` an upstream 404 (:meth:`SupremeCourtClient.get_document`
    returns ``None``) — the rolling-window miss; ``off_host`` a link that was not
    HTTPS on the Court's own host, or was redirected off it, refused unrequested;
    ``bio_empty`` a case whose opposition briefs were all selected and none
    fetched, so the combined ``brief-in-opposition`` row was never built; and
    ``bio_partial`` its partial — a case whose opposition briefs were all
    selected and only some fetched, so a row *was* stored and it carries less
    than the docket's opposition. Those five are post-selection.
    ``not_selected`` is the pre-selection one: a case
    whose docket JSON nominated no document at all, so nothing was ever attempted
    for it — the class an upstream that posts no PDF (a Rule 34.6 paper filing)
    and a selector with no arm for the filing type both land in, and the reason
    the others cannot see either. The last three count *cases*, not documents, and
    neither ``bio_empty`` nor ``bio_partial`` partitions the three above them: the
    per-brief failures that emptied or shortened the group — an off-host link
    among them — are counted there as
    well. ``not_selected`` is disjoint from all five by construction — nothing
    was selected, so nothing could fail. ``bio_empty`` and ``bio_partial`` are
    disjoint from each other, since they name the two sides of the same test.
    All three case counts are per *attempt*, not
    per distinct case: a docket the poller reaches twice in one process counts
    twice, which is the reading a pass-level record wants and the run log shows.
    """

    http_error: int = 0
    unavailable: int = 0
    off_host: int = 0
    bio_empty: int = 0
    bio_partial: int = 0
    not_selected: int = 0

    @property
    def records(self) -> int:
        """How many losses were recorded — a record count, not a document count.

        Named for what it sums, because the fields do not share a unit: the three
        fetch reasons count documents while ``bio_empty``, ``bio_partial`` and
        ``not_selected`` count cases, so a "total documents lost" reading of it
        would double-count every case whose opposition failed in whole or in part
        and over-count
        every case that selected nothing. What it is good for is the only
        question that needs one number: whether this pass lost anything at all.
        """
        return (
            self.http_error
            + self.unavailable
            + self.off_host
            + self.bio_empty
            + self.bio_partial
            + self.not_selected
        )

    @property
    def by_reason(self) -> dict[str, int]:
        """The same counts keyed by the reason strings, zero-filled, in field order.

        The single rendering of this record, so the lanes that report it cannot
        list different reasons: the document back-fill's ledger and the live
        window's loss block both read it here, and a reason added to the
        dataclass reaches both surfaces or neither. Zero-filled and always
        present, because an unlisted reason reads as an omitted one rather than
        as a zero.
        """
        return {
            FETCH_LOSS_HTTP_ERROR: self.http_error,
            FETCH_LOSS_UNAVAILABLE: self.unavailable,
            FETCH_LOSS_OFF_HOST: self.off_host,
            FETCH_LOSS_BIO_EMPTY: self.bio_empty,
            FETCH_LOSS_BIO_PARTIAL: self.bio_partial,
            FETCH_LOSS_NOT_SELECTED: self.not_selected,
        }


# Process-wide and monotonic within a run, read through `document_fetch_losses`.
# The fetch path is serial by construction — `provision_documents` is called
# from the live poller's own sequential walk, and nothing here rides the
# read-side prefetch pool — so the counter needs no lock.
_fetch_losses: Counter[str] = Counter()


def one_log_line(text: str) -> str:
    """``text`` with anything unprintable blanked, so one record is one line.

    Upstream URL text reaches the run log by several routes and has passed no
    parser on any of them: a newline in it would put whatever follows on its own
    line, where a line beginning ``::`` is a command the runner obeys. Shared so
    that every lane logging such a string defends the same way.
    """
    return "".join(char if char.isprintable() else " " for char in text)


def _record_fetch_loss(reason: str, case_id: str, kind: str, detail: str) -> None:
    """Count one dropped document and say so in the run log.

    Both halves matter and neither replaces the other: the counter is what a
    caller in the same process can assert on, and the warning is what survives
    into the run log of an ephemeral runner, where nothing reads a counter. The
    level is ``warning`` even for the expected 404, because the default root
    configuration discards anything below it and a silently discarded record is
    the condition this exists to end.

    ``detail`` is usually a document URL, so it is logged through
    :func:`one_log_line`: one record stays one line whatever upstream put in the
    string.
    """
    _fetch_losses[reason] += 1
    logger.warning(
        "documents: dropped %s for %s (%s): %s", kind, case_id, reason, one_log_line(detail)
    )


def document_fetch_losses() -> DocumentFetchLosses:
    """What this process has recorded, since start or the last reset.

    Nothing in the pipeline resets it: the poller's whole run is the unit a
    reader wants, and the run log carries the per-document detail either way.
    :func:`reset_document_fetch_losses` exists for a caller that wants one
    pass's record read apart from another's.
    """
    return DocumentFetchLosses(
        http_error=_fetch_losses[FETCH_LOSS_HTTP_ERROR],
        unavailable=_fetch_losses[FETCH_LOSS_UNAVAILABLE],
        off_host=_fetch_losses[FETCH_LOSS_OFF_HOST],
        bio_empty=_fetch_losses[FETCH_LOSS_BIO_EMPTY],
        bio_partial=_fetch_losses[FETCH_LOSS_BIO_PARTIAL],
        not_selected=_fetch_losses[FETCH_LOSS_NOT_SELECTED],
    )


def reset_document_fetch_losses() -> None:
    """Zero the counter, so one pass's record is not read over another's."""
    _fetch_losses.clear()


def _earliest_entry_date(refs: list[DocumentRef]) -> str | None:
    """The verbatim ``entry_date`` of the earliest of ``refs``, or ``None``.

    Verbatim rather than normalized, because :class:`corpus.CaseDocument` stores
    the proceedings entry's own date string and every reader parses it back
    through the one strict parse (:func:`cert_signals.entry_date`) — writing a
    normalized spelling here would make a combined row's date the only one in the
    corpus that is not the docket's own.

    Ordered by that same strict parse, not by the string: the dates read as
    "Jun 01 2026", which sorts alphabetically into an order the calendar does not
    have. A ref whose date does not parse cannot be ordered, so it is not a
    candidate for the minimum; where none of them parse, the first ref carrying
    any date string at all is returned, and where not even that exists ``None``
    — both of which place the row on ``fetched_at`` downstream, exactly as an
    unparseable single-brief row is placed.
    """
    parsed = [
        (filed, ref.entry_date)
        for ref in refs
        if (filed := _parse_entry_date(ref.entry_date)) is not None
    ]
    if parsed:
        return min(parsed, key=lambda pair: pair[0])[1]
    return next((ref.entry_date for ref in refs if ref.entry_date), None)


def _latest_entry_date(refs: list[DocumentRef]) -> str | None:
    """The verbatim ``entry_date`` of the latest of ``refs``, or ``None``.

    The dating ``supplemental-brief`` and ``party-letter`` take (:func:`_combine_documents`),
    under the same strict parse as :func:`_earliest_entry_date`. ``None`` as soon
    as any ref's date does not parse, rather than the latest of those that do:
    an unplaceable constituent could be the latest, and ``None`` places the row
    on ``fetched_at`` downstream, which no constituent can postdate.
    """
    parsed: list[tuple[date, str | None]] = []
    for ref in refs:
        filed = _parse_entry_date(ref.entry_date)
        if filed is None:
            return None
        parsed.append((filed, ref.entry_date))
    if not parsed:
        return None
    return max(parsed, key=lambda pair: pair[0])[1]


def combined_set_key(refs: Sequence[DocumentRef]) -> str:
    """The stored ``url`` of a combined row (:data:`COMBINED_KINDS`) over ``refs``.

    The canonical join of the filings' links, sorted, so the key names the *set*
    whatever docket order it was read in, and a single filing joins to its own
    link. The one spelling of the key: the fetch writes it, the fetch's own
    idempotency test compares against it, and the freshness check
    (:func:`unheld_document_kinds`) does too.
    """
    return BIO_URL_JOIN.join(sorted(ref.url for ref in refs))


# The per-filing header :func:`_combine_documents` writes above each
# constituent of a multi-filing combined row, on a line of its own, and the
# label it falls back to where the docket entry carries no text.
_COMBINED_HEADINGS: Mapping[str, str] = {
    KIND_BRIEF_IN_OPPOSITION: "Brief in opposition",
    KIND_CERT_REPLY: "Reply of petitioner",
    KIND_BRIEF_IN_SUPPORT: "Brief of respondent in support",
    KIND_SUPPLEMENTAL_BRIEF: "Supplemental brief",
    KIND_PARTY_LETTER: "Letter",
}
_BIO_BLOCK_HEADER_RE = re.compile(r"^=== .* ===$", re.MULTILINE)


def bio_block_texts(text: str) -> list[str]:
    """The constituent bodies of a combined opposition row, headers stripped.

    One entry per ``=== <docket entry> ===`` header, in stored order, so a row
    whose every brief was a scan reads back as a list of blank bodies while its
    text as a whole is not blank — the headers are text. A row with no header (a
    lone brief, stored raw) reads back as its whole text, one body.
    """
    parts = _BIO_BLOCK_HEADER_RE.split(text)
    if len(parts) == 1:
        return parts
    # Whatever precedes the first header is not a brief: the combiner writes none.
    return parts[1:]


# The docket entry's date as :func:`_combine_documents` writes it at the end of
# a constituent's header, inside the last pair of parentheses.
_BLOCK_HEADER_DATE_RE = re.compile(r"\(([^()]*)\) ===$")
# A header the plain head cut stopped inside: a blank line, then a line opening a
# header that never closes, running to the end of the row.
_OPEN_HEADER_TAIL_RE = re.compile(r"\n\n=== (?![^\n]* ===\n)[^\n]*(?:\n[^\n]*)?\Z")


@dataclass(frozen=True)
class CombinedBlock:
    """One constituent of a stored multi-filing combined row, as its text reads.

    ``text`` is the constituent's header line and body exactly as stored, without
    the blank line that separates it from the next, so joining every block of a
    row with that separator gives the row's text back byte for byte.
    ``entry_date`` is the verbatim docket date its header names, or ``None``
    where the header names none (the combiner writes one only where the entry
    carried a date).
    """

    entry_date: str | None
    text: str

    @property
    def cut(self) -> bool:
        """Whether this constituent carries a cut note the storage cap left in it.

        The note's opener is defused wherever a filing prints it itself
        (:func:`read_filing_pages`), so finding it means the pipeline cut here.
        """
        return carries_cut_note(self.text)


def combined_blocks(text: str) -> list[CombinedBlock]:
    """A combined row's constituents in stored order, or ``[]`` for a headerless row.

    A row of one filing stored raw has no header, so it has no constituents to
    split: the caller places it whole. Anything before the first header (the
    combiner writes nothing there) rides with the first constituent, so no text
    is ever lost or reordered by a split.

    The cut that can end a row early is split too: where a cap too small to give
    every filing a page takes the plain head cut over the joined text
    (:func:`cut_combined_text`), the cut can fall inside a later header. A
    trailing line opening a header that never closes, and what follows it, is
    returned as a constituent of its own with no date, so a reader placing it
    on the row's fetch date never hands a fragment of a later filing's header
    to a cell placed before it.
    """
    starts = [match.start() for match in _BIO_BLOCK_HEADER_RE.finditer(text)]
    if not starts:
        return []
    starts[0] = 0
    bounds = [*starts, len(text)]
    blocks: list[CombinedBlock] = []
    for index, (start, end) in enumerate(itertools.pairwise(bounds)):
        block = text[start:end]
        if index < len(starts) - 1 and block.endswith("\n\n"):
            block = block[:-2]
        header = _BIO_BLOCK_HEADER_RE.search(block)
        dated = None if header is None else _BLOCK_HEADER_DATE_RE.search(header.group(0))
        blocks.append(CombinedBlock(None if dated is None else dated.group(1), block))
    last = blocks[-1].text
    own_header = _BIO_BLOCK_HEADER_RE.search(last)
    fragment = _OPEN_HEADER_TAIL_RE.search(last, 0 if own_header is None else own_header.end())
    if fragment is not None:
        blocks[-1] = dataclasses.replace(blocks[-1], text=last[: fragment.start()])
        blocks.append(CombinedBlock(None, last[fragment.start() + 2 :]))
    return blocks


def link_entry_dates(payload: Mapping[str, Any]) -> dict[str, frozenset[date]]:
    """Every document link on a docket JSON, mapped to the dates of the entries posting it.

    Read off every entry's ``Links``, whatever its label, under the strict parse
    a document is placed by (:func:`cert_signals.entry_date`); an entry whose date
    does not parse contributes no date. Every date is kept, because a link can be
    posted on more than one entry and a reader has to see all of them to place
    it safely. What :func:`fedcourtsai.provision.documents_before` names a cut
    combined row's surviving links from, since the stored set key is sorted and
    cannot say which constituent each link belongs to.
    """
    dated: dict[str, set[date]] = {}
    for entry in payload.get("ProceedingsandOrder") or []:
        if not isinstance(entry, Mapping):
            continue
        filed = _parse_entry_date(str(entry.get("Date") or "") or None)
        if filed is None:
            continue
        for link in entry.get("Links") or []:
            if not isinstance(link, Mapping):
                continue
            url = str(link.get("DocumentUrl") or "").strip()
            if url:
                dated.setdefault(url, set()).add(filed)
    return {url: frozenset(dates) for url, dates in dated.items()}


def unheld_document_kinds(refs: Sequence[DocumentRef], stored_urls: Mapping[str, str]) -> list[str]:
    """The selected kinds the stored set does not hold at the selected link, in ``refs`` order.

    ``refs`` is a selection (:func:`select_documents`) over a docket JSON, and
    ``stored_urls`` the stored kind -> url mapping. A kind is unheld where the
    stored row is absent or carries a different link — a filing docketed after
    the case was last provisioned, a superseding re-filing, a kind the selector
    gained an arm for since — and, for a combined kind (:data:`COMBINED_KINDS`),
    where the stored set key differs from the selected set's (a respondent's
    brief or a party's letter filed later, or one lost at the earlier fetch).
    That is exactly the test :func:`fetch_case_documents` skips a ref on, so a
    kind listed here is a kind that call would fetch, and an empty list means it
    would fetch nothing.

    Pure, and network-free: the question it answers is whether a provisioning
    call is owed at all, asked of a payload already in hand. It never asks
    whether a stored row's *text* is current — a row at an unchanged link is
    held whatever cut it was stored under, so nothing here re-downloads one.
    """
    unheld: list[str] = []
    for ref in refs:
        if ref.kind in unheld:
            continue
        if ref.kind in COMBINED_KINDS:
            group = [other for other in refs if other.kind == ref.kind]
            if stored_urls.get(ref.kind) != combined_set_key(group):
                unheld.append(ref.kind)
        elif stored_urls.get(ref.kind) != ref.url:
            unheld.append(ref.kind)
    return unheld


def _record_opposition_shortfall(case_id: str, *, selected: int, fetched: int) -> None:
    """Record the two case-level opposition outcomes the per-brief losses cannot express.

    None of the group fetched (``bio-empty``): every selected brief failed, so
    the case ends the pass with no opposition row despite the docket listing one
    — recorded apart from the per-brief failures because it is the outcome a
    reader cares about.

    Some but not all (``bio-partial``): a row IS stored, and it carries less than
    the docket's opposition. Recorded apart from the per-brief failures for the
    reason ``bio-empty`` is — it is the outcome rather than the mechanism — and
    apart from ``bio-empty`` because the two are opposite repairs: an empty group
    leaves the case with no row for the next poll's idempotency check to be short
    of, while a partial group leaves a stored row a reader takes for the whole
    opposition. The counts go in the detail because the shortfall is what sizes
    it; without them the run log says only that something was lost here.
    """
    if not fetched:
        _record_fetch_loss(
            FETCH_LOSS_BIO_EMPTY,
            case_id,
            KIND_BRIEF_IN_OPPOSITION,
            f"{selected} selected brief(s), none fetched",
        )
    elif fetched < selected:
        _record_fetch_loss(
            FETCH_LOSS_BIO_PARTIAL,
            case_id,
            KIND_BRIEF_IN_OPPOSITION,
            f"{selected} selected brief(s), {fetched} fetched",
        )


def _combine_documents(
    client: SupremeCourtClient,
    case_id: str,
    kind: str,
    refs: list[DocumentRef],
    *,
    stored_url: str | None,
    char_cap: int,
    today: date,
) -> corpus.CaseDocument | None:
    """Fetch every filing of one combined kind and combine them into one row.

    ``kind`` is one of :data:`COMBINED_KINDS` and ``refs`` the selected refs
    of that kind. Written for the opposition and read as such below. The
    petitioner's cert-stage replies (``cert-reply``) are combined on the same
    terms throughout, dating included, except that their losses are recorded
    per document alone, and so are the respondents' briefs in support
    (``brief-in-support``); ``supplemental-brief`` and ``party-letter`` are
    combined the same way, with the two differences stated at the end.

    A petition with several respondents draws a BIO from each; they are stored
    as the single ``brief-in-opposition`` document with a per-brief header, so
    a fan-out reads the whole opposition as one byte-identical input. Idempotent
    on the *set* of URLs (a canonical join, so single-BIO cases stay
    byte-compatible with the old single-URL key): the set is re-fetched only
    when a brief is added or superseded — so the dating below governs the rows
    written from here on, and an already-stored row keeps the date it was
    written with until its set of briefs changes. The combined text is capped at
    ``char_cap`` total, in docket order (the lead respondent's brief first,
    typically). Over the cap it is cut filing by filing
    (:func:`cut_combined_text`): every brief's own argument is kept before any
    brief's appendix, and the cap is shared evenly rather than spent
    first-come.

    The row is **dated by the earliest brief it carries**
    (:func:`_earliest_entry_date`), and each brief's header names its own docket
    date, which is what provisioning cuts by: a cell placed between two
    constituents reads the earlier brief and not the later
    (:func:`fedcourtsai.provision.documents_before`). The row's own date is the
    one a whole-row reader takes, and the earliest is the date from which the
    row holds any opposition at all.

    A failed fetch of one brief never drops the others, and each failure — plus
    the two case-level outcomes those per-brief failures cannot express, none of
    the group fetched (``bio-empty``) and some but not all of it
    (``bio-partial``) — is recorded (:func:`document_fetch_losses`).

    **The supplemental briefs and the letters** differ in two ways. Their row is **dated by its
    latest constituent** (:func:`_latest_entry_date`) and placed whole, because
    a party's supplemental briefs and letters are filed independently across the
    life of the petition, and a mootness letter admitted to a cell placed before
    it was written would hand that cell the outcome. Dating at the latest one
    cannot admit a filing to a cell placed before it; the cost is that a cell
    placed between two constituents receives neither. And their per-document
    losses are recorded under the per-document reasons alone: ``bio-empty`` and
    ``bio-partial`` name the opposition, which a reader takes for the
    respondent's whole answer.
    """
    if not refs:
        return None
    # Idempotency key is the SELECTED set: skip only when we already hold exactly
    # these briefs. Because the stored key records the set we actually *fetched*
    # (below), a brief that failed to download last poll — the rolling-window
    # "missing document is expected" case — leaves the stored key short of the
    # selected set, so the next poll re-fetches and self-heals instead of being
    # skipped forever.
    if stored_url == combined_set_key(refs):
        return None
    # Off the SELECTED refs, deliberately, and it must stay that way: a group of
    # two that fetches one is then stored under its per-brief header where a
    # genuine lone opposition is stored raw, which is the only difference between
    # the two rows and therefore the one durable trace a partial leaves in the
    # corpus. Reading it off `fetched_refs` after the loop would erase that trace
    # and change the stored bytes of every partial row.
    single = len(refs) == 1
    fetched_refs: list[DocumentRef] = []
    blocks: list[str] = []
    filings: list[CombinedFiling] = []
    pages = 0
    truncated = False
    ocr_derived = False
    for ref in refs:
        try:
            data = client.get_document(ref.url)
        except OffHostFetch as exc:
            # Before `httpx.HTTPError`, which this is a subclass of: the refusal
            # is its own reason, and the detail carries where the hop pointed.
            _record_fetch_loss(FETCH_LOSS_OFF_HOST, case_id, ref.kind, str(exc))
            continue
        except httpx.HTTPError:
            _record_fetch_loss(FETCH_LOSS_HTTP_ERROR, case_id, ref.kind, ref.url)
            continue
        if data is None:
            _record_fetch_loss(FETCH_LOSS_UNAVAILABLE, case_id, ref.kind, ref.url)
            continue
        fetched_refs.append(ref)
        if single:
            extracted = extract_pdf_text(data, char_cap=char_cap, note_unread=True)
            blocks.append(extracted.text)  # a lone BIO stays raw (no header)
            page_count, truncated, read_by_ocr = (
                extracted.pages,
                extracted.truncated,
                extracted.ocr_derived,
            )
        else:
            heading = ref.description or _COMBINED_HEADINGS[kind]
            if ref.entry_date:
                heading = f"{heading} ({ref.entry_date})"
            read, page_count, read_by_ocr = read_filing_pages(data, char_cap=char_cap)
            filings.append((f"=== {heading} ===", read, page_count))
        pages += page_count
        # Any OCR-derived brief marks the whole combined row: the reader holds one
        # document, so the weaker provenance is the one that has to survive.
        ocr_derived = ocr_derived or read_by_ocr
    if kind == KIND_BRIEF_IN_OPPOSITION:
        _record_opposition_shortfall(case_id, selected=len(refs), fetched=len(fetched_refs))
    if not fetched_refs:
        return None
    text, truncated = (
        (blocks[0], truncated) if single else cut_combined_text(filings, char_cap=char_cap)
    )
    return corpus.CaseDocument(
        case_id=case_id,
        kind=kind,
        # The canonical join of the briefs actually FETCHED — the idempotency
        # key (see above), which is a single fetchable URL only where one brief
        # was fetched; the individual DocumentRef.url values are what fetch
        # here. One reader does GET a stored `CaseDocument.url` back, the OCR
        # recovery pass, and what keeps that sound is the separator being named
        # rather than the kind being excluded: that pass takes a row only where
        # its stored URL carries no join, so a multi-respondent set key is never
        # handed to it as a URL, while a lone opposition — which joins to itself
        # — stays as recoverable as a petition.
        url=combined_set_key(fetched_refs),
        # The EARLIEST constituent's date, and of the briefs actually fetched.
        #
        # Earliest, because a combined row is one document from the moment its
        # first brief was filed. Provisioning cuts the row brief by brief on
        # the dates the headers carry (`provision.documents_before`), so this
        # date never admits a later brief to a cell placed before it.
        #
        # Of the fetched briefs rather than the selected ones, because the date
        # has to describe the text the row actually carries: a lead brief that
        # 404s this poll leaves the row holding a later respondent's brief
        # alone, and borrowing the absent brief's earlier date would misdate it.
        # The supplemental briefs and the letters take the latest instead (see the
        # docstring for why the call differs).
        entry_date=(
            _earliest_entry_date(fetched_refs)
            if kind in CUT_BY_CONSTITUENT_KINDS
            else _latest_entry_date(fetched_refs)
        ),
        fetched_at=today,
        pages=pages,
        truncated=truncated,
        ocr_derived=ocr_derived,
        text=text,
    )


def fetch_case_documents(
    client: SupremeCourtClient,
    case_id: str,
    payload: Mapping[str, Any],
    *,
    stored_urls: Mapping[str, str],
    char_cap: int,
    today: date,
    lead: Mapping[str, Any] | None = None,
) -> list[corpus.CaseDocument]:
    """Fetch and extract this case's predict-input documents; return the rows.

    ``lead`` is a consolidated member's lead docket JSON
    (:func:`fetch_consolidation_lead`), handed to :func:`select_documents`: the
    merits filings it lends are fetched from the lead's own links and stored
    under the member's ``case_id``, each row recording the lead URL it was read
    from and the lead entry's date.

    Idempotent against ``stored_urls`` (the already-stored kind → url mapping):
    a document whose URL is unchanged is not re-fetched, so a relist that
    re-fires the distribution trigger costs nothing when the filings are
    unchanged, while a superseding filing (a re-filed BIO at a new URL, or a new
    respondent's BIO joining the set) is. The multiple opposition briefs of a
    multi-respondent case are combined into the one ``brief-in-opposition``
    document, and a docket's supplemental briefs and party letters into one
    ``supplemental-brief`` and one ``party-letter`` row
    (:func:`_combine_documents`); each side's merits brief and each
    side's merits reply are fetched on their own, under their own kind and their
    own ``char_cap``, because adversarial filings sharing one cap would cut the
    later one by however long the earlier ran. The questions presented are
    **derived** from the petition text — never the outcome-bearing ``QPLink`` —
    whenever the petition itself was (re)fetched; a petition whose QP heading
    yields nothing usable stores the empty-text row the extractor's degraded
    result names, never a fragment.

    **Never from an ``application``.** The derivation is keyed on
    :data:`KIND_PETITION` alone, and deliberately: the questions-presented
    section is a *petition* convention (Rule 14.1(a), and Rule 20.2 for the
    extraordinary writs the same kind covers), while an application for interim
    relief fronts no such heading. A QP row derived from one would either be
    empty — an empty-text row indistinguishable in the coverage report from a
    scanned petition — or a false positive cut from a heading the application
    happens to quote, and it would enter the labeling extract as a question this
    case presents. An application docket therefore stores its ``application``
    text and no derived questions.

    A missing or unextractable
    document degrades to a skip / an empty-text row; an upstream error skips
    just that document, never the poll. Every such skip is recorded
    (:func:`document_fetch_losses`) and warned into the run log, because the
    degradation is exactly what makes a later "this case holds no petition"
    count unattributable otherwise.
    """
    refs = select_documents(payload, lead=lead)
    if not refs:
        # Selection came back empty on a docket the caller asked about, which is
        # the one loss the five post-selection reasons cannot see. Recorded
        # once per case, before any fetch: there is no kind and no URL to
        # attribute it to, and the count is of cases left with nothing.
        _record_fetch_loss(
            FETCH_LOSS_NOT_SELECTED,
            case_id,
            _NOT_SELECTED_KIND,
            "no case-opening, application, opposition, reply, brief-in-support,"
            " invited-brief, merits, supplemental-brief or letter entry carried a"
            " document link",
        )
        return []
    documents: list[corpus.CaseDocument] = []
    petition: corpus.CaseDocument | None = None
    for ref in refs:
        if ref.kind in COMBINED_KINDS:
            continue  # combined as a group below
        if stored_urls.get(ref.kind) == ref.url:
            # The same test `unheld_document_kinds` makes, so the freshness
            # check and this fetch cannot disagree about what is already held.
            continue
        try:
            data = client.get_document(ref.url)
        except OffHostFetch as exc:
            # Before `httpx.HTTPError`, which this is a subclass of: the refusal
            # is its own reason, and the detail carries where the hop pointed.
            _record_fetch_loss(FETCH_LOSS_OFF_HOST, case_id, ref.kind, str(exc))
            continue
        except httpx.HTTPError:
            _record_fetch_loss(FETCH_LOSS_HTTP_ERROR, case_id, ref.kind, ref.url)
            continue
        if data is None:
            _record_fetch_loss(FETCH_LOSS_UNAVAILABLE, case_id, ref.kind, ref.url)
            continue
        extracted = extract_filing_text(data, kind=ref.kind, char_cap=char_cap)
        document = corpus.CaseDocument(
            case_id=case_id,
            kind=ref.kind,
            url=ref.url,
            entry_date=ref.entry_date,
            fetched_at=today,
            pages=extracted.pages,
            truncated=extracted.truncated,
            ocr_derived=extracted.ocr_derived,
            text=extracted.text,
        )
        documents.append(document)
        if ref.kind == KIND_PETITION:
            petition = document
    for kind in COMBINED_KINDS:
        combined = _combine_documents(
            client,
            case_id,
            kind,
            [ref for ref in refs if ref.kind == kind],
            stored_url=stored_urls.get(kind),
            char_cap=char_cap,
            today=today,
        )
        if combined is not None:
            documents.append(combined)
    if petition is not None and petition.text:
        questions = extract_questions_presented(petition.text)
        if questions is not None:
            documents.append(_derived_questions_document(petition, questions, fetched_at=today))
    return documents


def _derived_questions_document(
    petition: corpus.CaseDocument, questions: str, *, fetched_at: date
) -> corpus.CaseDocument:
    """The ``questions-presented`` row derived from one stored petition.

    Its identity is the petition's — same case, same source URL, same docket
    entry — because that is what the text was read out of; ``pages`` is 0
    because nothing was paged here. ``truncated`` is whether the extractor cut
    the section at its cap (:func:`questions_presented_capped`), so a reader
    must not take its last question as complete.
    ``ocr_derived`` is the petition's rather than false for the same reason the
    identity is: text cut out of an OCR reading is an OCR reading, and the
    questions presented are exactly where a misread character costs most.
    """
    return corpus.CaseDocument(
        case_id=petition.case_id,
        kind=KIND_QUESTIONS_PRESENTED,
        url=petition.url,
        entry_date=petition.entry_date,
        fetched_at=fetched_at,
        pages=0,
        truncated=bool(questions) and questions_presented_capped(petition.text),
        ocr_derived=petition.ocr_derived,
        text=questions,
    )


class QPBackfillResult(BaseModel):
    """What one questions-presented backfill pass found, and wrote."""

    model_config = ConfigDict(extra="forbid")

    applied: bool = Field(description="Whether the pass wrote the rows or only counted them")
    petitions: int = Field(
        ge=0, description="Cases carrying stored petition text the pass re-derived from"
    )
    no_petition_text: int = Field(
        ge=0,
        default=0,
        description="Live-slice cases whose petition row is absent or reads back "
        "empty — the population the pass could not judge; a climb is a content-store "
        "read degradation, not a converged corpus",
    )
    unchanged: int = Field(
        ge=0,
        description="Cases whose stored questions-presented text and cap mark are "
        "already what the current extractor derives (a case owed nothing counts here "
        "too)",
    )
    updated: int = Field(ge=0, description="Rows rewritten (apply) or that would be (dry-run)")
    reasons: dict[str, int] = Field(
        default_factory=dict, description="Change distribution, reason class -> case count"
    )
    changes: dict[str, str] = Field(
        default_factory=dict,
        description="case_id -> reason class, untruncated: the record of which "
        "stored rows an applied pass rewrites",
    )
    refused: list[str] = Field(
        default_factory=list,
        description="Cases whose stored text is a full-length question the current "
        "extractor can no longer derive: reported for triage, never written, since "
        "emptying a substantive row is a rewrite this pass makes on its own "
        "reading only where the stored value is contents junk throughout — that "
        "heal carries its own reason class (`toc-junk-emptied`) so a dry run "
        "shows the emptied subset apart",
    )


# A heading's "FOR REVIEW" tail an older cut stored as the section's first words.
_QP_STORED_REVIEW_TAIL_RE = re.compile(r"\A\s*FOR\s+REVIEW\b", re.IGNORECASE)


def _qp_change_reason(stored: str, derived: str) -> str:
    """Why a stored questions-presented text is not what the extractor now derives.

    Named for the extraction hole each class comes from, most specific first: a
    table-of-contents capture (either alignment); a body cut short at a prose
    phrase the end-heading vocabulary also spells, which leaves the stored value
    a prefix of the full section; a front-matter crumb under the length floor;
    and anything else, which is a change worth a maintainer's eye before it is
    applied. Ahead of them, ``trim-only``: the stored text with a heading's
    leading "FOR REVIEW" tail or a trailing page folio removed, and nothing else
    changed, so the dry run sets the mechanical trims apart from the rewrites a
    maintainer reads. Two classes are assigned outside this function:
    ``derived-anew`` and ``toc-junk-emptied`` for the row's text, and
    ``cap-mark`` where the text is unchanged and only its ``truncated`` mark is
    corrected.
    """
    trimmed = _QP_STORED_REVIEW_TAIL_RE.sub("", stored, count=1).strip()
    trimmed = _QP_TRAILING_FOLIO_RE.sub("", trimmed.rstrip()).strip()
    if trimmed != stored and trimmed == derived:
        return "trim-only"
    if _QP_TOC_RE.search(stored) or _QP_TOC_LINE_RE.search(stored):
        return "stale-toc-fragment"
    if stored and derived.startswith(stored):
        return "prose-terminator-fragment"
    if len(stored) < _QP_MIN_CHARS:
        return "below-floor"
    return "other-change"


def _qp_stored_is_fragment(stored: str) -> bool:
    """Whether a stored questions-presented value is contents junk throughout.

    True only when TOC-shaped stripping removed something *and* what remains
    is not question-sized. The refusal guard consults this rather than the
    per-line change classifier, because the two questions differ: a value
    that merely *contains* a contents line — a genuine question the old
    extractor captured with trailing TOC residue — classifies as a stale
    fragment line-wise, but blanking it would destroy the question; a value
    that is leader dots and folios all the way down is junk however far it
    clears the character floor, since the floor counts the dots.

    One predicate, applied per line, decides both halves — there is no
    separate whole-value check to disagree with the strip. A dot-leader run
    strips the *run*, not its line, keeping the line where its residue is
    itself question-sized: a single-line question quoting a statute through a
    long elision is prose around dots, not a leader. The two folio forms
    strip whole lines, whose residue is heading words that would only push
    real junk back over the floor — with the known bound that a justified
    genuine line ending in a bare page-number token is stripped with them,
    which bites only on a value already scraping the floor.
    """
    lines = stored.splitlines()
    kept: list[str] = []
    for line in lines:
        if _QP_TOC_RE.search(line):
            residue = _QP_TOC_RE.sub(" ", line).strip()
            if len(residue) >= _QP_MIN_CHARS:
                kept.append(residue)
            continue
        if _QP_TOC_LINE_RE.search(line) or _QP_TOC_SPACES_RE.match(line):
            continue
        kept.append(line)
    return len(kept) != len(lines) and len(" ".join(kept).strip()) < _QP_MIN_CHARS


def backfill_questions_presented(conn: sqlite3.Connection, *, apply: bool) -> QPBackfillResult:
    """Re-derive each case's questions presented from its **stored** petition text.

    The questions-presented row is derived, not fetched, so it carries whatever
    the extractor said on the day the petition was ingested — and the ingest
    path never re-derives it, because an unchanged petition URL is not
    re-fetched. This is the pass that closes that gap: over every SCOTUS case
    holding petition text (SQLite, or the per-case content store under the
    corpus-split mode), run the current :func:`extract_questions_presented` and
    rewrite the row only where its output (or its cap mark) differs from what is stored — a
    convergence sweep, not a re-extraction of PDFs, so it touches no network and
    re-reads no filing. Each rewrite is classified (:func:`_qp_change_reason`)
    so the dry run reads as triage rather than a count. Idempotent: a second
    pass over the same corpus reports everything unchanged. Where a case has
    petition text but no stored row and the extractor now derives one, the row
    is created; where it derives nothing, no empty row is invented for a case
    that never had one. One rewrite is withheld on principle: a stored text at
    or above :data:`_QP_MIN_CHARS` — a full-length question — is never replaced
    by the empty extraction, because that reading is as likely to be this pass
    misjudging a question as it is a bad row; those cases are listed
    (``refused``) for a maintainer to decide. The refusal does not extend to a
    stored value that is contents junk throughout
    (:func:`_qp_stored_is_fragment`): a run of leader dots clears the
    character floor by counting the dots, and protecting it would freeze
    exactly the junk this pass exists to heal — so it heals to the honest
    empty row however long it is, while a genuine question that merely
    carries trailing contents residue keeps the refusal. Dry-run unless
    ``apply``.

    The population is the live/historical slice (:func:`corpus.is_live_slice`):
    documents reach the corpus only on that channel, and the row predicate is
    what keeps the walk from a per-case content-store read for every SCOTUS row
    the bulk import ever wrote. Where payload reads are offloaded to the
    content store their latency is the pass's whole cost — a serial walk of
    the live slice, some 26,000 cases, outruns the job cap — so the document fetch goes through
    :func:`~fedcourtsai.pipeline.prefetch.prefetch_by_case`, which pools the
    reads there and keeps the SQLite fallback serial on its single-thread
    connection. Everything after a fetch — extraction, comparison,
    classification, the writes — is the same serial, ordered code either way,
    so pooled and serial fetching produce identical results. A fetch that
    raises aborts the whole pass, deliberately against the
    degrade-don't-crash default: this is a dispatch-gated convergence sweep
    whose apply verifies itself by re-running, and a silently partial ledger
    would read as a converged one.
    """
    petitions = unchanged = no_petition_text = 0
    reasons: Counter[str] = Counter()
    changes: dict[str, str] = {}
    refused: list[str] = []
    updates: list[corpus.CaseDocument] = []
    case_ids = [row.case_id for row in corpus.iter_rows(conn, court="scotus", live_slice=True)]

    def consider(case_id: str, documents: list[corpus.CaseDocument]) -> None:
        nonlocal petitions, unchanged, no_petition_text
        by_kind = {doc.kind: doc for doc in documents}
        petition = by_kind.get(KIND_PETITION)
        if petition is None or not petition.text.strip():
            no_petition_text += 1
            return
        petitions += 1
        stored = by_kind.get(KIND_QUESTIONS_PRESENTED)
        # `None` (no heading anywhere) and "" (a heading with nothing usable
        # under it) both mean "no questions to store" for an existing row.
        section, section_capped = _extract_questions_presented(petition.text)
        derived = section or ""
        current = stored.text if stored is not None else ""
        capped = bool(derived) and section_capped
        if derived == current:
            if stored is not None and stored.truncated != capped:
                # The text stands; only its cap mark was wrong, as on every row
                # derived before the mark was set. Rewritten under its own reason
                # so a dry run shows the flag-only rewrites apart.
                updates.append(stored.model_copy(update={"truncated": capped}))
                reasons["cap-mark"] += 1
                changes[case_id] = "cap-mark"
                return
            unchanged += 1
            return
        if (
            not derived
            and len(current) >= _QP_MIN_CHARS
            # A stored TOC fragment over the floor is dots, not a question —
            # but only when it is fragment through and through: a genuine
            # question with a trailing contents line must keep the refusal.
            and not _qp_stored_is_fragment(current)
        ):
            refused.append(case_id)
            return
        if stored is None:
            # The row's provenance is the petition's, including its fetch date:
            # nothing was fetched here, so claiming today's date would date the
            # text to a fetch that did not happen.
            updates.append(
                _derived_questions_document(petition, derived, fetched_at=petition.fetched_at)
            )
            reason = "derived-anew"
        else:
            # `ocr_derived` travels with the text, not with the row: re-deriving
            # from a petition whose text a recovery pass read off page images
            # makes this an OCR reading too, and a stale marker would present it
            # as an extraction.
            updates.append(
                stored.model_copy(
                    update={
                        "text": derived,
                        "ocr_derived": petition.ocr_derived,
                        "truncated": capped,
                    }
                )
            )
            if not derived and len(current) >= _QP_MIN_CHARS:
                # Reaching here empty-over-floor means the fragment test
                # lifted the refusal — the one heal that *empties* a
                # full-length value, so the ledger names it apart: the
                # emptied subset is the part of a dry run a maintainer
                # eyeballs before dispatching the apply.
                reason = "toc-junk-emptied"
            else:
                reason = _qp_change_reason(current, derived)
        reasons[reason] += 1
        changes[case_id] = reason

    # `documents_for_case` never touches `conn` where payload reads are
    # offloaded (the registered source serves it, and its Protocol requires
    # tolerance of concurrent reads), which is what makes handing the call to
    # the prefetch pool's worker threads sound; the mode cannot flip mid-pass
    # because nothing here re-registers the source.
    with prefetch_by_case(
        case_ids,
        lambda case_id: corpus.documents_for_case(conn, case_id),
        thread_name_prefix="qp-backfill",
    ) as fetched:
        for case_id, documents in fetched:
            consider(case_id, documents)
    if apply and updates:
        corpus.upsert_documents(conn, updates)
    return QPBackfillResult(
        applied=apply,
        petitions=petitions,
        no_petition_text=no_petition_text,
        unchanged=unchanged,
        updated=len(updates),
        reasons=dict(sorted(reasons.items())),
        changes=dict(sorted(changes.items())),
        refused=sorted(refused),
    )


# The fetched kinds, in report order: each is a PDF pulled off the docket and
# extracted, rather than text cut out of another row. That is a fact about how a
# kind is stored rather than about what a report counts, and it is the property
# the OCR recovery turns on — its population is exactly these kinds
# (`pipeline.ocr_recovery.RECOVERABLE_KINDS`), filtered to the rows it can
# re-fetch, because being one row at one fetchable URL is what makes a row
# re-readable page by page. The opposition is where the two come apart: a
# multi-respondent row combines several briefs from several links under the set
# key above, which is why that pass tests for one rather than trusting the kind.
# A kind added here joins that pass's fetch population the day it is stored,
# which is the intent; a *derived* kind — carrying another row's URL but none of
# its pages — belongs beside the coverage set below instead.
FETCHED_DOCUMENT_KINDS: tuple[str, ...] = (
    KIND_PETITION,
    KIND_APPLICATION,
    KIND_APPENDIX,
    KIND_APPLICATION_RESPONSE,
    KIND_APPLICATION_REPLY,
    KIND_BRIEF_IN_OPPOSITION,
    KIND_CERT_REPLY,
    KIND_SG_INVITED_BRIEF,
    KIND_BRIEF_IN_SUPPORT,
    KIND_MERITS_BRIEF_PETITIONER,
    KIND_MERITS_BRIEF_RESPONDENT,
    KIND_MERITS_REPLY_PETITIONER,
    KIND_MERITS_REPLY_RESPONDENT,
    KIND_MERITS_AMICUS_UNITED_STATES,
    KIND_MERITS_BRIEF_APPOINTED_AMICUS,
    KIND_SUPPLEMENTAL_BRIEF,
    KIND_PARTY_LETTER,
)

# The kinds a text-coverage measurement counts, fetched before derived — every
# text a cell reads directly. The order matters to how the report reads, because
# an empty row does not mean the same thing across it. The fetched PDFs take the
# scanned-filing reading: nothing extracted means no text layer — with one
# asymmetry the table itself cannot show, and it is the multi-respondent
# opposition: that row's per-brief headings are themselves text, so a combined
# row of nothing but scans reads here as *covered* while carrying no argument at
# all, and it is outside `ocr-recover-petitions`' population too, since its URL
# is a set key rather than a link. Neither surface sizes that residual.
#
# The derived questions-presented row has a second cause —
# :func:`extract_questions_presented` returns the empty string where the heading
# is present but no capture under it is vouchable — so its column mixes scans
# with extraction refusals over petitions that do carry text, and an OCR
# decision reads the fetched rows.
#
# ``application`` is counted for the same reason the other fetched kinds are: it
# is text a cell reads directly, an application filed on paper stores empty
# exactly as a paper petition does, and leaving it out would make an
# application docket that holds only its application read as a case the pass
# never reached (``cases_read`` counts *these* kinds, not any document).
# The four merits filings are counted for the same reason `application` is —
# they are text a cell reads directly — and they read differently from the kinds
# above them in one way worth knowing before the column is interpreted: their
# population is granted cases only, so a low count is the shape of the granted
# slice rather than a coverage gap. The two reply rows narrow that again, and
# their `n` is a *third* thing: not every granted case is replied to, so a reply
# row's count is bounded by the cases whose docket carries one at all, and the
# respondent-side row is bounded again by the postures that give a respondent
# the last word. The three cert-stage additions are bounded the same way: an
# `appendix` row exists only where the filing posts its appendix under its own
# link, a `cert-reply` only where the petitioner replied, and an
# `sg-invited-brief` only on the invited petitions the Solicitor General has
# answered — each column's `n` is the dockets that carry one, not a share of
# the live slice. The two interim additions are bounded the same way: an
# `application-response` row exists only where a respondent answered the
# application, and an `application-reply` only where the applicant replied.
# The supplemental briefs and the letters are bounded the same way — a
# `supplemental-brief` row only where a party filed one while the petition was
# pending, a `party-letter` row only where a party wrote a letter that bears on
# the case — and share the opposition's asymmetry, as a `cert-reply` row of
# several replies does: a multi-filing row's headings
# are text, so a row of scans reads as covered, and nothing here sizes that.
# A `brief-in-support` row exists only where a respondent filed a cert-stage
# brief supporting the petition, and shares that asymmetry.
TEXT_COVERAGE_KINDS: tuple[str, ...] = (*FETCHED_DOCUMENT_KINDS, KIND_QUESTIONS_PRESENTED)

# One sentence per kind, written into every row of a cell's `documents.json`
# (:func:`fedcourtsai.provision.document_manifest`), so the manifest names what
# each file is and how it was cut without the cell having to know the kind
# vocabulary. Stated as what the file *is*, never what it predicts.
# The cut-note sentence the three appendix-bearing kinds share. Conditional on
# purpose: a row stored under the plain head cut, an OCR-recovered row, and
# a fetched filing too long for any appendix budget may carry no item note.
_CUT_NOTE_DESCRIPTION = (
    "Where a cut is made around an appendix it is marked in the text by a "
    "'[pipeline note: ...]' line that says how much was left out; a truncated "
    "row with no such cut note was cut at the cap from the end. A "
    "'[pipeline note: ...]' line naming PDF pages with little or no text layer "
    "marks pages the text does not carry, not a cut."
)
_COMBINED_CUT_DESCRIPTION = (
    "Over the text cap, each filing's own text is kept before any appendix and the "
    "cap is shared between the filings, each cut marked inside its filing by a "
    "'[pipeline note: ...]' line that says how much was left out; a truncated row "
    "with no such cut note was cut at the cap from the end, in docket order. A "
    "'[pipeline note: ...]' line naming PDF pages with little or no text layer "
    "marks pages the text does not carry, not a cut."
)
KIND_DESCRIPTIONS: Mapping[str, str] = {
    KIND_PETITION: (
        "The filing that opened the case (a petition for certiorari, an extraordinary "
        "writ, or a jurisdictional statement), with any appendix bound into the same PDF. "
        "Over the text cap the appendix, where one is found, is cut before the filing's "
        "own body. "
        f"{_CUT_NOTE_DESCRIPTION}"
    ),
    KIND_APPLICATION: (
        "The application for interim relief, with any appendix bound into the same PDF. "
        "Over the text cap the appendix, where one is found, is cut before the "
        "application's own body: every item keeps its opening, then the shorter court "
        "decisions are completed first. "
        f"{_CUT_NOTE_DESCRIPTION}"
    ),
    KIND_APPENDIX: (
        "The appendix filed under its own link beside the petition or application: the "
        "opinions and orders below and the record material the filer reproduced. Over "
        "the text cap every item keeps its opening and the court decisions are completed "
        "first. "
        f"{_CUT_NOTE_DESCRIPTION}"
    ),
    KIND_APPLICATION_RESPONSE: (
        "The respondent's response to the application for interim relief: the first "
        "one filed, which is the filing that opens the response-filed moment."
    ),
    KIND_APPLICATION_REPLY: "The applicant's reply to the response to the application.",
    KIND_BRIEF_IN_OPPOSITION: (
        "Every non-amicus cert-stage brief in opposition, response or memorandum "
        "answering the petition, or on a direct appeal every appellee's motion to "
        "dismiss or affirm answering the jurisdictional statement, "
        "combined in docket order, each under a '=== <docket entry> ===' header where "
        "there is more than one. " + _COMBINED_CUT_DESCRIPTION
    ),
    KIND_CERT_REPLY: (
        "The petitioner's reply at the cert stage: its answer to the brief in opposition. "
        "On a direct appeal, the appellant's answer to the motion to dismiss or affirm. "
        "A petitioner that replies more than once has "
        "every reply here in docket order, each under a '=== <docket entry> ===' header. "
        + _COMBINED_CUT_DESCRIPTION
    ),
    KIND_BRIEF_IN_SUPPORT: (
        "Every respondent's cert-stage brief in support of the petition: the brief of a "
        "respondent that agrees the Court should grant review, the Solicitor General's "
        "for federal respondents among them, combined in docket order, each under a "
        "'=== <docket entry> ===' header where there is more than one. " + _COMBINED_CUT_DESCRIPTION
    ),
    KIND_SG_INVITED_BRIEF: (
        "The brief of the United States as amicus curiae, filed by the Solicitor General "
        "in response to the Court's invitation to express the views of the United States."
    ),
    KIND_MERITS_BRIEF_PETITIONER: "The petitioner's opening brief on the merits.",
    KIND_MERITS_BRIEF_RESPONDENT: "The respondent's brief on the merits.",
    KIND_MERITS_REPLY_PETITIONER: "The petitioner's reply brief on the merits.",
    KIND_MERITS_REPLY_RESPONDENT: "The respondent's reply brief on the merits.",
    KIND_MERITS_AMICUS_UNITED_STATES: (
        "The brief of the United States as amicus curiae on the merits, filed after the "
        "grant: the federal government's position on the judgment."
    ),
    KIND_MERITS_BRIEF_APPOINTED_AMICUS: (
        "The merits brief of the amicus curiae the Court appointed to defend the judgment "
        "below, filed where no party defends it."
    ),
    KIND_SUPPLEMENTAL_BRIEF: (
        "Every party's supplemental brief filed while the petition was pending, "
        "combined in docket order, each under a '=== <docket entry> ===' header where "
        "there is more than one. " + _COMBINED_CUT_DESCRIPTION
    ),
    KIND_PARTY_LETTER: (
        "Every party's letter to the Clerk bearing on the case filed while the "
        "petition was pending, combined in docket order, each under a "
        "'=== <docket entry> ===' header where there is more than one. " + _COMBINED_CUT_DESCRIPTION
    ),
    KIND_QUESTIONS_PRESENTED: (
        "The questions-presented section cut out of the petition's own text."
    ),
    KIND_ARGUMENT_TRANSCRIPT: (
        "The transcript of the oral argument as the Court posted it, without its line "
        "numbers, page headers and word index."
    ),
    KIND_DECISION_BELOW: (
        "The federal court of appeals' opinion this petition asks the Court to review, "
        "as CourtListener extracted it, dated by the judgment below; where the court "
        "filed more than one opinion that day, each under a '=== <type> (<author>) ===' "
        "header, the court's own opinion first. A truncated row was cut at the cap from "
        "the end."
    ),
    KIND_LOWER_COURT_DOCKET: (
        "A short record of the court of appeals' docket behind the decision below, "
        "read from CourtListener: the court, case numbers, judgment and rehearing "
        "dates, panel where recorded, and whether a petition for rehearing en banc "
        "was filed, how it was disposed of and whether a dissent was noted. The en "
        "banc reading is matched from the docket entries' text, filed before the "
        "petition was docketed, and cites each entry it rests on."
    ),
}

# The two halves the coverage counts are cut into, in report order.
SCORED_SEGMENT = "scored"
REST_SEGMENT = "rest"


class TextCoverageCut(BaseModel):
    """One document kind's stored/empty counts within one segment."""

    model_config = ConfigDict(extra="forbid")

    kind: str = Field(description="The document kind counted, e.g. petition")
    segment: str = Field(
        description="`scored` (the salience gate's paid modern-cert segment) or "
        "`rest` (the remainder of the live slice)"
    )
    documents: int = Field(ge=0, description="Stored documents of this kind in this segment")
    empty: int = Field(
        ge=0,
        description="Of those, the ones whose stored text is empty or whitespace-only "
        "— the condition provisioning stamps on the cell manifest as `empty_text`",
    )

    @property
    def share(self) -> float | None:
        """``empty`` as a share of ``documents``, or ``None`` over an empty cut.

        ``None`` rather than zero, so a segment nothing was read for never
        reports as a segment measured at 0%.
        """
        return self.empty / self.documents if self.documents else None


class TextCoverage(BaseModel):
    """What one text-coverage pass read, and how much of it carried no text."""

    model_config = ConfigDict(extra="forbid")

    cases: int = Field(ge=0, description="Live-slice SCOTUS rows the pass walked")
    cases_read: int = Field(
        ge=0,
        description="Of those, the ones that served at least one counted document "
        "— the pass's own reach, so a run that could read almost nothing says so "
        "rather than reporting a share over the few cases it got",
    )
    distributed: int = Field(
        ge=0,
        description="Live-slice rows that reached a distribution transition — the "
        "moment `provision_documents` fetches. A stock, not a fetch population: a "
        "row distributed before the document channel existed, or written by the "
        "historical Term walker, was never fetched for at all",
    )
    distributed_without_petition: int = Field(
        ge=0,
        description="Of those, the ones holding no petition row at all. The other "
        "failure mode, and the one an extraction fix does not reach: there is "
        "nothing stored to re-extract. Petition-keyed and unfiltered, matching "
        "the stock it is taken over, so an application-form row counts here "
        "however complete it is — the queued counts are the form-keyed ones",
    )
    queued: int = Field(
        ge=0,
        description="Live-slice rows the pipeline queued or predicted — the "
        "decision-relevant denominator, since a missing primary document costs a "
        "cell only where a cell is minted. Both lanes count: rows carrying a "
        "`predict_queued_at` stamp, plus rows the git ledger holds a committed "
        "prediction for, which is all a stamp-free scheduled mint leaves. Only "
        "the second half proves a cell exists — a stamped case can still be "
        "dropped by a later gate — so this is an upper bound on cells minted",
    )
    queued_cert_forms: int = Field(
        ge=0,
        description="Of the queued rows, the cert-form dockets — the denominator "
        "`queued_without_petition` is a gap over, since a gap that drains is "
        "unreadable without the population it drains from",
    )
    queued_application_forms: int = Field(
        ge=0,
        description="Of the queued rows, the interim application dockets — the "
        "denominator `queued_without_application` is a gap over. The two form "
        "counts partition `queued`",
    )
    queued_without_petition: int = Field(
        ge=0,
        description="Of the queued **cert-form** rows, the ones holding no "
        "petition row: what a text-extraction fix cannot recover on the "
        "population that is predicted. Application-form dockets are measured "
        "against their own primary document instead "
        "(`queued_without_application`), since a petition is not the filing that "
        "opens one; `queued_without_petition_cases` names every case in it",
    )
    queued_without_application: int = Field(
        ge=0,
        description="Of the queued **application-form** rows, the ones holding no "
        "`application` document. Their own primary kind, not the petition they "
        "structurally never have: an application docket is complete when it holds "
        "its application, so this is a provisioning gap that drains as the "
        "documents store, not a floor. Counted apart from "
        "`queued_without_petition` rather than pooled into it, because the two "
        "populations are keyed on different documents; "
        "`queued_without_application_cases` names every case in it",
    )
    queued_without_petition_floor: int = Field(
        default=0,
        ge=0,
        description="Of the `queued_without_petition` cases, the ones whose newest "
        "stored docket payload carries the case-opening entry with no document "
        "behind it — the **structural floor**: a paper filing the Court posted no "
        "PDF for. Without it a successful back-fill still reports its residue as "
        "an unexplained provisioning gap forever. A case whose payload matches no "
        "opening entry at all is deliberately *not* counted here: on a modern "
        "docket that is a filing shape the selector cannot see, which is a defect "
        "rather than a floor. Read off the *stored* payload, so it is the floor as "
        "the corpus holds it: a case counted here can still recover if upstream "
        "has since posted the link, which is what the fresh-fetch back-fill pass "
        "finds out",
    )
    queued_without_application_floor: int = Field(
        default=0,
        ge=0,
        description="The same reading on the application-form gap: candidates whose "
        "stored payload carries the submission entry with no main document behind "
        "it. Expected to be zero — an application docket posts its filing — so a "
        "non-zero value is a reading to chase rather than a floor to accept",
    )
    unopened_petitions: int = Field(
        ge=0,
        description="Of the empty petitions, the ones stored with zero pages — "
        "`extract_pdf_text`'s could-not-open branch rather than a page count with "
        "no text layer, so OCR is not the repair for them",
    )
    combined_oppositions: int = Field(
        default=0,
        ge=0,
        description="Stored brief-in-opposition rows written as a combination of "
        "briefs: a key that is a set of more than one brief's link, or text under a "
        "per-brief header, which a group stored with only one of its briefs fetched "
        "keeps under a single link. Outside OCR recovery either way: a set key is "
        "not a URL to fetch, and a headed row is not whitespace-empty. A row of "
        "this shape whose whole text is whitespace is counted here and left to the "
        "per-kind empty count",
    )
    heading_only_oppositions: int = Field(
        default=0,
        ge=0,
        description="Of the combined oppositions, the ones whose every constituent "
        "body is empty: nothing beyond the per-brief headings. Not empty by the "
        "`empty_text` test, because the headings are text, so the per-kind cuts "
        "count these as covered while they carry no argument. A row the "
        "document cap truncated reads only the briefs it kept",
    )
    heading_only_oppositions_queued: int = Field(
        default=0,
        ge=0,
        description="Of the heading-only oppositions, the ones on a queued-or-"
        "predicted case — where the missing argument costs a cell",
    )
    partly_empty_oppositions: int = Field(
        default=0,
        ge=0,
        description="Of the combined oppositions, the ones where some constituent "
        "bodies are empty and some are not: a respondent's brief lost to a scan "
        "inside a row that reads as covered",
    )
    partly_empty_oppositions_queued: int = Field(
        default=0,
        ge=0,
        description="Of the partly empty oppositions, the ones on a queued-or-predicted case",
    )
    heading_only_opposition_cases: list[str] = Field(
        default_factory=list,
        description="The heading-only opposition cases themselves, in case_id order",
    )
    partly_empty_opposition_cases: list[str] = Field(
        default_factory=list,
        description="The partly empty opposition cases themselves, in case_id order",
    )
    offloaded: bool = Field(
        description="Whether the payload reads were served by the per-case content "
        "store (the corpus-split shape) rather than by the blob's own tables"
    )
    cuts: list[TextCoverageCut] = Field(
        default_factory=list,
        description="Every kind x segment cell, zero-filled and in report order, "
        "so an unlisted cell is never an omitted one",
    )
    empty_documents: dict[str, list[str]] = Field(
        default_factory=dict,
        description="case_id -> the kinds that read back empty, in case_id order: "
        "the triage list an extraction fix would work from",
    )
    queued_without_petition_cases: list[str] = Field(
        default_factory=list,
        description="The `queued_without_petition` cases themselves, in case_id "
        "order: the triage list a provisioning fix works from, since the route a "
        "missing petition took is a per-case question and a count names no case",
    )
    queued_without_application_cases: list[str] = Field(
        default_factory=list,
        description="The `queued_without_application` cases themselves, in case_id "
        "order, enumerated for the reason the cert-form ledger beside it is: the "
        "gap is repaired case by case and a count names no case",
    )

    def kind_totals(self, kind: str) -> tuple[int, int]:
        """``(documents, empty)`` for one kind, pooled over both segments.

        Pooled across segments but never across kinds: the counted kinds do not
        share a cause of emptiness (:data:`TEXT_COVERAGE_KINDS`), so a total
        over all of them would be a number of nothing in particular.
        """
        cells = [cut for cut in self.cuts if cut.kind == kind]
        return sum(c.documents for c in cells), sum(c.empty for c in cells)


def _stored_payload_floor(conn: corpus.ReadConnection, case_id: str, *, kind: str) -> bool:
    """Whether this case's stored docket payload puts it at a structural floor.

    The floor test behind ``queued_without_*_floor``: a gap the selector can see
    a link for is a provisioning gap that a re-run drains, while a filing the
    Court posted no PDF for, or a docket carrying no document links at all, is
    one no repair reaches. False where no live-shaped snapshot is stored, which
    is not a floor but an unread case: the corpus cannot say, so the annotation
    does not claim.

    **Two conditions, not one.** Selecting nothing is necessary but not
    sufficient — a docket carrying no entry the selector recognizes *at all*
    reads the same way whether its proceedings hold no links or the selector
    holds no arm for its filing type, and the second is a defect being counted as
    a floor on the report a maintainer reads first. So the entry must be there
    (:func:`primary_entry_matched`) and the link must not: that is the paper
    filing and the link-free legacy docket, and a filing shape the selector
    cannot see stays in the unexplained gap where it belongs.
    """
    snapshot = corpus.latest_live_snapshot(conn, case_id)
    if snapshot is None:
        return False
    _, payload = snapshot
    if any(ref.kind == kind for ref in select_documents(payload)):
        return False
    return primary_entry_matched(payload, kind=kind)


@dataclass
class _CombinedOppositions:
    """The combined opposition rows one coverage pass reads, body by body.

    A multi-respondent opposition is never empty by the ``empty_text`` test —
    its per-brief headings are text — so a row of scans needs its own reading:
    each constituent body (:func:`bio_block_texts`) is tested on its own.
    """

    combined: int = 0
    heading_only_queued: int = 0
    partly_empty_queued: int = 0
    heading_only_cases: list[str] = dataclasses.field(default_factory=list)
    partly_empty_cases: list[str] = dataclasses.field(default_factory=list)

    def read(self, case_id: str, url: str, text: str, *, queued: bool) -> None:
        # Read off the text as well as the key: a group stored with one brief
        # fetched keeps that brief's single link but still writes its header.
        if BIO_URL_JOIN not in url and not _BIO_BLOCK_HEADER_RE.search(text):
            return  # a lone brief, stored raw: the per-kind test already reads it
        self.combined += 1
        if not text.strip():
            return  # already counted empty by the per-kind test
        blank = [not body.strip() for body in bio_block_texts(text)]
        if all(blank):
            self.heading_only_cases.append(case_id)
            self.heading_only_queued += queued
        elif any(blank):
            self.partly_empty_cases.append(case_id)
            self.partly_empty_queued += queued


def document_text_coverage(conn: corpus.ReadConnection, data_root: Path) -> TextCoverage:
    """Count the stored documents whose text is empty, by kind and segment.

    The measurement behind an extraction decision: a filing that reaches the
    corpus as a scan with no text layer stores an empty string
    (:func:`extract_pdf_text` returns ``""``), and provisioning derives the
    cell manifest's ``empty_text`` from exactly that — ``not text.strip()`` —
    then writes it into the cell's manifest and never into a corpus column. So
    the share is not a column to query; it has to be counted off the stored
    text, which is what this does, under the same predicate the manifest
    stamps. Read per kind, not pooled: the counted kinds do not share one
    cause of emptiness (:data:`TEXT_COVERAGE_KINDS`).

    The population is the live/historical slice
    (:func:`corpus.is_live_slice`), for the reason
    :func:`backfill_questions_presented` walks it: documents reach the corpus
    on that channel only, so a bulk-import row has none by construction and
    walking it would buy a per-case content-store read for nothing. That frame
    is a walk, not a denominator anything is a rate over: most of it was never
    fetched for at all (a historical-Term row, or a petition outside the
    upstream link window), so ``cases_read`` is a reach count.

    Within the slice the counts split on the salience gate's scored segment
    (:func:`~fedcourtsai.pipeline.caption._scored_segment` — paid modern-cert).
    That is the segment the gate *scores*, not the set it selects, and in
    practice the split is paid against in forma pauperis: the cut is here
    because a paper filing is what arrives as a scan, and the fee class is the
    corpus's closest arrival-time reading of that.

    Two failure modes, reported apart because only one is an extraction
    problem. A stored document whose text is empty can be re-extracted; the
    cases with **no petition row at all** cannot, and they are counted over two
    denominators. ``distributed`` is the stock of rows that reached a
    distribution transition — the moment
    :func:`~fedcourtsai.pipeline.live.provision_documents` fetches — but it
    includes rows written before the document channel existed, which were never
    fetched for, so it is a stock rather than a failure rate. ``queued`` is the
    rows the pipeline queued or predicted, which is the population a missing
    petition actually costs a cell on. Reading the empty share without
    these beside it is how a decision gets made about the smaller of the two
    modes.

    That population is read over **both minting lanes**, which is why
    ``data_root`` is an argument here at all. The pull/live lane stamps
    ``predict_queued_at`` when it queues a case; the scheduled predict backlog
    writes no stamp — the corpus of record is writable only from the writer jobs
    — and leaves its mint recorded solely as the committed prediction. Taken off
    the stamp alone the denominator would shrink as the scheduled lane takes
    over, and shrink *selectively*: the cases it drops are exactly the ones no
    lane stamped, so a gap on them would vanish from the figure planned against
    rather than being reported. So the count is the union of the stamped rows
    and :func:`~fedcourtsai.matrix.predicted_case_ids`, intersected with the
    walked slice.

    On the queued count — the one a repair is planned against — the gap is
    **keyed on the docket form's own primary document**, on
    :func:`corpus.is_scotus_application_form`: a cert-form row is measured
    against its ``petition`` (``queued_without_petition``), an application-form
    row against its ``application`` (``queued_without_application``). Two
    populations rather than one, because the two forms are opened by different
    filings and pooling them would report a docket as missing a document the
    Court never expected it to hold. Neither is a floor: an application docket
    that holds its application is as complete as a cert docket that holds its
    petition, and the count drains as the documents store — which is why each
    carries its own denominator (``queued_cert_forms``,
    ``queued_application_forms``, partitioning ``queued``), since a gap that
    drains is unreadable against a population it is not a gap over. The wide
    ``distributed`` stock stays petition-keyed and unfiltered, matching what it
    is. And because the route a real gap took is a per-case question — a case
    whose documents were never provisioned reads exactly like one whose fetch
    was attempted and served nothing — both classes are enumerated
    (``queued_without_petition_cases``, ``queued_without_application_cases``)
    and not only counted.

    Each gap also carries its **floor**: of the cases in it, how many hold a
    stored docket payload that carries the opening entry with no document behind
    it (:func:`_stored_payload_floor`). A gap the selector can see a link for is
    a provisioning gap and drains; a Rule 34.6 paper filing, and a legacy docket
    carrying no document links, do not — and reading the two as one number
    reports a converged corpus as a permanent defect. A case matching *no*
    opening entry is deliberately outside the floor and stays in the unexplained
    remainder, because on a modern docket that is a filing shape the selector
    cannot see rather than one the Court did not post. Read off the stored
    payload rather than a fresh fetch, so it is the floor as the corpus holds it
    and the fetching repair is what settles a case upstream has since posted a
    link for; and read only over the gap lists, so it costs one extra
    content-store read per gap case rather than per row of the frame.

    Split-aware by construction: every read goes through
    :func:`corpus.documents_for_case`, which the registered payload source
    serves from the per-case content store under the corpus-split mode and the
    blob's own tables otherwise. ``offloaded`` records which served this pass,
    since a blob-only read of a split corpus finds no documents at all and must
    not read as a corpus with none. One degradation the counts cannot
    self-limit on: served from the store, a document whose text leaf is missing
    reads back as ``text=""`` (:func:`~fedcourtsai.casestore.read_documents`),
    which is indistinguishable here from a scanned filing — the manifest
    served, so the case counts as reached. A partially mirrored store therefore
    inflates the very number this produces, and only the store's own
    completeness rules that out.

    The document fetch rides :func:`~fedcourtsai.pipeline.prefetch.prefetch_by_case`
    for the reason the questions-presented backfill does: offloaded, the read
    is a network GET per case and a serial walk of the population is the whole
    cost of the pass. Everything after the fetch is serial and in population
    order either way, so the two schedules count identically.
    """
    tallies = {
        (kind, segment): [0, 0]
        for segment in (SCORED_SEGMENT, REST_SEGMENT)
        for kind in TEXT_COVERAGE_KINDS
    }
    empty_documents: dict[str, list[str]] = {}
    queued_without_petition_cases: list[str] = []
    queued_without_application_cases: list[str] = []
    cases_read = unopened_petitions = 0
    oppositions = _CombinedOppositions()
    distributed_without_petition = queued_without_petition = queued_without_application = 0
    # Materialized before the fetch: `iter_rows` rides `conn`, which under the
    # offloaded schedule must not be walked while readers are in flight.
    rows = [row for row in corpus.iter_rows(conn, court="scotus") if corpus.is_live_slice(row)]
    segments = {
        row.case_id: SCORED_SEGMENT if _scored_segment(row) else REST_SEGMENT for row in rows
    }
    # `distribution_count` is None on a row whose proceedings were never parsed,
    # so a parsed non-zero count is the widest reading of "this case reached the
    # moment a document would be fetched". Wider than the set actually fetched
    # for: the whole pre-channel back catalogue distributed too, and nothing was
    # ever attempted for it. A stock, which is why `queued` is printed beside it.
    distributed = {row.case_id for row in rows if (row.distribution_count or 0) > 0}
    # The narrow denominator beside it: a missing petition costs a prediction
    # only where one was minted. Both lanes, since only one of them stamps —
    # the ledger read is what keeps a stamp-free scheduled mint inside the
    # figure a provisioning repair is planned against.
    predicted = predicted_case_ids(data_root)
    queued = {
        row.case_id for row in rows if row.predict_queued_at is not None or row.case_id in predicted
    }
    # The rows whose primary document is an `application` rather than a
    # `petition`. The frame is already SCOTUS-only, which is the gate the
    # predicate's callers owe.
    application_forms = {
        row.case_id for row in rows if corpus.is_scotus_application_form(row.docket_number)
    }
    case_ids = list(segments)
    with prefetch_by_case(
        case_ids,
        lambda case_id: corpus.documents_for_case(conn, case_id),
        thread_name_prefix="text-coverage",
    ) as fetched:
        for case_id, documents in fetched:
            segment = segments[case_id]
            counted = 0
            has_petition = has_application = False
            for document in documents:
                tally = tallies.get((document.kind, segment))
                if tally is None:  # a kind this measurement does not count
                    continue
                counted += 1
                has_petition = has_petition or document.kind == KIND_PETITION
                has_application = has_application or document.kind == KIND_APPLICATION
                tally[0] += 1
                if document.kind == KIND_BRIEF_IN_OPPOSITION:
                    oppositions.read(case_id, document.url, document.text, queued=case_id in queued)
                if not document.text.strip():
                    tally[1] += 1
                    empty_documents.setdefault(case_id, []).append(document.kind)
                    # Zero pages is `extract_pdf_text`'s could-not-open branch,
                    # not a page count with no text layer: a different repair.
                    if document.kind == KIND_PETITION and not document.pages:
                        unopened_petitions += 1
            # Counted kinds, not any document: the reach number must stay the
            # population the cuts are computed over as new kinds are stored.
            if counted:
                cases_read += 1
            # The wide stock stays petition-keyed and unfiltered, which is what
            # its field description says it is.
            if not has_petition and case_id in distributed:
                distributed_without_petition += 1
            # The queued gap is form-keyed: each docket form is measured against
            # the document that opens it, so neither count reports a docket as
            # missing a filing the Court never expected it to hold.
            if case_id in queued:
                if case_id in application_forms:
                    if not has_application:
                        queued_without_application += 1
                        queued_without_application_cases.append(case_id)
                elif not has_petition:
                    queued_without_petition += 1
                    queued_without_petition_cases.append(case_id)
    # The floor annotation, read after the walk and only over the gap cases —
    # a second content-store read each, over a list in the tens rather than the
    # thousands, so it is bought at the size of the gap and not of the frame.
    # Serial for the same reason: the pool exists for a per-case read of the
    # whole population, and this is not one.
    petition_floor = sum(
        _stored_payload_floor(conn, case_id, kind=KIND_PETITION)
        for case_id in queued_without_petition_cases
    )
    application_floor = sum(
        _stored_payload_floor(conn, case_id, kind=KIND_APPLICATION)
        for case_id in queued_without_application_cases
    )
    return TextCoverage(
        cases=len(case_ids),
        cases_read=cases_read,
        distributed=len(distributed),
        distributed_without_petition=distributed_without_petition,
        queued=len(queued),
        # The two form denominators partition `queued`, so each gap prints
        # against the population it drains from rather than against every
        # queued row of either form.
        queued_cert_forms=len(queued - application_forms),
        queued_application_forms=len(queued & application_forms),
        queued_without_petition=queued_without_petition,
        queued_without_application=queued_without_application,
        queued_without_petition_floor=petition_floor,
        queued_without_application_floor=application_floor,
        unopened_petitions=unopened_petitions,
        combined_oppositions=oppositions.combined,
        heading_only_oppositions=len(oppositions.heading_only_cases),
        heading_only_oppositions_queued=oppositions.heading_only_queued,
        partly_empty_oppositions=len(oppositions.partly_empty_cases),
        partly_empty_oppositions_queued=oppositions.partly_empty_queued,
        heading_only_opposition_cases=oppositions.heading_only_cases,
        partly_empty_opposition_cases=oppositions.partly_empty_cases,
        offloaded=corpus.payload_reads_offloaded(),
        # Zero-filled and ordered by construction (kind within segment), so the
        # report is the same shape whatever the corpus held.
        cuts=[
            TextCoverageCut(kind=kind, segment=segment, documents=stored, empty=blank)
            for (kind, segment), (stored, blank) in tallies.items()
        ],
        # `iter_rows` yields in case_id order, the prefetch preserves input
        # order, and `documents_for_case` orders by kind — so the ledgers are
        # deterministic on either schedule, without a re-sort.
        empty_documents=empty_documents,
        queued_without_petition_cases=queued_without_petition_cases,
        queued_without_application_cases=queued_without_application_cases,
    )


@dataclass(frozen=True)
class QpExtractRow:
    """One extract row: the whole input a ``qp-topic-v0`` labeler is entitled to.

    Text-only by design (``docs/qp-topic.md``) — no docket context, no case
    name, no outcome — so a label can never encode a decision the text
    predates. ``case_id`` and ``docket_number`` are the key *pair* the reference
    join is checked on, not context: a half-matching pair is a mis-join.
    """

    case_id: str
    docket_number: str
    text: str


@dataclass(frozen=True)
class QpExtract:
    """The rows one labeling run reads, plus what the pass declined to hand it."""

    rows: list[QpExtractRow]
    skipped: int


def _in_label_scope(row: corpus.CorpusRow) -> bool:
    """Whether a row belongs to the labeling extract's population.

    Exactly the frame the docket pack's question-presented topic section is
    computed over — SCOTUS, :func:`corpus.is_live_slice`,
    :func:`corpus.is_modern_cert` — so every labeled row has a published home
    and nothing in the section's frame is unlabelable. The live-slice clause is
    also what keeps the walk off hundreds of thousands of bulk-import rows, and
    it costs no coverage: documents reach the corpus only on that channel.

    Narrowing further is not free, and the predict-scope rules
    (:data:`corpus.OUT_OF_SCOPE_RULES`) are the tempting narrowing to reject.
    On a QP-bearing population the only one that bites is the in-forma-pauperis
    exclusion, while the hand reference set spans both fee streams — so an
    extract that dropped IFP rows would have to carry the reference set's own
    back in to keep the publication gate's coverage floor reachable, and an IFP
    row inside such an extract would then be a certain reference-set member.
    Fee class rides in the docket number every row carries, so that is a
    membership probe handed to the labeler, on a set whose membership predicts
    cert grants. The frame stays wide because the alternative leaks the
    measurement.
    """
    return corpus.is_live_slice(row) and corpus.is_modern_cert(row)


def questions_presented_extract(conn: corpus.ReadConnection, *, scoped: bool = True) -> QpExtract:
    """The stored ``questions-presented`` texts a labeling run reads.

    Two selections, and they read the corpus differently on purpose.

    ``scoped`` (the default, and the only form a dispatch uses) walks the
    labeling population — :func:`_in_label_scope` — and reads each case's
    documents through :func:`corpus.documents_for_case`, so the pass serves from
    the per-case content store wherever payload reads are offloaded and from the
    blob otherwise. That is the only shape that works under the corpus split at
    all: the split writer leaves the blob's ``documents`` table empty and the
    store is the system of record for it, so a bulk read of that table sees a
    payload-free index and reports nothing. Population-scale per-case reads go
    through :func:`~fedcourtsai.pipeline.prefetch.prefetch_by_case`, which pools
    them against the store and stays serial on the single-thread connection.

    ``scoped=False`` is the unscoped measurement form: one bulk join over the
    blob's own ``documents`` table, every stored questions-presented row
    whatever its case. It answers "what is in this blob" — a question about a
    file, not about a population — so against a split blob it returns nothing,
    correctly: the texts are not in the file. (Its CLI caller treats an empty
    result as a mis-wired run and exits non-zero, since an empty extract is
    never a labeling task.)

    A row whose case carries no docket number, or whose stored text is empty, is
    skipped and counted rather than guessed at: the docket number is half the
    key the reference join is checked on, and an empty extraction (what the
    extractor stores for a capture it cannot vouch for) is nothing to label.
    Rows come back in ``case_id`` order under either selection.
    """
    rows: list[QpExtractRow] = []
    skipped = 0

    def consider(case_id: str, docket_number: object, text: object) -> None:
        nonlocal skipped
        number = str(docket_number or "").strip()
        body = str(text or "")
        if not number or not body.strip():
            skipped += 1
            return
        rows.append(QpExtractRow(case_id, number, body))

    if scoped:
        scope = {
            row.case_id: row.docket_number
            for row in corpus.iter_rows(conn, court="scotus", live_slice=True)
            if _in_label_scope(row)
        }
        # `documents_for_case` never touches `conn` where payload reads are
        # offloaded (the registered source serves it, and its Protocol requires
        # tolerance of concurrent reads), which is what makes handing the call
        # to the prefetch pool's worker threads sound.
        with prefetch_by_case(
            sorted(scope),
            lambda case_id: corpus.documents_for_case(conn, case_id),
            thread_name_prefix="qp-extract",
        ) as fetched:
            for case_id, documents in fetched:
                stored = next(
                    (doc for doc in documents if doc.kind == KIND_QUESTIONS_PRESENTED), None
                )
                if stored is None or is_osg_url(stored.url):
                    # Not a skip: a case with no stored questions is outside the
                    # QP-bearing population, not a row the pass declined. So is
                    # one whose questions were cut from the Solicitor General's
                    # posted petition on a paper-only docket: the extract crosses
                    # a public artifact on the footing that its text is the
                    # Court's own record (docs/qp-topic.md).
                    continue
                consider(case_id, scope[case_id], stored.text)
        return QpExtract(rows, skipped)

    cursor = conn.execute(
        "SELECT d.case_id, c.docket_number, d.text, d.url FROM documents AS d "
        "LEFT JOIN cases AS c ON c.case_id = d.case_id "
        "WHERE d.kind = ? ORDER BY d.case_id",
        (KIND_QUESTIONS_PRESENTED,),
    )
    for record in cursor:
        if not is_osg_url(str(record[3] or "")):
            consider(str(record[0]), record[1], record[2])
    return QpExtract(rows, skipped)
