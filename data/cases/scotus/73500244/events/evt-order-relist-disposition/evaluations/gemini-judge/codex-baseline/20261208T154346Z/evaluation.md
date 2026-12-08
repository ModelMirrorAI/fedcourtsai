# Evaluation of `codex-baseline` (`scotus/73500244` — `evt-order-relist-disposition`)

## Outcome and Quantitative Summary

- **Predicted disposition / probability:** `denied` (`P(grant) = 0.44`, `granted = 0`)
- **Actual outcome:** `denied` (`actual_granted = 0`, `resolved_at = 2026-12-07`, `noted_dissent_from_denial = true`, `distribution_count = 4`)
- **Scores:** `correct = 1`, `brier_score = 0.1936`, `reasoning_quality = 0.91`, `predicted_reasoning_quality = 0.68`

## Analysis of `reasoning.md` (`reasoning_quality = 0.91`)

`codex-baseline` produced the strongest, most disciplined legal and statistical analysis in this cell, verifying primary authorities directly and accurately reading every staged document without a single factual or citation error.

**What held up well:**
- **Statistical discipline and historical statpack verification:** Rebuilding historical statpack build `ca0c9e1a49e292692bdc5b092cd9f868561169b8` via `fedcourts statpack-at` (rather than the newer committed `metrics/statpack.md`) confirms that every figure `codex-baseline` cited—across the prior-Term `sal-v8` high-band rows, the terminal relist buckets (`1`, `2`, `3+`), the CVSG table, and the `2+` amicus-brief cut—matches the build in force at prediction time. More importantly, `codex-baseline` properly anchored on the stamped segment base rate and explicitly explained why terminal relist, CVSG, and amicus tables represent overlapping marginal cross-checks rather than independent likelihood multipliers or forward transition rates.
- **Primary-source verification of the central split issue:** Rather than relying solely on the advocates' competing characterizations, `codex-baseline` retrieved and read *United States v. Chavarria*, 140 F.4th 1257 (10th Cir. 2025), via CourtListener (`opinion_id = 11071905`). It verified that pages 19–20 and 22–23 of the slip opinion expressly distinguished automobiles from the generic undefined "motor vehicle" charged in Chavarria's indictment and limited the Tenth Circuit's holding accordingly. That primary-source check substantiated why the Solicitor General's narrow-split argument (BIO 10–12) gave the Court a principled basis to deny certiorari in *Brown* (where the indictment expressly alleged a Toyota Sequoia) and await a square conflict.
- **Thorough, accurate reading of the staged record:** `codex-baseline` accurately checked preservation across the petition, opposition, reply, and appendix (pp. 2a–4a, confirming both the statutory and Commerce Clause claims were decided below under *United States v. Bryan*, 159 F.4th 1274 (11th Cir. 2025), while distinguishing the government's narrower waiver objection to the "dominant use" framing). It even caught and reconciled the metadata discrepancy between `lower-court-docket.txt` and Appendix C (`appendix.txt`, p. 20a, the February 24, 2026 Eleventh Circuit order denying panel and en banc rehearing with no poll requested).
- **Procedural trajectory:** `codex-baseline` recognized that the baseline already contained three distributions (two repeat distributions) and reasoned that one further conference distribution was more likely than not (`0.60`), while identifying Justices Thomas and Gorsuch as the leading potential authors of a separate writing on denial.

**Minor limitations:**
- When its unstructured web search for companion *McMichael v. United States*, No. 25-7371, did not yield usable displayed content, `codex-baseline` did not follow up with a structured `fedcourts query --court scotus --docket-number 25-7371` lookup (which would have shown *McMichael*'s October 19, 2026 denial), though it transparently disclosed not knowing *McMichael*'s later status rather than guessing.
- Its `0.44` grant probability gave slightly heavy upward weight to the repeat distributions relative to *Chavarria*'s explicit automobile reservation and the unpublished decision below, though its directional call (`denied`) was right.

## Predicted reasoning (`predicted_reasoning_quality = 0.68`)

`codex-baseline`'s `predicted_reasoning.md` sits cleanly between the `0.50` and `0.75` anchors:
- **Central claims borne out:** It led clearly with denial of certiorari (`Petition DENIED` on December 7, 2026) and made a specific, non-trivial procedural call expecting **one further distribution** beyond the three-distribution baseline (`60%` probability of at least one further distribution, with no CVSG)—which matched the realized procedural path (`Nov 30 2026` distribution for the `12/4/2026` conference, `distribution_count = 4`) to the exact count.
- **Secondary claim missed on modal lean:** On the secondary separate-writing claim, `codex-baseline` predicted that the likeliest denial order would contain no explanation or separate writing (`35%` conditional probability of a dissent or statement), ranking Justice Thomas first and Justice Gorsuch second if one appeared. In the event, the denial order carried a `Statement of Justice Gorsuch respecting the denial of certiorari` (`noted_dissent_from_denial = true`), matching its second-ranked candidate author against its modal preference for silence.
- **Unresolved claims:** Its substantive explanation for non-intervention (*Chavarria*'s narrow motor-vehicle holding leaving room to distinguish Brown's identified Toyota) cannot be confirmed or refuted from the unexplained denial order (and Justice Gorsuch's detached statement PDF is not staged in `record/`), and its conditional-on-grant forecasts were untested.

Getting both the disposition and the exact fourth-distribution procedural path right, with only the secondary silent-vs-statement modal lean going the other way (while naming Gorsuch #2), warrants `0.68`.

## Leakage check

`codex-baseline`'s `retrieval_log.json` records `mode: "forward"` across `39` logged tool calls executed between `2026-11-09T22:05:11Z` and `2026-11-09T22:11:32Z`, 28 days before the December 7, 2026 denial order. Thirty-seven calls carry `result_capture = "captured"` and two `web-search` calls carry `result_capture = "unobserved"` (`result_capture_coverage = 0.9487`). Query inspection of the two unobserved `web-search` calls (`"United States v. Chavarria" "motor vehicles" "1201"` and `"25-7371" "McMichael" supremecourt`), the captured CourtListener MCP lookups of *Chavarria* (`opinion_id = 11071905`, decided June 16, 2025), and the captured `fedcourts query` call confirms that no call queried this case's disposition and no outcome existed at prediction time (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`).
