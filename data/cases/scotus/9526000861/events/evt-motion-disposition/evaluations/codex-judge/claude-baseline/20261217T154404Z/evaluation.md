# Russell v. Calder · 26A861 · claude-baseline

## Interim disposition

claude-baseline correctly predicted denial. The December 16 entry reads “Application (26A861) denied by Justice Kagan.” With `interim_granted` equal to 0, the 1% probability of relief gives a Brier score of 0.000100 (correct = 1).

The harness computes the interim baseline and Brier skill score. The prior application Terms in the statpack clear the 50-resolution minimum. Individual votes are unscored at this stage.

## Reasoning quality · 0.71

The rationale identifies a strong reason to expect denial. A nonprecedential decision applying Montana property law to one couple’s contributions offers little reason for four Justices to take the case. The analysis sensibly distinguishes a lawyer’s warning from a writ and identifies the question of further relief below under Rule 23.3. The private applicant comparison is relevant, though the table cannot establish how often represented parties account for grants.

The analysis stops short of testing Russell’s strongest arguments. She sought continued possession after title had transferred, reported that the equalization payment remained unpaid and challenged the process for removal separately from the division of property (application III.B–E and V.A). The award alone does little to answer the risk of displacement. The acknowledged partial reading also misses the strongest evidence against reversal. Montana described the opportunities to contest the trust theory, cross-examine witnesses and obtain a continuance (2026 MT 266N, ¶¶12, 16–19). Those details would support the low estimate more directly than the generalization about self-represented applicants.

## Predicted reasoning

**1.00** — The document commits to who will act, how the application will proceed and a narrow time window. All three predictions held. The 15 days from submission fall squarely within the two to three weeks forecast. The docket shows no response request, referral, amicus filing or accompanying explanation. It leaves the proposed rationale unresolved. The contingencies about renewal and hypothetical relief earn no weight in grading this disposition.

## Leakage

All eight forward calls were captured. Calls 4 and 6 read the staged record. The broad denial query in call 7 had no date limit, but neither the log nor the prose identifies this application among its results. The candidate acknowledges that action might already have occurred. The run and denial share a date, and the docket supplies no time of decision. There is no evidence the denial reached the forecast.
