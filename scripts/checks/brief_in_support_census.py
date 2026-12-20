"""Census the respondents' cert-stage briefs in support of the petition.

Declared in a pull request's description as

    ```corpus-check
    uv run python scripts/checks/brief_in_support_census.py
    ```

it reads the latest stored snapshot of every live-polled SCOTUS cert docket
numbered in the Terms `--first-term` to `--last-term` (two-digit, default 16
to 26) and asks the document selector itself
(`pipeline.documents.select_documents`) for the filings it stores as
`brief-in-support`, so the bounds are the selector's own. It reports to the
file named by `CHECK_SUMMARY`:

- how many dockets were read and how many held no snapshot (read this first:
  a run that cannot reach the content store lands every docket here);
- how many briefs the selector takes, on how many dockets, and how many of
  those dockets carry more than one;
- which of those dockets have no disposition, by docket number;
- how many entries read as a brief in support before the first disposition
  entry and are not taken, which is an entry posting no `Main Document` link;
- how many entries before the first disposition entry open as a respondent's
  brief, carry the words "in support" and are refused by the reading, with
  their docket numbers (the near misses, to be read by hand);
- how many taken entries the supplemental-brief or party-letter reading would
  also match, the two arms below this one in the selector's chain (zero means
  no other kind's selection moves).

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
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fedcourtsai import corpus
from fedcourtsai.config import get_settings
from fedcourtsai.pipeline import documents
from fedcourtsai.pipeline.cert_signals import match_disposition_signal
from fedcourtsai.pipeline.prefetch import prefetch_by_case

_ENTRIES = "ProceedingsandOrder"
_RESPONDENT_BRIEF_RE = re.compile(
    r"^\s*(?:redacted\s+)?brief\b.*\brespondents?\b", re.IGNORECASE | re.DOTALL
)
_IN_SUPPORT_RE = re.compile(r"\bin\s+support\b", re.IGNORECASE)
_AMICUS_RE = re.compile(r"\bamic", re.IGNORECASE)


@dataclass
class Census:
    read: int = 0
    no_snapshot: int = 0
    taken: int = 0
    dockets: list[str] = field(default_factory=list)
    several: int = 0
    undecided: list[str] = field(default_factory=list)
    unlinked: int = 0
    shared: int = 0
    near_misses: int = 0
    near_miss_dockets: list[str] = field(default_factory=list)


def support_split(payload: Mapping[str, Any]) -> tuple[list[str], int, int]:
    """The entry texts the selector takes, the read entries it cannot take, and the near misses."""
    taken = [
        ref.description
        for ref in documents.select_documents(payload)
        if ref.kind == documents.KIND_BRIEF_IN_SUPPORT
    ]
    read = near = 0
    for entry in payload.get(_ENTRIES) or []:
        if not isinstance(entry, Mapping):
            continue
        text = str(entry.get("Text") or "")
        if match_disposition_signal(text) is not None:
            break
        if documents.is_brief_in_support_entry(text):
            read += 1
        elif (
            _RESPONDENT_BRIEF_RE.search(text)
            and _IN_SUPPORT_RE.search(text)
            and not _AMICUS_RE.search(text)
        ):
            near += 1
    return taken, max(0, read - len(taken)), near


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
        thread_name_prefix="brief-in-support",
    ) as stream:
        for case_id, snapshot in stream:
            census.read += 1
            if snapshot is None:
                census.no_snapshot += 1
                continue
            taken, unlinked, near = support_split(snapshot[1])
            census.unlinked += unlinked
            number, decided = rows[case_id]
            if near:
                census.near_misses += near
                census.near_miss_dockets.append(number)
            if not taken:
                continue
            census.taken += len(taken)
            census.dockets.append(number)
            census.several += 1 if len(taken) > 1 else 0
            census.shared += sum(
                1
                for text in taken
                if documents._is_supplemental_brief_entry(text)
                or documents._is_party_letter_entry(text)
            )
            if not decided:
                census.undecided.append(number)
    return census


def render(census: Census, first: int, last: int) -> str:
    lines = [
        f"Brief-in-support census, cert dockets of Terms {first} to {last}:",
        f"- dockets read: {census.read} (no stored snapshot: {census.no_snapshot})",
        f"- briefs in support the selector takes: {census.taken}",
        f"- dockets carrying one: {len(census.dockets)}",
        f"  - {', '.join(sorted(census.dockets)) or 'none'}",
        f"- of those, dockets carrying more than one: {census.several}",
        "- of those, dockets with no disposition: "
        + (", ".join(sorted(census.undecided)) or "none"),
        "- entries reading as a brief in support before the first disposition entry and "
        + f"not taken (no main document link): {census.unlinked}",
        "- entries before the first disposition entry opening as a respondent's brief, "
        + f'carrying "in support" and refused by the reading: {census.near_misses}',
        f"  - {', '.join(sorted(census.near_miss_dockets)) or 'none'}",
        "- taken entries the supplemental-brief or party-letter reading also matches: "
        + f"{census.shared}",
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
