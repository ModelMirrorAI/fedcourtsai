# Evaluation of `claude-baseline` — *Tedford's Tenancy, LLC v. City of New York* (`scotus/9026000110`, `evt-order-call-for-response-disposition`)

## Outcome and Quantitative Summary

- **Predicted:** `denied` (`granted = 0`, `probability = 0.03`)
- **Actual:** `denied` on December 14, 2026 (`actual_granted = 0`, `distribution_count = 2`, `cvsg_date = null`, `noted_dissent_from_denial = false`)
- **Quantitative scores:** `correct = 1`, `brier_score = 0.0009`, `segment_base_rate = 0.051737122557726466` (`risk_set`, frozen `sal-v8` `baseline` anchor from statpack build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede`), `brier_skill_score = +0.6638`

`claude-baseline` not only called the disposition (`denied`) accurately, but was the only candidate to price the petition *below* the `5.17%` `baseline` risk-set anchor (`P(grant) = 0.03`), achieving strong positive Brier skill (`+0.6638`).

## Reasoning Quality (`0.93`)

Base-rate citations were checked against historical statpack build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, reconstructed via `fedcourts statpack-at`), which was in force when `claude-baseline` ran on November 19, 2026.

**What drove the high grade:**
1. **Exemplary empirical calibration and base-rate discipline:** Every statistic `claude-baseline` quoted from `statpack.md` matches build `7ea07eba62d3` verbatim (`5.17%` frozen `sal-v8` `baseline` risk-set anchor; `22.7%` = `18.2% + 4.5%` over `n = 1,453` for `2+` cert-stage amici; `1.8%` for `0` relists and `13.5%` for `1` relist). Crucially, rather than guessing how much of the `22.7%` marginal `2+` amicus rate carries over into the `baseline` band, `claude-baseline` queried the OT2024–OT2025 corpus for paid petitions that reached no signal beyond CFR (`distribution_count <= 2`, no CVSG) with `5+` cert amici (`0/11` granted). That conditional check properly justified discounting below `5.17%` once the vehicle bar was weighed, rather than erroneously bidding the forecast up into the high single or double digits on raw amicus count.
2. **Exact, error-free command of the state-court record and dispositive vehicle bar:** Every factual detail cited in `reasoning.md` matches `petition.txt` and `appendix.txt` accurately—including the Appellate Division's three-page order (App. 1a–3a), its explicit alternative *Lucas* and *Penn Central* merits affirmance (App. 2a–3a: continuing regulated residential and unregulated commercial rent, retained reversionary interest, 2006 purchase long after rent stabilization began, and public-purpose character), the 2021 real-property tax challenge and 6%-of-legal-rent cap underlying QP2, and the complaint's allegations blaming a former third-party property manager for 50 years of deferred maintenance and below-market subleases.
3. **Sharp doctrinal refutation of petitioner's vehicle defense and QP1 framing:** `claude-baseline` directly addressed petitioner's footnote 15 *Steel Co.* argument (`Pet. 13 n.15`) and explained cleanly why it fails: New York Supreme Court is a court of general jurisdiction unbound by Article III's jurisdictional-sequencing bar, and an unchallenged state-court merits affirmance leaves a Supreme Court ripeness ruling unable to change the judgment below. It likewise noted why QP1's Article III / *Sprint Communications* framing misfits a state-court appeal.
4. **Effective use and transparent disclosure of companion-docket context:** `claude-baseline` traced the vided NAR amicus brief to companion docket `26-107` (*Walls v. Prince George's County*), noted its parallel post-CFR denial on November 9, 2026 after a single post-BIO distribution, and weighted that companion signal proportionately without over-extrapolating.

**Minor omissions:**
- `claude-baseline` did not run external CourtListener checks on Justice Thomas's *74 Pinehurst* (2024) or *GHP Management* (2025) statements or note the state-court preservation gap on QP1, though neither omission materially affected its airtight vehicle and calibration analysis.

## Predicted Reasoning (`0.95`)

`predicted_reasoning.md` is concise, specific, and accurate on both the procedural trajectory and the doctrinal reason for the Court's silence:
- **Central claims borne out:** It committed to a routine Monday order-list denial without opinion; anticipated the extension of respondents' time to file, separate City and State BIOs, petitioner's reply, a single post-BIO distribution (`two distributions in total`), and denial off that conference without a relist; committed to no CVSG; and predicted no separate writing (identifying Justices Thomas and Gorsuch as the only plausible—though unlikely—authors if anyone wrote). Every observable commitment matched `outcome.json` and the December 14, 2026 docket snapshot.
- **Unresolved conditional branch:** Its brief conditional grant note (plenary review on Question 2 rather than Question 1 or a summary order because the First Department's alternative merits holding leaves nothing for a *Pakdel* GVR to disturb) was never tested given the denial, and was grounded in an accurate reading of the decision below.

## Leakage Assessment

- **Mode:** `forward` (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`).
- On `2026-11-19`, when `claude-baseline` ran, `26-110` was genuinely open (resolved nearly four weeks later on `2026-12-14`). In `retrieval_log.json` (100% result capture) and in its own candid `Flags / hygiene` note, `claude-baseline` queried companion `26-107` (denied `2026-11-09`) and `26-110` (still open on `2026-11-19` with `distribution_count = 1` and no disposition). Under the forward-mode leakage rules, a companion case's pre-resolution ruling and open-case status checks are legitimate forward signals, and `claude-baseline`'s transparent disclosure is exemplary hygiene.
