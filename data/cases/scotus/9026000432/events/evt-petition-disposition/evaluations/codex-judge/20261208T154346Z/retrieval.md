I checked the statpack used by all three candidates. Their frozen contexts carry the same run ID and cert-anchor digest.

- `uv run fedcourts statpack-at data/cases/scotus/9026000432/record/blinded/claude-baseline/ --ref origin/main` identified build `aa0dd85ea5730e9beaf0ca8d779e1fda0dbe7112`, landed November 6, 2026, with no alternative build.
- I read the historical tables using `git show aa0dd85ea5730e9beaf0ca8d779e1fda0dbe7112:metrics/statpack.md` and checked the current statpack’s version locally.

Case evidence came from the provisioned inputs. I made no corpus query, CourtListener lookup or web search.
