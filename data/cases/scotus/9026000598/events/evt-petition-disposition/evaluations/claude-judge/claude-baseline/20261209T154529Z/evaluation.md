# Evaluation: claude-baseline — scotus/9026000598, evt-petition-disposition

Cert-stage cell. Outcome: petition denied on December 7, 2026 after one distribution (conference of December 4), no CVSG, no noted dissent.

## Scores

- `correct` = 1 (predicted `denied`, actual `denied`)
- `brier_score` = 0.000016 (probability 0.004 against `actual_granted` 0)
- `reasoning_quality` = 0.78
- `predicted_reasoning_quality` = 0.7
- Base rate, skill and claim scores are the harness's and are left unset. No vote accuracy on a cert cell; no semantic grades on a cert cell.

## Reasoning

The call was `denied` at 0.4%, and the petition was denied (correct = 1, Brier 0.000016).

`reasoning.md` is compact and sound. It identifies the right denial markers: pro se petitioner, error-correction framing with no split alleged, Solicitor General waiver with no call for a response, diffuse questions, and the structural reason a split is unlikely (Tax Court whistleblower appeals default to the D.C. Circuit). It names the panel correctly (Henderson, Rao, Walker — confirmed in the staged appendix) and states the holding below accurately. It gives the modest upward considerations (published opinion, appointed amicus, a line the circuit has revisited) rather than ignoring them, and it noticed and sensibly explained the January "filed" date against the November docketing.

Limits: it says outright that it did not read the appendix beyond confirming it exists, so its account of the IRS's stated reason and of the rehearing orders is thinner than it could have been; it did no precedent work at all (its one corpus query was, in its words, run for form); and it misses the mismatch between question 1 and the actual holding. The candour about each limit is to its credit. The analysis is correct but mostly generic markers rather than case-specific insight. reasoning_quality 0.78.

## Predicted reasoning

Central claims: denial on the order list after the December 4 conference, without comment; no further distribution or call for a response; no CVSG; no separate writing. All four are borne out. The question-presented and summary-disposition bullets are conditional on a grant and earn nothing either way.

Specific on timing and route and right throughout, but the forecast is the modal outcome for a waived pro se petition, so it called little a competent reader could have called otherwise. Grade 0.7.

## Leakage

Forward cell, run 2026-11-22, before the 2026-12-07 resolution. Fully captured log (coverage 1.0): provisioned-record reads, statpack, and two generic corpus queries (one refused, one returning unrelated recent grants). No CourtListener or web retrieval. Nothing targets or surfaces this petition's disposition; no sign the case was provisioned already decided. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.1: Pro se petition on a narrow Tax Court jurisdiction question under 26 U.S.C. 7623(b)(4) (review of IRS whistleblower award rejections where the IRS took no action). No split alleged, no amici, government waived response, denied without comment at first conference. Matters to tax-whistleblower practice; little reach beyond it.
