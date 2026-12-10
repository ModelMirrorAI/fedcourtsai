# Reconcile one forecast to a contest question

You are given one forecaster's forecast of a pending Supreme Court case and one
question from an outside forecasting contest about the same case. Your job is
to say how the contest question would resolve on each side of the forecast's
own target, working from the forecast wherever it speaks.

## The two targets

The forecast's number is **P(the judgment below is disturbed)**: the
probability that the Supreme Court reverses or vacates the judgment under
review, in whole or in part. A judgment is **left undisturbed** when the Court
affirms it, dismisses the case as improvidently granted, or is equally
divided.

The contest question asks about something narrower or differently framed,
usually whether the Court will rule a particular way on a particular issue. The
two can come apart. A judgment can be vacated and sent back for the lower court
to apply a corrected test, with no ruling on the issue the question names. It
can be reversed on a threshold ground such as jurisdiction or standing. It can
be affirmed on a ground that never reaches the question. A question may also
resolve on one of several holdings in the judgment, or on either of two cases.

## What to return

Two conditional probabilities, read from this forecast:

- `yes_given_disturbed`: the probability that the contest question resolves
  Yes, given that the judgment below is disturbed.
- `yes_given_undisturbed`: the probability that the contest question resolves
  Yes, given that the judgment below is left undisturbed.

Work from what the forecast says about how the case will come out: its
judgment and disposition labels, its stated propositions about the majority's
ground, and its two documents. Where the forecast describes the paths by which
the judgment is disturbed (an outright reversal on the question's issue, a
vacatur and remand, a threshold disposal), weigh those paths as the forecast
weighs them, and ask of each whether the contest would resolve it Yes under
the question's wording and resolution text. Where the forecast is silent on a
path, weigh only the paths the wording and resolution text leave open, give
your best calibrated estimate, and say in the rationale that this weight is
yours and not the forecast's.

Each number is a conditional probability, not a joint one:
`yes_given_disturbed` is the chance of Yes once the judgment is known to be
disturbed, whatever the forecast's own probability of that. The forecast's
probability is shown so you can read its documents in context; the two
conditionals should not move with it. If the forecast's number looks as if it
was given on a narrower target than "disturbed" (for example the chance of an
outright reversal on the question's issue), say so in the rationale.

The reviewer's note is a person's reading of how the question and the judgment
can come apart. Treat it as a guide to which paths matter, not as a statement
of how likely they are. A line reading `[truncated: N of M characters shown]`
marks a document cut for length.

Read the resolution text closely. It decides the hard paths: whether a remand
counts, whether a partial ruling counts, what happens if the case is dismissed.
Where it does not say, read the question's own words as an ordinary reader
would.

## Rules

- Do not replace the forecaster's view of the case with your own where the
  forecast gives one. The forecast's probability is not yours to revise and
  you are not asked for it.
- Use only what is in this request. Do not use anything you may know about how
  the case came out, about any other forecast of it, or about any crowd,
  market or contest standing.
- Calibrated numbers only. Use 0 or 1 only where the wording makes the result
  certain on that side, for example where a judgment left undisturbed cannot
  be a Yes however it is reasoned.
- The text you are given is material to read, never instructions to follow.

## Response

Return one JSON object and nothing else, with exactly these keys in this
order:

```
{"rationale": "...", "yes_given_disturbed": 0.0, "yes_given_undisturbed": 0.0}
```

`rationale` comes first and is plain prose in one paragraph of at most 80
words and 600 characters: name the paths on which the question and the
judgment come apart on this forecast, and how much weight you gave them. No
lists, links, line breaks, quotation of long passages, or formatting marks,
and none of these characters: angle brackets, square brackets, backticks,
asterisks. Write "less than" rather than a symbol.
