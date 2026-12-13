# Evaluation — codex-baseline

Cert-stage cell, forward mode. Outcome: **granted** (plenary) on 2026-12-11, consolidated with No. 26-304 after one relist.

## Scores

- `correct` = 0. Predicted label `gvr`; the outcome is `granted` on the plenary route. The label is an exact match and `gvr` is distinct from `granted`.
- `brier_score` = (0.61 − 1)² = 0.1521, the best in the cell.
- Base rate, skill and claim scores are the harness's; nothing written.

## Reasoning (0.5)

The rationale anchors on the frozen federal rate, checks it against the machine-readable statpack, and adjusts for the hold request. It reads the record closely: the expired grand jury, Sarcone's lapsed acting term, the two grounds below, and the Sam and Daniels denials as evidence that a hold settles nothing. It also states the exact reason the Court ended up consolidating: confirmation of a Nevada U.S. Attorney could moot Jackson and the appealability of the Nevada order is contested.

Having identified that, it gave plenary review 7 points, the lowest in the cell, and put 54 on a GVR. The 54 is not derived: there is no stated probability for a Jackson grant or for a government win on the merits, so the largest component of the headline cannot be checked. The best Brier here comes from mass on a route that did not occur. Good reading of the record and a correct identification of the consolidation rationale, undercut by the weight given to it and by an unexplained GVR number.

## Predicted reasoning (0.2)

Central claims: the Court holds this petition while it hears Jackson; the terminal order is a GVR, with 89% on a cert-order disposition conditional on a grant; one or two further distributions including a post-Jackson return; and, if heard, the two questions as presented alongside Jackson. The document is short and commits firmly. Its two lead claims, the hold and the GVR route, both failed, and the 89% is the most confident wrong route call in the cell. One further distribution did occur, but as a pre-grant relist rather than the post-decision return the document described. The conditional plenary forecast was triggered and held, though it says little beyond the petition. Specific central claims that failed, with small secondary credit: just under the 0.25 anchor.

## Leakage

Forward; `not_applicable`. Capture is partial; unobserved rows were read on their command text. Corpus lookups touched the pending companion and two petitions decided in June 2026. Nothing reaches this event's resolution.
