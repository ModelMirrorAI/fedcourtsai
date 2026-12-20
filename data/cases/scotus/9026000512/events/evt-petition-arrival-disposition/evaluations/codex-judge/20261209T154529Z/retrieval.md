The case evidence came from the provisioned inputs. I used no corpus query, CourtListener lookup or web search.

For the base-rate comparison I ran the following local statpack lookups.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000512/record/blinded/codex-baseline --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000512/record/blinded/claude-baseline --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000512/record/blinded/gemini-baseline --ref origin/main
```

Each run resolved to build `886549a3ac32bdba039691b6d2ca7dc57bb72561` with no alternative. I read the sal-v4 table in that build’s `metrics/statpack.md` and checked its prior-Term baseline rows in `metrics/statpack.json` using local Git object reads. The current checkout’s table uses sal-v10.
