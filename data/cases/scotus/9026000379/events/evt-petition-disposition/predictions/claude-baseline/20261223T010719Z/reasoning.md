# Reasoning for my numbers

**P(grant) = 0.78.**

## Inputs
- Snapshot `2026-12-23.json`: SG petition for certiorari *before judgment* to the Second Circuit (No. 26-1396), docketed September 21, 2026; respondent's extension granted only in part (to December 8, not the December 21 requested); amicus brief of Iowa et al. on October 20; brief in opposition December 8; distributed December 22 for the January 8, 2027 conference. One distribution, no CVSG.
- `context.json`: band `federal`, `cert_anchor.rate` 0.731, `cert_amicus_line` 0.836 (arm `some`, n=61). `paper_only_filings: true` (Rule 34.6), so no petition, QP file or BIO text was staged. I did not read the BIO; what it argues is unknown to me, not absent.
- `lower-court-docket.txt` carried only the CA2 case identification (C. v. Noem, 26-1396). I read the CA2 docket entries through CourtListener: the government noticed its appeal in May 2026 from a March 20, 2026 district court order, and on September 2, 2026 the government itself moved for summary affirmance (conceding Black v. Decker controls in the circuit); no ruling on that motion appears in the entries CourtListener holds (latest September 22, 2026).
- Web search (forward mode): the questions presented, as reported from the SG's posted petition and SCOTUSblog's case page, are the same two the Court granted in Genalo v. Black, No. 25-886 (cert granted June 15, 2026; dismissed as moot September 11, 2026 after a state pardon removed the basis for G.M.'s Section 1226(c) detention; argument had been set for October 13). The petition's lead argument is that the Court should grant before judgment "as a replacement for Black." The corpus row for 25-886 confirms the grant date, three distributions, and `merits_terminated: voluntary-dismissal`.

## Anchor and adjustments
- Anchor: the frozen federal-band reached rate, 0.73; the amicus-line reference is 0.84.
- Up: the Court has already found this exact question certworthy six months ago, with the same bench. The only reason it is not being decided is mootness. A replacement petition from the SG on an already-granted question is about as strong as a cert petition gets. The Clerk trimmed the respondent's extension to December 8, which is what places the petition at the January 8 conference, the last one from which a case can ordinarily be argued this Term.
- Down: certiorari before judgment is granted rarely and Rule 11 sets a high bar, though the Court has used it to substitute or add vehicles on a question already before it. I could not read the BIO, so I cannot assess vehicle objections (for example whether D.C. has already had the bond hearing and been released, whether removal proceedings are near an end, or anything else that could moot this case as Black was mooted). After being burned once by mootness the Court may be more careful about the vehicle, and it could prefer to wait for a petition from a final judgment in another circuit. The federal-band anchor also includes GVRs and routine SG wins that are not comparable to a before-judgment petition.
- Net: slightly above the band anchor, below the amicus-line figure. I would not go above about 0.85 without having read the opposition.

## Other claims
- `relist-increment` 0.68: the Court's modern practice is to relist once before granting, and a denial after the earlier grant could also draw a relist for a writing. I shade down because grants straight from the January cutoff conference do happen and because a first-conference denial is possible.
- `cvsg-increment` 0.01: the United States is the petitioner.
- `summary-disposition-route` 0.04 (conditional on grant): nothing to GVR against; no appellate judgment to summarily reverse.
- `dissent-from-denial` 0.15 (conditional on denial): at least four Justices wanted this question in June; if the petition is denied on vehicle grounds, a noted dissent or statement is plausible but silent denials are the norm.
- `order-writers`: small per-Justice numbers, consistent with the above; weight on Alito, Thomas and Kavanaugh (denial side) and Sotomayor and Jackson (a dissent from a grant before judgment is rare).

## Where to discount me
My forecast rests on secondary descriptions of the petition and on no reading of the opposition. The CA2 docket I read may be stale after September 22. A search result surfaced a forecasting page about a different case (Buenrostro-Mendez v. Blanche); it is not a forecast of this petition and I did not use it. I found no forecast of this case and no report of its disposition.
