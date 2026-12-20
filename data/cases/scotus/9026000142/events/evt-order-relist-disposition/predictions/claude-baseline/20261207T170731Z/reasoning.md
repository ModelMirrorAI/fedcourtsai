# Reasoning — United States v. Carroll, No. 26-142 (relist moment)

**P(grant) = 0.58.**

## What I read
- Snapshot `2026-12-07.json`: paid petition by the United States (Acting SG Mooppan; the SG is recused), BIO filed Oct 30 (consolidated with No. 26-141), reply Nov 16, distributed for the Dec 4 conference, then redistributed on Dec 7 for the Dec 11 conference. That is a true post-conference relist, not a pre-conference reschedule. Two distributions; one amicus brief (David Boyle); no CVSG (the United States is the petitioner, so none will come).
- `questions-presented.txt`, the opening of `brief-in-opposition.txt`, the whole of `cert-reply.txt`, and the en banc references in `petition.txt`. I skimmed rather than read `decision-below.txt` and the full petition and BIO bodies.
- `record/related/26-141.json` (relation `vided-party`): Trump's own petition from the same Second Circuit judgment, on the same schedule and relisted the same day. I treat the two as moving together.
- `lower-court-docket.txt`: rehearing en banc denied 2026-04-29 with a dissent; the petition and reply say Judge Menashi dissented, joined by then-Chief Judge Livingston and Judge Park.
- `same-question.json`: empty list, so no same-question petition informs this.

## Anchor
- `context.json`: band `federal`, `cert_anchor.rate` 0.731 (reached rate, prior ten Terms). `cert_amicus_line` 0.836 for the `some` arm (n=61), which I weigh lightly: the single amicus brief here is from a serial pro se filer, so it is not the stakes signal that arm usually carries.
- Statpack relist-count cut (paid scored segment, all Terms, a shape rather than a strict anchor): bucket 1: n=2530 resolved, granted 8.3% + gvr 5.3%; bucket 2: n=498, 28.5% + 13.1%; bucket 3+: n=485, 23.1% + 14.0%. The distribution count of 2 here is one real relist. For a federal-petitioner petition a first relist is the Court's ordinary pre-grant step, so the relist does not pull me below the band anchor by itself.

## Adjustments from 0.73
Down:
- The Court denied Trump's petition in the sibling case on the $5 million verdict (No. 25-573) on 2026-06-29 with no noted dissent, after holding it for months, and denied rehearing on 2026-08-17 (corpus lookup and web search; this predates my snapshot and concerns a different docket). That shows limited appetite for this litigation, though that petition raised evidentiary questions, not immunity or the Westfall Act, and the United States was not a petitioner.
- Vehicle problems the BIO presses: the Second Circuit gave three independent grounds for refusing post-trial substitution (statutory timing, waiver by the Government's earlier withdrawal of certification, and docket-management or forfeiture discretion); no circuit split is claimed; post-trial substitution is said never to have been attempted before, so recurrence is doubtful. This is close to error correction on a one-off posture.
- A relist can also mean a Justice is writing a dissent from denial rather than a grant forming.

Up or holding:
- The petitioner is the United States, and the Court grants its petitions at a high rate; the liability is against a sitting President for statements the Government certifies were official; three Second Circuit judges dissented from denial of en banc review; the reply's textual argument (a "before trial" limit on removal but not on substitution) is the kind this Court takes seriously.
- The companion petition, No. 26-141, raises the standard for waiver of presidential immunity after Trump v. United States, and the Government argues granting here lets the Court avoid that constitutional question. If the Court takes 26-141 it very likely takes or holds this one; either way this petition's fate is tied to it.

Net: 0.58. I label it `granted` (plenary) because a GVR "in light of Trump v. United States" is an awkward fit: that decision predates the Second Circuit's 2025 rulings, which already addressed it.

## Other claims
- `relist-increment` 0.50: if a grant comes off the Dec 11 conference there is no further distribution; otherwise another distribution is nearly certain (a dissent from denial in preparation, or a record call).
- `cvsg-increment` 0.01: the United States is the petitioner.
- `summary-disposition-route` 0.13 given a grant: the Government asks in the alternative for a GVR alongside 26-141, and a summary reversal is conceivable, but plenary review is far likelier for a question this visible.
- `dissent-from-denial` 0.60 given denial: a denial after a post-conference relist of a Government petition usually comes with a writing. `order-writers` is spread mainly over Alito, Thomas, Kavanaugh and Gorsuch and sums to roughly my unconditional chance of any writing.

## Where to discount me
- I did not read the full petition, BIO or decision below, so my view of the three independent grounds rests on the parties' characterizations.
- The band anchor has small per-Term n (12 to 43), and this case is unusual enough that the population rate may fit it poorly in either direction.
- I saw no report of the Dec 7 order list beyond the redistribution entry on the docket.
- Corpus tooling worked; one `--era` query failed on a bad era token and I did not retry it.
