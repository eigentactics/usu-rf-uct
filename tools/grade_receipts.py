#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier-1 check of the public grading receipts in ledger/receipts/.

Each ledger entry has exactly one reduced receipt (schema usu-grade-receipt/1; see ledger/README.md):
body identity, source hashes, oracle and engine identities, fixture digest, case count,
mutation-sweep counts, outcome, evidence strength and date; nothing else. This checks that

  * every C3, C3 Rust, S3 and EFR32 ledger entry has a receipt with its key and body identity,
    and no receipt is orphaned;
  * S3: the receipt's source_sha256 is the ledger's and the published file's bytes, and its
    closure hash is the ledger's and the published closure's (oracle/xtensa/oracle/bundle.py);
  * C3 Rust: the cfg-specific object hash is the stable per-body source identity; source_sha256
    records the whole-crate source graded at that object's last material change;
  * C3: the receipt's published_sha256 is the published source's bytes; a receipt without a raw
    grading receipt behind it says so (historical: true, receipt_unavailable) and has no grade fields;
  * receipts carry only the allowed fields (no retail bytes, disassembly, cases or survivor sites).

usage: tools/grade_receipts.py check [--no-closure]      (exit 1 on any problem)
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oracle.armv8m.spec import survivor_positions_sha256  # noqa: E402

RECEIPTS = ROOT / "ledger" / "receipts"
SCHEMA = "usu-grade-receipt/1"
RUST_REACH_SCHEMA = "c3-rust-reach-receipt/1"
TARGETS = ("esp32c3", "esp32c3-rust", "esp32s3", "efr32mg21")
BODY = {"archive", "archive_sha256", "member", "section", "offset"}
TOP = {"schema", "target", "ledger_key", "body", "source", "oracle", "engines", "fixture", "mutation_sweep", "outcome",
       "evidence_strength", "branch_coverage", "coverage", "date", "historical", "receipt_unavailable", "language", "build"}
SOURCE = {"path", "kind", "sha256", "closure_sha256", "published_sha256", "published_rebind"}   # rebind: tools/c3_published_rebinds.py
ORACLE = {"recorded_in_commit", "oracle_files_sha256", "family"}
ENGINES = {"used", "dual_engine", "identities"}
FIXTURE = {"digest", "case_set_sha256", "validated", "cases", "held", "unclassified_survivors", "result_basis"}
SWEEP = {"tried", "caught", "by_kind", "survivors", "unreviewed_survivors", "survivor_classes", "survivor_approval",
         "survivors_reviewed", "survivor_positions_sha256"}
EFR32_REVIEW = "docs/efr32mg21-survivor-rules.md"
EFR32_VERDICTS = ROOT / "ledger/efr32mg21-survivor-verdicts.json"
BUILD = {"target", "rustc_vV", "manifest_sha256", "object_sha256", "object_bytes",
         "cargo_toml_sha256", "cargo_lock_sha256", "rust_toolchain_sha256", "source_inputs_sha256"}
GRADE_FIELDS = {"oracle", "engines", "fixture", "mutation_sweep", "outcome", "date"}
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HEX_ADDRESS = re.compile(r"0x[0-9a-f]+\Z")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fname(key):
    return re.sub(r"[^A-Za-z0-9_.@+-]", "_", key) + ".json"


def shape(name, receipt):
    """Problems with the receipt's fields (only the allowed ones, of the allowed kinds)."""
    out = []
    for field, allowed in ((None, TOP), ("body", BODY), ("source", SOURCE), ("oracle", ORACLE), ("engines", ENGINES),
                           ("fixture", FIXTURE), ("mutation_sweep", SWEEP), ("build", BUILD)):
        obj = receipt if field is None else receipt.get(field)
        if obj is None:
            continue
        if not isinstance(obj, dict):
            out.append(f"{name}: {field} is not an object")
            continue
        extra = set(obj) - allowed
        if extra:
            out.append(f"{name}: unexpected field(s) {sorted(extra)} in {field or 'receipt'}")
    ids = (receipt.get("engines") or {}).get("identities") or {}
    if any(not isinstance(v, (str, type(None))) or (isinstance(v, str) and len(v) > 80) for v in ids.values()):
        out.append(f"{name}: engine identities must be short strings")
    if receipt.get("schema") != SCHEMA:
        out.append(f"{name}: schema {receipt.get('schema')!r}")
    return out


def arm_survivor_review(name, receipt, upheld, reviews):
    """Bind reviewed EFR32 survivors to the measured counts and the public rules."""
    sweep = receipt.get("mutation_sweep")
    fixture = receipt.get("fixture")
    if not isinstance(sweep, dict) or not isinstance(fixture, dict):
        return [f"{name}: missing EFR32 mutation sweep or fixture"]

    tried, caught, survivors, unreviewed = (sweep.get(key) for key in
                                           ("tried", "caught", "survivors", "unreviewed_survivors"))
    unclassified = fixture.get("unclassified_survivors")
    counts = (tried, caught, survivors, unreviewed, unclassified)
    if any(type(count) is not int or count < 0 for count in counts):
        return [f"{name}: invalid EFR32 mutation counts"]
    if tried != caught + survivors or not unclassified <= unreviewed <= survivors:
        return [f"{name}: inconsistent EFR32 mutation counts"]

    problems = []
    position_digest = sweep.get("survivor_positions_sha256")
    if not isinstance(position_digest, str) or not HEX64.fullmatch(position_digest):
        problems.append(f"{name}: missing or invalid EFR32 survivor position digest")
    if not survivors and position_digest != survivor_positions_sha256(()):
        problems.append(f"{name}: empty EFR32 survivor set has the wrong digest")

    held = bool(unreviewed)
    strength = "fixture-held" if held else "strong"
    if fixture.get("held") is not held or receipt.get("evidence_strength") != strength:
        problems.append(f"{name}: EFR32 evidence strength disagrees with unreviewed survivors")

    reviewed_count = survivors - unreviewed
    positions = {}
    for row in upheld:
        if not isinstance(row, list) or len(row) != 4:
            problems.append(f"{name}: malformed EFR32 upheld survivor verdict")
            continue
        offset, bit, rule, review_id = row
        if (type(offset) is not int or type(bit) is not int or
                not 0 <= bit < 8 or not 0 <= 8 * offset + bit < tried or
                not isinstance(rule, str) or not rule or
                not isinstance(review_id, str) or review_id not in reviews):
            problems.append(f"{name}: invalid EFR32 upheld survivor verdict {row!r}")
            continue
        if (offset, bit) in positions:
            problems.append(f"{name}: duplicate EFR32 upheld survivor verdict at {offset}.{bit}")
        positions[offset, bit] = rule
    if len(positions) != reviewed_count:
        problems.append(f"{name}: EFR32 survivor count disagrees with upheld verdicts")
    if not held and survivor_positions_sha256(positions) != position_digest:
        problems.append(f"{name}: EFR32 strong body requires an upheld verdict at every survivor position")

    review = sweep.get("survivors_reviewed")
    if not reviewed_count and review is None:
        return problems
    if not isinstance(review, dict) or set(review) != {"count", "rules", "review_date", "evidence"}:
        return problems + [f"{name}: missing or malformed EFR32 survivor review"]
    if not reviewed_count or type(review["count"]) is not int or review["count"] != reviewed_count:
        problems.append(f"{name}: reviewed EFR32 survivor count does not match the sweep")
    rules = review["rules"]
    if (not isinstance(rules, dict) or not rules or
            any(not key or type(count) is not int or count <= 0 for key, count in rules.items()) or
            sum(rules.values()) != reviewed_count or rules != Counter(positions.values())):
        problems.append(f"{name}: EFR32 survivor review rule counts do not match the sweep")
    if not isinstance(review["review_date"], str) or not DATE.fullmatch(review["review_date"]):
        problems.append(f"{name}: EFR32 survivor review date is missing or invalid")
    if review["evidence"] != EFR32_REVIEW or not (ROOT / EFR32_REVIEW).is_file():
        problems.append(f"{name}: EFR32 survivor review must cite its public rules")
    return problems


def arm_survivor_verdicts(entries):
    try:
        data = json.loads(EFR32_VERDICTS.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        return {}, {}, [f"efr32mg21: cannot read survivor verdicts: {exc}"]
    if not isinstance(data, dict) or set(data) != {"reviews", "upheld"}:
        return {}, {}, ["efr32mg21: malformed survivor verdict registry"]
    reviews, upheld = data["reviews"], data["upheld"]
    if not isinstance(reviews, dict) or not isinstance(upheld, dict):
        return {}, {}, ["efr32mg21: malformed survivor verdict registry"]
    problems = []
    for key, digests in reviews.items():
        if not key or not isinstance(digests, list) or not digests or any(
                not isinstance(digest, str) or not HEX64.fullmatch(digest) for digest in digests):
            problems.append(f"efr32mg21: review {key!r} has invalid evidence digests")
    for key, rows in upheld.items():
        if key not in entries or not isinstance(rows, list) or not rows:
            problems.append(f"efr32mg21/{key}: invalid upheld survivor verdict list")
    return reviews, upheld, problems


def rust_reach(entries, root=ROOT):
    """Validate Rust-only board reach without conflating it with the C body's receipt."""
    problems = []
    folder = root / "tools" / "reach-receipts" / "esp32c3-rust"
    wanted = set()
    for key, row in entries.items():
        receipt_rel = row.get("reach_receipt")
        if row.get("coverage") != "whole":
            if receipt_rel:
                problems.append(f"esp32c3-rust/{key}: candidate has a reach_receipt")
            continue
        expected_rel = f"tools/reach-receipts/esp32c3-rust/{fname(key)}"
        if receipt_rel != expected_rel:
            problems.append(f"esp32c3-rust/{key}: whole entry reach_receipt is not {expected_rel}")
            continue
        wanted.add(fname(key))
        path = root / receipt_rel
        if not path.is_file():
            problems.append(f"esp32c3-rust/{key}: reach receipt is missing")
            continue
        try:
            receipt = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(f"esp32c3-rust/{key}: invalid reach receipt: {exc}")
            continue
        if set(receipt) != {"schema", "ledger_key", "body", "observations", "observations_total"}:
            problems.append(f"esp32c3-rust/{key}: unexpected reach receipt fields")
        if receipt.get("schema") != RUST_REACH_SCHEMA or receipt.get("ledger_key") != key:
            problems.append(f"esp32c3-rust/{key}: reach receipt identity is wrong")
        body = receipt.get("body") or {}
        expected_body = {field: row.get(field) for field in BODY}
        if body != expected_body:
            problems.append(f"esp32c3-rust/{key}: reach receipt body differs from the ledger")
        observations = receipt.get("observations") or []
        if not observations or receipt.get("observations_total") != len(observations):
            problems.append(f"esp32c3-rust/{key}: reach receipt has no complete observation count")
        for index, observation in enumerate(observations):
            label = f"esp32c3-rust/{key}: observation {index}"
            expected_fields = {"method", "image_sha256", "caller", "site", "workload", "result", "date", "evidence"}
            if not isinstance(observation, dict) or set(observation) != expected_fields:
                problems.append(f"{label} has unexpected fields")
                continue
            if observation["method"] != "trace" or observation["result"] != "pass":
                problems.append(f"{label} is not a passing caller trace")
            if not HEX64.match(observation["image_sha256"] or "") or not HEX_ADDRESS.match(observation["site"] or ""):
                problems.append(f"{label} has an invalid image hash or call site")
            if not observation["caller"] or not observation["workload"] or not DATE.match(observation["date"] or ""):
                problems.append(f"{label} lacks caller, workload or date")
            evidence_rel = observation["evidence"]
            evidence_path = root / evidence_rel
            if not evidence_rel.startswith("evidence/") or not evidence_path.is_file():
                problems.append(f"{label} evidence is missing or outside evidence/")
                continue
            try:
                evidence = json.loads(evidence_path.read_text())
            except (OSError, json.JSONDecodeError) as exc:
                problems.append(f"{label} has invalid evidence: {exc}")
                continue
            function = (evidence.get("functions") or {}).get(key) or {}
            if evidence.get("schema") != "c3-rust-link-audit/1" or \
                    evidence.get("application_sha256") != observation["image_sha256"] or \
                    evidence.get("workload") != observation["workload"] or \
                    any((evidence.get("outcomes") or {}).get(role) != "pass" for role in ("retail", "source")):
                problems.append(f"{label} does not match its passing link audit")
            # Rust objects are linked either beside the C reconstruction in libmain (C3_RUST_HELPERS)
            # or inside the selectable Rust libnet80211 (C3_NET80211=rust, entry-traced). The
            # archive form must also name the graded object its traced twin was rebuilt beside.
            archive_object = function.get("source_object") == f"c3-net80211/libnet80211_rust.a({key}.o)"
            if archive_object and (function.get("object_sha256") != row.get("object_sha256") or
                                   not HEX64.match(function.get("traced_object_sha256") or "")):
                problems.append(f"{label} does not bind the graded and traced Rust objects")
            if function.get("member") != row.get("member") or \
                    (function.get("source_object") != f"esp-idf/main/libmain.a({key}.o)" and
                     not archive_object) or \
                    not HEX_ADDRESS.match(function.get("source_address") or "") or \
                    function.get("observed_caller") != observation["caller"] or \
                    function.get("call_address") != observation["site"]:
                problems.append(f"{label} does not bind the Rust object and observed caller")
    if folder.is_dir():
        for orphan in sorted({path.name for path in folder.glob("*.json")} - wanted):
            problems.append(f"esp32c3-rust/{orphan}: reach receipt has no whole ledger entry")
    return problems


def load_bundle():
    spec = importlib.util.spec_from_file_location("oracle_bundle", ROOT / "oracle/xtensa/oracle/bundle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(closure=True):
    problems = []
    bundle = load_bundle() if closure else None
    for target in TARGETS:
        entries = json.loads((ROOT / "ledger" / f"{target}.json").read_text())["entries"]
        if target == "esp32c3-rust":
            problems += rust_reach(entries)
        if target == "efr32mg21":
            reviews, upheld, verdict_problems = arm_survivor_verdicts(entries)
            problems += verdict_problems
        folder = RECEIPTS / target
        wanted = {fname(k) for k in entries}
        for orphan in sorted({p.name for p in folder.glob("*.json")} - wanted):
            problems.append(f"{target}/{orphan}: no ledger entry")
        for key, row in entries.items():
            path = folder / fname(key)
            name = f"{target}/{path.name}"
            if not path.is_file():
                problems.append(f"{name}: missing receipt for ledger entry {key}")
                continue
            r = json.loads(path.read_text())
            problems += shape(name, r)
            if target == "efr32mg21":
                rows = upheld.get(key, [])
                problems += arm_survivor_review(name, r, rows if isinstance(rows, list) else [], reviews)
            if r.get("ledger_key") != key:
                problems.append(f"{name}: ledger_key {r.get('ledger_key')!r}")
            body = r.get("body") or {}
            for f in ("member", "section", "offset"):
                if body.get(f) != row.get(f):
                    problems.append(f"{name}: body {f} {body.get(f)!r} != ledger {row.get(f)!r}")
            if row.get("archive_sha256") and body.get("archive_sha256") != row["archive_sha256"]:
                problems.append(f"{name}: body archive_sha256 differs from the ledger")
            src = r.get("source") or {}
            published = ROOT / src.get("path", "")
            if not src.get("path") or not published.is_file():
                problems.append(f"{name}: source {src.get('path')!r} is not in the tree")
                continue
            ledger_src = row["source"].split(":", 1)[-1] if row["source"].startswith("coordinator-smoke:") else row["source"]
            if ledger_src != src["path"]:
                problems.append(f"{name}: source path {src['path']} != ledger {ledger_src}")
            if target != "esp32c3":
                if target == "esp32c3-rust":
                    if (src.get("sha256") != row.get("source_sha256") or
                            not HEX64.match(src.get("sha256") or "")):
                        problems.append(f"{name}: source_sha256 does not bind the graded crate snapshot")
                elif not (src.get("sha256") == row.get("source_sha256") == sha(published)):
                    problems.append(f"{name}: source_sha256 does not bind the published bytes")
                if closure and row.get("source_closure_sha256") and not (
                        src.get("closure_sha256") == row["source_closure_sha256"] == bundle.closure_sha256(published)):
                    problems.append(f"{name}: source_closure_sha256 does not bind the published closure")
                if r.get("historical") or not r.get("outcome"):
                    problems.append(f"{name}: a {target} receipt must come from its raw receipt")
                if target == "esp32c3-rust":
                    build = r.get("build") or {}
                    expected = {
                        "target": row.get("rust_target"),
                        "rustc_vV": row.get("rustc_vV"),
                        "object_sha256": row.get("object_sha256"),
                        "object_bytes": row.get("object_bytes"),
                        "cargo_toml_sha256": row.get("cargo_toml_sha256"),
                        "cargo_lock_sha256": row.get("cargo_lock_sha256"),
                        "rust_toolchain_sha256": row.get("rust_toolchain_sha256"),
                        "source_inputs_sha256": row.get("source_inputs_sha256"),
                    }
                    for field, value in expected.items():
                        if build.get(field) != value:
                            problems.append(f"{name}: build {field} differs from the ledger")
                    for field, rel in (("cargo_toml_sha256", "targets/esp32c3/rust/Cargo.toml"),
                                       ("cargo_lock_sha256", "targets/esp32c3/rust/Cargo.lock"),
                                       ("rust_toolchain_sha256", "targets/esp32c3/rust/rust-toolchain.toml")):
                        if build.get(field) != sha(ROOT / rel):
                            problems.append(f"{name}: build {field} does not bind {rel}")
                    for field in ("manifest_sha256", "object_sha256", "cargo_toml_sha256",
                                  "cargo_lock_sha256", "rust_toolchain_sha256"):
                        if not HEX64.match(build.get(field) or ""):
                            problems.append(f"{name}: build {field} missing")
                    if build.get("source_inputs_sha256") is not None and not HEX64.match(
                            build["source_inputs_sha256"]):
                        problems.append(f"{name}: build source_inputs_sha256 is invalid")
                    if r.get("language") != "rust" or row.get("language") != "rust":
                        problems.append(f"{name}: language is not rust")
                    if r.get("coverage") != row.get("coverage") or r.get("outcome") != "accepted":
                        problems.append(f"{name}: Rust coverage differs from the ledger or grade is not accepted")
            else:
                if src.get("published_sha256") != sha(published):
                    problems.append(f"{name}: published_sha256 does not match {src['path']}")
                if not HEX64.match(src.get("sha256") or ""):
                    problems.append(f"{name}: source sha256 missing")
                if r.get("historical"):
                    if not r.get("receipt_unavailable"):
                        problems.append(f"{name}: historical receipt without receipt_unavailable")
                    if GRADE_FIELDS & set(r):
                        problems.append(f"{name}: historical receipt carries grade fields {sorted(GRADE_FIELDS & set(r))}")
                elif r.get("outcome") != "accepted" or not (r.get("oracle") or {}).get("oracle_files_sha256"):
                    problems.append(f"{name}: a non-historical receipt needs an accepted outcome and its oracle identity")
                else:
                    problems += claim_problems(name, r, row)
    return problems


STRENGTH_CHANGE = r"(?:audit|reproduction)[^.]*evidence_strength [\w-]+ -> {}\b"


def claim_problems(name, receipt, row):
    """A non-historical C3 receipt states the ledger's strength and coverage, unless the ledger records the
    change: its notes name the audit or reproduction that set the current strength, and its `promoted` or
    `demoted` field the coverage change (claims audit R13, 2026-12-07), or, for an unverified entry,
    its `prior_coverage` (the receipt's) and `unverified_reason`."""
    problems = []
    strength, coverage = row.get("evidence_strength"), row.get("coverage")
    if receipt.get("evidence_strength") != strength and not re.search(
            STRENGTH_CHANGE.format(re.escape(str(strength))), row.get("notes") or ""):
        problems.append(f"{name}: receipt says {receipt.get('evidence_strength')}, the ledger {strength}, "
                        "and no audit note names the change")
    if receipt.get("coverage") != coverage and not (
            (coverage == "whole" and row.get("promoted")) or (coverage == "candidate" and row.get("demoted"))
            # ledger_sync.py: an oracle that stops passing makes the entry unverified, keeping the
            # receipt's coverage in prior_coverage and the reason in unverified_reason
            or (coverage == "unverified" and row.get("prior_coverage") == receipt.get("coverage")
                and row.get("unverified_reason"))
            # an entry promoted to whole (reach receipt) after its grade receipt was written, then made
            # unverified by a regrade: the promotion record names the coverage change (bt-ptrscreen merge)
            or (coverage == "unverified" and row.get("prior_coverage") == "whole" and row.get("promoted")
                and row.get("unverified_reason"))):
        problems.append(f"{name}: receipt says coverage {receipt.get('coverage')}, the ledger {coverage}, "
                        "and no promoted/demoted record names the change")
    return problems


def historical_mismatches():
    """Historical C3 receipts whose stated strength or coverage differs from the ledger (exempt; counted)."""
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    count = 0
    for path in (RECEIPTS / "esp32c3").glob("*.json"):
        r = json.loads(path.read_text())
        row = ledger.get(r.get("ledger_key"))
        if r.get("historical") and row and (r.get("evidence_strength") != row.get("evidence_strength")
                                            or r.get("coverage") != row.get("coverage")):
            count += 1
    return count


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("check",))
    ap.add_argument("--no-closure", action="store_true", help="skip the S3 closure hashes (needs git)")
    a = ap.parse_args(argv)
    problems = check(closure=not a.no_closure)
    for p in problems[:60]:
        print(p)
    print(f"historical C3 receipts whose claims differ from the ledger (exempt): {historical_mismatches()}")
    counts = {}
    for target in TARGETS:
        rs = [json.loads(p.read_text()) for p in (RECEIPTS / target).glob("*.json")]
        counts[target] = (len(rs), sum(bool(r.get("historical")) for r in rs))
    print(f"grade receipts: C3 {counts['esp32c3'][0]} ({counts['esp32c3'][0] - counts['esp32c3'][1]} from a raw receipt, "
          f"{counts['esp32c3'][1]} historical), C3 Rust {counts['esp32c3-rust'][0]}, "
          f"S3 {counts['esp32s3'][0]}, EFR32MG21 {counts['efr32mg21'][0]}; {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
