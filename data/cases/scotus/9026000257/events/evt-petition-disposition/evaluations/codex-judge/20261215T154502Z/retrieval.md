I used the staged outcome, docket, briefs, blinded predictions and retrieval logs. I also checked the local statpack’s cert tables. All three predictions record the same November 26 run and statpack digest.

- `uv run fedcourts statpack-at data/cases/scotus/9026000257/record/blinded/gemini-baseline --ref origin/main` resolved the shared digest to build `00ea7cdbd8989e73b87639116ddb40db43645fd1`. The command reported no alternative build.
- `git show 00ea7cdbd8989e73b87639116ddb40db43645fd1:metrics/statpack.md` supplied the placement-time relist, CVSG and amicus-count tables.

All lookups were local.
