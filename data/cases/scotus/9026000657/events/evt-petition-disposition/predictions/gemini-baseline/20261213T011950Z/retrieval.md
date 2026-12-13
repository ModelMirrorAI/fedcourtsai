# Retrieval Log

Mode: `forward` (`cutoff: null`, `decided_before: null`). No queries sought this case's disposition or any third-party forecast of this case.

## 1. Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000657" --event "evt-petition-disposition" --role predictor`
   - Returned workspace paths (`case_id: scotus/9026000657`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9026000657/events/evt-petition-disposition/event.yaml`).
2. `uv run fedcourts query --court scotus --case-name "Vargas-Ocampo" --limit 10; uv run fedcourts query --court scotus --case-name "Hertzberg" --limit 10; uv run fedcourts query --court scotus --case-name "Hardaway" --limit 10; uv run fedcourts query --court scotus --case-name "Kraus" --limit 10`
   - Failed with exit code 2 (`--case-name is served over the rows carrying a merits judgment only; add --merits-judgment any`); no ranged reads executed.
3. `uv run fedcourts query --help`
   - Inspected supported `fedcourts query` CLI flags.
4. `uv run fedcourts query --court scotus --citation "135 S. Ct. 170" --limit 5`
   - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows, with CLI note that only 195 rows in `scotus` scope carry reporter citations.
5. `uv run fedcourts query --court scotus --docket-number "13-10737"`
   - `ranged corpus reads: 768 GET(s), 201129984 byte(s)`
   - Returned `scotus/65265798` (`docket_number: "13-10737"`, `date_filed: "2014-06-26"`, `originating_court: "ca5"` — *Vargas-Ocampo v. United States*).

## 2. CourtListener MCP (`mcp_courtlistener_search`)

1. `search(type="o", court="scotus", case_name="Vargas-Ocampo", fields=["caseName", "docketNumber", "dateFiled", "citation", "snippet"], num_results=10)`
   - Returned 1 result: *Vargas-Ocampo v. United States*, Docket No. `13-10737`, `135 S. Ct. 170` / `190 L. Ed. 2d 121`, filed `2014-10-06` (cert. denied).
2. `search(type="o", court="scotus", q=""equipoise rule" OR "Vargas-Ocampo"", fields=["caseName", "docketNumber", "dateFiled", "citation", "snippet"], num_results=20)`
   - Failed with HTTP 429 rate-limit error (`Rate limit exceeded: 25/min. Expected available in 2 seconds.`).
3. `search(type="o", court="scotus", q=""equipoise" OR "Vargas-Ocampo"", fields=["caseName", "docketNumber", "dateFiled", "citation", "opinions"], num_results=20)`
   - Failed with HTTP 429 rate-limit error (`Rate limit exceeded: 25/min. Expected available in 22 seconds.`).
4. `search(type="o", court="scotus", docket_number="20-294", fields=["caseName", "docketNumber", "dateFiled", "citation"], num_results=5)`
   - Returned 1 result: *Lamont Kortez Gaines v. United States*, Docket No. `20-294`, `141 S. Ct. 1371`, filed `2021-02-22` (cert. denied).

## 3. Open-Web Search MCP (`mcp_websearch_web_search`)

1. `web_search(query=""equipoise rule" "certiorari" "Vargas-Ocampo" OR "Caraballo-Rodriguez"", max_results=5)`
   - Returned 5 results: Fifth Circuit en banc opinion PDF and case mirrors for *United States v. Vargas-Ocampo*, 747 F.3d 299 (5th Cir. 2014) (en banc), and an Office of the Solicitor General Brief in Opposition (`justice.gov/osg/media/1116141/dl`) opposing certiorari on the post-*Jackson* equipoise rule.
2. `web_search(query="site:justice.gov/osg "equipoise rule"", max_results=8)`
   - Returned 8 results from `justice.gov/osg`, confirming OSG opposition briefs arguing that *Jackson v. Virginia* supplies the agreed sufficiency standard across circuits and that verbal differences over the equipoise rule lack practical significance.
3. `web_search(query="site:supremecourt.gov "24-40779" OR "Susan L. Hertzberg" OR "Thomas Gray Hardaway"", max_results=5)`
   - Returned 5 results; only Theiler's own appendix PDF in No. `26-657` matched Fifth Circuit No. `24-40779` (alongside unrelated historical dockets for other individuals named Hardaway or Gray), confirming no co-defendant from No. `24-40779` filed a companion certiorari petition.
4. `web_search(query=""disagreement among the circuit courts over the utility of the equipoise rule" OR "equipoise rule" "certiorari" "Jackson v. Virginia"", max_results=5)`
   - Returned 5 results identifying prior Supreme Court petitions raising the exact post-*Jackson* equipoise-rule question, including *Gaines v. United States* (No. `20-294`, OSG BIO) and *Hoffman v. United States* (No. `18-1049`, petitioners' cert reply and NACDL amicus brief).
5. `web_search(query=""18-1049" "Hoffman" "cert. denied" OR "certiorari denied" AND "20-294" "Gaines"", max_results=5)`
   - Returned 5 results confirming certiorari was denied in *Hoffman v. United States*, No. `18-1049`, `139 S. Ct. 2615` (May 20, 2019) (despite two amicus briefs—NACDL and Criminal Law Professors—and explicit district-court discussion of *Vargas-Ocampo*), and retrieving OSG BIOs in *Hoffman* and *Gaines*.
6. `web_search(query=""Hoffman v. United States" "2615" "equipoise" OR "20-294" "Gaines v. United States" "cert. denied" OR "S. Ct."", max_results=5)`
   - Returned 5 results confirming *Gaines*'s OSG BIO vehicle arguments and NACDL's *Hoffman* brief summary.
