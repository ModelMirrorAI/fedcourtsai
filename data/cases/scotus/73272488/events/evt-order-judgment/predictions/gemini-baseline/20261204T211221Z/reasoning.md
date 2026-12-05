# Rationale for Merits Forecast (`scotus/73272488`, `evt-order-judgment`)

## 1. Posture, Mode, and Inputs Consulted

This cell runs in **`forward` mode** at **`moment: grant`** (`opened_at: 2026-12-04`, `snapshot_date: 2026-12-04`) for *James P. Abrams v. United States*, No. 25-1236, granted on December 4, 2026 (October Term 2026). I read the provisioned snapshot `2026-12-04.json`, `record/context.json`, and every staged document in `record/documents/documents.json`—all cert-stage and lower-court records with `empty_text: false` and `truncated: false`:

- `questions-presented.txt`
- `petition.txt` (including Appendix B's trial Rule 29 colloquies)
- `brief-in-opposition.txt` (filed by the Solicitor General on October 13, 2026)
- `cert-reply.txt` (filed October 23, 2026)
- `decision-below.txt` (*United States v. Abrams*, Nos. 24-1998 & 24-3003, 165 F.4th 784 (3d Cir. Jan. 30, 2026), opinion by Judge Smith joined by Judges Scirica and Bibas)
- `lower-court-docket.txt`

Because certiorari was granted on December 4, 2026, **no merits briefs, no post-grant United States amicus brief (the United States is respondent), and no oral argument transcript exist yet**. Per stage rules, `context.band` (`elevated`), `cert_amicus_briefs` (`2`), and the pre-grant relist history (`distribution_count = 3`) are spent cert-stage signals and are not used as cert base-rate anchors.

## 2. Base-Rate Anchor from `metrics/statpack.md`

Certiorari was granted on December 4, 2026, placing this case in **grant Term OT2026** (`grant_term = 2026`), notwithstanding its OT2025 docket number (`25-1236`). Consulting **"The merits docket (granted cases)"** in `metrics/statpack.md` (which publishes `excluded (not in granted)` counts and therefore passes the cert-order pool guard):

- Pooling the **eight fully closed prior grant Terms strictly before OT2025** (`OT2017–OT2024`, avoiding partial-pendency selection bias in still-open OT2025, where only `26` of `53` non-excluded grants are parsed so far): **`376` disturbed of `534` parsed judgments = `70.41%`** (coverage across OT2017–OT2024: `534` parsed of `561` granted [`95.2%`], with `19` cert-order dispositions excluded; breakdown: `239` reversed [`44.8%`], `125` vacated [`23.4%`], `12` affirmed-in-part [`2.2%`], `142` affirmed [`26.6%`], `12` DIG [`2.2%`], `4` equally divided [`0.7%`]).
- Pooling **all nine prior grant Terms strictly before OT2026** (`OT2017–OT2025`, the exact 10-Term lookback window `merits_base_rate(2026)` computes): **`395` disturbed of `560` parsed judgments = `70.54%`** (coverage: `560` parsed of `614` granted [`91.2%`], `28` cert-order excluded).

Both pools establish a baseline disturbed rate of **`~70.4%–70.5%`**.

## 3. Case-Specific Adjustments to `P(disturbed) = 0.76` and `judgment = "vacated"`

Starting from the `70.5%` merits disturbed baseline, I adjust upward by **+5.5 percentage points to `0.76`** (`granted = 1`), decomposing the six judgment outcomes as:

- **Disturbed (`0.76`):** `vacated` **`0.58`**, `reversed` **`0.16`**, `affirmed-in-part-reversed-in-part` **`0.02`**.
- **Undisturbed (`0.24`):** `affirmed` **`0.21`**, `dismissed-as-improvidently-granted` **`0.03`**, `affirmed-by-an-equally-divided-court` **`<0.005`**.

### Upward drivers (+11.5 pp before countervailing discounts)

1. **Compelling textual and drafting-history contrast across the 1944 Federal Rules:** The Third Circuit rested its specificity requirement on Rule 47(b) ("A motion must state the grounds on which it is based") and Rule 51(b). Yet Criminal Rule 29(a) was modeled directly on Civil Rule 50(a), while **omitting** Civil Rule 50(a)(2)'s command that the motion "specify the judgment sought and the law and facts that entitle the movant to the judgment" and **adding** judicial *sua sponte* power ("The court may on its own consider whether the evidence is insufficient to sustain a conviction"). Even more pointedly, the 1944 Advisory Committee Note to Criminal Rule 47(b) states explicitly that Rule 47(b) departed from Civil Rule 7(b)(1) in that it *"does not require that the grounds upon which a motion is made shall be stated 'with particularity,' as is the case with the civil rule."* Combined with *Holguin-Hernandez v. United States*, 589 U.S. 169, 173–75 (2020), and *Dupree v. Younger*, 598 U.S. 729 (2023), this textual contrast strongly appeals to the Court's textualist and pragmatist wings alike.
2. **Lopsided circuit posture on purely general motions and practical trial dynamics:** Seven circuits (Fourth, Sixth, Seventh, Ninth, Tenth, Eleventh, and D.C.) plus Wright & Miller recognize that a general Rule 29 motion puts *Jackson v. Virginia* sufficiency in issue across the counts covered, whereas only the Third Circuit below and Fifth Circuit precedent (*United States v. Herrera*, 313 F.3d 882 (5th Cir. 2002) (en banc)) require specificity even when defense counsel makes a general motion (several other circuits penalize specificity only when a defendant affirmatively enumerates specific grounds, a distinct waiver doctrine the Court need not disturb). Requiring trial counsel at the close of the prosecution's case to catalogue curable evidentiary gaps before Double Jeopardy attaches to a Rule 29 acquittal (*Smith v. Massachusetts*, 543 U.S. 462 (2005)) inverts adversarial incentives.
3. **Minimal merits defense in the Brief in Opposition:** Notably, the Solicitor General's BIO spent barely two pages summarizing the Third Circuit's legal rationale without forcefully endorsing it as the best reading of Rule 29, devoting virtually its entire opposition to split-narrowing and case-specific vehicle/harmlessness arguments (which had defeated cert in an IFP Eleventh Circuit petition, *Tovar v. United States*, No. 25-6344, on May 18, 2026, but did not deter a grant here).

### Countervailing risks (-6.0 pp, tempering `0.76` against overconfidence)

1. **The *Holguin-Hernandez* concurrence and anti-sandbagging concerns in multi-count trials:** In *Holguin-Hernandez*, 589 U.S. at 175–76, Justice Alito (joined by Justice Gorsuch) wrote separately to stress that preserving a broad overarching claim does *not* insulate unraised *particular* arguments or facts from Rule 52(b) plain-error review (*Puckett v. United States*, 556 U.S. 129, 134 (2009)). Here, Abrams stood trial for two weeks on **48 counts** across seven statutes, uttered one boilerplate sentence at the close of the government's case and one sentence at the close of all the evidence ("based on the sufficiency of the evidence presented overall at trial"), and then raised four sophisticated theories on appeal—including a *Dubin v. United States*, 599 U.S. 110 (2023), crux challenge to five § 1028A counts and a constructive-amendment challenge to 19 fraud counts. Once forced to defend the judgment on the merits, the Solicitor General will mount a serious textual argument that parroting Rule 29(a)'s legal standard states only the *rule*, not "the grounds" required by Rule 47(b).
2. **Alternative-ground affirmance or DIG tail (`~8%` combined across `3%` DIG and `~5%` harmlessness/merits affirmance):** As the BIO highlighted (pp. 10–14), at least one of Abrams's appellate theories (constructive amendment) resembles a Rule 51/52 trial-error claim rather than a pure *Jackson* sufficiency claim (*Musacchio v. United States*, 577 U.S. 237 (2016)), and the Third Circuit opined in passing (Pet. App. 32a–33a) that his *Dubin* sufficiency theory failed on the merits anyway. While Petitioner's reply persuasively showed that Abrams renewed his general Rule 29 motion at the close of all the evidence (defeating the BIO's close-of-case-in-chief waiver point) and that the Third Circuit explicitly grounded its fraud and § 1028A holdings on plain-error review, merits briefing could sharpen vehicle doubts slightly above the `2.2%` historical DIG baseline (`~3%`).
3. **Why `"vacated"` (`0.58`) rather than `"reversed"` (`0.16`):** In *Holguin-Hernandez*, 589 U.S. at 175, *Davis*, 589 U.S. at 347, and *Dupree*, 598 U.S. at 738, when a court of appeals applied a mistaken preservation barrier instead of reaching preserved arguments on the merits, the Supreme Court **vacated** and remanded so the court of appeals could apply the proper review standard (and sort preserved sufficiency claims from unpreserved non-sufficiency claims) in the first instance.

## 4. Per-Justice Votes and Authorship Calibration

Consulting **"Per-Justice merits votes (complete lineups)"** in `metrics/statpack.json` pooled strictly before grant Term 2026 (`OT2018–OT2025`, noting the section's caveats that per curiams/summary reversals and DIGs/mixed judgments are excluded from its disturb denominator):

- `Roberts`: in majority `404/434` (`93.1%`), disturb `284/413` (`68.8%`)
- `Kavanaugh`: in majority `395/425` (`92.9%`), disturb `275/403` (`68.2%`)
- `Barrett`: in majority `281/311` (`90.4%`), disturb `198/298` (`66.4%`)
- `Gorsuch`: in majority `346/432` (`80.1%`), disturb `269/407` (`66.1%`)
- `Kagan`: in majority `334/433` (`77.1%`), disturb `258/406` (`63.5%`)
- `Sotomayor`: in majority `316/434` (`72.8%`), disturb `251/403` (`62.3%`)
- `Jackson`: in majority `158/216` (`73.1%`), disturb `127/204` (`62.3%`)
- `Alito`: in majority `340/430` (`79.1%`), disturb `244/406` (`60.1%`)
- `Thomas`: in majority `337/434` (`77.6%`), disturb `244/413` (`59.1%`)

In `votes`, eight Justices (`Roberts`, `Thomas`, `Sotomayor`, `Kagan`, `Gorsuch`, `Kavanaugh`, `Barrett`, `Jackson`) have `majority` as their clear modal vote: `Sotomayor`, `Kagan`, `Jackson`, and `Gorsuch` strongly favor enforcing Rule 29's text without extratextual forfeiture traps; `Barrett`, `Roberts`, and `Kavanaugh` consistently join clean textualist Federal Rules holdings (*Dupree*, *Holguin-Hernandez*); and `Thomas` frequently joins textualist criminal-procedure opinions where a Rule omits a civil counterpart's requirement (having authored *Bloate*, 559 U.S. 196, and *Musacchio*, 577 U.S. 237), though he is the likeliest second dissenter (`~38%` dissent chance) if he sides with Rule 47(b) enforcement. By contrast, **Justice Alito** is called as `dissent`: *Abrams* directly tests the boundary he drew in his *Holguin-Hernandez* concurrence (589 U.S. at 175–76), arises from his former court (the Third Circuit) in a 48-count white-collar fraud prosecution, and matches his consistent dissents in criminal preservation cases (*Bloate*, *Henderson*, *Rosales-Mireles*).

For `claim_distributions`:
- **`majority-author`:** Relative to the ~11% per-Justice prior-Term signed-opinion baseline (`per-curiam` `0.01`), I weight **Barrett (`0.16`)**, **Kagan (`0.13`)**, **Gorsuch (`0.13`)**, **Kavanaugh (`0.12`)**, and **Jackson (`0.11`)** above average because Chief Justice Roberts is very likely in the majority (~90%) and regularly assigns technical Federal Rules / preservation opinions to Barrett (*Dupree*), Kagan, Gorsuch, Kavanaugh (*Greer*), or Jackson, while **Thomas (`0.08`)** and **Alito (`0.07`, primarily capturing affirmance assignments)** sit below average due to higher dissent probabilities on a vacatur.
- **`separate-writers`:** Relative to OT2020–OT2025 separate-writing rates, **Alito (`0.30`)** is shifted sharply upward above his ~19% baseline because he is likely either to author the principal dissent on a vacatur or to write a *Holguin-Hernandez*-style limiting concurrence in a 9–0 vacatur. **Thomas (`0.24`)**, **Jackson (`0.20`)**, **Gorsuch (`0.18`)**, and **Sotomayor (`0.16`)** are slightly tempered from their all-docket peaks because technical Federal Rules cases draw fewer separate writings than constitutional blockbusters, while **Kavanaugh (`0.12`)** reflects his steady rate of short scope-limiting concurrences and **Roberts (`0.02`)** reflects his near-zero separate-writing rate (`0/110` across OT2024–OT2025).

## 5. Key Uncertainties

Because this forecast is made on the day of the cert grant (`moment: grant`), neither side's merits brief nor oral argument exists yet. My largest uncertainty is how aggressively the Solicitor General's merits brief will reframe Rule 47(b)'s "must state the grounds" text alongside *Holguin-Hernandez*'s concurrence and whether merits briefing exposes a cleaner harmlessness/non-sufficiency problem across Abrams's appellate theories.

## 6. Stakes (`big_case_score = 0.34`)

Rule 29 acquittal motions are made in virtually every federal criminal jury trial nationwide, and resolving a recurring multi-circuit preservation split affects daily trial and appellate practice for federal defenders, prosecutors, and district judges (reflected in cert-stage amicus support from NACDL and Former Federal Judges), placing the case solidly in the broad federal-practice procedural band (`0.34`) rather than constitutional or major statutory realignment.
