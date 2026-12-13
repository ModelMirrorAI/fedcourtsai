# Rationale for Prediction (`scotus/9026000657`, `evt-petition-disposition`)

## Bottom-Line Forecast
- **`probability` (`disposition`):** `0.012` (`granted: 0`, `predicted_disposition: "denied"`)
- **`relist-increment`:** `0.08`
- **`cvsg-increment`:** `0.001`
- **`summary-disposition-route`:** `0.20` (conditional on grant)
- **`dissent-from-denial`:** `0.015` (conditional on denial)
- **`big_case_score`:** `0.35`

## Inputs Consulted
From `data/cases/scotus/9026000657/record/`:
- Snapshot `2026-12-13.json` (the latest stored docket as of December 13, 2026; `mode: "forward"`, `cutoff: null`).
- `context.json` (`band: "baseline"`, `salience_version: "sal-v10"`, `distribution_count: 1`, `cert_amicus_briefs: 0`, `cert_anchor.rate: 0.05186`, `cert_amicus_line.rate: 0.02686`).
- `same-question.json` (`petitions: []` across 16,047 indexed petitions).
- `documents/documents.json`, `questions-presented.txt`, `petition.txt` (27 pages, complete), and `appendix.txt` (104 PDF pages; complete text of the Fifth Circuit's July 7, 2026 published opinion at App. 1a–44a, the district court's Rule 29 sufficiency holdings as to all defendants including Theiler at App. 45a–87a, and the August 18, 2026 order denying rehearing en banc at App. 101a–102a; truncated only mid-discussion of unrelated *Brady* new-trial claims on PDF pages 89–102 to meet the 150,000-character cap, which does not affect the sufficiency issue presented here).

## Base-Rate Anchoring
1. **Scored salience-band anchor (`cert_anchor.rate`):** `5.19%` (`0.05186`), the `sal-v10` `baseline` risk-set (`reached`) grant-family rate pooled over the 10 lookback Terms strictly before OT2026 (OT2016–OT2025).
2. **Amicus-adjusted baseline (`cert_amicus_line.rate`):** `2.69%` (`0.02686`, `arm: "none"`, `arm_resolved = 10,350`), the grant-family rate for `baseline` petitions ending with zero cert-stage amicus briefs over the same 10-Term window. Because the petition currently has `0` amicus briefs and is already distributed for the January 8, 2027 conference following a December 4, 2026 waiver, `2.69%` is the sharper starting point, with only a small remaining window before the 30-day Rule 37.2 deadline (December 19, 2026) for any late amicus filing.
3. **Statpack paid scored-segment cuts (`metrics/statpack.md`):**
   - `cert_amicus = 0`: `n = 11,215` resolved (`denied 95.1%, granted 1.9%, gvr 1.8%, dismissed 1.2%`; 3.7% grant family across all salience bands, including `federal` and `state`; 1 `(unknown)` row).
   - `relist_bucket = 0`: `n = 10,328` resolved (`denied 96.9%, dismissed 1.3%, granted 1.3%, gvr 0.5%`; 1.8% grant family).
   - `cvsg = none`: `n = 13,675` resolved (`denied 92.5%, granted 4.0%, gvr 2.3%, dismissed 1.2%`).
   - Terminal `baseline` salience band: `n = 11,151` resolved (`denied 97.3%, dismissed 1.3%, granted 0.8%, gvr 0.6%`; 1.4% grant family).
   - Originating court `ca5` (all modern discretionary-cert dockets): `n = 5,394` resolved (`denied 94.6%, gvr 2.3%, dismissed 1.6%, granted 1.6%`).

## Case-Specific Adjustments from the 2.69% Zero-Amicus Baseline

### Upward Factors (Modest)
- **Specialist Supreme Court counsel and acknowledged doctrinal divide:** Petitioner is represented by Daniel L. Geyser, an experienced Supreme Court practitioner, and points to a genuine verbal split: the Third and Fifth Circuits sitting en banc formally abandoned the "equipoise rule" as an unhelpful gloss on *Jackson v. Virginia*, 443 U.S. 307 (1979) (*United States v. Caraballo-Rodriguez*, 726 F.3d 418 (3d Cir. 2013) (en banc); *United States v. Vargas-Ocampo*, 747 F.3d 299 (5th Cir. 2014) (en banc)), whereas opinions in several other circuits continue to recite an equal-circumstantial-support rule. The decision below is also a published Fifth Circuit opinion rather than an unpublished per curiam order.

### Downward Factors (Decisive)
1. **Repeated Supreme Court denials of the identical Question Presented in stronger vehicles:** Retrieval confirms that the Court has repeatedly denied certiorari on this exact post-*Jackson* equipoise-rule split without recorded dissent:
   - *Vargas-Ocampo v. United States*, 574 U.S. 864 (2014) (No. 13-10737) (denying review of the Fifth Circuit en banc opinion itself);
   - *Hoffman v. United States*, 139 S. Ct. 2615 (2019) (No. 18-1049) (denying a paid Fifth Circuit white-collar petition litigated by Jeffrey L. Fisher and supported by two amicus briefs—from NACDL and Criminal Law Professors—where the district court had expressly commented on *Vargas-Ocampo*'s rejection of the equipoise rule);
   - *Gaines v. United States*, 141 S. Ct. 1371 (2021) (No. 20-294) (denying review after the Solicitor General argued that all circuits treat *Jackson* as the controlling standard and that verbal differences over the equipoise gloss lack practical significance).
2. **Severe vehicle defects — footnote preservation, zero lower-court discussion, and active-concealment evidence far from equipoise:**
   - Petitioner acknowledges that he preserved the challenge to *Vargas-Ocampo* before the Fifth Circuit panel solely in a single footnote (`C.A. Opening Br. 11 n.1`; Pet. 19 n.5), and no Fifth Circuit judge requested an en banc poll on rehearing (App. 101a–102a). Neither the Fifth Circuit panel (App. 26a–31a) nor the district court (App. 71a–74a) mentioned the equipoise rule in evaluating the evidence against Theiler, nor did either court suggest the evidence was evenly balanced.
   - To the contrary, both opinions detail extensive evidence of guilty knowledge and active concealment that defeats any claim of evidentiary equipoise under any circuit's standard: (a) Kraus informed Theiler in October 2015 that the MSOs working with Little River were "not providing any management/administrative services for the office" and were acquiring practices "for compliance reasons/passing the sniff test" (App. 28a, 72a); (b) VP of Compliance Rossi warned Theiler that MSOs must actually service physicians and cannot be a "sham" referral vehicle, and VP of Strategy Shore warned him to "reel this in" and not work with MSO mastermind Robert O'Neal (App. 28a–29a, 73a); (c) Theiler nonetheless met privately with O'Neal (excluding Shore) to expand the MSO model to additional hospitals and told O'Neal privately they needed a "storyline" to explain the Texas sales surge (App. 29a, 73a); and (d) cooperating co-conspirator Jeff Parnell testified that Theiler twice instructed staff **"don't send me any emails about MSOs"** because he did not want **"a paper trail,"** while Theiler also warned internally that Little River account data was being shared "way too openly . . . which is not good" and took no action on Michael Ivers's "Compliancy Disaster" whistleblower email (App. 29a–30a, 72a–73a). Because a rational jury viewing those facts cumulatively could find knowing participation in the Anti-Kickback Statute conspiracy even in circuits reciting the equipoise rule, the alleged split is not outcome-determinative here.
3. **Solicitor General waiver, zero amicus support, and no companion petitions:** The United States waived its right to respond on December 4, 2026, and the petition went straight to distribution on December 9, 2026 with zero amicus briefs and no companion petitions from co-defendants Hertzberg, Kraus, or Hardaway. The Court virtually never grants plenary review over a federal criminal conviction straight from a government waiver without first calling for a response.

Combining these factors cuts the `2.69%` zero-amicus `baseline` arm rate roughly in half, yielding **`P(grant) = 0.012` (1.2%)**.

## Secondary Claims & Distribution Rationale
- **`relist-increment` (`0.08`):** Across the paid scored segment, `25.4%` (`3,513 / 13,841`) of resolved petitions record `1+` extra distributions (`dist-v3`). For a waiver-distributed criminal petition raising a previously rejected split with glaring vehicle defects, the main path to a second distribution is a Call for a Response (CFR) (~6.5%, should one chambers want the Solicitor General's written confirmation of the vehicle defects as in *Gaines*) plus ~1.5% for an administrative reschedule or conference relist, totaling `0.08`. Even conditional on a CFR and second distribution, the post-BIO grant probability remains low (~12%–15%), consistent with `0.012` overall.
- **`cvsg-increment` (`0.001`):** Because the United States is a party respondent, the Court uses a CFR rather than an invited-amicus CVSG; `0.001` allows only for minimal docket/parsing anomaly risk.
- **`summary-disposition-route` (`0.20`):** Conditional on a grant, plenary review of the circuit split is four times likelier than a summary order/GVR because no pending Supreme Court case raises *Jackson* equipoise (`same-question.json` is empty) and summary reversal of a *Jackson* affirmance in a multi-week white-collar conspiracy trial is extraordinarily rare; the `0.20` conditional share covers an unexpected SG confession of error or intervening criminal-law remand following a requested BIO.
- **`dissent-from-denial` (`0.015`) and `order-writers`:** None of *Vargas-Ocampo*, *Hoffman*, or *Gaines* drew a dissent or statement respecting denial, and the concealment record plus SG waiver further depress separate-writing odds to `1.5%`. Per-Justice `order-writers` probabilities sum to `0.0150`, concentrated in Justices Sotomayor (`0.005`), Jackson (`0.004`), and Gorsuch (`0.003`), who write most often on criminal-defense and due-process cert denials, with small weights on Justices Thomas (`0.001`), Alito (`0.001`), Kavanaugh (`0.0005`), Kagan (`0.0002`), Barrett (`0.0002`), and Roberts (`0.0001`).

## Uncertainties and Discount Factors
My main residual uncertainty is whether a chambers reviewing the January 8, 2027 Long-ish post-holiday conference list calls for a response (CFR) simply because experienced counsel frames an acknowledged en banc split on the cover page. If a CFR issues, `relist-increment` will resolve to `1` once the Solicitor General files a Brief in Opposition and the petition is redistributed, though the ultimate disposition would still very likely be a denial once the BIO highlights the prior denials in *Hoffman* and *Gaines* and the active-concealment record below.
