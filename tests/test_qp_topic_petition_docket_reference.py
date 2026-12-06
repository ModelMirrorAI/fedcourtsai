"""The docket-only petition reference block's schema, and the committed block."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from fedcourtsai import corpus
from fedcourtsai.cli import app
from fedcourtsai.pipeline.petition_docket_topics import (
    PETITION_DOCKET_EXTRACT_RULE,
    PETITION_DOCKET_TOPIC_VERSION,
)
from fedcourtsai.pipeline.qp_topics import petition_docket_reference_path
from fedcourtsai.schemas import QpTopicPetitionDocketReference
from fedcourtsai.serialize import read_model, write_json


def _entry(case_id: str, docket: str, label: str = "immigration") -> dict[str, str]:
    return {"case_id": case_id, "docket_number": docket, "label": label}


def test_a_well_formed_block_validates_where_the_reader_looks(tmp_path: Path) -> None:
    block = QpTopicPetitionDocketReference(
        cases=2,
        entries=[_entry("scotus/1", "25-52"), _entry("scotus/2", "25-5053", "unclassifiable")],
    )
    path = petition_docket_reference_path(tmp_path / "data")
    write_json(path, block)
    result = CliRunner().invoke(app, ["validate", str(path.parent)])
    assert result.exit_code == 0, result.output
    # The schema's literals track the extract's constants, so bumping the rule
    # cannot leave the reference schema behind.
    assert block.vocabulary == PETITION_DOCKET_TOPIC_VERSION
    assert block.extract_rule == PETITION_DOCKET_EXTRACT_RULE
    assert {entry.input_kind for entry in block.entries} == {"docket-only"}


@pytest.mark.parametrize(
    ("entries", "cases", "message"),
    [
        ([_entry("scotus/2", "25-53"), _entry("scotus/1", "25-52")], 2, "sorted"),
        ([_entry("scotus/1", "25-52")], 2, "cases must equal"),
        ([_entry("scotus/1", "25-52", "stay-of-execution")], 1, "label"),
        ([{**_entry("scotus/1", "25-52"), "input_kind": "application-text"}], 1, "input_kind"),
    ],
)
def test_a_malformed_block_is_refused(
    entries: list[dict[str, str]], cases: int, message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        QpTopicPetitionDocketReference(cases=cases, entries=entries)


_DATA = Path(__file__).resolve().parents[1] / "data"
_COMMITTED = petition_docket_reference_path(_DATA)


@pytest.mark.reads_data
def test_the_committed_block_is_valid_canonical_and_keyed_once() -> None:
    block = read_model(_COMMITTED, QpTopicPetitionDocketReference)
    dockets = [entry.docket_number for entry in block.entries]
    assert len(set(dockets)) == len(dockets)
    payload = json.loads(_COMMITTED.read_text())
    assert _COMMITTED.read_text() == json.dumps(payload, indent=2, sort_keys=True) + "\n"


@pytest.mark.reads_data
def test_every_member_is_a_petition_the_ledger_already_names() -> None:
    """The block names no case the committed ledger does not."""
    block = read_model(_COMMITTED, QpTopicPetitionDocketReference)
    for entry in block.entries:
        court, docket = entry.case_id.split("/")
        assert (_DATA / "cases" / court / docket).is_dir(), entry.case_id
        assert corpus.scotus_term_year(entry.docket_number) is not None, entry.docket_number
