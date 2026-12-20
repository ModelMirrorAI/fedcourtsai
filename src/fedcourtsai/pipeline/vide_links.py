"""The dockets a SCOTUS docket links as ``Vide``, read off its own payload.

A leaf over the corpus's docket-number normalizer, so both readers take one
rule: the provisioner, which stages each linked docket under
``record/related/``, and the cell context, which freezes the list on the
prediction so a board can cut a forecast by whether its docket was linked.

Beside the links, the dockets an order of the Court consolidates the docket
with by number (:func:`consolidated_docket_numbers`). The Court can grant two
petitions and consolidate them in the grant order itself without linking
them, so the order's own words are then the only trace on the docket that the
two are one argued case. The provisioner stages those too; the cell context's
list stays the Court's links alone.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any, Final

from ..corpus import normalize_docket_number
from .cert_signals import proceedings_entries

#: The relation the Court's docket JSON writes on a linked docket in its
#: ``RelatedCaseNumber`` list: a cross-petition, a companion case, or the
#: petition this one is held for, linked on both sides.
VIDE_RELATION: Final = "Vide"

#: The relation a ``related.json`` row names for a docket the Court's own order
#: consolidates the cell's docket with by number, where the Court does not link
#: the two as ``Vide``.
CONSOLIDATED_RELATION: Final = "consolidated"

#: At most this many linked dockets are staged, in the order the Court lists
#: them. Each costs a snapshot read, and a docket linked to more than a handful
#: is a group whose lead the cell's own snapshot already names.
MAX_RELATED_DOCKETS: Final = 4

# A SCOTUS docket number as `normalize_docket_number` leaves it: a two-digit
# Term, the form letter (`-` for a petition, `A` for an application, `O` for an
# original action) and the sequence. The number becomes a file name under
# `record/related/`, so anything else upstream serves is refused, as a document
# kind is (`_checked_kind`).
_RELATED_NUMBER_RE = re.compile(r"^\d{2}[-AO]\d{1,5}$")

# The separators between the numbers of one ``DisplayCaseNumber`` that names
# several dockets: the Court writes a group of companions into a single entry
# ("26-199, 26-201, 26-332, 26-335"), so each listed number is read on its own.
_DISPLAY_NUMBER_SPLIT_RE = re.compile(r"[,;&]|\band\b", re.IGNORECASE)

# An order that consolidates the docket with others names them one of two ways.
#
# It grants each petition by number and then says so: "The petition for a writ
# of certiorari in No. 26-304 is GRANTED. The cases are consolidated, and a
# total of one hour is allotted for oral argument." The members are the
# numbers introduced "in No." ahead of the clause: the same entry can name a
# court of appeals' case ("the mandate of the ... Second Circuit, case No.
# 19-1540, is hereby stayed"), which "in" does not introduce, and after the
# clause it sets briefing by docket, which adds no member.
_CASES_CONSOLIDATED_RE = re.compile(r"\bcases\s+are\s+consolidated\b", re.IGNORECASE)

# Or it joins the docket to a named one: "Petition GRANTED and consolidated
# with No. 24-1113", "This case is consolidated with No. 21-1086". The members
# are the numbers that follow.
_CONSOLIDATED_WITH_RE = re.compile(r"\bconsolidated\s+with\s+(?=Nos?\.)", re.IGNORECASE)

# What makes the second wording something other than the Court's order: a
# severance ("no longer consolidated with No."), a denial, a party's motion to
# be consolidated, and a filing that mentions a consolidation below.
_NOT_AN_ORDER_RE = re.compile(r"\bno\s+longer\b|\bnot\b|\bmotion\b|\bfiled\b", re.IGNORECASE)

# A later order that severs the docket from one it was consolidated with:
# "This case is no longer consolidated with No. 19-518, ...".
_SEVERED_RE = re.compile(r"\bno\s+longer\s+consolidated\s+with\s+(?=Nos?\.)", re.IGNORECASE)

# A list of petition numbers: "No. 26-304", "Nos. 18-1334, 18-1475 and
# 18-1496", "No. 21-86 and No. 21-1239". Two-digit Term, a dash, the serial,
# so a lower court's four-digit-year number ("No. 2020-1037") is not read as
# one; a court of appeals' two-digit-year number has the same shape, which is
# why the first wording reads only a list that "in" introduces.
_ORDER_NUMBER = r"\d{2}[-\u2010-\u2015]\d{1,5}\b(?![-\u2010-\u2015])"
_NUMBER_LIST = (
    rf"Nos?\.\s*{_ORDER_NUMBER}"
    rf"(?:\s*(?:,\s*and\b|,|\band\b|&)\s*(?:Nos?\.\s*)?{_ORDER_NUMBER})*"
)
_IN_NUMBERS_RE = re.compile(rf"\bin\s+({_NUMBER_LIST})", re.IGNORECASE)
_LEADING_NUMBERS_RE = re.compile(_NUMBER_LIST, re.IGNORECASE)
_ORDER_NUMBER_RE = re.compile(_ORDER_NUMBER)


def related_file_number(raw: str) -> str | None:
    """``raw`` as a docket number a ``record/related/`` file may be named by, or ``None``.

    Normalized (:func:`~fedcourtsai.corpus.normalize_docket_number`) and shaped
    as a SCOTUS docket number, so every reader that stages a related docket
    names its file by one rule.
    """
    number = normalize_docket_number(raw)
    if number is None or not _RELATED_NUMBER_RE.match(number):
        return None
    return number


def vide_docket_numbers(payload: Mapping[str, Any]) -> tuple[str, ...]:
    """The docket numbers ``payload`` links as ``Vide``, normalized, in served order.

    Read off ``RelatedCaseNumber``, the list the Court's JSON carries on both
    sides of the link (``{"DisplayCaseNumber": "25-1323", "RelatedType":
    "Vide"}``). Any other relation type is skipped, as are the docket's own
    number, a repeat and a number not shaped as a SCOTUS docket number, and the
    list stops at :data:`MAX_RELATED_DOCKETS`.

    One entry may list several dockets in its ``DisplayCaseNumber`` ("26-199,
    26-201"): a group of companions the Court writes together. Each part is
    read under the same rules, so a malformed part drops only itself. The
    single-number entries come first, in served order, and the groups' numbers
    after them, in the order written, so a large group cannot crowd a
    cross-petition or the petition a docket is held for out of the bound.

    A caller passes the payload the cell is placed on, so a link the Court
    added after the cell's moment is not read off a ``dated`` snapshot; a
    ``truncated`` one keeps the latest list, since the field is undated.
    """
    linked = payload.get("RelatedCaseNumber")
    if not isinstance(linked, list):
        return ()
    own = normalize_docket_number(str(payload.get("CaseNumber") or ""))
    singles: list[list[str]] = []
    groups: list[list[str]] = []
    for item in linked:
        if not isinstance(item, Mapping):
            continue
        if str(item.get("RelatedType") or "").strip().lower() != VIDE_RELATION.lower():
            continue
        parts = _DISPLAY_NUMBER_SPLIT_RE.split(str(item.get("DisplayCaseNumber") or ""))
        (singles if len(parts) == 1 else groups).append(parts)
    numbers: list[str] = []
    for parts in singles + groups:
        for part in parts:
            number = related_file_number(part)
            if number is None or number == own or number in numbers:
                continue
            numbers.append(number)
    return tuple(numbers[:MAX_RELATED_DOCKETS])


def _listed(text: str) -> list[str]:
    return _ORDER_NUMBER_RE.findall(text)


def _order_names(text: str) -> tuple[list[str], list[str]]:
    """The numbers one entry consolidates the docket with, and those it severs it from."""
    severed = _SEVERED_RE.search(text)
    if severed is not None:
        listed = _LEADING_NUMBERS_RE.match(text, severed.end())
        return [], _listed(listed.group(0)) if listed else []
    clause = _CASES_CONSOLIDATED_RE.search(text)
    if clause is not None:
        ahead = text[: clause.start()]
        return [n for found in _IN_NUMBERS_RE.finditer(ahead) for n in _listed(found.group(1))], []
    joined = _CONSOLIDATED_WITH_RE.search(text)
    if joined is None or _NOT_AN_ORDER_RE.search(text[: joined.start()]):
        return [], []
    listed = _LEADING_NUMBERS_RE.match(text, joined.end())
    return (_listed(listed.group(0)) if listed else []), []


def consolidated_docket_numbers(
    payload: Mapping[str, Any], *, linked: Sequence[str] = ()
) -> tuple[str, ...]:
    """The dockets an order on ``payload`` consolidates it with by number, beyond ``linked``.

    Read off the proceedings entries, in the order entered: each petition
    number an order names as consolidated with the docket
    (:data:`_CASES_CONSOLIDATED_RE`, :data:`_CONSOLIDATED_WITH_RE`),
    normalized, less any a later order severs it from (:data:`_SEVERED_RE`).
    The docket's own number, a repeat and a number already in ``linked`` (the
    caller's :func:`vide_docket_numbers`) are skipped, and the list stops at
    the room ``linked`` leaves under :data:`MAX_RELATED_DOCKETS`, so the
    Court's own links come first.

    The entry is the Court's order and the number is the Court's, which is a
    stronger tie than a shared filing; it is still a reading of prose, and an
    order worded another way, or one that names its members without "No.", is
    missed rather than guessed at. A caller passes the payload the cell is
    placed on, as for the links: an order entered after the cell's moment is
    not on it, and neither is a later severance. Nothing here asks whether the
    docket was granted; the wording is an order's, and a docket that carries
    none names none. The Clerk's later notice that names the lead docket of a
    consolidated group (:func:`~.documents.consolidation_lead`) carries
    neither wording and is not read here; it says where the filings go, and
    the order has already named the members.
    """
    own = normalize_docket_number(
        str(payload.get("CaseNumber") or payload.get("docket_number") or "")
    )
    room = MAX_RELATED_DOCKETS - len(linked)
    numbers: list[str] = []
    for text, _raw_date in proceedings_entries(payload):
        joined, severed = _order_names(text)
        for raw in severed:
            number = related_file_number(raw)
            if number in numbers:
                numbers.remove(number)
        for raw in joined:
            number = related_file_number(raw)
            if number is None or number == own or number in linked or number in numbers:
                continue
            numbers.append(number)
    return tuple(numbers[: max(room, 0)])
