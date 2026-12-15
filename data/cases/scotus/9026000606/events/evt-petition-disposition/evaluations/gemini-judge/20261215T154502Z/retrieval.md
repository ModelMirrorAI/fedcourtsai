# Evaluator Retrieval Log

## 1. Local CLI & Statpack Reconstruction (`fedcourts`)

- `uv run fedcourts paths --court "scotus" --docket "9026000606" --event "evt-petition-disposition" --role evaluator` — checked case/event/outcome paths (no corpus transfer).
- `uv run fedcourts statpack-at data/cases/scotus/9026000606/record/blinded/codex-baseline/ --ref HEAD --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/codex-baseline` — reconstructed the prediction-time statpack build `a0d62ae61654` (`sha256:43224abac2bb0f0345ecf1f208a4c5c1229f4514030d2604ba6ab51a139bed19`, landed `2026-11-23T06:02:06+00:00`) shared by all three candidates to verify their cited base-rate counts and `sal-v8`/`sal-v9` table labels.
- No `fedcourts query` or `fedcourts open-events` corpus lookups were run (`0` ranged corpus reads).

## 2. CourtListener MCP Lookups

- `mcp_courtlistener_search_document(opinion_id=8963806, query="identification")` — verified the evidentiary proffer in *United States v. U.S. District Court (Kantor)*, 858 F.2d 534 (9th Cir. 1988) (2 matches confirming defendants proposed to introduce California photographic identification, official documents, release forms, and magazine appearances).
- `mcp_courtlistener_search(type="o", court="ca1", case_name="Deschambault", fields=["caseName", "citation", "dateFiled"])` — verified *United States v. Deschambault*, 176 F.4th 9 (1st Cir. May 18, 2026) (`query_id: 3d0823cf`, 1 result).

## 3. Web Searches

- None.
