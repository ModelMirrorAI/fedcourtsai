"""Cert-disposition signal patterns over docket-entry / proceedings text.

The one deterministic instrument that reads a concrete cert disposition out of
free order-list language ("Petition DENIED.", "GVR'd", "certiorari granted"),
shared by every consumer that needs it — the live channel's ingest-time
resolution (:mod:`.ingest`), the historical loader (:mod:`.historical`), the
live reachability probe (:mod:`.liveprobe`), and the forward-provisioning
leakage guard (``provision-snapshot --refuse-terminal``), whose false-positive
cost is the cheapest of the family: one refused cell, no recorded fact.
A leaf module on purpose: it depends only on the shared schema, so the
consumers can never form an import cycle around it.

Because a match here *records ground truth* (disposition + decision date), the
patterns trade recall for precision: a shape that could also appear in a
pending-docket entry — a motion order reciting the petition as its object, a
party paper suggesting a vacatur — must not match. A deliberate miss falls to
the high-recall routing backstop
(:func:`fedcourtsai.pipeline.outcome.termination_signal`) for the shapes it
carries (Rule 39.8 IFP dismissals, cert-before-judgment denials and dismissals,
and a SCOTUS merits judgment), where a false positive only parks a case for
triage rather than fabricating ground truth; anything neither instrument reads is
an accepted residual, surfaced by re-running the reachability probe
(``fedcourts probe-live-terms``) — do that after any pattern change to
re-establish the recall claim over the live sample.

The cert-before-judgment *grant* is read here, not left to routing — start-
anchored to the disposition entry's own noun so the expedite-motion recital
stays a miss — because a decided grant otherwise only wastes a forward-predict
cell each cycle (its event never resolves to be scored); its denial and
dismissal siblings, whose miss costs nothing but a triage parking, stay
routing-only.

A mandatory-jurisdiction direct appeal reaches the same table on both sides of
:class:`~fedcourtsai.schemas.Disposition`'s convention. Its plenary-review
orders — probable jurisdiction noted, and jurisdiction postponed to the hearing
on the merits — read as ``granted`` and its vacate-and-remand as ``gvr``. Its
non-plenary exits read from a second table (:data:`_DIRECT_APPEAL_EXIT_SIGNALS`)
that only a docket-level reader can open: a summary affirmance ("Adjudged to be
AFFIRMED.", "The judgment is affirmed.", "Motion to affirm GRANTED.") as
``denied``, and a dismissal for want of a substantial federal question, for want
of jurisdiction, or as moot as ``dismissed``. Those words are also how a merits
judgment reads after argument on a granted cert docket, so the entry text alone
cannot say which it is; the docket can. :func:`docket_disposition_signals` opens
the exit table only on a docket whose own entries show a direct appeal (a
jurisdictional statement, a motion to affirm, a motion to dismiss or affirm),
and only up to the first entry that shows plenary review under way (argument,
merits briefing, a joint appendix), so the docket-level readers — ingest-time
resolution, the historical loader, the reachability probe and the forward
leakage guard — read both sides of a direct appeal while every entry-level
reader keeps the cert table alone (``docs/freeze-record.md``, the 2026-10-19 and
2026-10-22 direct-appeal entries).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime, timedelta
from types import MappingProxyType
from typing import Any, Literal

from dateutil import parser as date_parser

from ..schemas import GRANTED_DISPOSITIONS, ConferenceStep, ConferenceTransition, Disposition

# The cert noun the plain order rows read. Longest spelling first, so the short
# "petition for (a writ of) certiorari" form is taken whole rather than leaving
# its "for certiorari" in the verb gap.
_CERT_NOUN = (
    r"(?:petitions?\s+for\s+(?:a\s+)?(?:writs?\s+of\s+)?certiorari"
    r"|writs?\s+of\s+certiorari|cert\.?|petitions?)"
)

# Docket-entry text patterns that signal a concrete cert disposition. Each maps the
# matched phrase to a :class:`Disposition` and a short human label; the first match
# (scanned in order) wins, so the more specific GVR patterns precede bare "granted".
_ENTRY_SIGNALS: tuple[tuple[re.Pattern[str], Disposition, str], ...] = (
    # Grant/vacate/remand: its own `gvr` disposition (a grant on the binary axis,
    # but distinct from a plain merits cert grant on the label axis).
    (re.compile(r"\bgvr\b", re.IGNORECASE), Disposition.gvr, "GVR"),
    (
        re.compile(r"grant\w*.{0,60}?vacat\w*.{0,60}?remand\w*", re.IGNORECASE | re.DOTALL),
        Disposition.gvr,
        "GVR",
    ),
    # The bare vacate-and-remand order — no "grant" word at all. Two forms carry
    # it: the cert-track GVR whose order-list entry skips the grant recital, and
    # the mandatory-jurisdiction direct appeal ("Judgment VACATED and case
    # REMANDED for further consideration in light of ..."), which by convention
    # lands on the granted side like every GVR. Anchored to the *start of the
    # entry* — a disposition entry opens with its judgment ("Judgment VACATED
    # ...", "The judgment of the ... Circuit is vacated, and the case is
    # remanded ...") — so a party paper *reciting* a vacatur ("Brief of
    # respondent suggesting that the judgment be vacated and the case remanded
    # filed."), the SG's confession-of-error motion, and an en banc
    # panel-opinion vacatur never read as a disposition. The first gap is wide
    # enough for the prose form to name the lower court between "judgment" and
    # "vacated".
    (
        re.compile(
            r"^(?:the\s+)?judgment\b.{0,80}?\bvacated\b.{0,80}?\bremand\w*",
            re.IGNORECASE | re.DOTALL,
        ),
        Disposition.gvr,
        "GVR",
    ),
    # The three plain order rows share one cert noun (:data:`_CERT_NOUN`): the
    # petition in either number ("Petition DENIED.", "the petitions are
    # GRANTED."), the writ, the abbreviation, and the short "petition for
    # certiorari" the clerk writes without the writ ("The petition for
    # certiorari is GRANTED.") — whose "for certiorari" would otherwise sit
    # between the noun and the verb where the one-word gap cannot span it.
    (
        re.compile(_CERT_NOUN + r"\s+\w*\s*?denied", re.IGNORECASE),
        Disposition.denied,
        "cert denied",
    ),
    (
        re.compile(_CERT_NOUN + r"\s+\w*\s*?dismiss\w*", re.IGNORECASE),
        Disposition.dismissed,
        "cert dismissed",
    ),
    (
        re.compile(_CERT_NOUN + r"\s+\w*\s*?grant\w*", re.IGNORECASE),
        Disposition.granted,
        "cert granted",
    ),
    # Cert-before-judgment grant. The multi-word "before judgment" gap defeats the
    # single-word grant pattern above, so this names the shape explicitly. Start-
    # anchored — like the bare-vacate GVR row and the routing backstop's own CBJ
    # branch (``outcome._TERMINAL_ENTRY_RE``) — so the expedite *motion* reciting
    # the same noun phrase ("Motion ... to expedite consideration of the petition
    # for a writ of certiorari before judgment granted") opens with "Motion", so
    # the ``^`` anchor alone never lets it read here; ``_is_non_order_sentence``
    # is the second net for the rarer recital that *does* open with the petition
    # noun ("... before judgment granted filed."). Its
    # denial/dismissal siblings stay deliberate misses (routing-only): only the
    # grant is read, because a decided grant otherwise wastes forward-predict
    # cells every cycle. A CBJ grant that also vacates and remands is a GVR:
    # the short form is read by the grant/vacate/remand rows above (scanned
    # first), and the prose form — where the vacatur sentence names the lower
    # court and so escapes both those rows' windows — is re-labelled at the
    # use site by the `_gvr_tail` upgrade in `match_disposition_signal`.
    (
        re.compile(
            r"^(?:the\s+)?petitions? for (?:a )?writs? of certiorari before judgment "
            r"(?:is |are )?grant\w*",
            re.IGNORECASE,
        ),
        Disposition.granted,
        "cert granted before judgment",
    ),
    (re.compile(r"\bcertiorari denied\b", re.IGNORECASE), Disposition.denied, "cert denied"),
    (re.compile(r"\bcertiorari granted\b", re.IGNORECASE), Disposition.granted, "cert granted"),
    # The mandatory-jurisdiction direct appeal's plenary-review order, on the
    # grant side by the Disposition convention: it sets the appeal for briefing
    # and argument exactly as a cert grant does, so the merits proceeding opens
    # behind it. Two forms carry it — "Probable jurisdiction NOTED." (with or
    # without the copula, a limiting clause, or the argument-setting tail), and
    # the postponement, "Further consideration of the question of jurisdiction
    # [in this case] is POSTPONED to the hearing of the case on the merits.",
    # which the Court enters where it doubts its appellate jurisdiction: the
    # case is briefed and argued in full and the jurisdictional question is
    # decided with the merits, so it opens the same proceeding the noting does
    # (Rucho v. Common Cause, Trump v. New York). Both rows read only where the
    # phrase opens its sentence and the sentence names no docket number
    # (:func:`_off_its_sentence`): an order opens with the phrase, while a stay
    # order's "In the event probable jurisdiction is noted, ..." or a party
    # paper urging the noting opens with something else, and a combined order
    # naming "No. 21-1086" may be noting a different docket than the one whose
    # entry carries it. The non-order guard still runs on every match, so the
    # recital that does open with the phrase ("... noted filed.") is refused as
    # well. The appeal's opening filing ("Statement as to jurisdiction filed.")
    # and a motion to dismiss or affirm carry neither phrase.
    (
        re.compile(r"\bprobable\s+jurisdiction\s+(?:is\s+(?:hereby\s+)?)?noted\b", re.IGNORECASE),
        Disposition.granted,
        "probable jurisdiction noted",
    ),
    (
        re.compile(
            r"\bfurther\s+consideration\s+of\s+(?:the\s+)?question\s+of\s+(?:the\s+)?jurisdiction"
            + r"(?:\s+of\s+this\s+court)?(?:\s+in\s+this\s+case)?"
            + r"\s+(?:is\s+(?:hereby\s+)?)?postponed\s+(?:to|until)\s+(?:the\s+)?hearing\s+"
            + r"(?:of\s+(?:the\s+|this\s+)?case\s+)?on\s+(?:the\s+)?merits\b",
            re.IGNORECASE,
        ),
        Disposition.granted,
        "jurisdiction postponed to the merits",
    ),
)

# The mandatory-jurisdiction direct appeal's non-plenary exits, on the not-granted
# side by the Disposition convention: the Court disposes of the appeal without
# setting it for briefing and argument, and the judgment below stands or the
# appeal leaves the docket, which is what a cert denial or dismissal records on
# the binary axis. Read only through :func:`docket_disposition_signals` — never
# by an entry-level reader — because the words are the same ones a merits
# judgment uses after argument ("Judgment AFFIRMED."), and only the docket
# around the entry says whether plenary review happened. Scanned after
# :data:`_ENTRY_SIGNALS`, so a plenary-review row or a cert row in the same entry
# wins. Every row reads only where its phrase opens its sentence and the sentence
# names no docket number (:func:`_off_its_sentence`): a combined order disposing
# of "the appeal in No. 17-2" may be disposing of another docket, and a recital
# ("Brief ... in support of affirmance") opens with something else. Every row
# also stays behind the existing guards (:func:`_is_refused`), the motion-opening
# guard aside for the motion-to-affirm row, whose subject *is* the motion it
# decides; the partial-scope veto still refuses a scoped exit. Deliberate
# misses: a split order ("AFFIRMED in part and REVERSED in part", a dismissal
# "with respect to" one district beside an affirmance as to another), a bare
# "Appeal dismissed." that names no basis, and any exit whose entry names an
# opinion of the Court or a per curiam opinion (:data:`_OPINION_RE`).
#
# The dismissal rows come first, so an entry that dismisses in part and affirms
# in part reads ``dismissed`` rather than ``denied``; both are the not-granted
# side, so the order moves only the label axis.
_APPEAL_DISMISSED = r"\b(?:the\s+)?appeals?\s+(?:is\s+|are\s+)?(?:hereby\s+)?dismissed\s+"
_DIRECT_APPEAL_EXIT_SIGNALS: tuple[tuple[re.Pattern[str], Disposition, str], ...] = (
    (
        re.compile(
            _APPEAL_DISMISSED
            + r"for\s+(?:the\s+)?want\s+of\s+(?:a\s+)?(?:properly\s+presented\s+)?"
            + r"substantial\s+federal\s+questions?\b",
            re.IGNORECASE,
        ),
        Disposition.dismissed,
        "appeal dismissed for want of a substantial federal question",
    ),
    (
        re.compile(
            _APPEAL_DISMISSED + r"for\s+(?:the\s+)?(?:want|lack)\s+of\s+jurisdiction\b",
            re.IGNORECASE,
        ),
        Disposition.dismissed,
        "appeal dismissed for want of jurisdiction",
    ),
    (
        re.compile(_APPEAL_DISMISSED + r"as\s+moot\b", re.IGNORECASE),
        Disposition.dismissed,
        "appeal dismissed as moot",
    ),
    (
        re.compile(
            r"\b(?:the\s+)?motions?\s+(?:of\s+[^.;]{1,120}?\s+)?to\s+affirm\s+"
            + r"(?:is\s+|are\s+)?(?:hereby\s+)?granted\b",
            re.IGNORECASE,
        ),
        Disposition.denied,
        "motion to affirm granted",
    ),
    (
        re.compile(
            r"\b(?:adjudged\s+to\s+be\s+|(?:the\s+)?judgments?\s+(?:of\s+[^.;]{1,120}?\s+)?"
            + r"(?:is\s+|are\s+)?(?:hereby\s+)?)affirmed\b"
            + r"(?!\s+in\s+part)(?!\s+by\s+an\s+equally\s+divided)",
            re.IGNORECASE,
        ),
        Disposition.denied,
        "summary affirmance",
    ),
)

#: The rows that read only as the opening of a sentence naming no docket number
#: (:func:`_off_its_sentence`) — the direct appeal's plenary-review orders and
#: its non-plenary exits.
_SENTENCE_INITIAL_LABELS: frozenset[str] = frozenset(
    {"probable jurisdiction noted", "jurisdiction postponed to the merits"}
    | {label for _pattern, _disposition, label in _DIRECT_APPEAL_EXIT_SIGNALS}
)
#: The exit row whose subject is the motion it decides, so the motion-opening
#: guard (:func:`_is_non_order_sentence`) does not apply to it.
_MOTION_SUBJECT_LABELS: frozenset[str] = frozenset({"motion to affirm granted"})

# What marks a docket as a mandatory-jurisdiction direct appeal: the appellant's
# opening filing ("Statement as to jurisdiction filed.", an application to extend
# the time to file "a jurisdictional statement") and the appellee's answer to it
# ("Motion to affirm filed", "Motion to dismiss or affirm filed", "Motion to
# affirm or dismiss"). A cert docket carries none of these papers.
_DIRECT_APPEAL_MARK_RE = re.compile(
    r"\bjurisdictional\s+statement\b|\bstatement\s+as\s+to\s+jurisdiction\b"
    r"|\bmotions?\s+(?:of\s+[^.;]{1,120}?\s+)?to\s+(?:dismiss\s+or\s+)?affirm\b",
    re.IGNORECASE,
)
# What shows plenary review under way on the docket: the argument entry, merits
# briefing, and the joint appendix. Once an entry carries one, a later
# affirmance or dismissal is the judgment of a plenary proceeding (whose noting
# a resolver row may have missed), never a summary exit.
_PLENARY_TRACE_RE = re.compile(
    r"^\s*argued\b|\bset\s+for\s+(?:oral\s+)?argument\b|\bbriefs?\s+on\s+the\s+merits\b"
    r"|\bjoint\s+appendix\b",
    re.IGNORECASE,
)
# An exit entry naming an opinion of the Court, or a per curiam opinion, is a
# decided case rather than a summary order; the exit table does not read it.
_OPINION_RE = re.compile(
    r"\bopinion\s+of\s+the\s+court\b|\bdelivered\s+the\b|\bper\s+curiam\b", re.IGNORECASE
)
# A docket number in the sentence ("No. 21-1086", "Nos. 24-109 and 24-110"):
# the order may be disposing of another docket than the one whose entry it is.
_DOCKET_NUMBER_RE = re.compile(r"\bNos?\.\s*\d", re.IGNORECASE)

# The GVR upgrade's tail: an order sentence, elsewhere in a granted entry,
# that vacates and remands the judgment. Matched per sentence and anchored to
# the sentence's own subject — what actually defeats the bare-vacatur row on
# the prose form is that row's *entry-start* `^` anchor, since the vacatur is
# the entry's second sentence there — with the ordering voice required so a
# narrative or suggested vacatur ("the judgment ... was vacated last Term",
# "suggests that the judgment be vacated") never re-labels a real merits
# grant. That voice takes two forms. The prose copula ("is/are [hereby]
# vacated") carries the voice test in the words. The terse clerk form
# ("Judgment of the ... Court VACATED and case REMANDED") has no copula at
# all — its signature is the subject noun phrase running straight into the
# capitalized verb — so it is admitted case-sensitively via the scoped
# `(?-i:...)` group, barred by lookbehind where an auxiliary, "previously" /
# "already", or a comma (the citation-recital shape, "..., VACATED AND
# REMANDED (9th Cir. 2024)") marks a capitalized participle as narrative.
# Two accepted residuals, one per side: a capitalized participle behind an
# unlisted narrative marker would still upgrade, and a comma'd clerk variant
# would miss and keep its grant label — the miss is the cheap side, because
# a false upgrade is costlier than a miss on the label axis (`gvr` leaves
# the merits population silently), which is why every bound here is tight
# even though the upgrade can never *create* a disposition. The gaps only
# need to span a named lower court between "judgment" and "vacated".
_GVR_TAIL_RE = re.compile(
    r"^(?:the\s+)?judgment\b.{0,120}?\b(?:(?:is|are)\s+(?:hereby\s+)?vacated"
    r"|(?<!\bwas\s)(?<!\bwere\s)(?<!\bbe\s)(?<!\bbeen\s)(?<!\bbeing\s)"
    r"(?<!\bpreviously\s)(?<!\balready\s)(?<!,\s)(?-i:VACATED))\b"
    r".{0,120}?\bremand\w*",
    re.IGNORECASE | re.DOTALL,
)

# How much text around a matched signal to surface as evidence.
_SNIPPET_PAD = 40


# Sentence-level rejections for pending-docket text that carries disposition
# words without deciding anything, derived from a survey of every matched entry
# in the corpus. Three shapes exist in the wild or in the clerk's known repertoire
# (the third, the conditional, is described with its pattern below):
#   - a docketing *recital* — the sentence ends in "filed", so any disposition
#     words inside are quoted or conditional, never an order ("Motion of
#     petitioner to expedite consideration of the petition ... in the event the
#     petition is granted filed."); this shape fabricated a real corpus row's
#     grant, with the motion's filing date as the "decision" date;
#   - the order *on a motion about the petition* — the sentence's subject is a
#     motion (or an application, or a party's request) and the petition reaches
#     it only as that motion's **object**, so the trailing verb grants or denies
#     the motion and says nothing about the petition. The clerk writes this
#     shape a dozen ways, and each one fabricates a cert grant dated to an
#     ancillary order: "The motions to extend the time to file responses to the
#     petition for a writ of certiorari are granted ...", "Motion to delay
#     distribution of the petition for a writ certiorari granted.",
#     "Petitioner's request to delay distribution of the petition granted.",
#     "Motion to unseal the petition for a writ of certiorari GRANTED.",
#     "Joint motion to defer consideration of the petition ... GRANTED."
# What separates that class from the compound orders that *do* decide the
# petition is not the motion's purpose — enumerating those is a losing race
# against the clerk's vocabulary — but the petition's **grammatical role**. In
# every real compound the petition is a *conjunct of the ordering subject*, and
# the clerk marks the conjunction with "and": "The motion to expedite and the
# petition for a writ of certiorari are GRANTED.", the Rule 39.8 pair "The
# motion for leave to proceed in forma pauperis is denied, and the petition ...
# is dismissed.", the IFP grant "Motion to proceed in forma pauperis and
# petition for a writ of certiorari GRANTED.", and the stay-treated-as-cert
# grant "The application is also treated as a petition ..., and the petition is
# granted." So the guard fires on a motion-opening sentence *unless* it carries
# that conjunction — a rule about grammar, which the clerk's wording obeys even
# where a rule about motion purposes would need extending.
# One accepted residual, on the cheap side: a motion- or
# application-opening sentence that granted the petition without conjoining it
# would be suppressed and left to the routing backstop. Price that side at all
# three of its costs before widening this guard again, because two of them are
# not the obvious one: the missed grant wastes a forward-predict cell each
# cycle, ``provision-snapshot --refuse-terminal`` stops refusing a docket that
# is in fact decided, and — since
# :func:`fedcourtsai.disposition_convergence._recording_entry` reads a
# suppressed grant sentence as proof that a stored ``granted`` was a parse
# gap — a newly suppressed *real* grant order would read as one to withdraw.
# The bound still sits on that side: a fabricated grant records ground truth
# that never happened, on every one of those surfaces at once.
# The subject word carries an optional short qualifier ("Joint motion", "Consent
# motion", "Petitioner's motion", "The Special Counsel's request") — up to two
# qualifier words after an optional leading article, so "The unopposed joint
# motion ..." still anchors. The bound is what keeps the anchor meaning *the
# sentence's subject is a motion* rather than "a motion is mentioned somewhere
# ahead of the disposition word". The qualifier class admits both apostrophes
# the clerk types — ASCII and the typographic U+2019 — so a possessive qualifier
# counts as one word rather than splitting the bound. "Request" sits beside
# "motion" and "application" because the clerk uses it for the same papers
# ("Petitioner's request to delay distribution of the petition granted."); the
# conjunction escape is what keeps the one real grant written that way ("The
# Special Counsel's request to treat the stay application as a petition ..., and
# that petition is granted ...") readable.
_FILED_RECITAL_RE = re.compile(r"\bfiled\s*\.?\s*$", re.IGNORECASE)
_MOTION_OPEN_RE = re.compile(
    r"^\s*(?:the\s+)?(?:[\w'\u2019-]+\s+){0,2}?(?:motions?|applications?|requests?)\b",
    re.IGNORECASE,
)
# The petition conjoined into the ordering subject. Anchored on "and" running
# straight into the cert noun through at most one determiner, so the *motion's*
# own coordination ("... and to delay distribution of the petition ...") is
# never mistaken for it: there "and" is followed by the second infinitive, not
# by the noun. "and the time is extended" — the tail of every extension order —
# fails on the same anchor.
# The bare "petition" alternative is what admits the stay-treated-as-cert grant,
# whose conjunct names no writ ("..., and the petition is granted (case No.
# 25-332)"), so it cannot require the cert noun phrase. It excludes the *other*
# petitions the clerk conjoins instead — rehearing, leave, mandamus — with a
# lookahead that rejects a following "for" unless what it introduces is a writ
# of certiorari. Left loose, "and the petition for rehearing is denied" would
# read as the cert petition's own conjunct.
_CONJOINED_PETITION_RE = re.compile(
    r"\band\s+(?:the\s+|a\s+|that\s+|its\s+)?"
    r"(?:petitions?(?!\s+for\s+(?!(?:a\s+)?writs?\s+of\s+certiorari))"
    r"|writs?\s+of\s+certiorari|certiorari)\b",
    re.IGNORECASE,
)
# A **conditional** on the petition's fate decides nothing about it. A stay or
# recall-of-mandate order pending certiorari ends with the clerk's standard
# termination clause — "Should the petition for a writ of certiorari be denied,
# this stay shall terminate automatically. In the event the petition for a writ
# of certiorari is granted, the stay shall terminate upon the sending down of
# the judgment of this Court." — which puts the cert noun beside both verbs
# without ordering either; read as an order, its first sentence dates a denial
# to the stay order on a docket the Court goes on to grant. The conditional opens
# the clause the cert noun sits in, so the guard keys on the conjunction running
# into the noun through at most one determiner ("both petitions" on a stay
# covering two dockets), wherever in the sentence it falls — the clause trails
# as often as it leads ("... shall terminate automatically if the petition is
# denied").
_CONDITIONAL_PETITION_RE = re.compile(
    r"\b(?:should|if|unless|in\s+the\s+event(?:\s+that)?)\s+"
    r"(?:(?:the|a|such|that|any|both|either|each|these|those)\s+)?"
    r"(?:petitions?|writs?|certiorari)\b",
    re.IGNORECASE,
)
# A **partial** exit is not the petition's disposition. The clerk marks one with
# its scope — "Petition for writ of certiorari dismissed under Rule 46 only as to
# petitioner Smith.", "The petition ... is dismissed only with respect to the
# judgment in ...", "Petition DENIED as to Question 2" beside a grant limited to
# Question 1 — and the petition stays live for the rest: the docket goes on to
# its grant, its GVR or its denial. Read on the denial and dismissal rows only,
# where a scoped order would otherwise record the whole petition's exit; a grant
# limited in scope is still a grant. The same partial/whole line
# :mod:`fedcourtsai.pipeline.judgment` draws for a merits termination.
# A party scope counts only where the clerk marks it as partial — "only", or a
# party named after the role ("as to petitioner Smith") — because the bare role
# is also how a whole exit is written on a one-petitioner docket ("Petition
# dismissed as to the petitioner pursuant to Rule 46."). A question scope always
# counts: a petition has no single question to be the whole of.
_PARTIAL_SCOPE_RE = re.compile(
    r"\bonly\s+(?:as\s+to|with\s+respect\s+to)\b"
    r"|\bas\s+to\s+(?:petitioners?|respondents?|appellants?|appellees?)\s+(?-i:[A-Z])"
    r"|\bas\s+to\s+(?:the\s+)?questions?\b",
    re.IGNORECASE,
)
#: The rows a partial scope vetoes — the exits, never the grant family.
_EXIT_DISPOSITIONS: frozenset[Disposition] = frozenset({Disposition.denied, Disposition.dismissed})

# Candidate sentence boundaries; a semicolon counts so a trailing "...filed"
# clause never swallows the genuine order before it ("Petition GRANTED;
# statement of Justice Alito filed.").
_SENTENCE_END_RE = re.compile(r"(?<=[.!?;])\s+")
# A period that ends one of these is a citation/abbreviation, not a sentence —
# "No. 25-332", "ECF Doc. 52", "Trump v. Anderson", "U. S.", "Acme Inc." A
# false boundary here would strip the guard's anchors (a fragment losing its
# motion-word opening, or a recital losing its terminal "filed"), so the
# splitter must merge through them; merging is strictly safe for the guards.
_ABBREVIATION_TAIL_RE = re.compile(r"(?:\bNos?|\bv|\bvs|\bInc|\bCorp|\bDoc|\b[A-Z])\.$")


def _sentence_boundaries(text: str) -> list[int]:
    """Start offsets of each sentence in ``text``, abbreviation-aware."""
    starts = [0]
    for boundary in _SENTENCE_END_RE.finditer(text):
        if _ABBREVIATION_TAIL_RE.search(text, 0, boundary.start()):
            continue
        starts.append(boundary.end())
    return starts


def _containing_sentence(text: str, position: int) -> str:
    """The sentence of ``text`` that contains character ``position``."""
    starts = _sentence_boundaries(text)
    start = max(s for s in starts if s <= position)
    later = [s for s in starts if s > position]
    return text[start : later[0] if later else len(text)]


def _off_its_sentence(text: str, start: int, label: str) -> bool:
    """Whether a sentence-initial row's match at ``start`` is not read at all.

    True for a row in :data:`_SENTENCE_INITIAL_LABELS` whose match does not
    open its sentence — anything but whitespace sits between the sentence
    start the walker finds (:func:`_sentence_boundaries`) and the match — or
    whose sentence names a docket number. False for every other row. A match
    skipped here is neither read nor refused: it is not an order on this
    docket, so it is no grant a parser ever stood behind either, and
    :func:`refused_grant_sentence` passes over it rather than quoting it.
    """
    if label not in _SENTENCE_INITIAL_LABELS:
        return False
    sentence_start = max(s for s in _sentence_boundaries(text) if s <= start)
    if text[sentence_start:start].strip():
        return True
    return bool(_DOCKET_NUMBER_RE.search(_containing_sentence(text, start)))


def _is_non_order_sentence(sentence: str) -> bool:
    """Whether disposition words in this sentence decide nothing (see above)."""
    if _FILED_RECITAL_RE.search(sentence) or _CONDITIONAL_PETITION_RE.search(sentence):
        return True
    return bool(_MOTION_OPEN_RE.match(sentence)) and not _CONJOINED_PETITION_RE.search(sentence)


def _is_refused(sentence: str, disposition: Disposition, label: str = "") -> bool:
    """Whether a ``disposition`` match in this sentence is refused as an order.

    The non-order guard for every row, plus the partial-scope veto for the
    exits (:data:`_EXIT_DISPOSITIONS`): a scoped denial or dismissal is a step
    on a docket that goes on, not the petition's disposition. A row in
    :data:`_MOTION_SUBJECT_LABELS` decides the motion that opens its sentence,
    so for it the motion-opening half of the guard is skipped and only the
    recital and conditional halves run.
    """
    if label in _MOTION_SUBJECT_LABELS:
        if _FILED_RECITAL_RE.search(sentence) or _CONDITIONAL_PETITION_RE.search(sentence):
            return True
    elif _is_non_order_sentence(sentence):
        return True
    return disposition in _EXIT_DISPOSITIONS and bool(_PARTIAL_SCOPE_RE.search(sentence))


def _signal_tables(
    text: str, direct_appeal_exit: bool
) -> tuple[tuple[re.Pattern[str], Disposition, str], ...]:
    """The rows a match over ``text`` scans, in scan order.

    :data:`_ENTRY_SIGNALS` always; :data:`_DIRECT_APPEAL_EXIT_SIGNALS` after it
    only where the docket-level reader opened the exit table for this entry
    (``direct_appeal_exit``) and the entry names no opinion (:data:`_OPINION_RE`).
    """
    if direct_appeal_exit and not _OPINION_RE.search(text):
        return _ENTRY_SIGNALS + _DIRECT_APPEAL_EXIT_SIGNALS
    return _ENTRY_SIGNALS


def is_direct_appeal_docket(texts: Iterable[str]) -> bool:
    """Whether a docket's entries mark it as a mandatory-jurisdiction direct appeal.

    Some entry carries a paper only an appeal carries
    (:data:`_DIRECT_APPEAL_MARK_RE`): a jurisdictional statement, a motion to
    affirm, a motion to dismiss or affirm. Read over the whole docket, wherever
    the entry sits.
    """
    return any(_DIRECT_APPEAL_MARK_RE.search(text) for text in texts)


def direct_appeal_exit_gates(texts: Sequence[str]) -> list[bool]:
    """Per entry, in docket order, whether the direct-appeal exit table may read it.

    All ``False`` unless some entry on the docket marks it as a direct appeal
    (:data:`_DIRECT_APPEAL_MARK_RE`: a jurisdictional statement, a motion to
    affirm, a motion to dismiss or affirm). On such a docket an entry is open
    until an *earlier* entry shows plenary review under way
    (:data:`_PLENARY_TRACE_RE`), and closed from there on, so the affirmance
    that follows argument is never read as a summary one. The mark is read over
    the whole docket, which is safe because it is a paper only an appeal
    carries, wherever it sits.
    """
    if not is_direct_appeal_docket(texts):
        return [False] * len(texts)
    gates: list[bool] = []
    plenary = False
    for text in texts:
        gates.append(not plenary)
        plenary = plenary or bool(_PLENARY_TRACE_RE.search(text))
    return gates


def docket_disposition_signals(
    texts: Sequence[str],
) -> list[tuple[Disposition, str, str] | None]:
    """:func:`match_disposition_signal` over every entry of one docket, in docket order.

    The docket-level reading every resolver that holds the whole docket takes,
    so a direct appeal's non-plenary exit reads where the docket shows one
    (:func:`direct_appeal_exit_gates`) and nowhere else. The caller keeps its
    own rule about which match decides — the first, for every cert-stage
    resolver.
    """
    gates = direct_appeal_exit_gates(texts)
    return [
        match_disposition_signal(text, direct_appeal_exit=gate)
        for text, gate in zip(texts, gates, strict=True)
    ]


def refused_grant_sentence(text: str) -> str | None:
    """The sentence in ``text`` a cert grant would be read out of but for the guard.

    The inverse of :func:`match_disposition_signal` over the grant family: it
    returns the sentence that carries a grant-shaped match and is refused by
    :func:`_is_non_order_sentence` — the ancillary motion order, the docketing
    recital, or a conditional on the petition's fate (a stay order's "In the
    event the petition ... is granted") — whitespace-collapsed for quoting.
    ``None`` when no grant-shaped match is refused here, which includes every
    entry whose grant *does* read (that one is
    :func:`match_disposition_signal`'s answer, not this one).

    It exists because a committed ``granted`` label is a claim about text, and
    the only way to tell a **parse gap** from a faithful record of an older
    vocabulary is to find the text the claim was read out of and see whether
    today's parser still stands behind it. The convergence sweep
    (:func:`fedcourtsai.disposition_convergence._recording_entry`) asks exactly
    that, and a sentence returned here is its evidence: this is what a grant was
    read from, and it is not an order on the petition. Nothing else may treat
    the return as a disposition — it is a *refused* read, surfaced for audit,
    which is why it comes back as prose rather than as a
    :class:`~fedcourtsai.schemas.Disposition`.
    """
    for pattern, disposition, label in _ENTRY_SIGNALS:
        if disposition not in GRANTED_DISPOSITIONS:
            continue
        position = 0
        while (match := pattern.search(text, position)) is not None:
            sentence = _containing_sentence(text, match.start())
            if not _off_its_sentence(text, match.start(), label) and _is_non_order_sentence(
                sentence
            ):
                return " ".join(sentence.split())
            position = match.end()
    return None


def refused_exit_sentence(text: str) -> str | None:
    """The sentence in ``text`` a denial or dismissal would be read out of but for the guards.

    :func:`refused_grant_sentence`'s twin over the exits: the sentence carrying a
    denial- or dismissal-shaped match that the order guard or the partial-scope
    veto refuses (:func:`_is_refused`) — the stay order's termination
    conditional, the Rule 46 dismissal "only as to" one petitioner —
    whitespace-collapsed for quoting. ``None`` when no exit-shaped match is
    refused here.

    The convergence sweep's warrant for restoring a grant
    (:func:`fedcourtsai.disposition_convergence._recorded_exit`): a committed
    ``denied`` or ``dismissed`` dated to an entry whose only exit words are
    this sentence was read out of text today's parser does not stand behind.
    Like its twin it is a *refused* read, surfaced for audit, never a
    disposition.
    """
    for pattern, disposition, _label in _ENTRY_SIGNALS:
        if disposition not in _EXIT_DISPOSITIONS:
            continue
        position = 0
        while (match := pattern.search(text, position)) is not None:
            sentence = _containing_sentence(text, match.start())
            if _is_refused(sentence, disposition):
                return " ".join(sentence.split())
            position = match.end()
    return None


_MOOTNESS_RE = re.compile(r"\bmoot\w*\b", re.IGNORECASE)
# Comma-conjoined clauses within one order sentence rule independently; the
# bare "and" without a comma stays one clause ("Judgment VACATED and case
# REMANDED ... as moot" must keep its mootness basis).
_CLAUSE_SPLIT_RE = re.compile(r",\s+and\s+", re.IGNORECASE)


def mootness_disposition(text: str, *, direct_appeal_exit: bool = False) -> bool:
    """Whether ``text``'s disposition order is mootness practice, not a merits call.

    True when the matched disposition's *own sentence* carries mootness language
    — the Munsingwear vacatur ("Judgment VACATED and case REMANDED ... with
    instructions to dismiss the case as moot") or a plain dismissal as moot.
    Such an order's wording tracks the Court's vacatur practice rather than
    cert-worthiness, so scoring segments these cells into their own leaderboard
    stratum (see ``Outcome.disposition_basis``). Sentence-scoped on purpose: a
    denial followed by a separate sentence discussing mootness stays a merits
    disposition. False when no disposition matches at all. ``direct_appeal_exit``
    is :func:`match_disposition_signal`'s, so the basis is read off the match
    that reader takes — an appeal "dismissed as moot" among them.
    """
    for pattern, matched_disposition, label in _signal_tables(text, direct_appeal_exit):
        position = 0
        while (match := pattern.search(text, position)) is not None:
            if _off_its_sentence(text, match.start(), label) or _is_refused(
                _containing_sentence(text, match.start()), matched_disposition, label
            ):
                position = match.end()
                continue
            # The GVR patterns can span sentences ("Petition GRANTED. Judgment
            # VACATED ... as moot."), so the basis reads the whole sentence
            # window the match covers — then narrows to the comma-conjoined
            # clause(s) the match actually sits in, so a compound order pairing
            # a motion "denied as moot" with the cert denial ("... is denied as
            # moot, and the petition ... is denied.") never retro-tags the
            # merits denial as mootness practice.
            starts = _sentence_boundaries(text)
            window_start = max(s for s in starts if s <= match.start())
            later = [s for s in starts if s >= match.end()]
            window = text[window_start : later[0] if later else len(text)]
            clause_starts = [0] + [boundary.end() for boundary in _CLAUSE_SPLIT_RE.finditer(window)]
            rel_start, rel_end = match.start() - window_start, match.end() - window_start
            clause_from = max(c for c in clause_starts if c <= rel_start)
            clause_after = [c for c in clause_starts if c >= rel_end]
            clause = window[clause_from : clause_after[0] if clause_after else len(window)]
            if _MOOTNESS_RE.search(clause):
                return True
            # The prose Munsingwear: the grant row wins, the GVR upgrade in
            # `match_disposition_signal` re-labels the entry off the vacatur
            # sentence — so the basis must read that sentence's own wording
            # too, or the pair would record a merits GVR (`gvr` + `standard`)
            # for a vacatur ordered "with instructions to dismiss as moot".
            if matched_disposition is Disposition.granted:
                tail = _gvr_tail_sentence(text)
                if tail is not None:
                    return bool(_MOOTNESS_RE.search(tail))
            return False
    return False


def _gvr_tail_sentence(text: str) -> str | None:
    """The order sentence in ``text`` that vacates and remands the judgment.

    Per sentence, subject-anchored, in the ordering voice — the prose copula
    or the terse clerk form (see ``_GVR_TAIL_RE``) — and
    still behind the non-order-sentence guard — a party paper suggesting a
    vacatur ("Brief of respondent suggesting that the judgment be vacated and
    the case remanded filed.") is a recital, not an order, and must not turn
    the grant beside it into a GVR. Returns the sentence so the mootness basis
    can read the vacatur's own wording, not just the grant's.
    """
    starts = _sentence_boundaries(text)
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(text)
        # Collapsed to single spaces before matching: the narrative-marker
        # lookbehinds are fixed-width, so an interior double space (which
        # upstream entry text does carry — ingestion strips but never
        # collapses) would otherwise un-bar every one of them.
        sentence = " ".join(text[start:end].split())
        if _GVR_TAIL_RE.match(sentence) and not _is_non_order_sentence(sentence):
            return sentence
    return None


def match_disposition_signal(
    text: str, *, direct_appeal_exit: bool = False
) -> tuple[Disposition, str, str] | None:
    """First cert-disposition signal in ``text``, as (disposition, label, snippet).

    ``None`` when no order language matches — the caller's cue that the text
    carries no machine-readable cert disposition. A match inside a non-order
    sentence (a filing recital, an order on a motion about the petition) is skipped and the
    scan continues, so a later genuine order in the same entry still reads.

    ``direct_appeal_exit`` opens the direct appeal's non-plenary exit table
    (:data:`_DIRECT_APPEAL_EXIT_SIGNALS`) behind the cert table. It is the
    docket's answer, not the entry's — :func:`docket_disposition_signals` gives
    it — so an entry-level caller leaves it off and reads the cert table alone.
    """
    for pattern, disposition, label in _signal_tables(text, direct_appeal_exit):
        position = 0
        while (match := pattern.search(text, position)) is not None:
            if _off_its_sentence(text, match.start(), label) or _is_refused(
                _containing_sentence(text, match.start()), disposition, label
            ):
                position = match.end()
                continue
            start = max(0, match.start() - _SNIPPET_PAD)
            end = min(len(text), match.end() + _SNIPPET_PAD)
            snippet = " ".join(text[start:end].split())
            if disposition is Disposition.granted and _gvr_tail_sentence(text) is not None:
                # A grant whose entry also vacates and remands the judgment is
                # a GVR wearing prose: the CBJ form names the lower court
                # between "granted" and "vacated", so the gap-bounded GVR rows
                # above miss it and the grant row wins. Upgrading here rather
                # than widening those gaps keeps the table's precision — the
                # upgrade can never invent a disposition where none matched.
                return Disposition.gvr, "GVR", snippet
            return disposition, label, snippet
    return None


# The order-list notations that record a noted dissent from — or a statement
# respecting — a denial of certiorari. Four templates, because the clerk spells
# one fact four ways and no single phrase covers them:
#   - the explicit dissent ("... dissenting from the denial of certiorari");
#   - the would-grant vote, which is a dissent recorded as a vote rather than a
#     writing ("Justice Thomas would grant the petition ...");
#   - the statement respecting the denial, which is not a dissent but is the
#     same observable — a Justice wrote separately about this denial;
#   - the bare notation ("Justice Sotomayor, dissenting."), which names no
#     denial of its own and therefore only counts inside a denial order (see
#     :func:`dissent_from_denial`).
# Each gap is bounded by `[^.;]` rather than by the sentence walker: order-list
# notations run to a period or a semicolon, so the bound keeps a notation and its
# scope in one place. It is close to the walker's split but not identical —
# stricter on an abbreviation period, which the walker merges through, and looser
# on `!`/`?`, which no order list uses — and the difference is immaterial to
# these four shapes.
_DISSENT_FROM_DENIAL_RE = re.compile(r"\bdissenting\s+from\s+the\s+denial\b", re.IGNORECASE)
_WOULD_GRANT_RE = re.compile(r"\bwould\s+grant\s+the\s+petitions?\b", re.IGNORECASE)
_RESPECTING_DENIAL_RE = re.compile(
    r"\bjustices?\b[^.;]{0,160}?\brespecting\s+the\s+denial\b", re.IGNORECASE
)
_BARE_DISSENT_RE = re.compile(
    r"\b(?:chief\s+)?justices?\s+[A-Za-z][A-Za-z'.-]*\b[^.;]{0,160}?,\s*dissenting\b",
    re.IGNORECASE,
)

#: The three notations that name the denial themselves, so they read on their
#: own entry — an order list files a statement respecting a denial as its own
#: line, with no disposition words beside it.
_SELF_ANCHORED_DISSENT_RES = (
    _DISSENT_FROM_DENIAL_RE,
    _WOULD_GRANT_RE,
    _RESPECTING_DENIAL_RE,
)


def dissent_from_denial(text: str) -> bool:
    """Whether this entry's order text records a noted dissent from a denial.

    **Aggregated existence only**: *that* some Justice dissented from, or wrote
    respecting, the denial — never which Justice, and never how many. The
    per-Justice form is deliberately not readable from here
    (``docs/outcome-decomposition.md``, the eight tests' volume condition): such
    notings sit near one percent of petitions and concentrate in two Justices,
    so the fine claim collapses to a Bernoulli draw while the aggregate does
    not.

    The entry's **own disposition** is the guard, read through
    :func:`match_disposition_signal` so the module's non-order-sentence rejects
    (a filing recital, an order on a motion about the petition) apply here unchanged: an entry
    whose order is a grant, a GVR or a dismissal records no dissent *from a
    denial*, whatever separate writings it also notes, so it reads False. An
    entry carrying no disposition at all — the statement filed on its own line —
    still reads, on the self-anchored notations only.

    The filing-recital rejection is deliberately **not** applied to the
    notations themselves. A dissent is routinely docketed as a filing
    ("Statement of Justice Alito, dissenting, filed."), so suppressing recitals
    here would drop exactly the shape the claim is about — the opposite of what
    the guard does for a disposition, where a recital would fabricate ground
    truth.

    One accepted residual, and it runs the safe way: a bare "Statement of Justice
    Alito filed." on an entry of its own spells none of the four notations and
    carries no disposition to anchor the bare-dissent shape, so it reads False.
    Naming a Justice is not itself the observable — the claim is about a
    *dissent or a statement respecting the denial*, and an entry that says
    neither is a miss rather than a signal. A false negative costs one unread
    denial; a false positive would commit a fact to the ground-truth record.
    """
    signal = match_disposition_signal(text)
    if signal is not None and signal[0] is not Disposition.denied:
        return False
    if any(pattern.search(text) for pattern in _SELF_ANCHORED_DISSENT_RES):
        return True
    # The bare notation names no denial, so it counts only where this entry's
    # own order is one; alone it is as likely to be a merits dissent.
    return signal is not None and _BARE_DISSENT_RE.search(text) is not None


# The two docket-progress signals the salience score reads. Defined here, beside
# the disposition patterns, because two consumers need them over two different
# shapes: ingest reads them off a synthesized entry list on the way into the
# corpus, and provisioning reads them off a raw snapshot payload to record what a
# cell could actually see. One definition, so a pattern change cannot move only
# one of those.
DISTRIBUTED_RE = re.compile(r"DISTRIBUTED\s+for\s+Conference\s+of\s+([\d/A-Za-z, ]+)", re.I)
CVSG_RE = re.compile(r"Solicitor\s+General\s+is\s+invited\s+to\s+file", re.I)

# The entry-initial reading of the same phrase. A conference distribution the
# clerk enters for the *petition* opens its entry with the word; a distribution
# of some ancillary paper always names that paper first ("Motion (25M82)
# DISTRIBUTED for Conference of …", "Application (23A242) DISTRIBUTED for
# Conference of …", "Suggestion of mootness DISTRIBUTED for Conference of …"),
# so the leading position is what separates the petition's own trajectory from
# traffic riding beside it.
_DISTRIBUTED_ENTRY_INITIAL_RE = re.compile(
    r"^\s*DISTRIBUTED\s+for\s+Conference\s+of\s+([\d/A-Za-z, ]+)", re.I
)

#: The registered distribution parses, keyed by label. The *count* of conference
#: distributions is a versioned input to the salience band
#: (``docs/salience.md``), so which phrase-reading produced a count has to be
#: nameable rather than implied by whichever pattern was live: a parse is added
#: here, never edited, and each salience version pins the one it was fitted on
#: (:attr:`~fedcourtsai.pipeline.salience.SalienceScorer.distribution_parse`).
#:
#: Every parse captures the conference phrase in group 1 and is read with
#: ``.search``. ``dist-v2``'s ``^`` anchor is what excludes an ancillary paper's
#: distribution. ``dist-v3`` reads the same anchored phrase and also leaves out
#: an entry dated before the docket's docketed date
#: (:data:`DOCKETED_BOUND_PARSES`). All three feed the same date parse and the
#: same distinct-date dedupe below. The two counters — ingest's over a
#: synthesized entry list, the snapshot reader's over a raw payload — take
#: their pattern and their docketed-date rule from here
#: (:func:`distribution_match`), so a parse cannot move for only one of them.
DISTRIBUTION_PARSES: Mapping[str, re.Pattern[str]] = MappingProxyType(
    {
        "dist-v1": DISTRIBUTED_RE,
        "dist-v2": _DISTRIBUTED_ENTRY_INITIAL_RE,
        "dist-v3": _DISTRIBUTED_ENTRY_INITIAL_RE,
    }
)

#: The parses that read a distribution as the petition's own only where its
#: entry is dated on or after the docket's docketed date. A petition filed with
#: a motion for leave (to file under seal, or out of time), or behind an
#: application referred to the Court, first sits on that paper's docket, and
#: the Clerk sends the *paper* to conference. Once the
#: petition is docketed under its own number, its docket carries that history
#: with it, and the paper's
#: distribution arrives as a bare entry-initial "DISTRIBUTED for Conference of
#: …" that names no paper. Its date is what marks it: the Court cannot have
#: distributed a petition it had not yet docketed. An entry or a docket with no
#: fully specified date is read as the entry-initial parse reads it, since
#: there is then nothing to place the entry by.
DOCKETED_BOUND_PARSES: frozenset[str] = frozenset({"dist-v3"})

#: The parse every counter reads unless its caller names another — the reading
#: the corpus's stored ``distribution_count`` column holds.
DEFAULT_DISTRIBUTION_PARSE = "dist-v3"


def distribution_pattern(parse: str) -> re.Pattern[str]:
    """The registered pattern for ``parse``.

    Raises :class:`KeyError` for an unregistered label rather than falling back
    to the default: a caller asking for a parse this process cannot perform
    wants an error, not a count silently produced by a different reading than
    the one it named.
    """
    try:
        return DISTRIBUTION_PARSES[parse]
    except KeyError:
        registered = ", ".join(sorted(DISTRIBUTION_PARSES))
        raise KeyError(
            f"unregistered distribution parse {parse!r}; registered: {registered}"
        ) from None


def distribution_match(
    parse: str, text: str, filed: date | None, docketed: date | None
) -> re.Match[str] | None:
    """The match ``parse`` reads a distribution off one entry by, or ``None``.

    The whole of what a registered parse decides about an entry: its pattern,
    and for a docketed-bound parse (:data:`DOCKETED_BOUND_PARSES`) whether the
    entry predates the docketing. ``filed`` is the entry's own date and
    ``docketed`` the docket's (:func:`docketed_date`); either left ``None``
    leaves the docketed-date rule with nothing to place the entry by, and the
    pattern alone decides. An unregistered label raises, as
    :func:`distribution_pattern` does.
    """
    match = distribution_pattern(parse).search(text)
    if match is None:
        return None
    if (
        parse in DOCKETED_BOUND_PARSES
        and filed is not None
        and docketed is not None
        and filed < docketed
    ):
        return None
    return match


def proceedings_entries(payload: Mapping[str, Any]) -> list[tuple[str, str | None]]:
    """(description, date string) per proceedings entry, over either payload shape.

    The single reading of "what an entry is", shared by the signal parsers and by
    replay truncation, so a rule that keeps an entry and a rule that reads a
    signal off it cannot disagree about which entries exist.

    Returns an empty list when the payload carries no proceedings key at all —
    which a caller must distinguish from a docket with zero entries, since a
    redacted replay snapshot has the key removed wholesale.
    """
    live = payload.get("ProceedingsandOrder")
    if isinstance(live, list):
        out: list[tuple[str, str | None]] = []
        for entry in live:
            if isinstance(entry, Mapping):
                raw = entry.get("Date")
                out.append((str(entry.get("Text") or ""), str(raw) if raw else None))
        return out
    rest = payload.get("docket_entries")
    if isinstance(rest, list):
        return [
            (str(e.get("description") or ""), str(e.get("date_filed") or "") or None)
            for e in rest
            if isinstance(e, Mapping)
        ]
    return []


#: The two payload shapes' proceedings keys — live supremecourt.gov JSON and the
#: CourtListener REST record. Named once so a reader, a redactor, and a truncator
#: all mean the same thing by "the entries".
PROCEEDINGS_KEYS: tuple[str, ...] = ("ProceedingsandOrder", "docket_entries")


def entry_date(raw: str | None) -> date | None:
    """An entry's own filing date, or ``None`` unless it is fully specified.

    Strict, because this decides retention rather than merely reading a signal.
    ``dateutil`` fills missing components from *today*, so a partial string like
    "2025" or "Mar" yields a plausible-looking date that is really a function of
    the day the parser ran — which would both keep entries it should drop and make
    the retained set differ between two runs of the same replay.

    Parsing twice against two different defaults and rejecting a disagreement
    catches exactly that: a fully specified date is identical under both, and
    anything relying on a default is not.
    """
    if not raw:
        return None
    try:
        first = date_parser.parse(raw, default=datetime(1000, 1, 1)).date()
        second = date_parser.parse(raw, default=datetime(2000, 6, 15)).date()
    except (ValueError, OverflowError, TypeError):
        return None
    return first if first == second else None


def docketed_date(payload: Mapping[str, Any]) -> date | None:
    """The day the Clerk docketed the matter under this number, or ``None``.

    The live channel's ``DocketedDate``, read strictly (:func:`entry_date`).
    ``None`` where the payload carries none or it is not a full date: a REST
    record has no such field, and a payload reconstructed at a cutoff before
    the docketing has had it cut.
    """
    raw = payload.get("DocketedDate")
    return entry_date(str(raw)) if raw else None


def cert_grant_date(payload: Mapping[str, Any]) -> date | None:
    """When this docket's petition was granted, read off its own proceedings.

    The line between the cert stage and the merits stage, for a reader holding a
    payload rather than a corpus row. It is the same **rule** the live channel
    dates ``date_cert_granted`` by — restated for a payload rather than shared
    with it, since that reader walks a normalized entry list and takes its dates
    off ``date_filed`` where this one parses the docket's own string: the
    **first** entry carrying a machine-readable cert disposition decides the
    docket, and only a grant — a plain grant or a GVR, which grants the petition
    — yields a date. A first disposition that denies or dismisses returns
    ``None`` rather than letting a later entry stand in for it, because a docket
    is disposed of once and what follows a denial is a rehearing sequence, not a
    grant of the petition.

    ``None`` also where the grant entry carries no fully specified date
    (:func:`entry_date`) and where the payload discloses no proceedings at all —
    a redacted replay snapshot among them. Every caller reads it the same way:
    the merits stage is not locatable on this docket, so a rule keyed on the
    grant does not fire. Distinguish that from "the petition was not granted"
    only with the payload beside it.
    """
    for text, raw in proceedings_entries(payload):
        matched = match_disposition_signal(text)
        if matched is None:
            continue
        if matched[0] in (Disposition.granted, Disposition.gvr):
            return entry_date(raw)
        return None
    return None


def snapshot_carries_proceedings(payload: Mapping[str, Any]) -> bool:
    """Whether the payload discloses a proceedings list at all.

    ``False`` means the signals below are *unobservable* from this payload, not
    that they are zero — a redacted replay snapshot drops the key entirely, and a
    caller that read absence as "never distributed" would invent a fact.
    """
    return isinstance(payload.get("ProceedingsandOrder"), list) or isinstance(
        payload.get("docket_entries"), list
    )


def snapshot_distribution_count(
    payload: Mapping[str, Any], *, parse: str = DEFAULT_DISTRIBUTION_PARSE
) -> int | None:
    """Distinct conferences the payload shows this petition distributed for.

    Distinct **parsed conference dates**, not raw entry matches, so a re-docketed
    notice of the same conference does not inflate the count and an unparseable
    capture is not counted at all — the same rule the corpus applies, so the two
    cannot disagree about one payload. Relists derive downstream as
    ``max(0, count - 1)``. ``None`` when the payload discloses no proceedings —
    unobservable rather than zero.

    ``parse`` names the registered phrase-reading (:data:`DISTRIBUTION_PARSES`);
    an unregistered label raises. The date parse and the dedupe are the parse's
    only shared machinery, so two parses of one payload differ by exactly which
    entries they read.
    """
    if not snapshot_carries_proceedings(payload):
        return None
    distribution_pattern(parse)  # an unregistered label raises on an empty docket too
    docketed = docketed_date(payload)
    bound = parse in DOCKETED_BOUND_PARSES and docketed is not None
    conferences: set[date] = set()
    for text, raw in proceedings_entries(payload):
        filed = entry_date(raw) if bound else None  # read only where the rule needs it
        match = distribution_match(parse, text, filed, docketed)
        if match is None:
            continue
        parsed = conference_date(match.group(1))
        if parsed is not None:
            conferences.add(parsed)
    return len(conferences)


def conference_date(raw: str) -> date | None:
    """The conference date a DISTRIBUTED entry names, or ``None`` if it will not parse.

    Deduping on the parsed date rather than on the matched text is what keeps this
    agreeing with the corpus: two spellings of one conference ("2/21/2025" and
    "February 21, 2025") are one relist, and the capture group is loose enough to
    match a non-date phrase, which must not count as a distribution at all.
    """
    try:
        return date_parser.parse(raw.strip().rstrip(".")).date()
    except (ValueError, OverflowError, TypeError):
        return None


def snapshot_cvsg_date(payload: Mapping[str, Any]) -> str | None:
    """The ISO date of the CVSG invitation the payload shows, if any.

    ``None`` covers both "no CVSG" and "no proceedings disclosed"; pair it with
    :func:`snapshot_carries_proceedings` where the difference matters.
    """
    if not snapshot_carries_proceedings(payload):
        return None
    for text, entry_date in proceedings_entries(payload):
        if CVSG_RE.search(text) and entry_date:
            return entry_date
    return None


# The Solicitor General's **invited brief**, filed in answer to the Court's call
# for the views of the United States (:data:`CVSG_RE`):
#
#   "Brief amicus curiae of United States filed."
#   "Brief for the United States as amicus curiae filed."
#   "Brief of the United States as Amicus Curiae filed."
#   "Brief amicus curiae of United States of America filed."
#
# Start-anchored on the filer, and the filer must be the United States, under
# its short name or its full one, **and nothing after it** — the lookahead
# admits only "as …", the verb, a parenthesis, punctuation or the end of the
# text — because "United States" also opens the names of amici that are not the government ("Brief
# amicus curiae of United States Conference of Catholic Bishops filed.", "Brief
# of United States Senators …", "Brief amicus curiae of United States of
# America Chamber of Commerce filed."). The word
# "amicus" is required as well, so the United States filing as a **party** — a
# federal respondent's opposition — is never read as the invited brief.
_SG_BRIEF_RE = re.compile(
    r"^\s*brief\s+(?:amicus\s+curiae\s+)?(?:of|for)\s+(?:the\s+)?united\s+states"
    r"(?:\s+of\s+america)?(?=\s*(?:as\b|filed\b|submitted\b|\(|[.,;]|$))",
    re.IGNORECASE,
)
_SG_AMICUS_RE = re.compile(r"\bamicus\b", re.IGNORECASE)
_SG_FILED_RE = re.compile(r"\b(?:filed|submitted)\b", re.IGNORECASE)


def is_sg_invited_brief_entry(text: str) -> bool:
    """Whether an entry is the brief for the United States as amicus curiae.

    Text alone; :func:`sg_invited_brief_position` supplies the stage — an entry
    counts only after the Court's invitation and before the first disposition,
    in docket order — so an uninvited filing by the United States as amicus (a
    merits-stage amicus brief supporting a party, say) is never read as the
    invited one.
    """
    return bool(
        _SG_BRIEF_RE.search(text) and _SG_AMICUS_RE.search(text) and _SG_FILED_RE.search(text)
    )


def sg_invited_brief_position(payload: Mapping[str, Any]) -> int | None:
    """Where the Solicitor General's invited brief sits in the docket, or ``None``.

    The one locator of the entry, as a position in :func:`proceedings_entries`:
    the **first** entry :func:`is_sg_invited_brief_entry` reads, in docket order,
    after the invitation (:data:`CVSG_RE`) and before the first disposition
    entry (:func:`match_disposition_signal`). Both stage markers update *after*
    an entry is read, so neither the invitation entry nor the disposing entry is
    itself the brief.

    The document selector stores the ``sg-invited-brief`` filing from this entry
    and :func:`sg_brief_date` dates the sg-brief moment from it, so the document
    a cell reads and the moment it is filed under are the same entry. A later
    brief never stands in for the first: an entry with no usable link or no
    readable date leaves the document or the moment absent rather than moved.
    """
    invited = False
    for position, (text, _raw) in enumerate(proceedings_entries(payload)):
        if invited and is_sg_invited_brief_entry(text):
            return position
        if match_disposition_signal(text) is not None:
            return None
        invited = invited or CVSG_RE.search(text) is not None
    return None


def sg_brief_date(payload: Mapping[str, Any]) -> date | None:
    """The date the Solicitor General's invited brief was filed, or ``None``.

    The trigger of the cert stage's sg-brief moment: the strict date
    (:func:`entry_date`) of the entry :func:`sg_invited_brief_position`
    locates. Ingest latches it and provisioning re-reads it to check a placed
    snapshot carries the entry, both through this function. An undated brief
    yields ``None``, since a moment opened at the wrong entry is worse than one
    not opened.
    """
    position = sg_invited_brief_position(payload)
    if position is None:
        return None
    return entry_date(proceedings_entries(payload)[position][1])


def _petition_distribution(
    text: str, raw: str | None, docketed: date | None
) -> re.Match[str] | None:
    """A distribution of the petition itself, under the default parse.

    The reading the corpus's ``distribution_count`` column holds
    (:data:`DEFAULT_DISTRIBUTION_PARSE`), so every reader of the petition's
    conferences below — the relist trigger, the conference history, the count
    after a call for response, the conference that considered it — means the
    same entries the count does, and moves with it when the default does.
    ``raw`` is the entry's date string and ``docketed`` the docket's
    (:func:`docketed_date`).
    """
    parse = DEFAULT_DISTRIBUTION_PARSE
    if distribution_pattern(parse).search(text) is None:
        return None
    return distribution_match(parse, text, entry_date(raw), docketed)


#: A call for response: takes a petition off the conference it was distributed for.
_RESPONSE_REQUESTED_RE = re.compile(r"^\s*response\s+requested\b", re.I)
#: A bare reschedule entry: takes a petition off the conference it was distributed for.
_RESCHEDULED_RE = re.compile(r"^\s*rescheduled\b", re.I)


def call_for_response_date(payload: Mapping[str, Any]) -> date | None:
    """When the Court called for a response to the petition, or ``None``.

    The trigger of the cert stage's call-for-response moment: the strict date
    (:func:`entry_date`) of the **first** ``Response Requested`` entry
    (:data:`_RESPONSE_REQUESTED_RE`, the same entry-initial reading that takes a
    petition off its conference in :func:`considering_conference`) before the
    first disposition entry, in docket order. The disposition bound keeps a
    response requested on a post-grant paper — a motion, an application riding
    the merits docket — off the cert stage. The first match decides: an undated
    first request yields ``None`` rather than a later request's date.

    Distinct from the interim stage's response request, which reads the Court's
    request for a response to an *application* and lands in its own columns.
    """
    for text, raw in proceedings_entries(payload):
        if _RESPONSE_REQUESTED_RE.search(text):
            return entry_date(raw)
        if match_disposition_signal(text) is not None:
            return None
    return None


#: The docket's opening petition entry: "Petition for a writ of … filed".
#: Start-anchored and read up to the filing verb, so the writ phrase is what the
#: Clerk wrote for the case-opening paper, never a later motion reciting it.
_OPENING_PETITION_RE = re.compile(
    r"^\s*petition\s+for\s+(?:an?\s+)?(?P<what>[^.(]*?\bwrit\b[^.(]*?)\s+filed\b", re.I
)

#: The extraordinary writs of the Court's Rule 20.
RULE_20_WRITS: tuple[str, ...] = ("mandamus", "prohibition", "habeas corpus")

#: The writ a docket's opening petition names. ``rule-20`` is a writ of
#: mandamus, prohibition or habeas corpus and no certiorari; ``ambiguous`` names
#: both; ``certiorari`` (certiorari before judgment included) names certiorari
#: and no Rule 20 writ; ``other`` names neither.
OpeningWrit = Literal["certiorari", "rule-20", "ambiguous", "other"]

#: The stored values of :data:`OpeningWrit`, in that order.
OPENING_WRITS: tuple[OpeningWrit, ...] = ("certiorari", "rule-20", "ambiguous", "other")


def opening_petition_entry(
    payload: Mapping[str, Any],
) -> tuple[str, str | None, OpeningWrit] | None:
    """The first "Petition for a writ of … filed" entry: ``(text, raw date, writ)``.

    The opening *petition* entry rather than the docket's first entry of all: an
    application to extend the time to file precedes the petition on many
    dockets and names no writ of its own. The writ is read off the entry text
    alone, never off the caption, because the caption does not separate the
    two populations: a Rule 20 petition is captioned "In re …", and so is a
    sealed certiorari petition. ``None`` where no such entry is disclosed — a
    payload with no proceedings, or a docket whose petition entry is missing.
    """
    for text, raw in proceedings_entries(payload):
        match = _OPENING_PETITION_RE.search(text)
        if match is None:
            continue
        what = match.group("what").lower()
        extraordinary = any(writ in what for writ in RULE_20_WRITS)
        certiorari = "certiorari" in what
        writ: OpeningWrit
        if extraordinary and certiorari:
            writ = "ambiguous"
        elif extraordinary:
            writ = "rule-20"
        elif certiorari:
            writ = "certiorari"
        else:
            writ = "other"
        return text.strip(), raw, writ
    return None


def opening_writ(payload: Mapping[str, Any]) -> OpeningWrit | None:
    """The writ the docket's opening petition entry names, or ``None`` if none is disclosed.

    The ingest latch behind the corpus's ``opening_writ`` column
    (:func:`opening_petition_entry`). Fixed at filing, so any payload that
    discloses the opening entry yields the same reading.
    """
    found = opening_petition_entry(payload)
    return found[2] if found is not None else None


def distributions_after_call(payload: Mapping[str, Any]) -> int | None:
    """How many conferences the petition was first distributed for after a call for response.

    The ingest latch behind the corpus's ``distributed_after_call`` column, the
    input sal-v5's relist count reads. ``None`` where the docket shows no dated
    call for response (:func:`call_for_response_date`). Otherwise the number of
    distinct conference dates named by **petition** distributions (the default
    parse, the reading ``distribution_count`` holds)
    filed strictly after the call, less any conference a distribution filed on
    or before the call, or undated, also names. Counted over the whole docket,
    as ``distribution_count`` is, so every conference counted here is one that
    column counts too, and a conference enters this count only in the same
    poll that first adds it to that one.
    """
    called = call_for_response_date(payload)
    if called is None:
        return None
    docketed = docketed_date(payload)
    after: set[date] = set()
    other: set[date] = set()
    for text, raw in proceedings_entries(payload):
        match = _petition_distribution(text, raw, docketed)
        if match is None:
            continue
        conference = conference_date(match.group(1))
        if conference is None:
            continue
        filed = entry_date(raw)
        if filed is not None and filed > called:
            after.add(conference)
        else:
            other.add(conference)
    return len(after - other)


def petition_distributions(payload: Mapping[str, Any], *, through: date) -> list[tuple[date, date]]:
    """Every petition distribution filed on or before ``through``: ``(filed, conference)``.

    In docket order, under the default parse (:func:`_petition_distribution`),
    so an ancillary paper's distribution never appears; an entry whose date or
    conference will not parse is skipped.
    """
    docketed = docketed_date(payload)
    found: list[tuple[date, date]] = []
    for text, raw in proceedings_entries(payload):
        filed = entry_date(raw)
        match = _petition_distribution(text, raw, docketed)
        if filed is None or match is None or filed > through:
            continue
        parsed = conference_date(match.group(1))
        if parsed is not None:
            found.append((filed, parsed))
    return found


def relisted_past(payload: Mapping[str, Any], run_day: date) -> bool:
    """Whether a relist docketed by ``run_day`` moved the petition past a conference that sat.

    The carve-out :func:`considering_conference` makes: a petition whose
    latest distribution by the run names a conference still ahead, but an
    earlier one names a conference on or before the run day, is read against
    the conference ahead — the relist moment, forecast by design. The reading
    is date-dependent: the relist entry must be docketed by the run day, so a
    cell run between the conference and the relist's docketing reads the
    conference that sat.
    """
    distributions = petition_distributions(payload, through=run_day)
    if not distributions or distributions[-1][1] <= run_day:
        return False
    return any(conference <= run_day for _filed, conference in distributions[:-1])


def conference_sat_since(
    payload: Mapping[str, Any],
    payload_date: date,
    run_day: date,
    trigger: date,
    *,
    trigger_is_distribution: bool = False,
) -> bool:
    """Whether a conference the petition was distributed for on or after ``trigger`` has sat.

    The bound on a cert moment whose information set lasts only until the next
    conference considers the petition: the first relist, forecast against the
    conference it was relisted for, the Solicitor General's invited brief,
    forecast against the first conference after it, and the Court's call for a
    response, forecast against the first conference after the response. Once such a conference has
    sat on the petition by ``run_day`` and left it undecided, the petition has
    been relisted or held, and a cell placed back at ``trigger`` would be
    forecasting a population it has already left.

    Reads every **petition** distribution docketed from ``trigger`` through
    ``run_day`` (the relist entry itself is one, dated on the trigger day). A
    conference on or before ``run_day`` counts as sat, as
    :func:`considering_conference` counts it, and one the petition was taken off
    before it sat (a call for response or a bare reschedule between the
    distribution and the conference day) does not count. A payload stored
    before such a conference cannot say whether it sat, so it reads as sat:
    the cost of a wrong refusal is one deferred cell, of a wrong admission a
    forecast of a moment that is over. Where the trigger is itself a
    distribution (``trigger_is_distribution``, the relist), finding none from
    the trigger on means the payload could not be read as the trigger was, and
    reads as sat for the same reason.
    """
    distributions = [
        (distributed, conference)
        for distributed, conference in petition_distributions(payload, through=run_day)
        if distributed >= trigger
    ]
    if trigger_is_distribution and not distributions:
        return True
    entries = [
        (text, filed)
        for text, raw in proceedings_entries(payload)
        if (filed := entry_date(raw)) is not None
    ]
    for distributed, conference in distributions:
        if conference > run_day:
            continue
        if payload_date < conference:
            return True
        taken_off = any(
            distributed <= filed <= conference
            and (_RESPONSE_REQUESTED_RE.search(text) or _RESCHEDULED_RE.search(text))
            for text, filed in entries
        )
        if not taken_off:
            return True
    return False


#: How long after a conference a relist entry may be docketed and still be that
#: conference's relist. The Clerk enters a relist in the days after the conference
#: that passed on the petition, ahead of the next one; a redistribution entered
#: months later follows something else (a petition held for another case, or a
#: call for the Solicitor General's views and the brief that answered it) and is
#: not the signal the moment forecasts from.
RELIST_ENTRY_WINDOW = timedelta(days=14)


def first_relist_date(payload: Mapping[str, Any]) -> date | None:
    """When the Court first relisted the petition, or ``None``.

    The trigger of the cert stage's relist moment: the strict date
    (:func:`entry_date`) of the first **petition** distribution (the default
    parse, so an ancillary paper's distribution never counts) that names a
    later conference than the one before it, docketed after that earlier
    conference and within :data:`RELIST_ENTRY_WINDOW` of it, where
    the earlier conference **sat on the petition**: no call for response or bare
    reschedule follows its distribution in docket order dated on or before the
    conference day. Docket order rather than date decides which distribution an
    off entry follows, so a reschedule and the new distribution entered on one
    day read as the move they are. A redistribution entered before
    the earlier conference, after something took the petition off it, or long
    after it moves the petition without being a relist. A relist entry dated on
    the conference day itself is not read as one, since the day alone cannot
    say whether the conference had sat. Read only up to the first disposition
    entry, so nothing distributed after the petition was decided stands in for
    it. Only the first relist opens the moment; a later one is the same signal
    again.
    """
    docketed = docketed_date(payload)
    previous: date | None = None  # the conference the latest distribution named
    taken_off = False  # whether an entry after that distribution took it off
    for text, raw in proceedings_entries(payload):
        if match_disposition_signal(text) is not None:
            return None
        if _RESPONSE_REQUESTED_RE.search(text) or _RESCHEDULED_RE.search(text):
            taken = entry_date(raw)
            if previous is not None and taken is not None and taken <= previous:
                taken_off = True
            continue
        match = _petition_distribution(text, raw, docketed)
        if match is None:
            continue
        filed = entry_date(raw)
        conference = conference_date(match.group(1))
        if filed is None or conference is None:
            continue
        if (
            previous is not None
            and conference > previous
            and not taken_off
            and previous < filed <= previous + RELIST_ENTRY_WINDOW
        ):
            return filed
        previous, taken_off = conference, False
    return None


def _conference_transition(
    previous: date | None, conference: date, filed: date | None, *, taken_off: bool, decided: bool
) -> ConferenceTransition:
    """How a petition reached ``conference`` from ``previous``, the conference before it."""
    if decided or previous is None:
        return "after_decision" if decided else "first"
    if filed is None or (not taken_off and filed == previous):
        return "unknown"
    if taken_off or filed < previous:
        return "reschedule"
    if conference <= previous:
        return "unknown"
    return "relist" if filed <= previous + RELIST_ENTRY_WINDOW else "redistributed"


def conference_history(payload: Mapping[str, Any]) -> list[ConferenceStep] | None:
    """Every conference the petition was distributed for, in docket order, each classified.

    The ingest latch behind the corpus's ``conference_history`` column. Reads
    the **petition** distributions (the default parse, the reading
    ``distribution_count`` holds), one step per distinct conference
    date in the order the docket first names it, so the steps are exactly the
    conferences ``distribution_count`` counts and the relists among them are at
    most ``distribution_count - 1``. A later entry naming a conference already
    listed adds no step, but still becomes the conference the next step is
    read against, unless it is undated.

    Each step's transition follows :func:`first_relist_date`'s reading of a
    relist: the conference before **sat on the petition** (no call for response
    or bare reschedule follows its distribution, in docket order, dated on or
    before the conference day), and this distribution was docketed after that
    conference and within :data:`RELIST_ENTRY_WINDOW` of it. Docketed before
    the conference, or after something took the petition off it, is a
    ``reschedule``; docketed later than the window is ``redistributed``; one
    docketed after a disposition entry is ``after_decision``. So the relist
    count — the steps marked ``relist`` — is exact where ``distribution_count
    - 1`` is an upper bound, and its first relist is the one
    :func:`first_relist_date` dates.

    ``None`` when the payload discloses no proceedings, unobservable rather than
    empty.
    """
    if not snapshot_carries_proceedings(payload):
        return None
    docketed = docketed_date(payload)
    steps: list[ConferenceStep] = []
    seen: set[date] = set()
    previous: date | None = None  # the conference the latest distribution named
    taken_off = False  # whether an entry after that distribution took it off
    decided = False
    for text, raw in proceedings_entries(payload):
        if match_disposition_signal(text) is not None:
            decided = True
            continue
        if _RESPONSE_REQUESTED_RE.search(text) or _RESCHEDULED_RE.search(text):
            taken = entry_date(raw)
            if previous is not None and taken is not None and taken <= previous:
                taken_off = True
            continue
        match = _petition_distribution(text, raw, docketed)
        if match is None:
            continue
        conference = conference_date(match.group(1))
        if conference is None:
            continue
        filed = entry_date(raw)
        if conference not in seen:
            seen.add(conference)
            transition = _conference_transition(
                previous, conference, filed, taken_off=taken_off, decided=decided
            )
            if transition == "first" and steps:
                transition = "unknown"  # read against an undated distribution
            steps.append(
                ConferenceStep(conference=conference, distributed=filed, transition=transition)
            )
        if filed is not None:
            # An undated distribution cannot say when it moved the petition, so
            # the next step is read against the dated one before it, as
            # :func:`first_relist_date` reads it.
            previous, taken_off = conference, False
    return steps


def relist_count(history: Sequence[ConferenceStep] | None) -> int | None:
    """How many times the petition was relisted: its steps marked ``relist``.

    ``None`` when the history was never read, which a caller must not read as 0.
    """
    if history is None:
        return None
    return sum(step.transition == "relist" for step in history)


ConferenceReading = Literal["sat", "ahead", "off", "undistributed", "unknown"]


def considering_conference(
    payload: Mapping[str, Any], payload_date: date, run_day: date
) -> tuple[date | None, ConferenceReading]:
    """The conference a cell run on ``run_day`` came after, if one had considered the petition.

    The one reading of "the conference that actually considered the petition",
    shared by the fan-out's admission guard
    (:func:`fedcourtsai.store.distribution_conference_considered`), the
    re-predict rule, the scored-figure set-aside's census and the release's
    sensitivity line, so the cell that is never minted and the cell that is set
    aside are one population.

    The conference is the one the petition was distributed for as at the run:
    the latest **petition** distribution filed on or before ``run_day``, read
    under the default parse (:func:`_petition_distribution`), so a "Motion (…) DISTRIBUTED"
    entry for an ancillary paper never stands in for the petition's own
    conference, and never the current ``distributed_for_conference`` column. A
    later distribution or a reschedule entered before the run moves it. It
    **sat on the petition** unless a call for response ("Response Requested")
    or a bare "Rescheduled" entry was filed between that distribution entry and
    the conference day, that day included: a petition taken off a conference
    before or as it sat was never considered there. A relist entered after a
    conference sat moves the reading to the next conference: the petition is
    then forecast against a conference still ahead, which is the relist moment
    the pipeline forecasts by design, not a forecast made after the petition's
    last consideration.

    Returns the conference and ``"sat"`` where it sat on or before ``run_day``
    (a cell run on the conference day counts as after it). Otherwise the
    reading says why not: ``"ahead"`` (the conference is after the run),
    ``"off"`` (taken off before it sat), ``"undistributed"`` (no petition
    distribution disclosed by the run), or ``"unknown"`` — the payload was
    stored before the conference day, so whether something took it off cannot
    be read. Entries are day-grained, so one filed on the run day counts as
    before the run. ``run_day`` is the caller's: the ledger readers pass the
    run's UTC day (the harness ``run_id``), which matches the Court's Eastern
    day for every cell run after 04:00 UTC (05:00 in winter), and the admission
    guard passes the day it plans for.
    """
    entries = [
        (text, filed)
        for text, raw in proceedings_entries(payload)
        if (filed := entry_date(raw)) is not None
    ]
    conference: date | None = None
    distributed: date | None = None
    for filed, parsed in petition_distributions(payload, through=run_day):
        conference, distributed = parsed, filed
    if conference is None or distributed is None:
        return None, "undistributed"
    if conference > run_day:
        return conference, "ahead"
    if payload_date < conference:
        return conference, "unknown"
    for text, filed in entries:
        if distributed <= filed <= conference and (
            _RESPONSE_REQUESTED_RE.search(text) or _RESCHEDULED_RE.search(text)
        ):
            return conference, "off"
    return conference, "sat"
