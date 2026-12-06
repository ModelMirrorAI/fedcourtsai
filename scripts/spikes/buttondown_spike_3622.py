#!/usr/bin/env python3
"""Buttondown templating spike for fedcourtsai issue 3622.

Answers, by observation, whether one Buttondown draft can render differently
per subscriber. Standard library only.

    export BUTTONDOWN_API_KEY=...        # never printed, never written
    python3 spike.py                     # read-only: plan, tags, test subscriber
    python3 spike.py --apply             # the full spike (writes, then cleans up)

What --apply writes, all of it removed again before the script exits:

* throwaway DRAFTS (status "draft", archive disabled, subject starting
  "[SPIKE 3622 DO NOT SEND]"). It never publishes or schedules an email.
* three metadata keys (spike_*) on the TEST subscriber only, restored after.
* throwaway segments named "spike-3622-*", to count who a filter selects.

The only address anything is delivered to is the test inbox below, through
the single-recipient endpoints. Other subscribers are only ever counted.

Findings go to stdout and to spike-findings.json beside this file. Neither
contains the key or any subscriber address other than the test inbox.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API = "https://api.buttondown.com/v1"
TEST_ADDRESS = "fedcourtsai-update-test@agentmail.to"
SUBJECT_PREFIX = "[SPIKE 3622 DO NOT SEND]"
SEGMENT_PREFIX = "spike-3622-"
SPIKE_KEYS = ("spike_cases", "spike_csv", "spike_flag")
RUN = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())

KEY = os.environ.get("BUTTONDOWN_API_KEY", "").strip()
findings: dict[str, Any] = {"run": RUN, "test_address": TEST_ADDRESS}
drafts: list[str] = []
segments: list[str] = []


def call(
    method: str, path: str, body: Any = None, query: dict[str, str] | None = None
) -> tuple[int, Any]:
    """One API call. Returns (status, parsed JSON or text). Retries a 429 once."""
    url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
    data = json.dumps(body).encode() if body is not None else None
    for attempt in (1, 2):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Token {KEY}")
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                status, raw = resp.status, resp.read()
        except urllib.error.HTTPError as err:
            status, raw = err.code, err.read()
            if status == 429 and attempt == 1:
                time.sleep(int(err.headers.get("Retry-After") or 20))
                continue
        except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
            return 0, f"transport error: {type(err).__name__}"
        time.sleep(0.7)
        text = raw.decode("utf-8", "replace")
        try:
            return status, json.loads(text) if text else None
        except ValueError:
            return status, text[:2000]
    return 429, "rate limited twice"


def short(value: Any, limit: int = 600) -> Any:
    text = value if isinstance(value, str) else json.dumps(value)
    return text if len(text) <= limit else text[:limit] + "…"


def note(key: str, value: Any) -> None:
    findings[key] = value
    print(f"\n## {key}\n{json.dumps(value, indent=2, ensure_ascii=False)}")


def marked(rendered: str) -> list[str]:
    """The text lines between the body's markers, HTML stripped."""
    match = re.search(r"MARK-BEGIN(.*?)MARK-END", rendered, flags=re.S)
    if not match:
        return ["(markers not found)", short(re.sub(r"<[^>]+>", " ", rendered), 400)]
    text = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", match.group(1))
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return [line.strip() for line in text.splitlines() if line.strip()]


def scrub(lines: list[str], test_tags: list[str]) -> list[str]:
    """Keep rendered lines printable: a line may name only the test address."""
    out = []
    for line in lines:
        for found in re.findall(r"[\w.+-]+@[\w.-]+\.\w+", line):
            if found.lower() != TEST_ADDRESS:
                line = line.replace(found, "<address>")
        out.append(line)
    return out


def all_tag_ids(tags: dict[str, str]) -> dict[str, Any]:
    """A fallback audience nobody plausibly matches: every tag at once."""
    return {
        "predicate": "and",
        "groups": [],
        "filters": [
            {"field": "subscriber.tags", "operator": "contains", "value": tag_id}
            for tag_id in tags.values()
        ],
    }


SPIKE_FILTER = {
    "predicate": "and",
    "groups": [],
    "filters": [
        {"field": "subscriber.metadata.spike_flag", "operator": "equals", "value": "yes-3622"}
    ],
}


def create_draft(label: str, body: str, tags: dict[str, str]) -> tuple[str | None, dict[str, Any]]:
    """Create one throwaway draft. Returns (id or None, what happened)."""
    payload = {
        "subject": f"{SUBJECT_PREFIX} {label} {RUN}",
        "body": body,
        "status": "draft",
        "archival_mode": "disabled",
        "filters": SPIKE_FILTER,
    }
    status, answer = call("POST", "/emails", payload)
    seen: dict[str, Any] = {"create_status": status, "body_bytes": len(body.encode())}
    if status not in (200, 201):
        seen["metadata_filter_refusal"] = short(answer)
        payload["filters"] = all_tag_ids(tags)
        status, answer = call("POST", "/emails", payload)
        seen["create_status_with_tag_filter"] = status
    if status not in (200, 201) or not isinstance(answer, dict):
        seen["refusal"] = short(answer)
        return None, seen
    drafts.append(answer["id"])
    seen.update(
        status=answer.get("status"),
        archival_mode=answer.get("archival_mode"),
        filters_echo=answer.get("filters"),
        stored_body_equals_sent=answer.get("body") == body,
    )
    if answer.get("status") != "draft":
        raise SystemExit(f"STOP: Buttondown answered status {answer.get('status')!r} for a draft")
    if answer.get("body") != body and isinstance(answer.get("body"), str):
        seen["stored_body_head"] = short(answer["body"], 500)
    return answer["id"], seen


def renders(email_id: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for target in ("email", "html"):
        status, answer = call("GET", f"/emails/{email_id}/renders", query={"target": target})
        content = answer.get("content", "") if isinstance(answer, dict) else ""
        out[target] = {
            "status": status,
            "html_bytes": len(content.encode()),
            "marked_lines": scrub(marked(content), []) if content else short(answer),
        }
    return out


MAIN_BODY = """# Spike heading

A paragraph with *emphasis*, a_b_c underscores, 100% and "double quotes".

MARK-BEGIN

T1 exact tag: {% if "ai-cases" in subscriber.tags %}YES{% else %}NO{% endif %}

T2 prefix of a tag (ai-case): {% if "ai-case" in subscriber.tags %}YES{% else %}NO{% endif %}

T3 single quotes: {% if 'weekly-scotus' in subscriber.tags %}YES{% else %}NO{% endif %}

T4 absent tag: {% if "no-such-tag-3622" in subscriber.tags %}YES{% else %}NO{% endif %}

T5 tags raw: [{{ subscriber.tags }}]

T6 tags loop: {% for t in subscriber.tags %}<{{ t }}>{% endfor %}

M1 array raw: [{{ subscriber.metadata.spike_cases }}]

M2 array length: [{{ subscriber.metadata.spike_cases|length }}]

M3 array loop: {% for c in subscriber.metadata.spike_cases %}<{{ c }}>{% endfor %}

M4 whole element (25-10): {% if "25-10" in subscriber.metadata.spike_cases %}YES{% else %}NO{% endif %}

M5 part of an element (25-1): {% if "25-1" in subscriber.metadata.spike_cases %}YES{% else %}NO{% endif %}

M6 absent element (99-9): {% if "99-9" in subscriber.metadata.spike_cases %}YES{% else %}NO{% endif %}

M7 string value, part match (25-1 in "25-10, 26-489"): {% if "25-1" in subscriber.metadata.spike_csv %}YES{% else %}NO{% endif %}

M8 two underscore names on one line: [{{ subscriber.metadata.spike_flag }}] and [{{ subscriber.metadata.spike_csv }}]

M9 equality: {% if subscriber.metadata.spike_flag == "yes-3622" %}YES{% else %}NO{% endif %}

M10 missing key with default: [{{ subscriber.metadata.no_such_key|default:"fallback" }}]

M11 missing key membership: {% if "x" in subscriber.metadata.no_such_key %}YES{% else %}NO{% endif %}

V1 medium: [{{ medium }}]

V2 subscriber email: [{{ subscriber.email }}]

{% if "weekly-scotus" in subscriber.tags %}
## B1 a block with a heading

- **Case one** (No. 25-10) — a list item inside a condition. ([docket](https://example.com/a_b?x=1&y=2))
- Case two, 50% of it.
{% endif %}

{% if "no-such-tag-3622" in subscriber.tags %}
## B2 this block must not appear
{% endif %}

MARK-END
"""

ERROR_BODIES = {
    "error-unclosed-if": 'MARK-BEGIN\n\nBefore. {% if "ai-cases" in subscriber.tags %}never closed\n\nMARK-END\n',
    "error-unknown-tag": "MARK-BEGIN\n\nBefore. {% nosuchtag3622 %} After.\n\nMARK-END\n",
    "error-bad-filter": "MARK-BEGIN\n\nBefore. [{{ subscriber.email|nosuchfilter3622 }}] After.\n\nMARK-END\n",
}


def case_blocks(count: int) -> str:
    """A body shaped like the real one: one conditional block per followed case."""
    parts = ["# Spike size test\n\nMARK-BEGIN\n\nstart\n\nMARK-END\n"]
    for i in range(count):
        parts.append(
            f'{{% if "26-{1000 + i}" in subscriber.metadata.spike_cases or "weekly-scotus" in subscriber.tags %}}\n'
            f"- **Petitioner {i} v. Respondent {i}** (No. 26-{1000 + i}) — Petition denied. "
            "The petitioner asked the Court to review a lower-court ruling about a statute, "
            "and the Court declined without comment. "
            f"([docket](https://www.supremecourt.gov/docket/docketfiles/html/public/26-{1000 + i}.html))\n"
            "{% endif %}\n"
        )
    return "\n".join(parts)


def read_only() -> tuple[dict[str, str], dict[str, Any] | None]:
    status, answer = call("GET", "/ping")
    note("ping", {"status": status})
    if status != 200:
        raise SystemExit(f"STOP: the key was not accepted (ping {status}): {short(answer)}")

    status, answer = call("GET", "/newsletters")
    letters = answer.get("results", []) if isinstance(answer, dict) else []
    note(
        "q9_newsletter",
        {
            "status": status,
            "count": len(letters),
            "newsletters": [
                {
                    k: n.get(k)
                    for k in ("enabled_features", "archive_visibility", "test_mode", "template")
                }
                for n in letters
            ],
        },
    )

    tags: dict[str, str] = {}
    editable: dict[str, Any] = {}
    status, answer = call("GET", "/tags")
    for tag in answer.get("results", []) if isinstance(answer, dict) else []:
        tags[tag["name"]] = tag["id"]
        editable[tag["name"]] = {
            k: tag.get(k) for k in ("public_description", "subscriber_editable") if k in tag
        }
    note("tags", {"status": status, "names": sorted(tags), "portal_fields": editable})

    status, sub = call("GET", "/subscribers/" + urllib.parse.quote(TEST_ADDRESS))
    if status != 200 or not isinstance(sub, dict):
        note("test_subscriber", {"status": status, "answer": short(sub)})
        return tags, None
    note(
        "test_subscriber",
        {
            "status": status,
            "type": sub.get("type"),
            "tags": sub.get("tags"),
            "metadata_keys": sorted((sub.get("metadata") or {}).keys()),
        },
    )
    return tags, sub


def segment_count(label: str, filters: dict[str, Any]) -> dict[str, Any]:
    """Create a throwaway segment, count its members, say if the test inbox is one."""
    status, seg = call(
        "POST", "/segments", {"name": f"{SEGMENT_PREFIX}{label}-{RUN}"[:100], "filters": filters}
    )
    if status not in (200, 201) or not isinstance(seg, dict):
        return {"create_status": status, "refusal": short(seg)}
    segments.append(seg["id"])
    status, page = call("GET", "/subscribers", query={"segment": seg["id"]})
    if status != 200 or not isinstance(page, dict):
        return {"create_status": 201, "list_status": status, "answer": short(page)}
    members = page.get("results", [])
    return {
        "count": page.get("count"),
        "test_inbox_in_first_page": any(
            str(m.get("email_address", "")).lower() == TEST_ADDRESS for m in members
        ),
    }


def tag_count(tag_id: str) -> Any:
    status, page = call("GET", "/subscribers", query={"tag": tag_id})
    return page.get("count") if status == 200 and isinstance(page, dict) else f"status {status}"


def spike(tags: dict[str, str], sub: dict[str, Any]) -> None:
    sub_id = sub["id"]
    original = dict(sub.get("metadata") or {})
    clash = [k for k in SPIKE_KEYS if k in original]
    if clash:
        raise SystemExit(f"STOP: the test subscriber already has {clash}; remove them first")

    # --- test subscriber metadata ------------------------------------------------
    wanted = dict(
        original, spike_cases=["25-10", "26A730"], spike_csv="25-10, 26-489", spike_flag="yes-3622"
    )
    status, answer = call("PATCH", f"/subscribers/{sub_id}", {"metadata": wanted})
    stored = answer.get("metadata") if isinstance(answer, dict) else None
    note(
        "setup_metadata",
        {
            "patch_status": status,
            "array_stored_as": type((stored or {}).get("spike_cases")).__name__,
            "stored_spike_values": {k: (stored or {}).get(k) for k in SPIKE_KEYS},
            "refusal": None if status == 200 else short(answer),
        },
    )
    if status != 200:
        raise SystemExit("STOP: could not set metadata on the test subscriber (plan or key scope?)")

    # --- q1, q2, q3, q6, q7: the templated draft ---------------------------------
    main: dict[str, Any] = {}
    sends = {
        "A_subscriber_endpoint": lambda eid: call(
            "POST", f"/subscribers/{urllib.parse.quote(TEST_ADDRESS)}/emails/{eid}"
        ),
        "B_send_draft_subscriber_id": lambda eid: call(
            "POST", f"/emails/{eid}/send-draft", {"subscribers": [sub_id]}
        ),
        "C_send_draft_address": lambda eid: call(
            "POST", f"/emails/{eid}/send-draft", {"recipients": [TEST_ADDRESS]}
        ),
    }
    for label, send in sends.items():
        email_id, seen = create_draft(f"main-{label[0]}", MAIN_BODY, tags)
        if email_id:
            if label.startswith("A"):
                seen["renders"] = renders(email_id)
            status, answer = send(email_id)
            seen["send"] = {"status": status, "answer": short(answer, 300)}
            status, after = call("GET", f"/emails/{email_id}")
            seen["status_after_send"] = after.get("status") if isinstance(after, dict) else status
        main[label] = seen
    note("q1_q2_q3_q6_q7_templated_draft", main)

    # --- q4: template errors -----------------------------------------------------
    errors: dict[str, Any] = {}
    for label, body in ERROR_BODIES.items():
        email_id, seen = create_draft(label, body, tags)
        if email_id:
            seen["renders"] = renders(email_id)
            status, answer = sends["A_subscriber_endpoint"](email_id)
            if status not in (200, 201, 202, 204):
                seen["send_A"] = {"status": status, "answer": short(answer, 300)}
                status, answer = sends["B_send_draft_subscriber_id"](email_id)
            seen["send"] = {"status": status, "answer": short(answer, 300)}
        errors[label] = seen
    note("q4_template_errors", errors)

    # --- q5: body size -----------------------------------------------------------
    sizes: dict[str, Any] = {}
    for count in (50, 200, 1000):
        email_id, seen = create_draft(f"blocks-{count}", case_blocks(count), tags)
        if email_id:
            seen["renders"] = {
                t: {k: v for k, v in r.items() if k != "marked_lines"}
                for t, r in renders(email_id).items()
            }
            if count == 200:
                status, answer = sends["A_subscriber_endpoint"](email_id)
                if status not in (200, 201, 202, 204):
                    status, answer = sends["B_send_draft_subscriber_id"](email_id)
                seen["send"] = {"status": status, "answer": short(answer, 300)}
        sizes[f"blocks_{count}"] = seen
    filler = "Filler paragraph for the size test, about eighty bytes of plain prose in all.\n\n"
    for kilobytes in (250, 1000, 4000):
        body = "MARK-BEGIN\n\nstart\n\nMARK-END\n\n" + filler * (kilobytes * 1000 // len(filler))
        email_id, seen = create_draft(f"filler-{kilobytes}kB", body, tags)
        seen.pop("filters_echo", None)
        sizes[f"filler_{kilobytes}kB"] = seen
        if not email_id:
            break
    note("q5_body_size", sizes)

    # --- q8: audience filters, counted through throwaway segments -----------------
    def tag_rule(name: str) -> dict[str, str]:
        return {"field": "subscriber.tags", "operator": "contains", "value": tags[name]}

    def meta_rule(key: str, operator: str, value: str) -> dict[str, Any]:
        return {
            "predicate": "and",
            "groups": [],
            "filters": [
                {"field": f"subscriber.metadata.{key}", "operator": operator, "value": value}
            ],
        }

    audience: dict[str, Any] = {
        "tag_counts": {name: tag_count(tag_id) for name, tag_id in tags.items()}
    }
    names = [
        n
        for n in ("weekly-scotus", "scotus-predictions", "ai-cases", "ai-cases-predictions")
        if n in tags
    ]
    if len(names) >= 2:
        audience["or_all_feed_tags"] = segment_count(
            "or-tags", {"predicate": "or", "groups": [], "filters": [tag_rule(n) for n in names]}
        )
        audience["and_first_two_feed_tags"] = segment_count(
            "and-tags",
            {"predicate": "and", "groups": [], "filters": [tag_rule(n) for n in names[:2]]},
        )
    audience["expect"] = "each metadata row below should select exactly the test inbox, or nobody"
    audience["meta_flag_equals"] = segment_count(
        "flag-eq", meta_rule("spike_flag", "equals", "yes-3622")
    )
    audience["meta_array_contains_whole_25-10"] = segment_count(
        "arr-whole", meta_rule("spike_cases", "contains", "25-10")
    )
    audience["meta_array_contains_part_25-1"] = segment_count(
        "arr-part", meta_rule("spike_cases", "contains", "25-1")
    )
    audience["meta_array_contains_absent_99-9"] = segment_count(
        "arr-absent", meta_rule("spike_cases", "contains", "99-9")
    )
    audience["meta_array_equals_25-10"] = segment_count(
        "arr-eq", meta_rule("spike_cases", "equals", "25-10")
    )
    audience["meta_array_is_not_empty"] = segment_count(
        "arr-nonempty", meta_rule("spike_cases", "is_not_empty", "")
    )
    note("q8_audience_filters", audience)

    findings["_restore"] = {"sub_id": sub_id, "original": original}


def cleanup(sub: dict[str, Any] | None) -> None:
    report: dict[str, Any] = {"drafts_deleted": 0, "segments_deleted": 0, "left_behind": []}
    for email_id in drafts:
        status, _ = call("DELETE", f"/emails/{email_id}")
        if status in (200, 204):
            report["drafts_deleted"] += 1
        else:
            report["left_behind"].append(f"email {email_id} (delete answered {status})")
    for segment_id in segments:
        status, _ = call("DELETE", f"/segments/{segment_id}")
        if status in (200, 204):
            report["segments_deleted"] += 1
        else:
            report["left_behind"].append(f"segment {segment_id} (delete answered {status})")
    if sub is not None:
        original = dict(sub.get("metadata") or {})
        status, _ = call("PATCH", f"/subscribers/{sub['id']}", {"metadata": original})
        status2, now = call("GET", f"/subscribers/{sub['id']}")
        remaining = (
            sorted(k for k in ((now or {}).get("metadata") or {}) if k in SPIKE_KEYS)
            if isinstance(now, dict)
            else ["unknown"]
        )
        report["metadata_restore_status"] = status
        report["patch_replaces_whole_metadata"] = not remaining
        if remaining:
            # PATCH merged rather than replaced: blank the spike keys explicitly.
            call(
                "PATCH",
                f"/subscribers/{sub['id']}",
                {"metadata": dict(original, **{k: None for k in remaining})},
            )
            report["left_behind"].append(
                f"test subscriber metadata keys {remaining} (set to null; remove by hand)"
            )
    findings.pop("_restore", None)
    note("cleanup", report)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--apply", action="store_true", help="run the full spike (writes, then cleans up)"
    )
    args = parser.parse_args()
    if not KEY:
        print("Set BUTTONDOWN_API_KEY first.", file=sys.stderr)
        return 2
    sub: dict[str, Any] | None = None
    wrote = False
    try:
        tags, sub = read_only()
        if not args.apply:
            print("\nRead-only pass done. Re-run with --apply for the full spike.")
        elif sub is None:
            print("\nSTOP: the test subscriber was not found; nothing written.")
        elif sub.get("type") not in ("regular", "premium", "gifted"):
            print(
                f"\nSTOP: the test subscriber is {sub.get('type')!r}, not active; nothing written."
            )
        else:
            wrote = True
            spike(tags, sub)
    finally:
        if wrote:
            cleanup(sub)
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spike-findings.json")
        with open(out, "w", encoding="utf-8") as handle:
            json.dump(findings, handle, indent=2, ensure_ascii=False)
        print(f"\nFindings written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
