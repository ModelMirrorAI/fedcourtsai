"""Which paths in a promotion the gate's optional admin-read ``contexts`` stage judges against.

``scripts/promotion-gate.sh contexts`` reads repository settings — the rulesets,
the environments, the contexts ``main`` requires — and judges them against what
the code expects. It needs repository-administration read, which no CI token
holds, so it runs by hand, as a one-off read: it is optional on every promotion
and no promotion owes it. What it guards drifts
when someone changes a setting, or when a batch changes what the settings are
judged against: a workflow renames a required job or names a new environment
(which GitHub creates unprotected), or a check's own expectations move.

:func:`contexts_due` names the paths in a batch that do the latter. The gate's
``contexts-due`` stage and the promotion train's body print them, so a
maintainer who wants a one-off read knows what a run would cover and when. The
stage reads `main`'s own workflows, so a workflow change is read once it has
merged; what else it reads comes from the checkout, so the rest is read before.
The note is informational: it never fails the gate and asks for no run.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from .promotion_record import git

#: What the ``contexts`` stage judges settings against. A directory entry ends in
#: ``/`` and covers everything under it; any other entry is one file.
CONTEXTS_SENSITIVE: tuple[str, ...] = (
    # The jobs `main`'s ruleset requires, and every environment a job names.
    ".github/workflows/",
    # The stage itself.
    "scripts/promotion-gate.sh",
    # The tested judgments the stage calls.
    "src/fedcourtsai/required_checks.py",
    "src/fedcourtsai/ruleset_checks.py",
    "src/fedcourtsai/environment_checks.py",
    # The corpus-check approver the environment is checked against: the config
    # that names it and the module that parses it.
    "config/corpus-check.yaml",
    "src/fedcourtsai/corpus_check.py",
)

#: The paths the stage reads from `main` rather than from the checkout: it
#: unpacks `main`'s own workflows, so a batch's workflow change is checked once
#: it has merged, not before.
_READ_FROM_MAIN = ".github/workflows/"

#: How many due paths the one-line verdict names before counting the rest.
_NAMED = 5


def contexts_due(paths: Iterable[str]) -> list[str]:
    """The paths in ``paths`` that the ``contexts`` stage judges settings against, sorted."""
    due = {
        path
        for path in (raw.strip() for raw in paths)
        if path
        and any(
            path.startswith(entry) if entry.endswith("/") else path == entry
            for entry in CONTEXTS_SENSITIVE
        )
    }
    return sorted(due)


def split_due(due: list[str]) -> tuple[list[str], list[str]]:
    """The paths the stage reads before the merge, and those it reads only after."""
    after = [path for path in due if path.startswith(_READ_FROM_MAIN)]
    return [path for path in due if not path.startswith(_READ_FROM_MAIN)], after


def batch_paths(repo: Path, at: str, main_ref: str) -> list[str]:
    """The paths a promotion of ``at`` changes on ``main_ref``: the three-dot diff.

    Three-dot, from the merge base, so what ``main`` gained since the batch
    branched (data commits, a promotion record) is not read as the batch's own.
    Where history criss-crosses and there is more than one merge base, git
    picks one; the verdict is advisory, so that edge is accepted.
    """
    return git(repo, "diff", "--name-only", f"{main_ref}...{at}").splitlines()


def verdict_line(due: list[str]) -> str:
    """The one line the gate prints: what the optional stage would read, and when."""
    if not due:
        return "contexts: optional — the batch changes nothing the admin-read stage judges against"
    named = ", ".join(due[:_NAMED])
    more = f" (+{len(due) - _NAMED} more)" if len(due) > _NAMED else ""
    before, after = split_due(due)
    when = []
    if before:
        when.append("before merging")
    if after:
        when.append("after merging for the workflow changes, since it reads main's workflows")
    return (
        f"contexts: optional — the batch changes {named}{more}; a one-off "
        f"`scripts/promotion-gate.sh contexts` run with an admin-read token reads them "
        f"{' and '.join(when)}"
    )
