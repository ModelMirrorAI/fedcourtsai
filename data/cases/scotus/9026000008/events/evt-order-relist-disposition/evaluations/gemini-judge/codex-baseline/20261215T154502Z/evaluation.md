# Evaluation — `codex-baseline` (`scotus/9026000008`, `evt-order-relist-disposition`)

## Outcome and Quantitative Scoring

- **Stage / moment:** `cert` (`moment: relist`, `opened_at: 2026-12-07`).
- **Resolved outcome (`outcome.json`):** `actual_disposition = "denied"`, `actual_granted = 0`, `resolved_at = "2026-12-14"`, `noted_dissent_from_denial = false`, `signals.distribution_count = 4`, `signals.cvsg_date = null`.
- **Candidate forecast:** `predicted_disposition = "denied"`, `granted = 0`, `probability = 0.42`.
- **Scores:** `correct = 1` (`"denied"` against `"denied"`), `brier_score = (0.42 - 0)^2 = 0.1764`. Because `probability = 0.42` remained above the stamped segment base rate even while calling `"denied"`, the prediction got the label right at a modest skill penalty relative to that baseline (the exact `segment_base_rate`, `base_rate_basis`, and `brier_skill_score` are stamped by the harness).

## Rationale Review (`reasoning_quality = 0.79`)

`codex-baseline`'s `reasoning.md` is the cleanest, most factually disciplined analysis in this cell — completely faithful to the December 7 docket snapshot, the cert briefs, and the prediction-time statpack (`17af8b835a9e`, verified via `fedcourts statpack-at`), with transparent reporting of what external lookups did and did not show — held back chiefly by over-crediting the likelihood of a *Mirabelli* GVR.

**What `reasoning.md` got right:**

1. **Complete factual fidelity across the docket, briefs, and statpack:** `codex-baseline` accurately parsed all four distributions in `2026-12-07.json` (noting explicitly that the November 6 conference was rescheduled before it met, leaving two post-conference relists after November 13 and December 4 into the December 11 conference), accurately cited the 17 amicus briefs (including West Virginia and 11 other States), accurately read the pre-OT2026 `sal-v10` `high`-band rows from prediction-time statpack build `17af8b835a9e`, and candidly noted that its CourtListener opinion-text lookup on *Mirabelli* returned no body so it relied on the parties' consistent descriptions in the briefs rather than inventing details.
2. **Sound doctrinal and vehicle decomposition:** `codex-baseline` clearly separated plenary review from a narrower remand and explained why plenary review of either Question Presented was improbable: MCPS had already revised its parent-communication guidelines after *Mirabelli v. Bonta*, 607 U.S. 492 (2026), reinstated Polk's substitute-teaching eligibility, and offered a pronoun accommodation; Polk had never argued a *Barnette*-style exception to *Employment Division v. Smith* in the Fourth Circuit; the appeal arrived in an interlocutory 28 U.S.C. § 1292(a)(1) / pendent Rule 12(b)(6) posture while Polk's Title VII accommodation count remained viable in district court; and Judge Wilkinson's dissent on *Garcetti v. Ceballos* did not reflect a mature K–12 circuit split (*Meriwether* arose in higher education under *Garcetti*'s academic-scholarship reservation, whereas K–12 decisions including *Dolce*, *Mayer*, *Evans-Marshall*, and *Johnson* favored school-district authority).

**Where `reasoning.md` fell short:**

1. **Over-generous *Mirabelli* GVR allowance (`~25%` of its `42%` total grant probability):** `codex-baseline` treated Respondents' single-sentence footnote fallback (`BIO 13 n.2`, noting that if the Court thought the Free Exercise claim warranted reevaluation under *Mirabelli* a remand would be appropriate) as supporting roughly a one-in-four chance of a GVR. Because *Mirabelli* had expressly *denied* emergency stay relief to the teacher subclass while granting relief only to parents — and because MCPS had already repealed the parent-communication bar — a *Mirabelli* GVR for a non-parent substitute teacher had weak doctrinal traction. Had `codex-baseline` searched CourtListener's opinions index for `"Mirabelli v. Bonta"` `607 U.S. 492` (rather than stopping after corpus/cluster `11314411` returned empty text), reading the per curiam disposition directly would likely have reinforced a sharper downward adjustment below `0.42`.

## Predicted reasoning

**Grade: `predicted_reasoning_quality = 0.72`.**

`codex-baseline`'s `predicted_reasoning.md` is concise, direct, and notably discriminating: alone among the three candidates, it predicted **both** that the Court would deny certiorari **and** that the denial would carry **no separate writing**:

1. **Core disposition (denial of certiorari, leaving the Fourth Circuit's affirmance intact while the Title VII claim remains in district court) — `borne-out`:** The Court denied certiorari on December 14, 2026 (`actual_disposition = "denied"`, `actual_granted = 0`).
2. **No separate writing accompanying denial (*"A denial will most likely carry no separate writing"*, putting a noted dissent or statement at `39%` given denial) — `borne-out`:** Against the common post-relist heuristic that drew other forecasts toward predicting a published dissent from denial, `codex-baseline` committed to a silent denial, which matched the Court's bare `Petition DENIED.` order (`noted_dissent_from_denial = false`, `votes = []`).
3. **One further distribution after the December 11 conference (`60%` chance of at least one more distribution) — `not-borne-out`:** The Court denied the petition immediately out of the December 11 conference on the December 14, 2026 order list without a fifth distribution (`signals.distribution_count = 4`).
4. **No CVSG (`2%`) — `borne-out`:** No invitation to the Solicitor General issued (`signals.cvsg_date = null`).
5. **Conditional grant route (*Mirabelli* per curiam GVR likelier than plenary review or summary reversal if granted) — `unresolved`:** Untested because certiorari was denied.

With the central disposition, the discriminating silent-denial call, and no-CVSG all borne out — and only the secondary procedural call expecting one more relist after December 11 missing — the forecast document lands just below the `0.75` anchor at `0.72`.

## Leakage and Big-Case Notes

- **Leakage (`leakage_suspected = false`, `mode = "forward"`):** `codex-baseline` ran live on December 7, 2026 (`run_id = 20261207T170731Z`), seven days before the December 14 denial order. All 35 calls in `retrieval_log.json` (`result_capture_coverage = 0.3429`) inspect provisioned inputs, pre-resolution corpus priors, and CourtListener records for *Mirabelli* while No. 26-8 was open; no post-resolution or outcome-revealing material existed or was accessed.
- **Independent `big_case` read (`0.56`):** A plenary ruling addressing *Smith* and *Garcetti* for K–12 teacher pronoun and parent-communication policies would have affected public school districts nationwide (drawing 17 amicus briefs including 12 States over Judge Wilkinson's dissent), though *Mirabelli*'s prior parent-notification ruling, MCPS's subsequent policy revision and accommodation offer, and the Court's silent denial limit the case's realized significance.
