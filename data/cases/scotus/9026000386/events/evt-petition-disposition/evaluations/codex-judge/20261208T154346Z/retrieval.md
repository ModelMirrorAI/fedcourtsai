Read the staged record and the committed statpack. All three candidates recorded the same statpack digest. The following command recovered the matching November 7 build for all three comparisons.

```sh
UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000386/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
```

Build `f0a8cabd41e643e9a1441db9518d722d427a1768` matched the recorded digest. This local history lookup produced no corpus transfer line.

Attempted one general statutory lookup via `websearch.web_search` for `26 USC 3304(a)(6)(A)(ii) "may be denied" services in any other capacity educational institution reasonable assurance site:uscode.house.gov`. The call was cancelled because interactive approval was unavailable. It supplied no source text. No corpus query or CourtListener lookup was made.
