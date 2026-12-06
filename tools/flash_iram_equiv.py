#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Is the shared (IRAM) C safe for each btdm_flash body? Diff the two retail bodies (ruling #1224).

1,116 btdm_flash:: ledger entries are graded against rate_helpers/ C, written to the IRAM
controller's retail (libbtdm_app.a). In our flash-only images that C's ROM-table calls reach the
flash archive's own functions through btdm_flash_rom_tables.c (fixtures/ledger-truth-04). So the
C is right for the flash body exactly when the two retail bodies do the same thing once each
table call is read as the function the shim puts in that slot.

This compares the two archive bodies with rom_equiv.py's normaliser (aliases, CFG dataflow,
table-slot folding, feature multisets), folding table slots through the shim instead of the ROM
table map:

  identical / equivalent   same instructions or same features: the shared C is safe by construction;
  similar / differs        a callee, constant, data reference or struct offset differs: a candidate
                           for targeted cases or its own flash C;
  placeholder / missing    one body is a stub, or a body could not be located;
  variant                  the shared C already selects a flash path (rate_helpers/btdm/variant.h).

A 'similar' pair whose only difference is the lui constant of a table slot past 2047 counts as
equivalent; pointer + constant table indexing folds exactly in rom_equiv (48ced3f5).

    python3 -B tools/flash_iram_equiv.py --json OUT.json        (needs IDF_PATH and the toolchain)
"""
import argparse
import collections
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
SHIM = ROOT / "targets/esp32c3/baseline/main/btdm_flash_rom_tables.c"
SAFE = {"identical", "equivalent", "variant"}


def rom_equiv():
    sys.path.insert(0, str(ROOT / "tools/rom-override"))
    try:
        re_ = runpy.run_path(str(ROOT / "tools/rom-override/rom_equiv.py"), run_name="flash_iram_equiv_re")
    finally:
        sys.path.pop(0)
    # Table slots past 2047 bytes fold exactly in rom_equiv itself since 48ced3f5 (coord-4, #1239),
    # which replaced this tool's local patch of Function.step.
    return re_


def shim_slots(text=None):
    """{(table pointer, byte offset): flash function} from btdm_flash_rom_tables.c."""
    text = text if text is not None else SHIM.read_text()
    arrays = {}
    for m in re.finditer(r"(\w+)\[\w*\]\s*=\s*\{(.*?)\n\};", text, re.S):
        arrays[m.group(1)] = {int(i): name for i, name in re.findall(r"\[(\d+)\]\s*=\s*\(void \*\)(\w+)", m.group(2))}
    out = {}
    for pointer, array in re.findall(r"\b(r_\w+_funcs_p)\s*=\s*(\w+)\s*;", text):
        for index, name in arrays.get(array, {}).items():
            out[(pointer, 4 * index)] = name
    return out


def table_offset_only(diff):
    """A 'similar' diff whose only difference is IRAM-side lui constants (multiples of 4096): the
    high part of a ROM-table slot offset past 2047, which the flash body's direct call does not need."""
    if set(diff) != {"consts"}:
        return False
    consts = diff["consts"]
    def value(c):   # "4096", or "2 x 4096" when the multisets differ in count
        try:
            return int(str(c).split(" x ")[-1], 0)
        except ValueError:
            return None
    return not consts.get("archive_only") and all(
        (v := value(c)) is not None and v % 4096 == 0 for c in consts.get("rom_only", ()))


def pairs(ledger):
    """[(key, flash row, iram row)] for each btdm_flash entry graded against rate_helpers C."""
    out = []
    for key, entry in sorted(ledger.items()):
        if not key.startswith("btdm_flash::") or "/rate_helpers/" not in entry.get("source", ""):
            continue
        name = key.split("::", 1)[1]
        iram = ledger.get(name)
        flash_row = dict(archive="libbtdm_app_flash.a", member=entry["member"], section=entry["section"],
                         offset=entry.get("offset", 0), symbol=name)
        iram_row = None if iram is None else dict(archive="libbtdm_app.a", member=iram["member"],
                                                  section=iram["section"], offset=iram.get("offset", 0), symbol=name)
        out.append((key, flash_row, iram_row))
    return out


def sweep(limit=None):
    re_ = rom_equiv()
    ledger = json.loads(LEDGER.read_text())["entries"]
    folds = re_["Folds"]({}, shim_slots())
    rows = {}
    with tempfile.TemporaryDirectory() as td:
        archives = re_["Archives"](td)
        for key, flash_row, iram_row in pairs(ledger)[:limit]:
            if iram_row is None:
                rows[key] = {"class": "missing", "detail": "no IRAM ledger entry of the same name"}
                continue
            try:
                flash = re_["archive_function"](archives, flash_row)
                iram = re_["archive_function"](archives, iram_row)
            except (KeyError, ValueError, OSError) as error:
                rows[key] = {"class": "missing", "detail": str(error)[:200]}
                continue
            if flash is None or iram is None:
                rows[key] = {"class": "missing", "detail": "body not located in " + ("flash" if flash is None else "IRAM")}
                continue
            result = re_["compare"](iram, flash, folds)
            cls = result["class"]
            if cls == "similar" and table_offset_only(result.get("diff") or {}):
                cls = "equivalent"   # the only difference is the lui that reaches a table slot past 2047
            if "btdm/variant.h" in (ROOT / ledger[key]["source"]).read_text():
                cls = "variant"      # the shared C already has its own BTDM_FLASH_VARIANT path
            rows[key] = {"class": cls, "compare_class": result["class"], "diff": result.get("diff"),
                         "sets": result.get("sets"), "iram_insns": result.get("rom_insns"),
                         "flash_insns": result.get("archive_insns")}
    counts = collections.Counter(r["class"] for r in rows.values())
    return {"entries": len(rows), "counts": dict(counts),
            "candidates": sorted(k for k, r in rows.items() if r["class"] not in SAFE), "rows": rows}


RISK = re.compile(r" Open flash-only risk \(flash_iram_equiv[^)]*\):[^.]*\.")


def risk_note(row):
    """The contract note for a candidate (ruling #1239): an open risk, not a status change."""
    kinds = sorted(k for k, v in (row.get("sets") or {}).items() if v.get("archive_only") or v.get("rom_only"))
    if not kinds:
        kinds = sorted(row.get("diff") or {})
    return (f" Open flash-only risk (flash_iram_equiv, {row['class']}): the flash retail body differs from the IRAM"
            f" retail body this shared C follows ({', '.join(kinds) or 'operation mix'}).")


def mark(result, ledger_path=LEDGER):
    """Set the risk note on each candidate's contract and clear it elsewhere; returns the count noted."""
    ledger = json.loads(ledger_path.read_text())
    noted = 0
    for key, row in result["rows"].items():
        entry = ledger["entries"].get(key)
        if entry is None:
            continue
        base = RISK.sub("", entry.get("contract", "")).rstrip()
        if key in result["candidates"] and row["class"] in ("similar", "differs", "placeholder", "missing"):
            entry["contract"] = base + risk_note(row)
            noted += 1
        else:
            entry["contract"] = base
    ledger_path.write_text(json.dumps(ledger, indent=2) + "\n")
    return noted


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--mark", type=Path, metavar="RESULT.json",
                        help="write the open-risk contract notes from a saved result (no disassembly) and exit")
    args = parser.parse_args(argv)
    if args.mark:
        print(f"contract notes set on {mark(json.loads(args.mark.read_text()))} entries")
        return 0
    result = sweep(args.limit)
    print(f"btdm_flash entries on rate_helpers C: {result['entries']}; {result['counts']}; "
          f"candidates {len(result['candidates'])}")
    if args.json:
        args.json.write_text(json.dumps(result, indent=1, default=list) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
