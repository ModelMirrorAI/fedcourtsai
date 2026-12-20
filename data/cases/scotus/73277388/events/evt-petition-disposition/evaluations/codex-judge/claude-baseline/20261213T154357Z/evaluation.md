# claude-baseline

The 7% grant forecast gives a Brier score of 0.0049 against the recorded no-grant outcome. The formal disposition was denial, so exact-disposition accuracy is 0. The parties stipulated on December 2, 2026, and the Court dismissed under Rule 46 on December 10.

## Reasoning

Score 0.91. The rationale explains why the unpublished decision and the unilateral-change clause might make Ford a poor vehicle even if Maryland's separate-consideration rule warrants review. It then identifies a risk specific to this petition. It connects the reported May 5 stipulation in the companion case with Genesis's consent that same week to a nearly six-month extension. It labels negotiations an inference and shows how its dismissal estimate and its conditional chance of a grant produce the 7% forecast. The public docket confirms the eventual stipulation but does not establish when negotiations began or whether the parties settled the underlying claims.

The historical baseline is a close approximation using the appropriate reached-band table in the October 13 sal-v4 statpack, build `886549a3ac32`. Two details weaken the analysis. The November 6 response request preceded the scheduled November 14 conference, although it followed distribution. And the petition attributes the phrase “might risk” specifically to the Second Circuit while describing other decisions in firmer terms. The rationale overstates how many of the cited decisions used tentative language.

## Predicted reasoning

Score 0.74. The forecast led with no grant and explicitly gave a stipulated Rule 46 dismissal roughly a 30% chance. It also identified dismissal as the way the case could end before a second distribution. Both the route and the stopping point are borne out, as is the expectation of no CVSG. Denial remained the forecast's first choice. The December 2 filing was close to the extended November 27 deadline, but more than a month after the October 30 date known to the candidate. The docket records the stipulation and leaves the private settlement explanation unresolved. The conditional discussion of plenary review never arose.

## Leakage

The October 17 searches for No. 25-34 concerned *Continental Finance*, whose May stipulation was publicly reported before the forecast. Ford is No. 25-311, and its stipulation came in December. The candidate used the earlier development to infer a possibility and still ranked denial first. The log also contains a cross-docket prediction-file command. Its redacted path and result digest do not establish which prediction it opened or disclose Ford's outcome. The scope concern is recorded in the cell flags.
