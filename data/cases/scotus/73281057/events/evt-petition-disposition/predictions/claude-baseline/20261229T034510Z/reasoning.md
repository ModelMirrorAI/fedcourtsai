# Reasoning

**P(grant) = 0.75.**

**Inputs read.** Snapshot `2026-12-29.json`; `context.json` (forward mode, band `high`, 3 distributions, CVSG 2026-06-22, `cert_anchor.rate` 0.346, `cert_amicus_line.rate` 0.351); `questions-presented.txt`; the SG's invited brief (`sg-invited-brief.txt`, read for its recommendation, Part I.B and conclusion); both supplemental briefs (respondent's read closely on its vehicle argument); the BIO, reply, petition and decision below only skimmed or not relied on in detail. Statpack band table, relist cut and CVSG cut.

**Anchors.** The frozen band anchor (`high`, reached) is 34.6%. The statpack's CVSG cut (paid scored segment, n=167 resolved) shows granted 29.3% + GVR 6.0%, about 35%. Neither conditions on what the SG said. Here the SG recommends that the petition "be granted, limited to the first question presented." No committed table splits by recommendation; from general knowledge of the Court's practice (not a committed base rate), the Court follows an SG grant recommendation in a large majority of cases, on the order of 80-90%. That is the main driver, and I move from ~35% to the mid-70s on it.

**Why not higher.**
- The SG's recommendation is hedged. The brief admits no other circuit has addressed a law "on all fours," describes only "tension" with D.C. and Second Circuit decisions, says the Court "could choose to await further percolation," and flags that Oregon's acceptance of generic justifications could complicate review. It lands on grant only "on balance."
- Oregon's supplemental brief exploits exactly that: the SG rejects petitioner's categorical strict-scrutiny rule and largely agrees with the Ninth Circuit's framework, so the dispute looks like application of an agreed standard to one provision (error correction).
- The state respondent initially waived; the Court had to call for a response. That shows interest by at least one Justice, but nothing more.

**Why not lower.** The Court itself invited the SG, the SG says the Ninth Circuit erred on an important compelled-speech question affecting multiple States' drug-pricing laws, there was a partial dissent below (Judge Bea), the petitioner is a sophisticated trade association with experienced counsel, and the current Court has shown appetite for compelled-speech and commercial-disclosure questions. Petitions with an SG grant recommendation are denied only occasionally.

**Other claims.**
- `relist-increment` 0.33: the petition is set for the 1/8/2027 conference. A grant straight from that conference (common post-CVSG, and useful for the April calendar) means no further distribution; a relist-then-grant or a denial delayed for a writing would add one. I am uncertain about how often post-CVSG grants are preceded by a relist; this number is judgment, not a table lookup.
- `cvsg-increment` 0.01: a CVSG is already on the docket; the claim is vacuous here.
- `summary-disposition-route` 0.03: no GVR vehicle and the SG asks for plenary review.
- `dissent-from-denial` 0.22: a denial against an SG grant recommendation in a First Amendment case is the kind that sometimes draws a noted dissent, but most denials still draw none.
- `order-writers`: small numbers, weighted to Thomas, Alito and Gorsuch, consistent with the dissent-from-denial figure times P(deny), plus a little for a statement.

**Discount me where.** The 80-90% follow rate is recalled, not from the statpack. I did not independently verify the SG's characterization of the circuit decisions (American Meat Institute, Amestoy, DoorDash); I rely on the SG's and respondent's shared concession that there is no square split. Corpus query returned generic recent grants and did not inform the number.

No information about this case's disposition surfaced; the docket shows it pending.
