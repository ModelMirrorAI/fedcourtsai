Checked the committed interim statpack and reconstructed the prediction-time build with the following local command.

`uv run fedcourts statpack-at data/cases/scotus/9526000785/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`

Build `81baa3c7cb093f88431da08b341dd98cb21298a7` matches the digest frozen by all three candidates. All case facts came from the staged record.
