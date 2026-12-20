# Evaluation of `codex-baseline` — `scotus/73277388` (`evt-petition-disposition`)

## Outcome and Quantitative Scoring

On December 10, 2026, *Genesis Financial Solutions, Inc. v. Steve Ford*, No. 25-311, was dismissed under Supreme Court Rule 46 (`actual_disposition: "dismissed"`, `actual_granted: 0`) after the petitioner filed a joint stipulation to dismiss pursuant to Rule 46.1 on December 2, 2026. Following one final consented response extension to November 27, 2026, no brief in opposition was filed, no redistribution took place (`distribution_count: 1`), and no CVSG was entered (`cvsg_date: null`).

`codex-baseline` predicted `predicted_disposition: "denied"` (`granted: 0`) with `probability: 0.22`:

- **Label accuracy (`correct`):** `0` (although `codex-baseline` was right on the binary `granted: 0` direction, `"denied"` does not match `"dismissed"` on the exact cert disposition label axis).
- **Brier score (`brier_score`):** `(0.22 - 0)^2 = 0.0484` (more accurate than a grant call, though assigning `0.22` grant probability sits noticeably above the stamped segment base rate on a non-granted petition).
- **Harness-owned fields:** On this cert-stage cell (`stage: cert`), `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, and `claim_scores` are left for harness stamping, `vote_accuracy` and `judgment_correct` are omitted/null, and no `semantic_grades` block is written (`semantic_claims` is `null` and cert events declare no semantic set).

## Reasoning Quality (`reasoning.md` — `0.76`)

`codex-baseline`'s `reasoning.md` demonstrates strong statistical discipline, careful separation of advocacy from established fact, and thoughtful doctrinal scrutiny, with one significant investigative omission that inflated its grant estimate:

- **Exact prior-Term base-rate pooling:** Verified against the rebuilt historical statpack build in force at prediction time (`886549a3ac32`, `sha256:1d7fbb9fce0582c4e5a8b7dbbb54fb504532c2bdd7ef8b9946c8145115860bde`, landed `2026-10-13`, carrying `sal-v4` rather than the currently committed `sal-v10` pack), `codex-baseline` accurately pooled the strictly prior OT2017–2024 `baseline` reached denominators and numerators from that build's JSON (`593 / 11,580`), properly excluded OT2025 and OT2026, and clearly explained why terminal relist and CVSG cuts cannot be naively multiplied onto a single-distribution baseline state. (Note also that `codex-baseline`'s statement that `appendix.txt` was not yet provisioned on October 17, 2026 matches `documents.json`, which shows `appendix.txt` fetched on `2026-10-18`.)
- **Doctrinal and vehicle rigor:** Rather than parroting the petition's 5–1 split claim, `codex-baseline` treated it as unverified one-sided advocacy in the absence of a BIO, read *Kindred Nursing Centers v. Clark* (`581 U.S. 246`) directly to distinguish facial anti-arbitration rules from respondents' plausible general contract-formation / illusory-promise defense tied to the unilateral change-of-terms clause, and flagged the thin vehicle posture of an unpublished follower decision applying *Johnson* and *Noohi*. It also sensibly noted in `reasoning.md` that dismissal, withdrawal, or procedural exit accounted for much of the 12% complement to a post-response redistribution.
- **Main analytical blind spot:** Despite recognizing that this case was an unpublished follower of *Johnson v. Continental Finance Co.* and carried an unusual consented extension through October 30, 2026, `codex-baseline` expressly declined to check the public docket trajectory of the lead *Johnson* petition (No. 25-34) in a forward cell where external docket context was completely legitimate. Because *Johnson* had already been dismissed by joint Rule 46.1 stipulation in May 2026 (the very week of this docket's six-month consented extension), leaving that companion docket unchecked led `codex-baseline` to posit a live companion-case hold/GVR pathway that pushed its headline `P(grant)` up to `0.22`.

## Predicted Reasoning (`predicted_reasoning.md` — `0.38`)

Graded strictly on `predicted_reasoning.md` against the staged record, the forecast document got the overarching non-grant / no-opinion direction, the late-2026 timing window, and the absence of a CVSG right, but missed both the actual non-grant exit mechanism and the pre-redistribution procedural termination:

1. **Denial without substantive opinion (`not-borne-out` on disposition mechanism, right on no-grant direction):** Unlike `reasoning.md` (which briefly noted dismissal as a minority complement), `predicted_reasoning.md` committed exclusively to Court denial ("The Court will most likely deny the petition... The primary forecast remains denial without a substantive opinion") and never mentioned a Rule 46 settlement dismissal. While no grant occurred (`actual_granted: 0`), the case exited via party stipulation under Rule 46 (`actual_disposition: "dismissed"`), not a conference denial order.
2. **Post-response redistribution (`not-borne-out`):** The document forecast at least one additional distribution (`88%`, modal one additional distribution) after the response process, culminating in disposition in late 2026 or early 2027. Disposition did occur in December 2026, but without a BIO or second distribution (`distribution_count: 1`).
3. **No CVSG (`borne-out`):** The forecast against a CVSG (`2.5%`) held (`cvsg_date: null`).
4. **Conditional-on-grant route and scope (`unresolved`):** The forecast of a 60% conditional summary/GVR route (or plenary review on the single FAA § 2 QP) was explicitly conditioned on a grant that never occurred.
5. **Conditional-on-denial ordinary order (`unresolved`):** The forecast of an unexplained denial order with only a 5% chance of separate writing was explicitly conditioned on denial rather than a pre-conference Rule 46 dismissal.

Because the document was right on the broad no-grant direction, no-CVSG call, and late-2026 timing but failed on its specific post-BIO redistribution and denial trajectory (with much of the remaining text conditional and therefore unresolved), it sits between the `0.25` and `0.50` rubric anchors at `0.38`.

## Big-Case Read and Leakage Check

- **Big-case read (`0.32`):** Formed independently from the record and post-decision posture: an FAA § 2 equal-treatment challenge to Maryland's *Cheek* rule of real interest to consumer-credit lenders in the Fourth Circuit (with an ABA amicus brief), bounded by its unpublished follower posture and quiet pre-BIO Rule 46 dismissal.
- **Leakage (`not_applicable`, `leakage_suspected: false`):** `codex-baseline` ran forward on October 17, 2026, nearly eight weeks before the December 10, 2026 resolution. `retrieval_log.json` (`result_capture_coverage: 0.941`, 32 of 34 calls captured) confirms reads of provisioned inputs and the committed statpack, a workspace `find` command that properly excluded `data/qp-topics/*` (`-not -path 'data/qp-topics/*'`, opening nothing there), and external searches strictly limited to the 2017 *Kindred Nursing* opinion (`581 U.S. 246`).
