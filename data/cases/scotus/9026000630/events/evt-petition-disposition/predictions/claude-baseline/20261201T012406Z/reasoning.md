# Reasoning — scotus/9026000630 (No. 26-630), Mullin v. Guerrero Orellana

**Call: P(any grant) = 0.57, most likely route a GVR after a long hold.**

## What I had

- Snapshot `2026-12-01.json`: Solicitor General's petition filed Nov 10, 2026 from the First Circuit (Nos. 25-2152, 26-1094, judgment Aug 13, 2026); respondent (ACLU counsel) **waived** a response on Nov 19; distributed once, for the Dec 11, 2026 conference. No amicus briefs, no CVSG.
- `context.json`: forward mode, band `federal` (sal-v9), `cert_anchor.rate` 0.731, amicus line (arm `none`) 0.689, distribution count 1.
- The docket is paper-only (Rule 34.6), so no petition, QP or other party filing was staged; `same-question.json` has `petitions: null`. I did not see the government's petition text. My reading of what it asks is inference, not text.
- `decision-below.txt` (CourtListener match; caption, numbers and date agree with the SCOTUS docket): a divided First Circuit panel (Montecalvo, joined by Lynch; Dunlap dissenting) held that a noncitizen who entered without inspection years ago is not "seeking admission", so detention is governed by 8 U.S.C. § 1226(a) (bond hearing available), not § 1225(b)(2)(A) (mandatory detention), and affirmed classwide relief. The dissent notes the question "will doubtless be resolved by the Supreme Court." `lower-court-docket.txt` shows no en banc petition.

## What retrieval added (forward mode)

- Corpus lookup and the Court's docket: **No. 26-104, Rhoney v. Barbosa da Cunha** (CA2), the government's petition on the same § 1225(b)(2)(A) question, was **granted on Oct 1, 2026**; merits briefing runs to at least mid-January 2027, with no argument date set yet. **No. 25-1415, Putra v. Lopez-Campos** (CA6, same question plus due process) was distributed for the same Sept 28 conference and has sat without action since — the signature of a hold.
- News coverage of the Oct 1 grant confirms the question and the split (most circuits against the government; the Fifth and Eighth for it).

## Why 0.57

This petition almost certainly asks the Court to hold it for Barbosa da Cunha (the SG has filed the same kind of follow-on petitions in parallel cases, and the respondent's quick waiver fits a petition nobody expects to be decided on its own). So its fate is nearly a function of the lead case:

- P(government prevails, in whole or in material part, in Barbosa da Cunha) ≈ 0.58. For the government: a plausible textual argument from the § 1225(a)(1) "deemed an applicant for admission" clause, endorsed by two circuits and by dissenters in three others, a Court that has been receptive to the government in recent immigration cases, and the Court taking the government's petition. Against: seven circuits and thousands of district rulings the other way, thirty years of contrary agency practice, the superfluity problem with § 1226(c) and its 2025 amendment, and Jennings v. Rodriguez's description of § 1226 as covering those already in the country. I hold this number loosely.
- P(GVR or other grant here | government wins) ≈ 0.95; P(grant | government loses) ≈ 0.03 (essentially a denial); small extra mass for a mootness vacatur or a partial ruling leading to a GVR anyway.

0.58 × 0.95 + 0.42 × 0.04 ≈ 0.57.

This is below the `federal` band anchor (0.73) and the amicus-line reference (0.69). I depart from the anchor deliberately: the band's rate pools SG petitions the office chose on their own merits, while this one's outcome is tied to a single pending merits case that I rate as only modestly better than a coin flip for the government.

## Other claims

- `relist-increment` 0.87: one distribution so far. A held petition shows no docket activity until the lead case is decided, then is distributed again for the clean-up conference. The misses are a straight denial on Dec 14 (unlikely with the lead case pending), dismissal/withdrawal, or a disposition without a new distribution entry.
- `cvsg-increment` 0.01: the United States is the petitioner.
- `summary-disposition-route` 0.95 given a grant: a grant here would be a GVR; plenary consolidation is unlikely this late and with a response waived.
- `dissent-from-denial` 0.04 and `order-writers`: held-case orders rarely draw writing; slightly more weight on Sotomayor and Jackson (a noted dissent from a GVR) than on others.

## Where to discount me

- I never saw the petition; if it raises a distinct question (e.g. classwide relief under § 1252(f)(1)) the Court could treat it differently.
- The merits forecast for the lead case drives everything and is my own judgment, formed without the merits briefs.
- No one else's forecast of this case was sought or seen.
