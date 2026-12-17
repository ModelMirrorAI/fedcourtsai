# Evaluation — claude-baseline — scotus/9026000109 / evt-order-relist-disposition

**Outcome.** Cert-stage cell (moment: relist). On December 16, 2026 the Court granted the petition, granted the companion petition in No. 26-96, and consolidated the two with one hour for argument (`actual_disposition: granted`, route `plenary`, no CVSG, two distributions in all).

**Scores.** Predicted `granted` at P = 0.80 → `correct` = 1, `brier_score` = 0.0400. The segment base rate, skill score and claim scores are the harness's and are left unset; no votes are scored on a cert cell and no semantic set is declared.

## Reasoning (`reasoning_quality` = 0.75)

The call (granted, P=0.80) was right and was the best-calibrated of the three against the outcome. The reasoning is short and well-ordered: anchors first, then the reasons to depart from them — the SG's petition from the same judgment relisted to the same conference, a genuine post-conference relist under the Court's relist-then-grant practice, the divided panel and en banc dissents, the governors' and industry amici — then the reasons not to go higher, including the BIO's vehicle points and a sized (about one in ten) risk that the Court grants 26-96 alone and holds this petition. It is candid about what it did not do: it skimmed the appendix, did not verify the claimed conflict against the D.C. Circuit opinions, and used no retrieval beyond the provisioned record. That candour is to its credit, but the gaps are real: the legal analysis of the question presented is thin, the split is reported rather than assessed, and it never noticed the pending legislative-ratification issue that the brief in opposition and the SG's reply both raise — an omission that happened not to matter. Good judgment on the signals that mattered, lighter on the law: 0.75.

## Predicted reasoning (`predicted_reasoning_quality` = 0.95)

Central claims: grant and consolidation with 26-96, timing (the order following the December 11 conference or a miscellaneous order), no further relist, no CVSG and plenary route, and the question taken as framed. Every one of these is a commitment a reader could have been wrong about, and every one held: both petitions were granted and consolidated for argument on December 16, straight out of the December 11 conference with no further distribution, without a CVSG, on plenary review, with no change to the question. The document also named the grant-26-96-only alternative as the less likely path, which did not occur. The denial-branch and merits content is conditional or not yet resolved and earns nothing either way. The only reservation is that the no-further-relist call was put at about two in three rather than flatly. Specific and borne out: 0.95.

## Leakage

Forward cell, predicted on 2026-12-07, nine days before the event resolved. Forward cell: prediction created 2026-12-07, event resolved 2026-12-16. Log (9 calls, all captured) shows only provisioned-file reads, the statpack, and one corpus query for the open companion row 26-96; no web or CourtListener retrieval. No sign of this petition's disposition surfacing as already decided; the reasoning treats the outcome as open. Graded `not_applicable`; `leakage_suspected` = false.

## Big case

My own read is 0.55: a statutory public-lands and Indian-law question with reach across other cession statutes and real stakes for the Tribes, the agency and a domestic phosphate producer, backed by an SG petition and state and industry amici, but statute-specific rather than a nationwide constitutional question.
