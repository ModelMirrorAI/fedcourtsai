I consulted the paid-petition salience, relist, amicus and Solicitor General tables and the modern-cert and originating-circuit tables in `metrics/statpack.md`. For the CLI commands below, I set `UV_CACHE_DIR=/tmp/fedcourts-uv-cache` after the first `uv run fedcourts paths --court scotus --docket 9026000541 --event evt-order-call-for-response-disposition --role predictor` failed on the read-only default cache. The repeated paths command succeeded. `uv run fedcourts query --help` returned the structured lookup options.

- `uv run fedcourts query --court scotus --docket-number 24-203` returned the *Snope v. Brown* record. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-238` returned *Khaya v. Cook County*, granted. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-566` returned *Grant v. Higgins*, granted. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 21-902` returned *Bianchi v. Frosh*, GVR. `ranged corpus reads: 1 GET(s), 262144 byte(s)`

### Supreme Court docket lookups

- The first read of No. 25-238 showed consolidation, the December 2 argument setting, and Viramontes’s dismissal motion. A second read failed locally because the HTML parsing module was unavailable. A third read using the standard library showed the November 9 order allowing the Solicitor General to argue and the November 23 dismissal limited to Viramontes. A fourth read filtering for a United States brief entry returned no matching text. [Cook County docket](https://www.supremecourt.gov/docket/docketfiles/html/public/25-238.html)
- The grant order in No. 25-566 limits review to the question presented in No. 25-238 and consolidates the cases. The docket also shows the December 2 argument setting. [Grant docket](https://www.supremecourt.gov/docket/docketfiles/html/public/25-566.html)
- The order in No. 21-902 confirmed a GVR in light of *Bruen*. [Bianchi docket](https://www.supremecourt.gov/docket/docketfiles/html/public/21-902.html)
- The June 2, 2025 denial in No. 24-203 records Alito and Gorsuch as voting to grant, a statement from Kavanaugh, and a dissent from Thomas. [Snope docket](https://www.supremecourt.gov/docket/docketfiles/html/public/24-203.html)
- A response-filings-only check of No. 26-541 returned the October 26 waiver and November 6 request with a December 7 deadline. [Recchia docket](https://www.supremecourt.gov/docket/docketfiles/html/public/26-541.html)
