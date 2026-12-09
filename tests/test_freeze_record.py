"""The freeze record holds each entry once."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

_RECORD = Path("docs/freeze-record.md")


def _headings(text: str) -> list[str]:
    """Each entry's bold heading, whitespace-normalised, in file order.

    An entry opens with ``- **`` at the start of a line and its heading runs to
    the closing ``**``, which may be several wrapped lines on.
    """
    headings = []
    for entry in ("\n" + text).split("\n- **")[1:]:
        heading, closed, _ = entry.partition("**")
        assert closed, f"an entry heading is never closed: {entry[:80]!r}"
        headings.append(" ".join(heading.split()))
    return headings


def test_headings_are_read_across_wrapped_lines() -> None:
    text = "# Record\n\n- **One, recorded\n  2026-01-01.** Body.\n\n- **Two.** Body **bold**.\n"
    assert _headings(text) == ["One, recorded 2026-01-01.", "Two."]


def test_a_repeated_heading_is_seen_however_it_is_wrapped() -> None:
    text = "- **One, recorded 2026-01-01.** A.\n\n- **One, recorded\n  2026-01-01.** B.\n"
    assert Counter(_headings(text)).most_common(1) == [("One, recorded 2026-01-01.", 2)]


@pytest.mark.reads_docs
def test_no_entry_heading_appears_twice() -> None:
    # The record is append-only and an entry is cited by its heading, so a
    # heading that stands twice leaves a reader two candidates for one entry.
    # A conflict resolution that keeps both sides of a block is one way there.
    counts = Counter(_headings(_RECORD.read_text(encoding="utf-8")))
    repeated = sorted(heading for heading, n in counts.items() if n > 1)
    assert not repeated, f"{len(repeated)} repeated entry heading(s), first: {repeated[0]!r}"
