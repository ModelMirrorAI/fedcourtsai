# Live sources: predicting genuinely pending cases

The design for the **live prediction** track: discovering cases while they are
still pending — minutes-to-hours fresh, not rotation-fresh — and provisioning
predictors with case *content*, not just docket metadata. It complements the
CourtListener channels in [data-pipeline.md](data-pipeline.md): those own the
historical corpus and the budget-governed refresh; this track owns the live
frontier the September cert task predicts on. Only predictions made while an
event is genuinely unresolved land in the **forward** stratum
([metrics/README.md](../metrics/README.md)) — the whole point of this design is
to make that stratum large and honest.

## Why the rotation is not enough

Forward-stratum prediction has two needs the budget-governed pull rotation
cannot meet:

- **Discovery latency.** The rotation discovers new filings within its request
  budget and window cadence — hours to days. A cert petition distributed for
  conference resolves on a known calendar; predicting it requires knowing it
  exists (and that it was distributed) *before* the conference.
- **Input richness.** Cert prediction leans on the questions presented, the
  petition and brief in opposition, and procedural signals (response requested,
  CVSG, distribution). CourtListener's SCOTUS docket records carry little of
  this; the underlying documents none of it.

Neither need is answered by a higher CourtListener tier — a bigger budget buys
faster polling of the same records, not fresher discovery or richer content.

## The SCOTUS live source: supremecourt.gov docket JSON

The Supreme Court's own site serves a structured JSON docket per case:

```
https://www.supremecourt.gov/rss/cases/JSON/<term>-<number>.json   # cert
https://www.supremecourt.gov/rss/cases/JSON/<term>A<number>.json   # application
```

Each record carries the full **proceedings list** as dated entries (petition
filed, response requested, briefs, "DISTRIBUTED for Conference of <date>",
disposition orders), **direct PDF links to every filed document** (all filings
are public on the docket since the 2017 e-filing mandate), a **questions
presented** link, the lower court and its docket numbers, parties, and counsel.
This is the authoritative record, fresher than any scrape of it, with **no API
budget** — the constraint that shapes the CourtListener channels simply does
not exist here.

Three access facts shape the client:

- Requests need a browser user-agent (the default programmatic UA is refused).
- There is no push feed and no "list new dockets" endpoint. **Discovery is
  sequential probing**: docket numbers are per-Term sequential (paid petitions
  from `25-1`, IFP from `25-5001`), so a poller probes the next unseen numbers
  and `live.frontier_misses` consecutive 404/empty records mark the current
  frontier — a tolerance rather than a single miss, since an occasional serial
  is withheld mid-stream.
- **A Term's numbering starts the July before the Term opens**, across all
  three streams: `26-1`, `26-5001`, and `26A1` were all docketed 2026-07-01,
  while `25-1432` (2026-06-30) closes the OT25 paid stream. A prober keyed to
  the Term's October opening misses the entire summer intake
  (`current_docket_term` carries the roll). The roll has a second edge: once
  the primary probe follows the incoming Term's numbers, the *outgoing* Term's
  streams stop advancing, so a late filing onto the old prefix goes unseen — and
  the historical walker does not recover it, since that walker advances its
  cursor over every served serial whether decided or not, so a serial it passes
  while still pending is never re-read: the tail is lost, not merely delayed.
  For `outgoing_term_grace_days`
  after the July roll (`live:` in `tracking.yaml`), discovery also probes
  `term - 1` from its own cursor — past a stale frontier — so that tail is
  caught at the source; the window, not the frontier stamp, retires the extra
  probe, because a drained stream is exactly the one a late tail lands on.
- Be a polite client: throttle to ~1 request/second, back off on errors, and
  poll on a cadence matched to the docket's rhythm (the shipped cadence is
  twelve live windows a day, one every two hours, covering the conference
  watchlist and frontier probing together, with the per-cycle caps in
  `tracking.yaml`'s `live:` section sized so the day's docket reads stay a
  few thousand at one a second) rather than hammering.

These facts — and the channel's Term reach — are empirically verified by the
reachability probe (`fedcourts probe-live-terms`), which holds three standing
conclusions: **the Term floor for full JSON coverage is OT2017** (the e-filing
era — every number, paid and IFP, with a stable schema across served Terms;
document links are reliable only ~OT2021+, a rolling retention window);
**disposition orders ride as plain `ProceedingsandOrder` text readable by the
shared cert-order patterns** (`pipeline/cert_signals.py`), so every sampled
decided petition lands with a machine-readable cert label; and the probe is
**re-run to re-establish that resolver recall claim** after any pattern change
(and to confirm the document-window edge).

Below the floor the Court still serves its legacy HTML docket page
(`https://www.supremecourt.gov/docketfiles/<number>.htm`, the number
lower-cased), the same Clerk's record in an older layout. One pass reads it:
the application back-fill, for the OT2015 and OT2016 serials that serve no
JSON: all of OT2015's and most of OT2016's below `16A1051` (*Maintenance
passes* in [data-pipeline.md](data-pipeline.md)).
No poll or rotation reads it, so the live channel's reach is unchanged.

## The discovery frontier check

Sequential probing cannot tell "the Court has assigned no further number" from
"the next numbers are withheld or not yet posted", and a docket discovery never
reaches can be neither selected nor forecast, with no downstream check to name
it. The check (`pipeline.discovery_frontier`) asks the question from outside
the walk, per numbering stream of the current docket Term (paid, IFP,
applications):

- **Outside frontier.** The highest number of the stream on lists the cursor
  does not drive: the Court's newest order lists and miscellaneous orders
  (`live.frontier_check.outside_documents` of them, read through the order
  grammars), and the Granted & Noted list. Order lists name petitions weeks or
  months after filing, so for the paid and IFP streams this is a floor that
  only a long stall crosses; a miscellaneous order can name an application
  within days of its filing, which is where the comparison is sharpest.
- **Movement.** The business days since the stream's newest held docket was
  filed. Weekdays are counted and Court holidays are not modelled, so a holiday
  reads as a quiet day.
- **Holes.** Serials at or below the cursor with no corpus row: numbers the
  walk stepped over inside the `frontier_misses` tolerance and never returned
  to, and the numbers of an unserved run the look-ahead crossed. The Court
  posts some dockets after the cursor has passed their numbers, so a rotating
  sample of `hole_reprobes_per_stream` is re-probed, and one that
  now serves is onboarded on the spot through the walk's own onboarding step
  (`onboard_serving_holes`): identity reconciled, snapshot stored, events
  defined, and for an already-distributed petition the gate would queue,
  documents provisioned. The check queues nothing itself: the row joins the
  poll rotation from the next cycle, a later distribution or relist queues it
  as for any row, and one already distributed reaches predict through the
  selection sweep. One that serves and whose onboarding failed is carried from
  reading to reading and re-probed beside each day's sample until a row holds
  it; with onboarding switched off a serving hole is carried and re-probed
  when the rotation returns to it.
- **Look-ahead.** `lookahead` serials past the cursor are probed. A served
  number before the walk's own stopping point is ordinary new intake the next
  cycle onboards; one past a run of `frontier_misses` unserved numbers is a
  docket the walk cannot reach while the run stands, and the Court does post
  numbers out of order. The check crosses the run (`cross_unserved_runs`): it
  onboards the look-ahead's served numbers in order through the walk's own
  onboarding step and sets the cursor on each, so the next cycle's walk resumes
  beyond the run, and the unserved numbers in it become holes the re-probe
  returns to from the next reading. It stops at the first number that will not
  onboard; the served numbers past the run that it did not reach stay
  look-ahead hits and are tried again at the next reading. With the crossing
  switched off every served number past a run is a hit.

The probes run inside the live cycle, after its own work and inside what is
left of its soft budget (the client's request deadline is that remainder,
capped at five minutes), at most once a UTC day: `live-poll` stores one reading
per stream in the corpus (`live_frontier_checks`), and a stream the budget cuts
off stores nothing and is due again next cycle. Every request is a supremecourt.gov read at the live client's pacing,
about 70 a day, plus up to `hole_reprobes_per_stream` owed re-probes per
stream and the document fetches of a docket it onboards. The reading is then judged where the
corpus is pulled: `fedcourts live-frontier` sets it beside the corpus as it
stands and publishes the verdict in the readiness snapshot, which the ops
report renders one line per stream.

| Alarm | Trips when | Clears when |
| --- | --- | --- |
| Outside number above the cursor | a list read names a number the cursor has not reached | the cursor passes it |
| Stalled stream | `stall_business_days` quiet business days have passed since the newest held docket was filed (`ifp_stall_business_days` for IFP, `recess_stall_business_days` for every stream July through September) | a newer docket is onboarded |
| Look-ahead hit | a served number sits past an unserved run the walk stops at, and the check did not cross the run: its onboarding failed, or the crossing is switched off | the cursor passes it (the next reading's crossing, or a raised `frontier_misses`) |
| Holes now serving | more than `hole_alarm_over` skipped numbers of one stream serve and were not onboarded | a row holds them |
| Stale reading | the stored reading is more than `stale_check_days` old | the probes run again |

A stream never probed raises no stale-reading alarm (the report line says
"not yet probed"), a check switched off leaves an open alarm as it is, and staleness is judged
when the snapshot is written, so a quiet check is evidence only while the
snapshot itself is fresh.

An alarm opens the latched **Discovery frontier behind** issue under
`pipeline-health` ([pipeline.md](pipeline.md), *run-ops*), refreshed each ops
run and closed when every stream is clean. The check adds a docket in two
cases only, a skipped number it finds serving and a served number inside the
look-ahead past an unserved run, and moves a cursor only in the second; a
number past the look-ahead stays missing until discovery reaches it or a
maintainer acts. It is
monitoring, not a scored figure; none of its counts enters a board or a base
rate. A crossing does move the cursor the statpack's per-Term filings census
is read from: the census counts every number through the cursor, withheld
ones included, so a crossed run is counted as soon as a number past it
serves, and the Term reads incomplete until the walk stamps the frontier
again. The historical
walker's cursors are outside it.

## Architecture: a third channel, the same corpus

The live source follows the replica guardrails exactly
([data-pipeline.md](data-pipeline.md), *The planned end-state*): it is a new
**channel**, never a new consumer surface.

- **Ingestion stays channel-agnostic.** The docket JSON maps onto the same
  normalized corpus row in the shared normalization layer (a third
  `CorpusSource`), and the raw JSON — proceedings and document links included —
  is stored as the case's dated **snapshot**, exactly like a REST pull. The
  proceedings list is the docket-entries analogue, so event extraction and
  resolution detection work unchanged. One caveat:
  replay redaction has two halves. Outcome-revealing keys — the derived,
  decision-only ones (`sJsonCreationDate`, `QPLink`, `disposition`, the decision
  dates) and the party/counsel blocks that accrue with every amicus filing (their
  size on a decided docket is a grant oracle) — come off by a **key-name**
  blocklist, so a new channel's snapshot shape must be checked against it. The
  proceedings entries are removed by **date** instead — content offers no
  rule separating a disposing order from a pre-decision entry, but an entry filed
  before a cutoff cannot record a decision that came after it. A new channel must
  therefore register its entries key in `PROCEEDINGS_KEYS` **and** expose a
  per-entry date, or its entries are unprotected; and the surviving entries are
  scanned for a disposition, falling back to removing them outright on a hit,
  because a disposing order that survives the cutoff means the cutoff itself
  cannot be trusted and the snapshot must show no trajectory at all.

## The live cert watchlist and conference detection

The consumer this channel exists for: a maintained watchlist of pending cert
petitions, refreshed on a cadence, with **conference membership parsed from the
proceedings** ("DISTRIBUTED for Conference of October 10, 2025"). That yields,
continuously and for free, what the long-conference task needs: the set of
petitions before each conference, discovered while they are pending — so
predictions fire ahead of the conference and score against the order-list
outcome days later, all in the forward stratum.

**Implemented:** the latest distribution entry per petition lands as the
corpus's `distributed_for_conference` (a relist updates it; non-live writers
preserve it); and the refresh rotation's priority tiers are distributed
*pending* petitions, nearest conference first (a granted docket retained for
its open merits event takes the Term-then-staleness order below instead — its
latched conference date is the one that produced the grant, not a resolution
about to happen) and, within one conference, never-polled then stalest first;
then recent Terms first, then stalest. Staleness leads the Term inside a conference because the whole
distributed set must be re-read once its order list issues: Term first, the
newest Term's still-pending dockets (relisted, rescheduled) would take the head
of every cycle while an older Term's petitions on the same conference waited.
A past conference holds its petitions in the distributed tier only until that
read: a still-pending petition polled more than `live.order_list_lag_days`
after its conference date — by when the order list has issued — drops to the
Term tiers. A held, CVSG or rescheduled petition is no longer days from a
result, so keyed on its past date it would lead every cycle until its docket
moved; a relist or new distribution writes a later date and re-admits it.

Each of those tiers is unbounded in size while the cycle's cap
(`live.max_cases_per_run`) is fixed, so a tier larger than the cap — the
long-conference distributed set, or a new Term's onboarded petitions — would
hold the head of every cycle and nothing behind it would be polled again. A
**staleness bound** sits ahead of all of them: a docket the channel last
polled more than `live.max_poll_staleness_days` ago leads the next cycle,
stalest first, so no polled docket goes unpolled longer than that bound plus
the cycles its overdue backlog takes to drain. The overdue tier takes at most
`live.max_overdue_per_run` of each cycle, so a large backlog drains over
several cycles while the distributed petitions, whose order-list results are
days away, keep the rest, less the reserve below; an overdue docket past that share keeps its ordinary
place. A never-polled row has no stamp to age and keeps its ordinary priority-tier
place unless the reserve below reaches it.
The bound is set well above one sweep of the polled watchlist at the cap, so
it bites only when a tier is starving the rest and the priority tiers govern
otherwise.

**Order-named dockets lead both rotations.** An order changes a docket the
day it issues, and of the tiers above only the distributed one knows an order
is due: a petition denied in a miscellaneous order beside its stay
application, a granted case named among an order list's orders in pending
cases, or an application ruled on in an order list waits for its staleness
turn, which can be days, and until then the corpus records it as pending.
Each cycle therefore reads the Court's order listings and the documents they
list for the last `live.order_named_lookback_days` days (order lists,
miscellaneous orders, opinions relating to orders), takes the docket numbers
they name (`pipeline/order_named.py`), and polls the named rows first (on the
petition side behind only the transcript-owed dockets, see *Argument
transcripts*), ahead
of every tier above, the staleness bound's overdue tier included: up to
`live.order_named_per_run` a cycle, applications first (as many as
`live.max_applications_per_run` holds) and petitions inside
`live.max_cases_per_run`, never-polled then stalest first. The rotation
fills the slots left with the rows behind them. Only the numbers and each document's listed day are taken: the
disposition is recorded from the docket the poll reads, as on any other poll.
A named row is owed only while its rotation would poll it at all (a decided
docket named in a rehearing denial is not). A named petition is owed while its
`last_live_polled` is not after the document's day. The stamp is a date, so a
poll on the order's own day cannot say whether it ran before the order was
entered; the row stays owed through that day and the next day's first poll
clears it. The stamp is a UTC day and a document's day is the Court's own, so
an order entered in the Eastern evening, after a poll already stamped the next
UTC day, is not owed and keeps its ordinary place. A named application is owed
for as long as it is unresolved, whatever its stamp: an order that names an
application almost always disposes of it, and the Court can post the order's
entry to the application's docket most of a day after the order issues, so a
poll dated after the order can still read the docket as it stood before. The
open row says what the stamp cannot, and the application leads each cycle
until a poll records its disposition or its order leaves the window. For a
petition the days of lookback past the first cover cycles that failed. A cycle
reads at most twelve
documents, newest first, and a document it cannot read is counted unread and
skipped. A row past the per-cycle
share keeps its ordinary place and is owed again the next cycle. The pass is
failure-isolated: an unserved listing or an unreadable document costs the
cycle this ordering and nothing else. The cycle prints an `Order-named
dockets:` ledger line (documents, unread, dockets, owed, petitions,
applications; `error=<type>` where the pass itself raised, `skipped=deadline`
where the cycle's budget was already spent); `0` disables the
pass and its fetches. A number no row carries is discovery's to onboard, not
this pass's.

Each cycle, `live.never_polled_reserve_per_run` slots go to Term-prefixed cert numbers (no applications) the
channel has never polled, oldest Term first: an undecided row with an open
event, in practice a past-Term row the historical walker skipped (undecided
when walked, or never served). The Term tiers lead with the newest Terms,
which fill the cap on their own, so without the reserve such a row would never
be reached. Through the Term the distributed petitions alone hold more than
the cap, so a reserve that waited for them to leave room would never run: it
yields only to the overdue tier, shrinking while an overdue backlog drains,
and otherwise displaces the cycle's tail. In Term that tail is the most
recently polled petitions of the last conference the cycle reaches. While a
past conference's set exceeds the cap that is the past conference, so up to
the reserve's size of its rows read the order list one cycle later; within a
conference those are the rows likeliest to have read it already. The reserve
is capped at half the cycle and listed last, so a cycle cut short by its
wall-clock budget drops reserve rows before conference petitions. A row
qualifies only when its docket number resolves to that row and no row under
the same number has been polled, so a caption-only upstream duplicate is never
polled into a second full row.

**Predict fires on the distribution transition** — a fresh distribution or a relist's new date — the cert-calendar analogue of
`pull.predict_on_change_only`, for petitions the salience gate admits. The
transition is the **petition's own**: an ancillary paper's distribution (a
sealing motion or a motion for leave under its own M-number, "Motion (26M8)
DISTRIBUTED for Conference of …") moves the conference-membership column but
opens no distribution moment. The trigger is a rise in the petition's own
`dist-v3` count below (`store.petition_distributed`), so the petition's first
distribution triggers even when it names the conference that paper already
did, and a paper distributed for another conference after the petition does
not trigger; only a row never live-parsed, with no count to compare, falls
back to a new date on the membership column. (A
deferred petition's transition only keeps it on the watchlist; the cycle-end
selection sweep queues what a later selection latches; a relist inside its
requeue cooldown is suppressed instead — see
[salience.md](salience.md)). The pending-before-conference set is readable via
`fedcourts conference-set` (grouped by conference date; the September
long-conference set is its largest bucket).

The same proceedings parse lands two more cert signals as corpus columns, the
raw material for relist and CVSG base-rate cuts: `distribution_count`
(distinct conferences distributed for; relists = count − 1, floored at 0 —
an upper bound on true relists, since a reschedule before first consideration
also adds a distribution entry — and 0 asserts *parsed, never distributed*
while NULL means *never live-parsed*) and `cvsg_date` (the "Solicitor General
is invited to file" invitation entry's date). The raw `LowerCourt` string is
kept as `originating_court_name` so state courts and other tribunals outside
the tracked-court id mapping stay identifiable. All three are live-channel
facts: non-live writers preserve stored values (`distribution_count`
max-latches — proceedings are append-only, so the count only grows), and rows
written before the columns existed are back-filled from their stored live
snapshots at the historical walker's start (`backfill_live_signals` —
deterministic, idempotent, correct across corpus-blob rollbacks).

`capital_case` is a fourth column of this family — in practice live-channel
fed, since only supremecourt.gov serves the marking, though the ingest raise
is channel-agnostic by design — read not from the
proceedings but from the head of the payload: the `bCapitalCase` flag, OR-ed
with the `*** CAPITAL CASE ***` annotation upstream appends to `CaseNumber`.
Either alone under-reports, and the annotation has to be read anyway — ingest
strips it out of `docket_number`, because every reader that *parses* a docket
number reads the whole stored string and a marked number parses as nothing at
all. Those readers strip it too, so the cuts and the live channel's addressing
see a marked docket either way; what a stored marking costs is narrower — a
missed identity join for any consumer that does not normalize, a wrong value
wherever the column is displayed, and a trap for the next parse site that
forgets. It max-latches for the reason the other live columns do, and more
sharply: CourtListener serves the plain number and no flag, so every write from
that channel asserts a confident False. It is the one column of the family
**outside** `backfill_live_signals`, which fills the three proceedings-derived
columns only. A row still carrying the marking converges either by re-ingest — a
live-slice row on its next poll, one outside the slice on a targeted re-read — or
by `normalize-docket-markings`, the dedicated sweep that rewrites the stored
spelling and raises the flag without a fetch, which is what the backlog needs,
being overwhelmingly decided rows the rotation has left. Its apply runs as a
standing sweep on run-seed's daily window and as run-repair's
`normalize-docket-markings` pass ([pipeline.md](pipeline.md)).
`validate-corpus` counts the remainder as an advisory check ([cli.md](cli.md))
rather than a failure, because rows written before the write site stripped the
marking carry one until something reaches them, and the verdict must not be red
for the whole interval.

`sg_brief_filed` dates the brief a CVSG asks for: the entry the
`sg-invited-brief` document arm below stores from, located once for both
(`cert_signals.sg_invited_brief_position`), so the document and the date never
name different entries. It opens the cert stage's sg-brief moment. The live poll is
its only writer, fill-in latched; nothing back-fills it, because the moment
opens only on an undecided petition and the rotation re-polls every one of
those, so a null on a decided row polled before the column existed means
*never parsed*. It is withheld from the `query` retrieval rows
(`corpus.RETRIEVAL_WITHHELD_COLUMNS`): a cell reads the brief itself, not a
column admitted to its retrieval surface without a re-bless.

`call_for_response_at` is the same shape for the Court's call for a response to
a cert petition: the first `Response Requested` entry before any disposition
(`cert_signals.call_for_response_date`), the entry-initial reading that also
takes a petition off its conference. It opens the cert stage's
call-for-response moment, at which an event is minted and no cell, and is kept apart from `response_requested_at`, the
interim stage's request for a response to an application, which the interim
response-requested moment reads. Live poll only, fill-in latched, withheld
from the `query` rows, and null on a decided row polled before the column
existed.

`relisted_at` is the same shape for the petition's **first relist**: the first
petition distribution (the `dist-v3` reading, so an ancillary paper's
distribution, and one entered before the petition was docketed, never counts) naming a later conference than the one
before it, docketed after that earlier conference and within two weeks of it
(`cert_signals.RELIST_ENTRY_WINDOW`), where no call for response or bare
reschedule follows the earlier distribution in docket order on or before its
conference day, and before any disposition (`cert_signals.first_relist_date`).
A redistribution entered before the earlier conference, after a call for
response or a reschedule took the petition off it, or months later (a petition
held for another case, or redistributed after the Solicitor General's invited
brief) is not the relist signal and does not open the moment. An entry dated on
the conference day itself is not read as a relist. That makes the trigger narrower than the salience
relist count (`distribution_count − 1`, every further distinct conference,
reschedules included), so a petition can sit in a relist band without ever
opening the moment. It opens the cert stage's relist moment, at which an
event is minted and no cell, once per
petition: a later relist repeats the same signal. Live poll only, fill-in latched, withheld
from the `query` rows, and null on a decided row polled before the column
existed.

`opening_writ` records which writ the docket's opening petition entry asks for
(`cert_signals.opening_writ`): the first "Petition for a writ of … filed" entry,
read past an extension application that precedes it, classified `certiorari`
(certiorari before judgment included), `rule-20` (mandamus, prohibition or
habeas corpus with no certiorari), `ambiguous` (both) or `other`. The entry
text decides, never the caption: a Rule 20 petition is captioned "In re …", and
so is a sealed certiorari petition. It is the scope input of `sal-v5`,
`sal-v6`, `sal-v7`, `sal-v8`, `sal-v9` and `sal-v10` ([salience.md](salience.md)). Cert branch only, fill-in latched, withheld from
the `query` rows, and null on a row polled before the column existed.

`vided_amicus` keys each filing the docket marks `VIDED` — one filing the
Clerk enters on several dockets (`pipeline.vided.vided_keys`). The Court does
not always link such dockets as `Vide`, and each serves its own copy of the
filing under its own path, so the shared entry is the trace: two dockets
carrying one key share the filing, and `corpus.vided_companions` finds them
through a partial index over the rows that carry any, which is how a predict
cell's `record/related/` stages such a companion (`provision.read_vided`). An
amicus filing keys as `<ISO date>|<filer text>`, because a filer's name is
specific to the brief. A party filing (a brief in opposition, a reply, a
motion) does not key on its text: the Clerk words one consolidated opposition
for each docket's own caption, and a repeat litigant's oppositions to
unrelated petitions read alike. It keys as `<ISO date>|<lower court>|<lower-court
number>`, one key for each number in the docket's `LowerCourtCaseNumbers`, so
it matches only a petition from the same case below that took a VIDED party
filing the same day; a docket naming no court below or no number keys none.
A VIDED entry that does not say `filed` (an argument setting, a bare grant, a
judgment) is not keyed; the Court's action on a filed motion says it and keys
as the motion does. A companion found through a party key reads `vided-party` in
`related.json`, one found through amicus keys alone `vided-amicus`. An order
that consolidates the docket with another by number needs no key: the cell
reads the number off its own placed snapshot
(`pipeline.vide_links.consolidated_docket_numbers`), and the row reads
`consolidated`. Cert
branch only, fill-in latched, withheld from the `query` rows, and null on a row
polled before the column existed.

`distributed_after_call` counts the conferences a petition was first
distributed for after the Court called for a response
(`cert_signals.distributions_after_call`): the distinct conference dates named
by petition distributions (the `dist-v3` reading) filed after the
first `Response Requested` entry, less any conference a distribution filed on or
before the call, or undated, also names. It is the relist-count input of
`sal-v5`, `sal-v6`, `sal-v7`, `sal-v8`, `sal-v9` and `sal-v10`.
Cert branch only, fill-in latched, withheld from the `query` rows, and null where
the docket shows no dated call or on a row polled before the column existed.

Two more readings serve the published schedule (`data/schedule/schedule.json`)
and nothing else (`pipeline/schedule_signals.py`). `argument_set_for` is the
day the newest "SET FOR ARGUMENT on …" entry names, so a rescheduled argument
reads its new day; cert branch only, fill-in latched. `response_due` is the
newest response deadline the proceedings state — the docketing entry's
"(Response due …)", a call for response's "(Due …)", a granted extension's
"extended to and including …", a Justice's request for a response to an
application — and `response_due_state` says whether it is still owed: the
entries are walked in docket order, a stated deadline makes it `due`, a
respondent's response or brief in opposition makes it `filed`, and a waiver of
the right to respond makes it `waived`, until a later entry states a new
deadline. `response_due` is read on both the cert and application forms and
latched as a pair keyed on `response_due_state`. All three are
withheld from the `query` rows and are never a cell input, and a row polled
before the columns existed carries none until its next poll. A removal from the
argument calendar is not read: the setting stands until it passes, when the
schedule marks it `passed`.

The schedule's court-wide next conference comes from no docket: the live poll
reads the Court's *Case Distribution Schedule*
(`/casedistribution/casedistributionschedule<YYYY>.pdf`) into
`data/schedule/term-calendar.json` once a UTC day after a read succeeds (a
refused read is tried again the next window), through the same client, its
host guard and its one retry, one document per Term for two Terms, bounded at
two minutes in all (*the Court's conference calendar* in
[data-sources.md](data-sources.md), the format in
[data-pipeline.md](data-pipeline.md)). The Court's illustrated *Term Calendar*
PDF, which also marks argument days, non-argument sessions and holidays, is not
read: it marks a day's kind by colour alone, and the current Term's copy is a
scanned image with no text layer.

The same cert-branch parse keeps the petition's **conference history**
(`conference_history`, `pipeline.cert_signals.conference_history`): every
conference a petition distribution (the `dist-v3` reading) names, one step per
distinct date in the order the docket first names it, each with the filing date
of that entry and its transition from the conference before. A `relist` is the
reading `relisted_at` dates: the conference before sat on the petition (no
call for response or "Rescheduled" entry followed its distribution by the
conference day), and the new distribution was docketed after that conference
and within 14 days of it. Docketed before that conference, or after something
took the petition off it, is a `reschedule`; later than 14 days (a hold, an
invited brief) is `redistributed`; after a disposition entry, `after_decision`;
on the conference day itself, undated, or naming a conference no later than
the one before, `unknown`; an undated step is never the one the next is read
against. Its steps are exactly the
conferences `distribution_count` counts, so the relist count it gives is exact
and at most `distribution_count - 1`. The column keeps the longer of the stored
and incoming lists, is withheld from the `query` rows and is never a cell
input; the schedule publishes it as `conferences` and `relists`. A docket the
poll has not read since the column existed carries none until its next poll,
so the history fills for pending dockets as the poll rotates through them, and
a closed docket stays null; an application's history is never read, so its
schedule row carries none.

On a granted docket the same parse also lands the **merits decision record**
(`pipeline/decision_record.py`), over every grant — the GVR and the summary
reversal included, where the merits pair (`merits_judgment` / `merits_decided`)
reads only the grants that open a merits proceeding. `merits_argued` is the
date of the docket's last entry opening on its own verb — "Argued. For
petitioner: …" or "Reargued. …" — on or after the grant, so a reargued case
carries the reargument; the scheduling notice ("SET FOR ARGUMENT on …"), an
appointed amicus's invitation "to brief and argue", and a motion for divided
argument all name argument mid-sentence and stay unmatched.
`merits_decision_method` says how the case was decided, read from the same
last judgment-shaped entry the merits pair is parsed from, with its markup
dropped (the docket links the opinion: "Gorsuch, J., delivered the `<a …>`opinion`</a>`
of the Court"): a named Justice delivering the opinion — "of the Court", "for a
unanimous Court", or announcing the judgment of a fractured Court — is
`argued-signed` after argument; "Opinion per curiam." or an affirmance by an
equally divided Court is `argued-per-curiam`; a judgment riding the order that
grants (a cert-order label, or a judgment dated on or before the grant) is
`summary-opinion` where the entry carries an opinion and `summary-order` where
it does not, the ordinary GVR — whose "(per curiam)" is a citation of another
case's opinion, not one of its own; and a DIG is `dig`, argued or not. With no
argument on the record, a per curiam decided after the grant is
`summary-opinion`, while a *signed* opinion is left null on purpose — it almost
always means the argument entry was missed, not skipped — as is an argued
entry that recites neither form. Both columns fill-in latch: a payload that
yields no reading keeps the stored one, while a fresh reading (a reargument, a
decision) takes over — and so does a wrong one, since a payload served without
its argument entry can move the argued date back or read an argued per curiam
as a summary one, the exposure the dated live signals already accept. A stored row whose columns are null
is read from its newest stored live snapshot by `backfill-decision-record`,
which never overwrites; its dry run runs from a dev checkout or as run-repair's
`decision-record` pass, and its apply as that pass or as a standing sweep on
run-seed's daily window. Neither column reaches a cell: both are withheld from the
`query` retrieval rows ([corpus/README.md](../corpus/README.md)).

## Documents: from metadata to content

[document-provisioning.md](document-provisioning.md) maps this section: the
steps in order, the kinds a cell can be given, and how coverage is measured.

The document PDFs linked from each docket are the step-change in input quality
— the questions presented and the petition/BIO are the signals cert prediction
actually turns on. Two rules govern their use:

- **The pipeline fetches; agents never do.** Document text is fetched and
  extracted at ingest/provisioning time and attached to what the cell is
  provisioned with, so the snapshot rule ("predict from the snapshot") holds
  and every predictor reads identical inputs.
- **SCOTUS documents are free; circuit documents are not.** supremecourt.gov
  serves all SCOTUS filings at no cost. Circuit-court documents come from the
  RECAP archive when already liberated, else the RECAP Fetch API purchases them
  from PACER at PACER prices — a later, costed extension.

**What is selected, and under which kind.** Selection reads the *filing*, not
the docket form, so one function serves both lanes:

- **`petition`** — the case-opening filing, whichever writ it seeks. The Court
  opens a cert-form docket on any of seven entry shapes: a petition for a
  writ of certiorari, for certiorari *before judgment*, for *mandamus*, for
  *prohibition*, for *mandamus and/or prohibition*, for
  *habeas corpus* (whose entry omits the article — "Petition for writ of habeas
  corpus filed."), and a direct appeal's *statement as to jurisdiction*. They
  are one kind because they are one role — the document that asks the Court to
  take the case, fronting the questions presented under Rule 14.1(a), Rule 20.2
  or Rule 18.3 — and a kind per writ would fracture the coverage metric, the
  questions-presented derivation and the cell manifest across seven names for
  one thing. The match is anchored at the entry's start, because the same phrase
  runs mid-sentence in a motion *about* the petition. The link is taken by
  label, `Petition` or `Jurisdictional
  Statement`, since a direct appeal posts its opening filing under the second;
  an entry whose label is neither falls back to its first link, so an
  unforeseen spelling stays fetchable rather than being dropped.
- **`application`** — the **substantive** interim relief an application asks
  for, taken from the `Main Document` link on the entry submitting it to a
  Justice and from no other, since the covering `Written Request` and `Proof of
  Service` ride the same entry. Entry-keyed like the rest, so an application
  filed *into* a cert
  docket is selected there too, which is the right reading: the filing is real
  and the cell should read it. A separate kind, because an application is a
  different ask: it seeks
  relief rather than review and carries no questions-presented section, so
  folding it into `petition` would make the coverage metric mean two things and
  the QP derivation run over a document that has none. The ask is read
  **positively**, by the same predicate that gates the interim predict queue, so
  the selector fetches exactly the class that mints cells: an administrative
  application — more time ("to extend *further* the time", the renewal wording
  a plain extension phrase misses), more pages, more words — is not selected,
  and neither is an ask the classifier cannot read, which costs no cell because
  the same reading keeps that docket out of the queue.
- **`application-response`** — the respondent's **response to the application**:
  the first "Response to application … filed." entry in docket order, from its
  `Main Document` link alone (the entry also posts its proofs of service). It is
  read by the same anchor that dates the interim **response-filed** moment, so
  that moment's cell holds the filing that opened it, and a cell placed at the
  arrival or response-requested moment — cut before the response was docketed —
  never does. The Justice's *request* for a response shares the opening and is
  not taken, since it carries no filing verb. The first only: a later
  respondent's response is a known loss, as a later respondent group's merits
  brief is.
- **`application-reply`** — the **applicant's reply** to that response ("Reply of
  applicant … filed."), from the `Reply` link the Clerk posts it under, or a
  `Main Document` link, and from no other. The party word is what keeps it apart
  from the cert-stage and merits replies, which name a petitioner or a
  respondent; an amicus's reply and a reply on collateral motion practice are
  excluded. A reply link that serves the application's own PDF — the docket has
  posted one under the `Reply` label — is not taken: one PDF is one row.
- **`appendix`** — the appendix the case-opening entry, or the application
  entry, posts under its own `Appendix` link beside the filing, and no other
  link. One per docket. It carries the opinions and orders below, which is what
  a vehicle reading needs and what a petition with a separately filed appendix
  otherwise never provisions. A petition whose appendix is bound into the same
  PDF keeps it inside the `petition` row; both are cut by the appendix-aware
  rule below.
- **`brief-in-opposition`** — every non-amicus opposition brief **filed at the
  cert stage**, combined into one document. The respondent's brief is read in
  the Court's other spellings too: "Brief **for** the respondent(s) …", up to
  three words before the party word ("Brief of Federal Respondents filed.",
  "Brief for the Federal Respondents filed."), and the **response** the Clerk
  enters without the word "brief" ("Response of respondents … filed.",
  "Response to petition from respondent … filed."), and the Solicitor
  General's **memorandum** for the federal respondents, with or without "in
  opposition" ("Memorandum of respondent United States filed.", "Memorandum of
  Federal Respondents in opposition filed.", "Memorandum for the United States
  filed."). The response and memorandum forms are kept off the collateral
  papers that share their opening — about a motion, an application, a
  rehearing petition, a letter, an order or a suggestion of mootness. On a
  **direct appeal** there is no brief in opposition: the appellee answers the
  jurisdictional statement with a motion (Rule 18.6), and every appellee's
  **motion to dismiss or affirm** joins this row from its `Main Document` link
  ("Motion to dismiss or affirm filed by appellees … .", "Motion to affirm
  filed by appellees … .", "Motion to dismiss filed by State Appellees."). It
  is read only on a docket whose entries name the appeal's own papers (a
  jurisdictional statement, a motion to affirm), which keeps a motion to
  dismiss on an ordinary petition's docket out, only where an appellee is the
  filer, and only before the Court notes jurisdiction or postpones it to the
  merits and before any disposition entry. A motion to dismiss the appeal as
  moot filed in that window is the appellee's answer and is read. A ruling on
  the motion, a withdrawn motion, one the Clerk did not accept, and a motion
  to dismiss a side question (an application, an intervention, a rehearing
  petition, a complaint) are out. The docket test reads entry text, so a
  petition whose entries mention a jurisdictional statement is open to the
  same reading.
- **`brief-in-support`** — a respondent's **cert-stage brief in support of the
  petition**: the brief of a respondent that agrees the Court should take the
  case, which the opposition arm refuses on the words "in support". A
  respondent aligned with the petitioner below files one, and so does the
  Solicitor General for federal respondents who acquiesce in certiorari.
  **Every** "Brief of/for [the] … respondent(s) … in support filed." entry
  (`is_brief_in_support_entry`), in the Clerk's fuller captions too ("… in
  support of the petition filed.", "Brief in support of petition from
  respondent … filed."), filed or submitted before the grant and before any
  disposition entry, each from its `Main Document` link alone, distinct links
  in docket order, combined into one row as the opposition is; a lone brief
  is stored as the filing itself, at its own link. "In support" has to be the
  brief's own caption, directly before the verb or with only "of the
  petition" (with or without "for a writ of certiorari"), "of certiorari",
  "of granting the petition" or "of the petitioner(s)" between, so a paper in
  support of a motion, an application or a rehearing petition, a brief
  supporting another respondent, an amicus's brief, a reply, a supplemental
  brief and a filing the Clerk did not accept are out, as is an opposition
  whose correction note recites the words. The exclusions read the entry up
  to the verb, so a note the Clerk adds after it refuses nothing, except
  that a filing noted as not accepted is refused wherever the note sits. After the grant a respondent's
  brief supporting the petitioner is a merits brief, which the merits arms
  read. The arm sits after every other arm but the supplemental brief's and
  the party letter's, so it takes only an entry none of them does.
- **`cert-reply`** — the petitioner's **cert-stage** reply, the Rule 15.6 answer
  to the opposition and often the only filing that meets its vehicle and
  preservation objections. **Every** "Reply [brief] of/for … petitioner(s) …"
  entry filed before the grant and before any disposition entry, each from its
  `Main Document` link alone, distinct links in docket order, combined into
  one row as the opposition is: a respondent whose response is filed after
  the first reply can draw a second, and the row that holds both
  oppositions holds both answers. A lone reply is stored as the filing itself,
  at its own link. The merits reply arm reads the same words after the
  grant, so the grant date is what separates the two, and the docket order of
  the disposition keeps a reply filed after a denial (a rehearing paper) out.
  "In opposition" is no exclusion here — "Reply of petitioner to brief in
  opposition" is exactly this filing — while any reply naming a motion, an
  application, a letter or a suggestion of mootness (collateral practice,
  "in support of" it or "to the response to" it), replies supporting the other
  side, amici's replies and rehearing and supplemental papers are. The Court's
  electronic filing system enters the same reply as "Reply of <name>
  submitted." until the Clerk has reviewed the paper, and on some dockets the
  entry is never rewritten. That entry names no side, so it is read off the
  docket's own party lists: the name between the opening and the verb must be
  a party served under `Petitioner` and none served under `Respondent` or
  `Other`, compared as whole sets of name tokens (entity suffixes and
  connectives dropped, order ignored), with nothing after the verb but the
  Clerk's tails. A respondent's paper under the same caption, a reply in
  support of anything, a paper the Clerk did not accept and an entry naming
  any other side are out. The name says who filed and not what the paper
  answers, so the entry is read this way only after an opposition on the same
  docket, and never on a docket carrying an application, whose response draws
  a reply entered the same way. On a
  **direct appeal** the same kind holds the **appellant's answer to the motion
  to dismiss or affirm** (Rule 18.8), under whichever caption the Clerk gives
  it: "Opposition to motion to dismiss or affirm of appellants … filed.",
  "Response to motion to dismiss from appellants … filed.", "Brief opposing
  motion to affirm from appellants … filed.", "Reply of appellant … filed."
  The first such entry after an appellee's motion, filed by an appellant,
  before jurisdiction is noted or postponed to the merits and before any
  disposition entry, from its `Main Document` link alone. A paper naming any
  other motion (to expedite, for leave, to intervene) is collateral practice
  and is out, as is a response to an order or to a suggestion of mootness. On
  such a docket the disposition entry that closes the pending-appeal kinds is
  read with the direct appeal's exits, a summary affirmance and a dismissal
  for want of jurisdiction among them.
- **`sg-invited-brief`** — the **Solicitor General's invited brief**: the first
  brief for the United States as amicus curiae ("Brief amicus curiae of United
  States filed.", "Brief for the United States as amicus curiae filed.") entered
  **after** the Court's invitation to file one and before any disposition entry,
  in docket order, from its `Main Document` link alone. The filer must be the
  United States, under that name or as the "United States of America", and
  nothing after it, so an amicus whose name merely opens with
  those words ("United States Conference of …") is not read as one, and the entry
  must say "amicus", so the United States filing as a party stays with the
  opposition. The entry is the one the sg-brief moment is dated from, so a first
  brief that posts no `Main Document` link stores nothing rather than a later
  brief standing in for it. It is the one cert-stage amicus filing any arm
  selects: the Court asked for it, and on an invited petition it is most often
  the filing that decides it.
- **`merits-brief-petitioner`** / **`merits-brief-respondent`** — each side's
  brief on the merits, one row per side and one URL per row, taken from the
  entry's `Main Document` link and from no other (a merits-brief entry posts its
  certificate of word count and proof of service beside the filing). Selected
  only on entries filed **after the cert grant**, because the Court writes a
  merits brief and a cert-stage response in the same words — "Brief of respondent
  United States filed." either way, with "on the merits" appearing on the
  scheduling order and never on the brief entry — so the grant date is the only
  thing that separates the two stages. That same bound is what keeps the cert
  slot above from swallowing a merits brief and pipe-joining it into the
  opposition. Per side rather than pooled: two adversarial briefs under one kind
  would share one extraction cap, so the second would be cut by however long the
  first ran. The first brief in docket order on each side — the first whose entry
  posts that link — is the opening one; the reply is a separate entry family
  ("Reply [Brief] of/for …") the two reply kinds below take, and the joint-appendix
  reprint is passed over because the opening brief precedes it. **One per side**
  is the
  accepted residual, and it is the opposite call from the opposition arm above
  on purpose: a case with several respondent groups files several merits briefs
  and only the first is stored, because combining them is exactly what the
  per-side kinds exist to avoid. The entry opens "Brief of …" or the Court's
  title form "Brief for the …" (often naming no party), either with an optional
  leading "Redacted" — the public copy of a brief filed under seal ("Redacted
  brief of petitioner … filed."). Every spelling is still anchored at
  the entry's start, so a filing *about* a brief ("Motion to file petitioner's
  brief on the merits under seal with redacted copies …", "Motion for an
  extension of time to file the briefs on the merits …") is not selected. On the
  respondent side the wider reading is the selector's alone: the briefed merits
  moment is still dated by the narrower "Brief of respondent …" reading, since
  which document a cell is given and when its moment opens are separate
  questions. The two readings part once more over a respondent **confessing
  error** ("Brief of respondent United States supporting vacatur filed."): the
  selector stores it as the respondent's brief, its description saying which
  way it argues, but it does not date the briefed moment. A partial confession
  spelled "in partial support of reversal" or "partially supporting vacatur"
  is read the same way. That moment opens on
  the brief that defends the judgment instead, an adverse co-respondent's or a
  Court-appointed amicus's ("Brief of Court-appointed amicus curiae in support
  of the judgment below filed."), whichever is filed first. An appointed
  amicus's brief dates the moment on any docket where it is the first brief
  defending the judgment, ahead of the respondent's own if it is filed first.
- **`merits-reply-petitioner`** / **`merits-reply-respondent`** — each side's
  *reply* on the merits, the last word on the argument and the one filing that
  answers what the other side actually argued. A distinct entry family ("Reply
  of X filed.", "Reply Brief of X filed.") that the opening-brief anchors never
  reach, read on exactly the terms those arms are: one per side, the first in
  docket order after the grant, `Main Document` only, and the same post-grant
  bound. That bound carries more weight here than anywhere else in the selector,
  because the **cert-stage** reply to a brief in opposition is spelled word for
  word the same and is a routine filing — an unbounded arm would store one as
  merits advocacy across a large part of the docket stock. Under Rule 25.3
  the petitioner is the side that ordinarily replies; the respondent arm reaches
  the postures where the last word is its own — a cross-petition, a case the
  Court appointed an amicus to defend the judgment in, or a **sur-reply**
  ("Sur-reply of respondents … filed.", also "Surreply" and "Sur reply"). The
  Rules provide for no sur-reply, so a side's sur-reply on the merits is on
  the docket only by leave of the Court. It is read as that side's reply and
  for the side's one slot, so a side whose reply posted its `Main Document`
  and that then filed a sur-reply keeps the reply. A sur-reply on collateral
  practice entered as "Sur-reply of <side> to …", with no "in support of", is
  read as the side's reply too, an accepted residual. Neither arm is closed at
  the merits judgment, so a reply filed after it takes a slot still empty. One
  reply shape is deliberately out of reach, and one is read only where the
  docket places it. A reply on a **collateral motion** is not merits
  advocacy: the unpartied form ("Reply on motion to intervene filed.") falls
  outside the anchor, and the partied one ("Reply of petitioners in support of
  motion for divided argument filed.") satisfies it word for word and is excluded
  explicitly — which matters more than the filing is worth, because each arm
  takes the first qualifying entry and then closes, so a motion reply filed
  before the briefs would occupy the side's slot and put its real merits reply
  out of reach. And a reply the Clerk entered under the filer's name with no
  side word is read only where the docket itself places it. The
  **petitioner's** is read by name ("Reply of Department of Homeland Security,
  et al. filed.", as on a case granted from an application): the
  entry must be, whole, the reply caption, a name, the verb and the Clerk's
  tails; the name's tokens must equal those of a party the docket serves under
  `Petitioner` and of none it serves under `Respondent` or `Other`, on the
  cert-stage reply's own comparison; and the entry must sit below the
  respondent's merits brief or a Court-appointed amicus's, the brief it
  answers. An application above the grant does not close this reading, as it
  closes the cert-stage one. It is read on a docket's own entries only. On a
  consolidation lead, which carries every member's filings, a name places
  nothing, and a member borrows no such entry from its lead. A respondent's
  side-less reply, a side-less sur-reply, a name the entry spells differently from the served party
  name and a name served on both sides are left unfetched rather than guessed
  at. The reply arms read the same two further spellings the
  briefs do ("Reply brief for the petitioner …", a leading "Redacted").
- **`merits-amicus-united-states`** — the **United States' amicus brief on the
  merits**, the federal government's position on the judgment where it is not a
  party. Read by the invited brief's own entry anchor ("Brief for the United
  States as amicus curiae supporting petitioners filed.", "Brief of the United
  States as amicus curiae supporting respondents filed.", "Brief amicus curiae
  of United States filed.") on the other side of the grant, and, in this arm
  alone, by the caption that names the supported side straight after the filer
  ("Brief amicus curiae of United States supporting vacatur filed.", "… in
  support of neither party filed."), which the invited brief's anchor does not
  read and the cert-stage reads that share it never see. Under either caption
  the filer may be entered as the "United States of America". It is the first such entry
  filed **after the cert grant** whose entry posts a `Main Document` link, from
  that link alone, on the merits arms' terms. The invited brief is filed before
  the grant, so it stays `sg-invited-brief` and is never this kind. It follows
  every party arm, and the three arms after it read only the pending petition,
  so an entry any other arm reads is never offered to it and no other kind's
  selection moves; every other merits-stage amicus brief but a
  Court-appointed amicus's (below) stays unselected. A merits cell whose cutoff it falls
  before is given it beside the parties' merits briefs.
- **`merits-brief-appointed-amicus`** — the **merits brief of a Court-appointed
  amicus**, which the Court appoints where no party will defend the judgment
  below, usually because the respondent has confessed error; it is then the
  only brief on the judgment's side. Read by the anchor that dates the briefed
  moment from the same filing ("Brief of Court-appointed amicus curiae in
  support of the judgment below filed.", "Brief amicus curiae of
  Court-appointed amicus curiae … filed."): the first such entry filed **after
  the cert grant** whose entry posts a `Main Document` link, from that link
  alone. An appointed amicus arguing the petitioner's side is refused, as the
  moment's anchor refuses it, and a spelling naming the lawyer before the
  appointment ("Brief of Jane Doe, Court-appointed amicus curiae, …") is not
  read. It follows the United States' arm and no earlier arm reads it, so no
  other kind's selection moves. On a consolidated group it is borrowed off the
  lead as the United States' brief is, unless the Clerk marks it "(as to No.)"
  for other dockets only. It is stored and **staged for no cell**
  (`provision.WITHHELD_KINDS`) until the re-bless whose prompt names it.
- **`supplemental-brief`** / **`party-letter`** — every party's **Rule
  15.8 supplemental brief** ("Supplemental brief of petitioner … filed.",
  "Second supplemental brief of respondent … filed.", a "letter brief",
  supplemental or bare, "Letter brief of petitioner … filed.", and the other
  side's answer under its own captions, "Supplemental response filed by
  petitioner … .", "Supplemental reply of appellant … filed." or "Response to
  supplemental brief filed by respondents … ."), and every party's **letter
  to the Clerk** that bears on the case —
  a suggestion of mootness, a settlement, a withdrawal, a notice of an
  intervening decision or new law, a change of position. Each is one combined
  row, as the opposition is, of every distinct `Main Document` link in docket
  order under a per-filing header where there is more than one. Both arms read
  only the **pending petition** — before the grant and before the first
  disposition entry — and they are the last two arms of the selector, so no
  entry an earlier arm takes ever reaches them and they change nothing an
  existing kind selects. The filer must carry a party word (petitioner,
  respondent, appellant, appellee): an amicus's supplemental brief is out, and
  so is a filer named without one ("Supplemental brief of United States
  filed.", "Letter from the Solicitor General filed."), which the entry alone
  cannot tell from an amicus. A letter is out when it changes no question before
  the Court, only when or how it is handled: a waiver (the 14-day distribution
  period, the right to respond), a request about time, the scheduling of
  distribution, a consent to amicus filings, a corporate-disclosure, Rule 12.6
  or Rule 35.3 notice, a letter about a motion pending here or a rehearing
  petition, the Clerk's own letter and one the Clerk did not accept. Each is
  read as a phrase ("extension of time", "in response to … motion"), never a
  bare word, so a substantive letter that only mentions one — a court below
  that extended an injunction or granted a motion to dismiss as moot — is
  still taken. **Dated by the latest
  constituent**, the opposite of the opposition's call: these filings arrive
  independently across the life of the petition, so the earliest date would
  admit a later letter — a mootness suggestion, say — to a cell placed before
  it was written; the latest cannot, at the cost of a cell placed between two
  constituents reading neither. A constituent whose date does not parse dates
  the row by its fetch instead.

- **`questions-presented`** — derived from the `petition` text alone, never
  fetched and never derived from an `application`.

**Consolidated members read their merits filings off the lead docket.** When
the Court consolidates cases for briefing and argument it enters, on every
docket of the group, "Because the Court has consolidated these cases for
briefing and oral argument, future filings and activity in the cases will now
be reflected on the docket of No. 24-20." From then on the merits briefs and
replies are entered on the lead docket alone, and a member's own JSON never
shows them. So on a **member** — a docket whose entry names a number other
than its own `CaseNumber` — the fetch reads the lead's docket JSON as well (one
more paced GET through the same client and endpoint), and each of the four
merits kinds, and the United States' merits amicus brief, that the member's own
docket does not yield is taken from the lead's selection. The rules:

- **The lead is read off the entry**, not off the Granted & Noted list: the
  entry is on the payload already in hand, names the lead explicitly, and is
  entered the day the Court consolidates. The lead's own docket carries the same
  words naming itself, which is how it is told apart. One hop only.
- **Merits kinds only.** The member's petition, opposition and derived
  questions presented stay the member's own; so does any merits filing its own
  docket carries, which is kept over the lead's.
- **Only the member's own filings.** A lead carries the filings of every docket
  in the group, so the first petitioner's brief on it is often another
  docket's — and in a cross-positioned group, a party that is the member's
  *respondent*. A lead entry is the member's only where its "(as to No. …)"
  mark names the member's number, or, unmarked, where the filer it names is a
  party on the member's own side list (`Petitioner` for a petitioner-side kind,
  `Respondent` for a respondent-side one), compared on name tokens. An entry
  naming no filer ("Brief for the petitioner filed.") cannot be placed on a
  lead and is not borrowed; neither is anything when no entry is the member's.
  The United States' amicus brief names no party, so it is read as the
  group's unless the Clerk marks it "(as to No. …)" for other dockets only; a
  lead reads its own the same way, never a brief marked for a member alone.
- **Provenance stays honest.** A borrowed row is stored under the member's
  `case_id` with the lead's PDF URL and the lead entry's date, so the manifest
  says where the text came from and a moment cut places it by the day it reached
  the record.
- **Timing.** A lead filing is borrowed only if it is dated after the
  **member's** own grant (as well as the lead's), so a member consolidated into
  an already-briefed lead does not read, at its grant moment, advocacy filed
  before it had a merits stage. A member whose grant cannot be dated borrows
  nothing. A replay or moment cut then applies by entry date exactly as to the
  member's own documents.
- **Contact scrub.** The staged-text scrub runs over a borrowed document exactly
  as over the member's own, keyed on the **member's** counsel blocks — which is
  right for the member's own pro se filings, since those are now entered on the
  lead. The lead's party blocks are not compared at provisioning (it reads one
  case's snapshot), so a lead whose party side reads as self-represented lends
  nothing, and the run log says so. A self-filing amicus on the lead's `Other`
  list does not block it: the only amicus briefs selected are the United
  States' (`sg-invited-brief`, `merits-amicus-united-states`), which its own
  counsel files, and a Court-appointed amicus's
  (`merits-brief-appointed-amicus`), filed by the member of the bar the Court
  appointed.
- **A lead that does not serve** is warned into the run log and read as no lead:
  the member's own documents are stored without it.
- **The briefed date.** The member's own docket never carries its respondent's
  merits brief, so its `merits_brief_filed` stays null and the briefed merits
  moment does not open for it. The live poll reads the date off the lead
  instead: on a member with neither that column nor `merits_brief_on_lead` set
  and no merits judgment, it reads the lead's newest stored live snapshot (the
  lead is a corpus case in the same rotation, so this costs no request) and
  dates the first respondent brief the attribution reads as the member's, after
  both the member's grant and the lead's (`documents.member_respondent_brief_date`),
  into `merits_brief_on_lead`. A lead the corpus does not hold dates nothing. A self-represented party on the lead does not refuse
  it, since a date carries no contact details. The member's briefed moment
  opens on the column at the member's next poll, exactly as on
  `merits_brief_filed` (the member's own date wins where it has one).

The **lead's own** selection reads the same attribution the other way round. A
lead docket — one whose consolidation entry names its own number — carries
every member's merits filings as well as its own, so a first match there can
store a member's brief as the lead's. Its merits kinds therefore prefer an entry
attributed to the lead (an "(as to No. …)" mark naming it, or a filer on its own
side list), fall back to any entry not marked for other dockets alone (most
often an unmarked "Brief for the petitioner"), and never take one the Clerk
marked for other dockets alone. Its cert-stage kinds are its own
docket's, as on any other.
**Implemented:** each lane fetches at the moment it queues prediction, which is
not the same moment for both. On a cert docket that is the **distribution
transition** (the
record-complete moment, and near filing time — links are a rolling ~5-Term
window upstream); a gate-deferred petition's transition fetches nothing, and
the selection sweep provisions its documents if it is ever latched. That sweep
is the lane a **merits** filing arrives on: the distribution transition
is a cert-stage trigger and a granted docket stops distributing, so the four
merits kinds are fetched when the sweep re-provisions a case carrying an open
merits event, never at the trigger that first filled its cert documents. A
granted, briefed case whose merits documents were never fetched — whatever the
state of its events — is also reached by `document-backfill`'s merits arm, the
maintenance pass that applies the current selector to the cases already past
their trigger ([data-pipeline.md](data-pipeline.md)), and a polled one by the
*Document freshness* pass below, which brings any predict-relevant docket's
stored set up to the filings it carries, merits ones included. An
application docket is never distributed for conference, so its lane fetches on
**any change while the application is still pending, in scope, and substantive**
— the application rotation's own queue condition. Text is extracted with pypdf (born-digital filings under the
e-filing mandate; a scanned paper filing degrades to empty text), capped at
`live.document_text_cap` per document (one cap per row, so a separately linked
appendix, a reply or the invited brief each has its own and none is cut for
another's length), and stored as the case's document row in
the access-gated corpus — the per-case content store under the corpus split, the
blob's `documents` table on a self-contained one — never the git ledger.
`provision-snapshot` materializes it
into the cell's gitignored `record/documents/` with a `documents.json`
manifest, and the predict prompt points agents at it. Each manifest row carries
a one-sentence `kind_description` saying what the file is and how it was cut, so
a kind the prompt does not name yet still describes itself.

**Document freshness.** The triggers above fire on a *transition*, so on their
own they freeze a case's stored set at whatever its docket carried that day: an
opposition, a cert reply, the Solicitor General's brief, a respondent's brief
lost at the first fetch, or an application's response, docketed after it,
reaches the corpus only if a later trigger happens to fire, and the cell then
stages a current snapshot beside a stale document set. So every live cycle ends
with a freshness pass (`live.refresh_stale_documents`) over the cases both
rotations just polled, and the undecided predict-relevant cases they did not:

- **Population.** A polled case that is predict-relevant — queued for
  prediction or salience-selected, the document back-fill's own predicate — and
  was not provisioned on this poll's trigger. The poll has just read its docket,
  so the selection over it is current and costs no request. Behind those, up to
  `live.document_freshness_carryover_rows` undecided predict-relevant cases the
  cycle did not poll (`corpus.freshness_carryover_rows`), selected from their
  stored live payload, the docket their last poll read: two content-store reads
  each and no upstream request.
- **Test.** The case is stale where its stored set does not hold every link the
  selection names (`documents.unheld_document_kinds`): a kind absent, a kind at
  another link, or a combined row — the opposition, the cert-stage replies,
  the supplemental briefs, the party letters — whose set of filings differs from the selected set. A
  kind held in `provision.WITHHELD_KINDS` is owed here like any other, since
  storing it ahead of the re-bless that stages it is the point; the bound below
  is what keeps it from costing a cell anything. That is exactly the test the fetch skips a filing on, so a
  stale case is one the fetch will download for, and a held case costs nothing
  but the content-store read.
- **Fetch.** Through the poller's own `provision_documents` — the same
  selection, idempotent per kind and URL, the same consolidation-lead GET for a
  member. An unchanged link is never re-downloaded, so a row stored under an
  older cut keeps it until the re-cut pass reaches it (*Contract for the re-cut
  pass*).
  A consolidated member's own docket is what the test reads, so a merits filing
  entered on its lead alone is not seen as owed here; the selection sweep, which
  re-provisions a case while a merits event is open, and the back-fill's merits
  arm remain its routes.
- **Bound.** Moved dockets first, then the cases owing what an earlier fetch
  missed, and behind every one of those the cases owing only withheld kinds, so
  a cell-facing filing never waits on a store-only one; at most `live.document_freshness_per_run` cases a cycle, and last in
  the cycle, on what the polls, the outcome convergence and the selection sweep
  left of the soft deadline. A case past the cap or the deadline is owed again
  the next cycle, from its stored payload where that cycle does not poll it,
  because the test reads state rather than change; the ledger names the
  deferred cases. A link upstream does not serve keeps its case stale and is
  retried each cycle, behind every polled case, and the unchanged cases are taken in an order
  that rotates daily, so a run of such cases cannot hold the cap ahead of the
  same healthy ones every cycle — the ledger's `unwritten` count is those
  cases, refreshed and still storing nothing. The `Document freshness:` line in
  the run log carries the counts. The pass is failure-isolated as the outcome
  convergence is: a case whose fetch raises is counted `failed`, and a pass that
  raises as a whole records `error=<type>` and costs the window nothing it had
  already polled.
- **Cost of the check.** No upstream request. For a polled case, links only:
  the content store's document manifest, one read per candidate, never a
  document body. A case the cycle did not poll adds one more, its stored live
  payload, and is passed over where that read fails or holds a kind at a link
  its payload does not select, since that payload may be older than the
  stored set and its next poll settles which is current.
- **Cutoff.** Freshness changes when a filing is *stored*, never where a cell is
  *placed*. Each row keeps its proceedings entry's own date, and provisioning
  keeps a document only where that date falls strictly before the cell's cutoff
  (`provision.documents_before`), in either mode — so a filing stored weeks
  after it was docketed reaches exactly the cells placed after its docketing,
  forward or replay. The opposition row, which combines every respondent's
  brief, is cut brief by brief, each placed by its own docket date, so a cell
  placed between two respondents' briefs reads only the earlier one, and the
  cert-reply row is cut reply by reply the same way, as the
  brief-in-support row is brief by brief; the
  supplemental-brief and party-letter rows are dated by their latest
  constituent and placed whole. One residual is stated where the cut is made,
  and freshness makes it more reachable.
  **Supersession**: a kind is one row, so a filing re-posted at a new link
  replaces the stored row under its own later date, and a cell placed between
  the two loses that kind rather than reading the earlier version.
- **Writer.** It runs inside `run-pull`'s live job, the corpus writer that
  already provisions on the triggers; nothing new holds a credential, and no
  cell or dev checkout fetches.

**Argument transcripts.** The oral argument transcript is the one stored
document no docket entry links. The Court posts it the day the case is argued,
on one page per October Term
(`supremecourt.gov/oral_arguments/argument_transcript/<year>`), each row a docket
number linking the transcript PDF beside the date it was argued
(`supremecourt.parse_transcript_listing`). The live cycle reads it in its own
pass, after document freshness (`live.fetch_argument_transcripts`):

- **List.** Two paced GETs a cycle, more while the sittings back-fill below is
  owed: the Term today falls in and the one before it, so the spring sittings
  survive the October roll and the last Term is back-filled. A row is kept only where the link text is a Term-form docket
  number and the link resolves to the Court's own host; an application argued
  on the interim docket has no merits stage, and a row whose date cannot be read
  is left out. A docket listed twice in one Term keeps its later row.
- **Match.** Each row is matched to a corpus case by its docket number. A case
  with `argument_transcript_at` latched is held, without a store read outside
  the cut check under *Latch* below; any other
  case owes the transcript unless its stored `argument-transcript` row already
  holds the listed link. A consolidated member the list does not name gets nothing: the list names
  the docket the argument was heard under.
- **Fetch and store.** Newest argument first, at most
  `live.argument_transcripts_per_run` a cycle and within the soft deadline. The
  text is read up to ten times the cap, which is the whole of any transcript,
  and then cleaned (`documents.extract_transcript_text`): the margin line
  numbers, page numbers, running headers and footers, and the word index after
  the reporter's closing line are dropped. Measured on the OT2025 *Sripetch v.
  SEC* transcript (97 pages), that takes the text from 219,076 characters to
  79,488. The cleaned text is kept up to twice `document_text_cap`
  (`documents.text_cap_for_kind`), because a transcript has no part a cut can
  spare: the rebuttal closes it, so a head cut at the document cap drops the
  rebuttal from the long arguments, the consolidated and divided ones. A
  189-page transcript cleans to 154,452 characters, so twice the cap is about
  360 pages; one longer still is head-cut there and flagged. The row is stored
  under the argument day, which is what places it against a cell's cutoff.
- **Latch.** A transcript that carries text latches its argument day into
  `argument_transcript_at`, fill-in. A latched case keeps the transcript whose
  date opened the moment: a reargument's later transcript, or a whole one
  re-posted at a new link, is not taken. The one exception is a stored
  transcript cut short of the transcript's cap, a `truncated` row whose
  stored text is fewer bytes than twice `document_text_cap`: it is fetched again, from the link the list
  names today (the Court re-posts a transcript at a new link), where the list gives the latched argument day. The check reads
  the case's document manifest and is made only within
  `live.TRANSCRIPT_CUT_RECHECK_DAYS` (60) of the argument, the period the
  post-argument cells are forecast in. It converges once a fetch stores, since
  the row comes back whole or cut at the cap. A fetch that would keep no more
  text than the stored row (an error page, a link not served) writes nothing,
  is counted unavailable or failed, and is asked again each cycle inside the
  window. The latched date opens the merits
  post-argument moment (`evt-argument-judgment`) at the case's next poll, behind
  the briefed moment's guards: a merits proceeding, no judgment, the grant
  moment still open.
- **The poll that opens it.** The pass runs last in a cycle, and a granted
  docket rotates on Term and staleness, so nothing about an argument brings its
  next poll forward. Each cycle therefore leads the petition rotation, ahead of
  the order-named rows, with the dockets argued in the last
  `live.transcript_lead_days` days whose transcript is stored and whose moment
  is not open (`corpus.transcript_owed_rows`): the cycle after the one that
  stored a transcript polls its case and mints the moment, about two hours
  later on the live cadence. The read applies the mint's guards as the stored
  row states them (the grant moment open, no judgment or recorded termination,
  and not excluded from prediction, since the poll reads no open event on an
  excluded row), so one poll clears a row and a row no poll
  could mint for is never led. A row whose poll fails or goes unserved is led
  again each cycle, one slot of the cap, until a poll lands or the window
  closes; the window bounds that, and a row those guards misjudge.
  Newest argument first, inside `live.max_cases_per_run`, failure-isolated,
  and 0 disables it. A cycle that leads any prints a `Transcript-owed
  dockets:` ledger line (owed, led; `error=<type>` where the read raised).
- **Who reads it.** Only a cell of the post-argument moment
  (`provision.documents_for_moment`). The date rule keeps the transcript from a
  grant or briefed cell already, since both are cut before the argument; the
  kind rule keeps it from an uncut cell, which reads every stored document.
  The case-summary plan leaves it out of the record it digests and summarizes.
  Every argued case is stored, decided or not, because the transcript is a fact
  of the case and costs one download.
- **Sittings.** Each list also heads its rows by argument sitting
  ("Argument Session: <first day> - <last day>"), and the pass stores those
  headings in `argument_sittings` (`supremecourt.parse_argument_sittings`). The
  sitting is the Court's own grouping, which a reading of gaps between argument
  days does not reproduce: the Court widens a heading to take in a special
  session (OT2023's February sitting opens on its February 8 special session,
  OT2024's April sitting runs to its May 15 add-on). The two listed Terms'
  headings are re-read every cycle; an older Term's do not change, so the pass
  back-fills them one Term a cycle, newest first, down to OT2020, the
  per-opinion record's first Term (`live.SITTINGS_BACKFILL_FLOOR`). Only the
  headings are kept, never the older Term's transcripts. A Term whose list is
  not served or heads no sitting is counted unserved and passed over for the
  next older one in the same cycle, and asked again next cycle; a failed GET is
  counted as failed and ends the step for the cycle. So the step costs a paced
  GET a cycle, one more per unserved Term, while any Term from OT2020 lacks its
  sittings, and none once all hold them. It runs last and only with an
  estimated document's time left before the deadline.
  `fedcourts authorship-tally` reads them, and so would a post-argument merits
  cell's `record/authorship-tally.json`, which is held back from every cell
  until a re-bless.
- **Features.** `argument_features.parse_argument_features` reads a stored,
  cleaned transcript into per-Justice turn and word counts by advocate side.
  The side of each segment is read from its header ("ORAL ARGUMENT OF … ON
  BEHALF OF THE PETITIONERS", "… FOR THE UNITED STATES, AS AMICUS CURIAE,
  SUPPORTING THE RESPONDENT", "REBUTTAL ARGUMENT OF …"), and a Justice's turn
  counts toward the segment it falls in. Each side is keyed twice: by the
  advocate's role (petitioner, respondent, the United States or another amicus
  with the party it supported) and by the position argued, so a respondent
  "in support of the petitioner" counts toward the petitioner's position. A
  rebuttal is the petitioner's. Turns before the first header, in a segment
  whose header names no side, or under a Justice label the roster does not
  resolve are counted apart in the coverage, never spread over the sides.
  The headers do not separate everything. Consolidated and divided arguments
  are summed under their side, and only the segment list keeps each advocate
  and case number apart. "Supporting vacatur" is kept as neither party's. A
  Justice speaking to anyone but the advocate at the lectern still counts
  toward that advocate's side. Provisioning runs the parse over the copy it
  stages and writes it beside the transcript as
  `record/argument-features.json`, so a post-argument cell reads the counts of
  the text it was handed; `fedcourts argument-features` runs it on demand. A
  parse whose totals do not reconcile writes no file. A transcript longer than
  twice `document_text_cap` once cleaned is stored head-cut, without its
  rebuttal. On such a row the parse finds no closing line and says so.
- **Ledger.** The `Argument transcripts:` line carries listed, unmatched, held,
  owed, stored (empty among them), unavailable, failed, deferred, sittings,
  sittings back-filled (sittings stored, not Terms) and sittings unserved
  (Terms passed over) counts. The
  pass is failure-isolated as document freshness is.

One residual: a transcript stored with no text latches nothing, and the OCR
recovery pass does not cover this kind, so its case never opens the moment.
The Court posts its transcripts as born-digital PDFs, so this should not arise.

**The appendix-aware cut.** The `petition`, `application` and `appendix` rows
are not head-cut at the cap, because on a filing that carries an appendix a head
cut loses the wrong half: the cap lands inside the appendix, and everything
after its first long opinion — the short lower-court orders an application turns
on above all — is dropped. Those three kinds read every page and are cut so
that:

- **under the cap nothing is cut** — the text is every page joined, as the
  plain extractor joins them;
- **the filing's own body is never cut for its appendix** — the body (every page
  before the appendix starts: an `APPENDIX` divider, the appendix's own contents
  page or its first folio, read from the fourth page on and never on a contents
  page or on a page that prints a front-matter page number and no lettered
  appendix folio: a lower-case roman numeral up to ninety-nine on a line of its
  own, among the page's first two lines or as its last, which is how the
  filing's own table of appendices is numbered) is kept whole,
  and only the appendix pays for the
  overflow; a body that alone fills the cap is head-cut with the appendix;
- **every appendix item keeps its opening** — the appendix is split into its
  items (by its own index, matched to the folio each page prints; else by its
  "Appendix A/B/…" headings; else by a running header that changes and holds),
  each keeps about a page, and the rest goes to the **court decisions** —
  opinions, orders, judgments — before record material such as complaints and
  briefs. On a petition the decisions are completed in appendix order, the
  judgment under review first; on an application they are completed shortest
  first, so an order under review printed after a sixty-page opinion is kept
  whole;
- **every cut is stated in the text**, on its own line, as `[pipeline note: N
  characters of … omitted here, from part-way through PDF page X to …, to fit the
  150,000-character text cap]`, beside the row's `truncated: true`.

Where a filing runs past ten times the cap, reading stops there and a last
note names the pages never read. A page that fails to extract costs that page
alone. The cut applies to rows stored under it: fetching is idempotent per
kind and URL — the freshness pass included, which downloads only a link the
stored set lacks — so a petition or application already stored keeps its head
cut until its link changes or the dispatched re-cut pass reaches it (*Contract
for the re-cut pass*), and until then the corpus holds both vintages side by
side — which is why each kind's `kind_description` says a truncated row with no
cut note was cut at the cap from the end, and that a `[pipeline note:` line
naming PDF pages with little or no text layer marks unread pages, not a cut.

The OCR recovery pass keeps the plain head cut for the rows it recovers: the
appendix-aware cut reads every page, which on a scan means recognizing every
page, and a long scan would spend its whole document budget and be discarded on
every pass.

**The unread-run note.** A filing can be typeset in two passes: a text layer on
its cover, tables and appendix, and page images for the argument between them.
Its text clears every whole-document test, since the pages that did extract
carry the average, and the stored text keeps no page breaks to count blank
pages from afterwards. So the extractor marks the gap where it sees the pages.
A page is unread when its text layer holds under `THIN_PAGE_CHARS` (200)
characters, and a run is `UNREAD_RUN_PAGES` (3) or more unread pages in a row,
in a filing with a page at or over the floor. Every reader of a filing writes
one line at the head of each run: `[pipeline note: PDF pages X to Y have
little or no text layer; where they are page images, what they say is not in
this text]`. Whatever the run's pages do hold stays under the note. The line
tells a reader which pages may be missing, and it is what puts the row in the
OCR recovery class (*Contract for the recovery pass*). It is conditional on
purpose: the extractor sees a page's text and not its image, so three short
typeset pages in a row are marked as three scanned ones are, and only the
recovery's reading tells them apart. It is not a cut: the re-cut pass, a
combined row's `cut` reading, the appendix's page headings and the
questions-presented cutter all set it aside. One or two unread pages are a
divider or a signature page and are left unmarked; the count the run length
was sized on is in `docs/freeze-record.md`, under the `unread-page-runs`
boundary. A filing thin on every page gets no note, because the recovery class
takes it on its average. A note that takes a filing over the cap is cut with
it like any other text. The parsers of the Court's own orders, opinions and
transcripts read pages only and write no note.

**The combined-row cut.** A combined row of more than one selected filing (the
opposition, the cert-stage replies, the supplemental briefs, the party
letters) shares one cap, and a
cut over the joined text in docket order would spend it first-come: the first
respondent's bound appendix kept, the second respondent's argument never
reached. Each filing is read as the appendix-aware cut reads it, every page up
to ten times the cap, and the row is cut filing by filing:

- **under the cap nothing is cut**: every filing's pages joined under its
  `=== <docket entry> ===` header;
- **every filing's own text comes before any appendix**: each filing is split
  where its bound appendix starts, read as above. Where the filings' own texts
  fit together, each is kept whole and the appendices share what is left; where
  they do not, every appendix is left out and the filings share the cap;
- **a share is even, not first-come**: a filing shorter than its even share
  keeps all of it and passes the rest on, so a short letter is never cut for a
  long brief filed before it;
- **every cut is stated inside the filing it falls in**, in the same
  `[pipeline note: …]` form, including an appendix left out whole and the pages
  never read past the ceiling.

A cap too small to give every filing about a printed page takes the plain head
cut over the joined text instead, with one note at its end. A group of one
selected filing is stored raw under the plain head cut, which already keeps its
own text ahead of its appendix; a group of two or more of which one was fetched
is cut by the rule above, as one filing under its header. Each combined kind's
`kind_description` says how its row is cut. Like the appendix-aware cut, this one applies to
rows stored under it: a combined row is re-fetched only when its set of links
changes, so a row stored before keeps its docket-order cut until then.

That staged copy is where the **contact-detail scrub** applies, and it applies
to the copy alone: the source PDF and the stored row keep the filing as filed.
A cell's prose lands in the public ledger, so the text it reads is a
republication surface as well as an input — and where the provisioned snapshot
serves a counsel block on either party side, petitioner or respondent, naming
nobody but the party to write to, the caption and signature block of what that
party filed are an individual's own. The docket JSON never says "pro se", so
the reading is upstream's own, in three arms, all of them read off a **served** block: a self-represented party
listed as its own attorney (compared on first and last name after a leading
"In re", "In the Matter of" or "Ex parte" caption is cut, since the two fields
disagree on the middle constantly; a title or honorific — "Professor", "Hon.",
"Dr.", "(Ret.)", "Esq." — is read through, and a `PartyName` naming several
people jointly, or a name followed by a comma-separated description
(", APC"), matches where the attorney is any one of the people it names), a block naming
no attorney at all,
and a prisoner register number on the block — the incarcerated filer, whose own
address a filing carries most reliably. The arms are the same on either side,
and any one qualifying block is enough, so a docket carrying a represented
co-petitioner beside a self-represented one is scrubbed, and so is a counselled
petition answered by a respondent filing in person. The `Other` list — amici
and other non-party filers — is read too, on the first two arms only: an
amicus served as its own attorney (in practice individual lawyers, law
professors and retired judges) or with no attorney named. The comparison is
the party sides' own, so a self-filing amicus served as "Professor …",
"Hon. … (Ret.)" or "… and …" with the bare name as `Attorney` reads as
self-represented. Each person a joinder names is compared on their own, and
no added reading joins the first name of one to the surname of another (the
as-served reduction is kept, so the change only widens), and a title is cut only as a whole
leading word ahead of a name, so an organisation served beside the attorney
("Professor … and … Law Center") qualifies through the person it names and an
organisation named for someone else ("Family Policy Foundation and The
Hartwell Center", against "Walter Hartwell") does not. On the pulled blob no organisation's block
qualifies on its own, since every one names a person as `Attorney`. The register-number
arm is not asked there, because `PrisonerId` on an `Other` block is not a
register number: on the pulled blob at pull stamp `2026-09-29` every populated
value on that list is an address-shaped string or a phrase on an organisation
served with separate counsel, which the arm would read as an incarcerated
filer. The residual is a represented amicus block that did carry a real
register number (none on that blob): it would stay as served, where a
party-side one is withheld whatever its `Attorney` says. A docket whose only
qualifying block is an amicus's gets the **value pass alone** (below): no
amicus's own brief is staged — the only amicus kinds selected are the United
States' briefs and a Court-appointed amicus's, each filed by counsel — so what is staged there is counsel's
filings, and the shape pass would cost their text its misreads of legal prose —
a case name led by a street number, a regulation number in telephone shape —
where the staged filers are represented. The premise is about amici, whose
own briefs are never staged; a self-represented non-amicus `Other` filer (an
intervenor, say) whose own opposition is staged would get the value pass alone
too, so a detail of theirs spelled otherwise than the docket serves it would
stay (none on the pulled blob). Where no amicus value clears its
floor, nothing runs and the documents are staged as filed. On a docket read as
self-represented on a party side, every
document staged has its emails, telephone numbers, post-office boxes and
street addresses replaced by the fixed token `[contact detail withheld]`, which
keeps the document's structure and tells a reader that something was withheld
rather than that a line is missing. It runs as two passes. The **shape** pass
matches what a contact detail looks like, including the spellings a scan's text
layer leaves: an email address with a blank beside the `@` or a dot, a
letter-spaced local part, `(at)`, a blank inside a domain label, or a domain
whose dot was dropped or read as a comma, a hyphen or (set hard between its
labels) a colon; an email address whose `@` the scan lost, in two readings
that need no sign: one set hard against a mail provider's domain anywhere in
the text (`jdoeOgmail.com`, `jdoegmailcom`: the provider is one of a closed
list, its top-level label `com` or `net`, the run before it two to sixty-four
address characters that do not end on a dot or sit behind an `@` or a slash,
and a domain with a slash or an `@` behind it is left, so a web address on
the provider's domain is left), and one word alone
on its line ending on `com`, `net` or `org` where the nearest line above it,
past no more than four lines that are blank or hold only marks (three at
most), is withheld whole: nothing on it but withheld details, blanks and
commas, behind at most a contact label such as `Tel.` or `Phone:` (a caption
or signature block sets the email under the address and the telephone
number; the word is nine or more address characters, with a dot before the
label, or twelve or more, or holding a digit, and a web address set the same
way goes with it unless it opens on `www` or a URL's scheme); a telephone number whose opening parenthesis was dropped or
read as a bracket, bar or letter, with blanks around its separators, a letter
read for a digit (`O` for zero, `l` for one) but never opening inside a word,
or the blank-separated spelling after a telephone label on the same line,
anywhere in the text; a post-office box with a comma or dash for a dot, a zero
for the `O`, the words spelled out, or a bare `Box` and number, or the three
initials in capitals (`POB`, or each with its dot and an optional blank,
`P. O. B.`; never with a comma, a dash or a blank alone between or after
them, and never plain with a dot after, which ends a sentence), the box always
carrying a digit; and a street address with a letter glued to its house number
or with the lower-case connectors (`de`, `la`, `del`) a street name carries. A
street line ending on `Dr`, `Ct` or `Pl` is read as an address only where a
"City, State ZIP" line sits directly below it (or below a unit line under
it), since on their own those words are far more often a doctor, the court and a plaintiff; and the "City, State
ZIP" line directly below any line holding a withheld street address or box,
the docket's own address value included, is withheld with it, as a placeholder
of its own, whatever that line goes on to behind the address (a scan's stray
characters, a unit in a word the unit list lacks, the rest of a sentence) — a
court or clerk street address takes its city line with it too. Where the block
sets its unit on a line of its own between the two (`Suite 12`), the unit line
is withheld with the city line. A double-spaced filing sets blank lines
between the lines of its block, so the city line (and a unit line) is read
past one or two blank lines, and no further: a line of anything else between
the two, or a third blank line, ends the block, and a unit line reading
`No. 12` is one only with no blank line on either side of it, since a
caption's docket number is set that way. Where the address is written on one
line, the rest of it behind the withheld street address or box is withheld in
the same placeholder: an optional unit (a unit word and its designator, any
one word with a designator carrying a digit such as `Lot 52`, `#` and a
designator, a numbered floor, or a named postal station), then the city, state and ZIP code, with a
compass quadrant and punctuation read between. That tail can end
mid-sentence, so its state is a postal code, initials or a name and never any
two capitals, its `+4` is set off by a hyphen (or the mark a scan reads one
as) or by a dot with no blank beside it, and what follows the ZIP code on the
line is left. Where the line below a line holding a withheld street address
or box (directly, or past the same one or two blank lines) opens on other
text and ends on a city, a state and a ZIP code (with only the stray marks a
city line may carry behind it), they are withheld from the city to the ZIP
code: a service list set in two columns is read across
them, so a filer's city line sits behind the other column's words, and an
address that wraps sets its suite on the line with its city. That reading is
as narrow as the one-line tail's (a postal code, initials or a name for the
state), the city is the words set directly before the state, four at most
and the first of them capitalised, so up to three of the other column's words
can go with it where no comma or other separating mark stands between the two
(a dot, an apostrophe or a hyphen inside a word does not count); a city, a
state and a ZIP code set earlier on such a line (the other column's own city
line) are withheld too, as a placeholder of their own, a state and a ZIP code
left earlier on it behind a city that reading does not take (one in lower
case) are withheld on their own, and a unit that is all the line holds before
the city is withheld with it. A line that goes on in words past its last ZIP code is left whole.
The city line's state is read as a two-letter
code, as initials or spelled out, and the line is read with what a scan or a
filer's typing adds to it: one or two marks before the city, a comma, a dot
or both between the state and the ZIP code, a `+4` whose hyphen has a blank
on either side of it or is read as an apostrophe, an asterisk or a dot, and
up to three stray marks after the ZIP code. A street name's apostrophe is read straight or
typographic (`O’Malley’s Way`), by the shape pass and the detector alike.
No shape-pass match takes a line break. Two shapes are read on their own on
the document's **opening** alone (its first 6,000 characters, which hold the
cover page a self-represented caption sets its details on), because further in
the same shape is mostly something else: a blank-separated telephone number
alone on its line (an OCR'd index column further in) and a street address set
in capitals (a heading further in). Further in, a street address in capitals
is read only as the first line of a mailing block, with a "City, State ZIP"
line directly below it or below a unit line under it, which is how a letter
reproduced in an appendix sets its addressee's block. The **value** pass looks for the
`Email`, `Phone` and `Address` strings on every served block of each side read
as self-represented (the filer's own, and any co-party counsel's on that side
— never a side whose blocks all name counsel; on the `Other` list, the
qualifying blocks' alone, since amici are not co-parties), however the scan spaced or
line-broke them, and puts back every line break it consumed; it runs only
where the docket serves a value specific enough to key on (an email with its
`@`, a telephone number of ten or more digits, an address with a digit and
eight or more significant characters). An address value's street type is read
in either spelling (`Drive` or `Dr`, `Avenue` or `Ave`), since the docket and
the filing it copies need not abbreviate alike, and a value that opens on a box
is read under the box's three initials too (`POB 4417` for the docket's
`P.O. Box 4417`), plain or dotted and in either case, by the box's own number
where that has four or more letters and digits. An email value is also read
where the scan set a blank for its `@` (`jdoe example.com` for the docket's
`jdoe@example.com`): the local part, one to three blanks where the `@` was,
then the domain with a dot or a comma set hard between each two of its labels
(or a dot behind one blank), and only for a value of eight or more letters and
digits with two or more before the `@` and a dotted domain. That reading is a
pattern of its own beside the value's, so it takes nothing from it. The shape
pass reads no such spelling, since a word and a dotted word side by side is
prose as often as an address. Both passes are matched against the
original text and overlapping matches are withheld as one span, so adding a
pass can only widen what is withheld. Where the shape pass ran, the scrubbed
text is then read once more by a **residual detector**: looser shapes over the
document's opening (its first 6,000 characters) and its closing (as many at
the end, where the signature block and a bundled proof of service sit) — a
telephone number in any 3-3-4 grouping of blanks, dots, hyphens or a slash, a
street address opening its line with lower-case name words, a street line
ending on `Dr`, `Ct` or `Pl` with a "City, State ZIP" line directly below it,
a line holding a state (a postal code, initials or a name) and a ZIP code
below a line holding a placeholder within 120 characters of its end (or below
a unit line under one), directly or past one
or two blank lines of the scrubbed text, that the scrub's own city-line shape
does not read, a state and a ZIP code after a placeholder on the same line
(the rest of an address written on one line, whichever detail the placeholder
stands for; a state continuing a dotted abbreviation, as in a code section, is
not one),
`box` and a number in any case, a box's three initials and a number in any
case (with blanks or marks between the initials, and a mark, a dash or `No.`
before the number), an `@` set hard against letters, and an address whose `@`
is a blank where the text labels it (`Email` or `E-mail`, with `address` after
either or not, and a colon, then a word, one to three blanks and a dotted
domain on a top-level label the email shapes read, never one opening on
`www.`). It withholds nothing, since
its shapes would cost legal text, but a document it finds anything on is
recorded as **not** scrubbed. A clean reading is a claim about those two
stretches alone, where the shape pass ran: the middle of a document is not
read, and a document scrubbed by the value pass alone (an amicus-only docket)
reads `contact_scrubbed: true` with no residual check run. The manifest entry
carries what happened: `contact_scrubbed`, whether the scrub ran over this
document's staged text and, where the shape pass ran, the residual detector came
back clean; `contact_replacements`, how many it withheld — so `true, 0`
(scrubbed, nothing found) stays distinguishable from `false, 0` (a represented
docket's text, or the text of an amicus-only docket whose amici serve no value
specific enough to key on, untouched — the run log says `not run` for the
latter); `contact_residuals`, how many contact-shaped matches the detector
still found (non-zero only beside `false`, and named in the run log); and
`contact_scrub_passes`, which passes ran (`["value", "shape"]`, `["shape"]`,
`["value"]` on an amicus-only docket, or `[]` where the scrub did not run), so
a shape-only or value-only scrub is not read as the complete one. A filing by
the other side's counsel on a docket read as self-represented on a party side
is
scrubbed with the rest, since the reading is the docket's and taken once:
the cost is a firm's switchboard number a cell had no use for.

**A payload serving no block on a side is unknown on that side, not
unrepresented**, and is left alone. Nor does a served block read as naming
no attorney where upstream simply has not filled the field: no served block on
either side leaves `Attorney` blank (none of the 3,474 petitioner- and
respondent-side blocks across the 3,073 snapshots the pulled blob itself holds,
at pull stamp `2026-09-29`, newest snapshot `2026-07-13`) — so a docket
awaiting its opposition is not scrubbed on that account. The snapshots key space holds two payload shapes, and the
other one — a CourtListener REST docket, which carries no counsel blocks
anywhere — names nobody because it has nowhere to. Reading that as
self-representation would scrub on the strength of a payload shape rather than
of a fact about the docket, and over the stored payloads in the corpus it would
take 2,012 of 2,925 cases rather than 654 (pull stamp `2026-09-29`). So the scrub fires on evidence rather
than on the absence of it, and a docket whose counsel the corpus does not carry
stages its text as filed.

**One absence is evidence: the Court withholding the petitioner's block.**
The Court's own docket JSON (it carries `ProceedingsandOrder`) that carries the
respondent side's counsel key — `Respondent` or its `AttorneyHeaderRespondent`
heading, tested by presence rather than by a populated list, so the reading
errs toward scrubbing — and **no** `Petitioner` key at all is how
the Court serves a pseudonymous self-represented petitioner: the block that
would name the filer as its own attorney is left off, and the rest of the
docket is served as usual. That docket reads self-represented on the petitioner
side. With no petitioner block served there is no value to key on, so the staged
documents get the shape pass alone and the staged snapshot has no petitioner
block to withhold; the respondent's counsel block stays as served. A
`Petitioner` key served empty is not this case, and a CourtListener REST docket
never is, since it carries no `ProceedingsandOrder`. A Court docket carrying
neither side's counsel key — a pseudonymous filer's docket before the
respondent appears — is not read so either, and stages its text as filed: a
known residual, since nothing on that payload tells a withheld block from a
docket the Court has not yet populated. What the scrub
reads is **representation**, which is a different fact from the **fee** class
the salience gate excludes at tier 0 ([salience.md](salience.md)) — that one is
read off the docket serial, this one off the counsel blocks — so a paid docket
can be self-represented, and the interim, replay and evaluate lanes sit outside
that gate entirely.

**What the scrub does not reach**, named so the section is not read as a covered
surface. No pattern's match spans a newline (the `Dr`/`Ct`/`Pl` street shape
and a capitals street past the opening look past one or two, to a unit line
and the city line below, but stop at them) — that is what makes the structural claim
above true rather than aspirational, and it costs a detail the extractor broke
across two lines. The blank-separated telephone spelling (`202 555 0147`) is
deliberately not read at all: an appendix index and an OCR'd column emit exactly
that shape, and the scrubbed population is disproportionately the scanned one,
so reading it would delete legal text from the cells the scrub exists for. Nor
are a box spelled out in full, a box's initials in lower case, set apart by a
comma, a dash or a blank alone, or with `No.` or a dash before the number
(each of which the residual detector counts on the opening and closing), a number written with a slash or with no
separators, a street line ending on `Dr`, `Ct` or `Pl` with no "City, State
ZIP" line directly below it or below a unit line under it, a city/state/ZIP
line under anything but a withheld street address or box (or under one on a docket the value pass alone scrubs) —
that shape is also how the Court's own address line is set — a city line more
than two blank lines below a withheld street address or box, a city line below
a withheld one whose spelling the city-line shapes do not read (a word after
its ZIP code or a city in lower case, which the residual detector counts on
the opening and closing, as it does a `+4` set off by a blank alone; what
stands before a city withheld at the end of its line (a suite or box number
that wrapped onto it, a city in lower case whose state and ZIP code went) and
a city and ZIP code ending such a line where the state is two capitals that
are no postal code, none of which the detector counts; a state code in lower
case, which it does not count either), the city, state and ZIP code behind a
withheld detail on the same line where words stand between the two, the city
is in lower case, or the detail is a telephone number or an email (the
detector counts each on the opening and closing, within 80 characters of the
placeholder), a one-line address whose street is set in capitals past the
opening (counted as a street where it opens its line on the closing), one
whose street ends on `Dr`, `Ct` or `Pl`, whose state is two capitals that are
no postal code or a code in lower case, or whose ZIP code the line break took,
a street line ending on `Dr`, `Ct` or `Pl` with anything but punctuation
between it and its line's end, a unit in a word the unit list lacks left
beside a withheld street with the city on the line below,
an email whose `@` the scan dropped with no blank left, set as a line break,
more than three blanks or another mark, or spelled `at`, where it is neither
set hard against a listed mail provider's domain nor alone on its line under
a line withheld whole, and any one-line tail on a docket the value pass alone scrubs
(none of which the detector counts), an email whose `@` is a blank where the
docket serves no such value, the value is below the blank reading's floor or
a blank follows the mark between its domain's labels (counted on the opening
and closing behind an email label and its colon alone), or an incarcerated filer's register number beside an
institution name, which has no shape at all.

**The staged snapshot gets the same withholding, by key rather than by shape.**
`record/snapshots/<date>.json` is the upstream payload, whose counsel blocks
carry `Address` / `City` / `Zip` / `Phone` / `Email` / `PrisonerId` as labelled
keys — on a self-represented docket the filer's own details in a more quotable
form than any signature block. On such a docket, every block on either party
side or the `Other` list that the trigger reads as naming nobody but its filer
— on a party side a block carrying a register number included, whatever its
`Attorney` says, so a counselled incarcerated party's block loses its
counsel's professional details — has each
populated `Address`, `City`, `Zip`, `Phone`, `Email` and `Title` (free text
nothing reads, which upstream sometimes fills with an inmate number) replaced
by `[contact detail withheld]`, and
a populated `PrisonerId` replaced by `[register number withheld]`: the number is
the personal datum, its presence is upstream's marker for an incarcerated filer,
which the trigger's third arm reads and a cell may reason from, so the marker
keeps the presence. On a qualifying `Other` block, where the key holds no
register number, a populated `PrisonerId` is withheld with
`[contact detail withheld]` instead. `PartyName`, `Attorney`, `State` and
every other block — a represented party's counsel on either side, a
represented amicus — stay as served, and an empty key stays empty. The copy is built beside the payload rather than in
place of it, so the cell context, the trigger and the document scrub all read
the payload as served; nothing scored or analytic reads the withheld keys (a
test pins both halves: no module outside the scrub names them as literals or
imports its key list, and every row, band, context and gate derived from a
scrubbed payload equals the one from the original). The provisioning step echoes the counts, never a value:
`snapshot contact scrub: N value(s) withheld on M petitioner-side block(s)`,
with `respondent-side`, `amicus-side` or a `/`-joined list such as
`petitioner/respondent-side` naming the lists read as self-represented (the
`Other` list is named `amicus`); the document scrub's line names them the same
way (`no attorney named for the petitioner`, `the respondent`, `the amicus`, or
`the petitioner/respondent`), with `passes: value` on an amicus-only docket.
Both files are gitignored, and no predict or evaluate cell uploads `record/`,
so what can reach public git from a cell is what its prose quotes, which is the
exposure [data-sources.md](data-sources.md) already names. The case-summary
lane's one-day `summary-stage` artifact does carry both staged files, scrubbed
as above, less any document the residual detector still reads a match on
([case-summaries.md](case-summaries.md)). The scrub narrows what
reaches the ledger; it does not make a filing anonymous, and a cell with
retrieval rights can reach the same PDF and docket JSON upstream whatever was
withheld from its copy.

A cell can route around
an empty extraction — the prompt has it read the document as
content-unavailable rather than absent — but nothing in the fetch path repairs
one, so its size is a measured number rather than an impression: `fedcourts
corpus-info --text-coverage` counts the stored documents whose text is empty
or whitespace-only under the same predicate provisioning stamps as
`empty_text`, split on the salience gate's paid modern-cert segment, and names
whether the blob or the per-case content store served the reads, since a
blob-only read of a split corpus undercounts. The counts stay per kind because
the causes differ: an empty petition or brief in opposition is usually the scan; a
near-zero count on any of the four merits kinds, or on the United States'
merits amicus brief, is the shape of the granted slice, since nothing selects
them before a grant, rather than a coverage gap
(and the two reply rows are narrower again, bounded by the granted cases whose
docket carries a reply at all); the `appendix`, `cert-reply` and
`sg-invited-brief` counts are bounded the same way, by the dockets that post a
separate appendix, carry a cert-stage reply, or were answered after a call for
the Solicitor General's views; the `brief-in-support`, `supplemental-brief`
and `party-letter` counts by the dockets that carry one; and an empty
derived questions-presented row is as likely to be a capture the deriver would
not vouch for. And the command reports the **absent** petition
beside the empty one, because that is the larger failure and a different
repair: a document never fetched has nothing to re-extract, so an empty-text
share read on its own would size the smaller of the two problems. That absent
population is enumerated over the queued rows, not only counted: a petition can
be missing by several routes — a case that reached the queue without its
documents ever being provisioned, a fetch that failed, a link upstream no
longer serves — and only the case ids let a given case be assigned to one. The
queued gap is **keyed on the docket form's own primary document** and reported
as two counts with two ledgers, each against its own form's denominator: a
cert-form row against its `petition`, an
application-form row against its `application`. Neither is a floor — an
application docket that holds its application is as complete as a cert docket
that holds its petition — so the second count drains as the documents store
rather than standing forever as a structural exclusion, which is exactly why it
needs a denominator: a gap that drains says nothing without the population it
drains from. The wide `distributed`
stock stays petition-keyed and unfiltered, matching what it is. On the fetch
side the routes are recorded as they happen —
`documents.document_fetch_losses` counts what each pass lost, by reason — three
of them per document (a transport failure, a link the upstream did not serve, a
link that is not HTTPS on the Court's own host) and two per case (an opposition
whose every brief failed, and an opposition only *some* of whose briefs did) —
and each one is warned into the run log, so those causes stop leaving the same
trace, which is none. `off-host` is the one per-document reason that is not an upstream failing
to serve and is not repaired by re-attempting it; where it is the failure that
emptied or shortened an opposition, the case-level reason beside it inherits
that irreparability. `bio-partial` is the reason whose case still ends the pass
holding a `brief-in-opposition` row: some of a multi-respondent case's
selected opposition briefs fetched and some did not, so the
row exists and carries less than the docket's opposition, where `bio-empty`
writes no row this pass at all. It is counted at the outcome grain
because the per-document reason that shortened the row cannot say a row was
stored anyway, and it wants a maintainer's reading for the same
reason the back-fill gap class does: the short set heals only at the case's
**next provisioning fetch**, and the triggers for one are finite. Provisioning
fires on a distribution transition — a fresh distribution or a relist — and in
the cycle-end salience sweep while some enabled predictor is still owed a cell
on the case; the stored key records the briefs actually fetched, so it never
matches the selected set and the next such fetch re-tries the missing brief. A
case that takes no further transition and owes no further cell keeps the short
row, and `brief-in-opposition` is not a back-fill gap kind, so the repair pass
reaches it only incidentally — when the case is a candidate for some other
missing kind and the apply runs the whole selector over its payload.
**Every request the fetching client
makes is HTTPS on a supremecourt.gov host, and it enforces that rather than
assuming it**: a `DocumentUrl` is upstream text lifted verbatim out of docket
JSON and a `Location` header is upstream text too, so the client checks the URL
a fetch starts at, then walks any redirect chain hop by hop, refusing the first
one that leaves the host **before** making that request. Checking after httpx
had followed the chain would be too late — the bytes a document fetch returns
are stored and read by a cell as evidence, and the politeness pacing and the 403
retry posture are keyed to the intended host — so a single occurrence is worth a
maintainer's reading. (The reachability probe below keeps its own client, which
follows a redirect wherever it leads: it builds its own URLs and writes nothing
to the corpus, so where a body came from cannot enter the record.) A sixth
reason sits one step earlier and is the one loss those five cannot see:
`not-selected`, recorded per case where the docket JSON nominated no document,
so the class an upstream that publishes no PDF (a Rule 34.6 paper
filing) and a selector with no arm for the filing type both land in is counted
rather than silent.
**Both lanes that fetch for a case a cell can still be minted over report the
counts, not just the one that repairs.** A
counter and a `logger.warning` die with the runner, so a reason recorded and
never reported is a loss that happened and left nothing: `live-poll` — where the
ordinary provisioning fetch happens, and therefore where most of these losses
are incurred — closes each window with the whole reason
set, zero-filled, on stdout, plus a `::warning::` and a Markdown block on the
Actions step summary whenever the window lost anything; the document back-fill
prints the same set as its apply's ledger (`backfill-documents`, whose dry run
fetches no filings, so its copy of the ledger is structurally zero). The two
surfaces render
from one keying on the record itself, so a reason added to it reaches both or
neither. The per-document detail — which case, which link, and for `bio-partial`
how many briefs were selected against how many fetched — stays in the
`documents:` warnings; the summary carries the count, what the reason means, and
where that detail is. The **historical walker** is the third lane that fetches
(`historical-terms`, for ingested Terms from `document_floor_term` onward) and
the one that reports none of it: it records into the same counter and its run
report carries no ledger. That is a known residue rather than a claim about it —
every row it ingests lands already resolved, so a brief lost there costs a
replay cell's input and never a forecast, and no sweep re-fetches it.
**The questions presented
are derived from the petition PDF, never from `QPLink`:** the `/qp/` page is
generated when certiorari is *granted* and opens with the grant order, so the
key is an outcome artifact — it is also stripped by replay redaction for the
same reason (verified live at implementation).

### How large the degradation is, and what is done about it

Measured on the blob `a75d7dee…` (the corpus pointer is a content digest,
which `corpus-info` does not print), by the `run-analytics` `text-coverage`
mode on 2026-10-20: its freshness pair is a 2026-10-20 pull stamp and a
2026-07-13 newest stored snapshot, and the documents were served by the
per-case content store. Each figure below is over the population the report's
own line names, so read it against that denominator and no other.

**Stored petitions** (the `text coverage:` line). `petition` is the
case-opening filing on any cert-form docket — certiorari, certiorari before
judgment, mandamus, habeas corpus, or a direct appeal's jurisdictional
statement. Of the 9,854 stored, **1** carries no text (**0.01%**), and it is a
PDF the extractor could not open at all; **0** have a page count and no text
layer, the class optical character recognition can repair. Over the cut the
salience gate scores replay candidates on, 0 of 6,842 read empty; the one
empty petition is among the other 3,012. Those are stored documents, not
cells. A document whose text leaf never mirrored to the content store reads
back empty too and is indistinguishable from a scan, so the scan count is an
upper bound on scans and unmirrored leaves together — and its zero rules out
such a leaf on any stored petition with pages.

**The other kinds** (the `text frame:` lines, the same segments). Briefs in
opposition read empty on 1 row, 0 of 2,708 in the scored cut and 1 of 275 in
the rest; every other fetched kind reads empty on none. The derived
questions-presented rows read empty on 47 — 26 of 6,667 scored (0.39%) and 21
of 2,043 in the rest (1.03%) — and that column is structurally unable to carry
a scan, since such a row is written only where the petition has text. The
frame itself is a **reach count**, not a failure rate: the pass read documents
for 9,919 of the 25,831 live-slice cases it walked, and most of the rest were
never fetched for — a historical-Term row, or a petition outside the upstream
link window. The four merits rows are counted over granted cases alone, so
their `n` (near zero outside the scored cut) is the size of the granted slice
and not a coverage gap. The
report's case-id ledger names every empty row by case and kind: the 49 rows
above, on 49 cases.

**Missing documents** (the `missing documents:` line). This is the larger gap,
and a different one: a case holding no stored opening document at all. The
report measures each docket form against the document that opens it, over the
**queued-or-predicted** population — the live-slice cases carrying a
`predict_queued_at` stamp together with those the git ledger holds a committed
prediction for, since a schedule-derived mint leaves no stamp. A stamped case
can still be dropped by a later gate, so this is an upper bound on the cases a
cell is minted over. Of the 393 such cases, 362 are cert-form and 31 are
interim application dockets, and the two partition it.
**21 of the 362** cert-form cases hold no petition row; **0 of the 31**
application dockets lack their application. The wide count — 10,948 of 20,722
distributed cases with no petition row — is an unfiltered stock, largely rows nothing
was ever fetched for (distributed before the document channel existed, a
historical-Term row, or outside the upstream link window), which the report
does not split by cause — so the queued count is the one that says what is recoverable now. No extraction fix
reaches any of these; that is a fetch question, and the document back-fill
contracted below is the fetch-path answer to it — bounded, form-keyed, and
reporting apart the part of the class no fetch reaches. The report draws that
line itself, beside each gap: of the cases in it, how many hold a stored docket
carrying the opening entry with **no document behind it**, which is a paper
filing the Court posted no PDF for or a docket that carries no links at all,
and a structural floor. On this blob **all
21** of the cert-form gap are that floor and the application gap is empty, so
nothing in either is left for the back-fill to drain, as read off payloads
stored no later than 2026-07-13. The floor is read off
the stored payload, so a case upstream has since posted a link for stays
counted there until a pass fetches it. A case matching *no* opening entry
is deliberately outside that floor and stays in the unexplained remainder — on
a modern docket it is a filing shape the selector cannot see, which is a defect
to fix rather than a floor to accept, and the back-fill's own ledger names
those cases; on this blob that remainder is empty.

So no stored petition on this blob is a scan, and what remains empty across
the fetched kinds is one unopenable petition and one brief in opposition — the
report splits scan from unopenable for petitions alone, so the opposition's
class is not measured here. That is a measurement of the class's size at this
vintage, not a reason to stop watching it: a filing that reaches the
corpus as a scan is unreadable for every cell minted over that case until its
text is recovered, and the degradation persists where it lands. What it costs
differs by kind and the repair does not: an empty opposition leaves a cert
cell with the respondent's whole argument missing, which is the half of the
case a forecast is least able to guess, while the fetch and the recognition
are the same work on either. The repair is therefore a **bounded local-OCR
recovery pass** over the empty rows of every *fetched* kind, contracted below.
Local tesseract only — at a share this small a metered OCR service cannot be
justified, and the pass's own cost is held down by the per-dispatch bound in
the contract rather than by a service bill.

Three residuals stay open by design. The unopenable PDF is not OCR's to repair
and stays counted as empty. A multi-respondent brief in opposition stays out
for a structural reason rather than its share: it is stored as one combined row
whose URL is the canonical join of every brief fetched into it, which is an
idempotency key and not a link to GET — recovering it would mean re-fetching
and re-combining a set, which is the fetching lane's work, not this pass's —
and text recovered there would in any case be discarded the next time a
co-respondent's brief joined that key. A lone opposition joins to itself, so it
stores one link and is recovered like any other filing. The combined
`cert-reply`, `brief-in-support`, `supplemental-brief` and `party-letter` rows are held to
the same rule, and
their headed rows are not sized on the report's combined line, which reads the
opposition alone. The combined row itself
is not empty by the coverage report's per-kind test, because its per-brief
headings are text: a multi-respondent opposition of nothing but scans reads
there as *covered* while carrying no argument at all, and it is outside this
pass on top of that. So the report sizes it on a line of its own, reading each
combined row brief by brief: how many carry nothing beyond their headings, how
many carry some briefs with no text, and how many of each sit on a
queued-or-predicted case, with the cases named in the empty-text ledger. A row
counts as combined when its key is a set or its text carries a per-brief
header, which a group stored with only one brief fetched keeps under a single
link. On the blob read locally on 2026-10-22 (pull stamp 2026-10-22, newest
stored snapshot 2026-07-13, documents served by the content store), **0 of 250**
combined oppositions are headings only and **3** carry some briefs with no
text, none of the three on a queued-or-predicted case. That is the measured
floor, and it is too small to justify a fetching-lane re-combine, so the class
stays out of recovery by design. The pass's `set_keyed` tally is still the
guard against a set key that somehow did read empty. And recurrence: a scanned filing
that arrives after a pass enters the class. A forward cell runs once, usually
within days of the filing it reads, so a recovery that waits for a dispatch
reaches it after the cell has run. The **OCR sweep** on run-seed's windows is
what watches for it (*Historical — the Term walker* in
[data-pipeline.md](data-pipeline.md)): every window it takes up to
`historical.sweep_caps.ocr` candidates, those a forward cell will read and
stored in the last week first, newest first, and recovers them on the terms
below. A scan stored by a
live window therefore waits at most one seed window for its text, and the
predict backlog holds the case's forward cells for that wait
(`held_unread_scan`, bounded at `pull.SCAN_HOLD_DAYS` from when the scan was
stored, so a scan the sweep cannot read delays its cell rather than stranding
it). The
dispatched pass stays the route for a maintainer-read slice of the whole class.

### Contract for the recovery pass

What the pass holds to. It is `fedcourts ocr-recover-petitions`, dispatched as
`run-repair`'s `ocr-recovery` selector value, whose credential-free parse job
installs its two binaries: tesseract, and poppler's `pdftoppm` for the page
raster it reads — shelled to the same way, so the pass adds no Python
dependency on either side.

- **Where it runs.** As a pass on `run-repair` — a `repair` selector value, not
  a workflow of its own. The writer jobs are the only place a production corpus
  write can happen, and a pass whose dry run is a triage list a maintainer reads
  before an apply belongs on the bench by the standing rule (*Five writer jobs,
  one shared core* and *Maintenance passes* in
  [data-pipeline.md](data-pipeline.md)): it writes the corpus, which only a
  writer job may, and its dry run is exactly the triage list that bench exists
  for. It is one of the three passes there that fetch — the document back-fill
  and the re-cut below are the others — and the fetch is what keeps them in that lane rather than
  the pullers': supremecourt.gov is free and politeness-capped, so no budget is
  governed and no window's schedule is implicated. Both binaries are installed
  by the two credential-free parse jobs only, this pass's and the OCR sweep's,
  so no job holding a credential has them: the fetch and the recognition run
  in a job holding none, and the writer that lands what they read fetches
  nothing (*Maintenance passes* in [data-pipeline.md](data-pipeline.md)). Dry run by
  default, and bounded through `repair_bound` so a backlog clears in slices
  rather than in one long job; runner minutes are the whole cost. That bound is
  the *spend* cap. What keeps a slice inside the parse step's own wall clock
  is a **slice deadline** the step passes with it, sized from everything that
  must still fit inside that cap once the pass stops taking work — a started
  candidate's overshoot and the plan write; the witness re-read, the blob push
  and the pointer commit are the writer's. Before
  each candidate the pass estimates its cost from the stored page count and
  stops taking new ones once what is left will not hold it. Page counts across
  the class vary several-fold, so a fixed bound cannot do that job — a slice
  that draws three long filings is the same dispatch as one that draws three
  short ones. The estimate is a high reading of the ordinary cost rather than a
  ceiling on the possible one, so the step's cap stays the backstop for what
  runs past it.
- **What it reads.** Stored rows of a **fetched** kind — every stored kind
  that arrived as a PDF: the petition, the application, the separately
  linked appendix, the response to an application and the applicant's reply,
  the brief in opposition, the cert-stage reply, the respondents' briefs in
  support, the invited brief, the four merits filings, the United States' merits amicus brief, and the
  supplemental briefs and party letters; which is the text-coverage set less its one derived
  member — whose text is empty, whitespace-only, **thin** or **marked with an
  unread run**, whose page
  count is above zero, and whose stored URL is one link. A thin row holds some
  text and averages under `THIN_PAGE_CHARS` (200) characters a page: the text
  layer of a scan that carries only what was typed over it, such as a
  letterhead above a scanned letter body or a stamp on each scanned page. Such
  a row is not `empty_text`, so without the test a cell reads those few lines
  as the whole filing. Four rows are never thin: a truncated one, whose text
  is a cap's worth of a longer filing; one already marked `ocr_derived`, which
  the pass has read whole; a set-keyed one; and one carrying a per-filing
  `=== … ===` header, a combined row stored with one of its filings fetched,
  whose header a recovery would drop. The floor is sized on the
  stored documents, and the comment on the constant carries the count. A
  marked row carries the extractor's unread-run note (*The unread-run note*):
  a filing that mostly extracted, with three or more pages in a row that are
  page images. The same four rows stay out: a truncated row is at its cap, so
  a head-cut reading can be no longer, and its note still names the missing
  pages; an `ocr_derived` row keeps a note only over images that read as
  little or nothing. A row stored before the extractor wrote the note carries none,
  and its link is not re-fetched, so the rows a forward cell reads that a
  page-by-page reading found a run in are named in
  `ocr_recovery.UNMARKED_RUN_ROWS`, by case, kind and link, and are in the
  class as a marked row is. A zero-page row is
  either a PDF the extractor could not open or a derived section — `pages`
  carries both — and neither is OCR's to repair; a case holding no row of a
  kind is a fetch gap, or on an application docket no gap at all; a row whose
  URL is a set key is a combined row of more than one filing — the
  multi-respondent opposition above, or a docket's several cert-stage replies,
  supplemental briefs or party letters, stored the same way — while a lone one joins to its own
  link and is recovered like any other filing. All three stay out
  of the population. The kinds differ in what a cell
  loses when one reads empty and in nothing the pass does: each is one stored
  row, one link, one re-fetch, one recognition. The coverage report's case-id
  ledger names the kinds that read back empty but not their page counts, so the
  pass re-derives that filter itself. The PDF is re-fetched by the row's stored
  URL — the single link that was fetched: supremecourt.gov, free and
  politeness-capped, so the pass spends none of the CourtListener budget. The
  population is walked case by case rather than
  queried, because under the corpus split the document text lives in the content
  store and the blob's `documents` table holds none of it — a SQL predicate over
  that table reports an empty class against the corpus production reads.
- **What its dry run also reads.** A sample of the population, three by default
  and spread evenly across it rather than taken off the head, so successive dry
  runs do not report the same three URLs — re-fetched through the writer's own
  fetch path — the same client,
  headers and retry posture the fetching lanes use — with each GET's status
  reported and nothing kept. The apply's whole premise is that supremecourt.gov
  serves a writer, and a cell's report of a 403 is evidence about a cell's fetch
  path, not this one; making the dry run answer it is what keeps a slice from
  being the experiment. Every status class is reported rather than raised, or
  the question would be settled on one data point.
- **What it does.** Walks the PDF's pages as the extractor does and OCRs a page
  **only** where that page's own text extraction is blank or thin (under the
  same 200 characters). A blank page takes whatever its image reads. A thin
  page keeps its text layer unless the image reads at least twice as long, so a
  divider or signature page keeps the cleaner copy and a letterhead over a
  scanned body is replaced by the whole page. A page that extracted in full is
  never read off its image, which keeps a mostly-digital filing with a few
  scanned exhibit pages honest.
  It is the extractor that walks them: `extract_pdf_text` takes the OCR call as
  an injected `ocr_page` seam, defaulted to none, so this pass is the only
  caller that supplies one and no fetching lane grows the dependency —
  and the same per-document text cap the fetching lane applies and the same
  truncation flag bound the result, because they are the same code — the plain
  head cut, never the appendix-aware one a fetched petition, application or
  appendix takes (see *The appendix-aware cut*). Additive by construction: a
  reading is written only where it is longer than the text the row stores and
  leaves the row out of the class, so the pass cannot
  shorten an extraction. On a marked row, which holds a filing's real text,
  the reading must also still hold that text
  (`ocr_recovery.keeps_stored_text`): the pages that extracted are extracted
  again and only the unread ones are read off their images, so the stored
  text, in pieces of 200 letters and digits, must be found in the reading in
  order, with misses allowed at one a note and a tenth of the pieces and never
  more than a quarter; what the reading holds beyond those pieces must fit the
  pages there were to read (the runs' pages and one page in ten of the
  filing, never fewer than two), at 4,000 letters and digits a page; and a reading
  may end before the stored text does only where it was cut at the document
  cap, and then by no more than it added. A reading that fails any of these is
  another document, or more than OCR read, and is not written. A marked row
  whose reading passes the cap is head-cut there like any recovered row, so it
  gains its unread pages and loses as much from its end, which on a petition
  is the back of the appendix. A marked row whose pages are short rather than
  scanned, or whose images read as nothing, is `no-gain` on every pass, as a
  sparse thin row is. A reading that does not gain is `no-gain`: counted, named,
  and not written. So is a thin row's reading that OCR contributed nothing
  to: a longer text layer at the same link is a different filing than the one
  stored, and the standing sweep's writer takes only OCR-marked rows. A filing that is sparse rather than scanned, a one-line
  letter or a page of exhibits OCR cannot read, is `no-gain` every time: it
  stays in the class, takes its turn in the rotation, and when fresh holds its
  case's forward cells for the hold's bound. Nor is a recovery overwritten later — the row keeps its URL, and
  both the poller and the Term walker re-fetch a kind only when its link
  changes; a genuinely superseding filing at a new URL is re-fetched and, if
  it too is a scan, re-enters the class. A lone opposition recovered here is
  re-fetched and re-extracted the day a co-respondent's brief joins its key,
  which is the same rule reaching the same row: what survives a recovery is
  what the fetching lane has no reason to re-read. A candidate whose re-fetch fails,
  one whose pages OCR to nothing, and a thin one whose reading gains nothing are
  counted and named and nothing is written
  for any of them: the stored row keeps the text it had, stays in the class, and
  re-enters the next slice. None is the pass going backwards, but none
  advances it either, and all sit at the *head* of the class in `case_id`
  order, so the next dispatch retries them first: "self-advancing" means the
  recovered ones leave, not that a later slice starts further along. The ledger
  reports them apart from the candidates a slice never reached for exactly that
  reason — a class whose head is permanently unreadable makes a small bound a
  no-op, and the ledger is what shows it. The candidates a slice never reached
  are named there too, one by one, because the slice deadline is what leaves
  them: unreached is not failed, and a maintainer reading the ledger should see
  which of the two a dispatch produced. Three bounds keep one filing from
  costing the rest: a stored
  URL is refused unless it is HTTPS on the Court's own host (`DocumentUrl` is
  upstream text, and this pass is the only thing that GETs one back), a body
  past a size ceiling is refused as not-a-filing, and a document that outlives
  its recognition budget is abandoned unread — each costing its own candidate,
  which stays in the class. The slice deadline is the fourth and the only one
  above the filing: it costs no candidate at all, since it declines before the
  fetch. Each recovery is written as it is made rather than
  batched at the end, so a step that hits its wall-clock cap has banked what it
  recovered — under the corpus split, where the content-store write is itself
  the durable one; on a self-contained blob the pointer push at the end of the
  step is, and a cap hit loses the slice however it was written.
- **What it records.** OCR output is *derived* text, lossy in a way pypdf output
  is not, so it must never read as a clean extraction. `CaseDocument.ocr_derived`
  is that marker: one flag per stored document, true where **any** of its text
  was read off a page image rather than out of the PDF's text layer. Per
  document rather than per page, because that is the unit a reader is handed —
  the flag tells a cell how to read the text it has, and a page-level ledger
  would say where a misreading is possible without making it locatable in the
  one string the cell holds. It rides three storage surfaces before
  provisioning, because a document crosses that many boundaries: the model; the
  `documents` column, with a constant default and `_migrate_documents` to
  back-fill an older blob — one DDL map drives both that migration and the
  writer's bound column list, so a column the writer binds cannot miss the
  migration; and the content-store manifest writer *and* reader, which serialize
  a document field by field — a field written on one side only reads back at its
  default on the offloaded path, which is the path production reads. Both
  readers tolerate what predates the marker rather than failing on it: a
  manifest without the key reads as an extraction, and the row read selects
  every column rather than naming this one, because the ranged backend serves a
  remote blob as-is and cannot be migrated — naming a column the blob predates
  would fail the whole document set rather than the one field. Provisioning then
  carries the whole row minus its text onto the cell manifest, so the marker
  lands beside `empty_text`, and the predict prompt's reading rule pairs with
  it: a bare key teaches an agent nothing. Still outstanding: the coverage
  read's count of what was repaired. The prompt also names the other inputs
  this pass and its neighbours stage: `application.txt`, the very filing an
  interim cell forecasts on; the `appendix`, `cert-reply`, `brief-in-support`,
  `sg-invited-brief`,
  `application-response` and `application-reply` kinds; the appendix-aware
  cut's `[pipeline note: …]` lines; and the contact scrub's
  `[contact detail withheld]` token with its four manifest keys
  (`contact_scrubbed`, `contact_replacements`, `contact_residuals`,
  `contact_scrub_passes`). Each manifest row's `kind_description` says what
  its file is as well.
- **What follows a recovery.** A recovered **petition** re-derives its
  questions-presented row through the existing deriver — the pass's one
  follow-on write, and petitions alone have it, since no other recoverable kind
  carries a questions-presented section — in the same write rather
  than a second dispatch — the ingest path derives it inline for the same
  reason, and a row left behind until someone remembers the backfill is a
  petition whose questions read as absent — since such a row is
  written only where the petition has text. On OCR text that derivation keeps
  the two outcomes it has now: no recognizable heading stores no row at all,
  and a heading whose capture the deriver will not vouch for stores the empty
  row. The derived row carries the petition's marker, on both the ingest and
  the backfill path: text cut out of an OCR reading is an OCR reading. One
  refusal rides with it, the convergence sweep's in a stricter form: an empty
  derivation never replaces a *stored* question, at any length rather than the
  sweep's character floor. A question stored beside a scanned petition came from
  a superseded filing, and emptying it is as likely to be this pass misjudging
  as a bad row — and unlike the sweep, whose whole subject is the derived row,
  this pass is here for the filing and has no business deciding that one. The
  recovered row's fetch date moves to the day it
  was re-fetched, because a fetch happened, and that is visible in one place
  downstream — provisioning places a document by its entry date and falls back
  to the fetch date where there is none, so such a row can fall outside a
  replay cell's window it previously sat inside. A cell then sees less, never
  more, which is why the honest date is the one kept.
- **Terms.** Unchanged. These are the Court's own public records, and OCR text
  lands in the access-gated corpus under the same no-republication posture as
  every other extraction ([data-sources.md](data-sources.md)).

### Contract for the document back-fill pass

The answer to the other half of the gap above — the queued cases holding a
document gap at all, which is a fetch question and repaired in the fetch
path or not at all. It is `fedcourts backfill-documents`, dispatched as
`run-repair`'s `document-backfill` selector value. It installs nothing: the
route is the provisioning path the live poller already runs, re-keyed off the
corpus row rather than off a poll.

- **Where it runs.** As a pass on `run-repair`, by the same standing rule the
  recovery pass above cites, and for the same two reasons: it writes the corpus,
  which only a writer job may, and its dry run is exactly the triage list that
  bench exists for. It is the second of the three fetching passes there, and its fetches are
  the same free, politeness-capped supremecourt.gov requests — no budget is
  governed and no window's schedule is implicated. Dry run by default, bounded
  through `repair_bound` so a backlog clears in slices, and bounded again by a
  **slice deadline** the parse step passes, sized from everything that must
  still fit inside the step's cap once the pass stops taking work. The bound
  applies to the dry run as well, which is the one way this pass's contract
  differs from the recovery's: its dry run is not free. It runs on the bench's
  credential split: every fetch, and every parse of a fetched filing, happens
  in the parse job, which holds no credential. Its dry run stops at the docket
  JSON and is read whole there; an apply's parse fetches the filings too and
  hands its plan to the `documents` writer, which lands it under the lock
  through the same ledger the pass runs in one job, so the ledger reads the
  same.
- **What it reads.** Live-slice SCOTUS rows that are **predict-relevant** —
  queued for prediction, or selected by the salience gate and not yet queued.
  The selected arm is not redundant — a reserve-selected application has no
  distribution transition to be queued at and reaches the predict path through
  the selection sweep. Predict-relevant rather than the wide distributed stock,
  which is overwhelmingly pre-modern rows carrying no document links at all:
  each candidate costs paced round trips, and the rows that can mint a cell are
  the ones worth spending them on.

  Each such row is measured on **two arms**, and is one candidate for every kind
  it is missing. The **primary** arm reads its own docket form's opening
  document — form-keyed rather than petition-keyed, because an application
  docket structurally never holds a petition and a petition-keyed predicate
  would strand every application in the class forever and spend the bound on
  cases no fetch can drain. The **merits** arm reads each side's brief on the
  merits, and applies only to a **granted** row whose respondent has *filed* on
  the merits: granted-and-briefed rather than granted alone is what makes it
  drain, since a granted row carrying no briefing date has nothing for a fetch
  to find. The merits **replies** are deliberately not gap kinds — not every
  granted case is replied to, so keying the class on one would hold every
  un-replied case in it forever — but a reply the docket carries is fetched with
  the rest.
- **What it fetches.** One docket JSON per candidate, addressed by the
  `(term, serial)` its stored docket number parses to, and fetched **fresh**
  rather than read from the stored snapshot — the question is whether the link
  is served *now*, and a stored payload can name a URL upstream has since
  withdrawn or predate the filing entirely. The dry run stops there and fetches
  no filings: running selection over that payload is the whole diagnostic, since
  it is what separates a case with a link waiting for it from one at a floor.
  The apply goes on through the same fetch the poller runs, so a recovered case
  is provisioned on exactly the terms a case provisioned at its trigger was —
  the opposition briefs and the derived questions-presented row land with the
  primary filing, and a merits reply lands with the merits briefs. A
  consolidated member missing a merits kind costs one more docket GET in either
  mode, for its lead's JSON, since its merits briefs are entered there (see *Consolidated members*
  above). Recovery is
  **leaving the class**, so a candidate that gained one of two missing merits
  briefs is a write and not a recovery, and stays at the head of the next slice.
- **What it reports as a floor rather than a failure.** Two readings, and
  keeping them apart is what stops a converged class reading as a permanent
  defect. A docket carrying an entry for a missing kind with **nothing
  fetchable** behind it is at the first floor: a Rule 34.6 paper filing the
  Court served nothing for, or — on a merits kind — a grant this reader cannot
  date, so the selector's stage bound places no entry on the merits side of it.
  A docket carrying **no such entry** for any missing kind is a legacy
  proceedings list holding no document links. The two counts are per candidate
  and partition the floored ones. Neither drains, so neither is re-walked: an
  **apply** stamps the candidate it read at a floor (`document_floor_probed_at`
  on the corpus row) and the class holds it out while that stamp is no older
  than `last_live_polled`, the live channel's own record of when it last read
  the same docket. A floor is then paid for once per docket version rather than
  once per dispatch, which is what lets a bounded slice reach the tail of a
  class whose recoverable head has drained. `standing_floors` on the ledger is
  the held-out balance, so the whole addressable class is still readable from
  one run.

  The **alarm** cuts across both counts, because it is per *kind*: a missing
  kind the selector found no entry for, on a docket modern enough to carry
  links, is a filing shape the selector has no arm for — the class this pass
  exists to stop producing — and those cases are **named** whichever floor they
  were counted at, so a granted case whose merits entries are on the docket and
  whose opening filing is unreadable is not silenced by the kind that matched.
  On a consolidated member the lead's entries count as the member's for this
  test, so a member whose briefs are on a lead the fetch served is a recovery
  or a floor, not an alarm — the floor where the lead lends nothing (every
  entry another docket's, or dated before the member's grant). A lead the fetch
  did not return is counted with the docket losses (`docket_unserved`,
  `docket_errors`), unstamped, so the member is retried.
  A floor the alarm fired on is also the one floor that is **never stamped**: it
  is a reading about this pass rather than about the docket, so holding the case
  out would bank an exclusion over a defect on our own side — and it is the
  shape an upstream payload that changed or degraded would take across a whole
  slice. Those candidates keep their place, and widening the selector recovers
  them.
- **What it writes.** Each case's documents as they are made rather than batched
  at the end, so a step that hits its cap has banked what it recovered — under
  the corpus split the per-case content-store write is itself the durable one.
  Additive by construction: the fetch is idempotent against the stored
  `(kind, url)` mapping, so a case already holding a document at the selected
  URL is not re-fetched and nothing it touches loses what it had. What re-enters
  the next slice depends on why a case did not recover: one whose docket or
  filing the fetch did not return keeps its place at the head of the class,
  while an applied floor is stamped out of it until its docket is polled again.
  The stamps are the pass's one **index** write — a column, through a direct
  `UPDATE`, so a row hydrated from the payload-free index can never re-mirror a
  body-less `case.json` over a stored opinion — and they are durable only once
  the lane pushes the blob, where the documents are already banked per case.
  Because the documents' durable write is the content store's rather than the
  pointer's, the writer re-walks the class afterwards on an **empty slice** —
  which costs no round trip — and requires exactly what the apply's ledger said
  it would leave behind.
- **Terms.** Unchanged. These filings are the Court's own public records, fetched
  from the Court's own host, and their text lands in the access-gated corpus
  under the same no-republication posture as every other extraction
  ([data-sources.md](data-sources.md)).

### Borrowed links below the Court's link window

The Court's docket JSON names a filing's PDF only inside a window of recent
Terms (`historical.document_floor_term`). Below it the docket still lists every
entry and the Court still serves each PDF at the address it was posted under,
but the JSON names no address, so the back-fill reads such a docket at a floor.
CourtListener's Supreme Court collection kept the addresses: its
`scotus-docket-entries/` endpoint serves each entry with its documents, each
carrying the label the Clerk posted it under (`Petition`, `Main Document`,
`Appendix`) and the Court's own URL.

`backfill-documents --link-source courtlistener` is the back-fill run with
those addresses **lent** to the docket (`pipeline/court_links.py`):

- **What is borrowed.** The address and the label, and nothing else. A Court
  entry with no link is paired with the upstream entry of the same date and
  the same text (repeats on one day pair in docket order), and that entry's
  documents are written into the Court entry's `Links` in the shape the Court
  itself serves. An entry the Court already links is left as served. The
  selector then reads the docket as it reads any other, so which filings are
  taken, under which kinds and at which stage, is unchanged.
- **Where the bytes come from.** The Court's host, always. An upstream address
  is lent only when it is on `supremecourt.gov`, its `http://` form rewritten
  to HTTPS, and only when its path is the `DocketPDF` folder of the docket it
  is lent to, so an upstream row cannot point one docket at another's filing.
  The path must be plain: an address with a query, a fragment, a `.` or `..`
  segment, a backslash or an encoded dot or separator is not lent, since a
  client would request it somewhere other than where its text places it. The
  Court client refuses any other host besides, and a document whose label is
  empty or longer than 200 characters is not lent. CourtListener's
  stored copies and its extracted text are not read: a filing of these Terms
  is fetched and extracted by the same code as a filing of any later Term.
- **Its class.** The gap rows of `historical.link_source.terms` and no
  others. Nearly all of them carry a floor stamp from a read of the Court's
  JSON alone, which says nothing of what the link source holds, so a row
  stamped before `readmit_floors_probed_before` is taken back as a candidate.
  A floor stamped on or after that day stands, so the class drains by recovery
  and by stamp as the plain mode's does. A link-mode run that writes is
  refused before the cut-off. The cut-off is a date and not a record of which
  mode stamped, and nothing keeps the plain mode off these Terms: a plain
  apply on or after it stamps any of these rows it reads at a floor, which
  hides the row from this mode until the cut-off is moved past that stamp.
  The cut-off is therefore set to the day this mode first writes. A filing
  made before electronic filing opened in November 2017 has an entry and no
  document anywhere, and is such a floor.
- **What it costs.** One request for the docket's upstream rows and one per
  page of its entries (twenty a page), against the `document-links` lane of
  the CourtListener budget; a consolidated member's lead docket costs the
  same again. A number can name several upstream rows, of which one holds the
  entries, so each is read and the entries pooled. A failed request, a spent
  lane share, a response of an unexpected shape, a number naming more than
  one page of upstream rows, a docket longer than `max_entry_pages` on one
  row, and an answer holding no entry at all for a docket the Court lists
  entries on are all the same reading: the link source did not answer, the
  docket is a **loss** that keeps its place in the class, and nothing is
  stamped. The class is walked in `case_id` order, so a docket that is a loss
  on every run (one past the page cap) takes a place in every slice until the
  cap is raised. Once the share is spent every later docket of the run is
  that loss without a CourtListener request.
- **Where the token is.** Reading CourtListener takes a token and the step
  that parses a filing holds none. Under the split the mode has a step of its
  own between the projection and the parse: `--worklist --lend-out` reads the
  source for each item's docket and writes a **link book** (entry dates and
  texts, document labels and addresses on the Court's host), fetching docket
  JSON and no filing. The parse takes the book as `--links` and lends from it
  with no credential; a docket the book does not hold is a loss. The lend
  step, the parse and the writer each refuse a worklist whose Terms or
  cut-off are not the configuration's.
- **What is never a floor.** A floor is stamped only where the link source
  answered and held no document for the wanted filing. Where it held one the
  loan did not place, because the two sources word or date the entry
  differently or because the document's address or label was refused, and
  the selector then finds nothing to fetch, the docket is a loss that keeps
  its place, counted with the docket errors.
- **Where it runs.** `run-repair`'s `document-backfill` pass with the
  `link-source` option ([data-pipeline.md](data-pipeline.md), *Maintenance
  passes*): the projection walks this class, the `handoff-lend` job reads the
  link source and writes the book, the parse lends from it, and the writer's
  witness re-reads this class. A development checkout runs it as a dry run,
  which reads the corpus and both upstreams and writes nothing. A writing run
  goes through the split only: the plain mode refuses `--apply` with the
  mode, except as the `--max-cases 0` witness re-read, which builds no
  link-source client, so no one process holds the token, parses filings and
  writes the corpus.
- **What it reports.** The pass's own ledger with a `link source:` line (ahead
  of the ledger, except on the `--plan-out` parse, where it follows the
  parse's own counts; the lend step prints it too): dockets asked for,
  CourtListener requests made, entries lent, upstream entries holding a
  document that matched no link-less Court entry (the two sources disagreeing
  on a date or a text), upstream documents withheld, and dockets the source
  could not answer for.

### Contract for the re-cut pass

The answer to the residue *The appendix-aware cut* leaves: a `petition`,
`application` or `appendix` row stored before that cut keeps the plain head
cut, because fetching is idempotent per kind and URL. It is `fedcourts
recut-documents`, dispatched as `run-repair`'s `recut` selector value. It
installs nothing: the route is the fetching lanes' own extractor, run again over
the same link.

- **Where it runs.** As a pass on `run-repair`, by the standing rule the two
  passes above cite: it writes the corpus, which only a writer job may, and its
  dry run is the triage list that bench exists for. Its fetches are the same
  free, politeness-capped supremecourt.gov requests, through the same client
  and the same guards as the recovery pass's re-fetch: HTTPS on the Court's own
  host before the request and across every redirect, and a body past the
  recovery's size ceiling refused as not-a-filing. Dry run by default, bounded
  through `repair_bound` on an apply and on a dry run that sets it, and bounded
  again by a **slice deadline** the parse step passes. It runs on the bench's
  credential split: the fetch and the re-cut happen in the parse job, which
  holds no credential, and settles what the served PDF alone shows (a failed
  fetch, unparseable bytes, another page count, an empty re-cut); the rest of
  each outcome reads the stored text, which never crosses into a public
  artifact, so it is judged on the corpus side — in the writer on an apply, in
  a read-only reader job on a dry run — in the same order as in one job, so
  the ledger reads the same.
- **What it reads.** Stored rows of the three appendix-bearing kinds that are
  `truncated`, not `ocr_derived`, carry no cut note (a `[pipeline note:` line
  other than the unread-run note), and whose
  stored URL is one Court link, over the **predict-relevant** live-slice rows
  (the document back-fill's scope) or, with the `all-live` option, the whole
  live slice. An untruncated row was never cut, so the two cuts agree on it; an
  OCR-recovered row is head-cut by design and has no text layer to re-read; a
  row with a note was cut the appendix-aware way already, under the reading of
  the appendix start in force when it was fetched, and a later change to that
  reading does not bring it back into the class (the named cases below are how
  such a row is reached); a set key or a link
  off the Court's host is not one the pass will GET. The ledger tallies the
  truncated rows left out under `ocr-derived`, `has-cut-note` and
  `unfetchable-url`, so a truncated row a reader expects to see and does not is
  accounted for.
- **What it fetches and writes.** Each candidate's stored URL, in both modes:
  what a candidate comes to is only known from the served PDF. The PDF is
  re-cut by `extract_filing_text` at the configured document cap. A PDF whose
  page count differs from the stored row's is another filing at the same link,
  the fetching lanes' business rather than a re-cut, and is skipped as
  `pages-changed`; so is one whose re-cut does not open with the stored text
  (`head-changed`), since both cuts keep the filing's own opening, compared on
  ASCII letters and digits alone because the PDF library moves line breaks
  and reads a caption's decorative glyphs differently between versions; bytes that
  do not parse as a PDF are `unreadable`; a re-cut equal to the stored text is
  `unchanged`; a re-cut that reads no text is never written over stored text. Otherwise an apply
  writes the row with its stored kind, URL and entry date, the re-cut's text,
  page count and truncation flag, and today's `fetched_at`, because a fetch
  happened. Provisioning places a document by its entry date and falls back to
  `fetched_at` only where that is missing, so such a row can fall outside a
  replay cell's as-of window it sat inside before — a cell sees less, never
  more, which is why the honest date is kept. The replaced text stays
  recoverable: the content store's text leaves are content-addressed, so the
  write adds a leaf beside the old one.
- **The questions-presented row.** The section sits in the petition's front
  matter, which both cuts keep, so a re-cut petition is expected to leave it
  where it was. The pass derives it from the stored text and from the re-cut
  and writes it only where the two differ, under the recovery pass's guard that
  an empty derivation never replaces a stored question. A stored row that is not
  what the current deriver reads off the stored text is a cutter change no
  back-fill has converged, and is left to `backfill-questions-presented`.
- **The ledger.** The class and each outcome — `recut`, `unchanged`,
  `pages-changed`, `head-changed`, `unreadable`, `empty-after-recut`,
  `fetch-failed`, `left-the-class` (the writer or reader found the stored row
  out of the class, or holding another filing, since the projection read it),
  `unreached` — cut by kind, then one `<case_id> <kind>` line per candidate
  the slice reached. An
  apply's re-cut lines are the record of which stored rows it replaced. A
  re-cut row carries a cut note or fits under the cap, and either way leaves
  the class, so successive dispatches drain it; the skipped outcomes stay at
  its head, and a bounded slice that re-cuts nothing warns that it is reading
  only that residue. The writer re-walks the class
  on an **empty slice** afterwards and requires exactly what the apply's ledger
  said it would leave behind.
- **Named cases.** A dispatch that puts case ids in `repair_target` (at most
  fifty, each `scotus/<docket id>`, each once, and not with `all-live`) re-cuts
  those cases instead of walking a scope. The class is then each named case's
  rows of the three kinds that are `truncated`, not `ocr_derived` and at one
  Court link, **whether or not they carry a cut note**. It is the route for a
  row cut the appendix-aware way under an earlier reading of the cut, for
  example of where the appendix starts: nothing in the stored text says the
  current reading would cut it differently, so no walked class can hold such
  rows without holding every noted row forever, and a maintainer names them
  from a census instead. Everything else is the pass as above: the same fetch,
  guards, outcomes and questions-presented rule, with the stored text read up
  to its own first cut note where the re-cut is compared with it; a stored
  note so early that under 200 letters and digits are left to compare makes
  the row `head-changed`, since nothing then shows the link still serves the
  same filing. The ledger warns of a named case holding no row of the three
  kinds and of a bound short of the named class. A named row
  stays in its class after a re-cut unless the re-cut fits under the cap, so
  the class does not drain: a second dispatch reads each row `unchanged`, and
  the bound to give is the size of the named class. The cases ride in the
  worklist, so the reader, the writer and the witness walk the same class.
- **Terms.** Unchanged, as for the two passes above.

## The historical Term set: per-Term history through the same channel

The docket JSON serves decided petitions all the way back to OT2017 (the
e-filing era — the probe's Term floor above), so the cert **back-test set** is
built through the identical client, mapping, identity, and ingest seams as the
forward task — the dry run validates the actual instrument, not a proxy. `fedcourts historical-terms` (the `run-seed`
workflow) walks each configured Term's two numbering streams
sequentially from persisted cursors (`historical-paid` / `historical-ifp` in
the same cursor table as the forward frontier's, disjoint names so the walkers
never collide) and **ingests every decided petition**, denials included. The
walk has already fetched the payload by the time it can read the disposition, so
declining to store one saves no request; it only drops a row the corpus can then
recover solely by re-walking the whole Term.

**Every row the live channel writes is stored at `sample_weight` 1.** Each decided petition is its own
row, so no stored row stands for another. Every live-channel write that lands a
SCOTUS payload (frontier discovery, the cert and application rotations, the
selection sweep, and the walker's own ingest) reaches the corpus through
`ingest_live_payload`, which writes the weight itself; no caller passes one.
`upsert_to_corpus` refuses a batch asserted at any other weight
(`require_unit_weight`): the write raises before anything is stored and names
the rows. The writers that re-upsert a stored row (the rotations' poll stamps,
the dedupe merge) echo or lower what is stored, and `validate-corpus` holds the
stored column to the same rule (`sample_weights_are_unit`). A live-slice row
written before the column existed carries none, and the walker's start-of-run
back-fill (`backfill_live_signals`) writes 1 on it; that pass reads only a
null, so it never rewrites a stored weight.

When a stream's end is observed (consecutive 404s), the walk persists
`frontier_serial` beside the cursor — `frontier_serial = last_serial` is the
per-Term **walk complete** signal, and the cursors alone give an exact filings
census per Term and fee class (paid serials from 1, IFP from 5001) even for the
serials the walk never ingested. Each kept petition lands through `ingest_live_payload` already
**resolved** (machine-read label, dated raw-JSON snapshot, its cert event
closed and marked `resolved_without_outcome` as a first mint on a decided row)
with filed documents provisioned for OT2021+ (the links'
retention window), so it provisions replay cells like any other case. Decided
history must never feed forward prediction: the loader writes **no queue files
at all**, records with no readable disposition are skipped (pending
matters are the forward poller's charter), and resolved rows are structurally
invisible to the live refresh rotation. (The one row that stays visible is
the one whose ingest *itself* resolves a tracked open petition as granted:
the grant mints the open merits event, exactly as the watchlist path would,
and the rotation keeps that genuinely-live merits proceeding — see
[data-pipeline.md](data-pipeline.md).)

## Later: push for the circuit courts

CourtListener's **webhooks** (docket alerts fire within seconds of PACER
filings; search alerts batch ~5 minutes; retries + idempotency keys built in)
are the right liveness mechanism for the *circuit* dockets the pipeline tracks
— the Big Cases bot (`freelawproject/bigcases2`) is a running reference of
exactly this pattern. Adopting them needs two things this project does not have
yet: a public HTTPS receiver (GitHub Actions cannot receive webhooks, so a
minimal relay converts the webhook into a `repository_dispatch`) and an
organizational agreement with Free Law Project, which belongs in the same
conversation as the database replica. Until then, circuit liveness stays on the
rotation; SCOTUS — where the September task lives — does not wait on it.

## Terms

supremecourt.gov docket data and filings are public records of the U.S. federal
courts, served by the Court itself — no third-party license attaches (contrast
the CourtListener CC BY-ND terms in [data-sources.md](data-sources.md), which
cover Free Law Project's curation, not these records). The same
no-republication posture still applies to the packed corpus as a whole.
