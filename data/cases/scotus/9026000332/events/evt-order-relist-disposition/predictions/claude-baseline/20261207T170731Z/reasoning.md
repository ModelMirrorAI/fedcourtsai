# Reasoning for my numbers

**P(grant) = 0.24.** Forward cell, band `elevated`, `distribution_count` 2, snapshot `2026-12-07.json`.

**Anchors.** `cert_anchor.rate` is 0.251 (elevated band, reached, ten prior Terms). The amicus line (`some` arm, n=771) is 0.399. The statpack relist cut, pooled over buckets 1 and up, gives a grant family of about 20% (bucket 1: 13.6% of 2,530; bucket 2: 41.6% of 498; 3+: 37.1% of 485). I end close to the band anchor and below the amicus line.

**What moves me up.**
- The petition was genuinely relisted (conference 12/4, redistributed 12/7 for 12/11), together with every other petition from the same Fifth Circuit judgment (26-199, 26-201, 26-335, 26-430; `related/` rows, relations `vided-party` and `vided-amicus`, which I read and confirmed as true companions) and with the Sixth Circuit petition No. 25-1325 (corpus lookup: also distribution count 2, conference 12/4).
- The lead petitions (the Authority's and the Solicitor General's) attack a holding that a federal statute's enforcement provisions are facially unconstitutional, with an acknowledged Fifth/Sixth Circuit conflict, and every party agrees they should be granted. A grant of those is close to certain, and a single relist before a grant is the Court's usual practice. A grant of the whole package, consolidated, is one live outcome.
- The reply argues that the Appointments Clause question is antecedent to the private-nondelegation question (whether the Authority is private at all), which gives the Court a reason to want it in the case.
- In the earlier round, this same petitioner's cross-petition (No. 24-489) was held and then GVR'd. A hold followed by a GVR counts as a grant here.

**What moves me down.**
- The relist signal is mostly about the lead petitions. A cross-petition riding with them shares the distribution entries without sharing the reason for them, so the band rate and the amicus line (one amicus, filed on all dockets by the same filer) overstate this petition's own strength.
- The Solicitor General and the Authority both oppose. The government's memorandum says no court of appeals conflicts on the Appointments Clause question (it was not raised in the Sixth Circuit). The Authority's opposition also raises a standing objection to the Gulf Coast plaintiffs' Appointments Clause claim.
- The decision below rejected the claim on Lebron grounds; I read the BIO and reply but only skimmed the petition and did not read `decision-below.txt` in full.
- Corpus prior: in Braidwood (No. 24-475) the respondent's cross-petition was denied the Monday after the government's petition was granted. Outright denial of a cross-petition when the lead is granted is common. Of the three cross-petitions, Texas's (a State petitioner, rulemaking question, also presented in No. 25-1325) looks the strongest; this one looks weaker.

**Rough decomposition.** Plenary grant with the lead cases about 0.14; held and later GVR'd about 0.10; denied (now or after a hold) about 0.76.

**Other claims.**
- `relist-increment` 0.5: no further distribution if disposed of off the 12/11 conference; a hold (redistributed after the lead decision) or another relist both count.
- `cvsg-increment` 0.01: the United States is already a party.
- `summary-disposition-route` 0.4, conditional on a grant: 0.10 / 0.24.
- `dissent-from-denial` 0.05; `order-writers` small, highest for Thomas and Gorsuch.

**Uncertainty and discounts.** The main unknown is how the Court packages six related petitions; I have no table for cross-petition outcomes and the Braidwood and 24-489 priors point in opposite directions. `lower-court-docket.txt` and `decision-below.txt` are pipeline matches; the case number (23-10520) and judgment date (June 11, 2026) agree with the Supreme Court docket. `same-question.json` listed no petitions. Web searches surfaced no disposition and no forecast of this case.
