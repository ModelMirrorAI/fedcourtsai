Checked the placement-time statpack using these read-only local commands.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/gemini-baseline --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/claude-baseline --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/codex-baseline --ref origin/main
git show 1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5:metrics/statpack.md | sed -n '184,205p'
```

All three lookups resolved to the September 28 sal-v4 build with no alternative. The current committed table uses sal-v10. No corpus service, CourtListener or web lookup was made.
