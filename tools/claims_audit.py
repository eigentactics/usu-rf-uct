#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Audit the ledger's free-text claims against their evidence (area ledger-truth, item 2).

Three checks over ledger/esp32c3.json, each repeatable from committed fixtures:

  board    A note or contract crediting a paired ESP32-C3 board run (capture-X) must match the
           image that run used. Each capture's image is rebuilt at the wave commit that recorded
           it (fixtures/ledger-truth-02/captures.json: commit, linked-from-C sections, and the
           sanity check against the capture's own link-audit). The verdict for each claim is one of:
             kept         the image links the body from C and the workload reached it
                          (the capture's link-audit records an observed caller);
             linked       the image links the body from C; reach not shown;
             not-linked   the image does not link the body from C;
             unverifiable the rebuild does not reproduce the capture's image, so linkage is unknown.
           Wording follows the verdict; it never gets stronger.
  rom-only A ROM_ONLY body (rom_override.ROM_ONLY) may not carry board_reached or the unqualified
           "Its C ran on silicon" sentence (rom_override.py writes the historical wording).
  links    Every repository path a ledger entry names (any field, including free text) exists.
  coverage Wording is not enough: a claim whose verdict is not "kept", or a ROM-run body, may not
           stay coverage "whole" without a reach receipt (tools/reach_receipts.py; AGENTS.md:
           whole means a real caller reached the C on a board workload). --apply demotes such an
           entry to "candidate" (linked -> linked-reach-unshown, not-linked ->
           not-linked-reach-unshown, unverifiable -> reach-unclear, runs_from rom/stub ->
           rom-bound/stub-bound). Until 2026-12-05 this audit changed only the prose, which left
           1,719+ "linked this C (reach not shown)" entries labelled whole (ledger-reach-01).

    python3 -B tools/claims_audit.py collect BUILD_DIR --json OUT.json   (beside a rebuild; stdlib only)
    python3 -B tools/claims_audit.py check [--json REPORT.json] [--apply]

`check` exits 1 when any claim's wording does not match its verdict, or a whole entry lacks the
reach its verdict needs (after --apply, 0).
"""
import argparse
import collections
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
CAPTURES = ROOT / "evidence/ledger-truth-02/captures.json"
# A verdict short of reach, as a candidate class (tools/reach_receipts.py CLASSES).
DEMOTE = {"linked": "linked-reach-unshown", "not-linked": "not-linked-reach-unshown",
          "unverifiable": "reach-unclear"}
DEMOTE_REASON = {
    "linked": "claims_audit: the board image linked this C, but no run showed a caller reaching it",
    "not-linked": "claims_audit: the cited board image does not link this C",
    "unverifiable": "claims_audit: the cited board image cannot be rebuilt; linkage and reach unknown",
    "rom": "claims_audit: a normal link runs the mask-ROM copy, not this C",
    "stub": "claims_audit: the name is bound to 0; neither this C nor ROM runs",
}
ROM_CLASS = {"rom": "rom-bound", "stub": "stub-bound"}


def reach_receipts():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import reach_receipts as module
    finally:
        sys.path.pop(0)
    return module


def coverage_demotion(entry, verdicts):
    """(candidate_class, reason) when a whole entry's evidence falls short of reach, else None.
    A reach receipt (board observation of a real caller) keeps the entry whole whatever the prose."""
    if entry.get("coverage") != "whole" or entry.get("reach_receipt"):
        return None
    if entry.get("runs_from") in ROM_CLASS:
        return ROM_CLASS[entry["runs_from"]], DEMOTE_REASON[entry["runs_from"]]
    for v in ("unverifiable", "not-linked", "linked"):  # the weakest verdict decides
        if v in verdicts:
            return DEMOTE[v], DEMOTE_REASON[v]
    return None

# ---------------------------------------------------------------- collect (runs in old trees)

MAP_OBJ = re.compile(r"^\s*(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(\S+)$")
MAP_ONE = re.compile(r"^ (\.\S+)\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(\S+)$")
MAP_NAME = re.compile(r"^ (\.\S+)$")


def map_sections(text):
    """[(input section, address, size, object)] from a GNU ld map's memory-map part."""
    out = []
    pending = None
    started = False
    for line in text.splitlines():
        if not started:
            started = line.startswith("Linker script and memory map")
            continue
        one = MAP_ONE.match(line)
        if one:
            out.append((one.group(1), int(one.group(2), 16), int(one.group(3), 16), one.group(4)))
            pending = None
            continue
        name = MAP_NAME.match(line)
        if name:
            pending = name.group(1)
            continue
        obj = MAP_OBJ.match(line)
        if obj and pending:
            out.append((pending, int(obj.group(1), 16), int(obj.group(2), 16), obj.group(3)))
        pending = None
    return out


def collect(build):
    """Sections our C (libmain.a) contributes to an image, with sizes, and the image's symbols."""
    build = Path(build)
    maps = sorted(build.glob("*.map"))
    if not maps:
        raise SystemExit(f"{build}: no linker map")
    sections = map_sections(maps[0].read_text(errors="replace"))
    from_c = {}
    for name, address, size, obj in sections:
        if size and "libmain.a(" in obj and name.startswith((".text.", ".iram1.", ".literal.")):
            body = re.sub(r"^\.(?:text|iram1|literal)\.", "", name)
            from_c.setdefault(body, [hex(address), size, obj.split("libmain.a(", 1)[1].rstrip(")")])
    elf = next(iter(sorted(build.glob("*.elf"))), None)
    nm = os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + "nm"
    symbols = {}
    for line in subprocess.check_output([nm, "--defined-only", str(elf)], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "TtWw":
            symbols.setdefault(parts[2], hex(int(parts[0], 16)))
    sizes = {}
    for name, address, size, obj in sections:
        top = name.split(".")[1] if name.count(".") >= 1 else name
        sizes[top] = sizes.get(top, 0) + size
    binary = next(iter(sorted(build.glob("*.bin"))), None)
    return {"build": str(build), "elf": elf.name, "bin_size": binary.stat().st_size if binary else None,
            "from_c": from_c, "symbols": symbols, "section_bytes": sizes}


# ---------------------------------------------------------------- check (local)

# A board claim, as the wave notes and contracts phrase it. Group "rv": the RV32 half, kept.
CLAIMS = [
    # "RV32 differential oracle + paired ESP32-C3 board verified (capture-X)" / "... pass + ... board run"
    re.compile(r"(?P<rv>RV32 differential (?:oracle|pass)) \+ paired (?:ESP32-)?C3 board (?:verified|run|pass)"
               r"(?: \((?P<cap>capture-[\w-]+)\))?"),
    # "RV32 differential oracle verified and paired ESP32-C3 board verified"
    re.compile(r"(?P<rv>RV32 differential oracle verified) and paired ESP32-C3 board verified"),
    # contract: "RV32-verified and board-verified replacement for NAME in ..."
    re.compile(r"(?P<rv>RV32-verified) and board-verified(?P<rest> replacement for [^()]*\([^)]*\)(?: \(Wave \d+\))?)"),
    # waves 41-42 (libpp): "..., 163/165 first-pass + 2/165 v2 RV32, first-try ESP32-C3 board pass"
    re.compile(r"(?P<rv>RV32), first-try ESP32-C3 board pass(?!, in which)"),
]
# Wording already produced from the evidence (this audit, or rom_override's TEXT_FIXES).
DONE = re.compile(r"ran the mask-ROM copy, not this C|ran neither this C nor ROM|linked this C \(reach not shown\)"
                  r"|ran an image that does not link this body|not reproducible; linkage unknown"
                  r"|board run reached this C")
PHRASE = {
    "kept": "board run{cap} reached this C",
    "linked": "board run{cap} linked this C (reach not shown)",
    "not-linked": "board run{cap} ran an image that does not link this body",
    "unverifiable": "board run{cap} not reproducible; linkage unknown",
}
# This audit's own wording, so a repeat run re-checks it against the evidence.
WORDED = re.compile(r"board run(?P<cap> \(capture-[\w-]+\)| of wave\d+)? (?P<phrase>reached this C"
                    r"|linked this C \(reach not shown\)|ran an image that does not link this body"
                    r"|not reproducible; linkage unknown)")
WORDED_VERDICT = {"reached this C": "kept", "linked this C (reach not shown)": "linked",
                  "ran an image that does not link this body": "not-linked",
                  "not reproducible; linkage unknown": "unverifiable"}
PATH = re.compile(r"(?<![\w./-])((?:analysis|baseline|tools|docs)/[\w./@+-]+[\w/])")


def body_name(entry, key):
    section = entry.get("section", "")
    for prefix in (".text.", ".iram1.", ".literal."):
        if section.startswith(prefix):
            return section[len(prefix):]
    return key.split("::")[-1].split("@")[0]


def source_object(entry):
    """The object file our C for this entry compiles to (libmain.a member), e.g. foo.c.obj."""
    return Path(entry["source"]).name + ".obj" if entry.get("source") else None


def verdict(entry, key, capture):
    """kept | linked | not-linked | unverifiable for a board claim backed by `capture` (or None).
    Linkage and reach are judged by the entry's own source object, so a second retail copy
    (`NAME@member`, its C renamed) is not credited with the first copy's link or reach."""
    if not capture or not capture.get("reproducible"):
        return "unverifiable"
    obj = source_object(entry)
    if obj not in capture["from_c"]:
        return "not-linked"
    return "kept" if obj in capture.get("reached", ()) else "linked"


def rewrite(text, verdict_name, where):
    """`text` with each board claim reworded to `verdict_name`; (new text, claims found).
    This audit's own earlier wording is re-checked first, so a claim reworded here is counted once."""
    found = 0

    def refix(m):
        nonlocal found
        found += 1
        cap = m.group("cap") or where
        return "board run" + PHRASE[verdict_name].format(cap=cap)[len("board run"):]
    text = WORDED.sub(refix, text)
    for pattern in CLAIMS:
        def fix(m):
            nonlocal found
            found += 1
            cap = f" ({m.group('cap')})" if "cap" in m.groupdict() and m.group("cap") else where
            phrase = PHRASE[verdict_name].format(cap=cap)
            if "rest" in m.groupdict():
                return f"{m.group('rv')}{m.group('rest')}; the paired ESP32-C3 {phrase}"
            if m.group("rv") == "RV32":
                return f"RV32; the paired ESP32-C3 {phrase}"
            return f"{m.group('rv')}; the paired ESP32-C3 {phrase}"
        text = pattern.sub(fix, text)
    return text, found


def wave_of(evidence):
    m = re.search(r"gemini-trial-01-(wave\d+)-board", evidence or "")
    return m.group(1) if m else None


def check(ledger, captures, rom_only, root=ROOT, apply=False):
    _, rom_reached = rom_override_text(root)  # rom_override.py owns this wording
    findings = collections.defaultdict(list)
    totals = collections.defaultdict(collections.Counter)
    for key, entry in ledger["entries"].items():
        verdicts = set()
        # board: claims on bodies whose C the shipped images run (ROM-run bodies are rom_override's wording)
        if entry.get("runs_from") not in ("rom", "stub"):
            wave = wave_of(entry.get("evidence"))
            for field in ("notes", "contract"):
                text = entry.get(field, "")
                if not any(p.search(text) for p in CLAIMS) and not WORDED.search(text):
                    continue
                capture = captures.get(wave)
                v = verdict(entry, key, capture)
                verdicts.add(v)
                where = f" ({capture['capture']})" if capture and capture.get("capture") else (
                    f" of {wave}" if wave else "")
                new, n = rewrite(text, v, where)
                totals[wave or "(no wave)"][v] += n
                findings["board"].append({"key": key, "field": field, "wave": wave, "verdict": v,
                                          "old": text, "new": new})
                if apply:
                    entry[field] = new
        # coverage: the label must follow the verdict too, not only the prose
        demotion = coverage_demotion(entry, verdicts)
        if demotion:
            findings["coverage"].append({"key": key, "class": demotion[0], "reason": demotion[1]})
            if apply:
                reach_receipts().demote(entry, *demotion, by="claims_audit",
                                        evidence="evidence/ledger-truth-02/captures.json")
        # rom-only: a ROM_ONLY body never runs its C in any image we build now, so it may not carry
        # board_reached or the unqualified "Its C ran on silicon ... (board_reached)" sentence.
        # rom_override.py owns that wording (HISTORICAL_REACHED); this only reports.
        if key in rom_only and (entry.get("board_reached") or rom_reached in entry.get("notes", "")):
            findings["rom-only"].append({"key": key, "field": "notes", "old": entry.get("notes", ""),
                                         "new": "(rerun rom_override.py ledger --apply)"})
        # links: every repository path the entry names exists
        for field, value in entry.items():
            for text in (value if isinstance(value, list) else [value]):
                if isinstance(text, str):
                    for path in PATH.findall(text):
                        if not (Path(root) / path.rstrip(".,;:)").split("#")[0]).exists():
                            findings["links"].append({"key": key, "field": field, "path": path})
    return findings, totals


def rom_override_text(root=ROOT):
    """(ROM_ONLY names, REACHED_NOTE) from rom_override.py, which owns the board_reached wording."""
    import runpy
    sys.path.insert(0, str(Path(root) / "tools/rom-override"))
    try:
        ro = runpy.run_path(str(Path(root) / "tools/rom-override/rom_override.py"), run_name="claims_rom_override")
    finally:
        sys.path.pop(0)
    return set(ro["ROM_ONLY"]), ro["REACHED_NOTE"]


def rom_only_names(root=ROOT):
    """The ROM_ONLY names (rom_override.ROM_ONLY)."""
    return rom_override_text(root)[0]


STATIC = ("member", "source_object", "source_address", "retail_callers", "source_callers")


def capture_record(wave, commit, audit, collected, claimed, rebuilt_audit=None):
    """A captures.json row: the sanity check of a rebuild against the capture's own link-audit, and
    the claimed bodies the rebuilt image links from C. A rebuild that does not reproduce the
    capture's image is recorded as such, and its claims become 'unverifiable'."""
    checks = {}
    functions = audit.get("functions") or {}
    if functions and rebuilt_audit and rebuilt_audit.get("functions"):
        # The rebuild's own link-audit, made by the wave's own tool: every static field of every
        # tracked function must match (the capture adds only its observed_* board fields).
        other = rebuilt_audit["functions"]
        same = [n for n, f in functions.items()
                if n in other and all(f.get(k) == other[n].get(k) for k in STATIC)]
        checks["tracked_functions_static_fields"] = f"{len(same)}/{len(functions)} (rebuilt link-audit)"
        reproducible = len(same) == len(functions) and set(other) == set(functions)
    elif functions:
        same = [n for n, f in functions.items()
                if collected["symbols"].get(n) and int(collected["symbols"][n], 16) == int(f["source_address"], 16)]
        checks["tracked_addresses"] = f"{len(same)}/{len(functions)}"
        reproducible = len(same) == len(functions)
    elif audit.get("bin_size"):
        checks["bin_size"] = f"{collected.get('bin_size')} vs recorded {audit['bin_size']}"
        reproducible = collected.get("bin_size") == audit["bin_size"]
    else:
        reproducible = False
        checks["none"] = "the capture recorded nothing to compare a rebuild with"
    member = re.compile(r"libmain\.a\((.+)\)$")
    reached = {member.search(f["source_object"]).group(1) for f in functions.values()
               if f.get("observed_caller") and f.get("source_object") and member.search(f["source_object"])}
    linked = {row[2] for row in collected["from_c"].values()}
    return {"commit": commit, "capture": audit.get("capture"), "reproducible": reproducible, "checks": checks,
            "from_c": sorted(set(claimed) & linked), "claimed": len(set(claimed)),
            "reached": sorted(set(claimed) & reached)}


def claimed_bodies(ledger):
    """{wave: [body names]} of entries whose notes or contract carry a board claim."""
    out = collections.defaultdict(set)
    for key, entry in ledger["entries"].items():
        wave = wave_of(entry.get("evidence"))
        if wave and entry.get("runs_from") not in ("rom", "stub") and any(
                p.search(entry.get(f, "")) or WORDED.search(entry.get(f, "")) for p in CLAIMS for f in ("notes", "contract")):
            out[wave].add(source_object(entry))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("collect")
    c.add_argument("build")
    c.add_argument("--json", type=Path, required=True)
    f = sub.add_parser("fixture", help="write captures.json from rebuilds: WAVE=COMMIT=COLLECT.json ...")
    f.add_argument("rebuilds", nargs="+")
    k = sub.add_parser("check")
    k.add_argument("--json", type=Path)
    k.add_argument("--apply", action="store_true", help="reword every claim to its verdict")
    args = parser.parse_args(argv)
    if args.command == "collect":
        args.json.write_text(json.dumps(collect(args.build)) + "\n")
        return 0
    ledger = json.loads(LEDGER.read_text())
    if args.command == "fixture":
        claimed = claimed_bodies(ledger)
        waves = {}
        for spec in args.rebuilds:
            wave, commit, path = spec.split("=", 2)
            audit = json.loads((ROOT / f"evidence/gemini-trial-01-{wave}-board/link-audit.json").read_text())
            rebuilt = Path(path).with_name("link-audit.json")
            waves[wave] = capture_record(wave, commit, audit, json.loads(Path(path).read_text()), claimed.get(wave, ()),
                                         json.loads(rebuilt.read_text()) if rebuilt.is_file() else None)
        CAPTURES.parent.mkdir(parents=True, exist_ok=True)
        CAPTURES.write_text(json.dumps({"_doc": "Each wave's board image rebuilt at the commit that recorded its "
                                        "capture (tools/claims_audit.py collect), checked against the capture's "
                                        "own link-audit; from_c lists the claimed entries' source objects (NAME.c.obj) it links from libmain.a; reached, those the capture recorded an observed caller for.",
                                        "waves": waves}, indent=1) + "\n")
        for wave, row in sorted(waves.items(), key=lambda t: int(t[0][4:])):
            print(f"{wave}: reproducible={row['reproducible']} {row['checks']} claimed {row['claimed']} "
                  f"from_c {len(row['from_c'])} reached {len(row['reached'])}")
        return 0
    captures = json.loads(CAPTURES.read_text())["waves"]
    findings, totals = check(ledger, captures, rom_only_names(), apply=args.apply)
    stale = [f for f in findings["board"] if f["old"] != f["new"]]
    rom = [f for f in findings["rom-only"] if f["old"] != f["new"]]
    for wave in sorted(totals, key=lambda w: int(re.sub(r"\D", "", w) or 0)):
        print(f"{wave:10} " + ", ".join(f"{v} {n}" for v, n in sorted(totals[wave].items())))
    print(f"board claims: {sum(sum(t.values()) for t in totals.values())}; wording out of step: {len(stale)}")
    print(f"ROM_ONLY bodies still claiming board_reached: {len(rom)}")
    print(f"missing evidence paths: {len(findings['links'])}")
    print(f"whole entries short of reach (demote to candidate): {len(findings['coverage'])}")
    for f in findings["links"][:20]:
        print(f"  MISSING {f['key']} {f['field']}: {f['path']}")
    if args.json:
        args.json.write_text(json.dumps({"totals": totals, "findings": findings}, indent=1) + "\n")
    if args.apply:
        LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
        return 0
    return 1 if stale or rom or findings["links"] or findings["coverage"] else 0


if __name__ == "__main__":
    sys.exit(main())
