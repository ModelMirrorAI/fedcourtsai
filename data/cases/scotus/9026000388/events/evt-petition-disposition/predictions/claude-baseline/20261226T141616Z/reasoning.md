# Reasoning — Aubol v. Andeavor Logistics, No. 26-388 (cert, distribution moment)

**P(any grant) = 0.18; label: denied.**

## What I read
Snapshot `2026-12-26.json` (forward mode, no cutoff): petition filed Sep 10 2026; one cert-stage amicus brief
(Indian Land Tenure Foundation, two Sioux tribes, Great Plains Tribal Chairmen's Assn); BIO filed Dec 8 after an
extension (not waived); reply Dec 21; distributed once, for the Jan 8 2027 conference. No CVSG, no relist.
Provisioned documents read: questions presented, brief in opposition (front matter, intro, structure), cert reply
(in full), decision below (majority opening, treatment of the Tenth Circuit cases, Judge Grasz's partial dissent),
lower-court docket note (rehearing en banc denied, no dissent noted). I skimmed rather than read the full petition
body; the reply and BIO together state both sides' cert arguments. `same-question.json` lists no petitions.

## Anchors
- `context.json`: band `baseline`, `cert_anchor.rate` = 0.052 (reached rate, sal-v10, prior Terms).
- `cert_amicus_line` (arm `some`, n=2325): 0.163 — likely runs high for a baseline-band petition, as the prompt warns.
- Statpack cuts: amicus count 1 → ~15% grant family (n=1175); CVSG → ~35% grant family (n=167);
  relist bucket 1 → ~14%, bucket 0 → ~2%.

## Why above the 5% anchor
- Published, divided Eighth Circuit decision (Loken, joined by Smith; Grasz dissenting in part on exactly the QP).
- The United States filed an amicus brief below supporting the allottees' federal common-law trespass claim, and
  (per the reply) in March 2025 called the allottees the real parties in interest in the parallel *Tesoro* appeal.
  A federal interest this direct in an Indian-law case makes a CVSG a realistic first-conference outcome.
- A plausible conflict: I read *Nahno-Lopez v. Houser* (10th Cir. 2010) via CourtListener — it expressly construes
  allottees' complaint as "a federal common-law trespass claim" and adjudicates it (panel included then-Judge
  Gorsuch, per the reply). The Ninth Circuit language (*Agua Caliente*, *Milner*) is looser.
- Experienced Supreme Court counsel (Gershengorn, Jenner); respondent bothered to oppose fully; tribal amici.
- Justice Gorsuch's known interest in Indian-law questions.

## Why not higher
- The split is soft. The decision below and the BIO both note *Davilla* (10th Cir. 2019) n.2, which says it is
  "unclear" whether the Tenth Circuit ever formally recognised the claim or merely assumed it. The Court can call
  this a 1–0 or shallow conflict.
- Vehicle: the United States is already pursuing trespass and ejectment counterclaims as trustee over the same
  allotments in *Tesoro* (stayed); the Eighth Circuit remanded on consolidation; intervention appeals are pending.
  The BIO frames the ruling as interlocutory and practically limited. The reply answers this fairly well (narrower
  defendants/damages period, petitioners not parties), but it gives the Court and the SG an easy reason to wait.
- The Court is generally reluctant to expand federal common-law causes of action; the majority below fits that mood.
- Only one amicus brief; no states, no United States at the cert stage yet.

## Arithmetic
P(CVSG) ≈ 0.35. P(grant | CVSG) ≈ 0.38 (SG likely agrees on the merits given its position below, but could well
recommend denial on vehicle/shallow-split grounds given its own pending suit). P(grant | no CVSG) ≈ 0.07.
0.35×0.38 + 0.65×0.07 ≈ 0.18.

## Other claims
- `relist-increment` 0.45: a CVSG guarantees a later redistribution (0.35), plus ~0.15 chance of an ordinary relist
  among the non-CVSG paths.
- `cvsg-increment` 0.35: my largest uncertainty; the base rate of CVSGs is ~1%, so this is a strong case-specific
  call resting on the government's amicus participation below and trustee role. Discount accordingly.
- `summary-disposition-route` 0.05: no intervening decision; a summary reversal on a contested federal-common-law
  question is unlikely.
- `dissent-from-denial` 0.08, `order-writers`: Gorsuch is the only Justice with a meaningful chance of writing.

## Caveats
I have no knowledge of this case's outcome. No forecast by anyone else surfaced. Corpus query used only for a
generic priors read; it did not move the number.
