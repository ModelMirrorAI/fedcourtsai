# claude-baseline

The prediction of denial matches the December 14, 2026 disposition. An 18% grant probability against a grant indicator of zero yields a Brier score of 0.0324.

## Reasoning

**0.75.** The candidate correctly identifies seven amicus filings by August 20, the response request following a waiver, and the absence of a Free Exercise claim. It uses the prior-Term risk set in the sal-v4 statpack reconstructed for this run, build `7bcde3b105cb`, and recognizes that the amicus comparison is measured at disposition. One comparison mixes outcome definitions. The figure given for the zero-brief group counts ordinary grants alone, while the figure for the multiple-brief group includes GVRs. The suggested doubling for a response request is acknowledged as judgment, with no conditional estimate to support the multiplier.

The candidate gives sensible reasons to doubt that the alleged conflict would attract review, but relies on the petition’s description of the decision below. The petition identifies one state high court, Michigan, and four federal circuits on the parents’ side. It matters that Michigan addressed special-education services and the federal cases involved employment decisions. The candidate’s general reference to old authorities and dicta leaves that distinction unexplored. Appendix A, pp. 23a–25a, also provides a more concrete vehicle concern than speculation about state remedies. The First Circuit read the statute to permit off-site delivery and addressed the parents’ claim that this deprived the children of services alongside nondisabled peers.

## Predicted reasoning

**0.86.** The strongest call was denial on the first post-response conference cycle. The November 10 opposition and November 23 reply led to one further distribution, with no CVSG, no intervening relist and no recorded separate writing. The conference date was a genuine miss. The forecast placed it in late October or November, and the extension of the response deadline pushed the conference to December 11. November 24 was the distribution date. The conditional discussion of a plenary grant and the scope of the question was never tested.

## Leakage

The October 29 forward log shows reads of the staged August record and the statpack, a citation query for Pierce, and a general query for grants. All logged calls carry a captured result. Neither the queries nor the rationale points to the December 14 denial or treats it as known.
