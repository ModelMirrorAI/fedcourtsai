# Corpus statpack

**2154966** case(s): 90002 resolved, 2064964 open.

**Live/historical slice:** 60513 case(s), 59035 resolved — the polled population the live-slice sections below draw from. It also carries the interim application rows, which no cert section aggregates, so a cert section's denominator can sit below this count; 47034 docketed filing(s) across the walked Terms (exact for docketed numbers, a slight upper bound on real petitions — withheld serials still count).

**Overall base rate (resolved):** denied 51.5%, other 26.7%, granted 13.1%, dismissed 8.0%, gvr 0.7%, withdrawn 0.0%, granted-in-part 0.0%

**Dated share:** 59058 of 65997 machine-readable resolved case(s) carry a resolution date (89.5%) — the slice the time-masked replay clock can anchor.

**Filing → decision timing:** median 55d, p90 128d (mean 61.6d over 57060 dated case(s))

_Scope: docket **termination**, every court and both SCOTUS docket forms pooled — cert petitions beside emergency applications, whose lifespans differ by orders of magnitude. The mixture follows which rows carry a `date_decided` at all, so it tracks ingestion coverage rather than a chosen population, and the headline moves as coverage does. Read a petition-timing question off the per-Term table below, which keys on the cert-stage resolution date instead._

## Cases by court
_Scope: all courts; includes the frozen bulk import; counts are stored rows, each counted once._

| court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| scotus | 592823 | 59331 | 533492 | denied 77.4%, granted 19.4%, dismissed 1.7%, gvr 1.1%, other 0.4%, withdrawn 0.1% |
| ca9 | 247639 | 1463 | 246176 | other 94.5%, dismissed 2.6%, denied 2.0%, granted 0.8%, withdrawn 0.1% |
| ca5 | 203464 | 1502 | 201962 | other 91.0%, dismissed 4.0%, denied 3.5%, granted 1.5% |
| ca4 | 187218 | 15593 | 171625 | other 63.2%, dismissed 36.2%, denied 0.4%, granted 0.2%, granted-in-part 0.0% |
| ca6 | 142307 | 1320 | 140987 | other 93.9%, dismissed 3.4%, denied 1.4%, granted 1.3% |
| ca2 | 120926 | 2510 | 118416 | other 92.1%, dismissed 4.3%, denied 2.5%, granted 1.0%, granted-in-part 0.0%, withdrawn 0.0% |
| ca3 | 112972 | 1279 | 111693 | other 93.2%, dismissed 4.5%, denied 1.2%, granted 1.1% |
| ca8 | 103363 | 2378 | 100985 | other 89.9%, dismissed 4.4%, denied 2.9%, granted 2.7%, withdrawn 0.0% |
| ca11 | 95619 | 45 | 95574 | other 95.6%, denied 2.2%, granted 2.2% |
| ca7 | 92080 | 895 | 91185 | other 91.4%, dismissed 5.0%, denied 2.1%, granted 1.5% |
| ca10 | 81534 | 34 | 81500 | other 88.2%, denied 11.8% |
| cafc | 72586 | 11 | 72575 | other 100.0% |
| cadc | 57037 | 3042 | 53995 | other 94.3%, dismissed 2.2%, denied 2.0%, granted 1.5% |
| ca1 | 45337 | 599 | 44738 | other 86.3%, dismissed 8.0%, denied 5.0%, granted 0.7% |
| arwd | 18 | 0 | 18 | — |
| cand | 17 | 0 | 17 | — |
| nysd | 7 | 0 | 7 | — |
| flnd | 5 | 0 | 5 | — |
| ded | 3 | 0 | 3 | — |
| jpml | 2 | 0 | 2 | — |
| txed | 2 | 0 | 2 | — |
| flmd | 1 | 0 | 1 | — |
| gand | 1 | 0 | 1 | — |
| iasd | 1 | 0 | 1 | — |
| paed | 1 | 0 | 1 | — |
| _… 3 more bucket(s) in the JSON_ | | | | |

## SCOTUS cases by era
_Scope: scotus; includes the frozen bulk import; counts are stored rows, each counted once._

| era | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| (none) | 126115 | 267 | 125848 | other 76.4%, dismissed 17.6%, denied 4.5%, granted 1.5% |
| 2000s | 124840 | 13 | 124827 | other 100.0% |
| 1990s | 109307 | 12 | 109295 | other 91.7%, denied 8.3% |
| 2010s | 97492 | 24091 | 73401 | denied 75.6%, granted 21.8%, dismissed 1.5%, gvr 1.0%, withdrawn 0.0% |
| 1980s | 62149 | 1 | 62148 | other 100.0% |
| 1970s | 36385 | 3 | 36382 | other 100.0% |
| 2020s | 36376 | 34944 | 1432 | denied 79.2%, granted 17.9%, dismissed 1.7%, gvr 1.1%, withdrawn 0.1% |
| 1960s | 107 | 0 | 107 | — |
| 1910s | 20 | 0 | 20 | — |
| 1930s | 10 | 0 | 10 | — |
| 1940s | 8 | 0 | 8 | — |
| 1900s | 5 | 0 | 5 | — |
| 1880s | 4 | 0 | 4 | — |
| 1950s | 3 | 0 | 3 | — |
| 1850s | 1 | 0 | 1 | — |
| 1890s | 1 | 0 | 1 | — |

## Modern discretionary-cert petitions by disposition
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| disposition | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| denied | 43403 | 43403 | 0 | denied 100.0% |
| (open) | 1419 | 0 | 1419 | — |
| dismissed | 928 | 928 | 0 | dismissed 100.0% |
| granted | 651 | 651 | 0 | granted 100.0% |
| gvr | 646 | 646 | 0 | gvr 100.0% |

## Modern cert petitions by originating circuit
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| originating_court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| (none) | 12860 | 12315 | 545 | denied 96.5%, dismissed 2.1%, gvr 0.7%, granted 0.6% |
| ca9 | 5857 | 5716 | 141 | denied 94.9%, granted 2.1%, dismissed 1.9%, gvr 1.2% |
| ca5 | 5585 | 5448 | 137 | denied 94.6%, gvr 2.3%, granted 1.6%, dismissed 1.6% |
| ca11 | 3883 | 3800 | 83 | denied 94.7%, gvr 2.3%, dismissed 1.8%, granted 1.2% |
| ca4 | 3384 | 3309 | 75 | denied 95.0%, dismissed 2.3%, gvr 1.5%, granted 1.3% |
| ca6 | 3130 | 3054 | 76 | denied 95.8%, dismissed 1.5%, gvr 1.4%, granted 1.3% |
| ca2 | 2291 | 2227 | 64 | denied 92.9%, granted 2.6%, dismissed 2.3%, gvr 2.2% |
| ca8 | 2259 | 2203 | 56 | denied 95.4%, dismissed 2.0%, gvr 1.6%, granted 1.0% |
| ca3 | 1976 | 1925 | 51 | denied 94.7%, dismissed 2.7%, granted 1.6%, gvr 1.0% |
| ca7 | 1689 | 1640 | 49 | denied 95.1%, dismissed 2.4%, gvr 1.4%, granted 1.1% |
| ca10 | 1538 | 1506 | 32 | denied 94.4%, dismissed 2.1%, granted 1.9%, gvr 1.7% |
| cafc | 932 | 906 | 26 | denied 92.4%, dismissed 3.1%, granted 3.0%, gvr 1.5% |
| ca1 | 920 | 898 | 22 | denied 95.3%, granted 2.6%, dismissed 1.6%, gvr 0.6% |
| cadc | 718 | 681 | 37 | denied 89.1%, granted 5.9%, dismissed 2.9%, gvr 2.1% |
| fladistctapp4 | 5 | 0 | 5 | — |
| nebctapp | 2 | 0 | 2 | — |
| washctapp | 2 | 0 | 2 | — |
| alnd | 1 | 0 | 1 | — |
| cal | 1 | 0 | 1 | — |
| coloctapp | 1 | 0 | 1 | — |
| del | 1 | 0 | 1 | — |
| fla | 1 | 0 | 1 | — |
| fladistctapp1 | 1 | 0 | 1 | — |
| fladistctapp2 | 1 | 0 | 1 | — |
| fladistctapp5 | 1 | 0 | 1 | — |
| _… 8 more bucket(s) in the JSON_ | | | | |

## Cert petitions by relist count (paid scored segment)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. Relists are read off the stored distribution count, which holds the `dist-v3` reading; a parse change moves which entries count as a relist, not the tier labels, so the parse travels with the numbers. The count is an upper bound on true relists under either reading — a reschedule before first consideration also adds a distribution entry._

| relist_bucket | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| 0 | 10781 | 10431 | 350 | denied 96.9%, dismissed 1.3%, granted 1.3%, gvr 0.5% |
| 1 | 2604 | 2549 | 55 | denied 85.2%, granted 8.6%, gvr 5.3%, dismissed 1.0% |
| 2 | 514 | 501 | 13 | denied 57.3%, granted 28.3%, gvr 13.0%, dismissed 1.4% |
| 3+ | 509 | 491 | 18 | denied 62.1%, granted 22.8%, gvr 14.1%, dismissed 1.0% |
| (unknown) | 1 | 0 | 1 | — |

## Cert petitions by CVSG status (paid scored segment)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| cvsg | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| none | 14222 | 13805 | 417 | denied 92.5%, granted 4.1%, gvr 2.2%, dismissed 1.2% |
| cvsg | 186 | 167 | 19 | denied 62.3%, granted 29.3%, gvr 6.0%, dismissed 2.4% |
| (unknown) | 1 | 0 | 1 | — |

## Cert petitions by amicus-brief count (paid scored segment)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. Amicus briefs are counted at the petition's disposition — every docket entry before the first disposition entry, the same where-it-ended timing the relist cut reads off its stored count — so a granted case's merits amici are not counted. The per-entry reading is the interim amicus count's: each entry naming amicus or amici curiae, plus each distinct lead filer docketed as submitted and not yet accepted, less the Court's orders on amicus motions, so a brief filed by motion counts once. It is a stakes proxy, not a census of briefs: a multi-filer brief counts once, a paper reciting the phrase (a consent to amicus filings, a certificate of service on a brief) counts beside the briefs, and the Solicitor General's invited brief counts, so a CVSG petition whose invited brief is on the record sits at 1 or above by construction. `(unknown)` is a row the live poll has not read since the count was stored. The split is a marginal one — it describes the populations, not what the count adds over the relist and CVSG cuts._

| cert_amicus | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| 0 | 11585 | 11311 | 274 | denied 95.1%, granted 1.9%, gvr 1.8%, dismissed 1.2% |
| 2+ | 1595 | 1486 | 109 | denied 76.3%, granted 18.1%, gvr 4.4%, dismissed 1.1% |
| 1 | 1228 | 1175 | 53 | denied 83.6%, granted 10.2%, gvr 4.7%, dismissed 1.5% |
| (unknown) | 1 | 0 | 1 | — |

## Cert petitions by capital-case marking (paid scored segment)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. The capital flag is latched from supremecourt.gov's own `bCapitalCase` payload field, OR-ed with the `*** CAPITAL CASE ***` annotation the same channel appends to the docket number — either alone under-reports, and no other channel serves either reading. So `last_live_polled` is the column's coverage sentinel: a row no live poll stamped buckets as `(unknown)` rather than as unmarked, and none appear here because this section is already scoped to the live slice, which is that stamp. Inside the slice the stamp records an attempted poll rather than an ingested payload, so `unmarked` means no channel that wrote the row read either signal — silence, not a denial. Read it as an upper bound: contamination runs one way, into `unmarked`, so it can only shrink the gap between these buckets, never widen it. The split is a marginal one — it describes what the two populations are, not what the marking adds over the cuts beside it._

| capital_case | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| unmarked | 14228 | 13797 | 431 | denied 92.2%, granted 4.3%, gvr 2.3%, dismissed 1.3% |
| capital | 181 | 175 | 6 | denied 85.7%, granted 8.6%, gvr 5.1%, dismissed 0.6% |

## Cert petitions by salience band
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| salience_band | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| baseline | 11614 | 11264 | 350 | denied 97.3%, dismissed 1.3%, granted 0.8%, gvr 0.6% |
| elevated | 1388 | 1376 | 12 | denied 79.4%, granted 13.9%, gvr 6.0%, dismissed 0.7% |
| high | 826 | 785 | 41 | denied 63.9%, granted 22.2%, gvr 12.5%, dismissed 1.4% |
| state | 336 | 321 | 15 | denied 80.1%, granted 10.0%, gvr 8.1%, dismissed 1.9% |
| federal | 245 | 226 | 19 | granted 53.5%, denied 23.0%, gvr 20.4%, dismissed 3.1% |

## Petitions by originating court (incl. state courts)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| originating_court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| ca9 | 5857 | 5716 | 141 | denied 94.9%, granted 2.1%, dismissed 1.9%, gvr 1.2% |
| ca5 | 5585 | 5448 | 137 | denied 94.6%, gvr 2.3%, granted 1.6%, dismissed 1.6% |
| ca11 | 3883 | 3800 | 83 | denied 94.7%, gvr 2.3%, dismissed 1.8%, granted 1.2% |
| ca4 | 3384 | 3309 | 75 | denied 95.0%, dismissed 2.3%, gvr 1.5%, granted 1.3% |
| ca6 | 3130 | 3054 | 76 | denied 95.8%, dismissed 1.5%, gvr 1.4%, granted 1.3% |
| ca2 | 2291 | 2227 | 64 | denied 92.9%, granted 2.6%, dismissed 2.3%, gvr 2.2% |
| ca8 | 2259 | 2203 | 56 | denied 95.4%, dismissed 2.0%, gvr 1.6%, granted 1.0% |
| ca3 | 1976 | 1925 | 51 | denied 94.7%, dismissed 2.7%, granted 1.6%, gvr 1.0% |
| ca7 | 1689 | 1640 | 49 | denied 95.1%, dismissed 2.4%, gvr 1.4%, granted 1.1% |
| (none) | 1652 | 1417 | 235 | denied 99.2%, dismissed 0.8% |
| ca10 | 1538 | 1506 | 32 | denied 94.4%, dismissed 2.1%, granted 1.9%, gvr 1.7% |
| cafc | 932 | 906 | 26 | denied 92.4%, dismissed 3.1%, granted 3.0%, gvr 1.5% |
| ca1 | 920 | 898 | 22 | denied 95.3%, granted 2.6%, dismissed 1.6%, gvr 0.6% |
| cadc | 718 | 681 | 37 | denied 89.1%, granted 5.9%, dismissed 2.9%, gvr 2.1% |
| Supreme Court of Florida | 624 | 614 | 10 | denied 97.6%, dismissed 2.3%, gvr 0.2% |
| Court of Criminal Appeals of Texas | 394 | 387 | 7 | denied 96.9%, dismissed 1.3%, gvr 1.3%, granted 0.5% |
| Court of Appeal of California, Second Appellate District | 324 | 313 | 11 | denied 93.6%, dismissed 3.8%, gvr 2.2%, granted 0.3% |
| Supreme Court of Virginia | 310 | 301 | 9 | denied 98.3%, dismissed 1.0%, gvr 0.7% |
| Supreme Court of California | 301 | 295 | 6 | denied 96.3%, dismissed 3.7% |
| Court of Criminal Appeals of Oklahoma | 247 | 245 | 2 | denied 89.0%, gvr 7.3%, dismissed 2.4%, granted 1.2% |
| District Court of Appeal of Florida, Fourth District | 230 | 196 | 34 | denied 95.9%, dismissed 3.6%, granted 0.5% |
| Appellate Court of Illinois, First District | 223 | 220 | 3 | denied 99.1%, dismissed 0.9% |
| Court of Appeals of Michigan | 222 | 215 | 7 | denied 98.6%, dismissed 1.4% |
| District of Columbia Court of Appeals | 184 | 183 | 1 | denied 96.7%, dismissed 2.2%, granted 0.5%, gvr 0.5% |
| District Court of Appeal of Florida, First District | 157 | 150 | 7 | denied 96.7%, dismissed 3.3% |
| _… 351 more bucket(s) in the JSON_ | | | | |

## SCOTUS cert petitions by Term
_Live/historical slice; counts of stored rows, each counted once. Most recent 10 of 10 Term(s); the JSON artifact carries every Term and the per-fee-class detail. The filings column is exact for docketed numbers and a slight upper bound on real petitions — withheld serials still count — and is not nested with `ingested`, which can exceed it._

| Term | filings (paid/IFP) | ingested | resolved | base rate | grant rate | grants | median days | complete |
| --- | --- | --: | --: | --- | --- | --: | --: | --- |
| 2026 | 791/1503 | 2294 | 1336 | denied 96.8%, dismissed 1.4%, granted 1.0%, gvr 0.8% | 1.8% | 24 | 61 | ✓/✓ |
| 2025 | 1432/2702 | 4134 | 4036 | denied 95.2%, dismissed 2.0%, granted 1.4%, gvr 1.4% | 2.8% | 112 | 64 | ✓/✓ |
| 2024 | 1329/2529 | 3859 | 3809 | denied 94.9%, dismissed 1.9%, granted 1.8%, gvr 1.3% | 3.2% | 120 | 63 | ✓/✓ |
| 2023 | 1375/2848 | 4223 | 4166 | denied 94.7%, dismissed 2.0%, granted 1.7%, gvr 1.6% | 3.3% | 139 | 63 | ✓/✓ |
| 2022 | 1252/2907 | 4159 | 4117 | denied 94.8%, dismissed 2.6%, granted 1.7%, gvr 1.0% | 2.6% | 109 | 63 | ✓/✓ |
| 2021 | 1611/3288 | 4900 | 4861 | denied 95.0%, dismissed 1.9%, gvr 1.8%, granted 1.3% | 3.1% | 151 | 62 | ✓/✓ |
| 2020 | 1829/3477 | 5306 | 5276 | denied 94.5%, dismissed 2.4%, gvr 1.6%, granted 1.5% | 3.1% | 162 | 63 | ✓/✓ |
| 2019 | 1478/3930 | 5411 | 5369 | denied 95.1%, dismissed 2.0%, gvr 1.6%, granted 1.3% | 3.0% | 159 | 66 | ✓/✓ |
| 2018 | 1593/4847 | 6445 | 6389 | denied 95.7%, dismissed 1.9%, granted 1.2%, gvr 1.2% | 2.4% | 151 | 63 | ✓/✓ |
| 2017 | 1718/4595 | 6316 | 6269 | denied 95.3%, dismissed 1.9%, gvr 1.4%, granted 1.3% | 2.7% | 170 | 67 | ✓/✓ |

**The `granted` / `gvr` split is not comparable across Terms.** The `gvr` label is a forward convention: a resolution recorded before it existed keeps `granted`, and no post-hoc rule separates a merits GVR from a plenary grant without re-resolving the source. OT2023 and OT2024 were resolved into the corpus inside that window, so they carry **zero** GVRs against 30-59% of the grant family in every Term either side of them — ingestion history, not the Court changing behaviour. Read the grant family as one number — the JSON artifacts publish it per Term as `est_grant_family_rate` — because the split is safe within a Term and meaningless between them.

### Segment base rate by salience band (sal-v10)
_Paid scored-segment grant rate per band, this Term's live slice only (stored rows, each counted once); the leakage-safe base rate the predict prompt is designed to anchor on and the evaluator will score skill against. `n` is the resolved denominator. The bracketed `reached` figure is the same band on a **risk-set** denominator — every petition that ever reached the band, not only those that ended in it — which is the rate a live petition actually faces, since a band only ever strengthens. **Which figure is scored depends on how the band was obtained**: a cell carrying a band frozen at prediction is scored against the bracketed one, because that is the population it was in; a cell without one falls back to its terminal band and the leading figure, which at least agrees with it. A risk set follows each petition's own **reachable** ladder, not this row's left-to-right order: where the vocabulary interleaves a fixed-at-filing caption class among the trajectory tiers (`federal`, `state`), a private petitioner is in no caption band's risk set and a state one is in none of `federal`'s, `elevated`'s or `baseline`'s. So the bracketed denominators are cumulative **down one class's own bands** and a **partition across** classes: each class's weakest reachable band carries that whole class, and those class floors together carry the scored segment. So the weakest band's bracketed figure is that class's own grant rate, not the whole segment's, and a band with nothing reachable above it shows its two figures coinciding. Most recent 10 of 10 Term(s) — pooling a band over the rows below is bounded by what this table renders._

| Term | federal | high | state | elevated | baseline |
| --- | --- | --- | --- | --- | --- |
| 2026 | 90.9% (n=11) [reached 90.9%, n=11] | 25.0% (n=4) [reached 25.0%, n=4] | 12.5% (n=8) [reached 22.2%, n=9] | 50.0% (n=6) [reached 33.3%, n=9] | 0.3% (n=379) [reached 1.0%, n=388] |
| 2025 | 57.1% (n=28) [reached 57.1%, n=28] | 36.2% (n=69) [reached 36.2%, n=69] | 13.6% (n=22) [reached 31.2%, n=32] | 18.8% (n=117) [reached 22.7%, n=176] | 1.4% (n=1131) [reached 4.3%, n=1307] |
| 2024 | 62.5% (n=16) [reached 62.5%, n=16] | 43.2% (n=95) [reached 43.2%, n=95] | 24.1% (n=29) [reached 31.6%, n=38] | 18.7% (n=123) [reached 28.2%, n=209] | 1.5% (n=1034) [reached 6.0%, n=1243] |
| 2023 | 86.7% (n=30) [reached 86.7%, n=30] | 26.5% (n=83) [reached 26.5%, n=83] | 12.0% (n=25) [reached 18.8%, n=32] | 23.9% (n=159) [reached 24.3%, n=235] | 1.9% (n=1048) [reached 6.0%, n=1283] |
| 2022 | 89.5% (n=19) [reached 89.5%, n=19] | 34.1% (n=82) [reached 34.1%, n=82] | 10.7% (n=28) [reached 13.9%, n=36] | 22.7% (n=128) [reached 27.2%, n=202] | 1.5% (n=981) [reached 5.9%, n=1183] |
| 2021 | 75.0% (n=12) [reached 75.0%, n=12] | 26.5% (n=117) [reached 26.5%, n=117] | 27.3% (n=55) [reached 21.9%, n=96] | 25.5% (n=153) [reached 27.9%, n=229] | 1.5% (n=1240) [reached 5.7%, n=1469] |
| 2020 | 67.4% (n=43) [reached 67.4%, n=43] | 30.6% (n=85) [reached 30.6%, n=85] | 30.6% (n=36) [reached 38.6%, n=44] | 21.7% (n=175) [reached 23.0%, n=252] | 1.5% (n=1445) [reached 4.7%, n=1697] |
| 2019 | 96.3% (n=27) [reached 96.3%, n=27] | 28.2% (n=78) [reached 28.2%, n=78] | 9.3% (n=43) [reached 15.4%, n=52] | 18.2% (n=137) [reached 20.9%, n=206] | 1.9% (n=1163) [reached 4.7%, n=1369] |
| 2018 | 47.6% (n=21) [reached 47.6%, n=21] | 37.3% (n=75) [reached 37.3%, n=75] | 14.7% (n=34) [reached 23.8%, n=42] | 19.7% (n=152) [reached 24.2%, n=219] | 1.6% (n=1290) [reached 4.8%, n=1509] |
| 2017 | 75.0% (n=16) [reached 75.0%, n=16] | 49.5% (n=97) [reached 49.5%, n=97] | 14.6% (n=41) [reached 20.0%, n=50] | 14.7% (n=184) [reached 26.1%, n=272] | 0.7% (n=1343) [reached 5.0%, n=1615] |

_Replay/backtest cells: your anchoring clock is `record/context.json`'s `decided_before`, an October Term — anchor only on Term rows strictly preceding it, because later Terms post-date what you are allowed to know. These rows are keyed on the **docket-number** Term, so your own Term's row already contains your case._

## The interim docket (applications)
_SCOTUS application dockets (`YYAnnn` — stays, injunctions, vacaturs, and the time-extension requests that dominate the docket), split by application-Term year; raw counts of application **numbers**: a number the corpus stores under two case ids counts once, at its lowest-docket-id row among those the live channel observed (parsed or live-polled), or among all of them where none was. The rows below **ground the interim stage's scored base rate**: an application cell is scored against the grant rate pooled over the resolved substantive slice of application-Terms strictly before its own, unweighted, and only where that pooled sample clears the pre-registered per-pool floor (`INTERIM_BASE_RATE_MIN_RESOLVED` = 50); below it there is no baseline and no substitute — not this table's pack-level rate, which contains the case's own Term, and not one Term's alone (docs/salience.md). Extensions are counted so their dominance stays visible, but they never pool into any rate. Five caveats travel with the number wherever it is quoted: resolved means a machine-matched interim disposition, so the resolved slice is selected for machine-matchable resolution text and an unmatched resolution stays visibly unresolved rather than entering any denominator; withdrawn/dismissed resolutions count as ungranted; a mixed partial disposition reads denial-first; **parse coverage is uneven across Terms** (`unparsed` below), so a pooled rate blends a Term the poller covered fully with one it reached only in part; and the **scored population is narrower than the pooled one** — the interim reserve fills its slots in escalation-ladder order, so a predicted application sits systematically higher on those rungs than this cohort, and interim skill against this rate is not by itself evidence of forecast skill (docs/salience.md). This is not a salience-band product and carries no salience version. The escalation-signal columns count over **all** substantive applications in the slice, pending ones included — so their denominator is not the resolved count beside them, and they are right-censored rather than terminal. They also read each row **as at its last poll**: the columns max-latch, the application rotation re-polls only unresolved applications, and a resolved row's values are final — so a Term's columns are only as uniform as the poll recency of the rows behind them. No rate here conditions on them; the as-at-prediction values a conditioned rate would need live on the cells' own frozen contexts. Replay/backtest cells: the cert Term tables' self-selection rule applies here too — anchor only on Term rows strictly preceding `record/context.json`'s `decided_before`, an October Term._

**28224** application(s): 11189 extension, 1643 substantive, 628 unknown ask, 14764 never parsed.

**Substantive slice:** 1623 resolved, 182 granted — grant rate 11.2% (n=1623). Escalation signals: response requested 314, referred to the Court 886, with amicus 143.

| Term | applications | extension | substantive | unknown | unparsed | resolved (subst.) | granted | grant rate | resp. requested | referred | amicus |
| --- | --: | --: | --: | --: | --: | --: | --: | --- | --: | --: | --: |
| 2026 | 917 | 733 | 147 | 37 | 0 | 143 | 11 | 7.7% (n=143) | 21 | 45 | 22 |
| 2025 | 1467 | 1181 | 227 | 59 | 0 | 226 | 17 | 7.5% (n=226) | 27 | 107 | 27 |
| 2024 | 1295 | 1040 | 194 | 61 | 0 | 194 | 16 | 8.2% (n=194) | 47 | 123 | 36 |
| 2023 | 1177 | 996 | 127 | 54 | 0 | 127 | 18 | 14.2% (n=127) | 36 | 89 | 16 |
| 2022 | 1131 | 962 | 103 | 66 | 0 | 103 | 9 | 8.7% (n=103) | 14 | 61 | 8 |
| 2021 | 876 | 708 | 121 | 47 | 0 | 120 | 30 | 25.0% (n=120) | 42 | 65 | 28 |
| 2020 | 178 | 3 | 135 | 40 | 0 | 133 | 25 | 18.8% (n=133) | 40 | 73 | 1 |
| 2019 | 1071 | 913 | 121 | 37 | 0 | 119 | 12 | 10.1% (n=119) | 28 | 67 | 0 |
| 2018 | 1369 | 1208 | 115 | 46 | 0 | 113 | 12 | 10.6% (n=113) | 20 | 68 | 0 |
| 2017 | 1425 | 1245 | 129 | 50 | 1 | 124 | 12 | 9.7% (n=124) | 15 | 60 | 3 |
| 2016 | 1268 | 1093 | 108 | 52 | 15 | 107 | 9 | 8.4% (n=107) | 13 | 56 | 1 |
| 2015 | 1303 | 1107 | 116 | 79 | 1 | 114 | 11 | 9.6% (n=114) | 11 | 72 | 1 |
| 2014 | 1312 | 0 | 0 | 0 | 1312 | 0 | 0 | — | 0 | 0 | 0 |
| 2013 | 1286 | 0 | 0 | 0 | 1286 | 0 | 0 | — | 0 | 0 | 0 |
| 2012 | 1251 | 0 | 0 | 0 | 1251 | 0 | 0 | — | 0 | 0 | 0 |
| 2011 | 1255 | 0 | 0 | 0 | 1255 | 0 | 0 | — | 0 | 0 | 0 |
| 2010 | 1277 | 0 | 0 | 0 | 1277 | 0 | 0 | — | 0 | 0 | 0 |
| 2009 | 1267 | 0 | 0 | 0 | 1267 | 0 | 0 | — | 0 | 0 | 0 |
| 2008 | 1166 | 0 | 0 | 0 | 1166 | 0 | 0 | — | 0 | 0 | 0 |
| 2007 | 1043 | 0 | 0 | 0 | 1043 | 0 | 0 | — | 0 | 0 | 0 |
| 2006 | 1243 | 0 | 0 | 0 | 1243 | 0 | 0 | — | 0 | 0 | 0 |
| 2005 | 1236 | 0 | 0 | 0 | 1236 | 0 | 0 | — | 0 | 0 | 0 |
| 2004 | 1079 | 0 | 0 | 0 | 1079 | 0 | 0 | — | 0 | 0 | 0 |
| 2003 | 1064 | 0 | 0 | 0 | 1064 | 0 | 0 | — | 0 | 0 | 0 |
| 2002 | 262 | 0 | 0 | 0 | 262 | 0 | 0 | — | 0 | 0 | 0 |
| 2001 | 6 | 0 | 0 | 0 | 6 | 0 | 0 | — | 0 | 0 | 0 |

### Substantive applications by applicant class
_The scored pool an application docketed in OT2026 reads — the 10 application-Term(s) before OT2026, the `finer_*` counts — split by who applies and whether the Court's docket marks the case capital. The applicant's class is `caption-v2` over the applicant caption: `federal` is the United States, its agencies and its officers named by federal office; `state` a State and its officers, a local officer the caption names by office (a sheriff, a warden, a district attorney) included, so a State asking to vacate a stay of execution reads `state`, in the `capital` column; `private` everyone else, a city or county named as itself included. **Descriptive context, not a yardstick**: an interim cell is still scored against the whole pool (the bottom-right cell, scored only where it reaches `INTERIM_BASE_RATE_MIN_RESOLVED` = 50), never against its own class's cell. A cell or margin under 30 resolved applications (`INTERIM_APPLICANT_CUT_MIN_RESOLVED`) shows its counts and no rate: thin evidence, not a figure. A margin pools its cells, so it is a coarser population than any one of them and can sit far from a thin cell. The pool's caveats hold for every cell: the scored applications are selected higher on the escalation ladder than this cohort, parse coverage is uneven across Terms, and a missed capital marking can only read `unmarked`, so the gap between the columns is a lower bound. The `federal` row spans administrations. Replay/backtest cells: pool the per-Term `applicant_cuts` in `statpack.json` over the Terms your own scored pool reads instead._

| applicant | capital | unmarked | all |
| --- | --- | --- | --- |
| federal | 7/8, below floor | 68.4% (39/57) | 70.8% (46/65) |
| state | 13/20, below floor | 41.4% (24/58) | 47.4% (37/78) |
| private | 3.5% (10/288) | 7.0% (63/906) | 6.1% (73/1194) |
| all | 9.5% (30/316) | 12.3% (126/1021) | 11.7% (156/1337) |

## The merits docket (granted cases)
_SCOTUS cases whose cert grant opened a merits proceeding — a plain or partial grant; a GVR or summary reversal decides in the cert order itself, so it is a cert-stage fact and is excluded by its disposition label and, label-independently, by the grant-to-judgment gap: a parsed judgment dated on or before its own grant rode the cert order, whatever the label says, and sits outside this cohort in the excluded count its slice publishes — so every judgment in the parsed slice provably postdates its grant, while a parsed judgment with no date to test stays in `granted` as a visible coverage gap. **The count columns are two populations, not three nested ones:** the guard removes an excluded row before the cohort, so `excluded` sits outside `granted` — per Term, `granted` + `excluded` is that Term's pre-guard population of merits-opening grants — while `parsed` is a subset of `granted` and never exceeds it. `parsed` + `excluded` running past `granted` is addition across the two populations, not an inconsistency. Split by the October Term certiorari was granted in: a grant-date-keyed axis that does **not** align with the cert tables' docket-number Terms (a petition docketed in Term T is routinely granted in T+1), and Terms with no parsed judgment are omitted from the table. Raw counts. The judgment distribution and disturbed rate cover the **parsed** slice only — cases whose stored snapshot the deterministic merits parser could read — and `parsed` against `granted` states that coverage; the gap blends still-pending cases (granted, not yet decided) with genuine parse gaps, so a recent Term's thin `parsed` is mostly pendency, not parser failure. The per-Term disturbed rates (reversed + vacated + affirmed-in-part over parsed) are the committed feed of the registered merits Brier baseline: a merits cell's skill is scored against these rates pooled over grant Terms **strictly before** the case's (docs/decision-model.md), so a skill claim exists only where strictly-prior Terms carry parsed judgments — and the rate is measured over exactly the population a merits cell is drawn from, which is why the cert-order grants are excluded. A DIG or an equally divided affirmance counts as undisturbed (both leave the judgment below standing) and sits in the scored pool on that footing, since the baseline's denominator counts it the same way. This is not a salience-band product and carries no salience version. Replay/backtest cells: the cert Term tables' self-selection rule applies here too — anchor only on Term rows strictly preceding `record/context.json`'s `decided_before`, an October Term._

**623** granted case(s) in the cohort, 561 of them with a parsed, dated judgment. A further 28 grant(s) the pool guard removed before the cohort (judgment dated on or before its own grant) are **not** among those 623 — counted across every grant Term, including any the table omits for want of a parsed judgment.

**Parsed slice:** 149 affirmed, 253 reversed, 131 vacated, 12 affirmed in part, 12 DIG, 4 equally divided — disturbed rate 70.6% (n=561).

| Term | granted | excluded (not in granted) | parsed | affirmed | reversed | vacated | in part | DIG | equally divided | disturbed | disturbed rate |
| --- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: | --- |
| 2025 | 53 | 9 | 27 | 7 | 14 | 6 | 0 | 0 | 0 | 20 | 74.1% (n=27) |
| 2024 | 79 | 1 | 77 | 21 | 39 | 13 | 0 | 2 | 2 | 52 | 67.5% (n=77) |
| 2023 | 56 | 0 | 56 | 17 | 22 | 13 | 0 | 4 | 0 | 35 | 62.5% (n=56) |
| 2022 | 73 | 1 | 73 | 21 | 24 | 27 | 0 | 1 | 0 | 51 | 69.9% (n=73) |
| 2021 | 62 | 3 | 62 | 15 | 30 | 8 | 5 | 3 | 1 | 43 | 69.4% (n=62) |
| 2020 | 81 | 3 | 73 | 13 | 41 | 19 | 0 | 0 | 0 | 60 | 82.2% (n=73) |
| 2019 | 60 | 2 | 58 | 11 | 33 | 11 | 2 | 1 | 0 | 46 | 79.3% (n=58) |
| 2018 | 81 | 3 | 78 | 23 | 30 | 20 | 4 | 1 | 0 | 54 | 69.2% (n=78) |
| 2017 | 58 | 6 | 57 | 21 | 20 | 14 | 1 | 0 | 1 | 35 | 61.4% (n=57) |

## Per-Justice merits votes (complete lineups)
_Each Justice's votes on the signed decisions whose writings seat every Justice, by the October Term of the opinions listing (the decision's Term). Per curiams and lineups the record could not seat are counted in `documents` only, and they are not missing at random: summary reversals, which lean toward disturbing, are among them. **With judgment** is of `sat`, and a vote in part on each side is in `sat` and on neither side. **Disturb** is of the whole-side votes on a plain affirmed, reversed or vacated judgment: with the judgment where it was reversed or vacated, in dissent where it was affirmed. A DIG, an equally divided Court and a mixed judgment are left out, so this axis is narrower than the merits section's disturbed rate and not comparable with it. A merits forecast pools only the Terms **strictly before** its case's grant Term. Pairwise agreement counts are in `statpack.json` (`justice_votes.terms[].pairs`). Under each Term's heading, **lineup shapes** counts two shapes among its complete decisions: **unanimous**, every sitting Justice wholly with the judgment, and **ideological split**, the sitting Justices appointed by a Republican president with the judgment and every other sitting Justice in dissent. Every other complete decision is some other division. Complete decisions leave out the documents whose lineup could not be seated in full, divided ones among them, so the unanimous share is of the decisions seated._

### OT2026: 25 of 33 document(s) complete, 24 with a plain judgment

Lineup shapes: 8 unanimous (32.0%), 8 ideological split (32.0%), of 25 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 25 | 20 (80.0%) | 0 | 17 of 24 (70.8%) |
| Barrett | 25 | 22 (88.0%) | 0 | 17 of 24 (70.8%) |
| Gorsuch | 25 | 20 (80.0%) | 0 | 17 of 24 (70.8%) |
| Jackson | 25 | 13 (52.0%) | 2 | 9 of 22 (40.9%) |
| Kagan | 25 | 15 (60.0%) | 2 | 11 of 22 (50.0%) |
| Kavanaugh | 25 | 23 (92.0%) | 1 | 18 of 23 (78.3%) |
| Roberts | 25 | 25 (100.0%) | 0 | 19 of 24 (79.2%) |
| Sotomayor | 25 | 14 (56.0%) | 1 | 10 of 23 (43.5%) |
| Thomas | 25 | 20 (80.0%) | 0 | 17 of 24 (70.8%) |

### OT2025: 54 of 73 document(s) complete, 53 with a plain judgment

Lineup shapes: 24 unanimous (44.4%), 11 ideological split (20.4%), of 54 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 53 | 44 (83.0%) | 0 | 28 of 52 (53.8%) |
| Barrett | 54 | 49 (90.7%) | 0 | 33 of 53 (62.3%) |
| Gorsuch | 54 | 46 (85.2%) | 0 | 32 of 53 (60.4%) |
| Jackson | 54 | 37 (68.5%) | 1 | 26 of 52 (50.0%) |
| Kagan | 54 | 39 (72.2%) | 1 | 28 of 52 (53.8%) |
| Kavanaugh | 54 | 50 (92.6%) | 1 | 32 of 52 (61.5%) |
| Roberts | 54 | 52 (96.3%) | 0 | 35 of 53 (66.0%) |
| Sotomayor | 54 | 40 (74.1%) | 1 | 27 of 52 (51.9%) |
| Thomas | 54 | 45 (83.3%) | 0 | 29 of 53 (54.7%) |

### OT2024: 56 of 66 document(s) complete, 55 with a plain judgment

Lineup shapes: 24 unanimous (42.9%), 6 ideological split (10.7%), of 56 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 55 | 42 (76.4%) | 0 | 31 of 54 (57.4%) |
| Barrett | 56 | 50 (89.3%) | 2 | 37 of 53 (69.8%) |
| Gorsuch | 54 | 41 (75.9%) | 1 | 30 of 52 (57.7%) |
| Jackson | 56 | 40 (71.4%) | 2 | 40 of 53 (75.5%) |
| Kagan | 56 | 47 (83.9%) | 2 | 37 of 53 (69.8%) |
| Kavanaugh | 56 | 52 (92.9%) | 0 | 41 of 55 (74.5%) |
| Roberts | 56 | 54 (96.4%) | 0 | 41 of 55 (74.5%) |
| Sotomayor | 56 | 43 (76.8%) | 3 | 38 of 52 (73.1%) |
| Thomas | 56 | 44 (78.6%) | 0 | 33 of 55 (60.0%) |

### OT2023: 53 of 60 document(s) complete, 51 with a plain judgment

Lineup shapes: 23 unanimous (43.4%), 10 ideological split (18.9%), of 53 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 52 | 43 (82.7%) | 0 | 31 of 50 (62.0%) |
| Barrett | 53 | 48 (90.6%) | 0 | 35 of 51 (68.6%) |
| Gorsuch | 53 | 42 (79.2%) | 0 | 38 of 51 (74.5%) |
| Jackson | 53 | 37 (69.8%) | 1 | 33 of 50 (66.0%) |
| Kagan | 53 | 37 (69.8%) | 0 | 33 of 51 (64.7%) |
| Kavanaugh | 53 | 50 (94.3%) | 0 | 35 of 51 (68.6%) |
| Roberts | 53 | 51 (96.2%) | 0 | 34 of 51 (66.7%) |
| Sotomayor | 53 | 37 (69.8%) | 0 | 33 of 51 (64.7%) |
| Thomas | 53 | 43 (81.1%) | 0 | 33 of 51 (64.7%) |

### OT2022: 53 of 57 document(s) complete, 50 with a plain judgment

Lineup shapes: 25 unanimous (47.2%), 4 ideological split (7.5%), of 53 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 53 | 41 (77.4%) | 2 | 33 of 48 (68.8%) |
| Barrett | 53 | 49 (92.5%) | 0 | 28 of 50 (56.0%) |
| Gorsuch | 53 | 43 (81.1%) | 1 | 35 of 49 (71.4%) |
| Jackson | 53 | 44 (83.0%) | 1 | 28 of 49 (57.1%) |
| Kagan | 53 | 43 (81.1%) | 0 | 30 of 50 (60.0%) |
| Kavanaugh | 53 | 50 (94.3%) | 1 | 32 of 49 (65.3%) |
| Roberts | 53 | 49 (92.5%) | 1 | 31 of 49 (63.3%) |
| Sotomayor | 53 | 44 (83.0%) | 0 | 29 of 50 (58.0%) |
| Thomas | 53 | 41 (77.4%) | 0 | 29 of 50 (58.0%) |

### OT2021: 56 of 66 document(s) complete, 54 with a plain judgment

Lineup shapes: 16 unanimous (28.6%), 10 ideological split (17.9%), of 56 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 56 | 46 (82.1%) | 1 | 36 of 53 (67.9%) |
| Barrett | 54 | 49 (90.7%) | 0 | 38 of 52 (73.1%) |
| Breyer | 56 | 36 (64.3%) | 4 | 35 of 51 (68.6%) |
| Gorsuch | 56 | 42 (75.0%) | 0 | 40 of 54 (74.1%) |
| Kagan | 56 | 38 (67.9%) | 4 | 35 of 51 (68.6%) |
| Kavanaugh | 56 | 53 (94.6%) | 0 | 41 of 54 (75.9%) |
| Roberts | 56 | 52 (92.9%) | 1 | 41 of 54 (75.9%) |
| Sotomayor | 56 | 33 (58.9%) | 4 | 34 of 51 (66.7%) |
| Thomas | 56 | 44 (78.6%) | 1 | 35 of 54 (64.8%) |

### OT2020: 51 of 66 document(s) complete, 48 with a plain judgment

Lineup shapes: 25 unanimous (49.0%), 5 ideological split (9.8%), of 51 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 50 | 39 (78.0%) | 2 | 27 of 46 (58.7%) |
| Barrett | 41 | 36 (87.8%) | 0 | 27 of 39 (69.2%) |
| Breyer | 51 | 42 (82.4%) | 2 | 36 of 47 (76.6%) |
| Gorsuch | 51 | 43 (84.3%) | 2 | 30 of 46 (65.2%) |
| Kagan | 51 | 41 (80.4%) | 1 | 34 of 47 (72.3%) |
| Kavanaugh | 51 | 49 (96.1%) | 0 | 36 of 48 (75.0%) |
| Roberts | 51 | 47 (92.2%) | 0 | 34 of 48 (70.8%) |
| Sotomayor | 51 | 39 (76.5%) | 3 | 33 of 46 (71.7%) |
| Thomas | 51 | 40 (78.4%) | 1 | 29 of 47 (61.7%) |

### OT2019: 48 of 62 document(s) complete, 48 with a plain judgment

Lineup shapes: 18 unanimous (37.5%), 6 ideological split (12.5%), of 48 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 48 | 35 (72.9%) | 1 | 24 of 47 (51.1%) |
| Breyer | 48 | 38 (79.2%) | 1 | 35 of 47 (74.5%) |
| Ginsburg | 48 | 37 (77.1%) | 1 | 32 of 47 (68.1%) |
| Gorsuch | 48 | 44 (91.7%) | 1 | 27 of 47 (57.4%) |
| Kagan | 47 | 39 (83.0%) | 1 | 30 of 46 (65.2%) |
| Kavanaugh | 47 | 43 (91.5%) | 1 | 26 of 46 (56.5%) |
| Roberts | 48 | 47 (97.9%) | 0 | 30 of 48 (62.5%) |
| Sotomayor | 48 | 33 (68.8%) | 2 | 26 of 46 (56.5%) |
| Thomas | 48 | 34 (70.8%) | 1 | 23 of 47 (48.9%) |

### OT2018: 63 of 73 document(s) complete, 56 with a plain judgment

Lineup shapes: 23 unanimous (36.5%), 7 ideological split (11.1%), of 63 complete decision(s).

| Justice | Sat | With judgment | In part | Disturb |
| --- | ---: | ---: | ---: | ---: |
| Alito | 63 | 50 (79.4%) | 1 | 34 of 56 (60.7%) |
| Breyer | 63 | 47 (74.6%) | 2 | 31 of 55 (56.4%) |
| Ginsburg | 63 | 47 (74.6%) | 2 | 30 of 55 (54.5%) |
| Gorsuch | 63 | 45 (71.4%) | 2 | 37 of 55 (67.3%) |
| Kagan | 63 | 50 (79.4%) | 1 | 31 of 56 (55.4%) |
| Kavanaugh | 55 | 48 (87.3%) | 1 | 32 of 48 (66.7%) |
| Roberts | 63 | 52 (82.5%) | 1 | 38 of 55 (69.1%) |
| Sotomayor | 63 | 47 (74.6%) | 2 | 31 of 55 (56.4%) |
| Thomas | 63 | 46 (73.0%) | 1 | 33 of 56 (58.9%) |
