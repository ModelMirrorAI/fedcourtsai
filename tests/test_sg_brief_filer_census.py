"""The filer-name census reads the shipped readers and reports flags, never text."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

_CHECK = Path(__file__).resolve().parents[1] / "scripts" / "checks" / "sg_brief_filer_census.py"

_INVITATION = {
    "Date": "Jun 22 2026",
    "Text": "The Solicitor General is invited to file a brief in this case expressing the "
    + "views of the United States.",
    "Links": [],
}
_GRANT = {"Date": "Jun 22 2026", "Text": "Petition GRANTED.", "Links": []}


def _module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("_census_check_sg_brief_filer", _CHECK)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


def _brief(day: str, words: str, *, linked: bool = True) -> dict[str, Any]:
    links = [{"Description": "Main Document", "DocumentUrl": "https://www.supremecourt.gov/sg.pdf"}]
    return {"Date": day, "Text": words, "Links": links if linked else []}


def _payload(*entries: dict[str, Any]) -> dict[str, Any]:
    petition = {
        "Date": "Feb 02 2026",
        "Text": "Petition for a writ of certiorari filed. (Response due March 4, 2026)",
        "Links": [
            {"Description": "Petition", "DocumentUrl": "https://www.supremecourt.gov/pet.pdf"}
        ],
    }
    return {"ProceedingsandOrder": [petition, *entries]}


def test_an_invited_brief_under_the_full_name_is_counted_as_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    census = _module(monkeypatch)
    words = "Brief amicus curiae of United States of America filed."
    reading = census.read_docket(_payload(_INVITATION, _brief("Nov 24 2026", words)))
    assert reading.invited and reading.invited_full_name and reading.invited_stored
    assert not reading.merits and not reading.unread_full_name
    linkless = census.read_docket(_payload(_INVITATION, _brief("Nov 24 2026", words, linked=False)))
    assert linkless.invited_full_name and not linkless.invited_stored


def test_the_short_name_and_another_filer_are_not_counted_under_the_full_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    census = _module(monkeypatch)
    short = census.read_docket(
        _payload(_INVITATION, _brief("Nov 24 2026", "Brief amicus curiae of United States filed."))
    )
    assert short.invited and not short.invited_full_name and not short.unread_full_name
    other = census.read_docket(
        _payload(
            _INVITATION,
            _brief(
                "Nov 24 2026",
                "Brief amicus curiae of United States of America Chamber of Commerce filed.",
            ),
        )
    )
    assert not other.invited and other.unread_full_name


def test_a_merits_amicus_brief_under_the_full_name_is_counted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    census = _module(monkeypatch)
    words = "Brief amicus curiae of United States of America filed. (Distributed)"
    reading = census.read_docket(_payload(_GRANT, _brief("Sep 01 2026", words)))
    assert reading.merits and reading.merits_full_name and not reading.invited
    unlinked = census.read_docket(_payload(_GRANT, _brief("Sep 01 2026", words, linked=False)))
    assert not unlinked.merits and unlinked.unread_full_name
