# Reasoning for my numbers

**P(any grant) = 0.40; label `denied`.**

## What I read
Provisioned inputs only for this docket: the snapshot `2026-12-03.json`, `context.json`, `questions-presented.txt`, `petition.txt` (the hold section and the split discussion; not every page), `brief-in-opposition.txt` and `cert-reply.txt` in full, `decision-below.txt` (the first nine of fourteen pages closely), and `lower-court-docket.txt`. The decision below matches the judgment the petition describes (4th Cir. No. 25-1669, June 5, 2026, Heytens, J., joined by Rushing and Floyd). I did not read the appendix or the four amicus briefs. `same-question.json` lists no matching petitions. Mode is `forward`.

## Anchor
- `context.json`: band `baseline`, `sal-v10`, one distribution, no CVSG, `cert_anchor.rate` 0.052. That is the baseline I am scored against.
- `cert_amicus_line.rate` 0.163 (arm `some`, 2,318 resolved) — four amicus briefs (AHCA/NCAL, NCLA, Manhattan Institute, Cato).
- Statpack cuts for shape: amicus `2+` bucket grant family 22.7% (n=1,459 resolved); Fourth Circuit petitions about 2.8% grant family (n=3,287).

## Why far above the anchor
This is a near-certain hold, and the outcome turns on another case.
- The Solicitor General does not ask for denial. The response says the judgment is correct but the Fourth Circuit's reasoning was "wrong" (it relied on *Atlas Roofing*, which the government did not cite and has disavowed), and asks the Court to hold the petition for *Sun Valley Orchards* (No. 25-966). It says a GVR would be appropriate if the Court rejects the privilege theory there, and a denial if the Court accepts it or does not reach it.
- The petition itself asks for a hold "at a minimum".
- The corpus row for No. 25-966 confirms cert was granted April 27, 2026 and the case is undecided; the reply says it was argued November 10, 2026.

So my number is roughly P(held) × P(GVR or grant | *Sun Valley* outcome):
- Held: about 0.93. Outright denial in December about 0.05; outright grant about 0.02.
- *Sun Valley* goes against the government in a way that rejects or cuts back the privilege theory: about 0.42, and then GVR about 0.8 (the SG has conceded it).
- Government wins: about 0.58, and then a grant family outcome about 0.12 (a GVR because the opinion restates the public-rights test, or a rare plenary grant on *Atlas Roofing*).
- 0.93 × (0.42 × 0.8 + 0.58 × 0.12) + 0.02 ≈ 0.40.

## Why not higher
- The government is the petitioner in *Sun Valley*, and its privilege theory rests on *Oceanic Steam* and on scholarship that Justices in the *Jarkesy* majority have cited; the H-2A program is an immigration program, which is the strongest setting for that theory. In June 2026 the Court also reversed the Fifth Circuit in *FCC v. AT&T* (No. 25-406; corpus row shows `merits_judgment: reversed`), a government win in a related Seventh Amendment case. I did not read that opinion, so I give it little weight.
- No real circuit conflict on this statute. The Fifth Circuit's *Texas Tobacco Barn* concerns a different scheme.
- The government's disavowal of *Atlas Roofing* makes this a poor vehicle for overruling it.

## Why not lower
- The Fourth Circuit rested on *Atlas Roofing*, which both parties now say was the wrong analysis. Almost any *Sun Valley* opinion that restates the public-rights test gives a reason to send the case back.
- Third Circuit ruled against the government below in *Sun Valley*, and the reply reports sceptical questions from several Justices at argument. That account is the petitioner's and I discount it.

## Other claims
- `relist-increment` 0.90: a held petition is distributed again after the lead case is decided. The misses are an outright denial in December, or a GVR entered without a new distribution entry.
- `cvsg-increment` 0.005: the United States is already the respondent.
- `summary-disposition-route` 0.90: conditional on a grant, a GVR is by far the likeliest form.
- `dissent-from-denial` 0.10 and `order-writers`: Gorsuch and Thomas are the Justices most likely to write on *Atlas Roofing*; all numbers small.

## Where to discount me
- The whole forecast is a forecast of *Sun Valley*, which I have not read the briefs or transcript of. My 0.42/0.58 split there is judgement, not a base rate.
- The label is close to a coin flip; `denied` at 0.40.
- The statpack's band table is headed `sal-v9` while my context is `sal-v10`. I used the frozen `cert_anchor` (flagged, info).
