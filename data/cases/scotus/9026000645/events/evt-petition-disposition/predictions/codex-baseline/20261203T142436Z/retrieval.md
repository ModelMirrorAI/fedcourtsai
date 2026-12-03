**Corpus and base rates**

- `uv run fedcourts paths --court scotus --docket 9026000645 --event evt-petition-disposition --role predictor` initially failed on the read-only default uv cache. Retried with `UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts paths --court scotus --docket 9026000645 --event evt-petition-disposition --role predictor`, which resolved the event path.
- `UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts query --help` returned the available filters.
- `UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts query --court scotus --citation '283 U.S. 208' --limit 3` returned no rows and a sparse-citation coverage note. I gave it no weight. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts query --court scotus --docket-number 24-1180 --limit 1` returned *Thomas v. Humboldt County*, an earlier petition cited by the petitioners. Its record shows three distributions, denial on October 14, 2025, and no CVSG. `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
- Consulted the modern cert, paid relist, CVSG, amicus, originating-court and per-Term sections of `metrics/statpack.md`. Checked the private baseline in `metrics/statpack.json` under the displayed and frozen salience versions.

**CourtListener MCP**

Each call used opinion search. All five returned zero results.

- Colorado, docket 21SC781, filed May 14–16, 2023 (query a301b18b).
- U.S. Supreme Court, case name “Thomas v. Humboldt County,” filed October 12–16, 2025 (89146739).
- Colorado, citation 529 P.3d 599 (251cba9a).
- U.S. Supreme Court, docket 24-1180 (86f79332).
- Opinion text query `"Center for Excellence" AND "jury trial"`, filed May 14–17, 2023 (9f198130).

**Web documents**

- A direct request for the 2023 Colorado opinion returned HTTP 403. [Justia opinion URL](https://law.justia.com/cases/colorado/supreme-court/2023/21sc781.html)
- Opened the original appendix linked in the provisioned snapshot. The first read yielded the trial order striking the jury demand, pp. 486a–495a. A second fetch attempted to extract the Colorado Supreme Court's discussion by appendix page label using the PDF-text CLI. A third, page-indexed read recovered its discussion of Rule 38 and *Tull*, pp. 128a–135a. [Filed appendix](https://www.supremecourt.gov/DocketPDF/26/26-645/432593/20261112172813586_Ctr%20Higher%20Ed%20Appx%20E%20FILE%20Nov%2012%2026.pdf)
- Consulted the Court's 2025 Term index of writings relating to orders, then opened the linked PDF. Justice Gorsuch agreed with denial in *Thomas* on vehicle grounds and urged reconsideration of *Bombolis* in a future case. [Orders index](https://www.supremecourt.gov/opinions/relatingtoorders/25) · [Gorsuch statement](https://www.supremecourt.gov/opinions/25pdf/24-1180_dc8f.pdf)
