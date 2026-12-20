# Reasoning for P(grant) = 0.10

**Inputs read.** Snapshot `2026-12-07.json`, `context.json`, the petition and its QP, `decision-below.txt` (the May 27, 2026 substituted unpublished panel opinion; it matches the judgment the petition describes), `lower-court-docket.txt`, and the related docket `26-644.json` (relation `Vide`: respondents' own petition, filed Nov 13, 2026, no further entries, text not staged). No brief in opposition exists yet. `same-question.json` lists no similar petitions.

**Anchor.** The frozen band is `baseline` under sal-v10; `cert_anchor.rate` is 0.052 (reached rate, ten prior Terms). The amicus line (`none` arm) is 0.027; I treat that as a floor. The statpack relist cut (bucket 1: granted 8.3% + gvr 5.3%, n=2530 resolved) is the closest published shape for a petition that will be distributed a second time, though it mixes true relists with post-response redistributions.

**Adjustments up.**
- The Court called for a response after a waiver (Nov 19). At least one Justice wanted to see an opposition. No committed table conditions on this; my own judgement is that it roughly doubles the baseline rate and no more, since most such petitions are still denied.
- Seven Fifth Circuit judges voted for rehearing en banc, with published dissents by Judges Smith (joined by Duncan) and Ho arguing the panel gave district judges a "roadmap" to delay immunity appeals. The Court has a record of summarily correcting qualified-immunity procedure, and petitioners are the officials asserting immunity.
- Respondents retained an experienced Supreme Court advocate and filed their own petition, which suggests they take the risk seriously.

**Adjustments down.**
- The panel opinion is unpublished and explicitly case-specific. The mediation never occurred, petitioners were free to refile their motion, and the case was reassigned to a different district judge. The dispute may have little live consequence, and a ruling on the refiled motion could overtake the petition.
- The asserted split is one Eleventh Circuit decision on Eleventh Amendment immunity that the panel distinguished. The petition is short (about twelve pages of argument) and not from specialist Supreme Court counsel.
- Ten Fifth Circuit judges, including Judge Willett on the panel, saw no need for en banc review.

Net: about 0.10, roughly twice the anchor. The grant mass is split between summary reversal/vacatur and plenary review, with summary action slightly ahead (0.55 conditional), because the case is error-correction-shaped rather than a clean vehicle.

**Other claims.** `relist-increment` 0.96: a called-for response means a redistribution unless the petition is dismissed or withdrawn first (settlement or mootness is the residual). `cvsg-increment` 0.01. `dissent-from-denial` 0.06, with order-writer probabilities concentrated on Justices Thomas and Alito (immunity-defendant concern) and on Sotomayor and Jackson (who could write if the Court summarily reverses).

**Uncertainties.** I have not seen the opposition or the cross-petition's question; I did not check the live Supreme Court docket, so anything filed after the snapshot is not reflected. I do not know whether the district court has since ruled on a refiled immunity motion, which would bear heavily on mootness. One web search confirmed the en banc vote (7–10) and the dissenters; it surfaced no forecast and no disposition of this petition.
