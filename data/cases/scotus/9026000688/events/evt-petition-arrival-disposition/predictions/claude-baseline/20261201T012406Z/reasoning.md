# Reasoning — scotus/9026000688 (No. 26-688), arrival moment

**P(grant) = 0.13; call: denied.**

## What I read
- Snapshot `2026-12-01.json`: paid petition filed Nov 24 2026, docketed Nov 30; response due Dec 30. No distribution, no waiver, no amicus, no CVSG — the arrival state by definition, not a gap.
- `questions-presented.txt` and `petition.txt` (body read; appendix partly cut by the pipeline cap, which did not matter because the decision below was staged separately).
- `decision-below.txt`: the Ninth Circuit's published Feb 24 2026 opinion (Wardlaw, Mendoza, Johnstone; 168 F.4th 608) and the Aug 28 2026 order denying rehearing en banc with Judge Forrest's dissent, joined by Judge VanDyke. It matches the judgment the petition describes. `lower-court-docket.txt` confirms an en banc petition, denial, and a noted dissent.
- `same-question.json`: empty list — no pending or granted petition on the same question, so no hold/companion signal.
- No brief in opposition exists yet; I have only the petitioner's side.

## Anchor
`context.json` freezes band `baseline` (sal-v9) with `cert_anchor.rate` = 0.0518 (reached rate, ten prior Terms). That is the private-petitioner class floor the arrival guidance tells me to use. The `cert_amicus_line` `none` arm (0.027) is a floor, since briefs may still arrive. I start at about 5%.

## Adjustments up
- **Published opinion plus a dissent from denial of rehearing en banc** that expressly says the panel "created a circuit split" and departed from Volvo Trucks. A dissental of this sort is one of the stronger arrival-time markers a private petition can carry, and Forrest/VanDyke dissentals have drawn the Court's attention before.
- **Clean, single, purely legal question**: whether "substantially" in § 2(a) modifies "to injure, destroy, or prevent competition." It was preserved through a rejected jury instruction and a new-trial motion, and it was outcome-relevant (damages were tiny — $350,000 over nine years across ten plaintiffs, some awarded $0).
- **Business-case profile**: an antitrust rule from the Ninth Circuit that eases treble-damages liability; likely to attract Chamber/retail/manufacturer amici. The petition notes revived FTC and private RPA activity, which gives the question present importance, and the Court has previously construed the RPA narrowly in line with broader antitrust policy (Brooke Group, Volvo).
- The federal enforcement interest makes a CVSG plausible, and CVSG'd petitions grant at much higher rates.

## Adjustments down
- **The split is softer than advertised.** Most of the cited conflict cases are decades old (1951–1990), several are FTC-review cases, and they mostly recite "substantial" as part of the framework rather than squarely rejecting the Ninth Circuit's grammatical reading. The petition itself concedes the Court "has not addressed the precise statutory interpretation" and that the other cases arise in "differing factual and procedural settings." A competent BIO will say no circuit has held the opposite on the textual question and that the Ninth Circuit followed Morton Salt's lost-sales inference.
- The Court has not taken an RPA case in twenty years; the statute is litigated rarely, which undercuts "recurring."
- Small-dollar case; counsel is a capable appellate lawyer but not one of the repeat Supreme Court specialty practices whose petitions grant at elevated rates.
- Fresh conflict (2026): the Court may prefer percolation to see whether other circuits follow the Ninth.
- I have not seen the opposition.

Net: roughly 2.5× the anchor → 0.13. A reader should discount me most on the depth of the split, which I assessed from the petition and the dissental only; I did not independently read the cited circuit cases.

## Other claims
- `relist-increment` 0.96: the frozen count is zero, so any distribution for conference raises it; only a pre-distribution dismissal (e.g., Rule 46 settlement — conceivable in a ~$4M fee-driven case) defeats it.
- `cvsg-increment` 0.14: antitrust petitions with a federal-enforcement angle draw CVSGs at well above the docket rate, but still a minority outcome.
- `summary-disposition-route` 0.06 (given a grant): no intervening decision is in view; a summary reversal on Volvo is possible but unlikely for a textual question of first impression.
- `dissent-from-denial` 0.03 (given a denial): rare; the order-writers numbers are kept consistent with that.

## Retrieval
One corpus query (generic granted priors; uninformative for this question) and the committed statpack. No CourtListener MCP or web lookups. No outcome or third-party forecast surfaced.
