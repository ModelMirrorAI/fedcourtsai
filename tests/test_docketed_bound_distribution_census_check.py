"""The dist-v2 → dist-v3 listing: it names the moved rows and reports no entry text.

`scripts/checks/docketed_bound_distribution_census.py` posts its summary to a
public PR comment, so beside the figures these tests hold it to counts,
identifiers and labels: a docket entry's text never reaches the summary.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

_SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "checks"
    / "docketed_bound_distribution_census.py"
)
_MOTION = "Motion of petitioner for leave to file a petition under seal filed."


def _module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("_census_check_docketed_bound", _SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


def _payload() -> dict[str, object]:
    return {
        "DocketedDate": "October 15, 2026",
        "ProceedingsandOrder": [
            {"Date": "Aug 28 2026", "Text": _MOTION},
            {"Date": "Sep 16 2026", "Text": "DISTRIBUTED for Conference of 10/9/2026."},
            {"Date": "Oct 13 2026", "Text": "Motion Granted."},
            {"Date": "Nov 24 2026", "Text": "DISTRIBUTED for Conference of 12/11/2026."},
        ],
    }


def test_the_shape_reads_the_motion_and_the_distribution_left_out(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module(monkeypatch)
    assert module.shape(_payload()) == (True, 1)
    undated = _payload()
    del undated["DocketedDate"]
    assert module.shape(undated) == (False, 0)


def test_the_summary_carries_identifiers_and_counts_and_no_entry_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _module(monkeypatch)
    census = module.Census(
        rows=3,
        unobservable=1,
        moved=[
            module.Moved(
                status="pending",
                docket_number="26-502",
                case_id="scotus/9026000502",
                in_frame=True,
                counts=(2, 1),
                bands=("elevated", "baseline"),
                leave_motion=True,
                left_out=1,
            )
        ],
    )
    rendered = module.render(census, version="sal-v9")
    assert "count moves: 1, of which pending: 1, in the census frame: 1" in rendered
    assert "| pending | 26-502 | scotus/9026000502 | 2 → 1 | elevated → baseline | yes | 1 |" in (
        rendered
    )
    assert "FAILED" not in rendered
    assert _MOTION not in rendered and "Motion Granted" not in rendered


def test_a_rising_count_or_an_unreached_store_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _module(monkeypatch)
    assert module.failures(module.Census(rows=2, unobservable=1)) == []
    assert module.failures(module.Census(rows=2, unobservable=2))
    assert module.failures(module.Census(rows=2, increased=1))
    assert "FAILED:" in module.render(module.Census(rows=2, increased=1), version="sal-v9")
