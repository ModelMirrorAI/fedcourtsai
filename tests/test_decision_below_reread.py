"""Tests for the decision-below re-read pass (`reread-decision-below`).

What the pass owes: it clears the fill stamp of a named case the fill still
walks and of no other, so the fill's rotation takes that case as never
attempted; the dry run writes nothing; the bound refuses whole; a re-run after
an apply is a no-op.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from fedcourtsai import corpus
from fedcourtsai.cli import app
from fedcourtsai.pipeline import decision_below
from fedcourtsai.pipeline.decision_below_reread import reread_decision_below

_STAMP = date(2026, 11, 10)
_TODAY = date(2026, 11, 20)


def _row(case_id: str, number: str, **extra: Any) -> corpus.CorpusRow:
    return corpus.CorpusRow(case_id=case_id, court="scotus", docket_number=number, **extra)


def _seed(db: Path) -> None:
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _row("scotus/1", "25-10", originating_court="ca11"),
                _row("scotus/2", "25-20", originating_court="ca3"),
                _row("scotus/3", "25-30", originating_court="ca3"),
                _row("scotus/4", "25-40", originating_court="ca2", date_cert_denied=_STAMP),
                _row("scotus/5", "25-50", originating_court_name="Supreme Court of Ohio"),
                _row("scotus/6", "25-60", originating_court="ca2", merits_decided=_STAMP),
            ],
        )
        for case_id in ("scotus/1", "scotus/2", "scotus/4", "scotus/5", "scotus/6"):
            corpus.stamp_decision_below_attempt(conn, case_id, _STAMP)


def _stamps(db: Path) -> dict[str, date | None]:
    with corpus.connect(db) as conn:
        return {
            row.case_id: row.decision_below_attempted_at
            for row in corpus.iter_rows(conn, court="scotus")
        }


def test_the_pass_clears_only_a_named_case_the_fill_still_walks(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed(db)
    named = [f"scotus/{n}" for n in (1, 3, 4, 5, 6, 99)]
    with corpus.connect(db) as conn:
        dry = reread_decision_below(conn, named, apply=False)
    assert {case.case_id: case.state for case in dry.cases} == {
        "scotus/1": "clear",
        "scotus/3": "unstamped",
        "scotus/4": "not_walked",
        "scotus/5": "not_walked",
        "scotus/6": "not_walked",
        "scotus/99": "missing",
    }
    assert (dry.total_changes, dry.applied, dry.refused) == (1, False, False)
    assert _stamps(db)["scotus/1"] == _STAMP
    with corpus.connect(db) as conn:
        applied = reread_decision_below(conn, named, apply=True, max_changes=1)
    assert (applied.total_changes, applied.applied) == (1, True)
    stamps = _stamps(db)
    assert stamps["scotus/1"] is None
    # A case not named keeps its stamp, and so does one the fill no longer walks.
    assert stamps["scotus/2"] == stamps["scotus/4"] == stamps["scotus/6"] == _STAMP
    with corpus.connect(db) as conn:
        assert reread_decision_below(conn, named, apply=False).total_changes == 0


def test_a_cleared_case_leads_the_fills_rotation(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed(db)
    with corpus.connect(db) as conn:
        before = decision_below.fill_candidates(conn, today=_TODAY, max_cases=6)
        assert [row.case_id for row in before] == ["scotus/3"]
        reread_decision_below(conn, ["scotus/2"], apply=True, max_changes=1)
        after = decision_below.fill_candidates(conn, today=_TODAY, max_cases=6)
    assert {row.case_id for row in after} == {"scotus/2", "scotus/3"}


def test_an_apply_above_its_bound_writes_nothing(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed(db)
    with corpus.connect(db) as conn:
        refused = reread_decision_below(conn, ["scotus/1", "scotus/2"], apply=True, max_changes=1)
    assert (refused.refused, refused.applied, refused.total_changes) == (True, False, 2)
    assert _stamps(db)["scotus/1"] == _stamps(db)["scotus/2"] == _STAMP


def test_the_command_dry_runs_applies_and_refuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corpus_root = tmp_path / "corpus"
    corpus_root.mkdir()
    db = corpus.corpus_db_path(corpus_root)
    _seed(db)
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
    monkeypatch.setenv("FEDCOURTS_CORPUS_BACKEND", "local")
    cases = ["--case", "scotus/1", "--case", "scotus/2"]
    runner = CliRunner()
    assert runner.invoke(app, ["reread-decision-below"]).exit_code == 2
    assert runner.invoke(app, ["reread-decision-below", "--case", "25-183"]).exit_code == 2
    assert runner.invoke(app, ["reread-decision-below", *cases, "--apply"]).exit_code == 2
    dry = runner.invoke(app, ["reread-decision-below", *cases])
    assert dry.exit_code == 0, dry.output
    assert "would clear 2 stamp(s)" in dry.stdout
    assert json.loads(dry.stdout.splitlines()[-1])["total_changes"] == 2
    assert _stamps(db)["scotus/1"] == _STAMP
    refused = runner.invoke(app, ["reread-decision-below", *cases, "--apply", "--max-changes", "1"])
    assert refused.exit_code == 1
    assert "refusing to clear 2 stamp(s)" in refused.stderr
    assert _stamps(db)["scotus/1"] == _STAMP
    applied = runner.invoke(app, ["reread-decision-below", *cases, "--apply", "--max-changes", "2"])
    assert applied.exit_code == 0, applied.output
    assert _stamps(db)["scotus/1"] is None and _stamps(db)["scotus/2"] is None
