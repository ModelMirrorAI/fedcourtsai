# Evaluation — codex-baseline

Cert-stage cell (`moment: response-requested`), TMX Finance Corporate Services v. Spicher. Outcome: petition **denied** on 2026-12-07 after one further distribution (count 2), no CVSG, no noted dissent.

- Predicted `denied`, P(grant) = 0.14 → `correct` = 1, `brier_score` = 0.0196.
- The segment base rate, its basis and the skill score are the harness's to stamp and are left null here. Votes are not scored on a cert cell; no semantic set is declared.

## Reasoning (`reasoning_quality` = 0.7)

The call was right: `denied` at P(grant) 0.14 against a denial (Brier 0.0196). The rationale is disciplined about what it knew: it anchors on the frozen band's strictly-prior reached rate, labels the lift to 14% as a judgmental response-request adjustment rather than a measured effect, and lists sound reasons for restraint (unpublished Fifth Circuit opinion, no en banc poll, a possible forfeiture noted by the panel, a split that may reflect different settings, unresolved personal-jurisdiction issues below). It also correctly declines to treat terminal relist buckets as forward hazards. What holds it below the top: the upward adjustment was the largest of the three and was the least supported by case-specific reasoning — the document's own list of weaknesses argues for a smaller lift than it took — and it treated the companion petition only as a petition-reported relationship without working it into the estimate. Sound and honest, somewhat over-weighted on the response request.

## Predicted reasoning (`predicted_reasoning_quality` = 0.6)

Central claims: the denial, the further distribution, no CVSG, and no separate writing — all borne out. The document is careful but commits to little beyond the modal path: "one further distribution, with a second possible" and probabilities for each increment, with most of its length on conditional if-granted content (question framing, GVR-behind-companion route) that never came into play and earns neither credit nor penalty. Right in direction with modest specificity, so a little above the generic anchor: 0.6.

## Leakage

Forward cell (log mode forward; prediction created 2026-10-29, event resolved 2026-12-07). Checked the log and prose for this petition's own disposition surfacing as decided: none. Only dated retrieval is a corpus query (retrieved_doc_date 2026-03-20) returning unrelated grants; three web searches (unobserved results) queried Sprint v. Jacobs and Harper, not this docket; a CourtListener citation search was throttled. The candidate states it did not retrieve this petition's later docket. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.3: a narrow abstention question from an unpublished decision, with no amici on this docket and a silent denial.
