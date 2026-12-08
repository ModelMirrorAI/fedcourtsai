# Reasoning — Oklahoma v. United States, No. 25-1325 (relist moment)

**P(any grant) = 0.66; label `granted`.**

## What the record shows
- Snapshot `2026-12-07.json`: paid petition by Oklahoma and other States from the Sixth Circuit's December 17, 2025 decision (on remand after a GVR in light of *FCC v. Consumers' Research*) again upholding the Horseracing Integrity and Safety Act against a facial private-nondelegation challenge. Distributed for 10/9/2026, rescheduled, distributed for 12/4/2026, then distributed again on Dec 7 for 12/11/2026 (three distribution entries; one true relist). Two cert-stage amicus briefs.
- `brief-in-opposition.txt`: neither respondent opposes review of the question. The Solicitor General and the Authority both say the enforcement question is the subject of a square split with the Fifth Circuit's 2026 remand decision (178 F.4th 224), that the Court should grant their own petitions from that decision (Nos. 26-199, 26-201), and that this petition should be **held**. Both say the rulemaking question is not certworthy (both circuits agree). The Authority adds that it "welcomes" review through either case and asks, if this petition is granted, for a limit to enforcement.
- `cert-reply.txt`: the States argue this is the better vehicle because of a latent finality/appellate-jurisdiction question in the Fifth Circuit case (a Rule 41(a) partial voluntary dismissal), and ask at minimum for a grant of all petitions and consolidation.
- `decision-below.txt` / `lower-court-docket.txt` (CourtListener match): published opinion, Sutton/Cole/Griffin panel, consistent with the petition's description. I did not lean on them beyond confirming posture.
- Forward-mode retrieval of the Court's own docket pages for 26-199 and 26-201: both were distributed for 12/4/2026 and both redistributed on Dec 7 for 12/11/2026 — the same track as this petition. The respondents there filed "responses" rather than oppositions. No disposition appears on any of the three dockets.

## Anchors
- `context.json`: band `high`, `cert_anchor.rate` 0.346; `cert_amicus_line` (arm `some`, n=501) 0.351.
- Statpack relist cut (paid scored segment): bucket 2 n=498 resolved, granted 28.5% + gvr 13.1%; bucket 3+ n=485, granted 23.1% + gvr 14.0%. Grant family about 37–42%.

## Adjustment
I go well above the ~0.35 anchor because of case-specific facts the anchor cannot see: all parties agree the enforcement question is certworthy; the federal government is itself a petitioner on the same question from a decision invalidating part of an Act of Congress, which the Court grants almost as a matter of course; and all three petitions were relisted together, the standard pre-grant pattern. The real question is not whether the issue is heard but whether **this** docket is granted or held.

My decomposition:
- Granted outright alongside 26-199/26-201 (consolidated or with a limited question): about 0.40. For: the Court rescheduled this petition to consider it with the Fifth Circuit petitions and relisted it with them; the jurisdictional wrinkle in the Fifth Circuit case gives a concrete reason to take a clean backup vehicle; State petitioners with experienced counsel; granting both sides of a split is common. Against: the SG and the Authority both ask for a hold, the Sixth Circuit petition adds a rulemaking question with no split, and the Court often takes only the government's petition.
- Held for the Fifth Circuit cases: about 0.58. A held petition resolves after the merits decision: GVR if the Court affirms the Fifth Circuit or changes the governing analysis, denial if it reverses on reasoning consistent with the Sixth Circuit. I put GVR given a hold at about 0.45 — the government defends the Act and *Consumers' Research* leaned toward upholding schemes with agency control, but the enforcement delegation is a harder case and several Justices are skeptical.
- Denied outright now: about 0.02.

0.40 + 0.58 × 0.45 ≈ 0.66. Label `granted` because a plenary grant (0.40) is the single likeliest grant-family route, ahead of GVR (~0.26); denial after a hold (~0.32) is the main way I am wrong.

## Other claims
- `relist-increment` 0.66: a held petition is redistributed after the lead decision (near certain given a hold); a grant on Dec 11 ends distributions, with some chance of a second relist first.
- `cvsg-increment` 0.01: the United States is already a party and has filed.
- `summary-disposition-route` 0.38: of my grant mass, about 0.26/0.66 is the GVR-after-hold route.
- `dissent-from-denial` 0.05: a denial would most likely be a routine post-hold denial.

## Where to discount me
The grant-vs-hold split is judgement, not a table. The merits forecast behind the GVR branch is uncertain. I did not read the Fifth Circuit petitions or responses themselves, only their dockets, so I do not know whether those respondents raised the jurisdictional issue or cross-petitioned on rulemaking.
