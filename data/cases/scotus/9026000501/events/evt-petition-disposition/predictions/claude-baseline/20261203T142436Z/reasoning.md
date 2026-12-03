# Reasoning — No. 26-501, Reguli v. Hetzel (cert stage, distribution moment)

**P(grant) = 0.01; call: denied.**

## What I read
- Snapshot `2026-12-03.json`: paid petition from the Sixth Circuit (No. 25-5579, judgment June 16, 2026, rehearing denied July 16, 2026). Two sets of respondents (both represented by the Tennessee Attorney General's office) waived a response; the City of Brentwood respondents filed a brief in opposition on Nov 13; reply filed Nov 30; distributed once, on Dec 2, for the conference of Jan 8, 2027. No call for a response, no CVSG, no amicus briefs, no relist.
- `questions-presented.txt`, the opening of `brief-in-opposition.txt` and of `cert-reply.txt`, and the first part of `decision-below.txt` (facts and procedural history). I only searched `petition.txt` for its split/conflict language rather than reading it through; it is also marked truncated. I did not read the BIO or reply bodies in full.
- `lower-court-docket.txt`: published opinion (Nalbandian, joined by Griffin and Bush), en banc rehearing petition denied, no dissent noted. This is a pipeline match from CourtListener; the caption, docket number and date agree with the SCOTUS docket.
- `same-question.json`: empty list — no similar pending or granted petition, so no hold candidate.

## Anchor
`context.json` freezes band `baseline` under `sal-v10` with `cert_anchor.rate` = 0.0518 (reached rate, ten prior Terms), and `cert_amicus_line.rate` = 0.0269 for the no-amicus arm (n = 10,350 resolved). The rendered `metrics/statpack.md` band table is headed `sal-v9`, not `sal-v10`; I therefore relied on the frozen `cert_anchor` (pooled from `statpack.json`, which does carry `sal-v10` rows) rather than the rendered table, and flagged the heading mismatch. Shape cross-checks from the statpack: Sixth Circuit petitions overall grant-family about 2.7%; paid petitions ending at zero relists about 1.8% grant-family; zero-amicus paid petitions about 3.7%.

## Adjustments (all downward)
- **No real split.** The questions presented ask the Court to "clarify" Heien v. North Carolina and apply Chiaverini to an alleged knowing omission of a statutory element from an indictment. The BIO says the petition cites no conflicting circuit decision; the reply answers by saying the disagreement concerns "how far beyond a traffic stop Heien should reach", which concedes there is no square conflict.
- **Fact-bound and error-correction framing.** QP 3 complains that the panel inserted unbriefed arguments at the Rule 12 stage; QP 2 is a prosecutorial-immunity question on settled Buckley/Imbler ground where an indictment's drafting is core advocacy.
- **Vehicle problems.** The Sixth Circuit opinion, as far as I read it, describes the state statute as posing a genuinely difficult interpretive question that a state trial judge resolved against petitioners twice; qualified immunity and alternative probable-cause grounds are asserted by respondents as independent bars.
- **Signals.** State respondents waived and the Court did not call for a response from them; no amici; no en banc dissent; counsel is a local firm rather than a repeat Supreme Court practice.

The no-amicus line (2.7%) is itself described as a floor for petitions that may still draw a brief; here briefing is closed and the case is on its first conference, so I go below it. I land at 1%. The residual is mostly a small chance of a hold/GVR I cannot see from here, plus general humility.

## Other claims
- `relist-increment` 0.03: one distribution on the docket; a further distribution needs a relist or reschedule, uncommon for this profile.
- `cvsg-increment` 0.002: no federal interest.
- `summary-disposition-route` 0.40 (conditional on a grant): if this petition were somehow granted, a GVR in light of some intervening decision is about as plausible as plenary review; this is roughly the historical cert-order share of grants and I have no case-specific view beyond it.
- `dissent-from-denial` 0.01 and small `order-writers` numbers, highest for Sotomayor and Jackson (official-immunity and malicious-prosecution interests) and Thomas/Gorsuch (immunity scepticism), all well under 1%.

## Where to discount me
I did not read the petition body or the full BIO/reply, so my read of the split claim rests on the QPs, the BIO introduction and table of contents, and the reply's opening. The corpus query I ran returned only generic recent grants and did not inform the number. No CourtListener or web retrieval was used.
