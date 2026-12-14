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

# An order that consolidates the docket with another: "The petition for a writ
# of certiorari in No. 26-304 is GRANTED. The cases are consolidated, and a
# total of one hour is allotted for oral argument.", or "Petition GRANTED and
# consolidated with No. 22-1008". Keyed on the consolidating clause, because
# "consolidated" alone also rides entries that consolidate no cases: a
# consolidated brief, a lower court's consolidated record, a motion to
# consolidate that is denied.
_CONSOLIDATING_RE = re.compile(
    r"\bcases\s+are\s+consolidated\b|\bconsolidated\s+with\s+Nos?\.", re.IGNORECASE
)

# The dockets such an order names: "No. 26-304", "Nos. 19-715, 19-760 and
# 19-1540", "No. 21-86 and No. 21-1239". A petition's number only, introduced
# by "No.", so a lower court's four-digit-year number ("No. 2020-1037") and a
# statute's section are not read as one.
_ORDER_NUMBER = r"\d{2}-\d{1,5}\b(?!-)"
_NAMED_DOCKETS_RE = re.compile(
    rf"\bNos?\.\s*{_ORDER_NUMBER}"
    rf"(?:\s*(?:,\s*and\b|,|\band\b|&)\s*(?:Nos?\.\s*)?{_ORDER_NUMBER})*",
    re.IGNORECASE,
)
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


def consolidated_docket_numbers(
    payload: Mapping[str, Any], *, linked: Sequence[str] = ()
) -> tuple[str, ...]:
    """The dockets an order on ``payload`` consolidates it with by number, beyond ``linked``.

    Read off the proceedings entries that carry a consolidating clause
    (:data:`_CONSOLIDATING_RE`), every docket number such an entry introduces
    with "No.", normalized, in the order entered. The docket's own number, a
    repeat and a number already in ``linked`` (the caller's
    :func:`vide_docket_numbers`) are skipped, and the list stops at the room
    ``linked`` leaves under :data:`MAX_RELATED_DOCKETS`, so the Court's own
    links come first.

    The entry is the Court's order and the number is the Court's, so a docket
    read here is a companion as a ``Vide`` link is, not a candidate. A caller
    passes the payload the cell is placed on, as for the links: an order
    entered after the cell's moment is not on it. The Clerk's later notice that
    names the lead docket of a consolidated group
    (:func:`~.documents.consolidation_lead`) carries no such clause and is not
    read here; it says where the filings go, and the order has already named
    the members.
    """
    own = normalize_docket_number(str(payload.get("CaseNumber") or ""))
    room = MAX_RELATED_DOCKETS - len(linked)
    numbers: list[str] = []
    for text, _raw_date in proceedings_entries(payload):
        if not _CONSOLIDATING_RE.search(text):
            continue
        for named in _NAMED_DOCKETS_RE.finditer(text):
            for raw in _ORDER_NUMBER_RE.findall(named.group(0)):
                number = related_file_number(raw)
                if number is None or number == own or number in linked or number in numbers:
                    continue
                numbers.append(number)
    return tuple(numbers[: max(room, 0)])
