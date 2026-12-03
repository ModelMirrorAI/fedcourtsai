"""The corpus file's ranged-read contract (``fedcourtsai.corpus``).

Ranged remote reads — read-only SQLite over HTTP range requests against the
immutable corpus blob — are governed by two properties this suite pins down:
the file's physical layout (64 KB pages, non-WAL at rest) and every agent /
provisioning read path resolving through an index rather than a table scan.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable
from datetime import date
from functools import partial
from pathlib import Path

from fedcourtsai import corpus
from fedcourtsai.fixture import build_fixture_corpus
from fedcourtsai.schemas import Disposition, EventKind

# --- physical layout ------------------------------------------------------------


def _legacy_db(db_path: Path, *, page_size: int = 4096, wal: bool = False) -> None:
    """A populated database with a pre-contract physical layout."""
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(f"PRAGMA page_size = {page_size}")
        if wal:
            conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("CREATE TABLE t (k TEXT PRIMARY KEY, v TEXT)")
        conn.execute("INSERT INTO t VALUES ('a', 'b')")
        conn.commit()
    finally:
        conn.close()


def test_connect_creates_ranged_layout(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        assert conn.execute("PRAGMA page_size").fetchone()[0] == corpus.RANGED_PAGE_SIZE
    assert corpus.check_ranged_layout(db) == []


def test_check_ranged_layout_graceful_before_pull(tmp_path: Path) -> None:
    # Absent and empty files are the pre-pull states, not problems.
    assert corpus.check_ranged_layout(tmp_path / "corpus.db") == []
    empty = tmp_path / "empty.db"
    empty.touch()
    assert corpus.check_ranged_layout(empty) == []


def test_check_ranged_layout_flags_small_pages(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _legacy_db(db, page_size=4096)
    problems = corpus.check_ranged_layout(db)
    assert len(problems) == 1
    assert "page size 4096" in problems[0]


def test_check_ranged_layout_flags_wal(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _legacy_db(db, page_size=corpus.RANGED_PAGE_SIZE, wal=True)
    problems = corpus.check_ranged_layout(db)
    assert len(problems) == 1
    assert "WAL" in problems[0]


def test_ensure_ranged_layout_migrates_and_preserves(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _legacy_db(db, page_size=4096, wal=True)
    assert corpus.ensure_ranged_layout(db) is True
    assert corpus.check_ranged_layout(db) == []
    conn = sqlite3.connect(db)
    try:
        assert conn.execute("SELECT v FROM t WHERE k = 'a'").fetchone()[0] == "b"
    finally:
        conn.close()
    # Already in shape: the second call is a header-read no-op.
    assert corpus.ensure_ranged_layout(db) is False


def test_ensure_ranged_layout_no_file_is_noop(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    assert corpus.ensure_ranged_layout(db) is False
    assert not db.exists()


def test_fixture_corpus_has_ranged_layout(tmp_path: Path) -> None:
    db = build_fixture_corpus(tmp_path / "corpus.db")
    assert corpus.check_ranged_layout(db) == []


# --- index-served read paths ----------------------------------------------------

# A full table scan plans as exactly "SCAN <table>"; an index-served walk says
# "... USING [COVERING] INDEX ...". Only the former is a regression.
_FULL_SCAN = re.compile(r"SCAN (cases|events|snapshots)\b(?! USING)")


def _select_plans(conn: sqlite3.Connection, read: Callable[[], object]) -> list[tuple[str, str]]:
    """``(statement, plan)`` for each SELECT the callable executes.

    The statements are captured via the trace hook and re-planned with
    ``EXPLAIN QUERY PLAN``, so the audit covers the exact SQL the read path
    runs — a query change cannot silently drift away from the test.
    """
    statements: list[str] = []
    conn.set_trace_callback(statements.append)
    try:
        read()
    finally:
        conn.set_trace_callback(None)
    plans: list[tuple[str, str]] = []
    for stmt in statements:
        if not stmt.lstrip().upper().startswith("SELECT"):
            continue
        params = ("x",) * stmt.count("?")
        detail = " | ".join(
            str(record["detail"]) for record in conn.execute(f"EXPLAIN QUERY PLAN {stmt}", params)
        )
        plans.append((stmt, detail))
    return plans


def _assert_index_served(plans: list[tuple[str, str]], *, expect: str | None = None) -> None:
    assert plans, "expected the read path to execute at least one SELECT"
    for stmt, detail in plans:
        assert not _FULL_SCAN.search(detail), f"full table scan: {stmt} => {detail}"
        if expect is not None:
            assert expect in detail, f"expected {expect}: {stmt} => {detail}"


def _row(case_id: str, **kw: object) -> corpus.CorpusRow:
    base: dict[str, object] = {
        "case_id": case_id,
        "court": "ca9",
        "docket_number": "23-1234",
        "disposition": Disposition.granted,
        "topic": "civil rights",
    }
    base.update(kw)
    return corpus.CorpusRow.model_validate(base)


def _event(case_id: str, **kw: object) -> corpus.CorpusEvent:
    base: dict[str, object] = {
        "case_id": case_id,
        "event_id": "evt-appeal-disposition",
        "court": "ca9",
        "kind": EventKind.appeal,
        "title": "Doe v. Roe",
    }
    base.update(kw)
    return corpus.CorpusEvent.model_validate(base)


def _populated(db_path: Path) -> None:
    rows = [_row(f"ca9/{i}") for i in range(20)]
    events = [_event(f"ca9/{i}", resolved=i % 3 == 0) for i in range(20)]
    with corpus.connect(db_path) as conn:
        corpus.upsert_rows(conn, rows)
        corpus.upsert_events(conn, events)
        for i in range(20):
            corpus.upsert_snapshot(conn, f"ca9/{i}", date(2026, 6, 1), {"n": i})
            corpus.upsert_snapshot(conn, f"ca9/{i}", date(2026, 6, 2), {"n": i})


def test_get_row_is_index_served(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _populated(db)
    with corpus.connect(db) as conn:
        plans = _select_plans(conn, lambda: corpus.get_row(conn, "ca9/1"))
    _assert_index_served(plans)


def test_retrieve_priors_filters_are_index_served(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _populated(db)
    queries = {
        # A court query is served by the recency index, which carries the
        # court equality AND the ranking — one index, filter and order both.
        # The screened variant keeps the same plan: the index serves the
        # ordering so the stream never needs a sorter — load-bearing on the
        # ranged backend, whose VFS refuses a spilled temp B-tree outright.
        "idx_cases_priors_recency": corpus.PriorQuery(court="ca9"),
        "idx_cases_topic": corpus.PriorQuery(topic="civil rights", resolved_only=False),
        "idx_cases_disposition": corpus.PriorQuery(disposition=Disposition.granted),
        # The overlap path is pinned to the plain court index: the recency
        # index would return the same rows while walking the table in
        # recency order — scattered pages instead of sequential ones.
        "idx_cases_court": corpus.PriorQuery(court="ca9", judges=["smith"]),
    }
    # Both screened shapes drop the SQL LIMIT — an era filter, and the
    # cert-surface screen every SCOTUS retrieval now carries — so their
    # ORDER BY runs unbounded and has only the index to lean on.
    screened = (
        corpus.PriorQuery(court="ca9", era="2020s"),
        corpus.PriorQuery(court="scotus"),
    )
    with corpus.connect(db) as conn:
        for index_name, query in queries.items():
            plans = _select_plans(conn, partial(corpus.retrieve_priors, conn, query))
            _assert_index_served(plans, expect=index_name)
        for query in screened:
            plans = _select_plans(conn, partial(corpus.retrieve_priors, conn, query))
            _assert_index_served(plans, expect="idx_cases_priors_recency")
            for stmt, detail in plans:
                assert "TEMP B-TREE" not in detail.upper(), f"sorter spill: {stmt} => {detail}"


def test_the_citation_population_is_counted_off_the_partial_index(tmp_path: Path) -> None:
    """Reading the population has to be cheap, or the sentinel costs what it saves.

    Counting `citations != '[]'` off the table means visiting every row in the
    court scope to read one column — the transfer the sentinel is there to
    explain, spent explaining it. The partial index answers the count without
    touching the table, with and without a court scope.
    """
    db = tmp_path / "corpus.db"
    _populated(db)
    with corpus.connect(db) as conn:
        for court in ("ca9", None):
            plans = _select_plans(conn, partial(corpus.citation_rows, conn, court))
            # Not `expect=`: the read opens with a one-page probe of
            # `sqlite_master` for the index, which no index serves and none needs.
            _assert_index_served(plans)
            assert any(corpus.CITATIONS_PRESENT_INDEX in detail for _, detail in plans), plans


def test_a_citation_filter_scans_the_partial_index_not_the_scope(tmp_path: Path) -> None:
    """The overlap path's own read: bounded to the rows that can match.

    A row with no citations cannot overlap a non-empty want-set, so the scan
    belongs on the partial index rather than on the court slice — over ranged
    reads, a page against the table.
    """
    db = tmp_path / "corpus.db"
    _populated(db)
    query = corpus.PriorQuery(court="ca9", citations=["597 U.S. 1"])
    with corpus.connect(db) as conn:
        plans = _select_plans(conn, partial(corpus.retrieve_priors, conn, query))
    _assert_index_served(plans)
    assert any(corpus.CITATIONS_PRESENT_INDEX in detail for _, detail in plans), plans


def test_events_for_case_is_index_served(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _populated(db)
    with corpus.connect(db) as conn:
        plans = _select_plans(conn, lambda: corpus.events_for_case(conn, "ca9/1"))
    _assert_index_served(plans)


def _open_events_list(conn: sqlite3.Connection, court: str | None) -> list[corpus.CorpusEvent]:
    return list(corpus.iter_open_events(conn, court=court))


def test_open_events_census_uses_partial_index(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _populated(db)
    with corpus.connect(db) as conn:
        for court in (None, "ca9"):
            plans = _select_plans(conn, partial(_open_events_list, conn, court))
            _assert_index_served(plans, expect="idx_events_open")


def test_snapshot_bearing_open_cases_is_driven_by_the_snapshot_index(tmp_path: Path) -> None:
    """The integration resolver's candidate window has to stay bounded by the
    snapshot set, not the court.

    Snapshots cover a tiny fraction of the corpus, so driving the join from
    them turns the window into a co-routine over ``idx_snapshots_case`` feeding
    point seeks into ``idx_cases_priors_recency`` — candidates in the thousands.
    Left to itself the planner drives from ``cases`` instead and walks every
    unresolved row in the court to find the few that are snapshotted, which over
    ranged reads is the blob rather than a page or two; ``CROSS JOIN`` is what
    states the order. The sorter is over the survivors of that narrow set, so it
    is bounded too — but it exists, which is why only a full scan is forbidden
    here.
    """
    db = tmp_path / "corpus.db"
    _populated(db)
    with corpus.connect(db) as conn:
        plans = _select_plans(
            conn, partial(corpus.snapshot_bearing_open_cases, conn, court="ca9", limit=5)
        )
    _assert_index_served(plans, expect="idx_snapshots_case")
    for stmt, detail in plans:
        assert "SCAN cases" not in detail, f"the window must not drive from cases: {stmt}"
        assert "idx_cases_priors_recency" in detail, f"case lookup not index-served: {stmt}"


def test_still_predictable_open_cases_sorts_the_courts_slice(tmp_path: Path) -> None:
    """The split-estate fallback window's real cost, pinned so its prose stays true.

    No index carries ``last_live_polled``, so this ordering needs a sorter and
    ``LIMIT`` caps the rows *returned*, not the rows *visited*: the walk is the
    court's whole still-predictable slice however small the limit is. That is
    what makes the limit a bound on the caller's per-candidate content-store
    round trips rather than on the index read — the claim
    :data:`fedcourtsai.integration_check.DEFAULT_SPLIT_PROBE_LIMIT` and
    :func:`fedcourtsai.corpus.still_predictable_open_cases` both make. The court
    equality must still be index-served (a full ``SCAN cases`` would put every
    court in the sorter), and if a later index ever serves the order outright,
    the temp-B-tree assertion here fails and the prose gets corrected with it.
    """
    db = tmp_path / "corpus.db"
    _populated(db)
    with corpus.connect(db) as conn:
        plans = _select_plans(
            conn, partial(corpus.still_predictable_open_cases, conn, court="ca9", limit=5)
        )
    assert plans, "the window must issue a SELECT"
    for stmt, detail in plans:
        assert "SCAN cases" not in detail, f"the court filter must be index-served: {stmt}"
    assert any("TEMP B-TREE FOR ORDER BY" in detail for _, detail in plans), (
        "the ordering is expected to need a sorter; if an index now serves it, "
        "`limit` bounds the walk and the docstrings saying otherwise must change"
    )


def test_latest_snapshot_is_index_served(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _populated(db)
    with corpus.connect(db) as conn:
        assert corpus.latest_snapshot(conn, "ca9/1") is not None
        plans = _select_plans(conn, lambda: corpus.latest_snapshot(conn, "ca9/1"))
    _assert_index_served(plans)


def test_a_merits_judgment_filter_scans_the_partial_index_not_the_scope(tmp_path: Path) -> None:
    """The judged rows are a few hundred in a scope of hundreds of thousands.

    So the filter, and the count its miss note reads, belong on the partial
    index holding exactly those rows: over ranged reads, a page against the
    table.
    """
    db = tmp_path / "corpus.db"
    _populated(db)
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _row(
                    "scotus/1",
                    court="scotus",
                    merits_judgment="reversed",
                    merits_decided=date(2025, 6, 20),
                )
            ],
        )
        for query in (
            corpus.PriorQuery(court="scotus", merits_judgment="any"),
            corpus.PriorQuery(merits_judgment="reversed", case_name="Roe"),
        ):
            plans = _select_plans(conn, partial(corpus.retrieve_priors, conn, query))
            _assert_index_served(plans)
            assert any(corpus.MERITS_JUDGED_INDEX in detail for _, detail in plans), plans
        for court in ("scotus", None):
            plans = _select_plans(conn, partial(corpus.merits_judged_rows, conn, court))
            _assert_index_served(plans)
            assert any(corpus.MERITS_JUDGED_INDEX in detail for _, detail in plans), plans
