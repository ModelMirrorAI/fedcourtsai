"""The auto-merge guardrail and per-run PR aggregation (:mod:`fedcourtsai.collect`).

These lock the two controls that make a no-human-review auto-merge safe: the
``data/`` path jail (only additions, only under data/, only this run) and the
ready-vs-draft partition that keeps a failed cell out of the auto-merging PR.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai import retrieval
from fedcourtsai.agent_flags import FlagTheme
from fedcourtsai.blinding import neutral_tool_class
from fedcourtsai.cli import _add_prior_cell, app
from fedcourtsai.collect import (
    AUTO_RELEASED_MARKER,
    CODE_MODE_PARENT_TOOL,
    CODE_MODE_SHELL_BUILTINS,
    REFRESH_BRANCH,
    REFRESH_JAIL_PATHS,
    CellStatus,
    ExpectedCell,
    PathJailError,
    PriorAvailabilityRollup,
    SelfProvisionedRollup,
    StakesReadRollup,
    ThrottleRollup,
    assert_board_within_jail,
    assert_cleanup_within_jail,
    assert_labels_within_jail,
    assert_refresh_within_jail,
    assert_updates_within_jail,
    assert_within_jail,
    attempted_corpus_query,
    cell_artifact_name,
    cell_failures,
    code_mode_lift_blind,
    collect_plan,
    feedback_marker,
    is_agent_context_path,
    parse_cell_artifact_name,
    parse_name_status,
    parse_run_branch,
    render_feedback_comment,
    render_flags,
    render_prior_availability_note,
    render_self_provisioned_note,
    render_stakes_read_note,
    render_stall_comment,
    render_throttle_note,
    run_branch,
    union_cell_tree,
)
from fedcourtsai.finalize import FinalizeRole
from fedcourtsai.metrics_refresh import REFRESH_ARTIFACTS
from fedcourtsai.metrics_refresh import REFRESH_BRANCH as PLAN_BRANCH
from fedcourtsai.review_hold import count_auto_released
from fedcourtsai.schemas import (
    AgentFlag,
    AgentFlags,
    CorpusServiceRequests,
    FlagCategory,
    FlagSeverity,
    FlagSource,
    RetrievalCall,
    RetrievalLog,
    UsageRole,
)


def _flagset(actor: str, *flags: AgentFlag, case: str = "scotus/1") -> AgentFlags:
    return AgentFlags(
        case_id=case, run_id="R", role=UsageRole.predictor, actor_id=actor, flags=list(flags)
    )


def _cell(
    actor: str,
    *,
    produced: bool = True,
    validated: bool = True,
    agent_ok: bool = True,
    docket: int = 1,
    run_id: str = "R",
) -> CellStatus:
    return CellStatus(
        court="scotus",
        docket=docket,
        event_id="evt-petition-disposition",
        actor=actor,
        run_id=run_id,
        produced=produced,
        validated=validated,
        agent_ok=agent_ok,
        artifact_dir=f"cell-{actor}-{docket}",
    )


# --- path jail -------------------------------------------------------------


def test_additions_under_data_pass() -> None:
    changes = parse_name_status(
        "A\tdata/cases/scotus/1/events/e/predictions/claude-baseline/R/prediction.json\n"
        "A\tdata/cases/scotus/1/events/e/predictions/claude-baseline/R/reasoning.md\n"
    )
    assert_within_jail(changes)  # does not raise


def test_path_outside_data_is_rejected() -> None:
    changes = parse_name_status("A\tsrc/fedcourtsai/cli.py\n")
    with pytest.raises(PathJailError, match="outside the data/ jail"):
        assert_within_jail(changes)


@pytest.mark.parametrize("status", ["M", "D", "R100", "C", "T"])
def test_non_addition_is_rejected(status: str) -> None:
    # Modify/delete/rename/copy/type-change of an existing artifact is append-only
    # violation even when the path is under data/.
    changes = parse_name_status(f"{status}\tdata/cases/scotus/1/events/e/outcome.json\n")
    with pytest.raises(PathJailError, match="data PRs only add files"):
        assert_within_jail(changes)


_CELL = "data/cases/scotus/1/events/e/predictions/claude-baseline/R"


@pytest.mark.parametrize(
    "path",
    [
        f"{_CELL}/CLAUDE.md",
        f"{_CELL}/claude.md",
        f"{_CELL}/Claude.MD",
        f"{_CELL}/CLAUDE.local.md",
        f"{_CELL}/AGENTS.md",
        f"{_CELL}/agents.override.md",
        f"{_CELL}/GEMINI.md",
        f"{_CELL}/memory.md",
        f"{_CELL}/.cursorrules",
        f"{_CELL}/.clinerules",
        f"{_CELL}/.windsurfrules",
        f"{_CELL}/copilot-instructions.md",
        f"{_CELL}/agent.md",
        f"{_CELL}/CODEX.md",
        f"{_CELL}/.mcp.json",
        # Nested below the cell, directly under data/, and one level up the tree.
        f"{_CELL}/notes/deeper/AGENTS.md",
        "data/CLAUDE.md",
        "data/cases/scotus/1/AGENTS.md",
        # A config/rules/skills directory at any depth, whatever the file in it.
        f"{_CELL}/.claude/settings.json",
        f"{_CELL}/.Claude/skills/x/SKILL.md",
        f"{_CELL}/.codex/config.toml",
        f"{_CELL}/.gemini/settings.json",
        f"{_CELL}/.agents/skills/x/SKILL.md",
        f"{_CELL}/.cursor/rules/x.mdc",
        f"{_CELL}/.clinerules/rule.md",
        f"{_CELL}/.windsurf/rules/x.md",
        f"{_CELL}/.roo/rules/x.md",
        f"{_CELL}/.github/copilot-instructions.md",
        "data/.github/instructions/x.instructions.md",
    ],
)
def test_jail_refuses_an_agent_instruction_file(path: str) -> None:
    # A later cell of any engine that reads this part of the ledger would load
    # the file as instructions, so the jail refuses it even as a pure addition
    # under data/ and under the run id.
    with pytest.raises(PathJailError, match="agent instruction file"):
        assert_within_jail(parse_name_status(f"A\t{path}\n"), run_id="R")


@pytest.mark.parametrize(
    "path",
    [
        f"{_CELL}/prediction.json",
        f"{_CELL}/reasoning.md",
        f"{_CELL}/predicted_reasoning.md",
        f"{_CELL}/flags.json",
        f"{_CELL}/usage.json",
        f"{_CELL}/retrieval_log.json",
        f"{_CELL}/retrieval.md",
        f"{_CELL}/tooling.json",
        f"{_CELL}/attempt.json",
        "data/cases/.gitkeep",
        # Near-misses: the denylist matches whole names, not substrings.
        f"{_CELL}/claude.md.bak",
        f"{_CELL}/my-agents.md",
        f"{_CELL}/claude/notes.md",
        f"{_CELL}/memory.json",
    ],
)
def test_jail_admits_legitimate_cell_files(path: str) -> None:
    assert not is_agent_context_path(path)
    assert_within_jail(parse_name_status(f"A\t{path}\n"))  # does not raise


def test_a_quoted_non_ascii_path_is_refused_before_the_name_check() -> None:
    # With the default core.quotePath, a non-ASCII path arrives wrapped in quotes
    # with octal escapes; the leading quote puts it outside the data/ prefix, so
    # it fails closed rather than slipping a disguised name past the denylist.
    changes = parse_name_status('A\t"data/cases/\\303\\251/CLAUDE.md"\n')
    with pytest.raises(PathJailError, match="outside the data/ jail"):
        assert_within_jail(changes)


def test_agent_file_refusal_names_only_the_offending_path() -> None:
    changes = parse_name_status(f"A\t{_CELL}/AGENTS.md\nA\t{_CELL}/prediction.json\n")
    with pytest.raises(PathJailError) as excinfo:
        assert_within_jail(changes)
    message = str(excinfo.value)
    assert "AGENTS.md" in message
    assert "prediction.json" not in message


# --- cleanup jail ----------------------------------------------------------


def test_cleanup_deletions_under_predictions_pass() -> None:
    changes = parse_name_status(
        "D\tdata/cases/scotus/1004191/events/evt-petition-disposition/predictions/codex-baseline/R/prediction.json\n"
        "D\tdata/cases/scotus/1004191/events/evt-petition-disposition/predictions/codex-baseline/R/reasoning.md\n"
    )
    assert_cleanup_within_jail(changes)  # does not raise


def test_cleanup_non_delete_is_rejected() -> None:
    # The sweep only ever removes; adding or editing is a violation.
    changes = parse_name_status(
        "A\tdata/cases/scotus/1/events/e/predictions/codex-baseline/R/prediction.json\n"
    )
    with pytest.raises(PathJailError, match="cleanup PRs only delete files"):
        assert_cleanup_within_jail(changes)


@pytest.mark.parametrize(
    "path",
    [
        # the outcome and the event definition sit beside predictions/, never inside it
        "data/cases/scotus/1/events/evt-petition-disposition/outcome.json",
        "data/cases/scotus/1/events/evt-petition-disposition/event.yaml",
        # a sibling artifact kind (evaluations) and code are both out of bounds
        "data/cases/scotus/1/events/evt-petition-disposition/evaluations/claude-judge/cb/R/evaluation.json",
        "src/fedcourtsai/cli.py",
    ],
)
def test_cleanup_delete_outside_predictions_is_rejected(path: str) -> None:
    changes = parse_name_status(f"D\t{path}\n")
    with pytest.raises(PathJailError, match=r"not under a data/cases/.*predictions/ subtree"):
        assert_cleanup_within_jail(changes)


def test_run_id_scope_blocks_other_runs() -> None:
    changes = parse_name_status(
        "A\tdata/cases/scotus/1/events/e/predictions/claude-baseline/OTHER/prediction.json\n"
    )
    with pytest.raises(PathJailError, match="not under run id 'R'"):
        assert_within_jail(changes, run_id="R")


def test_run_id_scope_allows_matching_run() -> None:
    changes = parse_name_status(
        "A\tdata/cases/scotus/1/events/e/predictions/claude-baseline/R/prediction.json\n"
    )
    assert_within_jail(changes, run_id="R")


def test_rename_keys_on_new_path() -> None:
    # `git diff --name-status` renames carry old\tnew; we read the new path and the
    # R status (a rename is still not a pure addition).
    changes = parse_name_status("R100\tdata/old.json\tsrc/new.py\n")
    assert changes == [type(changes[0])(status="R", path="src/new.py")]


# --- big-case board jail ---------------------------------------------------


def test_board_writes_of_its_own_two_artifacts_pass() -> None:
    changes = parse_name_status("M\tmetrics/big-cases.json\nM\tmetrics/big-cases.md\n")
    assert_board_within_jail(changes)  # does not raise
    # The first run adds them rather than modifying them.
    assert_board_within_jail(parse_name_status("A\tmetrics/big-cases.json\n"))


def test_board_jail_rejects_any_other_path() -> None:
    # The lane auto-merges, so the jail is what stands in for a reviewer: a
    # sibling artifact under the same directory is still outside it.
    changes = parse_name_status("M\tmetrics/big-cases.json\nM\tmetrics/leaderboard.json\n")
    with pytest.raises(PathJailError, match="not one of the big-case board's artifacts"):
        assert_board_within_jail(changes)


def test_board_jail_rejects_a_deletion() -> None:
    # The board is a committed surface; the lane has no business removing it.
    with pytest.raises(PathJailError, match="the board PR only writes files"):
        assert_board_within_jail(parse_name_status("D\tmetrics/big-cases.md\n"))


# --- labeling branch jail --------------------------------------------------


def test_label_jail_admits_the_frames_labels_file_and_added_spend_records() -> None:
    assert_labels_within_jail(
        parse_name_status(
            "M\tdata/qp-topics/qp-topics.json\nA\tdata/qp-topics/spend/41609568171-1.json\n"
        ),
        branch="qp-topics/refresh",
    )
    assert_labels_within_jail(
        parse_name_status(
            "A\tdata/merits-alignment/alignment-side-codes.json\n"
            + "A\tdata/qp-topics/spend/41515227262-1.json\n"
        ),
        branch="merits-alignment/side-codes",
    )
    assert_labels_within_jail(
        parse_name_status("A\tdata/qp-topics/qp-topics-petition-dockets.json\n"),
        branch="qp-topics/petition-dockets-refresh",
    )
    with pytest.raises(PathJailError):
        assert_labels_within_jail(
            parse_name_status("M\tdata/qp-topics/qp-topics.json\n"),
            branch="qp-topics/petition-dockets-refresh",
        )
    # A spend-record PR carries the record alone.
    assert_labels_within_jail(
        parse_name_status("A\tdata/qp-topics/spend/41869898663-1.json\n"),
        branch="qp-topics/applications-refresh",
    )


def test_label_jail_refuses_another_frames_artifact() -> None:
    with pytest.raises(
        PathJailError, match=r"is not 'data/qp-topics/qp-topics-applications\.json'"
    ):
        assert_labels_within_jail(
            parse_name_status("M\tdata/qp-topics/qp-topics.json\n"),
            branch="qp-topics/applications-refresh",
        )


def test_label_jail_refuses_a_rewritten_or_deleted_spend_record_and_a_deleted_labels_file() -> None:
    for status in ("M", "D"):
        with pytest.raises(PathJailError, match="spend records are only added"):
            assert_labels_within_jail(
                parse_name_status(f"{status}\tdata/qp-topics/spend/41609568171-1.json\n"),
                branch="qp-topics/refresh",
            )
    with pytest.raises(PathJailError, match="the labels file is only written"):
        assert_labels_within_jail(
            parse_name_status("D\tdata/qp-topics/qp-topics.json\n"), branch="qp-topics/refresh"
        )


def test_label_jail_refuses_any_other_path_and_any_other_branch() -> None:
    for line in (
        "A\tdata/qp-topics/qp-topic-reference.json",
        "A\tdata/qp-topics/spend/notes.json",
        "A\tdata/qp-topics/spend/sub/1-1.json",
        "M\t.github/workflows/run-analytics.yml",
        "A\tdata/qp-topics/CLAUDE.md",
    ):
        with pytest.raises(PathJailError):
            assert_labels_within_jail(parse_name_status(line + "\n"), branch="qp-topics/refresh")
    with pytest.raises(PathJailError, match="not a labeling branch"):
        assert_labels_within_jail([], branch="merits-alignment/fits")


def test_label_and_refresh_jails_refuse_a_rename_or_copy_whatever_its_source() -> None:
    for line in (
        "R100\tsrc/x.py\tdata/qp-topics/qp-topics.json",
        "R100\tdata/qp-topics/spend/1-1.json\tdata/qp-topics/spend/2-1.json",
        "C100\tdata/qp-topics/spend/1-1.json\tdata/qp-topics/spend/2-1.json",
    ):
        with pytest.raises(PathJailError):
            assert_labels_within_jail(parse_name_status(line + "\n"), branch="qp-topics/refresh")
    for line in (
        "R100\tsrc/x.py\tmetrics/leaderboard.json",
        "C100\tmetrics/README.md\tmetrics/statpack.md",
    ):
        with pytest.raises(PathJailError, match="the refresh only writes files"):
            assert_refresh_within_jail(parse_name_status(line + "\n"))


def test_assert_label_paths_cli_exits_1_with_an_error_and_0_when_clean(tmp_path: Path) -> None:
    changes = tmp_path / "changes.txt"
    changes.write_text("A\tdata/qp-topics/spend/41869898663-1.json\n")
    args = ["assert-label-paths", "--branch", "qp-topics/refresh", "--name-status-file"]
    ok = CliRunner().invoke(app, [*args, str(changes)])
    assert ok.exit_code == 0
    assert "labels jail OK" in ok.output
    changes.write_text("M\tsrc/fedcourtsai/cli.py\n")
    bad = CliRunner().invoke(app, [*args, str(changes)])
    assert bad.exit_code == 1
    assert "::error::" in bad.output


# --- metrics refresh jail ---------------------------------------------------


def test_refresh_jail_admits_the_refreshed_artifacts() -> None:
    assert_refresh_within_jail(
        parse_name_status(
            "M\tdata/scope/scope.json\nM\tmetrics/leaderboard.json\nM\tmetrics/big-cases.md\n"
        )
    )


def test_refresh_jail_refuses_any_other_path_and_a_deletion() -> None:
    for line in (
        "M\tmetrics/README.md",
        "M\tmetrics/cert-backtest.json",
        "A\tmetrics/updates/2026-W45.md",
        "M\tdata/scope/other.json",
    ):
        with pytest.raises(PathJailError, match="not an artifact the metrics refresh writes"):
            assert_refresh_within_jail(parse_name_status(line + "\n"))
    with pytest.raises(PathJailError, match="the refresh only writes files"):
        assert_refresh_within_jail(parse_name_status("D\tmetrics/leaderboard.json\n"))


def test_refresh_jail_is_the_refreshs_own_artifact_list() -> None:
    assert frozenset(REFRESH_ARTIFACTS) == REFRESH_JAIL_PATHS
    assert REFRESH_BRANCH == PLAN_BRANCH


def test_assert_refresh_paths_cli_exits_1_with_an_error_and_0_when_clean(tmp_path: Path) -> None:
    changes = tmp_path / "changes.txt"
    changes.write_text("M\tmetrics/statpack.md\n")
    ok = CliRunner().invoke(app, ["assert-refresh-paths", "--name-status-file", str(changes)])
    assert ok.exit_code == 0
    assert "refresh jail OK" in ok.output
    changes.write_text("M\tmetrics/README.md\n")
    bad = CliRunner().invoke(app, ["assert-refresh-paths", "--name-status-file", str(changes)])
    assert bad.exit_code == 1


# --- weekly update history jail ---------------------------------------------


def test_update_jail_admits_added_week_files() -> None:
    assert_updates_within_jail(
        parse_name_status("A\tmetrics/updates/2026-W42.md\nA\tmetrics/updates/2026-W43.md\n")
    )


def test_update_jail_rejects_a_rewrite_or_deletion_of_a_published_week() -> None:
    for status in ("M", "D"):
        with pytest.raises(PathJailError, match="the history only adds files"):
            assert_updates_within_jail(
                parse_name_status(f"{status}\tmetrics/updates/2026-W42.md\n")
            )


def test_update_jail_refuses_a_rename_or_copy_into_the_history() -> None:
    for line in (
        "R100\tmetrics/x.md\tmetrics/updates/2026-W42.md",
        "C100\ta.md\tmetrics/updates/2026-W42.md",
    ):
        with pytest.raises(PathJailError, match="the history only adds files"):
            assert_updates_within_jail(parse_name_status(line + "\n"))


def test_assert_update_paths_cli_exits_1_with_an_error_and_0_when_clean(tmp_path: Path) -> None:
    changes = tmp_path / "changes.txt"
    changes.write_text("A\tmetrics/updates/2026-W42.md\n")
    ok = CliRunner().invoke(app, ["assert-update-paths", "--name-status-file", str(changes)])
    assert ok.exit_code == 0
    assert "update jail OK" in ok.output
    changes.write_text("M\tmetrics/updates/2026-W42.md\n")
    bad = CliRunner().invoke(app, ["assert-update-paths", "--name-status-file", str(changes)])
    assert bad.exit_code == 1
    assert "::error::" in bad.output


def test_update_jail_rejects_any_other_path() -> None:
    for path in (
        "metrics/updates/notes.md",
        "metrics/updates/2026-W42.md.bak",
        "metrics/updates/nested/2026-W42.md",
        "metrics/updates/2026-W00.md",
        "metrics/updates/2027-W53.md",
        "metrics/big-cases.md",
        "src/fedcourtsai/cli.py",
    ):
        with pytest.raises(PathJailError, match="not a weekly update file"):
            assert_updates_within_jail(parse_name_status(f"A\t{path}\n"))


# --- add-only union --------------------------------------------------------


def _tree(root: Path, files: dict[str, str]) -> Path:
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    return root


def test_union_copies_what_the_checkout_lacks(tmp_path: Path) -> None:
    src = _tree(tmp_path / "src", {"cases/s/1/events/e/evaluations/x/r/evaluation.json": "{}"})
    dest = tmp_path / "dest"
    dest.mkdir()
    report = union_cell_tree(src, dest)
    assert report.added == ("cases/s/1/events/e/evaluations/x/r/evaluation.json",)
    assert report.identical == () and report.refused == ()
    assert (dest / report.added[0]).read_text() == "{}"


def test_union_skips_identical_and_refuses_differing_files(tmp_path: Path) -> None:
    # The stale-tree race: the artifact carries an older version of a file a
    # deterministic writer has since advanced on main. The checkout's copy is
    # authoritative and must survive the union untouched.
    src = _tree(
        tmp_path / "src",
        {"cases/s/1/events/e/event.yaml": "resolved: false\n", "cases/s/1/case.yaml": "same\n"},
    )
    dest = _tree(
        tmp_path / "dest",
        {"cases/s/1/events/e/event.yaml": "resolved: true\n", "cases/s/1/case.yaml": "same\n"},
    )
    report = union_cell_tree(src, dest)
    assert report.refused == ("cases/s/1/events/e/event.yaml",)
    assert report.identical == ("cases/s/1/case.yaml",)
    assert report.added == ()
    assert (dest / "cases/s/1/events/e/event.yaml").read_text() == "resolved: true\n"


def test_union_of_a_missing_source_is_empty(tmp_path: Path) -> None:
    # A cell salvaged after an early death may have produced no data/ at all.
    report = union_cell_tree(tmp_path / "absent", tmp_path)
    assert report == type(report)((), (), ())


def test_union_refuses_symlinks_and_never_follows_them(tmp_path: Path) -> None:
    outside = _tree(tmp_path / "outside", {"secret.txt": "not for the ledger"})
    src = _tree(tmp_path / "src", {"cases/s/1/events/e/ok.json": "{}"})
    (src / "cases/s/1/events/e/link.json").symlink_to(outside / "secret.txt")
    (src / "cases/s/1/linkdir").symlink_to(outside)
    dest = tmp_path / "dest"
    dest.mkdir()
    report = union_cell_tree(src, dest)
    assert report.added == ("cases/s/1/events/e/ok.json",)
    assert set(report.refused) == {"cases/s/1/events/e/link.json", "cases/s/1/linkdir"}
    assert not (dest / "cases/s/1/linkdir").exists()
    assert not (dest / "cases/s/1/events/e/link.json").exists()


def test_union_refuses_a_file_shadowing_a_checkout_directory(tmp_path: Path) -> None:
    src = _tree(tmp_path / "src", {"cases/s/1/events": "a file where a directory belongs"})
    dest = _tree(tmp_path / "dest", {"cases/s/1/events/e/event.yaml": "resolved: true\n"})
    report = union_cell_tree(src, dest)
    assert report.refused == ("cases/s/1/events",)
    assert (dest / "cases/s/1/events/e/event.yaml").read_text() == "resolved: true\n"


def test_union_refuses_when_a_checkout_file_shadows_a_source_directory(tmp_path: Path) -> None:
    # The mirror case: the checkout holds a plain file where the artifact wants a
    # directory. mkdir would raise; the file must be refused, never abort the union.
    src = _tree(tmp_path / "src", {"cases/s/1/events/e/event.yaml": "resolved: false\n"})
    dest = _tree(tmp_path / "dest", {"cases/s/1/events": "a plain file"})
    report = union_cell_tree(src, dest)
    assert report.refused == ("cases/s/1/events/e/event.yaml",)
    assert report.added == ()
    assert (dest / "cases/s/1/events").read_text() == "a plain file"


def test_union_refuses_an_unreadable_source_file_and_carries_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = _tree(
        tmp_path / "src",
        {"cases/s/1/events/e/locked.json": "{}", "cases/s/1/events/e/ok.json": "{}"},
    )
    (src / "cases/s/1/events/e/locked.json").chmod(0o000)
    # Root reads a mode-000 file anyway, so under root the copy refuses it as an
    # ordinary user's would: a source with no read bit raises the PermissionError the
    # kernel raises for everyone but root.
    real_copy2 = shutil.copy2

    def copy2_as_non_root(source: Path, target: Path) -> object:
        if not Path(source).stat().st_mode & 0o444:
            raise PermissionError(13, "Permission denied", str(source))
        return real_copy2(source, target)

    if os.geteuid() == 0:
        monkeypatch.setattr(shutil, "copy2", copy2_as_non_root)
    dest = tmp_path / "dest"
    dest.mkdir()
    try:
        report = union_cell_tree(src, dest)
    finally:
        (src / "cases/s/1/events/e/locked.json").chmod(0o644)
    assert report.added == ("cases/s/1/events/e/ok.json",)
    assert report.refused == ("cases/s/1/events/e/locked.json",)


def test_union_refuses_a_write_through_a_symlinked_checkout_directory(tmp_path: Path) -> None:
    # A symlinked intermediate already in the checkout would carry the write
    # outside dest — refused, and nothing lands at the link's target.
    outside = tmp_path / "outside"
    outside.mkdir()
    src = _tree(tmp_path / "src", {"cases/s/1/note.txt": "escapes"})
    dest = tmp_path / "dest"
    (dest / "cases").mkdir(parents=True)
    (dest / "cases/s").symlink_to(outside)
    report = union_cell_tree(src, dest)
    assert report.refused == ("cases/s/1/note.txt",)
    assert list(outside.iterdir()) == []


def test_union_of_a_symlinked_source_root_is_empty(tmp_path: Path) -> None:
    real = _tree(tmp_path / "real", {"cases/s/1/x.json": "{}"})
    link = tmp_path / "link"
    link.symlink_to(real)
    dest = tmp_path / "dest"
    dest.mkdir()
    assert union_cell_tree(link, dest) == type(union_cell_tree(link, dest))((), (), ())
    assert not (dest / "cases").exists()


# --- collect plan ----------------------------------------------------------


def test_an_auto_released_round_marks_its_ready_commit_and_nothing_else() -> None:
    """The daily auto-release cap is counted from `main`'s commit subjects, so
    the mark rides the ready commit's subject and the title, which the merge
    commit takes as its subject; a held round carries no mark, and the draft
    PR, which never auto-merges, carries none either."""

    cells = [_cell("claude-baseline"), _cell("codex-baseline", validated=False)]
    released = collect_plan(
        FinalizeRole.predict, run_id="20261012T141200Z", cells=cells, auto_released=True
    )
    held = collect_plan(FinalizeRole.predict, run_id="20261012T141200Z", cells=cells)
    assert released.ready is not None and held.ready is not None
    assert released.ready.commit_message.endswith(AUTO_RELEASED_MARKER)
    assert released.ready.title.endswith(AUTO_RELEASED_MARKER)
    assert AUTO_RELEASED_MARKER not in held.ready.commit_message
    assert released.partial is not None
    assert AUTO_RELEASED_MARKER not in released.partial.commit_message
    # The counter reads both subjects exactly as the merge lands them: the
    # merge commit's (the title and number) and the ready commit's beneath it.
    merged = [f"{released.ready.title} (#2400)", released.ready.commit_message]
    assert count_auto_released(merged) == 1
    assert count_auto_released(merged[:1]) == count_auto_released(merged[1:]) == 1
    assert count_auto_released([f"{held.ready.title} (#2400)", held.ready.commit_message]) == 0


def test_all_ready_opens_one_ready_pr_no_draft() -> None:
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline"), _cell("codex-baseline")],
    )
    assert plan.partial is None
    assert plan.ready is not None
    assert plan.ready.draft is False
    assert plan.ready.branch == "predict/run-R"
    assert plan.ready.artifact_dirs == ("cell-claude-baseline-1", "cell-codex-baseline-1")
    assert "2 prediction(s)" in plan.ready.title


def test_salvageable_cell_drafts_skipped_cell_only_warns() -> None:
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[
            _cell("claude-baseline"),  # ready
            _cell("codex-baseline", validated=False),  # produced but invalid -> salvage
            _cell("gemini-baseline", produced=False),  # no output -> skipped, not committed
        ],
    )
    assert plan.ready is not None
    assert plan.ready.artifact_dirs == ("cell-claude-baseline-1",)
    # Only the cell that actually produced output is in the draft (committable).
    assert plan.partial is not None
    assert plan.partial.draft is True
    assert plan.partial.branch == "predict/run-R-partial"
    assert plan.partial.artifact_dirs == ("cell-codex-baseline-1",)
    assert "failed validation" in plan.partial.body
    # The no-output cell is reported for a warning, never committed.
    assert tuple(c.actor for c in plan.skipped if isinstance(c, CellStatus)) == ("gemini-baseline",)
    # The ready PR points the reader at the companion draft (salvage count only).
    assert "1 cell(s) need review" in plan.ready.body


def test_all_salvage_opens_only_draft() -> None:
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", agent_ok=False)],
    )
    assert plan.ready is None
    assert plan.partial is not None
    assert "agent stopped early" in plan.partial.body
    assert plan.skipped == ()


def test_a_cell_stopped_at_the_engine_deadline_says_so_in_the_draft() -> None:
    """The deadline is the one early stop whose cause the harness knows.

    The disarm step folds the watchdog's deadline marker into ``status.json``;
    the draft PR's reason column is where that survives the run, and the cell
    stays a salvage cell — the field names the cause, it never makes one ready.
    """
    stopped = CellStatus.from_dict(
        {
            "court": "scotus",
            "docket": 1,
            "event_id": "evt-petition-disposition",
            "actor": "codex-baseline",
            "run_id": "R",
            "produced": True,
            "validated": True,
            "agent_ok": False,
            "engine_deadline": True,
        },
        artifact_dir="cell-codex-baseline-1",
    )
    assert stopped.engine_deadline is True
    assert not stopped.ready
    plan = collect_plan(FinalizeRole.predict, run_id="R", cells=[stopped])
    assert plan.ready is None
    assert plan.partial is not None
    assert "engine deadline reached" in plan.partial.body
    # A status.json without the field reads as no deadline.
    legacy = CellStatus.from_dict(
        {
            "court": "scotus",
            "docket": 1,
            "event_id": "evt-petition-disposition",
            "actor": "codex-baseline",
            "run_id": "R",
            "produced": True,
            "validated": True,
            "agent_ok": False,
        },
        artifact_dir="cell-codex-baseline-1",
    )
    assert legacy.engine_deadline is False


def test_a_cell_that_wrote_nothing_before_the_deadline_still_names_it() -> None:
    """The commonest deadline stop writes nothing, so the cause rides "no output".

    A wedged cell that never produced a file is skipped rather than salvaged,
    and on a run where every cell failed the facts-only PR is the one surface
    that persists it — so its row carries the deadline beside "no output".
    """
    wedged = CellStatus.from_dict(
        {
            "court": "scotus",
            "docket": 1,
            "event_id": "evt-petition-disposition",
            "actor": "codex-baseline",
            "run_id": "R",
            "produced": False,
            "validated": False,
            "agent_ok": False,
            "engine_deadline": True,
        },
        artifact_dir="cell-codex-baseline-1",
    )
    plan = collect_plan(FinalizeRole.predict, run_id="R", cells=[wedged])
    assert plan.ready is None
    assert plan.partial is None
    assert plan.facts_only is not None
    assert "no output (engine deadline reached)" in plan.facts_only.body
    assert _cell("gemini-baseline", produced=False).deadline_note == ""


def test_only_skipped_opens_nothing_but_reports() -> None:
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", produced=False)],
    )
    assert plan.ready is None
    assert plan.partial is None
    assert tuple(c.actor for c in plan.skipped if isinstance(c, CellStatus)) == ("claude-baseline",)


def test_no_cells_opens_nothing() -> None:
    plan = collect_plan(FinalizeRole.predict, run_id="R", cells=[])
    assert plan.ready is None
    assert plan.partial is None
    assert plan.skipped == ()


def test_ready_pr_closes_trigger_issue_when_nothing_pending() -> None:
    plan = collect_plan(
        FinalizeRole.predict, run_id="R", cells=[_cell("claude-baseline")], issue=42
    )
    assert plan.ready is not None
    assert "Closes #42" in plan.ready.body


def test_ready_pr_keeps_issue_open_while_a_draft_remains() -> None:
    # A salvageable partial means unfinished work for the run, so the ready PR must
    # not close a named issue — the maintainer closes it after the draft.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline"), _cell("codex-baseline", validated=False)],
        issue=42,
    )
    assert plan.ready is not None
    assert "Closes #42" not in plan.ready.body
    assert plan.partial is not None and "Closes #42" not in plan.partial.body


def test_fully_absent_engine_blocks_issue_close() -> None:
    # An engine at 0/N (e.g. quota) leaves no salvage draft, and the live queue
    # is transition-driven so the gap never re-queues — the ready PR must NOT
    # close a named issue, or a third of the board vanishes silently. The gap
    # needs a named backfill, and the missing engine is named for it.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[
            _cell("claude-baseline"),
            _cell("gemini-baseline"),
            _cell("codex-baseline", produced=False),  # codex 0/1 -> absent
        ],
        issue=42,
    )
    assert plan.ready is not None
    assert plan.dead_actors == ("codex-baseline",)
    assert "Closes #42" not in plan.ready.body
    assert "codex-baseline" in plan.ready.body and "backfill" in plan.ready.body


def test_partial_engine_with_a_single_skip_still_closes() -> None:
    # An engine that produced some cells is not "absent": a single skipped cell
    # of a producing engine is a per-cell gap, not a missing engine, so it does
    # not hold the issue open (kept scoped to the whole-engine case #730 names).
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[
            _cell("codex-baseline", docket=1),  # codex produced here
            _cell("codex-baseline", docket=2, produced=False),  # ...skipped here
        ],
        issue=42,
    )
    assert plan.ready is not None
    assert plan.dead_actors == ()
    assert "Closes #42" in plan.ready.body


def test_render_flags_empty_is_blank() -> None:
    assert render_flags([]) == ""  # a run with no flag files renders nothing


def test_render_flags_orders_loudest_first() -> None:
    md = render_flags(
        [
            _flagset(
                "claude-baseline",
                AgentFlag(category=FlagCategory.scope, message="out of scope?"),
                AgentFlag(
                    category=FlagCategory.blocked,
                    severity=FlagSeverity.blocker,
                    message="no snapshot",
                ),
            )
        ]
    )
    assert "🚩 Agent flags (2)" in md
    # The blocker sorts above the info-level scope note regardless of input order.
    assert md.index("no snapshot") < md.index("out of scope?")
    assert "`claude-baseline`" in md


def test_render_flags_escapes_pipes_and_newlines() -> None:
    md = render_flags([_flagset("a", AgentFlag(category=FlagCategory.other, message="a | b\nc"))])
    # The message stays on one table row: newline collapsed, pipe escaped.
    assert "a \\| b c" in md
    assert "\nc |" not in md


_THEME = FlagTheme(id="widget-count", issue=77, summary="widget count is wrong", all_of=("widget",))


def test_render_flags_collapses_sibling_actors_on_one_event_into_one_row() -> None:
    """Three actors' notes on one event read as one row naming all three."""
    sets = [
        _flagset(
            actor,
            AgentFlag(category=FlagCategory.data_quality, message=f"{actor} saw it", event_id="e"),
        )
        for actor in ("claude-baseline", "codex-baseline", "gemini-baseline")
    ]
    md = render_flags(sets, themes=())
    rows = [line for line in md.splitlines() if line.startswith("| ") and "`scotus/1`" in line]
    assert len(rows) == 1
    assert "`claude-baseline`, `codex-baseline`, `gemini-baseline` (3)" in rows[0]
    assert "`codex-baseline`: codex-baseline saw it" in rows[0]
    assert "3 flag(s) in 1 row(s)" in md


def test_render_flags_keeps_a_repeated_note_once_with_every_writer() -> None:
    sets = [
        _flagset(actor, AgentFlag(category=FlagCategory.other, message="same  note"))
        for actor in ("a", "b")
    ]
    md = render_flags(sets, themes=())
    assert md.count("same note") == 1
    assert "`a`, `b`: same note" in md


def test_render_flags_lists_harness_notes_apart_from_the_agents() -> None:
    md = render_flags(
        [
            _flagset(
                "a",
                AgentFlag(category=FlagCategory.data_quality, message="agent says"),
                AgentFlag(
                    category=FlagCategory.data_quality,
                    message="harness says",
                    source=FlagSource.harness,
                ),
            )
        ],
        themes=(),
    )
    assert "2 flag(s) in 2 row(s); 1 flag(s) written by the harness" in md
    harness_row = next(line for line in md.splitlines() if "harness says" in line)
    assert "| harness |" in harness_row and "agent says" not in harness_row


def test_render_flags_names_the_untracked_issue_a_row_cites() -> None:
    md = render_flags(
        [_flagset("a", AgentFlag(category=FlagCategory.scope, message="see it", issue=4242))],
        themes=(_THEME,),
    )
    row = next(line for line in md.splitlines() if "see it" in line)
    assert "_cites #4242_" in row
    assert "tracked in" not in row


def test_render_flags_counts_a_tracked_theme_instead_of_listing_it() -> None:
    md = render_flags(
        [
            _flagset("a", AgentFlag(category=FlagCategory.data_quality, message="Widget off")),
            _flagset("b", AgentFlag(category=FlagCategory.other, message="the widget again")),
            _flagset("b", AgentFlag(category=FlagCategory.scope, message="a new theme")),
        ],
        themes=(_THEME,),
    )
    assert "Widget off" not in md and "widget again" not in md
    assert "a new theme" in md
    assert "tracked in #77 (widget count is wrong): 2 flag(s) from 2 actor(s) on 1 case(s)" in md
    assert "2 flag(s) on tracked theme(s), counted below" in md


def test_render_flags_always_lists_a_tracked_blocker() -> None:
    md = render_flags(
        [
            _flagset(
                "a",
                AgentFlag(
                    category=FlagCategory.blocked,
                    severity=FlagSeverity.blocker,
                    message="widget stopped me",
                ),
            )
        ],
        themes=(_THEME,),
    )
    assert "widget stopped me" in md
    assert "_tracked in #77_" in md


def test_render_flags_always_lists_a_normalised_flag_even_on_a_tracked_theme() -> None:
    """A coerced flag is never hidden inside a tracked count."""
    md = render_flags(
        [
            _flagset(
                "a",
                AgentFlag(
                    category=FlagCategory.other, message="widget, re-shaped", normalised=True
                ),
            )
        ],
        themes=(_THEME,),
    )
    assert "widget, re-shaped" in md
    assert "_tracked in #77_" in md
    assert "counted below" not in md


def test_render_flags_never_tags_a_harness_note_with_a_tracked_theme() -> None:
    md = render_flags(
        [
            _flagset(
                "a",
                AgentFlag(
                    category=FlagCategory.other, message="widget harness", source=FlagSource.harness
                ),
            )
        ],
        themes=(_THEME,),
    )
    assert "widget harness" in md
    assert "#77" not in md


def test_collect_plan_folds_flags_into_ready_body() -> None:
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        flags=[
            _flagset("claude-baseline", AgentFlag(category=FlagCategory.data_quality, message="x"))
        ],
    )
    assert plan.ready is not None
    assert "🚩 Agent flags" in plan.ready.body
    assert "🚩 Agent flags" in plan.flags_markdown


def test_collect_plan_folds_flags_into_draft_when_no_ready() -> None:
    # A fully-blocked-but-salvageable run still surfaces its flags on the draft.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", agent_ok=False)],
        flags=[_flagset("claude-baseline", AgentFlag(category=FlagCategory.blocked, message="y"))],
    )
    assert plan.ready is None
    assert plan.partial is not None and "🚩 Agent flags" in plan.partial.body


def test_collect_plan_flags_survive_with_no_pr() -> None:
    # Every cell produced nothing -> no PR at all, but the roll-up still travels.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", produced=False)],
        flags=[_flagset("claude-baseline", AgentFlag(category=FlagCategory.blocked, message="z"))],
    )
    assert plan.ready is None and plan.partial is None
    assert "🚩 Agent flags" in plan.flags_markdown


# --- agent-feedback tracking issue ------------------------------------------


def test_render_feedback_comment_empty_when_no_flags() -> None:
    # No flags this run -> nothing to post to the latched issue.
    assert render_feedback_comment(FinalizeRole.predict, "R", "") == ""


def test_render_feedback_comment_leads_with_marker_and_header() -> None:
    comment = render_feedback_comment(
        FinalizeRole.evaluate, "20260101T000000Z", "## 🚩 Agent flags"
    )
    # First line is the dedupe marker keyed on role/run, so a re-run posts once.
    assert comment.splitlines()[0] == feedback_marker(FinalizeRole.evaluate, "20260101T000000Z")
    assert "evaluate · run `20260101T000000Z`" in comment
    assert comment.endswith("## 🚩 Agent flags")


def test_feedback_marker_distinguishes_role_and_run() -> None:
    # The marker keys on both stage and run so two stages of the same run, and two
    # runs of the same stage, never collide as "already posted".
    assert feedback_marker(FinalizeRole.predict, "R") != feedback_marker(FinalizeRole.evaluate, "R")
    assert feedback_marker(FinalizeRole.predict, "R1") != feedback_marker(
        FinalizeRole.predict, "R2"
    )


def test_collect_plan_carries_feedback_comment_with_flags() -> None:
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        flags=[_flagset("claude-baseline", AgentFlag(category=FlagCategory.scope, message="q"))],
    )
    assert plan.feedback_comment.startswith(feedback_marker(FinalizeRole.predict, "R"))
    assert "🚩 Agent flags" in plan.feedback_comment


def test_collect_plan_feedback_comment_blank_without_flags() -> None:
    plan = collect_plan(FinalizeRole.predict, run_id="R", cells=[_cell("claude-baseline")])
    assert plan.feedback_comment == ""


def test_collect_plan_without_flags_leaves_body_clean() -> None:
    plan = collect_plan(FinalizeRole.predict, run_id="R", cells=[_cell("claude-baseline")])
    assert plan.flags_markdown == ""
    assert plan.ready is not None and "Agent flags" not in plan.ready.body


# --- stall detection (the infrastructure-failure signal) ---------------------


def test_stalled_when_every_cell_died_before_its_agent() -> None:
    # All cells: nothing produced AND the agent step failed — an infrastructure
    # stall (e.g. job-setup failures), not agents declining the work.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[
            _cell("claude-baseline", produced=False, agent_ok=False),
            _cell("codex-baseline", produced=False, agent_ok=False),
        ],
    )
    assert plan.stalled is True
    assert plan.ready is None and plan.partial is None


def test_not_stalled_when_an_agent_finished_cleanly_without_output() -> None:
    # An agent that ran to completion and produced nothing is a content outcome,
    # not a stall.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[
            _cell("claude-baseline", produced=False, agent_ok=True),
            _cell("codex-baseline", produced=False, agent_ok=True),
        ],
    )
    assert plan.stalled is False


def test_not_stalled_when_anything_was_produced() -> None:
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[
            _cell("claude-baseline"),
            _cell("codex-baseline", produced=False, agent_ok=False),
        ],
    )
    assert plan.stalled is False
    # An empty run (no cells at all) is the workflow's zero-artifact branch, not
    # the plan's call — the plan reports it un-stalled.
    assert collect_plan(FinalizeRole.predict, run_id="R", cells=[]).stalled is False


def test_render_stall_comment_names_the_role_and_retry_path() -> None:
    comment = render_stall_comment(FinalizeRole.predict, "https://github.com/o/r/actions/runs/1")
    assert "produced no output" in comment
    assert "https://github.com/o/r/actions/runs/1" in comment
    # The retry path is the lane's own next round, never a re-filed request.
    assert "the next scheduled predict round derives them again" in comment
    assert "run:predict" not in comment


def test_the_plan_carries_the_judgment_noun_for_each_role() -> None:
    """The collect action renders its per-cell warnings from this, rather than
    re-deriving the role's vocabulary in shell where it could drift from the PR
    title and commit message `_JUDGMENT_NOUN` already names."""
    for role, noun in ((FinalizeRole.predict, "prediction"), (FinalizeRole.evaluate, "evaluation")):
        plan = collect_plan(role, run_id="R", cells=[_cell("claude-baseline")])
        assert plan.noun == noun
        # Same source as the human-facing PR text, so the two cannot disagree.
        assert plan.ready is not None
        assert noun in plan.ready.title


def test_a_transfer_lost_artifact_withholds_the_issue_close() -> None:
    """The sharpest edge of per-artifact download: a lost artifact leaves no
    status.json, so it is invisible to the cell census. Without naming it, a
    partial transfer failure would auto-merge a PR presenting itself as the whole
    run while quietly omitting cells — a loud total loss turned into a quiet
    partial one."""
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline"), _cell("codex-baseline")],
        issue=42,
        missing_artifacts=["predict-gemini-baseline-scotus-1-evt-x"],
    )
    assert plan.ready is not None
    # Every collected cell was ready, so nothing else would have held the issue.
    assert plan.partial is None and not plan.dead_actors
    assert "Closes #42" not in plan.ready.body, "a lost cell must keep the issue open"
    assert "predict-gemini-baseline-scotus-1-evt-x" in plan.ready.body, "name the lost cell"
    assert "Re-run the `collect` job" in plan.ready.body, "point at the recovery path"
    assert plan.missing_artifacts == ("predict-gemini-baseline-scotus-1-evt-x",)


def test_a_fully_collected_run_still_closes_its_issue() -> None:
    """The counterpart: the new gate must not make every run hold its issue."""
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        issue=42,
        missing_artifacts=[],
    )
    assert plan.ready is not None
    assert "Closes #42" in plan.ready.body


def _expected(actor: str, event_id: str = "evt-petition-disposition") -> ExpectedCell:
    """Mirrors `_cell`'s identity so an expected cell can match an observed one."""
    return ExpectedCell(actor=actor, court="scotus", docket=1, event_id=event_id)


def test_a_queued_cell_that_uploaded_nothing_is_named_and_holds_the_issue() -> None:
    """The last invisible gap: a cell that dies before its upload leaves no
    status.json AND no artifact, so neither the census nor the transfer-loss
    list can see it. Only the plan's matrix knows it was ever queued."""
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        issue=42,
        expected=[_expected("claude-baseline"), _expected("gemini-baseline")],
    )
    assert plan.ready is not None
    assert plan.uncovered_cells == (_expected("gemini-baseline"),)
    assert "Closes #42" not in plan.ready.body
    assert "gemini-baseline" in plan.ready.body
    assert "need a re-derivation" in plan.ready.body, (
        "name the remedy, which differs from a lost artifact"
    )


def test_a_transfer_lost_cell_is_not_also_counted_as_never_uploaded() -> None:
    """Both gaps are 'absent from the census', but the remedies differ — re-run
    collect vs re-derive. Reporting one cell as both would misdirect the fix."""
    lost = _expected("gemini-baseline")
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        issue=42,
        expected=[_expected("claude-baseline"), lost],
        missing_artifacts=[cell_artifact_name(FinalizeRole.predict, lost)],
    )
    assert plan.uncovered_cells == (), "a transfer-lost cell is already accounted for"
    assert plan.missing_artifacts == ("predict-gemini-baseline-scotus-1-evt-petition-disposition",)
    assert plan.ready is not None
    assert "Re-run the `collect` job" in plan.ready.body
    assert "need a re-derivation" not in plan.ready.body


def test_without_a_matrix_the_plan_behaves_exactly_as_before() -> None:
    """`expected=()` must be a no-op, so the census is landable independently of
    the workflow change that supplies it."""
    plan = collect_plan(
        FinalizeRole.predict, run_id="R", cells=[_cell("claude-baseline")], issue=42
    )
    assert plan.uncovered_cells == ()
    assert plan.ready is not None
    assert "Closes #42" in plan.ready.body


def test_expected_cell_parses_both_predictor_and_evaluator_matrices() -> None:
    base = {"court": "scotus", "docket": 1, "event_id": "evt-x"}
    assert ExpectedCell.from_matrix_entry({**base, "predictor_id": "p"}).actor == "p"
    assert ExpectedCell.from_matrix_entry({**base, "evaluator_id": "e"}).actor == "e"
    with pytest.raises(ValueError, match="neither predictor_id nor evaluator_id"):
        ExpectedCell.from_matrix_entry(base)


# --- cell failure facts (the attempt-recording seam) -----------------------


def _expected_docket(actor: str, docket: int) -> ExpectedCell:
    return ExpectedCell(
        actor=actor, court="scotus", docket=docket, event_id="evt-petition-disposition"
    )


def test_cell_failures_one_fact_per_failed_cell_with_coarse_class() -> None:
    # One fact per truly-failed cell: skipped -> no_output, salvage -> partial,
    # uncovered -> died. A ready cell yields nothing. The actor also has a ready
    # cell (docket 1), so it is not a dead engine and no `quota` override applies.
    plan = collect_plan(
        FinalizeRole.evaluate,
        run_id="R",
        cells=[
            _cell("claude-judge", docket=1),  # ready -> no fact
            _cell("claude-judge", docket=2, produced=False),  # skipped -> no_output
            _cell("claude-judge", docket=3, validated=False),  # salvage -> partial
        ],
        expected=[_expected_docket("claude-judge", d) for d in (1, 2, 3, 4)],  # 4 died
    )
    facts = cell_failures(plan, run_id="R", role=FinalizeRole.evaluate)
    assert {f.docket: f.error_class for f in facts} == {2: "no_output", 3: "partial", 4: "died"}
    assert all(
        f.seam == "evaluate" and f.run_id == "R" and f.actor == "claude-judge" for f in facts
    )


def test_cell_failures_quota_class_for_dead_actor_and_excludes_lost() -> None:
    # A dead engine (0 produced) has its failed cells promoted to `quota`. A cell
    # whose artifact merely failed to transfer (missing_artifacts) is re-collectable,
    # not a cell failure, so it yields NO fact.
    lost = _expected_docket("claude-baseline", 9)
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[
            _cell("claude-baseline", docket=1),  # ready -> claude alive
            _cell("gemini-baseline", docket=1, produced=False),  # gemini 0 produced -> dead
        ],
        missing_artifacts=[cell_artifact_name(FinalizeRole.predict, lost)],
        expected=[lost],  # matched by missing_artifacts -> lost, not uncovered
    )
    assert plan.dead_actors == ("gemini-baseline",)
    facts = cell_failures(plan, run_id="R", role=FinalizeRole.predict)
    assert {(f.actor, f.error_class) for f in facts} == {("gemini-baseline", "quota")}


def test_cell_failures_empty_when_run_is_clean() -> None:
    plan = collect_plan(FinalizeRole.predict, run_id="R", cells=[_cell("claude-baseline")])
    assert cell_failures(plan, run_id="R", role=FinalizeRole.predict) == []


# --- facts-only PR (wholesale-failed run) ----------------------------------


def test_facts_only_pr_opens_when_every_cell_died_and_never_closes_the_issue() -> None:
    # A run whose only cells were skipped (produced nothing) opens no ready and no
    # draft, so its failure facts would die with the runner. The facts-only PR
    # carries them — auto-merging (not a draft), run-scoped branch — but must not
    # close a named issue, since the run genuinely failed.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", docket=2, produced=False)],
        issue=788,
    )
    assert plan.ready is None and plan.partial is None
    fo = plan.facts_only
    assert fo is not None
    assert fo.branch == "predict/run-R-facts"
    assert fo.draft is False
    assert fo.artifact_dirs == ()
    assert "Closes #" not in fo.body, "a failed run must close nothing"
    # There is exactly one failure fact for this run, which the PR exists to commit.
    assert len(cell_failures(plan, run_id="R", role=FinalizeRole.predict)) == 1


def test_a_starved_run_says_so_in_its_pr_body_and_a_clean_one_stays_quiet() -> None:
    # The comparability gap this exists to close: a run whose retrieval the
    # shared quota starved is otherwise indistinguishable from one it did not,
    # because the 429 evidence is digested away at capture. A clean run prints
    # nothing — a standing "0 throttled" paragraph trains the eye to skip
    # exactly the place the warning will one day appear.
    starved = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        throttle=ThrottleRollup(
            cells=4, throttled_cells=2, calls=120, throttled_calls=17, blind_cells=3
        ),
    )
    assert starved.ready is not None
    assert "Retrieval was throttled this run" in starved.ready.body
    assert "17 of 120" in starved.ready.body
    # The cells clause carries its own qualifier: the denominator is the logs
    # that could have shown a throttle, and the rest are named, not dropped.
    assert "2 of 4 cell log(s) whose results were legible" in starved.ready.body
    assert "3 further cell(s) captured no result" in starved.ready.body
    assert starved.throttle_markdown

    clean = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        throttle=ThrottleRollup(cells=4, throttled_cells=0, calls=120, throttled_calls=0),
    )
    assert clean.ready is not None
    assert "throttled" not in clean.ready.body
    assert clean.throttle_markdown == ""
    # No logs at all is not a claim about anything.
    assert render_throttle_note(None) == ""
    assert render_throttle_note(ThrottleRollup()) == ""


def test_a_run_no_cell_could_observe_says_so_rather_than_reading_as_clean() -> None:
    # Silence here would be read as "nothing was throttled", which is the
    # reading the marker exists to make impossible: every one of these cells
    # captured no manifest-tool result condition, so none of them could have
    # shown a throttle.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("gemini-baseline")],
        throttle=ThrottleRollup(blind_cells=6),
    )
    assert plan.ready is not None
    assert "Retrieval throttling was not observable this run" in plan.ready.body
    assert "none of 6 cell log(s)" in plan.ready.body
    assert "Capture-blind, not throttle-free" in plan.ready.body
    # A run with even one legible cell and no throttle is a real clean run and
    # stays quiet, blind cells beside it or not.
    mixed = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        throttle=ThrottleRollup(cells=1, calls=8, blind_cells=6),
    )
    assert mixed.throttle_markdown == ""


def test_the_throttle_note_reaches_a_draft_only_run_and_a_wholesale_failed_one() -> None:
    # Whichever PR the run opens is where a maintainer reads it. On a
    # wholesale-failed run that is the facts-only PR — and starvation is a live
    # candidate cause of exactly that failure.
    rollup = ThrottleRollup(cells=2, throttled_cells=2, calls=30, throttled_calls=30)
    draft_only = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", validated=False)],
        throttle=rollup,
    )
    assert draft_only.ready is None and draft_only.partial is not None
    assert "Retrieval was throttled this run" in draft_only.partial.body

    failed = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", produced=False)],
        throttle=rollup,
    )
    assert failed.facts_only is not None
    assert "Retrieval was throttled this run" in failed.facts_only.body


def _call(tool: str, query: str = "", **fields: object) -> RetrievalCall:
    return RetrievalCall(tool=tool, query=query or None, **fields)


def test_a_corpus_query_attempt_is_read_from_the_shell_row_not_a_written_file() -> None:
    # The attempt side is harness-captured, and only a row that could have RUN
    # the command counts. Every starved cell writes the command it tried into
    # its own retrieval.md, so without the shell gate one attempt would be
    # counted again for each file it was quoted into.
    assert attempted_corpus_query(
        [_call("Bash", "timeout 100 uv run fedcourts query --court scotus")]
    )
    assert attempted_corpus_query([_call("run_shell_command", "fedcourts query --limit 5")])
    # Every engine's shell spelling counts, including the payload-type name
    # capture falls back to — the gate reads the one shared classifier rather
    # than a second list that could drift from it.
    assert attempted_corpus_query([_call("local_shell_call", "uv run fedcourts query -n 3")])
    # `open-events` is the other half of the command family `used_corpus_query`
    # asks about, so both sides denominate over the same thing.
    assert attempted_corpus_query([_call("Bash", "uv run fedcourts open-events --court scotus")])
    assert not attempted_corpus_query(
        [_call("Write", '{"content": "ran `uv run fedcourts query --court scotus`"}')]
    )
    assert not attempted_corpus_query([_call("Bash", "uv run fedcourts corpus-info")])
    assert not attempted_corpus_query([])


def test_reading_the_manual_is_not_a_corpus_query() -> None:
    # The failure this screens out would report a CHOICE as an outage. A cell
    # that reads the flags and then decides the committed statpack answers its
    # question never touched the corpus — and `--help` inside a code-mode
    # program is the commonest shape such a cell takes.
    assert not attempted_corpus_query(
        [
            _call(
                CODE_MODE_PARENT_TOOL,
                'const r = await tools.exec_command({cmd:"uv run fedcourts query --help"})',
            )
        ]
    )
    assert not attempted_corpus_query([_call("Bash", "uv run fedcourts open-events -h")])
    # Nor is grepping this repository's docs for the command's name.
    assert not attempted_corpus_query([_call("Bash", "rg 'fedcourts query' docs/cli.md")])
    # But only the segment the match sits in decides: a chained read before the
    # real invocation must not disqualify it.
    assert attempted_corpus_query(
        [_call("Bash", "cat docs/cli.md | head -40; uv run fedcourts query --court scotus")]
    )
    # And a help read BESIDE a real query is still a cell that queried.
    assert attempted_corpus_query(
        [
            _call("Bash", "uv run fedcourts query --help"),
            _call("Bash", "timeout 100 uv run fedcourts query --court scotus --limit 5"),
        ]
    )


def test_a_lifted_builtin_row_is_a_code_mode_cell_s_corpus_attempt() -> None:
    """A code-mode cell's shell IS its lifted builtin rows, and the count reads them.

    The row is not shell-classed — the classifier's vocabulary is the engine
    tool names a judge sees, and the builtin is not one of them — so the
    attempt count reaches it on the lift marker instead: a row out of a
    program's own source that names no manifest tool. Deliberately not closed
    the other way (mapping the builtin into the shell class), which would move
    what a blinded staged log shows a judge; this decides one rollup and
    nothing about the masking surface.
    """
    lifted = _call(
        "exec_command",
        '{cmd:"uv run fedcourts query --court scotus --limit 5"}',
        result_capture="unobserved",
        call_source="code_mode_source",
    )
    assert neutral_tool_class(lifted.tool) != "shell"
    assert attempted_corpus_query([lifted])
    # The parent row is shell-classed, so a command inside its legible slice
    # still counts on its own — the two paths overlap rather than replace.
    parent = _call(CODE_MODE_PARENT_TOOL, 'await tools.exec_command({cmd:"fedcourts query -n 5"})')
    assert attempted_corpus_query([parent])
    # Every other screen still applies to a lifted row: reading the manual is
    # not a query, and a lifted MANIFEST row carries JSON arguments rather than
    # a command line, so the command's name inside one is not an invocation.
    assert not attempted_corpus_query(
        [
            _call(
                "exec_command",
                '{cmd:"uv run fedcourts query --help"}',
                result_capture="unobserved",
                call_source="code_mode_source",
            )
        ]
    )
    assert not attempted_corpus_query(
        [
            _call(
                "mcp__courtlistener__search",
                '{"q": "fedcourts query --court scotus"}',
                result_capture="unobserved",
                call_source="code_mode_source",
            )
        ]
    )
    # And the marker is what admits the row: the same tool name without it is
    # not evidence a command ran (a transcript row named for a builtin is the
    # engine's own wrapper record, not the program's source).
    assert not attempted_corpus_query(
        [_call("exec_command", '{cmd:"uv run fedcourts query --court scotus"}')]
    )


def test_a_lifted_builtin_that_runs_nothing_is_not_an_attempt() -> None:
    """Writing the command down is not running it, from inside a program either.

    The lift mints rows for five builtins and only two of them run anything;
    the other three carry prose the program wrote, verbatim, into the row's
    query slice. A patch that writes the attempted command into the cell's own
    `retrieval.md`, or a plan step naming it as the next thing to do, is the
    exact confusion the shell-class screen exists to prevent, arriving by
    another door — and it would name that cell in the run PR's starved list on
    evidence that no query ever ran.
    """
    plan = _call(
        "update_plan",
        '{plan:[{step:"pull priors with fedcourts query --court scotus"}]}',
        result_capture="unobserved",
        call_source="code_mode_source",
    )
    patch = _call(
        "apply_patch",
        '{input:"*** Update File: retrieval.md\\n+I tried `fedcourts query --court scotus`"}',
        result_capture="unobserved",
        call_source="code_mode_source",
    )
    assert not attempted_corpus_query([plan])
    assert not attempted_corpus_query([patch])
    # The other half of the pair does run one — a command fed to a process the
    # program already opened is as much an invocation as the one that opened it.
    fed = _call(
        "write_stdin",
        '{chars:"uv run fedcourts query --court scotus --limit 5\\n"}',
        result_capture="unobserved",
        call_source="code_mode_source",
    )
    assert attempted_corpus_query([fed])


def test_the_command_running_builtins_are_a_subset_of_what_the_lift_mints() -> None:
    # The attempt count classes the lift's builtin names by hand — which of
    # them run a command — so a name ADDED to the lift must be classified
    # rather than silently admitted or silently dropped. Pinned against the
    # lift's own pattern, the same way the code-mode parent's name is.
    minted = set(retrieval._CODE_MODE_BUILTIN_RE.pattern.split("(")[1].split(")")[0].split("|"))
    assert minted == {
        "exec_command",
        "write_stdin",
        "apply_patch",
        "view_image",
        "update_plan",
        "tool_search",
    }
    assert minted >= CODE_MODE_SHELL_BUILTINS


def test_the_code_mode_tripwire_fires_only_where_a_program_lifted_nothing() -> None:
    # A program-running cell with no lifted row beside it is the shape a lift
    # that stopped matching the engine's idiom leaves — and the shape a program
    # that called nothing leaves too, which is why the note hedges.
    program = _call(CODE_MODE_PARENT_TOOL, "const r = await tools.exec_command({cmd: 'ls'})")
    lifted = _call(
        "mcp__courtlistener__search",
        "{}",
        result_capture="unobserved",
        call_source="code_mode_source",
    )
    assert code_mode_lift_blind([program])
    assert not code_mode_lift_blind([program, lifted])
    # No code-mode parent at all is not a claim about capture.
    assert not code_mode_lift_blind([_call("Bash", "ls")])
    # Capture lifts two idioms out of a program, and each fails on its own. A
    # program's builtin calls are the commoner shape by far, so lifted builtin
    # rows must not vouch for the manifest idiom: a tripwire counting those
    # would go quiet exactly where the manifest spelling drifted.
    builtin = _call(
        "exec_command",
        '{cmd:"ls record"}',
        result_capture="unobserved",
        call_source="code_mode_source",
    )
    assert code_mode_lift_blind([program, builtin])
    assert not code_mode_lift_blind([program, builtin, lifted])
    # The parser tells a code-mode parent from an ordinary shell call by the
    # transcript item's TYPE, which no field of the row records — so a plain
    # `exec` trips this too, and is simultaneously a legible attempt. The note
    # hedges rather than pretending the rows separate the two.
    plain = _call(CODE_MODE_PARENT_TOOL, "uv run fedcourts query -n 5")
    assert code_mode_lift_blind([plain]) and attempted_corpus_query([plain])


def test_the_code_mode_parent_tool_matches_the_name_capture_mints_rows_under() -> None:
    # The tripwire keys on the name the retrieval parser gives a code-mode
    # parent row. A rename there must fail here rather than silently make the
    # tripwire unfireable.
    assert CODE_MODE_PARENT_TOOL == retrieval._CODEX_CODE_MODE_TOOL


def test_a_prior_starved_run_names_its_cells_and_a_served_one_stays_quiet() -> None:
    # A cell whose `fedcourts query` times out does not fail — it predicts from
    # whatever else it had — so without this note the only trace is one line in
    # one cell's tooling report, invisible across a fan-out.
    starved = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        prior_availability=PriorAvailabilityRollup(
            attempted=5, served=2, starved=("scotus/1/evt-x/claude-baseline",)
        ),
    )
    assert starved.ready is not None
    assert "Cells ran a corpus query and reported no corpus use" in starved.ready.body
    assert "1 of 5 cell(s)" in starved.ready.body
    assert "`scotus/1/evt-x/claude-baseline`" in starved.ready.body
    assert starved.prior_availability_markdown

    # Every attempt served is the clean run, and it says nothing at all — the
    # same convention the throttle note keeps, so the eye is not trained to
    # skip the place the warning will appear.
    served = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        prior_availability=PriorAvailabilityRollup(attempted=5, served=5),
    )
    assert served.prior_availability_markdown == ""
    assert "Cells ran a corpus query" not in (served.ready.body if served.ready else "")
    # And a run where no cell asked is not a claim about anything.
    assert render_prior_availability_note(None) == ""
    assert render_prior_availability_note(PriorAvailabilityRollup()) == ""


def test_an_unreadable_tooling_report_is_unknown_rather_than_starved() -> None:
    # "The cell said it got nothing" and "the cell said nothing" are different
    # claims, and only the first is evidence of starvation — so they get
    # different paragraphs and the louder one never speaks for both.
    note = render_prior_availability_note(
        PriorAvailabilityRollup(
            attempted=3, served=1, starved=("scotus/1/evt-x/a",), unreported=("scotus/2/evt-x/b",)
        )
    )
    assert "1 of 3 cell(s)" in note
    assert "cannot be read" in note
    assert "unknown, not served and not starved" in note
    assert "`scotus/2/evt-x/b`" in note

    # A run where nothing was reported and nothing was starved raises no
    # warning at all: `tooling.json` is invited, not required, so a run of
    # silent cells is not a run the corpus failed.
    unknown_only = render_prior_availability_note(
        PriorAvailabilityRollup(attempted=3, served=2, unreported=("scotus/2/evt-x/b",))
    )
    assert "Cells ran a corpus query and reported" not in unknown_only
    assert unknown_only.startswith("❔")
    # And no dangling name list where there are no starved cells to name.
    assert "— ." not in unknown_only


def test_the_prior_note_caps_the_cells_it_names() -> None:
    # The names are the actionable part, but a wide run could starve dozens and
    # a PR body that is one paragraph of cell ids stops being read at all.
    note = render_prior_availability_note(
        PriorAvailabilityRollup(
            attempted=20, starved=tuple(f"scotus/{n}/evt-x/a" for n in range(20))
        )
    )
    assert "`scotus/7/evt-x/a`" in note
    assert "`scotus/8/evt-x/a`" not in note
    assert "and 12 more" in note


def test_the_prior_note_cannot_be_broken_open_by_a_cell_id() -> None:
    # The ids are read out of files living in the cell's own writable tree, so
    # they get the same one-line, backtick-free treatment a flag message gets
    # before it goes into a table.
    note = render_prior_availability_note(
        PriorAvailabilityRollup(attempted=1, starved=("scotus/1/evt-x/`a\nb`",))
    )
    assert "`scotus/1/evt-x/a b`" in note
    assert "\n" not in note.split("\n\n")[0]


def test_the_stakes_note_is_silent_where_every_cell_placed_the_stakes() -> None:
    # A standing "0 missing" line on a surface read once per run trains the eye
    # to skip exactly the place the warning will one day appear, so a clean run
    # says nothing at all — the same convention the two retrieval notes keep.
    assert render_stakes_read_note(None) == ""
    assert render_stakes_read_note(StakesReadRollup()) == ""
    assert render_stakes_read_note(StakesReadRollup(cells=3, by_predictor=(("a", 0, 3),))) == ""


def test_the_stakes_note_counts_the_two_missing_shapes_apart() -> None:
    # A null carrying a reason is the prompt's null branch taken as written and
    # a null with nothing is the contract missed. They cost the case the same
    # read, which is why both are counted — and they are different answers,
    # which is why the reasoned ones get their own paragraph rather than being
    # folded into the warning.
    note = render_stakes_read_note(
        StakesReadRollup(
            cells=6,
            silent=("scotus/1/evt-x/gemini-baseline", "scotus/2/evt-x/gemini-baseline"),
            explained=("scotus/3/evt-x/codex-baseline",),
            by_predictor=(
                ("gemini-baseline", 2, 2),
                ("codex-baseline", 1, 2),
                ("claude-baseline", 0, 2),
            ),
        )
    )
    assert "3 of 6 prediction(s) this run carry no `big_case_score`" in note
    # Each count against that predictor's own cells, the clean engine included:
    # a bare numerator cannot tell "2 of 2" from "2 of 200", and the comparison
    # between engines is the whole reading.
    assert "`gemini-baseline` 2 of 2, `codex-baseline` 1 of 2, `claude-baseline` 0 of 2" in note
    assert "2 answered nothing at all" in note
    assert "A stated reason on 1 of them" in note
    assert "`scotus/3/evt-x/codex-baseline`" in note
    # The selection the coverage gap creates is named, since two predictors at
    # unequal coverage are ranked over different case sets.
    assert "rank over different populations" in note


def test_the_stakes_note_stays_off_the_miss_line_where_every_null_was_reasoned() -> None:
    """A round that honoured the contract must not be reported as one that
    missed it: the silent paragraph is the contract miss, so on a run whose
    every null carried a reason it does not print at all — a standing "0
    answered nothing" line would both frame the round wrongly and be the
    standing zero the renderer's silence convention exists to avoid."""
    note = render_stakes_read_note(
        StakesReadRollup(
            cells=2,
            explained=("scotus/3/evt-x/codex-baseline",),
            by_predictor=(("codex-baseline", 1, 2),),
        )
    )
    assert "answered nothing at all" not in note
    assert "A stated reason on 1 of them" in note


def test_the_stakes_note_caps_the_cells_it_names() -> None:
    # The same cap the prior note keeps: a wide round could drop dozens of
    # reads, and a PR body that is one paragraph of cell ids stops being read.
    note = render_stakes_read_note(
        StakesReadRollup(
            cells=20,
            silent=tuple(f"scotus/{n}/evt-x/a" for n in range(20)),
            by_predictor=(("a", 20, 20),),
        )
    )
    assert "`scotus/7/evt-x/a`" in note
    assert "`scotus/8/evt-x/a`" not in note
    assert "and 12 more" in note


def test_the_stakes_note_cannot_be_broken_open_by_an_id() -> None:
    # Every id here is the agent's own `prediction.json` field, read before
    # `validate` has held it to the ledger, and this note reaches the run's
    # Actions summary — so it gets the one-line, backtick-free treatment a flag
    # message gets before it goes into a table.
    note = render_stakes_read_note(
        StakesReadRollup(
            cells=1,
            silent=("scotus/1/evt-x/`a\nb`",),
            by_predictor=(("`a\nb`", 1, 1),),
        )
    )
    assert "`scotus/1/evt-x/a b`" in note
    assert "`a b` 1 of 1" in note
    assert "\n" not in note.split("\n\n")[0]


def test_the_stakes_note_rides_the_run_pr_body() -> None:
    # The Actions summary expires with the run; the PR body is where the census
    # is still readable a month later, beside the cells it is about.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        stakes_reads=StakesReadRollup(
            cells=1, silent=("scotus/1/evt-x/claude-baseline",), by_predictor=(("a", 1, 1),)
        ),
    )
    assert plan.stakes_read_markdown
    assert plan.stakes_read_markdown in (plan.ready.body if plan.ready else "")


def test_the_stakes_census_stays_off_the_facts_only_body() -> None:
    """That body's one property is that it carries no agent-written text, so the
    secret scan can never withhold the very failure facts it exists to persist —
    and the census names cells by the ids their own `prediction.json` carries. A
    wholesale-failed run has nothing to census anyway, so the note would buy
    nothing for that risk."""
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", produced=False)],
        stakes_reads=StakesReadRollup(
            cells=1, silent=("scotus/1/evt-x/claude-baseline",), by_predictor=(("a", 1, 1),)
        ),
    )
    assert plan.ready is None and plan.partial is None
    assert plan.facts_only is not None
    assert "Stakes read missing" not in plan.facts_only.body


def test_the_lift_blind_tripwire_prints_beside_the_prior_note_and_alone() -> None:
    # The tripwire is the blindness bound on the count above it, so it rides
    # the same note — including on a run where every attempt that COULD be seen
    # was served, which is exactly when the blindness matters most.
    both = render_prior_availability_note(
        PriorAvailabilityRollup(
            cells=6,
            attempted=2,
            starved=("scotus/1/evt-x/a",),
            code_mode_cells=4,
            lift_blind_cells=3,
        )
    )
    assert "Cells ran a corpus query and reported no corpus use" in both
    assert "Code-mode capture may be blind" in both

    alone = render_prior_availability_note(
        PriorAvailabilityRollup(
            cells=6, attempted=2, served=2, code_mode_cells=4, lift_blind_cells=3
        )
    )
    assert "Cells ran a corpus query and reported" not in alone
    # Its own denominator, because a bare numerator on a standing condition
    # reads as a fresh regression every run.
    assert "3 of 4 cell(s) that called the freeform" in alone


def test_the_prior_note_reaches_a_draft_only_run_and_a_wholesale_failed_one() -> None:
    # Whichever PR the run opens is where a maintainer reads it, and on a
    # wholesale-failed run that is the facts-only PR — priors that never
    # arrived are a live candidate cause of exactly that failure.
    rollup = PriorAvailabilityRollup(attempted=2, starved=("scotus/1/evt-x/a", "scotus/2/evt-x/a"))
    draft_only = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", validated=False)],
        prior_availability=rollup,
    )
    assert draft_only.partial is not None
    assert "Cells ran a corpus query and reported no corpus use" in draft_only.partial.body

    failed = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", produced=False)],
        throttle=ThrottleRollup(cells=2, throttled_cells=2, calls=30, throttled_calls=30),
        prior_availability=rollup,
    )
    assert failed.facts_only is not None
    # Both harness notes ride that one PR, and neither displaces the other.
    assert "Retrieval was throttled this run" in failed.facts_only.body
    assert "Cells ran a corpus query and reported no corpus use" in failed.facts_only.body


def test_facts_only_pr_covers_a_no_artifact_run_from_the_matrix_alone() -> None:
    # A no-artifact run has zero cells; the matrix census makes every queued cell
    # `uncovered` (died), so cell_failures still names them and the facts-only PR
    # opens to persist them. This is exactly the case the composite reorder feeds
    # by deriving the run id from the matrix.
    plan = collect_plan(
        FinalizeRole.evaluate,
        run_id="R",
        cells=[],
        issue=788,
        expected=[_expected_docket("claude-judge", d) for d in (1, 2)],
    )
    assert plan.ready is None and plan.partial is None
    assert plan.facts_only is not None
    assert plan.facts_only.branch == "evaluate/run-R-facts"
    assert "Closes #" not in plan.facts_only.body
    facts = cell_failures(plan, run_id="R", role=FinalizeRole.evaluate)
    assert [f.error_class for f in facts] == ["died", "died"]


def test_a_run_with_output_opens_no_facts_only_pr_so_facts_are_not_duplicated() -> None:
    # A ready PR already unions the same data/ (where the facts are written) into
    # its own commit, so opening a facts-only PR alongside would commit the facts
    # twice. The plan must therefore withhold it whenever any ready/partial opens —
    # even on a partial run that also has a failed sibling cell.
    ready_run = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[
            _cell("claude-baseline", docket=1),
            _cell("claude-baseline", docket=2, produced=False),
        ],
    )
    assert ready_run.ready is not None and ready_run.facts_only is None

    draft_run = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("codex-baseline", docket=1, validated=False)],  # salvage -> draft only
    )
    assert draft_run.partial is not None and draft_run.facts_only is None


def test_a_genuinely_empty_run_opens_no_facts_only_pr() -> None:
    # No cells and no matrix: nothing failed, nothing to record, no PR.
    plan = collect_plan(FinalizeRole.predict, run_id="R", cells=[])
    assert plan.ready is None and plan.partial is None and plan.facts_only is None


# `parse_cell_artifact_name` — the plan-time stranded-run guard reads a past
# run's cells out of their artifact names, having listed rather than downloaded
# them, so the split must survive the hyphens that both the actor id and the
# event id carry.


@pytest.mark.parametrize(
    "actor",
    ["claude-baseline", "codex-baseline", "gemini-baseline"],
)
@pytest.mark.parametrize(
    "event_id",
    [
        "evt-petition-cert",
        "evt-petition-arrival-disposition",
        "evt-merits-judgment",
    ],
)
def test_a_cell_artifact_name_round_trips_through_the_parse(actor: str, event_id: str) -> None:
    cell = ExpectedCell(actor=actor, court="scotus", docket=9026000183, event_id=event_id)
    name = cell_artifact_name(FinalizeRole.predict, cell)
    assert parse_cell_artifact_name(FinalizeRole.predict, name) == cell


@pytest.mark.parametrize(
    "name",
    [
        # The evaluate seam's own cells, read as predict.
        "evaluate-cross-judge-scotus-24001-evt-petition-cert",
        "predict-nonsense",  # no court/docket/event at all
        "predict-claude-baseline-scotus-x-evt-petition-cert",  # docket is not an integer
        "predict-claude-baseline-scotus-24001-petition-cert",  # event id lacks its `evt-` anchor
        # Round-trip rejects what the split reads but cannot rebuild.
        "predict-claude-baseline-scotus-024001-evt-petition-cert",
        "predict--scotus-24001-evt-petition-cert",  # empty actor
    ],
)
def test_an_unreadable_name_is_none_rather_than_a_guess(name: str) -> None:
    # A guessed split would withhold the wrong cell, which is worse than the
    # re-spend the guard exists to prevent.
    assert parse_cell_artifact_name(FinalizeRole.predict, name) is None


def test_an_absurd_docket_is_unreadable_rather_than_an_exception() -> None:
    # A digit run past the interpreter's int-parsing limit must degrade the one
    # record, not raise through the caller and disable the whole guard.
    name = "predict-claude-baseline-scotus-" + "9" * 5000 + "-evt-petition-cert"
    assert parse_cell_artifact_name(FinalizeRole.predict, name) is None


# `parse_run_branch` — the other half of the stranded-run guard's reading. It
# knows a run's *database* id and has to decide whether that run's collect PR
# merged; the PR carries the pipeline run id in its head ref and nothing else
# that ties it to a run, so the guard's join is only as sound as this parse.


@pytest.mark.parametrize("suffix", ["", "-partial", "-facts"])
def test_a_collect_branch_round_trips_through_the_parse(suffix: str) -> None:
    ref = run_branch(FinalizeRole.predict, "20260916T170237Z", suffix=suffix)
    assert parse_run_branch(FinalizeRole.predict, ref) == "20260916T170237Z"


def test_a_hand_salvage_branch_still_reads_as_its_run() -> None:
    # A maintainer salvaging a withheld collect opens a branch of their own. It
    # carries the run's output, so it must release the run exactly as the
    # writer's branch would — the suffix is not an allowlist.
    ref = "predict/run-20260916T201911Z-salvage"
    assert parse_run_branch(FinalizeRole.predict, ref) == "20260916T201911Z"


@pytest.mark.parametrize(
    "ref",
    [
        "evaluate/run-20260916T170237Z",  # another role's run branch
        "fix/stranded-guard",  # an ordinary feature branch
        "predict/run-not-a-stamp",  # a head that only looks like one
        "predict/run-20260916T170237",  # no zone marker, so not a run id
        "predict/20260916T170237Z",  # the prefix without `run-`
    ],
)
def test_an_unrelated_head_is_none_rather_than_a_guess(ref: str) -> None:
    # A guessed reading would release the wrong run — re-spending a fan-out —
    # or withhold one that landed. Either is worse than not matching.
    assert parse_run_branch(FinalizeRole.predict, ref) is None


def test_a_run_whose_cells_fetched_their_own_filings_says_which_and_a_clean_one_stays_quiet() -> (
    None
):
    # The comparability record: the provisioned document set is every
    # predictor's guaranteed-common input, so where one predictor in a fan-out
    # repaired a short set by live fetch and another did not, their numbers were
    # formed over different information. The fetch marks the cell's retrieval
    # log and nothing else, so the run PR is where the split has to be said or
    # it disappears with the run.
    fetched = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        self_provisioned=SelfProvisionedRollup(
            cells=60,
            fetch_cells=3,
            fetches=9,
            unreadable=2,
            names=(
                "scotus/73280412/evt-petition-disposition/claude-baseline",
                "scotus/73280412/evt-petition-disposition/codex-baseline",
                "scotus/73281629/evt-petition-disposition/codex-baseline",
            ),
            by_actor=(("claude-baseline", 1, 20), ("codex-baseline", 2, 40)),
        ),
    )
    assert fetched.ready is not None
    body = fetched.ready.body
    # The headline is the quotable unit, so it says what the count can carry —
    # a reach outside the provisioned set — and never that the record was short,
    # which the caveat further down explicitly denies.
    assert "Cells reached outside the provisioned document set for a court filing" in body
    assert "did not carry" not in body
    assert "3 of 60 legible cell log(s) this run carry 9 such call(s)" in body
    # Each actor against its own cells, in actor order: a bare numerator cannot
    # tell 2 of 4 from 2 of 40, and sorting by count would make the one cut that
    # must not be ranked read as a league table.
    assert "`claude-baseline` 1/20 cell(s), `codex-baseline` 2/40 cell(s)" in body
    # A log nothing could parse is carried, not read as a cell that reached for nothing.
    assert "2 further log(s) of this run could not be parsed" in body
    assert "scotus/73280412/evt-petition-disposition/claude-baseline" in body
    # A record, not a finding; a reach, not an acquisition; and nothing scores on it.
    assert "comparability record, not a finding" in body
    assert "A reach, not an acquisition" in body
    assert "Nothing scores or stratifies on any of it." in body
    assert fetched.self_provisioned_markdown

    # Silent where no cell fetched: a standing "0 self-provisioned" line on a
    # surface read once per run trains the eye to skip the place the warning
    # will one day appear.
    clean = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline")],
        self_provisioned=SelfProvisionedRollup(cells=60),
    )
    assert clean.ready is not None
    assert "reached outside the provisioned" not in clean.ready.body
    assert clean.self_provisioned_markdown == ""
    assert render_self_provisioned_note(None) == ""
    assert render_self_provisioned_note(SelfProvisionedRollup()) == ""


def test_the_self_provisioning_record_stays_off_the_facts_only_pr() -> None:
    # A wholesale-failed run produced no predictions, so there is no comparison
    # for the record to qualify — unlike the throttle and prior notes, which
    # name live candidate causes of the failure itself and do ride that body.
    plan = collect_plan(
        FinalizeRole.predict,
        run_id="R",
        cells=[_cell("claude-baseline", produced=False, validated=False, agent_ok=False)],
        throttle=ThrottleRollup(cells=2, throttled_cells=1, calls=10, throttled_calls=3),
        self_provisioned=SelfProvisionedRollup(
            cells=2,
            fetch_cells=1,
            fetches=1,
            names=("scotus/1/evt-petition-disposition/claude-baseline",),
            by_actor=(("claude-baseline", 1, 2),),
        ),
    )
    assert plan.ready is None and plan.partial is None
    assert plan.facts_only is not None
    assert "Retrieval was throttled this run" in plan.facts_only.body
    assert "Cells reached outside" not in plan.facts_only.body
    # It still leaves the process on the plan, for the surface that echoes it.
    assert plan.self_provisioned_markdown


def test_the_sidecar_note_names_each_actor_with_a_quiet_cell() -> None:
    # The one corpus-use reading that is the same for every engine, so it
    # names actors with their own denominators rather than one pooled rate.
    note = render_prior_availability_note(
        PriorAvailabilityRollup(
            sidecar_by_actor=(("claude-baseline", 0, 20), ("gemini-baseline", 11, 23))
        )
    )
    assert "Cells whose corpus sidecar logged no query" in note
    assert "`gemini-baseline` 11 of 23" in note
    assert "claude-baseline" not in note
    # Every counted cell queried: silent, like the other prior paragraphs.
    assert (
        render_prior_availability_note(
            PriorAvailabilityRollup(sidecar_by_actor=(("claude-baseline", 0, 20),))
        )
        == ""
    )


def test_the_sidecar_tally_folds_each_actor_against_its_own_cells(tmp_path: Path) -> None:
    def log(actor: str, queries: int | None) -> RetrievalLog:
        return RetrievalLog(
            case_id="scotus/1",
            run_id="R",
            role="predictor",
            actor_id=actor,
            engine="gemini" if actor.startswith("gemini") else "claude-code",
            corpus_service=None
            if queries is None
            else CorpusServiceRequests(
                queries=queries, queries_ok=queries, open_events=0, open_events_ok=0
            ),
        )

    rollup = PriorAvailabilityRollup()
    for actor, queries in [
        ("gemini-baseline", 0),
        ("claude-baseline", 2),
        ("gemini-baseline", 1),
        ("gemini-baseline", 0),
        # No sidecar log read: outside the denominator, not a quiet cell.
        ("claude-baseline", None),
    ]:
        rollup = _add_prior_cell(rollup, log(actor, queries), tmp_path / "retrieval_log.json")
    assert rollup.sidecar_by_actor == (("claude-baseline", 0, 1), ("gemini-baseline", 2, 3))
