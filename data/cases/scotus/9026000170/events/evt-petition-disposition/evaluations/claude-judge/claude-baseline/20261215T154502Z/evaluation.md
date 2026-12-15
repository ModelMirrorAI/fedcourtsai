# Evaluation — claude-baseline, scotus/9026000170, evt-petition-disposition

Cert-stage cell (petition for certiorari, `moment: distribution`), graded blind from the staged alias.

Outcome: petition denied 2026-12-14 (standard denial, no noted dissent, distribution_count 3: Aug 26; Nov 17 for the Dec 4 conference; rescheduled Dec 3; Dec 7 for the Dec 11 conference). The United States filed a brief in opposition on Oct 28, 2026; petitioner replied Nov 12.

## Scores

- Predicted `denied` at P(grant) = 0.08; actual `denied` (`actual_granted` 0). `correct` = 1; `brier_score` = 0.08² = 0.0064.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are the harness's to stamp and are left null; the prediction froze `band: baseline` under `sal-v4`, so I refer only to the stamped segment base rate. `claim_scores` is likewise the harness's. No `semantic_grades` (cert cell, no semantic set declared).

## Reasoning quality — 0.85

The rationale is the strongest of the three. It anchors on the frozen baseline band's risk-set (`reached`) rate pooled over the strictly prior Terms the table renders — I rebuilt the statpack the cell was placed against (`statpack-at`, build 1c4f550b7b75) and the per-Term `reached` figures it used (3.9%–5.9%, n summing to 12,720) are the ones in that build, so the ~5.0% anchor is correctly derived. It then names the call for a response as the main upward adjustment and candidly labels the size of that lift as the least documented link (general knowledge, no statpack cut). The downward adjustments are concrete and drawn from the record: no possible circuit conflict, the rescinded Board policy, the Director's continued defence of the 314(d) bar, the unappealed companion judgments, and — its one piece of outside research — the June 2026 denial of the neighbouring Dolby petition with the government opposing. That last point was a real, pre-snapshot signal and proved a good guide: the government did oppose here and the Court denied. The treatment of the redistribution as procedural rather than a merits-interest relist is correct. Weaknesses: the CFR lift is asserted rather than sourced, the counsel-quality point is thin, and a 12% dissent-from-denial figure was on the high side for a petition it otherwise read as headed for a quiet denial. It also describes VLSI as an amicus 'already on file'; the docket as it now stands shows that brief was not accepted for filing, though the entry may have read differently on the Oct 6 snapshot the cell was given, so I do not weigh that heavily.

Base-rate use was checked against the statpack build the candidate was placed against (`uv run fedcourts statpack-at`, build 1c4f550b7b75, landed 2026-09-28), not the currently committed pack.

## Predicted reasoning — 0.9

Central claims: denial; the government's opposition and its grounds; the redistribution timing; no CVSG; no separate writing. I treated the government-response and timing calls as central because the document gives each its own section and commits to specifics a reader could have got wrong. All held: the SG filed a brief in opposition on Oct 28 arguing Cuozzo and Thryv and noting the withdrawn policy; the petition was redistributed Nov 17 for the Dec 4 conference ('mid-to-late November for a conference in the first half of December'), rescheduled once, redistributed for Dec 11, and denied Dec 14 — inside 'that conference or after at most one further relist'. The conditional content (question taken, plenary versus summary, the likely ground if granted) never came into play and earns nothing either way. Not quite 1.0: denial itself was the heavy favourite, and the third predicted government argument (relief would only unwind institution) I did not verify in terms. Grade 0.9.

## Leakage

Forward cell (context.mode forward, cutoff null, snapshot 2026-10-06; prediction created 2026-10-06, event resolved 2026-12-14). Log is fully captured (coverage 1.0). No retrieved_doc_date on or after resolution; no query reaches this petition's disposition. Web search and two web fetches concerned a different, already-decided petition (Dolby v. Unified Patents, No. 25-1011, denied June 22, 2026), disclosed in retrieval.md and reasoning.md: legitimate forward signal. Greps over data/cases excluded qp-topics; nothing under data/qp-topics was read. Two CourtListener searches were throttled (429). Graded `not_applicable`; `leakage_suspected` false.

## Big case — 0.2

Single reviewability question under 35 U.S.C. 314(d) (does the no-appeal bar cover the PTAB's refusal to decide a 312(a)(2) real-party-in-interest dispute). Matters to the patent bar and the PTO, and drew a call for a response, but there is no circuit conflict (Federal Circuit only), no accepted cert-stage amicus, the Office had already withdrawn the challenged policy, the relief sought was a remand for one RPI determination, and the petition was denied without noted dissent.
