# Rationale for the numbers

**Inputs.** Forward cell; snapshot `2026-12-20.json`. The docket is nine days old: complaint (entry 1, text read in part: introduction, parties, headings and the piracy allegations), certificate of interested entities (2), copyright report (3), assignment to Magistrate Judge Cousins (4), and two untexted entries from 12/18. No defendant has appeared; there is no motion and no briefing. `record/trial.json` names no related dockets. I made no retrieval calls: nothing on this docket could be supplemented meaningfully and the forecast rests on case type and structure.

**What the case is.** A single publisher sues xAI's successor entities for copyright infringement, alleging Grok was trained on books taken from shadow libraries, and seeks statutory damages with a jury demand. The certificate of interested entities discloses a claims-aggregation affiliate and counsel, which suggests this is one of a set of individual (non-class) suits structured for per-work statutory damages. The complaint itself cites an earlier N.D. Cal. action in which xAI was a defendant until severed.

**Distribution.**
- `no-merits-decision` 0.79: most civil cases, and nearly all commercially significant copyright cases, end by settlement or stipulated dismissal. Individual statutory-damages suits over pirated training data have clear settlement value after the large class settlement in the earlier book-piracy litigation. This bucket also absorbs voluntary dismissal, dismissal in favour of a consolidated or class vehicle, and transfer-type endings that close the docket without a merits ruling.
- `defendant` 0.14: paths are a dismissal with prejudice for failing to plausibly allege copying of the plaintiff's own works (the factual support is largely indirect), or summary judgment on fair use. xAI's principal has publicly taken a combative posture on these suits, which raises the litigate-to-judgment share somewhat above the usual.
- `plaintiff` 0.04 and `mixed` 0.03: require the case to run through summary judgment or trial with a piracy-based infringement finding. Possible given how courts have treated pirated acquisition, but long cases with exposure of this kind usually settle first.

Headline probability = 0.04 + 0.03 = 0.07.

**Uncertainty / discount.** Very early docket; the forecast is essentially a structural prior. I did not read the complaint's counts section or Exhibit A in full, and did not check the state of parallel suits against xAI. The snapshot shows docket number prefixes 3: and 5: inconsistently, which is immaterial here. If the scoring treats a consent judgment as no-merits (as the prompt says), settlement-with-judgment outcomes stay in the dominant bucket.
