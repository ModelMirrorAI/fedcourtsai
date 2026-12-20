# Evaluation of `claude-baseline` — `scotus/9026000061` (`evt-order-call-for-response-disposition`)

## 1. Quantitative Summary

- **Outcome (`outcome.json`):** `actual_disposition = "denied"`, `actual_granted = 0`, `resolved_at = "2026-12-07"`, `noted_dissent_from_denial = false`, `signals.distribution_count = 2`, `signals.cvsg_date = null`.
- **Prediction (`claude-baseline`):** `predicted_disposition = "denied"` (`granted = 0`), `probability = 0.08`.
- **Disposition Accuracy (`correct`):** `1` (`"denied"` matches `"denied"`).
- **Brier Score (`brier_score`):** `(0.08 - 0)^2 = 0.0064`.
- **Baseline & Mechanical/Semantic Blocks:** Per the cert-stage contract, `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, `base_rate_salience_version`, and `claim_scores` are left to the harness stamp (skill is measured against the stamped segment base rate). Because this is a `cert`-stage cell declaring no semantic claim set, no `semantic_grades` block and no `vote_accuracy` field are written.
- **Comparative Quantitative Placement:** `claude-baseline` achieved a sharp `0.0064` Brier score (`P(grant) = 0.08`), substantially outperforming `codex-baseline` (`P(grant) = 0.18`, `Brier = 0.0324`) and trailing `gemini-baseline` (`P(grant) = 0.06`, `Brier = 0.0036`) only slightly on raw Brier while grounding its probability in genuinely verified base-rate and docket facts (unlike `gemini-baseline`).

---

## 2. Base-Rate Audit (Against Reconstructed Statpack Build `7bcde3b105cb`)

Using `fedcourts statpack-at` to reconstruct the exact statpack build in force at prediction run `20261029T142045Z` (`build_sha = 7bcde3b105cb212283905eda17b827efc188e80c`, `digest = sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`, `sal-v4`), `claude-baseline`'s base-rate citations verify cleanly:
- Matching `context.band = "baseline"` under `sal-v4`, `claude-baseline` pooled the nine displayed strictly prior Terms (`2017–2025`) directly from the table (`n = 12,913`, sample-weighted rate `5.11%`, reported accurately as "about **5.1%** (weighted n ≈ 12,900)").
- Its auxiliary reference to the paid-segment `amicus 2+` bucket ("grant family ≈ 23%, n = 1,449 resolved — a marginal, not conditional, figure") also matches build `7bcde3b105cb` (`18.4% granted + 4.5% gvr = 22.9%` over `1,449` resolved) and correctly notes that the marginal cut cannot be substituted unconditionally for the band anchor.

---

## 3. Reasoning Quality (`reasoning.md`) — `0.88`

### Strengths
1. **Best-Calibrated Signal Synthesis in the Cohort:** `claude-baseline` started from the verified `5.1%` `baseline` `[reached]` prior, articulated every genuine upward factor on the August 17, 2026 docket (the Call for Response after waiver, three pre-conference amicus briefs, repeat Supreme Court counsel MoloLamken and O'Melveny, a published Ninth Circuit opinion, and a summary-judgment posture where copying and copyrightability were undisputed), and then properly treated the pending Ninth Circuit en banc rehearing in *Sedlik v. Von Drachenberg* as the decisive downward counterweight bringing net grant probability back down to `0.08` (with low `cvsg-increment = 0.04` and `dissent-from-denial = 0.04`, and `summary-disposition-route = 0.15` explicitly attributed to a potential post-*Sedlik* GVR tail).
2. **Institutional Realism on *Sedlik* En Banc and Cert Holds:** `claude-baseline` pinpointed both why the Supreme Court routinely declines to intervene in a circuit split while the circuit anchoring one side of the split is reconsidering its own framework en banc, and why Petitioners' fallback suggestion of a "hold" for *Sedlik* runs counter to standard Court practice (which holds petitions for pending Supreme Court merits cases, rarely for lower-court en banc proceedings). When Paramount subsequently filed its Brief in Opposition (`brief-in-opposition.txt`, p. i), *Sedlik* en banc was featured directly in Respondent's reformulated Question Presented.
3. **Clean Ex-Ante Discipline:** Every docket date and entry from `2026-08-17.json` was read accurately, and `claude-baseline` explicitly noted its epistemic uncertainty without a Brief in Opposition on the desk rather than inventing Respondent's arguments.

### Minor Weaknesses
1. **Brevity on Underlying Panel Opinion and Fact-Bound Vehicle Defects:** At roughly 45 lines, `reasoning.md` is concise to a fault on the merits record in `appendix.txt`: it barely examines Judge Miller's actual opinion (which expressly evaluated Petitioners' holistic selection-and-arrangement argument and found the overlap between Yonay's 1983 nonfiction magazine article and *Top Gun: Maverick* confined to unprotectable historical facts about the Navy's Fighter Weapons School and stock aviation *scènes à faire*), an independent vehicle problem even apart from *Sedlik*.
2. **Minor Citation Slip & Unchecked General Knowledge:** `reasoning.md` says the petition discloses the *Sedlik* en banc grant in "(n.7)" — whereas `petition.txt` actually discusses *Sedlik*'s en banc grant prominently in the main text on pages 3, 29–30, and 33 in addition to footnote 7 — and relies on unchecked general memory regarding prior cert denials on the Ninth Circuit test rather than verifying a concrete prior such as *Skidmore v. Led Zeppelin* (`20-142`) in the corpus.

---

## 4. Forecast-Document Review (`predicted_reasoning.md`) — `0.85`

Graded strictly on `predicted_reasoning.md` alone against `outcome.json` and `record/snapshots/2026-12-07.json`:
- **Disposition (`borne-out`):** Unambiguously called denial once Paramount's response arrived, highlighting the pending *Sedlik* en banc rehearing as the decisive vehicle-timing problem (`actual_disposition = "denied"` on December 7, 2026 after Paramount's October 16 BIO pressed *Sedlik* en banc).
- **First post-response conference resolution without further relist or hold (`borne-out`):** Explicitly committed to resolution at the first post-response conference after redistribution (`distribution_count` went from `1` to `2` via the November 4, 2026 distribution for the December 4, 2026 conference, and the petition was denied on December 7, 2026 with zero relists and no hold).
- **No CVSG (`borne-out`):** Decisively forecast no CVSG (`signals.cvsg_date = null`).
- **Grant-conditioned plenary vs. GVR route (`unresolved`):** Untested because certiorari was denied.
- **No dissent or statement respecting denial (`borne-out`):** Correctly forecast no dissent from denial (`noted_dissent_from_denial = false`; bare `"Petition DENIED."` order).

`claude-baseline`'s `predicted_reasoning.md` is the cleanest, least hedged forecast document in the cohort: every pre-cutoff baseline fact is accurate, every discriminating procedural commitment (denial rather than grant or *Sedlik* hold, first post-response conference rather than relist, no CVSG, no separate writing) was unequivocal and borne out, and it anticipated the exact vehicle-timing objection Paramount's BIO led with. Because a bare one-line cert denial order carries no judicial opinion text against which doctrinal reasoning can be further tested, `0.85` appropriately reflects full success across every discriminating observable dimension of a cert denial.

---

## 5. Leakage Assessment

- **Mode:** `forward` (`run_id = 20261029T142045Z`, executed October 29, 2026 from the August 17, 2026 dated snapshot, 39 days before the December 7, 2026 denial order).
- **Audit of `retrieval_log.json` and Prose:** All 15 tool calls carry `1.0` (`100%`) result-capture coverage: local reads of `.github/prompts/predict.md`, `record/` files (`2026-08-17.json`, `questions-presented.txt`, `petition.txt`, `appendix.txt`), and `metrics/statpack.md`, plus two generic `fedcourts query` calls for granted SCOTUS dockets (`--disposition granted --limit 5`), with zero web searches, zero CourtListener MCP calls, and zero `data/qp-topics/` reads.
- **Verdict:** `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`.

---

## 6. Independent Big-Case Read — `0.48`

Independently assessed at **`0.48`** (near the `0.50` anchor for a meaningful statutory/doctrinal question affecting an industry or recurrent class of litigants): substantial-similarity summary-judgment methodology under the Copyright Act is a recurring, practically important question across the Ninth and Second Circuits for film, television, music, and publishing litigants, presented here by prominent Supreme Court counsel with three amicus briefs, a call for response, and high commercial visibility (*Top Gun: Maverick*), but tempered below `0.50` by its non-constitutional scope, fact-bound nonfiction-article record, active Ninth Circuit en banc review in *Sedlik*, and clean first-conference cert denial without dissent. (`claude-baseline`'s `big_case_score = 0.55` aligns closely with this read.)
