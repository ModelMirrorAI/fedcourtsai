# Reasoning — 26A919, Adams v. Adams (application for a stay)

**P(relief granted in whole or in part | not mooted) = 0.01.**

## What the record shows

- Snapshot `2026-12-21.json` (arrival-position cut): a single entry, "Application (26A919) for a stay, submitted to Justice Thomas" (Dec 20, 2026). No response requested, no referral, no amicus filings — the bottom of the escalation ladder, as expected at arrival.
- `application.txt` (19 pages, `ocr_derived: true`; I rely on it for the argument only, not for any figure). A pro se applicant asks Justice Thomas to stay Florida state-court proceedings, and for an immediate administrative stay before a January 6, 2027 show-cause hearing, pending a certiorari petition. The underlying order is an April 14, 2026 Miami-Dade circuit court order deeming her a vexatious litigant, imposing a pre-filing bar and revoking e-filing privileges. The Third DCA affirmed (Sept. 2026) and denied rehearing and a stay of mandate; the Florida Supreme Court denied a stay on Dec. 1, 2026, and the applicant's own table of contents lists a notice of voluntary dismissal of that proceeding (Dec. 16, 2026). The federal theory is due process / access to courts (Boddie, Mullane, Société Internationale).

## Anchor and adjustment

- Scored pool (statpack interim section, ten application-Terms before OT2026, `finer_*` counts, as rendered in the applicant-class table's bottom-right cell): **156/1337 = 11.7%**, well above the 50 floor.
- Applicant-class cut I read: `private` × `unmarked` (non-capital) = **7.0% (63/906)**. The caption class is unambiguous (private individual v. private individual).
- I move far below that cell because the private cell still pools counseled applications with real federal questions. This one has every feature of the near-zero subclass: pro se; a state-law vexatious-litigant sanction in a private civil dispute; a fact-bound due-process claim with no split identified; the state's highest court already refused a stay; a possible jurisdictional problem under 28 U.S.C. § 1257 (the state supreme court proceeding was voluntarily dismissed, and the trial proceedings sought to be stayed are ongoing, with the harm — dismissal of a civil action — reviewable on appeal and not irreparable in the stay sense). Applications like this are routinely denied by the Circuit Justice alone without a response.
- Residual 1% covers the unknowable (an administrative stay counted as partial relief, a misread of the record through OCR).

## Other claims

- `response-requested-increment` 0.01: a call for a response would signal real interest; nothing here invites it.
- `referral-increment` 0.06: the only realistic path to referral is the applicant renewing a denied application to a second Justice under Rule 22.4, which is then customarily referred to the Court and denied. Pro se applicants do this occasionally; the January 6 date leaves little time to matter but renewal can still happen afterward.
- `amicus-increment` 0.005: no plausible amicus interest.
- `order-writers`: near zero for every Justice; a single-Justice denial carries no writing.

## Uncertainty / discounts

- I read the opening pages, table of contents and authorities, and not every page of the body; the OCR is noisy. Nothing in the forecast rests on a figure taken from it.
- No CourtListener lookup: the forecast does not rest on any precedent or lower-court opinion beyond what the application itself describes.
- A `fedcourts query` for recently denied SCOTUS applications returned comparable pro se substantive applications denied without escalation (e.g. 26A859), consistent with the call; I did not use it as a rate.
- Mootness (the Jan 6 hearing passing) is not priced in, per the contract.
