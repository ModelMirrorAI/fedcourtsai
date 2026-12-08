"""Write-once, browsable per-case content object store (corpus split, phase 1).

The corpus is a single ~1 GB SQLite blob that commingles two things with very
different lifetimes: tiny, mutated-every-run metadata (the scannable ``cases``
columns, scope, cursors) and huge, write-once bulk payloads (dated snapshots and
extracted document text). Because the index transport content-addresses the
*whole* file and a writer re-pushes it every run, the remote accumulates a
fresh ~1 GB object per run regardless of how few cases changed.

This module is the first step of splitting that blob: it stages each case's bulk
payloads as **browsable per-case objects** in S3, mirroring the git ledger's
``data/cases/<court>/<docket>/`` shape (see :mod:`fedcourtsai.paths`) so a human
can ``aws s3 ls`` a case and read its story. Only *changed* cases upload, so
storage scales with real case churn rather than run count.

Layout (under the configured ``s3://<bucket>/<prefix>``)::

    <court>/<docket_id>/
        case.json                              # the CorpusRow (facts + our tracking)
        events.json                            # the case's CorpusEvent list
        snapshots/<YYYY-MM-DD>.json            # dated point-in-time docket payload
        onboard/partial.json                   # an unfinished first read's pages (not a snapshot)
        documents/documents.json               # manifest: kind -> current text leaf
        documents/<kind>/<YYYY-MM-DD>-<digest>.txt   # extracted text (content-addressed leaf)
    scotus/opinions/OT<term>/<listing>-<digest>.json  # one opinion document's writings

**Write-once discipline.** Bulk content objects are never overwritten in place, so
"what did a cell see?" stays reproducible: document text leaves are
content-addressed (a superseding brief lands at a *new* key), as are the opinion
documents' writings. A dated snapshot has one key per day, which the day's last
writer holds; a CourtListener refresh leaves a stored live snapshot in place
(``pull.pull_case``), so on a day both channels read a docket the key holds the
Court's own.
``onboard/partial.json`` is working state rather than content: the pages a
watchlist docket's first whole read fetched before it stopped, kept so the next
run continues from them (:mod:`fedcourtsai.pipeline.watchlist_refresh`). It sits
outside ``snapshots/``, which is the only prefix a snapshot read lists, and its
body is not a docket, so nothing can read it as one; it is rewritten each time
the read stops further on and emptied when the docket's first snapshot lands.
``case.json`` / ``events.json`` / ``documents.json`` are small mutable manifests
overwritten as the case evolves — S3 object versioning retains their history, and
a consumer pins the exact content it read via the recorded object key + digest
(:class:`ObjectRef`). The store is
therefore append-friendly: it fits the read-write role's no-delete posture (see
SECURITY.md) — a mutable manifest is a new *version*, never a delete.

**Ours/theirs boundary is unchanged.** Everything staged here is CourtListener /
supremecourt.gov-derived raw fact, so it lives only in the access-gated bucket,
never public git — exactly as the SQLite corpus does today (see
docs/data-sources.md).

Phase 1 dual-writes: the four corpus write seams (:func:`fedcourtsai.corpus`
``upsert_rows`` / ``upsert_snapshot`` / ``upsert_documents`` / ``upsert_events``)
mirror here through the best-effort ``mirror_*`` helpers, reached via a single
process transport (:func:`active_transport`) so activation is purely the env flag
with no writer signature threading. It stays **gated on ``FEDCOURTS_CASESTORE_URL``**
(unset → :func:`active_transport` is ``None`` → every mirror call is a pure no-op,
the default and the state in every test that does not opt in) — so with the flag
off the pipeline is byte-for-byte unchanged, and a mirror failure with the flag on
only logs (it never breaks the SQLite write that is the phase-1 system of record).
An addressed store is a *write* target only inside a GitHub Actions job (where the
role scoping leaves the writer jobs as the only ones whose writes succeed): a store
the environment names mirrors only there, and only writes to the configured
corpus file (:func:`_mirror_transport`, :func:`mirrors_connection`),
so writer code run anywhere else, or against a temporary database, stays local.
The opinion-record writer is the one store writer that is not a mirror:
:func:`write_opinion_text` stores an object its corpus row then points at, so it
raises rather than logs (:func:`write_transport`).
``set_event_resolved`` also re-mirrors, so a resolved event's ``events.json`` stays
current. **Known gap:** the direct-``UPDATE`` writers on ``cases`` columns — scope
reconcile (``set_predict_excluded`` / ``normalize_predict_eligible``),
``backfill_live_signals``, the document back-fill's floor probe
(``stamp_document_floor_probe``, a direct ``UPDATE`` precisely so a row
hydrated from the payload-free index cannot re-mirror a body-less
``case.json`` over a stored opinion), the decision-below fill's cursor
(``stamp_decision_below_attempt`` and the re-read pass's
``clear_decision_below_attempts``, direct for the same reason), the bulk-cluster scrub
(``pipeline.bulk_scrub``, which nulls case-fact columns a store browser
reads), and the decision-date convergence
(``converge_denial_termination_dates``, which fills a denied petition's
``date_decided``), and the decision-record back-fill
(``pipeline.decision_record.backfill_decision_record``) — are *not* mirrored,
so ``case.json`` can lag the corpus until the case is next re-ingested. The lag
is longest on the decision-date convergence's population: nothing on the pull
or live rotations re-serves a resolved denied row, so only the walker's next
pass over that Term rewrites it through the upsert. Provisioning does not read ``case.json`` (only
snapshot/documents/events), so this does not affect the phase-3 casestore
provisioning parity; a later phase that builds the index from the store will close
it.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from . import paths
from .config import get_settings
from .corpus import (
    CaseDocument,
    CorpusEvent,
    CorpusRow,
    ReadConnection,
    corpus_db_path,
    documents_for_case,
    events_for_case,
    set_mirror_sink,
    set_payload_read_source,
)

logger = logging.getLogger(__name__)

# Bucket-relative default prefix, for a store URL that names only a bucket: the
# same segment an environment's base URL derives (:mod:`fedcourtsai.paths` owns
# the one definition, layout version included), so both spellings of the store's
# address land on the same objects.
DEFAULT_PREFIX = paths.CASESTORE_SEGMENT

_S3_URL_RE = re.compile(r"s3://(?P<bucket>[^/]+)(?:/(?P<prefix>.+?))?/*$")
# The short content digest that makes a document text leaf's key unique per
# distinct content (a superseding filing lands at a new key, never overwriting).
_LEAF_DIGEST_CHARS = 12


class CasestoreError(RuntimeError):
    """A casestore configuration or transport problem, surfaced with context."""


# --- transport seam -----------------------------------------------------------


class ObjectTransport(Protocol):
    """The whole-object transport seam, mirroring corpus_ranged's range seam.

    Everything above this (key layout, serialization, mirroring) is agnostic to
    what stores the bytes — swap the implementation for S3, or the in-memory one
    to run offline tests.
    """

    def put(self, key: str, body: bytes, *, if_absent: bool = False) -> None:
        """Store ``body`` at ``key``. When ``if_absent`` and the key already
        holds an object, skip the write (the leaf is content-addressed, so an
        existing key already holds identical bytes)."""

    def get(self, key: str) -> bytes | None:
        """The object at ``key``, or ``None`` if it does not exist."""

    def exists(self, key: str) -> bool:
        """Whether an object exists at ``key``."""

    def list_keys(self, prefix: str) -> list[str]:
        """Every stored key beginning with ``prefix`` (used to find the latest
        dated snapshot under a case's ``snapshots/`` — needs ``s3:ListBucket``)."""
        ...


@dataclass(frozen=True)
class ObjectVersion:
    """One stored version of an object, as the bucket's version listing gives it."""

    key: str
    version_id: str
    is_latest: bool
    last_modified: datetime


@runtime_checkable
class VersionedTransport(ObjectTransport, Protocol):
    """A transport that can also read an object's earlier versions.

    The bucket keeps versioning on, so a key written twice still holds the
    first body as a noncurrent version until the lifecycle rule expires it.
    Reading those is a separate capability from the store's ordinary reads
    (``s3:ListBucketVersions`` and ``s3:GetObjectVersion``), which only a
    recovery pass needs.
    """

    def list_versions(self, prefix: str) -> list[ObjectVersion]:
        """Every version of every key beginning with ``prefix``, delete markers excluded."""
        ...

    def get_version(self, key: str, version_id: str) -> bytes | None:
        """One version's bytes, or ``None`` if that version is gone."""
        ...


class InMemoryObjectTransport:
    """A dict-backed transport for tests (no network, no boto3)."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.puts = 0
        # Every body a key has held, oldest first, as a versioned bucket keeps them.
        self.history: dict[str, list[bytes]] = {}

    def put(self, key: str, body: bytes, *, if_absent: bool = False) -> None:
        if if_absent and key in self.objects:
            return
        self.objects[key] = body
        self.history.setdefault(key, []).append(body)
        self.puts += 1

    def list_versions(self, prefix: str) -> list[ObjectVersion]:
        return [
            ObjectVersion(
                key=key,
                version_id=str(index),
                is_latest=index == len(bodies) - 1,
                last_modified=datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=index),
            )
            for key, bodies in self.history.items()
            if key.startswith(prefix)
            for index in range(len(bodies))
        ]

    def get_version(self, key: str, version_id: str) -> bytes | None:
        bodies = self.history.get(key, [])
        index = int(version_id)
        return bodies[index] if 0 <= index < len(bodies) else None

    def get(self, key: str) -> bytes | None:
        return self.objects.get(key)

    def exists(self, key: str) -> bool:
        return key in self.objects

    def list_keys(self, prefix: str) -> list[str]:
        return [key for key in self.objects if key.startswith(prefix)]


class S3ObjectTransport:
    """Whole-object ``PutObject`` / ``GetObject`` against S3.

    Credentials and region come from the environment (the OIDC-assumed role in
    workflows, the developer's profile locally), exactly like the ranged reader
    and the whole-file corpus transport.
    """

    def __init__(self, bucket: str, *, prefix: str = "") -> None:
        # Deferred import: boto3 is heavyweight and only a transport that
        # actually goes to S3 should pay for it (matches S3RangeTransport).
        import boto3  # noqa: PLC0415
        from botocore.exceptions import ClientError  # noqa: PLC0415

        self._bucket = bucket
        self._prefix = prefix.strip("/")
        self._client = boto3.client("s3")
        self._ClientError = ClientError

    def _full_key(self, key: str) -> str:
        return f"{self._prefix}/{key}" if self._prefix else key

    def put(self, key: str, body: bytes, *, if_absent: bool = False) -> None:
        if if_absent and self.exists(key):
            return
        self._client.put_object(Bucket=self._bucket, Key=self._full_key(key), Body=body)

    def get(self, key: str) -> bytes | None:
        try:
            response = self._client.get_object(Bucket=self._bucket, Key=self._full_key(key))
        except self._ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"NoSuchKey", "404"}:
                return None
            raise
        return bytes(response["Body"].read())

    def exists(self, key: str) -> bool:
        try:
            self._client.head_object(Bucket=self._bucket, Key=self._full_key(key))
        except self._ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"NoSuchKey", "NotFound", "404"}:
                return False
            raise
        return True

    def list_keys(self, prefix: str) -> list[str]:
        full_prefix = self._full_key(prefix)
        strip = f"{self._prefix}/" if self._prefix else ""
        keys: list[str] = []
        paginator = self._client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self._bucket, Prefix=full_prefix):
            for obj in page.get("Contents", []):
                keys.append(obj["Key"].removeprefix(strip))  # back to a logical key
        return keys

    def list_versions(self, prefix: str) -> list[ObjectVersion]:
        full_prefix = self._full_key(prefix)
        strip = f"{self._prefix}/" if self._prefix else ""
        versions: list[ObjectVersion] = []
        paginator = self._client.get_paginator("list_object_versions")
        try:
            for page in paginator.paginate(Bucket=self._bucket, Prefix=full_prefix):
                for obj in page.get("Versions", []):
                    versions.append(
                        ObjectVersion(
                            key=obj["Key"].removeprefix(strip),
                            version_id=obj["VersionId"],
                            is_latest=bool(obj["IsLatest"]),
                            last_modified=obj["LastModified"],
                        )
                    )
        except self._ClientError as exc:
            raise self._version_read_refused(exc) from None
        return versions

    def _version_read_refused(self, exc: Any) -> Exception:
        """A refused version read as an error that names no account, role or bucket.

        The upstream message carries all three, and a maintenance command's
        output is teed into a public run summary.
        """
        code = exc.response.get("Error", {}).get("Code", "unknown")
        if code in {"AccessDenied", "403"}:
            return CasestoreError(
                "the store role may not read object versions "
                "(needs s3:ListBucketVersions and s3:GetObjectVersion)"
            )
        return CasestoreError(f"the store refused a version read ({code})")

    def get_version(self, key: str, version_id: str) -> bytes | None:
        try:
            response = self._client.get_object(
                Bucket=self._bucket, Key=self._full_key(key), VersionId=version_id
            )
        except self._ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"NoSuchKey", "NoSuchVersion", "404"}:
                return None
            raise self._version_read_refused(exc) from None
        return bytes(response["Body"].read())


def parse_s3_url(url: str) -> tuple[str, str]:
    """Split ``s3://<bucket>[/<prefix>]`` into ``(bucket, prefix)``.

    Raises :class:`CasestoreError` on anything that is not such a URL.
    """
    match = _S3_URL_RE.fullmatch(url)
    if match is None:
        raise CasestoreError(f"casestore URL {url!r} is not an s3://<bucket>[/<prefix>] URL")
    return match["bucket"], (match["prefix"] or "").strip("/")


def transport_from_settings() -> ObjectTransport | None:
    """Build the configured casestore transport, or ``None`` when dual-write is off.

    Reads the resolved store address — configured outright, or the casestore
    segment under the environment's base URL. Unset (or empty — a workflow
    passes an unset repo variable through as ``""``) means the case store is
    disabled and writers mirror nothing, the self-contained single-blob state.
    A bare bucket URL falls back to :data:`DEFAULT_PREFIX` so every spelling of
    the address serves the same layout.
    """
    url = get_settings().casestore_url
    if url is None or not url.strip():
        return None
    bucket, prefix = parse_s3_url(url.strip())
    return S3ObjectTransport(bucket, prefix=prefix or DEFAULT_PREFIX)


# --- process transport + best-effort mirroring --------------------------------
#
# The dual-write hooks in `fedcourtsai.corpus` reach the store through a single
# process-wide transport, so activation is purely the env flag — no writer
# signature threading. It is built lazily from settings once and cached; unset
# flag → None → every mirror call is a pure no-op (the default, and the state in
# every test that does not opt in).

# A one-slot container (not a rebindable module global) holds the cached
# transport, so the accessors need no `global` statement. Beside it, whether
# that transport came from the ambient settings or was injected in code: the
# remote-write gates below bind only the ambient one (see `_mirror_transport`).
_ACTIVE: dict[str, ObjectTransport | None] = {}
_AMBIENT: dict[str, bool] = {}


def active_transport() -> ObjectTransport | None:
    """The process-wide casestore transport (lazily built from settings, cached).

    A build failure (a malformed ``FEDCOURTS_CASESTORE_URL``, a boto3/region
    problem) disables the store — it logs and caches ``None`` rather than raising,
    so a fat-fingered flag can never crash an ingestion write.

    This is the *read* seam: payload reads use it wherever the store is
    addressed. Mirror writes go through :func:`_mirror_transport`, which adds
    the remote-write gates on top of it.
    """
    if "transport" not in _ACTIVE:
        _AMBIENT["ambient"] = True
        try:
            _ACTIVE["transport"] = transport_from_settings()
        except Exception as exc:  # broad by design: a bad flag disables, never crashes
            logger.warning("casestore: disabled — could not build transport: %s", exc)
            _ACTIVE["transport"] = None
    return _ACTIVE["transport"]


def set_active_transport(transport: ObjectTransport | None) -> None:
    """Override the process transport (tests / explicit wiring).

    An injected transport is the code's own choice of store rather than one
    the environment happened to name, so the ambient-only gates of
    :func:`_mirror_transport` and :func:`mirrors_connection` do not apply to it.
    """
    _ACTIVE["transport"] = transport
    _AMBIENT["ambient"] = False


def reset_active_transport() -> None:
    """Clear the cache so the next access rebuilds from settings (tests)."""
    _ACTIVE.clear()
    _AMBIENT.clear()


def transport_is_built() -> bool:
    """Whether the process transport has been resolved yet (never builds one).

    The read-only question :func:`active_transport` cannot answer without
    answering it — asking it would itself build the transport. Exists so a
    caller (or a test) can assert on the *unbuilt* state without reaching into
    this module's cache."""
    return "transport" in _ACTIVE


def payload_store_unavailable() -> bool:
    """Whether the corpus-split mode is on but no transport could be built.

    The one state in which payload reads answer *empty* rather than *absent*:
    with the split on, the blob holds no documents and no snapshots, so a
    failed transport build turns every payload read into a silent "nothing
    stored". :func:`active_transport` swallows the build failure by design — a
    fat-fingered flag must never crash an ingestion write — which is right for
    a writer and wrong for a reader whose whole answer is a census of what is
    stored.

    So a read that would report a *quantity* consults this first and refuses
    rather than reporting zero. Off the split mode this is always ``False``:
    SQLite is the system of record for payloads and its emptiness is real.
    Builds the transport if it has not been built (that is the question).
    """
    return get_settings().corpus_split and active_transport() is None


@contextmanager
def transport_override(transport: ObjectTransport | None) -> Iterator[None]:
    """Run a block with the process transport forced to ``transport``.

    Restores **exactly** the prior state on the way out, including the
    "not built yet" state — so a block that borrows the seam never forces a
    lazy build the process would otherwise have skipped, and never discards a
    transport its caller had set on purpose. Clearing instead would do both.
    """
    had = "transport" in _ACTIVE
    previous = _ACTIVE.get("transport")
    previous_ambient = _AMBIENT.get("ambient")
    set_active_transport(transport)
    try:
        yield
    finally:
        if had:
            _ACTIVE["transport"] = previous
        else:
            _ACTIVE.pop("transport", None)
        if previous_ambient is None:
            _AMBIENT.pop("ambient", None)
        else:
            _AMBIENT["ambient"] = previous_ambient


# Mutable one-slot state so each withheld-mirror warning fires once per
# process rather than once per mirrored object.
_MIRROR_WITHHELD = {
    "warned": False,
    "outside_actions": False,
    "not_enabled": False,
    "not_corpus": False,
}

# The variable the GitHub Actions runner sets to ``true`` in every job step.
_ACTIONS_MARKER = "GITHUB_ACTIONS"


def in_actions_job() -> bool:
    """Whether this process runs inside a GitHub Actions job step.

    The runner sets the marker itself in every job, so a workflow need not
    declare it, and a dev shell, a codespace or a bare script does not carry
    it. It is a context gate, not an authorization: the corpus-write
    credentials exist only in the writer jobs, and this keeps a process
    anywhere else from even attempting a remote write with whatever
    credential it holds.
    """
    return os.environ.get(_ACTIONS_MARKER) == "true"


def _transport_is_ambient() -> bool:
    """Whether the process transport was built from settings rather than injected."""
    return _AMBIENT.get("ambient", True)


def _warn_withheld_once(key: str, message: str) -> None:
    if not _MIRROR_WITHHELD[key]:
        logger.warning(message)
        _MIRROR_WITHHELD[key] = True


def _mirror_blocked() -> bool:
    """Whether mirror writes are withheld because the pointer override is set.

    The out-of-band corpus pointer redirects *reads* to another published
    blob; a mirror write in the same environment would derive mutable
    manifests from that state and land them on the configured store — the one
    write ``corpus-push``'s own refusal cannot reach. Reads are unaffected.
    Checked only after the transport guard (a mirror-off shell must stay a
    pure no-op), and warned once per process, not per object.
    """
    if get_settings().corpus_pointer is None:
        return False
    _warn_withheld_once(
        "warned", "casestore: mirrors withheld — the out-of-band corpus pointer override is set"
    )
    return True


def _mirror_transport() -> ObjectTransport | None:
    """The transport a mirror write may use, or ``None`` when mirrors are withheld.

    :func:`active_transport` plus the remote-write gates, in order:

    1. the store is addressed at all (else a pure no-op);
    2. the out-of-band pointer override is unset (:func:`_mirror_blocked`);
    3. an ambient transport — one the environment named — writes only inside
       a GitHub Actions job (:func:`in_actions_job`). A dev checkout, a
       codespace or a bare script whose environment names the store reads
       from it freely but never writes to it, whatever credential it holds,
       so a local run of writer code stays local. Warned once per process;
    4. inside a job, an ambient transport writes only where the job's workflow
       enabled remote writes (``remote_writes``), which only the corpus writer
       jobs do. A guard against accidents like gate 3, not an authorization —
       anything that runs code in a job can set it, and the role a job holds is
       what confines writes — but a predict, evaluate or analytics job that
       held a writable credential by mistake still attempts no write. Warned
       once per process: such a job's corpus writes are local by design, and a
       writer job that lost the switch is refused by ``corpus-push`` instead.

    An injected transport (:func:`set_active_transport`) skips gates 3 and 4: the code
    chose that store itself, which is what tests and explicit wiring do.
    """
    transport = active_transport()
    if transport is None:
        return None
    if _mirror_blocked():
        return None
    if _transport_is_ambient() and not in_actions_job():
        _warn_withheld_once(
            "outside_actions",
            "casestore: mirrors withheld — remote content-store writes run only "
            "inside a GitHub Actions job; this run's corpus writes stay local",
        )
        return None
    if _transport_is_ambient() and not get_settings().remote_writes:
        _warn_withheld_once(
            "not_enabled",
            "casestore: mirrors withheld — this job's workflow does not enable "
            "remote writes; its corpus writes stay local",
        )
        return None
    return transport


def _main_database_file(conn: ReadConnection) -> Path | None:
    """The file behind ``conn``'s main schema, or ``None`` (in-memory, temporary,
    or a connection that is not SQLite)."""
    try:
        rows = conn.execute("PRAGMA database_list").fetchall()
    except Exception:  # broad by design: a non-SQLite connection names no file
        return None
    for row in rows:
        if row[1] == "main":
            return Path(row[2]) if row[2] else None
    return None


def mirrors_connection(conn: ReadConnection) -> bool:
    """Whether a corpus write on ``conn`` may mirror to the content store.

    The per-connection half of the remote-write gate, which the corpus write
    seams consult before mirroring. An ambient transport mirrors only writes to
    **the configured corpus file** — the blob under the corpus root that the
    pointer publishes. A write to any other SQLite database (a temporary or
    scratch file, an in-memory database) is local by construction: its rows
    are not the corpus, so they never land in the store the environment
    names. Warned once per process.

    ``False`` whenever :func:`_mirror_transport` withholds, so a disabled store
    reads nothing back. An injected transport mirrors any connection, as with
    :func:`_mirror_transport`.
    """
    if _mirror_transport() is None:
        return False
    if not _transport_is_ambient():
        return True
    target = _main_database_file(conn)
    configured = corpus_db_path(get_settings().corpus_root)
    if target is not None and target.resolve() == configured.resolve():
        return True
    if in_actions_job() and get_settings().corpus_split:
        # Inside a job, with the split on, the blob keeps no payloads: a write
        # withheld here is stored nowhere, so it is said loudly on every write
        # rather than once per process.
        logger.error(
            "casestore: mirror withheld inside an Actions job for a database that is "
            "not the configured corpus file (%s) — under the corpus split its "
            "payloads are stored nowhere",
            target,
        )
        return False
    _warn_withheld_once(
        "not_corpus",
        "casestore: mirrors withheld — the written database is not the configured "
        "corpus file, so its rows stay local",
    )
    return False


def write_transport(conn: ReadConnection) -> ObjectTransport | None:
    """The transport a writer storing objects for a write on ``conn`` may use, or ``None``.

    The two remote-write gates a mirror passes (:func:`_mirror_transport`,
    :func:`mirrors_connection`), for a writer whose object must land before its
    pointer row does and so cannot be best-effort: ``None`` means store
    nothing and record no pointer.
    """
    return _mirror_transport() if mirrors_connection(conn) else None


def _best_effort(description: str, write: Callable[[ObjectTransport], object]) -> None:
    """Run one mirror write against the mirror transport, swallowing any failure.

    Dual-write is secondary to the SQLite blob (the phase-1 system of record), so a
    store hiccup logs and is swallowed — it must never fail an ingestion write.
    A no-op whenever :func:`_mirror_transport` withholds the write.
    """
    transport = _mirror_transport()
    if transport is None:
        return
    try:
        write(transport)
    except Exception as exc:  # broad by design: no mirror error may break ingestion
        logger.warning("casestore: mirror failed (%s): %s", description, exc)


def mirror_cases(rows: Sequence[CorpusRow]) -> None:
    """Best-effort mirror of each row's ``case.json``; never raises."""
    transport = _mirror_transport()
    if transport is None:
        return
    for row in rows:
        try:
            write_case(transport, row)
        except Exception as exc:  # broad by design: no mirror error may break ingestion
            logger.warning("casestore: mirror of case %s failed: %s", row.case_id, exc)


def mirror_snapshot(case_id: str, snapshot_date: date, payload: Mapping[str, Any]) -> None:
    """Best-effort mirror of one dated snapshot object; never raises."""
    _best_effort(
        f"snapshot {case_id}", lambda t: write_snapshot(t, case_id, snapshot_date, payload)
    )


def mirror_documents_for_cases(conn: ReadConnection, case_ids: Iterable[str]) -> None:
    """Best-effort mirror of each case's FULL document set + manifest; never raises.

    Guards on the transport *first*, so with the store off nothing is read back —
    the flag-off path stays a pure no-op. Reading the committed set back per case
    makes the mirrored manifest reflect every stored kind, not just the batch that
    triggered the write.
    """
    transport = _mirror_transport()
    if transport is None:
        return
    for case_id in dict.fromkeys(case_ids):
        try:
            write_documents(transport, case_id, documents_for_case(conn, case_id))
        except Exception as exc:  # broad by design: no mirror error may break ingestion
            logger.warning("casestore: mirror of documents %s failed: %s", case_id, exc)


def mirror_documents(documents: Sequence[CaseDocument]) -> None:
    """Best-effort mirror of a document *batch*, merged per case; never raises.

    The split-mode entry point: the blob keeps no documents, so the batch is
    merged onto each case's existing store manifest (:func:`merge_documents`)
    rather than read back from the corpus. Transport-guarded (store off → no-op).
    """
    transport = _mirror_transport()
    if transport is None:
        return
    by_case: dict[str, list[CaseDocument]] = {}
    for doc in documents:
        by_case.setdefault(doc.case_id, []).append(doc)
    for case_id, docs in by_case.items():
        try:
            merge_documents(transport, case_id, docs)
        except Exception as exc:  # broad by design: no mirror error may break ingestion
            logger.warning("casestore: mirror of documents %s failed: %s", case_id, exc)


def mirror_events_for_cases(conn: ReadConnection, case_ids: Iterable[str]) -> None:
    """Best-effort mirror of each case's FULL event list; never raises.

    Transport-guarded before any read-back (flag off → pure no-op); the committed
    set is read back per case so ``events.json`` is the complete list.
    """
    transport = _mirror_transport()
    if transport is None:
        return
    for case_id in dict.fromkeys(case_ids):
        try:
            write_events(transport, case_id, events_for_case(conn, case_id))
        except Exception as exc:  # broad by design: no mirror error may break ingestion
            logger.warning("casestore: mirror of events %s failed: %s", case_id, exc)


# --- serialization + digests --------------------------------------------------


def _canonical_json(payload: Any) -> bytes:
    """Deterministic, newline-terminated JSON bytes (matches serialize.write_raw_json)."""
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")


def digest_bytes(body: bytes) -> str:
    """The sha256 hex digest of ``body`` — the content identity a consumer pins."""
    return hashlib.sha256(body).hexdigest()


@dataclass(frozen=True)
class ObjectRef:
    """A written object's coordinates: its key, content digest, and byte size.

    Recorded so a consumer can pin the exact content it was provisioned from,
    independent of a mutable manifest that may later point elsewhere.
    """

    key: str
    digest: str
    size: int


@dataclass(frozen=True)
class CaseMirror:
    """What :func:`mirror_case` wrote for one case (for logging / later pointering)."""

    case: ObjectRef
    events: ObjectRef | None = None
    snapshot: ObjectRef | None = None
    documents: list[ObjectRef] = field(default_factory=list)


# --- key layout (mirrors fedcourtsai.paths.CasePaths) -------------------------


def _split_case_id(case_id: str) -> tuple[str, str]:
    court, _, docket = case_id.partition("/")
    if not court or not docket:
        raise CasestoreError(f"case_id {case_id!r} is not '<court>/<docket>'")
    return court, docket


def case_prefix(case_id: str) -> str:
    """The per-case key prefix, e.g. ``ca9/64512345``."""
    court, docket = _split_case_id(case_id)
    return f"{court}/{docket}"


def case_key(case_id: str) -> str:
    return f"{case_prefix(case_id)}/case.json"


def events_key(case_id: str) -> str:
    return f"{case_prefix(case_id)}/events.json"


def snapshot_key(case_id: str, snapshot_date: date) -> str:
    return f"{case_prefix(case_id)}/snapshots/{snapshot_date.isoformat()}.json"


def onboard_partial_key(case_id: str) -> str:
    """Where an unfinished first read's pages are kept: beside ``snapshots/``, never in it."""
    return f"{case_prefix(case_id)}/onboard/partial.json"


def documents_manifest_key(case_id: str) -> str:
    return f"{case_prefix(case_id)}/documents/documents.json"


def document_leaf_key(case_id: str, kind: str, fetched_at: date, digest: str) -> str:
    """A content-addressed, browsable text leaf: ``documents/<kind>/<date>-<digest>.txt``.

    The digest suffix makes the key unique per distinct content, so a superseding
    filing lands at a new key and the store is genuinely write-once.
    """
    return (
        f"{case_prefix(case_id)}/documents/{kind}/"
        f"{fetched_at.isoformat()}-{digest[:_LEAF_DIGEST_CHARS]}.txt"
    )


def opinion_text_key(term: int, listing_number: str, digest: str) -> str:
    """One opinion document's writings, content-addressed under the Court's listing key.

    ``scotus/opinions/OT<term>/<listing_number>-<digest>.json``. Keyed by the
    listing row rather than by case because the document is the unit: a
    consolidated decision is one document for several dockets, and the
    per-opinion record keys its rows the same way. A docket id is numeric, so
    the ``opinions`` segment cannot collide with a case prefix.
    """
    return f"scotus/opinions/OT{term}/{listing_number}-{digest[:_LEAF_DIGEST_CHARS]}.json"


# --- writers ------------------------------------------------------------------


def write_opinion_text(
    transport: ObjectTransport, term: int, listing_number: str, body: bytes
) -> ObjectRef:
    """Store one opinion document's writings at its content-addressed key; never overwrite."""
    digest = digest_bytes(body)
    key = opinion_text_key(term, listing_number, digest)
    transport.put(key, body, if_absent=True)
    return ObjectRef(key=key, digest=digest, size=len(body))


def write_case(transport: ObjectTransport, row: CorpusRow) -> ObjectRef:
    """Write the case's ``case.json`` (the CorpusRow); overwrite (a mutable manifest)."""
    body = _canonical_json(row.model_dump(mode="json"))
    key = case_key(row.case_id)
    transport.put(key, body)
    return ObjectRef(key=key, digest=digest_bytes(body), size=len(body))


def write_events(
    transport: ObjectTransport, case_id: str, events: Sequence[CorpusEvent]
) -> ObjectRef:
    """Write ``events.json`` (the case's predictable-event list, sorted by id)."""
    payload = [e.model_dump(mode="json") for e in sorted(events, key=lambda e: e.event_id)]
    body = _canonical_json(payload)
    key = events_key(case_id)
    transport.put(key, body)
    return ObjectRef(key=key, digest=digest_bytes(body), size=len(body))


def write_snapshot(
    transport: ObjectTransport,
    case_id: str,
    snapshot_date: date,
    payload: Mapping[str, Any],
) -> ObjectRef:
    """Write one dated point-in-time snapshot object (one key per case and day)."""
    body = _canonical_json(dict(payload))
    key = snapshot_key(case_id, snapshot_date)
    transport.put(key, body)
    return ObjectRef(key=key, digest=digest_bytes(body), size=len(body))


def write_onboard_partial(
    transport: ObjectTransport, case_id: str, payload: Mapping[str, Any]
) -> ObjectRef:
    """Write a case's unfinished-onboard object; overwrite (working state, one key a case)."""
    body = _canonical_json(dict(payload))
    key = onboard_partial_key(case_id)
    transport.put(key, body)
    return ObjectRef(key=key, digest=digest_bytes(body), size=len(body))


def read_onboard_partial(transport: ObjectTransport, case_id: str) -> dict[str, Any] | None:
    """A case's unfinished-onboard object, or ``None`` when absent or not a JSON object.

    What the object means, and whether it is still usable, is its writer's to
    judge (:mod:`fedcourtsai.pipeline.watchlist_refresh`).
    """
    body = transport.get(onboard_partial_key(case_id))
    if body is None:
        return None
    try:
        found = json.loads(body)
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def _put_document_leaf(
    transport: ObjectTransport, case_id: str, doc: CaseDocument
) -> tuple[dict[str, Any], ObjectRef]:
    """Write one document's content-addressed text leaf; return its manifest entry + ref."""
    text_bytes = doc.text.encode("utf-8")
    digest = digest_bytes(text_bytes)
    leaf = document_leaf_key(case_id, doc.kind, doc.fetched_at, digest)
    transport.put(leaf, text_bytes, if_absent=True)
    entry = {
        "kind": doc.kind,
        "url": doc.url,
        "entry_date": doc.entry_date,
        "fetched_at": doc.fetched_at.isoformat(),
        "pages": doc.pages,
        "truncated": doc.truncated,
        # The derivation marker travels with the entry, not the leaf: the leaf is
        # content-addressed text, and this says how that text was arrived at. The
        # store is the system of record under the corpus split, so a field written
        # only to the model would read back at its default on the production path.
        "ocr_derived": doc.ocr_derived,
        "text_key": leaf,
        "digest": digest,
        "bytes": len(text_bytes),
    }
    return entry, ObjectRef(key=leaf, digest=digest, size=len(text_bytes))


def write_documents(
    transport: ObjectTransport, case_id: str, documents: Sequence[CaseDocument]
) -> list[ObjectRef]:
    """Write each document's text as a content-addressed leaf + a current manifest.

    Text leaves are written ``if_absent`` (content-addressed keys already hold
    identical bytes, so a re-mirror uploads nothing). The manifest records the
    current leaf per kind with its digest, so provisioning can resolve and pin
    the exact text without reading the leaf. The manifest is *replaced* with
    exactly these kinds — the caller passes the full set (a corpus read-back);
    see :func:`merge_documents` for the split-mode batch merge.
    """
    refs: list[ObjectRef] = []
    manifest_entries: list[dict[str, Any]] = []
    # One current leaf per kind: CaseDocument is keyed (case_id, kind) with
    # latest-wins, so a batch carrying two of a kind keeps only the last — the
    # manifest is "kind -> current leaf", not an append log.
    by_kind = {doc.kind: doc for doc in documents}
    for doc in sorted(by_kind.values(), key=lambda d: d.kind):
        entry, ref = _put_document_leaf(transport, case_id, doc)
        manifest_entries.append(entry)
        refs.append(ref)
    manifest_body = _canonical_json({"documents": manifest_entries})
    transport.put(documents_manifest_key(case_id), manifest_body)
    return refs


def merge_documents(
    transport: ObjectTransport, case_id: str, documents: Sequence[CaseDocument]
) -> list[ObjectRef]:
    """Overlay a *batch* of documents onto the case's existing manifest.

    The split-mode counterpart to :func:`write_documents`: under the corpus split
    the blob holds no documents to read the full set back from, so the store is the
    accumulator. Each batch's kinds are written (content-addressed leaves) and
    merged into the existing ``documents.json`` — other kinds already recorded are
    preserved — so a later brief-in-opposition fetch never drops the petition from
    the manifest. Kind-sorted, matching :func:`write_documents`.
    """
    entries: dict[str, dict[str, Any]] = {}
    existing = transport.get(documents_manifest_key(case_id))
    if existing is not None:
        for entry in json.loads(existing).get("documents", []):
            entries[entry["kind"]] = entry
    refs: list[ObjectRef] = []
    for doc in {doc.kind: doc for doc in documents}.values():
        entry, ref = _put_document_leaf(transport, case_id, doc)
        entries[doc.kind] = entry
        refs.append(ref)
    manifest_body = _canonical_json({"documents": [entries[k] for k in sorted(entries)]})
    transport.put(documents_manifest_key(case_id), manifest_body)
    return refs


def mirror_case(
    transport: ObjectTransport,
    *,
    row: CorpusRow,
    events: Sequence[CorpusEvent] | None = None,
    snapshot: tuple[date, Mapping[str, Any]] | None = None,
    documents: Sequence[CaseDocument] | None = None,
) -> CaseMirror:
    """Mirror one case's mutated content to the store; the dual-write entry point.

    Writes ``case.json`` always; ``events.json`` / a dated snapshot / document
    leaves only when the caller supplies them (each writer channel has a
    different subset of a case's content in hand). ``events=None`` skips the
    events object; ``events=[]`` writes an explicit empty list.
    """
    case_ref = write_case(transport, row)
    events_ref = None if events is None else write_events(transport, row.case_id, events)
    snapshot_ref = (
        write_snapshot(transport, row.case_id, snapshot[0], snapshot[1])
        if snapshot is not None
        else None
    )
    document_refs = (
        write_documents(transport, row.case_id, documents) if documents is not None else []
    )
    return CaseMirror(
        case=case_ref, events=events_ref, snapshot=snapshot_ref, documents=document_refs
    )


# --- reads (the payload read source, symmetric to the mirror) -----------------
#
# Under the corpus split these serve the payloads the blob no longer holds. They
# take an explicit transport so provision.CasestoreSource (its own transport, for
# tests) and the process read source (the active transport) share one implementation.


def _snapshot_dates(transport: ObjectTransport, case_id: str) -> list[date]:
    """Every dated snapshot's date for a case, parsed from its ``snapshots/`` keys."""
    prefix = f"{case_prefix(case_id)}/snapshots/"
    dates: list[date] = []
    for key in transport.list_keys(prefix):
        stem = key[len(prefix) :]
        if stem.endswith(".json"):
            try:
                dates.append(date.fromisoformat(stem[: -len(".json")]))
            except ValueError:
                continue
    return dates


def read_latest_snapshot(
    transport: ObjectTransport, case_id: str
) -> tuple[date, dict[str, Any]] | None:
    """The newest dated snapshot — ``(date, payload)`` — or ``None`` (mirrors the
    corpus ``ORDER BY snapshot_date DESC LIMIT 1``)."""
    dates = _snapshot_dates(transport, case_id)
    if not dates:
        return None
    latest = max(dates)
    body = transport.get(snapshot_key(case_id, latest))
    if body is None:
        return None
    return latest, json.loads(body)


def read_latest_snapshot_date(transport: ObjectTransport, case_id: str) -> date | None:
    """The newest dated snapshot's **date**, or ``None`` — presence, not payload.

    The existence probe a caller screening many candidates on "is this case
    provisionable at all" reads, standing to :func:`read_latest_snapshot` as
    :func:`read_has_documents` stands to :func:`read_documents`: it costs the
    key listing alone and never fetches a body, so a bounded walk over an
    estate pays one listing per candidate instead of a whole docket JSON.

    The date rather than a bare ``bool`` because the answer is free — the keys
    *are* the dates — and every caller that wants presence also wants to say
    which snapshot it found. Read-only, like the rest of this section.
    """
    dates = _snapshot_dates(transport, case_id)
    return max(dates) if dates else None


def latest_stored_snapshot_date(case_id: str) -> date | None:
    """:func:`read_latest_snapshot_date` over the process (active) transport.

    ``None`` when the store is unbuilt, matching how
    :class:`_CasestoreReadSource` reads an unconfigured store as empty. The
    seam a caller outside this module probes snapshot presence through, so it
    needs no transport of its own.
    """
    transport = active_transport()
    return None if transport is None else read_latest_snapshot_date(transport, case_id)


def earliest_stored_snapshot_date(case_id: str) -> date | None:
    """The oldest dated snapshot's date over the process (active) transport, or ``None``.

    The day the pipeline first stored the docket, which is the nearest thing
    the corpus keeps to a first observation: the index row carries no history.
    One key listing and no body, as :func:`latest_stored_snapshot_date` costs;
    ``None`` when the store is unbuilt or holds no snapshot of the case.
    """
    transport = active_transport()
    if transport is None:
        return None
    dates = _snapshot_dates(transport, case_id)
    return min(dates) if dates else None


def read_snapshot_at(
    transport: ObjectTransport, case_id: str, *, before: date
) -> tuple[date, dict[str, Any]] | None:
    """The newest dated snapshot strictly before ``before``, or ``None``.

    Mirrors ``corpus.snapshot_at`` (the exclusive bound and all): the store
    keys every dated snapshot under ``snapshots/``, so unlike the split-mode
    blob every historical date is addressable, and a point-in-time read costs
    one key listing plus one get.
    """
    dates = [d for d in _snapshot_dates(transport, case_id) if d < before]
    if not dates:
        return None
    latest = max(dates)
    body = transport.get(snapshot_key(case_id, latest))
    if body is None:
        return None
    return latest, json.loads(body)


def read_latest_live_snapshot(
    transport: ObjectTransport, case_id: str
) -> tuple[date, dict[str, Any]] | None:
    """The newest **live-shaped** snapshot (carrying ``ProceedingsandOrder``), or
    ``None`` — mirrors ``corpus.latest_live_snapshot``, skipping newer REST rows."""
    for snapshot_date in sorted(_snapshot_dates(transport, case_id), reverse=True):
        body = transport.get(snapshot_key(case_id, snapshot_date))
        if body is None:
            continue
        payload = json.loads(body)
        if "ProceedingsandOrder" in payload:
            return snapshot_date, payload
    return None


def read_documents(transport: ObjectTransport, case_id: str) -> list[CaseDocument]:
    """The case's documents, kind-ordered, reconstructed from the manifest + leaves."""
    body = transport.get(documents_manifest_key(case_id))
    if body is None:
        return []
    documents: list[CaseDocument] = []
    for entry in json.loads(body).get("documents", []):  # manifest is kind-sorted
        leaf = transport.get(entry["text_key"])
        documents.append(
            CaseDocument(
                case_id=case_id,
                kind=entry["kind"],
                url=entry["url"],
                entry_date=entry["entry_date"],
                fetched_at=date.fromisoformat(entry["fetched_at"]),
                pages=entry["pages"],
                truncated=entry["truncated"],
                # Defaulted rather than indexed: every manifest written before the
                # marker existed records an extraction, and the store is never
                # rewritten in place, so absence means "not OCR" and must not fail
                # the read.
                ocr_derived=entry.get("ocr_derived", False),
                text=leaf.decode("utf-8") if leaf is not None else "",
            )
        )
    return documents


def read_has_documents(transport: ObjectTransport, case_id: str) -> bool:
    """Whether the case's manifest lists any document — one read, no leaf bodies.

    The existence probe behind :func:`fedcourtsai.corpus.has_documents_for_case`.
    :func:`read_documents` costs the manifest plus one read per leaf plus a
    UTF-8 decode of every body; a caller asking only whether a case is
    provisioned pays the manifest alone.

    Deliberately not ``transport.exists(documents_manifest_key(case_id))``,
    which would be cheaper still and wrong: :func:`write_documents` writes a
    manifest for whatever set it is given, so a case mirrored while it held no
    documents has an *empty* manifest at that key, and key presence would read
    it as provisioned. The entry list is the fact; the key is not.
    """
    body = transport.get(documents_manifest_key(case_id))
    if body is None:
        return False
    return bool(json.loads(body).get("documents"))


def read_document_urls(transport: ObjectTransport, case_id: str) -> dict[str, str]:
    """The case's stored kind -> url mapping off its manifest — one read, no leaf bodies.

    Behind :func:`fedcourtsai.corpus.document_urls_for_case`: the manifest
    records each document's link beside its text key, so a caller comparing
    links pays the manifest alone, as :func:`read_has_documents` does.
    """
    body = transport.get(documents_manifest_key(case_id))
    if body is None:
        return {}
    return {entry["kind"]: entry["url"] for entry in json.loads(body).get("documents", [])}


def read_truncated_document_bytes(transport: ObjectTransport, case_id: str) -> dict[str, int]:
    """The case's truncated documents as kind -> stored text bytes, off its manifest.

    Behind :func:`fedcourtsai.corpus.truncated_document_bytes_for_case`: one
    read and no leaf bodies, as :func:`read_document_urls` is. An entry that
    records no size is left out: nothing can be said of how much it kept.
    """
    body = transport.get(documents_manifest_key(case_id))
    if body is None:
        return {}
    return {
        entry["kind"]: entry["bytes"]
        for entry in json.loads(body).get("documents", [])
        if entry.get("truncated") and isinstance(entry.get("bytes"), int)
    }


def read_events(transport: ObjectTransport, case_id: str) -> list[CorpusEvent]:
    """The case's predictable events, event_id-ordered (empty if none stored)."""
    body = transport.get(events_key(case_id))
    if body is None:
        return []
    return [CorpusEvent.model_validate(entry) for entry in json.loads(body)]


def read_opinion_text(transport: ObjectTransport, case_id: str) -> str | None:
    """The case's opinion body from its ``case.json``, or ``None`` if absent.

    Reads **only** the opinion body out of the stored row, deliberately: the
    direct-``UPDATE`` writers listed in this module's header do not re-mirror, so
    a stored ``case.json`` can lag the corpus row on the tracking columns. The
    body is safe to read because it is written *only* through ``upsert_rows``,
    which always re-mirrors — no direct-``UPDATE`` writer touches ``opinion_text``
    — so for this one field the store is never staler than the blob. Whole-row
    reconstitution has no such guarantee, which is why this returns a field
    rather than a :class:`~fedcourtsai.corpus.CorpusRow`.

    A stored body that is empty collapses to ``None``, so callers see one
    "no body" answer rather than distinguishing empty from absent.
    """
    body = transport.get(case_key(case_id))
    if body is None:
        return None
    text = json.loads(body).get("opinion_text")
    return text if isinstance(text, str) and text else None


def read_pinned(transport: ObjectTransport, key: str, digest: str) -> bytes | None:
    """The object at ``key`` when its bytes are the ones ``digest`` pins, else ``None``."""
    body = transport.get(key)
    if body is None or digest_bytes(body) != digest:
        return None
    return body


class _CasestoreReadSource:
    """``corpus.PayloadReadSource`` over the process (active) transport.

    Consulted only under the corpus-split mode (the gate lives in
    ``corpus._payload_read_source``). With the store unbuilt (transport ``None``)
    it reads as empty — the same "no prior / no documents" the corpus would.
    """

    def latest_snapshot(self, case_id: str) -> tuple[date, dict[str, Any]] | None:
        transport = active_transport()
        return None if transport is None else read_latest_snapshot(transport, case_id)

    def snapshot_at(self, case_id: str, *, before: date) -> tuple[date, dict[str, Any]] | None:
        transport = active_transport()
        return None if transport is None else read_snapshot_at(transport, case_id, before=before)

    def latest_live_snapshot(self, case_id: str) -> tuple[date, dict[str, Any]] | None:
        transport = active_transport()
        return None if transport is None else read_latest_live_snapshot(transport, case_id)

    def documents_for_case(self, case_id: str) -> list[CaseDocument]:
        transport = active_transport()
        return [] if transport is None else read_documents(transport, case_id)

    def has_documents(self, case_id: str) -> bool:
        transport = active_transport()
        return False if transport is None else read_has_documents(transport, case_id)

    def document_urls(self, case_id: str) -> dict[str, str]:
        transport = active_transport()
        return {} if transport is None else read_document_urls(transport, case_id)

    def truncated_document_bytes(self, case_id: str) -> dict[str, int]:
        transport = active_transport()
        return {} if transport is None else read_truncated_document_bytes(transport, case_id)

    def opinion_text(self, case_id: str) -> str | None:
        # Broad by design, mirroring `_best_effort` on the write side. This read
        # serves `query --full`, whose caller shapes and prints one row at a time,
        # so a raising transport — `get` re-raises everything but a missing key,
        # including AccessDenied, SlowDown, and expired credentials — would abort
        # mid-stream and leave a half-written JSON-lines result on stdout. An
        # unreadable body degrades to no body, the same as an unmirrored case.
        # It serves `provision-opinion`'s record slot too, where the degradation
        # is what the slot's design wants: an unreadable body stages nothing and
        # a grader masks on "not ingested", which is the correct grade either way.
        transport = active_transport()
        if transport is None:
            return None
        try:
            return read_opinion_text(transport, case_id)
        except Exception as exc:  # broad by design: a body read may not break a query
            logger.warning("casestore: opinion body read failed (%s): %s", case_id, exc)
            return None


# --- dual-write sink registration ---------------------------------------------


class _CorpusMirrorSink:
    """Adapts this module's ``mirror_*`` functions to :class:`fedcourtsai.corpus.MirrorSink`.

    Registered with the corpus write seams so they mirror here *without* importing
    this module — the dependency is inverted (casestore → corpus only), which keeps
    the storage layer free of the S3 mirror and free of an import cycle.
    """

    mirrors_connection = staticmethod(mirrors_connection)
    mirror_cases = staticmethod(mirror_cases)
    mirror_snapshot = staticmethod(mirror_snapshot)
    mirror_documents_for_cases = staticmethod(mirror_documents_for_cases)
    mirror_documents = staticmethod(mirror_documents)
    mirror_events_for_cases = staticmethod(mirror_events_for_cases)


# Runs on import; fedcourtsai/__init__ imports this module so the sink is always
# registered. The sink's mirror_* helpers are themselves gated on the flag
# (active_transport() is None → no-op), so registration alone changes nothing.
set_mirror_sink(_CorpusMirrorSink())

# The read counterpart, registered the same way. corpus consults it only under the
# corpus-split mode (corpus._payload_read_source gates on the flag), so with the
# mode off the corpus reads never leave SQLite and registration alone changes nothing.
set_payload_read_source(_CasestoreReadSource())
