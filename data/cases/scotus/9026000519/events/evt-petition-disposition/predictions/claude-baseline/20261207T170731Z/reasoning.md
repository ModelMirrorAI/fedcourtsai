# Reasoning — Smathers v. North Carolina, No. 26-519 (cert, distribution moment, forward)

**P(grant) = 0.11; call: denied.**

## Inputs read
- Snapshot `2026-12-07.json`: paid petition filed Oct 14, 2026 from the Supreme Court of North Carolina (discretionary review denied; the reasoned opinion is the N.C. Court of Appeals', 929 S.E.2d 60). North Carolina waived (Nov 9); distributed once for the Dec 4, 2026 conference (Nov 10); **response requested Nov 17** (now due Jan 19, 2027 after an extension). No amicus briefs, no CVSG.
- `petition.txt` and `questions-presented.txt` (read the QP, statement and split section closely; skimmed the rest). `appendix.txt` was provisioned; I relied on the petition's description of the opinion below rather than reading the appendix in full.
- `context.json`: band `baseline` (sal-v10), `cert_anchor.rate` 0.052, amicus line (`none` arm) 0.027. `same-question.json` lists no similar pending petitions.

## Anchor and adjustments
- Anchor: the baseline band's reached rate, ~5.2%. The amicus-line "none" rate (2.7%) is a floor since amici can still arrive after a called-for response.
- **Up — response requested after a waiver.** At least one chambers wanted to hear from the State. The statpack has no cut conditioned on a call for response; from general knowledge, such petitions are granted at a rate several times the paid baseline but most are still denied. This is my largest adjustment and it is judgement, not a committed figure.
- **Up — counsel and question.** Filed by an experienced Supreme Court clinic (UCLA; counsel of record Stuart Banner). The QP is a clean First Amendment question on which the petition claims a split: Second Circuit (*Cornelio*) and Ninth Circuit (*Doe v. Harris*) against Illinois (*Minnis*) and Iowa (*Aschbrenner*) supreme courts, plus the Tenth Circuit and, per the table of authorities, 2026 decisions from the Sixth and Eighth Circuits that the petition places on the State's side. Most states have such laws. The court below itself conceded the statute reaches protected anonymous speech and declined a narrowing construction, which sharpens the legal question.
- **Down — split softness.** *Cornelio* was a pleading-stage ruling and *Harris* a preliminary-injunction ruling, on statutes that differ in detail (reporting window, disclosure safeguards); the State can plausibly argue the outcomes turn on statutory differences, not a different rule. All courts apply the same intermediate-scrutiny test, so the QP ("is this scheme narrowly tailored") can be painted as fact-bound application.
- **Down — vehicle.** A facial overbreadth challenge raised by a criminal defendant whose own conduct (an unreported Snapchat account used to send explicit photos, habitual-felon sentence) is unsympathetic and near the statute's core; the state supreme court issued no opinion; the public-disclosure provisions were never applied to him. The BIO is not yet filed, so I cannot assess preservation or other vehicle objections the State will raise — this is my main uncertainty.
- Net: roughly double the band anchor, 0.11.

## Other claims
- `relist-increment` 0.96: the docket shows one distribution; after the response (due Jan 19, 2027) the petition will be distributed again unless it is dismissed/withdrawn first.
- `cvsg-increment` 0.02: state criminal statute, no distinct federal interest (though federal SORNA has an internet-identifier provision, it does not involve public disclosure in the same way).
- `summary-disposition-route` 0.10 (conditional on grant): I know of no pending merits case that would support a GVR; a grant would most likely be plenary.
- `dissent-from-denial` 0.05 (conditional on denial); order-writers kept small and consistent with it, weighted slightly to Sotomayor, Jackson and Gorsuch.

## Retrieval / caveats
Corpus queries returned nothing case-specific (see `retrieval.md`). I did not check the live docket beyond the snapshot (dated today) and did no web search. I have no knowledge of this case's outcome.
