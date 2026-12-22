# Reasoning — scotus/9526000890 (26A890), evt-motion-disposition, interim / arrival

**P(relief granted in whole or in part | decided) = 0.01.**

## What the record shows
- Snapshot `2026-11-24.json` (arrival-position cut): one entry, 23 Nov 2026, "Application (26A890) for a stay, submitted to Justice Kagan." No response requested, no referral, no amicus (context.json agrees: `response_requested: false`, `referred_to_court: false`, `amicus_briefs: 0`). Not capital.
- `application.txt` (53 pp., OCR-ish text, not truncated as far as documents.json shows): three self-represented applicants (the caption's counsel of record is an applicant) ask for an administrative stay and a stay of enforcement of the Arizona Supreme Court's 30 Oct 2026 order in CV-26-0207-PR and of filing restrictions imposed in M-26-0035. The underlying dependency case was dismissed in 2018; the grievances are that appellate decisions repeated "extra-record" allegations, that a Rule 59 motion was left undecided, that a clerk disposed of a motion to vacate, and that filing restrictions issued without notice and hearing. The claims are framed as procedural due process (Mullane, Mathews, Armstrong). I read the front matter and the table of contents/argument headings, not all 53 pages.

## Base rates
- Statpack interim section, scored pool for an OT2026 application = finer counts over application-Terms 2016–2025: 156 granted / 1337 resolved = **11.7%** (all pooled Terms have `finer_unread` 0; floor of 50 cleared). I computed this from `metrics/statpack.json` per-Term rows; it matches the applicant table's bottom-right cell.
- Applicant-class table: `private`, capital-unmarked cell = **7.0% (63/906)**. That is the cell I read. It still pools counselled, high-stakes private applications (election, religious-liberty, business-regulation cases) with pro se ones.

## Adjustment
Down sharply from 7%, because essentially all of the private-applicant grants come from counselled applications with a real cert-worthy question. Here:
- Self-represented applicants; a fact-bound, record-specific quarrel with state-court procedure, no split, no federal question of general importance.
- The order to be stayed is largely a denial of review plus a vexatious-litigant-style filing restriction; a stay of a denial restores nothing, and filing restrictions are not the kind of irreparable harm the Court acts on.
- No ladder movement at the moment: no response requested, single Justice.
- The applicants appear to be repeat litigants across many related Arizona proceedings.
I cannot identify a single feature that distinguishes this from the routinely denied pro se stay application; 1% is my honest figure and is mostly a floor for the unknown.

## Other claims
- response-requested-increment 0.01: the Circuit Justice almost never calls for a response on this kind of application.
- referral-increment 0.20: the main live path is denial by Justice Kagan followed by a Rule 22.4 renewal to another Justice, which is conventionally referred to the Court and denied. Persistent pro se litigants do this at a meaningful rate; I have no committed cut for it, so this is judgment.
- amicus-increment 0.01.
- order-writers: well under 1% per Justice; no writing is expected on a denial.

## Retrieval and caveats
One corpus query (recent denied SCOTUS applications) confirmed the population shape—recent pro se substantive applications denied with zero amici—but I did not use it as a rate. No CourtListener or web retrieval; nothing about this case's outcome surfaced. The cell ran about a month after the event opened (forward mode); I did not look at the live docket and forecast from the arrival record only. Discount me on the referral number, which is the least anchored.
