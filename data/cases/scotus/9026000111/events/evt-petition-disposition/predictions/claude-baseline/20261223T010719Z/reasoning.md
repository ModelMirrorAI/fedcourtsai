# Reasoning — why 0.72

**Inputs read.** Snapshot `2026-12-23.json`; `context.json` (forward mode, band `federal`, one distribution, no CVSG, 0 cert-stage amicus briefs); the petition, QP, brief in opposition and cert reply under `record/documents/`; `lower-court-docket.txt`. `decision-below.txt` as staged is only the First Circuit's errata cluster (under 1 KB), so I relied on the parties' descriptions of the opinion (published, 2-1, Judge Lynch dissenting; rehearing en banc denied with a noted dissent). `same-question.json` lists no matches.

**Anchor.** `cert_anchor.rate` = 0.731 for the `federal` band; the amicus-line reference (`none` arm, n=151) is 0.689. The statpack's federal-class row shows granted 53.5% / GVR 20.4% / denied 23.0% (n=226 resolved).

**Case-specific adjustments.**
- *Up:* Solicitor General petition; acknowledged circuit conflict (the First Circuit itself said it could "hardly avoid a circuit split"); a dissent below and at en banc; the Court's recent hostility to Bivens extensions (*Egbert*, *Goldey v. Fields* per curiam summary reversal); and a pending argued case, *Nielsen v. Watanabe* (No. 25-417, argued Nov. 9, 2026), on the "new context" inquiry. The SG's reply explicitly asks for a hold and then plenary review *or* GVR — a low-cost ask the Court grants routinely when the lead case comes out the government's way. A web search confirmed *Nielsen* was argued with the SG supporting the petitioner as amicus; I did not read the transcript.
- *Down:* the Court denied cert on essentially this question twice in 2024 (*Snowden*, *Hicks*), which the BIO stresses; the facts (beating of a non-resisting arrestee by DEA agents) are close to the Bivens heartland; *Nielsen* is an Eighth Amendment/Carlson case, so a narrow opinion, or one favouring the plaintiff, could leave nothing to GVR for; the petition is interlocutory (reversal of a dismissal).

Net, I stay about at the anchor: 0.72. My rough split is GVR ≈ 0.54, plenary grant ≈ 0.15, summary reversal ≈ 0.03, denial ≈ 0.28. The dominant uncertainty is how *Nielsen* comes out and how broadly it is written — which I cannot observe — so this number is mostly a forecast of that case. `summary-disposition-route` (0.78) is the GVR-plus-summary-reversal share of the grant mass.

**Increments.** `relist-increment` 0.88: a held petition is redistributed after the lead case is decided, and a non-held grant of an SG petition also normally takes a relist; the main way it fails is an outright denial (or straight grant) off the January 8 conference. `cvsg-increment` 0.01: federal officers are the petitioners. `dissent-from-denial` 0.10 conditional on denial; `order-writers` kept small and consistent with that.

**Corpus/base rates.** One `fedcourts query` for 2020s GVR rows (shape only, not used as a rate) and a lookup of the *Nielsen* docket row; statpack relist cut and federal class row read.

**Where to discount me.** I did not read the Nielsen argument transcript or the full First Circuit opinion; my read of how Nielsen will be decided rests on the Court's recent Bivens trajectory.
