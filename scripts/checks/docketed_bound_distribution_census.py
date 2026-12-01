"""List the dockets whose distribution count moves from dist-v2 to dist-v3.

Declared in a pull request's description as

    ```corpus-check
    uv run python scripts/checks/docketed_bound_distribution_census.py
    ```

it reads every live-slice SCOTUS row's latest live-shaped snapshot — the frame
and the read `rederive-distribution-counts` uses — counts its conference
distributions under `dist-v2` and `dist-v3`, and reports to the file named by
`CHECK_SUMMARY`:

- the frame: rows read, rows with no live-shaped snapshot or no proceedings
  entries (read this first: a run that cannot reach the content store lands
  every row here), and rows whose two counts differ;
- the moves, by status (pending or resolved), by whether the row is in the
  distribution census's frame (the salience gate's scored segment with a
  parseable Term), and by the band the given salience version (default: the
  active one) gives each count;
- how many moved rows show the shape the rule is argued from: a motion for
  leave among the entries dated before the docketed date;
- two self-checks: rows whose dist-v3 count exceeds their dist-v2 count (the
  candidate only removes entries, so this must be 0), and rows the stored
  `distribution_count` column disagrees with the dist-v2 recount on;
- last, each moved row's status, docket number, case id, both counts, both
  bands, its shape, and how many entry-initial distributions the docketed-date
  rule leaves out.

`distribution-census --baseline-parse dist-v2 --candidate-parse dist-v3` is the
measure of record over the gate's scored segment; this listing names the rows
behind it so the entries can be read locally, which the summary cannot carry: counts and identifiers
only reach `CHECK_SUMMARY`, never an entry's text (docs/corpus-check.md).

The census exits non-zero, with a `FAILED:` line, when a count rises or when
every row read as unobservable.

Outside the lane, point `CHECK_SUMMARY` at any file and run it from a checkout
with a pulled corpus. `--version <label>` bands under another registered
salience version.
"""

from __future__ import annotations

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
from fedcourtsai.pipeline import caption, cert_signals, salience
from fedcourtsai.pipeline.prefetch import prefetch_by_case

BASELINE, CANDIDATE = "dist-v2", "dist-v3"

#: A motion for leave: the paper a petition waits behind before it is docketed.
_LEAVE_MOTION_RE = re.compile(r"\bmotion\b.{0,120}?\bfor\s+leave\b", re.IGNORECASE | re.DOTALL)


@dataclass(frozen=True)
class Moved:
    status: str
    docket_number: str
    case_id: str
    in_frame: bool
    counts: tuple[int, int]
    bands: tuple[str, str]
    leave_motion: bool
    left_out: int


@dataclass
class Census:
    rows: int = 0
    unobservable: int = 0
    increased: int = 0
    column_differs: int = 0
    moved: list[Moved] = field(default_factory=list)


def shape(payload: Mapping[str, Any]) -> tuple[bool, int]:
    """Whether a motion for leave predates the docketing, and the distributions left out."""
    docketed = cert_signals.docketed_date(payload)
    leave = False
    left_out = 0
    for text, raw in cert_signals.proceedings_entries(payload):
        filed = cert_signals.entry_date(raw)
        if docketed is None or filed is None or filed >= docketed:
            continue
        leave = leave or _LEAVE_MOTION_RE.search(text) is not None
        left_out += cert_signals.distribution_match(BASELINE, text, filed, docketed) is not None
    return leave, left_out


def run_census(conn: Any, *, version: str) -> Census:
    active = salience.scorer(version)
    census = Census()
    rows = list(corpus.iter_rows(conn, court="scotus", live_slice=True))
    census.rows = len(rows)
    with prefetch_by_case(
        [row.case_id for row in rows],
        lambda case_id: corpus.latest_live_snapshot(conn, case_id),
        thread_name_prefix="docketed-bound-census",
    ) as fetched:
        for row, (_, found) in zip(rows, fetched, strict=True):
            if found is None or not cert_signals.proceedings_entries(found[1]):
                census.unobservable += 1
                continue
            payload = found[1]
            before = cert_signals.snapshot_distribution_count(payload, parse=BASELINE)
            after = cert_signals.snapshot_distribution_count(payload, parse=CANDIDATE)
            if before is None or after is None:
                census.unobservable += 1
                continue
            if row.distribution_count is not None and row.distribution_count != before:
                census.column_differs += 1
            if before == after:
                continue
            census.increased += after > before
            in_frame = (
                caption._scored_segment(row)
                and active.in_segment(row)
                and corpus.scotus_term_year(row.docket_number) is not None
            )
            bands = (
                active.band(row.model_copy(update={"distribution_count": before})),
                active.band(row.model_copy(update={"distribution_count": after})),
            )
            leave, left_out = shape(payload)
            census.moved.append(
                Moved(
                    status="pending" if row.disposition is None else "resolved",
                    docket_number=row.docket_number,
                    case_id=row.case_id,
                    in_frame=in_frame,
                    counts=(before, after),
                    bands=(bands[0], bands[1]),
                    leave_motion=leave,
                    left_out=left_out,
                )
            )
    census.moved.sort(key=lambda m: (m.status, m.docket_number))
    return census


def failures(census: Census) -> list[str]:
    found = []
    if census.increased:
        found.append(f"{census.increased} row(s) count higher under {CANDIDATE}")
    if census.rows and census.unobservable == census.rows:
        found.append("every row read as unobservable: the content store was not reached")
    return found


def render(census: Census, *, version: str) -> str:
    moved = census.moved
    lines = [
        f"### Distribution counts that move from {BASELINE} to {CANDIDATE}",
        "",
        f"Live-slice SCOTUS rows: {census.rows}; unobservable: {census.unobservable}; "
        + f"count moves: {len(moved)}, of which pending: "
        + f"{sum(m.status == 'pending' for m in moved)}, in the census frame: "
        + f"{sum(m.in_frame for m in moved)}, band moves ({version}): "
        + f"{sum(m.bands[0] != m.bands[1] for m in moved)}.",
        "",
        "Moved rows with a motion for leave dated before the docketing: "
        + f"{sum(m.leave_motion for m in moved)} of {len(moved)}.",
        "",
        f"Self-checks: counts that rise: {census.increased} (must be 0); rows whose stored "
        + f"column differs from the {BASELINE} recount: {census.column_differs}.",
        "",
        f"| status | census frame | {version} band, {BASELINE} | {version} band, {CANDIDATE} "
        + "| rows |",
        "| --- | --- | --- | --- | --: |",
    ]
    tally = Counter((m.status, m.in_frame, m.bands) for m in moved)
    for (status, in_frame, bands), n in sorted(tally.items()):
        lines.append(
            f"| {status} | {'yes' if in_frame else 'no'} | {bands[0]} | {bands[1]} | {n} |"
        )
    lines += [f"FAILED: {reason}" for reason in failures(census)]
    lines += [
        "",
        "| status | docket | case | count | band | leave motion | left out |",
        "| --- | --- | --- | --- | --- | --- | --: |",
    ]
    for m in moved:
        band = m.bands[0] if m.bands[0] == m.bands[1] else f"{m.bands[0]} → {m.bands[1]}"
        lines.append(
            f"| {m.status} | {m.docket_number} | {m.case_id} | {m.counts[0]} → {m.counts[1]} "
            + f"| {band} | {'yes' if m.leave_motion else 'no'} | {m.left_out} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    version = (
        args[args.index("--version") + 1] if "--version" in args else salience.SALIENCE_VERSION
    )
    summary = os.environ.get("CHECK_SUMMARY")
    if not summary:
        print("CHECK_SUMMARY is unset; name the file to report to", file=sys.stderr)
        return 2
    settings = get_settings()
    db = corpus.corpus_db_path(settings.corpus_root)
    if not db.exists():
        print(f"no corpus at {db}; corpus-pull first", file=sys.stderr)
        return 1
    info = subprocess.run(
        [sys.executable, "-m", "fedcourtsai.cli", "corpus-info"],
        capture_output=True,
        text=True,
        check=False,
    )
    with corpus.connect_readonly(db, backend=settings.corpus_backend) as conn:
        census = run_census(conn, version=version)
    with Path(summary).open("a", encoding="utf-8") as handle:
        handle.write("`fedcourts corpus-info`:\n\n")
        handle.write(info.stdout)
        handle.write(
            "payload reads: "
            + ("the per-case content store" if corpus.payload_reads_offloaded() else "the blob")
            + "\n\n"
        )
        handle.write(render(census, version=version))
    sys.stderr.write(info.stderr)
    if failures(census):
        return 1
    return info.returncode


if __name__ == "__main__":
    sys.exit(main())
