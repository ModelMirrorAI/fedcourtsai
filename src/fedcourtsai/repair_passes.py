"""run-repair's maintenance passes: what each one accepts, and the selector gate.

``run-repair.yml`` is one dispatch form over many passes, and every pass reads
the same five inputs differently: one takes a bound, another a parse label,
another a list of cells, most take no options. :data:`PASSES` is that table,
one entry per pass, and :func:`validate` is the credential-free refusal the
workflow's ``validate`` job runs before any writer job mints a token, assumes a
role or takes the corpus-write lock.

A field the pass does not take is refused rather than ignored: a number left
over from the previous dispatch is exactly how a bound meant for one pass
silently reaches another. Every refusal here that a step can reach is also
enforced in the step that acts on the input, which is the check of record; this
gate is the fail-fast copy. The two copies are kept word-for-word identical:
each refusal below is held as the step's own shell text, placeholder for
placeholder (``${REPAIR}``, ``${option}``), so
``tests/test_workflow_cell_invariants.py`` compares them directly and one
mistake never produces two differently worded refusals depending on where it
was caught.

:data:`PERSIST` is how the corpus job commits each pass's apply: the job's
persist step runs this file with the argument ``persist`` and stages, commits
and pushes what the selected pass's record names, so a pass step ends at its
write. The credential split's document writer commits the OCR recovery's apply
from the same record.

**This file imports only the standard library, and the validate job runs it
by path** (``python3 -I -S src/fedcourtsai/repair_passes.py``) from a sparse
checkout holding this file alone, with the runner's own Python and no project
environment, so the gate in front of the writer credentials needs neither the
lockfile nor an install. ``tests/test_repair_passes.py`` refuses a non-stdlib
import, and pins the table against the dispatch form and the jobs' gates.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

#: The mode that writes; anything else is a dry run.
APPLY = "apply"

#: The dispatch form's initial state, which names no pass.
NO_PASS = "none"

#: A bound read off a dry-run ledger.
_BOUND = re.compile(r"[1-9][0-9]*")
#: A distribution parse label. Whether it is *registered* is the command's
#: refusal, not this one's: the registry lives in package code.
_PARSE_LABEL = re.compile(r"[a-z][a-z0-9-]*")
#: A two-digit October Term.
_TERM = re.compile(r"[0-9]{2}")
#: One re-grade subject, court/docket/event/run_id/actor. The grammar excludes
#: `.` deliberately: with no dots no field can be a `..` path segment.
REGRADE_CELL = re.compile(r"[a-z0-9-]+/[0-9]+/evt-[a-z0-9-]+/[0-9]{8}T[0-9]{6}Z/[a-z0-9-]+")

#: One case the re-cut is named, and how many one dispatch may name: the
#: re-cut command's own grammar and ceiling.
RECUT_CASE = re.compile(r"scotus/[0-9]{1,12}")
MAX_RECUT_CASES = 50
#: Separators the option list splits on: commas, spaces, tabs, line ends —
#: exactly the shell copy's, so a token one copy splits the other does too.
_OPTION_SEPARATORS = re.compile(r"[, \t\r\n]+")
#: Separators the cell list splits on: the same, less the comma.
_CELL_SEPARATORS = re.compile(r"[ \t\r\n]+")

# The refusals, in the shell copies' own words. A placeholder is the shell
# expansion the step prints in its place; `_render` fills it.
NO_PASS_NAMED = (
    "repair names no pass — pick one from the list. A dispatch left on the default "
    "asked for nothing."
)
UNKNOWN_PASS = (
    "unknown repair pass '${REPAIR}' — the selector and this validation have drifted "
    "apart; correct the workflow."
)
UNKNOWN_OPTION = (
    "repair=${REPAIR} does not accept the option '${option}' — it accepts: "
    "${accepted_options:-none}."
)
OPTION_LIST_REFUSED = "refusing the whole option list — correct the switches above and re-dispatch."
BOUND_NOT_TAKEN = (
    "repair=${REPAIR} takes no repair_bound — its blast radius is fixed in code, or "
    "it has none. Clear the field and re-dispatch."
)
TARGET_NOT_TAKEN = (
    "repair=${REPAIR} takes no repair_target — only the distribution re-derivation "
    "(a parse label), the re-grade and the refused-attempt removal (cell lists), "
    "the application back-fill (a Term), and the re-cut and the decision-below re-read "
    "(case lists) name a subject. Clear the field and re-dispatch."
)
BOUND_NEEDED_ON_APPLY = (
    "repair=${REPAIR} with repair_mode=apply needs repair_bound set to a positive "
    "integer — the count read off a previous dry-run dispatch's ledger. Re-dispatch "
    "with that number."
)
BOUND_READ_IN_BOTH_MODES = (
    "repair=${REPAIR} reads repair_bound in BOTH modes, so it must be a positive "
    "integer wherever it is set — a bound its dry run would also spend. Clear the "
    "field or correct the number."
)
INCLUDE_SCORED_NEEDS_BOUND = (
    "the include-scored option needs repair_bound set to a positive integer — "
    "relabelling a graded cell takes on a re-grade backlog, so its size is stated "
    "up front in dry-run as much as in apply. Read the held-back lines off a plain "
    "dry-run dispatch's ledger."
)
PARSE_LABEL_NEEDED = (
    "repair=rederive-distribution-parse needs repair_target set to a distribution "
    "parse label — lowercase, e.g. dist-v2. A re-derivation names its reading rather "
    "than inheriting the ingest default, so there is no default to fall back on. "
    "Re-dispatch with the label."
)
TERM_NEEDED = (
    "repair=${REPAIR} needs repair_target set to a two-digit October Term, e.g. 24 — "
    "the back-fill reads one named Term per dispatch, so its ledger and the bound an "
    "apply carries answer for the same Term. Re-dispatch with the Term."
)
MALFORMED_CELL = (
    "malformed regrade cell (want court/docket/event/run_id/actor, e.g. "
    "scotus/1119228/evt-petition-certiorari/20260624T103000Z/claude-judge): ${line}"
)
CELL_LIST_REFUSED = "refusing the whole list — correct the lines above and re-dispatch."
NO_CELLS = "repair=regrade-stale names no cells — set repair_target."
MALFORMED_ATTEMPT_CELL = (
    "malformed attempt cell (want court/docket/event/run_id/actor, e.g. "
    "scotus/9526000634/evt-brief-response-disposition/20261105T203825Z/claude-baseline): ${line}"
)
NO_ATTEMPT_CELLS = "repair=refused-attempt-removal names no cells — set repair_target."
MALFORMED_CASE = "malformed case (want scotus/<docket id>, e.g. scotus/9026000654): ${line}"
REPEATED_CASE = "case named twice: ${line}"
CASE_LIST_REFUSED = "refusing the whole case list — correct the lines above and re-dispatch."
TOO_MANY_CASES = (
    "repair=${REPAIR} takes at most 50 cases in repair_target — split the list across dispatches."
)
NO_CASES = "repair=${REPAIR} names no cases — set repair_target."
NAMED_CASES_TAKE_NO_ALL_LIVE = (
    "repair=${REPAIR} with cases in repair_target takes no all-live option — the named "
    "cases' rows are the class. Clear one of the two and re-dispatch."
)

#: Every refusal this gate can print, for the pairing test.
REFUSALS = frozenset(
    {
        NO_PASS_NAMED,
        UNKNOWN_PASS,
        UNKNOWN_OPTION,
        OPTION_LIST_REFUSED,
        BOUND_NOT_TAKEN,
        TARGET_NOT_TAKEN,
        BOUND_NEEDED_ON_APPLY,
        BOUND_READ_IN_BOTH_MODES,
        INCLUDE_SCORED_NEEDS_BOUND,
        PARSE_LABEL_NEEDED,
        TERM_NEEDED,
        MALFORMED_CELL,
        CELL_LIST_REFUSED,
        NO_CELLS,
        MALFORMED_ATTEMPT_CELL,
        NO_ATTEMPT_CELLS,
        MALFORMED_CASE,
        REPEATED_CASE,
        CASE_LIST_REFUSED,
        TOO_MANY_CASES,
        NO_CASES,
        NAMED_CASES_TAKE_NO_ALL_LIVE,
    }
)

#: The two options that change what the gate itself requires or says.
INCLUDE_SCORED = "include-scored"
INCLUDE_FAILED_ATTEMPTS = "include-failed-attempts"
#: The re-cut's scope option, which a named case list replaces.
ALL_LIVE = "all-live"
#: The document back-fill's switch to its link-source mode's class.
LINK_SOURCE = "link-source"

# The corpus passes' job, and the jobs each credential-split pass runs: a
# projection, the link-source lend job (which acts on the document back-fill's
# link-source worklist alone), a credential-free parse, and the writer that
# lands its plan.
_CORPUS = ("repair",)
_HANDOFF = ("handoff-projection", "handoff-lend", "handoff-parse")


@dataclass(frozen=True)
class RepairPass:
    """What one pass reads from the dispatch form, and where it runs.

    ``bound_flag`` is the CLI flag ``repair_bound`` reaches, or empty for a pass
    that takes none. ``target_kind`` is how ``repair_target`` is read — a parse
    label, a cell list (``cells`` for the re-grade, ``attempts`` for the
    refused-attempt removal), a Term, the re-cut's optional case list
    (``cases``), or the decision-below re-read's required one
    (``named-cases``) — or empty for a pass that names no subject.
    ``options`` is the pass's closed vocabulary for ``repair_options``.
    ``jobs`` are the workflow jobs a dispatch of the pass runs.
    """

    name: str
    jobs: tuple[str, ...]
    bound_flag: str = ""
    bound_required_on_apply: bool = False
    #: The pass's dry run also spends the bound, because it fetches per
    #: candidate, so the number must satisfy the grammar in both modes.
    bound_read_on_dry_run: bool = False
    target_kind: str = ""
    options: tuple[str, ...] = ()


def _bounded(
    name: str,
    flag: str,
    jobs: tuple[str, ...] = _CORPUS,
    *,
    bound_read_on_dry_run: bool = False,
    target_kind: str = "",
    options: tuple[str, ...] = (),
) -> RepairPass:
    """A pass whose apply carries the count its dry run's ledger reported."""
    return RepairPass(
        name=name,
        jobs=jobs,
        bound_flag=flag,
        bound_required_on_apply=True,
        bound_read_on_dry_run=bound_read_on_dry_run,
        target_kind=target_kind,
        options=options,
    )


#: Every pass the dispatch form offers, in its order.
PASSES: Mapping[str, RepairPass] = {
    p.name: p
    for p in (
        RepairPass("unlatch-overselected", _CORPUS),
        RepairPass("qp-backfill", _CORPUS),
        RepairPass("rederive-distribution-parse", _CORPUS, target_kind="parse"),
        _bounded("normalize-docket-markings", "--max-rewrites"),
        _bounded("response-backfill", "--max-fills"),
        _bounded("ocr-recovery", "--max-cases", (*_HANDOFF, "documents")),
        _bounded(
            "document-backfill",
            "--max-cases",
            (*_HANDOFF, "documents"),
            bound_read_on_dry_run=True,
            options=(LINK_SOURCE,),
        ),
        _bounded(
            "recut",
            "--max-cases",
            (*_HANDOFF, "documents-dry-run", "documents"),
            bound_read_on_dry_run=True,
            target_kind="cases",
            options=(ALL_LIVE,),
        ),
        _bounded("arrival-backfill", "--max-fills"),
        _bounded("merits-phantom-removal", "--max-removals", options=(INCLUDE_FAILED_ATTEMPTS,)),
        _bounded("disposition-convergence", "--max-relabels", options=(INCLUDE_SCORED,)),
        _bounded("lost-outcomes", "--max-cases"),
        _bounded("event-definition-backfill", "--max-rewrites"),
        _bounded("amicus-rederive", "--max-changes"),
        _bounded("cert-amicus-rederive", "--max-changes"),
        _bounded("salience-cert-backfill", "--max-fills"),
        _bounded("application-reread", "--max-changes"),
        _bounded("decision-below-reread", "--max-changes", target_kind="named-cases"),
        _bounded("live-snapshot-restore", "--max-restores"),
        RepairPass("regrade-stale", ("regrade",), target_kind="cells"),
        RepairPass("refused-attempt-removal", ("regrade",), target_kind="attempts"),
        _bounded(
            "opinion-votes", "--max-stamps", (*_HANDOFF, "votes"), options=("replace-differing",)
        ),
        _bounded(
            "order-votes", "--max-stamps", (*_HANDOFF, "votes"), options=("replace-differing",)
        ),
        _bounded(
            "application-backfill", "--max-rows", (*_HANDOFF, "applications"), target_kind="term"
        ),
        _bounded("decision-record", "--max-fills", ("decision-record",)),
        _bounded("opinion-record", "--max-rows", (*_HANDOFF, "opinion-record")),
    )
}


@dataclass(frozen=True)
class Persist:
    """How the corpus job commits one pass's apply, once the pass step exits.

    The blob is pushed before the pointer is committed, as everywhere: an apply
    that pushed the blob but failed before the commit publishes nothing,
    because readers resolve the committed pointer. ``message`` is the commit
    message, ``label`` names the push in the retry log, and ``unchanged`` is
    what the step says when nothing moved. ``stages_data`` adds ``data/`` to
    the commit, for a pass that also writes the committed ledger.
    """

    message: str
    label: str
    unchanged: str
    stages_data: bool = False


#: Every corpus pass's commit. A pass whose durable write is the content
#: store's (the questions-presented back-fill) can leave the blob
#: byte-identical, so an unmoved pointer there is the converged outcome its own
#: step verified, not a missing write.
PERSIST: Mapping[str, Persist] = {
    "unlatch-overselected": Persist(
        message="repair: clear pre-resize salience overhang",
        label="unlatch-overselected pointer",
        unchanged="No overhang to clear; nothing to persist.",
    ),
    "qp-backfill": Persist(
        message="repair: converge corpus (questions presented)",
        label="questions-presented pointer",
        unchanged=(
            "pointer unmoved — the durable write is the content store's, verified converged above."
        ),
    ),
    "rederive-distribution-parse": Persist(
        message="repair: converge corpus (distribution counts)",
        label="distribution-count pointer",
        unchanged="Distribution counts already re-derived under this parse; nothing to persist.",
    ),
    "normalize-docket-markings": Persist(
        message="repair: converge corpus (docket markings)",
        label="docket-marking pointer",
        unchanged="Docket markings already converged; nothing to persist.",
    ),
    "response-backfill": Persist(
        message="repair: converge corpus (dated response signals)",
        label="response-signal pointer",
        unchanged="Response signals already filled; nothing to persist.",
    ),
    "ocr-recovery": Persist(
        message="repair: recover scanned filings (OCR)",
        label="OCR recovery pointer",
        unchanged="Recovered text is in the content store; the index pointer is unchanged.",
    ),
    # Stages `data/` for the dedupe prerequisite its writer applies first, whose
    # merge moves minted-event directories with the re-keyed rows; the pass
    # itself writes no ledger path.
    "document-backfill": Persist(
        message="repair: provision missing primary documents",
        label="document backfill pointer",
        unchanged="Recovered documents are in the content store; the index pointer is unchanged.",
        stages_data=True,
    ),
    "recut": Persist(
        message="repair: re-cut head-cut filings",
        label="document re-cut pointer",
        unchanged="Re-cut text is in the content store; the index pointer is unchanged.",
    ),
    "arrival-backfill": Persist(
        message="repair: converge corpus (interim arrival stamps)",
        label="arrival-stamp pointer",
        unchanged="Arrival stamps already converged; nothing to persist.",
    ),
    "merits-phantom-removal": Persist(
        message="repair: converge corpus (ungranted merits phantoms)",
        label="merits-phantom pointer",
        unchanged="No ungranted merits phantoms to remove; nothing to persist.",
        stages_data=True,
    ),
    "disposition-convergence": Persist(
        message="repair: converge corpus (disposition labels)",
        label="disposition-label pointer",
        unchanged="Disposition labels already converged; nothing to persist.",
        stages_data=True,
    ),
    "lost-outcomes": Persist(
        message="repair: record lost ledger outcomes",
        label="lost-outcome pointer",
        unchanged="No lost outcomes left to record; nothing to persist.",
        stages_data=True,
    ),
    "event-definition-backfill": Persist(
        message="repair: back-fill committed event definitions from the corpus",
        label="event-definition pointer",
        unchanged="Event definitions already back-filled; nothing to persist.",
        stages_data=True,
    ),
    "amicus-rederive": Persist(
        message="repair: re-derive amicus counts and re-freeze interim outcomes",
        label="amicus-rederive pointer",
        unchanged="Amicus counts already re-derived and outcomes re-frozen; nothing to persist.",
        stages_data=True,
    ),
    "cert-amicus-rederive": Persist(
        message="repair: back-fill cert amicus counts",
        label="cert-amicus-rederive pointer",
        unchanged="Cert amicus counts already filled; nothing to persist.",
    ),
    "salience-cert-backfill": Persist(
        message="repair: back-fill the sal-v5 cert columns",
        label="salience-cert-backfill pointer",
        unchanged="The sal-v5 cert columns already filled; nothing to persist.",
    ),
    "application-reread": Persist(
        message="repair: re-read the resolved applications' interim readings and asks",
        label="application-reread pointer",
        unchanged="Interim readings and asks already filled; nothing to persist.",
    ),
    "decision-below-reread": Persist(
        message="repair: clear decision-below fill stamps for a re-read",
        label="decision-below-reread pointer",
        unchanged="No fill stamp left to clear on the named cases; nothing to persist.",
    ),
    "live-snapshot-restore": Persist(
        message="repair: restore replaced live snapshots",
        label="live-snapshot-restore pointer",
        unchanged=(
            "pointer unmoved — the restore writes the content store alone, and its dry run "
            "is the control."
        ),
    ),
}


@dataclass(frozen=True)
class Verdict:
    """The gate's answer: the lines it prints, and whether the dispatch stands."""

    accepted: bool
    errors: tuple[str, ...] = ()
    notices: tuple[str, ...] = ()


_PLACEHOLDER = re.compile(r"\$\{(REPAIR|option|accepted_options:-none|line)\}")


def _render(template: str, **values: str) -> str:
    """Fill a refusal's shell placeholders the way the shell would, in one pass.

    One pass, so a value that itself spells a placeholder is printed as typed.
    """
    filled = {
        "REPAIR": values.get("repair", ""),
        "option": values.get("option", ""),
        "accepted_options:-none": values.get("accepted") or "none",
        "line": values.get("line", ""),
    }
    return _PLACEHOLDER.sub(lambda match: filled[match.group(1)], template)


def _tokens(text: str, separators: re.Pattern[str]) -> list[str]:
    return [token for token in separators.split(text) if token]


def _field_refusal(
    selected: RepairPass, *, mode: str, bound: str, target: str, chosen: list[str]
) -> str:
    """The refusal of a bound or target the pass cannot take as given, or ''."""
    well_formed_bound = _BOUND.fullmatch(bound) is not None
    if not selected.bound_flag and bound:
        return BOUND_NOT_TAKEN
    if not selected.target_kind and target:
        return TARGET_NOT_TAKEN
    if selected.bound_required_on_apply and mode == APPLY and not well_formed_bound:
        return BOUND_NEEDED_ON_APPLY
    if selected.bound_read_on_dry_run and bound and not well_formed_bound:
        return BOUND_READ_IN_BOTH_MODES
    # The widened disposition sweep owes a re-grade per relabel, so its size is
    # stated in every mode. The widened phantom removal owes none, and its
    # removal set is already sized by the apply's own bound.
    if INCLUDE_SCORED in chosen and not well_formed_bound:
        return INCLUDE_SCORED_NEEDS_BOUND
    return ""


#: The two cell-list subjects, one grammar: the re-grade's evaluator cells and
#: the refused-attempt removal's predict cells, each refused in its own step's
#: words (malformed line, empty list).
_CELL_LISTS: Mapping[str, tuple[str, str]] = {
    "cells": (MALFORMED_CELL, NO_CELLS),
    "attempts": (MALFORMED_ATTEMPT_CELL, NO_ATTEMPT_CELLS),
}


def _case_refusals(selected: RepairPass, target: str, chosen: list[str]) -> tuple[str, ...]:
    """The refusals of a case list: the re-cut's, which may be empty, or a required one.

    Every malformed or repeated case is named before the one refusal of the
    whole list; then the ceiling, then an empty list where the pass needs one,
    then the scope option a named list replaces.
    """
    seen: set[str] = set()
    bad: list[str] = []
    for case in _tokens(target, _CELL_SEPARATORS):
        if RECUT_CASE.fullmatch(case) is None:
            bad.append(_render(MALFORMED_CASE, line=case))
        elif case in seen:
            bad.append(_render(REPEATED_CASE, line=case))
        else:
            seen.add(case)
    if bad:
        return (*bad, CASE_LIST_REFUSED)
    if len(seen) > MAX_RECUT_CASES:
        return (_render(TOO_MANY_CASES, repair=selected.name),)
    if not seen and selected.target_kind == "named-cases":
        return (_render(NO_CASES, repair=selected.name),)
    if seen and ALL_LIVE in chosen:
        return (_render(NAMED_CASES_TAKE_NO_ALL_LIVE, repair=selected.name),)
    return ()


def _subject_refusals(selected: RepairPass, target: str, chosen: list[str]) -> tuple[str, ...]:
    """The refusals of a target that does not name the pass's subject.

    Each grammar but the re-cut's optional case list rejects an empty target,
    so a missing target is refused in the words of the pass that wanted it.
    """
    if selected.target_kind in ("cases", "named-cases"):
        return _case_refusals(selected, target, chosen)
    if selected.target_kind == "parse" and _PARSE_LABEL.fullmatch(target) is None:
        return (PARSE_LABEL_NEEDED,)
    if selected.target_kind == "term" and _TERM.fullmatch(target) is None:
        return (_render(TERM_NEEDED, repair=selected.name),)
    if selected.target_kind in _CELL_LISTS:
        malformed_template, empty = _CELL_LISTS[selected.target_kind]
        cells = _tokens(target, _CELL_SEPARATORS)
        malformed = tuple(
            _render(malformed_template, line=cell)
            for cell in cells
            if REGRADE_CELL.fullmatch(cell) is None
        )
        if malformed:
            return (*malformed, CELL_LIST_REFUSED)
        if not cells:
            return (empty,)
    return ()


def validate(
    repair: str, *, mode: str, bound: str = "", target: str = "", options: str = ""
) -> Verdict:
    """Refuse anything the selected pass cannot legally run, in the shell's order.

    The first refusal ends the check, except that a malformed option, cell or
    case list names every bad token before the one refusal of the whole list.
    """
    if repair == NO_PASS:
        return Verdict(accepted=False, errors=(NO_PASS_NAMED,))
    selected = PASSES.get(repair)
    if selected is None:
        return Verdict(accepted=False, errors=(_render(UNKNOWN_PASS, repair=repair),))
    accepted_options = " ".join(selected.options)
    chosen = _tokens(options, _OPTION_SEPARATORS)
    unknown = tuple(
        _render(UNKNOWN_OPTION, repair=repair, option=token, accepted=accepted_options)
        for token in chosen
        if token not in selected.options
    )
    if unknown:
        return Verdict(accepted=False, errors=(*unknown, OPTION_LIST_REFUSED))
    refusal = _field_refusal(selected, mode=mode, bound=bound, target=target, chosen=chosen)
    if refusal:
        return Verdict(accepted=False, errors=(_render(refusal, repair=repair),))
    notices: list[str] = []
    if INCLUDE_FAILED_ATTEMPTS in chosen:
        notices.append(
            "include-failed-attempts: the removal will include phantoms whose only "
            "committed output is attempt.json cell-failure records."
        )
    subject = _subject_refusals(selected, target, chosen)
    if subject:
        return Verdict(accepted=False, errors=subject, notices=tuple(notices))
    notices.append(
        f"repair={repair} mode={mode} accepted; the step of record re-checks every refusal above."
    )
    return Verdict(accepted=True, notices=tuple(notices))


def persist_record(repair: str) -> tuple[str, ...]:
    """The four lines a pass's persist step reads.

    Stage (``pointer`` or ``pointer+data``), commit message, push label, and
    the line printed when nothing moved.
    """
    record = PERSIST[repair]
    stage = "pointer+data" if record.stages_data else "pointer"
    return (stage, record.message, record.label, record.unchanged)


def main(environ: Mapping[str, str] | None = None, argv: Sequence[str] | None = None) -> int:
    """Validate the dispatch named by the five ``REPAIR*`` variables.

    The inputs are maintainer-typed free text, so they arrive through the
    environment, never through a command line the workflow interpolates. Exit
    0 to proceed, 1 to refuse. With the one argument ``persist``, print the
    selected pass's :func:`persist_record` instead, one field per line.
    """
    env = os.environ if environ is None else environ
    args = list(sys.argv[1:] if argv is None else argv)
    repair = env.get("REPAIR", "")
    if args == ["persist"]:
        if repair not in PERSIST:
            # stderr: the workflow redirects stdout into the record file.
            print(
                f"::error::repair={repair} has no persist record in the pass table.",
                file=sys.stderr,
            )
            return 1
        for line in persist_record(repair):
            print(line)
        return 0
    if args:
        print(f"::error::unknown arguments {args!r}; the only one is 'persist'.")
        return 2
    verdict = validate(
        repair,
        mode=env.get("REPAIR_MODE", ""),
        bound=env.get("REPAIR_BOUND", ""),
        target=env.get("REPAIR_TARGET", ""),
        options=env.get("REPAIR_OPTIONS", ""),
    )
    for notice in verdict.notices:
        print(notice)
    for error in verdict.errors:
        print(f"::error::{error}")
    return 0 if verdict.accepted else 1


if __name__ == "__main__":
    sys.exit(main())
