Checked the forecast-time base-rate tables against the build named by the candidates’ shared frozen statpack digest.

- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000598/record/blinded/codex-baseline/ --ref origin/main` identified build `50244479fc2d73e7de2ccedfad5787bdd1b56f72`, landed November 20, 2026. All three predictions carry the same run ID and digest.
- Read `metrics/statpack.md` and the frozen build’s tables via `git show 50244479fc2d73e7de2ccedfad5787bdd1b56f72:metrics/statpack.md`. These were local statpack reads. All case evidence came from the staged inputs.
