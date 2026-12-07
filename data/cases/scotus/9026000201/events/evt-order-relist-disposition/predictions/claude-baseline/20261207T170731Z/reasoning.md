# Reasoning — P(grant) 0.93

**Inputs read.** Snapshot `2026-12-07.json`; `context.json` (band `federal`, sal-v10, distribution_count 2, forward mode); questions presented; the cert reply in full; the combined responses (skimmed for position and vehicle arguments); the heading of the Fifth Circuit decision below (confirmed it is the June 11, 2026 published opinion on remand from this Court, Duncan, J., panel King/Duncan/Engelhardt); the lower-court docket note; the related dockets 26-199 (relation `vided-party`), 26-332 and 26-335 (`vided-amicus`), which I read and confirm are petitions from the same Fifth Circuit judgment; `same-question.json` (one match, No. 24-429, status gvr — the 2025 GVR of the earlier round of this same litigation, not an independent signal). The petition body I did not read in full; the reply and responses made the posture clear.

**Anchor.** `cert_anchor.rate` = 0.731 (federal band, reached, ten prior Terms). `cert_amicus_line` 0.836 (arm `some`, n=61). Cross-check: statpack relist cut, buckets 1+ pooled (paid scored segment): bucket 1 n=2530 granted 8.3% + gvr 5.3%; bucket 2 n=498 granted 28.5% + gvr 13.1%; bucket 3+ n=485 granted 23.1% + gvr 14.0% — roughly 20% grant family pooled, but that population is overwhelmingly private petitioners and is not this case's class.

**Adjustments upward from 0.73.**
- The Solicitor General petitions from a decision holding provisions of an Act of Congress facially unconstitutional; the Court nearly always reviews such holdings.
- An acknowledged split: the Sixth (Oklahoma) and Eighth (Walmsley) Circuits upheld the Act; the Fifth Circuit struck the enforcement provisions, and did so again after this Court's 2025 GVR in light of FCC v. Consumers' Research. A second GVR is not available, so the issue is now squarely presented.
- Every respondent group (National Horsemen, Gulf Coast Racing, Texas) agrees the Court should grant, per the reply and the responses themselves. The only disagreement is the wording of the question, which the government has conceded.
- The Court stayed the Fifth Circuit's mandate in October 2024, which shows prior interest (web search snippet; predates the snapshot).
- The first relist of all four sibling petitions together is the modern Court's ordinary last step before a grant.

**What keeps it below ~0.97.**
- A jurisdictional/finality wrinkle (whether unresolved claims below defeated a final judgment) is raised by the Oklahoma petitioners. The government answers it, but offers Oklahoma (No. 25-1325) as a fallback vehicle. If the Court took Oklahoma alone and held this petition, the eventual disposition here could be a GVR (still grant family) or, if the Fifth Circuit's result were affirmed, a denial. I put this path at a few percent, and only part of it ends in a non-grant.
- General model risk on any single forecast.

**Other claims.** Relist-increment 0.30: grant at the December 11 conference is the base case, which ends distributions; a further relist happens if the Court is still sorting vehicles or someone is writing. CVSG 0.01 (government is petitioner). Summary route given grant 0.06 (hold-then-GVR path only). Dissent from denial given denial 0.20: a denial here would likely be a vehicle-driven outcome with review granted elsewhere, which draws little writing. Order-writers kept small and consistent with that.

**Big-case score 0.72.** Private nondelegation with consequences for self-regulatory organizations generally; a nationally uniform horseracing regulator at stake; moderate public salience.

**Discount me where:** I did not verify the status of No. 25-1325's docket beyond a search snippet showing the government's response was filed, and I relied on the reply's characterization of the respondents' positions, partly confirmed by grep of the responses ("The Court should grant these petitions"). The corpus `--citation` query returned nothing usable (coverage gap), so no corpus priors informed the number.
