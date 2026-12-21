# Reasoning: why P(relief granted) = 0.02

**What I read.** The snapshot `2026-12-18.json` (one entry: application for a stay submitted to Justice Kagan, Dec 17 2026) and the provisioned `application.txt` (54 pages, not truncated). `context.json`: forward mode, interim stage, arrival moment, band null (as expected for an application), no response requested, not referred, 0 amicus.

**The ask.** Private applicants (a judgment debtor in Chapter 7 and his spouse) ask to stay the Ninth Circuit's mandate pending a cert petition. Below, the district court denied a Rule 60(b)(5) motion claiming a ~$19M judgment confirming a Chinese arbitral award had been satisfied by pre-arbitration repayment; the Ninth Circuit affirmed in an unpublished memorandum, denied rehearing (Dec 7), and denied a stay of the mandate (Dec 14).

**Anchor.** From `metrics/statpack.json` interim per-Term rows, finer reading, application-Terms 2016–2025 (the ten strictly before OT2026): 156 granted / 1337 resolved = 11.7%, `finer_unread` zero in every Term (unparsed: 15 in 2016, 1 in 2017, else 0). This clears the floor of 50. The applicant-class table refines that: private, non-capital applicants 7.0% (63/906); I leaned on that cell rather than the margin. The caption class (private) matches my own reading.

**Adjustment down to 0.02.** Within the private non-capital cell, grants concentrate in cases with constitutional or public stakes, election or regulatory disputes, and applications that draw a requested response. This one has none of those features:
- The decision below is an unpublished, non-precedential memorandum; the claimed "conflict" is with general statements in Ninth and Second Circuit cases and an Eleventh Circuit FAA (domestic) case, not a square split on Convention judgments. Reasonable probability of cert is low.
- By the application's own account, the repayment evidence predates the arbitration and was not presented there (applicants say they lacked notice); that makes the Rule 60(b)(5) theory look like a collateral attack on the award, which weakens the "fair prospect of reversal" showing.
- The asserted harm is monetary: allowance of a claim in a bankruptcy and distribution to creditors. Money harm is classically not irreparable, though distribution abroad gives it some colour.
- The court of appeals already denied the same stay.
Ordinary private civil stay-of-mandate applications like this are almost always denied by the Circuit Justice alone without a response. I leave 2% for an administrative stay or a surprise.

**Ladder claims.** Response requested 0.05 (Justice Kagan seldom calls for responses on such applications; the monetary-distribution angle is the only thing that might prompt one). Referral 0.05 (essentially the chance of a Rule 22.4 renewal to another Justice, which is then referred, plus a small chance of direct referral). Amicus 0.01. Order-writers near zero for each Justice.

**Uncertainty / discount.** I did not verify the cited cases' holdings independently or read the Ninth Circuit docket; my forecast does not turn on them. I did not check the live docket for entries after Dec 17. The corpus query I ran returned only generic recent denied applications and did not shape the number.
