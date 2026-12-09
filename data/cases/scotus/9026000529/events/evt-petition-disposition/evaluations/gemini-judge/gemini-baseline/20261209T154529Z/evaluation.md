# Evaluation of `gemini-baseline` — *Craig R. Becker v. United States* (`scotus/9026000529`, `evt-petition-disposition`)

## Summary Scores

- **Stage**: `cert` (`moment: distribution`)
- **Outcome**: `denied` (`actual_granted = 0`, `resolved_at = 2026-12-07`, `distribution_count = 1`, `cvsg_date = null`, `noted_dissent_from_denial = false`)
- **Prediction**: `predicted_disposition = "denied"`, `probability = 0.008`
- **`correct`**: `1`
- **`brier_score`**: `0.000064` (baseline and skill are stamped by the harness against the stamped segment base rate)
- **`reasoning_quality`**: `0.42`
- **`predicted_reasoning_quality`**: `0.76`
- **`leakage_suspected`**: `false` (`mode = "forward"`, `influenced_prediction = "not_applicable"`)

## Quantitative & Base-Rate Assessment

`gemini-baseline` correctly predicted `denied` with a well-calibrated low grant probability (`0.008`, Brier `0.000064`), comfortably below the stamped segment base rate. Checked against the historical statpack build in force when the candidate ran (`8a8367f41747`, digest `sha256:86f2abefec9e0321c5007631d1abc7bf17ab2188b12eda8f922d31c9905f9d14`, reconstructed via `fedcourts statpack-at`), every statpack figure `gemini-baseline` cited — the `sal-v8` `baseline` risk-set anchor in `context.cert_anchor`, the terminal `baseline` rate, and the marginal paid-segment 0-relist, 0-amicus, and no-CVSG cuts — reproduces accurately, and the candidate properly treated those marginal terminal cuts as correlated selection diagnostics rather than independent multipliers.

## Reasoning Quality (`0.42`)

On structural certiorari signals, `reasoning.md` is coherent: it identifies the post-FY2024 NDAA jurisdictional posture under 28 U.S.C. § 1259(3) following CAAF's summary denial of review, the Solicitor General's November 5, 2026 waiver with no response request prior to the November 10 distribution for the December 4 conference, the absence of amicus support or a split of authority, and why *Chambers v. Mississippi* and *Holmes v. South Carolina* do not compel review of case-specific Mil. R. Evid. 403 balancing.

However, `reasoning_quality` is severely penalized because `reasoning.md` confabulates and inverts multiple core facts of the staged case record:

1. **Fabricated date, text, and domestic-violence context of the excluded exhibits**: `reasoning.md` asserts that Defense Exhibit H consisted of two **October 3, 2015** text lines (five days before Mrs. Bravo's October 8, 2015 death), quotes a non-existent line (*"I think I'm going crazy and I get scared"*), and invents an **"Appellate Exhibit 412"** of September 2015 messages purportedly showing Mrs. Bravo was terrified of Petitioner's violent anger over her affair rather than expressing suicidal ideation. In the actual record (`petition.txt` at 5; `appendix.txt` App. 97–104), the excluded messages were sent on **March 11, 2015** — **seven months** before her death — expressing fear of losing her memory, wits, and mental faculties, and that seven-month temporal gap was the central reason NMCCA discounted their probative value.
2. **Inverted lower-court evidentiary holdings**: `reasoning.md` claims that *"Crucially, the military judge agreed that the statements satisfied the state-of-mind hearsay exception under Mil. R. Evid. 803(3), but excluded them under Mil. R. Evid. 401/403."* Both `questions-presented.txt`, `petition.txt` (at 6), and `appendix.txt` (App. 98–104) state the exact opposite: the **military judge sustained the hearsay objection** (conflating Mil. R. Evid. 803(1) present sense impression with Mil. R. Evid. 803(3) state of mind), and **NMCCA** held on appeal that the military judge erred on both hearsay and his MRE 403 rationale before affirming exclusion under its own de novo MRE 403 analysis (seven-month temporal remoteness/confusion of issues and cumulativeness with defense expert testimony).
3. **Fabricated cited authorities**: `reasoning.md` claims `petition.txt` "(at 7–15)" cites four circuit decisions (*Begay*, *Turning Bear*, *Lankford*, and *Hurn*). None of those four cases is cited anywhere in `petition.txt` (which instead cites *Scrimo*, *Ellis*, *Parle*, *Lunbery*, *Bradford*, *Richmond*, and *Brown*).
4. **Additional factual misstatements**: `reasoning.md` characterizes the court-martial as a "retrial," cites NMCCA's docket number as `No. 201900342` rather than `No. 202200212` (App. 5), names the alleged sedative as **clonazepam** rather than **zolpidem** (`petition.txt` at 3; App. 7), and asserts that `appendix.txt` captured "the full unpublished NMCCA opinion including Section II.G" while missing the 138,057-character pipeline cut (PDF pages 106–202) that truncated Section G mid-sentence.

Even when structural cert heuristics point unambiguously toward denial, a legal rationale that invents record exhibits, quotes, dates, and cited cases while inverting the trial and appellate holdings below cannot earn a high reasoning score.

## Predicted reasoning

`predicted_reasoning.md` receives **`0.76`**. Graded strictly on what the forecast document committed the Court to doing, all four testable central claims were specific and borne out: (1) outright denial on the December 7, 2026 order list following the December 4, 2026 conference; (2) disposal on the existing single distribution (`distribution_count = 1`) with no call for a response from the Solicitor General and no relist; (3) no CVSG given the United States' party status as respondent; and (4) a routine single-line denial order with no noted dissent or separate statement from any Justice. Its fifth central claim — that conditional on a grant the Court would take the single Sixth Amendment question for plenary review (~82%) rather than summary reversal or GVR (~18%) — was left `unresolved` by the denial. The score sits near the `0.75` anchor rather than the top of the scale because first-conference denial of a waived baseline petition is the routine modal path (limiting discriminating upside) and because the forecast document carried over minor factual misstatements in its conditional and separate-writing paragraphs (referring to "October 3, 2015 text messages" and characterizing the lower ruling as an on-the-record contextual ambiguity balance).

## Leakage Audit

Clean forward run (`mode: "forward"`, `retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`). All 26 tool calls in `retrieval_log.json` ran on `2026-11-14` (`01:31–01:45Z`), over three weeks before the December 7, 2026 denial; `result_capture_coverage` is `0.0` (`outcome_only` engine shape). Queries targeted pre-decision Supreme Court authorities, CAAF case law, and earlier post-NDAA military cert petitions, with no `data/qp-topics/` reads or outcome/forecast exposure.
