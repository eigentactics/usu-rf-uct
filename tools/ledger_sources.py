#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Derive and verify the `source` of ledger entries that have none (area ledger-truth, item 1).

2,123 entries of ledger/esp32c3.json had no `source` field (their C is named only in
`notes`), so graded_built_audit.py skipped them. This tool fills the field only where three
independent pieces of evidence agree:

  proposal   regress.py's resolve_source(): the file regress actually grades for the entry
             (targets/esp32c3/baseline/main/rate_helpers/NAME.c, with `@member` and GCC clone suffixes stripped).
  build      for an entry whose symbol a removed image links, the DWARF compile unit that defines
             it (graded_built_audit.elf_owners) must be the proposed file; for one no image links,
             the proposed file's compiled object (nm) must define the symbol.
  receipt    where the entry's evidence receipt records `source_sha256`, it must equal the
             proposed file's bytes now or at some commit of that same path (a later fix keeps
             the file; a hash matching no version means another file was graded).

Anything else is reported, never filled. It runs in two steps: `collect` beside each build
(heavy; through testq), and `report` locally on the collected JSON.

    python3 -B tools/ledger_sources.py collect BUILD [BUILD ...] --json OUT.json
    python3 -B tools/ledger_sources.py report OUT.json [OUT2.json ...] [--json REPORT.json] [--apply]
"""
import argparse
import collections
import hashlib
import json
import os
import re
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
# The two keys regress resolves only by stripping a suffix (integrator ruling #924).
SPECIAL_REASONS = {
    "@": "an @member key names a second retail copy of a function (a local copy in another member); "
         "it is graded against, and replaced by, its base function's source",
    "clone": "a GCC clone (.part/.isra/.constprop) has no file of its own; its base function's source "
             "defines the body the clone key grades",
}


def load(path, name):
    saved = list(sys.path)
    sys.path.insert(0, str(Path(path).parent))
    try:
        return runpy.run_path(str(path), run_name=name)
    finally:
        sys.path[:] = saved


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def sourceless(ledger=None):
    entries = (ledger or json.loads(LEDGER.read_text()))["entries"]
    return {k: e for k, e in entries.items() if not e.get("source")}


def proposals(entries):
    regress = load(ROOT / "tools/regress.py", "ledger_sources_regress")
    out = {}
    for key, entry in entries.items():
        found = regress["resolve_source"](key, entry)
        out[key] = str(found) if found is not None else None
    return out


def symbol_of(key):
    return key.split("::")[-1].split("@")[0]


# ---------------------------------------------------------------- collect (beside a build)

def collect(builds):
    graded = load(ROOT / "tools/graded_built_audit.py", "ledger_sources_graded")
    entries = sourceless()
    wanted = {symbol_of(k) for k in entries}
    result = {"builds": []}
    for build in builds:
        build = Path(build).resolve()
        root = graded["source_root"](build)
        compiled = graded["compiled_sources"](build, root)
        owners = graded["elf_owners"](build / "c3_diagnostic.elf", root, wanted)
        objects = {}
        for unit in json.loads((build / "compile_commands.json").read_text()):
            path = unit["file"] if os.path.isabs(unit["file"]) else os.path.join(unit["directory"], unit["file"])
            rel = graded["relative"](path, root)
            obj = unit.get("output")
            if rel is None or not obj or not rel.endswith(".c"):
                continue
            obj = obj if os.path.isabs(obj) else os.path.join(unit["directory"], obj)
            if not os.path.isfile(obj):
                continue
            names = set()
            for line in subprocess.check_output([tool("nm"), "--defined-only", obj], text=True).splitlines():
                parts = line.split()
                if len(parts) == 3 and parts[1] in "TtWw":
                    names.add(parts[2])
            objects[rel] = sorted(names & (wanted | {graded["CLONE"].sub("", w) for w in wanted}))
        result["builds"].append({
            "build": str(build), "variant": graded["sdkconfig_variant"]((build / "sdkconfig").read_text()),
            "compiled": sorted(compiled),
            "owners": {s: sorted(str(o) for o in v) for s, v in owners.items()},
            "objects": {k: v for k, v in objects.items() if v},
        })
    return result


# ---------------------------------------------------------------- report (local)

def receipt_check(key, entry, source):
    """("none"|"current"|"history"|"mismatch", detail)."""
    path = ROOT / (entry.get("oracle_evidence") or entry.get("evidence", ""))
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return "none", None
    v = data.get("verification") or data
    want = v.get("source_sha256") if isinstance(v, dict) else None
    if not want:
        return "none", None
    if hashlib.sha256((ROOT / source).read_bytes()).hexdigest() == want:
        return "current", None
    revs = subprocess.check_output(["git", "log", "--format=%H", "--", source], cwd=ROOT, text=True).split()
    for rev in revs:
        try:
            blob = subprocess.check_output(["git", "show", f"{rev}:{source}"], cwd=ROOT, stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError:
            continue
        if hashlib.sha256(blob).hexdigest() == want:
            return "history", rev[:10]
    return "mismatch", want


def static_only(source, symbol):
    """Does `source` define `symbol` only as a file-local `static` function? (graded_built_audit's)"""
    return load(Path(__file__).resolve().parent / "graded_built_audit.py",
                "ledger_sources_static")["static_only"](source, symbol, ROOT)


def build_variant(build):
    """The archive-family variant of a collected build: as recorded by `collect` (from the build's
    sdkconfig), else from its check-script directory name (mesh-lc builds use the flash-only
    controller: targets/esp32c3/baseline/sdkconfig.ble-mesh-lc)."""
    if isinstance(build, dict) and build.get("variant"):
        return build["variant"]
    name = Path(build["build"] if isinstance(build, dict) else build).name
    return {"bt": True, "flash": name.endswith("-flash") or name.startswith("mesh-lc"),
            "mesh": name.startswith("mesh"), "mesh_lc": name.startswith("mesh-lc")}


def classify(key, entry, proposal, evidence, graded):
    """(verdict, detail). verdict: verified | unverified | disagrees | no_proposal.
    Only builds whose variant links the entry's archive family count (as graded_built_audit
    decides it): the IRAM controller's NAME is not the flash controller's NAME."""
    if proposal is None:
        return "no_proposal", "regress resolves no file"
    family = graded["archive_family"](entry)
    builds = [b for b in evidence if graded["applies"](family, build_variant(b))]
    sym = symbol_of(key)
    base = graded["CLONE"].sub("", sym)
    owners, defined_by = set(), set()
    for b in builds:
        # A clone key's own symbol first; its base only when the clone itself is not linked.
        owners |= set(b["owners"].get(sym) or b["owners"].get(base, ()) if base != sym else b["owners"].get(sym, ()))
        for src, names in b["objects"].items():
            if sym in names or (base != sym and base in names and src == proposal):
                defined_by.add(src)
    receipt, rdetail = receipt_check(key, entry, proposal)
    if receipt == "mismatch":
        return "disagrees", f"receipt source_sha256 {rdetail[:12]} matches no version of {proposal}"
    # None: a compile unit outside the repository or unresolved (no information, not a disagreement).
    repo_owners = {o for o in owners if o and o != "None" and not o.startswith("<")}
    if proposal in repo_owners:
        extra = sorted(repo_owners - {proposal})
        return "verified", f"linked: DWARF owner; receipt {receipt}" + (
            f"; same name also in {extra} (local statics)" if extra else "")
    if repo_owners and proposal in defined_by and all(static_only(o, sym) for o in repo_owners):
        # The image links only same-named file-local statics (e.g. two `static void timer_stop`
        # helpers) and the global body is unlinked; the proposed object defines the global.
        return "verified", (f"unlinked global: object defines it; linked {sorted(repo_owners)} are "
                            f"same-name statics; receipt {receipt}")
    if repo_owners:
        return "disagrees", f"linked from {sorted(repo_owners)}, not {proposal}"
    if proposal in defined_by:
        extra = sorted(defined_by - {proposal})
        return "verified", f"unlinked: object defines it; receipt {receipt}" + (
            f"; also defined by {extra}" if extra else "")
    if defined_by:
        return "disagrees", f"defined by {sorted(defined_by)}, not {proposal}"
    if owners:
        return "unverified", f"resolved to {sorted(owners)} (ROM or stub) and no compiled object defines it"
    return "unverified", "no build compiles a file defining it"


def report(evidence_files, apply=False):
    graded = load(ROOT / "tools/graded_built_audit.py", "ledger_sources_graded")
    ledger = json.loads(LEDGER.read_text())
    entries = sourceless(ledger)
    props = proposals(entries)
    evidence = [b for path in evidence_files for b in json.loads(Path(path).read_text())["builds"]]
    rows = {}
    for key, entry in entries.items():
        verdict, detail = classify(key, entry, props[key], evidence, graded)
        rows[key] = {"proposal": props[key], "verdict": verdict, "detail": detail}
    # Multi-definition: a symbol defined by more than one compiled repo file in one build.
    multi = {}
    for b in evidence:
        seen = collections.defaultdict(set)
        for src, names in b["objects"].items():
            for n in names:
                seen[n].add(src)
        for n, srcs in seen.items():
            if len(srcs) > 1:
                multi.setdefault(n, set()).update(srcs)
    counts = collections.Counter(r["verdict"] for r in rows.values())
    if apply:
        for key, row in rows.items():
            if row["verdict"] != "verified":
                continue
            entry = ledger["entries"][key]
            entry["source"] = row["proposal"]
            sym = key.split("::")[-1]
            if "@" in sym:
                entry["source_reason"] = SPECIAL_REASONS["@"]
            elif graded["CLONE"].sub("", sym) != sym and Path(row["proposal"]).stem not in (sym, sym.replace(".", "_")):
                entry["source_reason"] = SPECIAL_REASONS["clone"]
        LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
    return {"counts": dict(counts), "rows": rows,
            "multi_definitions": {k: {"sources": sorted(v),
                                      "static_only": sorted(x for x in v if static_only(x, k))}
                                  for k, v in sorted(multi.items())}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("collect")
    c.add_argument("builds", nargs="+")
    c.add_argument("--json", type=Path, required=True)
    r = sub.add_parser("report")
    r.add_argument("evidence", nargs="+")
    r.add_argument("--json", type=Path)
    r.add_argument("--apply", action="store_true", help="write `source` for verified entries only")
    args = parser.parse_args(argv)
    if args.command == "collect":
        args.json.write_text(json.dumps(collect(args.builds), indent=1) + "\n")
        return 0
    result = report(args.evidence, args.apply)
    print(f"source-less entries: {sum(result['counts'].values())}: {result['counts']}")
    for key, row in result["rows"].items():
        if row["verdict"] != "verified":
            print(f"  {row['verdict']:11} {key}: {row['detail']}")
    print(f"symbols defined by more than one compiled file: {len(result['multi_definitions'])}")
    for name, row in list(result["multi_definitions"].items())[:30]:
        print(f"  MULTI {name}: {row['sources']} (file-local statics: {row['static_only']})")
    if args.json:
        args.json.write_text(json.dumps(result, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
