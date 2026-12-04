"""Shared test fixtures.

The :func:`fixture_corpus` fixture builds the synthetic corpus
(:mod:`fedcourtsai.fixture`) under a throwaway corpus root and points the CLI at
it, so the read commands run fully offline — no corpus remote, no CourtListener
token, no network — exactly as the offline local loop does.
"""

from __future__ import annotations

import hashlib
import threading
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest

from fedcourtsai import casestore, corpus, fixture, process_version
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import documents
from fedcourtsai.pipeline import salience as salience_module
from fedcourtsai.pipeline.outcome import MERITS_EVENT_ID
from fedcourtsai.pipeline.salience import SalienceScorer
from fedcourtsai.prediction_slices import SCOTUS_POPULATION_KEY
from fedcourtsai.registry import predictors_for
from fedcourtsai.schemas import (
    CountingWindow,
    Disposition,
    Evaluation,
    Judgment,
    Outcome,
    Prediction,
    ProcessVersion,
)
from fedcourtsai.serialize import write_json
from tests import cli_build_cache, lane_guard
from tests.lane_guard import (
    pytest_collection_modifyitems,
    pytest_collectreport,
    pytest_collectstart,
    pytest_runtest_protocol,
    pytest_runtest_teardown,
)

__all__ = [
    "pytest_collection_modifyitems",
    "pytest_collectreport",
    "pytest_collectstart",
    "pytest_runtest_protocol",
    "pytest_runtest_teardown",
]

# The CI lane guard: fails any test that opens a committed file a CI lane lets
# change without that lane's mark (see tests/lane_guard.py). Installed when this
# conftest loads — before any test module is collected, so import-time reads
# are seen too.
lane_guard.install()

# Every in-process CLI invocation shares one Click command tree per Typer app
# rather than rebuilding it per call (see tests/cli_build_cache.py).
cli_build_cache.install()


@pytest.fixture(autouse=True)
def _clear_ambient_corpus_addressing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the invoking shell's corpus settings out of every test's settings.

    ``eval "$(scripts/corpus-env staging)"`` exports all of these into an
    interactive shell, and the devcontainer hook exports the estate's address
    into every one — so any test that touches ``get_settings()`` would inherit
    a live redirection. A gate result must not depend on which environment the
    invoking shell was flipped to.

    The addresses matter as much as the pointer, because the corpus-split mode
    follows from whether a content store is addressed: an ambient base URL
    would put the *writers* in split mode for the whole session, leaving the
    fixture blobs these tests build payload-free. A test that wants the mode
    says so itself.

    The Actions runner marker goes too: an ambient content store mirrors only
    inside an Actions job (``casestore.in_actions_job``), so without this a
    test's mirroring would differ between CI and a dev shell. A test that
    exercises the writer-job path sets it itself, and with it the remote-writes
    switch the writer jobs' workflows set.
    """
    for name in (
        "GITHUB_ACTIONS",
        "FEDCOURTS_CORPUS_POINTER",
        "CORPUS_POINTER",
        "FEDCOURTS_CORPUS_BASE_URL",
        "CORPUS_BASE_URL",
        "FEDCOURTS_CASESTORE_URL",
        "CASESTORE_URL",
        "FEDCOURTS_CORPUS_SPLIT",
        "FEDCOURTS_REMOTE_WRITES",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def _reset_casestore_transport() -> Iterator[None]:
    """Keep the process-wide casestore transport cache from leaking across tests.

    The corpus write seams consult a cached transport; without this a test that
    sets ``FEDCOURTS_CASESTORE_URL`` (or injects one) could leave the store active
    for later tests in any file.
    """
    casestore.reset_active_transport()
    yield
    casestore.reset_active_transport()


@pytest.fixture(autouse=True)
def _reset_document_fetch_losses() -> None:
    """Keep the process-wide document-fetch loss counter per-test.

    Nothing in the pipeline resets it — a whole poll run is the unit a reader
    wants there — so without this any test that fetches documents would leave
    its skips in the count a later test reads.
    """
    documents.reset_document_fetch_losses()


class DictSnapshotSource:
    """A payload read source over a dict of stored snapshots.

    Just enough of :class:`fedcourtsai.corpus.PayloadReadSource` to serve
    ``latest_snapshot``, the one method the snapshot-reading sweeps exercise.
    Records the thread each read ran on, so a test can pin a pass's fetch
    schedule — which cases are read at all, and that none is read twice.
    """

    def __init__(self, snapshots: Mapping[str, tuple[date, dict[str, Any]] | None]) -> None:
        self._snapshots = snapshots
        self.read_threads: dict[str, list[int]] = {}
        self._lock = threading.Lock()

    def latest_snapshot(self, case_id: str) -> tuple[date, dict[str, Any]] | None:
        with self._lock:
            self.read_threads.setdefault(case_id, []).append(threading.get_ident())
        return self._snapshots.get(case_id)

    def snapshot_at(self, case_id: str, *, before: date) -> tuple[date, dict[str, Any]] | None:
        return None

    def latest_live_snapshot(self, case_id: str) -> tuple[date, dict[str, Any]] | None:
        return None

    def documents_for_case(self, case_id: str) -> list[corpus.CaseDocument]:
        return []

    def has_documents(self, case_id: str) -> bool:
        return False

    def document_urls(self, case_id: str) -> dict[str, str]:
        return {}

    def truncated_document_bytes(self, case_id: str) -> dict[str, int]:
        return {}

    def opinion_text(self, case_id: str) -> str | None:
        return None


@dataclass(frozen=True)
class FixtureCorpus:
    """A built fixture corpus and the roots the CLI reads it from."""

    corpus_root: Path
    data_root: Path

    @property
    def db_path(self) -> Path:
        return corpus.corpus_db_path(self.corpus_root)


@pytest.fixture
def fixture_corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FixtureCorpus:
    """Build the synthetic fixture corpus and configure the CLI to read it offline.

    Sets ``FEDCOURTS_CORPUS_ROOT`` / ``FEDCOURTS_DATA_ROOT`` to throwaway paths and
    clears the CourtListener token so a command that reaches for the remote would
    fail loudly rather than silently use ambient credentials.
    """
    corpus_root = tmp_path / "corpus"
    data_root = tmp_path / "data"
    fixture.build_fixture_corpus(corpus.corpus_db_path(corpus_root))
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
    monkeypatch.delenv("FEDCOURTS_COURTLISTENER_API_TOKEN", raising=False)
    return FixtureCorpus(corpus_root=corpus_root, data_root=data_root)


def frozen_stamp() -> ProcessVersion:
    """A harness stamp inside the frozen partition: blessed digest, post-freeze.

    ``is_frozen`` is a membership test over
    :data:`fedcourtsai.process_version.FROZEN_PROCESS_DIGESTS` plus a time
    bound, so any blessed digest serves; the stamp is read off the module rather
    than written out, so a freeze cutover moves it without touching a test.

    The stamp is the Supreme Court docket's: its label is that docket's and its
    instant that docket's, so the digest is read from that docket's rows alone
    (:func:`fedcourtsai.process_version.frozen_process_record`). A prediction
    slice's window is open-ended and so contains any later docket instant; read
    over every population, it would put a slice digest under the docket's label.
    """
    since = process_version.FROZEN_SINCE or datetime(2026, 1, 1, tzinfo=UTC)
    docket = process_version.frozen_process_record()
    # A counting window's digest, so the stamp counts: only a predictor digest
    # has a window, and the bless map holds the evaluator half too. The window
    # must contain the instant — a window the current label closed ends there.
    windows = [w for w in docket.windows if w.contains(since)]
    digest = windows[0].digest if windows else docket.digests[0]
    return ProcessVersion(
        label=process_version.CURRENT_PROCESS_LABEL, digest=digest, stamped_at=since
    )


def decounted_stamp() -> ProcessVersion:
    """A harness stamp OUTSIDE the frozen partition: a digest no window names.

    The counterpart of :func:`frozen_stamp`, for a de-counted cell — the shape a
    label before ``proc-v8`` left, or a revoked window's. Post-freeze on the clock,
    so the *only* reason
    ``is_frozen`` rejects it is its digest — which is what a test about the
    pre-freeze re-predict rule needs to isolate from the timing rule beside it.
    The digest is a well-formed hash of a fixed string rather than a literal, so
    it can never collide with a real process's inputs.
    """
    since = process_version.FROZEN_SINCE or datetime(2026, 1, 1, tzinfo=UTC)
    return ProcessVersion(
        label="proc-decounted",
        digest="sha256:" + hashlib.sha256(b"fedcourtsai test retired process").hexdigest(),
        stamped_at=since,
    )


def seed_prediction(
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    *,
    predictor_id: str = "claude-baseline",
    frozen: bool = False,
    stamp: ProcessVersion | None = None,
    run_id: str = "20260101T000000Z",
) -> None:
    """Commit one minimal valid prediction into the ledger under ``data_root``.

    The evaluate paths now gate on a committed prediction existing for an event
    (nothing to score = no evaluator cell); tests asserting the evaluate
    queue seed one with this instead of hand-rolling the layout.

    ``frozen`` stamps it into the frozen process partition. The default leaves
    it unstamped — a shakedown cell, which is what the pre-freeze ledger holds —
    so a gate that asks whether a claimable board counts the cohort
    (:func:`fedcourtsai.store.event_has_claimable_prediction`) sees the harder
    case unless a test asks for the easier one. ``stamp`` overrides both with an
    explicit :class:`ProcessVersion` — :func:`decounted_stamp` for a de-counted
    cell, which is out of scope for a different reason from an unstamped one
    and so is worth testing separately.

    ``run_id`` is the committed run directory's name, which is where the ledger
    carries the *date* a case was minted for prediction
    (:func:`fedcourtsai.matrix.last_predicted_dates`) — so a test about that
    date sets it rather than reaching into the layout.
    """
    write_json(
        CasePaths(data_root, court, docket).event(event_id).prediction(predictor_id, run_id),
        Prediction(
            case_id=f"{court}/{docket}",
            event_id=event_id,
            predictor_id=predictor_id,
            engine="claude-code",
            model="claude-fable-5",
            run_id=run_id,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
            input_snapshot="record/snapshots/2026-01-01.json",
            granted=0,
            probability=0.05,
            predicted_disposition=Disposition.denied,
            process_version=stamp or (frozen_stamp() if frozen else None),
        ),
    )


def seed_evaluation(
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    *,
    evaluator_id: str = "claude-judge",
    predictor_id: str = "claude-baseline",
    run_id: str = "20260101T000000Z",
) -> None:
    """Commit one minimal evaluation into the ledger under ``data_root``.

    The counterpart of :func:`seed_prediction`, for the already-evaluated gate.
    A schema-true body, not a stub: the gate tests, and the roll-ups that
    collapse a cell's re-runs, both have to *read* these files.
    """
    write_json(
        CasePaths(data_root, court, docket)
        .event(event_id)
        .evaluation(evaluator_id, predictor_id, run_id),
        Evaluation(
            case_id=f"{court}/{docket}",
            event_id=event_id,
            predictor_id=predictor_id,
            evaluator_id=evaluator_id,
            engine="claude-code",
            run_id=run_id,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
            correct=1,
        ),
    )


#: The merits moment the opinion-hold tests decide — the grant-moment merits
#: event, a declared `Stage.merits` moment.
MERITS_EVENT = MERITS_EVENT_ID


def seed_merits_outcome(
    data_root: Path,
    court: str,
    docket: int,
    *,
    resolved_at: date,
    event_id: str = MERITS_EVENT,
    judgment: Judgment | None = Judgment.reversed,
) -> None:
    """Commit one merits ``outcome.json`` — a decided case, unless ``judgment`` is None.

    The ledger half of the evaluate lane's opinion hold, which counts its window
    from this ``resolved_at`` and holds only an outcome recording a judgment.
    """
    write_json(
        CasePaths(data_root, court, docket).event(event_id).outcome,
        Outcome(
            case_id=f"{court}/{docket}",
            event_id=event_id,
            resolved_at=resolved_at,
            actual_disposition=Disposition.other,
            actual_granted=1 if judgment is not None else 0,
            judgment=judgment,
        ),
    )


def _toy_scorer() -> SalienceScorer:
    """A second registered salience version: two bands, its own carve-out and scale.

    Nothing about it resembles sal-v1, on purpose. Sharing a band vocabulary
    would let a cross-version bug produce a plausible number instead of an
    error; with a disjoint one, a band leaking across versions raises.
    """
    return SalienceScorer(
        version="sal-toy",
        score=lambda row: 0.9 if row.cvsg_date is not None else 0.1,
        band=lambda row: "hot" if row.cvsg_date is not None else "cold",
        bands=("hot", "cold"),
        carve_out=lambda row, score, floor: row.cvsg_date is not None,
    )


@pytest.fixture
def two_versions(monkeypatch: pytest.MonkeyPatch) -> SalienceScorer:
    """Register a toy scorer beside the active one for the duration of a test.

    Every claim the scorer registry makes is about what happens when a SECOND
    version exists, so the single shipped version cannot exercise any of it — a
    loop over one entry passes with the loop deleted. This fixture is the only
    way the multi-version paths run at all.
    """
    toy = _toy_scorer()
    monkeypatch.setattr(
        salience_module, "SCORERS", MappingProxyType({**salience_module.SCORERS, toy.version: toy})
    )
    return toy


def open_freeze_window() -> tuple[str, datetime] | None:
    """One digest and a stamp inside the live `[bless, instant)` window, or None.

    The shape a predict round lands while the counting instant is still ahead:
    a blessed digest, minted after the promotion that made its bytes immutable
    and before the headline starts counting. Read off the module so a freeze
    cutover moves every window test at once, and returns ``None`` where no
    such window is open — nothing blessed, no instant, or the instant already
    reached — which the callers turn into a skip.

    The window is read over the **predictor** half alone, because that is the
    half `is_frozen` enforces and the half a window cell is stamped under. An
    evaluator-half re-bless deliberately blesses *after* the held instant, so
    taking the latest over the whole map would report the window closed on a
    label whose enforced half still has one open, silently retiring every
    caller.

    It is the Supreme Court docket's predictors alone, because the instant is
    that docket's. A prediction slice's predictor is blessed at its own label's
    promotion, which can fall after the docket's instant without closing
    anything on the docket.

    The stamp is taken from the instant's edge rather than the bless moment's,
    so these tests keep running for the whole life of a late-guessed instant
    instead of only the day after the promotion.
    """
    since = process_version.FROZEN_SINCE
    if not process_version.FROZEN_PROCESS_DIGESTS or since is None:
        return None
    enforced = {
        process_version.digest_for_actor(Path("."), Path("config"), "predictor", entry.id)
        for entry in predictors_for(Path("config") / "predictors.yaml", SCOTUS_POPULATION_KEY)
    }
    blessed_enforced = {
        digest: moment
        for digest, moment in process_version.FROZEN_PROCESS_DIGESTS.items()
        if digest in enforced
    }
    if not blessed_enforced:
        return None
    digest, blessed = max(blessed_enforced.items(), key=lambda kv: kv[1])
    minted = since - timedelta(seconds=1)
    return None if minted < blessed else (digest, minted)


def bless_process(
    monkeypatch: pytest.MonkeyPatch,
    *digests: str,
    since: datetime | None = None,
    blessed_at: datetime = datetime(1970, 1, 1, tzinfo=UTC),
) -> None:
    """Patch the frozen digest map AND the freeze instant together.

    Patching the map alone is an incomplete freeze by construction: the real
    module-level ``FROZEN_SINCE`` would leak into the test, which is exactly
    how a test goes red on the actual freeze commit. ``since`` defaults to
    ``None`` — no time gate — because most tests exercise digest membership;
    pass an instant to exercise the cutoff itself.

    ``blessed_at`` is the *other* boundary — when the digests became immutable
    on ``main``, which the retroactivity tripwire reads. It defaults to the
    epoch, so every stamp a test invents is trivially post-bless; pass it only
    to exercise that boundary.
    """
    monkeypatch.setattr(
        process_version,
        "FROZEN_PROCESS_DIGESTS",
        MappingProxyType({digest: blessed_at for digest in digests}),
    )
    monkeypatch.setattr(process_version, "FROZEN_SINCE", since)
    # The counting rule reads the window registry, so the freeze a test
    # declares is one open window per digest, opening at the instant — or at
    # the epoch, the "no time gate" reading, where no instant is given.
    monkeypatch.setattr(
        process_version,
        "COUNTING_WINDOWS",
        tuple(
            CountingWindow(label="proc-test", digest=digest, opens=since or _EPOCH)
            for digest in digests
        ),
    )


_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def set_windows(monkeypatch: pytest.MonkeyPatch, *windows: CountingWindow) -> None:
    """Patch the counting registry to exactly ``windows``, bless map to match.

    For the multi-window tests: a closed window, a revoked one, or a successor
    beside its predecessor. The bless map holds every digest at the epoch and
    the instant is the latest opening, as a successor's freeze commit leaves
    them.
    """
    monkeypatch.setattr(
        process_version,
        "FROZEN_PROCESS_DIGESTS",
        MappingProxyType({window.digest: _EPOCH for window in windows}),
    )
    monkeypatch.setattr(
        process_version, "FROZEN_SINCE", max((w.opens for w in windows), default=None)
    )
    monkeypatch.setattr(process_version, "COUNTING_WINDOWS", tuple(windows))
