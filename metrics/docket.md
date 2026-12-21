# Docket pack

Facts about the dockets themselves: what the Supreme Court is asked to take, from which court below, on which fee stream, after how many relists, and how it disposes of what it is asked. It carries **no claim about this project's predictions** — no accuracy, no model ranking, no measure of which petitions are worth predicting — so it is readable and citable without any interest in whether those models are any good.

**Corpus.** 2154877 case(s): 89977 resolved, 2064900 open, pulled through 2026-12-21. Most rows are an unlabeled bulk import, so the two overview sections below describe the **labeled subset only** — read `resolved` against `cases` before quoting one.

**Live/historical slice.** 60424 case(s), 59010 resolved — matters read from the Court's own docket pages, the population the cert statistics below draw from. It also carries the interim application rows, which no cert statistic aggregates, so a cert denominator can sit below this count; 46982 docketed filing(s) across the walked Terms.

**How to read the tables.** Each section states its own scope: the court and the population. **Every count in the breakdown tables is a count of stored rows, each row counted once**: no row stands in for another, so a count describes the rows on hand and nothing beyond them. Every rate carries its denominator, written `n=`. In the breakdown tables that denominator is the `resolved` column beside the rate; the per-Term census states its own the same way.

**A rate is only as strong as its `n=`.** A small cell is weak evidence, so read its rate against the whole-population figures above it rather than on its own.

**Where a value is missing** the row still appears rather than being dropped, so a coverage gap is never hidden inside a rate. A `(none)` bucket means *no value on that dimension*, and what that stands for differs by cut, so read it against the section rather than as one thing. On the circuit cut it is mostly **not** an unknown court below: it is the petitions whose court below is not a federal circuit — state supreme courts above all — and the section that follows names them. On the era cut it is the absence of any date signal. On the fee-class cut it is a parsing gap: fee class is read by a stricter serial parser than the one behind the Term cuts, so docket numbers it cannot read — consolidated and prefixed spellings, and dash-variant numbers the Term cut folds and this one does not — land here. A display annotation is not among them: both parses strip it. That bucket is therefore **not a random slice**, so read the paid/IFP table as a split of the petitions whose numbers parse cleanly rather than a partition of the whole docket. Where an `(unknown)` bucket appears — the relist and CVSG cuts, whose signal comes from parsed proceedings — it means *not yet parsed* rather than *did not happen*.

## Cases by court
_Scope: all courts; includes the frozen bulk import; counts are stored rows, each counted once._

| court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| scotus | 592734 | 59306 | 533428 | denied 77.4%, granted 19.4%, dismissed 1.7%, gvr 1.1%, other 0.4%, withdrawn 0.1% (n=59306) |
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
| (none) | 126115 | 267 | 125848 | other 76.4%, dismissed 17.6%, denied 4.5%, granted 1.5% (n=267) |
| 2000s | 124840 | 13 | 124827 | other 100.0% (n=13) |
| 1990s | 109307 | 12 | 109295 | other 91.7%, denied 8.3% (n=12) |
| 2010s | 97492 | 24091 | 73401 | denied 75.6%, granted 21.8%, dismissed 1.5%, gvr 1.0%, withdrawn 0.0% (n=24091) |
| 1980s | 62149 | 1 | 62148 | other 100.0% (n=1) |
| 1970s | 36385 | 3 | 36382 | other 100.0% (n=3) |
| 2020s | 36287 | 34919 | 1368 | denied 79.2%, granted 17.9%, dismissed 1.7%, gvr 1.1%, withdrawn 0.1% (n=34919) |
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
| denied | 43403 | 43403 | 0 | denied 100.0% (n=43403) |
| (open) | 1366 | 0 | 1366 | — |
| dismissed | 928 | 928 | 0 | dismissed 100.0% (n=928) |
| granted | 651 | 651 | 0 | granted 100.0% (n=651) |
| gvr | 646 | 646 | 0 | gvr 100.0% (n=646) |

## Modern cert petitions by originating circuit
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| originating_court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| (none) | 12844 | 12315 | 529 | denied 96.5%, dismissed 2.1%, gvr 0.7%, granted 0.6% (n=12315) |
| ca9 | 5852 | 5716 | 136 | denied 94.9%, granted 2.1%, dismissed 1.9%, gvr 1.2% (n=5716) |
| ca5 | 5582 | 5448 | 134 | denied 94.6%, gvr 2.3%, granted 1.6%, dismissed 1.6% (n=5448) |
| ca11 | 3879 | 3800 | 79 | denied 94.7%, gvr 2.3%, dismissed 1.8%, granted 1.2% (n=3800) |
| ca4 | 3381 | 3309 | 72 | denied 95.0%, dismissed 2.3%, gvr 1.5%, granted 1.3% (n=3309) |
| ca6 | 3125 | 3054 | 71 | denied 95.8%, dismissed 1.5%, gvr 1.4%, granted 1.3% (n=3054) |
| ca2 | 2291 | 2227 | 64 | denied 92.9%, granted 2.6%, dismissed 2.3%, gvr 2.2% (n=2227) |
| ca8 | 2254 | 2203 | 51 | denied 95.4%, dismissed 2.0%, gvr 1.6%, granted 1.0% (n=2203) |
| ca3 | 1974 | 1925 | 49 | denied 94.7%, dismissed 2.7%, granted 1.6%, gvr 1.0% (n=1925) |
| ca7 | 1687 | 1640 | 47 | denied 95.1%, dismissed 2.4%, gvr 1.4%, granted 1.1% (n=1640) |
| ca10 | 1535 | 1506 | 29 | denied 94.4%, dismissed 2.1%, granted 1.9%, gvr 1.7% (n=1506) |
| cafc | 932 | 906 | 26 | denied 92.4%, dismissed 3.1%, granted 3.0%, gvr 1.5% (n=906) |
| ca1 | 920 | 898 | 22 | denied 95.3%, granted 2.6%, dismissed 1.6%, gvr 0.6% (n=898) |
| cadc | 718 | 681 | 37 | denied 89.1%, granted 5.9%, dismissed 2.9%, gvr 2.1% (n=681) |
| va | 4 | 0 | 4 | — |
| nebctapp | 2 | 0 | 2 | — |
| alacivapp | 1 | 0 | 1 | — |
| alnd | 1 | 0 | 1 | — |
| cal | 1 | 0 | 1 | — |
| del | 1 | 0 | 1 | — |
| fladistctapp1 | 1 | 0 | 1 | — |
| fladistctapp2 | 1 | 0 | 1 | — |
| fladistctapp5 | 1 | 0 | 1 | — |
| me | 1 | 0 | 1 | — |
| ncmd | 1 | 0 | 1 | — |
| _… 5 more bucket(s) in the JSON_ | | | | |

## Cert petitions by relist count
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. Relists are read off the stored distribution count, which holds the `dist-v3` reading; a parse change moves which entries count as a relist, not the tier labels, so the parse travels with the numbers. The count is an upper bound on true relists under either reading — a reschedule before first consideration also adds a distribution entry._

| relist_bucket | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| 0 | 38924 | 37673 | 1251 | denied 96.9%, dismissed 2.3%, gvr 0.4%, granted 0.4% (n=37673) |
| 1 | 6415 | 6349 | 66 | denied 91.8%, gvr 3.9%, granted 3.6%, dismissed 0.6% (n=6349) |
| 3+ | 849 | 831 | 18 | denied 69.1%, granted 16.1%, gvr 13.8%, dismissed 1.0% (n=831) |
| 2 | 792 | 775 | 17 | denied 65.3%, granted 19.0%, gvr 14.7%, dismissed 1.0% (n=775) |
| (unknown) | 14 | 0 | 14 | — |

## Cert petitions by CVSG status
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| cvsg | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| none | 46794 | 45461 | 1333 | denied 95.2%, dismissed 2.0%, gvr 1.4%, granted 1.3% (n=45461) |
| cvsg | 186 | 167 | 19 | denied 62.3%, granted 29.3%, gvr 6.0%, dismissed 2.4% (n=167) |
| (unknown) | 14 | 0 | 14 | — |

## Cert petitions by capital-case marking
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. The capital flag is latched from supremecourt.gov's own `bCapitalCase` payload field, OR-ed with the `*** CAPITAL CASE ***` annotation the same channel appends to the docket number — either alone under-reports, and no other channel serves either reading. So `last_live_polled` is the column's coverage sentinel: a row no live poll stamped buckets as `(unknown)` rather than as unmarked, and none appear here because this section is already scoped to the live slice, which is that stamp. Inside the slice the stamp records an attempted poll rather than an ingested payload, so `unmarked` means no channel that wrote the row read either signal — silence, not a denial. Read it as an upper bound: contamination runs one way, into `unmarked`, so it can only shrink the gap between these buckets, never widen it. The split is a marginal one — it describes what the two populations are, not what the marking adds over the cuts beside it._

| capital_case | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| unmarked | 45372 | 44036 | 1336 | denied 95.1%, dismissed 2.1%, gvr 1.4%, granted 1.4% (n=44036) |
| capital | 1622 | 1592 | 30 | denied 96.5%, granted 1.5%, gvr 1.1%, dismissed 0.9% (n=1592) |

## Petitions by originating court (incl. state courts)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| originating_court | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| ca9 | 5852 | 5716 | 136 | denied 94.9%, granted 2.1%, dismissed 1.9%, gvr 1.2% (n=5716) |
| ca5 | 5582 | 5448 | 134 | denied 94.6%, gvr 2.3%, granted 1.6%, dismissed 1.6% (n=5448) |
| ca11 | 3879 | 3800 | 79 | denied 94.7%, gvr 2.3%, dismissed 1.8%, granted 1.2% (n=3800) |
| ca4 | 3381 | 3309 | 72 | denied 95.0%, dismissed 2.3%, gvr 1.5%, granted 1.3% (n=3309) |
| ca6 | 3125 | 3054 | 71 | denied 95.8%, dismissed 1.5%, gvr 1.4%, granted 1.3% (n=3054) |
| ca2 | 2291 | 2227 | 64 | denied 92.9%, granted 2.6%, dismissed 2.3%, gvr 2.2% (n=2227) |
| ca8 | 2254 | 2203 | 51 | denied 95.4%, dismissed 2.0%, gvr 1.6%, granted 1.0% (n=2203) |
| ca3 | 1974 | 1925 | 49 | denied 94.7%, dismissed 2.7%, granted 1.6%, gvr 1.0% (n=1925) |
| ca7 | 1687 | 1640 | 47 | denied 95.1%, dismissed 2.4%, gvr 1.4%, granted 1.1% (n=1640) |
| (none) | 1648 | 1417 | 231 | denied 99.2%, dismissed 0.8% (n=1417) |
| ca10 | 1535 | 1506 | 29 | denied 94.4%, dismissed 2.1%, granted 1.9%, gvr 1.7% (n=1506) |
| cafc | 932 | 906 | 26 | denied 92.4%, dismissed 3.1%, granted 3.0%, gvr 1.5% (n=906) |
| ca1 | 920 | 898 | 22 | denied 95.3%, granted 2.6%, dismissed 1.6%, gvr 0.6% (n=898) |
| cadc | 718 | 681 | 37 | denied 89.1%, granted 5.9%, dismissed 2.9%, gvr 2.1% (n=681) |
| Supreme Court of Florida | 624 | 614 | 10 | denied 97.6%, dismissed 2.3%, gvr 0.2% (n=614) |
| Court of Criminal Appeals of Texas | 393 | 387 | 6 | denied 96.9%, dismissed 1.3%, gvr 1.3%, granted 0.5% (n=387) |
| Court of Appeal of California, Second Appellate District | 322 | 313 | 9 | denied 93.6%, dismissed 3.8%, gvr 2.2%, granted 0.3% (n=313) |
| Supreme Court of Virginia | 305 | 301 | 4 | denied 98.3%, dismissed 1.0%, gvr 0.7% (n=301) |
| Supreme Court of California | 301 | 295 | 6 | denied 96.3%, dismissed 3.7% (n=295) |
| Court of Criminal Appeals of Oklahoma | 246 | 245 | 1 | denied 89.0%, gvr 7.3%, dismissed 2.4%, granted 1.2% (n=245) |
| District Court of Appeal of Florida, Fourth District | 233 | 196 | 37 | denied 95.9%, dismissed 3.6%, granted 0.5% (n=196) |
| Appellate Court of Illinois, First District | 223 | 220 | 3 | denied 99.1%, dismissed 0.9% (n=220) |
| Court of Appeals of Michigan | 223 | 215 | 8 | denied 98.6%, dismissed 1.4% (n=215) |
| District of Columbia Court of Appeals | 184 | 183 | 1 | denied 96.7%, dismissed 2.2%, granted 0.5%, gvr 0.5% (n=183) |
| District Court of Appeal of Florida, First District | 156 | 150 | 6 | denied 96.7%, dismissed 3.3% (n=150) |
| _… 348 more bucket(s) in the JSON_ | | | | |

## Cert petitions by fee class (paid vs IFP)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once._

| fee_class | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| ifp | 32591 | 31656 | 935 | denied 96.5%, dismissed 2.4%, gvr 1.0%, granted 0.1% (n=31656) |
| paid | 14391 | 13972 | 419 | denied 92.1%, granted 4.4%, gvr 2.3%, dismissed 1.3% (n=13972) |
| (none) | 12 | 0 | 12 | — |

## Cert petitions by question-presented topic (`qp-topic-v0`)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. QP-bearing rows only — 15290 of 46994 in-scope ingested rows labeled; grant-enriched; primaries only; not docket-representative. Those two counts are raw rows, and so are the bucket counts, each row counted once; no weighting recovers the docket — QP presence is itself outcome- and stream-correlated, so this stays a share of QP-bearing rows. Coverage is uneven across Terms and zero on the earliest of them, so the mix is not the whole slice's; the base-rate column is over a grant-enriched population and is not comparable to the sections above. The 31704 unlabeled row(s) span two gaps at once — rows carrying no stored questions-presented text, which no labeling batch can reach, and QP-bearing rows whose batch has not come up — and batch 18's extract sized the second: it counted 16050 QP-bearing row(s) in the frame it cut from, of which the artifact held 15294 labeled (95.3%). Both counts are batch 18's, taken at its own corpus vintage rather than this pack's: the frame grows with every pull while the labeled count moves only when a batch lands, so read that share as a ceiling on the share of the frame as it now stands, not as a reading of this blob. Labeling accrues in batches, so the labeled rows are two populations on different terms: 353 hand reference-set members, carried in every batch and so included with certainty, and 14937 drawn over this blob by a Term x fee-class-stratified, seeded-hash order from the QP-bearing frame batch 18's extract counted. Both count once here, so the reference block — grant-enriched by design and carrying no sampling weights — is over-represented by at least about 1.1x — row for row, how much likelier a reference row was to be included than a drawn one when batch 18 landed: 353 carried in with certainty against 14941 drawn from the 15697 QP-bearing row(s) outside the block that batch's extract counted. Measured against that frame rather than bounded over rows no batch could reach — and a floor rather than a ceiling at this pack's vintage, since the frame grows with every pull while the drawn count waits for the next batch. It closes to 1.0x as the frame is labeled, which a bound over unreachable rows never does, and this mix is not the frame's until every QP-bearing row is labeled. A naive share partly counts coordinated filing campaigns rather than subjects; no de-duplicated companion is published._

| qp_topic | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| criminal-law | 5521 | 5504 | 17 | denied 96.7%, gvr 2.1%, granted 0.8%, dismissed 0.5% (n=5504) |
| civil-procedure | 2362 | 2335 | 27 | denied 94.7%, dismissed 2.3%, granted 2.1%, gvr 0.8% (n=2335) |
| habeas-and-postconviction | 1637 | 1635 | 2 | denied 96.6%, dismissed 1.7%, granted 1.0%, gvr 0.6% (n=1635) |
| constitutional-rights | 1514 | 1498 | 16 | denied 94.5%, dismissed 2.5%, granted 2.0%, gvr 1.1% (n=1498) |
| employment-and-antidiscrimination | 666 | 656 | 10 | denied 93.4%, granted 3.2%, dismissed 2.7%, gvr 0.6% (n=656) |
| firearms | 647 | 641 | 6 | denied 93.0%, gvr 5.3%, granted 1.6%, dismissed 0.2% (n=641) |
| business-and-financial-regulation | 610 | 590 | 20 | denied 86.3%, granted 6.1%, dismissed 4.2%, gvr 3.4% (n=590) |
| first-amendment | 532 | 512 | 20 | denied 92.6%, granted 5.1%, gvr 1.6%, dismissed 0.8% (n=512) |
| unclassifiable | 515 | 512 | 3 | denied 93.0%, dismissed 6.8%, granted 0.2% (n=512) |
| administrative-law-and-benefit-programs | 426 | 415 | 11 | denied 81.7%, granted 12.5%, gvr 4.8%, dismissed 1.0% (n=415) |
| sovereignty-and-foreign-relations | 262 | 256 | 6 | denied 83.2%, granted 10.2%, gvr 5.9%, dismissed 0.8% (n=256) |
| intellectual-property | 220 | 219 | 1 | denied 94.5%, granted 4.6%, gvr 0.9% (n=219) |
| tax | 115 | 114 | 1 | denied 95.6%, granted 4.4% (n=114) |
| environment-energy-and-property | 102 | 95 | 7 | denied 82.1%, granted 12.6%, gvr 5.3% (n=95) |
| election-law | 100 | 92 | 8 | denied 79.3%, granted 8.7%, gvr 6.5%, dismissed 5.4% (n=92) |
| immigration | 61 | 57 | 4 | denied 61.4%, granted 31.6%, gvr 5.3%, dismissed 1.8% (n=57) |

_Accrued over 18 labeling batches, whose labelers may differ. The most recent was labeled by claude-code/claude-opus-5-5, whose primaries matched the `qp-topic-v0` reference rater on 307 of 351 reference case(s) (87.5%), against the 23.1% a constant labeler scores on the same entries — **agreement, not accuracy**: the reference raters were agent sessions too, so rater error and labeler error cannot be separated, and the reference frame is grant-enriched, so the figure certifies the grant stream only. That rate certifies the batch that produced it, not every row in the table above; the per-batch figures are in the labels artifact. 2 reference entr(ies) went uncovered. 15290 of 15294 labeled case(s) joined a row in this section's population; a gap is expected across batches, which span corpus vintages, and a large one reads as labels produced against another vintage rather than as thin coverage._

_Per-label agreement is **unmeasured in v0** for `election-law`, `environment-energy-and-property`, `immigration`, `intellectual-property`, `tax` — fewer reference examples than the support floor, where one entry moves the ratio by tens of points. The figure above certifies none of those rows._

_Rows on hand behind each bucket, reference-sourced in brackets: `criminal-law` 5521 [81], `civil-procedure` 2362 [55], `habeas-and-postconviction` 1637 [14], `constitutional-rights` 1514 [36], `employment-and-antidiscrimination` 666 [18], `firearms` 647 [35], `business-and-financial-regulation` 610 [21], `first-amendment` 532 [13], `unclassifiable` 515 [14], `administrative-law-and-benefit-programs` 426 [29], `sovereignty-and-foreign-relations` 262 [13], `intellectual-property` 220 [5], `tax` 115 [3], `environment-energy-and-property` 102 [6], `election-law` 100 [5], `immigration` 61 [5]. A bucket's `n=` above counts only its resolved rows; the reference share is not uniform across buckets, and the block holds every QP-bearing grant it could reach, so it inflates the grant-heavy topics most._

## Emergency applications by topic (`qp-topic-v1`)
_Scope: scotus, live/historical slice; counts are stored rows, each counted once. Labeled applications only — 2265 of 2271 in-frame live-slice applications labeled, 2210 of the labeled read from the docket alone; primaries only; not docket-representative. Those counts are raw rows (the second includes the few duplicate rows the labeling frame folds into one per docket number); the bucket counts are rows too, each counted once. The frame is the live slice's non-extension application dockets, substantive asks and asks whose kind was never read alike, read from different inputs than the petition cut, so the two are never pooled. A docket-only row whose caption and entries name no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets are as much as what the applications are about. Batch 10's extract counted 2265 application(s) in the frame it cut from, of which the artifact held 2265 labeled (100.0%); read that share as a ceiling on the share of the frame as it now stands, since the frame grows with every pull. The reference block rides in every batch, so its 241 row(s) are over-represented against the 2024 drawn from the 2024 outside it by no factor — the frame was fully labeled when that batch landed, and this mix is not the frame's until every application is labeled. Of the labeled rows here, 241 are reference-block members and 2024 were drawn._

| qp_topic | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| unclassifiable | 983 | 977 | 6 | denied 83.8%, granted 14.7%, withdrawn 1.3%, dismissed 0.1% (n=977) |
| habeas-and-postconviction | 563 | 554 | 9 | denied 90.3%, granted 8.3%, withdrawn 1.3%, dismissed 0.2% (n=554) |
| criminal-law | 192 | 190 | 2 | denied 92.6%, granted 5.8%, withdrawn 1.6% (n=190) |
| civil-procedure | 136 | 133 | 3 | denied 89.5%, granted 9.8%, withdrawn 0.8% (n=133) |
| immigration | 92 | 89 | 3 | denied 75.3%, granted 20.2%, withdrawn 4.5% (n=89) |
| election-law | 91 | 89 | 2 | denied 71.9%, granted 27.0%, withdrawn 1.1% (n=89) |
| administrative-law-and-benefit-programs | 41 | 40 | 1 | granted 77.5%, denied 22.5% (n=40) |
| environment-energy-and-property | 35 | 35 | 0 | denied 71.4%, granted 28.6% (n=35) |
| first-amendment | 34 | 34 | 0 | denied 67.6%, granted 29.4%, withdrawn 2.9% (n=34) |
| employment-and-antidiscrimination | 33 | 33 | 0 | denied 90.9%, granted 9.1% (n=33) |
| business-and-financial-regulation | 24 | 23 | 1 | denied 73.9%, granted 26.1% (n=23) |
| constitutional-rights | 15 | 14 | 1 | denied 71.4%, withdrawn 21.4%, granted 7.1% (n=14) |
| sovereignty-and-foreign-relations | 13 | 13 | 0 | denied 76.9%, granted 23.1% (n=13) |
| firearms | 6 | 6 | 0 | denied 83.3%, granted 16.7% (n=6) |
| intellectual-property | 4 | 4 | 0 | denied 100.0% (n=4) |
| tax | 3 | 3 | 0 | denied 100.0% (n=3) |

_Accrued over 10 labeling batches, whose labelers may differ. The most recent was labeled by claude-code/claude-opus-5-5, whose primaries matched the application reference block's adjudicated labels on 224 of 241 reference case(s) (92.9%), against the 38.2% a constant labeler scores on the same entries — **agreement, not accuracy**, and **not yet quotable**: the block's labels are the majority of three blind raters that are instances of the labeler's own model, so their errors and the labeler's are correlated, and the held-out check behind them held no row with stored application text; an independent rater is owed before an application agreement figure is quoted. It is the publication gate's reading, printed so the gate can be audited. That rate certifies the batch that produced it, not every row in the table above; the per-batch figures are in the labels artifact. 0 reference entr(ies) went uncovered. 2265 of 2265 labeled application(s) joined a row in this section's population._

_Per-label agreement is **unmeasured** for `administrative-law-and-benefit-programs`, `business-and-financial-regulation`, `constitutional-rights`, `employment-and-antidiscrimination`, `environment-energy-and-property`, `firearms`, `first-amendment`, `intellectual-property`, `tax` — fewer reference examples than the support floor. The figure above certifies none of those rows._

_Rows on hand behind each bucket, reference-sourced in brackets: `unclassifiable` 983 [92], `habeas-and-postconviction` 563 [43], `criminal-law` 192 [24], `civil-procedure` 136 [24], `immigration` 92 [10], `election-law` 91 [13], `administrative-law-and-benefit-programs` 41 [9], `environment-energy-and-property` 35 [4], `first-amendment` 34 [4], `employment-and-antidiscrimination` 33 [6], `business-and-financial-regulation` 24 [2], `constitutional-rights` 15 [7], `sovereignty-and-foreign-relations` 13 [0], `firearms` 6 [1], `intellectual-property` 4 [1], `tax` 3 [1]._

## Cert petitions with no stored questions by topic, read from the docket (`qp-topic-v2`)
_Scope: scotus, modern discretionary-cert dockets, live/historical slice; counts are stored rows, each counted once. Docket-read petitions only — 1195 of 46994 in-scope ingested rows labeled from caption, court below and docket entries; primaries only; not docket-representative. Those counts are raw rows, and so are the bucket counts, each row counted once. The labeling frame is not the scope: it is the petitions this project keeps a case directory for that held no stored questions-presented text when their docket was read, a selection and not a sample of the docket, so most in-scope rows outside the labeled count were never in the frame and no weighting recovers the docket. The labels are read from different inputs than the question-presented cut, so the two are never pooled. 5 petition(s) labeled from the docket are also labeled in the question-presented labels file; the label read from the questions is the one published, and they are left out here. A row whose caption and entries name no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets are as much as what the petitions are about; how much a docket holds before the Court acts also tracks how the petition fared, so the disposition split across buckets is partly a split on docket thickness and the base-rate column is not comparable to the sections above. Batch 1's extract counted 7146 petition(s) in the frame it cut from, and the artifact held 1200 labeled row(s) once it landed (at most 16.8% of that frame). Both counts are that batch's, at its own corpus vintage rather than this pack's, and the second is not a part of the first: the frame moves both ways between batches, a newly listed petition entering it and one whose questions are stored leaving it while its labeled row stays. Of the labeled rows here, 240 are reference-block members, decided petitions carried in every batch, and 955 were filled newest Term first, so this mix is weighted toward the newest Terms and the reference block and is not the frame's until every petition in it is labeled: a Term the fill has not reached holds only its reference-block rows, or none. A naive share partly counts coordinated filing campaigns rather than subjects; no de-duplicated companion is published._

| qp_topic | cases | resolved | open | base rate (resolved) |
| --- | --: | --: | --: | --- |
| unclassifiable | 510 | 503 | 7 | denied 88.7%, dismissed 8.7%, gvr 1.6%, granted 1.0% (n=503) |
| immigration | 186 | 180 | 6 | denied 79.4%, gvr 14.4%, granted 5.0%, dismissed 1.1% (n=180) |
| criminal-law | 176 | 173 | 3 | denied 91.9%, dismissed 5.8%, gvr 2.3% (n=173) |
| civil-procedure | 129 | 129 | 0 | denied 90.7%, dismissed 8.5%, granted 0.8% (n=129) |
| habeas-and-postconviction | 107 | 105 | 2 | denied 78.1%, dismissed 21.9% (n=105) |
| administrative-law-and-benefit-programs | 36 | 36 | 0 | denied 86.1%, granted 11.1%, dismissed 2.8% (n=36) |
| employment-and-antidiscrimination | 10 | 7 | 3 | denied 85.7%, dismissed 14.3% (n=7) |
| election-law | 9 | 9 | 0 | denied 33.3%, dismissed 22.2%, granted 22.2%, gvr 22.2% (n=9) |
| tax | 7 | 6 | 1 | denied 83.3%, dismissed 16.7% (n=6) |
| environment-energy-and-property | 6 | 6 | 0 | denied 83.3%, dismissed 16.7% (n=6) |
| sovereignty-and-foreign-relations | 5 | 5 | 0 | denied 60.0%, dismissed 20.0%, granted 20.0% (n=5) |
| constitutional-rights | 4 | 4 | 0 | denied 50.0%, granted 50.0% (n=4) |
| business-and-financial-regulation | 3 | 3 | 0 | denied 100.0% (n=3) |
| intellectual-property | 3 | 3 | 0 | denied 100.0% (n=3) |
| firearms | 2 | 2 | 0 | denied 100.0% (n=2) |
| first-amendment | 2 | 2 | 0 | denied 100.0% (n=2) |

_Accrued over one labeling batch. The most recent was labeled by claude-code/claude-opus-5-5, whose primaries matched the docket-only petition reference block's adjudicated labels on 233 of 240 reference case(s) (97.1%), against the 33.8% a constant labeler scores on the same entries — **agreement, not accuracy**, and **not yet quotable**: the block's labels are the majority of three blind raters that are instances of the labeler's own model, so their errors and the labeler's are correlated, and the figure says nothing about whether a label read from a docket is the label the petition's questions would have drawn, which is not measured. It is the publication gate's reading, printed so the gate can be audited. That rate certifies the batch that produced it, not every row in the table above; the per-batch figures are in the labels artifact. 0 reference entr(ies) went uncovered. Of 1200 labeled petition(s), 5 are also labeled in the question-presented labels file and left out here, and 1195 joined a row in this section's population._

_Per-label agreement is **unmeasured** for `constitutional-rights`, `election-law`, `sovereignty-and-foreign-relations`, `tax`, `employment-and-antidiscrimination`, `environment-energy-and-property`, `business-and-financial-regulation`, `intellectual-property`, `firearms`, `first-amendment` — fewer reference examples than the support floor, or none at all. The figure above certifies none of those rows._

_Rows on hand behind each bucket, reference-sourced in brackets: `unclassifiable` 510 [81], `immigration` 186 [53], `criminal-law` 176 [32], `civil-procedure` 129 [30], `habeas-and-postconviction` 107 [27], `administrative-law-and-benefit-programs` 36 [10], `employment-and-antidiscrimination` 10 [0], `election-law` 9 [4], `tax` 7 [1], `environment-energy-and-property` 6 [0], `sovereignty-and-foreign-relations` 5 [1], `constitutional-rights` 4 [1], `business-and-financial-regulation` 3 [0], `intellectual-property` 3 [0], `firearms` 2 [0], `first-amendment` 2 [0]._

## Topic mix by stage
_The share of each stage's **labeled** cases under each primary topic, read off the topic cuts above: cert is every cert-form petition labeled from its questions presented, merits those of them granted plenary review, interim every labeled emergency application. cert-docket-only is the cert-form petitions with no such label, labeled from their dockets: a column of its own, never added to cert or merits, because those labels were read from other inputs and their frame was chosen otherwise. A difference between it and cert is not a difference in subject between petitions with and without stored questions: the frames were chosen on different terms, and a caption and docket entries name some subjects far more readily than others. Each column is a share of its own stage, never of the docket, and carries the scope string under the table. The columns are **not stages of one funnel**: cert is a share of a grant-enriched set, merits a share of the labeled grants, and interim another frame read from other inputs, so a difference between columns is not a grant propensity — the question-presented topic section's base-rate column is where that is read._

| topic | cert (n=15290) | merits (n=367) | cert-docket-only (n=1195) | interim (n=2265) | cert-docket-only, subject-bearing only | interim, subject-bearing only |
| --- | --: | --: | --: | --: | --: | --: |
| criminal-law | 36.1% (5521) | 12.3% (45) | 14.7% (176) | 8.5% (192) | 25.7% | 15.0% |
| civil-procedure | 15.4% (2362) | 13.6% (50) | 10.8% (129) | 6.0% (136) | 18.8% | 10.6% |
| habeas-and-postconviction | 10.7% (1637) | 4.6% (17) | 9.0% (107) | 24.9% (563) | 15.6% | 43.9% |
| constitutional-rights | 9.9% (1514) | 8.2% (30) | 0.3% (4) | 0.7% (15) | 0.6% | 1.2% |
| employment-and-antidiscrimination | 4.4% (666) | 5.7% (21) | 0.8% (10) | 1.5% (33) | 1.5% | 2.6% |
| firearms | 4.2% (647) | 2.7% (10) | 0.2% (2) | 0.3% (6) | 0.3% | 0.5% |
| business-and-financial-regulation | 4.0% (610) | 9.8% (36) | 0.3% (3) | 1.1% (24) | 0.4% | 1.9% |
| first-amendment | 3.5% (532) | 7.1% (26) | 0.2% (2) | 1.5% (34) | 0.3% | 2.7% |
| unclassifiable | 3.4% (515) | 0.3% (1) | 42.7% (510) | 43.4% (983) | — | — |
| administrative-law-and-benefit-programs | 2.8% (426) | 14.2% (52) | 3.0% (36) | 1.8% (41) | 5.3% | 3.2% |
| sovereignty-and-foreign-relations | 1.7% (262) | 7.1% (26) | 0.4% (5) | 0.6% (13) | 0.7% | 1.0% |
| intellectual-property | 1.4% (220) | 2.7% (10) | 0.3% (3) | 0.2% (4) | 0.4% | 0.3% |
| tax | 0.8% (115) | 1.4% (5) | 0.6% (7) | 0.1% (3) | 1.0% | 0.2% |
| environment-energy-and-property | 0.7% (102) | 3.3% (12) | 0.5% (6) | 1.5% (35) | 0.9% | 2.7% |
| election-law | 0.7% (100) | 2.2% (8) | 0.8% (9) | 4.0% (91) | 1.3% | 7.1% |
| immigration | 0.4% (61) | 4.9% (18) | 15.6% (186) | 4.1% (92) | 27.2% | 7.2% |

_Rows on hand in parentheses; each header's count is the stage's count as its section publishes it, a count of rows with each row counted once._

_The subject-bearing column divides the interim counts by the applications outside `unclassifiable`. It sits beside the full share, never in place of it: whether a row names a subject at all depends on whether the labeler read a stored application or only the docket, so this column is no closer to what the applications are about than the full one._

_The cert-docket-only subject-bearing column divides that stage's counts by its petitions outside `unclassifiable`. It sits beside the full share, never in place of it: every one of its rows was read from a docket alone, which dockets name a subject is not random, and neither is which subjects a caption and docket entries can name, so this column is no closer to what those petitions are about than the full one._

_cert: QP-bearing rows only — 15290 of 46994 in-scope ingested rows labeled; grant-enriched; primaries only; not docket-representative. Those two counts are raw rows, and so are the bucket counts, each row counted once; no weighting recovers the docket — QP presence is itself outcome- and stream-correlated, so this stays a share of QP-bearing rows. Coverage is uneven across Terms and zero on the earliest of them, so the mix is not the whole slice's; the base-rate column is over a grant-enriched population and is not comparable to the sections above. The 31704 unlabeled row(s) span two gaps at once — rows carrying no stored questions-presented text, which no labeling batch can reach, and QP-bearing rows whose batch has not come up — and batch 18's extract sized the second: it counted 16050 QP-bearing row(s) in the frame it cut from, of which the artifact held 15294 labeled (95.3%). Both counts are batch 18's, taken at its own corpus vintage rather than this pack's: the frame grows with every pull while the labeled count moves only when a batch lands, so read that share as a ceiling on the share of the frame as it now stands, not as a reading of this blob. Labeling accrues in batches, so the labeled rows are two populations on different terms: 353 hand reference-set members, carried in every batch and so included with certainty, and 14937 drawn over this blob by a Term x fee-class-stratified, seeded-hash order from the QP-bearing frame batch 18's extract counted. Both count once here, so the reference block — grant-enriched by design and carrying no sampling weights — is over-represented by at least about 1.1x — row for row, how much likelier a reference row was to be included than a drawn one when batch 18 landed: 353 carried in with certainty against 14941 drawn from the 15697 QP-bearing row(s) outside the block that batch's extract counted. Measured against that frame rather than bounded over rows no batch could reach — and a floor rather than a ceiling at this pack's vintage, since the frame grows with every pull while the drawn count waits for the next batch. It closes to 1.0x as the frame is labeled, which a bound over unreachable rows never does, and this mix is not the frame's until every QP-bearing row is labeled. A naive share partly counts coordinated filing campaigns rather than subjects; no de-duplicated companion is published._

_merits: Granted QP-bearing petitions only — 367 labeled grant(s) of the 651 plenary grant(s) in the cert scope; primaries only; not docket-representative. Plenary review here is the `granted` disposition, which takes in probable jurisdiction noted on a direct appeal and leaves out GVRs recorded as such (a few older merits GVRs still carry `granted`). The petition frame is still being labeled, so the missing grants are both those with no stored questions-presented text and those whose batch has not come up; reference-set grants are in every batch, so they are over-represented until it clears. Questions-presented coverage is zero before Term 2023 and uneven after, so this mix is weighted toward the Terms with stored texts and is not the merits docket's._

_cert-docket-only: Docket-read petitions only — 1195 of 46994 in-scope ingested rows labeled from caption, court below and docket entries; primaries only; not docket-representative. Those counts are raw rows, and so are the bucket counts, each row counted once. The labeling frame is not the scope: it is the petitions this project keeps a case directory for that held no stored questions-presented text when their docket was read, a selection and not a sample of the docket, so most in-scope rows outside the labeled count were never in the frame and no weighting recovers the docket. The labels are read from different inputs than the question-presented cut, so the two are never pooled. 5 petition(s) labeled from the docket are also labeled in the question-presented labels file; the label read from the questions is the one published, and they are left out here. A row whose caption and entries name no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets are as much as what the petitions are about; how much a docket holds before the Court acts also tracks how the petition fared, so the disposition split across buckets is partly a split on docket thickness and the base-rate column is not comparable to the sections above. Batch 1's extract counted 7146 petition(s) in the frame it cut from, and the artifact held 1200 labeled row(s) once it landed (at most 16.8% of that frame). Both counts are that batch's, at its own corpus vintage rather than this pack's, and the second is not a part of the first: the frame moves both ways between batches, a newly listed petition entering it and one whose questions are stored leaving it while its labeled row stays. Of the labeled rows here, 240 are reference-block members, decided petitions carried in every batch, and 955 were filled newest Term first, so this mix is weighted toward the newest Terms and the reference block and is not the frame's until every petition in it is labeled: a Term the fill has not reached holds only its reference-block rows, or none. A naive share partly counts coordinated filing campaigns rather than subjects; no de-duplicated companion is published._

_interim: Labeled applications only — 2265 of 2271 in-frame live-slice applications labeled, 2210 of the labeled read from the docket alone; primaries only; not docket-representative. Those counts are raw rows (the second includes the few duplicate rows the labeling frame folds into one per docket number); the bucket counts are rows too, each counted once. The frame is the live slice's non-extension application dockets, substantive asks and asks whose kind was never read alike, read from different inputs than the petition cut, so the two are never pooled. A docket-only row whose caption and entries name no subject is `unclassifiable` by rule, so that bucket tracks how thin the dockets are as much as what the applications are about. Batch 10's extract counted 2265 application(s) in the frame it cut from, of which the artifact held 2265 labeled (100.0%); read that share as a ceiling on the share of the frame as it now stands, since the frame grows with every pull. The reference block rides in every batch, so its 241 row(s) are over-represented against the 2024 drawn from the 2024 outside it by no factor — the frame was fully labeled when that batch landed, and this mix is not the frame's until every application is labeled. Of the labeled rows here, 241 are reference-block members and 2024 were drawn._

## SCOTUS cert petitions by Term
_Live/historical slice. `filings` is the count of docketed serials across the paid and IFP streams, read from the discovery cursors — exact for docketed numbers, a slight upper bound on real petitions since withheld serials still count. **The two columns are not nested**: `ingested` counts rows on hand, and a row can sit outside the serial census — a petition whose docket number carries no serial the stream parser can read (a consolidated, prefixed, or dash-variant spelling), ingested under its Term but belonging to no stream's census — so `ingested` can exceed `filings`. `ingested` and `grants observed` are counts of rows on hand; the grant rate is over the resolved rows among them, each counted once, and its `n` is that resolved count. The `n` beside the pace to grant is a different count: the granted petitions carrying both dates. Dividing `grants observed` by `ingested` does **not** reproduce the rate, because `ingested` includes rows not yet resolved. The rate pools the paid and IFP streams, whose own grant rates differ several-fold, so a Term-over-Term move can be a shift in that mix rather than in the Court's appetite. A Term reads `complete` only once every probed stream was walked to its observed end; until then its figures describe the walked prefix, and for a Term still in progress that end moves as the Court dockets more petitions, so `complete` there means current, not final. Every Term the walk has touched is listed, most recent first._

| Term | filings | ingested (rows) | grant rate | grants observed (rows) | median days to grant | census |
| --- | --: | --: | --- | --: | --- | --- |
| 2026 | 2242 | 2241 | 1.8% (n=1336) | 24 | 88 (n=24) | complete |
| 2025 | 4134 | 4134 | 2.8% (n=4036) | 112 | 154 (n=112) | complete |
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
