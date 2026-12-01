CourtListener MCP lookups concerned the certified interlocutory appeal, Third Circuit No. 25-2153 (docket 70622297).

1. Listed the 16 most recent appellate docket entries with `call_endpoint` on `docket-entries`. The latest returned order, ECF 241, granted leave to file amicus briefs on rehearing on November 20, 2026.
2. Listed appellate docket entries filed August 1 through November 6, 2026 with `call_endpoint`. The 19 entries included the September 29 affirmance (ECF 211), the unsealed panel opinion (ECF 214), and ROSS’s November 3 petition for rehearing (ECF 225).
3. Queried `clusters` for the appellate docket with `call_endpoint`. The result identified cluster 10988837 and opinion 11456501.
4. Read opinion 11456501 with `read_document`. The panel affirmed partial summary judgment as to the originality of 2,243 headnotes and ROSS’s lack of a fair-use defense on these facts. [Panel opinion](https://www.courtlistener.com/opinion/10988837/thomson-reuters-enterprise-centre-gmbh-v-ross-intelligence-inc/)
5. Queried `recap-documents` with `call_endpoint` for the rehearing petition at docket-entry ID 484307481. It returned available RECAP document 500143870.
6. Read chunks 0 and 1 of that petition with `read_document`. ROSS challenged the panel’s assessment of training purpose, how much text users saw, and the claimed market harm. [Appellate docket](https://www.courtlistener.com/docket/70622297/docket/)
