# Evaluation of `codex-baseline` — *Tedford's Tenancy, LLC v. City of New York* (`scotus/9026000110`, `evt-order-call-for-response-disposition`)

## Outcome and Quantitative Summary

- **Predicted:** `denied` (`granted = 0`, `probability = 0.12`)
- **Actual:** `denied` on December 14, 2026 (`actual_granted = 0`, `distribution_count = 2`, `cvsg_date = null`, `noted_dissent_from_denial = false`)
- **Quantitative scores:** `correct = 1`, `brier_score = 0.0144`, `segment_base_rate = 0.051737122557726466` (`risk_set`, frozen `sal-v8` `baseline` anchor from statpack build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede`), `brier_skill_score = -4.3797`

`codex-baseline` made the right disposition call (`denied`), though assigning `0.12` grant probability—more than double the `5.17%` `baseline` risk-set anchor—produced negative Brier skill when the petition was denied cleanly off its first post-response conference.

## Reasoning Quality (`0.78`)

Base-rate citations were checked against historical statpack build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, reconstructed via `fedcourts statpack-at`), which was in force when `codex-baseline` ran on November 19, 2026 (prior to the later `sal-v10` refresh currently checked out).

**What `codex-baseline` got right:**
1. **Accurate base-rate and record grounding:** `codex-baseline` quoted both the frozen `sal-v8` `baseline` risk-set rate (`5.17%`) and the historical `statpack.md` marginal grant-family rate for paid petitions ending with `2+` cert-stage amicus briefs (`22.7%` across `1,453` resolved petitions) accurately, while explicitly explaining why that marginal slice is upward-confounded by federal petitioners, CVSGs, and relisted cases.
2. **Faithful reading of the state-court opinions and petition:** Every factual assertion in `reasoning.md` matches `petition.txt` and `appendix.txt`. `codex-baseline` identified the Appellate Division's express alternative merits holding under *Lucas* and *Penn Central* (App. 2a–3a: the owner still collects regulated residential and unregulated commercial rent, retains a reversionary interest, acquired the property in 2006 long after the 1969 Rent Stabilization Law was enacted, and faces a public-purpose regulatory scheme). It also scrutinized petitioner's footnote 15 response (`Pet. 13 n.15`, invoking *Steel Co.*) and spotted the decisive doctrinal flaw: *Steel Co.* is an Article III federal-court constraint that does not bind New York state courts of general jurisdiction.
3. **Sound doctrinal synthesis on QP1, QP2, and *74 Pinehurst*:** `codex-baseline` accurately recognized that *Pakdel* did not treat final-decision ripeness as a hard jurisdictional bar, that an Article III framing fits poorly on review of a state court, and that Justice Thomas's 2024 statement respecting the denial of certiorari in *74 Pinehurst LLC v. New York* targeted pleading issues in physical-occupation challenges to eviction restrictions rather than pure economic-loss regulatory-takings ripeness.

**Where the analysis fell short:**
1. **Under-weighting a textbook alternative-merits vehicle bar:** Having identified that the First Department independently affirmed dismissal on the *Lucas* and *Penn Central* merits—and that petitioner did not even challenge that merits ruling in its Questions Presented—`codex-baseline` still lifted its grant probability from `5.17%` to `12%` (`9.5%` plenary grant plus `2.5%` summary order). When a state intermediate appellate court affirms dismissal on an independent, unchallenged substantive ground that a ripeness reversal would not disturb, five cert-stage amicus briefs and a routine pre-BIO call for a response rarely push grant odds above the `baseline` risk-set rate.
2. **Missed preservation defect and companion docket signal:** `codex-baseline` did not note that Tedford never preserved the jurisdictional-versus-prudential distinction in the New York courts, nor did it inspect the vided amicus companion visible on the provisioned docket snapshot (`26-107`, *Walls v. Prince George's County*), which had already been denied after a CFR on November 9, 2026.

## Predicted Reasoning (`0.92`)

`predicted_reasoning.md` is crisp, direct, and unhedged on every observable feature of the Court's action:
- **Central claims borne out:** It committed to a straight certiorari denial without a noted dissent or separate statement, predicted why Justice Thomas would decline to write separately here (economic-loss rent-cap ripeness rather than physical eviction restrictions), forecast no CVSG, and called the exact procedural trajectory once respondents answered—one post-BIO distribution (`distribution_count = 2` total) followed by immediate denial off that first post-response conference without an extra relist.
- **Unresolved conditional branch:** Its concise second paragraph sketching what a hypothetical grant would look like (narrowed or reframed around Question 2 under *Pakdel* for plenary briefing rather than a summary order) was never tested because certiorari was denied, and carries neither credit nor penalty.
- **Minor detail:** It referenced the initial October 9 response deadline without noting the routine BIO extension that moved the post-BIO distribution to November 25 / December 11 conference, though its core structural commitment ("one more distribution after the brief in opposition arrives and a denial on the first post-response conference") held exactly.

## Leakage Assessment

- **Mode:** `forward` (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`).
- The prediction ran on `2026-11-19` while the petition remained pending before the Court (resolved `2026-12-14`). Inspection of `retrieval_log.json` confirms all shell, corpus, and CourtListener calls targeted provisioned inputs and historical takings cases, with no post-resolution material.
