# Reasoning for my numbers

**Call: denied; P(relief granted in whole or in part | not mooted) = 0.03.**

## What I read
- Snapshot `record/snapshots/2026-11-26.json`: one entry, the application for a stay pending appeal submitted to Justice Alito on 25 Nov 2026. Counsel for the applicant is a private firm; the Solicitor General is listed for DEA. Not capital.
- `record/context.json`: interim stage, forward mode, `band: null` (as expected; I did not use any cert band), no response requested, not referred, zero amicus.
- `record/documents/application.txt` (302 pages, truncated in the appendix; I read the application body, and the appendix items only in part). It asks for an administrative stay and a stay of DEA's order revoking a psychiatrist's controlled-substance registration (effective 18 Nov 2026) pending the Third Circuit's decision on his petition for review (No. 26-3813). The Third Circuit (Bibas and Freeman, JJ.) denied a stay in a one-sentence order on 17 Nov 2026. No response or reply is on my record.
- Forward-mode check of the Court's live docket page for 26A771 on 2 Dec 2026: still only the submission entry. No response requested, no administrative stay, no disposition.

## Base rates
- Statpack, "The interim docket (applications)", applicant-class table, which the section says is the scored pool for an OT2026 application (ten application-Terms before OT2026, finer reading): whole pool **11.7% (156/1337)**. That is the yardstick. I could not recompute it from per-Term `finer_*` columns in `statpack.md`, because the rendered per-Term table shows the older `granted`/`resolved` columns; I took the pooled finer figure from the applicant-class table's bottom-right cell.
- The cell I leaned on is `private` / `unmarked` (non-capital): **7.0% (63/906)**. The caption rule reads this applicant as private, and I agree. This moved me from 11.7% to about 7% before case specifics.

## Adjustments from 7% down to 3%
- **Posture.** The applicant is a private party seeking to stay a federal agency adjudication against the federal government after the court of appeals refused a stay without dissent. Private grants in the pool are concentrated in other kinds of cases (election, religious liberty, large regulatory rules with many applicants). A single-registrant licence revocation is not that kind of case.
- **Ladder position.** A week after submission, including an express request for an immediate administrative stay with the revocation already in effect, the Circuit Justice has neither entered an administrative stay nor called for a response. Grants almost always follow a called-for response. Silence for a week on an emergency application points to an in-chambers denial. Thanksgiving week blunts this somewhat.
- **Certworthiness.** The stay standard needs a reasonable probability of certiorari. The claims are case-specific: whether an ALJ could terminate a hearing over a late joint status report, and whether the Administrator's refusal to find a default bars a final order under DEA's own rule. No circuit split is asserted in what I read. The petition for review is pending and expedited in the Third Circuit, which gives the Court an easy reason to let that court go first.
- **What cuts the other way.** The application is competently written, the statutory hearing argument is not frivolous on its face (the Administrator's own interim order declined to find a default), DEA never issued an immediate suspension order in nearly three years, and the harm claim (about 800 psychiatric patients) is concrete. That keeps me above 1%.

## Increment claims
- `response-requested-increment` 0.07: none on record. Pack-wide, roughly one in five substantive applications draws a request, but those are skewed toward government and high-profile applicants, and a week of silence here lowers it.
- `referral-increment` 0.22: not referred. Justice Alito seldom refers a matter like this himself (I put that under 10%). The larger share is the applicant refiling with another Justice after a single-Justice denial, which is then referred as a matter of course. Counsel has litigated this on three fronts, so a refile is plausible, but most counseled applicants do not. I am unsure of this number.
- `amicus-increment` 0.03: zero now; nothing in the record suggests organised amicus interest on this timeline.
- `order-writers`: every Justice under 1%. A single-Justice or unsigned denial carries no writing.

## Where to discount me
- I have only one side's filing; the government's account of the status-report episode and of the alleged prescribing may be much stronger than the application lets on, or weaker.
- The appendix was truncated, so I did not read the full ALJ order or the Decision and Order.
- The live docket page may lag; I treated "no action yet" as weak evidence only.
- The corpus query I ran returned only extension applications and added nothing.
- CourtListener MCP was not used; the provisioned application covered the lower-court history.
