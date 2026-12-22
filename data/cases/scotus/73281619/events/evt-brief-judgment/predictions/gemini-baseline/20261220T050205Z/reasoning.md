# Predictor Rationale (`reasoning.md`)

## 1. Cell Conditioning and Inputs Consulted

- **Cell & Mode**: `scotus/73281619`, `evt-brief-judgment` (`stage: merits`, `moment: briefed`, `mode: forward`, `cutoff: 2026-12-17`, `cut_kind: date`). Oral argument is scheduled for January 20, 2027, so no argument has occurred and no argument transcript exists.
- **Provisioned Record Read**:
  - Docket snapshot `record/snapshots/2026-12-17.json` (`input_snapshot: "2026-12-17.json"`), `record/context.json`, `record/similar-questions.json`, and `record/documents/documents.json`.
  - Provisioned merits and cert filings (all with `empty_text: false`): `questions-presented.txt`, `merits-brief-petitioner.txt` (MSJB, filed Nov. 16, 2026), `merits-amicus-united-states.txt` (United States Solicitor General supporting petitioner, filed Nov. 23, 2026), `merits-brief-respondent.txt` (Joel and Cathleen Frederic, filed Dec. 16, 2026), and `appendix.txt` (specifically the October 23, 2025 majority, concurring, and dissenting opinions of the Supreme Court of Kentucky). I also checked the pre-cutoff case summaries `summaries/2026-10-01.md` and `summaries/2026-12-12.md`.
  - Per the merits-stage contract, `context.json`'s cert-stage `band: "baseline"` and `cert_amicus_briefs: 16` are spent cert-stage signals and were not used to anchor any merits probability.

## 2. Base-Rate Anchor (`metrics/statpack.md`)

Certiorari was granted on **October 1, 2026**, which falls in **OT2026** (`grant_term = 2026`). Under the merits-stage rule (`grant_term - 10 <= T < grant_term`, i.e., `2016 <= T <= 2025`, strictly excluding OT2026), I pooled the `parsed` and `disturbed` counts from **"The merits docket (granted cases)"** in `metrics/statpack.md` (which carries the `excluded (not in granted)` guard column and renders grant Terms 2017 through 2025; OT2016 carries no parsed judgments in the slice):

- **Pooled 10-Term merits cohort (`2017–2025`)**: `603` merits-opening grants (plus `28` excluded pre-cohort whose judgment was dated on or before grant), of which **`560` have a parsed, dated judgment** (comfortably clearing the 30-judgment floor; overall parse coverage `560 / 603 = 92.9%`, with the nearest Term, OT2025, right-censored at `26 / 53 = 49.1%` parsed coverage due to still-pending decisions).
- **Pooled disturbed baseline**: **`395 / 560 = 70.54%` (`0.705`)** disturbed:
  - `reversed`: `252 / 560` (`45.0%`, or `63.8%` of disturbed)
  - `vacated`: `131 / 560` (`23.4%`, or `33.2%` of disturbed)
  - `affirmed-in-part-reversed-in-part`: `12 / 560` (`2.1%`, or `3.0%` of disturbed)
  - `affirmed`: `149 / 560` (`26.6%`)
  - `dismissed-as-improvidently-granted` (DIG): `12 / 560` (`2.1%`)
  - `affirmed-by-an-equally-divided-court`: `4 / 560` (`0.7%`)

## 3. Calibration of `probability` (`0.84`) and Judgment Distribution (`vacated`)

Starting from the **0.705** 10-Term disturbed baseline, I adjusted to **P(disturbed) = 0.84** (`granted: 1`, `claims[judgment-disturbed]: 0.84`) over the following six-label judgment distribution:

- **`vacated`: 0.520**
- **`reversed`: 0.310**
- **`affirmed-in-part-reversed-in-part`: 0.010**
- *(Total disturbed = **0.840**)*
- **`affirmed`: 0.125**
- **`dismissed-as-improvidently-granted`: 0.035**
- **`affirmed-by-an-equally-divided-court`: 0.000**
- *(Total undisturbed = **0.160**)*

### Why P(disturbed) moves up from 0.705 to 0.840

1. **Targeted partial grant on QP 1 after 26 years of RLUIPA land-use percolation (+0.07)**: The Court denied review on Question 2 (Equal Terms) and selectively took Question 1 (Substantial Burden under 42 U.S.C. § 2000cc(a)). The Kentucky Supreme Court's four-factor *Livingston Christian Schools* test contains two planks that are virtually indefensible against RLUIPA's text and *Holt v. Hobbs*, 574 U.S. 352 (2015): (a) asking whether the municipality acted arbitrarily, capriciously, or discriminatorily—even though § 2000cc(a)(1) expressly applies to rules of general applicability and § 2000cc(b) separately covers discrimination; and (b) treating knowledge of pre-existing zoning restrictions at purchase as a "self-imposed" disqualifier—even though § 2000cc-5(7)(B) explicitly defines acquiring/converting real property for intended religious use as protected religious exercise.
2. **Solicitor General merits amicus participation supporting petitioner (+0.07)**: In `merits-amicus-united-states.txt`, the United States forcefully supports petitioner and urges the Court to repudiate Kentucky's multifactor framework and vacate the judgment below. My forecast closely follows the Solicitor General's doctrinal framing—which bridges the conservative textualist wing and the liberal wing—rather than MSJB's more absolute "alternatives never count" rule.
3. **Cross-ideological unanimity in statutory religious-accommodation cases (+0.03)**: Corpus and CourtListener priors confirm that when statutory religious accommodation (RLUIPA, RFRA, Title VII) does not collide with third-party antidiscrimination mandates, the current bench routinely disturbs cramped lower-court threshold barriers by 9–0 or 8–1 margins: *Holt v. Hobbs* (9–0, RLUIPA), *Ramirez v. Collier*, No. 21-5592 (8–1, RLUIPA; `similar-questions.json` hit #2), *Groff v. DeJoy* (9–0, Title VII), and *Catholic Charities Bureau v. Wisconsin LIRC*, No. 24-154 (9–0). Moreover, in *Landor v. Louisiana Department of Corrections*, No. 23-1197, 609 U.S. 59 (decided June 23, 2026; `similar-questions.json` hit #1), Justices Jackson, Sotomayor, and Kagan dissented *in favor* of broad RLUIPA protection, and progressive religious-liberty amici on this docket (Yale Free Exercise Clinic/Baptist Joint Committee, Harvard Religious Freedom Clinic/Muslim Public Affairs Council, Sikh Coalition) emphasize that Kentucky's test disproportionately harms minority faiths building mosques, temples, and gurdwaras.
4. **Countervailing downward adjustments (-0.035)**: Respondents' merits brief (Skadden) and the 20-State amicus brief led by Kentucky mount a disciplined factual and federalism defense. Specifically, respondents argue that MSJB already owned the adjoining Church Tract where accessory structures were permitted, voluntarily withdrew a lot-consolidation application before the Kenton County Planning Commission, and failed on summary judgment to prove that a secluded grotto could not fit on the Church Tract. While their appeal to *Landor*'s Spending Clause clear-statement rule is unlikely to carry five votes (because Congress spoke explicitly in § 2000cc-5(7)(B), MSJB seeks no third-party money damages, and § 2000cc(a)(2)(C) rests on Fourteenth Amendment enforcement), there is a ~12.5% chance that five Justices affirm on the factual ground that MSJB failed to establish unavailability of an on-site alternative, plus a ~3.5% DIG hazard stemming from the City of Park Hills' non-participation on appeal, its January 2026 zoning-code repeal of the arterial-street rule, and preservation disputes over the Church Tract record.

### Why `vacated` (0.520) exceeds `reversed` (0.310)

Although `reversed` outnumbers `vacated` roughly 2:1 in the unconditioned 10-Term merits pool (`252` vs. `131`), **both** petitioner's merits brief (p. 46) and the Solicitor General's amicus brief (p. 32) explicitly pray that the Court **vacate** the judgment of the Supreme Court of Kentucky and remand for further proceedings. That shared prayer reflects two structural features verified in comparable corpus priors (*Groff v. DeJoy*, No. 22-174, `vacated`; *Sheetz v. County of El Dorado*, No. 22-1074, `vacated`; *Counterman v. Colorado*, No. 22-138, `vacated`; *Smith v. Arizona*, No. 22-899, `vacated`):
1. The Court is very likely to adopt the Solicitor General's intermediate "religiously equivalent alternatives" standard rather than MSJB's per se parcel-specific rule, and under *Groff*, clarifying an intermediate statutory accommodation standard naturally leads to vacatur and remand for context-specific application (and evaluation of respondents' preservation objections).
2. Even if the Court goes further and holds that a substantial burden exists on this record (as both petitioner and the SG argue in Part B of their briefs), the Kentucky Supreme Court affirmed the invalidation of MSJB's permit on state zoning law and stopped at RLUIPA step one—leaving strict scrutiny (§ 2000cc(a)(1)(A)–(B)) and the effect of Park Hills' January 2026 ordinance overhaul (§ 2000cc-3(e)) entirely unadjudicated. Outright `"reversed and remanded"` remains a live 31% alternative if the authoring Justice holds flatly that MSJB established a substantial burden as a matter of law and uses standard state-court reversal phrasing, which is my main label-level uncertainty.

## 4. Per-Justice Votes and Lineup Shape

From **"Per-Justice merits votes (complete lineups)"** in `metrics/statpack.md`, I pooled the Terms strictly prior to `grant_term = 2026`. Note that **the committed `statpack.md` headings carry no `"Lineup shapes"` line**, so per the prompt contract I proceeded without a published lineup-shape table count. Across the four complete Terms of the current nine-Justice bench strictly prior to OT2026 (**OT2022–OT2025**: `216` complete decisions, `209` with a plain judgment; OT2018–OT2025 holds `434` complete decisions across changing benches), the sitting Justices' pooled **with-judgment** and **disturb** rates are:

- **Roberts**: `206 / 216 (95.4%)` with judgment; `141 / 208 (67.8%)` disturb
- **Kavanaugh**: `202 / 216 (93.5%)` with judgment; `140 / 207 (67.6%)` disturb
- **Barrett**: `196 / 216 (90.7%)` with judgment; `133 / 207 (64.3%)` disturb
- **Gorsuch**: `172 / 214 (80.4%)` with judgment; `135 / 205 (65.9%)` disturb
- **Thomas**: `173 / 216 (80.1%)` with judgment; `124 / 209 (59.3%)` disturb
- **Alito**: `170 / 213 (79.8%)` with judgment; `123 / 204 (60.3%)` disturb
- **Kagan**: `166 / 216 (76.9%)` with judgment; `128 / 206 (62.1%)` disturb
- **Sotomayor**: `164 / 216 (75.9%)` with judgment; `127 / 205 (62.0%)` disturb
- **Jackson**: `158 / 216 (73.1%)` with judgment; `127 / 204 (62.3%)` disturb

In this case, every sitting Justice's marginal probability of joining a `Groff`/`Holt`-style vacatur opinion exceeds 0.60 (roughly: Roberts 0.93, Kavanaugh 0.91, Barrett 0.88, Alito 0.86, Thomas 0.74, Gorsuch 0.72 [with ~0.20 `concur-in-judgment`], Kagan 0.72, Sotomayor 0.65, Jackson 0.61). Why do Kagan, Sotomayor, and Jackson lean `majority` rather than `dissent`? First, all three joined the unanimous judgments in *Groff* and *Catholic Charities Bureau* and dissented *for* the RLUIPA claimant in *Landor*; second, joining an intermediate SG-style vacatur lets them cabin MSJB's extreme parcel-specific rule and preserve municipal zoning authority over genuinely equivalent on-site alternatives on remand. Predicting `majority` for all nine Justices therefore reflects both the single modal lineup shape (**9–0 unanimous**, matching *Holt*, *Groff*, and *Catholic Charities*) and the per-Justice expected-accuracy optimum. The primary alternative lineup (~25–30% chance) is a **6–3 or 7–2** decision if five or six conservative Justices adopt MSJB's categorical parcel-specific reading over liberal dissents pointing to the adjacent Church Tract and withdrawn lot-merger application.

## 5. Authorship Distributions (`majority-author` and `separate-writers`)

From `metrics/statpack.json` (`authorship.terms`, pooled over **OT2022–OT2025**: `225` total decisions, `216` observed complete lineups, `4` per curiam = `1.8%`), majority opinions are distributed nearly evenly (`9.8%–11.6%` per Justice), while separate-writing rates (`separate / sat`) vary sharply: Thomas `31.5%` (68/216), Jackson `28.7%` (62/216), Gorsuch `22.4%` (48/214), Sotomayor `19.9%` (43/216), Alito `17.8%` (38/213), Barrett `13.0%` (28/216), Kavanaugh `11.6%` (25/216), Kagan `8.8%` (19/216), Roberts `1.4%` (3/216).

- **`majority-author`**: Because oral argument has not yet occurred (January 2027 sitting), sitting-level assignment constraints are unknown. I shifted upward on **Alito (`0.165`, vs. `0.098` baseline)**—author of *Holt v. Hobbs* (RLUIPA substantial burden), *Groff v. DeJoy* (accommodation vacatur), and the *Murphy* alternatives framework adopted by the SG—and **Roberts (`0.165`, vs. `0.107` baseline)**—author of *Ramirez v. Collier* (RLUIPA) and *Fulton*, and the likeliest self-assigner of a delicate 9–0 municipal-zoning consensus. I gave modest upward weight to **Gorsuch (`0.135`)**, **Barrett (`0.130`)**, and **Kavanaugh (`0.120`)**, trimmed **Thomas (`0.085`)**, and discounted **Kagan (`0.075`)**, **Sotomayor (`0.060`)**, and **Jackson (`0.055`)** principally by their ~24–34% dissent probability, with **`per-curiam` at `0.010`**.
- **`separate-writers`**: Statutory accommodation cases clarifying national tests frequently draw concurring guardrails even when unanimous (*Holt*, *Groff*, *Catholic Charities*). I adjusted upward from historical rates for **Gorsuch (`0.280`, vs. `0.224`)** (likely to press § 2000cc-5(7)(B)'s parcel-specific text), **Sotomayor (`0.250`, vs. `0.199`)** and **Jackson (`0.310`, vs. `0.287`)** (likely to author either a *Groff*-style remand concurrence or a dissent on the Church Tract/merger facts), **Thomas (`0.330`, vs. `0.315`)** (constitutional-hook / textual concurrence), and **Kavanaugh (`0.140`, vs. `0.116`)** (local-zoning guardrails), while keeping **Alito (`0.180`)**, **Barrett (`0.125`)**, **Kagan (`0.085`)**, and **Roberts (`0.020`)** near their empirical baselines.

## 6. Key Uncertainties and Where to Discount This Forecast

1. **`vacated` vs. `reversed` wording**: Even when unresolved strict-scrutiny issues remain on remand, Supreme Court opinions reviewing state supreme courts sometimes enter `"reversed and remanded"` if the majority concludes flatly that a substantial burden was established on the existing record (as in *Holt* and *Fulton*), rather than `"vacated and remanded"` (as both petitioner and the SG request and as in *Groff* and *Sheetz*).
2. **Pre-argument timing (`moment: briefed`)**: Without oral argument questioning, we cannot yet observe whether the conservative bloc prefers MSJB's bright-line parcel-specific rule over the SG's "religiously equivalent alternatives" middle ground (which would shift the expected lineup from 9–0 toward 6–3) or whether several Justices press petitioner hard on abandoning its lot-consolidation application and the January 2026 Park Hills zoning overhaul.
