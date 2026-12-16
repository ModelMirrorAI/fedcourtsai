# Evaluation: gemini-baseline, Tedford's Tenancy, LLC v. City of New York (No. 26-110)

This is a cert-stage cell: the disposition of the petition, forecast after the Court called for a response. The Court denied the petition on December 14, 2026, with no noted dissent or statement, after one further distribution (for the December 11 conference) and no CVSG.

## Result and reasoning

The prediction called a denial at 9%, and the Court denied. The label is right (`correct` 1) and the Brier score is 0.0081.

`reasoning_quality` 0.5. The legal analysis is the most detailed of the three and much of it is good. It sees that QP1's jurisdictional-versus-prudential framing sits awkwardly in a case from a state court not bound by Article III, that the label did no work below, that the petitioner never applied for any form of relief, and that the amicus count reflects a two-petition campaign rather than five independent endorsements. Those are sound reasons to mark a called-for response back down, and the path from roughly 14–16% to 9% is stated.

Two things cost it. First, the statpack figures it quotes do not match the build it was placed against. I rebuilt that build with `statpack-at` (7ea07eba62d3). The rationale cites the two-plus amicus bucket at 17.5% over 1,248 resolved with 2,718 rows unknown; the build shows 22.7% over 1,453 with one unknown row. It cites zero briefs at 6.3% (n=504) against the build's 3.7% (n=11,188), a CVSG rate of 36.8% on 144 against 35.5% on 166, and an "(other / state)" row at 7.1% (n=674) and CA2 at 9.9% (n=362) that I could not find in the build at all. The "98 grants out of 1,923" behind the band rate does not appear either. The two frozen figures it took from its context (5.17% and 16.33%) are right, and the final number leans on those, so the damage to the forecast is limited. But a rationale that presents a run of precise counts that are not in its source cannot be trusted on its other specifics.

Second, some of those other specifics are beyond what I can check and carry warning signs. The *Walls* decision below is cited as "2026 WL ____" with a slip-opinion footnote, and the log records only that the searches ran, not what they returned. I gave no credit for the *Walls* comparison or the *GHP Management* and *First Choice* characterisations, and did not count them as errors.

The rationale also rests on the September 10 snapshot alone, though it ran after the brief in opposition was filed and after the companion was decided. It kept a 2% hold-and-GVR tail for *Walls* that a corpus lookup would have removed.

The segment base rate and the skill score are stamped by the harness; I wrote neither. No votes are scored at this stage, and the cell declares no semantic claims.

## Predicted reasoning

`predicted_reasoning_quality` 0.6. I treated five claims as central: denial, a further distribution, one to two relists beyond it, no CVSG, and a silent denial as the modal result. Four held. The one that failed is the document's most specific procedural call: it told the reader to expect one to two relists while chambers examined the case alongside *Walls*, and the Court denied at the first conference after the response. That is a secondary claim, on the path rather than the disposition, so the grade sits between the generic and the mostly-borne-out anchors. The remaining content repeats the claim probabilities or is conditional on a grant (QP2 only, the summary-route split), and the conditional parts went ungraded.

## Leakage

Log mode forward; prediction created 2026-11-19, event resolved 2026-12-14. Retrieval was the provisioned record, the statpack, corpus rows for other dockets (22-1130, 22-1095, 22-1170, 24-781, 24-435) and CourtListener searches and opinion reads on Walls, 74 Pinehurst, GHP Management and related cases, plus an opinion search on this case's caption. Every call is outcome_only, so no result was seen; graded on the queries, none targets this petition's disposition, and the prose treats the case as open and never mentions the brief in opposition or the denial. Graded `not_applicable`; `leakage_suspected` false.

## Stakes

My own read is 0.3. Paid petition from a New York intermediate appellate court raising takings final-decision ripeness (jurisdictional vs prudential; futility of an unsought hardship application) against the rent-stabilization backdrop. Five cert-stage amicus briefs, mostly shared with a companion petition, and a called-for response show organised interest, but the judgment rested on an alternative merits holding and the Court denied on 2026-12-14 at the first post-response conference with no noted dissent or statement. Doctrinally interesting had it been granted; as resolved, modest stakes beyond the parties.
