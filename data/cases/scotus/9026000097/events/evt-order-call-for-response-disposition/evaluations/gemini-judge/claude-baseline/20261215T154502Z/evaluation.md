# Evaluation of `claude-baseline`

## Outcome and Quantitative Summary

- **Stage / Event:** `cert` (`evt-order-call-for-response-disposition`, `moment: response-requested`)
- **Predicted vs. Actual Disposition:** Predicted `denied` (`probability`: `0.18`) against actual `denied` (`actual_granted`: `0`, resolved `2026-12-14`) → `correct = 1`, `brier_score = 0.0324`.
- **Base-Rate Reference:** Segment base-rate anchoring and Brier skill are computed and stamped by the harness as the stamped segment base rate. For qualitative grading of `claude-baseline`'s base-rate citations, `reasoning.md` was verified against the reconstructed historical statpack in force at prediction time (`uv run fedcourts statpack-at`, build `7bcde3b105cb`, `sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`), which differs from the later committed pack.

## Reasoning Quality (`0.76`)

`claude-baseline` produced a concise, statistically sound, and well-calibrated rationale (`P(grant) = 0.18`), though it left concrete vehicle evidence on the table by declining to inspect `appendix.txt`.

**Strengths:**
1. **Accurate base-rate and docket reading:** Verified against historical statpack build `7bcde3b105cb`, `claude-baseline` cited the exact `sal-v4` `baseline` reached band range across strictly prior Terms (OT2017–OT2025), properly excluded the censored OT2026 row, accurately counted all seven amicus entries docketed through August 20 (including the 14-state coalition), and noted why the paid `2+` amicus cut (`18.4%` granted + `4.5%` GVR in `7bcde3b105cb`) overlaps with band and Call-for-Response signals rather than multiplying independently.
2. **Proportional probability synthesis:** `claude-baseline` weighed the genuine upward signals (Call for Response after waiver, seven amici, Institute for Justice framing adjacent to *Espinoza* and *Carson*) against the central doctrinal obstacle (attempting to stretch Free Exercise indirect-coercion precedent to a substantive-due-process *Pierce* claim backed primarily by dated or state-court authorities) in a balanced manner (`0.18`).

**Limitations:**
1. **Omission of `appendix.txt`:** `claude-baseline` noted that `appendix.txt` was flagged truncated and explicitly relied solely on the petition's description of the First Circuit decision. Under the pipeline's appendix-provisioning rule (`documents.json`), court opinions are completed first before truncation, and `appendix.txt` carried the entire First Circuit opinion (App. 1a–34a) and District Court opinion (App. 35a–52a). By skipping `appendix.txt`, `claude-baseline` missed two major vehicle defects highlighted by the First Circuit (and later central to the Brief in Opposition): (a) Massachusetts did not withhold special-education services, instead offering them free at a public school or neutral site (`603 C.M.R. § 28.03(1)(e)`), and (b) both courts below agreed with the State that `M.G.L. c. 71B` created no baseline state-law entitlement to on-site private-school delivery in the first place.
2. **Surface-level split critique:** The asserted five-court split was discounted in a single sentence without examining the underlying cases (*Traverse City*, *Matthews*, and the public-school employee patronage cases).

## Predicted reasoning (`0.80`)

`claude-baseline`'s `predicted_reasoning.md` was clear, well-organized, and accurate across all resolved procedural and dispositive claims:
- **Central borne-out claims:** It correctly forecast (1) denial as the likelier disposition, (2) redistribution after the Brief in Opposition and reply with **"a straight denial at the first post-response conference"** explicitly identified as the modal single path (actual `distribution_count: 2`, redistributed November 24, 2026 for the December 11 conference and denied straightaway on December 14), (3) no CVSG (`cvsg_date: null`), and (4) no separate writing as the modal denial outcome (`noted_dissent_from_denial: false`, while flagging Thomas, Alito, and Gorsuch as a 22% secondary possibility).
- **Unresolved conditional claims:** Its forecast that a grant would proceed via plenary review on the single question presented (or a slight burden/scrutiny reformulation) was untested given the denial.
- **Calibration against anchors:** Naming a straight denial at the first post-response conference as the modal single path showed strong procedural judgment. The grade sits at `0.80` rather than higher due to mild dual-path hedging on relists ("I expect at least one relist beyond that first post-response conference if the Court is seriously considering it; a straight denial at the first post-response conference is the modal single path") and a minor timing underestimate ("a late-October or November conference", overlooking routine BIO deadline extensions that placed the conference on December 11).

## Leakage Audit

- **Mode:** `forward` (`created_at: 2026-10-29T17:05:58Z`, resolved `2026-12-14`).
- **Audit findings:** Clean (`retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`). All 13 captured calls in `retrieval_log.json` (`result_capture_coverage: 1.0`) were local reads of provisioned artifacts/statpack plus two general corpus queries, executed nearly seven weeks before the petition was decided.
