"""Tests for the court-facing docket pack (``fedcourts docket`` / :mod:`analytics`).

Uses the same deterministic synthetic corpus as the statpack tests
(``fixture_corpus``): seven cases across ca9 / ca1 / scotus, five resolved and
two open, with two live-slice SCOTUS petitions — ``scotus/304`` a paid denial
(OT22, one relist) and ``scotus/305`` a pending paid poller row (OT24, CVSG on
file), each counted once in every figure — plus discovery cursors (OT22 paid
complete at 850, OT22 IFP partial at 460, OT24 paid partial at 12), so the
pooled per-Term census and the fee-class cut both have real material. The
``scotus/306`` stay application is a live-slice row too, so it counts in the
coverage block while joining no cert section — the cut every cert assertion
here is scoped to.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal

import pytest
from typer.testing import CliRunner

from fedcourtsai import analytics, corpus
from fedcourtsai.analytics import _DOCKET_SECTIONS, _STATPACK_SECTIONS
from fedcourtsai.cli import app
from fedcourtsai.pipeline.interim_signals import ApplicationKind
from fedcourtsai.schemas import (
    Disposition,
    DocketPack,
    GroupBy,
    QpTopicAgreement,
    QpTopicApplicationLabels,
    QpTopicApplicationPublishedEntry,
    QpTopicBatchEntry,
    QpTopicLabel,
    QpTopicLabelAgreement,
    QpTopicLabels,
    QpTopicPetitionDocketLabels,
    QpTopicPetitionDocketPublishedEntry,
    QpTopicPublishedEntry,
    QpTopicShadow,
    StatPackSection,
)
from fedcourtsai.serialize import write_json
from tests.conftest import FixtureCorpus

runner = CliRunner()


def _pack(db_path: Path, qp_topics_path: Path | None = None) -> DocketPack:
    return analytics.build_docket_pack(corpus_db_path=db_path, qp_topics_path=qp_topics_path)


def _section(pack: DocketPack, title: str) -> StatPackSection:
    return next(s for s in pack.sections if s.title == title)


def test_docket_sections_are_court_facing_only() -> None:
    # The artifact's contract: docket composition, never a statement about which
    # petitions this project predicts. The salience band is the one statpack cut
    # that is such a statement, so it must not appear here — and the fee-class
    # cut, which the statpack does not publish, must.
    titles = [spec.title for spec in _DOCKET_SECTIONS]
    assert not any("salience" in title.lower() for title in titles)
    assert "Cert petitions by fee class (paid vs IFP)" in titles
    # The capital cut is published pooled here, like relist and CVSG: this
    # artifact describes the whole cert docket, so narrowing it to the scored
    # segment would smuggle in the selection claim the pack excludes.
    assert "Cert petitions by capital-case marking" in titles
    assert "Cert petitions by capital-case marking (paid scored segment)" not in titles
    # `_SectionSpec` is frozen, so a cut published by both artifacts compares equal
    # only while every scope flag agrees — the drift this catches.
    assert set(_DOCKET_SECTIONS) & set(_STATPACK_SECTIONS)
    # EVERY section carries the `weighted` flag, not merely the cert-stage ones,
    # so the published flag reads one way across the artifact. Every row counts
    # once, so the flag selects neither the rendering nor the arithmetic.
    unweighted = [spec.title for spec in _DOCKET_SECTIONS if not spec.weighted]
    assert not unweighted, f"court-facing sections must carry the weighted flag: {unweighted}"


def test_build_docket_pack_headline_and_sections(fixture_corpus: FixtureCorpus) -> None:
    pack = _pack(fixture_corpus.db_path)
    assert (pack.corpus_rows, pack.resolved, pack.open) == (7, 5, 2)
    assert [s.title for s in pack.sections] == [spec.title for spec in _DOCKET_SECTIONS]
    # Coverage denominators span the whole live slice (the application row
    # included), even though the cert sections aggregate only the petitions.
    assert pack.coverage.live_slice_rows == 3
    assert pack.coverage.live_slice_resolved == 2
    assert pack.coverage.census_filings == 1322  # 850 + 460 + 12


def test_fee_class_section_splits_the_numbering_streams(tmp_path: Path) -> None:
    # Paid petitions number from 1 and IFP from 5001, so the class is exact from
    # the docket number. The IFP denial stores a weight of 4 and counts once,
    # as every row does in every cert cut.
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/1",
                    court="scotus",
                    docket_number="24-100",
                    disposition=Disposition.granted,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=1,
                    distribution_count=1,
                ),
                corpus.CorpusRow(
                    case_id="scotus/2",
                    court="scotus",
                    docket_number="24-5100",
                    disposition=Disposition.denied,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=4,
                    distribution_count=1,
                ),
            ],
        )
    fees = _section(_pack(db), "Cert petitions by fee class (paid vs IFP)")
    assert (fees.group_by, fees.weighted, fees.cert_stage) == (GroupBy.fee_class, True, True)
    assert [(b.key, b.cases, b.resolved) for b in fees.buckets] == [("ifp", 1, 1), ("paid", 1, 1)]
    paid = next(b for b in fees.buckets if b.key == "paid")
    assert [(d.disposition, d.share) for d in paid.dispositions] == [("granted", 1.0)]


def test_capital_case_section_pools_both_fee_streams(tmp_path: Path) -> None:
    # The court-facing cut is the whole cert docket, IFP included — capital
    # petitions arrive on both numbering streams, and a capital share taken over
    # the paid stream alone would not describe the docket this artifact is about.
    # The unmarked denial stores a weight of 4 and counts once.
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/1",
                    court="scotus",
                    docket_number="24-100",
                    disposition=Disposition.granted,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=1,
                    capital_case=True,
                ),
                corpus.CorpusRow(
                    case_id="scotus/2",
                    court="scotus",
                    docket_number="24-5100",
                    disposition=Disposition.denied,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=1,
                    capital_case=True,
                ),
                corpus.CorpusRow(
                    case_id="scotus/3",
                    court="scotus",
                    docket_number="24-101",
                    disposition=Disposition.denied,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=4,
                ),
            ],
        )
    capital = _section(_pack(db), "Cert petitions by capital-case marking")
    assert (capital.group_by, capital.weighted, capital.cert_stage) == (
        GroupBy.capital_case,
        True,
        True,
    )
    assert [(b.key, b.cases, b.resolved) for b in capital.buckets] == [
        ("capital", 2, 2),
        ("unmarked", 1, 1),
    ]
    # What the `unmarked` bucket can and cannot assert renders with the numbers.
    # Pinned against the note's own text, not against words like "coverage" or
    # "upper bound": both already appear in the pack preamble and the relist
    # note above this section, so a substring assertion on them passes with the
    # caveat deleted.
    md = analytics.render_docket_markdown(_pack(db))
    assert "## Cert petitions by capital-case marking" in md
    assert analytics._CAPITAL_MARKING_NOTE in md


def test_fee_class_reads_past_an_annotation_and_keeps_the_rest_visible(tmp_path: Path) -> None:
    # The fee class is read off the docket serial, so the cut's parse strips a
    # display annotation first: an annotated petition lands in the stream its
    # serial names rather than in the coverage gap. A spelling the strip does
    # not reach is still a modern cert petition whose fee class cannot be read,
    # and it joins `(none)` rather than being dropped or guessed into a stream,
    # so the gap that remains stays on the page.
    db = tmp_path / "corpus.db"

    def _petition(case_id: str, docket_number: str) -> corpus.CorpusRow:
        return corpus.CorpusRow(
            case_id=case_id,
            court="scotus",
            docket_number=docket_number,
            disposition=Disposition.denied,
            last_live_polled=date(2026, 7, 1),
            sample_weight=1,
            distribution_count=1,
        )

    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _petition("scotus/1", "25-7255 *** CAPITAL CASE ***"),  # IFP serial
                _petition("scotus/2", "25-100 *** CAPITAL CASE ***"),  # paid serial
                # An en-dash spelling (escaped, so the dash is unmistakable in
                # source): the Term-year cut folds it to a hyphen, the strict
                # serial parse behind the fee class does not.
                _petition("scotus/3", "25\u20137256"),
            ],
        )
    fees = _section(_pack(db), "Cert petitions by fee class (paid vs IFP)")
    assert sorted((b.key, b.cases) for b in fees.buckets) == [
        ("(none)", 1),
        ("ifp", 1),
        ("paid", 1),
    ]


def test_per_term_census_pools_the_fee_streams(fixture_corpus: FixtureCorpus) -> None:
    pack = _pack(fixture_corpus.db_path)
    assert [t.term for t in pack.terms] == [2024, 2022]

    ot22 = next(t for t in pack.terms if t.term == 2022)
    # Both OT22 streams were probed, so filings sum them; the IFP walk is still
    # partial, so the Term as a whole is not complete.
    assert ot22.filings == 1310
    assert ot22.complete is False
    assert (ot22.ingested, ot22.resolved, ot22.weighted_resolved) == (1, 1, 1)
    assert ot22.est_grant_rate == 0.0  # one resolved denial, counted once
    # The pooled cross-Term series carries the same value under the shared name.
    assert ot22.est_grant_family_rate == 0.0
    assert ot22.grants == 0 and ot22.median_days_to_grant is None

    ot24 = next(t for t in pack.terms if t.term == 2024)
    # Only the paid stream has been probed, so filings count it alone.
    assert ot24.filings == 12
    assert (ot24.ingested, ot24.resolved) == (1, 0)
    assert ot24.est_grant_rate is None  # nothing resolved yet
    assert ot24.est_grant_family_rate is None  # no rate at all, not 0%


def test_a_term_is_complete_only_when_every_probed_stream_is(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.set_live_cursor(conn, 24, "paid", 100)
        corpus.set_live_frontier(conn, 24, "paid", 100)
        corpus.set_live_cursor(conn, 24, "ifp", 5400)
        corpus.set_live_cursor(conn, 23, "paid", 90)
        corpus.set_live_frontier(conn, 23, "paid", 90)
    pack = _pack(db)
    by_term = {t.term: t for t in pack.terms}
    # OT24: paid walked to its frontier, IFP not — partial overall.
    assert by_term[2024].complete is False
    assert by_term[2024].filings == 100 + 400
    # OT23: the one probed stream reached its frontier.
    assert by_term[2023].complete is True
    # A cursor-only Term still appears, with zero ingested rows, so the gap shows.
    assert by_term[2023].ingested == 0


def test_gvr_counts_as_a_grant_in_the_term_grant_rate(tmp_path: Path) -> None:
    # A GVR grants the petition, so it joins the grant family in the census rate.
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/1",
                    court="scotus",
                    docket_number="24-10",
                    disposition=Disposition.gvr,
                    date_filed=date(2024, 10, 1),
                    date_cert_granted=date(2025, 1, 6),
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=1,
                    distribution_count=1,
                )
            ],
        )
    term = next(t for t in _pack(db).terms if t.term == 2024)
    assert term.est_grant_rate == 1.0
    assert term.est_grant_family_rate == 1.0  # the pooled series counts a gvr too
    assert term.grants == 1
    assert term.median_days_to_grant == 97.0
    # Pace to grant states the subset it was computed over, not the grant count.
    assert term.dated_grants == 1


def test_build_docket_pack_absent_corpus_is_empty_with_scaffolding(tmp_path: Path) -> None:
    pack = _pack(tmp_path / "absent.db")
    assert (pack.corpus_rows, pack.resolved, pack.open) == (0, 0, 0)
    assert pack.coverage.census_filings is None
    assert [s.title for s in pack.sections] == [spec.title for spec in _DOCKET_SECTIONS]
    assert all(s.buckets == [] for s in pack.sections)
    assert [(s.live_slice, s.weighted) for s in pack.sections] == [
        (spec.live_slice, spec.weighted) for spec in _DOCKET_SECTIONS
    ]


def test_build_docket_pack_is_deterministic(fixture_corpus: FixtureCorpus) -> None:
    db = fixture_corpus.db_path
    assert _pack(db).model_dump_json() == _pack(db).model_dump_json()
    assert analytics.render_docket_markdown(_pack(db)) == analytics.render_docket_markdown(
        _pack(db)
    )


def test_committed_docket_pack_still_parses() -> None:
    # The committed artifact must always validate under the current model.
    # Shape-agnostic on purpose: it regenerates on its own cadence, so this pins
    # parseability rather than which vintage is committed.
    committed = Path(__file__).resolve().parents[1] / "metrics" / "docket.json"
    pack = DocketPack.model_validate_json(committed.read_text())
    assert pack.corpus_rows > 0


def test_render_docket_markdown_carries_scope_and_sample_size(
    fixture_corpus: FixtureCorpus,
) -> None:
    md = analytics.render_docket_markdown(_pack(fixture_corpus.db_path))
    assert md.startswith("# Docket pack")
    assert "**Corpus.** 7 case(s): 5 resolved, 2 open." in md
    assert "**Live/historical slice.** 3 case(s), 2 resolved" in md
    assert "1322 docketed filing(s)" in md
    # Every section states its own scope, and every base rate its denominator.
    assert "## Cert petitions by fee class (paid vs IFP)" in md
    assert (
        "_Scope: scotus, modern discretionary-cert dockets, live/historical slice; "
        "counts are stored rows, each counted once._" in md
    )
    # No count is described as reweighted or as an estimate of a population.
    assert "reweight" not in md
    assert "est. n" not in md
    assert "| paid | 2 | 1 | 1 | denied 100.0% (n=1) |" in md
    # The relist cut's scope note travels here too: this pack shares the
    # section spec with the statpack, so the parse label renders on both.
    assert "upper bound on true relists" in md
    # The per-Term census pools the streams and states the sample size inline.
    assert "## SCOTUS cert petitions by Term" in md
    assert "| 2022 | 1310 | 1 | 0.0% (n=1) | 0 | — | partial |" in md
    assert "| 2024 | 12 | 1 | — | 0 | — | partial |" in md
    # The overview cuts render their denominators as `n=`, like the rest: one
    # denominator rendering across the whole artifact.
    overview = md.split("## Cases by court")[1].split("##")[0]
    assert "(n=" in overview


def test_render_docket_markdown_makes_no_prediction_claim(fixture_corpus: FixtureCorpus) -> None:
    # The artifact is readable by someone with no interest in the models, so the
    # prediction-facing vocabulary is absent from the document — the salience
    # program and the scoring machinery are never named at all.
    md = analytics.render_docket_markdown(_pack(fixture_corpus.db_path)).lower()
    for term in ("salience", "leaderboard", "brier", "evaluator", "accuracy score"):
        assert term not in md
    # The replay reading instruction is the deliberate exception: it is a leakage
    # control on the document's own per-Term rates, not a claim about how the
    # models perform, and the artifact ships into every cell's checkout.
    assert "backtest" in md
    # The lead paragraph disclaims the prediction vocabulary, so the stricter
    # check is on the figures themselves: nothing from the first table onward
    # reports how the models did.
    body = md.split("\n## ", 1)[1]
    for term in ("predictor", "accuracy", "calibration", "prediction"):
        assert term not in body


def test_render_docket_markdown_carries_the_replay_self_selection_rule(
    fixture_corpus: FixtureCorpus,
) -> None:
    # The rendered document lands in every cell's checkout beside statpack.md, so
    # its unbounded per-Term grant rates need the same self-selection rule: a
    # time-masked cell anchors only on Terms strictly before its clock. Without
    # it the artifact would be a per-Term outcome surface that silently opts out
    # of the discipline its sibling states.
    md = analytics.render_docket_markdown(_pack(fixture_corpus.db_path))
    assert "anchor only on Term rows strictly preceding `record/context.json`'s" in md
    assert "keyed on the **docket-number** Term, so your own Term's row already" in md
    # It sits under the Term table, not at the foot of the document.
    assert md.index("anchor only on Term rows") < md.index("## Not yet included")


def test_render_docket_markdown_names_the_gaps(fixture_corpus: FixtureCorpus) -> None:
    # The statistics a reader expects and this corpus cannot compute are named,
    # so a citation is never read as a claim that the figure is zero.
    md = analytics.render_docket_markdown(_pack(fixture_corpus.db_path))
    assert "## Not yet included" in md
    assert "claim taxonomy" in md
    assert "Summary reversals" in md
    # The grant-family comparability caveat still rides with the gaps — the same
    # constant the statpack renders under its Term table.
    assert "**The `granted` / `gvr` split is not comparable across Terms.**" in md


def test_render_docket_markdown_empty() -> None:
    md = analytics.render_docket_markdown(DocketPack())
    assert md.startswith("# Docket pack")
    assert "Empty — no corpus present" in md


def test_cli_docket_writes_both_files(fixture_corpus: FixtureCorpus, tmp_path: Path) -> None:
    json_out = tmp_path / "docket.json"
    md_out = tmp_path / "docket.md"
    result = runner.invoke(app, ["docket", "--out", str(json_out), "--markdown-out", str(md_out)])
    assert result.exit_code == 0, result.output
    pack = DocketPack.model_validate_json(json_out.read_text())
    assert pack.corpus_rows == 7
    assert md_out.read_text().startswith("# Docket pack")


def test_cli_docket_absent_corpus_writes_empty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "absent"))
    monkeypatch.setenv("FEDCOURTS_METRICS_ROOT", str(tmp_path / "metrics"))
    result = runner.invoke(app, ["docket"])
    assert result.exit_code == 0, result.output
    pack = DocketPack.model_validate_json((tmp_path / "metrics/docket.json").read_text())
    assert pack.corpus_rows == 0
    assert "Empty — no corpus present" in (tmp_path / "metrics/docket.md").read_text()


def test_the_reader_cut_names_state_courts_and_counts_each_row_once(tmp_path: Path) -> None:
    """The docket pack's by-originating-court cut is a *separate* spec from the
    statpack's, not the same one with a flag: it keys on the raw lower-court name
    so state courts appear by name, and it carries the weighted flag. A row stored
    with a `sample_weight` above 1 counts once under it, so the cut's counts are
    the raw rows, the same as the statpack's sibling cut over them.
    """
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                # A denial stored with a weight of 10: one row, one case.
                corpus.CorpusRow(
                    case_id="scotus/1",
                    court="scotus",
                    docket_number="25-10",
                    disposition=Disposition.denied,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=10,
                    distribution_count=1,
                    originating_court_name="Supreme Court of Nevada",
                ),
                corpus.CorpusRow(
                    case_id="scotus/2",
                    court="scotus",
                    docket_number="25-11",
                    disposition=Disposition.granted,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=1,
                    distribution_count=1,
                    originating_court_name="Supreme Court of Nevada",
                ),
            ],
        )
    docket = _pack(db)
    reader = _section(docket, "Petitions by originating court (incl. state courts)")
    # Named, not collapsed into `(none)` — the key_fn is doing its work.
    (nevada,) = [b for b in reader.buckets if b.key == "Supreme Court of Nevada"]
    # The stored weight multiplies nothing: two rows, two cases, an even split.
    assert reader.weighted is True
    assert (nevada.cases, nevada.resolved) == (2, 2)
    shares = {str(d.disposition): d.share for d in nevada.dispositions}
    assert shares == {Disposition.denied.value: 0.5, Disposition.granted.value: 0.5}
    # The statpack's sibling cut, without the flag, counts the same rows.
    statpack = analytics.build_statpack(corpus_db_path=db)
    raw = next(
        s
        for s in statpack.sections
        if s.title == "Petitions by originating court (incl. state courts)"
    )
    (raw_nevada,) = [b for b in raw.buckets if b.key == "Supreme Court of Nevada"]
    assert raw.weighted is False
    assert raw_nevada.cases == nevada.cases == 2


def _qp_corpus(db: Path) -> None:
    """Three modern live-slice cert petitions, so a labeled subset is a real subset."""
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=f"scotus/{serial}",
                    court="scotus",
                    docket_number=f"24-{serial}",
                    disposition=disposition,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=weight,
                    distribution_count=1,
                )
                for serial, disposition, weight in (
                    (101, Disposition.granted, 1),
                    (102, Disposition.denied, 4),
                    (103, Disposition.denied, 4),
                )
            ],
        )


def _qp_labels(
    path: Path,
    primaries: dict[str, QpTopicLabel],
    *,
    gate_passed: bool = True,
    reference_cases: frozenset[str] = frozenset(),
    batches: int = 1,
    frame_rows: int | None = None,
    frame_batch: int | None = None,
) -> Path:
    """Write a labels artifact for ``case_id -> primary``, through the real model.

    ``reference_cases`` marks rows published from the hand set rather than by the
    labeler — the split the scope note's over-representation ratio is computed
    from — and ``batches`` how many runs the file accrued over. ``frame_rows`` is
    the QP-bearing frame the extract counted when that batch was cut, landing on
    batch ``frame_batch`` (the newest by default) — the figure that turns the
    labeled share of the frame from a bound into a measurement.
    """
    artifact = QpTopicLabels(
        labeler="stub-labeler",
        cases=len(primaries),
        agreement=QpTopicAgreement(
            overall_agree=170,
            overall_n=189,
            overall_rate=170 / 189,
            uncovered=2,
            floor=0.25,
            per_label=[
                QpTopicLabelAgreement(label="criminal-law", agree=35, n=39, rate=35 / 39),
                QpTopicLabelAgreement(label="tax", agree=2, n=2),
            ],
            gate_passed=gate_passed,
        ),
        shadow=QpTopicShadow(texts=len(primaries), fired=0, disagreements=0),
        batches=[
            QpTopicBatchEntry(
                batch=number,
                labeler="stub-labeler",
                published=len(primaries) if number == batches else 0,
                labeler_rows=len(primaries) - len(reference_cases) if number == batches else 0,
                measured=len(primaries),
                agree=170,
                n=189,
                floor=0.25,
                frame_rows=(
                    frame_rows
                    if number == (batches if frame_batch is None else frame_batch)
                    else None
                ),
            )
            for number in range(1, batches + 1)
        ],
        entries=[
            QpTopicPublishedEntry(
                case_id=case_id,
                docket_number=case_id.removeprefix("scotus/"),
                label=label,
                source="reference" if case_id in reference_cases else "labeler",
                batch=batches,
            )
            for case_id, label in sorted(primaries.items())
        ],
    )
    write_json(path, artifact)
    return path


def test_docket_pack_omits_the_topic_cut_without_a_labels_artifact(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # No labeler has run, so the pack is exactly what it was: no cut, and the gap
    # bullet that says the distribution is not computed is still true.
    for path in (None, tmp_path / "absent.json"):
        pack = _pack(fixture_corpus.db_path, path)
        assert pack.qp_topics is None
        assert [s.title for s in pack.sections] == [spec.title for spec in _DOCKET_SECTIONS]
        assert "claim taxonomy" in analytics.render_docket_markdown(pack)


def test_qp_topic_cut_buckets_primaries_over_the_labeled_rows_only(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law", "scotus/103": "unclassifiable"},
    )
    pack = _pack(db, labels)
    assert pack.qp_topics is not None
    section = pack.qp_topics.section
    # Same scope as the neighbouring cert cuts, and flagged weighted like every
    # other section in this artifact.
    assert (section.court, section.cert_stage, section.live_slice, section.weighted) == (
        "scotus",
        True,
        True,
        True,
    )
    assert section.group_by == GroupBy.qp_topic
    # `scotus/102` carries no label, so it is out of the cut's population entirely
    # rather than joining a `(none)` bucket: no one asked what it is about.
    # `unclassifiable` is a bucket like any other — dropping it would inflate every
    # other share.
    assert [(b.key, b.cases) for b in section.buckets] == [
        ("criminal-law", 1),
        ("unclassifiable", 1),  # stored with a weight of 4, counted once
    ]
    # The provenance a quoted share needs travels with it: who labeled, how well
    # they agreed with the reference rater, the rate a constant labeler would
    # score (without which an agreement rate is unreadable), what went uncovered,
    # the join health, and the labels the reference set cannot measure.
    assert (pack.qp_topics.labeler, pack.qp_topics.agree, pack.qp_topics.n) == (
        "stub-labeler",
        170,
        189,
    )
    assert (pack.qp_topics.floor, pack.qp_topics.uncovered) == (0.25, 2)
    assert (pack.qp_topics.labeled_cases, pack.qp_topics.matched_cases) == (2, 2)
    # The cut rides beside `sections`, never inside it: a share lifted from the
    # sections array would leave its labeler and its caveat behind.
    assert [s.title for s in pack.sections] == [spec.title for spec in _DOCKET_SECTIONS]
    # `tax` carries no rate in the artifact — under the reference support floor —
    # so the cut names it as uncertified by the headline figure.
    assert pack.qp_topics.unmeasured_labels == ["tax"]


def test_qp_topic_cut_is_absent_when_no_labeled_case_joins_a_row(tmp_path: Path) -> None:
    # Labels produced against a different corpus vintage join nothing. Publishing
    # an empty table *and* dropping the gap bullet would leave the document
    # silent in the one state a reader most needs it named in, so there is no cut.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(tmp_path / "qp-topics.json", {"scotus/999": "criminal-law"})
    pack = _pack(db, labels)
    assert pack.qp_topics is None
    assert "claim taxonomy" in analytics.render_docket_markdown(pack)


def test_qp_topic_cut_refuses_a_labels_artifact_that_failed_the_gate(tmp_path: Path) -> None:
    # `fedcourts qp-topics` declines to write a failing run, but the artifact
    # records the flag either way and a hand-copied file is what the flag is for:
    # a below-gate labeler publishes nothing.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json", {"scotus/101": "criminal-law"}, gate_passed=False
    )
    pack = _pack(db, labels)
    assert pack.qp_topics is None
    assert "claim taxonomy" in analytics.render_docket_markdown(pack)


def test_qp_topic_cut_renders_with_its_mandatory_scope_string(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law", "scotus/103": "unclassifiable"},
        reference_cases=frozenset({"scotus/101"}),
        batches=2,
    )
    md = analytics.render_docket_markdown(_pack(db, labels))
    assert "## Cert petitions by question-presented topic (`qp-topic-v0`)" in md
    # The caveat travels inline with real numbers, because a section-level caveat
    # does not survive a quoted figure (`docs/qp-topic.md`). Two of the three
    # walked cert rows carry a label.
    # The mandated string leads and stays contiguous, so it is quotable whole; the
    # counts are ingested rows, which this document distinguishes from walked ones.
    assert (
        "_Scope: scotus, modern discretionary-cert dockets, live/historical slice; "
        "counts are stored rows, each counted once. QP-bearing rows only — 2 of 3 in-scope "
        "ingested rows labeled; grant-enriched; primaries only; not docket-representative." in md
    )
    assert "no weighting recovers the docket" in md
    assert "reweight" not in md
    assert "est. n" not in md
    assert "not comparable to the sections above" in md
    # The gap between the two counts is two gaps at once, and the labels artifact
    # records neither size: a reader who takes it all for a fetch gap reads the
    # labeled rows as whatever the extractor reached, and one who takes it all for
    # a batching gap reads `2 of 3` as the labeled share of the QP-bearing frame.
    # It is neither, so the string says the share is unstated rather than letting
    # its own ratio stand in for one.
    assert (
        "The 1 unlabeled row(s) span two gaps at once — rows carrying no stored "
        "questions-presented text, which no labeling batch can reach, and QP-bearing rows "
        "whose batch has not come up — and the labels artifact records neither size, so "
        "what share of the QP-bearing frame is labeled is not a number this cut can state." in md
    )
    # The labeling frame outruns one dispatch, so the labeled rows are two
    # populations drawn on different terms — reference members with certainty,
    # the remainder as its batch comes up — which the caveat has to name with the
    # ratio between them, or the reference block's grant-enriched mix is read as
    # the frame's. Here: 2 labeled of 3, one of them a reference row (scotus/101
    # is in `_qp_reference`), so 1 drawn against a 2-row remainder — an upper
    # bound at 2.0x, since an unknown share of that remainder carries no QP text
    # and was never in the draw's pool at all.
    assert (
        "Labeling accrues in batches, so the labeled rows are two populations on different "
        "terms: 1 hand reference-set members, carried in every batch and so included with "
        "certainty, and 1 drawn over this blob by a Term x fee-class-stratified, seeded-hash "
        "order from the QP-bearing part of the 2 in-scope row(s) outside that block (the 1 still "
        "unlabeled, plus these). Both count once here, so the reference block — "
        "grant-enriched by design and carrying no sampling weights — is over-represented by "
        "at most about 2.0x — an upper bound over the whole of that block-outside count, "
        "because how many of those rows carry a questions-presented text is unrecorded. A "
        "bound taken that way does not converge: when the last QP-bearing row is labeled the "
        "distortion has closed while this figure, whose denominator keeps counting rows no "
        "batch could reach, still will not read 1.0x, and this mix is not the frame's until "
        "every QP-bearing row is labeled" in md
    )
    # The bound is never published as a measurement: the pool it would be measured
    # over is the one number this artifact cannot supply.
    assert "over-represented by about" not in md
    assert (
        "A naive share partly counts coordinated filing campaigns rather than subjects; "
        "no de-duplicated companion is published._" in md
    )
    # Its denominators render `n=`, as every section's do.
    assert "| unclassifiable | 1 | 1 | 0 | denied 100.0% (n=1) |" in md
    # Agreement, never accuracy, and never without the constant-labeler floor: on a
    # sixteen-label vocabulary most of any rate is the floor, and only the distance
    # from it is skill.
    assert (
        "matched the `qp-topic-v0` reference rater on 170 of 189 reference case(s) (89.9%), "
        "against the 25.0% a constant labeler scores on the same entries" in md
    )
    assert "**agreement, not accuracy**" in md
    # The artifact accrues, so the rate and the labeler are the latest batch's
    # while the table's rows came from every batch. Crediting one labeler with
    # the whole distribution is the misreading this line exists to stop.
    assert (
        "_Accrued over 2 labeling batches, whose labelers may differ. The most recent was "
        "labeled by stub-labeler, whose primaries matched" in md
    )
    assert "certifies the batch that produced it, not every row in the table above" in md
    assert "2 reference entr(ies) went uncovered" in md
    assert "2 of 2 labeled case(s) joined a row" in md
    # The labels the reference set cannot measure are named beside the table that
    # publishes their shares.
    assert "Per-label agreement is **unmeasured in v0** for `tax`" in md
    # The gap bullet said no labeler had run; one has, so it goes. The other gaps
    # are untouched.
    assert "claim taxonomy" not in md
    assert "Summary reversals" in md
    assert "**The `granted` / `gvr` split is not comparable across Terms.**" in md


def test_qp_topic_cut_publishes_the_raw_rows_behind_every_bucket(tmp_path: Path) -> None:
    # Every count in the table is the rows on hand — the single denial stored
    # with a weight of 4 renders as one case. A bucket whose disposition split
    # rests on one petition must not read as a rate, so the rows are published
    # beside the table, reference-sourced ones bracketed, and the thin buckets
    # are named. `scotus/101` is the reference-sourced row, so its bracket is 1.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law", "scotus/103": "unclassifiable"},
        reference_cases=frozenset({"scotus/101"}),
    )
    pack = _pack(db, labels)
    assert pack.qp_topics is not None
    assert [(e.label, e.rows, e.reference_rows) for e in pack.qp_topics.support] == [
        ("criminal-law", 1, 1),
        ("unclassifiable", 1, 0),
    ]
    md = analytics.render_docket_markdown(pack)
    assert (
        "_Rows on hand behind each bucket, reference-sourced in brackets: "
        "`criminal-law` 1 [1], `unclassifiable` 1 [0]. A bucket's `n=` above counts only "
        "its resolved rows;" in md
    )
    # The denominator the table prints for that one row equals its support count.
    assert "| unclassifiable | 1 | 1 | 0 | denied 100.0% (n=1) |" in md
    assert (
        "_Read the disposition split of `criminal-law`, `unclassifiable` as the rows "
        "themselves, not as a rate: under 10 rows on hand one petition moves it by tens of "
        "points" in md
    )


def test_qp_topic_support_names_only_the_buckets_under_the_floor(tmp_path: Path) -> None:
    # The thin-bucket warning is a floor, not a standing line: a bucket with rows
    # enough to carry a rate is not named, and a cut with no thin bucket renders
    # the support counts alone.
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=f"scotus/{200 + n}",
                    court="scotus",
                    docket_number=f"24-{200 + n}",
                    disposition=Disposition.denied,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=4,
                    distribution_count=1,
                )
                for n in range(12)
            ],
        )
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {f"scotus/{200 + n}": "criminal-law" for n in range(12)},
    )
    pack = _pack(db, labels)
    assert pack.qp_topics is not None
    assert [(e.label, e.rows) for e in pack.qp_topics.support] == [("criminal-law", 12)]
    md = analytics.render_docket_markdown(pack)
    assert "`criminal-law` 12 [0]" in md
    assert "Read the disposition split of" not in md


def test_qp_topic_over_representation_is_exact_when_nothing_in_scope_is_unlabeled(
    tmp_path: Path,
) -> None:
    # With drawn rows present but nothing in scope left unlabeled there is no
    # unknown to bound: both populations entered at the same rate, and publishing
    # a bound would caveat a figure the pass can state exactly.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {
            "scotus/101": "criminal-law",
            "scotus/102": "criminal-law",
            "scotus/103": "unclassifiable",
        },
        reference_cases=frozenset({"scotus/101"}),
    )
    md = analytics.render_docket_markdown(_pack(db, labels))
    assert (
        "is over-represented by no factor — every in-scope row is labeled, so both entered "
        "at the same rate" in md
    )
    assert "is over-represented by at most about" not in md


def test_qp_topic_over_representation_is_unbounded_with_no_drawn_row(tmp_path: Path) -> None:
    # A cut made of reference rows alone is the strongest form of the caveat: the
    # drawn population's inclusion rate is zero, so the factor is unbounded rather
    # than large and must not round to a finite-looking number.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law"},
        reference_cases=frozenset({"scotus/101"}),
    )
    md = analytics.render_docket_markdown(_pack(db, labels))
    assert (
        "is over-represented by an unbounded factor — every labeled row here is a "
        "reference-set member" in md
    )
    assert "at most about" not in md


def test_qp_topic_over_representation_closes_when_the_frame_is_fully_labeled(
    tmp_path: Path,
) -> None:
    # The distortion the bound describes closes on its own as the frame clears:
    # with nothing in scope unlabeled there is no remainder to be
    # over-represented against, and a bound over an empty pool would be a
    # division the section must never publish.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {
            "scotus/101": "criminal-law",
            "scotus/102": "criminal-law",
            "scotus/103": "unclassifiable",
        },
        reference_cases=frozenset({"scotus/101", "scotus/102", "scotus/103"}),
    )
    md = analytics.render_docket_markdown(_pack(db, labels))
    assert "QP-bearing rows only — 3 of 3 in-scope ingested rows labeled" in md
    assert (
        "No in-scope row is unlabeled, so the labeled rows are every row this section's "
        "scope holds; the QP-bearing frame they were drawn from is a subset of it, of "
        "unrecorded size." in md
    )
    assert (
        "is over-represented by no factor — every in-scope row is labeled, so both entered "
        "at the same rate" in md
    )


def test_qp_topic_cut_measures_the_labeled_share_when_the_batch_carries_its_frame(
    tmp_path: Path,
) -> None:
    """With the frame on the ledger the two caveated figures become measurements.

    The extract job counts the QP-bearing frame it cuts a batch from and passes
    that count to `qp-topics` as a value, which records it on the batch's ledger
    entry. The pack then states the labeled share of the frame and the reference
    block's over-representation instead of bounding them — both as the
    *artifact's* numbers at that batch's corpus vintage, since the section's own
    counts come from a later blob.
    """
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law", "scotus/103": "unclassifiable"},
        reference_cases=frozenset({"scotus/101"}),
        frame_rows=5,
    )
    md = analytics.render_docket_markdown(_pack(db, labels))
    # The gap clause still names both gaps — the frame count sizes the second of
    # them rather than replacing the distinction.
    assert (
        "The 1 unlabeled row(s) span two gaps at once — rows carrying no stored "
        "questions-presented text, which no labeling batch can reach, and QP-bearing rows "
        "whose batch has not come up — and batch 1's extract sized the second: it counted "
        "5 QP-bearing row(s) in the frame it cut from, of which the artifact held 2 labeled "
        "(40.0%)." in md
    )
    # The vintage alone would not do: the frame only grows while the labeled count
    # waits for the next batch, so the direction the figure errs in travels with
    # it. A measurement that quietly overstated coverage would be a worse figure
    # than the bound it replaced.
    assert (
        "Both counts are batch 1's, taken at its own corpus vintage rather than this "
        "pack's: the frame grows with every pull while the labeled count moves only when a "
        "batch lands, so read that share as a ceiling on the share of the frame as it now "
        "stands, not as a reading of this blob." in md
    )
    # 5 QP-bearing rows less the 1 reference member that rides in every batch is
    # the pool the draw ran on; 1 of those is labeled, so the factor is 4.0x —
    # measured over the draw's own denominator rather than over every in-scope
    # row outside the block, which is what the bound divides by. Both of the
    # factor's counts are the artifact's and say so, and the table's own drawn
    # count is marked as this blob's, so the two cannot be divided into each other.
    assert (
        "1 drawn over this blob by a Term x fee-class-stratified, seeded-hash order from "
        "the QP-bearing frame batch 1's extract counted. Both count once here, so the "
        "reference block — grant-enriched by design and carrying no sampling weights — is "
        "over-represented by at least about 4.0x — row for row, how much likelier a "
        "reference row was to be included than a drawn one when batch 1 landed: 1 carried "
        "in with certainty against 1 drawn from the 4 QP-bearing row(s) outside the block "
        "that batch's extract counted. Measured against that frame rather than bounded over "
        "rows no batch could reach — and a floor rather than a ceiling at this pack's "
        "vintage, since the frame grows with every pull while the drawn count waits for the "
        "next batch. It closes to 1.0x as the frame is labeled, which a bound over "
        "unreachable rows never does, and this mix is not the frame's until every "
        "QP-bearing row is labeled." in md
    )
    # The bound's wording is gone with it: two factors in one note would read as
    # two claims about the same distortion.
    assert "at most about" not in md
    assert "is not a number this cut can state" not in md
    # And the denominator is a field, not only prose, so the share is
    # recomputable without parsing the note.
    pack = _pack(db, labels)
    assert pack.qp_topics is not None
    assert pack.qp_topics.frame_rows == 5


def test_qp_topic_cut_falls_back_to_the_bound_when_the_newest_batch_has_no_frame(
    tmp_path: Path,
) -> None:
    # The frame is read from the *newest* batch, because a frame count is a
    # measurement at its own batch's corpus vintage and the frame grows with
    # every pull. An older batch's count is not this batch's, so a note built
    # from it would pair today's labeled rows with a stale denominator.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law", "scotus/103": "unclassifiable"},
        reference_cases=frozenset({"scotus/101"}),
        batches=2,
        frame_rows=5,
        frame_batch=1,
    )
    md = analytics.render_docket_markdown(_pack(db, labels))
    assert (
        "the labels artifact records neither size, so what share of the QP-bearing frame is "
        "labeled is not a number this cut can state." in md
    )
    assert "is over-represented by at most about 2.0x" in md
    assert "measured rather than bounded" not in md


def test_qp_topic_a_reference_only_table_stays_unbounded_with_a_frame_on_the_ledger(
    tmp_path: Path,
) -> None:
    """A table of reference rows alone publishes no finite factor, frame or no frame.

    The factor describes *this table's* mix, and no count of the frame makes a
    table with nothing drawn in it a draw. Here the artifact holds a drawn row
    (`scotus/999`, which this corpus does not carry) so the frame is usable, but
    every labeled row that joins the section is a reference member.
    """
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law", "scotus/999": "tax"},
        reference_cases=frozenset({"scotus/101"}),
        frame_rows=5,
    )
    md = analytics.render_docket_markdown(_pack(db, labels))
    # The frame clause still renders — the frame is known and says so — but the
    # factor does not round to a finite-looking number.
    assert "batch 1's extract sized the second: it counted 5 QP-bearing row(s)" in md
    assert (
        "is over-represented by an unbounded factor — every labeled row here is a "
        "reference-set member" in md
    )
    assert "at least about" not in md


def test_qp_topic_no_factor_needs_the_frame_labeled_out_too(tmp_path: Path) -> None:
    # "Both entered at the same rate" is a claim about the frame, not only about
    # this table's rows. A pack computed over a blob smaller than the batch's
    # extract can hold every in-scope row labeled while most of that batch's
    # frame was not, and publishing "no factor" there would contradict the frame
    # clause in the same string.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    labels = _qp_labels(
        tmp_path / "qp-topics.json",
        {
            "scotus/101": "criminal-law",
            "scotus/102": "criminal-law",
            "scotus/103": "unclassifiable",
        },
        reference_cases=frozenset({"scotus/101"}),
        frame_rows=9,
    )
    md = analytics.render_docket_markdown(_pack(db, labels))
    assert "No in-scope row is unlabeled" in md
    assert "is over-represented by at least about 4.0x" in md
    assert "no factor — every in-scope row is labeled" not in md
    # With the frame labeled out as well, the equal-rate reading is true again.
    both = _qp_labels(
        tmp_path / "qp-topics-converged.json",
        {
            "scotus/101": "criminal-law",
            "scotus/102": "criminal-law",
            "scotus/103": "unclassifiable",
        },
        reference_cases=frozenset({"scotus/101"}),
        frame_rows=3,
    )
    assert (
        "is over-represented by no factor — every in-scope row is labeled"
        in analytics.render_docket_markdown(_pack(db, both))
    )


def test_qp_frame_declines_an_artifact_its_arithmetic_cannot_rest_on() -> None:
    """The three states that leave the note on its bound rather than on a ratio.

    Two are shapes a written artifact should never hold — the schema refuses a
    frame under the batch that measured it — but this reads a file, and a share
    over a denominator that cannot be right is worse than the bound it replaces.
    Exercised directly because neither is reachable through the writer.
    """

    def _labels(
        frame_rows: int | None, cases: list[tuple[str, Literal["labeler", "reference"]]]
    ) -> QpTopicLabels:
        return QpTopicLabels(
            labeler="stub",
            cases=len(cases),
            agreement=QpTopicAgreement(
                overall_agree=1,
                overall_n=1,
                overall_rate=1.0,
                uncovered=0,
                gate_passed=True,
            ),
            shadow=QpTopicShadow(texts=len(cases), fired=0, disagreements=0),
            batches=[
                QpTopicBatchEntry(
                    batch=1,
                    labeler="stub",
                    published=len(cases),
                    measured=1,
                    agree=1,
                    n=1,
                    frame_rows=frame_rows,
                )
            ],
            entries=[
                QpTopicPublishedEntry(
                    case_id=case_id,
                    docket_number=case_id.removeprefix("scotus/"),
                    label="tax",
                    source=source,
                    batch=1,
                )
                for case_id, source in cases
            ],
        )

    rows: list[tuple[str, Literal["labeler", "reference"]]] = [
        ("scotus/101", "labeler"),
        ("scotus/102", "reference"),
    ]
    usable = analytics._qp_frame(_labels(9, rows))
    assert usable == (1, 9, 2, 1)
    # No count recorded: the state every artifact written without the flag is in.
    assert analytics._qp_frame(_labels(None, rows)) is None
    # A frame smaller than the rows the artifact publishes cannot be the frame
    # those rows were drawn from.
    assert analytics._qp_frame(_labels(1, rows)) is None
    # Nothing drawn at all: the ratio's numerator would be zero rows.
    reference_only: list[tuple[str, Literal["labeler", "reference"]]] = [
        ("scotus/102", "reference")
    ]
    assert analytics._qp_frame(_labels(9, reference_only)) is None


def test_qp_topic_cut_publishes_no_secondary_or_vehicle_facet(tmp_path: Path) -> None:
    # `docs/qp-topic.md` holds both out of every published cut while the reference
    # set leaves them unmeasured, so a labeled secondary must change nothing about
    # what the cut counts.
    db = tmp_path / "corpus.db"
    _qp_corpus(db)
    path = tmp_path / "qp-topics.json"
    plain = _pack(db, _qp_labels(path, {"scotus/101": "criminal-law"}))
    artifact = QpTopicLabels.model_validate_json(path.read_text())
    faceted = artifact.model_copy(
        update={
            "entries": [
                entry.model_copy(update={"secondary": "civil-procedure", "vehicle": True})
                for entry in artifact.entries
            ]
        }
    )
    write_json(path, faceted)
    assert plain.qp_topics is not None
    assert _pack(db, path).qp_topics == plain.qp_topics


def test_cli_docket_renders_the_topic_cut_from_the_data_root(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # The command defaults to the artifact `fedcourts qp-topics` writes, so the cut
    # appears without a flag as soon as a labeler run lands.
    _qp_labels(
        fixture_corpus.data_root / "qp-topics" / "qp-topics.json", {"scotus/304": "criminal-law"}
    )
    json_out = tmp_path / "docket.json"
    md_out = tmp_path / "docket.md"
    result = runner.invoke(app, ["docket", "--out", str(json_out), "--markdown-out", str(md_out)])
    assert result.exit_code == 0, result.output
    pack = DocketPack.model_validate_json(json_out.read_text())
    assert pack.qp_topics is not None
    assert [b.key for b in pack.qp_topics.section.buckets] == ["criminal-law"]


def test_cli_docket_refuses_a_named_labels_path_that_does_not_exist(
    fixture_corpus: FixtureCorpus, tmp_path: Path
) -> None:
    # The default path is allowed to be absent — that is the standing state until
    # a labeler run lands — but a path typed on the command line is checked, so a
    # typo cannot quietly publish the pack without its cut.
    result = runner.invoke(app, ["docket", "--qp-topics", str(tmp_path / "typo.json")])
    assert result.exit_code == 2


def test_the_pack_states_its_corpus_vintage(fixture_corpus: FixtureCorpus) -> None:
    """A citable artifact has to say what it read. The vintage is the corpus's own
    high-water `last_pulled`, never a clock, so the pack stays a pure function of
    its input and two runs over one corpus agree.
    """
    pack = _pack(fixture_corpus.db_path)
    rendered = analytics.render_docket_markdown(pack)
    if pack.corpus_through is None:
        assert "pulled through" not in rendered
    else:
        assert f"pulled through {pack.corpus_through.isoformat()}" in rendered


def _stage_corpus(db: Path) -> None:
    """Three live-slice cert petitions plus three applications, one of them an extension."""
    _qp_corpus(db)
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=f"scotus/a{serial}",
                    court="scotus",
                    docket_number=f"24A{serial}",
                    disposition=disposition,
                    application_kind=kind,
                    last_live_polled=date(2026, 7, 1),
                )
                for serial, disposition, kind in (
                    (1, Disposition.granted, ApplicationKind.substantive.value),
                    (2, Disposition.denied, ApplicationKind.substantive.value),
                    (3, Disposition.granted, ApplicationKind.extension.value),
                )
            ],
        )


def _application_labels(
    path: Path,
    primaries: dict[str, tuple[QpTopicLabel, Literal["application-text", "docket-only"]]],
    *,
    gate_passed: bool = True,
    frame_rows: int | None = None,
) -> Path:
    """Write an application labels artifact for ``case_id -> (primary, input kind)``."""
    artifact = QpTopicApplicationLabels(
        labeler="stub-labeler",
        cases=len(primaries),
        agreement=QpTopicAgreement(
            overall_agree=203,
            overall_n=241,
            overall_rate=203 / 241,
            uncovered=0,
            floor=0.39,
            per_label=[QpTopicLabelAgreement(label="tax", agree=1, n=1)],
            gate_passed=gate_passed,
        ),
        shadow=QpTopicShadow(texts=len(primaries), fired=0, disagreements=0),
        batches=[
            QpTopicBatchEntry(
                batch=1,
                labeler="stub-labeler",
                published=len(primaries),
                labeler_rows=len(primaries),
                measured=len(primaries),
                agree=203,
                n=241,
                floor=0.39,
                frame_rows=frame_rows,
            )
        ],
        entries=[
            QpTopicApplicationPublishedEntry(
                case_id=case_id,
                docket_number=case_id.removeprefix("scotus/a"),
                label=label,
                source="labeler",
                batch=1,
                input_kind=kind,
            )
            for case_id, (label, kind) in sorted(primaries.items())
        ],
    )
    write_json(path, artifact)
    return path


def test_application_topic_cut_counts_the_application_frame_only(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    applications = _application_labels(
        tmp_path / "qp-topics-applications.json",
        {
            "scotus/a1": ("immigration", "application-text"),
            "scotus/a2": ("unclassifiable", "docket-only"),
        },
        frame_rows=2,
    )
    pack = analytics.build_docket_pack(corpus_db_path=db, qp_topics_applications_path=applications)
    # No petition labels, so no petition cut — the application cut stands alone.
    assert pack.qp_topics is None
    topics = pack.application_topics
    assert topics is not None
    assert [(b.key, b.cases) for b in topics.section.buckets] == [
        ("immigration", 1),
        ("unclassifiable", 1),
    ]
    assert (topics.labeled_cases, topics.matched_cases, topics.docket_only_cases) == (2, 2, 1)
    assert topics.unmeasured_labels == ["tax"]
    # The scope counts the application frame alone: the extension and the three
    # cert petitions are out of its denominator.
    note = topics.section.scope_note or ""
    assert note.startswith(
        "Labeled applications only — 2 of 2 in-frame live-slice applications labeled, "
        "1 of the labeled read from the docket alone; primaries only; not "
        "docket-representative."
    )
    assert "counted 2 application(s) in the frame" in note
    rendered = analytics.render_docket_markdown(pack)
    assert "## Emergency applications by topic (`qp-topic-v1`)" in rendered
    assert "application reference block's adjudicated labels on 203 of 241" in rendered


def test_application_topic_cut_refuses_a_failed_gate(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    applications = _application_labels(
        tmp_path / "qp-topics-applications.json",
        {"scotus/a1": ("immigration", "application-text")},
        gate_passed=False,
    )
    pack = analytics.build_docket_pack(corpus_db_path=db, qp_topics_applications_path=applications)
    assert pack.application_topics is None
    assert pack.topic_mix is None


def test_topic_mix_splits_cert_merits_and_interim(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    petitions = _qp_labels(
        tmp_path / "qp-topics.json",
        {
            "scotus/101": "criminal-law",  # granted
            "scotus/102": "tax",  # denied, stored with a weight of 4
            "scotus/103": "criminal-law",  # denied, stored with a weight of 4
        },
    )
    applications = _application_labels(
        tmp_path / "qp-topics-applications.json",
        {
            "scotus/a1": ("immigration", "application-text"),
            "scotus/a2": ("unclassifiable", "docket-only"),
        },
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db,
        qp_topics_path=petitions,
        qp_topics_applications_path=applications,
    )
    assert pack.topic_mix is not None
    stages = {stage.stage: stage for stage in pack.topic_mix.stages}
    assert list(stages) == ["cert", "merits", "interim"]
    # Cert: every labeled petition, on the section's own counts — each row
    # once, so `cases` equals `rows` whatever weight a row stores.
    cert = stages["cert"]
    assert (cert.cases, cert.rows, cert.vocabulary) == (3, 3, "qp-topic-v0")
    assert [(s.label, s.cases, s.rows) for s in cert.shares] == [
        ("criminal-law", 2, 2),
        ("tax", 1, 1),
    ]
    assert cert.shares[0].share == pytest.approx(2 / 3)
    # Merits: the granted subset only; a label with no grant does not appear.
    merits = stages["merits"]
    assert [(s.label, s.cases, s.share) for s in merits.shares] == [("criminal-law", 1, 1.0)]
    assert merits.scope_note.startswith(
        "Granted QP-bearing petitions only — 1 labeled grant(s) of the 1 plenary grant(s)"
    )
    # Interim: the application frame, `unclassifiable` kept as a share.
    interim = stages["interim"]
    assert interim.vocabulary == "qp-topic-v1"
    assert [(s.label, s.share) for s in interim.shares] == [
        ("immigration", 0.5),
        ("unclassifiable", 0.5),
    ]
    # Every stage's scope string travels into the document with it, and a stage
    # whose counts are its rows heads its column `n=`.
    rendered = analytics.render_docket_markdown(pack)
    assert "## Topic mix by stage" in rendered
    assert (
        "| topic | cert (n=3) | merits (n=1) | interim (n=2) " + "| interim, subject-bearing only |"
    ) in rendered
    assert "| tax | 33.3% (1) | — | — | — |" in rendered
    assert "| immigration | — | — | 50.0% (1) | 100.0% |" in rendered
    for stage in pack.topic_mix.stages:
        assert stage.scope_note in rendered


def test_topic_mix_merits_leaves_out_a_gvr(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id="scotus/104",
                    court="scotus",
                    docket_number="24-104",
                    disposition=Disposition.gvr,
                    last_live_polled=date(2026, 7, 1),
                    sample_weight=1,
                    distribution_count=1,
                )
            ],
        )
    petitions = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law", "scotus/104": "tax"},
    )
    pack = analytics.build_docket_pack(corpus_db_path=db, qp_topics_path=petitions)
    assert pack.topic_mix is not None
    stages = {stage.stage: stage for stage in pack.topic_mix.stages}
    # The GVR is a labeled cert petition, but not a plenary grant.
    assert {s.label for s in stages["cert"].shares} == {"criminal-law", "tax"}
    assert [(s.label, s.cases) for s in stages["merits"].shares] == [("criminal-law", 1)]


def test_application_topic_cut_holds_when_no_petition_label_matches(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    # Petition labels that match no corpus row still add their sections to the
    # scan, so the application cut must read its own counters, not theirs.
    petitions = _qp_labels(tmp_path / "qp-topics.json", {"scotus/999": "tax"})
    applications = _application_labels(
        tmp_path / "qp-topics-applications.json",
        {
            "scotus/a1": ("immigration", "application-text"),
            "scotus/a2": ("unclassifiable", "docket-only"),
        },
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db,
        qp_topics_path=petitions,
        qp_topics_applications_path=applications,
    )
    assert pack.application_topics is not None
    assert pack.application_topics.labeled_cases == 2
    assert pack.application_topics.docket_only_cases == 1
    assert pack.topic_mix is not None
    interim = next(stage for stage in pack.topic_mix.stages if stage.stage == "interim")
    assert [(s.label, s.rows) for s in interim.shares] == [
        ("immigration", 1),
        ("unclassifiable", 1),
    ]


def test_docket_cli_reads_the_default_application_labels(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corpus_root = tmp_path / "corpus"
    corpus_root.mkdir()
    _stage_corpus(corpus.corpus_db_path(corpus_root))
    data_root = tmp_path / "data"
    (data_root / "qp-topics").mkdir(parents=True)
    _application_labels(
        data_root / "qp-topics" / "qp-topics-applications.json",
        {"scotus/a1": ("immigration", "application-text")},
    )
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
    monkeypatch.setenv("FEDCOURTS_METRICS_ROOT", str(tmp_path / "metrics"))
    result = runner.invoke(app, ["docket"])
    assert result.exit_code == 0, result.output
    pack = DocketPack.model_validate_json((tmp_path / "metrics" / "docket.json").read_text())
    assert pack.application_topics is not None
    assert pack.topic_mix is not None
    assert [stage.stage for stage in pack.topic_mix.stages] == ["interim"]


def _petition_docket_labels(
    path: Path,
    primaries: dict[str, QpTopicLabel],
    *,
    gate_passed: bool = True,
    reference_cases: frozenset[str] = frozenset(),
    frame_rows: int | None = None,
    measured: int | None = None,
) -> Path:
    """Write a docket-read petition labels artifact for ``case_id -> primary``."""
    artifact = QpTopicPetitionDocketLabels(
        labeler="stub-labeler",
        cases=len(primaries),
        agreement=QpTopicAgreement(
            overall_agree=233,
            overall_n=240,
            overall_rate=233 / 240,
            uncovered=0,
            floor=0.34,
            per_label=[
                QpTopicLabelAgreement(label="tax", agree=1, n=1),
                QpTopicLabelAgreement(label="unclassifiable", agree=78, n=81, rate=78 / 81),
            ],
            gate_passed=gate_passed,
        ),
        shadow=QpTopicShadow(texts=len(primaries), fired=0, disagreements=0),
        batches=[
            QpTopicBatchEntry(
                batch=1,
                labeler="stub-labeler",
                published=len(primaries),
                labeler_rows=len(primaries) - len(reference_cases),
                measured=len(primaries) if measured is None else measured,
                agree=233,
                n=240,
                floor=0.34,
                frame_rows=frame_rows,
            )
        ],
        entries=[
            QpTopicPetitionDocketPublishedEntry(
                case_id=case_id,
                docket_number=case_id.removeprefix("scotus/"),
                label=label,
                source="reference" if case_id in reference_cases else "labeler",
                batch=1,
            )
            for case_id, label in sorted(primaries.items())
        ],
    )
    write_json(path, artifact)
    return path


def test_petition_docket_topic_cut_is_a_section_of_its_own(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    docket_read = _petition_docket_labels(
        tmp_path / "qp-topics-petition-dockets.json",
        {"scotus/102": "immigration", "scotus/103": "unclassifiable"},
        reference_cases=frozenset({"scotus/103"}),
        frame_rows=5,
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db, qp_topics_petition_dockets_path=docket_read
    )
    # No questions labels, so no questions cut: the docket-read cut stands alone.
    assert pack.qp_topics is None
    topics = pack.petition_docket_topics
    assert topics is not None
    assert [(b.key, b.cases) for b in topics.section.buckets] == [
        ("immigration", 1),
        ("unclassifiable", 1),
    ]
    assert (topics.labeled_cases, topics.superseded_cases, topics.matched_cases) == (2, 0, 2)
    assert (topics.reference_rows, topics.frame_rows) == (1, 5)
    assert [(s.label, s.rows, s.reference_rows) for s in topics.support] == [
        ("immigration", 1, 0),
        ("unclassifiable", 1, 1),
    ]
    # `tax` has a withheld rate; `immigration` has no reference row at all, so
    # its bucket is as unmeasured and is named with it.
    assert topics.unmeasured_labels == ["tax", "immigration"]
    note = topics.section.scope_note or ""
    # The scope is the whole cert population, three petitions, not the frame.
    assert note.startswith(
        "Docket-read petitions only — 2 of 3 in-scope ingested rows labeled from caption, "
        "court below and docket entries; primaries only; not docket-representative."
    )
    assert "counted 5 petition(s) in the frame it cut from, and the artifact held 2" in note
    assert "(at most 40.0% of that frame)" in note
    assert "1 are reference-block members" in note
    assert "1 were filled newest Term first" in note
    rendered = analytics.render_docket_markdown(pack)
    assert (
        "## Cert petitions with no stored questions by topic, read from the docket (`qp-topic-v2`)"
    ) in rendered
    assert "docket-only petition reference block's adjudicated labels on 233 of 240" in rendered
    assert "**not yet quotable**" in rendered
    # A stage of its own in the mix, with its subject-bearing companion column.
    assert pack.topic_mix is not None
    assert [(s.stage, s.vocabulary) for s in pack.topic_mix.stages] == [
        ("cert-docket-only", "qp-topic-v2")
    ]
    assert (
        "| topic | cert-docket-only (n=2) | cert-docket-only, subject-bearing only |"
    ) in rendered
    assert "| immigration | 50.0% (1) | 100.0% |" in rendered


def test_petition_docket_topic_cut_refuses_a_failed_gate(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    docket_read = _petition_docket_labels(
        tmp_path / "qp-topics-petition-dockets.json",
        {"scotus/102": "immigration"},
        gate_passed=False,
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db, qp_topics_petition_dockets_path=docket_read
    )
    assert pack.petition_docket_topics is None
    assert pack.topic_mix is None


def test_petition_docket_topic_cut_never_pools_with_the_questions_cut(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    petitions = _qp_labels(
        tmp_path / "qp-topics.json",
        {"scotus/101": "criminal-law", "scotus/102": "tax"},
    )
    # 102 is labeled both ways: its questions were stored after its docket was read.
    docket_read = _petition_docket_labels(
        tmp_path / "qp-topics-petition-dockets.json",
        {"scotus/102": "immigration", "scotus/103": "civil-procedure"},
    )
    applications = _application_labels(
        tmp_path / "qp-topics-applications.json",
        {"scotus/a1": ("immigration", "application-text")},
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db,
        qp_topics_path=petitions,
        qp_topics_applications_path=applications,
        qp_topics_petition_dockets_path=docket_read,
    )
    assert pack.qp_topics is not None
    assert pack.petition_docket_topics is not None
    # The questions cut is what it is without the docket-read file.
    alone = analytics.build_docket_pack(corpus_db_path=db, qp_topics_path=petitions)
    assert pack.qp_topics == alone.qp_topics
    # The petition labeled both ways is counted under its questions label only.
    topics = pack.petition_docket_topics
    assert [(b.key, b.cases) for b in topics.section.buckets] == [("civil-procedure", 1)]
    assert (topics.labeled_cases, topics.superseded_cases, topics.matched_cases) == (2, 1, 1)
    assert "1 petition(s) labeled from the docket are also labeled in the" in (
        topics.section.scope_note or ""
    )
    assert pack.topic_mix is not None
    stages = {stage.stage: stage for stage in pack.topic_mix.stages}
    assert list(stages) == ["cert", "merits", "cert-docket-only", "interim"]
    assert stages["cert"].cases == 2
    assert stages["cert-docket-only"].cases == 1
    # Each cut reads its own counters wherever it sits in the scan.
    assert [(s.label, s.cases) for s in stages["interim"].shares] == [("immigration", 1)]
    rendered = analytics.render_docket_markdown(pack)
    assert (
        "| topic | cert (n=2) | merits (n=1) | cert-docket-only (n=1) | interim (n=1) "
        "| cert-docket-only, subject-bearing only | interim, subject-bearing only |"
    ) in rendered
    assert "| civil-procedure | — | — | 100.0% (1) | — | 100.0% | — |" in rendered
    for stage in pack.topic_mix.stages:
        assert stage.scope_note in rendered


def test_a_questions_artifact_below_its_gate_supersedes_no_docket_read_row(
    tmp_path: Path,
) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    petitions = _qp_labels(tmp_path / "qp-topics.json", {"scotus/102": "tax"}, gate_passed=False)
    docket_read = _petition_docket_labels(
        tmp_path / "qp-topics-petition-dockets.json", {"scotus/102": "immigration"}
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db, qp_topics_path=petitions, qp_topics_petition_dockets_path=docket_read
    )
    assert pack.qp_topics is None
    assert pack.petition_docket_topics is not None
    assert pack.petition_docket_topics.superseded_cases == 0
    assert pack.petition_docket_topics.matched_cases == 1


def test_docket_cli_reads_the_default_petition_docket_labels(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corpus_root = tmp_path / "corpus"
    corpus_root.mkdir()
    _stage_corpus(corpus.corpus_db_path(corpus_root))
    data_root = tmp_path / "data"
    (data_root / "qp-topics").mkdir(parents=True)
    _petition_docket_labels(
        data_root / "qp-topics" / "qp-topics-petition-dockets.json",
        {"scotus/102": "immigration"},
    )
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
    monkeypatch.setenv("FEDCOURTS_METRICS_ROOT", str(tmp_path / "metrics"))
    result = runner.invoke(app, ["docket"])
    assert result.exit_code == 0, result.output
    pack = DocketPack.model_validate_json((tmp_path / "metrics" / "docket.json").read_text())
    assert pack.petition_docket_topics is not None
    assert pack.topic_mix is not None
    assert [stage.stage for stage in pack.topic_mix.stages] == ["cert-docket-only"]


def test_petition_docket_frame_smaller_than_the_artifact_states_no_share(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    # Labeled petitions leave the frame when their questions are stored and keep
    # their rows, so the newest frame can be smaller than the artifact.
    docket_read = _petition_docket_labels(
        tmp_path / "qp-topics-petition-dockets.json",
        {"scotus/102": "immigration", "scotus/103": "unclassifiable"},
        frame_rows=1,
        measured=1,
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db, qp_topics_petition_dockets_path=docket_read
    )
    topics = pack.petition_docket_topics
    assert topics is not None
    assert topics.frame_rows == 1
    note = topics.section.scope_note or ""
    assert "counted 1 petition(s) in the frame it cut from, and the artifact held 2" in note
    assert "at most" not in note
    assert "records no frame count" not in note


def test_petition_docket_cut_reads_its_own_counters_beside_cuts_that_match_no_row(
    tmp_path: Path,
) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    # Gate-passing artifacts that match no corpus row still hold their slots in
    # the scan, so the docket-read cut must not read theirs.
    petitions = _qp_labels(tmp_path / "qp-topics.json", {"scotus/999": "tax"})
    applications = _application_labels(
        tmp_path / "qp-topics-applications.json",
        {"scotus/a999": ("tax", "docket-only")},
    )
    docket_read = _petition_docket_labels(
        tmp_path / "qp-topics-petition-dockets.json", {"scotus/102": "immigration"}
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db,
        qp_topics_path=petitions,
        qp_topics_applications_path=applications,
        qp_topics_petition_dockets_path=docket_read,
    )
    assert pack.qp_topics is None
    assert pack.application_topics is None
    assert pack.petition_docket_topics is not None
    assert [(b.key, b.cases) for b in pack.petition_docket_topics.section.buckets] == [
        ("immigration", 1)
    ]
    assert pack.topic_mix is not None
    assert [stage.stage for stage in pack.topic_mix.stages] == ["cert-docket-only"]


def test_a_docket_read_file_whose_rows_are_all_superseded_publishes_no_cut(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _stage_corpus(db)
    petitions = _qp_labels(tmp_path / "qp-topics.json", {"scotus/102": "tax"})
    docket_read = _petition_docket_labels(
        tmp_path / "qp-topics-petition-dockets.json", {"scotus/102": "immigration"}
    )
    pack = analytics.build_docket_pack(
        corpus_db_path=db, qp_topics_path=petitions, qp_topics_petition_dockets_path=docket_read
    )
    assert pack.petition_docket_topics is None
    assert pack.topic_mix is not None
    assert [stage.stage for stage in pack.topic_mix.stages] == ["cert"]
