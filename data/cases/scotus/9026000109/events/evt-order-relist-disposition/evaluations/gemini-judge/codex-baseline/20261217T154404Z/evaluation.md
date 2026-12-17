# Evaluation — `codex-baseline` (`scotus/9026000109` / `evt-order-relist-disposition`)

## Outcome and Quantitative Summary

On December 16, 2026, following the December 11, 2026 conference (`distribution_count: 2`), the Supreme Court granted certiorari in No. 26-109, granted certiorari in the Solicitor General's companion petition in No. 26-96, consolidated the two cases, and allotted one hour of oral argument (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`, `disposition_basis: "standard"`).

`codex-baseline` predicted `predicted_disposition: "granted"` with `probability: 0.67`, scoring `correct: 1` and `brier_score: 0.1089`, beating a naive forecast at the stamped segment base rate while trailing the better-calibrated higher probabilities in the cohort. Because this is a cert-stage cell, `vote_accuracy` is omitted, and the harness stamps `segment_base_rate`, `base_rate_basis`, `brier_skill_score`, and `claim_scores`.

## Reasoning Quality (`reasoning.md` — `0.80`)

`codex-baseline`'s `reasoning.md` showed crisp primary-source verification on the two external questions that mattered most, paired with a notable statistical misreading on relist counts and overly cautious final calibration:

- **Strong Primary-Source Retrieval**: `codex-baseline` pulled the Solicitor General's petition and November 3, 2026 reply brief in companion No. 26-96 directly from `supremecourt.gov` and inspected both `S. 4784` and engrossed `H.R. 8800` on `govinfo.gov`. Checking both chambers' NDAA bills allowed `codex-baseline` to uncover a high-value detail: only the reported Senate bill (`S. 4784 § 1091(b)`) carried the Blackrock Land Exchange ratification language, while the House-passed NDAA (`H.R. 8800`) omitted it, meaning mootness depended on a Senate-only provision surviving an unreleased conference text. It also verified the Solicitor General's explicit request to grant Simplot's petition alongside Interior's and the SG's fallback *Munsingwear* vacatur request.
- **Verified Statpack Anchors, Plus One Conditional-Probability Fallacy**: Reconstructing the placed statpack build (`17af8b835a9e` via `fedcourts statpack-at`) confirms `codex-baseline` accurately quoted the `elevated`, `federal`, `relist_bucket`, and `cert_amicus` rates. However, `codex-baseline` then asserted that *"the modal granted petition in the modern pool has three distributions (`relist_bucket` 2, 41.6% total grant vs 13.6% at one relist)"* to justify a `62%` chance of another relist. That confuses `P(grant | relist_bucket)` with the distribution of `relist_bucket` among granted petitions: in `17af8b835a9e`, `relist_bucket = 1` (`n=2,530`, `8.3%` plenary / `13.6%` total grant) contains roughly `210` plenary grants (`344` total grants), substantially more than `relist_bucket = 2` (`n=498`, `28.5%` plenary / `41.6%` total grant, roughly `142` plenary / `207` total grants). One relist (`distribution_count = 2`), not two relists, is the modal relist count among relisted grants.
- **Cautious Synthesis and Lighter Merits Depth**: Despite establishing that the SG urged granting *both* petitions and that the House NDAA lacked the ratification rider, `codex-baseline` pulled its headline probability down to `0.67` on the interlocutory § 1292(b) posture and alternative district-court holdings, and treated the substantive statutory-interpretation merits (such as the D.C. Circuit tension and the historical 1926 Act repeal) more cursorily than a full doctrinal treatment would.

## Predicted Reasoning (`predicted_reasoning.md` — `0.72`)

`codex-baseline`'s concise forecast document committed clearly to four testable claims, getting the main disposition, consolidation, and route calls right while missing an explicit procedural commitment on a January relist:

1. **Grant and Joint Merits Hearing With No. 26-96 (`borne-out`)**: Correctly forecast that the Court would grant Simplot's petition and hear it together with Interior's petition in No. 26-96 rather than holding or denying it.
2. **One More Distribution in January for Congressional Action (`not-borne-out`)**: Committed directly to a third distribution (*"I expect one more distribution, likely in January, to allow time for Congress to act on the proposed ratification of the exchange"*). Instead, the Court acted directly out of the December 11 conference (`distribution_count: 2`), granting certiorari on December 16, 2026 with no further distribution.
3. **Question Scope Leaving Out Appraisal and Environmental Issues (`borne-out`)**: Correctly forecast that plenary review would stay focused on whether FLPMA authorizes exchanging the ceded lands despite the 1900 Act's disposal methods, leaving the appraisal and NEPA issues to the lower courts (though the Court simply granted both petitions unqualifiedly rather than drafting a separate Court-framed Fort Hall question in its order).
4. **Full Briefing and Argument Route (`borne-out`)**: Correctly forecast plenary briefing and oral argument rather than summary disposition.

Under the rubric anchor at `0.75` (*"The central claims are specific and mostly borne out; one secondary claim failed, or one central claim held only in part"*), `codex-baseline` sits just below `0.75` at `0.72`: its core grant, consolidation, and plenary-route calls held, while its explicit prediction of a third January distribution failed and the prose was comparatively brief.

## Big-Case Assessment (`0.55`)

Independently assessed from the case record and realized plenary grant, this case scores `0.55`. Consolidating a Solicitor General petition with a major private counterparty's petition over BLM's FLPMA exchange authority across ceded former reservation lands carries substantial western public-lands, Indian-law, and domestic phosphate-supply stakes across roughly two dozen comparable historic disposal statutes, while sitting well below landmark constitutional or nationwide structural blockbusters.

## Leakage Assessment

`record/context.json` records `mode: "forward"`. The prediction ran on December 7, 2026 (`run_id: 20261207T170731Z`), nine days before the December 16, 2026 grant order. Inspection of `retrieval_log.json` confirms every lookup occurred on December 7, 2026 against pre-decision companion filings in No. 26-96 and public congressional bill files on `govinfo.gov`. `retrieved_outcome_material` is `false`, `influenced_prediction` is `"not_applicable"`, and `leakage_suspected` is `false`.
