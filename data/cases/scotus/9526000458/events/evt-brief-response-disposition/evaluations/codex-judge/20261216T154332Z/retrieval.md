I consulted the committed interim table in `metrics/statpack.md` and checked each forecast against the historical statpack using these local commands.

```sh
uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline
```

All three resolved to build `886549a3ac32bdba039691b6d2ca7dc57bb72561` with no alternative. I checked the reconstructed interim rows. There were no ranged corpus reads, CourtListener lookups or web searches.
