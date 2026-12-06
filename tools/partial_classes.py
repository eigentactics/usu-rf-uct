#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Why is each `evidence_strength: partial` body partial? (area ledger-truth, item 3)

A body is "partial" when some retail conditional branch of it was not reached both ways by any
graded case (ledger_sync.py). This classifies every such branch site from the body's regress
receipt (`regress.py --keys ... --receipts DIR`) and the retail disassembly, with the classifier
case_exemptions.py already uses for verify.py's exemption table:

  a  the missing outcome is an assert/hang exit (abort, __assert_func, `j .`, or the BLE ROM
     platform table's assert_err/assert_param);
  c  libmesh: the branch tests the OS adapter's _log_write slot for NULL (ESP-IDF always sets it);
  n  the site never executed under any case (the block holding it is unreached);
  x  the site is not in the body: a branch of another function sharing its executable section;
  u  executed one way only; the other outcome is a plain code path no case reached;
  b  the other outcome was reached only by a beyond-domain case (domain_label.py).

Each body then gets the set of classes of its sites, and the report counts sites and bodies per
class and per archive, which is what decides the cheapest class to fix.

    python3 -B tools/partial_classes.py RECEIPTS_DIR [--json OUT.json]
"""
import argparse
import collections
import json
import re
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
PINNED = ROOT / "sdk/c3-radio-archives.sha256"
IDF = Path.home() / "esp/esp-idf"
ORDER = "acxbnu"


def case_exemptions():
    sys.path.insert(0, str(ROOT / "oracle/rv32"))
    try:
        ce = runpy.run_path(str(ROOT / "oracle/rv32/case_exemptions.py"), run_name="partial_classes_ce")
    finally:
        sys.path.pop(0)
    rules = dict(ce["RULES"])
    Rules = ce["ArchiveRules"]
    bt = IDF / "components/bt/controller/lib_esp32c3_family/esp32c3"
    # The flash-only controller asserts through the same ROM platform table as libbtdm_app.a.
    rules.setdefault("libbtdm_app_flash.a", Rules("libbtdm_app_flash.a", bt / "libbtdm_app_flash.a",
                                                  "libbtdm_app_flash", None, plf_assert=True))
    mesh = IDF / "components/bt/esp_ble_mesh/lib/lib/esp32c3"
    rules.setdefault("libble_mesh.a", Rules("libble_mesh.a", mesh / "libble_mesh.a", "libble_mesh", None))
    return ce, rules


def pinned():
    out = {}
    for line in PINNED.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 2:
            out[parts[0]] = parts[1]
    return out


def archive_of(entry, receipt, archives):
    """IDF-relative pinned archive path: from the receipt's archive_sha256 (verify.py), else
    from the ledger entry's archive (verify_btdm_flash.py / verify_ble_mesh.py receipts have
    none), matched by its pinned path suffix."""
    rel = archives.get(receipt.get("archive_sha256", ""))
    if rel:
        return rel
    name = entry.get("archive", "")
    hits = [p for p in archives.values() if p == name or p.split("/esp32c3/", 1)[-1] == name]
    if len(hits) != 1:
        raise LookupError(f"archive {name!r} matches {len(hits)} pinned archives")
    return hits[0]


def classify_receipt(ce, rules, archives, receipt, entry=None):
    """(archive name, {site: class}) for one accepted receipt."""
    rel = archive_of(entry or {}, receipt, archives)
    lib = IDF / rel
    name = Path(rel).name
    rule = rules.get(name)
    if rule is None:
        rule = ce["ArchiveRules"](name, lib, name[:-2], None)
    elif rule.lib != lib:
        rule = ce["ArchiveRules"](name, lib, rule.label, rule.search, rule.log_write_null, rule.plf_assert)
    missing, beyond = ce["one_way_sites"](receipt)
    function = receipt.get("function") or receipt.get("target")
    member = receipt.get("member") or (entry or {}).get("member")
    insns = ce["disassemble"](lib, member, function)
    sites = {hex(site): ce["classify"](rule, insns, site, seen) for site, seen in missing.items()}
    sites.update({hex(site): "b" for site in beyond})
    return rel, sites


def report(receipts_dir):
    ce, rules = case_exemptions()
    archives = pinned()
    ledger = json.loads(LEDGER.read_text())["entries"]
    partial = {k for k, e in ledger.items() if e.get("evidence_strength") == "partial"}
    # regress.py names each receipt after its key with every other character made "_".
    by_file = {re.sub(r"[^A-Za-z0-9_.-]", "_", k): k for k in partial}
    bodies, problems = {}, {}
    for path in sorted(Path(receipts_dir).glob("*.json")):
        key = by_file.get(path.stem)
        if key is None:
            continue
        receipt = json.loads(path.read_text())
        if receipt.get("outcome") != "accepted":
            problems[key] = f"outcome {receipt.get('outcome')}"
            continue
        try:
            archive, sites = classify_receipt(ce, rules, archives, receipt, ledger[key])
        except (LookupError, OSError, ValueError) as error:
            problems[key] = str(error)
            continue
        classes = "".join(c for c in ORDER if c in sites.values())
        bodies[key] = {"archive": archive, "sites": sites, "classes": classes}
    site_counts = collections.Counter(c for b in bodies.values() for c in b["sites"].values())
    by_set = collections.Counter(b["classes"] for b in bodies.values())
    by_archive = collections.defaultdict(collections.Counter)
    for b in bodies.values():
        by_archive[Path(b["archive"]).name][b["classes"]] += 1
    only = {c: sum(1 for b in bodies.values() if b["classes"] == c) for c in ORDER}
    return {"partial": len(partial), "classified": len(bodies), "problems": problems,
            "sites": dict(site_counts), "bodies_by_class_set": dict(by_set.most_common()),
            "bodies_with_only": only,
            "by_archive": {a: dict(c.most_common()) for a, c in sorted(by_archive.items())},
            "bodies": bodies}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("receipts", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    r = report(args.receipts)
    print(f"partial bodies: {r['partial']}; classified {r['classified']}; problems {len(r['problems'])}")
    print("sites by class:", r["sites"])
    print("bodies whose every site is one class:", r["bodies_with_only"])
    print("bodies by class set:", r["bodies_by_class_set"])
    for archive, counts in r["by_archive"].items():
        print(f"  {archive:28} {counts}")
    for key, why in list(r["problems"].items())[:10]:
        print(f"  PROBLEM {key}: {why}")
    if args.json:
        args.json.write_text(json.dumps(r, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
