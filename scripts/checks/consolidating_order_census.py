"""Census the granted dockets an order consolidates with a docket the Court does not link.

Declared in a pull request's description as

    ```corpus-check
    uv run python scripts/checks/consolidating_order_census.py
    ```

it reads the latest stored snapshot of every live-polled SCOTUS docket with a
cert grant date numbered in the Terms `--first-term` to `--last-term`
(two-digit, default 17 to 26), reads each as a predict cell's related read
does (`pipeline.vide_links.vide_docket_numbers`, then
`consolidated_docket_numbers`), and reports to the file named by
`CHECK_SUMMARY`:

- how many dockets were read and how many held no snapshot (read this first:
  a run that cannot reach the content store lands every docket here);
- how many carry an order consolidating them with another docket by number;
- of those, how many name a docket their latest snapshot does not link as
  `Vide`, by Term, with their docket numbers: the dockets only the order
  ties;
- how many of the dockets so named have no live row in the corpus.

The latest snapshot is read, so a docket the Court linked after its grant
counts as linked here though a cell placed at the grant would have read the
order alone: the count is a floor on the cells the read reaches.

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
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from fedcourtsai import corpus
from fedcourtsai.config import get_settings
from fedcourtsai.pipeline import vide_links
from fedcourtsai.pipeline.prefetch import prefetch_by_case


@dataclass
class Census:
    read: int = 0
    no_snapshot: int = 0
    ordered: int = 0
    unlinked: dict[str, tuple[str, ...]] = field(default_factory=dict)
    absent: list[str] = field(default_factory=list)


def candidates(conn: corpus.ReadConnection, first: int, last: int) -> dict[str, str]:
    """Each docket to read, by case id: its number."""
    rows: dict[str, str] = {}
    for record in conn.execute(
        "SELECT case_id, docket_number FROM cases WHERE court = 'scotus' "
        "AND last_live_polled IS NOT NULL AND date_cert_granted IS NOT NULL"
    ):
        number = str(record["docket_number"] or "")
        match = re.fullmatch(r"(\d\d)-\d+", number)
        if match is not None and first <= int(match.group(1)) <= last:
            rows[str(record["case_id"])] = number
    return dict(sorted(rows.items()))


def run_census(conn: corpus.ReadConnection, first: int, last: int) -> Census:
    census = Census()
    rows = candidates(conn, first, last)
    with prefetch_by_case(
        list(rows),
        lambda case_id: corpus.latest_snapshot(conn, case_id),
        thread_name_prefix="consolidated",
    ) as stream:
        for case_id, snapshot in stream:
            census.read += 1
            if snapshot is None:
                census.no_snapshot += 1
                continue
            payload = snapshot[1]
            if not vide_links.consolidated_docket_numbers(payload):
                continue
            census.ordered += 1
            linked = vide_links.vide_docket_numbers(payload)
            beyond = vide_links.consolidated_docket_numbers(payload, linked=linked)
            if beyond:
                census.unlinked[rows[case_id]] = beyond
    named = sorted({number for beyond in census.unlinked.values() for number in beyond})
    live = corpus.live_scotus_case_ids_by_docket_numbers(conn, named) if named else {}
    census.absent = [number for number in named if number not in (live or {})]
    return census


def render(census: Census, first: int, last: int) -> str:
    by_term = Counter(number[:2] for number in census.unlinked)
    lines = [
        f"Consolidating-order census, granted cert dockets of Terms {first} to {last}:",
        f"- dockets read: {census.read} (no stored snapshot: {census.no_snapshot})",
        f"- dockets an order consolidates with another by number: {census.ordered}",
        f"- of those, naming a docket not linked as Vide: {len(census.unlinked)}",
        "- by Term: " + (", ".join(f"{t}: {n}" for t, n in sorted(by_term.items())) or "none"),
        *(
            f"  - {number} names {', '.join(beyond)}"
            for number, beyond in sorted(census.unlinked.items())
        ),
        "- named dockets with no live corpus row: " + (", ".join(census.absent) or "none"),
    ]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--first-term", type=int, default=17)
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
