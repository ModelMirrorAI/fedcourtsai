"""Path-jail guardrail and per-run PR aggregation for the matrix stages.

The predict/evaluate stages fan out one matrix cell per
predictor/evaluator x case x event and used to open one PR per cell — dozens a
day, each merged by hand. They now aggregate: every cell uploads its ``data/``
output as a build artifact, and a single ``collect`` job unions them into **one
PR per run** that the job merges once the required checks are green.

Because that PR merges without a human, two controls keep it honest, and both
live here as small pure functions the CLI wraps so the YAML only runs git/gh:

- The **path jail** (:func:`assert_within_jail`): an auto-merged data PR may only
  *add* files under ``data/``. Anything else — a touched workflow, a modified or
  deleted artifact, a write into another run's directory, an agent instruction
  file such as a nested ``CLAUDE.md`` or ``AGENTS.md`` — is rejected. It runs
  producer-side in the ``collect`` job (before the commit) and again as a required
  status check on the PR, so the guarantee holds independently of the workflow
  that produced the branch.
- The **add-only union** (:func:`union_cell_tree`): the writer-side half of the
  jail's contract — each cell's artifact tree is unioned onto the branch base by
  copying only what the base lacks, so a pre-existing file the artifact carries a
  stale copy of is refused rather than written over the authoritative version.
- The **collect plan** (:func:`collect_plan`): partitions a run's cells into the
  ready set (one auto-merging PR) and the partial set (a failed or invalid
  agent's output, opened as a single *draft* PR a maintainer finishes — a draft
  never auto-merges), and builds the branch, commit message, PR title, and body.
"""

from __future__ import annotations

import os
import re
import shutil
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path
from typing import Literal

from .agent_flags import FlagGroup, FlagRollup, FlagTheme, roll_up
from .blinding import neutral_tool_class
from .finalize import FinalizeRole
from .schemas import AgentFlags, CellFailure, FlagSeverity, RetrievalCall, normalize_call

DATA_JAIL = "data/"

# A cleanup-sweep PR may only delete files under a case event's predictions subtree:
# data/cases/<court>/<docket>/events/<event>/predictions/<...>. The trailing slash
# means the event.yaml / outcome.json one level up never match.
_PREDICTIONS_JAIL = re.compile(r"^data/cases/[^/]+/[^/]+/events/[^/]+/predictions/")

# The judgment noun each role's aggregated PR is about, for human-facing text.
_JUDGMENT_NOUN = {FinalizeRole.predict: "prediction", FinalizeRole.evaluate: "evaluation"}

_PARTIAL_WARNING = (
    "⚠️ These cells did not finish cleanly (a turn/time limit, or output that "
    "failed schema validation). This is a **draft** — it never auto-merges; a "
    "maintainer reviews and completes it."
)


#: File names a coding agent loads as instructions or configuration from the
#: tree it works in, lower-cased: Claude Code's `CLAUDE.md` / `CLAUDE.local.md`
#: (a nested one loads when the agent reads a file beside it) and `.mcp.json`,
#: Codex's `AGENTS.md` / `AGENTS.override.md` (gathered from the project root
#: down to its working directory) and the older `codex.md`, gemini-cli's
#: `GEMINI.md` / `MEMORY.md`, the singular `agent.md` several tools read, and
#: the Cursor, Cline, Windsurf and Copilot rule files. A cell under `data/` has
#: no reason to write any of them, and one committed to the ledger would be read
#: as instructions by a later cell of any engine that browses that part of the
#: tree — a prompt-injection channel that outlives the run. A denylist rather
#: than an allow-list of cell file names, so a legitimate artifact the cell
#: contract grows is never refused; the cost is that an engine added to the
#: registry brings its discovery names here in the same change.
AGENT_CONTEXT_FILENAMES = frozenset(
    {
        "claude.md",
        "claude.local.md",
        "agents.md",
        "agents.override.md",
        "agent.md",
        "codex.md",
        ".mcp.json",
        "gemini.md",
        "memory.md",
        ".cursorrules",
        ".clinerules",
        ".windsurfrules",
        "copilot-instructions.md",
    }
)

#: Directory names an agent reads configuration, rules, skills or instructions
#: from, lower-cased. Any path with one as a component is refused for the same
#: reason as :data:`AGENT_CONTEXT_FILENAMES`: nothing a cell writes lives there.
AGENT_CONFIG_DIRS = frozenset(
    {
        ".claude",
        ".codex",
        ".gemini",
        ".agents",
        ".cursor",
        ".clinerules",
        ".windsurf",
        ".roo",
        ".kiro",
        ".continue",
        ".junie",
        ".github",
    }
)


def is_agent_context_path(path: str) -> bool:
    """True when ``path`` names an agent instruction/context file or config dir.

    Case-insensitive, because a case-insensitive filesystem resolves any
    spelling to the name the agent looks for; matches the file name anywhere in
    the tree and a config directory at any depth.
    """
    parts = [part.lower() for part in path.split("/") if part]
    if not parts:
        return False
    return parts[-1] in AGENT_CONTEXT_FILENAMES or any(
        part in AGENT_CONFIG_DIRS for part in parts[:-1]
    )


class PathJailError(Exception):
    """A data-production PR changed a path outside the append-only ``data/`` jail."""


@dataclass(frozen=True)
class PathChange:
    """One entry from ``git diff --name-status``: the status letter and the path."""

    status: str
    path: str


def _within_data(path: str) -> bool:
    return path == "data" or path.startswith(DATA_JAIL)


def parse_name_status(text: str) -> list[PathChange]:
    """Parse ``git diff --name-status`` output into :class:`PathChange` entries.

    Each line is a status letter then tab-separated path(s); a rename or copy
    carries both the old and new path, so we key on the *new* (last) path and
    take the leading status letter (``R100`` -> ``R``). Blank lines are ignored.
    """
    changes: list[PathChange] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        fields = line.split("\t")
        changes.append(PathChange(status=fields[0][:1], path=fields[-1]))
    return changes


def assert_within_jail(changes: Iterable[PathChange], *, run_id: str | None = None) -> None:
    """Raise :class:`PathJailError` unless every change is an *addition* under ``data/``.

    Auto-merged predict/evaluate PRs are append-only by construction:
    each writes a fresh ``<...>/<run_id>/`` directory and never touches code,
    workflows, config, or an existing artifact. This enforces exactly that — any
    path outside ``data/``, and any status other than add (modify, delete,
    rename, copy, type-change), is a violation. So is an addition that
    :func:`is_agent_context_path` names an agent instruction file or config
    directory, whatever its case and depth. When ``run_id`` is given, every
    path must also contain that run id, so the change set can only add the current
    run's files.
    """
    violations: list[str] = []
    for change in changes:
        if not _within_data(change.path):
            violations.append(f"{change.path!r} is outside the data/ jail")
        elif change.status != "A":
            violations.append(
                f"{change.path!r} has status {change.status!r}; data PRs only add files"
            )
        elif is_agent_context_path(change.path):
            violations.append(
                f"{change.path!r} is an agent instruction file or config directory; "
                "a data PR may not add one"
            )
        elif run_id is not None and f"/{run_id}/" not in f"/{change.path}":
            violations.append(f"{change.path!r} is not under run id {run_id!r}")
    if violations:
        raise PathJailError("path jail rejected the change set:\n- " + "\n- ".join(violations))


def assert_cleanup_within_jail(changes: Iterable[PathChange]) -> None:
    """Raise :class:`PathJailError` unless every change *deletes* a prediction file.

    The cleanup sweep is the mirror of the append-only writers: it only ever
    removes already-merged predictions for out-of-scope cases, never adds or edits.
    So every change must be a delete (status ``D``) of a file under a
    ``data/cases/<court>/<docket>/events/<event>/predictions/`` subtree — anything
    else (a non-delete status, a path outside that subtree, an ``event.yaml`` /
    ``outcome.json`` one level up, code, a workflow) is a violation. CI enforces this
    on the cleanup PR, so a sweep cannot reach ``main`` having touched anything but
    out-of-scope prediction artifacts.
    """
    violations: list[str] = []
    for change in changes:
        if change.status != "D":
            violations.append(
                f"{change.path!r} has status {change.status!r}; cleanup PRs only delete files"
            )
        elif not _PREDICTIONS_JAIL.match(change.path):
            violations.append(
                f"{change.path!r} is not under a data/cases/**/events/*/predictions/ subtree"
            )
    if violations:
        raise PathJailError("cleanup jail rejected the change set:\n- " + "\n- ".join(violations))


#: The fixed branch the big-case-board lane publishes on. Named here rather than
#: only in the workflow because three surfaces have to agree on it — the
#: producer's push, the `paths` jail's branch selector, and `main-base`'s routing
#: allowlist — and the jail's non-match path is a **pass**, so a drift between
#: them disarms the only thing standing in for a reviewer on an auto-merged lane.
#: A test asserts the literal in all three places.
BOARD_BRANCH = "metrics/big-cases"

#: The board's two artifacts as basenames, in publication order (JSON, then its
#: rendered companion) — the spelling the CLI's `--out` / `--markdown-out`
#: defaults take, and the one the workflow's `git add` pathspec is asserted
#: against.
BOARD_ARTIFACTS = ("big-cases.json", "big-cases.md")

#: The only paths the auto-merged big-case-board PR may carry, as repo-relative
#: paths. A frozen set rather than a prefix: the lane regenerates exactly two
#: files, so "under `metrics/`" would be a wider jail than the producer can ever
#: need. Derived from :data:`BOARD_ARTIFACTS` rather than spelled again, so the
#: files the command writes and the files the jail admits cannot drift apart.
BOARD_JAIL_PATHS = frozenset(f"metrics/{name}" for name in BOARD_ARTIFACTS)


def assert_board_within_jail(changes: Iterable[PathChange]) -> None:
    """Raise :class:`PathJailError` unless every change is one of the board's two files.

    The big-case board is the one auto-merged lane that is not a data-production
    branch: it rewrites two committed artifacts in place rather than adding files
    under ``data/``, so neither of the jails above describes it. What makes
    auto-merging it safe is that its diff is mechanically bounded — a
    regeneration of :data:`BOARD_JAIL_PATHS` and nothing else — and this is where
    that bound is enforced independently of the workflow that produced the
    branch, exactly as the data jail is. A delete is a violation too: the board
    is a committed surface, and the lane has no business removing it.
    """
    violations: list[str] = []
    for change in changes:
        if change.path not in BOARD_JAIL_PATHS:
            violations.append(f"{change.path!r} is not one of the big-case board's artifacts")
        elif change.status not in ("A", "M"):
            violations.append(
                f"{change.path!r} has status {change.status!r}; the board PR only writes files"
            )
    if violations:
        raise PathJailError("board jail rejected the change set:\n- " + "\n- ".join(violations))


#: The fixed branch the contest-forecast lane publishes on, named here for the
#: same reason as :data:`BOARD_BRANCH`: the producer's push, the `paths` jail's
#: selector and `main-base`'s allowlist must agree, and a test asserts it.
CONTEST_BRANCH = "contest/forecast"

#: One contest's two artifacts: its forecast (``contest.forecast_path``) and
#: the reconciliations the forecast is built on (``contest.reconciliations_path``).
_CONTEST_FORECAST = re.compile(
    r"data/contest/[a-z0-9][a-z0-9-]*/contest-(?:forecast|reconciliations)\.json"
)


def assert_contest_within_jail(changes: Iterable[PathChange]) -> None:
    """Raise :class:`PathJailError` unless every change writes a contest artifact.

    The contest-forecast PR merges unattended: its forecast is a byte-stable
    function of the committed ledger, the reviewed mapping and the
    reconciliations beside it, and a reconciliation is bounded by its schema
    and the harness's checks on the response it was written from. What stands
    in for a reviewer is the bound on the diff: a
    ``data/contest/<contest>/contest-forecast.json`` or
    ``contest-reconciliations.json`` written and nothing else.
    A delete is a violation: a committed number is the record that it existed.
    """
    violations: list[str] = []
    for change in changes:
        if not _CONTEST_FORECAST.fullmatch(change.path):
            violations.append(f"{change.path!r} is not a contest artifact")
        elif change.status not in ("A", "M"):
            violations.append(
                f"{change.path!r} has status {change.status!r}; the contest PR only writes files"
            )
    if violations:
        raise PathJailError("contest jail rejected the change set:\n- " + "\n- ".join(violations))


#: The fixed branch the weekly-update history lane publishes on, named here for
#: the same reason as :data:`BOARD_BRANCH`: the producer's push, the `paths`
#: jail's selector and `main-base`'s allowlist must agree, and a test asserts it.
UPDATES_BRANCH = "metrics/public-updates"

#: One week's file in the history (``public_update.archive_path``).
_UPDATE_ARCHIVE = re.compile(r"metrics/updates/([0-9]{4}-W[0-9]{2})\.md")


def _is_iso_week(week: str) -> bool:
    year, number = int(week[:4]), int(week[6:])
    try:
        date.fromisocalendar(year, number, 1)
    except ValueError:
        return False
    return True


def assert_updates_within_jail(changes: Iterable[PathChange]) -> None:
    """Raise :class:`PathJailError` unless every change adds one week's update file.

    The history is write-once, so the lane only ever adds files: a modify or a
    delete would rewrite what the site already published, and is refused like
    any path outside ``metrics/updates/``.
    """
    violations: list[str] = []
    for change in changes:
        match = _UPDATE_ARCHIVE.fullmatch(change.path)
        if match is None or not _is_iso_week(match.group(1)):
            violations.append(f"{change.path!r} is not a weekly update file")
        elif change.status != "A":
            violations.append(
                f"{change.path!r} has status {change.status!r}; the history only adds files"
            )
    if violations:
        raise PathJailError("update jail rejected the change set:\n- " + "\n- ".join(violations))


#: The fixed branch the case-summary lane (`summarize.yml`) publishes on. Its
#: jail is `summary-paths --strict` (:func:`fedcourtsai.summaries.summary_changes`),
#: which lives beside the summary path rules because that module imports this
#: one; the `paths` check runs it with `--any-withdrawal`, admitting summary
#: writes and case-summary deletions and nothing else. Named here for the same
#: reason as :data:`BOARD_BRANCH`: the producer, the `paths` selector and
#: `main-base`'s allowlist must agree, and a test asserts it.
SUMMARIES_BRANCH = "summaries/refresh"

#: The labeling lane's fixed branches, one per frame, each mapped to the one
#: labels artifact that frame's run writes. A run that published nothing lands
#: its spend record alone on the same branch.
LABEL_BRANCHES: dict[str, str] = {
    "qp-topics/refresh": "data/qp-topics/qp-topics.json",
    "qp-topics/applications-refresh": "data/qp-topics/qp-topics-applications.json",
    "qp-topics/petition-dockets-refresh": "data/qp-topics/qp-topics-petition-dockets.json",
    "merits-alignment/side-codes": "data/merits-alignment/alignment-side-codes.json",
}

#: One labeling run's spend record, ``<run_id>-<run_attempt>.json``.
_SPEND_RECORD = re.compile(r"data/qp-topics/spend/[1-9][0-9]*-[1-9][0-9]*\.json")


def assert_labels_within_jail(changes: Iterable[PathChange], *, branch: str) -> None:
    """Raise :class:`PathJailError` unless the change set is one labeling run's output.

    A labels PR carries its frame's labels artifact, written (added on the
    frame's first batch, modified after), and spend records, added; a
    spend-record PR carries the records alone. Anything else — another frame's
    artifact, a deleted or rewritten spend record, any other path — is a
    violation. The bound is on paths: that the artifact only accrues (ledger
    extension and row containment against `main`) is the producer's guard, run
    before the push the merge is pinned to.
    """
    if branch not in LABEL_BRANCHES:
        raise PathJailError(f"{branch!r} is not a labeling branch")
    labels = LABEL_BRANCHES[branch]
    violations: list[str] = []
    for change in changes:
        if change.path == labels:
            if change.status not in ("A", "M"):
                violations.append(
                    f"{change.path!r} has status {change.status!r}; the labels file is only written"
                )
        elif _SPEND_RECORD.fullmatch(change.path) is not None:
            if change.status != "A":
                violations.append(
                    f"{change.path!r} has status {change.status!r}; spend records are only added"
                )
        else:
            violations.append(f"{change.path!r} is not {labels!r} or a spend record")
    if violations:
        raise PathJailError("labels jail rejected the change set:\n- " + "\n- ".join(violations))


#: The fixed branch the weekly metrics refresh publishes on
#: (``metrics_refresh.REFRESH_BRANCH``, which a test holds equal).
REFRESH_BRANCH = "metrics/refresh"

#: The artifacts the refresh regenerates, and so the only paths its PR may
#: carry. Spelled here rather than imported, because ``metrics_refresh``
#: imports this module; a test holds it equal to that module's artifact order.
REFRESH_JAIL_PATHS = frozenset(
    {
        "metrics/leaderboard.json",
        "metrics/claim-scores.json",
        "metrics/miss-review.json",
        "metrics/forecast-document-grades.json",
        "metrics/backtest.json",
        "metrics/statpack.json",
        "metrics/statpack.md",
        "metrics/amicus-line.json",
        "metrics/merits-cuts.json",
        "metrics/docket.json",
        "metrics/docket.md",
        "metrics/big-cases.json",
        "metrics/big-cases.md",
        "data/scope/scope.json",
    }
)


def assert_refresh_within_jail(changes: Iterable[PathChange]) -> None:
    """Raise :class:`PathJailError` unless every change writes a refreshed artifact.

    The refresh reruns deterministic commands whose tests the required `gate`
    re-runs on the PR, so its diff carries no judgement a reviewer adds; what
    bounds it is this jail: :data:`REFRESH_JAIL_PATHS`, written, and nothing
    else. `metrics/README.md`, the registered reading rules, is outside it.
    """
    violations: list[str] = []
    for change in changes:
        if change.path not in REFRESH_JAIL_PATHS:
            violations.append(f"{change.path!r} is not an artifact the metrics refresh writes")
        elif change.status not in ("A", "M"):
            violations.append(
                f"{change.path!r} has status {change.status!r}; the refresh only writes files"
            )
    if violations:
        raise PathJailError("refresh jail rejected the change set:\n- " + "\n- ".join(violations))


@dataclass(frozen=True)
class UnionReport:
    """What one cell artifact's add-only union onto the branch checkout did.

    Paths are relative to the unioned ``data/`` root, each list sorted. ``added``
    landed in the checkout; ``identical`` already sat there byte-for-byte (another
    cell's copy of the same materialized event, or content that merged meanwhile);
    ``refused`` differed from the checkout's copy and was left alone.
    """

    added: tuple[str, ...]
    identical: tuple[str, ...]
    refused: tuple[str, ...]


def union_cell_tree(source: Path, dest: Path) -> UnionReport:
    """Union one cell's ``data/`` subtree onto ``dest``, honoring the add-only jail.

    A cell's artifact carries its whole ``data/`` tree as checked out at the run's
    start, not only the files the cell wrote. The matrix runs long, and the
    deterministic writers (live/seed/pull) advance ``main`` concurrently — so a
    pre-existing file in the artifact can be *older* than the branch's copy, and
    copying it wholesale would silently revert the authoritative version, then
    trip the jail and strand the whole run's output behind a draft. The union
    therefore enforces the jail's contract at write time: a file absent from
    ``dest`` is copied (a cell output, or a newly materialized event definition);
    one already present with identical bytes is skipped; one already present with
    *different* bytes is refused — the branch keeps its own copy, and the caller
    surfaces the refusal. Symlinks are refused and never followed (no cell
    legitimately writes one), and a path whose ``dest`` counterpart is not a plain
    file is refused rather than guessed at.

    A missing ``source`` is an empty union, not an error: a cell salvaged after an
    early death may never have produced a ``data/`` tree at all. Any ``OSError``
    on a single file (a torn extraction, a path whose ancestor is a plain file, a
    permission oddity) refuses that file rather than propagating — one bad path
    must never abort the collect loop and strand every cell's output.
    """
    added: list[str] = []
    identical: list[str] = []
    refused: list[str] = []
    if source.is_symlink() or not source.is_dir():
        return UnionReport((), (), ())
    dest_real = os.path.realpath(dest)
    for root, dirs, files in os.walk(source, followlinks=False):
        root_path = Path(root)
        for name in list(dirs):
            if (root_path / name).is_symlink():
                dirs.remove(name)
                refused.append(str((root_path / name).relative_to(source)))
        for name in files:
            src = root_path / name
            rel = str(src.relative_to(source))
            try:
                if src.is_symlink():
                    refused.append(rel)
                    continue
                target = dest / rel
                # A symlinked intermediate already in the checkout would carry
                # the write outside dest; resolve and contain before touching.
                parent_real = os.path.realpath(target.parent)
                if parent_real != dest_real and not parent_real.startswith(dest_real + os.sep):
                    refused.append(rel)
                    continue
                if target.is_symlink() or target.is_dir():
                    refused.append(rel)
                    continue
                if target.is_file():
                    if target.read_bytes() == src.read_bytes():
                        identical.append(rel)
                    else:
                        refused.append(rel)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, target)
                added.append(rel)
            except OSError:
                refused.append(rel)
    return UnionReport(tuple(sorted(added)), tuple(sorted(identical)), tuple(sorted(refused)))


FORWARD_REFUSAL_GATES: tuple[str, ...] = ("record", "snapshot", "poll")
"""The forward gates whose refusal means the event is already resolved.

``record``: the committed ledger or the corpus already holds the event's
outcome. ``snapshot``: the stored snapshot's own text discloses it. ``poll``:
the live docket, polled just before minting, shows it. The staleness bound is
deliberately absent: a stale snapshot says the pipeline is behind, not that the
event is over, so a cell it refuses stays an ordinary no-output cell.
"""


@dataclass(frozen=True)
class ForwardRefusal:
    """A forward cell the forward gate refused because its event is already resolved.

    ``provision-snapshot --refusal-out`` writes it at the refusal, and the cell's
    status step copies it into ``status.json``. A designed refusal, not a
    failure: no engine ran, so it is kept out of the no-output facts the attempt
    cap counts and out of the missing-engine and stall checks, and rolled up on
    its own so the run says what it declined. ``gate`` is one of
    :data:`FORWARD_REFUSAL_GATES`; ``at`` is when the gate read the state it
    refused on (the poll's own time for ``poll``).
    """

    gate: str
    at: str
    reason: str

    def as_record(self) -> dict[str, str]:
        return {"gate": self.gate, "at": self.at, "reason": self.reason}

    @classmethod
    def from_status(cls, value: object) -> ForwardRefusal | None:
        if not isinstance(value, dict):
            return None
        gate, at, reason = value.get("gate"), value.get("at"), value.get("reason")
        if gate not in FORWARD_REFUSAL_GATES:
            return None
        # The time reaches a PR body and an issue comment, so only a parseable
        # timestamp is kept; anything else reads as a malformed record.
        if not isinstance(at, str):
            return None
        try:
            datetime.fromisoformat(at)
        except ValueError:
            return None
        return cls(gate=str(gate), at=at, reason=str(reason or ""))


@dataclass(frozen=True)
class CellStatus:
    """One matrix cell's outcome, read from the status JSON it uploaded.

    ``artifact_dir`` is the cell's directory under the collect job's download root
    (the parent of its ``status.json``); the workflow unions that subtree's
    ``data/`` add-only into the PR it belongs to.

    ``engine_deadline`` records that the engine watchdog acted at the configured
    engine deadline (its ``FIRED`` or ``STOOD_DOWN`` marker), read by the cell's
    disarm step from the runner-local bundle. It only names the cause of a stop
    in the run's tables — beside "no output" for a cell that wrote nothing, and
    in place of "agent stopped early" for one that did; it never makes a cell
    ready. A ``status.json`` without the field reads as ``False``.
    """

    court: str
    docket: int
    event_id: str
    actor: str
    run_id: str
    produced: bool
    validated: bool
    agent_ok: bool
    artifact_dir: str
    engine_deadline: bool = False
    forward_refusal: ForwardRefusal | None = None

    @property
    def ready(self) -> bool:
        """A cell is ready only if its agent finished, wrote output, and it validated."""
        return self.produced and self.validated and self.agent_ok

    @property
    def deadline_note(self) -> str:
        """`` (engine deadline reached)`` when the watchdog acted at the deadline, else empty."""
        return " (engine deadline reached)" if self.engine_deadline else ""

    @property
    def _reason(self) -> str:
        if not self.produced:
            return f"no output{self.deadline_note}"
        if not self.agent_ok:
            if self.engine_deadline:
                return "engine deadline reached"
            return "agent stopped early"
        if not self.validated:
            return "failed validation"
        return "ready"

    @classmethod
    def from_dict(cls, data: dict[str, object], *, artifact_dir: str) -> CellStatus:
        return cls(
            court=str(data["court"]),
            docket=int(str(data["docket"])),
            event_id=str(data["event_id"]),
            actor=str(data["actor"]),
            run_id=str(data["run_id"]),
            produced=bool(data["produced"]),
            validated=bool(data["validated"]),
            agent_ok=bool(data["agent_ok"]),
            artifact_dir=artifact_dir,
            engine_deadline=data.get("engine_deadline") is True,
            forward_refusal=ForwardRefusal.from_status(data.get("forward_refusal")),
        )


@dataclass(frozen=True)
class ExpectedCell:
    """One cell the plan queued — the identity a ``status.json`` must match.

    Read from the plan job's matrix, which is the only record of what a run was
    *supposed* to produce. The cell census cannot supply it: a cell that never
    uploaded leaves no ``status.json``, so without the matrix it is
    indistinguishable from a cell that was never queued.
    """

    actor: str
    court: str
    docket: int
    event_id: str

    @classmethod
    def from_matrix_entry(cls, entry: dict[str, object]) -> ExpectedCell:
        """Parse one ``include[]`` entry from ``predict-matrix`` / ``evaluate-matrix``."""
        actor = entry.get("predictor_id") or entry.get("evaluator_id")
        if actor is None:
            raise ValueError("matrix entry has neither predictor_id nor evaluator_id")
        return cls(
            actor=str(actor),
            court=str(entry["court"]),
            docket=int(str(entry["docket"])),
            event_id=str(entry["event_id"]),
        )


def cell_artifact_name(role: FinalizeRole, cell: ExpectedCell) -> str:
    """The artifact name a cell uploads, rebuilt from its identity.

    Mirrors the ``name:`` expression on the cell workflows' upload step. That
    coupling is unavoidable — the upload name is a workflow expression and cannot
    call this — so it is asserted by a workflow test rather than left to drift.
    Used to tell a cell whose artifact *failed to transfer* (recoverable: re-run
    collect) from one that *never uploaded at all* (the cell died; needs a
    re-queue), since both are absent from the census.
    """
    return f"{role.value}-{cell.actor}-{cell.court}-{cell.docket}-{cell.event_id}"


def run_branch(role: FinalizeRole, run_id: str, *, suffix: str = "") -> str:
    """The branch one of a run's collect PRs is pushed to.

    Run-scoped by construction, so a rerun of `collect` force-pushes over its
    own previous attempt rather than stacking a second branch. ``suffix``
    separates the kinds a single run can open — the draft salvage branch and
    the facts-only one — from the ready branch that carries the run's output.

    Spelled here rather than at each call site because the plan-time
    stranded-run guard reads the name back (:func:`parse_run_branch`): a guard
    that parsed a spelling the writer had drifted away from would silently stop
    matching, which is a re-spend rather than a failure.
    """
    return f"{role.value}/run-{run_id}{suffix}"


# The inverse of `run_branch`. The run id is a fixed-width UTC stamp
# (`ids.run_id`), so it anchors the split even though a suffix may follow;
# any suffix is accepted, including one no writer produces, because a branch a
# maintainer opened by hand to salvage a withheld run carries the run's output
# just as the writer's own branch would.
_RUN_BRANCH_RE = re.compile(
    r"^(?P<role>[a-z]+)/run-(?P<run_id>\d{8}T\d{6}Z)(?P<suffix>-[A-Za-z0-9._-]+)?$"
)


def parse_run_branch(role: FinalizeRole, ref: str) -> str | None:
    """Read a run's pipeline run id back out of a collect branch name.

    For the plan-time stranded-run guard, which knows a run's *database* id and
    must decide whether that run's collect PR has merged: the PR carries the
    pipeline run id in its head ref and nothing else that ties it to a run.
    Returns ``None`` for any ref that is not this role's run branch, so an
    unrelated head is ignored rather than guessed at.
    """
    match = _RUN_BRANCH_RE.match(ref)
    if match is None or match["role"] != role.value:
        return None
    return str(match["run_id"])


# The inverse split of `cell_artifact_name`. Three anchors make it unambiguous
# although both the actor id and the event id carry hyphens: an event id always
# begins `evt-` (`ids.event_id`), a docket is an integer, and a court id carries
# no hyphen. Example name: `predict-gemini-baseline-scotus-9026000183-evt-petition-arrival`.
_CELL_ARTIFACT_RE = re.compile(
    r"^(?P<role>[a-z]+)-(?P<actor>.+)-(?P<court>[^-]+)-(?P<docket>\d+)-(?P<event_id>evt-.+)$"
)


def parse_cell_artifact_name(role: FinalizeRole, name: str) -> ExpectedCell | None:
    """Read a cell's identity back out of its artifact name, or ``None``.

    The inverse of :func:`cell_artifact_name`, for the one caller that has the
    name and nothing else: the plan-time stranded-run guard, which *lists* a
    past run's artifacts rather than downloading them, and so must decide from
    the name alone whether a cell it is about to mint already ran.

    The parse is round-tripped through :func:`cell_artifact_name` before it is
    returned, so the two spellings of the convention cannot drift apart — a name
    this reads but cannot rebuild is reported unreadable rather than acted on,
    because a guessed split would name the wrong cell.

    The round trip cannot separate a genuinely ambiguous name, since both splits
    rebuild the same string: an event id that itself embedded ``-<digits>-evt-``
    would surrender its leading segments to the actor. That costs nothing, because the
    caller matches the result against real cells rather than trusting it — a
    mis-split yields a predictor id no registry holds, so the cell is minted
    rather than wrongly withheld.
    """
    match = _CELL_ARTIFACT_RE.match(name)
    if match is None or match["role"] != role.value:
        return None
    try:
        docket = int(match["docket"])
    except ValueError:
        # A digit run past the interpreter's int-parsing limit. Unreachable
        # through a real artifact name, and unreadable is the honest verdict —
        # the caller degrades one record rather than the whole census.
        return None
    cell = ExpectedCell(
        actor=match["actor"],
        court=match["court"],
        docket=docket,
        event_id=match["event_id"],
    )
    return cell if cell_artifact_name(role, cell) == name else None


#: The mark a review-hold auto-released round's commit carries in its subject —
#: a predict or evaluate round's ready commit (:func:`collect_plan`), a
#: summarize run's publish commit — and what
#: :func:`fedcourtsai.review_hold.count_auto_released` counts on ``main``.
AUTO_RELEASED_MARKER = "[auto-released]"


@dataclass(frozen=True)
class PrPlan:
    """One PR the collect job should open: ready or partial."""

    branch: str
    commit_message: str
    title: str
    body: str
    draft: bool
    artifact_dirs: tuple[str, ...]


@dataclass(frozen=True)
class CollectPlan:
    """The aggregate decision for a run.

    ``ready`` is the one auto-merging PR (None if no cell finished cleanly);
    ``partial`` is the one draft PR carrying *salvageable* output a maintainer
    finishes (None if there is nothing to salvage); ``skipped`` are the cells that
    produced no output at all — nothing to commit, only worth a warning so the run
    never silently drops a cell. ``flags_markdown`` is the run's rolled-up agent
    flags (empty when none); it is also appended to whichever PR body the run
    opens, so the workflow can surface it in the Actions summary even when no PR is.
    ``feedback_comment`` wraps that same roll-up for the long-lived agent-feedback
    tracking issue (empty when no flags), so a note reaches a durable, centralized
    home even when a fully-failed run opens no PR.

    ``stalled`` is the infrastructure-failure signal: no cell produced output
    **and** no agent finished cleanly — the cells died before (or while) their
    agents ran, as opposed to agents that ran and legitimately produced nothing.
    The collect job reports the stall only when this is true, so a genuine
    "nothing to do" run stays quiet.

    ``dead_actors`` are the engines that produced 0 of their cells this run — a
    whole engine absent from the tournament (e.g. quota exhaustion), as opposed
    to the per-cell ``skipped`` gaps. Because the live queue is
    transition-driven (it never re-queues a gap), a fully-absent engine would
    otherwise let the ready PR present a third of the board as silently
    missing; ``collect_plan`` therefore withholds the close and names the gap,
    so the round reads as incomplete.

    ``noun`` is the role's judgment word ("prediction" / "evaluation"). It rides
    on the plan so the collect action can render its per-cell warnings from the
    same mapping that names the PR title and commit message, rather than
    re-deriving the role's vocabulary in shell and letting the two drift.

    ``salvage`` are the cells that wrote output but stopped early or failed
    validation — the ones the draft PR carries. It rides on the plan (rather than
    living only inside ``partial``'s opaque ``artifact_dirs``) so that
    :func:`cell_failures` can name them: a salvage cell ran and produced no
    *usable* artifact, so it is a per-cell failure that counts toward the attempt
    cap alongside ``skipped`` and ``uncovered_cells``.

    ``facts_only`` is the small auto-merging PR a *wholesale-failed* run opens to
    persist its per-cell failure facts when there is no ``ready`` and no
    ``partial`` PR to carry them (every cell was skipped, died, or otherwise left
    nothing to commit). Without it the ``attempt.json`` files
    :func:`cell_failures` computes would be written to the runner's checkout and
    then thrown away with it, so a persistently-100%-failing narrow run's attempt
    cap would never advance. Non-None exactly when ``ready`` and ``partial`` are
    both None **and** there is at least one failed cell; the workflow drives it
    through the same branch/gate/push loop as the other two kinds. It carries no
    ``Closes #`` — the run genuinely failed, so nothing it might close is
    settled by it — and its body is deterministic (no agent free text), so the
    secret scan cannot withhold the very facts it exists to persist.

    ``throttle_markdown`` is the harness-side counterpart of ``flags_markdown``:
    the warning that the shared upstream quota starved this run's retrieval,
    counted from the cells' own captured results rather than from an agent's
    account of them. It carries either the observed throttling or — where no
    cell could have shown any — the fact that the run was capture-blind, and is
    empty on a run that was genuinely clean. When non-empty it is appended
    ahead of the flags to whichever PR body opens, ``facts_only`` included:
    starvation is a live candidate cause of the wholesale failure that PR
    exists for.

    ``prior_availability_markdown`` is the other half of that question, and the
    one about the corpus rather than the upstream: whether the cells that asked
    the corpus index for priors got them. It travels the same way — appended to
    whichever PR body opens, ``facts_only`` included — and carries the
    code-mode capture tripwire beside it, because that is the blindness bound
    on its own count.

    ``self_provisioned_markdown`` is the third of that family and the one about
    the *guaranteed-common input*: which cells fetched a court filing from
    outside the provisioned ``record/documents/`` set, and whose. It travels the
    same way as the throttle note — appended to whichever ready or draft PR body
    opens — and is empty on a run where no cell did. Not the facts-only body: a
    wholesale-failed run produced no predictions for the record to be a
    comparability note about.

    ``stakes_read_markdown`` asks the same shape of question of the run's *own
    output* rather than of its inputs: how many of this run's predictions landed
    without a ``big_case_score``, and whose. It travels the same way, minus the
    facts-only body — a wholesale-failed run has no predictions to census, and
    that body's whole property is that it carries no agent-written text. Unlike
    the two above it is also echoed into the collect job's Actions summary,
    because nothing else reports a missing stakes read at all: it fails no cell
    and trips no gate. That echo passes the flag roll-up's secret-scan gates,
    since the cells and predictors it names are named by the ids their own
    ``prediction.json`` carries.

    ``served_models_markdown`` names the cells whose engine log says they ran on
    a model other than the one requested (``usage.json`` ``served_models``).
    It travels like the throttle note, and is empty on a run where every
    legible log named the requested model.
    """

    ready: PrPlan | None
    partial: PrPlan | None
    skipped: tuple[CellStatus, ...] = ()
    flags_markdown: str = ""
    throttle_markdown: str = ""
    prior_availability_markdown: str = ""
    self_provisioned_markdown: str = ""
    stakes_read_markdown: str = ""
    served_models_markdown: str = ""
    forward_refusals: tuple[CellStatus, ...] = ()
    forward_refusals_markdown: str = ""
    feedback_comment: str = ""
    stalled: bool = False
    dead_actors: tuple[str, ...] = ()
    noun: str = ""
    missing_artifacts: tuple[str, ...] = ()
    uncovered_cells: tuple[ExpectedCell, ...] = ()
    salvage: tuple[CellStatus, ...] = ()
    facts_only: PrPlan | None = None


def _table(cells: Sequence[CellStatus], *, with_reason: bool) -> str:
    header = "| predictor | case | event |" + (" reason |" if with_reason else "")
    rule = "|---|---|---|" + ("---|" if with_reason else "")
    rows = []
    for c in cells:
        row = f"| `{c.actor}` | `{c.court}/{c.docket}` | `{c.event_id}` |"
        if with_reason:
            row += f" {c._reason} |"
        rows.append(row)
    return "\n".join([header, rule, *rows])


# info carries no icon (its glyph is visually ambiguous and adds nothing).
_SEVERITY_ICON = {FlagSeverity.blocker: "🛑", FlagSeverity.warning: "⚠️"}


def _md_cell(value: object) -> str:
    """Render one markdown table cell from agent-authored text, kept on one line.

    Flag messages are agent output, so collapse newlines and escape the pipe that
    would otherwise break the table; the schema already caps the length.
    """
    return " ".join(str(value).split()).replace("|", "\\|") or "—"


# The columns a maintainer triages flags on, shared by every flag table.
FLAGS_TABLE_HEADER = (
    "| severity | category | source | actors | case | event | note |\n|---|---|---|---|---|---|---|"
)


def _group_row(group: FlagGroup) -> str:
    """One collapsed row: every actor who raised the theme, each distinct note once."""
    severity = group.severity
    actors = ", ".join(f"`{_md_cell(actor)}`" for actor in group.actors)
    if len(group.actors) > 1:
        actors += f" ({len(group.actors)})"
    if len(group.runs) > 1:
        actors += f" · {len(group.runs)} runs"
    notes = []
    for message, writers in group.notes.items():
        note = _md_cell(message)
        if len(group.actors) > 1:
            note = f"{', '.join(f'`{_md_cell(w)}`' for w in writers)}: {note}"
        notes.append(note)
    if group.theme is not None:
        notes.append(f"_tracked in #{group.theme.issue}_")
    elif group.issue is not None:
        notes.append(f"_cites #{group.issue}_")
    category = _md_cell(group.category)
    if group.theme is not None:
        category += f" · {_md_cell(group.theme.id)}"
    event = f"`{_md_cell(group.event_id)}`" if group.event_id else "—"
    return (
        f"| {_SEVERITY_ICON.get(severity, '')} {severity.value} | {category} "
        f"| {group.source.value} | {actors} | `{_md_cell(group.case_id)}` | {event} "
        f"| {' <br> '.join(notes)} |"
    )


def _tracked_lines(rollup: FlagRollup) -> list[str]:
    return [
        f"- tracked in #{t.theme.issue} ({_md_cell(t.theme.summary)}): {t.flags} flag(s) "
        f"from {t.actors} actor(s) on {t.cases} case(s)"
        for t in rollup.tracked
    ]


def flags_table(flag_sets: Sequence[AgentFlags], themes: Sequence[FlagTheme] | None = None) -> str:
    """Render flag sets as one collapsed, severity-sorted markdown block, or ``""``.

    The shared body behind both the per-run roll-up (:func:`render_flags`) and the
    run-ops report's open-flags section. Flags are collapsed by ``(case, event,
    source, theme)`` (:func:`fedcourtsai.agent_flags.roll_up`): one row per group,
    loudest severity first, naming every actor who raised it and each distinct note
    once, so sibling actors and repeat runs on one event read as one row rather
    than one per actor. An agent flag matching a tracked theme (``themes``,
    defaulting to the committed map) is not listed; it is counted under the table
    against its issue, so a new theme stands out. A ``blocker`` or ``normalised``
    flag is listed whether tracked or not. Flag messages are free text written by
    the cell's agent or, where the harness raised a finding about the cell, by a
    harness step, so each note is collapsed to one line and pipe-escaped. Returns
    ``""`` when no set raised a flag.
    """
    rollup = roll_up(flag_sets, themes)
    if rollup.total == 0:
        return ""
    blocks = []
    if rollup.groups:
        rows = "\n".join(_group_row(group) for group in rollup.groups)
        blocks.append(f"{FLAGS_TABLE_HEADER}\n{rows}")
    if rollup.tracked:
        blocks.append(
            "Already tracked, counted rather than listed:\n\n" + "\n".join(_tracked_lines(rollup))
        )
    return "\n\n".join(blocks)


def flags_tally(flag_sets: Sequence[AgentFlags], themes: Sequence[FlagTheme] | None = None) -> str:
    """The count that heads a flag table: rows, then three overlapping counts.

    The three are not a partition of the total: a malformed file carried
    verbatim is both harness-written and a normalised cell. So each is stated on
    its own, and the normalised count is of *cells*, one per malformed file, not
    of the flags its normalisation produced.
    """
    rollup = roll_up(flag_sets, themes)
    tracked = sum(t.flags for t in rollup.tracked)
    parts = [f"{rollup.total} flag(s) in {len(rollup.groups)} row(s)"]
    if rollup.harness:
        parts.append(f"{rollup.harness} flag(s) written by the harness")
    if rollup.normalised_cells:
        parts.append(
            f"{rollup.normalised_cells} cell(s) whose malformed flags.json the harness normalised"
        )
    if tracked:
        parts.append(f"{tracked} flag(s) on tracked theme(s), counted below")
    return "; ".join(parts)


def render_flags(flag_sets: Sequence[AgentFlags], themes: Sequence[FlagTheme] | None = None) -> str:
    """Roll a run's per-cell ``flags.json`` into one markdown section, or ``""``.

    Collapsed by case, event, source and theme (:func:`flags_table`), loudest
    severity first, so a maintainer reading the run PR (or the Actions summary, or
    the agent-feedback issue) sees each note surfaced against a cell — a
    data-quality problem, a scope question, the reason a cell was blocked — once,
    with the actors who raised it, rather than buried across the run's
    ``reasoning.md`` files. Most are the agent's own; some are the harness's
    findings about the cell (``source: harness``), written into the same file by
    ``stamp-cell``. The tally line counts those, the cells whose malformed file
    the harness normalised rather than let fail the cell, and the flags on themes
    an issue already tracks: three overlapping counts, not a partition. Returns
    the empty string when no cell raised a flag, so the caller can omit the
    section entirely.
    """
    table = flags_table(flag_sets, themes)
    if not table:
        return ""
    count = sum(len(fs.flags) for fs in flag_sets)
    return (
        f"## 🚩 Agent flags ({count})\n\n"
        "Structured notes surfaced against this run's cells, for triage — the "
        "agents' own, plus any the harness raised.\n\n"
        f"{flags_tally(flag_sets, themes)}.\n\n" + table
    )


@dataclass(frozen=True)
class ThrottleRollup:
    """What this run's cell retrieval logs say about being starved by the quota.

    Counted over the **manifest-tool** calls whose result condition was legible
    (``fedcourtsai.schemas.observed_mcp_conditions``), which is the same
    denominator each log's own ``throttled_calls`` and the corpus rollup's
    per-engine rate use. Both of its exclusions drop calls that could never have
    shown a throttle: a builtin, which does not talk to the upstream this quota
    belongs to, and a call whose result and outcome no log captured.

    ``cells`` therefore counts only the logs that could have shown one;
    ``blind_cells`` counts the rest — a cell that called no manifest tool, or
    one whose log carries no result condition (a Gemini log captured before its
    rows carried the call's logged outcome) — separately rather than as clean
    cells, because a cell that could not be observed is not evidence that
    nothing happened to it.
    """

    cells: int = 0
    throttled_cells: int = 0
    calls: int = 0
    throttled_calls: int = 0
    blind_cells: int = 0


def render_throttle_note(rollup: ThrottleRollup | None) -> str:
    """The run PR's warning about what the upstream quota did to this run.

    Two things can be worth saying, and a run says at most one. A **throttle**
    was observed → the count, its denominator, and what it costs a reader. No
    throttle was observed *and no cell could have shown one* → the shorter line
    that the run is capture-blind, which is a different claim from a clean run
    and the one a maintainer would otherwise draw by default.

    Everything else returns ``""``, and that includes the genuinely clean run:
    a standing "0 throttled" paragraph on a surface read once per run is noise
    that trains the eye to skip exactly the place the warning will one day
    appear. The corpus-wide tool-usage report makes the opposite choice on
    purpose — a diagnostic's reader needs to see that the question was asked.
    """
    if rollup is None:
        return ""
    if rollup.throttled_calls == 0:
        if rollup.cells or not rollup.blind_cells:
            return ""
        # Logs exist and not one of them could have shown a throttle. Silence
        # here would be read as a clean run, which is the reading this whole
        # marker exists to make impossible.
        return (
            f"**Retrieval throttling was not observable this run**: none of "
            f"{rollup.blind_cells} cell log(s) captured a manifest-tool result condition, "
            f"so no cell could have been seen being rate-limited. Capture-blind, not "
            f"throttle-free — a log whose rows carry no result condition and a cell "
            f"that called no manifest tool both land here, and "
            f"neither is evidence that the shared quota was not in the way."
        )
    blind = (
        f" {rollup.blind_cells} further cell(s) captured no result and could not be "
        f"observed either way."
        if rollup.blind_cells
        else ""
    )
    return (
        f"⚠️ **Retrieval was throttled this run**: {rollup.throttled_calls} of "
        f"{rollup.calls} manifest-tool result(s) whose condition capture could read came "
        f"back rate-limited — the shape an upstream HTTP 429 takes, which is what the "
        f"CourtListener MCP server renders a quota refusal as — across "
        f"{rollup.throttled_cells} of {rollup.cells} cell log(s) whose results were "
        f"legible.{blind} Those cells retrieved less than an unthrottled cell would have "
        f"— the shared daily quota, not the agent — so read their coverage, and any "
        f"comparison that puts them beside a well-fed cell, with that in mind. The count "
        f"is a floor: a call whose result and outcome never reached the log cannot be "
        f"counted, a gemini call is read from its logged outcome alone and so shows only "
        f"a 429 the server raised as an error, a builtin's result is not read for this at "
        f"all, and a cell that gave up on a call leaves no row."
    )


# The freeform builtin a code-mode engine is given in place of direct tool
# exposure; capture mints the parent row under this name, and the manifest
# calls the program makes are lifted out of its source into rows of their own
# marked `code_mode_source`, or read from the engine's record of each call it
# settled (`completed_item`). A parent standing beside neither kind of row is what
# :func:`code_mode_lift_blind` keys on. Held here rather than imported so the
# retrieval parser stays the one place that mints rows; a test pins the two
# spellings together so a rename fails rather than silences the tripwire.
CODE_MODE_PARENT_TOOL = "exec"

# The corpus-CLI commands that pull priors, as they appear in a captured
# command line — the same pair `tooling.json`'s `used_corpus_query` asks the
# cell about, so the harness-observed side and the self-reported side
# denominate over one command family rather than two. Lenient about the
# command's surroundings, because a row keeps only a 500-character slice of its
# params and the invocation carries whatever prefix the cell typed (`uv run`, a
# `timeout`): the pattern matches wherever in the command it sits.
#
# Strict about one thing, because it is the difference between a query and a
# reading of the manual: `--help` does not touch the corpus. A cell that ran
# `fedcourts query --help`, read the flags, and decided the committed statpack
# answered its question **declined** — counting that as a service failure would
# report a choice as an outage, and it is the single commonest shape a
# code-mode cell's program takes.
_CORPUS_QUERY_RE = re.compile(r"\bfedcourts\s+(?:query|open-events)\b(?![\s\"'\\]*(?:--help|-h)\b)")
# Where one command in a captured line ends and the next begins. Only the
# segment a match sits in decides whether it is an invocation, so a chained
# `cat schemas/... && uv run fedcourts query ...` is still a query.
_SHELL_SEGMENT_RE = re.compile(r"[\n;|&]+")
# Commands that take the corpus CLI's *name* as a pattern or a path rather than
# running it — a cell grepping `docs/cli.md` for the flags asked the
# repository, not the corpus.
_READS_THE_NAME_RE = re.compile(r"\b(?:rg|ripgrep|grep|egrep|fgrep|sed|awk|less|head|tail)\b")

# How many starved cells the note names before it summarizes the rest. The
# names are the actionable part — they say which predictions to read as
# prior-thin — but a wide run could starve dozens, and a PR body that is mostly
# one paragraph of cell ids stops being read at all.
_NAMED_CELL_CAP = 8


#: The code-mode builtins that **run a command**, out of the enumerated set the
#: retrieval lift mints rows for. The others carry text the program wrote
#: — a patch body, a plan step, an image path, a tool-search query — and their
#: argument text becomes
#: the row's query slice verbatim, so a plan step reading "pull priors with
#: `fedcourts query`" or a patch that writes the attempted command into the
#: cell's own `retrieval.md` would otherwise be counted as the invocation it
#: describes. That is the same confusion between running a command and writing
#: one down that the shell-class screen exists to prevent, arriving by another
#: door. `test_the_command_running_builtins_are_a_subset_of_what_the_lift_mints`
#: pins this against the lift's own list, so a name added there is classified
#: rather than silently admitted.
CODE_MODE_SHELL_BUILTINS = frozenset({"exec_command", "write_stdin"})


def _ran_commands(call: RetrievalCall) -> bool:
    """Whether this row is one a corpus query could have been *run* from.

    Two shapes qualify, and the second is the whole reason this is a function
    rather than one comparison:

    * a **shell** call — which engine spellings those are comes from
      :func:`~fedcourtsai.blinding.neutral_tool_class`, the one place this
      vocabulary is defined, rather than a second copy that would drift from
      it;
    * a row **lifted out of a code-mode program's source** naming one of the
      command-running builtins (:data:`CODE_MODE_SHELL_BUILTINS`). A code-mode
      cell runs every command from inside a program, so those rows are its
      shell, and reading only the first shape would count such a cell's corpus
      attempts at nearly zero however many it made.

    What neither shape admits is a row that merely *carries* the command as
    content — a ``Write`` of the cell's own ``retrieval.md`` describing what it
    tried, or the patch/plan builtins that do the same from inside a program —
    which is why both tests are on the tool rather than on the text. A lifted
    row is weaker evidence than a shell row either way, since the lift reads
    program *text*: a call site in an untaken branch counts though it never
    ran. The note this feeds is advisory and says so.
    """
    if neutral_tool_class(call.tool) == "shell":
        return True
    return call.call_source == "code_mode_source" and call.tool in CODE_MODE_SHELL_BUILTINS


def attempted_corpus_query(calls: Sequence[RetrievalCall]) -> bool:
    """Whether this cell's captured shell ran a corpus-prior query at least once.

    The harness-observed half of :class:`PriorAvailabilityRollup` — read from
    the cell's own ``retrieval_log.json`` rather than from what the agent said
    about its tooling. Three screens, and each drops a row where the command's
    *name* appears but no query ran, because every one of those would otherwise
    report a cell's choice as the corpus failing it:

    * the row must be one a command could have been run from
      (:func:`_ran_commands`) — otherwise a cell that only *wrote* the command
      into its own ``retrieval.md``, describing what it tried, would read as
      having run it;
    * the subcommand must not be immediately followed by ``--help`` / ``-h``
      (:data:`_CORPUS_QUERY_RE`) — a flag further along the line is not
      screened, which errs toward counting the attempt;
    * and the command *segment* it sits in must not be a `grep`-alike reading
      the corpus CLI's name out of this repository's docs.

    A command run through a builtin the program reached by computed index
    (``tools[name](...)``) is not counted either: that row names no tool, so
    nothing says it ran a command.

    What survives is still syntactic, and still misses in one direction: an
    invocation past a row's 500-character query cut is not counted at all. That
    bites hardest on a code-mode parent, whose slice holds only the head of a
    whole program — which is why the lifted rows count too, each carrying one
    call at its own head. What no row can show is a command the lift never
    matched, and nothing here watches for that: :func:`code_mode_lift_blind`
    beside it keys on the *manifest* half of the lift, so it is correlated with
    this count's coverage rather than a bound on it — a drift in the *builtin*
    idiom would empty this count for every code-mode cell and leave the
    tripwire silent. The note both feed is advisory, and says so.
    """
    for call in calls:
        if not _ran_commands(call):
            continue
        text = call.query or ""
        for match in _CORPUS_QUERY_RE.finditer(text):
            segment = _SHELL_SEGMENT_RE.split(text[: match.start()])[-1]
            if not _READS_THE_NAME_RE.search(segment):
                return True
    return False


def code_mode_lift_blind(calls: Sequence[RetrievalCall]) -> bool:
    """Whether this cell ran a code-mode program and nothing was lifted from it.

    The tripwire on the capture path the attempt count depends on. A code-mode
    cell reaches everything — manifest tools and the shell alike — from inside
    the program one freeform :data:`CODE_MODE_PARENT_TOOL` call carries, so the
    only rows that can name what it did are the ones capture lifts out of that
    program's source. Parents with no lifted row beside them is the shape a
    lift that stopped matching the engine's calling idiom leaves.

    Keyed on the **manifest** lifted rows, because capture lifts two idioms out
    of that source and each fails on its own. A program's builtin calls are the
    commoner shape by far, so a run whose manifest idiom stopped matching still
    mints lifted rows — and a tripwire that counted those would go quiet
    exactly where the manifest spelling drifted, which is the drift it exists
    to catch. A manifest call the engine recorded settling (``completed_item``)
    counts with them: where a rollout carries those, capture mints the
    program's manifest calls from them and lifts no manifest site. The
    asymmetry is deliberate and it leaves the other half
    unwatched: a rename on the *builtin* side trips nothing here, and shows up
    instead as a code-mode cell's capture rate climbing back toward 1.0 while
    its program does all the work.

    It is a hint, not a finding, and it is loose at both ends. A program that
    genuinely called no manifest tool leaves the same shape as a lift that
    matched nothing, and the rows cannot separate the two. Nor can they
    separate a code-mode parent from an ordinary shell call an engine happens
    to spell the same way: the parser distinguishes them by the transcript
    item's *type*, which no field of the row records. That is exactly why it is
    worth printing — the reading a maintainer would otherwise default to is
    that the cell simply retrieved nothing.
    """
    return any(call.tool == CODE_MODE_PARENT_TOOL for call in calls) and not any(
        call.call_source in ("code_mode_source", "completed_item")
        and normalize_call(call.tool) is not None
        for call in calls
    )


@dataclass(frozen=True)
class PriorAvailabilityRollup:
    """Whether this run's corpus priors actually reached the cells that asked.

    A cell whose ``fedcourts query`` times out against the corpus index is not
    a failed cell: it finishes, predicts from whatever else it had, and the
    only trace is one line in its own ``tooling.json``. Across a fan-out that
    is invisible, which is what this counts — the run-level rate at which the
    corpus-prior channel served the cells that reached for it.

    The two sides are **different kinds of evidence** and must not be read as
    one measurement. ``attempted`` is harness-captured: a row in the cell's
    retrieval log that a command could have been run from — a shell call, or
    one lifted out of a code-mode program — whose command ran a corpus-prior
    query. ``served`` is
    the cell's own word: the sibling ``tooling.json``'s ``used_corpus_query``.
    So ``starved`` is not "the corpus failed this cell" — it is the *disagreement*
    between the two channels, and at least three things produce it: a query
    that failed or timed out, a cell that queried and answered the field on
    some other reading, and a mis-parse on either side. On a **code-mode** cell
    there is a fourth, and it is why the two halves of ``attempted`` are not one
    kind of evidence either: such a cell's commands are read out of its
    program's source rather than observed running, so a call site in a branch
    the program never took is counted as an attempt. On a shell cell the
    statistic is "ran it, and did not report using it"; on a code-mode cell it
    is "asked for it in the program text, and did not report using it". The
    rows separate none of this, which is why the count is advisory and the note
    names the disagreement rather than a cause.

    On the ``served`` side the two channels do at least ask about roughly the
    same commands, and where they differ it is in the safe direction:
    :data:`_CORPUS_QUERY_RE` covers the ``query`` / ``open-events`` pair, while
    the tooling field's own wording ("query/open-events/etc.") is a
    **superset** — so a broader reading of the field can only move a cell out
    of ``starved``, never into it. That is a property of that side alone: the
    code-mode reading above moves cells the other way.

    ``cells`` is every legible cell log this run, the count ``attempted`` is a
    subset of. It rides along because ``attempted`` is not "the cells that
    asked": what capture could read of a cell's commands differs by
    engine — a code-mode cell's are visible only as far as the lift matched its
    program — so the denominator is **legibility**, and a reader who cannot see
    how much of the run it covers will read it as the run. For the same reason
    the rate is a within-run reading rather than a series: what capture can see
    of an engine moves with the parser, so two runs' rates are comparable only
    where nothing about capture changed between them. Unlike the row-level
    capture figures, which are baked at parse time and never re-derived, this
    rollup is computed **at collect time over committed rows** — so re-running
    ``collect-plan`` over an old run answers with today's predicate rather than
    the one that wrote that run's PR body, and nothing on either surface
    records which produced it.

    ``starved`` and ``unreported`` name their cells (``case/event/actor``)
    rather than counting them. They are separate because the claims differ:
    ``starved`` is a cell that reported no corpus use, ``unreported`` a cell
    whose report could not be read at all, which is unknown rather than no.
    Both lists are in artifact-walk order, so they are a prefix rather than a
    ranking — the note says so, because the cap means only the first few show.

    ``lift_blind_cells`` of ``code_mode_cells`` is the blindness bound on
    everything above, the counterpart of :class:`ThrottleRollup`'s
    ``blind_cells``. It carries its own denominator because it is a standing
    condition rather than a per-run event: the lift matches calling idioms
    syntactically and this counts the cells whose *manifest* one produced
    nothing, and a bare numerator on a surface read once per run would present
    a long-running gap as a fresh regression every time.

    ``sidecar_by_actor`` is the third channel, and the only one that reads the
    same for every engine: ``(actor, quiet_cells, counted_cells)`` for each
    actor with a cell whose log carries the sidecar's request count, a quiet
    cell being one whose sidecar logged no ``/v1/query`` at all. It is beside
    the attempt and report channels rather than reconciled with them, because
    its denominator is different: every cell whose log carries the count,
    whatever capture could read of its commands.
    """

    cells: int = 0
    attempted: int = 0
    served: int = 0
    starved: tuple[str, ...] = ()
    unreported: tuple[str, ...] = ()
    code_mode_cells: int = 0
    lift_blind_cells: int = 0
    sidecar_by_actor: tuple[tuple[str, int, int], ...] = ()


#: Backstop on how much of one identifier any note prints. The stakes census
#: names cells and predictors by the ids their own ``prediction.json`` carries,
#: and these notes reach a public Actions summary — so the bound belongs to the
#: note, not to whichever caller built the roll-up (that caller bounds each
#: *component* more tightly, which is what shapes the id a reader sees; this is
#: what holds when a future one forgets to). Well clear of any id the pipeline
#: mints: a whole ``court/docket/event/actor`` cell name runs to about sixty.
_RENDERED_ID_CAP = 200


def _md_id(value: str) -> str:
    """One identifier, safe for a code span and bounded: see :data:`_RENDERED_ID_CAP`."""
    return _md_cell(value).replace("`", "")[:_RENDERED_ID_CAP]


def _named_cells(names: Sequence[str]) -> str:
    """Cell ids as an inline code-quoted list, capped at :data:`_NAMED_CELL_CAP`.

    Each id is collapsed to one line and stripped of the backtick that would
    otherwise close the code span early — the same defence :func:`_md_cell`
    gives an agent-authored flag message. What that escape is doing differs by
    caller. For the retrieval notes it is belt and braces: their ids are
    harness-written (capture stamps the log's ``case_id`` / ``actor_id`` from
    the matrix after the agent has finished, and the event id comes from the
    artifact path), so the no-agent-text property the facts-only PR body relies
    on holds without it — the file does sit in the cell's own tree, and the
    escape costs nothing. For :func:`render_stakes_read_note` it is load-bearing:
    those ids are the agent's own ``prediction.json`` fields, and its caller caps
    them before they arrive here.
    """
    shown = ", ".join(f"`{_md_id(name)}`" for name in names[:_NAMED_CELL_CAP])
    rest = len(names) - _NAMED_CELL_CAP
    return f"{shown}, and {rest} more" if rest > 0 else shown


def render_prior_availability_note(rollup: PriorAvailabilityRollup | None) -> str:
    """The run PR's note on the corpus-prior channel, or ``""``.

    Up to four paragraphs, each printed only when it has something to say: the
    cells that asked the corpus for priors and reported not getting them, the
    cells whose answer could not be read at all, the cells whose corpus sidecar
    logged no query, and the tripwire on whether code-mode capture could have
    seen such an attempt in the first place. The sidecar paragraph is silent
    where every counted cell queried, by the same convention as the first two. The
    first two are separate because the claims are: a warning that the channel
    failed is not the same as a note that nobody can tell, and merging them
    would let the louder one speak for both.

    The two prior paragraphs are silent on a run where every attempt was
    served, and on one where no cell asked — the same convention
    :func:`render_throttle_note` keeps, and for the same reason: a standing "0
    starved" paragraph on a surface read once per run trains the eye to skip
    exactly the place the warning will one day appear. The denominator
    therefore rides inside the warning, where a reader needs it, rather than
    standing alone as a clean-run line.

    The tripwire is **not** conditioned on either of them, so a fully-served run
    still prints it whenever a code-mode program lifted nothing. That is
    deliberate: it is a statement about what capture could see, and a
    fully-served run is exactly where an unseen attempt would be least
    suspected. It is the reason this function returning non-empty is not by
    itself evidence that anything went wrong with the corpus.
    """
    if rollup is None:
        return ""
    paragraphs: list[str] = []
    if rollup.starved:
        paragraphs.append(
            f"⚠️ **Cells ran a corpus query and reported no corpus use**: "
            f"{len(rollup.starved)} of {rollup.attempted} cell(s) whose corpus attempt was "
            f"legible — an attempt is counted differently by engine, see below — out of "
            f"{rollup.cells} legible cell log(s) this run — "
            f"{_named_cells(rollup.starved)} (walk order, not severity). **A disagreement "
            f"between two channels, not a diagnosis.** The attempt is harness-captured (a "
            f"row a command could have run from — a shell call, or one lifted out of a "
            f"code-mode program); the service is the cell's own `tooling.json`. Three "
            f"things leave this shape and the rows tell none of them apart: a query that "
            f"failed or timed out against the corpus index (the reason the count is worth "
            f"printing), a cell that queried, got rows, and answered the field on some "
            f"other reading, and a mis-parse on either side. On a **code-mode** cell there "
            f"is a fourth, because its attempt is not an execution: its commands are read "
            f"out of the program's own source, so a call site in a branch the program "
            f"never took counts as an attempt. Read the named cells' `tooling.json` notes "
            f"before concluding anything about their priors. Not comparable across engines "
            f"— a shell row is an execution, a lifted row a source-text site — nor across "
            f"runs whenever capture itself has moved between them; and a drift in the "
            f"code-mode builtin idiom would empty these counts for such cells with nothing "
            f"here to show it."
        )
    if rollup.unreported:
        paragraphs.append(
            f"❔ **Whether the corpus served {len(rollup.unreported)} of {rollup.attempted} "
            f"cell(s) with a legible attempt cannot be read**: no `tooling.json` of their own "
            f"parsed, so there is no answer either way — unknown, not served and not "
            f"starved: {_named_cells(rollup.unreported)}. The denominator is what capture "
            f"could read of each engine's commands, so it is a within-run figure."
        )
    quiet = [(actor, q, n) for actor, q, n in rollup.sidecar_by_actor if q]
    if quiet:
        shown = ", ".join(f"`{_md_id(actor)}` {q} of {n}" for actor, q, n in quiet)
        paragraphs.append(
            f"📭 **Cells whose corpus sidecar logged no query**: {shown} cell(s) with a "
            f"counted sidecar log. Read off the sidecar's own request log, so it is the "
            f"same reading for every engine and does not depend on what the transcript "
            f"shows: a quiet cell sent nothing the corpus service received, whether it had "
            f"no need to query, never tried, or its command failed before reaching the "
            f"service. A record, not a fault: the cell's `retrieval.md` and `tooling.json` "
            f"say which."
        )
    if rollup.lift_blind_cells:
        paragraphs.append(
            f"🔍 **Code-mode capture may be blind**: {rollup.lift_blind_cells} of "
            f"{rollup.code_mode_cells} cell(s) that called the freeform "
            f"`{CODE_MODE_PARENT_TOOL}` builtin — how a code-mode engine runs a program — "
            f"hold **zero** manifest rows from inside its program, neither lifted out of "
            f"its source nor read from the engine's record of a settled call. Three "
            f"readings, and the "
            f"rows separate none of them: the program called no manifest tool worth a row, "
            f"the lift no longer matches the engine's manifest calling idiom, or the call "
            f"was an ordinary shell call an engine spells the same way (the parser tells "
            f"those apart by the transcript item's type, which no row records). A standing "
            f"condition rather than a fresh regression: check the ratio "
            f"against earlier runs before reading it as new. It watches the **manifest** "
            f"half of the lift while any attempt count above reads the **builtin** half, "
            f"so it is correlated with their coverage rather than a bound on it — neither "
            f"implies the other. What a lifted row does and does not claim: `call_source` "
            f"in `docs/predicted-artifacts.md`."
        )
    return "\n\n".join(paragraphs)


@dataclass(frozen=True)
class SelfProvisionedRollup:
    """Which of this run's cells reached outside the provisioned set for a filing.

    The provisioned ``record/documents/`` set is every cell's
    guaranteed-common input. Where it is short a filing, a cell that reaches
    past the record for the document and a cell that does not — or cannot —
    are reasoning from different information, while the fan-out that puts their
    judgments side by side reads as one comparison. The reach marks the cell's
    retrieval log and nothing else, so without a per-run count the split is
    invisible the moment the run is over. Both seams are read the same way: a
    predict fan-out's numbers and an evaluate fan-out's grades alike.

    It counts **reaches, not acquisitions**, because that is all a row can
    carry: :func:`~fedcourtsai.schemas.self_provisioned_fetches` finds the call,
    and whether it came back with anything is ``result_status``'s business —
    on a shell row that is the engine's own failure marker rather than a read
    of the payload. A 404'd ``curl`` counts here and moved no information set.

    Re-derived at collect time over the committed rows, with the same predicate
    capture bakes each log's own ``self_provisioned_fetches`` with. The two
    therefore agree within a run and can diverge across a predicate change: the
    field holds what its own capture minted, this holds today's reading.

    ``cells`` is every legible cell log this run — the denominator
    ``fetch_cells`` is a subset of. ``unreadable`` counts the logs of this run
    that could not be parsed at all, carried beside it rather than folded away,
    because a cell nothing could read is not a cell that reached for nothing.
    A cell that uploaded no log is outside both and is bounded by neither.

    ``by_actor`` carries ``(actor, cells_that_reached, legible_cells)`` for
    **every** actor with a legible log, the clean ones included, ordered by
    actor id. Each half of that is deliberate. The denominator rides along
    because a bare numerator cannot tell 2 of 4 from 2 of 41, and the order is
    alphabetical rather than by count because sorting by count is a ranking,
    and this is the one cut that must not be ranked: the instrument's blind
    spots are engine-shaped — what a reach leaves in a query slice depends on
    how an engine spells its tools — so the split is not a behavioural
    comparison. What it is for is locating the fan-outs to read by hand, which
    ``names`` (``case/event/actor``, artifact-walk order, capped) then points
    at.
    """

    cells: int = 0
    fetch_cells: int = 0
    fetches: int = 0
    unreadable: int = 0
    names: tuple[str, ...] = ()
    by_actor: tuple[tuple[str, int, int], ...] = ()


def render_self_provisioned_note(rollup: SelfProvisionedRollup | None) -> str:
    """The run PR's note on the cells that fetched their own filings, or ``""``.

    Silent on a run where no cell did — the same convention
    :func:`render_throttle_note` and :func:`render_prior_availability_note`
    keep, and for the same reason: a standing "0 self-provisioned" line on a
    surface read once per run trains the eye to skip exactly the place the
    warning will one day appear. The denominators therefore ride inside the
    note rather than standing alone as a clean-run line.

    What it states is a **record, not a finding**, and a record of a *reach*
    rather than of an acquisition. Going outside a short record is not
    misconduct and not leakage: a forward cell may retrieve without
    restriction, and a predictor that recovers a brief the pipeline failed to
    provision is doing the work well. What it costs is comparability, and only
    against the cells beside it — so the note names the actors, gives each its
    own denominator, and stops at the observation. No score or rank reads any
    of this; the leaderboard's own self-provisioning counts are read off each
    scored cell's log, not off this note.

    Every caveat it carries is inside the note rather than in a doc it links
    to, because the note is the quotable unit: its headline is what an excerpt
    takes, so the headline says *outside the provisioned set* and never *the
    record did not carry it*, which is the one thing the count cannot
    establish.
    """
    if rollup is None or not rollup.fetch_cells:
        return ""
    # Each entry carries its own denominator and spells its unit: the split
    # counts CELLS while the run total two clauses earlier counts reach ROWS,
    # and a bare integer beside that total reads as rows. Actor order is the
    # rollup's (alphabetical), never the renderer's — see the class docstring
    # on why this cut must not be ranked.
    split = ", ".join(
        f"`{_md_id(actor)}` {count}/{total} cell(s)" for actor, count, total in rollup.by_actor
    )
    blind = (
        f" {rollup.unreadable} further log(s) of this run could not be parsed and are in "
        f"neither count."
        if rollup.unreadable
        else ""
    )
    return (
        f"📄 **Cells reached outside the provisioned document set for a court filing**: "
        f"{rollup.fetch_cells} of {rollup.cells} legible cell log(s) this run carry "
        f"{rollup.fetches} such call(s) — {split} (actor order, not a ranking):{blind} "
        f"{_named_cells(rollup.names)} (walk order, so the cap shows a prefix — a wider "
        f"run's remainder is countable here but not nameable). **A comparability record, "
        f"not a finding.** Retrieval is not fenced: a forward cell may retrieve without "
        f"restriction, and a predictor that recovers a brief the pipeline failed to "
        f"provision is doing the work well. What moves is the guaranteed-common input — "
        f"where one cell of a fan-out went outside a short document set and another did "
        f"not, their judgments were formed over different information and the comparison "
        f"between them is not clean, on either seam: a predict fan-out's numbers and an "
        f"evaluate fan-out's grades are read the same way here. Read the named cells' "
        f"`flags.json`, which is where an agent that noticed a gap says so. **A reach, not an "
        f"acquisition**: the row is the call, and whether anything came back is "
        f"`result_status`'s business — on a shell row the engine's own failure marker "
        f"rather than a read of the payload — so a refused fetch counts here and moved "
        f"no information set. Nor does it say the record was actually short: a cell that "
        f"re-fetched a filing it had been given counts the same, because the manifest "
        f"that would separate them is thrown away with the runner. A floor besides, and "
        f"an **engine-shaped** one: a filing URL past a row's 500-character query cut is "
        f"unseen, a hosted web search carrying a bare URL is not counted, and a call "
        f"that left no row is absent. A prompted fetch tool's row carries its URL ahead "
        f"of the prompt, but how much of a reach any channel leaves on its row still "
        f"depends on how an engine spells its tools — "
        f"so read an absent or low actor as *no reach was legible*, never as *none "
        f"happened*, and do not read the split as a behavioural difference between "
        f"engines. Nothing scores or stratifies on any of it."
    )


@dataclass(frozen=True)
class StakesReadRollup:
    """Whether this run's predictions carried a stakes read (``big_case_score``).

    The score is the predictor's own pre-registered read of how big the case is
    if decided, graded by rank-agreement with the evaluators' reads rather than
    against a ground truth (``docs/salience.md``). A null is never *imputed* —
    no figure reads it as a zero or a mean — but it is not free either. Three
    surfaces read the score, and each drops the record rather than the number:
    the leaderboard's ``big_case`` block, where the ``(predictor, case)`` point
    leaves the series so ``cases`` falls by one and the tau-b is recomputed over
    a smaller set (:func:`~fedcourtsai.leaderboard.big_case_agreement`); the
    replay's ``big_case`` coverage and spread
    (:func:`~fedcourtsai.cert_backtest._big_case_distribution`); and the daily
    digest's per-case line, which simply omits the predictor
    (:mod:`fedcourtsai.ops`). The evaluator panel is untouched by all of it — it
    is read from the evaluations — so this is a predictor's own coverage, not a
    thinner panel.

    That is why the per-engine split is the point rather than the total. The set
    each predictor's tau-b is computed over is **selected, not sampled**, so two
    predictors at unequal coverage rank over different populations and the board
    adjusts for none of it (``metrics/README.md``). An omission concentrated in
    one engine is therefore a comparability problem, and one spread evenly is
    not.

    The two missing shapes are counted separately because they are different
    answers, not different amounts of the same one. ``explained`` is the
    prompt's null branch taken as written — no number, and a one-line
    ``big_case_rationale`` saying why the cell could not place the stakes, which
    is a considered no-view. ``silent`` is neither, which on a stamped record is
    indistinguishable from a field the cell never wrote: ``stamp-cell`` rewrites
    the artifact through the model and emits every field at its default, so the
    rationale beside the null is the only thing that can carry the difference.
    Both cost the predictor the same point, which is why the note counts them
    together and names them apart.

    ``by_predictor`` carries ``(actor, missing, cells)`` for **every** predictor
    in the run, the clean ones included, ordered by missing and then by id. The
    denominator rides with each count because a bare numerator cannot tell "12
    of 12" from "12 of 200", and the comparison between engines is the whole
    reading.

    ``cells`` is every legible ``prediction.json`` of this run in the collected
    artifacts — what the run put on the collector, and the denominator the two
    lists are subsets of. A **salvage** cell's output counts: a prediction that
    failed validation is still a prediction this run produced, and its stakes
    read is as missing as any other. A cell that produced nothing at all is
    outside *both* counts, which bounds what the fraction can mean — a round
    that lost an engine wholesale censuses cleaner than one whose engine ran and
    dropped its reads, so the fraction is a within-run reading and not a series.
    The note says so. A record that does not parse contributes to nothing here;
    it has no readable answer to count either way, and ``validate`` already
    routes it to the draft PR a maintainer reads.

    Every id here — the predictor and the ``case/event/actor`` cell names — is
    the agent's own ``prediction.json`` field rather than the matrix's word,
    read before ``validate`` has held either to the ledger. The caller caps and
    collapses each before it lands in the roll-up and the renderer escapes them
    again, because this note reaches the run's Actions summary.
    """

    cells: int = 0
    explained: tuple[str, ...] = ()
    silent: tuple[str, ...] = ()
    by_predictor: tuple[tuple[str, int, int], ...] = ()


def render_forward_refusals(cells: Sequence[CellStatus]) -> str:
    """The forward cells the forward gate refused as already resolved, per engine, as Markdown.

    Each row is keyed by event, engine, the gate, the time it read and what it
    read, so a refusal is countable after its run's job log expires. The
    per-engine counts lead because engines mint the same event hours apart: a
    later engine can lose a fast-decided event an earlier one kept, which a
    pooled per-engine figure does not show by itself. The reason can quote the
    Court's own docket text; it is flattened to one table cell. Empty when the
    run refused no cell.
    """
    refused = [c for c in cells if c.forward_refusal is not None]
    if not refused:
        return ""
    per_engine = Counter(c.actor for c in refused)
    counts = ", ".join(f"`{actor}` {n}" for actor, n in sorted(per_engine.items()))
    rows = [
        f"| `{c.court}/{c.docket}` | `{c.event_id}` | `{c.actor}` | "
        f"{c.forward_refusal.gate} | {_md_cell(c.forward_refusal.at)} | "
        f"{_md_cell(c.forward_refusal.reason)} |"
        for c in sorted(refused, key=lambda c: (c.court, c.docket, c.event_id, c.actor))
        if c.forward_refusal is not None
    ]
    return (
        f"### Forward-gate refusals ({len(refused)})\n\n"
        "Forward cells not minted because the event was already resolved: the "
        "record held its outcome (`record`), the stored snapshot's text showed it "
        "(`snapshot`), or the Court's docket, polled just before provisioning, "
        f"showed it (`poll`). By engine: {counts}.\n\n"
        "| case | event | engine | gate | read at | what it showed |\n"
        "|---|---|---|---|---|---|\n" + "\n".join(rows)
    )


def render_stakes_read_note(rollup: StakesReadRollup | None) -> str:
    """The run PR's note on the stakes read, or ``""``.

    Silent on a run where every cell carried a score — the same convention
    :func:`render_throttle_note` and :func:`render_prior_availability_note`
    keep, and for the same reason: a standing "0 missing" line on a surface read
    once per run trains the eye to skip exactly the place the warning will one
    day appear. The denominators therefore ride inside the warning rather than
    standing alone as a clean-run line.

    Up to three paragraphs, each printed only where it has something to say. The
    first counts what is missing, names whose against each predictor's own
    denominator, and says what the count is taken over. The second is the
    contract miss — a null with nothing beside it — and prints only where there
    is one, so a round whose every null carried a reason is never framed as a
    miss. The third names the cells that took the prompt's null branch **with**
    a reason: not a contract miss and not to be read as one, but the same point
    off that predictor's board, so reported rather than forgiven.
    """
    if rollup is None or not (rollup.explained or rollup.silent):
        return ""
    missing = len(rollup.explained) + len(rollup.silent)
    split = ", ".join(
        f"`{_md_id(actor)}` {count} of {total}" for actor, count, total in rollup.by_predictor
    )
    paragraphs: list[str] = []
    paragraphs.append(
        f"📉 **Stakes read missing**: {missing} of {rollup.cells} prediction(s) this run "
        + f"carry no `big_case_score` — {split} (count order, not severity). The "
        + "denominators are what this run put on the collector: every prediction of this "
        + "run in the collected artifacts, salvage cells included. A cell that produced "
        + "nothing at all is outside both counts, so this is a within-run reading rather "
        + "than a series — a round that lost an engine wholesale censuses cleaner than one "
        + "whose engine ran and dropped its reads."
    )
    paragraphs.append(
        "The read is graded by agreement with the evaluators' own reads, never against a "
        + "ground truth, and no figure imputes a null — but none of them carries it either. "
        + "Each missing read takes that `(predictor, case)` point out of **that predictor's** "
        + "`big_case` tau-b, so its `cases` falls by one and the coefficient is recomputed "
        + "over a smaller set; the replay's coverage figure and the daily digest's per-case "
        + "line drop it the same way. The evaluator panel is untouched. The set each "
        + "predictor is scored over is therefore *selected*, and two predictors at unequal "
        + "coverage rank over different populations — which is why the split above is the "
        + "reading, not the total."
    )
    if rollup.silent:
        paragraphs.append(
            f"🔇 **{len(rollup.silent)} answered nothing at all** — the prompt contracts "
            + "either a number or an explicit `null` carrying a one-line "
            + "`big_case_rationale`, and on a stamped record a bare null and a field the "
            + f"cell never wrote are the same bytes: {_named_cells(rollup.silent)} (walk "
            + "order, not severity — the cap shows a prefix, and on a concentrated run that "
            + "prefix is one engine's)."
        )
    if rollup.explained:
        paragraphs.append(
            f"📝 **A stated reason on {len(rollup.explained)} of them** — the prompt's "
            + "null branch taken as written, a considered no-view rather than a contract "
            + f"miss: {_named_cells(rollup.explained)} (walk order, not severity). Read the "
            + "rationale on the cell before counting it against the predictor; it costs the "
            + "predictor the same point either way."
        )
    return "\n\n".join(paragraphs)


def feedback_marker(role: FinalizeRole, run_id: str) -> str:
    """The hidden HTML marker that keys one run's note on the agent-feedback issue.

    Embedded as the first line of :func:`render_feedback_comment`'s output so the
    collect job can grep an existing comment for it and post each run's roll-up
    exactly once to the single long-lived issue — even if the job re-runs.
    """
    return f"<!-- agent-feedback-run: {role.value}/{run_id} -->"


@dataclass(frozen=True)
class ServedModelRollup:
    """What this run's ``usage.json`` records say about the model each cell ran on.

    ``cells`` counts the records read, ``unknown`` the ones whose engine log named
    no model (``served_models`` null: unknown, not a match), and ``substituted``
    each cell whose log named anything other than exactly the requested model, as
    ``(cell, requested, served)`` with the served models comma-joined. A served
    id that is the requested one plus a dated or numbered release suffix
    (``-001``, ``-20251001``) is read as a match, since a provider reports a
    pinned version that way; a point release (``-1``) is another model.
    """

    cells: int = 0
    unknown: int = 0
    substituted: tuple[tuple[str, str, str], ...] = ()


def render_served_model_note(rollup: ServedModelRollup | None) -> str:
    """The run PR's warning when a cell ran on a model other than the one requested, or ``""``.

    Silent on a run where every legible log named the requested model, for the
    reason :func:`render_throttle_note` is silent on a clean run. The ids are
    harness-written (``record-usage`` stamps the record from the matrix and the
    engine log), so the note carries no agent text.
    """
    if rollup is None or not rollup.substituted:
        return ""
    shown = "; ".join(
        f"`{_md_id(cell)}` asked for `{_md_id(requested)}`, log names `{_md_id(served)}`"
        for cell, requested, served in rollup.substituted[:_NAMED_CELL_CAP]
    )
    rest = len(rollup.substituted) - _NAMED_CELL_CAP
    more = f"; and {rest} more" if rest > 0 else ""
    unread = (
        f" A further {rollup.unknown} cell(s)' logs named no model, so they are unchecked."
        if rollup.unknown
        else ""
    )
    return (
        f"⚠️ **{len(rollup.substituted)} of {rollup.cells} cell(s) ran on a model other "
        f"than the one requested**, by the engine's own log (`usage.json` "
        f"`served_models`): {shown}{more}. Read their output as that model's, not the "
        f"registered one's; the cost estimate stays priced at the requested model. "
        f"Each engine's value sits at its own distance from the provider: claude's is the "
        f"model the API response named; gemini's is the response's own version string "
        f"(a dated or numbered release suffix on the requested id is read as a match); "
        f"codex's is the model the CLI addressed, so a provider-side reroute there never "
        f"lands here.{unread}"
    )


def render_feedback_comment(
    role: FinalizeRole, run_id: str, flags_markdown: str, refusals_markdown: str = ""
) -> str:
    """Wrap a run's flag roll-up as a comment for the latched agent-feedback issue.

    Returns ``""`` when the run raised no flags and refused no cell, so the caller
    posts nothing. Otherwise leads with a per-run :func:`feedback_marker` (for
    one-time posting) and a header naming the stage and run, then the roll-ups —
    so the single long-lived issue accrues one comment per such run, a durable
    home that survives even a fully-failed run that opens no PR.

    The forward-refusal roll-up rides the same comment, ahead of the flags: it is
    the harness's record of the forward cells the run declined, and the issue is
    the one home it has when every cell was refused and no PR opened.
    """
    body = "\n\n".join(section for section in (refusals_markdown, flags_markdown) if section)
    if not body:
        return ""
    return f"{feedback_marker(role, run_id)}\n### {role.value} · run `{run_id}`\n\n{body}"


def render_stall_comment(role: FinalizeRole, run_url: str) -> str:
    """The stall report for a run that produced **no** output at all.

    A wholesale failure — every cell dying before its agent ran, or every cell
    finishing without an artifact — opens no PR, so without this the run would
    be invisible unless someone read the Actions history. The collect job's
    stall step writes it to the run's step summary (and, given an issue number,
    comments it there with the ambient ``GITHUB_TOKEN``, a non-triggering
    write).
    """
    return (
        f"⚠️ This {role.value} run **produced no output** — no cell "
        f"delivered an artifact, so nothing was committed and no PR opened. This "
        f"usually means the cells failed before their agents ran (job-setup or "
        f"infrastructure errors) rather than the agents declining the work.\n\n"
        f"Run log: {run_url}\n\n"
        f"Nothing has to be re-filed. The cells this round failed to produce are "
        f"still missing from committed state, so the next scheduled "
        f"{role.value} round derives them again once the cause is fixed; a "
        f"`workflow_dispatch` runs one sooner."
    )


def collect_plan(  # noqa: PLR0913 - one arg per independent per-run input the plan reads
    role: FinalizeRole,
    *,
    run_id: str,
    cells: Sequence[CellStatus],
    issue: int | None = None,
    flags: Sequence[AgentFlags] = (),
    missing_artifacts: Sequence[str] = (),
    expected: Sequence[ExpectedCell] = (),
    throttle: ThrottleRollup | None = None,
    prior_availability: PriorAvailabilityRollup | None = None,
    self_provisioned: SelfProvisionedRollup | None = None,
    stakes_reads: StakesReadRollup | None = None,
    served_models: ServedModelRollup | None = None,
    auto_released: bool = False,
) -> CollectPlan:
    """Partition a run's cells into one ready PR, one draft PR, and the skipped.

    A cell is **ready** (agent finished, wrote output, it validated) → the one
    auto-merging PR; **salvageable** (it wrote output but stopped early or failed
    validation) → the one *draft* PR a maintainer completes (a draft never
    auto-merges, preserving the per-cell graceful degradation the old
    one-PR-per-cell flow had); or **skipped** (it produced nothing) → nothing to
    commit, returned only so the workflow can warn. A run with no ready cells
    opens no ready PR; with nothing to salvage, no draft.

    ``issue`` is an optional issue for the ready PR to close on merge. No lane
    supplies one — every round enters on a schedule or a dispatch, neither of
    which carries an issue — so the parameter is the seam a future one would
    use, and the ``None`` path is the only one exercised in production
    (``tests/test_collect_issueless.py``). Where a number is given, the close
    lands on merge — but only when nothing is left to salvage, **no whole
    engine is absent** (a
    fully-missing engine at 0/N, see ``dead_actors``), **no cell's artifact was
    lost in transfer** (``missing_artifacts``), and **no queued cell went missing
    entirely** (``expected``), so a run with a pending draft or any uncovered gap
    closes nothing and stands as the record of the follow-up owed.

    ``missing_artifacts`` names the cells whose artifacts the collect job could
    not download. They are invisible to the cell census — a lost artifact leaves
    no ``status.json``, so it appears in neither ``skipped`` nor ``dead_actors``
    unless it happens to take out an engine entirely. Without naming them here,
    a partial transfer failure would auto-merge a PR presenting itself as the
    whole run while quietly omitting cells, with the only trace a log line that
    expires. They are recoverable (re-run the collect job while the artifacts
    live), which is why this withholds the close rather than failing the run.

    ``expected`` is the cell set the plan job queued, from its matrix. A cell
    absent from the census *and* from ``missing_artifacts`` never uploaded at
    all — its job died before it could report — and is returned as
    ``uncovered_cells``. The distinction from a lost artifact is the remedy, and
    it is worth the extra field: a lost artifact is recovered by re-running
    collect while the artifact lives, whereas an uncovered cell produced nothing
    to recover and needs a re-queue. Sending an operator down the wrong one
    means either waiting out a rerun that cannot help, or paying for the cell
    twice. Empty ``expected`` disables the census entirely.

    ``flags`` is the run's per-cell :class:`~fedcourtsai.schemas.AgentFlags`. Their
    roll-up is appended to whichever PR body opens (the ready PR, else the draft)
    and returned as ``flags_markdown`` so the workflow can also surface it in the
    Actions summary, and as ``feedback_comment`` for the long-lived agent-feedback
    tracking issue — a durable, centralized home for an agent's note that outlives
    the run itself, and even a fully-failed run that opens no PR.

    ``throttle`` is the run's harness-captured starvation count, summarized from
    the cells' own retrieval logs. It rides the same PR body as the flags because
    it answers the question a reader of those flags is already asking — whether
    the run's cells got the retrieval they asked for — and because the run PR is
    the only durable per-run surface that could carry it: the 429 evidence itself
    is digested away at capture, so nothing else records that a run was starved.
    Silent on a run that was genuinely clean, but not on one that merely could
    not see — those two must not look alike.

    ``prior_availability`` asks the same question of the *corpus* channel:
    which cells reached for corpus priors and did not get them. It rides the
    same bodies for the same reason. Its warning is likewise silent on a run
    where every attempt was served; the code-mode capture tripwire it carries
    beside that warning is not, because it reports on what could be seen rather
    than on what happened.

    ``self_provisioned`` asks it of the **guaranteed-common input**: which cells
    fetched a court filing from outside the provisioned document set, which is
    the one way a fan-out silently stops being a comparison over one information
    set. It rides the ready and draft bodies — not the facts-only one, which
    belongs to a run that produced nothing to compare — and is silent on a run
    where no cell fetched.

    ``stakes_reads`` turns the same lens on the run's own output: which of its
    predictions landed without a ``big_case_score``, split into the prompt's
    null-with-a-reason branch and outright silence, and counted against each
    predictor's own cells. It rides the ready and draft bodies — not the
    facts-only one — and is returned as ``stakes_read_markdown`` for the collect
    job's Actions summary. Silent on a run where every cell placed the stakes: a
    missing read fails nothing and is invisible everywhere else, which is the
    whole reason it is counted here.
    """
    if role not in _JUDGMENT_NOUN:
        raise ValueError(f"collect_plan supports predict/evaluate, not {role.value}")
    noun = _JUDGMENT_NOUN[role]
    lost = tuple(sorted(missing_artifacts))
    # A queued cell that is in neither the census nor the transfer-loss list
    # never uploaded at all — its job died before (or during) the upload. That
    # is a different remedy from a lost artifact: re-running collect cannot
    # recover it, only a re-queue can, so the two are counted separately.
    observed = {(c.actor, c.court, c.docket, c.event_id) for c in cells}
    lost_names = set(lost)
    uncovered = tuple(
        sorted(
            {
                cell
                for cell in expected
                if (cell.actor, cell.court, cell.docket, cell.event_id) not in observed
                and cell_artifact_name(role, cell) not in lost_names
            },
            key=lambda c: (c.actor, c.court, c.docket, c.event_id),
        )
    )
    ready = [c for c in cells if c.ready]
    salvage = [c for c in cells if c.produced and not c.ready]
    # A cell the forward gate refused as already resolved ran no engine by
    # design: it is not a no-output failure, so it records no fact against the
    # attempt cap.
    refused = tuple(c for c in cells if c.forward_refusal is not None and not c.produced)
    skipped = tuple(c for c in cells if not c.produced and c.forward_refusal is None)

    # An actor that produced 0 of its cells is a whole engine missing from the
    # run — and unlike a partial failure it leaves no salvage draft to mark the
    # round incomplete. The live queue is transition-driven, so the gap never
    # re-queues; without withholding the close here the ready PR (the surviving
    # engines) would present the round as covered with that engine absent.
    # Keys on `produced` (not `agent_ok`): an engine that ran cleanly but
    # declined every cell is the same missing seat as a quota failure — the
    # tournament expects every seat to produce, so both withhold the close.
    # A cell refused as already resolved is not a missing seat: an engine whose
    # only cells the forward gate declined has nothing it failed to produce.
    produced_actors = {c.actor for c in cells if c.produced}
    seated_actors = {c.actor for c in cells if c.forward_refusal is None}
    dead_actors = tuple(sorted(seated_actors - produced_actors))

    ready_plan: PrPlan | None = None
    if ready:
        notes = []
        if salvage:
            notes.append(f"{len(salvage)} cell(s) need review; see the companion draft PR.")
        if dead_actors:
            engines = ", ".join(f"`{a}`" for a in dead_actors)
            notes.append(
                f"⚠️ No output at all from {engines} this round — a full engine is "
                f"missing and the live queue will not re-queue it, so the gap needs a "
                f"named backfill (the per-case predictors filter) rather than the next "
                f"scheduled round."
            )
        if uncovered:
            rows = "\n".join(
                f"- `{c.actor}` on `{c.court}/{c.docket}` `{c.event_id}`" for c in uncovered
            )
            notes.append(
                f"⚠️ {len(uncovered)} queued cell(s) uploaded nothing at all — no "
                f"artifact and no status, so the cell died before it could report. "
                f"Re-running `collect` will not recover these; they need a re-derivation, "
                f"which the next scheduled round does on its own.\n{rows}"
            )
        if lost:
            names = "\n".join(f"- `{n}`" for n in lost)
            notes.append(
                f"⚠️ {len(lost)} cell artifact(s) did not transfer, so their output "
                f"is **not** in this PR even though the cells may have succeeded. "
                f"Re-run the `collect` job to recover them "
                f"(cell artifacts are retained 7 days).\n{names}"
            )
        note = ("\n\n" + "\n\n".join(notes)) if notes else ""
        # Close a named issue from the ready PR, but not while a draft still
        # carries unfinished work, a whole engine is missing, or a cell's output
        # was lost in transfer — each is a gap the run does not actually cover.
        closes = (
            f"\n\nCloses #{issue}"
            if issue is not None and not salvage and not dead_actors and not lost and not uncovered
            else ""
        )
        # A round the review hold auto-released says so in the ready commit's
        # subject and in the PR title, which the merge commit takes as its
        # subject, so `main` keeps it twice: that committed history is what
        # `hold-decision` counts the daily cap from, beside the `review-auto`
        # deployment record.
        released = f" {AUTO_RELEASED_MARKER}" if auto_released else ""
        ready_plan = PrPlan(
            branch=run_branch(role, run_id),
            commit_message=f"{role.value}(run {run_id}): {len(ready)} {noun}(s){released}",
            title=f"{role.value}: {len(ready)} {noun}(s) (run {run_id}){released}",
            body=(
                f"Automated {noun}s for run `{run_id}`."
                f"\n\n{_table(ready, with_reason=False)}{note}{closes}"
            ),
            draft=False,
            artifact_dirs=tuple(c.artifact_dir for c in ready),
        )

    partial_plan: PrPlan | None = None
    if salvage:
        partial_plan = PrPlan(
            branch=run_branch(role, run_id, suffix="-partial"),
            commit_message=f"{role.value}(run {run_id}): {len(salvage)} partial {noun}(s)",
            title=f"{role.value}: {len(salvage)} partial {noun}(s) (run {run_id})",
            body=f"{_PARTIAL_WARNING}\n\n{_table(salvage, with_reason=True)}",
            draft=True,
            artifact_dirs=tuple(c.artifact_dir for c in salvage),
        )

    throttle_md = render_throttle_note(throttle)
    prior_md = render_prior_availability_note(prior_availability)
    self_provisioned_md = render_self_provisioned_note(self_provisioned)
    stakes_md = render_stakes_read_note(stakes_reads)
    served_md = render_served_model_note(served_models)
    refusals_md = render_forward_refusals(refused)

    # A wholesale-failed run — no ready PR and no draft — still has failure facts
    # to persist (skipped/salvage/uncovered), and no other PR to carry them. The
    # facts-only PR does that so the attempt cap advances even for a narrow run
    # that never opens a normal PR. Only when there is genuinely no other PR: any
    # ready or partial PR already unions the same `data/` (where the facts are
    # written) into its own commit, so opening a facts-only PR alongside would
    # duplicate them.
    facts_only_plan: PrPlan | None = None
    if ready_plan is None and partial_plan is None:
        facts_only_plan = _facts_only_plan(
            role,
            run_id=run_id,
            skipped=skipped,
            salvage=tuple(salvage),
            uncovered=uncovered,
            # Deliberately without the stakes census: the facts-only body's
            # whole property is that it is deterministic and carries no
            # agent-written text, so the secret scan cannot withhold the very
            # facts it exists to persist — and the census names cells by the
            # ids their own `prediction.json` carries. A wholesale-failed run
            # has almost nothing to census anyway (no cell produced output), so
            # the note would buy nothing for that risk.
            notes=(refusals_md, throttle_md, prior_md),
        )

    flags_md = render_flags(flags)
    # The harness facts first — what the run could see, and what reached it —
    # because that is the frame a maintainer needs before reading the agents'
    # own accounts of what they found.
    ready_plan, partial_plan = _append_sections(
        ready_plan,
        partial_plan,
        (refusals_md, served_md, throttle_md, prior_md, self_provisioned_md, stakes_md, flags_md),
    )
    return CollectPlan(
        ready=ready_plan,
        partial=partial_plan,
        skipped=skipped,
        flags_markdown=flags_md,
        throttle_markdown=throttle_md,
        prior_availability_markdown=prior_md,
        self_provisioned_markdown=self_provisioned_md,
        stakes_read_markdown=stakes_md,
        served_models_markdown=served_md,
        forward_refusals=refused,
        forward_refusals_markdown=refusals_md,
        feedback_comment=render_feedback_comment(role, run_id, flags_md, refusals_md),
        stalled=bool(seated := [c for c in cells if c.forward_refusal is None])
        and not any(c.produced or c.agent_ok for c in seated),
        dead_actors=dead_actors,
        noun=noun,
        missing_artifacts=lost,
        uncovered_cells=uncovered,
        salvage=tuple(salvage),
        facts_only=facts_only_plan,
    )


def _facts_only_plan(
    role: FinalizeRole,
    *,
    run_id: str,
    skipped: Sequence[CellStatus],
    salvage: Sequence[CellStatus],
    uncovered: Sequence[ExpectedCell],
    notes: Sequence[str] = (),
) -> PrPlan | None:
    """The auto-merging PR that persists a wholesale-failed run's failure facts.

    Returns None when there is nothing to record (no failed cell), so the caller
    opens no PR. Otherwise it mirrors the ready PR — a run-scoped ``<role>/run-<
    run_id>-facts`` branch the workflow drives through the same gate/push loop —
    but carries no ``data/`` union of its own: the ``attempt.json`` facts are
    already written into the checkout's ``data/`` by ``record-cell-failures``
    before the loop, so this PR's ``git add data/`` simply picks them up. It never
    closes any issue (the run failed) and its body is deterministic — no
    agent-authored text — so the producer-side secret scan can never withhold the
    branch and lose the very facts it exists to persist.

    ``notes`` are the run-level retrieval roll-ups — the upstream quota turning
    cells away (or no cell being able to tell), and the corpus index not
    serving the cells that asked it for priors. They ride along when they have
    anything to say, because this is the one PR a wholesale-failed run opens
    and starvation on either channel is a live candidate cause of one. Both are
    harness-rendered from the cells' own logs, so they keep the body's
    no-agent-text property. Empty ones are dropped.
    """
    total = len(skipped) + len(salvage) + len(uncovered)
    if total == 0:
        return None
    rows = [
        *(
            _facts_row(c.actor, c.court, c.docket, c.event_id, f"no output{c.deadline_note}")
            for c in skipped
        ),
        *(
            _facts_row(
                c.actor, c.court, c.docket, c.event_id, f"produced, unusable{c.deadline_note}"
            )
            for c in salvage
        ),
        *(_facts_row(c.actor, c.court, c.docket, c.event_id, "never uploaded") for c in uncovered),
    ]
    table = "\n".join(["| actor | case | event | why |", "|---|---|---|---|", *rows])
    body = (
        f"Every cell of run `{run_id}` failed, so this run produced no output and "
        f"opens no {_JUDGMENT_NOUN[role]} PR. This PR persists one durable "
        f"`attempt.json` per failed cell so the per-cell attempt cap advances "
        f"even for a run that never opens a normal PR.\n\n"
        f"{table}\n\n"
        f"The cells are still owed: none of them landed a {_JUDGMENT_NOUN[role]}, so "
        f"the next scheduled round derives them again — this PR only records that "
        f"they were attempted."
    )
    for note in notes:
        if note:
            body = f"{body}\n\n{note}"
    return PrPlan(
        branch=run_branch(role, run_id, suffix="-facts"),
        commit_message=f"{role.value}(run {run_id}): {total} cell-failure fact(s)",
        title=f"{role.value}: {total} cell-failure fact(s) (run {run_id})",
        body=body,
        draft=False,
        artifact_dirs=(),
    )


def _facts_row(actor: str, court: str, docket: int, event_id: str, why: str) -> str:
    return f"| `{actor}` | `{court}/{docket}` | `{event_id}` | {why} |"


def _append_sections(
    ready: PrPlan | None, partial: PrPlan | None, sections: Sequence[str]
) -> tuple[PrPlan | None, PrPlan | None]:
    """Append the run-level roll-ups to the run's primary PR body (ready, else draft).

    The flag roll-up, the throttle note, the prior-availability note, the
    self-provisioning record, and the stakes-read census belong to the run, not
    a single cell, so they ride the one PR a maintainer reviews — the
    auto-merging ready PR when there is one, otherwise the draft. Empty sections
    are dropped, so a run with none leaves the body untouched; with no PR at all
    each roll-up still travels on the plan (``flags_markdown`` /
    ``throttle_markdown`` / ``prior_availability_markdown`` /
    ``self_provisioned_markdown`` / ``stakes_read_markdown``) and out through
    ``collect-plan``'s JSON.

    They are not equally surfaced. The flag roll-up reaches the Actions summary
    and the agent-feedback issue, and the stakes census the Actions summary,
    because the collect action reads those off that JSON and echoes them — both
    behind the same secret-scan gates, since both name things an agent wrote.
    The throttle, prior-availability and self-provisioning notes reach the PR
    body alone until that action is wired to echo them too, which is a change to
    the permission surface and so a maintainer's to make. All five are on the
    JSON, so for those three the wiring is the only thing missing.
    """
    body = "\n\n".join(section for section in sections if section)
    if not body:
        return ready, partial
    if ready is not None:
        return replace(ready, body=f"{ready.body}\n\n{body}"), partial
    if partial is not None:
        return ready, replace(partial, body=f"{partial.body}\n\n{body}")
    return ready, partial


def cell_failures(plan: CollectPlan, *, run_id: str, role: FinalizeRole) -> list[CellFailure]:
    """One durable failure fact per cell that ran and produced no usable artifact.

    The writer side of the per-cell attempt cap. ``collect`` is the only observer
    of a cell failure but is corpus-blind, so each fact is a git-ledger
    ``attempt.json`` the derivers later count
    (:func:`fedcourtsai.matrix.cell_failure_count`) — but only once it is
    committed, and a fact rides a PR. On a run with any output the facts ride the
    run's own ready/partial PR; on a wholesale-failed run where every cell died
    and no ready/partial PR opens, they ride the small auto-merging *facts-only*
    PR (``ready``/``partial`` both None → :func:`_facts_only_plan`), so even a
    persistently-100%-failing narrow run accrues committed facts and its cap
    advances. The only tail left uncovered is a run that leaves no trace at all
    (no cell artifact *and* no matrix to enumerate what it should have produced),
    for which the loud stall comment is the sole signal. The truly-failed cells
    are the union of three disjoint buckets — ``skipped``, ``salvage``, and
    ``uncovered_cells``:

    * ``skipped`` — ran and produced nothing (``no_output``).
    * ``salvage`` — produced output that failed validation or stopped early
      (``partial``).
    * ``uncovered_cells`` — queued but uploaded nothing at all; the job died before
      it could report (``died``).

    ``missing_artifacts`` is deliberately excluded: a lost artifact is
    re-collectable download loss (re-run ``collect``), not a cell failure, so it
    must not burn a cap attempt. ``dead_actors`` is not a separate bucket either —
    it is engine-level and only *refines* the class. An engine that uploaded at
    least one status but produced nothing lands in ``dead_actors``, so its
    ``skipped``/``salvage`` cells read ``quota``; an engine that uploaded nothing
    at all is absent from ``dead_actors`` (it never entered ``cells``), so its
    ``uncovered`` cells stay ``died``. Either way every fact counts equally.

    ``error_class`` is coarse triage metadata only: every fact counts equally
    toward the cap. ``run_id`` is stamped on **all** facts from the collect job's
    known run id — an uncovered cell carries no run id in its identity, and using
    one uniform id keeps every fact's path run-scoped (so a rerun overwrites).
    """
    dead = set(plan.dead_actors)
    seam = role.value  # FinalizeRole values are exactly the CellFailure seam literals

    def _fact(
        actor: str,
        court: str,
        docket: int,
        event_id: str,
        bucket: Literal["no_output", "partial", "died"],
    ) -> CellFailure:
        # A dead-actor cell reads as `quota` (its whole engine produced nothing);
        # otherwise the coarse bucket the cell fell in.
        error_class: Literal["no_output", "partial", "died", "quota"] = (
            "quota" if actor in dead else bucket
        )
        return CellFailure(
            seam=seam,
            actor=actor,
            court=court,
            docket=docket,
            event_id=event_id,
            run_id=run_id,
            error_class=error_class,
        )

    facts = [_fact(c.actor, c.court, c.docket, c.event_id, "no_output") for c in plan.skipped]
    facts += [_fact(c.actor, c.court, c.docket, c.event_id, "partial") for c in plan.salvage]
    facts += [_fact(c.actor, c.court, c.docket, c.event_id, "died") for c in plan.uncovered_cells]
    return facts
