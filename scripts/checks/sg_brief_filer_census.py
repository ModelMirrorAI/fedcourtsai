"""Census the United States' amicus briefs entered under the filer's full name.

Declared in a pull request's description as

    ```corpus-check
    uv run python scripts/checks/sg_brief_filer_census.py
    ```

it reads the latest stored snapshot of every live-polled SCOTUS docket the
corpus dates a call for the views of the Solicitor General or a cert grant on,
the two populations the shared entry anchor
(`pipeline.cert_signals.is_sg_invited_brief_entry`) is read over, and asks the
readers themselves: `cert_signals.sg_invited_brief_position` for the invited
brief's entry, and `pipeline.documents.select_documents` (each docket read
alone, with no lead) for the filings stored as `sg-invited-brief` and
`merits-amicus-united-states`. It reports to the file named by `CHECK_SUMMARY`:

- how many dockets were read and how many held no snapshot (read this first:
  a run that cannot reach the content store lands every docket here);
- how many dockets locate an invited brief, and of those how many from an
  entry that names the filer "United States of America", with their docket
  numbers, which of them post a `Main Document` link, and which have no cert
  disposition dated;
- how many dockets store the United States' merits amicus brief, and of those
  how many from an entry under the full name, with their docket numbers and
  which of them have no merits judgment;
- how many dockets carry a brief entry that opens on the full name, says
  "amicus" and is neither the located invited brief nor the stored merits
  amicus brief (an entry with no `Main Document` link among them), with their
  docket numbers.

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
from fedcourtsai.pipeline.cert_signals import proceedings_entries, sg_invited_brief_position
from fedcourtsai.pipeline.documents import (
    KIND_MERITS_AMICUS_UNITED_STATES,
    KIND_SG_INVITED_BRIEF,
    select_documents,
)
from fedcourtsai.pipeline.prefetch import prefetch_by_case

# Deliberately wider than the readers' own anchor ("amici" as well, and any
# words after the name), so an entry they refuse still shows as unread.
_FULL_NAME_RE = re.compile(
    r"^\s*brief\s+(?:amic(?:us|i)\s+curiae\s+)?(?:of|for)\s+(?:the\s+)?united\s+states"
    + r"\s+of\s+america\b",
    re.IGNORECASE,
)
_AMICUS_RE = re.compile(r"\bamic(?:us|i)\b", re.IGNORECASE)


@dataclass
class Census:
    read: int = 0
    no_snapshot: int = 0
    invited: int = 0
    invited_full_name: list[str] = field(default_factory=list)
    invited_full_name_stored: list[str] = field(default_factory=list)
    invited_full_name_pending: list[str] = field(default_factory=list)
    merits: int = 0
    merits_full_name: list[str] = field(default_factory=list)
    merits_full_name_pending: list[str] = field(default_factory=list)
    unread_full_name: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DocketReading:
    """What one docket's readers hold: flags only, never text."""

    invited: bool
    invited_full_name: bool
    invited_stored: bool
    merits: bool
    merits_full_name: bool
    unread_full_name: bool


def read_docket(payload: Mapping[str, Any]) -> DocketReading:
    """The invited brief and the merits amicus brief on one docket, by filer name."""
    entries = proceedings_entries(payload)
    position = sg_invited_brief_position(payload)
    invited_text = entries[position][0] if position is not None else None
    stored = {ref.kind: ref.description for ref in select_documents(payload)}
    merits_text = stored.get(KIND_MERITS_AMICUS_UNITED_STATES)
    read = {text.strip() for text in (invited_text, merits_text) if text is not None}
    return DocketReading(
        invited=invited_text is not None,
        invited_full_name=bool(invited_text and _FULL_NAME_RE.search(invited_text)),
        invited_stored=KIND_SG_INVITED_BRIEF in stored,
        merits=merits_text is not None,
        merits_full_name=bool(merits_text and _FULL_NAME_RE.search(merits_text)),
        unread_full_name=any(
            _FULL_NAME_RE.search(text) and _AMICUS_RE.search(text) and text.strip() not in read
            for text, _ in entries
        ),
    )


def candidates(conn: corpus.ReadConnection) -> dict[str, tuple[str, bool, bool]]:
    """Each docket to read: its number, whether cert is disposed, whether judgment is in."""
    rows: dict[str, tuple[str, bool, bool]] = {}
    for record in conn.execute(
        "SELECT case_id, docket_number, date_cert_granted, date_cert_denied, merits_decided "
        "FROM cases WHERE court = 'scotus' AND last_live_polled IS NOT NULL "
        "AND (cvsg_date IS NOT NULL OR date_cert_granted IS NOT NULL)"
    ):
        rows[str(record["case_id"])] = (
            str(record["docket_number"] or record["case_id"]),
            record["date_cert_granted"] is not None or record["date_cert_denied"] is not None,
            record["merits_decided"] is not None,
        )
    return dict(sorted(rows.items()))


def run_census(conn: corpus.ReadConnection) -> Census:
    census = Census()
    rows = candidates(conn)
    with prefetch_by_case(
        list(rows),
        lambda case_id: corpus.latest_snapshot(conn, case_id),
        thread_name_prefix="sg-brief-filer",
    ) as stream:
        for case_id, snapshot in stream:
            census.read += 1
            if snapshot is None:
                census.no_snapshot += 1
                continue
            reading = read_docket(snapshot[1])
            number, disposed, decided = rows[case_id]
            census.invited += reading.invited
            census.merits += reading.merits
            if reading.invited_full_name:
                census.invited_full_name.append(number)
                if reading.invited_stored:
                    census.invited_full_name_stored.append(number)
                if not disposed:
                    census.invited_full_name_pending.append(number)
            if reading.merits_full_name:
                census.merits_full_name.append(number)
                if not decided:
                    census.merits_full_name_pending.append(number)
            if reading.unread_full_name:
                census.unread_full_name.append(number)
    return census


def _listed(numbers: list[str]) -> str:
    return ", ".join(sorted(numbers)) or "none"


def render(census: Census) -> str:
    lines = [
        "United States amicus filer-name census, live-polled SCOTUS dockets with a dated "
        + "invitation or cert grant:",
        f"- dockets read: {census.read} (no stored snapshot: {census.no_snapshot})",
        f"- dockets locating an invited brief: {census.invited}",
        "- of those, from an entry naming the United States of America: "
        + f"{len(census.invited_full_name)}",
        f"  - {_listed(census.invited_full_name)}",
        f"  - posting a main document: {_listed(census.invited_full_name_stored)}",
        f"  - with no cert disposition dated: {_listed(census.invited_full_name_pending)}",
        f"- dockets storing the United States' merits amicus brief: {census.merits}",
        "- of those, from an entry naming the United States of America: "
        + f"{len(census.merits_full_name)}",
        f"  - {_listed(census.merits_full_name)}",
        f"  - with no merits judgment: {_listed(census.merits_full_name_pending)}",
        "- dockets with an amicus brief entry opening on the United States of America that "
        + "is neither the located invited brief nor the stored merits amicus brief: "
        + f"{len(census.unread_full_name)}",
        f"  - {_listed(census.unread_full_name)}",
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
