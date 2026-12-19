"""The merits reference lines' fit and forecast (``fedcourtsai.merits_cuts``)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai import analytics, corpus
from fedcourtsai.cli import app
from fedcourtsai.merits_cuts import (
    MERITS_CUTS_MIN_PARSED,
    MERITS_CUTS_RULE,
    build_fit,
    court_below_class,
    fit_rows,
    forecast,
    pool,
    pools,
    united_states_side,
)
from fedcourtsai.schemas import Disposition, Judgment, MeritsCutCell, MeritsCutsFit
from fedcourtsai.serialize import write_json


def _row(
    serial: int,
    *,
    granted: date | None = date(2023, 1, 13),
    decided: date | None = date(2023, 6, 20),
    judgment: Judgment | None = Judgment.reversed,
    court: str | None = "ca9",
    court_name: str | None = None,
    case_name: str = "Doe v. Roe",
    disposition: Disposition = Disposition.granted,
) -> corpus.CorpusRow:
    return corpus.CorpusRow(
        case_id=f"scotus/{serial}",
        court="scotus",
        docket_number=f"22-{serial}",
        case_name=case_name,
        disposition=disposition,
        date_cert_granted=granted,
        merits_decided=decided,
        merits_judgment=judgment.value if judgment is not None else None,
        originating_court=court,
        originating_court_name=court_name,
    )


@pytest.mark.parametrize(
    ("court", "name", "expected"),
    [
        ("ca9", None, "ca9"),
        ("cadc", "anything", "cadc"),
        (None, "United States Court of Appeals for the Ninth Circuit", "ca9"),
        (None, "United States District Court for the District of Maryland", "district"),
        (None, "United States Court of Appeals for the Armed Forces", "other-federal"),
        (None, "Supreme Court of Montana", "state"),
        (None, "Court of Criminal Appeals of Oklahoma", "state"),
        (None, None, "unknown"),
        ("cal", None, "unknown"),
    ],
)
def test_the_court_below_is_classed_by_id_then_by_name(
    court: str | None, name: str | None, expected: str
) -> None:
    assert court_below_class(_row(1, court=court, court_name=name)) == expected


@pytest.mark.parametrize(
    ("caption", "expected"),
    [
        ("United States v. Roe", "petitioner"),
        ("Doe v. United States", "respondent"),
        ("Doe v. Roe", "none"),
    ],
)
def test_the_united_states_side_is_read_off_the_caption(caption: str, expected: str) -> None:
    assert united_states_side(_row(1, case_name=caption)) == expected


def test_the_fit_counts_parsed_judgments_by_grant_term_and_decision_term() -> None:
    rows = [
        _row(1),  # granted OT2022, decided OT2022, reversed
        _row(2, judgment=Judgment.affirmed),
        _row(3, decided=date(2023, 12, 5), case_name="United States v. Roe"),  # decided OT2023
        _row(4, decided=None, judgment=None, court=None, court_name="Supreme Court of Ohio"),
    ]
    cells, cases = fit_rows(rows)
    by_key = {(c.term, c.decided_term, c.cut, c.key): (c.parsed, c.disturbed) for c in cells}
    assert by_key == {
        (2022, 2023, "court_below", "ca9"): (1, 1),
        (2022, 2023, "united_states", "petitioner"): (1, 1),
        (2022, 2022, "court_below", "ca9"): (2, 1),
        (2022, 2022, "united_states", "none"): (2, 1),
    }
    # A pending docket is classed and listed, and is in no count.
    assert [(c.case_id, c.court_below, c.united_states) for c in cases][-1] == (
        "scotus/4",
        "state",
        "none",
    )
    assert len(cases) == 4


def test_the_population_is_the_statpack_merits_sections() -> None:
    rows = [
        _row(1, disposition=Disposition.gvr),  # decides in the cert order
        _row(2, decided=date(2023, 1, 13)),  # a judgment dated on its own grant
        _row(3, granted=None),
        _row(4, decided=None),  # an undated parse is listed and not counted
    ]
    cells, cases = fit_rows(rows)
    assert cells == []
    assert [case.case_id for case in cases] == ["scotus/4"]


def _fit(*cells: tuple[int, int, str, int, int], minimum: int = 30) -> MeritsCutsFit:
    return MeritsCutsFit(
        rule=MERITS_CUTS_RULE,
        court_below_rule="court-below-v1",
        party_rule="party-v1",
        min_parsed=minimum,
        cells=[
            MeritsCutCell(
                term=term,
                decided_term=decided,
                cut="court_below",
                key=key,
                parsed=parsed,
                disturbed=disturbed,
            )
            for term, decided, key, parsed, disturbed in cells
        ],
    )


def test_a_pool_reads_only_earlier_grant_terms_decided_before_the_forecast_term() -> None:
    fit = _fit(
        (2021, 2021, "ca9", 40, 30),
        (2022, 2022, "ca9", 10, 10),  # decided in the forecast's own Term
        (2022, 2021, "ca5", 40, 20),
        (2023, 2023, "ca9", 99, 0),  # the case's own grant Term
        (2010, 2010, "ca9", 99, 0),  # outside the window
    )
    pooled = pool(
        fit, cut="court_below", key="ca9", grant_term=2023, forecast_term=2022, lookback_terms=5
    )
    assert (pooled.parsed, pooled.disturbed, pooled.terms) == (40, 30, [2021])
    assert (pooled.unsplit_parsed, pooled.unsplit_disturbed) == (80, 50)
    assert pooled.meets_minimum
    later = pool(
        fit, cut="court_below", key="ca9", grant_term=2023, forecast_term=2023, lookback_terms=5
    )
    assert (later.parsed, later.disturbed) == (50, 40)
    # At a later moment the decision-Term condition admits the case's own
    # grant Term, and the grant-Term condition alone keeps it out.
    argued = pool(
        fit, cut="court_below", key="ca9", grant_term=2023, forecast_term=2024, lookback_terms=5
    )
    assert (argued.parsed, argued.disturbed) == (50, 40)
    # The window's oldest Term is inside it.
    edge = pool(
        fit, cut="court_below", key="ca9", grant_term=2023, forecast_term=2024, lookback_terms=13
    )
    assert edge.parsed == 149


def test_the_fits_counts_are_the_statpack_merits_sections() -> None:
    """Each cut partitions the judgments the statpack counts as parsed, per grant Term."""
    rows = [
        _row(1),
        _row(2, judgment=Judgment.affirmed, case_name="Doe v. United States"),
        _row(3, granted=date(2021, 11, 5), decided=date(2022, 6, 1), court="ca5"),
        _row(4, decided=None, judgment=None),
        _row(5, decided=date(2023, 1, 13)),
        _row(6, disposition=Disposition.gvr),
    ]
    merits: dict[int, analytics._MeritsAcc] = {}
    for row in rows:
        analytics._accumulate_scotus_terms(row, False, {}, {}, merits, frozenset())
    cells, cases = fit_rows(rows)
    for cut in ("court_below", "united_states"):
        for term, acc in merits.items():
            own = [cell for cell in cells if cell.cut == cut and cell.term == term]
            assert (sum(c.parsed for c in own), sum(c.disturbed for c in own)) == (
                acc.parsed,
                acc.disturbed,
            )
    assert len(cases) == sum(acc.granted for acc in merits.values())


def test_a_thin_class_is_forecast_the_unsplit_rate() -> None:
    fit = _fit((2021, 2021, "ca9", 40, 30), (2021, 2021, "ca1", 10, 10))
    args = {"cut": "court_below", "grant_term": 2022, "forecast_term": 2022, "lookback_terms": 0}
    thick = forecast(fit, key="ca9", **args)  # type: ignore[arg-type]
    thin = forecast(fit, key="ca1", **args)  # type: ignore[arg-type]
    unseen = forecast(fit, key="state", **args)  # type: ignore[arg-type]
    assert thick is not None and (thick.rate, thick.basis) == (0.75, "class")
    assert thin is not None and (thin.rate, thin.basis, thin.parsed) == (
        0.8,
        "unsplit-fallback",
        10,
    )
    assert unseen is not None and (unseen.rate, unseen.parsed) == (0.8, 0)


def test_no_forecast_is_made_from_an_unsplit_pool_below_the_minimum() -> None:
    fit = _fit((2021, 2021, "ca9", MERITS_CUTS_MIN_PARSED - 1, 10))
    assert (
        forecast(
            fit, cut="court_below", key="ca9", grant_term=2022, forecast_term=2022, lookback_terms=0
        )
        is None
    )


def test_the_readout_pools_every_class_the_fit_holds() -> None:
    fit = build_fit([_row(1), _row(2, case_name="United States v. Roe")])
    rows = pools(fit, grant_term=2023, forecast_term=2023, lookback_terms=0)
    assert [(row.cut, row.key, row.parsed) for row in rows] == [
        ("court_below", "ca9", 2),
        ("united_states", "none", 1),
        ("united_states", "petitioner", 1),
    ]
    assert fit.rule == MERITS_CUTS_RULE and fit.min_parsed == MERITS_CUTS_MIN_PARSED


def test_the_command_prints_the_committed_fits_pools(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_METRICS_ROOT", str(tmp_path))
    runner = CliRunner()
    absent = runner.invoke(app, ["merits-cuts", "--grant-term", "2023"])
    assert absent.exit_code == 1
    write_json(tmp_path / "merits-cuts.json", _fit((2021, 2021, "ca9", 40, 30)))
    result = runner.invoke(app, ["merits-cuts", "--grant-term", "2023", "--forecast-term", "2024"])
    assert result.exit_code == 0, result.output
    printed = json.loads(result.stdout)
    assert (printed["rule"], printed["grant_term"], printed["forecast_term"]) == (
        MERITS_CUTS_RULE,
        2023,
        2024,
    )
    [row] = printed["pools"]
    assert (row["key"], row["parsed"], row["rate"], row["meets_minimum"]) == ("ca9", 40, 0.75, True)
