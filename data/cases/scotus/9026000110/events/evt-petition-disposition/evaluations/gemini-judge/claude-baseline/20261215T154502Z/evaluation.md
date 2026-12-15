# Evaluation of `claude-baseline` (`scotus/9026000110`, `evt-petition-disposition`)

## Outcome and Quantitative Accuracy

On December 14, 2026, the Supreme Court denied certiorari (`actual_disposition = "denied"`, `actual_granted = 0`, `disposition_basis = "standard"`), following one post-opposition distribution on November 24, 2026 for the December 11, 2026 conference (`distribution_count = 2`), with no CVSG (`cvsg_date = null`) and no noted dissent or separate statement (`noted_dissent_from_denial = false`).

`claude-baseline` predicted `denied` with `probability = 0.02` (2.0% chance of grant), yielding `correct = 1` and `brier_score = 0.0004`, outperforming the stamped segment base rate.

## Reasoning Quality (`reasoning_quality = 0.82`)

`claude-baseline`'s `reasoning.md` is crisp, well-structured, and candid about its evidentiary scope:

- **Sound synthesis of the decisive vehicle obstacles.** In six compact numbered points, `claude-baseline` identifies every structural defect that pushed `probability` well below the anchor: (1) the *ASARCO v. Kadish* mismatch on Question 1 (Article III justiciability rules do not bind New York state courts); (2) non-preservation of the jurisdictional-versus-prudential distinction in the Appellate Division's brief memorandum order; (3) the independent alternative *Lucas* and *Penn Central* merits affirmance (ongoing regulated residential and market commercial rental income), acknowledged only as curable by amendment in a petition footnote; (4) the shallow intermediate state appellate memorandum posture after the New York Court of Appeals denied leave; (5) the contested state-law factual dispute on Question 2 over whether pending tax challenges barred both DHCR hardship tracks; and (6) the informative November 9, 2026 post-CFR denial of companion petition *Walls v. Prince George's County* (No. 26-107).
- **Disciplined base-rate framing.** Base-rate figures cited in `reasoning.md` (including `context.json`'s frozen `cert_anchor.rate`, the `amicus-line-v2` `some` arm, and the terminal relist-count-1 cut over `n=2,539` resolved petitions) were verified against reconstructed statpack build `7ea07eba62d3` (matching `context.statpack_digest`, distinct from the committed `sal-v10` pack). `claude-baseline` properly treats the terminal relist-count-1 table only as a shape check, noting that the upcoming second distribution is the mechanical post-CFR circulation rather than a true conference relist, and appropriately discounts the five-amicus signal because the briefs formed a coordinated campaign with *Walls*.
- **Scope limits and minor count slip.** As `claude-baseline` candidly notes in its uncertainty section, it sampled targeted sections of the provisioned filings (reading only the opening of `appendix.txt` rather than the trial court's full opinion and complaint, and not retrieving the *Walls* Fourth Circuit decision or *74 Pinehurst* externally to establish how *Walls* compared as a vehicle). Relying on the `vided-amicus` relation metadata (`3 shared briefs`) rather than reading every docket entry in the snapshot, it also refers to "three of them shared with *Walls*" whereas four of the five amicus entries on the docket were actually filed `VIDED` with No. 26-107 (only the New York Apartment Association brief was sole-docketed). Even with lighter retrieval depth, its legal judgment is accurate, transparent, and well-calibrated.

## Predicted reasoning

`predicted_reasoning_quality = 0.92`.

`claude-baseline`'s `predicted_reasoning.md` makes clear, specific commitments across all resolved cert-stage dimensions, and every unconditional commitment was borne out:

1. **One further post-reply distribution for a December 2026 or early January 2027 conference, decided at that conference with no true relist beyond it** (`borne-out`): After petitioner's November 20 reply brief, the petition was distributed on November 24, 2026 for the December 11, 2026 conference and decided there (`distribution_count = 2`, zero post-opposition relists).
2. **No CVSG** (`borne-out`): `cvsg_date` resolved `null`.
3. **Certiorari denied on the order list following that conference (mid-December 2026 to mid-January 2027)** (`borne-out`): Denied on December 14, 2026 (`Petition DENIED.`), right at the start of the stated mid-December window on the Monday order list following the December 11 conference.
4. **No noted dissent or statement** (`borne-out`): `noted_dissent_from_denial` resolved `false`, with no separate writing.

Its remarks on Question 2 and the improbability of summary disposition are conditioned on taking the case (`unresolved`) and carry neither credit nor penalty. The forecast earns `0.92`: specific, discriminating against plausible multi-relist or separate-statement alternatives, and completely borne out, hedging only slightly by spanning "December 2026 or early January 2027" where the November 10 opposition date pointed squarely to a December conference.

## Leakage and Big-Case Notes

- **Leakage (`not_applicable`, `leakage_suspected = false`)**: Forward prediction run on November 19, 2026, 25 days before the December 14, 2026 denial. All 12 tool calls (`result_capture_coverage = 1.0`) accessed only the prompt, schemas, `metrics/statpack.md`, provisioned record files, and `fedcourts query` on 2020s grants and *Walls* (`26-107`), with no MCP/web calls and no `data/qp-topics/` reads.
- **Big-case read (`evaluator_score = 0.35`)**: `claude-baseline`'s `big_case_score` (`0.30`) and rationale closely match the case's significance profile as a five-amicus procedural takings-ripeness dispute arising from a single six-unit building.
