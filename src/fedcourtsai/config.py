"""Runtime settings, read from environment (prefix ``FEDCOURTS_``) or ``.env``.

Secrets (the CourtListener token) come from the environment only and are never
written to disk or committed.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

from . import paths
from .courtlistener import DEFAULT_MAX_ENTRY_PAGES
from .prediction_slices import check_slice_ids

# The corpus read backends, defined here because `corpus` imports this module.
# One definition, so the setting, the type hints, and the CLI help cannot drift.
CorpusBackend = Literal["local", "ranged", "casestore", "service"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FEDCOURTS_", env_file=".env", extra="ignore")

    data_root: Path = Path("data")
    config_root: Path = Path("config")
    corpus_root: Path = Path("corpus")
    metrics_root: Path = Path("metrics")
    # Recorded-cassette directory the offline `replay` engine reads instead of
    # calling a model (a captured real cell's output; see the runner). Unset in
    # production — replay is a test/dev backend — so the `replay` engine errors
    # clearly when no cassette is configured.
    replay_root: Path | None = None
    courtlistener_base_url: str = "https://www.courtlistener.com/api/rest/v4/"
    courtlistener_api_token: str | None = None
    request_timeout: float = 30.0
    # CourtListener per-token rate limits; override via FEDCOURTS_* env.
    courtlistener_rpm: int = 5
    courtlistener_rph: int = 50
    courtlistener_rpd: int = 125
    # Longest single throttle wait the client may sleep. Minute-window pacing is
    # seconds; a longer wait means an hour/day window is exhausted, and sleeping
    # it out inside a CI job reads as a hang and gets the run killed at the job
    # timeout — so the client raises instead and the caller wraps up the run.
    courtlistener_max_wait: float = 300.0
    # How read-only consumers open the corpus: "local" reads the pulled file
    # (`fedcourts corpus-pull`), "ranged" queries the immutable blob in place on
    # the corpus remote via HTTP range requests (see fedcourtsai.corpus_ranged),
    # "service" forwards query/open-events to a corpus query service on
    # localhost (see fedcourtsai.corpus_service) so the caller needs no cloud
    # credentials at all. Writers always open local.
    corpus_backend: CorpusBackend = "local"
    # The corpus estate's base URL for this environment
    # (``s3://<bucket>[/<prefix>]``), supplied out of band (never committed; see
    # SECURITY.md). **One address per environment**: both store halves below are
    # fixed segments beneath it (`fedcourtsai.paths.corpus_index_url` /
    # `fedcourtsai.paths.casestore_url`), so one base URL cannot name two
    # environments, and the split mode follows from the address rather than from
    # an independent flag. A half named on its own outranks the derived one, so
    # an environment naming each half individually can still pair them however
    # it likes — the seeder, whose sides are a single invocation's options,
    # refuses that combination outright instead (`corpus_seed`).
    corpus_base_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("FEDCOURTS_CORPUS_BASE_URL", "CORPUS_BASE_URL"),
    )
    # The corpus remote's bucket URL, supplied out of band (never committed;
    # see SECURITY.md). corpus-pull/corpus-push and the ranged backend resolve
    # the corpus pointer against it — which pointer a read resolves is
    # `corpus_pointer` below; a push resolves only the committed one. Unset,
    # it is the index segment under `corpus_base_url` — which is how every job
    # addresses it, so naming this half on its own is a dev-shell surface
    # (`scripts/corpus-env`, `.devcontainer/`) rather than a CI one. The bare
    # names are accepted as aliases so the same shell serves both; the DVC_*
    # ones spell the Codespaces devcontainer secret, DVC_REMOTE_URL (see
    # .devcontainer/) — new names win when both are set, and the aliases can
    # retire once that secret is renamed too.
    corpus_remote_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "FEDCOURTS_CORPUS_REMOTE_URL",
            "CORPUS_REMOTE_URL",
            "FEDCOURTS_DVC_REMOTE_URL",
            "DVC_REMOTE_URL",
        ),
    )
    # The out-of-band corpus index pointer: the same JSON a publish writes to
    # the committed ``corpus/corpus.db.ref``, supplied verbatim through the
    # environment instead. When set, corpus READ paths resolve it in place of
    # the committed file — which is what lets a checkout read a corpus pair
    # whose pointer is not in git (the staging pair; see *Developer access* in
    # docs/data-pipeline.md). It passes exactly the committed pointer's
    # validation, key↔digest binding included, so it can widen nothing: it only
    # selects which already-published immutable blob is read. Writers never
    # honor it — ``corpus-push`` refuses to run while it is set — so the
    # committed pointer stays the sole pre-registration record. Unset/empty =
    # off (the committed pointer, unchanged).
    corpus_pointer: str | None = Field(
        default=None,
        validation_alias=AliasChoices("FEDCOURTS_CORPUS_POINTER", "CORPUS_POINTER"),
    )
    # The per-case content store (see fedcourtsai.casestore) at
    # ``s3://<bucket>[/<prefix>]``. Unset, it is the casestore segment under
    # `corpus_base_url`; with neither configured the store is off and the corpus
    # is one self-contained blob (the offline fixture loop). Its presence is what
    # puts the pipeline in the split mode — see `corpus_split` below. Writer
    # mirroring is best-effort: a mirror failure only logs.
    casestore_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("FEDCOURTS_CASESTORE_URL", "CASESTORE_URL"),
    )
    # Where the "service" backend forwards corpus queries: the base URL of a
    # `fedcourts corpus-serve` sidecar, normally on localhost. The sidecar
    # holds the actual corpus connection — and, in a cell job, the cloud
    # credentials — so the querying shell holds neither. The variable name
    # deliberately avoids the Gemini CLI's credential-name refusal regex, so
    # a cell can allowlist it like the rest of the cell contract (the
    # allowlist addition itself is a reviewed change, per the security
    # runbook).
    corpus_service_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("FEDCOURTS_CORPUS_SERVICE_URL"),
    )
    # Whether this job may write the production corpus estate through the
    # ambient seams: the content-store mirror and `corpus-push`
    # (`corpus-seed-slice` writes the stores it is handed, outside it). Set
    # only by the corpus writer jobs (run-pull, run-seed, run-repair), in the
    # workflow files where their permissions are reviewed, and a workflow test
    # holds that no other job sets it. A guard against accidents rather than an authorization (the
    # role a job holds is that): unset, an Actions job's corpus writes stay
    # local whatever credential it holds by mistake. Blank reads as off.
    remote_writes: bool = Field(
        default=False,
        validation_alias=AliasChoices("FEDCOURTS_REMOTE_WRITES"),
    )
    # The corpus-split mode stated explicitly, overriding the inference in
    # `corpus_split` below. For a dev shell or a test that pins the mode
    # outright — no job wires it, and a workflow test refuses one that does;
    # unset (or empty) leaves the mode to the store's address.
    corpus_split_flag: bool | None = Field(
        default=None,
        validation_alias=AliasChoices("FEDCOURTS_CORPUS_SPLIT"),
    )

    @field_validator("remote_writes", mode="before")
    @classmethod
    def _blank_switch_reads_as_off(cls, value: object) -> object:
        """A blank switch is off, never a parse error that fails every command."""
        if isinstance(value, str) and not value.strip():
            return False
        return value

    @field_validator(
        "corpus_base_url",
        "corpus_remote_url",
        "casestore_url",
        "corpus_pointer",
        "corpus_split_flag",
        mode="before",
    )
    @classmethod
    def _blank_reads_as_unset(cls, value: object) -> object:
        """An empty string is an absent setting, never a value or a parse error.

        Every env layer that forwards a possibly-unset variable through raw — a
        workflow's ``${{ vars.… }}``, ``scripts/corpus-env``'s prod restore, an
        empty ``.env`` entry — lands here as the empty string. One rule for all
        of them, so the empty case cannot mean "off" in one field, "malformed
        JSON" in another, and "defeats the base URL" in a third: blank is unset,
        and each field's own unset behavior takes over.
        """
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="before")
    @classmethod
    def _split_mode_inputs_are_heard_or_refused(cls, data: object) -> object:
        """Make both ways of naming the split mode land, or say they did not.

        ``extra="ignore"`` silently swallows an unrecognized keyword, and these
        two are the ones a caller reaches for: ``corpus_split`` is derived and
        can never be an input, so passing it is refused rather than dropped;
        ``corpus_split_flag`` is a real setting whose validation alias replaces
        its field name, so a keyword under the field name is routed to the alias
        instead of vanishing. Either way the caller's intent takes effect or
        raises — never the opposite of what was asked for, quietly.
        """
        if not isinstance(data, dict):
            return data
        if "corpus_split" in data:
            raise ValueError(
                "corpus_split is derived from whether a content store is addressed; "
                "pass corpus_split_flag to state the mode outright"
            )
        if "corpus_split_flag" in data:
            routed = dict(data)
            routed["FEDCOURTS_CORPUS_SPLIT"] = routed.pop("corpus_split_flag")
            return routed
        return data

    @field_validator("corpus_base_url", mode="before")
    @classmethod
    def _base_url_without_an_address_is_unset(cls, value: object) -> object:
        """A base that is only separators names nothing, so it reads as unset.

        ``"/"`` survives the blank rule above and would reach the derivation,
        where the refusal raises *inside* model validation — and pydantic's
        error repr is the whole settings mapping, which in a job carries the
        CourtListener token. Deriving nothing from a base that addresses nothing
        keeps that failure on the loud, value-free path the CLI already has for
        an unconfigured remote.
        """
        if isinstance(value, str) and not value.strip().rstrip("/"):
            return None
        return value

    @model_validator(mode="after")
    def _derive_unset_store_halves_from_the_base(self) -> Self:
        """Fill each unconfigured store half from the environment's base URL."""
        if self.corpus_base_url is None:
            return self
        if self.corpus_remote_url is None:
            self.corpus_remote_url = paths.corpus_index_url(self.corpus_base_url)
        if self.casestore_url is None:
            self.casestore_url = paths.casestore_url(self.corpus_base_url)
        return self

    @property
    def corpus_split(self) -> bool:
        """Whether the corpus-split read/write paths are active.

        On exactly when a content store is configured, because under the split
        the bulk payloads — dated snapshots, extracted document text, opinion
        bodies — live *only* in that store: the writer leaves the blob's payload
        columns empty so ``corpus.db`` stays a small metadata index, and the
        reads follow the payloads. So the store's address is the mode, and the
        two states an independent flag admits are unrepresentable here: a store
        configured but read past (payload reads answering empty from an index
        that no longer carries them), and the mode on with nowhere to read.

        Off with no store configured, which is the self-contained single-blob
        corpus the offline fixture loop and the stub cascade run on — every
        payload read is then the plain SQLite path.

        ``corpus_split_flag`` overrides in both directions, for a dev shell or
        a test that states the mode outright (``scripts/corpus-env``, the
        offline fixtures). No job wires it — a workflow forwarding a falsy mode
        beside an addressed store would turn the split off and answer every
        payload read empty — so in CI the address always decides.
        Derived, so it is not a constructor keyword: passing one is refused
        rather than ignored.
        """
        if self.corpus_split_flag is not None:
            return self.corpus_split_flag
        return self.casestore_url is not None


def get_settings() -> Settings:
    return Settings()


TRACKING_FILENAME = "tracking.yaml"


class PullConfig(BaseModel):
    """The ``pull`` section of ``config/tracking.yaml`` — the API-budget governor.

    ``config/tracking.yaml`` is the single place to tune scope and the
    CourtListener budget; this models just the keys the governor enforces (extra
    keys, like the rotation/discovery toggles, are ignored).
    """

    model_config = ConfigDict(extra="ignore")

    # Hard per-run cap on dockets refreshed (~3 requests each). Sized to the
    # active CourtListener tier and how many windows the schedule runs per day, so
    # the day's total stays under the daily ceiling and a single run stays under
    # the hourly ceiling (tier-hr ÷ ~3).
    max_cases_per_run: int = Field(default=15, ge=0)
    # Don't spend budget re-fetching closed / resolved cases.
    skip_closed: bool = True
    # Reserve up to this many of each run's slots for the stalest SCOTUS
    # dockets (the prediction scope), so the in-scope set rotates ahead of the
    # much larger general active set. Unused reserve slots fall through to the
    # normal stalest-first rotation, so it never wastes budget; 0 disables the bias.
    eligible_refresh_reserve: int = Field(default=0, ge=0)
    # Which open dockets the rotation refreshes: ``all`` (the reserve above, then
    # the general active set) or ``live_polled`` (the SCOTUS dockets the live
    # channel has written, under a CourtListener docket id, then the backfill
    # below; no general fall-through).
    rotation_scope: Literal["all", "live_polled"] = "all"
    # Under ``live_polled``: a docket pulled fewer days ago than this waits, so
    # its slot goes to the backfill (0 never waits).
    live_min_interval_days: int = Field(default=0, ge=0)
    # Under ``live_polled``: the earliest filing date the backfill reaches among
    # SCOTUS dockets the live channel has not written; null turns it off.
    backfill_filed_since: date | None = None
    # Discover newly-filed dockets in the tracked courts since the last run.
    discover_new_filings: bool = True
    # Hard cap on new dockets onboarded per run (its own slice of the budget,
    # separate from the refresh cap above).
    max_new_cases_per_run: int = Field(default=10, ge=0)
    # Wall-clock budget for one `pull-all` run, in minutes, checked between
    # cases (and between courts during discovery). Sized below the workflow's
    # job timeout so a run against a degraded upstream stops, defers the rest of
    # the rotation to the next window, and still lands its queues and corpus
    # writes — instead of being killed mid-run and losing everything.
    max_run_minutes: float = Field(default=25.0, gt=0)
    # Stop the refresh rotation after this many consecutive transient REST
    # failures (timeouts / 5xx / 429): the upstream is degraded, and each doomed
    # case burns a full retry cycle of budget and wall clock. Deterministic
    # per-case errors (e.g. a 404) never trip it. Deferred cases keep their
    # stalest-first position, so the next window retries them.
    max_consecutive_transient_failures: int = Field(default=5, ge=1)
    # Most pages of docket entries (twenty a page) one refresh may read. A
    # longer docket is recorded as failed with nothing written, so one huge
    # docket cannot spend a window's budget.
    max_entry_pages_per_case: int = Field(default=DEFAULT_MAX_ENTRY_PAGES, ge=1)
    # A docket the corpus already holds is refreshed by reading only the entries
    # upstream modified since its stored snapshot, less this many days (at least
    # one: upstream reads the date in Pacific time), merged into it by id.
    entry_overlap_days: int = Field(default=2, ge=1)
    # A docket is read whole once a day its docket id picks, one in this many,
    # has passed since its last read, and on one refresh in this many (drawn by
    # hash) when the last read is that old or older, to catch an entry deleted
    # upstream or changed without moving its modification time. 1 reads every
    # docket whole on every refresh after its first that day.
    full_read_every_days: int = Field(default=7, ge=1)


def load_pull_config(config_root: Path) -> PullConfig:
    """Read the governor's settings from ``config_root/tracking.yaml``.

    Falls back to defaults if the file or its ``pull`` section is absent, so the
    governor stays conservative rather than failing when config is missing.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return PullConfig.model_validate((data or {}).get("pull", {}))


class WatchlistRefreshConfig(BaseModel):
    """The ``watchlist_refresh`` section of ``tracking.yaml``: the AI watchlist's own pass.

    ``watchlist-refresh`` keeps the dockets ``config/ai-watchlist.yaml`` names
    current, apart from the SCOTUS rotation and on its own CourtListener lane.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    # Most pages of entries (twenty a page) one full read of a docket may take.
    # Sized above the longest listed docket, so a full read of each completes.
    max_entry_pages: int = Field(default=150, ge=1)
    # Days before the last refresh an incremental read reaches back. At least
    # one: ``last_pulled`` is a UTC date, while upstream reads a bare date as
    # midnight in its own (Pacific) zone, so a zero overlap would skip what
    # changed between the last refresh and that midnight.
    overlap_days: int = Field(default=2, ge=1)
    # Each docket is read whole once in this many days, on a day its id picks,
    # which catches what an incremental read cannot: a deleted entry, or a
    # document attached without moving its entry's modification time.
    full_read_every_days: int = Field(default=7, ge=1)
    # Wall-clock budget for one run, in minutes, checked between dockets. The
    # step runs in the pull job after pull-all, so this and
    # `pull.max_run_minutes` together stay under the job's timeout.
    max_run_minutes: float = Field(default=10.0, gt=0)
    # Stop after this many transient upstream failures (timeouts, 5xx, 429) in a
    # row, deferring the rest: the upstream is degraded.
    max_consecutive_transient_failures: int = Field(default=3, ge=1)
    # Longest wait, in seconds, a 429's own Retry-After may cost before the
    # refused request is sent again. Above a minute, so a refusal by the
    # account's per-minute window is waited out rather than failing the read
    # (the rest of a long onboard waits behind it); an hour- or day-scale wait is
    # over it and fails the docket at once. Zero never waits.
    max_throttle_wait_seconds: float = Field(default=65.0, ge=0)
    # Most seconds one run may spend on those waits in all, at least one
    # `max_throttle_wait_seconds`. With the lane's share, paced at the
    # account's per-minute rate, it bounds a run's wall clock under the step's
    # timeout in the pull job; `max_run_minutes` is checked only between
    # dockets.
    throttle_wait_budget_seconds: float = Field(default=180.0, ge=0)
    # Days after an onboard first began that the pages it kept when it stopped
    # are still gone on from; older kept pages are ignored and the docket is
    # read whole again. The read that closes a resumed onboard sees entries
    # added or changed since it began, but not one deleted upstream, so this
    # bounds how long a first snapshot can trail such a deletion. Zero keeps
    # pages for the same day only.
    onboard_resume_max_age_days: int = Field(default=14, ge=0)

    @model_validator(mode="after")
    def _budget_covers_one_wait(self) -> WatchlistRefreshConfig:
        if self.max_throttle_wait_seconds > self.throttle_wait_budget_seconds:
            raise ValueError(
                "throttle_wait_budget_seconds must be at least max_throttle_wait_seconds"
            )
        return self


def load_watchlist_refresh_config(config_root: Path) -> WatchlistRefreshConfig:
    """Read ``watchlist_refresh`` from ``config_root/tracking.yaml``; absent, the defaults."""
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return WatchlistRefreshConfig.model_validate((data or {}).get("watchlist_refresh", {}))


class CourtListenerLane(BaseModel):
    """One lane's fixed share of the CourtListener account's daily requests."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    # Most requests one run of the lane may send. An enforced lane's client
    # stops at it (`RateBudgetExceeded`), whatever the tier's own ceilings.
    per_run: int = Field(gt=0)
    # How many scheduled runs a day the share is sized for.
    runs_per_day: int = Field(default=1, gt=0)
    # A maintainer's dispatch rather than a schedule. Dispatched lanes share
    # one slot: at most one of them runs on a day, so the day reserves the
    # largest dispatched run rather than every one.
    dispatched: bool = False
    # False for a spender this package's client does not carry (the agent cells'
    # MCP server, interactive sessions): its share is reserved, not enforced.
    enforced: bool = True

    @property
    def per_day(self) -> int:
        """The lane's daily share: its run cap times its runs a day."""
        return self.per_run * self.runs_per_day


class CourtListenerBudget(BaseModel):
    """The ``courtlistener_budget`` section of ``tracking.yaml``: each lane's share.

    The account's ceilings are per token, and each process's limiter counts only
    its own requests, so the lanes share the account by a fixed split: the
    scheduled lanes' run caps times their runs a day, plus the largest
    dispatched run, stay under the account's daily ceiling.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    account_per_day: int = Field(gt=0)
    lanes: dict[str, CourtListenerLane] = Field(min_length=1)

    @property
    def reserved_per_day(self) -> int:
        """What one day can spend: every scheduled share plus the largest dispatched run."""
        scheduled = sum(lane.per_day for lane in self.lanes.values() if not lane.dispatched)
        dispatched = [lane.per_run for lane in self.lanes.values() if lane.dispatched]
        return scheduled + max(dispatched, default=0)

    @model_validator(mode="after")
    def _fits_the_account(self) -> Self:
        if self.reserved_per_day > self.account_per_day:
            raise ValueError(
                f"lane shares reserve {self.reserved_per_day} a day, "
                f"over the account's {self.account_per_day}"
            )
        return self

    def lane(self, name: str) -> CourtListenerLane:
        """The named lane's share; an unknown lane is an error, never an unbounded client."""
        if name not in self.lanes:
            raise KeyError(f"no CourtListener lane {name!r} in {TRACKING_FILENAME}")
        return self.lanes[name]


def load_courtlistener_budget(config_root: Path) -> CourtListenerBudget:
    """Read ``courtlistener_budget`` from ``config_root/tracking.yaml``; it must be present."""
    data = yaml.safe_load((config_root / TRACKING_FILENAME).read_text()) or {}
    return CourtListenerBudget.model_validate(data["courtlistener_budget"])


class FrontierCheckConfig(BaseModel):
    """The discovery frontier check's probes and alarm thresholds (`live.frontier_check`).

    The check confirms, at most once a UTC day inside the live cycle, that each
    of the current Term's numbering streams reached the Court's real frontier:
    it reads the Court's newest published lists, probes a fixed run of serials
    past the cursor, and re-probes serials the cursor skipped
    (`pipeline.discovery_frontier`), onboarding one that now serves and moving
    the cursor past an unserved run a served number lies beyond. Every
    request is a supremecourt.gov read at the live client's own pacing. Off by
    default, so a config that does not name the section spends nothing.
    """

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    # Serials probed past each stream's cursor. Sequential discovery stops at
    # `frontier_misses` consecutive unserved numbers, so a served number past
    # that run is one it cannot reach while the run stands. 0 skips the probe.
    lookahead: int = Field(default=10, ge=0, le=50)
    # Skipped serials (below the cursor, no corpus row) re-probed per stream per
    # reading, rotating through the stream's holes by day. 0 skips the re-probe.
    hole_reprobes_per_stream: int = Field(default=10, ge=0, le=50)
    # Onboard a skipped serial the re-probe finds serving, through the live
    # lane's own onboarding step, so a docket posted after the cursor passed its
    # number still enters the corpus. Off, the reading only reports it.
    onboard_serving_holes: bool = True
    # Cross an unserved run the look-ahead finds a served number past: onboard
    # the look-ahead's served numbers in order through the same step, any
    # ordinary intake ahead of the run included, and move the cursor onto the
    # last, so the walk resumes beyond the run and the unserved numbers in it
    # become skipped serials the re-probe returns to. At most `lookahead`
    # onboardings per stream per reading. A look-ahead with no served number
    # past a run onboards nothing: that intake is the walk's. Off, the reading
    # only reports the served number.
    cross_unserved_runs: bool = True
    # The Court's newest order lists and miscellaneous orders read for the
    # docket numbers they name. 0 reads no list, the Granted & Noted list
    # included.
    outside_documents: int = Field(default=5, ge=0, le=20)
    # Alarm when more than this many skipped serials of one stream now serve.
    hole_alarm_over: int = Field(default=5, ge=0)
    # Alarm when a stream's newest held docket is this many business days old:
    # the paid and application streams, the IFP stream, and every stream in the
    # summer recess (July through September).
    stall_business_days: int = Field(default=3, ge=1)
    ifp_stall_business_days: int = Field(default=7, ge=1)
    recess_stall_business_days: int = Field(default=10, ge=1)
    # Alarm when a stream's stored reading is older than this many days: the
    # check itself has stopped running.
    stale_check_days: int = Field(default=3, ge=1)


class LiveConfig(BaseModel):
    """The ``live:`` section of ``tracking.yaml`` — the SCOTUS live channel.

    The supremecourt.gov docket JSON has no API budget, so these caps bound
    upstream politeness and coverage, not spend. At the model defaults (30/25) a
    full cycle stays around a minute; the deployed ``config/tracking.yaml`` runs a
    much larger cycle whose wall-clock is bounded by the run-pull live job's
    ``--max-run-seconds`` soft budget (it commits progress and resumes next
    cycle), so these counts are a per-cycle coverage ceiling, not a time bound.
    """

    model_config = ConfigDict(extra="ignore")

    # Pending petitions re-polled per cycle (the watchlist refresh rotation).
    max_cases_per_run: int = Field(default=30, ge=0)
    # Staleness bound on the refresh rotation, days: a docket last live-polled
    # longer ago than this leads the next cycle (stalest first) ahead of the
    # priority tiers, so no single tier can hold the per-cycle cap
    # indefinitely. Must exceed the time the cap needs to sweep the polled
    # watchlist once, or the overdue tier is never empty and the priority
    # tiers stop governing; 0 disables the bound.
    max_poll_staleness_days: int = Field(default=7, ge=0)
    # The most of each cycle's cap the overdue tier may take. A backlog larger
    # than this drains over several cycles instead of displacing the
    # distributed petitions, whose order-list results are due within days.
    max_overdue_per_run: int = Field(default=100, ge=1)
    # Slots of each cycle's cap kept for rows the channel has never polled,
    # oldest Term first. Inside the tiers the current Terms always fill the
    # cap, so without a reserve an older Term's never-polled row is never
    # reached. Yields only to the overdue tier, so it displaces the cycle's
    # tail, the last-reached conference's most recently polled petitions while
    # those fill the cap; at most half the cap; 0 disables it.
    never_polled_reserve_per_run: int = Field(default=0, ge=0)
    # Days after a conference by which its order list has issued (the Monday
    # after a Friday conference, Tuesday after a Monday holiday; the first
    # Monday of October after the long conference). A still-pending petition
    # live-polled later than this past its conference date has had that order
    # list read, so it leaves the distributed tier for the Term tiers until a
    # relist or new distribution gives it a later conference; without this a
    # held, CVSG, or rescheduled petition leads every cycle indefinitely on its
    # past date. Sized for the
    # long conference's week-long gap, so a Friday conference's held rows keep
    # leading for up to five days past their Monday order list; lowering it to
    # 3 would demote long-conference rows before their order list is read.
    order_list_lag_days: int = Field(default=7, ge=0)
    # Rows per cycle polled ahead of both rotations because an order document
    # of the last `order_named_lookback_days` days names them and still owes
    # them a poll (`live._order_named_pass`): petitions inside
    # `max_cases_per_run`, applications inside `max_applications_per_run`. The
    # cycle fetches the Court's order listings and those days' PDFs to learn
    # the names. 0 disables the pass and the fetches with it.
    order_named_per_run: int = Field(default=0, ge=0)
    # Days of order documents the pass reads, today's included. A petition is
    # owed until a poll dated after its order, which the next day's first cycle
    # makes, so for it the days past the first only cover cycles that failed.
    # An application is owed while it is unresolved, so the window is also how
    # long the pass waits for the Court to post the order to its docket.
    order_named_lookback_days: int = Field(default=3, ge=0, le=14)
    # Days after its argument that a docket leads the petition rotation while
    # its stored transcript has not yet opened the post-argument moment
    # (`live._transcript_owed_pass`). The transcript pass runs last in a cycle
    # and the moment is minted by the case's next poll, so the cycle after the
    # one that stored the transcript polls the case first. One poll mints the
    # moment and clears the row; a row whose poll fails leads again each cycle,
    # and the window bounds that. 0 disables the pass.
    transcript_lead_days: int = Field(default=0, ge=0, le=30)
    # New petitions onboarded from the Term's numbering frontier per cycle.
    max_new_cases_per_run: int = Field(default=25, ge=0)
    # Unresolved interim applications re-polled per cycle (the application
    # rotation; recent Terms first, then stalest). A changed, still-unresolved
    # substantive application in predict scope queues predict on the poll
    # (daily-debounced); the rest is ground-truth collection.
    max_applications_per_run: int = Field(default=10, ge=0)
    # Oldest October Term the refresh rotation reaches — the reachability
    # probe's floor (docs/live-sources.md): full JSON coverage OT2017+.
    term_floor_year: int = Field(default=2017, ge=1925)
    # Polite-client pacing between requests, seconds.
    throttle_seconds: float = Field(default=1.0, gt=0)
    # Consecutive 404s that mark a numbering stream's frontier (serials are
    # assigned sequentially; the tolerance bridges an occasional withheld one).
    frontier_misses: int = Field(default=2, ge=1)
    # Per-document cap on extracted text stored in the corpus: petitions
    # run 30-300 pages, and the cap is what keeps the corpus blob's growth sane.
    # ~150k characters is roughly 40 dense pages — the petition's argument in
    # full for a typical filing; a longer one is stored truncated (and flagged).
    # An argument transcript keeps twice it (`documents.text_cap_for_kind`).
    document_text_cap: int = Field(default=150_000, ge=1_000)
    # Cases per cycle whose stored documents the freshness pass may fetch for
    # (`live.refresh_stale_documents`): a polled, predict-relevant case not
    # provisioned on a trigger whose stored set lacks a link the docket now
    # selects. A spend cap on filing downloads, not a refusal — a case past it
    # is owed again the next cycle. 0 disables the pass.
    document_freshness_per_run: int = Field(default=20, ge=0)
    # Predict-relevant cases the cycle did not poll that the freshness pass also
    # checks, from their stored live payloads (`corpus.freshness_carryover_rows`),
    # so a stale case the cap declined is reached again before its next poll. A
    # bound on content-store reads (a manifest and a payload per case), not on
    # downloads, which stay under `document_freshness_per_run`. 0 disables.
    document_freshness_carryover_rows: int = Field(default=300, ge=0)
    # Transcripts per cycle the argument-transcript pass may download
    # (`live.fetch_argument_transcripts`): the oral argument transcripts the
    # Court lists for the current and previous October Term that the corpus does
    # not hold. A spend cap, not a refusal — a transcript past it is owed again
    # next cycle. 0 disables the pass, its sittings back-fill with it.
    argument_transcripts_per_run: int = Field(default=5, ge=0)
    # Days after the July docket-number roll during which discovery also probes
    # the *outgoing* Term (`supremecourt.current_docket_term`). At the roll new
    # filings take the incoming Term's prefix, so the primary probe leaves the
    # outgoing Term's tail — a late filing onto it — which the historical walker
    # does not recover (it advances its cursor over the serial while still
    # pending). The window catches that tail at the source; 0 disables the grace
    # probe. A conservative default — a couple of months comfortably covers the
    # observed late-filing tail; the `le` cap keeps it a *window*, since a value
    # past ~182 would make dual-Term probing year-round.
    outgoing_term_grace_days: int = Field(default=60, ge=0, le=182)
    frontier_check: FrontierCheckConfig = Field(default_factory=FrontierCheckConfig)

    @model_validator(mode="after")
    def _reserve_leaves_most_of_the_cycle(self) -> Self:
        """Refuse a never-polled reserve over half the cycle's cap.

        The reserve displaces distributed petitions once they fill the cap, so
        one sized near the cap would starve the order-list re-reads.
        """
        if self.never_polled_reserve_per_run * 2 > self.max_cases_per_run:
            raise ValueError(
                f"never_polled_reserve_per_run ({self.never_polled_reserve_per_run}) "
                f"exceeds half of max_cases_per_run ({self.max_cases_per_run})"
            )
        return self


def load_live_config(config_root: Path) -> LiveConfig:
    """Read the live channel's settings from ``config_root/tracking.yaml``.

    Falls back to defaults if the file or its ``live`` section is absent,
    mirroring :func:`load_pull_config`.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return LiveConfig.model_validate((data or {}).get("live", {}))


class SweepCapsConfig(BaseModel):
    """The ``historical.sweep_caps`` block — per-window caps on run-seed's standing sweeps.

    Three standing sweeps on the walker's daily window converge index columns no
    channel revisits, each reading only the pulled blob and the content store the
    window already holds: ``normalize-docket-markings --sweep``,
    ``backfill-response-fields --sweep`` and ``backfill-decision-record --sweep``.
    A fourth, ``stamp-order-votes --sweep``, stamps settled order-list votes onto
    committed outcomes in the same window's split jobs (it fetches the Court's
    orders, so it runs beside the walk rather than inside it). A fifth,
    ``ocr-recover-petitions --sweep``, reads scanned filings by OCR in split jobs
    of its own on every window, forward-cell candidates first. A sixth,
    ``backfill-opinion-record --sweep``, reads the current and previous Term's
    opinions into the per-opinion record in the daily window's split jobs,
    and is sliced in its parse, where the fetches are: its unit is documents
    fetched, two thirds newest decision first and the rest rotated through the
    older rows.
    A cap is a **slice**, not a refusal: a window writes at most this many rows of
    its class — the index sweeps in ``case_id`` order, the vote sweep oldest order
    date first, the OCR sweep in the order :mod:`fedcourtsai.pipeline.ocr_sweep`
    sets — and leaves the rest as ``remaining`` on its ledger line for the
    next window. Beside it a **ceiling** refuses: a class
    found larger than it is written not at all, and the step fails, so a widened
    predicate stops rather than draining at the cap's pace. The dispatched passes
    on run-repair carry their blast-radius bounds, which refuse on the count a
    maintainer read and approved.
    """

    model_config = ConfigDict(extra="forbid")

    # Rows whose stored docket number still carries the capital-case marking,
    # rewritten to the marking-free spelling per window.
    docket_markings: int = Field(default=50, ge=1, le=1000)
    # Rows gaining a dated response / merits-brief signal per window.
    response_fills: int = Field(default=50, ge=1, le=1000)
    # Granted rows gaining a merits decision record (argued date and/or
    # decision method) per window.
    decision_fills: int = Field(default=50, ge=1, le=1000)
    # Cert and interim outcomes gaining an order-list vote record per window.
    order_votes: int = Field(default=200, ge=1, le=2000)
    # Scanned filings re-fetched and read by OCR per window
    # (`ocr-recover-petitions --sweep`). Its unit is runner minutes, not rows,
    # so it is small. The bound sits below the handoff models' own item limit.
    ocr: int = Field(default=10, ge=1, le=200)
    # Opinion documents fetched and read per window into the per-opinion
    # record (`backfill-opinion-record --sweep`). Its unit is fetches from the
    # Court's site, about four seconds each, so it is small.
    opinion_record: int = Field(default=15, ge=1, le=200)
    # Each sweep's refusing ceiling on the WHOLE class it finds, before the
    # slice: above it the window writes nothing and the step fails, because a
    # class that size is a widened predicate rather than a backlog to drain.
    # The OCR sweep's is the exception: above it the window holds the backlog
    # and still reads the forward share (`fedcourtsai.pipeline.ocr_sweep.forward_slice`),
    # and its refusal is `ocr_forward_ceiling`, on the forward share alone.
    docket_markings_ceiling: int = Field(default=500, ge=1, le=10_000)
    response_fills_ceiling: int = Field(default=500, ge=1, le=10_000)
    decision_fills_ceiling: int = Field(default=500, ge=1, le=10_000)
    order_votes_ceiling: int = Field(default=1500, ge=1, le=10_000)
    ocr_ceiling: int = Field(default=500, ge=1, le=10_000)
    # The OCR sweep's refusal: a forward share above it fails the window whole.
    ocr_forward_ceiling: int = Field(default=50, ge=1, le=10_000)
    opinion_record_ceiling: int = Field(default=200, ge=1, le=10_000)

    @model_validator(mode="after")
    def _ceiling_admits_the_cap(self) -> Self:
        for name in (
            "docket_markings",
            "response_fills",
            "decision_fills",
            "order_votes",
            "ocr",
            "opinion_record",
        ):
            if getattr(self, f"{name}_ceiling") < getattr(self, name):
                raise ValueError(f"sweep_caps.{name}_ceiling must be at least sweep_caps.{name}")
        if self.ocr_forward_ceiling < self.ocr:
            raise ValueError("sweep_caps.ocr_forward_ceiling must be at least sweep_caps.ocr")
        return self


def require_sweep_slice(limit: int | None, ceiling: int | None) -> None:
    """Refuse a non-positive sweep slice or ceiling from a code caller.

    The config's own bounds cover the command; a library caller passing ``0``
    would plan nothing and a negative slice would cut from the other end of the
    class, so both are refused where the bound is applied.
    """
    for name, value in (("limit", limit), ("ceiling", ceiling)):
        if value is not None and value < 1:
            raise ValueError(f"{name} must be a positive row count, got {value}")


class LinkSourceConfig(BaseModel):
    """``historical.link_source``: the Terms whose document links are borrowed.

    The Court's docket JSON names no document address below
    ``document_floor_term``, though the Court still serves the documents. The
    document back-fill's link-source mode (``backfill-documents --link-source``)
    reads those addresses from CourtListener's Supreme Court entries
    (:mod:`fedcourtsai.pipeline.court_links`) for the Terms listed here.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    # Two-digit October Terms whose dockets the mode addresses. Empty switches
    # the mode off: the command refuses it.
    terms: list[int] = Field(default_factory=list)
    # A floor the back-fill read on the Court's JSON alone says nothing of what
    # the link source holds, so the mode takes back into its class the rows
    # whose floor was stamped before this day. A row the mode itself reads at a
    # floor is stamped on or after it and stays out, which is what lets the
    # class drain. None takes none back.
    readmit_floors_probed_before: date | None = None
    # Pages of entries (twenty a page) one upstream docket row may cost. A
    # longer docket fails its candidate rather than lending part of its links.
    max_entry_pages: int = Field(default=15, ge=1, le=100)

    @field_validator("terms")
    @classmethod
    def _terms_two_digit(cls, terms: list[int]) -> list[int]:
        bad = [t for t in terms if not 17 <= t <= 99]
        if bad or len(set(terms)) != len(terms):
            raise ValueError(f"terms must be distinct two-digit October Terms >= 17: {terms}")
        return terms


class HistoricalConfig(BaseModel):
    """The ``historical:`` section of ``tracking.yaml`` — the historical Term walker.

    Drives ``fedcourts historical-terms`` (the run-seed workflow): a
    sequential reverse-chronological walk of past Terms over the
    supremecourt.gov docket JSON that accumulates resolved outcomes for the
    statpack's per-Term base rates and the cert back-test set.

    **Every decided petition is ingested**, and there is deliberately no sampling
    knob: the walk must probe a serial before it can read the disposition, so
    declining to store one never saved a fetch — it only cost every rate computed
    over the result a denominator it had to reconstruct from weights. Sampling
    belongs where the cost actually is, at predict/evaluate selection, which draws
    from the corpus rather than being bounded by it, and where it is reversible.
    No API budget: the caps bound per-invocation wall clock and upstream politeness.
    """

    model_config = ConfigDict(extra="ignore")

    # Two-digit October Terms to walk, newest first. Floor OT2017 — the
    # reachability probe's full-JSON floor (docs/live-sources.md). The head
    # tracks the *docket* Term, which rolls the July before the Term opens
    # (see `supremecourt.current_docket_term`).
    terms: list[int] = Field(default=[26, 25, 24, 23, 22, 21, 20, 19, 18, 17])
    # Docket-JSON probes per invocation = the historical loop's checkpoint chunk
    # (~10 min at the polite 1 req/s; document fetches ride on top).
    max_probes_per_run: int = Field(default=600, ge=0)
    # Per-invocation wall-clock backstop, minutes, checked between serials.
    max_run_minutes: float = Field(default=20.0, gt=0)
    # Consecutive 404s that mark a (Term, stream)'s frontier — for a finished
    # Term, the end of its docket sequence.
    frontier_misses: int = Field(default=2, ge=1)
    # Polite-client pacing between requests, seconds.
    throttle_seconds: float = Field(default=1.0, gt=0)
    # Oldest two-digit Term whose ingested petitions get their filed documents
    # fetched: links are a rolling ~5-Term window upstream, near-zero
    # before ~OT2021, so older Terms load as metadata+proceedings-only rows.
    document_floor_term: int = Field(default=21, ge=0, le=99)
    # Per-document cap on extracted text stored in the corpus (see `live:`).
    document_text_cap: int = Field(default=150_000, ge=1_000)
    # Per-window caps on the daily window's fill sweeps (`SweepCapsConfig`).
    sweep_caps: SweepCapsConfig = Field(default_factory=SweepCapsConfig)
    # The Terms below the floor whose document links are borrowed (`LinkSourceConfig`).
    link_source: LinkSourceConfig = Field(default_factory=LinkSourceConfig)

    @model_validator(mode="after")
    def _link_source_below_the_floor(self) -> HistoricalConfig:
        above = [t for t in self.link_source.terms if t >= self.document_floor_term]
        if above:
            raise ValueError(
                f"link_source.terms must be below document_floor_term "
                f"({self.document_floor_term}): {above}"
            )
        return self

    @field_validator("terms")
    @classmethod
    def _terms_in_served_range(cls, terms: list[int]) -> list[int]:
        # OT2017 is the probe-established floor; two-digit Term form above it.
        bad = [t for t in terms if not 17 <= t <= 99]
        if bad:
            raise ValueError(f"terms must be two-digit October Terms >= 17: {bad}")
        return terms


def load_historical_config(config_root: Path) -> HistoricalConfig:
    """Read the Term walker's settings from ``config_root/tracking.yaml``.

    Falls back to defaults if the file or its ``historical`` section is absent,
    mirroring :func:`load_live_config`.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return HistoricalConfig.model_validate((data or {}).get("historical", {}))


def load_courts(config_root: Path) -> list[str]:
    """The tracked courts from ``config_root/tracking.yaml`` (``courts:``).

    The scope ``pull`` keeps current. Returns an empty list if the file or its
    ``courts`` key is absent, so callers degrade to a no-op rather than
    crashing on missing config.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    courts = (data or {}).get("courts", []) or []
    return [str(c).strip() for c in courts if str(c).strip()]


class PredictScope(StrEnum):
    """The prediction-scope gate the agentic predict/evaluate fan-out honors.

    Ingestion is always full-coverage; this restricts only the
    expensive predict/evaluate stages (see ``docs/data-pipeline.md``).
    """

    # Only SCOTUS dockets (`court == "scotus"`) are in-scope — the cost gate.
    # Originating court-of-appeals dockets are ingested for context and
    # retrieval but not predicted, unless an enabled prediction slice
    # (`PredictConfig.slices`) names the docket.
    scotus_docket = "scotus_docket"
    # No gate: every changed case with open events is in-scope (dev / back-testing).
    all = "all"


class PredictConfig(BaseModel):
    """The ``predict`` section of ``config/tracking.yaml`` — the fan-out gate.

    Models just the keys the predict/evaluate seams enforce; extra keys (the
    parallelism / skip-resolved knobs the workflow reads) are ignored.
    """

    model_config = ConfigDict(extra="ignore")

    # Which cases the agentic stages run on; `scotus_docket` is the default.
    scope: PredictScope = PredictScope.scotus_docket
    # The committed lower-court slices `scotus_docket` also admits, by id from
    # `fedcourtsai.prediction_slices.SLICES`: each admits exactly the dockets its
    # list names, as its own population. Empty (the default) admits no slice, so
    # the scope is the SCOTUS docket alone.
    slices: list[str] = Field(default_factory=list)

    @field_validator("slices")
    @classmethod
    def _known_slices(cls, value: list[str]) -> list[str]:
        return check_slice_ids(value)

    # Salience-INDEPENDENT hard cap on predict cells (predictor x case x event
    # matrix jobs) queued into one run. A backstop *below* the salience gate, not
    # part of it: it holds regardless of what selection did, so a selection that
    # fails open — the failure mode behind a past cost breach — still cannot fan
    # out an unbounded run. It bounds two things at once: GitHub's 256-job matrix
    # ceiling (a wider matrix is rejected outright, losing the whole run) and the
    # run's worst-case model spend. Enforced after scope filtering, in
    # `cap_predict_cells`, by dropping whole overflow cases (never splitting a
    # case's engines — a determinism / simplicity choice now that predict has a
    # per-predictor already-predicted skip, so a deferred case is a single clean
    # re-queue unit rather than partial admission tracked per engine) in a
    # deterministic, salience-independent order (ascending ``case_id``, a LEXICAL
    # sort over the ``court/docket`` string — numeric-ascending only within a
    # uniform docket digit width). A dropped case is deferred, never destroyed: it
    # keeps its place in the corpus predict queue and re-queues on a later cycle.
    # Default 240 = 80 fully-tournamented cases x 3 engines, 16 under the 256
    # ceiling; `ge=1` because a volume backstop that can be zeroed is not a
    # backstop.
    max_predict_cells_per_run: int = Field(default=240, ge=1)
    # The poison-pill backstop the live selection sweep's daily `predict_queued_at`
    # debounce lacks (counted from the committed `attempt.json` failure facts, see
    # `matrix.cell_failure_count`): once a (predictor, event) cell has been recorded
    # failed this many times, the sweep stops re-queuing it — so one cell that fails
    # every attempt (a persistent quota wall, a malformed record) cannot re-queue
    # forever. Keyed on cell identity, so a retry under a newer process version
    # still counts against the same cap. 0 disables the cap (every unpredicted cell
    # re-queues, as before). The predict mirror of
    # `EvaluateConfig.max_attempts_per_cell`; sized a few attempts above the
    # runner's in-request retry so a genuinely transient streak still gets several
    # cross-cycle retries before the cell is given up.
    max_attempts_per_cell: int = Field(default=5, ge=0)


def load_predict_config(config_root: Path) -> PredictConfig:
    """Read the prediction-scope gate from ``config_root/tracking.yaml``.

    Falls back to defaults (the gate on) if the file or its ``predict`` section is
    absent, so the cost gate stays conservative rather than failing when config is
    missing.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return PredictConfig.model_validate((data or {}).get("predict", {}))


class SalienceConfig(BaseModel):
    """The ``salience`` section of ``config/tracking.yaml`` — the selection knobs.

    Capacity ``N`` is the funding dial (see ``docs/budget.md``); it is a
    guaranteed *floor* of ranked picks per conference, not a hard ceiling —
    carve-outs and the sticky latch may push the realized count above it. The
    long conference (the Term's opening conference) carries a larger cap because
    it clears the summer backlog at once. ``floor`` is the always-include
    salience threshold (the relist-2 / CVSG grant-rate band).

    ``base_rate_lookback_terms`` is the one non-selection knob here: it bounds the
    segment base-rate window the evaluator and the cert back-test score skill
    against (``0`` = every prior Term). It lives beside the band knobs because the
    band is what it conditions on — but it governs **two** baselines on two
    different Term axes: the salience segment rate (docket-number Term) and the
    merits disturbed rate (grant Term,
    :func:`fedcourtsai.pipeline.base_rates.merits_base_rate`, which is not a
    salience product at all). Ten Terms means a different window on each. Moving
    this re-bases every published skill number on both stages at once, so a
    change here is a reviewable diff for figures well beyond salience.
    """

    model_config = ConfigDict(extra="ignore")

    per_conference_capacity: int = Field(default=4, ge=0)
    long_conference_capacity: int = Field(default=8, ge=0)
    floor: float = Field(default=0.28, ge=0.0, le=1.0)
    # The caption-banded arrival cohort's random-slice rate: the fraction of
    # eligible arrivals the deterministic draw (`salience.arrival_draw`,
    # keyed on the frozen draw literal, never the active version) selects at
    # docketing. The slice is load-bearing — its unbiased predicted population
    # is what makes forward skill numbers transfer to live prospective use —
    # and it is sized against that purpose, not against class measurement
    # (class rates are census quantities at the full population's n). At the
    # shipped 0.05 over ~1,500 paid arrivals/Term: ~75 cases (~$1,275 at the
    # $17/case planning rate), the reviewed sizing. Effectively frozen once
    # the cohort begins (a mid-Term change makes the realized population a
    # union across rates); 0 disables the slice (sal-v1 behavior). The slice's
    # filing window ends at `salience.ARRIVAL_SLICE_UNTIL`, so the realized n
    # is the window's, under the Term's ~75.
    arrival_sample_rate: float = Field(default=0.05, ge=0.0, le=1.0)
    # Bounds the live cycle's selection sweep (selected petitions with open,
    # never-predicted events — the rescue/catch-up/retry path). Each swept case
    # costs one docket fetch plus document provisioning at the polite ~1 req/s,
    # so the cap keeps the sweep a small tail on the cycle; the backlog drains
    # across cycles under the sticky latch.
    sweep_cases_per_cycle: int = Field(default=25, ge=0)
    # A relist (not a first distribution) inside this many days of the case's
    # last ``predict_queued_at`` stamp is administrative churn, not a materially
    # different posture, so the live cycle suppresses re-queuing it while
    # capacity is enforced (gated scope + a salience config). The default of 1
    # suppresses only a same-day repeat (the observed failure mode: a petition
    # re-tournamented hours after its first prediction); 0 disables suppression,
    # so every relist queues unconditionally.
    relist_requeue_cooldown_days: int = Field(default=1, ge=0)
    # The lookback window for the salience-band segment base rate
    # (``fedcourtsai.pipeline.evaluate.segment_base_rate``): how many October Terms
    # immediately preceding a case's own Term may contribute to its band's pooled
    # grant rate. 0 = unbounded — every prior Term in the statpack — and is the
    # absent-file fallback only; the shipped config value is 10, matching
    # ``statpack.markdown_terms``. A bound trades variance for
    # bias: the high band carries only ~66-137 weighted-resolved petitions per Term,
    # so a short window is noisy, while a long one assumes the Court's grant
    # behaviour is stationary across the whole walked range. Per-Term high-band
    # rates measured on sal-v3 segments run 24.2%-42.4% on those counts — too thin
    # to tell drift from sampling either way, and sal-v4, sal-v6, sal-v7, sal-v8, sal-v9
    # and the active sal-v10 re-read that band under a narrower distribution parse, so both the
    # range and the counts
    # above re-base at the next statpack rebuild — which is why the window is stated rather than
    # defaulted (see docs/salience.md, *Base rates &
    # baselines for the predicted segment*). Moving this re-bases every forward
    # Brier skill number and every
    # `cert-backtest.json` per-band skill at once, which is exactly why it is config
    # rather than a constant. Counted in Term *years*, not statpack rows.
    base_rate_lookback_terms: int = Field(default=0, ge=0)
    # Cap on interim-docket tournament slots (stays, injunctions —
    # docs/salience.md, *The interim docket*), a quota of its own beside the
    # per-conference capacity. Enforced by the selection pass
    # (pipeline.salience.plan_cohorts): pending substantive applications fill up
    # to this many reserve slots per pass, and a slot in use takes nothing from
    # a conference cohort's rank fill.
    interim_reserve_slots: int = Field(default=5, ge=0)
    # Age-out horizon for an interim reserve slot, in days from the application's
    # filing date to the selection pass's own date (docs/salience.md, *The
    # interim docket*). A pending occupant filed more than this many days before
    # the pass keeps its latch but stops counting against
    # ``interim_reserve_slots``, and a pending application past it does not
    # contend for a slot. 0 disables the age-out.
    interim_reserve_age_out_days: int = Field(default=180, ge=0)

    @model_validator(mode="after")
    def _long_conference_is_not_smaller(self) -> Self:
        """Guard a fat-finger: the long conference must not carry a smaller cap."""
        if self.long_conference_capacity < self.per_conference_capacity:
            raise ValueError(
                "long_conference_capacity must be >= per_conference_capacity "
                f"({self.long_conference_capacity} < {self.per_conference_capacity})"
            )
        return self


def load_salience_config(config_root: Path) -> SalienceConfig:
    """Read the salience selection knobs from ``config_root/tracking.yaml``.

    Falls back to the field defaults if the file or its ``salience`` section is
    absent. The capacity defaults mirror the shipped ``config/tracking.yaml``
    sizing — capacities that bind at typical cohort sizes and fit the
    bootstrapping spend envelope (``docs/budget.md``) — so a config-less run
    keeps the gate a spend control rather than un-binding it. (The lookback
    keeps its deliberately conservative unbounded fallback; see the field.)
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return SalienceConfig.model_validate((data or {}).get("salience", {}))


class StatpackConfig(BaseModel):
    """The ``statpack`` section of ``config/tracking.yaml`` — publication knobs.

    ``metrics/statpack.json`` always carries every Term and every bucket; these
    bound only what the Markdown artifact renders. That is not merely cosmetic:
    ``metrics/statpack.md`` is the surface the predict and evaluate prompts send
    agents to anchor on, so ``markdown_terms`` bounds the agent stratum's
    base-rate lookback *as instructed* — the sibling of
    :attr:`SalienceConfig.base_rate_lookback_terms`, which bounds the same window
    in code for the baseline those agents are scored against. The bound is
    conventional rather than a capability limit: ``statpack.json`` sits in the
    same checkout and carries every Term. Separate fields with separate defaults
    on purpose; ``docs/salience.md`` records that the two are configured to the
    same window so the scored baseline and the rendered table cannot silently
    diverge.
    """

    model_config = ConfigDict(extra="ignore")

    # How many recent Terms the per-Term detail tables in `metrics/statpack.md`
    # render (the JSON carries them all). 10 spans a decade of cert practice while
    # keeping the document prompt-sized; 0 renders every Term.
    markdown_terms: int = Field(default=10, ge=0)


def load_statpack_config(config_root: Path) -> StatpackConfig:
    """Read the statpack publication knobs from ``config_root/tracking.yaml``.

    Falls back to the shipped defaults when the file or its ``statpack`` section is
    absent, so the artifact still renders rather than failing.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return StatpackConfig.model_validate((data or {}).get("statpack", {}))


class EvaluateConfig(BaseModel):
    """Knobs for the evaluate backlog deriver (`tracking.yaml`'s `evaluate` section)."""

    model_config = ConfigDict(extra="ignore")

    # Bounds how many cases the backlog deriver queues per cycle. NOT a politeness
    # limit like the selection sweep's — the deriver reads the git ledger and the
    # corpus, no network — but a spend/PR-volume cap: each queued case fans out
    # one cell per not-yet-graded evaluator. The backlog drains across cycles,
    # stalest-stamped first, as gradings land and cases leave the level.
    backlog_cases_per_cycle: int = Field(default=25, ge=0)
    # The poison-pill backstop the `evaluate_queued_at` debounce lacks: once a
    # cell (evaluator, event) has been recorded failed this many times in the
    # committed `attempt.json` failure facts (counted by
    # `matrix.cell_failure_count`), the deriver stops
    # re-queuing it — so one cell that fails every attempt (a persistent quota
    # wall, a malformed record) cannot re-queue forever. Keyed on cell identity,
    # so a retry under a newer process version still counts against the same cap.
    # 0 disables the cap (every ungraded cell re-queues, as before). Sized a few
    # attempts above the client's in-request retry so a genuinely transient run of
    # failures still gets several cross-cycle retries before it is given up.
    max_attempts_per_cell: int = Field(default=5, ge=0)


def load_evaluate_config(config_root: Path) -> EvaluateConfig:
    """Read the evaluate backlog knobs from ``config_root/tracking.yaml``.

    Falls back to the defaults if the file or its ``evaluate`` section is absent.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return EvaluateConfig.model_validate((data or {}).get("evaluate", {}))


class SpendConfig(BaseModel):
    """The ex-post spend backstop (`tracking.yaml`'s `spend` section).

    The one control that reads what has actually been spent rather than bounding
    what a single decision or run may do — see :mod:`fedcourtsai.spend`. It gates
    both agentic stages, because the ceiling governs total inference spend rather
    than one stage's share.
    """

    model_config = ConfigDict(extra="ignore")

    # Trailing-window ceiling on measured inference spend, USD. `0` DISABLES the
    # backstop (the convention the other caps use), which is the default: adopting
    # it is a deliberate act, and a missing config can never wedge the pipeline.
    # Reaching the ceiling defers new cells — the queue is untouched and re-runs
    # next cycle — it never destroys queued work.
    ceiling_usd: float = Field(default=0.0, ge=0.0)
    # The window the ceiling applies over, days. Sized to the billing period the
    # ceiling is meant to protect rather than to a run: a per-run bound already
    # exists (`predict.max_predict_cells_per_run`), and what was missing is a
    # bound above it.
    window_days: int = Field(default=30, ge=1)


def load_spend_config(config_root: Path) -> SpendConfig:
    """Read the spend backstop's knobs from ``config_root/tracking.yaml``.

    Falls back to the defaults — i.e. **disabled** — if the file or its ``spend``
    section is absent, so a checkout without the section behaves exactly as before.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return SpendConfig.model_validate((data or {}).get("spend", {}))


class RunnerConfig(BaseModel):
    """The ``runner`` section of ``config/tracking.yaml`` — the agentic-cell retry
    governor.

    A predict/evaluate agent cell (:class:`fedcourtsai.pipeline.runner.AgenticRunner`)
    can fail on a *transient* fault — an HTTP 429 / quota-exceeded throttle, a 5xx
    upstream error, or a timeout — where a retry may well succeed. These bound the
    exponential backoff-and-jitter the runner applies before retrying such a
    failure. A *permanent* fault (a content-filter trip, a context-length blowout,
    an auth error) is deterministic and is never retried, so no cap here touches
    it — the split mirrors :func:`fedcourtsai.courtlistener.is_transient` and the
    ``pull`` governor's ``max_consecutive_transient_failures``. A **terminal
    quota** is permanent although it arrives throttle-shaped: an engine saying
    its own allowance is spent fails after one attempt
    (:class:`fedcourtsai.pipeline.runner.EngineQuotaExhausted`), since no wait
    inside this budget can clear it.
    """

    model_config = ConfigDict(extra="ignore")

    # Total attempts a transient-failing cell gets (1 = the first try only, i.e.
    # retries off). A few is enough: a 429/5xx that has not cleared after a
    # handful of exponentially-spaced waits is a degraded upstream, and each
    # extra attempt re-spends a full agent invocation's tokens and minutes.
    max_attempts: int = Field(default=3, ge=1)
    # Base of the exponential backoff, seconds: the wait before retry N is
    # ``base * 2**(N-1)`` (pre-jitter), so 2.0 gives ~2s, ~4s, ~8s, ….
    backoff_base_seconds: float = Field(default=2.0, gt=0)
    # Ceiling on any single backoff wait, seconds — including one honored from a
    # server ``retry-after``. Caps the exponential growth (and a long
    # ``retry-after``) so a retrying cell cannot sleep its way into the CI job
    # timeout, the same "don't let a wait read as a hang" bound the pull
    # client's ``courtlistener_max_wait`` enforces.
    backoff_max_seconds: float = Field(default=30.0, gt=0)

    @model_validator(mode="after")
    def _max_not_below_base(self) -> Self:
        """Guard a fat-finger: the ceiling must not sit below the base wait."""
        if self.backoff_max_seconds < self.backoff_base_seconds:
            raise ValueError(
                "backoff_max_seconds must be >= backoff_base_seconds "
                f"({self.backoff_max_seconds} < {self.backoff_base_seconds})"
            )
        return self


def load_runner_config(config_root: Path) -> RunnerConfig:
    """Read the agentic-cell retry governor from ``config_root/tracking.yaml``.

    Falls back to the defaults if the file or its ``runner`` section is absent, so
    the runner retries conservatively rather than failing when config is missing.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return RunnerConfig.model_validate((data or {}).get("runner", {}))


class SummariesConfig(BaseModel):
    """The ``summaries`` section of ``config/tracking.yaml`` — the case-summary lane.

    The plain-language summaries (``docs/case-summaries.md``) are display
    material produced by one model outside the prediction panel. The model is
    config rather than code so that changing it is a reviewed one-line diff, and
    every summary written afterwards names it in its own front matter.
    """

    model_config = ConfigDict(extra="ignore")

    # The Messages API model id. Must have a row in `pricing.MODEL_RATES`, since
    # the plan prices the run and each call's cost is recorded from its usage.
    model: str = "claude-sonnet-5"
    # Output cap per summary. A ~250-word summary is a few hundred tokens; the
    # cap is headroom, and a response that reaches it is rejected rather than
    # written (a summary cut mid-section is not a summary).
    max_output_tokens: int = Field(default=2000, ge=256)
    # Per-document character cap on what is sent to the model. Bounds the cost
    # of one outsized filing; the cut is marked in the text the model reads.
    max_document_chars: int = Field(default=100_000, ge=1_000)


def load_summaries_config(config_root: Path) -> SummariesConfig:
    """Read the summary lane's settings from ``config_root/tracking.yaml``.

    Falls back to the defaults if the file or its ``summaries`` section is absent.
    """
    path = config_root / TRACKING_FILENAME
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return SummariesConfig.model_validate((data or {}).get("summaries", {}))
