"""Census the merits replies read from a side-less entry or from a sur-reply.

Declared in a pull request's description as

    ```corpus-check
    uv run python scripts/checks/merits_reply_census.py
    ```

it reads the latest stored snapshot of every live-polled SCOTUS docket the
corpus dates a cert grant on and asks the document selector itself
(`pipeline.documents.select_documents`, each docket read alone, with no lead)
for the filings it stores as `merits-reply-petitioner` and
`merits-reply-respondent`, so the bounds are the selector's own. It reports to
the file named by `CHECK_SUMMARY`:

- how many dockets were read and how many held no snapshot (read this first:
  a run that cannot reach the content store lands every docket here);
- how many replies the selector takes per side, and of those how many from an
  entry naming the filer and no side, and how many from a sur-reply, with the
  docket numbers of both and which of them have no merits judgment yet;
- how many entries dated after the grant open as a reply of a named filer with
  no side word, post a `Main Document` link and are not taken, and how many
  sur-reply entries are not taken, with their docket numbers.

Counts and docket numbers only reach `CHECK_SUMMARY`, never an entry's text.
Payload reads are fanned across the content store's bounded reader pool
(`pipeline.prefetch.prefetch_by_case`), serial on a local blob. The corpus
vintage comes from `fedcourts corpus-info`, as in `corpus_vintage.py`.

Outside the lane, point `CHECK_SUMMARY` at any file and run it from a checkout
with a pulled corpus.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fedcourtsai import corpus
from fedcourtsai.config import get_settings
from fedcourtsai.pipeline.cert_signals import cert_grant_date, entry_date
from fedcourtsai.pipeline.documents import (
    KIND_MERITS_REPLY_PETITIONER,
    KIND_MERITS_REPLY_RESPONDENT,
    select_documents,
)
from fedcourtsai.pipeline.prefetch import prefetch_by_case

_ENTRIES = "ProceedingsandOrder"
_REPLY_KINDS = (KIND_MERITS_REPLY_PETITIONER, KIND_MERITS_REPLY_RESPONDENT)
_ANY_SIDE_RE = re.compile(
    r"\b(?:petitioners?|respondents?|appellants?|appellees?|applicants?|intervenors?"
    + r"|movants?|amic(?:us|i))\b",
    re.IGNORECASE,
)
_NAMED_OPENING_RE = re.compile(
    r"^\s*(?:redacted\s+)?reply\s+(?:brief\s+)?(?:of|for)\s+.+?\s+(?:filed|submitted)\b",
    re.IGNORECASE | re.DOTALL,
)
_SUR_REPLY_RE = re.compile(r"^\s*(?:redacted\s+)?sur[-\s]?reply\b", re.IGNORECASE)
_NOT_ACCEPTED_RE = re.compile(r"\bnot\s+accepted\b", re.IGNORECASE)


def _posts_main_document(entry: Mapping[str, Any]) -> bool:
    return any(
        isinstance(link, Mapping)
        and str(link.get("Description") or "").strip().casefold() == "main document"
        for link in entry.get("Links") or []
    )


@dataclass
class Census:
    read: int = 0
    no_snapshot: int = 0
    taken: dict[str, int] = field(default_factory=lambda: dict.fromkeys(_REPLY_KINDS, 0))
    named: list[str] = field(default_factory=list)
    sur_replies: list[str] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)
    untaken_named: list[str] = field(default_factory=list)
    untaken_sur_replies: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DocketReading:
    """What one docket's selection holds: counts and flags, never text."""

    kinds: tuple[str, ...]
    named: bool
    sur_reply: bool
    untaken_named: bool
    untaken_sur_reply: bool


def read_docket(payload: Mapping[str, Any]) -> DocketReading:
    """The selector's merits replies on one docket, and the reply entries it leaves."""
    taken = {
        ref.description: ref.kind for ref in select_documents(payload) if ref.kind in _REPLY_KINDS
    }
    granted_on = cert_grant_date(payload)
    untaken_named = untaken_sur_reply = False
    for entry in payload.get(_ENTRIES) or []:
        if not isinstance(entry, Mapping):
            continue
        text = str(entry.get("Text") or "")
        filed = entry_date(str(entry.get("Date") or "") or None)
        if granted_on is None or filed is None or filed <= granted_on:
            continue
        if text.strip() in taken or not _posts_main_document(entry):
            continue
        if _NOT_ACCEPTED_RE.search(text):
            continue
        if _SUR_REPLY_RE.search(text):
            untaken_sur_reply = True
        elif _NAMED_OPENING_RE.search(text) and not _ANY_SIDE_RE.search(text):
            untaken_named = True
    return DocketReading(
        kinds=tuple(taken.values()),
        named=any(
            not _ANY_SIDE_RE.search(text) and not _SUR_REPLY_RE.search(text) for text in taken
        ),
        sur_reply=any(_SUR_REPLY_RE.search(text) for text in taken),
        untaken_named=untaken_named,
        untaken_sur_reply=untaken_sur_reply,
    )


def candidates(conn: corpus.ReadConnection) -> dict[str, tuple[str, bool]]:
    """Each granted docket to read: its number and whether its merits judgment is in."""
    rows: dict[str, tuple[str, bool]] = {}
    for record in conn.execute(
        "SELECT case_id, docket_number, merits_decided FROM cases "
        "WHERE court = 'scotus' AND last_live_polled IS NOT NULL "
        "AND date_cert_granted IS NOT NULL"
    ):
        rows[str(record["case_id"])] = (
            str(record["docket_number"] or record["case_id"]),
            record["merits_decided"] is not None,
        )
    return dict(sorted(rows.items()))


def run_census(conn: corpus.ReadConnection) -> Census:
    census = Census()
    rows = candidates(conn)
    with prefetch_by_case(
        list(rows),
        lambda case_id: corpus.latest_snapshot(conn, case_id),
        thread_name_prefix="merits-reply",
    ) as stream:
        for case_id, snapshot in stream:
            census.read += 1
            if snapshot is None:
                census.no_snapshot += 1
                continue
            reading = read_docket(snapshot[1])
            number, decided = rows[case_id]
            for kind in reading.kinds:
                census.taken[kind] += 1
            if reading.named:
                census.named.append(number)
            if reading.sur_reply:
                census.sur_replies.append(number)
            if (reading.named or reading.sur_reply) and not decided:
                census.pending.append(number)
            if reading.untaken_named:
                census.untaken_named.append(number)
            if reading.untaken_sur_reply:
                census.untaken_sur_replies.append(number)
    return census


def _listed(numbers: list[str]) -> str:
    return ", ".join(sorted(numbers)) or "none"


def render(census: Census) -> str:
    lines = [
        "Merits reply census, live-polled SCOTUS dockets with a dated cert grant:",
        f"- dockets read: {census.read} (no stored snapshot: {census.no_snapshot})",
        f"- petitioner replies taken: {census.taken[KIND_MERITS_REPLY_PETITIONER]}",
        f"- respondent replies taken: {census.taken[KIND_MERITS_REPLY_RESPONDENT]}",
        f"- dockets whose reply is taken from an entry naming the filer alone: {len(census.named)}",
        f"  - {_listed(census.named)}",
        f"- dockets whose reply is taken from a sur-reply: {len(census.sur_replies)}",
        f"  - {_listed(census.sur_replies)}",
        f"- of both, dockets with no merits judgment: {_listed(census.pending)}",
        "- dockets with a post-grant named-filer reply entry posting a main document and "
        + f"not taken: {len(census.untaken_named)}",
        f"  - {_listed(census.untaken_named)}",
        "- dockets with a post-grant sur-reply entry posting a main document and not taken: "
        + f"{len(census.untaken_sur_replies)}",
        f"  - {_listed(census.untaken_sur_replies)}",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    summary = os.environ.get("CHECK_SUMMARY")
    if not summary:
        print("CHECK_SUMMARY is unset; name the file to report to", file=sys.stderr)
        return 2
    settings = get_settings()
    db = corpus.corpus_db_path(settings.corpus_root)
    info = subprocess.run(
        [sys.executable, "-m", "fedcourtsai.cli", "corpus-info"],
        capture_output=True,
        text=True,
        check=False,
    )
    with corpus.connect_readonly(db, backend=settings.corpus_backend) as conn:
        census = run_census(conn)
    with Path(summary).open("a", encoding="utf-8") as handle:
        handle.write("`fedcourts corpus-info`:\n\n")
        handle.write(info.stdout)
        handle.write(
            "payload reads: "
            + ("the per-case content store" if corpus.payload_reads_offloaded() else "the blob")
            + "\n\n"
        )
        handle.write(render(census))
    sys.stderr.write(info.stderr)
    if census.read and census.no_snapshot == census.read:
        print("FAILED: every docket read as holding no snapshot", file=sys.stderr)
        return 1
    return info.returncode


if __name__ == "__main__":
    sys.exit(main())
