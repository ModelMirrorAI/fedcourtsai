# Reasoning — Trump v. Carroll, No. 26-141 (cert, distribution moment, forward)

**P(grant) = 0.56.**

## What I read
- Snapshot `2026-12-07.json`: paid petition from CA2 (No. 24-644, the $83.3M "Carroll I" judgment); one amicus brief (a pro se filer); BIO filed Oct 30 (consolidated, "VIDED"); reply Nov 16; distributed for the Dec 4 conference and, on Dec 7, redistributed for Dec 11. That is two distributions and one genuine relist after a conference that actually sat.
- `record/related/26-142.json` (relation `vided-party`): the United States' own petition from the same CA2 docket, on the Westfall Act substitution question, filed by the Solicitor General. Its staged snapshot stops at the Dec 4 distribution; a corpus lookup (`fedcourts query --docket-number 26-142`) shows it too now sits at two distributions with a Dec 11 conference, so the pair is moving together. I read it as a true companion.
- Questions presented, the BIO's questions/introduction/table of contents, and the opening of the reply. I did not read the full petition or BIO bodies closely; my read of the vehicle arguments comes from those parts.
- `same-question.json`: empty list — nothing to rest on.

## Anchors
- Frozen band `elevated`, `cert_anchor.rate` 0.25 (the yardstick). `cert_amicus_line` 0.40 (arm `some`, n=771) — but the single amicus brief here is a serial pro se filer's, so I give that line little weight as a stakes signal.
- Statpack relist cut (terminal counts, a shape only): bucket 2 → granted 28.5% + GVR 13.1% (n=498).
- `federal` band reached rates (the companion's class, not this caption's): roughly 57–96% per Term over OT2017–OT2025.

## Adjustments
Up from 0.25:
1. The Solicitor General is a co-petitioner in the companion, asserting institutional harm to the Presidency. The Court grants a large majority of SG petitions, and the two petitions come from one judgment; a grant in 26-142 would very likely carry 26-141 at least in part (or hold it for a later GVR, which also resolves as a grant).
2. The relist followed a real conference. The modern Court almost always relists once before granting, so surviving the first conference is the necessary first step toward a grant.
3. Three judges (Menashi, Park, Livingston) dissented from denial of rehearing en banc on the immunity-forfeiture point (per the reply), and the subject — first damages liability on a President for in-office statements, $65M of it punitive — is the kind of separation-of-powers question the Court has taken without a split (Nixon v. Fitzgerald, Clinton v. Jones, Trump v. Vance, Trump v. United States).

Down / restraint:
1. The Court denied cert in the sibling case, No. 25-573 (the $5M verdict), on June 29, 2026 without noted dissent, after many distributions, and denied rehearing in August. That petition raised evidentiary questions, not immunity, so it is weak evidence about this one — but it shows the Court is not reflexively receptive to this litigant in this dispute.
2. Real vehicle problems the BIO presses: the immunity holding below is a forfeiture/waiver ruling (the defense was first raised three years in, after a letter to the state court that the BIO characterizes as a disclaimer); the Helstoski "explicit renunciation" theory is said to have been raised only on the second appeal; QP2 (official-act status of the statements) was not decided below; and CA2 gave three independent grounds for rejecting post-trial Westfall substitution.
3. A single relist is also what a denial with a dissenting opinion in preparation looks like. Justices Thomas and Alito are plausible authors. I cannot distinguish the two from the docket.

Net: I put grant slightly better than even. The SG's participation and the institutional stakes outweigh the vehicle problems in my judgment, but not by much.

## Other claims
- `relist-increment` 0.50: if the Court grants, it often does so after one relist (no further distribution); a dissent-from-denial or a reformulated-question grant typically takes more. Roughly balanced.
- `cvsg-increment` 0.01: the United States is already before the Court as petitioner in the companion; a CVSG would be pointless.
- `summary-disposition-route` 0.10 (given a grant): a summary vacatur on the forfeiture standard, or a hold-then-GVR behind 26-142, are possible but plenary review is the natural route for a first-impression presidential-immunity question.
- `dissent-from-denial` 0.60 (given a denial): a denial after a relist of a petition joined by the SG and backed by three en banc dissenters would likely draw a writing, though the silent denial in No. 25-573 keeps me well short of certainty.
- `order-writers`: mostly the denial branch (0.44) times each Justice's chance of writing; small mass on Sotomayor/Jackson for a writing on a grant or summary order.

## Outcome knowledge / leakage
Forward cell. Web searches surfaced no claim that this petition has been decided; the docket shows a relist on Dec 7. The denial in No. 25-573 predates the snapshot and is cited in the BIO. I did not look for or see anyone's stated odds for this petition; one search snippet (a video description) listed the possible outcomes without a prediction.

## Where to discount me
The grant-vs-dissent reading of a single relist is the crux and is not observable. My sense of the SG's success rate comes from the statpack's `federal` band, a different caption class than this petition's. I did not read the decision below (none was provisioned).
