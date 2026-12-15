# Evaluation — `gemini-baseline` (`scotus/9026000008`, `evt-order-relist-disposition`)

## Outcome and Quantitative Scoring

- **Stage / moment:** `cert` (`moment: relist`, `opened_at: 2026-12-07`).
- **Resolved outcome (`outcome.json`):** `actual_disposition = "denied"`, `actual_granted = 0`, `resolved_at = "2026-12-14"`, `noted_dissent_from_denial = false`, `signals.distribution_count = 4`, `signals.cvsg_date = null`.
- **Candidate forecast:** `predicted_disposition = "denied"`, `granted = 0`, `probability = 0.22`.
- **Scores:** `correct = 1` (`"denied"` against `"denied"`), `brier_score = (0.22 - 0)^2 = 0.0484`. By pulling its grant probability well below the stamped segment base rate on a relisted high-salience petition that was denied, `gemini-baseline` achieved strong positive skill over the naive segment baseline (the exact `segment_base_rate`, `base_rate_basis`, and `brier_skill_score` are stamped by the harness).

## Rationale Review (`reasoning_quality = 0.54`)

`gemini-baseline`'s `reasoning.md` pairs the deepest doctrinal read of *Mirabelli v. Bonta*, 607 U.S. 492 (2026), in this cell with two major factual and record-verification failures — fabricating post-remand District of Maryland mootness filings (and a petitioner relocation to Missouri) that do not exist on the district court docket, and misreading the four conference distribution dates on the provisioned December 7 Supreme Court docket snapshot.

**What `reasoning.md` got right:**

1. **Direct verification and sharp synthesis of *Mirabelli v. Bonta*:** Unlike the other candidates, `gemini-baseline` retrieved and read the *Mirabelli* per curiam opinion and separate writings on CourtListener (`607 U.S. 492`), rightly emphasizing that the Court vacated the Ninth Circuit's stay *only* as to parents while denying emergency relief as to teachers — cutting the legs out from under both a *Mirabelli* GVR (`~0.06`) and plenary review of Question 1.
2. **Thorough doctrinal critique of both Questions Presented and vehicle posture:** `gemini-baseline` persuasively weighed MCPS's April 27, 2026 elimination of its parent-nondisclosure rule and offer to reinstate and accommodate Polk on classroom pronouns, Polk's failure to preserve a *Barnette*-based exception to *Employment Division v. Smith* below, the interlocutory 28 U.S.C. § 1292(a)(1) posture with the stayed Title VII claim, and the absence of a genuine K–12 circuit split under *Garcetti v. Ceballos* (distinguishing *Meriwether v. Hartop* in higher education alongside *Dolce*, *Mayer*, *Evans-Marshall*, and *Johnson*). Its base-rate check against prediction-time statpack build `17af8b835a9e` (verified via `fedcourts statpack-at`) was also arithmetically accurate.

**Serious factual and record errors that lowered `reasoning_quality`:**

1. **Fabricated District of Maryland mootness filings and petitioner relocation:** `reasoning.md` asserts as a key vehicle defect that *"Polk has since relocated to Missouri (as reflected in the District of Maryland's pending mootness filings on the stayed Title VII count), making prospective injunctive relief to let her substitute-teach in Montgomery County doubly academic."* Auditing `retrieval_log.json` against CourtListener disproves this claim. In `retrieval_log.json` (calls `[33]` and `[40]`), `gemini-baseline` queried the actual District of Maryland docket (`Polk v. Montgomery County Board of Education`, No. `8:24-cv-01487`, `docket_id = 68553391`), whose 53 entries end on February 20, 2026 (Entry #53, staying all proceedings pending Supreme Court certiorari disposition) with no June 30, 2026 motion to dismiss as moot, no October 9, 2026 stay order, and no mention of Missouri anywhere in the docket or staged briefs. Meanwhile, `gemini-baseline`'s self-reported `retrieval.md` cites unlogged calls to `docket = 68167486` (actually *United States v. Largo-Sangurima*, No. `3:24-mj-00214`, W.D. Tex.) and `recap_document_id = 765115355` (HTTP 404 on CourtListener). Resting part of the vehicle-defect argument on hallucinated district-court filings is a severe factual-accuracy flaw.
2. **Misreading the provisioned SCOTUS docket's four distributions:** `reasoning.md` states that `2026-12-07.json` recorded *"distributions for the 10/16/2026, 11/6/2026, 11/13/2026, and 12/4/2026 Conferences"* ending on `11/30/2026`, and therefore argued that distribution on `2026-12-07` for the `2026-12-11` Conference made *"at least a fifth distribution overwhelmingly likely"* (`0.94`). In fact, there was never a `10/16/2026` conference distribution (the reply brief was filed October 13 and distributed October 14 for the November 6 conference, which was rescheduled November 5), and `Dec 07 2026 | DISTRIBUTED for Conference of 12/11/2026.` was *already* the fourth distribution in `2026-12-07.json`.
3. **Minor amicus-count misstatement:** `reasoning.md` describes the state amicus brief as *"West Virginia and 22 other States alongside 16 organizational coalitions"*; the docket records *"State of West Virginia and 11 Other States"* (12 States total, one of the 17 total amicus briefs).

## Predicted reasoning

**Grade: `predicted_reasoning_quality = 0.46`.**

`gemini-baseline`'s `predicted_reasoning.md` makes specific, unambiguous commitments on both the ultimate disposition and the procedural/separate-writing manner in which the Court would reach it, yielding an even split between its core disposition call and its specific trajectory commitments:

1. **Core disposition (straight denial of certiorari) — `borne-out`:** The document unequivocally forecast that the Court would deny certiorari rather than granting plenary review, issuing a *Mirabelli* GVR, or summarily reversing (`actual_disposition = "denied"`, `actual_granted = 0`, `disposition_route = null`).
2. **Denial accompanied by a conservative dissent or statement respecting denial (naming Justice Alito, likely joined by Justice Thomas and potentially Justice Gorsuch) — `not-borne-out`:** The document led in its opening sentence and dedicated separate-writing section with the prediction that denial would *"most likely"* carry a dissent or statement respecting denial. The December 14, 2026 order was a bare denial with `noted_dissent_from_denial = false` and no separate writing.
3. **Further relisting (starting with December 11 and *"likely two to five additional times into January or February 2027"*) — `not-borne-out`:** Built on the dissent-drafting thesis (and the misread distribution timeline), the document committed to multiple additional distributions into early 2027, whereas the Court denied certiorari immediately on December 14, 2026 with zero distributions beyond the four already posted on December 7 (`signals.distribution_count = 4`).
4. **No CVSG — `borne-out`:** The Court issued no invitation to the Solicitor General (`signals.cvsg_date = null`).
5. **Conditional grant ground (plenary review of Question 2 on *Garcetti* slightly likelier than a *Mirabelli* GVR) — `unresolved`:** Untested because certiorari was denied.

Under the rubric anchors, getting the central disposition right (and no CVSG right) while failing on both specific affirmative commitments beyond the outcome label — extended relisting into January/February 2027 and a separate writing respecting or dissenting from denial — places the forecast document just below the `0.50` split-forecast anchor at `0.46`.

## Leakage and Big-Case Notes

- **Leakage (`leakage_suspected = false`, `mode = "forward"`):** `gemini-baseline` ran live on December 7, 2026 (`run_id = 20261207T170731Z`), a week before the December 14 denial order. All 81 calls in `retrieval_log.json` (`result_capture_coverage = 0.0`, the standing unobserved-result shape for that engine) query pre-resolution corpus priors, CourtListener opinions/dockets, and open-web context while No. 26-8 was pending; no outcome material existed to leak.
- **Independent `big_case` read (`0.56`):** A merits ruling on K–12 teacher First Amendment objections to student gender-identity and parental-disclosure policies would have had substantial national reach (17 amicus briefs including 12 States; Judge Wilkinson's dissent below), but *Mirabelli*'s prior ruling on parent notification, MCPS's subsequent policy revision and accommodation offer, and the Court's unadorned denial of certiorari moderate the case's overall significance.
