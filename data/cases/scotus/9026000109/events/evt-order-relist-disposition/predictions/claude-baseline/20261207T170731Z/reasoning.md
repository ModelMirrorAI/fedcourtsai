# Reasoning for P(grant) = 0.80

**Inputs read.** Snapshot `2026-12-07.json`; `record/context.json` (forward mode, band `elevated`, distribution_count 2, 5 cert amicus briefs); the petition, its questions presented, the Tribes' combined brief in opposition (filed in Nos. 26-96 and 26-109), and Simplot's reply; the staged related docket 26-96 (relation `Vide`). I skimmed rather than fully read the appendix. `same-question.json` listed no matches.

**Anchors.** The frozen `cert_anchor.rate` for the elevated band is 0.25, and the amicus line (`some` arm, n=771) is 0.40. The statpack relist cut, pooling buckets 1 and up, gives roughly 21% granted or GVR'd (bucket 1: 13.6% of 2,530; bucket 2: 41.6% of 498; 3+: 37.1% of 485); those buckets count pre-conference reschedules, so they understate a true relist.

**Why far above the anchors.**
- The Solicitor General has petitioned from the same judgment on the same question (26-96, Vide). SG petitions are granted at a rate several times any private band, and 26-96 was relisted on the same day to the same conference. My forecast rests heavily on that companion docket.
- The relist is a real one: the December 4 conference considered the petition and it was redistributed for December 11. The Court's modern practice is to relist once before granting.
- The petition reports a divided panel (Judge Bumatay dissenting) and dissents from the denial of rehearing en banc by Judges Collins and Tung, the latter joined by other judges. It claims a conflict with D.C. Circuit decisions (National Coal Ass'n v. Hodel; Silver State Land), which the BIO disputes.
- Five amicus briefs at the cert stage, including one from the Governors of Idaho, Nevada and Utah and the State of Idaho, plus national industry groups.
- Experienced Supreme Court counsel on both sides.

**Why not higher.**
- The BIO's vehicle points: the appeal is interlocutory under § 1292(b), the question turns on one 1900 statute for one set of ceded lands, and the split is contested. A relist can also mean a Justice is writing a dissent from denial.
- Docket-specific risk: the Court could grant 26-96 alone and hold this petition. I judge that at around one in ten. A held petition would most likely end in a GVR if the government wins (still a grant-family outcome) but in a denial if the Ninth Circuit is affirmed. Because the questions are identical and Simplot is the real party in interest in the exchange, consolidation is the more usual course.
- I put P(26-96 granted) near 0.85 and this petition slightly lower.

**Other claims.** `relist-increment` 0.33: a grant after the December 11 conference adds no distribution; further distributions come from a second relist or a post-hold redistribution. `cvsg-increment` 0.01: the United States is a party. `summary-disposition-route` 0.07, conditional on grant: essentially the hold-then-GVR path plus a small summary-reversal chance. `dissent-from-denial` 0.35, conditional on denial: a denial after a relist of an SG petition with en banc dissents below often draws a writing. `order-writers` numbers are small and reflect mostly the denial branch.

**Uncertainty and discounts.** I did not verify the claimed circuit conflict against the D.C. Circuit opinions, and I did not read the decision below in full. No CourtListener or web retrieval was used; the judgment is from the provisioned filings and base rates. No outcome information for this case surfaced.
