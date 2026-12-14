The only lookup beyond the staged case files was the historical statpack used by the three candidates. Each command resolved to build `886549a3ac32bdba039691b6d2ca7dc57bb72561`, landed October 13, 2026, with no alternative build.

```sh
uv run fedcourts statpack-at data/cases/scotus/73277388/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/20261213T154357Z-73277388/gemini-baseline
uv run fedcourts statpack-at data/cases/scotus/73277388/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/20261213T154357Z-73277388/codex-baseline
uv run fedcourts statpack-at data/cases/scotus/73277388/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/20261213T154357Z-73277388/claude-baseline
```

These local history lookups emitted no ranged corpus reads line. The evaluator made no corpus query, CourtListener lookup or web search.
