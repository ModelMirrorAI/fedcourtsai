# Evaluation: gemini-baseline, scotus/9026000199, evt-order-relist-disposition

Cert-stage cell (relist moment). Outcome: certiorari **granted** on 2026-12-11 by the plenary route, consolidated with No. 26-201, one hour of argument.

## Scores

- Predicted `granted` at P = 0.89; actual `granted`. `correct` = 1, `brier_score` = 0.0121.
- `vote_accuracy` omitted (cert stage). The segment base rate, skill score and claim scores are the harness's and are left unset.
- `reasoning_quality` = 0.82; `predicted_reasoning_quality` = 0.95.

## Reasoning

The most thorough of the rationales. It reads the decision below, all three opposition briefs and the appendix orders, and extracts facts the outcome later made relevant: that the respondents agree this case is a better vehicle than Oklahoma, and that the Horsemen urged this petition's neutral question over the government's wording. It finds apt comparators for a private co-petitioner beside the Solicitor General (Nos. 24-422 and 23-236) and decomposes both the grant mass and the non-grant paths explicitly. Weaknesses hold it below the others. The headline 0.89 was the least well calibrated of the reads on a record it itself describes as carrying nearly every grant marker, and the 4.5% cluster-wide denial path is hard to square with a court of appeals facially invalidating a statute while the Solicitor General petitions. The `relist-increment` of 0.44 conflicts with its own forecast document, which says to expect no further relists. Borrowing the `federal` band's grant rate as "the more realistic structural starting point" for a private-caption petition is a reasonable intuition but mixes populations without saying what that does to the anchor. Several figures carry more precision than their basis supports (a 42% dissent rate in a cluster-wide denial, a three-way split of the grant mass to three decimals).

I did not independently re-derive the base-rate figures the candidate quotes against the statpack build it was placed on; nothing in the grade turns on them, and none is marked wrong.

## Predicted reasoning

The most specific forecast of the three, and its specifics held. It committed without qualification to a grant out of the December 11 conference with no further relist, to consolidation with No. 26-201, to one hour of argument, and to the consolidated question being No. 26-199's own formulation rather than the government's. The Dec 11 order does exactly that, down to limiting the grant in No. 26-201 to this petition's question and allotting one hour. The call on which wording would govern is discriminating content a competent reader could have got wrong. The holds of No. 25-1325 and the cross-petitions cannot be settled on the staged record, and the conditional merits ground (reversal on Salerno and FTC-oversight reasoning) is unresolved because the case has not been decided; the denial-conditional section never came into play. Grade 0.95.

Checked against the outcome and the docket's Dec 11 2026 order entry in the staged snapshot only.

## Leakage

Log mode is forward; the prediction was written 2026-12-07 and the event resolved 2026-12-11. No call carries a retrieved_doc_date on or after resolution, no query or cited document resolves this petition, and the reasoning treats the petition as pending before the 12/11 conference. Result capture coverage is 0.0 (all calls outcome_only), so calls are graded on their queries: local record reads, corpus lookups of prior and companion dockets (24A287, 24-433, 24-429, 24-422, 23-236, 25-1325), and CourtListener reads of FCC v. Consumers' Research (2025) and Oklahoma v. United States (6th Cir. 2025), all pre-existing authorities. No web search. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.75. A court of appeals twice held an Act of Congress's enforcement scheme facially unconstitutional on private-nondelegation grounds, in an acknowledged post-GVR conflict with the Sixth Circuit; the Solicitor General petitioned in parallel and the Court granted and consolidated. Doctrinal reach extends to other private self-regulatory bodies, but the directly regulated industry is narrow.
