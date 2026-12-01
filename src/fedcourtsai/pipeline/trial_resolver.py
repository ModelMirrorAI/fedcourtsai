"""Deterministic resolution of the trial stage's events from a district docket.

The trial stage (``docs/trial-stage.md``) defines five moments a district case
passes: a ruling on a motion to dismiss, on class certification, on a motion
for summary judgment and on a motion for a preliminary injunction, and the
case's final disposition. This module reads how
each resolved from the court's own record, with no agent.

The rule is built to miss rather than misread. It reads only the forms courts
use to rule, and anything else is either not a ruling (the event stays open)
or, where the record has plainly moved on and the rule cannot say how, an
:class:`Unresolved` outcome with its reason and the entries weighed, for the
maintainer's triage:

- **The docket text decides; the order's text only checks it.** A ruling is
  the CM/ECF form: a ruling verb right after the entry's head, or opening a
  later clause, with the motion's entry number directly after it and naming a
  motion (``ORDER granting 45 Motion to Dismiss``). A verb anywhere else
  (``Order granting 45`` inside a later motion's title) and a number anywhere
  else (``re 45``) name a reference, not a ruling, and an entry that cites no
  entry number never rules. Anything in the ruling's run that could limit it
  (``as to``, ``only``, ``moot``, ``or``, a second ruling word, another
  entry's number) is triage.
  Where the order's text is given, its decretal language must not disagree;
  it never resolves an event on its own, and an opinion whose docket text
  states no ruling is triage. Leave is read from the docket text only.
- **A ruling that cites the motion after its title** is read in three plain
  forms, in the capitals the court wrote: ``I GRANT … Motion … (D.I. 672).``,
  ``… Motion to Dismiss (Doc. No. 54) is GRANTED.`` and ``ORDER GRANTING
  MOTION FOR PRELIMINARY INJUNCTION 6 .``. The title must be the movant and
  one of the stage's motions; a ruling on the cited motion in any other
  shape, or beside a limit or a second ruling, is triage.
- **A restraining order is not the injunction.** A motion that asks for both
  is an injunction event. A ruling whose text names a restraining order is
  passed over, and one on such a motion that names neither half is triage.
- **A closure is read from its own leading noun and must name nothing it is
  limited to**: a stipulation or notice of dismissal, an order granting one, a
  final approval of a settlement, or a consent judgment, followed by nothing
  but prejudice words, the whole action, a generic filer and the rule. It
  resolves the final disposition as no merits decision, and a motion still
  open as mooted.
- **A final judgment names its side in its docket text**, and is triage when
  a later entry may replace it or it leaves any claim undecided.
- **Every resolution cites the docket entry it read.**

The input is the docket-entry shape CourtListener's ``docket-entries``
endpoint serves (``id``, ``entry_number``, ``date_filed``, ``description``,
``recap_documents``), which is what ``watchlist-refresh`` stores. The order
text, where a caller has it, is passed separately, keyed by entry id. This
module reads only what it is given and fetches nothing.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any, Final, Literal

#: The label of the reading rule below. A changed rule is a new label.
RESOLVER_RULE: Final = "trial-resolver-v4"


class TrialMoment(StrEnum):
    """The trial stage's moments (``docs/trial-stage.md``).

    The same five values :class:`fedcourtsai.schemas.Moment` carries for the
    stage, held here as their own type so a reader of a docket, or a row of the
    local-rules file, can name a trial moment and nothing else.
    """

    dismissal = "trial-dismissal"
    class_certification = "trial-class"
    summary_judgment = "trial-summary-judgment"
    preliminary_injunction = "trial-preliminary-injunction"
    judgment = "trial-judgment"


#: The moments that forecast a ruling on one motion.
MOTION_MOMENTS: Final = frozenset(
    {
        TrialMoment.dismissal,
        TrialMoment.class_certification,
        TrialMoment.summary_judgment,
        TrialMoment.preliminary_injunction,
    }
)


class MotionRuling(StrEnum):
    """How a motion event resolved."""

    granted = "granted"
    granted_in_part = "granted-in-part"
    denied = "denied"
    #: The movant withdrew the motion.
    withdrawn = "withdrawn"
    #: The court denied or terminated the motion as moot, or the action closed
    #: without a ruling on it.
    mooted = "mooted"


class Leave(StrEnum):
    """Whether a dismissal, in whole or in part, left the claims open to amendment."""

    with_leave = "with-leave"
    without_leave = "without-leave"
    #: Some claims dismissed with leave and others without.
    mixed = "mixed"
    #: The text says neither; ``without prejudice`` alone is read as unstated.
    unstated = "unstated"


class JudgmentOutcome(StrEnum):
    """How the case's final disposition resolved."""

    plaintiff = "plaintiff"
    defendant = "defendant"
    mixed = "mixed"
    #: Settled, or dismissed by stipulation or voluntarily: the court decided
    #: nothing on the merits.
    no_merits_decision = "no-merits-decision"


class Source(StrEnum):
    """What a resolution was read from."""

    docket_text = "docket-text"
    #: The docket text, and the order's text, which agreed.
    both = "docket-and-order"


@dataclass(frozen=True)
class Citation:
    """The docket entry a resolution read."""

    entry_id: int | None
    entry_number: int | None
    date_filed: date | None


@dataclass(frozen=True)
class MotionEvent:
    """One motion the trial stage forecasts, named by the entry that filed it."""

    moment: TrialMoment
    entry_number: int

    def __post_init__(self) -> None:
        if self.moment not in MOTION_MOMENTS:
            raise ValueError(f"{self.moment} is not a motion moment")


@dataclass(frozen=True)
class MotionResolution:
    moment: TrialMoment
    ruling: MotionRuling
    #: Read only for a dismissal granted in whole or in part; otherwise ``None``.
    leave: Leave | None
    cited: Citation
    source: Source
    rule: str = RESOLVER_RULE


@dataclass(frozen=True)
class JudgmentResolution:
    outcome: JudgmentOutcome
    cited: Citation
    source: Source
    moment: TrialMoment = TrialMoment.judgment
    rule: str = RESOLVER_RULE


@dataclass(frozen=True)
class Unresolved:
    """An event the record has moved on but the rule cannot read: maintainer triage."""

    moment: TrialMoment
    reason: str
    candidates: tuple[Citation, ...]
    rule: str = RESOLVER_RULE


@dataclass(frozen=True)
class Reading:
    """What a text says about the ruling on one motion.

    ``conflict`` is set when the text rules on the motion more than once, or
    in a form the rule will not settle (granted "as to" some counts and
    nothing else, say): the caller sends the event to triage.
    """

    ruling: MotionRuling | None
    leave: Leave
    conflict: str | None = None


# --- text --------------------------------------------------------------------

_WS = re.compile(r"\s+")
_ATTACHMENTS = re.compile(r"\(\s*attachments?\s*:.*$", re.IGNORECASE | re.DOTALL)


def _clean(text: str) -> str:
    return _WS.sub(" ", _ATTACHMENTS.sub("", text)).strip()


# --- the motion kind ---------------------------------------------------------

# A motion entry's leading phrase: "MOTION to Dismiss", "Renewed MOTION for
# Summary Judgment". Only the kind the motion word governs counts, so a motion
# for an extension of time about a motion to dismiss is not one.
_MOTION_LEAD = (
    r"^\s*(?:(?:joint|renewed|amended|corrected|cross|consolidated|first|second|third|"
    r"supplemental|partial|emergency|expedited)[-\s]+)*motions?\s+"
)
# A temporary restraining order, by name or by its usual abbreviation. A motion
# for one alone is no event; one that also asks for a preliminary injunction is
# an injunction event.
_TRO = r"(?:temporary\s+restraining\s+order|t\.?r\.?o\.?)"
_NAMES_TRO = re.compile(r"\b" + _TRO + r"(?!\w)|\brestrain\w*", re.I)
_NAMES_INJUNCTION = re.compile(r"\bpreliminary\s+injunction\b", re.I)
# What makes a motion one about the covered motion rather than the motion
# itself ("for Summary Judgment Briefing Schedule", "for Preliminary
# Injunction Pending Appeal").
_ABOUT = r"(?!\s+(?:pending\s+appeal|hearing|briefing|schedul\w*|deadline\w*|page\w*|bond)\b)"
_MOTION_KIND: Final[tuple[tuple[TrialMoment, re.Pattern[str]], ...]] = (
    (
        TrialMoment.summary_judgment,
        re.compile(_MOTION_LEAD + r"for\s+(?:partial\s+)?summary\s+judgment\b" + _ABOUT, re.I),
    ),
    (
        TrialMoment.class_certification,
        re.compile(
            _MOTION_LEAD + r"(?:to\s+certify\s+(?:a\s+|the\s+)?class\b|"
            r"for\s+class\s+certification\b|for\s+certification\s+of\s+(?:a\s+|the\s+)?class\b)"
            + _ABOUT,
            re.I,
        ),
    ),
    (
        TrialMoment.preliminary_injunction,
        re.compile(
            _MOTION_LEAD + r"for\s+(?:an?\s+)?"
            r"(?:"
            + _TRO
            + r"(?:\s+and\s+|\s*,\s*(?:and\s+)?)(?:motions?\s+)?(?:for\s+)?(?:an?\s+)?)?"
            r"preliminary\s+injunction\b" + _ABOUT,
            re.I,
        ),
    ),
    (
        TrialMoment.dismissal,
        re.compile(
            _MOTION_LEAD + r"to\s+dismiss\b"
            r"(?!\s+(?:part(?:y|ies)|appeal|voluntar\w*)\b)"
            r"(?![^.;]{0,60}\b(?:counterclaim|or|alternative\w*|transfer|stay|compel|arbitrat|"
            r"settle\w*|stipulat\w*))",
            re.I,
        ),
    ),
)


def motion_moment(text: str) -> TrialMoment | None:
    """The trial moment a motion entry's leading phrase names, or ``None``."""
    cleaned = _clean(text)
    for moment, pattern in _MOTION_KIND:
        if pattern.search(cleaned):
            return moment
    return None


# --- leave to amend ----------------------------------------------------------

_WITHOUT_LEAVE = re.compile(
    r"\bwithout\s+leave\s+to\s+(?:amend|replead)\b|\bwith\s+prejudice\b|"
    r"\bleave\s+to\s+(?:amend|replead)\s+(?:is\s+|shall\s+be\s+)?denied\b|"
    r"\bdenies\s+leave\s+to\s+(?:amend|replead)\b|\bamendment\s+would\s+be\s+futile\b",
    re.I,
)
_WITH_LEAVE = re.compile(
    r"\bwith\s+leave\s+to\s+(?:amend|replead)\b|"
    r"\bleave\s+to\s+(?:amend|replead)\s+(?:is\s+|shall\s+be\s+)?granted\b|"
    r"\bgrants\s+leave\s+to\s+(?:amend|replead)\b|"
    r"\bmay\s+file\s+(?:a|an)\s+(?:second\s+|third\s+)?amended\s+complaint\b",
    re.I,
)
# A warning of what follows a failure to amend ("failure to file will result
# in dismissal with prejudice") states a consequence, not the ruling's leave.
_WARNING = re.compile(
    r"\b(?:(?:failure|fail(?:s|ing)?)\s+to\s+(?:timely\s+)?(?:file|amend|submit|replead)\b|"
    r"if\s+(?:plaintiffs?|no|an?)\b)[^.;]{0,200}?"
    r"\b(?:will|shall|may)\s+(?:result\s+in|be)\b[^.;]{0,200}",
    re.I,
)


def read_leave(text: str) -> Leave:
    """The leave to amend a ruling's text states, warnings of a failure to amend struck."""
    body = _WARNING.sub(" ", text)
    without = bool(_WITHOUT_LEAVE.search(body))
    with_ = bool(_WITH_LEAVE.search(body))
    if without and with_:
        return Leave.mixed
    if without:
        return Leave.without_leave
    if with_:
        return Leave.with_leave
    return Leave.unstated


# --- reading a docket text ---------------------------------------------------

# A docket text's ruling verb, longest form first. "Terminating" alone says
# nothing about how, so it is read as a ruling the rule will not settle.
_DOCKET_VERBS: Final[tuple[tuple[str, MotionRuling | None], ...]] = (
    (r"granting\s+in\s+part\s+and\s+denying\s+in\s+part", MotionRuling.granted_in_part),
    (r"denying\s+in\s+part\s+and\s+granting\s+in\s+part", MotionRuling.granted_in_part),
    (r"granting\s+in\s+part", MotionRuling.granted_in_part),
    (r"denying\s+in\s+part", MotionRuling.granted_in_part),
    (r"(?:denying|finding|terminating|deeming)\s+as\s+moot", MotionRuling.mooted),
    (r"mooting", MotionRuling.mooted),
    (r"granting", MotionRuling.granted),
    (r"denying", MotionRuling.denied),
    (r"terminating", None),
)
_DOCKET_VERB = re.compile(
    r"(?:" + "|".join(f"(?P<v{i}>{form})" for i, (form, _) in enumerate(_DOCKET_VERBS)) + r")\b",
    re.I,
)
# The head of a court entry's docket text, after which its first ruling verb
# must stand: "ORDER granting", "MEMORANDUM OPINION AND ORDER denying", "ORDER
# ADOPTING 58 REPORT AND RECOMMENDATIONS and granting". A verb anywhere else
# ("ORDER granting 70 Motion for Reconsideration of Order granting 45", "The
# Court is inclined toward granting 45") is a reference, not a ruling.
# A judge's name as a clerk writes it before a ruling: up to four capitalised
# words or initials, read in the case written. A word that could be anything
# else ("tentatively", "vacating", "Order", "not", "re") is not part of a
# name, so "ORDER by Judge Lin vacating order granting 45" rules on nothing.
_NAME_WORD = (
    r"(?-i:(?![A-Za-z'\u2019.-]*(?:ing|ING|ly|LY)\b)"
    r"(?!(?i:re|on|of|not|order|orders|before|after|to|the|in|and|as|for|upon|motion)\b)"
    r"[A-Z][\w'\u2019-]*\.?,?)"
)
_JUDGE_NAME = _NAME_WORD + r"(?:\s+" + _NAME_WORD + r"){0,3}"
_DOCKET_HEAD = re.compile(
    r"\s*(?:(?:amended|corrected|redacted|sealed|electronic|text|minute|paperless|endorsed)\s+)*"
    r"(?:(?:memorandum\s+)?(?:opinion\s+)?and\s+)?(?:memorandum\s+)?(?:order|opinion|ruling|decision)\b"
    r"(?:\s*[:.,-])?\s*"
    # The judge who signed it, where the clerk names one before the ruling
    # ("ORDER by Judge Rita F. Lin granting 17 Motion to Dismiss").
    r"(?:(?:signed\s+)?by\s+(?:(?:chief|senior|district|magistrate|u\.?s\.?|united\s+states|"
    r"hon\.?|honorable)\s+)*judge\s+" + _JUDGE_NAME + r"\s+(?=" + _DOCKET_VERB.pattern + r"))?"
    r"(?:adopting\s+[^;]{0,160}?\s+and\s+)?",
    re.I,
)
# Further rulings in the same text follow a semicolon, a comma or "and".
_NEXT_RULING = re.compile(r"(?:;|,|\s+and)\s*(?:and\s+)?(?=" + _DOCKET_VERB.pattern + r")", re.I)
# A run of entry numbers as the direct object of a verb ("45", "[45]",
# "ECF No. 45", "45 and 47"), which must go straight on to name a motion, so
# "granting 45 days" is not a ruling on entry 45.
_NUM = r"(?:(?:ecf|dkt|doc|docket)\.?\s*(?:nos?\.?|#)?\s*|\[\s*|#\s*)?(\d+)(?:\s*\])?"
_MOTION_PREFIX = (
    r"(?:(?:joint|renewed|amended|corrected|cross|consolidated|first|second|third|supplemental|"
    r"partial|sealed|unopposed|emergency|[\w.]+['\u2019]s?)\s+){0,3}"
)
_OBJECT_RUN = re.compile(
    r"\s*(?:the\s+)?" + _NUM + r"(?>\s*(?:,\s*and|,|and|&)\s*(?:the\s+)?" + _NUM + r")*+"
    r"(?=\s*" + _MOTION_PREFIX + r"motions?\b)",
    re.I,
)
_NUMBER = re.compile(r"\d+")
# The motion's ruling runs from its object to the next ruling verb, across
# sentences, and stops at the clerk's trailer ("Signed by Judge ...").
_TRAILER = re.compile(r"\bsigned\s+by\b|\(\s*entered\b", re.I)
# A word in the ruling's run that could qualify it, belong to the motion's own
# title ("Motion to Dismiss in Part", "... or, in the Alternative, to
# Transfer"), or name a party ("Moot Holdings LLC"): the rule cannot tell
# which, so any of them is triage, unless the verb itself carried it
# ("denying as moot 45 Motion").
_QUALIFIER = re.compile(
    r"\bmoot\b|\bin\s+part\b|\bas\s+to\b|\bonly\b|\bexcept\b|\bto\s+the\s+extent\b|"
    r"\binsofar\b|\bwith\s+respect\s+to\b|\bpartial(?:ly)?\b|\bbut\b|\bor\b|\balternative\b|"
    r"\bstay\w*|\btransfer\w*|\barbitrat\w*|\bcompel\w*|\bremand\w*|\bsever\w*|"
    r"\bproceed\w*|\bsurviv\w*|\bnot\s+(?:be\s+)?dismissed\b|\bremain\w*|\bcounts?\b",
    re.I,
)
# A second ruling word in the run says it is not a single ruling ("granting 45
# Motion ... The motion is denied as to Count III"); leave granted is not one.
# Its case is read as written, so a party's name ("Grant Thornton LLP") is
# not a ruling.
_SECOND_RULING = re.compile(
    r"\b(?:den(?:y|ies|ied|ying)|DEN(?:Y|IES|IED|YING)|Den(?:ies|ied|ying)|"
    r"grant(?:s|ed|ing)?|GRANT(?:S|ED|ING)?|Grant(?:s|ed|ing))\b"
    r"(?!\s+(?:\w+\s+){0,2}?(?i:leave)\b)|"
    r"(?i:\bterminat\w*)"
)
# Another entry the run cites: its leave or limit may be that motion's.
_CITED = re.compile(
    r"(?:ecf|dkt|doc|docket)\.?\s*(?:nos?\.?|#)?\s*(\d+)|\[\s*(\d+)\s*\]|"
    r"\b(\d+)(?=\s*" + _MOTION_PREFIX + r"motions?\b)",
    re.I,
)


def _object_numbers(text: str, at: int) -> tuple[set[int], int]:
    """The entry numbers directly after position ``at``, and where the run ends."""
    match = _OBJECT_RUN.match(text, at)
    if match is None:
        return set(), at
    return {int(n) for n in _NUMBER.findall(match.group(0))}, match.end()


def _verb_positions(text: str) -> list[re.Match[str]]:
    """The ruling verbs that stand where a ruling does: after the head, or a later clause."""
    head = _DOCKET_HEAD.match(text)
    if head is None:
        return []
    starts = [head.end(), *(m.end() for m in _NEXT_RULING.finditer(text, head.end()))]
    found: list[re.Match[str]] = []
    for start in starts:
        verb = _DOCKET_VERB.match(text, start)
        if verb is not None:
            found.append(verb)
    return found


def read_docket_ruling(text: str, number: int) -> Reading:
    """Read a docket text for its ruling on motion ``number``.

    The ruling is a verb standing where a ruling does (right after the entry's
    head, or after a semicolon or comma that opens another ruling) whose
    direct object names ``number`` and goes straight on to name a motion. A
    word in the motion's own phrase that could qualify the ruling is triage.
    Leave is read from the motion's ruling up to the next one. None naming it
    reads no ruling; two that disagree read a conflict.
    """
    cleaned = _clean(text)
    found: set[MotionRuling] = set()
    leave = Leave.unstated
    verbs = _verb_positions(cleaned)
    for index, verb in enumerate(verbs):
        numbers, end = _object_numbers(cleaned, verb.end())
        if number not in numbers:
            continue
        following = verbs[index + 1].start() if index + 1 < len(verbs) else len(cleaned)
        trailer = _TRAILER.search(cleaned, end)
        run = cleaned[end : min(following, trailer.start() if trailer else following)]
        # A limit on this motion may stand after another ruling's clause, so
        # the rest of the text up to the trailer is read too, with the other
        # rulings' own verbs blanked.
        rest = cleaned[end : trailer.start() if trailer else len(cleaned)]
        for other in verbs[index + 1 :]:
            if other.start() - end < len(rest):
                lo, hi = other.start() - end, other.end() - end
                rest = rest[:lo] + " " * (hi - lo) + rest[hi:]
        which = int(next(k for k, v in verb.groupdict().items() if v is not None)[1:])
        ruling = _DOCKET_VERBS[which][1]
        if ruling is None:
            return Reading(None, leave, "the docket text terminates the motion without saying how")
        if _QUALIFIER.search(rest) or _SECOND_RULING.search(rest):
            return Reading(None, leave, "the docket text qualifies its ruling on the motion")
        if any(int(n) != number for m in _CITED.finditer(run) for n in m.groups() if n):
            return Reading(None, leave, "the docket text's ruling also speaks to another entry")
        found.add(ruling)
        leave = read_leave(cleaned[verb.start() : end + len(run)])
    if not found:
        return _read_cited_ruling(cleaned, number)
    if len(found) > 1:
        return Reading(None, leave, "the docket text rules on the motion in more than one way")
    (ruling,) = found
    return Reading(ruling, leave)


# --- rulings that cite the motion after naming it ------------------------------

# Three further forms put the motion's number after its title, so the ruling
# verb's object is the title and not the number. Each is read in the case the
# court wrote it, because the ruling words are its capitals, and each reads
# only its plain shape: a sentence that stands where a sentence starts, whose
# title is one of the stage's motions and nothing else. A text that rules on
# the cited number in any other shape is triage.
#
# These patterns run on text `_clean` has collapsed to single spaces.
_CITE = r"\((?:D\.I\.|Doc\.|Dkt\.|ECF) ?(?:Nos?\.)? ?\[? ?(?P<cited>\d+) ?\]? ?\)"
_VERB_1P = (
    r"(?P<verb>GRANT IN PART AND DENY IN PART|DENY IN PART AND GRANT IN PART|GRANT IN PART|"
    r"DENY IN PART|(?:DENY|DISMISS) AS MOOT|GRANT|DENY)"
)
# Where a sentence starts: the body's first word, or after a full stop that
# closes a lower-case word or a citation (so not after "Inc." or "P.").
_SENTENCE = r"(?:^|(?<=[a-z)]\. ))"
# "I GRANT Plaintiffs' Motion for Summary Judgment on Fair Use (D.I. 672)."
_FIRST_PERSON = re.compile(
    _SENTENCE + r"(?:Because [^.;()]{0,160}, )?I " + _VERB_1P + r" "
    r"(?P<title>[^()]{1,240}?(?:\(No\. ?\d+\)[^()]{0,80}?)?) ?" + _CITE + r" ?(?P<end>[.;]|$)"
)
_FIRST_PERSON_LOOSE = re.compile(r"\bI (?:GRANT|DENY|DISMISS)\b[^.;]{0,300}?" + _CITE)
# "Defendant's Motion to Dismiss (Doc. No. 54) is GRANTED."
_PASSIVE_CITED = re.compile(
    _SENTENCE + r"(?P<title>[^()]{1,200}?) ?" + _CITE + r" (?:is|are) (?:hereby )?"
    r"(?P<verb>GRANTED IN PART AND DENIED IN PART|DENIED IN PART AND GRANTED IN PART|"
    r"GRANTED|DENIED)(?P<end> ?\.|$)"
)
_PASSIVE_LOOSE = re.compile(_CITE + r" (?:is|are) (?:hereby )?(?:not )?(?i:granted|denied)\b")
# "ORDER GRANTING MOTION FOR PRELIMINARY INJUNCTION 6 ."
_VERB_CAPS = (
    r"(?P<verb>GRANTING IN PART AND DENYING IN PART|DENYING IN PART AND GRANTING IN PART|"
    r"GRANTING IN PART|DENYING IN PART|DENYING AS MOOT|GRANTING|DENYING)"
)
_CAPS_TITLE = re.compile(
    _VERB_CAPS + r" (?:(?:[A-Z.&]+ ){0,3}[A-Z.&]+['\u2019]S? )?MOTION (?:FOR|TO) "
    r"(?:(?:PARTIAL )?SUMMARY JUDGMENT|DISMISS|CLASS CERTIFICATION|(?:A )?PRELIMINARY INJUNCTION)"
    r" (?P<cited>\d+) ?(?P<end>[.;]|$)"
)
_CAPS_LOOSE = re.compile(
    r"(?:GRANTING|DENYING)\b[A-Z'\u2019 ,.&-]{0,200}?\bMOTIONS?\b[A-Z'\u2019 ,.&-]{0,200}? "
    r"(?P<numbers>\d+(?: \d+)*) ?(?:[.;]|$)"
)
# "ORDER ON 166 215 CROSS MOTIONS FOR SUMMARY JUDGMENT": the ruling is in the order.
_ORDER_ON = re.compile(r"ON (?P<numbers>\d+(?: \d+)*) [A-Z'\u2019 -]{0,40}?MOTIONS?\b")
# The title of one of the stage's motions and nothing else: the movant, the
# motion, and at most what it is "on".
_CITED_TITLE = re.compile(
    r"(?:the )?(?:(?:[A-Z][\w.,&-]* ){0,4}[A-Z][\w.,&-]*(?:'s?|\u2019s?) )?"
    r"(?i:(?:(?:renewed|partial|cross|joint|amended)[ -])*motion (?:for|to) "
    r"(?:(?:partial )?summary judgment|dismiss|class certification|"
    r"certify (?:a |the )?class|(?:a )?preliminary injunction))"
    r"(?P<tail>(?: on [^()]{1,120}?(?: ?\(No\. ?\d+\)[^()]{0,80}?)?)?)"
)
_NAMES_MOTION = re.compile(r"\bmotions?\b", re.I)
# A first-person ruling on a motion that is none of the stage's (to preclude,
# to exclude, to seal): its ruling words are not about the cited motion.
_OTHER_MOTION = re.compile(
    _SENTENCE + r"(?:Because [^.;()]{0,160}, ?)?I " + _VERB_1P + r" "
    r"(?:[A-Z][\w.&-]*['\u2019]?s?['\u2019]? ){0,4}Motions? (?:to|for|in) "
    r"(?!(?i:(?:partial )?summary judgment|dismiss|class certification|certify|"
    r"(?:a )?preliminary injunction)\b)"
)
# A ruling word in the court's capitals, or a word that limits a ruling, left
# in the text once its plain rulings are taken out.
_LEFT_OVER = re.compile(
    r"\b(?:GRANT|DEN[YI])\w*|(?i:\bhowever\b|\botherwise\b|\bother respects\b|\bsurviv\w*|"
    r"\bproceed\w*|\bexcept\b|\bas to\b|\breserv\w*|\bcounts? [IVX\d]+\b|\bin part\b)"
)
# A text that states a ruling it does not make.
_NOT_A_RULING = re.compile(
    r"\btentative\w*|\binclined\b|\brecommend\w*|\bshow cause\b|\bunless\b|\bif\b|"
    r"\bpreviously\b|\breconsider\w*|\bvacat\w*",
    re.I,
)
_PLAIN_RULING: Final[dict[str, MotionRuling]] = {
    "GRANT": MotionRuling.granted,
    "GRANTED": MotionRuling.granted,
    "GRANTING": MotionRuling.granted,
    "DENY": MotionRuling.denied,
    "DENIED": MotionRuling.denied,
    "DENYING": MotionRuling.denied,
    "GRANT IN PART": MotionRuling.granted_in_part,
    "GRANTING IN PART": MotionRuling.granted_in_part,
    "DENY IN PART": MotionRuling.granted_in_part,
    "DENYING IN PART": MotionRuling.granted_in_part,
    "GRANT IN PART AND DENY IN PART": MotionRuling.granted_in_part,
    "GRANTED IN PART AND DENIED IN PART": MotionRuling.granted_in_part,
    "GRANTING IN PART AND DENYING IN PART": MotionRuling.granted_in_part,
    "DENY IN PART AND GRANT IN PART": MotionRuling.granted_in_part,
    "DENIED IN PART AND GRANTED IN PART": MotionRuling.granted_in_part,
    "DENYING IN PART AND GRANTING IN PART": MotionRuling.granted_in_part,
    "DENY AS MOOT": MotionRuling.mooted,
    "DISMISS AS MOOT": MotionRuling.mooted,
    "DENYING AS MOOT": MotionRuling.mooted,
}
_UNSETTLED = "the docket text names the motion in a ruling the rule will not settle"


def _is_cited_title(title: str) -> bool:
    """Whether ``title`` is one of the stage's motions and nothing else."""
    match = _CITED_TITLE.fullmatch(title.strip())
    if match is None:
        return False
    tail = match.group("tail")
    return not (_QUALIFIER.search(tail) or _NAMES_MOTION.search(tail))


def _read_cited_ruling(  # noqa: PLR0912 - one branch per form and per refusal
    cleaned: str, number: int
) -> Reading:
    """Read the forms that cite motion ``number`` after its title."""
    head = _DOCKET_HEAD.match(cleaned)
    trailer = _TRAILER.search(cleaned)
    body = cleaned[head.end() if head is not None else 0 : trailer.start() if trailer else None]
    found: set[MotionRuling] = set()
    unsettled = False
    spans: list[tuple[int, int]] = []
    for match in (*_FIRST_PERSON.finditer(body), *_PASSIVE_CITED.finditer(body)):
        spans.append(match.span())
        if int(match.group("cited")) != number:
            continue
        if _is_cited_title(match.group("title")):
            found.add(_PLAIN_RULING[match.group("verb")])
        else:
            unsettled = True
    if head is not None:
        caps = _CAPS_TITLE.match(body)
        if caps is not None:
            spans.append(caps.span())
            if int(caps.group("cited")) == number:
                found.add(_PLAIN_RULING[caps.group("verb")])
        else:
            loose = _CAPS_LOOSE.match(body) or _ORDER_ON.match(body)
            if loose is not None and number in {int(n) for n in loose.group("numbers").split()}:
                unsettled = True
    if not found:
        # A ruling on the cited number in any other shape.
        unsettled = unsettled or any(
            int(match.group("cited")) == number
            for match in (*_FIRST_PERSON_LOOSE.finditer(body), *_PASSIVE_LOOSE.finditer(body))
        )
        return Reading(None, Leave.unstated, _UNSETTLED if unsettled else None)
    rest = body
    spans.extend(match.span() for match in _OTHER_MOTION.finditer(body))
    for start, end in spans:
        rest = rest[:start] + " " * (end - start) + rest[end:]
    if unsettled or len(found) > 1 or _LEFT_OVER.search(rest) or _NOT_A_RULING.search(body):
        return Reading(None, Leave.unstated, _UNSETTLED)
    leave = read_leave(body)
    if len(spans) > 1 and leave is not Leave.unstated:
        return Reading(None, leave, "the docket text grants or denies leave among several rulings")
    (ruling,) = found
    return Reading(ruling, leave)


# --- reading an order's text -------------------------------------------------

# The decretal language of an order. An order's text is only ever a check on
# the docket text's reading, never a reading on its own.
_ORDERED = re.compile(
    r"\bit\s+is\s+(?:hereby\s+|therefore\s+|accordingly\s+|so\s+)?ordered\b|"
    r"(?:^|[.:]\s+)ordered\s+that\b",
    re.I | re.M,
)
_CONCLUDING = re.compile(
    r"\bfor\s+the\s+(?:foregoing\s+)?reasons\b|"
    r"\bfor\s+(?:these|those|all\s+of\s+the\s+above)\s+reasons\b|\bin\s+conclusion\b|"
    r"\baccordingly,|^\s*conclusion\s*$",
    re.I | re.M,
)
# Ordering paragraphs this close together are one run of them.
_ORDERING_RUN_GAP: Final = 800


def decretal(order_text: str) -> str | None:
    """An order's decretal language, or ``None`` when it has no ordering anchor.

    It is the final run of "it is ordered" paragraphs, from the first of them
    after the last concluding anchor ("for the foregoing reasons",
    "accordingly", a "Conclusion" heading), else from the first of the last
    run of them, so a recital quoting an earlier order is left out; an order
    with none runs from its last concluding anchor.
    """
    ordered = list(_ORDERED.finditer(order_text))
    anchors = list(_CONCLUDING.finditer(order_text))
    if ordered:
        if anchors:
            after = [m for m in ordered if m.start() > anchors[-1].start()]
            if after:
                return order_text[anchors[-1].start() :]
        start = len(ordered) - 1
        while start > 0 and ordered[start].start() - ordered[start - 1].end() < _ORDERING_RUN_GAP:
            start -= 1
        return order_text[ordered[start].start() :]
    if not anchors:
        return None
    return order_text[anchors[-1].start() :]


_CLAUSE_END = re.compile(
    r";|(?<!\bno)(?<!\bnos)(?<!\bdkt)(?<!\becf)(?<!\bdoc)(?<!\bv)(?<!\bu\.s)\.(?:\s+|$)",
    re.I,
)
_REF = re.compile(
    r"(?:\b(?:ecf|dkt|doc|docket)\.?\s*(?:nos?\.?|#)?\s*|\[\s*|#\s*)(\d+(?:\s*(?:,|and|&)\s*\d+)*)",
    re.I,
)
# The predicate that must follow the motion's own citation directly.
_PASSIVE = re.compile(
    r"\s*[)\]]?\s*,?\s*(?:is|are|shall\s+be)\s+(?:hereby\s+)?(?P<p>"
    r"granted\s+in\s+part\s+and\s+denied\s+in\s+part|denied\s+in\s+part\s+and\s+granted\s+in\s+part|"
    r"granted\s+in\s+part|denied\s+in\s+part|denied\s+as\s+moot|moot|mooted|"
    r"granted|denied|withdrawn)\b",
    re.I,
)
_ACTIVE = re.compile(
    r"\b(?:court|it)\s+(?:hereby\s+)?(?P<a>"
    r"grants\s+in\s+part\s+and\s+denies\s+in\s+part|denies\s+in\s+part\s+and\s+grants\s+in\s+part|"
    r"grants\s+in\s+part|denies\s+in\s+part|denies\s+as\s+moot|grants|denies)\b",
    re.I,
)
# Between an active verb and the citation: the motion itself, by its name.
_ACTIVE_OBJECT = re.compile(
    r"\s*(?:the\s+)?(?:[\w'\u2019.,-]+\s+){0,4}?motions?\s+(?:to|for)\s+[\w\s'\u2019-]{0,40}?[(\[]?\s*$",
    re.I,
)
# A clause that conditions, negates or anticipates a ruling makes none, and
# one whose subject names another matter about the motion is about that
# matter, not the motion.
_HEDGE = re.compile(
    r"\b(?:not|if|why|will|would|may|might|should|could|cannot|unless|until|pending|"
    r"show\s+cause)\b",
    re.I,
)
_OTHER_MATTER = re.compile(
    r"\b(?:argument|hearing|leave|request|exhibit|reply|sur-?reply|opposition|response|"
    r"reconsideration|extension|seal|pages|stay|resolution|ruling|briefing|order\s+granting|"
    r"order\s+denying)\b",
    re.I,
)
_MOTION_WORD = re.compile(r"\bmotions?\b", re.I)
_QUALIFIER_MOOT = re.compile(r"\bmoot\b", re.I)
_GRANT_WORD = re.compile(r"\bgrant(?:ed|s|ing)\b", re.I)
_DENY_WORD = re.compile(r"\bden(?:ied|ies|ying)\b", re.I)
_PART_QUALIFIER = re.compile(
    r"\bas\s+to\b|\bin\s+all\s+other\s+respects\b|\binsofar\b|\bto\s+the\s+extent\b|"
    r"\bwith\s+respect\s+to\b",
    re.I,
)
# An exception or limit after the predicate is triage: "except that" opens a
# ruling on something else as often as on part of the motion.
_EXCEPTION = re.compile(r"\bexcept\b|\bonly\b", re.I)
_LEAVE_PHRASES = re.compile(
    r"\b(?:with(?:out)?\s+)?leave\s+to\s+(?:amend|replead)\b[^.;]*|"
    r"\bleave\s+to\s+(?:amend|replead)\s+(?:is\s+|shall\s+be\s+)?(?:granted|denied)\b",
    re.I,
)


def _ruling_word(phrase: str) -> MotionRuling:
    lowered = _WS.sub(" ", phrase.lower())
    if "in part" in lowered:
        return MotionRuling.granted_in_part
    if "moot" in lowered:
        return MotionRuling.mooted
    if lowered.startswith("withdrawn"):
        return MotionRuling.withdrawn
    return MotionRuling.granted if lowered.startswith("grant") else MotionRuling.denied


def _clause_ruling(  # noqa: PLR0911 - each return is one form the rule settles or refuses
    clause: str, number: int
) -> tuple[MotionRuling | None, str | None]:
    """The ruling one decretal clause makes on motion ``number``, and any conflict."""
    refs = [
        m for m in _REF.finditer(clause) if number in {int(n) for n in _NUMBER.findall(m.group(1))}
    ]
    if not refs:
        return None, None
    if len({m.group(1) for m in _REF.finditer(clause)}) > 1:
        return None, "an order clause cites several entries"
    if _HEDGE.search(clause):
        return None, None
    stripped = _LEAVE_PHRASES.sub(" ", clause)
    ref = next(
        (
            m
            for m in _REF.finditer(stripped)
            if number in {int(n) for n in _NUMBER.findall(m.group(1))}
        ),
        None,
    )
    if ref is None:
        return None, None
    head = stripped[: ref.start()]
    passive = _PASSIVE.match(stripped, ref.end())
    word: str | None = None
    tail = ""
    if passive is not None:
        if _OTHER_MATTER.search(head) or len(_MOTION_WORD.findall(head)) > 1:
            return None, None
        word, tail = passive.group("p"), stripped[passive.end() :]
    else:
        actives = list(_ACTIVE.finditer(head))
        if actives and _ACTIVE_OBJECT.fullmatch(head, actives[-1].end()):
            between = head[actives[-1].end() :]
            if _OTHER_MATTER.search(between) or len(_MOTION_WORD.findall(between)) > 1:
                return None, None
            word, tail = actives[-1].group("a"), stripped[ref.end() :]
    if word is None:
        return None, None
    return _qualify_tail(_ruling_word(word), tail)


def _qualify_tail(ruling: MotionRuling, tail: str) -> tuple[MotionRuling | None, str | None]:
    """A decretal ruling read with what follows its predicate in the same clause."""
    if ruling not in {MotionRuling.granted, MotionRuling.denied}:
        return ruling, None
    if _EXCEPTION.search(tail):
        return None, f"the order rules {ruling} with an exception or a limit"
    if _PART_QUALIFIER.search(tail):
        other = _DENY_WORD if ruling is MotionRuling.granted else _GRANT_WORD
        if other.search(tail):
            return MotionRuling.granted_in_part, None
        return None, f"the order rules {ruling} on part of the motion only"
    if _QUALIFIER_MOOT.search(tail):
        return MotionRuling.mooted, None
    return ruling, None


def read_order_ruling(order_text: str, number: int) -> Reading:
    """Read an order's decretal language for its ruling on motion ``number``.

    Leave is not read from an order's text: a decretal section can rule on
    several motions with different leave, and the order only checks the
    docket text's ruling.
    """
    section = decretal(order_text)
    if section is None:
        return Reading(None, Leave.unstated)
    cleaned = _clean(section)
    found: set[MotionRuling] = set()
    for clause in _CLAUSE_END.split(cleaned):
        if not clause or not clause.strip():
            continue
        ruling, conflict = _clause_ruling(clause, number)
        if conflict is not None:
            return Reading(None, Leave.unstated, conflict)
        if ruling is not None:
            found.add(ruling)
    if not found:
        return Reading(None, Leave.unstated)
    if len(found) > 1:
        return Reading(None, Leave.unstated, "the order rules on the motion in more than one way")
    (ruling,) = found
    return Reading(ruling, Leave.unstated)


# --- entries -----------------------------------------------------------------


def _entry_text(entry: Mapping[str, Any]) -> str:
    """The entry's own description, cut before PACER's attachment list."""
    return _clean(str(entry.get("description") or ""))


def _number(entry: Mapping[str, Any]) -> int | None:
    value = entry.get("entry_number")
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _filed(entry: Mapping[str, Any]) -> date | None:
    try:
        return date.fromisoformat(str(entry.get("date_filed")))
    except ValueError:
        return None


def cite(entry: Mapping[str, Any]) -> Citation:
    """The citation a resolution carries for ``entry``."""
    raw = entry.get("id")
    try:
        entry_id = int(raw) if raw is not None else None
    except (TypeError, ValueError):
        entry_id = None
    return Citation(entry_id=entry_id, entry_number=_number(entry), date_filed=_filed(entry))


def _ordered(entries: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Entries in docket order: by filing date, then entry number, then id."""

    def key(entry: Mapping[str, Any]) -> tuple[date, int, int]:
        cited = cite(entry)
        return (
            cited.date_filed or date.max,
            cited.entry_number if cited.entry_number is not None else 1 << 30,
            cited.entry_id or 0,
        )

    return sorted(entries, key=key)


def _after(entries: Sequence[Mapping[str, Any]], number: int) -> list[Mapping[str, Any]]:
    """The entries after the motion's own, in docket order.

    Where the motion's entry is not among ``entries``, an entry numbered above
    it is after it; an unnumbered entry (a minute order) counts only once a
    numbered entry after the motion precedes it.
    """
    ordered = _ordered(entries)
    for index, entry in enumerate(ordered):
        if _number(entry) == number:
            return ordered[index + 1 :]
    later: list[Mapping[str, Any]] = []
    started = False
    for entry in ordered:
        entry_number = _number(entry)
        if entry_number is not None:
            started = entry_number > number
        if started:
            later.append(entry)
    return later


# A docket entry that is the court's disposition, by its leading noun. A
# magistrate judge's recommendation is not a ruling; the order adopting one is.
_COURT_ENTRY = re.compile(
    r"^\s*(?:(?:amended|corrected|redacted|sealed|electronic|text|minute|"
    r"paperless|endorsed|stipulated)\s+)*(?:(?:memorandum\s+)?opinion\s+and\s+)?"
    r"(?:order|opinion|memorandum\s+(?:opinion|order|decision|and\s+order)|ruling|decision)\b|"
    r"^\s*minute\s+entry\b",
    re.I,
)
# An opinion, as against a bare order: an entry of this kind that cites the
# motion is almost always its ruling, so one the docket text cannot read is
# triage rather than passed over.
_OPINION_ENTRY = re.compile(
    r"^\s*(?:(?:amended|corrected|redacted|sealed)\s+)*(?:memorandum\s+)?(?:opinion|decision)\b|"
    r"^\s*(?:memorandum|opinion)\s+(?:and|&)\s+order\b|^\s*order\s+(?:and|&)\s+opinion\b",
    re.I,
)
_RECOMMENDATION = re.compile(r"\brecommend", re.I)
_ADOPTING = re.compile(r"^\s*(?:\w+\s+)?order\s+adopting\b", re.I)


# The court of appeals' orders and mandates land on the district docket too,
# and their entry numbers are the appeal's own.
_APPELLATE = re.compile(r"\busca\b|\bcourt\s+of\s+appeals\b|\bmandate\b", re.I)


def _is_court_entry(text: str) -> bool:
    if not _COURT_ENTRY.search(text) or _APPELLATE.search(text):
        return False
    return bool(_ADOPTING.search(text)) or not _RECOMMENDATION.search(text[:80])


# --- closures ----------------------------------------------------------------

# The forms that close the whole action without a merits decision, by their
# leading noun: never a motion asking for one, a response to it, or an order
# denying it.
_SETTLEMENT = r"(?:the\s+)?(?:proposed\s+)?(?:class\s+(?:action\s+)?)?settlement"
_CLOSURE_HEADS = re.compile(
    r"^\s*(?:joint\s+)?(?:stipulation|notice)\s+(?:and\s+\[?proposed\]?\s+order\s+)?"
    r"(?:of|for)\s+(?:voluntary\s+)?dismissal\b|"
    r"^\s*\[?(?:stipulated|consent|agreed)\]?\s+(?:final\s+)?judgment\b|"
    r"^\s*final\s+approval\s+order\b|"
    rf"^\s*(?:final\s+)?(?:order|judgment)\s+granting\s+final\s+approval\s+of\s+{_SETTLEMENT}\b|"
    r"^\s*(?:\w+\s+)?order\s+(?:granting|approving|so[-\s]ordering|entering)\s+(?:\[?\d+\]?\s+)?"
    r"(?:the\s+)?(?:joint\s+)?(?:stipulation|notice)\s+(?:of|for)\s+(?:voluntary\s+)?dismissal\b|"
    r"^\s*(?:\w+\s+)?order\s+granting\s+(?:\[?\d+\]?\s+)?(?:joint\s+|unopposed\s+)?motion\s+for\s+"
    rf"final\s+approval\s+of\s+{_SETTLEMENT}\b",
    re.I,
)
# What may follow a closure's head for it to close the whole action: prejudice
# words, the whole action or all claims, who filed it, the rule it rests on,
# and the clerk's trailer. Anything else (a party, a claim, a cause of action,
# "re:", an appeal, a related case) leaves it unread.
# Each piece is atomic and the run possessive, so a tail that fails fails in
# linear time.
_CLOSURE_TAIL = re.compile(
    r"(?>\s+|[,.;:]|"
    r"with(?:out)?\s+prejudice\b|"
    r"of\s+(?:the\s+|this\s+)?(?:entire\s+)?(?:action|case|matter)\b|"
    r"(?:of|as\s+to)\s+all\s+(?:claims|parties|defendants|counts)(?:\s+and\s+(?:counterclaims|parties))?\b|"
    r"(?:filed\s+)?by\s+(?:all\s+(?:parties|plaintiffs|defendants)|the\s+parties|plaintiffs?|defendants?)\b|"
    r"pursuant\s+to\s+(?:fed\.?\s*r\.?\s*civ\.?\s*p\.?\s*|federal\s+rule\s+of\s+civil\s+procedure\s+|rule\s+)?"
    r"41\S*|under\s+rule\s+41\S*|"
    r"and\s+(?:final\s+)?judgment\b|"
    r"signed\s+by\s+(?:(?:chief|senior|district|magistrate|u\.?s\.?|united\s+states)\s+)*judge\s+"
    r"[\w.'\u2019 -]{1,60}?\s+on\s+\d{1,2}/\d{1,2}/\d{2,4}|"
    r"\(\s*entered:[\s\S]*+|\(\s*\w{2,4}\s*\)|"
    r"\(\s*[a-z.'\u2019-]+,\s*[a-z.'\u2019 -]+\)"
    r")*+",
    re.I,
)


def _closes(text: str) -> bool:
    """Whether a docket text closes the whole action without a merits decision."""
    head = _CLOSURE_HEADS.search(text)
    if head is None:
        return False
    return _CLOSURE_TAIL.fullmatch(text, head.end()) is not None


def find_closure(entries: Iterable[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    """The first entry that closes the whole action without a merits decision."""
    for entry in _ordered(entries):
        if _closes(_entry_text(entry)):
            return entry
    return None


# --- the wider net -----------------------------------------------------------
#
# The reading a forward cell is refused on and an event is held back on. Its
# bias is the opposite of the resolver's below: that one records an outcome,
# so it passes over whatever it cannot read exactly; this one asks whether an
# outcome may be legible at all, so it answers on any sign of one and resolves
# nothing. A motion it holds that is in fact pending costs one forecast; a
# ruling it misses hands a forecast its answer.

# An entry the archive learned of from the court's notice of the filing, not
# from the docket sheet, is stored with no docket text: all it carries is the
# name CM/ECF gives the filing's event ("Order on Motion to Dismiss",
# "Terminate Civil Case"), on its main document, several events joined by
# " AND ". The newest entries of a docket are the likeliest to be stored so,
# and they are where a ruling the net exists for would be. The net reads such
# an entry by that name, each event on its own; the resolver never does, since
# a name states that the court ruled and not how.
_LABEL_JOIN = re.compile(r"\s+AND\s+")
# Event names that may end the action which no docket-text notation matches.
# The clerk's termination of the case always may. The court's order on a
# motion to dismiss does not say what it dismissed, so it may only while it
# is the last thing the court did: an action the order left standing goes on
# to further orders, hearings and conferences.
_LABEL_CASE_TERMINATED = re.compile(
    r"^\s*(?:~?util\s*-\s*)?terminated?\s+(?:civil\s+)?case\b", re.I
)
_LABEL_DISMISSAL_ORDER = re.compile(
    r"^\s*(?:[\w-]+\s+){0,4}?order\s+on\s+(?:[\w-]+\s+){0,3}?motions?\s+to\s+dismiss\b", re.I
)
_COURT_ACTS = re.compile(
    r"\border(?:ed)?\b|\bhearing\b|\bconference\b|\bopinion\b|\bruling\b|^\s*minute\s+entry\b",
    re.I,
)
# An event name with "order" in it that is a party's or a reporter's filing.
_LABEL_NOT_THE_COURTS = re.compile(r"\bproposed\b|^\s*transcript\b", re.I)
# The utility event CM/ECF files with an order that terminates pending
# motions. It does not say which. An order whose other event names say what
# it ruled on ("Order Relating Case", "Order on Stipulation") terminated
# that; one filed as a bare order may have terminated any motion.
_LABEL_TERMINATES_MOTIONS = re.compile(r"\bterminate\s+motions\b", re.I)
_LABEL_UTILITY = re.compile(r"^\s*~?util\s*-|^\s*\d+\s*-\s*terminate\b", re.I)
_LABEL_BARE_ORDER = re.compile(
    r"^\s*(?:(?:oral|minute|text|sealed|memorandum\s+and)\s+)?order\s*$|^\s*so\s+ordered\s*$", re.I
)


def _event_labels(entry: Mapping[str, Any]) -> list[str]:
    """The CM/ECF event names on the entry's main document, one per event."""
    documents = entry.get("recap_documents")
    if not isinstance(documents, list):
        return []
    for document in documents:
        if isinstance(document, Mapping) and document.get("attachment_number") is None:
            label = _clean(str(document.get("description") or ""))
            if label:
                return [part for part in _LABEL_JOIN.split(label) if part]
    return []


# A party's filing, by its leading noun: never the court's ruling. A notice of
# withdrawal is the one party filing that disposes of a motion.
_PARTY_FILING = re.compile(
    r"^\s*(?:(?:joint|unopposed|consent|emergency|renewed|amended|corrected|redacted|sealed|"
    r"first|second|third|ex\s+parte|\[?proposed\]?|supplemental|letter)\s+)*"
    r"(?:motion|response|reply|opposition|brief|memorandum\s+(?:of\s+law\s+)?(?:in|of\s+points)|"
    r"notice\s+(?!of\s+withdrawal|withdrawing|of\s+settlement)|declaration|affidavit|exhibits?|letter|"
    r"certificate|answer|complaint|objections?|statement|request|application|transcript|"
    r"summons|waiver|joinder|errata|appendix|sur-?reply|stipulation)\b",
    re.I,
)
_NET_RULING = (
    r"(?:grant\w*|den(?:y|ies|ied|ying|ial)|moot(?:ed)?|withdr[ae]w\w*|terminat\w+|"
    r"str(?:ike[sn]?|icken|uck|iking)|dismiss(?:e[sd]|ing|al)|allow(?:s|ed|ing)?|"
    r"overrul\w+|sustain\w*|adopt\w*|certif(?:y|ies|ied|ying)|enjoin\w*|"
    r"(?:enter|issu)(?:e[sd]?|s|ed|ing)\s+(?:an?\s+)?preliminary|convert\w*|recommend\w*|"
    r"discontinu\w+|declin\w+|reject\w+|approv\w+|well[\s-]taken)"
)
_NET_RULING_WORD = re.compile(rf"\b{_NET_RULING}\b", re.I)
# What a ruling is on when it is on something beside the motion: its schedule,
# its pages, its sealing, discovery, counsel, another kind of motion. A
# sentence that names one of these is read as about that.
_NET_OTHER_SUBJECT = re.compile(
    r"\b(?:exten(?:d|sion)\w*|enlarg\w*|continu\w*|schedul\w*|hearing|deadline\w*|"
    r"briefing|briefs?|supplement\w*|pages?|leave\s+to\s+file|seal\w*|pro\s+hac|"
    r"attorneys?|(?:as|of)\s+counsel|counsel\s+of\s+record|appear\w*|amicus|amici|stipulat\w*|stay\w*|expedit\w*|shorten\w*|"
    r"discovery|compel\w*|protective|limine|daubert|interven\w*|to\s+consolidate|consolidating|"
    r"reconsider\w*|default|sanctions?|judicial\s+notice|sur-?reply|conference|"
    r"under\s+(?:submission|advisement)|caption|arbitrat\w*)\b",
    re.I,
)
# How an entry names each kind of motion, or the relief it asks for.
_NET_KIND: Final[Mapping[TrialMoment, re.Pattern[str]]] = {
    TrialMoment.dismissal: re.compile(r"\bdismiss\w*|\b12\s*\(b\)|\bmtd\b", re.I),
    TrialMoment.class_certification: re.compile(
        r"\bclass\s+cert(?:ification)?\b|\bcertif\w+[^.;]{0,40}\bclass\b|\bclass\b[^.;]{0,20}\bcertif|"
        r"\bcertification\b",
        re.I,
    ),
    TrialMoment.summary_judgment: re.compile(
        r"\bsummary\s+judgment\b|\bmsj\b|\bcross-?motions?\b", re.I
    ),
    TrialMoment.preliminary_injunction: re.compile(r"\binjuncti\w+|\benjoin\w*", re.I),
}
# A number that is a quantity, a date, a time or a rule, not a docket entry.
_NOT_AN_ENTRY_BEFORE = r"(?<![\d/:.$§-])(?<!\brule\s)(?<!\bcount\s)(?<!\bcounts\s)(?<!\bexhibit\s)"
_NOT_AN_ENTRY_AFTER = (
    r"(?![\d/]|:\d|\.\d|\s*\(|\s*(?:days?|pages?|hours?|weeks?|months?|years?|percent|%|"
    r"a\.?m\b|p\.?m\b|u\.s\.c|f\.\s?(?:supp|[234]d)))"
)
_ENTRY_NUMBER = re.compile(rf"{_NOT_AN_ENTRY_BEFORE}\b(\d{{1,5}})\b{_NOT_AN_ENTRY_AFTER}", re.I)
# A ruling word and the entry number it governs: "granting 58", "denying as
# moot (72)", "GRANTED in part and DENIED in part [61]". The clause runs to
# the next ruling word, conjunction or stop, so what follows "and" is read on
# its own; a ruling word in the motion's own name ("Motion to Strike") does
# not end it.
_RULES_ON_NUMBER = re.compile(
    rf"\b{_NET_RULING}\b"
    r"(?:\s+(?:in\s+part|and|as\s+moot|without\s+prejudice|with\s+prejudice|"
    rf"{_NET_RULING})){{0,8}}"
    r"\s+(?:(?:the|unopposed|joint|consent|renewed|amended)\s+)*"
    r"(?:(?:ecf|dkt|doc|docket|d\.i\.)\.?\s*(?:nos?\.?|#)?\s*)?[\[(#]?\s*"
    rf"{_NOT_AN_ENTRY_BEFORE}(\d{{1,5}})\b{_NOT_AN_ENTRY_AFTER}[\])]?"
    rf"(?:(?!(?<!\bto\s)\b{_NET_RULING}\b|\band\b)[^.;,&])*",
    re.I,
)
# Another entry cited as one: "ECF No. 58", "[58]", "(58)", "#58", "re 58",
# "58 Motion". A date, a year, a courtroom or a count is not.
_CITED_ENTRY = re.compile(
    r"(?:\b(?:ecf|dkt|doc|docket|d\.i\.)\.?\s*(?:nos?\.?|#)?\s*|\[\s*|\(\s*|#\s*|\bre:?\s+)"
    r"(\d{1,5})\b(?![\d/]|\s*(?:days?\b|pages?\b|pp\b|pgs?\b))|"
    r"(?<![\d/:.$-])\b(\d{1,5})\s+(?:[\w'\u2019]+\s+){0,3}?motion",
    re.I,
)
# An entry number and the ruling stated after it: "119 is GRANTED", "[97] are
# hereby DENIED".
_NUMBER_IS_RULED = re.compile(
    rf"{_NOT_AN_ENTRY_BEFORE}\b(\d{{1,5}})\b[\])]?\s+(?:is|are)\s+(?:hereby\s+)?"
    rf"{_NET_RULING}\b(?:\s+(?:in\s+part|and|as\s+moot|{_NET_RULING})){{0,4}}",
    re.I,
)
# A run of entry numbers and the one ruling stated after them: "[45] and [49]
# are DENIED", "(Dkts. 45, 46 & 48) are GRANTED", "ECF Nos. 45, 47: DENIED".
_LIST_IS_RULED = re.compile(
    r"((?:[\[(#]?\b\d{1,5}\b[\])]?\s*(?:,\s*and|,|&|and)\s*"
    r"(?:(?:ecf|dkt|doc)\.?\s*(?:nos?\.?)?\s*)?){1,8}[\[(#]?\b\d{1,5}\b)[\])]*\s*"
    rf"(?::|(?:is|are)\s+(?:hereby\s+)?)\s*{_NET_RULING}\b",
    re.I,
)
_MONTH_BEFORE = re.compile(
    r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s*$|"
    r"(?:courtroom|division|room|suite|chapter|section|title)\s*$|"
    r"(?:case|civil|action|cause|mdl)\s+nos?\.?\s*$",
    re.I,
)
# A sentence ends at a stop followed by a capitalized word, so "L.R. 7-11",
# "ECF No. 45" and "Inc. filed" stay whole.
_SENTENCE_END = re.compile(r"(?<=;)\s+|(?<=\.)\s+(?=[A-Z][A-Za-z])")
# An entry that is the court's order on a motion and says no more: CM/ECF's
# "ORDER on Motion to Dismiss", "ORDER re 45".
_NET_ORDER_ON = re.compile(
    r"\border\s+(?:re:?|on|regarding|resolving|disposing\s+of|ruling\s+on)\b|^\s*ruling\s+on\b",
    re.I,
)
_FINDINGS = re.compile(r"^\s*findings\s+of\s+fact\b|^\s*ruling\b|^\s*decision\b", re.I)
# Words that state what may or would happen, not what the court did: a
# standing order's warning, an order to show cause. "Should" alone is not one,
# since a court finds that a motion "should be denied".
_HYPOTHETICAL = re.compile(
    r"\b(?:if|unless|why|whether|may|might|could|result\s+in|any\s+motions?)\b", re.I
)
# What a ruling is on when the motion is only what that thing concerns: "the
# request to adjourn argument on the motion to dismiss is granted". Read in
# the words that lead up to the motion, with no verb or stop between.
_LEADS_UP = re.compile(
    rf"(?:{_NET_OTHER_SUBJECT.pattern}|\b(?:oral\s+argument|argument|adjourn\w*|oversized|"
    r"time\s+to|(?:request|application|motion)\s+to\s+(?:file|adjourn|respond|oppose|exceed)|"
    r"(?:opposition|respond|response|reply|objections?)\s+to)\b)"
    r"(?:(?!\b(?:is|are|was|and)\b)[^.;,:])*$",
    re.I,
)
_REFERRAL = re.compile(r"\brefer(?:s|red|ring|ral|ence)?\b", re.I)
# A ruling word that opens a condition: "will be denied if", "dismissed unless".
_THEN_CONDITION = re.compile(r"\w+(?:\s+\w+){0,2}?\s+(?:if|unless)\b", re.I)
# A motion held for decision, which is its state and not another subject.
_HELD_FOR_DECISION = re.compile(r"\bunder\s+(?:submission|advisement)\b", re.I)
# The court's general order for its cases, which rules on no motion.
_STANDING_ORDER = re.compile(r"^\s*(?:\w+\s+){0,2}(?:standing|scheduling)\s+order\b", re.I)
# The adoption of a magistrate judge's report, which is made on a dispositive
# motion; a voluntary dismissal; the injunction itself; and, for a motion to
# dismiss, the amended complaint that follows its ruling or moots it.
_ADOPTS_REPORT = re.compile(
    r"\b(?:adopt|accept)\w*\b[^.;]{0,80}\b(?:report|recommendations?|findings)\b", re.I
)
_VOLUNTARY_DISMISSAL = re.compile(r"^\s*notice\s+of\s+voluntary\s+dismissal\b", re.I)
_ENTERED_INJUNCTION = re.compile(r"^\s*(?:order\s+(?:and|of)\s+)?preliminary\s+injunction\b", re.I)
_NEXT_PLEADING = re.compile(
    r"^\s*(?:(?:first|second|third|fourth|corrected|consolidated)\s+)*amended\s+"
    r"(?:class\s+action\s+)?complaint\b",
    re.I,
)
_CONDITIONAL = re.compile(
    r"\b(?:if|unless|until|once|when|should|why|could|may|might|would)\b", re.I
)
# The notation negated, or made of one party or one claim alone.
_NOT_OVER_BEFORE = re.compile(
    r"\b(?:not|no|default|partial)\s+(?:\w+\s+){0,2}$|"
    r"\b(?:counts?|claims?|causes?\s+of\s+action)\b[^.;]{0,40}\bof\s+(?:the\s+)?(?:\w+\s+){0,2}$",
    re.I,
)
_NOT_OVER_AFTER = re.compile(
    r"\w*\s*(?:(?:with|without)\s+prejudice\s+)?(?:as\s+to|until|unless|if|is\s+vacated)\b",
    re.I,
)
# The clerk's and the court's notations that an action is over or has left the
# court: closed, terminated, dismissed, transferred, remanded, or in judgment.
# The word between "close" and "case" is "this" or "the", or a slip of either
# ("thsi"), and a complaint dismissed with prejudice leaves nothing of the
# action, where it is the complaint itself (not a third party's, a
# counterclaim's or an intervenor's), whole, and not one count of it.
_ACTION_OVER = re.compile(
    r"\b(?:case|action|matter)\s+(?:is\s+|shall\s+be\s+|be\s+)?(?:hereby\s+)?"
    r"(?:closed|terminated|dismissed|remanded|transferred\s+(?:to|out))\b|"
    r"\bclerk\b[^.;]{0,80}?\b(?:close|terminate)\s+(?:th\w+\s+)?(?:case|action|file|matter)\b"
    r"(?!\s+no\.?\s+\S+\s+(?:ecf|dkt|doc)\b)|"
    r"(?<!third-party\s)(?<!third\sparty\s)(?<!counter-)(?<!cross-)(?<!intervenor\s)"
    r"\bcomplaint\s+(?:is\s+|shall\s+be\s+|be\s+)?(?:hereby\s+)?dismissed\s+with\s+prejudice\b"
    r"(?!\s+in\s+part\b)|"
    r"\bclerk\b[^.;]{0,80}?\b(?:case|action|file|matter)\s+(?:as\s+)?closed\b|"
    r"\border\s+(?:of\s+dismissal|(?:dismissing|transferring|remanding)\s+"
    r"(?:this\s+|the\s+)?(?:case|action))\b|\bdismissal\s+order\b|"
    r"\b(?:case|action)\s+(?:is\s+)?(?:hereby\s+)?discontinued\b|\border\s+of\s+discontinuance\b|"
    r"\btransferring\s+(?:this\s+|the\s+)?(?:case|action|claims)\b|^\s*notice\s+of\s+settlement\b|"
    r"^\s*(?:clerk['\u2019]?s\s+|final\s+)?judgment\b(?!\s+on\s+the\s+pleadings)|"
    r"\bjudgment\s+(?:shall\s+|is\s+|will\s+)?(?:be\s+)?enter|\bjs-?6\b",
    re.I,
)


def _sentences(text: str) -> list[str]:
    return [part for part in _SENTENCE_END.split(text) if part]


def _action_over(text: str) -> bool:
    """Whether a docket text says the action is over, in the present."""
    for sentence in _sentences(text):
        found = _ACTION_OVER.search(sentence)
        if (
            found is not None
            and not _CONDITIONAL.search(sentence[: found.start()])
            and not _NOT_OVER_BEFORE.search(sentence[: found.start()])
            and not _NOT_OVER_AFTER.match(sentence, found.end())
            and not re.search(r"\b(?:not|no)\b", found.group(0), re.I)
        ):
            return True
    return False


def action_over_signal(
    entries: Iterable[Mapping[str, Any]], *, after: int | None = None
) -> Citation | None:
    """The first entry that may show the action over, or ``None``.

    Wider than :func:`resolve_judgment`, and resolving nothing: a closure
    (:func:`find_closure`), or the court's or the clerk's notation, on an
    entry that is not a party's filing or the court of appeals', that the
    case is closed, terminated, dismissed, transferred, remanded or in
    judgment. A sentence that states it as a condition ("if no amended
    complaint is filed, the Clerk shall close the case") is not one. An entry
    stored with no docket text is read by its event names
    (:func:`_event_labels`): one that is a closure or such a notation, the
    clerk's termination of the case, or the court's order on a motion to
    dismiss after which the court has entered nothing on a later day. With
    ``after``, only the notations entered after that entry are read: a motion
    filed in an action is not disposed of by what the docket said before it.
    """
    listed = _ordered(entries) if after is None else _after(list(entries), after)
    closure = find_closure(listed)
    if closure is not None:
        return cite(closure)
    for index, entry in enumerate(listed):
        text = _clean(_entry_text(entry))
        if not text:
            labels = _event_labels(entry)
            if any(_label_action_over(label) for label in labels):
                return cite(entry)
            if any(_LABEL_DISMISSAL_ORDER.search(label) for label in labels) and not (
                _court_acted_after(entry, listed[index + 1 :])
            ):
                return cite(entry)
            continue
        if _APPELLATE.search(text) or _PARTY_FILING.search(text):
            continue
        if _action_over(text):
            return cite(entry)
    return None


def _label_action_over(label: str) -> bool:
    """Whether one event name of an entry with no docket text may show the action over."""
    if _closes(label):
        return True
    if _APPELLATE.search(label) or _PARTY_FILING.search(label):
        return False
    return _action_over(label) or _LABEL_CASE_TERMINATED.search(label) is not None


def _court_acted_after(entry: Mapping[str, Any], later: Sequence[Mapping[str, Any]]) -> bool:
    """Whether the court entered anything on a day after ``entry``'s.

    An order, a hearing or a conference, by the entry's docket text or, where
    it has none, by its event names; never a party's filing or the court of
    appeals'.
    """
    filed = _filed(entry)
    for other in later:
        other_filed = _filed(other)
        if filed is None or other_filed is None or other_filed <= filed:
            continue
        text = _clean(_entry_text(other))
        if text:
            acted = (
                not _APPELLATE.search(text)
                and not _PARTY_FILING.search(text)
                and _COURT_ACTS.search(text) is not None
            )
        else:
            acted = any(
                _COURT_ACTS.search(label)
                and not _APPELLATE.search(label)
                and not _PARTY_FILING.search(label)
                and not _LABEL_NOT_THE_COURTS.search(label)
                for label in _event_labels(other)
            )
        if acted:
            return True
    return False


def _own_cited(text: str, own: int) -> list[int]:
    """Where ``text`` names entry ``own``, in any form a docket uses."""
    found = []
    for match in _ENTRY_NUMBER.finditer(text):
        if int(match.group(1)) != own:
            continue
        if _MONTH_BEFORE.search(text[max(0, match.start() - 14) : match.start()]):
            continue
        if re.match(r"\s*,\s*\d{4}\b|-cv-|-\d", text[match.end() :]):
            continue
        found.append(match.start())
    return found


#: How far a ruling word may stand from what it rules on.
_REACH: Final = 160


def _rules_near(text: str, anchors: list[tuple[int, int]]) -> bool:
    """Whether a ruling word stands by one of ``anchors`` with nothing between.

    "By" is within :data:`_REACH` characters either side, in either order
    ("denying the motion to dismiss", "the motion to dismiss is denied"), and
    "nothing between" is no procedural subject and no condition in the text
    from one to the other: "GRANTS three more pages for the motion to
    dismiss" rules on pages. What stands outside the two (a conference set in
    the same order) does not matter, with three exceptions: a condition just
    before the pair ("may result in the motion being granted"); a procedural
    subject the motion's name hangs from ("argument on the motion to dismiss
    is denied"); and a ruling whose sentence ended before the motion was
    named ("Application granted. The motion to dismiss is due"). A
    recommendation in an order of referral is where the motion was sent, not
    what was recommended. A ruling word that opens a condition
    ("will be denied if") is not a ruling, and one that is itself the anchor
    ("the complaint is dismissed", for a motion to dismiss) is one unless its
    own sentence states a condition before it ("why this action should not be
    dismissed").
    """
    referral = _REFERRAL.search(text) is not None
    rulings = [
        (m.start(), m.end())
        for m in _NET_RULING_WORD.finditer(text)
        if not _THEN_CONDITION.match(text, m.start())
        and not (referral and m.group(0).lower().startswith("recommend"))
    ][:60]
    for start, end in anchors[:60]:
        for ruling, ruling_end in rulings:
            first = min(start, ruling)
            if _HYPOTHETICAL.search(text[max(0, first - 30) : first]):
                continue
            if ruling < end and start < ruling_end:
                sentence = _SENTENCE_END.split(text[max(0, ruling - _REACH) : ruling])[-1]
                if not _HYPOTHETICAL.search(sentence):
                    return True
                continue
            passive = start < ruling
            low, high = (end, ruling) if passive else (ruling_end, start)
            if high - low > _REACH:
                continue
            between = _HELD_FOR_DECISION.sub(" ", text[low:high])
            if _NET_OTHER_SUBJECT.search(between) or _HYPOTHETICAL.search(between):
                continue
            apart = len(_SENTENCE_END.split(between)) > 1
            if apart and not passive:
                continue
            if not apart and passive and _LEADS_UP.search(text[max(0, start - _REACH) : start]):
                continue
            return True
    return False


def _may_rule(text: str, event: MotionEvent) -> bool:
    """Whether one later entry's text may rule on motion ``event``."""
    own = event.entry_number
    if _STANDING_ORDER.search(text):
        return False
    ruled = {int(m.group(1)) for m in _RULES_ON_NUMBER.finditer(text)}
    for run in _LIST_IS_RULED.finditer(text):
        ruled.update(int(n) for n in re.findall(r"\d+", run.group(1)))
    if own in ruled:
        return True
    # Rulings the entry places on another numbered entry are set aside, clause
    # by clause, so an order granting an extension "re" the motion, or ruling
    # on a neighbouring motion, leaves nothing behind. The motion's number
    # joined to such a clause ("granting 58 and 45") is ruled on with it.
    rest = _RULES_ON_NUMBER.sub("\x00", _LIST_IS_RULED.sub("\x00", text))
    rest = _NUMBER_IS_RULED.sub(lambda m: m.group(0) if int(m.group(1)) == own else "\x00", rest)
    if re.search(rf"\x00\s*(?:,|&|and|,\s*and)\s*[\[(#]?\s*{own}\b(?![\d/])", rest):
        return True
    cites = [(at, at + 1) for at in _own_cited(rest, own)]
    others = {int(a or b) for a, b in _CITED_ENTRY.findall(rest) if int(a or b) != own}
    kinds = [m.span() for m in _NET_KIND[event.moment].finditer(rest)]
    # A ruling by the motion's number or its kind; or the court's order on the
    # motion that says no more.
    quiet = not _NET_OTHER_SUBJECT.search(rest)
    bare_order = _NET_ORDER_ON.search(rest) is not None and bool(cites or kinds) and quiet
    if bare_order or _rules_near(rest, cites) or _rules_near(rest, kinds):
        return True
    if others or "\x00" in rest:
        return False
    # On an entry that names no other entry: a ruling on "the motion", where
    # what the motion is for, if the entry goes on to say, is nothing
    # procedural; or an opinion, a decision or findings of fact.
    bare = [
        m.span()
        for m in re.finditer(
            r"\bmotions?\b(?!\s+to\b|\s+for\s+(?!(?:the\s+)?(?:foregoing\s+)?reasons\b))",
            rest,
            re.I,
        )
        if not _NET_OTHER_SUBJECT.search(
            _HELD_FOR_DECISION.sub(" ", _SENTENCE_END.split(rest[m.end() : m.end() + _REACH])[0])
        )
    ]
    opinion = _OPINION_ENTRY.search(rest) or _FINDINGS.search(rest)
    return opinion is not None or _rules_near(rest, bare)


def _withdraws(text: str, event: MotionEvent) -> bool:
    """Whether a party's filing withdraws motion ``event``, in any wording."""
    if not re.search(r"\bwithdr[ae]w", text, re.I) or re.search(
        r"\battorney|\bcounsel", text, re.I
    ):
        return False
    cited = bool(_own_cited(text, event.entry_number))
    return cited or _NET_KIND[event.moment].search(text) is not None


def motion_disposal_signal(
    event: MotionEvent, entries: Iterable[Mapping[str, Any]]
) -> Citation | Literal["motion-entry-absent"] | None:
    """What on this docket may already dispose of motion ``event``, or ``None``.

    A sign is the motion's own entry missing from ``entries``; an entry that
    may show the action over (:func:`action_over_signal`); a notice
    withdrawing the motion or voluntarily dismissing; for a motion to dismiss,
    an amended complaint filed after it; an entered preliminary
    injunction; an order adopting a magistrate judge's report; or an entry
    after the motion, not a party's filing or the court of appeals', that may
    rule on it. Such an entry carries a ruling word standing by the motion's
    number, by its kind or the relief it asks for, or, on an entry that cites
    no other entry and has no ruling set aside, by "the motion" not named as
    another kind, with no procedural subject and no condition between the
    two (:func:`_rules_near`); or it is the court's bare order on the motion;
    or it is an opinion, a decision or findings of fact on such an entry. A
    ruling the entry places on another numbered entry is set aside first, so
    an order that sets a hearing on the motion, extends its briefing, or
    rules on a neighbouring motion is no sign, while the motion's number
    joined to such a ruling, or standing in a list a ruling follows, is one.
    The court's standing or scheduling
    order is never one. An entry stored with no docket text is read the same
    way by each of its event names (:func:`_event_labels`). And a bare order
    the court filed with the event that terminates pending motions is a sign
    where its docket text places no ruling on a numbered entry and its event
    names say no more than that it is an order: nothing says which motions it
    terminated, so this one may be among them.
    """
    listed = list(entries)
    if not any(_number(e) == event.entry_number for e in listed):
        return "motion-entry-absent"
    over = action_over_signal(listed, after=event.entry_number)
    if over is not None:
        return over
    for entry in _after(listed, event.entry_number):
        text = _clean(_entry_text(entry))
        labels = _event_labels(entry)
        if not text:
            if any(_entry_may_dispose(label, event) for label in labels):
                return cite(entry)
            continue
        if _entry_may_dispose(text, event) or _terminates_unnamed(text, labels):
            return cite(entry)
    return None


def _terminates_unnamed(text: str, labels: Sequence[str]) -> bool:
    """Whether the court's entry terminates motions its docket text does not number."""
    if not any(_LABEL_TERMINATES_MOTIONS.search(label) for label in labels):
        return False
    named = [label for label in labels if not _LABEL_UTILITY.search(label)]
    if not all(_LABEL_BARE_ORDER.search(label) for label in named):
        return False
    if _APPELLATE.search(text) or _PARTY_FILING.search(text):
        return False
    return not (
        _RULES_ON_NUMBER.search(text)
        or _LIST_IS_RULED.search(text)
        or _NUMBER_IS_RULED.search(text)
    )


def _entry_may_dispose(text: str, event: MotionEvent) -> bool:
    """Whether one entry after the motion may dispose of motion ``event``."""
    if _APPELLATE.search(text):
        return False
    if _VOLUNTARY_DISMISSAL.search(text):
        return True
    if event.moment is TrialMoment.dismissal and _NEXT_PLEADING.search(text):
        return True
    if _PARTY_FILING.search(text):
        return _withdraws(text, event)
    if event.moment is TrialMoment.preliminary_injunction and _ENTERED_INJUNCTION.search(text):
        return True
    return _ADOPTS_REPORT.search(text) is not None or _may_rule(text, event)


# --- resolving a motion ------------------------------------------------------

_WITHDRAWAL_NOTICE = re.compile(
    r"^\s*notice\s+of\s+withdrawal\s+of\s+" + _NUM + r"|^\s*notice\s+withdrawing\s+" + _NUM,
    re.I,
)
_LIMITED = re.compile(r"\bas\s+to\b|\bonly\b|\bin\s+part\b|\bpartial\b", re.I)
# One movant's withdrawal of a joint motion leaves the others' standing.
_JOINT = re.compile(r"\bjoint\b", re.I)


def resolve_motion(  # noqa: PLR0911 - each return is one way a motion resolves
    event: MotionEvent,
    entries: Iterable[Mapping[str, Any]],
    *,
    order_texts: Mapping[int, str] | None = None,
) -> MotionResolution | Unresolved | None:
    """How motion ``event`` resolved on this docket, or ``None`` while it is open.

    ``entries`` are the docket's entries, in any order. ``order_texts`` maps an
    entry id to the text of the order or opinion that entry carries, where the
    caller has it. The first court entry after the motion whose docket text
    rules on it resolves it; the order's decretal language, where given, must
    not disagree. An opinion that cites the motion with no ruling the docket
    text can read is triage. A withdrawal notice naming the motion, with no
    limit, resolves it withdrawn, and a closure of the action before any
    ruling resolves it mooted.
    """
    texts = order_texts or {}
    listed = list(entries)
    own = next((e for e in listed if _number(e) == event.entry_number), None)
    joint = own is not None and bool(_JOINT.search(_entry_text(own)))
    combined = own is not None and bool(_NAMES_TRO.search(_entry_text(own)))
    for entry in _after(listed, event.entry_number):
        docket_text = _entry_text(entry)
        cited = cite(entry)
        if _closes(docket_text):
            return MotionResolution(
                event.moment, MotionRuling.mooted, None, cited, Source.docket_text
            )
        notice = _WITHDRAWAL_NOTICE.match(docket_text)
        if notice is not None:
            named = {int(n) for n in notice.groups() if n is not None}
            if event.entry_number in named and not joint and not _LIMITED.search(docket_text):
                return MotionResolution(
                    event.moment, MotionRuling.withdrawn, None, cited, Source.docket_text
                )
            continue
        if not _is_court_entry(docket_text):
            continue
        from_docket = read_docket_ruling(docket_text, event.entry_number)
        if event.moment is TrialMoment.preliminary_injunction and (
            from_docket.ruling is not None or from_docket.conflict is not None
        ):
            if _NAMES_TRO.search(docket_text):
                # A ruling on the restraining order is not the injunction's.
                continue
            if combined and not _NAMES_INJUNCTION.search(docket_text):
                return Unresolved(
                    event.moment,
                    "a ruling on a restraining-order-and-injunction motion names neither half",
                    (cited,),
                )
        if from_docket.conflict is not None:
            return Unresolved(event.moment, from_docket.conflict, (cited,))
        if from_docket.ruling is None:
            if _OPINION_ENTRY.search(docket_text) and _cites(docket_text, event.entry_number):
                return Unresolved(
                    event.moment,
                    "an opinion cites the motion and its docket text states no ruling",
                    (cited,),
                )
            continue
        order_text = texts.get(cited.entry_id) if cited.entry_id is not None else None
        from_order = (
            read_order_ruling(order_text, event.entry_number)
            if order_text
            else Reading(None, Leave.unstated)
        )
        if from_order.conflict is not None:
            return Unresolved(event.moment, from_order.conflict, (cited,))
        return _settle(event, cited, from_docket, from_order)
    return None


def _cites(text: str, number: int) -> bool:
    """Whether a docket text cites entry ``number`` (``45 Motion``, ``re 45``, ``[45]``)."""
    return bool(
        re.search(
            rf"(?:\b(?:ecf|dkt|doc|docket)\.?\s*(?:nos?\.?|#)?\s*|\[\s*|#\s*|\bre:?\s+)"
            rf"{number}\b|\b{number}\s+(?:[\w'\u2019]+\s+){{0,3}}?motion",
            text,
            re.I,
        )
    )


def _settle(
    event: MotionEvent, cited: Citation, from_docket: Reading, from_order: Reading
) -> MotionResolution | Unresolved:
    assert from_docket.ruling is not None
    ruling, source = from_docket.ruling, Source.docket_text
    if from_order.ruling is not None:
        if from_order.ruling is not ruling:
            return Unresolved(
                event.moment,
                f"the docket text reads {ruling} and the order reads {from_order.ruling}",
                (cited,),
            )
        source = Source.both
    leave: Leave | None = None
    if event.moment is TrialMoment.dismissal and ruling in {
        MotionRuling.granted,
        MotionRuling.granted_in_part,
    }:
        leave = from_docket.leave
    return MotionResolution(event.moment, ruling, leave, cited, source)


# --- the final disposition ---------------------------------------------------

_JUDGMENT_ENTRY = re.compile(
    r"^\s*(?:(?:final|amended|clerk'?s|corrected|partial|default)\s+)*judgment\b|"
    r"^\s*order\s+(?:and|of)\s+final\s+judgment\b",
    re.I,
)
# Not the final disposition: a partial, Rule 54(b) or default judgment (read
# from the entry's first sentence), a judgment for costs or fees (read from its
# head), or the court of appeals' judgment.
_FIRST_SENTENCE = re.compile(r"^[^.;]*")
_NOT_FINAL_LEAD = re.compile(r"\bpartial\b|\bdefault\b", re.I)
# A judgment under Rule 54(b) or Rule 55 anywhere in its text is not the
# action's final judgment ("pursuant to Fed. R. Civ. P. 55(b)(1)").
_NOT_FINAL_RULE = re.compile(
    r"\brule\s+54\s*\(\s*b\s*\)|\b54\s*\(\s*b\s*\)|\b55\s*\(\s*[ab]\s*\)|\brule\s+55\b", re.I
)
_COSTS_HEAD = re.compile(
    r"^\s*(?:clerk'?s\s+)?(?:judgment\s+(?:taxing|for|on)\s+(?:the\s+)?(?:costs|(?:attorneys?['\u2019]?\s+)?fees)|"
    r"(?:bill|taxation)\s+of\s+costs)\b",
    re.I,
)
# A judgment the rule will not read for a side: one limited to some parties or
# claims, or one on a counterclaim, crossclaim or third-party claim.
_JUDGMENT_TRIAGE = re.compile(
    r"\bas\s+to\b|\bcounter-?claims?\b|\bcross-?claims?\b|\bthird[-\s]party\b|"
    r"\bexcept\b|\bremand\w*|\bremains?\s+pending\b|\bremaining\b|"
    r"\bdefendants?\s+(?:shall\s+)?takes?\s+nothing\b|\bliability\b|\bto\s+be\s+determined\b|"
    r"\bdamages\s+(?:to\s+be|will\s+be|shall\s+be)\b",
    re.I,
)
# A later entry that may undo or replace the judgment.
_SUPERSEDES = re.compile(
    r"^\s*(?:(?:clerk'?s)\s+)*(?:amended|corrected)\s+(?:final\s+)?judgment\b|"
    r"\bvacat\w*\s+(?:\w+\s+){0,4}?judgment\b|\bset\s+aside\b|\bnew\s+trial\b|"
    r"\bjudgment\s+as\s+a\s+matter\s+of\s+law\b|\brule\s+(?:59|60)\b|"
    r"\balter\s+or\s+amend\b|\bremittitur\b|\bnotwithstanding\s+the\s+verdict\b|\bjnov\b|"
    r"\breopen\w*|\brevers\w*|\bremand\w*",
    re.I,
)
_SIDE = r"(?:the\s+)?(?:(?!(?:against|and|on|in|as)\b)[\w.,&-]+\s+){0,2}?"
_FAVOR_PLAINTIFF = re.compile(rf"\bin\s+favou?r\s+of\s+{_SIDE}plaintiffs?\b(?!['\u2019])", re.I)
_FAVOR_DEFENDANT = re.compile(rf"\bin\s+favou?r\s+of\s+{_SIDE}defendants?\b(?!['\u2019])", re.I)
_AGAINST_DEFENDANT = re.compile(
    rf"\bjudgment\s+(?:is\s+(?:hereby\s+)?)?(?:entered\s+)?against\s+{_SIDE}defendants?\b(?!['\u2019])",
    re.I,
)
_AGAINST_PLAINTIFF = re.compile(
    rf"\bjudgment\s+(?:is\s+(?:hereby\s+)?)?(?:entered\s+)?against\s+{_SIDE}plaintiffs?\b(?!['\u2019])|"
    r"\bplaintiffs?\s+(?:shall\s+)?takes?\s+nothing\b",
    re.I,
)


def _judgment_reading(  # noqa: PLR0911 - each return is one reading of a side
    text: str,
) -> tuple[JudgmentOutcome | None, str | None]:
    cleaned = _clean(text)
    if _closes(cleaned):
        return JudgmentOutcome.no_merits_decision, None
    if _JUDGMENT_TRIAGE.search(cleaned):
        return None, "the judgment is limited to some parties or claims, or a counterclaim"
    favor_p = bool(_FAVOR_PLAINTIFF.search(cleaned))
    favor_d = bool(_FAVOR_DEFENDANT.search(cleaned))
    for_p = favor_p or bool(_AGAINST_DEFENDANT.search(cleaned))
    for_d = favor_d or bool(_AGAINST_PLAINTIFF.search(cleaned))
    if for_p and for_d:
        if favor_p and favor_d:
            return JudgmentOutcome.mixed, None
        return None, "the judgment names both sides in different forms"
    if for_p:
        return JudgmentOutcome.plaintiff, None
    if for_d:
        return JudgmentOutcome.defendant, None
    return None, None


def read_judgment(text: str) -> JudgmentOutcome | None:
    """The side a final judgment's text names, or ``None`` when it names none it can read.

    Only "in favor of", "judgment against" and "take nothing" name a side; a
    mention of the claims against a party names none, and mixed needs both
    sides named "in favor of".
    """
    return _judgment_reading(text)[0]


def resolve_judgment(
    entries: Iterable[Mapping[str, Any]],
    *,
    order_texts: Mapping[int, str] | None = None,
) -> JudgmentResolution | Unresolved | None:
    """How the case's final disposition resolved, or ``None`` while it is open.

    The first entry that closes the action decides it: a closure without a
    merits decision, or a final judgment read for the side its docket text
    names, which the judgment's decretal language, where given, must not
    contradict. A partial, Rule 54(b), default or appellate judgment is passed
    over. A final judgment whose docket text names no side, or that a later
    entry amends, vacates or sets aside, is :class:`Unresolved`.
    """
    texts = order_texts or {}
    ordered = _ordered(entries)
    passed: list[Citation] = []
    for index, entry in enumerate(ordered):
        docket_text = _entry_text(entry)
        cited = cite(entry)
        if _closes(docket_text):
            if passed:
                return Unresolved(
                    TrialMoment.judgment,
                    "a closure follows a judgment the rule passed over",
                    (*passed, cited),
                )
            return JudgmentResolution(JudgmentOutcome.no_merits_decision, cited, Source.docket_text)
        if not _JUDGMENT_ENTRY.search(docket_text) or _APPELLATE.search(docket_text):
            continue
        lead = _FIRST_SENTENCE.match(docket_text)
        if (
            (lead and _NOT_FINAL_LEAD.search(lead.group(0)))
            or _NOT_FINAL_RULE.search(docket_text)
            or _COSTS_HEAD.search(docket_text)
        ):
            passed.append(cited)
            continue
        later = [
            cite(e)
            for e in ordered[index + 1 :]
            if _SUPERSEDES.search(_entry_text(e)) or _JUDGMENT_ENTRY.search(_entry_text(e))
        ]
        if later:
            return Unresolved(
                TrialMoment.judgment,
                "a later entry may amend, vacate, set aside or replace the judgment",
                (cited, *later),
            )
        judgment_text = texts.get(cited.entry_id) if cited.entry_id is not None else None
        return _settle_judgment(cited, docket_text, judgment_text)
    return None


def _settle_judgment(
    cited: Citation, docket_text: str, judgment_text: str | None
) -> JudgmentResolution | Unresolved:
    from_docket, conflict = _judgment_reading(docket_text)
    if conflict is not None:
        return Unresolved(TrialMoment.judgment, conflict, (cited,))
    if from_docket is None:
        return Unresolved(
            TrialMoment.judgment, "a final judgment's docket text names no side", (cited,)
        )
    if not judgment_text:
        return JudgmentResolution(from_docket, cited, Source.docket_text)
    from_order, order_conflict = _judgment_reading(decretal(judgment_text) or judgment_text)
    if order_conflict is not None or (from_order is not None and from_order is not from_docket):
        return Unresolved(
            TrialMoment.judgment,
            order_conflict
            or f"the docket text reads {from_docket} and the judgment reads {from_order}",
            (cited,),
        )
    return JudgmentResolution(from_docket, cited, Source.both if from_order else Source.docket_text)
