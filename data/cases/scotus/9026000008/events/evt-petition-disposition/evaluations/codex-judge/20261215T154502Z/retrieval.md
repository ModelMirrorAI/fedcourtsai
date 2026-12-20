All three staged predictions carry the same November 9 run ID and statpack digest. I ran `uv run fedcourts statpack-at data/cases/scotus/9026000008/record/blinded/codex-baseline --ref origin/main` to resolve that build. It returned `ca0c9e1a49e292692bdc5b092cd9f868561169b8`, with no alternative. I read the historical tables with `git show ca0c9e1a49e292692bdc5b092cd9f868561169b8:metrics/statpack.md`.

I used the staged docket, briefs, outcome and blinded candidate materials for all case facts. I made no corpus, CourtListener or web searches.
