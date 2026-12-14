# Docket pack

Facts about the dockets themselves: what the Supreme Court is asked to take, from which court below, on which fee stream, after how many relists, and how it disposes of what it is asked. It carries **no claim about this project's predictions** — no accuracy, no model ranking, no measure of which petitions are worth predicting — so it is readable and citable without any interest in whether those models are any good.

**Corpus.** 2154736 case(s): 89837 resolved, 2064899 open, pulled through 2026-12-14. Most rows are an unlabeled bulk import, so the two overview sections below describe the **labeled subset only** — read `resolved` against `cases` before quoting one.

**Live/historical slice.** 60298 case(s), 58870 resolved — matters read from the Court's own docket pages, the population the cert statistics below draw from. It also carries the interim application rows, which no cert statistic aggregates, so a cert denominator can sit below this count; 46886 docketed filing(s) across the walked Terms.

**How to read the tables.** Each section states its own scope: the court and the population. **Every count in the breakdown tables is a count of stored rows, each row counted once**: no row stands in for another, so a count describes the rows on hand and nothing beyond them. Every rate carries its denominator, written `n=`. In the breakdown tables that denominator is the `resolved` column beside the rate; the per-Term census states its own the same way.

**A rate is only as strong as its `n=`.** A small cell is weak evidence, so read its rate against the whole-population figures above it rather than on its own.

**Where a value is missing** the row still appears rather than being dropped, so a coverage gap is never hidden inside a rate. A `(none)` bucket means *no value on that dimension*, and what that stands for differs by cut, so read it against the section rather than as one thing. On the circuit cut it is mostly **not** an unknown court below: it is the petitions whose court below is not a federal circuit — state supreme courts above all — and the section that follows names them. On the era cut it is the absence of any date signal. On the fee-class cut it is a parsing gap: fee class is read by a stricter serial parser than the one behind the Term cuts, so docket numbers it cannot read — consolidated and prefixed spellings, and dash-variant numbers the Term cut folds and this one does not — land here. A display annotation is not among them: both parses strip it. That bucket is therefore **not a random slice**, so read the paid/IFP table as a split of the petitions whose numbers parse cleanly rather than a partition of the whole docket. Where an `(unknown)` bucket appears — the relist and CVSG cuts, whose signal comes from parsed proceedings — it means *not yet parsed* rather than *did not happen*.

## Cases by court
_Scope: all courts; includes the frozen bulk import; counts are stored rows, each counted once._

| court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| scotus | 592608 | 59166 | 533442 | denied 77.4%, granted 19.4%, dismissed 1.7%, gvr 1.1%, other 0.4%, withdrawn 0.1% (n=59166) |
| ca9 | 247639 | 1463 | 246176 | other 94.5%, dismissed 2.6%, denied 2.0%, granted 0.8%, withdrawn 0.1% (n=1463) |
| ca5 | 203464 | 1502 | 201962 | other 91.0%, dismissed 4.0%, denied 3.5%, granted 1.5% (n=1502) |
| ca4 | 187218 | 15593 | 171625 | other 63.2%, dismissed 36.2%, denied 0.4%, granted 0.2%, granted-in-part 0.0% (n=15593) |
| ca6 | 142307 | 1320 | 140987 | other 93.9%, dismissed 3.4%, denied 1.4%, granted 1.3% (n=1320) |
| ca2 | 120926 | 2510 | 118416 | other 92.1%, dismissed 4.3%, denied 2.5%, granted 1.0%, granted-in-part 0.0%, withdrawn 0.0% (n=2510) |
| ca3 | 112972 | 1279 | 111693 | other 93.2%, dismissed 4.5%, denied 1.2%, granted 1.1% (n=1279) |
| ca8 | 103363 | 2378 | 100985 | other 89.9%, dismissed 4.4%, denied 2.9%, granted 2.7%, withdrawn 0.0% (n=2378) |
| ca11 | 95619 | 45 | 95574 | other 95.6%, denied 2.2%, granted 2.2% (n=45) |
| ca7 | 92080 | 895 | 91185 | other 91.4%, dismissed 5.0%, denied 2.1%, granted 1.5% (n=895) |
| ca10 | 81534 | 34 | 81500 | other 88.2%, denied 11.8% (n=34) |
| cafc | 72586 | 11 | 72575 | other 100.0% (n=11) |
| cadc | 57037 | 3042 | 53995 | other 94.3%, dismissed 2.2%, denied 2.0%, granted 1.5% (n=3042) |
| ca1 | 45337 | 599 | 44738 | other 86.3%, dismissed 8.0%, denied 5.0%, granted 0.7% (n=599) |
| cand | 14 | 0 | 14 | — |
| arwd | 12 | 0 | 12 | — |
| nysd | 7 | 0 | 7 | — |
| flnd | 5 | 0 | 5 | — |
| ded | 2 | 0 | 2 | — |
| txed | 2 | 0 | 2 | — |
| flmd | 1 | 0 | 1 | — |
| jpml | 1 | 0 | 1 | — |
| paed | 1 | 0 | 1 | — |
| tnmd | 1 | 0 | 1 | — |

## SCOTUS cases by era
_Scope: scotus; includes the frozen bulk import; counts are stored rows, each counted once._

| era | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| (none) | 126114 | 267 | 125847 | other 76.4%, dismissed 17.6%, denied 4.5%, granted 1.5% (n=267) |
| 2000s | 124840 | 13 | 124827 | other 100.0% (n=13) |
| 1990s | 109307 | 12 | 109295 | other 91.7%, denied 8.3% (n=12) |
| 2010s | 97492 | 24091 | 73401 | denied 75.6%, granted 21.8%, dismissed 1.5%, gvr 1.0%, withdrawn 0.0% (n=24091) |
| 1980s | 62149 | 1 | 62148 | other 100.0% (n=1) |
| 1970s | 36385 | 3 | 36382 | other 100.0% (n=3) |
| 2020s | 36162 | 34779 | 1383 | denied 79.2%, granted 17.9%, dismissed 1.7%, gvr 1.1%, withdrawn 0.1% (n=34779) |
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
| denied | 43301 | 43301 | 0 | denied 100.0% (n=43301) |
| (open) | 1378 | 0 | 1378 | — |
| dismissed | 928 | 928 | 0 | dismissed 100.0% (n=928) |
| granted | 647 | 647 | 0 | granted 100.0% (n=647) |
| gvr | 645 | 645 | 0 | gvr 100.0% (n=645) |

## Modern cert petitions by originating circuit
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| originating_court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| (none) | 12815 | 12293 | 522 | denied 96.5%, dismissed 2.1%, gvr 0.7%, granted 0.6% (n=12293) |
| ca9 | 5840 | 5704 | 136 | denied 94.9%, granted 2.1%, dismissed 1.9%, gvr 1.2% (n=5704) |
| ca5 | 5568 | 5431 | 137 | denied 94.5%, gvr 2.3%, granted 1.6%, dismissed 1.6% (n=5431) |
| ca11 | 3873 | 3793 | 80 | denied 94.7%, gvr 2.3%, dismissed 1.8%, granted 1.2% (n=3793) |
| ca4 | 3379 | 3301 | 78 | denied 94.9%, dismissed 2.3%, gvr 1.5%, granted 1.3% (n=3301) |
| ca6 | 3118 | 3050 | 68 | denied 95.8%, dismissed 1.5%, gvr 1.4%, granted 1.3% (n=3050) |
| ca2 | 2289 | 2221 | 68 | denied 92.9%, granted 2.5%, dismissed 2.3%, gvr 2.2% (n=2221) |
| ca8 | 2248 | 2196 | 52 | denied 95.4%, dismissed 2.0%, gvr 1.6%, granted 1.0% (n=2196) |
| ca3 | 1968 | 1921 | 47 | denied 94.7%, dismissed 2.7%, granted 1.6%, gvr 1.0% (n=1921) |
| ca7 | 1685 | 1635 | 50 | denied 95.1%, dismissed 2.4%, gvr 1.4%, granted 1.1% (n=1635) |
| ca10 | 1534 | 1502 | 32 | denied 94.3%, dismissed 2.1%, granted 1.9%, gvr 1.7% (n=1502) |
| cafc | 929 | 899 | 30 | denied 92.3%, dismissed 3.1%, granted 3.0%, gvr 1.6% (n=899) |
| ca1 | 915 | 895 | 20 | denied 95.3%, granted 2.6%, dismissed 1.6%, gvr 0.6% (n=895) |
| cadc | 716 | 680 | 36 | denied 89.1%, granted 5.9%, dismissed 2.9%, gvr 2.1% (n=680) |
| va | 3 | 0 | 3 | — |
| fladistctapp4 | 2 | 0 | 2 | — |
| nebctapp | 2 | 0 | 2 | — |
| alacivapp | 1 | 0 | 1 | — |
| cal | 1 | 0 | 1 | — |
| coloctapp | 1 | 0 | 1 | — |
| del | 1 | 0 | 1 | — |
| fladistctapp1 | 1 | 0 | 1 | — |
| fladistctapp2 | 1 | 0 | 1 | — |
| fladistctapp5 | 1 | 0 | 1 | — |
| me | 1 | 0 | 1 | — |
| _… 7 more bucket(s) in the JSON_ | | | | |

## Cert petitions by relist count
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. Relists are read off the stored distribution count, which holds the `dist-v3` reading; a parse change moves which entries count as a relist, not the tier labels, so the parse travels with the numbers. The count is an upper bound on true relists under either reading — a reschedule before first consideration also adds a distribution entry._

| relist_bucket | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| 0 | 38840 | 37579 | 1261 | denied 96.9%, dismissed 2.3%, gvr 0.4%, granted 0.4% (n=37579) |
| 1 | 6406 | 6341 | 65 | denied 91.9%, gvr 3.9%, granted 3.5%, dismissed 0.6% (n=6341) |
| 3+ | 849 | 828 | 21 | denied 69.1%, granted 16.2%, gvr 13.8%, dismissed 1.0% (n=828) |
| 2 | 790 | 773 | 17 | denied 65.2%, granted 19.0%, gvr 14.7%, dismissed 1.0% (n=773) |
| (unknown) | 14 | 0 | 14 | — |

## Cert petitions by CVSG status
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| cvsg | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| none | 46699 | 45354 | 1345 | denied 95.2%, dismissed 2.0%, gvr 1.4%, granted 1.3% (n=45354) |
| cvsg | 186 | 167 | 19 | denied 62.3%, granted 29.3%, gvr 6.0%, dismissed 2.4% (n=167) |
| (unknown) | 14 | 0 | 14 | — |

## Cert petitions by capital-case marking
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. The capital flag is latched from supremecourt.gov's own `bCapitalCase` payload field, OR-ed with the `*** CAPITAL CASE ***` annotation the same channel appends to the docket number — either alone under-reports, and no other channel serves either reading. So `last_live_polled` is the column's coverage sentinel: a row no live poll stamped buckets as `(unknown)` rather than as unmarked, and none appear here because this section is already scoped to the live slice, which is that stamp. Inside the slice the stamp records an attempted poll rather than an ingested payload, so `unmarked` means no channel that wrote the row read either signal — silence, not a denial. Read it as an upper bound: contamination runs one way, into `unmarked`, so it can only shrink the gap between these buckets, never widen it. The split is a marginal one — it describes what the two populations are, not what the marking adds over the cuts beside it._

| capital_case | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| unmarked | 45280 | 43930 | 1350 | denied 95.1%, dismissed 2.1%, gvr 1.4%, granted 1.4% (n=43930) |
| capital | 1619 | 1591 | 28 | denied 96.5%, granted 1.5%, gvr 1.1%, dismissed 0.9% (n=1591) |

## Petitions by originating court (incl. state courts)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| originating_court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| ca9 | 5840 | 5704 | 136 | denied 94.9%, granted 2.1%, dismissed 1.9%, gvr 1.2% (n=5704) |
| ca5 | 5568 | 5431 | 137 | denied 94.5%, gvr 2.3%, granted 1.6%, dismissed 1.6% (n=5431) |
| ca11 | 3873 | 3793 | 80 | denied 94.7%, gvr 2.3%, dismissed 1.8%, granted 1.2% (n=3793) |
| ca4 | 3379 | 3301 | 78 | denied 94.9%, dismissed 2.3%, gvr 1.5%, granted 1.3% (n=3301) |
| ca6 | 3118 | 3050 | 68 | denied 95.8%, dismissed 1.5%, gvr 1.4%, granted 1.3% (n=3050) |
| ca2 | 2289 | 2221 | 68 | denied 92.9%, granted 2.5%, dismissed 2.3%, gvr 2.2% (n=2221) |
| ca8 | 2248 | 2196 | 52 | denied 95.4%, dismissed 2.0%, gvr 1.6%, granted 1.0% (n=2196) |
| ca3 | 1968 | 1921 | 47 | denied 94.7%, dismissed 2.7%, granted 1.6%, gvr 1.0% (n=1921) |
| ca7 | 1685 | 1635 | 50 | denied 95.1%, dismissed 2.4%, gvr 1.4%, granted 1.1% (n=1635) |
| (none) | 1644 | 1412 | 232 | denied 99.2%, dismissed 0.8% (n=1412) |
| ca10 | 1534 | 1502 | 32 | denied 94.3%, dismissed 2.1%, granted 1.9%, gvr 1.7% (n=1502) |
| cafc | 929 | 899 | 30 | denied 92.3%, dismissed 3.1%, granted 3.0%, gvr 1.6% (n=899) |
| ca1 | 915 | 895 | 20 | denied 95.3%, granted 2.6%, dismissed 1.6%, gvr 0.6% (n=895) |
| cadc | 716 | 680 | 36 | denied 89.1%, granted 5.9%, dismissed 2.9%, gvr 2.1% (n=680) |
| Supreme Court of Florida | 624 | 614 | 10 | denied 97.6%, dismissed 2.3%, gvr 0.2% (n=614) |
| Court of Criminal Appeals of Texas | 392 | 387 | 5 | denied 96.9%, dismissed 1.3%, gvr 1.3%, granted 0.5% (n=387) |
| Court of Appeal of California, Second Appellate District | 322 | 313 | 9 | denied 93.6%, dismissed 3.8%, gvr 2.2%, granted 0.3% (n=313) |
| Supreme Court of Virginia | 306 | 300 | 6 | denied 98.3%, dismissed 1.0%, gvr 0.7% (n=300) |
| Supreme Court of California | 300 | 295 | 5 | denied 96.3%, dismissed 3.7% (n=295) |
| Court of Criminal Appeals of Oklahoma | 246 | 244 | 2 | denied 88.9%, gvr 7.4%, dismissed 2.5%, granted 1.2% (n=244) |
| District Court of Appeal of Florida, Fourth District | 230 | 195 | 35 | denied 95.9%, dismissed 3.6%, granted 0.5% (n=195) |
| Appellate Court of Illinois, First District | 223 | 220 | 3 | denied 99.1%, dismissed 0.9% (n=220) |
| Court of Appeals of Michigan | 222 | 215 | 7 | denied 98.6%, dismissed 1.4% (n=215) |
| District of Columbia Court of Appeals | 184 | 183 | 1 | denied 96.7%, dismissed 2.2%, granted 0.5%, gvr 0.5% (n=183) |
| District Court of Appeal of Florida, First District | 155 | 149 | 6 | denied 96.6%, dismissed 3.4% (n=149) |
| _… 349 more bucket(s) in the JSON_ | | | | |

## Cert petitions by fee class (paid vs IFP)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| fee_class | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| ifp | 32521 | 31589 | 932 | denied 96.5%, dismissed 2.4%, gvr 1.0%, granted 0.1% (n=31589) |
| paid | 14366 | 13932 | 434 | denied 92.1%, granted 4.3%, gvr 2.3%, dismissed 1.3% (n=13932) |
| (none) | 12 | 0 | 12 | — |

## Cert petitions by question-presented topic (`qp-topic-v0`)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. QP-bearing rows only — 14441 of 46899 in-scope ingested rows labeled; grant-enriched; primaries only; not docket-representative. Those two counts are raw rows, and so are the bucket counts, each row counted once; no weighting recovers the docket — QP presence is itself outcome- and stream-correlated, so this stays a share of QP-bearing rows. Coverage is uneven across Terms and zero on the earliest of them, so the mix is not the whole slice's; the base-rate column is over a grant-enriched population and is not comparable to the sections above. The 32458 unlabeled row(s) span two gaps at once — rows carrying no stored questions-presented text, which no labeling batch can reach, and QP-bearing rows whose batch has not come up — and batch 17's extract sized the second: it counted 16046 QP-bearing row(s) in the frame it cut from, of which the artifact held 14445 labeled (90.0%). Both counts are batch 17's, taken at its own corpus vintage rather than this pack's: the frame grows with every pull while the labeled count moves only when a batch lands, so read that share as a ceiling on the share of the frame as it now stands, not as a reading of this blob. Labeling accrues in batches, so the labeled rows are two populations on different terms: 353 hand reference-set members, carried in every batch and so included with certainty, and 14088 drawn over this blob by a Term x fee-class-stratified, seeded-hash order from the QP-bearing frame batch 17's extract counted. Both count once here, so the reference block — grant-enriched by design and carrying no sampling weights — is over-represented by at least about 1.1x — row for row, how much likelier a reference row was to be included than a drawn one when batch 17 landed: 353 carried in with certainty against 14092 drawn from the 15693 QP-bearing row(s) outside the block that batch's extract counted. Measured against that frame rather than bounded over rows no batch could reach — and a floor rather than a ceiling at this pack's vintage, since the frame grows with every pull while the drawn count waits for the next batch. It closes to 1.0x as the frame is labeled, which a bound over unreachable rows never does, and this mix is not the frame's until every QP-bearing row is labeled. A naive share partly counts coordinated filing campaigns rather than subjects; no de-duplicated companion is published._

| qp_topic | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| criminal-law | 5087 | 5069 | 18 | denied 96.4%, gvr 2.2%, granted 0.9%, dismissed 0.5% (n=5069) |
| civil-procedure | 2275 | 2250 | 25 | denied 94.6%, dismissed 2.4%, granted 2.2%, gvr 0.8% (n=2250) |
| habeas-and-postconviction | 1494 | 1492 | 2 | denied 96.4%, dismissed 1.8%, granted 1.1%, gvr 0.7% (n=1492) |
| constitutional-rights | 1477 | 1461 | 16 | denied 94.4%, dismissed 2.5%, granted 2.0%, gvr 1.1% (n=1461) |
| employment-and-antidiscrimination | 642 | 631 | 11 | denied 93.2%, granted 3.3%, dismissed 2.9%, gvr 0.6% (n=631) |
| firearms | 605 | 600 | 5 | denied 92.7%, gvr 5.5%, granted 1.7%, dismissed 0.2% (n=600) |
| business-and-financial-regulation | 599 | 582 | 17 | denied 86.1%, granted 6.2%, dismissed 4.3%, gvr 3.4% (n=582) |
| first-amendment | 518 | 499 | 19 | denied 92.4%, granted 5.2%, gvr 1.6%, dismissed 0.8% (n=499) |
| unclassifiable | 489 | 486 | 3 | denied 92.8%, dismissed 7.0%, granted 0.2% (n=486) |
| administrative-law-and-benefit-programs | 417 | 408 | 9 | denied 81.4%, granted 12.7%, gvr 4.9%, dismissed 1.0% (n=408) |
| sovereignty-and-foreign-relations | 254 | 249 | 5 | denied 82.7%, granted 10.4%, gvr 6.0%, dismissed 0.8% (n=249) |
| intellectual-property | 218 | 216 | 2 | denied 94.4%, granted 4.6%, gvr 0.9% (n=216) |
| tax | 110 | 110 | 0 | denied 95.5%, granted 4.5% (n=110) |
| election-law | 99 | 90 | 9 | denied 81.1%, granted 7.8%, dismissed 5.6%, gvr 5.6% (n=90) |
| environment-energy-and-property | 99 | 92 | 7 | denied 83.7%, granted 10.9%, gvr 5.4% (n=92) |
| immigration | 58 | 55 | 3 | denied 60.0%, granted 32.7%, gvr 5.5%, dismissed 1.8% (n=55) |

_Accrued over 17 labeling batches, whose labelers may differ. The most recent was labeled by claude-code/claude-opus-5-5, whose primaries matched the `qp-topic-v0` reference rater on 307 of 351 reference case(s) (87.5%), against the 23.1% a constant labeler scores on the same entries — **agreement, not accuracy**: the reference raters were agent sessions too, so rater error and labeler error cannot be separated, and the reference frame is grant-enriched, so the figure certifies the grant stream only. That rate certifies the batch that produced it, not every row in the table above; the per-batch figures are in the labels artifact. 2 reference entr(ies) went uncovered. 14441 of 14445 labeled case(s) joined a row in this section's population; a gap is expected across batches, which span corpus vintages, and a large one reads as labels produced against another vintage rather than as thin coverage._

_Per-label agreement is **unmeasured in v0** for `election-law`, `environment-energy-and-property`, `immigration`, `intellectual-property`, `tax` — fewer reference examples than the support floor, where one entry moves the ratio by tens of points. The figure above certifies none of those rows._

_Rows on hand behind each bucket, reference-sourced in brackets: `criminal-law` 5087 [81], `civil-procedure` 2275 [55], `habeas-and-postconviction` 1494 [14], `constitutional-rights` 1477 [36], `employment-and-antidiscrimination` 642 [18], `firearms` 605 [35], `business-and-financial-regulation` 599 [21], `first-amendment` 518 [13], `unclassifiable` 489 [14], `administrative-law-and-benefit-programs` 417 [29], `sovereignty-and-foreign-relations` 254 [13], `intellectual-property` 218 [5], `tax` 110 [3], `election-law` 99 [5], `environment-energy-and-property` 99 [6], `immigration` 58 [5]. A bucket's `n=` above counts only its resolved rows; the reference share is not uniform across buckets, and the block holds every QP-bearing grant it could reach, so it inflates the grant-heavy topics most._

## Emergency applications by topic (`qp-topic-v1`)
_Scope: scotus, live/historical slice; counts are stored rows, each counted once. Labeled applications only — 2260 of 2266 in-frame live-slice applications labeled, 2208 of the labeled read from the docket alone; primaries only; not docket-representative. Those counts are raw rows (the second includes the few duplicate rows the labeling frame folds into one per docket number); the bucket counts are rows too, each counted once. The frame is the live slice's non-extension application dockets, substantive asks and asks whose kind was never read alike, read from different inputs than the petition cut, so the two are never pooled. A docket-only row whose caption and entries name no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets are as much as what the applications are about. Batch 9's extract counted 2260 application(s) in the frame it cut from, of which the artifact held 2260 labeled (100.0%); read that share as a ceiling on the share of the frame as it now stands, since the frame grows with every pull. The reference block rides in every batch, so its 241 row(s) are over-represented against the 2019 drawn from the 2019 outside it by no factor — the frame was fully labeled when that batch landed, and this mix is not the frame's until every application is labeled. Of the labeled rows here, 241 are reference-block members and 2019 were drawn._

| qp_topic | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| unclassifiable | 981 | 975 | 6 | denied 83.8%, granted 14.8%, withdrawn 1.3%, dismissed 0.1% (n=975) |
| habeas-and-postconviction | 563 | 554 | 9 | denied 90.3%, granted 8.3%, withdrawn 1.3%, dismissed 0.2% (n=554) |
| criminal-law | 192 | 190 | 2 | denied 92.6%, granted 5.8%, withdrawn 1.6% (n=190) |
| civil-procedure | 135 | 133 | 2 | denied 89.5%, granted 9.8%, withdrawn 0.8% (n=133) |
| immigration | 92 | 89 | 3 | denied 75.3%, granted 20.2%, withdrawn 4.5% (n=89) |
| election-law | 91 | 89 | 2 | denied 71.9%, granted 27.0%, withdrawn 1.1% (n=89) |
| administrative-law-and-benefit-programs | 41 | 40 | 1 | granted 77.5%, denied 22.5% (n=40) |
| environment-energy-and-property | 35 | 35 | 0 | denied 71.4%, granted 28.6% (n=35) |
| first-amendment | 34 | 34 | 0 | denied 67.6%, granted 29.4%, withdrawn 2.9% (n=34) |
| employment-and-antidiscrimination | 33 | 32 | 1 | denied 90.6%, granted 9.4% (n=32) |
| business-and-financial-regulation | 24 | 23 | 1 | denied 73.9%, granted 26.1% (n=23) |
| constitutional-rights | 13 | 12 | 1 | denied 66.7%, withdrawn 25.0%, granted 8.3% (n=12) |
| sovereignty-and-foreign-relations | 13 | 13 | 0 | denied 76.9%, granted 23.1% (n=13) |
| firearms | 6 | 6 | 0 | denied 83.3%, granted 16.7% (n=6) |
| intellectual-property | 4 | 4 | 0 | denied 100.0% (n=4) |
| tax | 3 | 3 | 0 | denied 100.0% (n=3) |

_Accrued over 9 labeling batches, whose labelers may differ. The most recent was labeled by claude-code/claude-opus-5-5, whose primaries matched the application reference block's adjudicated labels on 232 of 241 reference case(s) (96.3%), against the 38.2% a constant labeler scores on the same entries — **agreement, not accuracy**, and **not yet quotable**: the block's labels are the majority of three blind raters that are instances of the labeler's own model, so their errors and the labeler's are correlated, and the held-out check behind them held no row with stored application text; an independent rater is owed before an application agreement figure is quoted. It is the publication gate's reading, printed so the gate can be audited. That rate certifies the batch that produced it, not every row in the table above; the per-batch figures are in the labels artifact. 0 reference entr(ies) went uncovered. 2260 of 2260 labeled application(s) joined a row in this section's population._

_Per-label agreement is **unmeasured** for `administrative-law-and-benefit-programs`, `business-and-financial-regulation`, `constitutional-rights`, `employment-and-antidiscrimination`, `environment-energy-and-property`, `firearms`, `first-amendment`, `intellectual-property`, `tax` — fewer reference examples than the support floor. The figure above certifies none of those rows._

_Rows on hand behind each bucket, reference-sourced in brackets: `unclassifiable` 981 [92], `habeas-and-postconviction` 563 [43], `criminal-law` 192 [24], `civil-procedure` 135 [24], `immigration` 92 [10], `election-law` 91 [13], `administrative-law-and-benefit-programs` 41 [9], `environment-energy-and-property` 35 [4], `first-amendment` 34 [4], `employment-and-antidiscrimination` 33 [6], `business-and-financial-regulation` 24 [2], `constitutional-rights` 13 [7], `sovereignty-and-foreign-relations` 13 [0], `firearms` 6 [1], `intellectual-property` 4 [1], `tax` 3 [1]._

## Cert petitions with no stored questions by topic, read from the docket (`qp-topic-v2`)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. Docket-read petitions only — 1197 of 46899 in-scope ingested rows labeled from caption, court below and docket entries; primaries only; not docket-representative. Those counts are raw rows, and so are the bucket counts, each row counted once. The labeling frame is not the scope: it is the petitions this project keeps a case directory for that held no stored questions-presented text when their docket was read, a selection and not a sample of the docket, so most in-scope rows outside the labeled count were never in the frame and no weighting recovers the docket. The labels are read from different inputs than the question-presented cut, so the two are never pooled. 3 petition(s) labeled from the docket are also labeled in the question-presented labels file; the label read from the questions is the one published, and they are left out here. A row whose caption and entries name no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets are as much as what the petitions are about; how much a docket holds before the Court acts also tracks how the petition fared, so the disposition split across buckets is partly a split on docket thickness and the base-rate column is not comparable to the sections above. Batch 1's extract counted 7146 petition(s) in the frame it cut from, and the artifact held 1200 labeled row(s) once it landed (at most 16.8% of that frame). Both counts are that batch's, at its own corpus vintage rather than this pack's, and the second is not a part of the first: the frame moves both ways between batches, a newly listed petition entering it and one whose questions are stored leaving it while its labeled row stays. Of the labeled rows here, 240 are reference-block members, decided petitions carried in every batch, and 957 were filled newest Term first, so this mix is weighted toward the newest Terms and the reference block and is not the frame's until every petition in it is labeled: a Term the fill has not reached holds only its reference-block rows, or none. A naive share partly counts coordinated filing campaigns rather than subjects; no de-duplicated companion is published._

| qp_topic | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| unclassifiable | 511 | 503 | 8 | denied 88.7%, dismissed 8.7%, gvr 1.6%, granted 1.0% (n=503) |
| immigration | 186 | 180 | 6 | denied 79.4%, gvr 14.4%, granted 5.0%, dismissed 1.1% (n=180) |
| criminal-law | 176 | 173 | 3 | denied 91.9%, dismissed 5.8%, gvr 2.3% (n=173) |
| civil-procedure | 129 | 129 | 0 | denied 90.7%, dismissed 8.5%, granted 0.8% (n=129) |
| habeas-and-postconviction | 107 | 105 | 2 | denied 78.1%, dismissed 21.9% (n=105) |
| administrative-law-and-benefit-programs | 36 | 36 | 0 | denied 86.1%, granted 11.1%, dismissed 2.8% (n=36) |
| employment-and-antidiscrimination | 10 | 7 | 3 | denied 85.7%, dismissed 14.3% (n=7) |
| election-law | 9 | 9 | 0 | denied 33.3%, dismissed 22.2%, granted 22.2%, gvr 22.2% (n=9) |
| environment-energy-and-property | 7 | 6 | 1 | denied 83.3%, dismissed 16.7% (n=6) |
| tax | 7 | 6 | 1 | denied 83.3%, dismissed 16.7% (n=6) |
| sovereignty-and-foreign-relations | 5 | 5 | 0 | denied 60.0%, dismissed 20.0%, granted 20.0% (n=5) |
| constitutional-rights | 4 | 4 | 0 | denied 50.0%, granted 50.0% (n=4) |
| business-and-financial-regulation | 3 | 3 | 0 | denied 100.0% (n=3) |
| intellectual-property | 3 | 3 | 0 | denied 100.0% (n=3) |
| firearms | 2 | 2 | 0 | denied 100.0% (n=2) |
| first-amendment | 2 | 2 | 0 | denied 100.0% (n=2) |

_Accrued over one labeling batch. The most recent was labeled by claude-code/claude-opus-5-5, whose primaries matched the docket-only petition reference block's adjudicated labels on 233 of 240 reference case(s) (97.1%), against the 33.8% a constant labeler scores on the same entries — **agreement, not accuracy**, and **not yet quotable**: the block's labels are the majority of three blind raters that are instances of the labeler's own model, so their errors and the labeler's are correlated, and the figure says nothing about whether a label read from a docket is the label the petition's questions would have drawn, which is not measured. It is the publication gate's reading, printed so the gate can be audited. That rate certifies the batch that produced it, not every row in the table above; the per-batch figures are in the labels artifact. 0 reference entr(ies) went uncovered. Of 1200 labeled petition(s), 3 are also labeled in the question-presented labels file and left out here, and 1197 joined a row in this section's population._

_Per-label agreement is **unmeasured** for `constitutional-rights`, `election-law`, `sovereignty-and-foreign-relations`, `tax`, `employment-and-antidiscrimination`, `environment-energy-and-property`, `business-and-financial-regulation`, `intellectual-property`, `firearms`, `first-amendment` — fewer reference examples than the support floor, or none at all. The figure above certifies none of those rows._

_Rows on hand behind each bucket, reference-sourced in brackets: `unclassifiable` 511 [81], `immigration` 186 [53], `criminal-law` 176 [32], `civil-procedure` 129 [30], `habeas-and-postconviction` 107 [27], `administrative-law-and-benefit-programs` 36 [10], `employment-and-antidiscrimination` 10 [0], `election-law` 9 [4], `environment-energy-and-property` 7 [0], `tax` 7 [1], `sovereignty-and-foreign-relations` 5 [1], `constitutional-rights` 4 [1], `business-and-financial-regulation` 3 [0], `intellectual-property` 3 [0], `firearms` 2 [0], `first-amendment` 2 [0]._

## Topic mix by stage
_The share of each stage's **labeled** cases under each primary topic, read off the topic cuts above: cert is every cert-form petition labeled from its questions presented, merits those of them granted plenary review, interim every labeled emergency application. cert-docket-only is the cert-form petitions with no such label, labeled from their dockets: a column of its own, never added to cert or merits, because those labels were read from other inputs and their frame was chosen otherwise. A difference between it and cert is not a difference in subject between petitions with and without stored questions: the frames were chosen on different terms, and a caption and docket entries name some subjects far more readily than others. Each column is a share of its own stage, never of the docket, and carries the scope string under the table. The columns are **not stages of one funnel**: cert is a share of a grant-enriched set, merits a share of the labeled grants, and interim another frame read from other inputs, so a difference between columns is not a grant propensity — the question-presented topic section's base-rate column is where that is read._

| topic | cert (n=14441) | merits (n=362) | cert-docket-only (n=1197) | interim (n=2260) | cert-docket-only, subject-bearing only | interim, subject-bearing only |
| --- | --: | --: | --: | --: | --: | --: |
| criminal-law | 35.2% (5087) | 12.4% (45) | 14.7% (176) | 8.5% (192) | 25.7% | 15.0% |
| civil-procedure | 15.8% (2275) | 13.5% (49) | 10.8% (129) | 6.0% (135) | 18.8% | 10.6% |
| habeas-and-postconviction | 10.3% (1494) | 4.7% (17) | 8.9% (107) | 24.9% (563) | 15.6% | 44.0% |
| constitutional-rights | 10.2% (1477) | 8.0% (29) | 0.3% (4) | 0.6% (13) | 0.6% | 1.0% |
| employment-and-antidiscrimination | 4.4% (642) | 5.8% (21) | 0.8% (10) | 1.5% (33) | 1.5% | 2.6% |
| firearms | 4.2% (605) | 2.8% (10) | 0.2% (2) | 0.3% (6) | 0.3% | 0.5% |
| business-and-financial-regulation | 4.1% (599) | 9.9% (36) | 0.3% (3) | 1.1% (24) | 0.4% | 1.9% |
| first-amendment | 3.6% (518) | 7.2% (26) | 0.2% (2) | 1.5% (34) | 0.3% | 2.7% |
| unclassifiable | 3.4% (489) | 0.3% (1) | 42.7% (511) | 43.4% (981) | — | — |
| administrative-law-and-benefit-programs | 2.9% (417) | 14.4% (52) | 3.0% (36) | 1.8% (41) | 5.2% | 3.2% |
| sovereignty-and-foreign-relations | 1.8% (254) | 7.2% (26) | 0.4% (5) | 0.6% (13) | 0.7% | 1.0% |
| intellectual-property | 1.5% (218) | 2.8% (10) | 0.3% (3) | 0.2% (4) | 0.4% | 0.3% |
| tax | 0.8% (110) | 1.4% (5) | 0.6% (7) | 0.1% (3) | 1.0% | 0.2% |
| election-law | 0.7% (99) | 1.9% (7) | 0.8% (9) | 4.0% (91) | 1.3% | 7.1% |
| environment-energy-and-property | 0.7% (99) | 2.8% (10) | 0.6% (7) | 1.5% (35) | 1.0% | 2.7% |
| immigration | 0.4% (58) | 5.0% (18) | 15.5% (186) | 4.1% (92) | 27.1% | 7.2% |

_Rows on hand in parentheses; each header's count is the stage's count as its section publishes it, a count of rows with each row counted once._

_The subject-bearing column divides the interim counts by the applications outside `unclassifiable`. It sits beside the full share, never in place of it: whether a row names a subject at all depends on whether the labeler read a stored application or only the docket, so this column is no closer to what the applications are about than the full one._

_The cert-docket-only subject-bearing column divides that stage's counts by its petitions outside `unclassifiable`. It sits beside the full share, never in place of it: every one of its rows was read from a docket alone, which dockets name a subject is not random, and neither is which subjects a caption and docket entries can name, so this column is no closer to what those petitions are about than the full one._

_cert: QP-bearing rows only — 14441 of 46899 in-scope ingested rows labeled; grant-enriched; primaries only; not docket-representative. Those two counts are raw rows, and so are the bucket counts, each row counted once; no weighting recovers the docket — QP presence is itself outcome- and stream-correlated, so this stays a share of QP-bearing rows. Coverage is uneven across Terms and zero on the earliest of them, so the mix is not the whole slice's; the base-rate column is over a grant-enriched population and is not comparable to the sections above. The 32458 unlabeled row(s) span two gaps at once — rows carrying no stored questions-presented text, which no labeling batch can reach, and QP-bearing rows whose batch has not come up — and batch 17's extract sized the second: it counted 16046 QP-bearing row(s) in the frame it cut from, of which the artifact held 14445 labeled (90.0%). Both counts are batch 17's, taken at its own corpus vintage rather than this pack's: the frame grows with every pull while the labeled count moves only when a batch lands, so read that share as a ceiling on the share of the frame as it now stands, not as a reading of this blob. Labeling accrues in batches, so the labeled rows are two populations on different terms: 353 hand reference-set members, carried in every batch and so included with certainty, and 14088 drawn over this blob by a Term x fee-class-stratified, seeded-hash order from the QP-bearing frame batch 17's extract counted. Both count once here, so the reference block — grant-enriched by design and carrying no sampling weights — is over-represented by at least about 1.1x — row for row, how much likelier a reference row was to be included than a drawn one when batch 17 landed: 353 carried in with certainty against 14092 drawn from the 15693 QP-bearing row(s) outside the block that batch's extract counted. Measured against that frame rather than bounded over rows no batch could reach — and a floor rather than a ceiling at this pack's vintage, since the frame grows with every pull while the drawn count waits for the next batch. It closes to 1.0x as the frame is labeled, which a bound over unreachable rows never does, and this mix is not the frame's until every QP-bearing row is labeled. A naive share partly counts coordinated filing campaigns rather than subjects; no de-duplicated companion is published._

_merits: Granted QP-bearing petitions only — 362 labeled grant(s) of the 647 plenary grant(s) in the cert scope; primaries only; not docket-representative. Plenary review here is the `granted` disposition, which takes in probable jurisdiction noted on a direct appeal and leaves out GVRs recorded as such (a few older merits GVRs still carry `granted`). The petition frame is still being labeled, so the missing grants are both those with no stored questions-presented text and those whose batch has not come up; reference-set grants are in every batch, so they are over-represented until it clears. Questions-presented coverage is zero before Term 2023 and uneven after, so this mix is weighted toward the Terms with stored texts and is not the merits docket's._

_cert-docket-only: Docket-read petitions only — 1197 of 46899 in-scope ingested rows labeled from caption, court below and docket entries; primaries only; not docket-representative. Those counts are raw rows, and so are the bucket counts, each row counted once. The labeling frame is not the scope: it is the petitions this project keeps a case directory for that held no stored questions-presented text when their docket was read, a selection and not a sample of the docket, so most in-scope rows outside the labeled count were never in the frame and no weighting recovers the docket. The labels are read from different inputs than the question-presented cut, so the two are never pooled. 3 petition(s) labeled from the docket are also labeled in the question-presented labels file; the label read from the questions is the one published, and they are left out here. A row whose caption and entries name no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets are as much as what the petitions are about; how much a docket holds before the Court acts also tracks how the petition fared, so the disposition split across buckets is partly a split on docket thickness and the base-rate column is not comparable to the sections above. Batch 1's extract counted 7146 petition(s) in the frame it cut from, and the artifact held 1200 labeled row(s) once it landed (at most 16.8% of that frame). Both counts are that batch's, at its own corpus vintage rather than this pack's, and the second is not a part of the first: the frame moves both ways between batches, a newly listed petition entering it and one whose questions are stored leaving it while its labeled row stays. Of the labeled rows here, 240 are reference-block members, decided petitions carried in every batch, and 957 were filled newest Term first, so this mix is weighted toward the newest Terms and the reference block and is not the frame's until every petition in it is labeled: a Term the fill has not reached holds only its reference-block rows, or none. A naive share partly counts coordinated filing campaigns rather than subjects; no de-duplicated companion is published._

_interim: Labeled applications only — 2260 of 2266 in-frame live-slice applications labeled, 2208 of the labeled read from the docket alone; primaries only; not docket-representative. Those counts are raw rows (the second includes the few duplicate rows the labeling frame folds into one per docket number); the bucket counts are rows too, each counted once. The frame is the live slice's non-extension application dockets, substantive asks and asks whose kind was never read alike, read from different inputs than the petition cut, so the two are never pooled. A docket-only row whose caption and entries name no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets are as much as what the applications are about. Batch 9's extract counted 2260 application(s) in the frame it cut from, of which the artifact held 2260 labeled (100.0%); read that share as a ceiling on the share of the frame as it now stands, since the frame grows with every pull. The reference block rides in every batch, so its 241 row(s) are over-represented against the 2019 drawn from the 2019 outside it by no factor — the frame was fully labeled when that batch landed, and this mix is not the frame's until every application is labeled. Of the labeled rows here, 241 are reference-block members and 2019 were drawn._

## SCOTUS cert petitions by Term
_Live/historical slice. `filings` is the count of docketed serials across the paid and IFP streams, read from the discovery cursors — exact for docketed numbers, a slight upper bound on real petitions since withheld serials still count. **The two columns are not nested**: `ingested` counts rows on hand, and a row can sit outside the serial census — a petition whose docket number carries no serial the stream parser can read (a consolidated, prefixed, or dash-variant spelling), ingested under its Term but belonging to no stream's census — so `ingested` can exceed `filings`. `ingested` and `grants observed` are counts of rows on hand; the grant rate is over the resolved rows among them, each counted once, and its `n` is that resolved count. The `n` beside the pace to grant is a different count: the granted petitions carrying both dates. Dividing `grants observed` by `ingested` does **not** reproduce the rate, because `ingested` includes rows not yet resolved. The rate pools the paid and IFP streams, whose own grant rates differ several-fold, so a Term-over-Term move can be a shift in that mix rather than in the Court's appetite. A Term reads `complete` only once every probed stream was walked to its observed end; until then its figures describe the walked prefix, and for a Term still in progress that end moves as the Court dockets more petitions, so `complete` there means current, not final. Every Term the walk has touched is listed, most recent first._

| Term | filings | ingested (rows) | grant rate | grants observed (rows) | median days to grant | census |
| --- | --: | --: | --- | --: | --- | --- |
| 2026 | 2146 | 2146 | 1.5% (n=1230) | 19 | 87 (n=19) | complete |
| 2025 | 4134 | 4134 | 2.8% (n=4035) | 112 | 154 (n=112) | complete |
| 2024 | 3858 | 3859 | 3.2% (n=3809) | 120 | 137 (n=119) | complete |
| 2023 | 4223 | 4223 | 3.3% (n=4166) | 139 | 152 (n=139) | complete |
| 2022 | 4159 | 4159 | 2.6% (n=4117) | 109 | 143 (n=109) | complete |
| 2021 | 4899 | 4900 | 3.1% (n=4861) | 151 | 163 (n=151) | complete |
| 2020 | 5306 | 5306 | 3.1% (n=5276) | 162 | 144 (n=162) | complete |
| 2019 | 5408 | 5411 | 3.0% (n=5369) | 159 | 146 (n=159) | complete |
| 2018 | 6440 | 6445 | 2.4% (n=6389) | 151 | 152 (n=151) | complete |
| 2017 | 6313 | 6316 | 2.7% (n=6269) | 170 | 164 (n=170) | complete |

_Replay/backtest cells: this document sits in the same checkout as the statpack and the same rule applies — anchor only on Term rows strictly preceding `record/context.json`'s `decided_before`, an October Term, because later Terms post-date what you are allowed to know. These rows are keyed on the **docket-number** Term, so your own Term's row already contains your case._

## Not yet included

- **The `granted` / `gvr` split is not comparable across Terms.** The `gvr` label is a forward convention: a resolution recorded before it existed keeps `granted`, and no post-hoc rule separates a merits GVR from a plenary grant without re-resolving the source. OT2023 and OT2024 were resolved into the corpus inside that window, so they carry **zero** GVRs against 30-59% of the grant family in every Term either side of them — ingestion history, not the Court changing behaviour. Read the grant family as one number — the JSON artifacts publish it per Term as `est_grant_family_rate` — because the split is safe within a Term and meaningless between them.
- **Summary reversals are not broken out.** The disposition vocabulary carries a label for them, but no resolver rule reads one off an order, so none is produced and a summary reversal is counted inside the grant family above rather than being missing from it. On mandatory-jurisdiction direct appeals the outcome resolver reads both sides: the vacatur-remand form (`gvr`) and probable jurisdiction noted or postponed to the merits (`granted`), and a summary affirmance (`denied`) or a dismissal for want of a substantial federal question, for want of jurisdiction or as moot (`dismissed`). A split order (affirmed in part and reversed in part, or dismissed in part and affirmed in part) is read on neither side and leaves the docket unresolved.
- **Justice-level statistics.** Vote frequencies, agreement matrices, and opinion authorship are per-justice facts this docket pack does not carry; the statpack's authorship section rolls up the per-opinion record instead.
