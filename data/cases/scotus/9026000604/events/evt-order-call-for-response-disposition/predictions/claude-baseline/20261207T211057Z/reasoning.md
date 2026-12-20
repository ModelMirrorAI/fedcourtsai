# Reasoning — Eta v. United States, No. 26-604 (response-requested moment)

**P(grant) = 0.23; call: denied.**

## Anchor

- `record/context.json` freezes band `baseline` (sal-v10), one distribution, `cert_anchor.rate` = 0.052; the amicus-line reference (`none` arm) is 0.027. That is the rate for every paid private-petitioner petition that reached the baseline band.
- No committed table conditions on a called-for response. The statpack's relist-count cut is the nearest shape: bucket 1 (n=2,530 resolved) shows granted 8.3% + GVR 5.3%; a petition where the Court calls for a response after a waiver is always distributed again, so it will end in bucket 1 or higher. I treat roughly 10% as the generic "response requested after waiver, paid" rate (my judgement, consistent with that cut), and adjust from there.

## What moves me up

- **The question and the split.** The petition (Jones Day) asks whether a traveler's phone may be searched at the border with no warrant and no justification tied to contraband, customs or admissibility. On that narrower nexus question the Ninth Circuit's *Cano* rule would have barred this search, and the First and Fourth Circuits require some border nexus; the Seventh Circuit below (St. Eve, J., 180 F.4th 936) held device searches permissible "without qualification." The government itself petitioned in *Cano* (No. 20-1043) calling the conflict entrenched. I checked the provisioned decision-below file only for its heading; the description of the holdings is the petition's.
- **Clean facts on the purpose.** The petition says the government conceded the search served only an FBI fraud investigation, which isolates the nexus question.
- **A companion petition is live.** The petition points to *Anibowei v. Blanche*, No. 26-208, on the general warrant question; the Court called for a response there on Sept. 29, 2026. I read the government's brief in opposition there (filed Nov. 30, 2026, supremecourt.gov): it denies any split on the *general warrant* question and argues a facial civil challenge is a poor vehicle "unlike" a criminal defendant's challenge to a particular search. The Court called for a response in this criminal case three days later (Dec. 3). Two calls for response on the same subject within ten weeks, the second right after a BIO faulting the first vehicle on a ground this one cures, reads as real interest by at least one chambers. This is the decisive forward signal for moving well above the generic rate.
- *Chatrie* (2026) shows the current Court willing to take a digital Fourth Amendment question over a good-faith objection, as the petition stresses.

## What holds me down

- A call for a response takes one Justice; a grant takes four. Most called-for petitions are still denied.
- The Court has denied this subject repeatedly (*Cano*, *Aigbekaen*, *Alasaad/Merchant*, *Castillo*, and others the SG lists).
- **Vehicle.** The panel held in the alternative that good faith bars suppression and that Eta loses even under case-by-case review because the crime was transnational; the district court also found reasonable suspicion and inevitable discovery. The SG will say the answer cannot change the outcome. The search was a manual one, where even the Fourth and Ninth Circuits are least protective.
- Even if the Court takes the issue it may choose *Anibowei* or a later vehicle (e.g. *Alisigwe* from the Second Circuit, *Belmonte Cardozo* No. 26-6011) and hold this one; a hold ends in a GVR (counts as a grant) only if the petitioner side wins.

Netting these: about 0.23. A reader should discount me for leaning on the timing inference between the *Anibowei* BIO and this call for response — it is circumstantial — and for not having the government's response in this case, which the moment by definition lacks.

## Other claims

- `relist-increment` 0.97: the petition must be redistributed once the response arrives (masked for this moment anyway).
- `cvsg-increment` 0.01: the United States is the respondent.
- `summary-disposition-route` 0.20 (conditional on grant): the non-plenary path is a hold for a lead case followed by a GVR.
- `dissent-from-denial` 0.12 (conditional on denial): a subject on which Justices Gorsuch or Sotomayor might write, but writings on denial are rare.

## Inputs and degradation

Read the snapshot `2026-12-04.json`, `questions-presented.txt`, `petition.txt` (introduction, statement, split section opening, vehicle section), `lower-court-docket.txt`, and the case summary. `appendix.txt` and the body of `decision-below.txt` were not read in detail. No outcome for this case surfaced; no third-party forecast was sought. Commentary snippets in search results voiced general expectations that the Court will eventually take the issue; I did not treat those as forecasts of this petition and gave them no weight.
