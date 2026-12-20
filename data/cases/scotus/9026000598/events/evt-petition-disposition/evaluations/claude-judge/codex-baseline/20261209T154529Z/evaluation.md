# Evaluation: codex-baseline — scotus/9026000598, evt-petition-disposition

Cert-stage cell. Outcome: petition denied on December 7, 2026 after one distribution (conference of December 4), no CVSG, no noted dissent.

## Scores

- `correct` = 1 (predicted `denied`, actual `denied`)
- `brier_score` = 0.000009 (probability 0.003 against `actual_granted` 0)
- `reasoning_quality` = 0.85
- `predicted_reasoning_quality` = 0.7
- Base rate, skill and claim scores are the harness's and are left unset. No vote accuracy on a cert cell; no semantic grades on a cert cell.

## Reasoning

The call was `denied` at 0.3%, and the petition was denied (correct = 1, Brier 0.000009).

`reasoning.md` is the most case-specific of the three. Its lead point is a real vehicle observation drawn from the decision below: on the co-appellant's third claim the D.C. Circuit did exercise jurisdiction where an audit collected nothing, so the petition's first question (whether a no-proceeds denial is reviewable) does not match the holding that actually defeated Meidinger (a referral and survey are not "action" under § 7623(b)(1)). A win on the question as framed would leave the judgment intact. That is the kind of mismatch that makes a petition uncertworthy, and it is stated with record cites. The panel (Henderson, Rao, Walker) and the undissented December 19 rehearing denials check out against the staged appendix. It also gives the best argument for review fairly (breadth of "any determination regarding an award", appointed amicus below) before discounting it, and reads *Boechler* accurately and narrowly.

Base-rate use is orderly: frozen band anchor, zero-amicus line, then a stated reason for going well below both. It does not mention that the petitioner is pro se, which is a meaningful omission of one of the strongest denial signals, and it spends little on why no split can form (default D.C. Circuit venue). Those gaps keep it short of the top. reasoning_quality 0.85.

## Predicted reasoning

Central claims: denial after the first conference on December 4; zero further distributions; no CVSG or called-for response; no dissent or statement. All four are borne out by the docket and outcome. The conditional paragraph (narrowed question 1, no summary remand) never came into play and earns nothing either way.

The document is specific about route and timing and was right on each point. What holds it below the top anchors is that, for a waived, amicus-less petition, first-conference silent denial is the outcome nearly any competent reader would have called; the forecast was committed but not discriminating. Grade 0.7.

## Leakage

Forward cell, run 2026-11-22, before the 2026-12-07 resolution. Log shows provisioned-record reads, statpack, two corpus queries and three CourtListener searches aimed at Boechler and Li (other cases); none targets this petition's disposition. Result capture is partial (coverage 0.29), so this rests on the queries and on reasoning that treats the petition as pending. No sign the case was provisioned already decided. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.1: Pro se petition on a narrow Tax Court jurisdiction question under 26 U.S.C. 7623(b)(4) (review of IRS whistleblower award rejections where the IRS took no action). No split alleged, no amici, government waived response, denied without comment at first conference. Matters to tax-whistleblower practice; little reach beyond it.
