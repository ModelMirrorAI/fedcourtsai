import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner, Result

from fedcourtsai import amicus_line, casestore, corpus, provision
from fedcourtsai.cli import app
from fedcourtsai.collect import ForwardRefusal
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import arrival_cut, cell_context, cert_signals, ingest, opinion_record
from fedcourtsai.pipeline.base_rates import statpack_digest
from fedcourtsai.pipeline.cascade import CascadeError, run_cascade
from fedcourtsai.pipeline.lineup import WritingKind
from fedcourtsai.pipeline.salience import SALIENCE_VERSION
from fedcourtsai.provision import stage_writings
from fedcourtsai.schemas import (
    AmicusLineCell,
    AmicusLineFit,
    BaseRateBucket,
    EventKind,
    Moment,
    Stage,
    StatPack,
    StatPackTerm,
    StatPackTermSegment,
)
from fedcourtsai.serialize import write_json
from tests.conftest import FixtureCorpus
from tests.fixture_metrics import FIXTURE_BAND_RATE, fixture_metrics_root

runner = CliRunner()

# A snapshot whose latest entry states the disposition — the payload a forward
# cell must never be provisioned from (it would hand the predictor the outcome).
_DECIDED_PAYLOAD: dict[str, Any] = {
    "id": 305,
    "docket_number": "24-12",
    "docket_entries": [
        {"id": 1, "description": "Petition for writ of certiorari filed."},
        {
            "id": 2,
            "description": (
                "Judgment VACATED and case REMANDED for further consideration "
                "in light of Louisiana v. Callais."
            ),
        },
    ],
}


def _seed_decided_snapshot(fixture_corpus: FixtureCorpus) -> None:
    """Overlay a newer, decided-looking snapshot onto the open fixture case scotus/305."""
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 13), _DECIDED_PAYLOAD)


def test_provision_snapshot_writes_latest_from_corpus(fixture_corpus: FixtureCorpus) -> None:
    result = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])

    assert result.exit_code == 0, result.output
    # scotus/305's latest fixture snapshot is dated 2025-03-03.
    dest = CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2025-03-03")
    payload = json.loads(dest.read_text())
    assert payload["docket_number"] == "24-12"
    assert payload["docket_entries"]  # the materialized snapshot carries docket entries


def test_provision_snapshot_honors_explicit_out(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    out = tmp_path / "scratch" / "snap.json"

    result = runner.invoke(
        app, ["provision-snapshot", "--court", "ca9", "--docket", "101", "--out", str(out)]
    )

    assert result.exit_code == 0, result.output
    assert json.loads(out.read_text())["docket_number"] == "22-15001"


def test_provision_snapshot_missing_corpus_snapshot_exits_nonzero(
    fixture_corpus: FixtureCorpus,
) -> None:
    # 999 is not in the fixture, so the corpus holds no snapshot for it.
    result = runner.invoke(app, ["provision-snapshot", "--court", "ca9", "--docket", "999"])

    assert result.exit_code == 1
    assert "No snapshot" in result.output


def test_provision_snapshot_refuses_a_forward_cell_on_a_terminal_snapshot(
    fixture_corpus: FixtureCorpus,
) -> None:
    # Leakage guard: under --refuse-terminal the latest snapshot's last entry
    # reads terminal (a GVR), so a forward cell must not be materialized — and
    # the refusal must write nothing (no snapshot, no context.json), which is
    # what the workflow's gate reads as a refused cell.
    _seed_decided_snapshot(fixture_corpus)

    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "scotus", "--docket", "305", "--refuse-terminal"],
    )

    assert result.exit_code == 3
    assert "refusing to provision forward cell" in result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.snapshot("2026-07-13").exists()
    assert not paths.cell_context.exists()


def test_provision_snapshot_refuses_a_disposition_masked_by_trailing_cleanup(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The leak shape (scotus/25-243): the cert-before-judgment GRANT is not the
    # last entry — post-disposition cleanup ("Judgment Issued", a stay
    # application denied as moot) trails it — so the latest-entry rule misses it.
    # The whole-snapshot disposition scan must still refuse the forward cell.
    masked = {
        "id": 305,
        "docket_number": "25-243",
        "docket_entries": [
            {"id": 1, "description": "Petition for writ of certiorari before judgment GRANTED."},
            {"id": 2, "description": "Judgment Issued."},
            {"id": 3, "description": "Application (25A1229) denied as moot by Justice Thomas."},
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 17), masked)

    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "scotus", "--docket", "305", "--refuse-terminal"],
    )

    assert result.exit_code == 3
    assert "refusing to provision forward cell" in result.output
    assert not CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-17").exists()


# A granted-but-undecided merits docket: the grant order is the entry that
# opened the merits proceeding, and the case is argued but not yet decided.
_GRANTED_PENDING_PAYLOAD: dict[str, Any] = {
    "id": 305,
    "docket_number": "24-12",
    "docket_entries": [
        {"id": 1, "description": "Petition for writ of certiorari filed."},
        {"id": 2, "description": "Petition GRANTED."},
        {"id": 3, "description": "Argued. For petitioner: counsel of record."},
    ],
}


def test_provision_snapshot_provisions_a_merits_cell_on_its_own_grant_order(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The cert grant that opened the merits event is not that event's outcome.

    The guard is keyed on the event: on the merits event the disclosed outcome
    is the judgment, so a grant order — which every merits cell's docket
    necessarily carries, since it is what minted the cell — must provision
    rather than refuse. Without the key the merits fan-out would be a fan-out
    of refused cells.
    """
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 20), _GRANTED_PENDING_PAYLOAD)

    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-order-judgment",
            "--refuse-terminal",
        ],
    )

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert paths.snapshot("2026-07-20").exists()
    assert paths.cell_context.exists()


def test_provision_snapshot_refuses_a_merits_cell_on_a_decided_judgment(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The merits event's own leak: the judgment is legible in the snapshot, so
    # the cell was minted against a docket that is already decided.
    decided = {
        **_GRANTED_PENDING_PAYLOAD,
        "docket_entries": [
            *_GRANTED_PENDING_PAYLOAD["docket_entries"],
            {"id": 4, "description": "Judgment REVERSED and case REMANDED."},
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 21), decided)

    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-order-judgment",
            "--refuse-terminal",
        ],
    )

    assert result.exit_code == 3
    assert "merits judgment" in result.output
    assert not CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-21").exists()


def test_provision_snapshot_refuses_a_merits_cell_on_a_terminal_entry_the_parser_misses(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The merits guard keeps the cert scan's recall rather than narrowing to the
    # deterministic judgment parser: the parser is conservative by design (a
    # miss costs one unparsed row in a descriptive count) while a miss here
    # hands a forward cell its answer. "Opinion Issued" parses as no judgment
    # and is unmistakably a decided merits docket.
    decided = {
        **_GRANTED_PENDING_PAYLOAD,
        "docket_entries": [
            *_GRANTED_PENDING_PAYLOAD["docket_entries"],
            {"id": 4, "description": "Opinion Issued."},
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 23), decided)

    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-order-judgment",
            "--refuse-terminal",
        ],
    )

    assert result.exit_code == 3
    assert "reads as terminal" in result.output
    assert not CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-23").exists()


def test_provision_snapshot_provisions_a_merits_cell_opened_before_judgment(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The one terminal shape dropped from the merits scan: a cert-before-judgment
    # GRANT opens a merits proceeding exactly as an ordinary grant does, so it is
    # the cell's own opening rather than its outcome.
    cbj = {
        "id": 305,
        "docket_number": "25-243",
        "docket_entries": [
            {"id": 1, "description": "Petition for writ of certiorari before judgment GRANTED."},
            {"id": 2, "description": "Argued. For petitioner: counsel of record."},
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 24), cbj)

    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-order-judgment",
            "--refuse-terminal",
        ],
    )

    assert result.exit_code == 0, result.output
    assert CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-24").exists()


def test_provision_snapshot_still_refuses_a_cert_cell_on_the_same_grant_order(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The other side of the key: the same payload, addressed as the cert
    # petition's cell, discloses that petition's outcome and must be refused.
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 22), _GRANTED_PENDING_PAYLOAD)

    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--refuse-terminal",
        ],
    )

    assert result.exit_code == 3
    assert "disposition order" in result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.snapshot("2026-07-22").exists()
    assert not paths.cell_context.exists()


def test_provision_snapshot_default_still_provisions_a_terminal_snapshot(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The guard is opt-in: run-evaluate invokes provision-snapshot with no
    # flag (and no --mode), and its cells target exactly decided dockets — a
    # terminal latest entry must still provision under the defaults.
    _seed_decided_snapshot(fixture_corpus)

    result = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    payload = json.loads(paths.snapshot("2026-07-13").read_text())
    assert payload["docket_number"] == "24-12"
    assert paths.cell_context.exists()


def test_provision_snapshot_replay_mode_is_exempt_from_the_terminal_guard(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # A replay cell is *meant* to see a decided docket (its own provisioner
    # truncates point-in-time), so even with the flag the guard keys on
    # forward mode.
    _seed_decided_snapshot(fixture_corpus)
    out = tmp_path / "replay" / "snap.json"

    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--mode",
            "replay",
            "--refuse-terminal",
            "--out",
            str(out),
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(out.read_text())["docket_number"] == "24-12"


# The raw live-channel snapshot shape: the disposition order sits mid-docket
# with an administrative notation after it, so the latest-entry routing rule
# alone cannot see it — the guard's whole-snapshot disposition scan must.
_LIVE_DECIDED_PAYLOAD = {
    "CaseNumber": "24-12 ",
    "ProceedingsandOrder": [
        {"Date": "Jun 01 2025", "Text": "Petition for a writ of certiorari filed."},
        {
            "Date": "May 11 2026",
            "Text": (
                "Judgment VACATED and case REMANDED for further consideration "
                "in light of Louisiana v. Callais."
            ),
        },
        {"Date": "May 11 2026", "Text": "Judgment Issued."},
        {"Date": "May 11 2026", "Text": "Application (25A1231) denied as moot."},
    ],
}


def test_provision_snapshot_refuses_a_live_shape_snapshot_with_a_buried_disposition(
    fixture_corpus: FixtureCorpus,
) -> None:
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 13), _LIVE_DECIDED_PAYLOAD)

    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "scotus", "--docket", "305", "--refuse-terminal"],
    )

    assert result.exit_code == 3
    assert "refusing to provision forward cell" in result.output
    assert not CasePaths(fixture_corpus.data_root, "scotus", 305).cell_context.exists()


def test_provision_snapshot_guard_ignores_a_pending_live_shape_snapshot(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A genuinely pending live snapshot (filed + distributed, no disposition)
    # provisions under the guard — the disposition scan must not read routine
    # entries as outcomes.
    pending = {
        "CaseNumber": "24-12 ",
        "ProceedingsandOrder": [
            {"Date": "Jun 01 2026", "Text": "Petition for a writ of certiorari filed."},
            {"Date": "Jun 20 2026", "Text": "Brief of respondent in opposition filed."},
            {"Date": "Jul 01 2026", "Text": "DISTRIBUTED for Conference of 9/29/2026."},
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", date(2026, 7, 14), pending)

    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "scotus", "--docket", "305", "--refuse-terminal"],
    )

    assert result.exit_code == 0, result.output


# A payload that discloses its own trajectory: two distinct conferences and a
# CVSG invitation, the two signals the salience band turns on.
_DISTRIBUTED_PAYLOAD: dict[str, Any] = {
    # The real live supremecourt.gov shape: `CaseNumber`, not `docket_number`.
    # Pairing REST keys with live proceedings would be a payload no upstream
    # emits, and would hide the Term derivation entirely.
    "CaseNumber": "24-12 ",
    "ProceedingsandOrder": [
        {"Date": "Jan 5 2025", "Text": "Petition for a writ of certiorari filed."},
        {"Date": "Feb 7 2025", "Text": "DISTRIBUTED for Conference of February 21, 2025."},
        {"Date": "Feb 24 2025", "Text": "DISTRIBUTED for Conference of March 7, 2025."},
        {"Date": "Mar 3 2025", "Text": "The Solicitor General is invited to file a brief."},
    ],
}


def _provision(
    fixture_corpus: FixtureCorpus, payload: dict[str, object], on: date
) -> dict[str, Any]:
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", on, payload)
    result = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])
    assert result.exit_code == 0, result.output
    context: dict[str, Any] = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 305).cell_context.read_text()
    )
    return context


def test_the_cell_context_freezes_the_band_the_snapshot_discloses(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The conditioning is derived from the payload the cell reads, not the corpus
    row, so it records what this cell could actually see."""
    context = _provision(fixture_corpus, _DISTRIBUTED_PAYLOAD, date(2026, 7, 14))
    assert context["mode"] == "forward"
    assert context["signals_observable"] is True
    # Two distinct conferences, so one relist; a CVSG lifts it to the top band.
    assert context["distribution_count"] == 2
    assert context["cvsg_date"] == "2025-03-03"
    assert context["band"] == "high"
    assert context["salience_version"] == SALIENCE_VERSION
    assert context["term"] == 2024  # docket 24-12
    # The interim trio is NOT frozen on a cert cell. The block is part of the
    # cell's information set, so widening it for a stage that declares no claim
    # reading it would move what every cert cell sees with no prompt edit to
    # bound the change.
    assert context["response_requested"] is None
    assert context["referred_to_court"] is None
    assert context["amicus_briefs"] is None


def test_the_cell_context_reads_the_caption_band_from_the_payload(
    fixture_corpus: FixtureCorpus,
) -> None:
    """A federal-petitioner arrival cell must freeze `federal`, and the caption
    has to come from the payload the cell reads — a band frozen from a corpus
    column the snapshot never disclosed would break the reproducibility rule
    the module states (an auditor re-parses the provisioned snapshot and
    recovers the same band)."""
    payload: dict[str, Any] = {
        "CaseNumber": "24-12 ",
        "PetitionerTitle": "United States",
        "ProceedingsandOrder": [
            {"Date": "Jan 5 2025", "Text": "Petition for a writ of certiorari filed."},
        ],
    }
    context = _provision(fixture_corpus, payload, date(2026, 7, 14))
    assert context["signals_observable"] is True
    assert context["distribution_count"] == 0  # arrival posture: nothing distributed
    assert context["band"] == "federal"
    assert context["salience_version"] == SALIENCE_VERSION


def test_a_repeated_conference_does_not_inflate_the_frozen_count(
    fixture_corpus: FixtureCorpus,
) -> None:
    """Distinct parsed conference dates, not raw entry matches — a re-docketed
    notice of the same conference must not read as another relist."""
    payload: dict[str, Any] = {
        "CaseNumber": "24-12 ",
        "ProceedingsandOrder": [
            # Two spellings of one conference, plus a phrase the capture group
            # matches but no date parses out of. Deduping on the matched text
            # rather than the parsed date would read three distributions here and
            # move the frozen band two tiers.
            {"Date": "Feb 7 2025", "Text": "DISTRIBUTED for Conference of February 21, 2025."},
            {"Date": "Feb 8 2025", "Text": "DISTRIBUTED for Conference of 2/21/2025."},
            {"Date": "Feb 9 2025", "Text": "DISTRIBUTED for Conference of the Court."},
        ],
    }
    context = _provision(fixture_corpus, payload, date(2026, 7, 15))
    assert context["distribution_count"] == 1
    assert context["band"] == "baseline"  # one distribution is no relist


def test_the_frozen_count_agrees_with_what_ingest_would_record(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The reproducibility claim: provisioning and the corpus must not disagree
    about one payload, or the frozen band cannot be re-derived by an auditor."""
    payload = _DISTRIBUTED_PAYLOAD
    assert cert_signals.snapshot_distribution_count(payload) == ingest._live_distribution_count(
        ingest._live_entries(payload), docketing=ingest._docketing(payload)
    )


def test_an_empty_proceedings_list_is_observable_and_zero(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The boundary `signals_observable` exists to draw: a docket with no entries
    yet is observed to have none, which is not the same as a redacted snapshot."""
    context = _provision(
        fixture_corpus,
        {"CaseNumber": "24-12 ", "ProceedingsandOrder": []},
        date(2026, 7, 17),
    )
    assert context["signals_observable"] is True
    assert context["distribution_count"] == 0
    assert context["band"] == "baseline"


def test_a_rest_shaped_snapshot_also_freezes_its_term(fixture_corpus: FixtureCorpus) -> None:
    """The other payload shape carries `docket_number`; both must resolve a Term."""
    context = _provision(
        fixture_corpus,
        {
            "id": 305,
            "docket_number": "24-12",
            "docket_entries": [{"description": "DISTRIBUTED for Conference of February 21, 2025."}],
        },
        date(2026, 7, 18),
    )
    assert context["term"] == 2024
    assert context["distribution_count"] == 1


def test_a_snapshot_without_proceedings_freezes_no_band(fixture_corpus: FixtureCorpus) -> None:
    """A redacted replay snapshot drops the proceedings key wholesale. Reading that
    absence as zero distributions would assert `baseline` about a petition whose
    posture is simply unknown, so the band is left null and the evaluator falls
    back rather than scoring against an invented one."""
    context = _provision(fixture_corpus, {"id": 305, "docket_number": "24-12"}, date(2026, 7, 16))
    assert context["signals_observable"] is False
    assert context["distribution_count"] is None
    assert context["band"] is None
    assert context["salience_version"] is None


def test_stamping_clears_a_context_the_agent_wrote_itself(
    fixture_corpus: FixtureCorpus,
) -> None:
    """`context` is a scoring input, so it is the harness's like `process_version`.

    A cell can still reach the stamp with nothing provisioned to freeze — and that
    is exactly the case where an agent inventing its own band would hand itself a
    baseline. The stamp assigns unconditionally, so an authored block is cleared
    rather than preserved.
    """
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    event = paths.event("evt-petition-disposition")
    target = event.prediction("claude-baseline", "20260101T000000Z")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "case_id": "scotus/305",
                "event_id": "evt-petition-disposition",
                "predictor_id": "claude-baseline",
                "engine": "claude-code",
                "run_id": "20260101T000000Z",
                "created_at": "2026-01-01T00:00:00",
                "input_snapshot": "record/snapshots/2025-03-03.json",
                "granted": 1,
                "probability": 0.9,
                "predicted_disposition": "granted",
                # An agent asserting the strongest band for itself.
                "context": {
                    "schema_version": "1.0",
                    "mode": "forward",
                    "snapshot_date": "2025-03-03",
                    "signals_observable": True,
                    "distribution_count": 9,
                    "band": "high",
                    "term": 2024,
                },
            }
        )
    )
    assert paths.cell_context.exists() is False  # nothing was provisioned

    result = runner.invoke(
        app,
        [
            "stamp-cell",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--event",
            "evt-petition-disposition",
            "--run-id",
            "20260101T000000Z",
            "--role",
            "predictor",
            "--actor",
            "claude-baseline",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(target.read_text())["context"] is None


# An application-docket snapshot: pending, then disposed in language the interim
# resolving vocabulary misses (relief named, no "application" anchor).
_APPLICATION_PENDING: dict[str, Any] = {
    "CaseNumber": "25A1 ",
    "ProceedingsandOrder": [
        {
            "Date": "Jul 01 2026",
            "Text": "Application (25A1) for a stay, submitted to The Chief Justice.",
        },
    ],
}


def test_an_application_snapshot_freezes_no_band() -> None:
    """An application docket takes no salience band by rule, not by parse
    accident: sal-v1's features are cert observations that do not exist on the
    interim docket, and a band frozen from their absence would hand the
    evaluator a cert-population base rate for a cell that resolves on the
    interim standard.

    What it *does* freeze is the interim conditioning: the escalation trio as at
    provisioning — the prediction end of the three increment claims — and the
    application Term the interim base rate pools strictly before."""
    context = cell_context.build(
        "scotus/9525000001", date(2026, 7, 9), _APPLICATION_PENDING, "forward"
    )
    assert context.signals_observable is True  # proceedings are present
    assert context.band is None
    assert context.salience_version is None
    # No cert Term on an A-form number; the application Term is what is frozen,
    # and the two never fill the field at once.
    assert context.term == 2025
    # The arrival snapshot discloses only the application itself: no response
    # called for, no referral, no amicus. Observed as false, not unknown.
    assert context.response_requested is False
    assert context.referred_to_court is False
    assert context.amicus_briefs == 0


def test_an_application_snapshot_freezes_the_escalation_state_it_discloses() -> None:
    escalated: dict[str, Any] = {
        "CaseNumber": "25A1 ",
        "ProceedingsandOrder": [
            *_APPLICATION_PENDING["ProceedingsandOrder"],
            {
                "Date": "Jul 05 2026",
                "Text": "Response to application (25A1) requested by The Chief Justice.",
            },
            {
                "Date": "Jul 06 2026",
                "Text": "Application (25A1) referred to the Court by The Chief Justice.",
            },
            {"Date": "Jul 07 2026", "Text": "Brief amicus curiae of the State of X filed."},
        ],
    }
    context = cell_context.build("scotus/9525000001", date(2026, 7, 9), escalated, "forward")
    assert context.response_requested is True
    assert context.referred_to_court is True
    assert context.amicus_briefs == 1
    assert context.band is None  # still no band: the rule is the docket form


def test_provision_snapshot_refuses_an_application_disposal_the_vocabulary_missed(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The forward-cell leakage guard's application branch: the cert-shaped
    # scans match no application phrasing, and the interim resolver's exact
    # vocabulary misses a relief-named disposal — the high-recall interim scan
    # must still refuse the cell.
    disposed: dict[str, Any] = {
        "CaseNumber": "25A1 ",
        "ProceedingsandOrder": [
            *_APPLICATION_PENDING["ProceedingsandOrder"],
            {
                "Date": "Jul 18 2026",
                "Text": "Stay of execution granted by The Chief Justice pending further order.",
            },
        ],
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/9525000001", date(2026, 7, 19), disposed)

    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "scotus", "--docket", "9525000001", "--refuse-terminal"],
    )

    assert result.exit_code == 3
    assert "interim disposal" in result.output
    assert not CasePaths(fixture_corpus.data_root, "scotus", 9525000001).cell_context.exists()


def test_provision_refuses_a_forward_cell_whose_event_the_record_resolved(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The record gate: the corpus flipped the event resolved while the snapshot
    # stayed silent about it (the paused-pipeline shape) — the textual guard
    # sees nothing, the record still refuses, and nothing is written.
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.set_event_resolved(conn, "scotus/305", "evt-petition-disposition", resolved=True)

    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--refuse-terminal",
            "--event",
            "evt-petition-disposition",
        ],
    )

    assert result.exit_code == 3
    assert "corpus records evt-petition-disposition resolved" in result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.snapshot("2025-03-03").exists()
    assert not paths.cell_context.exists()


def test_provision_refuses_a_forward_cell_whose_outcome_is_committed(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The ledger's outcome.json is the most specific record of a closed event;
    # it refuses the forward cell even before the corpus flips the flag.
    outcome = (
        CasePaths(fixture_corpus.data_root, "scotus", 305).event("evt-petition-disposition").outcome
    )
    outcome.parent.mkdir(parents=True)
    outcome.write_text("{}")

    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--refuse-terminal",
            "--event",
            "evt-petition-disposition",
        ],
    )

    assert result.exit_code == 3
    assert "already records an outcome" in result.output


def test_provision_refuses_a_stale_forward_snapshot(fixture_corpus: FixtureCorpus) -> None:
    # The staleness bound: scotus/305's latest fixture snapshot (2025-03-03) is
    # far older than 30 days, and a forward cell fed a pre-pause snapshot would
    # claim to be live while answering a stale question. Opt-in via the flag,
    # so evaluate and replay callers are untouched.
    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--refuse-terminal",
            "--event",
            "evt-petition-disposition",
            "--max-snapshot-age-days",
            "30",
        ],
    )

    assert result.exit_code == 3
    assert "forward bound" in result.output
    assert not CasePaths(fixture_corpus.data_root, "scotus", 305).cell_context.exists()


def test_provision_record_gate_fires_before_the_textual_scan(
    fixture_corpus: FixtureCorpus,
) -> None:
    # scotus/304 is decided in the record (cert denied) AND its snapshot text
    # says so; the refusal must come from the record gate, not the text scan —
    # the ordering that makes the gate mechanical rather than best-effort.
    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "304",
            "--refuse-terminal",
            "--event",
            "evt-petition-disposition",
        ],
    )

    assert result.exit_code == 3
    assert "refusing to provision forward cell" in result.output
    assert "snapshot carries" not in result.output


def test_provision_without_refuse_terminal_still_serves_the_resolved_event(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The evaluate caller provisions decided dockets on purpose; the record
    # gate must stay behind --refuse-terminal.
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.set_event_resolved(conn, "scotus/305", "evt-petition-disposition", resolved=True)

    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "scotus", "--docket", "305"],
    )

    assert result.exit_code == 0, result.output


def test_the_staleness_bound_is_inclusive_at_the_boundary(
    fixture_corpus: FixtureCorpus, monkeypatch: Any
) -> None:
    # scotus/305's latest fixture snapshot is dated 2025-03-03. At exactly the
    # bound the cell provisions; one day past it refuses — the bound is "older
    # than", not "at least as old as".
    class _FrozenToday(date):
        @classmethod
        def today(cls) -> "_FrozenToday":
            return cls(2025, 4, 2)  # 30 days after the snapshot

    monkeypatch.setattr("fedcourtsai.cli.date", _FrozenToday)
    base = [
        "provision-snapshot",
        "--court",
        "scotus",
        "--docket",
        "305",
        "--refuse-terminal",
        "--event",
        "evt-petition-disposition",
        "--max-snapshot-age-days",
    ]

    at_bound = runner.invoke(app, [*base, "30"])
    assert at_bound.exit_code == 0, at_bound.output

    past_bound = runner.invoke(app, [*base, "29"])
    assert past_bound.exit_code == 3
    assert "forward bound" in past_bound.output


def _provision_305(fixture_corpus: FixtureCorpus) -> CasePaths:
    """Provision scotus/305 the way a predict cell does, and hand back its paths."""
    result = runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305"])
    assert result.exit_code == 0, result.output
    return CasePaths(fixture_corpus.data_root, "scotus", 305)


_ASSERT = [
    "assert-cell-record",
    "--court",
    "scotus",
    "--docket",
    "305",
    "--event",
    "evt-petition-disposition",
]


def test_assert_cell_record_accepts_a_complete_record(fixture_corpus: FixtureCorpus) -> None:
    _provision_305(fixture_corpus)

    result = runner.invoke(app, _ASSERT)

    assert result.exit_code == 0, result.output
    assert "record complete" in result.output


def test_assert_cell_record_refuses_when_nothing_was_provisioned(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The failure this guards: a cell whose record never landed would otherwise
    # run its agent and forecast from base rates alone, while its output claims
    # the guaranteed-common snapshot every other predictor read.
    result = runner.invoke(app, _ASSERT)

    assert result.exit_code == 1
    assert "no cell context" in result.output
    assert "context.json" in result.output
    # The refusal is an Actions annotation naming the cell: a fleet of skipped
    # cells has to be attributable per cell from the log, which is the whole
    # reason the command takes an event it does not otherwise need.
    assert "::warning::" in result.output
    assert "scotus/305" in result.output
    assert "evt-petition-disposition" in result.output


def test_assert_cell_record_refuses_a_missing_snapshot(fixture_corpus: FixtureCorpus) -> None:
    # The half-landed write: context.json is there and names a snapshot date,
    # but the snapshot the cell would read is not.
    paths = _provision_305(fixture_corpus)
    paths.snapshot("2025-03-03").unlink()

    result = runner.invoke(app, _ASSERT)

    assert result.exit_code == 1
    assert "no snapshot at" in result.output
    assert "2025-03-03" in result.output


def test_assert_cell_record_refuses_an_empty_snapshot(fixture_corpus: FixtureCorpus) -> None:
    # A truncated read leaves a zero-byte file, which exists but carries no docket.
    paths = _provision_305(fixture_corpus)
    paths.snapshot("2025-03-03").write_text("")

    result = runner.invoke(app, _ASSERT)

    assert result.exit_code == 1
    assert "empty snapshot at" in result.output


def test_assert_cell_record_refuses_a_truncated_snapshot(fixture_corpus: FixtureCorpus) -> None:
    # The half-landed write proper: provisioning writes non-atomically, so a
    # runner killed mid-write leaves a non-empty file that is not a snapshot.
    # A size check passes it; the cell would then read a broken baseline.
    paths = _provision_305(fixture_corpus)
    snapshot = paths.snapshot("2025-03-03")
    snapshot.write_text(snapshot.read_text()[:40])

    result = runner.invoke(app, _ASSERT)

    assert result.exit_code == 1
    assert "unreadable snapshot at" in result.output


def test_assert_cell_record_refuses_an_unparseable_context(fixture_corpus: FixtureCorpus) -> None:
    paths = _provision_305(fixture_corpus)
    paths.cell_context.write_text("{not json")

    result = runner.invoke(app, _ASSERT)

    assert result.exit_code == 1
    assert "unreadable cell context" in result.output


# The moment cutoff: a forward cell placed at the information set its declared
# moment fixes, rather than at the corpus's latest snapshot.

#: A granted case's docket months into the merits stage. The grant on 2026-01-15
#: is the merits moment's own trigger; everything after it belongs to the
#: *briefed* moment, which is a different declared forecast.
_MERITS_TIMELINE: dict[str, Any] = {
    "id": 305,
    "docket_number": "24-12",
    "docket_entries": [
        {
            "id": 1,
            "date_filed": "2025-01-15",
            "description": "Petition for writ of certiorari filed.",
        },
        {"id": 2, "date_filed": "2026-01-15", "description": "Petition GRANTED."},
        {
            "id": 3,
            "date_filed": "2026-03-02",
            "description": "Brief of petitioner on the merits filed.",
        },
        {
            "id": 4,
            "date_filed": "2026-04-06",
            "description": "SET FOR ARGUMENT on Monday, April 27, 2026.",
        },
    ],
}

#: The same docket as the grant left it: what a cell placed at the merits moment
#: should be reading, whichever way provisioning gets there.
_AT_THE_GRANT: dict[str, Any] = {
    "id": 305,
    "docket_number": "24-12",
    "docket_entries": _MERITS_TIMELINE["docket_entries"][:2],
}

#: The docket before the grant — a stored snapshot that does NOT reach the
#: merits moment, however far before the cutoff it happens to sit.
_PENDING_PETITION: dict[str, Any] = {
    "id": 305,
    "docket_number": "24-12",
    "docket_entries": _MERITS_TIMELINE["docket_entries"][:1],
}

_GRANT_DATE = date(2026, 1, 15)
#: The day after the grant, exclusive — so the grant entry survives the cut.
_GRANT_CUTOFF = date(2026, 1, 16)


def _seed_merits_event(
    fixture_corpus: FixtureCorpus, *, opened_at: date | None = _GRANT_DATE
) -> None:
    """Give scotus/305 the merits moment a cert grant opens."""
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-order-judgment",
                    case_id="scotus/305",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.merits,
                    moment=Moment.grant,
                    title="Cascade School District v. Doe",
                    decision_target="judgment",
                    opened_at=opened_at,
                )
            ],
        )


def _seed_snapshot(fixture_corpus: FixtureCorpus, on: date, payload: dict[str, Any]) -> None:
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(conn, "scotus/305", on, payload)


def _drop_snapshots_before(fixture_corpus: FixtureCorpus, cutoff: date) -> None:
    """Remove every stored snapshot predating ``cutoff``.

    The fixture gives every case a dated snapshot, so a test about what
    provisioning does when *nothing* stored predates the cutoff has to take that
    one away first.
    """
    with corpus.connect(fixture_corpus.db_path) as conn:
        conn.execute(
            "DELETE FROM snapshots WHERE case_id = ? AND snapshot_date < ?",
            ("scotus/305", cutoff.isoformat()),
        )
        # `corpus.connect` leaves committing to the writers it yields to.
        conn.commit()


def _provision_cell(*args: str) -> Result:
    return runner.invoke(app, ["provision-snapshot", "--court", "scotus", "--docket", "305", *args])


def _context(fixture_corpus: FixtureCorpus) -> dict[str, Any]:
    context: dict[str, Any] = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 305).cell_context.read_text()
    )
    return context


def test_a_merits_cell_takes_the_stored_snapshot_from_before_its_moment(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The strongest point-in-time evidence: a snapshot the docket really served
    # before the grant, which also reflects what had not yet been filed. The
    # latest snapshot exists and is months of merits briefing later; the cell
    # must not be reading it.
    _seed_merits_event(fixture_corpus)
    # Dated at the grant itself, and carrying it: a snapshot pulled earlier could
    # not show the moment, which is what the next test is about.
    _seed_snapshot(fixture_corpus, _GRANT_DATE, _AT_THE_GRANT)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.snapshot("2026-07-20").exists()
    payload = json.loads(paths.snapshot(_GRANT_DATE.isoformat()).read_text())
    descriptions = [entry["description"] for entry in payload["docket_entries"]]
    assert "Petition GRANTED." in descriptions
    assert not any("merits" in text for text in descriptions)
    context = _context(fixture_corpus)
    assert context["snapshot_provenance"] == "dated"
    assert context["cutoff"] == _GRANT_CUTOFF.isoformat()
    assert context["snapshot_date"] == _GRANT_DATE.isoformat()


def test_a_stored_snapshot_that_predates_the_moment_is_not_taken_as_dated(
    fixture_corpus: FixtureCorpus,
) -> None:
    # `snapshot_at` is bounded above by the cutoff and not at all below, so the
    # newest stored snapshot can predate the moment by weeks — routine for an
    # event opened by a backfill at a long-past latched date. Taking it would
    # place a merits cell on a still-pending petition while the artifact recorded
    # `dated` at the grant, putting two very different information sets in one
    # cohort. Reconstruction from the later payload is what actually reaches the
    # moment, so the cell gets that instead.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2025, 11, 3), _PENDING_PETITION)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.snapshot("2025-11-03").exists()
    payload = json.loads(paths.snapshot(_GRANT_CUTOFF.isoformat()).read_text())
    descriptions = [entry["description"] for entry in payload["docket_entries"]]
    assert "Petition GRANTED." in descriptions
    context = _context(fixture_corpus)
    assert context["snapshot_provenance"] == "truncated"
    assert context["cutoff"] == _GRANT_CUTOFF.isoformat()


def test_a_merits_cell_with_no_stored_snapshot_before_its_moment_is_truncated(
    fixture_corpus: FixtureCorpus,
) -> None:
    # No point-in-time snapshot survives, so the docket is reconstructed from the
    # later payload — and re-dated to the cutoff, because a file dated after
    # everything it contains would misstate the cell's own information set.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)
    _drop_snapshots_before(fixture_corpus, _GRANT_CUTOFF)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.snapshot("2026-07-20").exists()
    payload = json.loads(paths.snapshot(_GRANT_CUTOFF.isoformat()).read_text())
    descriptions = [entry["description"] for entry in payload["docket_entries"]]
    # The grant survives its own cutoff; the briefing and the argument setting
    # belong to the briefed moment and do not.
    assert descriptions == [
        "Petition for writ of certiorari filed.",
        "Petition GRANTED.",
    ]
    context = _context(fixture_corpus)
    assert context["snapshot_provenance"] == "truncated"
    assert context["cutoff"] == _GRANT_CUTOFF.isoformat()
    assert context["snapshot_date"] == _GRANT_CUTOFF.isoformat()


def test_the_cert_petition_baseline_is_not_cut_at_its_docketing_date(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The baseline's opened_at is docketing, not the distribution its moment
    # declares, so a cut there would delete the distribution and relist history
    # the cell is conditioned on. The declaration says so; provisioning obeys it.
    # scotus/305's petition event opened at filing, 2025-01-15; the latest
    # snapshot is 2025-03-03 and carries the brief-in-opposition request.
    result = _provision_cell("--event", "evt-petition-disposition")

    assert result.exit_code == 0, result.output
    assert CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2025-03-03").exists()
    context = _context(fixture_corpus)
    assert context["snapshot_provenance"] == "as-stored"
    assert context["cutoff"] is None


def test_a_moment_whose_opening_date_was_never_recorded_is_not_cut(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The moment is declared but the date it happened is not, and a guessed
    # cutoff would condition the cell on a fiction.
    _seed_merits_event(fixture_corpus, opened_at=None)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    assert CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-20").exists()
    context = _context(fixture_corpus)
    assert context["snapshot_provenance"] == "as-stored"
    assert context["cutoff"] is None


def test_no_moment_cutoff_provisions_the_latest_snapshot(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The escape hatch, for reading a cell's docket as it stands now.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)

    result = _provision_cell("--event", "evt-order-judgment", "--no-moment-cutoff")

    assert result.exit_code == 0, result.output
    assert CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-20").exists()
    context = _context(fixture_corpus)
    assert context["snapshot_provenance"] == "as-stored"
    assert context["cutoff"] is None


def test_provisioning_without_an_event_is_never_cut(fixture_corpus: FixtureCorpus) -> None:
    # run-evaluate provisions with no --event: its judge grades a resolved event
    # and must see the whole docket. The case's declared moments and their dates
    # exist either way, so the flag's default must not reach that caller.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    assert CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-20").exists()
    context = _context(fixture_corpus)
    assert context["snapshot_provenance"] == "as-stored"
    assert context["cutoff"] is None


def test_the_cut_takes_the_documents_with_it(fixture_corpus: FixtureCorpus) -> None:
    # The snapshot is half a cell's information set: the merits briefs a
    # grant-moment cell must not read arrive as documents, and an unfiltered
    # record/documents/ would hand them over whatever the snapshot says.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="petition",
                    url="https://example/petition.pdf",
                    entry_date="2025-01-15",
                    fetched_at=date(2025, 1, 20),
                    text="The petition.",
                ),
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="merits-brief",
                    url="https://example/merits.pdf",
                    entry_date="2026-03-02",
                    fetched_at=date(2026, 3, 5),
                    text="The merits brief.",
                ),
            ],
        )

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert paths.document("petition").read_text() == "The petition.\n"
    assert not paths.document("merits-brief").exists()
    manifest = json.loads(paths.documents_manifest.read_text())
    assert [entry["kind"] for entry in manifest] == ["petition"]


@pytest.mark.parametrize("event", [(), ("--event", "evt-order-judgment")])
def test_a_withheld_kind_never_lands_in_a_cells_record(
    fixture_corpus: FixtureCorpus, event: tuple[str, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    held = frozenset({"supplemental-brief", "party-letter"})
    monkeypatch.setattr(provision, "WITHHELD_KINDS", held)
    # Stored, dated well before the cutoff, and still not staged: no cell, cut or
    # uncut, is given a kind in `provision.WITHHELD_KINDS`.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind=kind,
                    url=f"https://example/{kind}.pdf",
                    entry_date="2025-02-01",
                    fetched_at=date(2025, 2, 2),
                    text=f"The {kind}.",
                )
                for kind in ("petition", *sorted(held))
            ],
        )

    result = _provision_cell(*event)

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert paths.document("petition").exists()
    for kind in held:
        assert not paths.document(kind).exists()
    manifest = json.loads(paths.documents_manifest.read_text())
    assert [entry["kind"] for entry in manifest] == ["petition"]
    # The `--event` case is a placed cell, so both branches are exercised.
    assert (_context(fixture_corpus)["cutoff"] is not None) == bool(event)


def test_a_reconstructed_docket_drops_the_top_level_dates_that_postdate_it(
    fixture_corpus: FixtureCorpus,
) -> None:
    # Cutting the argument *entry* while leaving the argument *date* set would
    # remove the fact from one half of the payload and hand it over in the
    # other. The generation stamp goes unconditionally: it dates the pull the
    # docket was reconstructed from, months ahead of everything else in a file
    # re-dated to the cutoff.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(
        fixture_corpus,
        date(2026, 7, 20),
        {
            **_MERITS_TIMELINE,
            "date_filed": "2025-01-15",
            "date_argued": "2026-04-27",
            "DocketedDate": "January 20, 2026",
            "sJsonCreationDate": "2026-07-20",
        },
    )
    _drop_snapshots_before(fixture_corpus, _GRANT_CUTOFF)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    payload = json.loads(paths.snapshot(_GRANT_CUTOFF.isoformat()).read_text())
    assert "date_argued" not in payload
    assert "sJsonCreationDate" not in payload
    # The live channel's docketing date is the Clerk's, which can trail the
    # submission a moment opens on, so it is cut like any other dated field.
    assert "DocketedDate" not in payload
    # The docket's arrival precedes every moment and identifies what the cell is
    # looking at, so it is never subject to the rule.
    assert payload["date_filed"] == "2025-01-15"


def test_a_reconstructed_docket_keeps_a_top_level_date_that_precedes_it(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The rule is date-keyed, not key-keyed: a value that was already true at the
    # moment is part of what the cell should see. (An argument before the grant
    # is the cert-before-judgment shape.)
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(
        fixture_corpus,
        date(2026, 7, 20),
        {**_MERITS_TIMELINE, "date_argued": "2025-12-01", "DocketedDate": "January 15, 2025"},
    )
    _drop_snapshots_before(fixture_corpus, _GRANT_CUTOFF)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    payload = json.loads(paths.snapshot(_GRANT_CUTOFF.isoformat()).read_text())
    assert payload["date_argued"] == "2025-12-01"
    assert payload["DocketedDate"] == "January 15, 2025"


def test_a_point_in_time_docket_keeps_its_top_level_dates(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The field cut is for the reconstructed branch only: a `dated` payload is
    # what the docket really served, and its fields were true when it served it.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(
        fixture_corpus,
        _GRANT_DATE,
        {**_AT_THE_GRANT, "sJsonCreationDate": "2026-01-15"},
    )
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    payload = json.loads(paths.snapshot(_GRANT_DATE.isoformat()).read_text())
    assert payload["sJsonCreationDate"] == "2026-01-15"
    assert _context(fixture_corpus)["snapshot_provenance"] == "dated"


def test_the_placed_path_reports_what_it_removed(fixture_corpus: FixtureCorpus) -> None:
    # The auditable size of the cut, kept out of context.json on purpose: the
    # cell reads that file, and how much a cut removed separates a grant from a
    # denial about as cleanly as the disposing order does.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)
    _drop_snapshots_before(fixture_corpus, _GRANT_CUTOFF)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    # Two of the four entries postdate the grant moment.
    assert "2 entr(ies) and 0 document(s) are outside the moment" in result.output
    assert "postdate" not in _context(fixture_corpus).get("notes", "")


def test_the_interim_application_baseline_is_cut_at_its_arrival(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The other case-level baseline, and it *is* cut — the two are not a class.
    # The cert baseline's opened_at is docketing while its moment is the
    # distribution, so cutting would delete its signal; the interim baseline's
    # declared moment IS arrival, and the same filing date is that moment's own
    # trigger. So the escalation ladder the fixture's application climbed —
    # response requested, referral, an amicus — is exactly what an arrival cell
    # must not be conditioned on, and the frozen trio says so.
    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "306",
            "--event",
            "evt-motion-disposition",
        ],
    )

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 306)
    # The application was filed 2026-06-22; the docket ran on to 2026-07-14.
    payload = json.loads(paths.snapshot("2026-06-23").read_text())
    descriptions = [entry["description"] for entry in payload["docket_entries"]]
    assert len(descriptions) == 1
    assert descriptions[0].startswith("Application (26A11) for a stay")
    context = json.loads(paths.cell_context.read_text())
    assert context["snapshot_provenance"] == "truncated"
    assert context["cutoff"] == "2026-06-23"
    assert context["response_requested"] is False
    assert context["referred_to_court"] is False
    assert context["amicus_briefs"] == 0


def test_a_document_with_no_readable_entry_date_falls_back_to_its_fetch(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The fallback is safe in one direction only: the pipeline cannot fetch a
    # document before it is filed, so a fetch before the cutoff means a filing
    # before it. The reverse does not hold — a backfill fetches an old document
    # late — so a partial date with a late fetch is dropped rather than kept.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="petition",
                    url="https://example/petition.pdf",
                    # Partial: `cert_signals.entry_date` refuses it rather than
                    # letting today's date fill the missing components in.
                    entry_date="2025",
                    fetched_at=date(2025, 1, 20),
                    text="The petition.",
                ),
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="questions-presented",
                    url="https://example/qp.pdf",
                    entry_date="",
                    fetched_at=date(2026, 5, 4),
                    text="Whether X.",
                ),
            ],
        )

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert paths.document("petition").read_text() == "The petition.\n"
    assert not paths.document("questions-presented").exists()


@pytest.mark.parametrize("mode", ["forward", "replay"])
def test_a_document_filed_after_the_cutoff_never_reaches_the_cell(
    fixture_corpus: FixtureCorpus, mode: str
) -> None:
    # The freshness pass stores a filing long after it was docketed, so the
    # stored set routinely holds documents past an older moment's cutoff. Each is
    # placed by its own docket date, in either mode: a replay cell placed at the
    # grant must not read the merits brief filed after it any more than a
    # forward one may, and the filing docketed on the grant day itself — the
    # trigger — is the last one in.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="petition",
                    url="https://example/petition.pdf",
                    entry_date="Jan 15 2025",
                    fetched_at=date(2026, 10, 9),
                    text="The petition.",
                ),
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="cert-reply",
                    url="https://example/reply.pdf",
                    entry_date="Jan 15 2026",  # the grant day: inside the cut
                    fetched_at=date(2026, 10, 9),
                    text="The reply.",
                ),
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="merits-brief-petitioner",
                    url="https://example/merits.pdf",
                    entry_date="Jan 16 2026",  # the cutoff day: outside it
                    fetched_at=date(2026, 10, 9),
                    text="The merits brief.",
                ),
            ],
        )

    result = _provision_cell("--event", "evt-order-judgment", "--mode", mode)

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert paths.document("petition").exists()
    assert paths.document("cert-reply").exists()
    assert not paths.document("merits-brief-petitioner").exists()
    context = _context(fixture_corpus)
    assert context["mode"] == mode
    assert context["cutoff"] == _GRANT_CUTOFF.isoformat()


def test_the_terminal_gate_reads_a_disposition_the_cut_would_have_hidden(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The ordering the cut depends on: both gates run on the LATEST payload,
    # before the cut. The judgment postdates the moment, so a cell provisioned
    # from the cut docket would look open — and would be forecasting a case that
    # is already over. The refusal writes nothing, cut or no cut.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 1, 14), _AT_THE_GRANT)
    decided = {
        **_MERITS_TIMELINE,
        "docket_entries": [
            *_MERITS_TIMELINE["docket_entries"],
            {
                "id": 5,
                "date_filed": "2026-06-30",
                "description": "Judgment REVERSED and case REMANDED.",
            },
        ],
    }
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), decided)

    result = _provision_cell("--event", "evt-order-judgment", "--refuse-terminal")

    assert result.exit_code == 3
    assert "refusing to provision forward cell" in result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.snapshot("2026-01-14").exists()
    assert not paths.cell_context.exists()


def test_truncation_drops_an_entry_whose_date_cannot_be_read(
    fixture_corpus: FixtureCorpus,
) -> None:
    # Fails closed: an entry with no usable date could be the one that decides
    # the case, and nothing about it says otherwise. That costs a little
    # pre-moment context and cannot leak an outcome, which is the right way
    # round.
    _seed_merits_event(fixture_corpus)
    undated = {
        **_MERITS_TIMELINE,
        "docket_entries": [
            *_MERITS_TIMELINE["docket_entries"][:2],
            {"id": 3, "date_filed": "", "description": "Record received from the Ninth Circuit."},
        ],
    }
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), undated)
    _drop_snapshots_before(fixture_corpus, _GRANT_CUTOFF)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    payload = json.loads(paths.snapshot(_GRANT_CUTOFF.isoformat()).read_text())
    descriptions = [entry["description"] for entry in payload["docket_entries"]]
    assert "Record received from the Ninth Circuit." not in descriptions
    assert _context(fixture_corpus)["snapshot_provenance"] == "truncated"


# --- the interim arrival moment's anchor bound --------------------------------
#
# The interim baseline is the one moment whose trigger is a docket entry rather
# than a day, so its cut carries a second bound the others do not (see
# `fedcourtsai.pipeline.arrival_cut`). These pin what the cell reads and what its
# context records, over both provenances and both modes.

_APPLICATION_SUBMITTED = (
    "Application (26A11) for a stay of the mandate pending the filing and "
    + "disposition of a petition for a writ of certiorari, submitted to The Chief Justice."
)
_SAME_DAY_DENIAL = "Application (26A11) referred to the Court. Application denied by the Court."


def _seed_application_snapshot(
    fixture_corpus: FixtureCorpus, on: date, entries: list[tuple[str, str]]
) -> None:
    """Overlay a snapshot on the fixture's application docket, scotus/306."""
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(
            conn,
            "scotus/306",
            on,
            {
                "docket_number": "26A11",
                "docket_entries": [
                    {"id": index, "date_filed": when, "description": text}
                    for index, (when, text) in enumerate(entries, start=1)
                ],
            },
        )


def _provision_application(*args: str) -> Result:
    return runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "306",
            "--event",
            "evt-motion-disposition",
            *args,
        ],
    )


def _application_context(fixture_corpus: FixtureCorpus) -> dict[str, Any]:
    context: dict[str, Any] = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 306).cell_context.read_text()
    )
    return context


def test_an_arrival_cell_records_the_boundary_it_was_cut_at(
    fixture_corpus: FixtureCorpus,
) -> None:
    # `cutoff` alone cannot say where inside the opening day the cell stops, and
    # an artifact byte-identical either side of this change would leave the
    # replay leakage clock reading the looser rule. So the boundary is on the
    # context.
    result = _provision_application()

    assert result.exit_code == 0, result.output
    context = _application_context(fixture_corpus)
    assert context["cut_kind"] == "arrival-position"
    assert context["cut_anchor_index"] == 0
    assert context["cutoff"] == "2026-06-23"


def test_a_moment_with_no_intra_day_tail_records_the_plain_date_rule(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The separability the freeze record rests on: the two conditionings are
    # distinguishable in the artifact rather than pooled behind one date.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)
    _drop_snapshots_before(fixture_corpus, _GRANT_CUTOFF)

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    context = _context(fixture_corpus)
    assert context["cut_kind"] == "date"
    assert context["cut_anchor_index"] is None


def test_an_uncut_cell_records_no_boundary_at_all(fixture_corpus: FixtureCorpus) -> None:
    result = _provision_cell()

    assert result.exit_code == 0, result.output
    context = _context(fixture_corpus)
    assert context["cut_kind"] is None
    assert context["cut_anchor_index"] is None


def test_a_same_day_disposed_application_is_not_provisioned_its_own_denial(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The shape the defect was measured on: submitted, referred and denied
    # inside the arrival day, so the date rule — which keeps everything filed
    # strictly before the day AFTER the arrival — necessarily admits the denial.
    _seed_application_snapshot(
        fixture_corpus,
        date(2026, 7, 14),
        [
            ("2026-06-22", _APPLICATION_SUBMITTED),
            ("2026-06-22", "Application (26A11) referred to the Court."),
            ("2026-06-22", _SAME_DAY_DENIAL),
        ],
    )

    result = _provision_application()

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 306)
    payload = json.loads(paths.snapshot("2026-06-23").read_text())
    descriptions = [entry["description"] for entry in payload["docket_entries"]]
    assert descriptions == [_APPLICATION_SUBMITTED]
    assert not any("denied" in text.lower() for text in descriptions)


def test_the_anchor_bound_runs_on_a_dated_payload_too(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A `dated` payload is exempt from the DATE rule because the docket really
    # served it — but a snapshot served on the arrival day itself already
    # carries that day's later entries, so the branch that reads a payload
    # unmodified is the one this bound is most needed on.
    _seed_application_snapshot(
        fixture_corpus,
        date(2026, 6, 22),
        [
            ("2026-06-22", _APPLICATION_SUBMITTED),
            ("2026-06-22", _SAME_DAY_DENIAL),
        ],
    )

    result = _provision_application()

    assert result.exit_code == 0, result.output
    context = _application_context(fixture_corpus)
    assert context["snapshot_provenance"] == "dated"
    assert context["cut_kind"] == "arrival-position"
    payload = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 306).snapshot("2026-06-22").read_text()
    )
    assert [e["description"] for e in payload["docket_entries"]] == [_APPLICATION_SUBMITTED]


def test_a_replay_arrival_cell_takes_the_same_bound(fixture_corpus: FixtureCorpus) -> None:
    # The bound is a property of the moment, not of the lane: a replay path
    # provisioning one uncut would reconstruct exactly the conditioning the
    # forward path refuses.
    _seed_application_snapshot(
        fixture_corpus,
        date(2026, 7, 14),
        [
            ("2026-06-22", _APPLICATION_SUBMITTED),
            ("2026-06-22", _SAME_DAY_DENIAL),
        ],
    )

    result = _provision_application("--mode", "replay")

    assert result.exit_code == 0, result.output
    context = _application_context(fixture_corpus)
    assert context["mode"] == "replay"
    assert context["cut_kind"] == "arrival-position"


def test_an_unanchorable_arrival_row_refuses_rather_than_taking_the_date_cut(
    fixture_corpus: FixtureCorpus,
) -> None:
    # Never a silent fall back: the date rule is the conditioning the anchor
    # bound replaces, so a cell taking it while its context recorded the tighter
    # one would carry the defect together with a record saying it was fixed.
    _seed_application_snapshot(
        fixture_corpus,
        date(2026, 7, 14),
        [
            ("2026-06-22", "Motion for leave to proceed in forma pauperis filed."),
            ("2026-06-22", _SAME_DAY_DENIAL),
        ],
    )

    result = _provision_application()

    assert result.exit_code == 4, result.output
    assert "could not be anchored" in result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 306)
    # Refused before writing anything: no snapshot, no context.
    assert not paths.cell_context.exists()
    assert not paths.snapshot("2026-06-23").exists()


# --- a single-entry trigger must be on the placed snapshot --------------------

_RESPONSE_REQUESTED = "Response to application (26A11) requested, due July 2, 2026."
_REQUEST_DAY = date(2026, 6, 25)


def _seed_response_requested_event(fixture_corpus: FixtureCorpus) -> None:
    """Give the fixture's application docket its response-requested moment."""
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-order-response-requested-disposition",
                    case_id="scotus/306",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.interim,
                    moment=Moment.response_requested,
                    title="Marbury Power Cooperative v. Ellison",
                    decision_target="disposition",
                    opened_at=_REQUEST_DAY,
                )
            ],
        )


def _provision_response_requested(*args: str) -> Result:
    return runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "306",
            "--event",
            "evt-order-response-requested-disposition",
            *args,
        ],
    )


def test_a_trigger_day_pull_without_the_trigger_is_not_taken_as_dated(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A pull taken on the request day, before the request was docketed: it
    # carries an entry from the trigger day (the application filed that same
    # day), so the day rule alone would take it as `dated`, and the cell would
    # be forecast without its own trigger while its increment claim resolved on
    # that trigger. The latest payload does carry the request, so the cell is
    # reconstructed from it instead.
    _seed_response_requested_event(fixture_corpus)
    _seed_application_snapshot(
        fixture_corpus, _REQUEST_DAY, [("2026-06-25", _APPLICATION_SUBMITTED)]
    )

    result = _provision_response_requested()

    assert result.exit_code == 0, result.output
    context = _application_context(fixture_corpus)
    assert context["snapshot_provenance"] == "truncated"
    assert context["cutoff"] == "2026-06-26"
    assert context["response_requested"] is True
    payload = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 306).snapshot("2026-06-26").read_text()
    )
    assert _RESPONSE_REQUESTED in [e["description"] for e in payload["docket_entries"]]


def test_a_dated_pull_carrying_the_trigger_is_still_preferred(
    fixture_corpus: FixtureCorpus,
) -> None:
    _seed_response_requested_event(fixture_corpus)
    _seed_application_snapshot(
        fixture_corpus,
        _REQUEST_DAY,
        [("2026-06-22", _APPLICATION_SUBMITTED), ("2026-06-25", _RESPONSE_REQUESTED)],
    )

    result = _provision_response_requested()

    assert result.exit_code == 0, result.output
    context = _application_context(fixture_corpus)
    assert context["snapshot_provenance"] == "dated"
    assert context["snapshot_date"] == _REQUEST_DAY.isoformat()
    assert context["response_requested"] is True


@pytest.mark.parametrize("mode", ["forward", "replay"])
def test_a_trigger_no_stored_snapshot_carries_refuses_the_cell(
    fixture_corpus: FixtureCorpus, mode: str
) -> None:
    # No stored payload shows the request — the event was dated off a pull the
    # snapshot store does not hold, or the latest pull lost the entry. There is
    # nothing honest to place the cell on, so it is refused in either mode and
    # nothing is written.
    _seed_response_requested_event(fixture_corpus)
    with corpus.connect(fixture_corpus.db_path) as conn:
        conn.execute("DELETE FROM snapshots WHERE case_id = ?", ("scotus/306",))
        conn.commit()
    _seed_application_snapshot(
        fixture_corpus,
        date(2026, 7, 14),
        [("2026-06-22", _APPLICATION_SUBMITTED), ("2026-07-02", "Response to application filed.")],
    )

    result = _provision_response_requested("--mode", mode)

    assert result.exit_code == 5, result.output
    assert "opened the moment" in result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 306)
    assert not paths.cell_context.exists()
    assert not paths.snapshot("2026-06-26").exists()


# --- the ledger: the figures the freeze record cites come from here -----------


def _seed_live(fixture_corpus: FixtureCorpus, entries: list[tuple[str, str]]) -> None:
    """Give the fixture's application docket a live-shaped snapshot to read.

    The ledger reads `latest_live_snapshot`, which skips a REST-shaped payload —
    the fixture's own snapshot is REST-shaped, so a row with no live snapshot is
    the corpus's default state here and has to be overlaid deliberately.
    """
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_snapshot(
            conn,
            "scotus/306",
            date(2026, 7, 14),
            {
                "CaseNumber": "26A11",
                "ProceedingsandOrder": [{"Date": when, "Text": text} for when, text in entries],
            },
        )


def _ledger(fixture_corpus: FixtureCorpus) -> arrival_cut.ArrivalCutLedger:
    with corpus.connect_readonly(fixture_corpus.db_path, backend="local") as conn:
        return arrival_cut.arrival_cut_ledger(conn, corpus_vintage=date(2026, 9, 5))


def test_the_ledger_counts_a_row_with_no_live_snapshot_apart(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The wrong-blob arm, and the reason it is reported rather than failed: a
    # reading taken without the content store addressed lands the whole
    # population here and still exits 0, so the count is the only signal that
    # separates it from a clean run.
    ledger = _ledger(fixture_corpus)

    assert ledger.rows_seen == 1
    assert ledger.no_snapshot == 1
    assert ledger.anchored == 0
    assert ledger.refused == 0


def test_the_ledger_reads_the_tail_and_the_scope_split(
    fixture_corpus: FixtureCorpus,
) -> None:
    _seed_live(
        fixture_corpus,
        [
            ("2026-06-22", _APPLICATION_SUBMITTED),
            ("2026-06-22", "Response to application (26A11) requested, due July 2, 2026."),
            ("2026-06-22", _SAME_DAY_DENIAL),
        ],
    )

    ledger = _ledger(fixture_corpus)

    assert ledger.no_snapshot == 0
    assert ledger.anchored == 1
    assert ledger.refused == 0
    # The fixture's application is substantive, so it is a row the matrix can
    # actually mint a cell for — the denominator every operational rate uses.
    assert ledger.scope_rows == 1
    assert ledger.kind_counts == {"substantive": 1}
    assert ledger.scope_anchored == 1
    # Two same-day entries sit after the opening entry, one of them the denial.
    assert ledger.tail_rows == 1
    assert ledger.tail_entries == 2
    assert ledger.tail_carries_disposition == 1
    assert ledger.scope_tail_entries == 2
    assert ledger.scope_tail_carries_disposition == 1
    # The response request was in that tail, so its increment claim moves from
    # vacuously masked to resolvable.
    assert ledger.response_requested_unmasked == 1


def test_the_ledger_separates_a_stale_stamp_from_an_unanchorable_docket(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The two refusal causes are different findings and the split is what makes
    # the headline readable: a stamp that disagrees with the docket is corpus
    # convergence state, while a docket naming no submission entry is a property
    # of the case.
    _seed_live(
        fixture_corpus,
        [
            ("2026-06-20", _APPLICATION_SUBMITTED),
            ("2026-06-22", _SAME_DAY_DENIAL),
        ],
    )

    ledger = _ledger(fixture_corpus)

    # `opened_at` is 2026-06-22; the submission entry is dated 2026-06-20.
    assert ledger.refused == 1
    assert ledger.refused_stale_stamp == 1
    assert ledger.refused_no_submission_entry == 0
    assert ledger.anchored == 0


def test_a_docket_naming_no_submission_entry_is_the_other_refusal(
    fixture_corpus: FixtureCorpus,
) -> None:
    _seed_live(
        fixture_corpus,
        [
            ("2026-06-22", "Motion for leave to proceed in forma pauperis filed."),
            ("2026-06-22", _SAME_DAY_DENIAL),
        ],
    )

    ledger = _ledger(fixture_corpus)

    assert ledger.refused == 1
    assert ledger.refused_no_submission_entry == 1
    assert ledger.refused_stale_stamp == 0


def test_the_same_day_read_anchors_on_the_docket_not_the_stamp(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A stale-stamp refusal IS the finding that the stamp names no submission
    # entry, so reading "disposed of on its arrival day" against the stamp would
    # answer a question about a day the application did not arrive on. Here the
    # docket arrived and was denied on 06-20, while the stamp says 06-22: the
    # row refuses, and the same-day flag must still be true.
    _seed_live(
        fixture_corpus,
        [
            ("2026-06-20", _APPLICATION_SUBMITTED),
            ("2026-06-20", _SAME_DAY_DENIAL),
        ],
    )

    ledger = _ledger(fixture_corpus)

    assert ledger.refused_stale_stamp == 1
    assert ledger.refused_same_day_disposition == 1
    assert [row.same_day_disposition for row in ledger.rows] == [True]


# --- the evaluate-only opinion slot -------------------------------------------
#
# The majority opinion is the one provisioned input that postdates every predict
# moment by construction. These pin the two things that keep it out of a predict
# cell: it is written by a command the predict lane never invokes, and the
# provisioner the predict lane *does* invoke writes nothing under `record/opinion/`
# even on a case whose corpus row carries a body.


def _opinion(fixture_corpus: FixtureCorpus, court: str, docket: int) -> CasePaths:
    return CasePaths(fixture_corpus.data_root, court, docket)


def test_provision_opinion_stages_the_body_with_its_digest(
    fixture_corpus: FixtureCorpus,
) -> None:
    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 0, result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    body = "The panel reverses the summary judgment and remands for trial.\n"
    assert paths.opinion_text.read_text() == body
    manifest = json.loads(paths.opinion_manifest.read_text())
    assert manifest["case_id"] == "ca9/101"
    assert manifest["has_opinion"] is True
    assert manifest["length"] == len(body)
    assert manifest["sha256"] == hashlib.sha256(body.encode("utf-8")).hexdigest()


def test_the_staged_manifest_cites_what_the_corpus_row_carries(
    fixture_corpus: FixtureCorpus,
) -> None:
    """A citation a grader can read, built from the row rather than restated."""
    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 0, result.output
    source = json.loads(_opinion(fixture_corpus, "ca9", 101).opinion_manifest.read_text())["source"]
    assert source["court"] == "ca9"
    assert source["docket_id"] == 101
    assert source["case_name"] == "Alvarez v. Northwest Logistics"
    assert source["date_decided"] == "2023-09-18"
    assert source["citations"] == ["410 U.S. 113", "347 U.S. 483"]
    assert source["precedential_status"] == "Published"


def test_a_case_with_no_opinion_writes_nothing_and_exits_clean(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The ordinary state on most cases, so a workflow step may run unconditionally."""
    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "103"])

    assert result.exit_code == 0, result.output
    assert "no stored opinion of the Court and no linked opinion" in result.output
    paths = _opinion(fixture_corpus, "ca9", 103)
    assert not paths.opinion_dir.exists()
    assert not paths.opinion_manifest.exists()


def test_a_case_the_corpus_does_not_hold_is_a_different_answer(
    fixture_corpus: FixtureCorpus,
) -> None:
    """Wrong coordinates, not an un-enriched case — so it fails rather than reports."""
    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "99999"])

    assert result.exit_code == 1
    assert "No corpus row" in result.output


def test_the_predict_provisioner_never_writes_the_opinion_slot(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The slot is out of the predict lane's reach because that lane never writes it."""
    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "ca9", "--docket", "101", "--mode", "forward"],
    )

    assert result.exit_code == 0, result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    # The case carries a body and a full provisioning run just completed; the
    # snapshot and documents landed, and the opinion slot did not.
    assert paths.record.exists()
    assert not paths.opinion_dir.exists()


def test_the_staged_body_never_lands_among_the_filed_documents(
    fixture_corpus: FixtureCorpus,
) -> None:
    """`documents_before` is the only cut over that tree, and an opinion has no date to cut at."""
    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 0, result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert not paths.documents_dir.exists()
    assert paths.opinion_dir.is_dir()
    assert paths.opinion_text.parent == paths.opinion_dir


def test_the_slot_lives_under_the_gitignored_record_tree(
    fixture_corpus: FixtureCorpus,
) -> None:
    """Everything under `record/` is gitignored wholesale; the slot inherits that."""
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert paths.opinion_dir.parent == paths.record
    assert paths.opinion_text.parent == paths.opinion_dir
    assert paths.opinion_manifest.parent == paths.opinion_dir


def test_an_unusable_body_stages_nothing_and_warns(
    fixture_corpus: FixtureCorpus, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The bit says a body exists and the estate hands none over — the split-store
    degradation the slot's design turns on, and the grade it leaves is correct."""
    monkeypatch.setenv("FEDCOURTS_CORPUS_SPLIT", "1")
    casestore.set_active_transport(casestore.InMemoryObjectTransport())
    # The split-mode blob shape: the presence bit is retained, the heavy column
    # is not, and this case was never mirrored into the store.
    with corpus.connect(fixture_corpus.db_path) as conn:
        conn.execute("UPDATE cases SET opinion_text = NULL WHERE case_id = ?", ("ca9/101",))
        conn.commit()

    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 0, result.output
    assert "no usable body was readable" in result.output
    assert not _opinion(fixture_corpus, "ca9", 101).opinion_dir.exists()


def test_a_whitespace_only_body_is_no_body(
    fixture_corpus: FixtureCorpus, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ "Present but blank" must not read as "text present" — the rule the documents
    manifest applies to a scanned filing with no text layer."""
    monkeypatch.setattr(corpus, "opinion_body", lambda row: "   \n\t ")

    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 0, result.output
    assert "no usable body was readable" in result.output
    assert not _opinion(fixture_corpus, "ca9", 101).opinion_text.exists()


def test_a_run_that_stages_nothing_clears_a_stale_slot(fixture_corpus: FixtureCorpus) -> None:
    """The slot's absence is the signal, so it must survive a re-provision: a stale
    body left in place would be read as this cell's own."""
    staged = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])
    assert staged.exit_code == 0, staged.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert paths.opinion_text.exists()

    # The row loses its opinion (a repair pass, a re-seeded corpus), and the next
    # provisioning run over the same tree must take the body with it.
    with corpus.connect(fixture_corpus.db_path) as conn:
        conn.execute(
            "UPDATE cases SET has_opinion = 0, opinion_text = NULL WHERE case_id = ?", ("ca9/101",)
        )
        conn.commit()
    again = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert again.exit_code == 0, again.output
    assert not paths.opinion_dir.exists()


# --- the pilot round's writings ----------------------------------------------------
#
# Every writing of a decided case, staged from the per-opinion record's stored texts
# only when a pilot round asks for it, and only where the object is the one its
# pointer row pins.


def _decision(
    case_id: str | None, dockets: list[str], *, listing: str = "12"
) -> opinion_record.OpinionDocumentReading:
    lead = opinion_record.OpinionEntry(
        position=1,
        kind=WritingKind.opinion_of_the_court,
        author="Kagan",
        header="JUSTICE KAGAN delivered the opinion of the Court.",
        words=6,
        footnote_words=2,
        text="The judgment is reversed and remanded.",
        footnotes="See below.",
    )
    dissent = opinion_record.OpinionEntry(
        position=2,
        kind=WritingKind.dissent,
        author="Alito",
        header="JUSTICE ALITO, dissenting.",
        words=3,
        footnote_words=0,
        text="I respectfully dissent.",
        footnotes="",
    )
    return opinion_record.OpinionDocumentReading(
        term=2025,
        listing_number=listing,
        docket=dockets[0],
        dockets=dockets,
        case_id=case_id,
        name="Alvarez v. Northwest Logistics",
        url="https://www.supremecourt.gov/opinions/25pdf/x.pdf",
        decided=date(2026, 6, 30),
        status="read",
        source_format="slip",
        lineup="scotus-syllabus/2",
        opinions=[lead, dissent],
    )


def _store_decision(
    fixture_corpus: FixtureCorpus, reading: opinion_record.OpinionDocumentReading
) -> casestore.InMemoryObjectTransport:
    store = casestore.InMemoryObjectTransport()
    casestore.set_active_transport(store)
    with corpus.connect(fixture_corpus.db_path) as conn:
        written = opinion_record.insert_opinions(
            conn,
            [(reading, entry) for entry in reading.opinions],
            [reading],
            [(reading, True)],
            store=store,
        )
    assert written == (2, 1, 1)
    return store


def _provision_writings() -> Result:
    return runner.invoke(
        app, ["provision-opinion", "--court", "ca9", "--docket", "101", "--writings"]
    )


def test_writings_are_staged_one_file_each_with_their_digests(
    fixture_corpus: FixtureCorpus,
) -> None:
    _store_decision(fixture_corpus, _decision("ca9/101", ["25-12"]))

    result = _provision_writings()

    assert result.exit_code == 0, result.output
    assert "writings (2 across 1 decision(s))" in result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    manifest = json.loads(paths.opinion_writings_manifest.read_text())
    assert manifest["case_id"] == "ca9/101"
    [decision] = manifest["decisions"]
    assert (decision["term"], decision["listing_number"]) == (2025, "12")
    assert decision["text_rule"] == "scotus-opinion-text/2"
    lead, dissent = decision["writings"]
    assert lead["file"] == "writings/OT2025-12/01-opinion-of-the-court.txt"
    assert dissent["file"] == "writings/OT2025-12/02-dissent.txt"
    lead_body = (paths.opinion_dir / lead["file"]).read_text()
    assert lead_body == "The judgment is reversed and remanded.\n\nFootnotes\n\nSee below.\n"
    assert (paths.opinion_dir / dissent["file"]).read_text() == "I respectfully dissent.\n"
    for writing in decision["writings"]:
        body = (paths.opinion_dir / writing["file"]).read_bytes()
        assert writing["sha256"] == hashlib.sha256(body).hexdigest()
        assert writing["length"] == len(body.decode("utf-8"))
    # The majority slot is staged beside it, as it is without the flag.
    assert paths.opinion_text.exists()


# --- the Court's own opinion in the majority slot -----------------------------------
#
# Where the per-opinion record stores the opinion that decided the case, the slot
# takes that writing, whatever the row links; the linked body is what is left for a
# case the record holds no such writing for.


def _plurality(case_id: str) -> opinion_record.OpinionDocumentReading:
    reading = _decision(case_id, ["25-12"])
    lead = reading.opinions[0].model_copy(update={"kind": WritingKind.plurality})
    return reading.model_copy(update={"opinions": [lead, reading.opinions[1]]})


def _set_merits_decided(fixture_corpus: FixtureCorpus, case_id: str, decided: date) -> None:
    with corpus.connect(fixture_corpus.db_path) as conn:
        row = corpus.get_row(conn, case_id)
        assert row is not None
        corpus.upsert_rows(
            conn,
            [row.model_copy(update={"merits_judgment": "reversed", "merits_decided": decided})],
        )


def test_the_courts_own_opinion_fills_the_majority_slot(fixture_corpus: FixtureCorpus) -> None:
    _store_decision(fixture_corpus, _decision("ca9/101", ["25-12"]))

    result = _provision_writings()

    assert result.exit_code == 0, result.output
    assert "from the Court's own document (OT2025 listing 12" in result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    body = "The judgment is reversed and remanded.\n\nFootnotes\n\nSee below.\n"
    assert paths.opinion_text.read_text() == body
    # The same bytes as the writing's own file, so one digest names both.
    lead = paths.opinion_writings_dir / "OT2025-12" / "01-opinion-of-the-court.txt"
    assert lead.read_text() == body
    manifest = json.loads(paths.opinion_manifest.read_text())
    assert manifest["has_opinion"] is True
    assert manifest["sha256"] == hashlib.sha256(body.encode("utf-8")).hexdigest()
    assert manifest["length"] == len(body)
    source = manifest["source"]
    assert source["origin"] == "supreme-court-opinions-listing"
    assert (source["term"], source["listing_number"]) == (2025, "12")
    assert source["document_url"] == "https://www.supremecourt.gov/opinions/25pdf/x.pdf"
    assert source["date_decided"] == "2026-06-30"
    assert source["text_rule"] == "scotus-opinion-text/2"
    assert source["writing"] == {
        "position": 1,
        "kind": "opinion-of-the-court",
        "author": "Kagan",
    }
    with corpus.connect(fixture_corpus.db_path) as conn:
        [(digest,)] = conn.execute("SELECT digest FROM opinion_texts").fetchall()
    assert source["object_digest"] == digest


def test_the_courts_own_opinion_fills_the_slot_of_a_case_with_no_linked_body(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The case the slot was empty on: a row enrichment never gave a body."""
    _store_decision(fixture_corpus, _decision("ca9/103", ["25-12"]))

    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "103"])

    assert result.exit_code == 0, result.output
    paths = _opinion(fixture_corpus, "ca9", 103)
    assert paths.opinion_text.read_text().startswith("The judgment is reversed and remanded.")
    assert not paths.opinion_writings_dir.exists()


def test_a_plurality_lead_leaves_the_slot_to_the_linked_body(
    fixture_corpus: FixtureCorpus,
) -> None:
    _store_decision(fixture_corpus, _plurality("ca9/101"))

    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 0, result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert paths.opinion_text.read_text().startswith("The panel reverses")
    assert "origin" not in json.loads(paths.opinion_manifest.read_text())["source"]


def test_the_decision_is_the_one_the_row_dates_the_judgment_to(
    fixture_corpus: FixtureCorpus,
) -> None:
    first = _decision("ca9/103", ["25-12"])
    second = _decision("ca9/103", ["25-12"], listing="40").model_copy(
        update={"decided": date(2027, 1, 20)}
    )
    store = _store_decision(fixture_corpus, first)
    with corpus.connect(fixture_corpus.db_path) as conn:
        opinion_record.insert_opinions(
            conn,
            [(second, entry) for entry in second.opinions],
            [second],
            [(second, True)],
            store=store,
        )
    paths = _opinion(fixture_corpus, "ca9", 103)

    # Two decisions and no judgment date on the row: nothing tells them apart.
    undated = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "103"])
    assert undated.exit_code == 0, undated.output
    assert "nothing staged" in undated.output
    assert not paths.opinion_dir.exists()

    _set_merits_decided(fixture_corpus, "ca9/103", date(2027, 1, 20))
    dated = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "103"])
    assert dated.exit_code == 0, dated.output
    source = json.loads(paths.opinion_manifest.read_text())["source"]
    assert (source["listing_number"], source["date_decided"]) == ("40", "2027-01-20")

    # A judgment date no stored decision carries selects none.
    _set_merits_decided(fixture_corpus, "ca9/103", date(2027, 3, 3))
    other = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "103"])
    assert other.exit_code == 0, other.output
    assert not paths.opinion_dir.exists()


def test_the_presence_read_agrees_with_what_would_be_staged(
    fixture_corpus: FixtureCorpus,
) -> None:
    store = _store_decision(fixture_corpus, _decision("ca9/103", ["25-12"]))
    with corpus.connect(fixture_corpus.db_path) as conn:
        opinion_record.insert_opinions(
            conn,
            [(r, entry) for r in [_plurality("ca9/102")] for entry in r.opinions],
            [],
            [],
            store=store,
        )

        def present(case_id: str, decided: date | None) -> bool:
            return opinion_record.has_court_opinion(
                conn, case_id=case_id, docket_number=None, decided=decided
            )

        def staged(case_id: str, decided: date | None) -> bool:
            texts = opinion_record.case_texts(conn, store, case_id=case_id, docket_number=None)
            return opinion_record.court_opinion(texts, decided=decided) is not None

        for case_id, decided, expected in [
            ("ca9/103", None, True),
            ("ca9/103", date(2026, 6, 30), True),
            ("ca9/103", date(2026, 7, 1), False),
            ("ca9/102", None, False),
            ("ca9/999", None, False),
        ]:
            assert present(case_id, decided) is expected
            assert staged(case_id, decided) is expected


def test_a_stored_opinion_that_does_not_read_fails_an_otherwise_empty_slot(
    fixture_corpus: FixtureCorpus,
) -> None:
    """The record says the opinion is there, so an empty slot is a fault and not a mask."""
    _store_decision(fixture_corpus, _decision("ca9/103", ["25-12"]))
    casestore.set_active_transport(_RefusingStore())

    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "103"])

    assert result.exit_code == 3, result.output
    assert "stores the Court's opinion but it could not be read" in result.output
    assert not _opinion(fixture_corpus, "ca9", 103).opinion_dir.exists()


def test_a_stored_opinion_that_does_not_read_leaves_the_linked_body_and_says_so(
    fixture_corpus: FixtureCorpus,
) -> None:
    _store_decision(fixture_corpus, _decision("ca9/101", ["25-12"]))
    casestore.set_active_transport(_RefusingStore())

    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 0, result.output
    assert "stores the Court's opinion but it could not be read" in result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert paths.opinion_text.read_text().startswith("The panel reverses")


def test_a_decision_row_whose_date_does_not_read_is_no_decision(
    fixture_corpus: FixtureCorpus,
) -> None:
    _store_decision(fixture_corpus, _decision("ca9/103", ["25-12"]))
    with corpus.connect(fixture_corpus.db_path) as conn:
        conn.execute("UPDATE opinions SET decided = 'June 30'")
        conn.commit()
        assert not opinion_record.has_court_opinion(
            conn, case_id="ca9/103", docket_number=None, decided=None
        )


def test_a_consolidated_decision_reaches_a_case_by_its_docket_number(
    fixture_corpus: FixtureCorpus,
) -> None:
    """A consolidated decision's rows link the lead docket's case alone."""
    _store_decision(fixture_corpus, _decision("scotus/1", ["25-1", "25-7"]))

    with corpus.connect(fixture_corpus.db_path) as conn:
        found = opinion_record.case_texts(
            conn, casestore.active_transport(), case_id="scotus/2", docket_number="25-7"
        )

    assert [(t.text.term, t.text.listing_number) for t in found] == [(2025, "12")]


def test_a_lower_court_docket_number_never_reaches_a_decision(
    fixture_corpus: FixtureCorpus,
) -> None:
    """A circuit's docket numbers share the Court's shape, so only the link counts there."""
    with corpus.connect(fixture_corpus.db_path) as conn:
        row = corpus.get_row(conn, "ca9/101")
    assert row is not None and row.docket_number
    _store_decision(fixture_corpus, _decision("scotus/1", [row.docket_number]))

    result = _provision_writings()

    assert result.exit_code == 0, result.output
    assert "has no stored writings" in result.output


class _RefusingStore(casestore.InMemoryObjectTransport):
    def get(self, key: str) -> bytes | None:
        raise RuntimeError("throttled")


def test_an_unreadable_store_costs_the_writings_and_not_the_majority(
    fixture_corpus: FixtureCorpus,
) -> None:
    _store_decision(fixture_corpus, _decision("ca9/101", ["25-12"]))
    casestore.set_active_transport(_RefusingStore())

    result = _provision_writings()

    assert result.exit_code == 0, result.output
    assert "the stored writings could not be read (RuntimeError)" in result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert not paths.opinion_writings_dir.exists()
    assert paths.opinion_text.exists()


def test_a_listing_no_record_could_hold_costs_the_writings_and_not_the_majority(
    fixture_corpus: FixtureCorpus, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = opinion_record.opinion_text(_decision("ca9/101", ["25-12"], listing="../x"))
    stored = [opinion_record.StoredText(text=text, digest="0" * 64)]
    monkeypatch.setattr(opinion_record, "case_texts", lambda *a, **k: stored)

    result = _provision_writings()

    assert result.exit_code == 0, result.output
    assert "not a listing number" in result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert not paths.opinion_writings_dir.exists()
    assert paths.opinion_text.exists()


def test_another_cases_decision_is_not_staged(fixture_corpus: FixtureCorpus) -> None:
    _store_decision(fixture_corpus, _decision("scotus/1", ["25-1"]))

    result = _provision_writings()

    assert result.exit_code == 0, result.output
    assert "has no stored writings; none staged" in result.output
    assert not _opinion(fixture_corpus, "ca9", 101).opinion_writings_dir.exists()


def test_writings_are_staged_only_on_request(fixture_corpus: FixtureCorpus) -> None:
    """A registered evaluate cell's information set: the flag is a pilot round's alone."""
    _store_decision(fixture_corpus, _decision("ca9/101", ["25-12"]))

    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 0, result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert paths.opinion_text.exists()
    assert not paths.opinion_writings_dir.exists()
    assert not paths.opinion_writings_manifest.exists()


def test_an_object_that_does_not_match_its_pin_is_left_out(
    fixture_corpus: FixtureCorpus,
) -> None:
    store = _store_decision(fixture_corpus, _decision("ca9/101", ["25-12"]))
    with corpus.connect(fixture_corpus.db_path) as conn:
        [(key,)] = conn.execute("SELECT object_key FROM opinion_texts").fetchall()
    store.put(key, b'{"forged": true}')

    result = _provision_writings()

    assert result.exit_code == 0, result.output
    assert "has no stored writings" in result.output
    assert not _opinion(fixture_corpus, "ca9", 101).opinion_writings_dir.exists()


def test_a_stale_writings_tree_is_cleared_on_reprovision(fixture_corpus: FixtureCorpus) -> None:
    _store_decision(fixture_corpus, _decision("ca9/101", ["25-12"]))
    assert _provision_writings().exit_code == 0
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert paths.opinion_writings_dir.is_dir()

    again = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert again.exit_code == 0, again.output
    assert not paths.opinion_writings_dir.exists()
    assert not paths.opinion_writings_manifest.exists()


def test_the_predict_provisioner_clears_staged_writings(fixture_corpus: FixtureCorpus) -> None:
    _store_decision(fixture_corpus, _decision("ca9/101", ["25-12"]))
    assert _provision_writings().exit_code == 0

    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "ca9", "--docket", "101", "--mode", "forward"],
    )

    assert result.exit_code == 0, result.output
    paths = _opinion(fixture_corpus, "ca9", 101)
    assert not paths.opinion_writings_dir.exists()
    assert not paths.opinion_dir.exists()


def test_a_listing_number_no_record_could_hold_is_refused(tmp_path: Path) -> None:
    paths = CasePaths(tmp_path, "ca9", 101)
    reading = _decision("ca9/101", ["25-12"], listing="../x")
    text = opinion_record.opinion_text(reading)
    stored = [opinion_record.StoredText(text=text, digest="0" * 64)]

    with pytest.raises(ValueError, match="not a listing number"):
        stage_writings(paths, "ca9/101", stored)
    assert not paths.opinion_dir.exists()


@pytest.mark.parametrize("backend", ["service", "casestore"])
def test_a_rowless_backend_is_refused_by_name(
    fixture_corpus: FixtureCorpus, monkeypatch: pytest.MonkeyPatch, backend: str
) -> None:
    """Reachable from the ambient setting alone — every cell's agent steps export the
    service backend — so it must refuse rather than surface as a wrong-coordinates exit."""
    monkeypatch.setenv("FEDCOURTS_CORPUS_BACKEND", backend)

    result = runner.invoke(app, ["provision-opinion", "--court", "ca9", "--docket", "101"])

    assert result.exit_code == 2, result.output
    assert "serves no corpus rows" in result.output


# The petitioner-side counsel block the contact scrub reads, in its two shapes.
# Upstream serves a self-represented party as its own attorney; there is no
# `pro se` string anywhere in the docket JSON.
_PRO_SE_DOCKET: dict[str, Any] = {
    "id": 305,
    "docket_number": "25-1222",
    "Petitioner": [{"PartyName": "Jane Doe", "Attorney": "Jane Doe"}],
    "docket_entries": [{"id": 1, "description": "Petition for writ of certiorari filed."}],
}
_REPRESENTED_DOCKET: dict[str, Any] = {
    "id": 305,
    "docket_number": "25-1223",
    "Petitioner": [{"PartyName": "Cascade School District", "Attorney": "Kannon K. Shanmugam"}],
    "docket_entries": [{"id": 1, "description": "Petition for writ of certiorari filed."}],
}

# A signature block of the shape the scrub exists for, and one line of the
# petition's own prose that must survive it intact.
_SIGNED_IN_PERSON = (
    "The question presented arises under 28 U.S.C. 1254(1).\n"
    + "See Brady v. Maryland, 373 U.S. 83 (1963).\n"
    + "Respectfully submitted,\n"
    + "Jane Doe, Petitioner Pro Se\n"
    + "1234 Maple Street, Apt. 4B\n"
    + "(713) 555-0147\n"
    + "jane.doe@example.com\n"
)


def _seed_petition(fixture_corpus: FixtureCorpus, text: str) -> None:
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="petition",
                    url="https://example/petition.pdf",
                    entry_date="2026-07-01",
                    fetched_at=date(2026, 7, 2),
                    text=text,
                )
            ],
        )


def _documents_manifest(fixture_corpus: FixtureCorpus) -> dict[str, dict[str, Any]]:
    manifest: list[dict[str, Any]] = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 305).documents_manifest.read_text()
    )
    return {entry["kind"]: entry for entry in manifest}


def test_a_pro_se_dockets_staged_text_is_scrubbed_of_contact_details(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The republication concern: a cell's prose lands in the public ledger, and
    # a filing signed in person carries its signer's own address, telephone and
    # email in the caption and the signature block.
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _PRO_SE_DOCKET)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    staged = CasePaths(fixture_corpus.data_root, "scotus", 305).document("petition").read_text()
    assert "jane.doe@example.com" not in staged
    assert "(713) 555-0147" not in staged
    assert "1234 Maple Street" not in staged
    # The document's structure and its legal prose survive: only the details go.
    assert "Jane Doe, Petitioner Pro Se" in staged
    assert "28 U.S.C. 1254(1)" in staged
    assert "Brady v. Maryland, 373 U.S. 83 (1963)" in staged
    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrubbed"] is True
    assert entry["contact_replacements"] == 3
    # The docket serves no contact values to key on, so the shape pass alone ran
    # — and the manifest says so rather than letting `true` read as complete.
    assert entry["contact_scrub_passes"] == ["shape"]


def test_a_scrub_leaving_a_contact_shape_on_the_opening_is_not_recorded_as_a_pass(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The scrub ran, but the caption still carries a telephone number in a
    # spelling no shape withholds (slash-separated, synthetic). The manifest must
    # not state a pass the text does not bear out: `contact_scrubbed` is false,
    # the residual count says why, the passes still name what ran, and the run
    # log carries the count — never the value.
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _PRO_SE_DOCKET)
    _seed_petition(
        fixture_corpus,
        "Jane Doe, Petitioner Pro Se\n1234 Maple Street\n713/555/0147\n\nQUESTION PRESENTED\n",
    )

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrubbed"] is False
    assert entry["contact_replacements"] == 1
    assert entry["contact_residuals"] == 1
    assert entry["contact_scrub_passes"] == ["shape"]
    assert (
        "1 contact-shaped residual(s) left on the opening or closing of 1 document(s)"
        in result.output
    )
    assert "713/555/0147" not in result.output


def test_a_clean_scrub_records_no_residual(fixture_corpus: FixtureCorpus) -> None:
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _PRO_SE_DOCKET)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrubbed"] is True
    assert entry["contact_residuals"] == 0
    assert "residual" not in result.output


def test_the_filers_own_values_key_a_second_pass_that_reaches_fragmented_spellings(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A scanned petition sets its signer's address with the blanks and line
    # breaks OCR leaves: an initial split off the local part, a blank before the
    # sign, the domain broken after its dot. The shape pass cannot take the line
    # break; the docket's own copy of the filer's values can, and the manifest
    # records that both passes ran.
    payload = {
        **_PRO_SE_DOCKET,
        "Petitioner": [
            {
                "PartyName": "Jane Doe",
                "Attorney": "Jane Doe",
                "Email": "jdoe.petitioner@example.com",
                "Phone": "(713) 555-0147",
                "Address": "Coffield Unit, 2661 FM 2054",
            }
        ],
    }
    scanned = (
        "See Brady v. Maryland, 373 U.S. @ 87 (1963).\n"
        + "Respectfully submitted,\n"
        + "Jane Doe, Petitioner Pro Se\n"
        + "Coffield Unit\n"
        + "2661 FM 2054\n"
        + "(713) 555 0147\n"
        + "j doe.petitioner @example.\n"
        + "com\n"
    )
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _seed_petition(fixture_corpus, scanned)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    staged = CasePaths(fixture_corpus.data_root, "scotus", 305).document("petition").read_text()
    assert "petitioner @example" not in staged
    assert "Coffield Unit" not in staged
    assert "555 0147" not in staged
    # The pin cite written with the same sign survives, and so does every line.
    assert "373 U.S. @ 87 (1963)" in staged
    assert staged.count("\n") == scanned.count("\n")
    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrub_passes"] == ["value", "shape"]
    assert entry["contact_replacements"] == 3
    assert "passes: value+shape" in result.output


def test_the_scrub_does_not_reach_the_corpus_row_or_the_stored_text(
    fixture_corpus: FixtureCorpus,
) -> None:
    # Only the staged copy is scrubbed. The corpus keeps the filing as filed —
    # the source of record for every later read — and the scrub is a property of
    # what provisioning writes, not of what was stored.
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _PRO_SE_DOCKET)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    assert _provision_cell().exit_code == 0

    with corpus.connect(fixture_corpus.db_path) as conn:
        stored = {doc.kind: doc.text for doc in corpus.documents_for_case(conn, "scotus/305")}
    assert stored["petition"] == _SIGNED_IN_PERSON


def test_a_represented_dockets_staged_text_is_left_alone(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The docket names counsel for the petitioner, so what the filing carries is
    # a firm's professional contact details — not the concern, and withholding
    # them would change what every represented cell reads for nothing.
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _REPRESENTED_DOCKET)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    staged = CasePaths(fixture_corpus.data_root, "scotus", 305).document("petition").read_text()
    assert "jane.doe@example.com" in staged
    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrubbed"] is False
    assert entry["contact_replacements"] == 0
    assert entry["contact_scrub_passes"] == []


def test_a_court_docket_withholding_the_petitioner_block_is_shape_scrubbed(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The Court serves a pseudonymous self-represented petitioner's docket with
    # the respondent's counsel list and no petitioner key at all. The petition
    # is still the filer's own, signed in person: the shape pass runs over it,
    # and the staged snapshot — which has no petitioner block to withhold —
    # keeps the respondent's counsel block as served.
    payload: dict[str, Any] = {
        "CaseNumber": "25-1300 ",
        "PetitionerTitle": "Jane Doe, Petitioner",
        "RespondentTitle": "Agency Roe, Respondent",
        "AttorneyHeaderRespondent": "Attorneys for Respondent",
        "Respondent": [
            {
                "PartyName": "Agency Roe",
                "Attorney": "D. John Sauer",
                "Phone": "202-514-2217",
                "Email": "SupremeCtBriefs@example.gov",
            }
        ],
        "ProceedingsandOrder": [
            {"Date": "Jul 01 2026", "Text": "Petition for a writ of certiorari filed."}
        ],
    }
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    result = _provision_cell("--no-moment-cutoff")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    staged = paths.document("petition").read_text()
    assert "jane.doe@example.com" not in staged
    assert "(713) 555-0147" not in staged
    assert "1234 Maple Street" not in staged
    assert "Brady v. Maryland, 373 U.S. 83 (1963)" in staged
    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrubbed"] is True
    assert entry["contact_replacements"] == 3
    assert entry["contact_scrub_passes"] == ["shape"]
    staged_payload = json.loads(paths.snapshot("2026-07-20").read_text())
    assert "Petitioner" not in staged_payload
    assert staged_payload["Respondent"] == payload["Respondent"]
    assert "snapshot contact scrub: 0 value(s) withheld on 0 petitioner-side block(s)" in (
        result.output
    )
    assert "no attorney named for the petitioner; passes: shape only" in result.output


def test_a_withheld_petitioner_block_is_still_read_on_a_truncated_placement(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The trigger reads the placed payload, so a moment cut must keep the keys
    # the withheld-block reading tests: a reconstructed docket that dropped
    # `ProceedingsandOrder` would silently switch the scrub off.
    _seed_merits_event(fixture_corpus)
    payload: dict[str, Any] = {
        "CaseNumber": "25-1300 ",
        "AttorneyHeaderRespondent": "Attorneys for Respondent",
        "Respondent": [{"PartyName": "Agency Roe", "Attorney": "D. John Sauer"}],
        "ProceedingsandOrder": [
            {"Date": "Nov 01 2025", "Text": "Petition for a writ of certiorari filed."},
            {"Date": "Jan 15 2026", "Text": "Petition GRANTED."},
            {"Date": "Mar 02 2026", "Text": "Brief of petitioner filed."},
        ],
    }
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _drop_snapshots_before(fixture_corpus, _GRANT_CUTOFF)
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="petition",
                    url="https://example/petition.pdf",
                    entry_date="2025-11-01",
                    fetched_at=date(2025, 11, 2),
                    text=_SIGNED_IN_PERSON,
                )
            ],
        )

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    assert _context(fixture_corpus)["snapshot_provenance"] == "truncated"
    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrubbed"] is True
    assert entry["contact_scrub_passes"] == ["shape"]
    staged = CasePaths(fixture_corpus.data_root, "scotus", 305).document("petition").read_text()
    assert "jane.doe@example.com" not in staged


def test_a_scrubbed_document_with_nothing_to_withhold_still_says_it_was_scrubbed(
    fixture_corpus: FixtureCorpus,
) -> None:
    # `contact_scrubbed` names what provisioning did, and the count what it
    # found. A cell reading `true, 0` knows the text it holds was passed through
    # the scrub and carried nothing — a different statement from a document the
    # scrub never saw.
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _PRO_SE_DOCKET)
    _seed_petition(fixture_corpus, "QUESTION PRESENTED\n\nWhether the court of appeals erred.\n")

    assert _provision_cell().exit_code == 0

    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrubbed"] is True
    assert entry["contact_replacements"] == 0
    assert entry["empty_text"] is False


def test_a_pro_se_dockets_staged_snapshot_withholds_the_filers_contact_keys(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The staged snapshot is the other half of what a cell can quote: its
    # petitioner-side block carries the filer's own contact details as labelled
    # keys. They are withheld on the staged copy; the party name, the attorney
    # field and the register number's presence survive, and the corpus row
    # keeps the payload as served.
    payload = {
        **_PRO_SE_DOCKET,
        "Petitioner": [
            {
                "PartyName": "Jane Doe",
                "Attorney": "Jane Doe",
                "Address": "1234 Maple Street",
                "City": "Houston",
                "State": "TX",
                "Zip": "77002",
                "Phone": "713-555-0147",
                "Email": "jane.doe@example.com",
                "PrisonerId": "#01234567",
            }
        ],
    }
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    staged_payload = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-20").read_text()
    )
    block = staged_payload["Petitioner"][0]
    for key in ("Address", "City", "Zip", "Phone", "Email"):
        assert block[key] == "[contact detail withheld]"
    assert block["PrisonerId"] == "[register number withheld]"
    assert block["PartyName"] == "Jane Doe"
    assert block["Attorney"] == "Jane Doe"
    assert block["State"] == "TX"
    for value in (
        "1234 Maple Street",
        "Houston",
        "77002",
        "713-555-0147",
        "jane.doe@example.com",
        "#01234567",
    ):
        assert value not in json.dumps(staged_payload)
    # Counts only in the public run log, never a value.
    assert "snapshot contact scrub: 6 value(s) withheld on 1 petitioner-side block(s)" in (
        result.output
    )
    assert "jane.doe@example.com" not in result.output
    with corpus.connect(fixture_corpus.db_path) as conn:
        stored = corpus.latest_snapshot(conn, "scotus/305")
    assert stored is not None
    assert stored[1]["Petitioner"][0]["Email"] == "jane.doe@example.com"


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        # Self-represented, but the block serves no contact value: the scrub
        # ran and withheld nothing, which is not the same record as never ran.
        (_PRO_SE_DOCKET, {"sides": ["Petitioner"], "blocks": 0, "fields": 0}),
        (_REPRESENTED_DOCKET, {"sides": [], "blocks": 0, "fields": 0}),
    ],
)
def test_the_context_says_whether_the_snapshot_scrub_ran(
    fixture_corpus: FixtureCorpus, payload: dict[str, Any], expected: dict[str, Any]
) -> None:
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    assert _context(fixture_corpus)["snapshot_contact_scrub"] == expected


def test_the_value_pass_keys_on_the_payload_as_served_not_the_scrubbed_snapshot(
    fixture_corpus: FixtureCorpus,
) -> None:
    # Both scrubs on one pro se docket. The staged snapshot's contact keys are
    # withheld, and the document value pass must still key on the values as the
    # docket served them. Each detail in the petition is spelled so only the
    # value pass reaches it — an email broken after its dot, a digits-only
    # telephone number, a prison-unit address over two lines — so a value pass
    # handed the scrubbed copy (whose keys hold only the placeholder, below
    # every value floor) would leave all three and report `["shape"]`.
    payload = {
        **_PRO_SE_DOCKET,
        "Petitioner": [
            {
                "PartyName": "Jane Doe",
                "Attorney": "Jane Doe",
                "Email": "jdoe.petitioner@example.com",
                "Phone": "(936) 555-0147",
                "Address": "Coffield Unit, 2661 FM 2054",
                "City": "Tennessee Colony",
                "State": "TX",
                "Zip": "75884",
                "PrisonerId": "#01234567",
            }
        ],
    }
    petition = (
        "The question presented arises under 28 U.S.C. 1254(1).\n"
        + "Respectfully submitted,\n"
        + "Jane Doe, Petitioner Pro Se\n"
        + "Coffield Unit\n"
        + "2661 FM 2054\n"
        + "Tel. 9365550147\n"
        + "E-mail: jdoe.petitioner@example.\n"
        + "com\n"
    )
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _seed_petition(fixture_corpus, petition)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    block = json.loads(paths.snapshot("2026-07-20").read_text())["Petitioner"][0]
    assert block["Email"] == "[contact detail withheld]"
    assert block["Address"] == "[contact detail withheld]"
    assert block["PrisonerId"] == "[register number withheld]"
    # The context records what the snapshot scrub withheld: five contact keys
    # and the register number, on the one block it keyed on.
    assert _context(fixture_corpus)["snapshot_contact_scrub"] == {
        "sides": ["Petitioner"],
        "blocks": 1,
        "fields": 6,
    }
    staged = paths.document("petition").read_text()
    assert "jdoe.petitioner" not in staged
    assert "9365550147" not in staged
    assert "Coffield Unit" not in staged
    assert "2661 FM 2054" not in staged
    assert "28 U.S.C. 1254(1)" in staged
    assert staged.count("\n") == petition.count("\n")
    entry = _documents_manifest(fixture_corpus)["petition"]
    assert entry["contact_scrub_passes"] == ["value", "shape"]
    assert entry["contact_replacements"] == 3
    assert "passes: value+shape" in result.output
    assert "snapshot contact scrub: 6 value(s) withheld on 1 petitioner-side block(s)" in (
        result.output
    )


def test_a_represented_dockets_staged_snapshot_is_the_payload_as_served(
    fixture_corpus: FixtureCorpus,
) -> None:
    payload = {
        **_REPRESENTED_DOCKET,
        "Petitioner": [
            {
                **_REPRESENTED_DOCKET["Petitioner"][0],
                "Address": "1000 Maine Avenue SW",
                "Phone": "202-555-0100",
            }
        ],
    }
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    staged_payload = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 305).snapshot("2026-07-20").read_text()
    )
    assert staged_payload["Petitioner"][0]["Address"] == "1000 Maine Avenue SW"
    assert "snapshot contact scrub" not in result.output


def test_a_self_represented_respondent_is_scrubbed_on_a_counselled_petition(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The respondent side gets both scrubs on the same reading the petitioner
    # side does. Here the petitioner is counselled and the respondent files in
    # person: the respondent's block is withheld in the staged snapshot, the
    # petitioner's counsel block stays as served, and the value pass keys on the
    # respondent's own values — each spelled in the opposition so only that
    # pass reaches it — and not on the counselled side's, whose run-together
    # number (a shape the shape pass never reads) survives in the petition.
    payload = {
        **_REPRESENTED_DOCKET,
        "Petitioner": [
            {
                **_REPRESENTED_DOCKET["Petitioner"][0],
                "Address": "1000 Maine Avenue SW",
                "Phone": "202-555-0100",
                "Email": "ks@firm.example.com",
            }
        ],
        "Respondent": [
            {
                "PartyName": "Richard Roe",
                "Attorney": "Richard Roe",
                "Email": "rroe.respondent@example.com",
                "Phone": "(936) 555-0199",
                "Address": "Route 2, 4417 County Road 12",
                "City": "Tennessee Colony",
                "State": "TX",
                "Zip": "75884",
            }
        ],
    }
    opposition = (
        "Respondent opposes the petition.\n"
        + "Richard Roe, Respondent Pro Se\n"
        + "Route 2\n"
        + "4417 County Road 12\n"
        + "Tel. 9365550199\n"
        + "E-mail: rroe.respondent@example.\n"
        + "com\n"
    )
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="petition",
                    url="https://example/petition.pdf",
                    entry_date="2026-07-01",
                    fetched_at=date(2026, 7, 2),
                    text="Counsel of Record\nTel. 2025550100\n",
                ),
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="brief-in-opposition",
                    url="https://example/bio.pdf",
                    entry_date="2026-07-10",
                    fetched_at=date(2026, 7, 11),
                    text=opposition,
                ),
            ],
        )

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    staged_payload = json.loads(paths.snapshot("2026-07-20").read_text())
    respondent = staged_payload["Respondent"][0]
    for key in ("Address", "City", "Zip", "Phone", "Email"):
        assert respondent[key] == "[contact detail withheld]"
    assert respondent["PartyName"] == "Richard Roe"
    assert respondent["State"] == "TX"
    assert staged_payload["Petitioner"] == payload["Petitioner"]
    staged = paths.document("brief-in-opposition").read_text()
    assert "rroe.respondent" not in staged
    assert "9365550199" not in staged
    assert "4417 County Road 12" not in staged
    assert "Respondent opposes the petition." in staged
    assert staged.count("\n") == opposition.count("\n")
    assert "2025550100" in paths.document("petition").read_text()
    manifest = _documents_manifest(fixture_corpus)
    assert manifest["brief-in-opposition"]["contact_scrub_passes"] == ["value", "shape"]
    assert manifest["petition"]["contact_scrubbed"] is True
    assert "snapshot contact scrub: 5 value(s) withheld on 1 respondent-side block(s)" in (
        result.output
    )
    assert "(no attorney named for the respondent; passes: value+shape)" in result.output
    assert "rroe.respondent@example.com" not in result.output


def test_both_sides_self_represented_are_named_in_both_echoes(
    fixture_corpus: FixtureCorpus,
) -> None:
    payload = {
        **_PRO_SE_DOCKET,
        "Petitioner": [{**_PRO_SE_DOCKET["Petitioner"][0], "Email": "jane.doe@example.com"}],
        "Respondent": [
            {"PartyName": "Richard Roe", "Attorney": "Richard Roe", "Phone": "(936) 555-0199"}
        ],
    }
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    assert (
        "snapshot contact scrub: 2 value(s) withheld on 2 petitioner/respondent-side block(s)"
        in result.output
    )
    assert "(no attorney named for the petitioner/respondent; passes: value+shape)" in (
        result.output
    )


def test_a_self_represented_amicus_is_scrubbed_on_a_counselled_docket(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A counselled petition with two amici on the `Other` list: one filing in
    # its own name, whose block is withheld and whose values key the value pass,
    # and a represented organisation whose `PrisonerId` holds free text — not a
    # register number, so it stays as served. Both echoes name the list
    # `amicus`. (That the organisation is not keyed on is pinned at unit level.)
    scholar = {
        "PartyName": "Jane Scholar",
        "Attorney": "Jane Q. Scholar",
        "Title": "Example University School of Law",
        "Email": "jscholar@law.example.edu",
        "Phone": "(555) 555-0142",
        "Address": "100 Campus Drive",
        "City": "Springfield",
        "State": "IL",
        "Zip": "62701",
    }
    organisation = {
        "PartyName": "Example Association for Liberty",
        "Attorney": "Ann B. Advocate",
        "PrisonerId": "1234 Sample Drive, Suite 000-000",
        "Email": "advocate@firm.example.com",
        "Phone": "(555) 555-0177",
    }
    payload = {**_REPRESENTED_DOCKET, "Other": [organisation, scholar]}
    # The counselled petition, with the amicus's own details planted in it: the
    # value pass alone runs, so the amicus's values go and the firm's address
    # and telephone number, which only the shape pass would take, survive.
    petition = (
        "Counsel of Record\n"
        + "1000 Maine Avenue SW\n"
        + "(202) 555-0100\n"
        + "See also amicus Jane Scholar, jscholar@law.example.\n"
        + "edu, Tel. 5555550142\n"
    )
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _seed_petition(fixture_corpus, petition)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    staged_payload = json.loads(paths.snapshot("2026-07-20").read_text())
    staged_scholar = staged_payload["Other"][1]
    for key in ("Title", "Email", "Phone", "Address", "City", "Zip"):
        assert staged_scholar[key] == "[contact detail withheld]"
    assert staged_scholar["PartyName"] == "Jane Scholar"
    assert staged_payload["Other"][0] == organisation
    assert staged_payload["Petitioner"] == payload["Petitioner"]
    staged = paths.document("petition").read_text()
    assert "jscholar" not in staged
    assert "5555550142" not in staged
    assert "1000 Maine Avenue SW" in staged
    assert "(202) 555-0100" in staged
    assert staged.count("\n") == petition.count("\n")
    manifest = _documents_manifest(fixture_corpus)
    assert manifest["petition"]["contact_scrubbed"] is True
    assert manifest["petition"]["contact_scrub_passes"] == ["value"]
    assert manifest["petition"]["contact_replacements"] == 2
    assert "snapshot contact scrub: 6 value(s) withheld on 1 amicus-side block(s)" in (
        result.output
    )
    assert "(no attorney named for the amicus; passes: value)" in result.output
    assert "jscholar@law.example.edu" not in result.output


def test_an_amicus_with_no_keyable_value_leaves_the_documents_as_filed(
    fixture_corpus: FixtureCorpus,
) -> None:
    # Value only, and no amicus value clears its floor: nothing runs, so the
    # documents are staged as filed and recorded as unscrubbed, while the
    # snapshot still withholds the amicus block's keys.
    scholar = {"PartyName": "Jane Scholar", "Attorney": "Jane Scholar", "City": "Springfield"}
    payload = {**_REPRESENTED_DOCKET, "Other": [scholar]}
    petition = "Counsel of Record\n1000 Maine Avenue SW\n(202) 555-0100\n"
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _seed_petition(fixture_corpus, petition)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert paths.document("petition").read_text() == petition
    manifest = _documents_manifest(fixture_corpus)
    assert manifest["petition"]["contact_scrubbed"] is False
    assert manifest["petition"]["contact_scrub_passes"] == []
    assert "snapshot contact scrub: 1 value(s) withheld on 1 amicus-side block(s)" in (
        result.output
    )
    assert "detail(s) withheld across" not in result.output
    assert (
        "contact scrub: not run across 1 staged document(s) (no attorney named for the "
        + "amicus; no value specific enough to key on)"
    ) in result.output


def test_a_pro_se_petitioner_beside_an_amicus_runs_both_passes(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A party side read as self-represented keeps both passes, and the value
    # pass keys on the union: the petitioner's values and the amicus's.
    scholar = {
        "PartyName": "Jane Scholar",
        "Attorney": "Jane Scholar",
        "Email": "jscholar@law.example.edu",
    }
    payload = {**_PRO_SE_DOCKET, "Other": [scholar]}
    petition = _SIGNED_IN_PERSON + "Amicus: jscholar@law.example.\nedu\n"
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), payload)
    _seed_petition(fixture_corpus, petition)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    staged = CasePaths(fixture_corpus.data_root, "scotus", 305).document("petition").read_text()
    assert "1234 Maple Street" not in staged
    assert "(713) 555-0147" not in staged
    assert "jscholar" not in staged
    manifest = _documents_manifest(fixture_corpus)
    assert manifest["petition"]["contact_scrub_passes"] == ["value", "shape"]
    assert "(no attorney named for the petitioner/amicus; passes: value+shape)" in result.output


def test_one_docket_level_reading_scrubs_every_staged_kind(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The decision is the docket's, taken once, and the manifest says so for
    # every kind: an opposition filed by counsel on a pro se docket is scrubbed
    # with the petition, losing professional details rather than personal ones.
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _PRO_SE_DOCKET)
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="petition",
                    url="https://example/petition.pdf",
                    entry_date="2026-07-01",
                    fetched_at=date(2026, 7, 2),
                    text=_SIGNED_IN_PERSON,
                ),
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="brief-in-opposition",
                    url="https://example/bio.pdf",
                    entry_date="2026-07-10",
                    fetched_at=date(2026, 7, 11),
                    text="Counsel of Record\n700 Grand Ridge Road\n(202) 555-0100\n",
                ),
            ],
        )

    assert _provision_cell().exit_code == 0

    manifest = _documents_manifest(fixture_corpus)
    assert {kind: entry["contact_scrubbed"] for kind, entry in manifest.items()} == {
        "petition": True,
        "brief-in-opposition": True,
    }
    assert manifest["brief-in-opposition"]["contact_replacements"] == 2
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert "700 Grand Ridge Road" not in paths.document("brief-in-opposition").read_text()


def test_the_run_log_reports_what_the_scrub_withheld(fixture_corpus: FixtureCorpus) -> None:
    # The manifest that records the scrub is gitignored with the rest of
    # `record/`, so the run log is the only surface on which a pattern that
    # began matching legal prose would ever be visible.
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _PRO_SE_DOCKET)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    assert "contact scrub: 3 detail(s) withheld across 1 staged document(s)" in result.output
    # A docket fired by its petitioner alone names that side and no other.
    assert "(no attorney named for the petitioner; passes: " in result.output


def test_a_represented_docket_says_nothing_about_a_scrub_in_the_run_log(
    fixture_corpus: FixtureCorpus,
) -> None:
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _REPRESENTED_DOCKET)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    assert "contact scrub" not in result.output


# --- a consolidated member's merits filings, stored off its lead docket ------------

_LEAD_REPLY_URL = "https://www.supremecourt.gov/DocketPDF/25/25-1200/reply.pdf"


def _seed_lead_reply(fixture_corpus: FixtureCorpus, text: str, *, entry_date: str) -> None:
    """A merits reply the member filed after consolidation, so entered on the lead docket."""
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="merits-reply-petitioner",
                    url=_LEAD_REPLY_URL,
                    entry_date=entry_date,
                    fetched_at=date(2026, 8, 20),
                    text=text,
                )
            ],
        )


def test_a_document_from_the_lead_docket_is_scrubbed_on_the_members_reading(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A self-represented member's own filings go to the lead docket once the
    # cases are consolidated, signed exactly as its petition was. The scrub is
    # keyed on the member's counsel blocks and runs over every staged document,
    # wherever it was fetched from, so the borrowed one is withheld alike.
    _seed_snapshot(fixture_corpus, date(2026, 8, 20), _PRO_SE_DOCKET)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)
    _seed_lead_reply(fixture_corpus, _SIGNED_IN_PERSON, entry_date="Aug 12 2026")

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    staged = paths.document("merits-reply-petitioner").read_text()
    assert "jane.doe@example.com" not in staged
    assert "(713) 555-0147" not in staged
    entry = _documents_manifest(fixture_corpus)["merits-reply-petitioner"]
    assert entry["contact_scrubbed"] is True
    assert entry["contact_replacements"] == 3
    # Its provenance is the lead's PDF, where the filing actually is.
    assert entry["url"] == _LEAD_REPLY_URL


def test_the_moment_cut_places_a_lead_docket_document_by_its_lead_entry_date(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The cut applies to a borrowed filing exactly as to the member's own: it is
    # placed by the lead entry's date, so a grant-moment cell does not read it.
    _seed_merits_event(fixture_corpus)
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _MERITS_TIMELINE)
    _seed_lead_reply(fixture_corpus, "The petitioners reply.", entry_date="Mar 02 2026")

    result = _provision_cell("--event", "evt-order-judgment")

    assert result.exit_code == 0, result.output
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    assert not paths.document("merits-reply-petitioner").exists()

    uncut = _provision_cell()
    assert uncut.exit_code == 0, uncut.output
    assert paths.document("merits-reply-petitioner").read_text() == "The petitioners reply.\n"


def _record_bytes(data_root: Path, court: str, docket: int) -> dict[str, bytes]:
    """Every file a provisioning wrote under one case's ``record/``, by relative path."""
    record = CasePaths(data_root, court, docket).record
    return {
        str(path.relative_to(record)): path.read_bytes()
        for path in sorted(record.rglob("*"))
        if path.is_file()
    }


def test_the_local_cascade_provisions_the_record_this_command_writes(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # The engine smoke certifies the production cell posture only if the cascade
    # and this command hand a cell the same record. Both go through one placement
    # and one writer, and this pins the result rather than the wiring: on a
    # docket that trips both contact scrubs, every event's record — snapshot,
    # context.json, documents, manifest and a cert cell's same-question list —
    # is byte-identical between the two. The command takes its lists from the
    # file the plan job builds, built here on the snapshot's day as the
    # cascade cuts an uncut cell.
    _seed_snapshot(fixture_corpus, date(2026, 7, 20), _PRO_SE_DOCKET)
    _seed_petition(fixture_corpus, _SIGNED_IN_PERSON)
    with corpus.connect(fixture_corpus.db_path) as conn:
        events = corpus.events_for_case(conn, "scotus/305")
    assert events
    assert not any(event.resolved for event in events)  # forward cells on both sides
    # One fixture statpack read by both sides, so a cert cell's frozen anchor is
    # part of what the two must agree on.
    metrics_root = fixture_metrics_root(tmp_path)
    matrix = tmp_path / "matrix.json"
    matrix.write_text(
        json.dumps(
            {
                "include": [
                    {"court": "scotus", "docket": 305, "event_id": event.event_id}
                    for event in events
                ]
            }
        )
    )
    lists = tmp_path / "same-question-lists.json"
    built = runner.invoke(
        app,
        [
            "same-question-lists",
            "--matrix-file",
            str(matrix),
            "--out",
            str(lists),
            "--today",
            "2026-07-20",
        ],
    )
    assert built.exit_code == 0, built.output

    for event in events:
        provisioned = tmp_path / "provisioned" / event.event_id
        cascaded = tmp_path / "cascaded" / event.event_id
        result = runner.invoke(
            app,
            [
                "provision-snapshot",
                "--court",
                "scotus",
                "--docket",
                "305",
                "--event",
                event.event_id,
                "--same-question-file",
                str(lists),
            ],
            env={
                "FEDCOURTS_DATA_ROOT": str(provisioned),
                "FEDCOURTS_METRICS_ROOT": str(metrics_root),
            },
        )
        assert result.exit_code == 0, result.output
        run_cascade(
            corpus_db_path=fixture_corpus.db_path,
            data_root=cascaded,
            config_root=Path("config"),
            metrics_root=metrics_root,
            court="scotus",
            docket=305,
            event=event.event_id,
            run_id="20260720T120000Z",
        )
        expected = _record_bytes(provisioned, "scotus", 305)
        assert "documents/petition.txt" in expected
        assert b"jane.doe@example.com" not in expected["documents/petition.txt"]
        assert _record_bytes(cascaded, "scotus", 305) == expected, event.event_id
        if event.event_id == "evt-petition-disposition":
            context = json.loads(expected["context.json"])
            assert context["cert_anchor"]["rate"] == pytest.approx(FIXTURE_BAND_RATE)


def test_provisioning_clears_what_an_earlier_provisioning_left(
    fixture_corpus: FixtureCorpus,
) -> None:
    # A record holds exactly one cell's inputs: an absent document must mean the
    # placement did not put it there, and a staged opinion — which postdates
    # every predict moment — must never survive into a forecaster's record.
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    stale_doc = paths.document("merits-brief-petitioner")
    stale_doc.parent.mkdir(parents=True, exist_ok=True)
    stale_doc.write_text("a brief from a wider provisioning\n")
    stale_snapshot = paths.snapshot("2099-12-31")
    stale_snapshot.parent.mkdir(parents=True, exist_ok=True)
    stale_snapshot.write_text("{}\n")
    paths.opinion_text.parent.mkdir(parents=True, exist_ok=True)
    paths.opinion_text.write_text("the Court's opinion\n")
    paths.opinion_manifest.write_text("{}\n")

    result = _provision_cell()

    assert result.exit_code == 0, result.output
    assert not stale_doc.exists()
    assert not stale_snapshot.exists()
    assert not paths.opinion_dir.exists()
    assert len(list(paths.snapshots_dir.iterdir())) == 1


def test_provisioning_to_an_explicit_out_leaves_the_record_alone(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # `--out` asks for a copy of the payload, not for a cell's record, so it must
    # not empty a record some earlier provisioning placed.
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    kept = paths.snapshot("2099-12-31")
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text("{}\n")

    result = _provision_cell("--out", str(tmp_path / "copy.json"))

    assert result.exit_code == 0, result.output
    assert kept.exists()
    assert (tmp_path / "copy.json").is_file()


def test_a_document_kind_that_cannot_name_a_file_refuses_before_any_write(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The record writer is the one seam that turns a corpus-supplied string into
    # a path. A kind that is not a bare stem is refused before the first write
    # and before the clearing, so a refusal can neither leave a half-provisioned
    # record nor destroy the one already there.
    paths = CasePaths(fixture_corpus.data_root, "scotus", 305)
    earlier = paths.snapshot("2099-12-31")
    earlier.parent.mkdir(parents=True, exist_ok=True)
    earlier.write_text("{}\n")
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/305",
                    kind="../escape",
                    url="https://example/escape.pdf",
                    entry_date="2026-07-01",
                    fetched_at=date(2026, 7, 2),
                    text="text",
                )
            ],
        )

    result = _provision_cell()

    assert result.exit_code == 1, result.output
    assert "bare lowercase stem" in result.output
    assert not paths.cell_context.exists()
    assert earlier.exists()
    assert not (paths.record / "escape.txt").exists()


def test_the_cascade_refuses_an_unanchorable_moment_before_any_cell_runs(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # The cascade places every predict target before the first one runs, so the
    # refusal `provision-snapshot` answers with exit 4 costs the cascade no
    # token: nothing is predicted and no record is written.
    _seed_application_snapshot(
        fixture_corpus,
        date(2026, 7, 14),
        [
            ("2026-06-22", "Motion for leave to proceed in forma pauperis filed."),
            ("2026-06-22", _SAME_DAY_DENIAL),
        ],
    )
    data_root = tmp_path / "cascade"

    with pytest.raises(CascadeError, match="could not be anchored"):
        run_cascade(
            corpus_db_path=fixture_corpus.db_path,
            data_root=data_root,
            config_root=Path("config"),
            metrics_root=fixture_metrics_root(tmp_path),
            court="scotus",
            docket=306,
            event="evt-motion-disposition",
            run_id="20260720T120000Z",
        )
    assert not list(data_root.rglob("prediction.json"))
    assert not CasePaths(data_root, "scotus", 306).cell_context.exists()


def test_the_cascade_refuses_a_moment_whose_trigger_no_payload_carries(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # The same refusal `provision-snapshot` answers with exit 5, raised while the
    # cascade places its targets, so nothing is predicted and no record written.
    _seed_response_requested_event(fixture_corpus)
    with corpus.connect(fixture_corpus.db_path) as conn:
        conn.execute("DELETE FROM snapshots WHERE case_id = ?", ("scotus/306",))
        conn.commit()
    _seed_application_snapshot(
        fixture_corpus, date(2026, 7, 14), [("2026-06-22", _APPLICATION_SUBMITTED)]
    )
    data_root = tmp_path / "cascade"

    with pytest.raises(CascadeError, match="opened the moment"):
        run_cascade(
            corpus_db_path=fixture_corpus.db_path,
            data_root=data_root,
            config_root=Path("config"),
            metrics_root=fixture_metrics_root(tmp_path),
            court="scotus",
            docket=306,
            event="evt-order-response-requested-disposition",
            run_id="20260720T120000Z",
        )
    assert not list(data_root.rglob("prediction.json"))
    assert not CasePaths(data_root, "scotus", 306).cell_context.exists()


def _anchor_statpack(rate: float) -> StatPack:
    """A pack whose one prior Term carries `high` under the live version at ``rate``."""
    segment = StatPackTermSegment(
        band="high",
        prefix_est_grant_rate=rate,
        prefix_weighted_resolved=200,
        est_grant_rate=rate,
        weighted_resolved=200,
    )
    return StatPack(
        corpus_rows=1,
        terms=[
            StatPackTerm(
                term=2023,
                base_rates=BaseRateBucket(),
                salience_version=SALIENCE_VERSION,
                segments=[segment],
            )
        ],
    )


def _provision_event(
    fixture_corpus: FixtureCorpus, event_id: str, metrics_root: Path
) -> tuple[Result, dict[str, Any]]:
    _seed_snapshot(fixture_corpus, date(2026, 7, 14), _DISTRIBUTED_PAYLOAD)
    result = runner.invoke(
        app,
        ["provision-snapshot", "--court", "scotus", "--docket", "305", "--event", event_id],
        env={"FEDCOURTS_METRICS_ROOT": str(metrics_root)},
    )
    assert result.exit_code == 0, result.output
    context: dict[str, Any] = json.loads(
        CasePaths(fixture_corpus.data_root, "scotus", 305).cell_context.read_text()
    )
    return result, context


def test_a_cert_cell_freezes_its_anchor_against_the_statpack_in_force(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    """The anchor is pooled at placement over the band just frozen, and names
    the build and window it was pooled under, so a later grading reads it
    rather than whatever statpack is checked out by then."""
    pack = _anchor_statpack(0.18)
    write_json(tmp_path / "metrics" / "statpack.json", pack)

    _, context = _provision_event(fixture_corpus, "evt-petition-disposition", tmp_path / "metrics")

    assert context["band"] == "high"
    assert context["cert_anchor"] == {
        "rate": pytest.approx(0.18),
        "statpack_digest": statpack_digest(pack),
        "lookback_terms": 10,  # config/tracking.yaml
    }
    assert context["statpack_digest"] == statpack_digest(pack)


def test_a_cert_cell_freezes_its_amicus_line_from_the_fit_beside_the_statpack(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    """The count and the reference forecast it picks are in `record/context.json`,
    pooled from the committed fit under the anchor's window and named by build."""
    write_json(tmp_path / "metrics" / "statpack.json", _anchor_statpack(0.18))
    fit = AmicusLineFit(
        rule=amicus_line.AMICUS_LINE_RULE,
        min_resolved=amicus_line.AMICUS_LINE_MIN_RESOLVED,
        cells=[
            AmicusLineCell(
                term=2023,
                salience_version=SALIENCE_VERSION,
                band="high",
                none_resolved=40,
                none_weighted_resolved=40,
                none_weighted_grants=4,
                some_resolved=5,
                some_weighted_resolved=5,
                some_weighted_grants=5,
                unread_resolved=0,
            )
        ],
    )
    write_json(tmp_path / "metrics" / "amicus-line.json", fit)

    _, context = _provision_event(fixture_corpus, "evt-petition-disposition", tmp_path / "metrics")

    count = context["cert_amicus_briefs"]
    assert isinstance(count, int)
    expected = (
        {"arm": "none", "basis": "arm", "rate": pytest.approx(0.1), "arm_resolved": 40}
        if count == 0
        # The thin arm falls back to the anchor's band rate.
        else {"arm": "some", "basis": "band-fallback", "rate": pytest.approx(0.18)}
        | {"arm_resolved": 5}
    )
    assert context["cert_amicus_line"] == expected | {
        "rule": amicus_line.AMICUS_LINE_RULE,
        "fit_digest": amicus_line.fit_digest(fit),
    }


def test_a_cert_cell_with_no_fit_file_freezes_its_count_and_no_line(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    write_json(tmp_path / "metrics" / "statpack.json", _anchor_statpack(0.18))
    (tmp_path / "metrics" / "amicus-line.json").write_text("not a fit")

    result, context = _provision_event(
        fixture_corpus, "evt-petition-disposition", tmp_path / "metrics"
    )

    assert context["cert_anchor"] is not None
    assert isinstance(context["cert_amicus_briefs"], int)
    assert context["cert_amicus_line"] is None
    assert "no readable metrics/amicus-line.json" in " ".join(result.output.split())


def test_a_cert_cell_with_no_readable_statpack_freezes_no_anchor_out_loud(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    result, context = _provision_event(
        fixture_corpus, "evt-petition-disposition", tmp_path / "no-metrics"
    )

    assert context["band"] == "high"
    assert context["cert_anchor"] is None
    assert "no readable metrics/statpack.json" in result.output
    assert context["statpack_digest"] is None


def test_a_cell_of_another_stage_freezes_no_cert_anchor_but_names_its_statpack(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    """No cert anchor off the cert stage, but the build the cell reads its
    statpack anchors from is recorded on every stage, so a judge grading after
    a refresh can rebuild the pack this cell saw."""
    pack = _anchor_statpack(0.18)
    write_json(tmp_path / "metrics" / "statpack.json", pack)

    _, context = _provision_event(fixture_corpus, "evt-order-judgment", tmp_path / "metrics")

    assert context["cert_anchor"] is None
    assert context["statpack_digest"] == statpack_digest(pack)


def test_the_date_cut_drops_a_blank_or_unparseable_docketed_date() -> None:
    # Fails closed like every dated field: a docketing date that cannot be read
    # cannot be shown to predate the moment.
    for value in ("", "pending", None):
        assert "DocketedDate" not in provision.cut_dated_fields(
            {"DocketedDate": value}, date(2026, 10, 21)
        )
    kept = provision.cut_dated_fields({"DocketedDate": "October 20, 2026"}, date(2026, 10, 21))
    assert kept["DocketedDate"] == "October 20, 2026"


def _forward_refusal_run(tmp_path: Path, *extra: str) -> tuple[Result, Path]:
    out = tmp_path / "refusal.json"
    result = runner.invoke(
        app,
        [
            "provision-snapshot",
            "--court",
            "scotus",
            "--docket",
            "305",
            "--refuse-terminal",
            "--refusal-out",
            str(out),
            *extra,
        ],
    )
    return result, out


def test_a_record_gate_refusal_is_written_for_collect(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # The corpus already records the event resolved: a designed refusal, which
    # collect must read as one rather than as a cell that produced nothing.
    with corpus.connect(fixture_corpus.db_path) as conn:
        corpus.set_event_resolved(conn, "scotus/305", "evt-petition-disposition", resolved=True)

    result, out = _forward_refusal_run(tmp_path, "--event", "evt-petition-disposition")

    assert result.exit_code == 3
    refusal = json.loads(out.read_text())
    assert refusal["gate"] == "record"
    assert "corpus records evt-petition-disposition resolved" in refusal["reason"]
    assert refusal["at"].endswith("Z")
    assert ForwardRefusal.from_status(refusal) is not None


def test_a_snapshot_text_refusal_is_written_for_collect(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    _seed_decided_snapshot(fixture_corpus)

    result, out = _forward_refusal_run(tmp_path)

    assert result.exit_code == 3
    assert json.loads(out.read_text())["gate"] == "snapshot"


def test_a_stale_snapshot_refusal_writes_no_resolved_record(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # A stale snapshot says the pipeline is behind, not that the event is over:
    # the cell stays an ordinary no-output cell against the attempt cap.
    result, out = _forward_refusal_run(
        tmp_path, "--event", "evt-petition-disposition", "--max-snapshot-age-days", "30"
    )

    assert result.exit_code == 3
    assert "forward bound" in result.output
    assert not out.exists()


def test_an_open_forward_cell_writes_no_refusal(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    result, out = _forward_refusal_run(tmp_path, "--event", "evt-petition-disposition")

    assert result.exit_code == 0, result.output
    assert not out.exists()
