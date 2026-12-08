The case facts and order come from the provisioned record. I consulted the local statpack history to check which base-rate tables each candidate used.

| Alias | Lookup | Verified statpack build |
| --- | --- | --- |
| gemini-baseline | `uv run fedcourts statpack-at data/cases/scotus/9026000279/record/blinded/gemini-baseline --ref origin/main` | `00ea7cdbd8989e73b87639116ddb40db43645fd1` |
| claude-baseline | `uv run fedcourts statpack-at data/cases/scotus/9026000279/record/blinded/claude-baseline --ref origin/main` | `a0d62ae61654bc0a58a6437b888a34a2a248cb94` |
| codex-baseline | `uv run fedcourts statpack-at data/cases/scotus/9026000279/record/blinded/codex-baseline --ref origin/main` | `a0d62ae61654bc0a58a6437b888a34a2a248cb94` |

I read the committed `metrics/statpack.md`, the historical `metrics/statpack.md` at each listed build, and the sal-v9 baseline counts in `metrics/statpack.json` at `a0d62ae61654bc0a58a6437b888a34a2a248cb94`. These were local file and statpack-history reads. I made no corpus query, CourtListener lookup or web search.
