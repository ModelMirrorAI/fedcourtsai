# Retrieval Log (`scotus/9026000549` — `evt-order-call-for-response-disposition`)

All external lookups were restricted to general legal precedent and historical corpus priors. No query sought or surfaced the disposition, forecasts, or post-cutoff docket state of `Boaz Allyn-Feuer v. John Doe, Border Patrol Agents, et al.` (No. 26-549).

## 1. `fedcourts` CLI Lookups

1. **Path resolution and CLI inspection**
   - Command: `uv run fedcourts paths --court "scotus" --docket "9026000549" --event "evt-order-call-for-response-disposition" --role predictor` and `uv run fedcourts query --help`
   - Result: Confirmed cell paths, verified `DECIDED_BEFORE` was unset (`forward` mode), and inspected supported `fedcourts query` filter flags.

2. **Corpus query for SCOTUS priors by reporter citation**
   - Command: `uv run fedcourts query --court scotus --citation "552 U.S. 214" --citation "569 U.S. 50" --citation "465 U.S. 848" --limit 10`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)` (plus CLI note explaining `--citation` matches a row's own parallel reporter citations rather than a citing-cases graph, with 0 matching rows returned).

3. **Corpus query for 2020s granted SCOTUS cert priors**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr: `ranged corpus reads: 38 GET(s), 9830400 byte(s)`
   - Result: Returned 10 recent OT2026/2020s granted SCOTUS cert rows (e.g., `scotus/73272488`, *Abrams v. United States*) illustrating salience band, distribution count, and counsel metadata on granted petitions.

4. **Corpus query for 2020s SCOTUS cert priors across dispositions**
   - Command: `uv run fedcourts query --court scotus --era 2020s --limit 15`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from ranged cache)
   - Result: Returned 15 recent 2020s resolved SCOTUS rows across granted and denied dispositions for baseline context.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_search` (opinions: `"2680(c)" AND "2680(h)"`)**
   - Arguments: `type="o"`, `q=""2680(c)" AND "2680(h)""`, `num_results=20`, `fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions", "citeCount"]`
   - Result: `query_id="1e4424cf"`, `count=99`. Confirmed the principal appellate authorities addressing the § 2680(c) / § 2680(h) intersection, including *Angulo v. Brown*, 978 F.3d 942 (5th Cir. 2020) (`opinion_id=4580171`), *Jeanmarie v. United States*, 242 F.3d 600 (5th Cir. 2001) (`opinion_id=772359`), *Davinci Aircraft, Inc. v. United States*, 926 F.3d 1117 (9th Cir. 2019) (`opinion_id=4405975`), and *Parrott v. United States*, 536 F.3d 629 (7th Cir. 2008) (`opinion_id=1399743`), confirming that no circuit beyond CA5 and CA9 has squarely split on personal intentional torts coinciding with customs/border property detention.

2. **`mcp_courtlistener_search` (SCOTUS opinion: `"Martin v. United States" AND "2680(h)"`)**
   - Arguments: `type="o"`, `court="scotus"`, `filed_after="2025-01-01"`, `q=""Martin v. United States" AND "2680(h)""`, `num_results=10`, `fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions", "judge"]`
   - Result: `query_id="5d76a361"`, `count=2`. Located *Martin v. United States*, 605 U.S. 395, 145 S. Ct. 1689 (June 12, 2025) (`cluster_id=10603452`), majority opinion by Justice Gorsuch (`opinion_id=11812554`) and concurrence by Justice Sotomayor joined by Justice Jackson (`opinion_id=11812556`).

3. **`mcp_courtlistener_search` (opinions: `"Jeanmarie" AND "Gasho"`)**
   - Arguments: `type="o"`, `q=""Jeanmarie" AND "Gasho""`, `num_results=20`, `fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions"]`
   - Result: `query_id="d43bcb94"`, `count=6`. Confirmed how *Jeanmarie* and subsequent Fifth Circuit/district decisions cite *Gasho*—only 6 published/indexed opinions nationwide cite both *Jeanmarie* and *Gasho*, underscoring the narrowness of the alleged split.

4. **`mcp_courtlistener_search_document` (snippets for `"2680(c)"` across 6 opinion IDs)**
   - Arguments: `opinion_id=[11812554, 11812556, 772359, 4580171, 4405975, 1399743]`, `query="2680(c)"`, `snippet_size=400`
   - Result: Returned 17 matches in *Jeanmarie* (`772359`), 14 matches in *Angulo* (`4580171`), 15 matches in *Davinci Aircraft* (`4405975`), and 15 matches in *Parrott* (`1399743`); *Martin* opinion IDs (`11812554`, `11812556`) returned `"No text is available for this document."` Crucially, *Jeanmarie* snippets confirmed that CA5 explicitly quoted and relied on *Gasho*, 39 F.3d at 1433–34 (`"When strictly construed in light of § 2680(c), the waiver of immunity in § 2680(h) applies only to tortious conduct not involving the seizure and detention of goods by Customs"`).

5. **`mcp_courtlistener_search` (opinions: `"Gasho v. United States" AND "2680(c)"`) — failed (HTTP 429)**
   - Arguments: `type="o"`, `q=""Gasho v. United States" AND "2680(c)""`, `num_results=10`, `fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions"]`
   - Result: Failed with `Rate limit exceeded: HTTP 429 (300/hour)`. No retry attempted.

## 3. Open-Web Searches (`forward` Mode — Precedent Background Only)

1. **`google_web_search`**
   - Query: `"Martin v. United States" "2680(h)" "law enforcement proviso" 2025 Gorsuch Sotomayor`
   - Result: Confirmed the holdings of *Martin v. United States*, 605 U.S. 395 (June 12, 2025): unanimous opinion by Justice Gorsuch (with Justice Sotomayor, joined by Justice Jackson, concurring) holding that § 2680(h)'s law-enforcement proviso modifies only § 2680(h) and does not displace § 2680(a)'s discretionary-function exception, while rejecting the Eleventh Circuit's Supremacy Clause defense.

2. **`google_web_search`**
   - Query: `"2680(c)" "2680(h)" "Jeanmarie" "Gasho" certiorari OR "Angulo v. Brown"`
   - Result: Returned general doctrinal summaries of the Fifth Circuit (*Jeanmarie*, *Davila*, *Angulo*) and Ninth Circuit (*Gasho*) approaches to 28 U.S.C. § 2680(c) and § 2680(h); confirmed no additional circuit has joined the split.

3. **`google_web_search`**
   - Query: `"Gasho v. United States" "1433" "1434" "2680(c)" "2680(h)" -Allyn-Feuer`
   - Result: Confirmed how *Gasho*, 39 F.3d at 1433–36 (9th Cir. 1994), reconciled § 2680(c) and § 2680(h) by barring intentional-tort claims involving seizure/detention of the aircraft while permitting false-arrest claims arising from the subsequent arrest of the owners days later.
