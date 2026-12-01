# Retrieval Record: `scotus/9526000753` (`evt-brief-response-disposition`)

## 1. Provisioned Case Inputs Read

- `data/cases/scotus/9526000753/events/evt-brief-response-disposition/event.yaml`
- `data/cases/scotus/9526000753/record/context.json` (`mode: forward`, `cutoff: 2026-12-01`)
- `data/cases/scotus/9526000753/record/snapshots/2026-12-01.json`
- `data/cases/scotus/9526000753/record/documents/documents.json`
- `data/cases/scotus/9526000753/record/documents/application.txt`
- `data/cases/scotus/9526000753/record/documents/application-response.txt`
- `metrics/statpack.md` and `metrics/statpack.json` (strictly-prior 10-Term `OT2016–OT2025` interim base-rate and subgroup counts)

## 2. Corpus Queries (`fedcourts query`) and Transfer Lines

1. `uv run fedcourts query --court scotus --include-applications --limit 15`
   - `ranged corpus reads: 3 GET(s), 786432 byte(s)`
2. `uv run fedcourts query --court scotus --disposition denied --include-applications --limit 15`
   - `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
3. `uv run fedcourts query --court scotus --docket-number 26-6246`
   - `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
4. `uv run fedcourts query --court scotus --docket-number 25-6623`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
5. `uv run fedcourts query --court scotus --docket-number 26-76` (first call in loop & repeat read)
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
6. `uv run fedcourts query --court scotus --docket-number 26-78` (first call in loop & repeat read)
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
7. `uv run fedcourts query --court scotus --docket-number 25A926` (first call in loop & repeat read)
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
8. `uv run fedcourts query --court scotus --limit 20`
   - `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
9. `uv run fedcourts query --court scotus --disposition denied --limit 100`
   - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
10. `uv run fedcourts query --court scotus --docket-number 25-6853`
    - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
11. `uv run fedcourts query --court scotus --docket-number 25A378`
    - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
12. `uv run fedcourts query --court scotus --docket-number 26A428`
    - `ranged corpus reads: 0 GET(s), 0 byte(s)`

## 3. Non-Corpus External Sources (`mode: forward`, accessed 2026-12-01)

### CourtListener MCP (`courtlistener`)
- **Southern District of Florida RECAP Docket (`1:08-cv-22909`)**: *Gonzalez v. Secretary, Florida Department of Corrections* (`https://www.courtlistener.com/docket/12433250/docket/`, accessed 2026-12-01) — verified ECF No. 48 (Nov. 24, 2026 order denying expedited 28 U.S.C. § 2251 stay motion), ECF No. 57 (Nov. 29, 2026 order on emergency Rule 60(b)(6) and stay motions), and ECF Nos. 58–59 (Nov. 30, 2026 Notice of Appeal and USCA acknowledgment).
- **Supreme Court of Florida Opinion (`SC2026-1769 & SC2026-1770`)**: *Ricardo Gonzalez v. State of Florida & Ricardo Gonzalez v. Secretary, Department of Corrections* (cluster ID `11071248`, filed Nov. 24, 2026, accessed 2026-12-01) — confirmed match with Appendix A of `application.txt`.
- **U.S. Court of Appeals for the Eleventh Circuit RECAP Search**: Checked for any docketed appeal/stay ruling for *Ricardo Gonzalez* filed on or after Nov. 1, 2026 (accessed 2026-12-01; none indexed yet).

### Official U.S. Supreme Court Public Docket & Order Pages (`supremecourt.gov`)
- **Docket No. 26A753 — *Ricardo Gonzalez v. Florida, et al.*** (`https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/26a753.html`, accessed 2026-12-01) — verified live proceedings match the `2026-12-01.json` snapshot (Nov. 29, 2026 application submitted to Justice Thomas; Nov. 30, 2026 response filed by Florida, et al.; undecided).
- **Docket No. 26A686 — *Thomas M. Overton v. Florida, et al.*** (`https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/26a686.html`, accessed 2026-12-01) — verified proceedings and referral/denial order on Nov. 19, 2026.
- **Docket No. 25A926 — *Melvin Trotter v. Florida, et al.*** (`https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/25a926.html`, accessed 2026-12-01) — verified proceedings, referral/denial order, and Justice Sotomayor's detached statement on Feb. 24, 2026.
- **Opinions Relating to Orders — October Term 2025** (`https://www.supremecourt.gov/opinions/relatingtoorders/25`, accessed 2026-12-01) — verified authorship frequency on OT2025 capital stay orders (`25A378` *Crawford*, `25A457` *Boyd*, `25A926` *Trotter*, `26A428` *Nelsen*).
- **Opinions Relating to Orders — October Term 2026** (`https://www.supremecourt.gov/opinions/relatingtoorders/26`, accessed 2026-12-01) — verified OT2026 detached writings relating to orders through Dec. 1, 2026.
