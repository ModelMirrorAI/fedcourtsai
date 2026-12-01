"""Census the cert-stage replies whose docket entry names the filer and no side.

Declared in a pull request's description as

    ```corpus-check
    uv run python scripts/checks/named_reply_census.py
    ```

it reads the latest stored snapshot of every live-polled SCOTUS cert docket
numbered in the Terms `--first-term` to `--last-term` (two-digit, default 16
to 26) and asks the document selector itself
(`pipeline.documents.select_documents`) for the filings it stores as
`cert-reply`, so the bounds are the selector's own. It reports to the file
named by `CHECK_SUMMARY`:

- how many dockets were read and how many held no snapshot (read this first:
  a run that cannot reach the content store lands every docket here);
- how many replies the selector takes from an entry carrying the word
  "petitioner" or "appellant", and how many from an entry naming the filer
  alone, the second split by the entry's verb;
- how many dockets the second kind is on, how many of them carry no other
  reply, which have no disposition, and their docket numbers;
- how many entries open as a reply of a named filer with no side word, post a
  `Main Document` link, sit before the first disposition entry, and are not
  taken, with their docket numbers. An entry the Clerk did not accept is not
  counted, since it posts no filing.

Counts and docket numbers only reach `CHECK_SUMMARY`, never an entry's text.
Payload reads are fanned across the content store's bounded reader pool
(`pipeline.prefetch.prefetch_by_case`), serial on a local blob. The corpus
vintage comes from `fedcourts corpus-info`, as in `corpus_vintage.py`.

Outside the lane, point `CHECK_SUMMARY` at any file and run it from a checkout
with a pulled corpus.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fedcourtsai import corpus
from fedcourtsai.config import get_settings
from fedcourtsai.pipeline.cert_signals import match_disposition_signal
from fedcourtsai.pipeline.documents import KIND_CERT_REPLY, select_documents
from fedcourtsai.pipeline.prefetch import prefetch_by_case

_ENTRIES = "ProceedingsandOrder"
_SIDED_RE = re.compile(r"\b(?:petitioners?|appellants?)\b", re.IGNORECASE)
_ANY_SIDE_RE = re.compile(
    r"\b(?:petitioners?|respondents?|appellants?|appellees?|applicants?|intervenors?"
    + r"|movants?|amic(?:us|i))\b",
    re.IGNORECASE,
)
_NAMED_OPENING_RE = re.compile(
    r"^\s*(?:redacted\s+)?reply\s+(?:brief\s+)?(?:of|for)\s+.+?\s+(?:filed|submitted)\b",
    re.IGNORECASE | re.DOTALL,
)
_SUBMITTED_RE = re.compile(r"\bsubmitted\b", re.IGNORECASE)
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
    sided: int = 0
    named: Counter[str] = field(default_factory=Counter)
    named_dockets: list[str] = field(default_factory=list)
    named_only: int = 0
    undecided: list[str] = field(default_factory=list)
    untaken: int = 0
    untaken_dockets: list[str] = field(default_factory=list)


def reply_split(payload: Mapping[str, Any]) -> tuple[int, list[str], int]:
    """The selector's sided replies, its named replies' verbs, and the named entries not taken."""
    taken = [ref.description for ref in select_documents(payload) if ref.kind == KIND_CERT_REPLY]
    sided = sum(1 for text in taken if _SIDED_RE.search(text))
    named = [
        "submitted" if _SUBMITTED_RE.search(text) else "filed"
        for text in taken
        if not _SIDED_RE.search(text)
    ]
    untaken = 0
    for entry in payload.get(_ENTRIES) or []:
        if not isinstance(entry, Mapping):
            continue
        text = str(entry.get("Text") or "")
        if match_disposition_signal(text) is not None:
            break
        if (
            _NAMED_OPENING_RE.search(text)
            and not _ANY_SIDE_RE.search(text)
            and not _NOT_ACCEPTED_RE.search(text)
            and _posts_main_document(entry)
            and text.strip() not in taken
        ):
            untaken += 1
    return sided, named, untaken


def candidates(conn: corpus.ReadConnection, first: int, last: int) -> dict[str, tuple[str, bool]]:
    """Each docket to read: its number and whether it has a disposition."""
    rows: dict[str, tuple[str, bool]] = {}
    for record in conn.execute(
        "SELECT case_id, docket_number, disposition FROM cases "
        "WHERE court = 'scotus' AND last_live_polled IS NOT NULL"
    ):
        number = str(record["docket_number"] or "")
        match = re.fullmatch(r"(\d\d)-\d+", number)
        if match is None or not first <= int(match.group(1)) <= last:
            continue
        rows[str(record["case_id"])] = (number, record["disposition"] is not None)
    return dict(sorted(rows.items()))


def run_census(conn: corpus.ReadConnection, first: int, last: int) -> Census:
    census = Census()
    rows = candidates(conn, first, last)
    with prefetch_by_case(
        list(rows),
        lambda case_id: corpus.latest_snapshot(conn, case_id),
        thread_name_prefix="named-reply",
    ) as stream:
        for case_id, snapshot in stream:
            census.read += 1
            if snapshot is None:
                census.no_snapshot += 1
                continue
            sided, named, untaken = reply_split(snapshot[1])
            census.sided += sided
            census.named.update(named)
            census.untaken += untaken
            number, decided = rows[case_id]
            if untaken:
                census.untaken_dockets.append(number)
            if not named:
                continue
            census.named_dockets.append(number)
            census.named_only += 0 if sided else 1
            if not decided:
                census.undecided.append(number)
    return census


def render(census: Census, first: int, last: int) -> str:
    lines = [
        f"Named cert-stage reply census, cert dockets of Terms {first} to {last}:",
        f"- dockets read: {census.read} (no stored snapshot: {census.no_snapshot})",
        f"- replies taken from an entry naming a side: {census.sided}",
        f"- replies taken from an entry naming the filer alone: {sum(census.named.values())}",
        f"  - entered as submitted: {census.named['submitted']}",
        f"  - entered as filed: {census.named['filed']}",
        f"- dockets carrying one: {len(census.named_dockets)}",
        f"  - {', '.join(sorted(census.named_dockets)) or 'none'}",
        f"- of those, dockets carrying no other reply: {census.named_only}",
        "- of those, dockets with no disposition: "
        + (", ".join(sorted(census.undecided)) or "none"),
        "- named-filer reply entries posting a main document, before the first disposition "
        + f"entry and not taken: {census.untaken}",
        f"  - {', '.join(sorted(census.untaken_dockets)) or 'none'}",
    ]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--first-term", type=int, default=16)
    parser.add_argument("--last-term", type=int, default=26)
    args = parser.parse_args(argv)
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
        census = run_census(conn, args.first_term, args.last_term)
    with Path(summary).open("a", encoding="utf-8") as handle:
        handle.write("`fedcourts corpus-info`:\n\n")
        handle.write(info.stdout)
        handle.write(
            "payload reads: "
            + ("the per-case content store" if corpus.payload_reads_offloaded() else "the blob")
            + "\n\n"
        )
        handle.write(render(census, args.first_term, args.last_term))
    sys.stderr.write(info.stderr)
    if census.read and census.no_snapshot == census.read:
        print("FAILED: every docket read as holding no snapshot", file=sys.stderr)
        return 1
    return info.returncode


if __name__ == "__main__":
    sys.exit(main())
