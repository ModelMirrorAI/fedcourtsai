# Reasoning for my numbers

**P(grant) = 0.72.**

**Anchor.** `record/context.json` freezes band `federal` (sal-v10) with `cert_anchor.rate` = 0.731, the pooled reached rate for federal-petitioner paid petitions over the ten prior Terms. The amicus line (`some` arm, two cert-stage amicus briefs, n=61) is 0.836; I weigh it but do not adopt it, since two aligned amicus briefs (22 States, six Senators) are expected in a politically salient SG petition and add little. Note that the anchor counts GVRs as grants, and roughly a quarter of federal-band grants are GVRs; no intervening decision makes a GVR natural here, so the plenary-grant case has to carry most of the number on its own.

**What pushes up** (from the petition, the reply and the D.C. Circuit judgment, all provisioned):
- The Solicitor General petitions from an en banc D.C. Circuit judgment decided 6-4 on one paragraph of the injunction and by an equally divided court on the rest, with no reasoned en banc opinion. The panel had ruled for the government.
- The Tucker Act question is one the Court has twice treated on the interim docket as likely to merit review (*Department of Education v. California*; *NIH v. APHA*), and the reply catalogues lower courts distinguishing those orders.
- The stakes (about $16 billion sitting in Citibank accounts under a long-running administrative stay that ends if cert is denied) make a quiet denial costly; the government waived the Rule 15.5 period to reach the January 8 conference, which lets the case be argued this Term.

**What pushes down** (from the two briefs in opposition):
- Interlocutory posture: a preliminary injunction, with district-court proceedings continuing.
- The en banc court gave no opinion and rested on an Inflation Reduction Act/separation-of-powers ground rather than squarely on the Tucker Act; Chief Judge Srinivasan's vote turned on the later repeal. Respondents plausibly argue the vehicle is idiosyncratic (funds already disbursed, a claimed property interest, subgrantees without privity, a separate injunction against Citibank).
- No clean, acknowledged circuit conflict on these facts.
- The Court denied the government's petition in *Trump v. Thakur*, No. 26-210, on November 16, 2026 at its first conference (corpus row; a web search snippet reports no noted dissents). I checked this because the BIO leans on it. Thakur's question presented was a First Amendment one, so I treat it as a weak negative: it shows the Court is not taking every grant-termination vehicle the SG offers, not that it has declined the Tucker Act question.

Net, these roughly cancel and I stay at the band anchor, 0.72.

**Other claims.**
- `relist-increment` 0.72: the docket shows one distribution. Grants in recent Terms nearly always follow at least one relist, and a denial here would probably draw a dissent that takes relists to write. The main no-relist paths are a first-conference denial without writing or a straight grant on January 8/9 to secure an April argument slot; the latter is a real possibility and is why this is not higher.
- `cvsg-increment` 0.01: the United States is the petitioner.
- `summary-disposition-route` 0.10 (conditional on grant): below the federal band's historical GVR share because there is no intervening decision; some room for a summary vacatur in light of the interim orders.
- `dissent-from-denial` 0.55 (conditional on denial): several Justices have written forcefully on lower-court resistance to the Tucker Act orders, and a denial of an SG petition with $16 billion at stake would likely draw at least a noted dissent. Thakur's reportedly silent denial keeps this near even.
- `order-writers`: small per-Justice numbers, highest for Gorsuch, Jackson and Alito, consistent with P(deny) x P(written dissent) plus a little for a writing on a grant.

**Uncertainty and discounts.** I read the reply in full and the judgment below in full; I read the briefs in opposition and the petition only in part (introductions, tables, the passages on vehicle and stakes). I did not read the panel opinion or the opinions in *California* and *NIH* afresh; my account of them rests on the parties' descriptions and general knowledge. The `lower-court-docket.txt` lists the cluster as "Unpublished" and finds no rehearing petition, but the judgment itself is the en banc judgment, so I disregard that label. `big_case_score` 0.72 reflects the dollar amount, the en banc split and the cross-cutting jurisdictional question.
