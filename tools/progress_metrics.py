# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Read completed attempts for the reconstruction dashboard.

The optional tools/attempts.jsonl has one object per finished generation or
dispatch failure. Fields are id (unique request/work ID), at (UTC dispatch
timestamp), model, cohort (prospective or calibration), category (packet
family assigned before dispatch), function (display name), body (four-element
array of original archive SHA-256, member, section, byte offset), outcome,
cost_usd (decimal or null if unknown), and evidence (repo-relative receipt or
failure log). Record the terminal adjudication and all costs of that request.
An identical replay of a row is idempotent. Retries get new IDs.

An accepted candidate has passed its independent packet verifier. The
canonical coverage ledger records whether that candidate was integrated.
Missing evidence and infrastructure failures have no model-quality verdict.
"""

from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re


SCORED = {"accepted", "generation_failure", "compile_failure", "link_failure", "behavior_failure"}
OUTCOMES = SCORED | {"missing_evidence", "infrastructure_failure"}
WINDOW = 10
MIN_PASSES = 6
REJECTION_STREAK = 3


def _attempt(row, repo):
    for field in ("id", "at", "model", "category", "function", "evidence"):
        if not isinstance(row[field], str) or not row[field].strip():
            raise ValueError(f"expected nonempty {field}")
    if row["cohort"] not in {"calibration", "prospective"} or row["outcome"] not in OUTCOMES:
        raise ValueError("unknown cohort or outcome")
    digest, member, section, offset = row["body"]
    if not (isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest)
            and isinstance(member, str) and member and isinstance(section, str) and section
            and type(offset) is int and offset >= 0):
        raise ValueError("invalid original body identity")
    evidence = Path(row["evidence"])
    if evidence.is_absolute() or ".." in evidence.parts or not (repo / evidence).is_file():
        raise ValueError(f"missing repo-relative evidence file: {evidence}")
    cost = row["cost_usd"]
    if cost is not None:
        cost = Decimal(str(cost))
        if not cost.is_finite() or cost < 0:
            raise ValueError("cost_usd must be nonnegative and finite")
    return {**row, "body": (digest, member, section, offset), "cost_usd": float(cost) if cost is not None else None}


def load_attempts(analysis_dir, ledger=None):
    """Return attempts by dispatch time. Ties retain ledger order."""
    analysis_dir = Path(analysis_dir)
    trial = analysis_dir / "fixtures/getter-model-trial/receipt.json"
    receipt = json.loads(trial.read_text())
    pilot = json.loads((analysis_dir / "fixtures/getter-pilot/receipt.json").read_text())
    if receipt["attempts_per_model"] != 1 or receipt["retail_bin_sha256"] != pilot["images"]["retail"]["bin_sha256"]:
        raise ValueError("getter calibration receipt differs from its reference")
    name = "wifi_get_ap_record_process"
    body = [pilot["reference_archive_sha256"], "ieee80211_ioctl.o", f".text.{name}", 0]
    attempts = {}
    for model, result in receipt["candidates"].items():
        if result["link_audit"] != "pass" or result["retail_cases_passed"] != 11:
            raise ValueError(f"unexpected getter calibration result for {model}")
        key = f"getter-calibration/{model}"
        attempts[key] = _attempt(dict(
            id=key, at=receipt["run_date_utc"], cohort="calibration", category="scan queue",
            model=model, function=name, body=body, outcome="accepted",
            cost_usd=result["estimated_cost_usd"], evidence=str(trial.relative_to(analysis_dir.parent)),
        ), analysis_dir.parent)

    path = Path(ledger) if ledger is not None else analysis_dir / "attempts.jsonl"
    if ledger is None and not path.exists():
        return list(attempts.values())
    categories = {(r["model"], r["cohort"], r["body"]): r["category"] for r in attempts.values()}
    with path.open() as stream:
        for lineno, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = _attempt(json.loads(line), analysis_dir.parent)
                stamp = datetime.fromisoformat(row["at"])
                if stamp.utcoffset() is None:
                    raise ValueError("at requires a timestamp with timezone")
                row["at"] = stamp.astimezone(timezone.utc).isoformat(timespec="microseconds")
                key = row["id"]
                if key in attempts and attempts[key] != row:
                    raise ValueError(f"conflicting receipt for attempt {key}")
                family = (row["model"], row["cohort"], row["body"])
                if categories.setdefault(family, row["category"]) != row["category"]:
                    raise ValueError("packet category changed between attempts for one body")
                attempts[key] = row
            except (TypeError, KeyError, ValueError, InvalidOperation) as exc:
                raise ValueError(f"{path}:{lineno}: {exc}") from exc
    return sorted(attempts.values(), key=lambda r: r["at"])


def summarize(attempts):
    """Group comparable work. First-pass and eventual denominators are graded bodies."""
    groups = defaultdict(list)
    for row in sorted(attempts, key=lambda r: r["at"]):
        groups[row["model"], row["cohort"], row["category"]].append(row)
    summaries = []
    for (model, cohort, category), rows in sorted(groups.items()):
        first = {}
        accepted = set()
        for row in rows:
            if row["outcome"] in SCORED:
                first.setdefault(row["body"], row["outcome"] == "accepted")
            if row["outcome"] == "accepted":
                accepted.add(row["body"])
        recent = list(first.values())[-WINDOW:]
        streak = 0
        for passed in reversed(recent):
            if passed:
                break
            streak += 1
        if cohort == "calibration":
            signal, reason = "calibration", "Blind replay of previously characterized work."
        elif streak >= REJECTION_STREAK:
            signal, reason = "review", f"{streak} consecutive first-scored rejections in the window."
        elif len(recent) < WINDOW:
            signal, reason = "insufficient_data", f"{len(recent)} of {WINDOW} distinct first verdicts."
        elif sum(recent) < MIN_PASSES:
            signal, reason = "review", f"Fewer than {MIN_PASSES} first-pass successes in the last {WINDOW} functions."
        else:
            signal, reason = "within_range", "Recent first-pass results meet the review threshold."
        prices = [Decimal(str(r["cost_usd"])) for r in rows if r["cost_usd"] is not None]
        total = sum(prices, Decimal(0))
        unknown = len(rows) - len(prices)
        summaries.append(dict(
            model=model, cohort=cohort, category=category, attempts=len(rows),
            functions=len({r["body"] for r in rows}), scored=len(first),
            first_pass=sum(first.values()), eventual=len(accepted), outcomes=dict(Counter(r["outcome"] for r in rows)),
            cost_usd=float(total), unknown_costs=unknown,
            cost_per_accepted_usd=float(total / len(accepted)) if accepted and not unknown else None,
            recent_n=len(recent), recent_first_pass=sum(recent), consecutive_rejections=streak,
            signal=signal, signal_reason=reason,
        ))
    return summaries
