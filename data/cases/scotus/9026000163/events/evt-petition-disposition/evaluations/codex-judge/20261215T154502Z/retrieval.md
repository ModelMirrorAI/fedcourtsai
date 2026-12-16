Checked the historical base-rate tables against the candidates’ frozen context.

- Ran `uv run fedcourts statpack-at data/cases/scotus/9026000163/record/blinded/<alias> --ref origin/main` once each for gemini-baseline, codex-baseline and claude-baseline. Each resolved to build `00ea7cdbd8989e73b87639116ddb40db43645fd1`, landed November 25, 2026, with no alternative build.
- Read the originating-circuit, relist, CVSG and amicus tables from that build with `git show 00ea7cdbd8989e73b87639116ddb40db43645fd1:metrics/statpack.md`. Consulted the checked-out statpack to identify the refresh.

No corpus queries, CourtListener lookups or web searches.
