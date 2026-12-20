# Evaluation of `gemini-baseline`

## Outcome and Quantitative Accuracy

On December 14, 2026, the Supreme Court denied certiorari without noted dissent (`actual_disposition: "denied"`, `actual_granted: 0`, `noted_dissent_from_denial: false`), after two post-briefing redistributions brought `distribution_count` from 1 to 3 with no CVSG (`cvsg_date: null`). `gemini-baseline` predicted `"granted"` (`correct = 0`) with `probability = 0.70`, resulting in `brier_score = 0.49`, substantially worse than the stamped segment base rate.

## Reasoning Quality (`0.24`)

`gemini-baseline`'s single-paragraph `reasoning.md` correctly recognized the high public salience of Louisiana's Ten Commandments display statute (H.B. 71), the conditional framing of the State's petition, and the July 28, 2026 response request following respondents' initial waiver. However, its rationale for jumping to `P(grant) = 0.70` rested on two foundational errors:

- **Misreading the procedural posture and assuming a nonexistent plaintiffs' main petition on H.B. 71:** `gemini-baseline` asserted that "the Court is highly likely to grant the plaintiffs' main petition to address the constitutionality of the law," treating No. 25-1360 as a cross-petition to a main *Roake* petition challenging H.B. 71. Having sampled only short slices of `petition.txt`, `gemini-baseline` missed what the petition itself (and later `cert-reply.txt` at p. 1) made explicit: the *Roake* plaintiffs filed **no** certiorari petition from the en banc Fifth Circuit's ripeness vacatur; Louisiana's petition was conditioned instead on the Court granting review in the **Texas** companion case (*Nathan v. Alamo Heights ISD*), where the en banc Fifth Circuit had *upheld* Texas's statute on the merits; and Section I of Louisiana's own petition argued at length that certiorari was unwarranted across the cluster.
- **Base-rate lookup error:** Checked against the statpack build in force when `gemini-baseline` ran (`1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5`, `sal-v4`, reconstructed via `fedcourts statpack-at` because the currently committed pack is `sal-v10`), `gemini-baseline` wrote that "The prior-Term salience band for a `state` petition is 18.8% (reached 37.0%)." In build `1c4f550b7b75`, `18.8% (n=16) [reached 37.0%, n=27]` is the **2025** row—this docket's **own** Term (`context.term = 2025`, No. `25-1360`), not a strictly prior Term (`< 2025`), and a small partial-Term row rather than the pooled strictly-prior `2017–2024` risk-set anchor. Compounding both errors produced an overconfident `0.70` grant forecast with no analysis of the lack of a circuit split or active percolation.

## Predicted Reasoning (`0.18`)

`gemini-baseline`'s `predicted_reasoning.md` missed its central disposition call in direction while getting two subsidiary procedural calls right:

1. **Grant alongside a plaintiffs' main petition:** Central and `not-borne-out`. The Court denied the petition on December 14, 2026, and no plaintiffs' main petition from the *Roake* / H.B. 71 judgment existed.
2. **At least one further distribution after the October 2026 response:** `borne-out` (`distribution_count` rose from 1 to 3), though largely entailed by the docketed October 19 response due date that overtook the initial September 28 conference distribution.
3. **No CVSG:** `borne-out` (`cvsg_date: null`).

The remaining remarks—plenary review rather than summary disposition if granted, and a "possible" conservative dissent from denial if the Court denied the cross-petition while granting the main petition—were conditioned on grant events that did not occur and remain `unresolved` (`noted_dissent_from_denial` was `false` on the actual denial). Under the rubric, a forecast whose central disposition call is wrong in direction on a mistaken procedural premise, offset only by a near-entailed post-response redistribution call and a routine no-CVSG call, sits between `0.0` and `0.25` at `0.18`.

## Leakage and Retrieval Hygiene

Clean on forward leakage (`mode: "forward"`, recorded `2026-10-06T00:45:00Z`, over two months before the `2026-12-14` denial). Every tool call in `retrieval_log.json` carries `result_capture: "unobserved"` (`result_capture_coverage: 0.0`, the standing telemetry shape for that engine); grading on the logged queries confirms only local file/statpack reads and a single pre-decision web search (`"Cade Brumley" "Darcy Roake" Ten Commandments Fifth Circuit`), with no `data/qp-topics/` reads or outcome material.

**Hygiene discrepancy:** `gemini-baseline`'s self-reported `retrieval.md` lists ``- `fedcourts query` (via statpack lookup)``, whereas `retrieval_log.json` shows no `fedcourts query` invocation—only shell `grep` commands against `metrics/statpack.md` (consistent with its own `tooling.json` write call recording `used_corpus_query: false`).
