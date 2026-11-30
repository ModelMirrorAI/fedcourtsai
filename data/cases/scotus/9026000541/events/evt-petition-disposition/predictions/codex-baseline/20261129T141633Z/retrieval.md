The historical base rates come from the committed `metrics/statpack.md`, including its paid-segment relist, CVSG and amicus tables and its sal-v9 reached-band table.

I read `uv run fedcourts query --help` before the lookups below. I used `UV_NO_SYNC=1 UV_NO_CACHE=1` with the provisioned environment. The initial `uv run fedcourts paths --court scotus --docket 9026000541 --event evt-petition-disposition --role predictor` stopped at a read-only uv cache. Repeating it with those settings resolved the event path.

| Corpus lookup | Result | Transfer reported |
| --- | --- | --- |
| `uv run fedcourts query --court scotus --docket-number 24-203` | *Snope v. Brown*, denied June 2, 2025 after 16 distributions. An earlier rifle-ban petition, before the current lead grants. | `ranged corpus reads: 21 GET(s), 5505024 byte(s)` |
| `uv run fedcourts query --court scotus --docket-number 25-238` | *Khaya v. Cook County*, cited in the petition as *Viramontes*. Granted June 30, 2026. A merits brief was recorded and the merits judgment field was empty. | `ranged corpus reads: 1 GET(s), 262144 byte(s)` |
| `uv run fedcourts query --court scotus --docket-number 25-566` | *Grant v. Higgins*, granted June 30, 2026. The merits judgment field was empty. | `ranged corpus reads: 1 GET(s), 262144 byte(s)` |
| `uv run fedcourts query --court scotus --docket-number 21-902` | *Bianchi v. Frosh*, GVR, with a June 30, 2022 grant date. | `ranged corpus reads: 1 GET(s), 262144 byte(s)` |

I consulted these official Supreme Court docket feeds directly.

- No. 25-238 recorded the consolidation, the common question and the December 2, 2026 argument setting. [Khaya docket](https://www.supremecourt.gov/rss/cases/json/25-238.json)
- No. 25-566 confirmed that the Court limited its grant to the question in No. 25-238 and directed future filings to that docket. [Grant docket](https://www.supremecourt.gov/rss/cases/json/25-566.json)
- No. 21-902 returned no matching entry with my first order-text filter. A second read for “vacated” or the grant date returned the June 30, 2022 order remanding for reconsideration in light of *Bruen*. [Bianchi docket](https://www.supremecourt.gov/rss/cases/json/21-902.json)
