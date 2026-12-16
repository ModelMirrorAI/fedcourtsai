# Evaluation: codex-baseline, Tedford's Tenancy, LLC v. City of New York (No. 26-110)

This is a cert-stage cell: the disposition of the petition, forecast after the Court called for a response. The Court denied the petition on December 14, 2026, with no noted dissent or statement, after one further distribution (for the December 11 conference) and no CVSG.

## Result and reasoning

The prediction called a denial at 12%, and the Court denied. The label is right (`correct` 1) and the Brier score is 0.0144.

`reasoning_quality` 0.74. The rationale is short and disciplined. It starts from the frozen band rate and the amicus reference rate, and it explains why the amicus line overstates this petition: the briefs are counted through disposition and several are shared with a second petition. I rebuilt the statpack this candidate was placed against (`statpack-at`, build 7ea07eba62d3), and its quoted figures match that build: 1,453 resolved petitions with two or more briefs at 22.7% granted or GVR'd, and 166 against 13,638 for the CVSG cut. The case analysis picks out the decisive vehicle problem, the Appellate Division's unchallenged alternative holding that the complaint states no taking, and weighs it against the pleaded finality facts and *Pakdel*. It declines to infer a hold for *Walls* from shared briefs, which is the right caution.

What holds the grade down is the size of the number. Having named the alternative holding as the strongest reason to discount, the rationale still lands at more than twice the band rate, with no account of how much a called-for response is worth beyond "enough interest to hear the other side". The run also postdated the brief in opposition and the companion's disposition, and the rationale used neither; it worked from the September 10 snapshot it was given, which is within its contract but left signal unused.

The segment base rate and the skill score are stamped by the harness; I wrote neither. No votes are scored at this stage, and the cell declares no semantic claims.

## Predicted reasoning

`predicted_reasoning_quality` 0.9. The document is brief and commits. I treated four claims as central: denial, exactly one further distribution with denial at that conference, no separate writing, and no CVSG. All four held. The path call is the discriminating one, since a petition with a called-for response and five amicus briefs could have been relisted, and the document said it would not be. The stated October 9 response date moved by extension, which is a margin. The second paragraph (QP2 under *Pakdel*, plenary rather than summary) is conditional on a grant and went ungraded.

## Leakage

Log mode forward; prediction created 2026-11-19, event resolved 2026-12-14. Retrieval was the provisioned record, the statpack, corpus rows for Pakdel (20-1212) and 74 Pinehurst (22-1130), and CourtListener lookups for the Walls opinion below and the 2024 74 Pinehurst statement. No query reached this petition's own disposition, no retrieved_doc_date on or after 2026-12-14 (latest legible: 2024-02-20), and the reasoning treats the case as open. Many calls are unobserved; graded on their queries, none targets an outcome. Graded `not_applicable`; `leakage_suspected` false.

## Stakes

My own read is 0.3. Paid petition from a New York intermediate appellate court raising takings final-decision ripeness (jurisdictional vs prudential; futility of an unsought hardship application) against the rent-stabilization backdrop. Five cert-stage amicus briefs, mostly shared with a companion petition, and a called-for response show organised interest, but the judgment rested on an alternative merits holding and the Court denied on 2026-12-14 at the first post-response conference with no noted dissent or statement. Doctrinally interesting had it been granted; as resolved, modest stakes beyond the parties.
