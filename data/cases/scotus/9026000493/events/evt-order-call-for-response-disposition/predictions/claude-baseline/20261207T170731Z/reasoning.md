# Reasoning

**Number: P(any grant) = 0.14.**

**Inputs read.** Snapshot `2026-11-20.json`; `context.json` (forward mode, band `baseline`, one distribution, `cert_anchor.rate` 0.052, amicus line `none` 0.027); the petition and its questions presented; `decision-below.txt` (checked: it is the May 27, 2026 substituted unpublished panel opinion the petition attacks, Willett/Wilson/Douglas, dismissing for want of jurisdiction); `lower-court-docket.txt`; the petition's Appendix C (denial of rehearing en banc, 10–7, with a published dissent by Judge Smith joined by Judge Duncan, and per a web snippet a second dissenting writing); the related docket `record/related/26-644.json` (relation `Vide`), whose filing I also read on the Court's site: it is the respondents' *conditional* cross-petition asking the Court to overrule or recalibrate qualified immunity. `same-question.json` lists no matches. No brief in opposition exists yet; I infer nothing about its contents beyond the obvious lines of attack.

**Anchor.** The frozen band anchor is 5.2% (baseline band, reached rate, prior ten Terms). No committed table conditions on a called-for response, so the adjustment is my judgment.

**Upward adjustments.**
- The call for a response after a waiver means at least one chambers wanted to hear from the other side; from general knowledge, paid petitions with a requested response are granted at roughly twice or more the ordinary paid rate, so on its own this takes me to roughly 8–10%.
- The en banc vote was 10–7 with forceful published dissent(s) arguing the panel gave district courts a "roadmap" to delay qualified-immunity appeals. That is the kind of signal that has preceded summary reversals in qualified-immunity cases, and the current Court is protective of immunity-from-suit. The case history (three appeals, no immunity ruling in six years) is sympathetic to the petitioners.
- Respondents retained an experienced Supreme Court advocate and a law-school clinic and filed a conditional cross-petition, which suggests they take the risk seriously (weak evidence).

**Downward adjustments.**
- The panel opinion is unpublished, per curiam and expressly case-specific ("in this case at least"); the mediation was never held and the order cancelled all deadlines, so the factual premise of a burden on the defendants is thin.
- The asserted split is one 1996 Eleventh Circuit case about Eleventh Amendment immunity, which the panel distinguished. The petition's argument section is short (about six pages) and not from a specialist cert practice.
- Possible mootness or overtaking events: the order let the defendants refile their motion within seven days of mediation ending. I do not know what the district court has done since; the brief in opposition may make this a clean reason to deny.
- No amici at the cert stage.

Net: about 14%, split roughly evenly between a cert-order disposition (summary reversal or vacatur) and a plenary grant, hence `summary-disposition-route` 0.5. I label the call `denied`.

**Other claims.** `relist-increment` 0.97: the petition must be redistributed after the response (the harness masks this). `cvsg-increment` 0.01. `dissent-from-denial` 0.06: above the tiny base rate because seven circuit judges wanted rehearing and Justices Alito and Thomas sometimes write in qualified-immunity procedure cases, but still unlikely. `order-writers` is consistent with that and with the chance of a dissent from a summary reversal.

**Where to discount me.** The response-requested multiplier is from memory, not a committed table. I have not seen the opposition. I could not check the district-court docket for events after the Fifth Circuit's mandate. The Court's live docket (fetched today) shows nothing beyond the four entries in the snapshot, so nothing I saw reveals the outcome, and I saw no third-party forecast.
