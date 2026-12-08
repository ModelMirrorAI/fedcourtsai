# claude-baseline — Tesla v. Granite Vehicle Ventures

The Court denied certiorari on December 7, 2026. claude-baseline correctly predicted denial. Its 9% grant probability gives a Brier score of 0.0081 against the recorded grant indicator of zero.

## Reasoning quality

**0.77.** The October 19 denial in *Google v. VirtaMove* gave claude-baseline a close comparison. Both petitions sought review after a mandamus denial. Tesla’s petition explains the limit of the analogy at pp. 29–30. Google challenged a policy based on settled expectations, while Tesla challenged reliance on expected time to trial. The rationale also gives independent reasons to discount Tesla’s prospects under § 314(d) and the demanding standard for mandamus. It correctly reads the October 22 reschedule as occurring before the first scheduled conference.

Two steps weaken the 9% estimate. In the prediction-time statpack (build `eb2335247f8a`), two distributions correspond to relist bucket 1. The rationale quotes bucket 2, which requires a third distribution. And while it assigns six percentage points to a later remand in light of *Intel*, it gives no estimate for a necessary step between an Intel grant and a Tesla remand, namely a favorable Intel decision that bears on Tesla’s order. The direction of the adjustment has a stronger basis than its size.

## Predicted reasoning

The document committed to denial at or shortly after the December 4 conference, with no intervening distribution, CVSG or noted dissent. The December 7 docket entry and the outcome confirm all four. Timing and the absence of another distribution carry the most weight because the document itself gave another reschedule or a hold a substantial chance. That hedge limits the grade to 0.93. The denial left the conditional Intel remand and the question on a plenary grant untested.

## Leakage

The November 4 forward run preceded the December 7 denial. All logged calls have captured results. The three docket-number queries concern Intel, Google and Kahoot!. The October 19 denial cited in the rationale belongs to Google. Neither the queries nor the rationale show access to Tesla’s disposing order.
