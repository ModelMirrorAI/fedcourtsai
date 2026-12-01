"""The cert-disposition resolver's pattern behavior, pinned on real order-list text.

A resolver match records ground truth (disposition + decision date), so a false
positive fabricates an outcome while a miss merely leaves a decided docket to
the routing backstop — the negative space matters as much as the positive.
Match fixtures are the entry shapes decided SCOTUS dockets actually carry;
no-match fixtures are the pending-shaped near-misses a broadened pattern must
never read as a disposition.
"""

from datetime import date

import pytest

from fedcourtsai import corpus
from fedcourtsai.pipeline import cert_signals
from fedcourtsai.pipeline.cert_signals import (
    _DIRECT_APPEAL_EXIT_SIGNALS,
    _ENTRY_SIGNALS,
    DISTRIBUTION_PARSES,
    cert_grant_date,
    direct_appeal_exit_gates,
    dissent_from_denial,
    docket_disposition_signals,
    match_disposition_signal,
    mootness_disposition,
    proceedings_entries,
    refused_exit_sentence,
    refused_grant_sentence,
    snapshot_distribution_count,
)
from fedcourtsai.pipeline.historical import _payload_disposition
from fedcourtsai.pipeline.ingest import (
    _Docketing,
    _docketing,
    _live_distribution_count,
    _live_entries,
    _live_resolution,
    from_live_record,
    map_live_docket,
    to_corpus_row,
)
from fedcourtsai.pipeline.outcome import disposition_basis, forward_leakage
from fedcourtsai.schemas import GRANTED_DISPOSITIONS, Disposition

# --- dispositions the resolver must read -----------------------------------------


def test_bare_vacate_and_remand_reads_as_a_gvr() -> None:
    # The GVR form with no "grant" word: the mandatory-jurisdiction direct
    # appeal disposed in light of a related merits decision.
    matched = match_disposition_signal(
        "Judgment VACATED and case REMANDED for further consideration in light "
        "of Louisiana v. Callais."
    )
    assert matched is not None
    disposition, label, snippet = matched
    assert disposition == Disposition.gvr
    assert label == "GVR"
    assert "VACATED" in snippet


def test_comma_form_vacate_and_remand_reads_as_a_gvr() -> None:
    matched = match_disposition_signal(
        "Judgment VACATED, and case REMANDED for further consideration in "
        "light of Louisiana v. Callais."
    )
    assert matched is not None and matched[0] == Disposition.gvr


def test_prose_form_naming_the_lower_court_reads_as_a_gvr() -> None:
    # The order-list prose names the lower court between "judgment" and
    # "vacated"; the first gap is sized for it.
    matched = match_disposition_signal(
        "The judgment of the United States Court of Appeals for the Armed "
        "Forces is vacated, and the case is remanded for further consideration."
    )
    assert matched is not None and matched[0] == Disposition.gvr and matched[1] == "GVR"


def test_cert_before_judgment_grant_with_vacatur_reads_as_a_gvr() -> None:
    # A cert-before-judgment grant that vacates and remands is a GVR, so the
    # grant-and-vacate-and-remand row reads it as `gvr`; the bare-CBJ forms
    # without a vacatur are deliberate misses (see the no-match section).
    matched = match_disposition_signal(
        "Petition for writ of certiorari before judgment GRANTED. Judgment "
        "VACATED and case REMANDED."
    )
    assert matched is not None and matched[0] == Disposition.gvr


def test_existing_shapes_still_read() -> None:
    # The pre-existing rows are untouched: the classic order-list forms.
    for text, expected in (
        ("Petition DENIED.", Disposition.denied),
        ("Petition GRANTED limited to Question 1.", Disposition.granted),
        ("Petition DISMISSED under Rule 46.", Disposition.dismissed),
        ("The petition was GVR'd in light of Ramirez.", Disposition.gvr),
        (
            "Petition GRANTED. Judgment VACATED and case REMANDED for further consideration.",
            Disposition.gvr,
        ),
        ("certiorari denied", Disposition.denied),
    ):
        matched = match_disposition_signal(text)
        assert matched is not None and matched[0] == expected, text


# --- pending-shaped near-misses that must never read as a disposition -------------


def test_expedite_motion_orders_are_not_the_cert_disposition() -> None:
    # The clerk's order on an expedite motion embeds the full cert noun phrase
    # as the *motion's object* ("consideration of the petition ..."), with the
    # motion's verb right after — and it appears earlier in docket order than
    # the petition's own disposition, so a match here would stamp the wrong
    # outcome with the wrong date. Both polarities, both the plain and the
    # before-judgment forms, must stay unmatched.
    for text in (
        "Motion of the Special Counsel to expedite consideration of the "
        + "petition for a writ of certiorari before judgment granted.",
        "Motion of petitioners to expedite consideration of the petition "
        + "for a writ of certiorari before judgment denied.",
        "Motion of petitioner to expedite consideration of the petition "
        + "for a writ of certiorari granted.",
        "Motion of respondent to expedite consideration of the petition "
        + "for a writ of certiorari denied.",
    ):
        assert match_disposition_signal(text) is None, text


def test_qualified_motion_orders_about_the_petition_are_not_the_cert_disposition() -> None:
    # Same shape as the expedite order — the petition is the object of
    # "consideration of", so the verb decides the motion — but the motion word
    # carries a qualifier, so the subject anchor has to see past it. The
    # deferral form is the live one: it precedes the petition's own disposition
    # in docket order, so a match stamps a grant on a case that was never
    # granted, dated to the motion order.
    for text in (
        "Joint motion to defer consideration of the petition for a writ of certiorari GRANTED.",
        "Joint motion to defer consideration of the petition for a writ of certiorari DENIED.",
        "Consent motion to defer consideration of the petition for a writ of "
        + "certiorari is granted.",
        "The joint motions to defer consideration of the petitions for writs "
        + "of certiorari are granted.",
        "Petitioner's motion to defer consideration of the petition for a "
        + "writ of certiorari granted.",
        # The typographic apostrophe, which the clerk types as often as the
        # ASCII one: a possessive qualifier must count as one word either way,
        # or the anchor loses the bound and the sentence reads as an order.
        "Petitioner\u2019s motion to defer consideration of the petition for a "
        + "writ of certiorari granted.",
        "The unopposed joint motion to defer consideration of the petition for "
        + "a writ of certiorari is granted.",
    ):
        assert match_disposition_signal(text) is None, text


def test_qualified_motion_compounds_that_do_grant_the_petition_still_read() -> None:
    # The widening's own risk direction: shapes the subject anchor reaches,
    # which must still resolve because the petition is a *conjunctive subject*
    # rather than the motion's object — the clerk's "and" is what marks it.
    # Without these the precision fixtures above could be satisfied by a guard
    # that ate every qualified-motion order outright.
    for text in (
        "Motions to proceed in forma pauperis and petitions for writs of certiorari GRANTED.",
        "Petitioner's motion for leave to proceed in forma pauperis and the "
        + "petition for a writ of certiorari are granted.",
        "The unopposed joint motion to expedite and the petition for a writ of "
        + "certiorari are GRANTED.",
    ):
        matched = match_disposition_signal(text)
        assert matched is not None and matched[0] == Disposition.granted, text


def test_a_qualified_motion_order_beside_a_real_grant_leaves_the_grant_readable() -> None:
    # The guard is sentence-scoped, so suppressing the motion sentence must not
    # cost the petition sentence next to it — the entry still resolves as a
    # grant, off the petition's own order.
    matched = match_disposition_signal(
        "Joint motion to defer consideration of the petition for a writ of "
        "certiorari DENIED.  Petition for a writ of certiorari GRANTED."
    )
    assert matched is not None and matched[0] == Disposition.granted


def test_filing_recital_with_a_conditional_disposition_is_not_an_order() -> None:
    # A docketing recital — the sentence ends in "filed" — decides nothing,
    # however much disposition language rides inside it. This exact entry
    # fabricated a corpus row's grant, dated to the motion's filing.
    assert (
        match_disposition_signal(
            "Motion of petitioner to expedite consideration of the petition for "
            "a writ of certiorari and to expedite merits briefing and oral "
            "arugment in the event the petition is granted filed."  # (sic) — verbatim
        )
        is None
    )


def test_compound_expedite_and_petition_grant_still_reads() -> None:
    # The conjunctive compound — motion AND petition granted together — is a
    # real cert grant: the motion word opens the sentence, but nothing recites
    # the petition as "consideration of" an object.
    matched = match_disposition_signal(
        "The motion to expedite and the petition for a writ of certiorari are "
        "GRANTED.  The petition for a writ of certiorari before judgment in "
        "No. 24-1287 is granted.  The cases are consolidated."
    )
    assert matched is not None and matched[0] == Disposition.granted


def test_stay_application_treated_as_petition_and_granted_still_reads() -> None:
    # The application-order form that converts a stay application into a CBJ
    # petition and grants it — a genuine grant that must keep latching.
    matched = match_disposition_signal(
        "Application (25A264) for stay presented to The Chief Justice and by "
        "him referred to the Court is granted. The July 17, 2025 order of the "
        "United States District Court is stayed. The application is also "
        "treated as a petition for a writ of certiorari before judgment, and "
        "the petition is granted (case No. 25-332)."
    )
    assert matched is not None and matched[0] == Disposition.granted


def test_rule_398_compound_dismissal_still_reads() -> None:
    # The Rule 39.8 long form opens with a motion word too — the guard must
    # not eat it: "writ of certiorari is dismissed" is the real disposition.
    matched = match_disposition_signal(
        "The motion for leave to proceed in forma pauperis is denied, and the "
        "petition for a writ of certiorari is dismissed.  See Rule 39.8."
    )
    assert matched is not None and matched[0] == Disposition.dismissed


def test_ancillary_motion_orders_about_the_petition_are_not_the_cert_disposition() -> None:
    # Verbatim proceedings text from the SCOTUS dockets whose stored
    # `date_cert_granted` these sentences fabricated — an extension of time to
    # respond, a delayed distribution, an unsealing. In each the petition is the
    # motion's *object*, never the subject of the granting verb, and each order
    # predates the petition's own denial or Rule 46 dismissal, so a match here
    # records a grant on a case that was never granted and dates it to a
    # housekeeping order. The clerk's typos ("peition", "writ certiorari") are
    # kept as filed: the guard has to hold on the text as it is stored, not on a
    # tidied version of it.
    for text in (
        "The motions to extend the time to file responses to the petition for a "
        + "writ of certiorari are granted and the time is extended to and "
        + "including March 18, 2019, for all respondents.",
        "The motions to extend the time to file responses to the petition are "
        + "granted and the time is extended to and including April 29, 2020, "
        + "for all respondents.",
        "The motions to extend the time to file responses to the peition for a "
        + "writ of certiorari are granted and the time is extended to and "
        + "including January 13, 2021, for all respondents.",
        "The motions to extend the time to file responses to the petition for a "
        + "writ of certiorari are granted in part and the time is extended to "
        + "and including June 1, 2021, for all respondents.",
        "Motion to delay distribution of the petition for a writ certiorari "
        + "granted. The petition will be distributed on the next distribution "
        + "date after April 30, 2020, which is May 5, 2020.",
        "Motion to delay distribution of the petition for a writ certiorari "
        + "granted; the petition will be distributed on June 17, 2020.",
        "Motion to delay distribution of the petition for a writ certiorari "
        + "granted in part; the petition will be distributed on Wednesday, "
        + "June 10, 2020.",
        "Motion to delay distribution of the petition granted. The petition "
        + "will be distributed December 23, 2020.",
        # Not "motion" at all — the clerk files the same paper as a request, so
        # the subject anchor has to reach it or this one shape survives the fix.
        "Petitioner's request to delay distribution of the petition granted. "
        + "The petition will be distributed on January 21, 2021.",
        "Motion to unseal the petition for a writ of certiorari GRANTED.",
        "Motion (21M21) for leave to file a petition for a writ of certiorari "
        + "under seal with redacted copies for the public record Granted.",
    ):
        assert match_disposition_signal(text) is None, text


def test_the_real_terminals_of_those_dockets_still_read() -> None:
    # The other half of the same fix: with the ancillary orders suppressed, the
    # entry the parser reaches is the docket's actual terminal. Both forms the
    # class carries must read, or the cases would go from mislabeled to
    # unresolved.
    for text, expected in (
        ("Petition DENIED.", Disposition.denied),
        ("Petition Dismissed - Rule 46.", Disposition.dismissed),
    ):
        matched = match_disposition_signal(text)
        assert matched is not None and matched[0] == expected, text


def test_conjoined_petition_orders_that_open_with_a_motion_still_read() -> None:
    # The escape the guard turns on, in the clerk's own words: every compound
    # order that really does decide the petition conjoins it into the subject
    # with "and". These are verbatim corpus entries — without them the
    # precision fixtures above would be satisfied by a guard that swallowed
    # every motion-opening order outright.
    for text, expected in (
        (
            "The motion for leave to proceed in forma pauperis is denied, and "
            + "the petition for a writ of certiorari is dismissed.",
            Disposition.dismissed,
        ),
        (
            "Motion to proceed in forma pauperis and petition for a writ of certiorari GRANTED.",
            Disposition.granted,
        ),
        (
            "The motion to expedite and the petition for a writ of certiorari are GRANTED.",
            Disposition.granted,
        ),
        # A "request" subject with the conjunction — and the typographic
        # apostrophe the clerk types, so the qualifier stays one word: the
        # widened anchor reaches this sentence, and only the escape keeps it a
        # grant.
        (
            "The Special Counsel\u2019s request to treat the stay application "
            + "as a petition for a writ of certiorari s granted (23-939), and "
            + "that petition is granted limited to the following question: "
            + "Whether a former President enjoys presidential immunity.",
            Disposition.granted,
        ),
    ):
        matched = match_disposition_signal(text)
        assert matched is not None and matched[0] == expected, text


def test_a_motions_own_coordination_is_not_the_petition_conjunction() -> None:
    # The escape is anchored on "and" running straight into the cert noun, so a
    # motion that coordinates its own purposes — or an extension order whose
    # tail reads "and the time is extended" — never buys its way out of the
    # guard.
    for text in (
        "Motion to extend the time to file a response and to delay "
        + "distribution of the petition for a writ of certiorari granted.",
        "Motion to delay distribution of the petition for a writ of certiorari "
        + "granted, and the time is extended to and including June 1, 2021.",
        # A conjoined petition that is not the cert petition. Without the
        # lookahead the escape would fire on "and the petition for", and the
        # ancillary order would read as a cert disposition again.
        "Motion to delay distribution of the petition for a writ of certiorari "
        + "granted, and the petition for rehearing is denied.",
        "Motion to unseal the petition for a writ of certiorari GRANTED, and "
        + "the petition for leave to proceed in forma pauperis is granted.",
    ):
        assert match_disposition_signal(text) is None, text


def test_the_refused_grant_sentence_is_the_text_a_grant_was_read_out_of() -> None:
    # The audit handle the convergence sweep's withdrawal arm rests on: it
    # names the ancillary sentence a stored `granted` came from, and stays
    # silent both where a grant genuinely reads and where nothing grant-shaped
    # appears at all.
    refused = refused_grant_sentence(
        "The motions to extend the time to file responses to the petition for a "
        "writ of certiorari are granted and the time is extended to and "
        "including March 18, 2019, for all respondents."
    )
    assert refused is not None and refused.startswith("The motions to extend the time")
    assert refused_grant_sentence("Petition GRANTED.") is None
    assert refused_grant_sentence("Petition DENIED.") is None
    assert refused_grant_sentence("Distributed for Conference of March 5, 2021.") is None
    # A real compound grant reads, so it is not a refusal to report either.
    assert (
        refused_grant_sentence(
            "The motion to expedite and the petition for a writ of certiorari are GRANTED."
        )
        is None
    )


def test_ifp_grant_plus_cert_grant_compound_still_reads() -> None:
    matched = match_disposition_signal(
        "Motion to proceed in forma pauperis and petition for a writ of "
        "certiorari GRANTED. Judgment VACATED and case REMANDED for further "
        "consideration in light of Hewitt v. United States."
    )
    # The grant-and-vacate-and-remand compound is a GVR.
    assert matched is not None and matched[0] == Disposition.gvr


def test_party_papers_reciting_a_vacatur_are_not_a_disposition() -> None:
    # A brief or letter *describing* a vacatur decides nothing; the
    # entry-start anchor on the judgment-vacated row rejects them.
    for text in (
        "Brief of respondent suggesting that the judgment be vacated and the case remanded filed.",
        "Letter of respondent advising that the judgment below was vacated "
        + "and the case remanded by the Court of Appeals filed.",
    ):
        assert match_disposition_signal(text) is None, text


def test_confession_of_error_motion_is_not_a_disposition() -> None:
    # The SG's vacate-and-remand *motion* asks; it does not decide.
    assert (
        match_disposition_signal(
            "Motion of respondent to vacate the judgment and remand the case "
            "for further proceedings filed."
        )
        is None
    )


def test_en_banc_panel_opinion_vacatur_is_not_a_disposition() -> None:
    # An en banc court vacates the *panel opinion*, not a judgment; the matter
    # is very much alive, and no entry-leading "judgment" anchors the pair.
    assert (
        match_disposition_signal(
            "The panel opinion is VACATED and the case is REMANDED to the panel."
        )
        is None
    )


def test_rehearing_denial_is_not_the_cert_disposition() -> None:
    # The gap between the cert noun and the verb stays one word, so a
    # rehearing denial never resolves the petition.
    assert match_disposition_signal("Petition for rehearing DENIED.") is None


def test_bare_cert_before_judgment_denial_is_a_deliberate_miss() -> None:
    # A CBJ *denial* or dismissal stays unmatched by design: accepting the
    # multi-word gap on those verbs would also accept the expedite-motion recital
    # above, and the miss is cheap — the routing backstop's anchored CBJ shape
    # (termination_signal) parks the quiet decided docket for triage instead of
    # recording. The grant is the deliberate exception (it wastes forward cells);
    # see test_cert_before_judgment_grant_reads_as_granted.
    assert (
        match_disposition_signal("Petition for writ of certiorari before judgment DENIED.") is None
    )
    assert (
        match_disposition_signal("Petition for a writ of certiorari before judgment DISMISSED.")
        is None
    )


def test_cert_before_judgment_grant_reads_as_granted() -> None:
    # The CBJ grant is read (start-anchored to the petition noun), so a decided
    # grant records its outcome and routes to evaluate instead of wasting a
    # forward-predict cell every cycle. Cover the order-list variants: with and
    # without "a", singular/plural, and the "is granted" / bare "granted" forms.
    for text in (
        "Petition for a writ of certiorari before judgment GRANTED.",
        "Petition for writ of certiorari before judgment granted.",
        "The petition for a writ of certiorari before judgment is granted.",
        "Petitions for writs of certiorari before judgment are granted.",
    ):
        matched = match_disposition_signal(text)
        assert matched is not None and matched[0] == Disposition.granted, text
        assert matched[1] == "cert granted before judgment", text


def test_judgment_issued_is_not_a_disposition() -> None:
    # "Judgment Issued" says the matter ended, not *how* — that entry is the
    # routing backstop's business (termination_signal), never the resolver's.
    assert match_disposition_signal("Judgment Issued.") is None


def test_ifp_denial_is_not_a_cert_disposition() -> None:
    # The Rule 39.8 family stays deliberately unresolved (routing backstop
    # territory): "petitioner" does not read as the cert noun, and the many
    # words between "petition" and the verb keep the gap rule unsatisfied.
    assert (
        match_disposition_signal(
            "Motion of petitioner for leave to proceed in forma pauperis DENIED."
        )
        is None
    )


def test_routine_pending_entries_do_not_match() -> None:
    for text in (
        "Petition for a writ of certiorari filed.",
        "DISTRIBUTED for Conference of 9/29/2025.",
        "Brief of respondent in opposition filed.",
        "Reply of petitioner filed. (Distributed)",
    ):
        assert match_disposition_signal(text) is None, text


def test_abbreviation_periods_do_not_split_guard_sentences() -> None:
    # "Inc." / "No." periods are citations, not sentence ends — a false
    # boundary would strip the motion-word opening or the terminal "filed"
    # and let the recital shapes pierce the guard.
    for text in (
        "Motion of petitioner Acme Inc. to expedite consideration of the "
        + "petition for a writ of certiorari granted.",
        "Motion of petitioner to vacate the stay in the event the petition "
        + "is granted in No. 25-332 filed.",
    ):
        assert match_disposition_signal(text) is None, text


def test_semicolon_scopes_a_trailing_filed_clause() -> None:
    # The genuine order before a semicolon-joined "...filed" notation must
    # keep reading — only the trailing clause is a recital.
    matched = match_disposition_signal(
        "Petition for a writ of certiorari granted; statement of Justice Alito filed."
    )
    assert matched is not None and matched[0] == Disposition.granted


def test_mootness_disposition_reads_the_munsingwear_and_moot_dismissal_forms() -> None:
    # Mootness practice: the order's own sentence carries the mootness basis.
    assert mootness_disposition(
        "Judgment VACATED and case REMANDED to the United States Court of "
        "Appeals for the Ninth Circuit with instructions to dismiss the case "
        "as moot."
    )
    assert mootness_disposition("Petition for a writ of certiorari dismissed as moot.")
    # Merits dispositions stay standard — including the ordinary GVR.
    assert not mootness_disposition(
        "Judgment VACATED and case REMANDED for further consideration in "
        "light of Louisiana v. Callais."
    )
    assert not mootness_disposition("Petition DENIED.")
    # Sentence-scoped: mootness discussed in a separate sentence is not the basis.
    assert not mootness_disposition(
        "Petition DENIED. Justice Jackson, dissenting, would note the case may be moot."
    )
    # No disposition at all reads False, never mootness.
    assert not mootness_disposition("DISTRIBUTED for Conference of 9/29/2025.")


def test_compound_moot_motion_denial_is_not_a_mootness_basis() -> None:
    # A comma-conjoined compound order: the motion clause is denied AS MOOT,
    # the petition clause is a genuine merits denial — clause scoping keeps
    # the merits denial out of the procedural stratum.
    assert not mootness_disposition(
        "The motion of petitioner to expedite consideration is denied as "
        "moot, and the petition for a writ of certiorari is denied."
    )


def test_cbj_grant_with_a_named_lower_court_reads_as_gvr() -> None:
    # The prose GVR: the cert-before-judgment grant names the lower court
    # between "granted" and "vacated", so the gap-bounded GVR rows miss it and
    # the grant row wins — the tail upgrade must re-label it. This is the
    # scotus/73275185 order shape (May 11, 2026).
    text = (
        "The petition for a writ of certiorari before judgment is granted. The "
        "judgment of the United States District Court for the Northern District "
        "of Alabama is vacated, and the case is remanded to that court for "
        "further consideration in light of Louisiana v. Callais."
    )

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.gvr
    assert matched[1] == "GVR"


def test_allcaps_cbj_grant_with_a_named_lower_court_reads_as_gvr() -> None:
    # The terse all-caps clerk form of the same order: no copula anywhere —
    # "Judgment ... VACATED and case REMANDED" — with the lower court named
    # between the verbs, so the gap-bounded rows miss it, the entry-start
    # anchor misses it (the vacatur is the second sentence), and the prose
    # copula the tail otherwise requires never appears. The case-sensitive
    # VACATED alternative is what re-labels it.
    text = (
        "Petition for writ of certiorari before judgment GRANTED. Judgment of "
        "the United States District Court for the Northern District of Alabama "
        "VACATED and case REMANDED for further consideration in light of "
        "Louisiana v. Callais."
    )

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.gvr
    assert matched[1] == "GVR"


def test_a_lowercase_narrative_vacatur_does_not_upgrade_a_grant() -> None:
    # The lowercase narrative participle — no ordering voice anywhere — is
    # the shape the tail has always excluded, and the case-sensitive
    # `(?-i:VACATED)` group must not relax it. The named court holds the
    # vacatur beyond the gap-bounded grant..vacate..remand row's reach, so
    # the tail is the only path that could re-label this entry.
    text = (
        "Petition GRANTED. The judgment of the United States Court of Appeals "
        "for the Ninth Circuit, previously vacated and remanded in an earlier "
        "round of this litigation, returns on a renewed petition."
    )

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.granted
    assert matched[1] == "cert granted"  # the upgrade never clobbers the label


@pytest.mark.parametrize(
    "tail_sentence",
    [
        # An all-caps entry reciting history: the auxiliary marks the voice
        # as narrative however the participle is cased.
        (
            "THE JUDGMENT OF THE UNITED STATES COURT OF APPEALS FOR THE NINTH "
            "CIRCUIT WAS VACATED AND REMANDED LAST TERM."
        ),
        # Mixed-case narrative with a capitalized participle.
        (
            "The judgment of the United States Court of Appeals for the Ninth "
            "Circuit was VACATED and the case REMANDED last Term."
        ),
        # A suggested vacatur that capitalizes the verbs.
        (
            "The judgment of the United States Court of Appeals for the Ninth "
            "Circuit should be VACATED and the case REMANDED."
        ),
        # A participial-clause recital.
        (
            "The judgment of the United States Court of Appeals for the Ninth "
            "Circuit having been VACATED and the case REMANDED by that court, "
            "the petition is held."
        ),
        # The citation-recital shape: the comma marks the capitalized pair as
        # subsequent-history notation, not this entry's order.
        (
            "The judgment under review in No. 23-100, reported below as "
            "United States v. Doe, VACATED AND REMANDED (9th Cir. 2024), is "
            "attached."
        ),
        # A doubled interior space between auxiliary and participle: the
        # sentence is whitespace-collapsed before matching, so the
        # fixed-width lookbehinds still see the marker.
        (
            "THE JUDGMENT OF THE UNITED STATES COURT OF APPEALS FOR THE NINTH "
            "CIRCUIT WAS  VACATED AND REMANDED LAST TERM."
        ),
    ],
)
def test_a_capitalized_narrative_vacatur_does_not_upgrade_a_grant(tail_sentence: str) -> None:
    # The precision bound the clerk-voice admission must hold: capitalization
    # alone is not the ordering voice. Each shape carries a narrative marker
    # (auxiliary, "having been", or the recital comma) that the lookbehinds
    # bar, so the grant keeps its label. The named court holds each participle
    # beyond the gap-bounded grant..vacate..remand rows' reach, so the tail is
    # the only path that could re-label these entries.
    matched = match_disposition_signal(f"Petition GRANTED. {tail_sentence}")

    assert matched is not None
    assert matched[0] is Disposition.granted


def test_cbj_grant_without_a_vacatur_stays_granted() -> None:
    text = "The petition for a writ of certiorari before judgment is granted."

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.granted
    assert matched[1] == "cert granted before judgment"  # the upgrade never clobbers the label


def test_a_recited_vacatur_does_not_upgrade_a_grant() -> None:
    # The party paper beside the grant recites a vacatur but orders nothing;
    # the tail carries the same non-order-sentence discipline as the main scan.
    # The recital sits beyond the gap-bounded GVR rows' reach (a directly
    # adjacent recital is matched by the pre-existing grant..vacate..remand row
    # across the sentence boundary — a precision bound this change leaves as
    # it found it), so what this pins is the upgrade's own guard.
    text = (
        "Petition GRANTED. The Chief Justice took no part in the consideration "
        "or decision of this petition. Brief of respondent suggesting that the "
        "judgment be vacated and the case remanded filed."
    )

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.granted


def test_the_gvr_upgrade_never_invents_a_disposition() -> None:
    # A tail with no disposition signal anywhere stays a miss: the upgrade
    # only re-labels an entry some grant row already matched.
    text = "We note the judgment was vacated and the case remanded previously."

    assert match_disposition_signal(text) is None


def test_the_upgrade_only_ever_touches_a_grant() -> None:
    # The `is Disposition.granted` gate is the only thing keeping a denial
    # beside an order-shaped vacatur a denial.
    text = "Petition DENIED. The judgment of the Court of Appeals is vacated and the case remanded."

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.denied


def test_a_suggested_vacatur_does_not_upgrade_a_grant() -> None:
    # Order voice is required: a suggestion that the judgment *be* or *should
    # be* vacated is not an order, whatever sentence carries it.
    text = (
        "The petition for a writ of certiorari is granted. The Solicitor "
        "General suggests that the judgment below should be vacated and the "
        "case remanded for reconsideration."
    )

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.granted


def test_a_narrative_vacatur_does_not_upgrade_a_grant() -> None:
    # Subject anchoring plus order voice: a sentence recounting a past vacatur
    # in a companion proceeding is narration, not this entry's order.
    text = (
        "Petition for a writ of certiorari granted limited to Question 1 "
        "presented by the petition. Justice Alito took no part. The judgment "
        "entered below in the companion proceeding was vacated and remanded "
        "last Term."
    )

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.granted


def test_a_prose_munsingwear_reads_gvr_with_the_mootness_basis() -> None:
    # The upgrade and the basis read the same vacatur sentence, so the pair is
    # `gvr` + mootness (the procedural stratum), never a merits GVR.
    text = (
        "The petition for a writ of certiorari before judgment is granted. "
        "The judgment of the United States Court of Appeals for the Ninth "
        "Circuit is vacated, and the case is remanded with instructions to "
        "dismiss the case as moot."
    )

    matched = match_disposition_signal(text)

    assert matched is not None
    assert matched[0] is Disposition.gvr
    assert mootness_disposition(text) is True


def test_a_merits_gvr_keeps_the_standard_basis() -> None:
    # The real scotus/73275185 shape: a GVR for reconsideration, no mootness.
    text = (
        "The petition for a writ of certiorari before judgment is granted. The "
        "judgment of the United States District Court for the Northern District "
        "of Alabama is vacated, and the case is remanded to that court for "
        "further consideration in light of Louisiana v. Callais."
    )

    assert mootness_disposition(text) is False


def test_a_prose_cbj_gvr_resolves_gvr_and_opens_no_merits_proceeding() -> None:
    # The seam the fix serves: ingest's resolution reads the prose CBJ-GVR
    # entry as a gvr grant (dating date_cert_granted), and the gvr label keeps
    # the row out of the merits population — no wasted merits cell.
    entries = [
        {
            "description": "Petition for a writ of certiorari before judgment filed.",
            "date_filed": "2026-01-15",
        },
        {
            "description": (
                "The petition for a writ of certiorari before judgment is granted. "
                "The judgment of the United States District Court for the Northern "
                "District of Alabama is vacated, and the case is remanded to that "
                "court for further consideration in light of Louisiana v. Callais."
            ),
            "date_filed": "2026-05-11",
        },
    ]

    disposition, cert_granted, cert_denied, terminated = _live_resolution(entries)

    assert disposition == "gvr"
    assert cert_granted == date(2026, 5, 11)
    assert cert_denied is None and terminated is None
    row = corpus.CorpusRow(
        case_id="scotus/73275185",
        court="scotus",
        docket_number="24A1007",
        disposition=disposition,
        date_cert_granted=cert_granted,
    )
    assert corpus.opens_merits_proceeding(row) is False


def test_a_deferral_motion_grant_does_not_pre_empt_the_petitions_own_dismissal() -> None:
    # The whole seam, in docket order: the deferral order lands first, so a
    # match there wins ingest's first-entry rule and records a grant — with the
    # motion's date — on a petition that was in fact dismissed under Rule 46 a
    # month later. Suppressing the motion sentence lets the real terminal entry
    # resolve the row, and it leaves the merits population.
    entries = [
        {
            "description": "Petition for a writ of certiorari filed.",
            "date_filed": "2023-11-09",
        },
        {
            "description": (
                "Joint motion to defer consideration of the petition for a writ "
                "of certiorari GRANTED."
            ),
            "date_filed": "2024-03-18",
        },
        {"description": "Petition Dismissed - Rule 46.", "date_filed": "2024-04-22"},
    ]

    disposition, cert_granted, cert_denied, terminated = _live_resolution(entries)

    assert disposition == "dismissed"
    assert cert_granted is None and cert_denied is None
    assert terminated == date(2024, 4, 22)
    row = corpus.CorpusRow(
        case_id="scotus/72480144",
        court="scotus",
        docket_number="23-506",
        disposition=disposition,
        date_cert_granted=cert_granted,
    )
    assert corpus.opens_merits_proceeding(row) is False


def test_a_denial_dates_the_termination_as_well_as_the_cert_denial() -> None:
    # A denial is the only cert-stage disposition where the petition-stage
    # decision and the docket's termination are one moment: the order refusing
    # the writ ends the docket. Both columns therefore take the entry's date.
    entries = [
        {"description": "Petition for a writ of certiorari filed.", "date_filed": "2019-04-01"},
        {"description": "Petition DENIED.", "date_filed": "2019-10-07"},
    ]

    disposition, cert_granted, cert_denied, terminated = _live_resolution(entries)

    assert disposition == "denied"
    assert cert_granted is None
    assert cert_denied == date(2019, 10, 7)
    assert terminated == date(2019, 10, 7)


def test_a_grant_leaves_the_termination_undated() -> None:
    # The other side of the split: a granted docket runs on to a merits
    # judgment months later, so the grant date is not the termination and
    # stamping it would invent one.
    entries = [
        {"description": "Petition for a writ of certiorari filed.", "date_filed": "2020-10-05"},
        {
            "description": "Petition GRANTED.",
            "date_filed": "2021-02-22",
        },
    ]

    disposition, cert_granted, cert_denied, terminated = _live_resolution(entries)

    assert disposition == "granted"
    assert cert_granted == date(2021, 2, 22)
    assert cert_denied is None and terminated is None


# --- the noted dissent from a denial ---------------------------------------------

#: Real-shaped order-list text carrying each of the four notations. Aggregated
#: existence is all that is read: no fixture asserts *which* Justice.
_DISSENT_SHAPES = (
    "Petition DENIED. Justice Sotomayor, with whom Justice Jackson joins, "
    + "dissenting from the denial of certiorari.",
    "Petition DENIED. Justice Thomas would grant the petition for a writ of certiorari.",
    "Statement of Justice Alito respecting the denial of certiorari.",
    "Petition DENIED. JUSTICE GORSUCH, dissenting.",
    # The bare notation as the clerk usually files it — a recital ending in
    # "filed", which the disposition guard would reject and this one must not.
    "Petition DENIED. Statement of Justice Alito, dissenting, filed.",
)

#: Shapes the parser must stay silent on: a plain denial, every grant-side
#: disposition (a dissent from a GVR is not a dissent from a denial), and the
#: pending-docket near-misses the disposition table's own guards exist for.
_NOT_A_NOTED_DISSENT = (
    "Petition DENIED.",
    "Petition DENIED. Justice Barrett took no part in the consideration or "
    + "decision of this petition.",
    "DISTRIBUTED for Conference of 9/29/2025.",
    "Judgment VACATED and case REMANDED for further consideration in light of "
    + "Louisiana v. Callais. Justice Alito, dissenting.",
    "Petition for a writ of certiorari granted; statement of Justice Alito filed.",
    "The petition for a writ of certiorari before judgment is granted. The "
    + "judgment of the United States Court of Appeals for the Ninth Circuit is "
    + "vacated, and the case is remanded with instructions to dismiss the case as moot.",
    "Motion of petitioner to expedite consideration of the petition for a writ "
    + "of certiorari in the event the petition is granted filed.",
    "Brief of respondent suggesting that the judgment be vacated and the case " + "remanded filed.",
)


def test_dissent_from_denial_reads_the_four_order_list_notations() -> None:
    for text in _DISSENT_SHAPES:
        assert dissent_from_denial(text) is True, text


def test_a_motion_denial_anchors_no_bare_dissent_notation() -> None:
    # The bare notation counts only where *this entry's own order* is a denial,
    # and a denied motion about the petition is not one — so the guard that
    # suppresses the disposition takes the anchor with it, and the entry reads
    # False. That is the safe direction: naming a Justice is not itself the
    # observable, and a false positive would commit a fact to the record.
    motion_denial = (
        "Joint motion to defer consideration of the petition for a writ of "
        "certiorari DENIED. Justice Sotomayor, dissenting."
    )
    assert dissent_from_denial(motion_denial) is False
    # A self-anchored notation names the denial itself, so it still reads
    # through the same text — the suppression costs only the bare shape.
    assert (
        dissent_from_denial(
            "Joint motion to defer consideration of the petition for a writ of "
            "certiorari DENIED. Justice Sotomayor, dissenting from the denial of certiorari."
        )
        is True
    )


def test_dissent_from_denial_stays_silent_on_quiet_denials_and_grants() -> None:
    for text in _NOT_A_NOTED_DISSENT:
        assert dissent_from_denial(text) is False, text


def test_the_bare_notation_needs_its_own_entry_to_be_the_denial() -> None:
    # "Justice X, dissenting" names no denial, so alone it is as likely to be a
    # merits dissent; the three denial-worded notations do name one and read on
    # an entry of their own, as an order list files them.
    assert dissent_from_denial("Justice Gorsuch, dissenting.") is False
    assert dissent_from_denial("Justice Thomas would grant the petition.") is True


# --- the versioned distribution parse --------------------------------------------

#: The three prefixed shapes a docket carries when some paper *other than the
#: petition* goes to a conference. Each names its paper first, which is what
#: `dist-v2`'s entry-initial anchor reads and `dist-v1`'s free search does not.
_ANCILLARY_DISTRIBUTIONS = (
    "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026.",
    "Application (23A242) DISTRIBUTED for Conference of 5/19/2026.",
    "Suggestion of mootness DISTRIBUTED for Conference of 5/19/2026.",
)

#: No dates to place an entry by: a docketed-bound parse then reads by pattern alone.
_UNDATED = _Docketing(None, {})

#: The petition's own distribution, which the clerk always enters entry-initial.
_OWN_DISTRIBUTION = "DISTRIBUTED for Conference of 3/24/2023."


def _payload(*descriptions: str) -> dict[str, object]:
    """A REST-shaped snapshot payload carrying one entry per description."""
    return {"docket_entries": [{"description": text} for text in descriptions]}


def _live_payload(*texts: str) -> dict[str, object]:
    """A live-shaped (supremecourt.gov) snapshot payload.

    The shape the entry-initial rule was measured on, and the one the census
    counts, so the parses are pinned against it and not only against the REST
    rendering of the same facts.
    """
    return {"ProceedingsandOrder": [{"Text": text, "Date": "08/01/2026"} for text in texts]}


def _entries(*descriptions: str) -> list[dict[str, object]]:
    """The synthesized live entry list ingest counts over."""
    return [{"description": text} for text in descriptions]


@pytest.mark.parametrize("text", _ANCILLARY_DISTRIBUTIONS)
def test_an_ancillary_papers_distribution_counts_only_under_dist_v1(text: str) -> None:
    """The prefix before DISTRIBUTED is the whole discriminator.

    Every ancillary distribution names its own paper first, so a free search
    reads it as the petition's own trajectory and the entry-initial anchor does
    not. The count feeds the salience band's primary feature, which is why the
    two readings are separately registered rather than one silently replacing
    the other.
    """
    assert snapshot_distribution_count(_payload(text), parse="dist-v1") == 1
    assert snapshot_distribution_count(_payload(text), parse="dist-v2") == 0
    # The live shape is where the rule was measured, so it is pinned directly
    # rather than only through the REST rendering of the same facts.
    assert snapshot_distribution_count(_live_payload(text), parse="dist-v1") == 1
    assert snapshot_distribution_count(_live_payload(text), parse="dist-v2") == 0
    # The corpus-side counter reads the same registry, so it cannot disagree.
    assert _live_distribution_count(_entries(text), docketing=_UNDATED, parse="dist-v1") == 1
    assert _live_distribution_count(_entries(text), docketing=_UNDATED, parse="dist-v2") == 0


def test_the_petitions_own_distribution_counts_under_both_parses() -> None:
    """dist-v2 narrows the reading; it must not narrow it past the signal itself."""
    for parse in DISTRIBUTION_PARSES:
        assert snapshot_distribution_count(_payload(_OWN_DISTRIBUTION), parse=parse) == 1
        assert snapshot_distribution_count(_live_payload(_OWN_DISTRIBUTION), parse=parse) == 1
        assert (
            _live_distribution_count(_entries(_OWN_DISTRIBUTION), docketing=_UNDATED, parse=parse)
            == 1
        )


def test_dist_v2_matches_are_contained_in_dist_v1s() -> None:
    """Whatever the anchor admits, the free search admits: `dist-v2` ⊆ `dist-v1`.

    The relist-increment mask's directional prose (a narrowed column can only
    suppress against a wider freeze, never mint) rests on this containment, so
    it is pinned over every fixture entry rather than left to the patterns'
    construction — a future registered parse need not have the property, and
    this test is where its absence would surface.
    """
    v1, v2 = DISTRIBUTION_PARSES["dist-v1"], DISTRIBUTION_PARSES["dist-v2"]
    for text in (*_ANCILLARY_DISTRIBUTIONS, _OWN_DISTRIBUTION, "   " + _OWN_DISTRIBUTION):
        if v2.search(text):
            assert v1.search(text), text


def test_dist_v2_tolerates_leading_whitespace_before_the_entry() -> None:
    """Indentation is upstream formatting, not a paper naming itself."""
    padded = f"  \n\t{_OWN_DISTRIBUTION}"
    assert snapshot_distribution_count(_payload(padded), parse="dist-v2") == 1
    assert _live_distribution_count(_entries(padded), docketing=_UNDATED, parse="dist-v2") == 1


def test_a_mixed_docket_sheds_exactly_the_ancillary_entries() -> None:
    """The two readings differ by the prefixed entries and by nothing else."""
    docket = _payload(
        "DISTRIBUTED for Conference of 3/24/2023.",
        "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026.",
        "DISTRIBUTED for Conference of 4/14/2023.",
    )
    assert snapshot_distribution_count(docket, parse="dist-v1") == 3
    assert snapshot_distribution_count(docket, parse="dist-v2") == 2


def test_the_conference_date_dedupe_survives_both_parses() -> None:
    """Distinct parsed conference dates, not raw matches — under either reading.

    Two spellings of one conference are one distribution, so a re-docketed
    notice never inflates the count and the parse change cannot smuggle in a
    different dedupe rule alongside it.
    """
    respelled = _payload(
        "DISTRIBUTED for Conference of 3/24/2023.",
        "DISTRIBUTED for Conference of March 24, 2023.",
    )
    for parse in DISTRIBUTION_PARSES:
        assert snapshot_distribution_count(respelled, parse=parse) == 1
        assert (
            _live_distribution_count(
                _entries(
                    "DISTRIBUTED for Conference of 3/24/2023.",
                    "DISTRIBUTED for Conference of March 24, 2023.",
                ),
                docketing=_UNDATED,
                parse=parse,
            )
            == 1
        )


#: A petition that reached the paid docket through a motion for leave: the
#: motion's own trip to conference rides along as a bare entry-initial
#: distribution, dated before the petition was docketed.
_LEAVE_DOCKETED = "October 15, 2026"
_LEAVE_PROCEEDINGS = (
    ("Aug 28 2026", "Motion of petitioner for leave to file a petition under seal filed."),
    ("Sep 16 2026", "DISTRIBUTED for Conference of 10/9/2026."),
    ("Oct 13 2026", "Motion Granted."),
    ("Nov 24 2026", "DISTRIBUTED for Conference of 12/11/2026."),
)


def _leave_payload(docketed: str | None = _LEAVE_DOCKETED) -> dict[str, object]:
    payload: dict[str, object] = {
        "ProceedingsandOrder": [{"Date": day, "Text": text} for day, text in _LEAVE_PROCEEDINGS]
    }
    if docketed is not None:
        payload["DocketedDate"] = docketed
    return payload


def _leave_entries() -> list[dict[str, object]]:
    return _live_entries(_leave_payload())


def test_dist_v3_leaves_out_a_distribution_entered_before_the_docketing() -> None:
    """A motion's conference carried onto the paid docket is not the petition's.

    The entry names no paper, so the entry-initial anchor reads it; its date,
    before the docketed date, is what places it with the motion. Both counters
    read the rule from the registry, so they agree on it.
    """
    payload = _leave_payload()
    assert snapshot_distribution_count(payload, parse="dist-v2") == 2
    assert snapshot_distribution_count(payload, parse="dist-v3") == 1
    docketing = _docketing(payload)
    assert docketing.docketed == date(2026, 10, 15)
    assert _live_distribution_count(_leave_entries(), docketing=docketing, parse="dist-v2") == 2
    assert _live_distribution_count(_leave_entries(), docketing=docketing, parse="dist-v3") == 1


@pytest.mark.parametrize("partial", ["Sep 2026", "2026", "", "not a date"])
def test_the_two_counters_place_a_partially_dated_entry_alike(partial: str) -> None:
    """A date that is not fully specified places nothing, on either counter.

    Ingest's synthesized entries carry a leniently parsed date, which fills a
    partial string from the day of the parse; the count reads the strict date
    the snapshot counter reads, so the column and its re-derivation agree.
    """
    payload = _leave_payload()
    payload["ProceedingsandOrder"][1]["Date"] = partial  # type: ignore[index]
    for parse in DISTRIBUTION_PARSES:
        assert snapshot_distribution_count(payload, parse=parse) == _live_distribution_count(
            _live_entries(payload), docketing=_docketing(payload), parse=parse
        )
    assert snapshot_distribution_count(payload, parse="dist-v3") == 2


def test_dist_v3_counts_a_distribution_entered_on_the_docketing_day() -> None:
    """The bound is strict: an entry dated on the docketed date is the petition's."""
    payload = _leave_payload(docketed="September 16, 2026")
    assert snapshot_distribution_count(payload, parse="dist-v3") == 2


@pytest.mark.parametrize("docketed", [None, "", "2026", "not a date"])
def test_dist_v3_reads_as_dist_v2_where_the_docketing_is_undated(docketed: str | None) -> None:
    """With nothing to place an entry by, the anchored phrase alone decides."""
    payload = _leave_payload(docketed=docketed)
    assert snapshot_distribution_count(payload, parse="dist-v3") == 2
    assert _live_distribution_count(_leave_entries(), docketing=_UNDATED, parse="dist-v3") == 2


def test_dist_v3_reads_an_undated_entry_as_dist_v2_does() -> None:
    payload = _leave_payload()
    payload["ProceedingsandOrder"][1]["Date"] = ""  # type: ignore[index]
    assert snapshot_distribution_count(payload, parse="dist-v3") == 2


def test_dist_v3_matches_are_contained_in_dist_v2s() -> None:
    """`dist-v3` only ever removes entries, so a count under it can only fall."""
    texts = (*_ANCILLARY_DISTRIBUTIONS, _OWN_DISTRIBUTION, "   " + _OWN_DISTRIBUTION)
    days = (None, date(2026, 9, 16), date(2026, 10, 15), date(2026, 11, 24))
    for text in texts:
        for filed in days:
            for docketed in days:
                if cert_signals.distribution_match("dist-v3", text, filed, docketed):
                    assert cert_signals.distribution_match("dist-v2", text, filed, docketed)


def test_dist_v3_agrees_with_dist_v2_on_a_docket_distributed_after_docketing() -> None:
    payload = {
        "DocketedDate": "August 1, 2026",
        "ProceedingsandOrder": [
            {"Date": "Sep 16 2026", "Text": "DISTRIBUTED for Conference of 10/9/2026."},
            {"Date": "Oct 13 2026", "Text": "DISTRIBUTED for Conference of 10/30/2026."},
        ],
    }
    assert snapshot_distribution_count(payload, parse="dist-v2") == 2
    assert snapshot_distribution_count(payload, parse="dist-v3") == 2


def test_the_petition_readers_follow_the_default_parse(monkeypatch: pytest.MonkeyPatch) -> None:
    """The relist trigger, the history and the conference list read the count's entries.

    Under the default parse, so they move with the column when the default
    does and never read a conference the count leaves out.
    """
    payload = _leave_payload()
    through = date(2026, 12, 1)
    monkeypatch.setattr(cert_signals, "DEFAULT_DISTRIBUTION_PARSE", "dist-v2")
    assert [c for _, c in cert_signals.petition_distributions(payload, through=through)] == [
        date(2026, 10, 9),
        date(2026, 12, 11),
    ]
    history = cert_signals.conference_history(payload)
    assert history is not None and len(history) == 2
    monkeypatch.setattr(cert_signals, "DEFAULT_DISTRIBUTION_PARSE", "dist-v3")
    assert [c for _, c in cert_signals.petition_distributions(payload, through=through)] == [
        date(2026, 12, 11)
    ]
    history = cert_signals.conference_history(payload)
    assert history is not None
    assert [(step.conference, step.transition) for step in history] == [
        (date(2026, 12, 11), "first")
    ]
    assert cert_signals.first_relist_date(payload) is None
    assert cert_signals.considering_conference(payload, through, date(2026, 11, 1)) == (
        None,
        "undistributed",
    )


def test_a_motions_conference_is_not_read_as_the_petitions_relist(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A petition distributed soon after its motion's conference is not relisted.

    Under the entry-initial reading the motion's conference stands as the one
    before, and a first distribution within the relist window of it reads as a
    relist; under the docketed-bound reading it is the petition's first.
    """
    payload = _leave_payload()
    payload["ProceedingsandOrder"][3] = {  # type: ignore[index]
        "Date": "Oct 20 2026",
        "Text": "DISTRIBUTED for Conference of 11/6/2026.",
    }
    monkeypatch.setattr(cert_signals, "DEFAULT_DISTRIBUTION_PARSE", "dist-v2")
    assert cert_signals.first_relist_date(payload) == date(2026, 10, 20)
    monkeypatch.setattr(cert_signals, "DEFAULT_DISTRIBUTION_PARSE", "dist-v3")
    assert cert_signals.first_relist_date(payload) is None


def test_an_unregistered_parse_raises_rather_than_falling_back() -> None:
    """A count produced by a reading the caller did not name is worse than an error."""
    with pytest.raises(KeyError):
        snapshot_distribution_count(_payload(_OWN_DISTRIBUTION), parse="dist-v0")
    with pytest.raises(KeyError):
        _live_distribution_count(_entries(_OWN_DISTRIBUTION), docketing=_UNDATED, parse="dist-v0")


def test_a_payload_with_no_proceedings_is_unobservable_under_every_parse() -> None:
    """Absence of a proceedings list is unknown, never zero — whichever reading asks."""
    for parse in DISTRIBUTION_PARSES:
        assert snapshot_distribution_count({}, parse=parse) is None


# --- the grant date, read off a payload -------------------------------------------


def _dated(*entries: tuple[str, str]) -> dict[str, object]:
    return {"ProceedingsandOrder": [{"Date": d, "Text": t} for d, t in entries]}


def test_the_grant_date_is_the_first_disposition_when_it_grants() -> None:
    payload = _dated(
        ("Feb 19 2026", "Petition for a writ of certiorari filed."),
        ("Jun 29 2026", "Petition GRANTED."),
        ("Sep 15 2026", "Brief of respondent United States filed."),
    )
    assert cert_grant_date(payload) == date(2026, 6, 29)


def test_a_gvr_dates_the_grant_too() -> None:
    # A GVR grants the petition, and the corpus row dates `date_cert_granted`
    # from it; this reader says the same thing off the payload.
    payload = _dated(("Jun 29 2026", "Petition GRANTED, judgment VACATED, and case REMANDED."))
    assert cert_grant_date(payload) == date(2026, 6, 29)


def test_a_denied_docket_has_no_grant_date() -> None:
    payload = _dated(
        ("Jun 29 2026", "Petition DENIED."),
        ("Aug 01 2026", "Petition for Rehearing GRANTED."),
    )
    # The first disposition decides the docket: a later grant of something else
    # never becomes this petition's cert grant.
    assert cert_grant_date(payload) is None


def test_a_grant_whose_entry_carries_no_full_date_is_unlocatable() -> None:
    assert cert_grant_date(_dated(("2026", "Petition GRANTED."))) is None


def test_a_payload_with_no_proceedings_names_no_grant() -> None:
    assert cert_grant_date({}) is None


# --- the cert noun's spellings, and the exits that decide nothing --------------

# The stay order pending certiorari, ending in the clerk's termination clause.
_STAY_PENDING_CERT = (
    "The application for stay presented to Justice Gorsuch and by him referred to the "
    + "Court is granted pending the timely filing and disposition of a petition for a "
    + "writ of certiorari. Should the petition for a writ of certiorari be denied, this "
    + "stay shall terminate automatically. In the event the petition for a writ of "
    + "certiorari is granted, the stay shall terminate upon the sending down of the "
    + "judgment of this Court."
)


@pytest.mark.parametrize(
    "text",
    [
        "Petitions GRANTED.",
        "The petitions for writs of certiorari are GRANTED.",
        "The applications are also treated as petitions for a writ of certiorari before "
        + "judgment (25-1083, 25-1084), and the petitions are GRANTED.",
        "The petition for certiorari is GRANTED.",
    ],
)
def test_plural_and_short_cert_nouns_read_the_grant(text: str) -> None:
    matched = match_disposition_signal(text)
    assert matched is not None and matched[0] == Disposition.granted


def test_plural_denial_reads_and_a_rehearing_denial_still_does_not() -> None:
    assert match_disposition_signal("The petitions for writs of certiorari are DENIED.") is not None
    assert match_disposition_signal("The petitions for rehearing are denied.") is None


@pytest.mark.parametrize(
    "text",
    [
        "Petition for writ of certiorari dismissed under Rule 46 only as to petitioner "
        + "Burlington Resources Oil & Gas Company.",
        "Motion to dismiss under Rule 46.2 GRANTED.  The petition for a writ of certiorari "
        + "is dismissed only with respect to the judgment of the Court of Appeals in "
        + "Image Processing Technologies LLC v. Samsung.",
        "Petition DENIED as to Question 2 presented by the petition.",
    ],
)
def test_a_partial_exit_is_not_the_petitions_disposition(text: str) -> None:
    assert match_disposition_signal(text) is None
    assert refused_exit_sentence(text) is not None


def test_a_grant_limited_to_one_question_reads_as_the_grant() -> None:
    matched = match_disposition_signal(
        "Petition GRANTED limited to Question 1 presented by the petition. "
        + "Petition DENIED as to Question 2 presented by the petition."
    )
    assert matched is not None and matched[0] == Disposition.granted


def test_whole_exits_still_read() -> None:
    for text, label in [
        ("Petition Dismissed - Rule 46.", Disposition.dismissed),
        ("Petition dismissed as moot.", Disposition.dismissed),
        ("Petition DENIED.", Disposition.denied),
        # A dissent's own scope is a different sentence from the order.
        (
            "Petition DENIED. Justice Thomas, dissenting as to the second question.",
            Disposition.denied,
        ),
    ]:
        matched = match_disposition_signal(text)
        assert matched is not None and matched[0] == label, text
        assert refused_exit_sentence(text) is None


@pytest.mark.parametrize(
    "text",
    [
        _STAY_PENDING_CERT,
        "Application granted. Should both petitions for writs of certiorari be denied, this "
        + "stay shall terminate automatically. In the event either petition for a writ of "
        + "certiorari is granted, the stay shall terminate upon the issuance of the mandate.",
        "The stay shall remain in effect pending disposition of the petition, and if the "
        + "petition is denied the stay shall terminate.",
    ],
)
def test_a_stay_orders_termination_conditional_decides_nothing(text: str) -> None:
    # Neither verb in the clause is an order on the petition: the denial half
    # dated a denial to the stay order, and the grant half a grant.
    assert match_disposition_signal(text) is None
    assert refused_exit_sentence(text) is not None


def test_a_stay_treated_as_a_petition_and_granted_still_reads_beside_the_conditional() -> None:
    matched = match_disposition_signal(
        "The application for stay is treated as a petition for a writ of certiorari; doing "
        + "so, the petition is granted (case No. 24-1246). Should the petition for a writ of "
        + "certiorari be denied, this stay shall terminate automatically."
    )
    assert matched is not None and matched[0] == Disposition.granted


def _docket(*entries: tuple[str, str]) -> dict[str, object]:
    return {
        "CaseNumber": "24-813",
        "ProceedingsandOrder": [{"Date": d, "Text": t} for d, t in entries],
    }


def test_a_partial_dismissal_before_the_grant_leaves_the_docket_granted() -> None:
    """Docket level: the first-match scan steps past the scoped exit to the grant."""
    payload = _docket(
        (
            "Jun 02 2025",
            "Petition for writ of certiorari dismissed under Rule 46 only as to petitioner "
            + "Burlington Resources Oil & Gas Company.",
        ),
        ("Jun 16 2025", "Petition GRANTED."),
        ("Jan 12 2026", "Argued. For petitioners: Paul D. Clement."),
        ("Apr 17 2026", "Judgment VACATED and case REMANDED."),
    )
    row = to_corpus_row(from_live_record(map_live_docket(payload, 72_132_548, form="cert")))

    assert row.disposition == Disposition.granted
    assert row.date_cert_granted == date(2025, 6, 16)
    # A grant leaves the termination undated, so the row stays in the merits rotation.
    assert row.date_decided is None
    assert row.merits_judgment == "vacated"
    assert row.merits_decided == date(2026, 4, 17)


def test_a_plural_cbj_grant_latches_the_grant_and_the_merits_pair() -> None:
    payload = _docket(
        (
            "Mar 16 2026",
            "Consideration of the application for stay (25A952) is deferred. The "
            + "applications are also treated as petitions for a writ of certiorari before "
            + "judgment (25-1083, 25-1084), and the petitions are GRANTED. The cases are "
            + "consolidated.",
        ),
        ("Jun 25 2026", "Judgment REVERSED and case REMANDED."),
    )
    row = to_corpus_row(from_live_record(map_live_docket(payload, 73_265_897, form="cert")))

    assert row.disposition == Disposition.granted
    assert row.date_cert_granted == date(2026, 3, 16)
    assert row.merits_judgment == "reversed"


def test_a_stay_conditional_no_longer_dates_a_denial() -> None:
    entries = [
        {"description": _STAY_PENDING_CERT, "date_filed": "2018-08-29"},
        {"description": "Petition GRANTED.", "date_filed": "2019-01-11"},
    ]
    disposition, cert_granted, cert_denied, terminated = _live_resolution(entries)

    assert disposition == "granted"
    assert cert_granted == date(2019, 1, 11)
    assert cert_denied is None and terminated is None


@pytest.mark.parametrize(
    "text",
    [
        "The stay shall terminate automatically if the petition for a writ of certiorari "
        + "is denied.",
        "The order shall terminate in the event the petition for a writ of certiorari is "
        + "denied.",
        "The stay shall remain in effect unless the petition for a writ of certiorari is "
        + "denied.",
    ],
)
def test_a_trailing_conditional_on_the_petition_decides_nothing(text: str) -> None:
    assert match_disposition_signal(text) is None
    assert refused_exit_sentence(text) is not None


@pytest.mark.parametrize(
    "text",
    [
        "Petition dismissed as to the petitioner pursuant to Rule 46.",
        "Petition for a writ of certiorari dismissed as to the respondent under Rule 46.1.",
    ],
)
def test_a_bare_party_scope_is_a_whole_exit(text: str) -> None:
    # The role alone is how a one-party docket's whole exit is written.
    matched = match_disposition_signal(text)
    assert matched is not None and matched[0] == Disposition.dismissed
    assert refused_exit_sentence(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "Petition for writ of certiorari dismissed under Rule 46 only as to petitioner "
        + "Burlington Resources Oil & Gas Company.",
        "Petition for writ of certiorari dismissed under Rule 46 as to petitioner "
        + "Constantin Cheese.",
        "Petition DENIED as to Question 2 presented by the petition.",
    ],
)
def test_a_marked_or_named_party_scope_and_a_question_scope_are_partial(text: str) -> None:
    assert match_disposition_signal(text) is None
    assert refused_exit_sentence(text) is not None


# --- mandatory-jurisdiction direct appeals: the plenary-review orders ---------------


@pytest.mark.parametrize(
    ("text", "label"),
    [
        ("Probable jurisdiction NOTED.", "probable jurisdiction noted"),
        (
            "Probable jurisdiction NOTED. The cases are consolidated, and a total of one "
            + "hour is allotted for oral argument.",
            "probable jurisdiction noted",
        ),
        (
            "probable jurisdiction noted and case set for argument in the March argument "
            + "session.",
            "probable jurisdiction noted",
        ),
        ("Probable jurisdiction is noted.", "probable jurisdiction noted"),
        (
            "Probable jurisdiction NOTED limited to Question 1 presented by the statement "
            + "as to jurisdiction.",
            "probable jurisdiction noted",
        ),
        # Rucho v. Common Cause (18-422), verbatim.
        (
            "Further consideration of the question of jurisdiction is POSTPONED to the "
            + "hearing of the case on the merits.  The case will be set for argument in "
            + "the March argument session.",
            "jurisdiction postponed to the merits",
        ),
        (
            "Further consideration of the question of jurisdiction is postponed to the "
            + "hearing of the case on the merits.",
            "jurisdiction postponed to the merits",
        ),
        (
            "Further consideration of the question of jurisdiction in this case is postponed "
            + "to the hearing of the case on the merits.",
            "jurisdiction postponed to the merits",
        ),
        (
            "Further consideration of the question of the jurisdiction of this Court in this "
            + "case is postponed to the hearing of the case on the merits.",
            "jurisdiction postponed to the merits",
        ),
        # A three-space gap after the sentence before is still a sentence start.
        ("Motion DENIED.   Probable jurisdiction NOTED.", "probable jurisdiction noted"),
        # A compound whose plenary-review order is its own sentence still reads.
        (
            "Motion of appellees to dismiss or affirm DENIED.  Probable jurisdiction NOTED.",
            "probable jurisdiction noted",
        ),
    ],
)
def test_a_direct_appeals_plenary_review_order_reads_as_granted(text: str, label: str) -> None:
    matched = match_disposition_signal(text)
    assert matched is not None
    assert matched[0] == Disposition.granted
    assert matched[1] == label
    # A grant: never an exit, never mootness practice, never a refused read.
    assert not mootness_disposition(text)
    assert refused_grant_sentence(text) is None


@pytest.mark.parametrize(
    "text",
    [
        # The appeal's opening filing and the papers answering it.
        "Statement as to jurisdiction filed. (Response due September 3, 2024)",
        "Statement in response to jurisdictional statement from appellee Michigan "
        + "Secretary of State filed.",
        "Motion to dismiss or affirm filed by appellees New York Immigration Coalition, et al.",
        "Motion of appellees to dismiss the appeal for want of jurisdiction filed.",
        "Brief opposing motion to affirm from appellants Robert A. Rucho, et al. filed.  "
        + "(Distributed)",
        # An order on a motion about the jurisdictional statement (20-366, verbatim).
        "Appellants\u2019 motion to expedite consideration of the jurisdictional statement is "
        + "granted in part, and appellees are directed to file a response to the "
        + "jurisdictional statement on or before 5 p.m. on Wednesday, October 7, 2020.",
        # "Jurisdiction" in a recital: an amicus's name, and a party urging the noting.
        "Brief amici curiae of Federal Jurisdiction Scholars filed.  VIDED.",
        "Brief of appellants in opposition to the motion to dismiss or affirm, urging that "
        + "probable jurisdiction be noted, filed.",
        # A conditional on the noting, as a stay pending appeal phrases it.
        "The application for stay is granted pending the timely filing and disposition of "
        + "an appeal in this Court. In the event probable jurisdiction is noted, the stay "
        + "shall terminate upon the sending down of the judgment of this Court.",
        "The stay shall remain in effect if further consideration of the question of "
        + "jurisdiction is postponed to the hearing of the case on the merits.",
        # A postponement of something other than the jurisdictional question.
        "Consideration of the motion to dismiss is deferred to the hearing of the case on "
        + "the merits.",
    ],
)
def test_direct_appeal_papers_and_recitals_are_not_a_plenary_review_order(text: str) -> None:
    assert match_disposition_signal(text) is None, text


def test_a_plenary_review_order_inside_a_motion_opening_sentence_is_a_deliberate_miss() -> None:
    # Start-anchored like the cert-before-judgment grant: the noting conjoined
    # behind a motion order is not read, and the motion guard would refuse that
    # sentence regardless. The miss costs a triage parking, never a fabricated
    # grant.
    assert (
        match_disposition_signal(
            "The motion of appellees to dismiss the appeal is denied, and probable "
            + "jurisdiction is noted."
        )
        is None
    )


def test_summary_affirmance_and_want_of_a_question_read_only_at_the_docket_level() -> None:
    # The entry alone cannot say whether "Judgment AFFIRMED." is a summary
    # affirmance or a merits judgment after argument, so an entry-level reader
    # never reads the exit table; only the docket-level reader opens it.
    for text in (
        "Judgment AFFIRMED.",
        "The judgment is affirmed.",
        "The appeal is dismissed for want of a substantial federal question.",
        "Appeal DISMISSED for want of jurisdiction.",
    ):
        assert match_disposition_signal(text) is None, text
        assert match_disposition_signal(text, direct_appeal_exit=True) is not None, text
        assert refused_exit_sentence(text) is None, text


def _appeal(*entries: tuple[str, str]) -> dict[str, object]:
    return {
        "CaseNumber": "18-422",
        "ProceedingsandOrder": [{"Date": d, "Text": t} for d, t in entries],
    }


# Rucho v. Common Cause (18-422): the postponement, the argument, and the
# merits vacatur, verbatim from its docket.
_RUCHO = (
    ("Oct 01 2018", "Statement as to jurisdiction filed. (Response due November 2, 2018)"),
    ("Nov 02 2018", "Motion to affirm filed by appellees Common Cause, et al."),
    (
        "Jan 04 2019",
        "Further consideration of the question of jurisdiction is POSTPONED to the hearing "
        + "of the case on the merits.  The case will be set for argument in the March "
        + "argument session.",
    ),
    (
        "Mar 26 2019",
        "Argued. For appellants:  Paul D. Clement, Washington, D. C.  For appellees Common "
        + "Cause, et al.:  Emmet J. Bondurant, II, Atlanta, Ga.",
    ),
    (
        "Jun 27 2019",
        "Judgment VACATED and case REMANDED.  Roberts, C. J., delivered the opinion of the "
        + "Court, in which Thomas, Alito, Gorsuch, and Kavanaugh, JJ., joined.",
    ),
    ("Jul 29 2019", "JUDGMENT ISSUED."),
)


def test_a_postponed_jurisdiction_appeal_latches_the_grant_and_the_merits_pair() -> None:
    """Docket level: the postponement is the grant, the merits vacatur its judgment.

    Without the postponement row the first disposition this docket carries is
    the merits vacatur, which the bare vacate-and-remand row reads as a GVR —
    an argued, decided appeal recorded as if no merits proceeding had opened.
    """
    row = to_corpus_row(
        from_live_record(map_live_docket(_appeal(*_RUCHO), 14_833_516, form="cert"))
    )

    assert row.disposition == Disposition.granted
    assert row.date_cert_granted == date(2019, 1, 4)
    assert row.date_cert_denied is None
    # A grant leaves the termination undated, as a cert grant does.
    assert row.date_decided is None
    assert row.merits_judgment == "vacated"
    assert row.merits_decided == date(2019, 6, 27)
    assert row.merits_argued == date(2019, 3, 26)
    assert cert_grant_date(_appeal(*_RUCHO)) == date(2019, 1, 4)


def test_a_noted_appeal_awaiting_judgment_is_granted_with_its_merits_open() -> None:
    """Docket level: the Louisiana v. Callais shape — noted, argued, no judgment yet."""
    payload = _appeal(
        ("Aug 01 2024", "Statement as to jurisdiction filed. (Response due September 3, 2024)"),
        ("Sep 03 2024", "Motion to dismiss or affirm filed by appellees."),
        (
            "Nov 04 2024",
            "Probable jurisdiction NOTED. The cases are consolidated, and a total of one hour "
            + "is allotted for oral argument.",
        ),
        ("Mar 24 2025", "Argued. For appellant Louisiana: the Solicitor General of Louisiana."),
        ("Jun 27 2025", "This case is restored to the calendar for reargument."),
    )
    row = to_corpus_row(from_live_record(map_live_docket(payload, 69_779_623, form="cert")))

    assert row.disposition == Disposition.granted
    assert row.date_cert_granted == date(2024, 11, 4)
    assert row.date_decided is None
    assert row.merits_judgment is None
    assert row.merits_decided is None


def test_an_appeal_with_only_its_jurisdictional_papers_stays_pending() -> None:
    payload = _appeal(
        ("Jul 22 2026", "Statement as to jurisdiction filed. (Response due August 24, 2026)"),
        (
            "Sep 28 2026",
            "Waiver of the 14-day waiting period for the distribution of the jurisdictional "
            + "statement pursuant to Rule 18.7 filed by appellants.",
        ),
    )
    row = to_corpus_row(from_live_record(map_live_docket(payload, 73_400_001, form="cert")))

    assert row.disposition is None
    assert row.date_cert_granted is None
    assert cert_grant_date(payload) is None


@pytest.mark.parametrize(
    "text",
    [
        # A combined order naming dockets may be noting another docket than the
        # one whose entry carries it, so a docket-numbered noting never reads.
        "Probable jurisdiction in No. 21-1086 is noted.",
        "Probable jurisdiction in No. 17-1 is noted. The appeal in No. 17-2 is dismissed "
        + "for want of jurisdiction.",
        "Judgment AFFIRMED. Probable jurisdiction NOTED in No. 24-2.",
        "Probable jurisdiction in No. 21-1086 is noted. The judgment in No. 21-1087 is "
        + "vacated, and the case is remanded for further consideration.",
        "Probable jurisdiction NOTED in No. 21-1086. Judgment in No. 21-1087 VACATED and "
        + "case REMANDED.",
        "Further consideration of the question of jurisdiction in No. 18-422 is postponed "
        + "to the hearing of the case on the merits.",
    ],
)
def test_a_docket_numbered_plenary_review_order_is_a_deliberate_miss(text: str) -> None:
    assert match_disposition_signal(text) is None
    # Skipped, not refused: it is not a grant any parser stood behind.
    assert refused_grant_sentence(text) is None


def test_a_recital_opening_with_the_noting_is_refused_and_quoted() -> None:
    text = "Probable jurisdiction noted, per the notice of the Clerk filed."
    assert match_disposition_signal(text) is None
    assert refused_grant_sentence(text) == text


def test_the_plenary_review_rows_sit_after_every_cert_row() -> None:
    labels = [label for _pattern, _disposition, label in _ENTRY_SIGNALS]
    assert labels[-2:] == ["probable jurisdiction noted", "jurisdiction postponed to the merits"]
    # So a cert order beside the noting in one entry is what reads.
    matched = match_disposition_signal("Petition DENIED. Probable jurisdiction NOTED.")
    assert matched is not None and matched[0] == Disposition.denied


def test_a_noting_and_a_vacatur_in_one_entry_upgrade_to_a_gvr() -> None:
    # The GVR upgrade reads any granted row: an order that notes jurisdiction
    # and vacates and remands in one breath decides in that order, so it is a
    # GVR and opens no merits proceeding.
    matched = match_disposition_signal(
        "Probable jurisdiction NOTED. Judgment VACATED and case REMANDED."
    )
    assert matched is not None and matched[0] == Disposition.gvr


def test_a_postponed_appeal_dismissed_for_want_of_jurisdiction_stays_granted() -> None:
    """Docket level: the postponement is the grant; the later dismissal is not read.

    A dismissal for want of jurisdiction after argument ends the merits
    proceeding, but neither the resolver nor the merits-judgment parser reads
    it, so the row records the grant and no merits judgment — a merits-stage
    residual for triage, never a second disposition.
    """
    payload = _appeal(
        (
            "Jan 04 2019",
            "Further consideration of the question of jurisdiction is POSTPONED to the "
            + "hearing of the case on the merits.",
        ),
        ("Mar 26 2019", "Argued. For appellants: counsel."),
        ("Jun 27 2019", "Appeal DISMISSED for want of jurisdiction."),
    )
    row = to_corpus_row(from_live_record(map_live_docket(payload, 14_833_599, form="cert")))

    assert row.disposition == Disposition.granted
    assert row.date_cert_granted == date(2019, 1, 4)
    assert row.date_decided is None
    assert row.merits_judgment is None


# --- mandatory-jurisdiction direct appeals: the non-plenary exits ------------------


@pytest.mark.parametrize(
    ("text", "disposition", "label"),
    [
        # Castañon v. United States (20-1279), verbatim.
        (
            "Adjudged to be AFFIRMED. See <i>Adams</i> v. <i>Clinton</i>, 531 U. S. 941 "
            + "(2000). Justice Thomas and Justice Gorsuch would dismiss the appeal for lack "
            + "of jurisdiction.",
            Disposition.denied,
            "summary affirmance",
        ),
        ("Judgment AFFIRMED.", Disposition.denied, "summary affirmance"),
        ("The judgment is affirmed.", Disposition.denied, "summary affirmance"),
        (
            "The judgment of the United States District Court for the Northern District of "
            + "Alabama is affirmed.",
            Disposition.denied,
            "summary affirmance",
        ),
        ("Motion to affirm GRANTED.", Disposition.denied, "motion to affirm granted"),
        (
            "The motion of appellees to affirm is granted, and the judgment is affirmed.",
            Disposition.denied,
            "motion to affirm granted",
        ),
        (
            "The appeal is dismissed for want of a substantial federal question.",
            Disposition.dismissed,
            "appeal dismissed for want of a substantial federal question",
        ),
        (
            "Appeal dismissed for want of a properly presented substantial federal question.",
            Disposition.dismissed,
            "appeal dismissed for want of a substantial federal question",
        ),
        # 18-290, 17-1368 and 18-1134, verbatim; the last cites a decided docket
        # in a sentence of its own, which the cross-docket guard leaves alone.
        (
            "The appeal is dismissed for want of jurisdiction.",
            Disposition.dismissed,
            "appeal dismissed for want of jurisdiction",
        ),
        (
            "Appeal dismissed for want of jurisdiction.",
            Disposition.dismissed,
            "appeal dismissed for want of jurisdiction",
        ),
        (
            "Appeal dismissed for want of jurisdiction. See Virginia House of Delegates v. "
            + "Bethune-Hill, No. 18-281, 587 U. S. ___ (2019).",
            Disposition.dismissed,
            "appeal dismissed for want of jurisdiction",
        ),
        (
            "The appeal is DISMISSED AS MOOT.",
            Disposition.dismissed,
            "appeal dismissed as moot",
        ),
    ],
)
def test_a_direct_appeals_non_plenary_exit_reads_on_the_not_granted_side(
    text: str, disposition: Disposition, label: str
) -> None:
    matched = match_disposition_signal(text, direct_appeal_exit=True)
    assert matched is not None
    assert matched[0] == disposition
    assert matched[1] == label
    assert matched[0] not in GRANTED_DISPOSITIONS


@pytest.mark.parametrize(
    "text",
    [
        # No. 25-274, vacated for reconsideration under an intervening decision.
        "Judgment VACATED and case REMANDED for further consideration in light of "
        + "<i>Louisiana</i>  v. <i>Callais</i>, 608 U. S. ___ (2026). The judgment will be "
        + "issued forthwith pursuant to Rule 45.3.",
        # A Munsingwear vacatur: the judgment below is vacated because the case is moot.
        "The judgment is vacated, and the case is remanded to the United States District "
        + "Court for the Northern District of Alabama with instructions to dismiss the case "
        + "as moot. See United States v. Munsingwear, Inc., 340 U. S. 36 (1950).",
    ],
)
def test_a_vacatur_on_a_direct_appeal_takes_the_ordinary_gvr_reading(text: str) -> None:
    # Only "The appeal is DISMISSED AS MOOT" is the exit table's mootness row;
    # an order that vacates the judgment and remands reads as it does on a
    # petition, whatever the reason for the vacatur.
    matched = match_disposition_signal(text, direct_appeal_exit=True)
    assert matched is not None
    assert matched[0] == Disposition.gvr


def test_an_appeal_dismissed_as_moot_carries_the_mootness_basis() -> None:
    text = "The appeal is dismissed as moot."
    assert mootness_disposition(text, direct_appeal_exit=True)
    assert not mootness_disposition(
        "The appeal is dismissed for want of jurisdiction.", direct_appeal_exit=True
    )


@pytest.mark.parametrize(
    "text",
    [
        # Split orders: a partial reversal, and a partial dismissal beside an
        # affirmance as to another part (17-1364 and 23-969, verbatim).
        "Adjudged to be AFFIRMED in part and REVERSED in part. Opinion per curiam.",
        "The appeal is dismissed with respect to Subdistrict 9A, and the judgment is "
        + "affirmed with respect to Subdistrict 4A.",
        "Judgment AFFIRMED by an equally divided Court.",
        # A judgment naming an opinion of the Court is a decided case.
        "Adjudged to be AFFIRMED. Roberts, C. J., delivered the opinion of the Court.",
        "Adjudged to be AFFIRMED. Opinion per curiam.",
        # A bare dismissal names no basis (18-281, after argument).
        "Appeal dismissed.",
        # Recitals and papers on a direct appeal.
        "Motion to affirm filed by appellees Common Cause, et al.",
        "Motion of Evan Milligan, et al. to affirm not accepted for filing.",
        "Supplemental brief of appellant Louisiana in support of affirmance filed.",
        "Motion to extend the time to file a motion to dismiss or affirm granted.",
        "Motion of appellees to dismiss the appeal for want of jurisdiction filed.",
        "Brief of appellees urging that the judgment be affirmed filed.",
        # A scoped dismissal is not the appeal's exit.
        "The appeal is dismissed for want of jurisdiction only as to appellant Smith.",
        # Not the opening of its sentence.
        "In the event the judgment is affirmed, the stay shall terminate automatically.",
        "Should the appeal be dismissed for want of jurisdiction, the stay shall terminate.",
    ],
)
def test_direct_appeal_near_misses_never_read_as_an_exit(text: str) -> None:
    assert match_disposition_signal(text, direct_appeal_exit=True) is None, text


@pytest.mark.parametrize(
    "text",
    [
        # A combined order naming dockets may be disposing of another docket than
        # the one whose entry carries it — the #2582 guard, on the exit rows.
        "The appeal in No. 17-2 is dismissed for want of jurisdiction.",
        "Appeal dismissed for want of a substantial federal question in Nos. 17-2 and 17-3.",
        "The judgment in No. 21-1087 is affirmed.",
        "Judgment AFFIRMED in No. 24-2.",
        "Motion to affirm in No. 22-5 GRANTED.",
        "The appeal is DISMISSED AS MOOT as to No. 18-1.",
    ],
)
def test_a_docket_numbered_exit_is_a_deliberate_miss(text: str) -> None:
    assert match_disposition_signal(text, direct_appeal_exit=True) is None, text


def test_a_combined_order_noting_one_docket_and_dismissing_another_reads_neither() -> None:
    text = (
        "Probable jurisdiction in No. 17-1 is noted. The appeal in No. 17-2 is dismissed "
        + "for want of jurisdiction."
    )
    assert match_disposition_signal(text, direct_appeal_exit=True) is None
    assert docket_disposition_signals(["Statement as to jurisdiction filed.", text]) == [None, None]


def test_the_exit_rows_sit_behind_every_entry_row() -> None:
    # A plenary-review or cert row in the same entry wins, so the #2582 rows and
    # every existing reading are untouched by the exit table.
    labels = [label for _pattern, _disposition, label in _ENTRY_SIGNALS]
    assert labels[-2:] == ["probable jurisdiction noted", "jurisdiction postponed to the merits"]
    assert not {label for _p, _d, label in _DIRECT_APPEAL_EXIT_SIGNALS} & set(labels)
    matched = match_disposition_signal(
        "Probable jurisdiction NOTED. The judgment is affirmed.", direct_appeal_exit=True
    )
    assert matched is not None and matched[1] == "probable jurisdiction noted"
    matched = match_disposition_signal(
        "The petition for a writ of certiorari is granted. The appeal is dismissed for want "
        + "of jurisdiction.",
        direct_appeal_exit=True,
    )
    assert matched is not None and matched[1] == "cert granted"


def _rows(payload: dict[str, object], docket_id: int) -> corpus.CorpusRow:
    return to_corpus_row(from_live_record(map_live_docket(payload, docket_id, form="cert")))


def test_a_summarily_affirmed_appeal_resolves_as_denied() -> None:
    """Docket level: the Castañon shape (20-1279) — papers, then the affirmance."""
    payload = _appeal(
        ("Mar 12 2021", "Statement as to jurisdiction filed. (Response due April 14, 2021)"),
        ("Jul 14 2021", "Motion to dismiss or affirm filed by appellees United States, et al."),
        ("Jul 28 2021", "Opposition to motion to dismiss or affirm filed by appellants."),
        (
            "Oct 04 2021",
            "Adjudged to be AFFIRMED. See <i>Adams</i> v. <i>Clinton</i>, 531 U. S. 941 (2000).",
        ),
        ("Nov 05 2021", "JUDGMENT ISSUED."),
    )
    row = _rows(payload, 73_400_011)

    assert row.disposition == Disposition.denied
    assert row.date_cert_granted is None
    assert row.date_cert_denied == date(2021, 10, 4)
    assert row.date_decided == date(2021, 10, 4)
    # Not a merits proceeding: no merits judgment latches on a summary affirmance.
    assert row.merits_judgment is None
    assert row.merits_decided is None
    assert cert_grant_date(payload) is None
    assert disposition_basis(payload) == "standard"


def test_an_appeal_dismissed_for_want_of_a_substantial_federal_question_resolves_as_dismissed() -> (
    None
):
    payload = _appeal(
        ("Jan 10 2022", "Statement as to jurisdiction filed."),
        ("Feb 10 2022", "Motion to dismiss filed by appellees."),
        ("Mar 21 2022", "The appeal is dismissed for want of a substantial federal question."),
    )
    row = _rows(payload, 73_400_012)

    assert row.disposition == Disposition.dismissed
    assert row.date_cert_granted is None
    assert row.date_cert_denied is None
    assert row.date_decided == date(2022, 3, 21)
    assert row.merits_judgment is None
    assert disposition_basis(payload) == "standard"


def test_an_appeal_dismissed_as_moot_resolves_as_dismissed_on_the_mootness_basis() -> None:
    payload = _appeal(
        ("Jul 28 2022", "Statement as to jurisdiction filed."),
        ("Sep 30 2022", "Motion to dismiss or affirm filed by appellees."),
        ("Nov 07 2022", "The appeal is dismissed as moot."),
    )
    row = _rows(payload, 73_400_013)

    assert row.disposition == Disposition.dismissed
    assert row.date_decided == date(2022, 11, 7)
    assert disposition_basis(payload) == "mootness"


def test_a_noted_then_argued_then_affirmed_appeal_stays_granted() -> None:
    """Docket level: the noting is the grant; the affirmance after argument is its judgment."""
    payload = _appeal(
        ("Feb 17 2023", "Statement as to jurisdiction filed. (Response due March 29, 2023)"),
        ("Mar 29 2023", "Motion to affirm filed by appellees."),
        ("May 15 2023", "Probable jurisdiction noted."),
        ("Oct 11 2023", "Argued. For appellants: counsel. For appellees: counsel."),
        ("May 23 2024", "Judgment AFFIRMED."),
    )
    row = _rows(payload, 73_400_014)

    assert row.disposition == Disposition.granted
    assert row.date_cert_granted == date(2023, 5, 15)
    assert row.date_cert_denied is None
    assert row.date_decided is None
    assert row.merits_judgment == "affirmed"
    assert row.merits_decided == date(2024, 5, 23)


def test_an_argued_appeal_whose_noting_is_missed_never_reads_a_summary_affirmance() -> None:
    """Docket level: the Allen v. Milligan shape (21-1086).

    Its noting sits conjoined behind an application order, a deliberate miss, so
    the first entry any row could read is the affirmance after argument. The
    plenary trace closes the exit table before it, and the opinion guard would
    refuse it regardless: the docket stays unresolved rather than recording an
    argued appeal as a summary affirmance.
    """
    payload = _appeal(
        ("Jan 28 2022", "Statement as to jurisdiction filed. (Response due March 9, 2022)"),
        (
            "Feb 07 2022",
            "Application (21A375) granted by the Court. The application is treated as a "
            + "jurisdictional statement (No. 21-1086), and probable jurisdiction is noted.",
        ),
        (
            "Mar 08 2022",
            "Joint motion of the parties to extend the time to file the briefs on the merits "
            + "granted.",
        ),
        ("Oct 04 2022", "Argued. For appellants: counsel."),
        ("Jun 08 2023", "Adjudged to be AFFIRMED."),
    )
    row = _rows(payload, 73_400_015)

    assert row.disposition is None
    gates = direct_appeal_exit_gates([text for text, _ in proceedings_entries(payload)])
    assert gates == [True, True, True, False, False]


def test_a_merits_affirmance_on_a_granted_cert_docket_is_unchanged() -> None:
    """Docket level: a cert grant, argument, and "Judgment AFFIRMED." — a merits judgment."""
    payload = _appeal(
        ("Jan 10 2023", "Petition for a writ of certiorari filed. (Response due February 9, 2023)"),
        ("Apr 03 2023", "DISTRIBUTED for Conference of 4/14/2023."),
        ("Apr 17 2023", "Petition GRANTED."),
        ("Oct 30 2023", "Argued. For petitioner: counsel."),
        ("Feb 21 2024", "Judgment AFFIRMED."),
    )
    texts = [text for text, _ in proceedings_entries(payload)]
    assert direct_appeal_exit_gates(texts) == [False] * len(texts)
    row = _rows(payload, 73_400_016)

    assert row.disposition == Disposition.granted
    assert row.date_cert_granted == date(2023, 4, 17)
    assert row.date_cert_denied is None
    assert row.merits_judgment == "affirmed"


def test_a_cert_docket_affirmance_with_no_grant_read_stays_unresolved() -> None:
    # No direct-appeal paper, so the exit table never opens: an affirmance on a
    # cert docket whose grant the resolver did not read is left alone.
    payload = _appeal(
        ("Jan 10 2023", "Petition for a writ of certiorari filed."),
        ("Feb 21 2024", "Judgment AFFIRMED."),
    )
    assert _rows(payload, 73_400_017).disposition is None
    assert docket_disposition_signals(["Petition filed.", "Judgment AFFIRMED."]) == [None, None]


def test_the_historical_loader_and_the_live_resolver_agree_on_a_direct_appeal_exit() -> None:
    payload = _appeal(
        ("Nov 22 2017", "Statement as to jurisdiction filed."),
        ("Jan 16 2018", "Appeal dismissed for want of jurisdiction."),
        ("Mar 28 2018", "JUDGMENT ISSUED."),
    )
    assert _payload_disposition(payload) == Disposition.dismissed
    assert _rows(payload, 73_400_018).disposition == Disposition.dismissed
    assert forward_leakage(payload, "scotus", "evt-petition-disposition") is not None
