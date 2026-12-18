#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Check that the source the ledger grades is the source the firmware build compiles.

The emulator and regress grade each ledger entry's `source` (ledger/esp32c3.json). The
firmware compiles whatever integration.cmake selects. Before 3ffa5ed6 those differed for four
libbtdm_app_flash.a bodies: the ledger graded `btdm_flash_helpers/NAME.c` while the flash build
linked `rate_helpers/NAME.c`, so the fixes of #45, #46 and #47 were graded but not shipped.

Build mode (authoritative), for each BUILD_DIR (an idf.py build with c3_diagnostic.elf):
  - the build's variant comes from its sdkconfig: Bluetooth on or off, IRAM or flash-only
    controller, BLE mesh. A ledger entry applies to the build when its archive is linked in
    that variant (Wi-Fi/PHY/PP archives always; libbtdm_app.a with an IRAM controller;
    libbtdm_app_flash.a with the flash-only one; libble_mesh.a with mesh);
  - compiled sources come from compile_commands.json;
  - the object that defines each ledger symbol in the linked ELF comes from DWARF: the
    symbol's address (nm) falls in a compile unit's .debug_aranges range, and that unit's
    DW_AT_name is the source file. (The linker map only names libmain.a(NAME.c.obj), which
    cannot tell rate_helpers/NAME.c from btdm_flash_helpers/NAME.c.)

  Per applicable entry with a source:
    mismatch        the ELF's definition comes from another repo source than the ledger's
    not_built       the ELF links a definition that is not repo C (retail) and the ledger
                    source is not compiled in this build
    two_candidates  more than one compiled file is named after the symbol (NAME.c in two
                    directories), whichever the linker picked
  and, for information: linked (defined by the ledger source), linked_via_base (a GCC-clone
  key NAME.isra.0 whose NAME the ledger source defines), unlinked (compiled, not in the ELF),
  rom (the link resolves the symbol to the chip ROM, as retail's does), stub (the link binds the
  symbol to 0: a feature an IDF ROM script compiles out, such as esp32c3.rom.ble_cca.ld's), not_c (compiled, but
  the ELF links a non-C definition: link_owners.py's finding), absent
  (neither compiled nor linked). Retail builds (empty C3_RATE_HELPERS) are skipped.
  Across all builds given: ledger sources no given build compiles (with the reason: no
  variant applies, or not_built above).
  runs_from (failing): a rom or stub entry whose ledger entry lacks the matching
  "runs_from" ("rom" or "stub"), or, in a build without C3_ROM_OVERRIDE, an entry marked
  "runs_from": "rom" that the build links from C. The ledger must say which bodies' C a
  normal image never runs (fixtures/rom-override-03).

Static mode (--static flash|iram): no build; evaluates integration.cmake's quoted
"${VAR}/NAME.c" source lists for the controller build (all conditions taken as true, which is
what the removal builds do) and checks the libbtdm_app(_flash).a entries the same way. It is
fast and needs no toolchain, so the unit suite runs it on every tree.

    python3 -B tools/graded_built_audit.py BUILD_DIR [BUILD_DIR ...] [--json OUT]
    python3 -B tools/graded_built_audit.py --static flash [--cmake FILE]

Flash static mode also checks the ROM-table slots the btdm_flash C calls through (see the
"ROM-table slots" section): empty_slot, unresolved_new and slot_allowlist findings fail, and so do
shim_map (shim vs verify_btdm_flash's slot maps) and slot_target (the slot's function is no callee of
the flash retail body) with their allowlist checks (rom_table_slots.SLOT_FAILING).

    python3 -B tools/graded_built_audit.py --static flash --write-slot-baseline   (re-pin unresolved refs)

Exit 1 on any failing finding (FAILING).
"""
import argparse
import bisect
import collections
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import link_owners
from rom_table_slots import SLOT_BASELINE, SLOT_FAILING, audit_slots, baseline_document, slot_findings

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
RUST_LEDGER = ROOT / "ledger/esp32c3-rust.json"
CMAKE = ROOT / "tools/leaf-campaign/integration.cmake"
FAILING = ("mismatch", "not_built", "two_candidates", "data_mismatch", "data_not_built", "runs_from") + SLOT_FAILING
ROM = "<rom>"  # an absolute symbol from the ROM linker scripts (esp32c3.rom*.ld PROVIDEs)
STUB = "<stub>"  # an absolute symbol at 0 (esp32c3.rom.ble_cca.ld, ble_test.ld, ...: NAME = 0)
CLONE = re.compile(r"(\.(isra|constprop|part|cold|lto_priv)\.\d+)+$")


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


# ---------------------------------------------------------------- ledger and variants

def archive_family(entry):
    archive = entry.get("archive", "libnet80211.a")
    name = Path(archive).name
    if name == "libbtdm_app_flash.a":
        return "btdm_flash"
    if name == "libbtdm_app.a":
        return "btdm"
    if name == "libble_mesh.a":
        return "ble_mesh_lc" if "log_compressed" in archive else "ble_mesh"
    if name in ("libbtbb.a", "libbttestmode.a"):
        return "bt_other"
    return "wifi"


def applies(family, variant):
    """Is an archive family linked in a build variant {bt, flash, mesh, mesh_lc}?"""
    if family == "wifi":
        return True
    if family == "btdm":
        return variant["bt"] and not variant["flash"]
    if family == "btdm_flash":
        return variant["bt"] and variant["flash"]
    if family == "ble_mesh":
        return variant["mesh"] and not variant["mesh_lc"]
    if family == "ble_mesh_lc":
        return variant["mesh"] and variant["mesh_lc"]
    return variant["bt"]


def ledger_entries(path=LEDGER):
    """[(key, symbol, family, source)] for every ledger entry that names a source."""
    rows = []
    for key, entry in json.loads(Path(path).read_text())["entries"].items():
        if entry.get("source"):
            rows.append((key, key.split("::")[-1], archive_family(entry), entry["source"]))
    return rows


ALLOWLIST = Path(__file__).resolve().parent / "graded_built_allowlist.json"


def no_source(path=LEDGER, allowlist=ALLOWLIST):
    """(keys without a `source` and not allowlisted, stale allowlist keys). Every function entry
    must name the C it is graded and built from; ledger_entries() can only audit those that do."""
    entries = json.loads(Path(path).read_text())["entries"]
    allowed = json.loads(Path(allowlist).read_text()).get("entries", {}) if Path(allowlist).is_file() else {}
    missing = sorted(k for k, e in entries.items() if not e.get("source") and k not in allowed)
    stale = sorted(k for k in allowed if k not in entries or entries[k].get("source"))
    return missing, stale


def data_rows(path=LEDGER):
    """[(key, symbol, family, source)] for the ledger's data_entries (data_verify.py grades them)."""
    rows = []
    for key, entry in json.loads(Path(path).read_text()).get("data_entries", {}).items():
        rows.append((key, key.split("::")[-1], archive_family(entry), entry["source"]))
    return rows


def compare_data(rows, variant, compiled, located):
    """Data rows: the linked definition must come from the row's source. located(symbol) ->
    None (not linked), "retail" (a non-libmain definition), or the repo source of its libmain
    object (from the linker map)."""
    found = collections.defaultdict(list)
    for key, symbol, family, source in rows:
        if not applies(family, variant):
            continue
        built = located(symbol)
        if built is None:
            found["data_absent" if source not in compiled else "data_unlinked"].append(key)
        elif built == source:
            found["data_linked"].append(key)
        elif built == "retail":
            found["data_not_c" if source in compiled else "data_not_built"].append(
                {"key": key, "ledger": source, "built": "(retail)"})
        else:
            found["data_mismatch"].append({"key": key, "ledger": source, "built": built})
    for kind in ("data_not_c",):
        found[kind] = [item["key"] for item in found.get(kind, [])]
    return found


def data_locator(build, compiled):
    """located(symbol) for compare_data, from nm and the linker map."""
    addresses = {}
    for line in subprocess.check_output([tool("nm"), "--defined-only", str(build / "c3_diagnostic.elf")],
                                        text=True).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "BDRSGVC":  # a global wins over a same-named static
            addresses[parts[2]] = int(parts[0], 16)
        elif len(parts) == 3 and parts[1] in "bdrsgvc":
            addresses.setdefault(parts[2], int(parts[0], 16))
    path = build / "c3_diagnostic.map"
    ranges = link_owners.map_ranges(path.read_text()) if path.exists() else []
    starts = [r[0] for r in ranges]
    by_name = collections.defaultdict(set)
    for source in compiled:
        by_name[Path(source).name].add(source)

    def located(symbol):
        if symbol not in addresses:
            return None
        obj = link_owners.owner(ranges, starts, addresses[symbol]) or ""
        m = link_owners.C_MEMBER.search(obj)
        if not m:
            return "retail" if obj else "(unknown)"
        hits = by_name.get(m[1], set())
        return next(iter(hits)) if len(hits) == 1 else f"ambiguous:{m[1]}"
    return located


def sdkconfig_variant(text):
    on = {m[1] for m in re.finditer(r"^(CONFIG_\w+)=y$", text, re.M)}
    return {"bt": "CONFIG_BT_ENABLED" in on,
            "flash": "CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY" in on,
            "mesh": "CONFIG_BLE_MESH_V11_SUPPORT" in on,
            "mesh_lc": "CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE" in on}


# ---------------------------------------------------------------- core comparison

def static_only(source, symbol, root=None):
    """Does repository `source` define `symbol` only as a file-local `static` function?"""
    try:
        text = ((root or Path(__file__).resolve().parent.parent) / source).read_text(errors="replace")
    except (OSError, TypeError):
        return False
    defs = re.findall(rf"^([^\n;{{}}]*?)\b{re.escape(symbol)}\s*\([^;{{]*\)\s*\{{", text, re.M)
    return bool(defs) and all(re.search(r"\bstatic\b", d) for d in defs)


def compare(entries, variant, compiled, owners=None):
    """entries: [(key, symbol, family, source)]; compiled: set of repo-relative sources;
    owners: {symbol: {repo-relative source, or None for a non-repo definition}} for the
    symbols the ELF defines (a static name can be defined by several units),
    or None in static mode (then a symbol's definition is the compiled file named after it).
    Returns {kind: [finding]} and the applicable sources."""
    by_stem = collections.defaultdict(set)
    for path in compiled:
        if path.endswith(".c"):
            by_stem[Path(path).stem].add(path)
    found = collections.defaultdict(list)
    applicable = set()
    for key, symbol, family, source in entries:
        if not applies(family, variant):
            continue
        applicable.add(source)
        candidates = sorted(by_stem.get(symbol, set()) | ({source} & compiled))
        if len(by_stem.get(symbol, ())) > 1:
            found["two_candidates"].append({"key": key, "ledger": source, "compiled": candidates})
        if owners is None:
            named = sorted(by_stem.get(symbol, set()) - {source})
            if source in compiled:
                found["linked"].append(key)
            elif named:
                found["mismatch"].append({"key": key, "ledger": source, "built": named[0]})
            else:
                found["not_built"].append({"key": key, "ledger": source})
            continue
        base = CLONE.sub("", symbol)
        # Same-named file-local statics in other sources are other functions, not this body
        # (e.g. two `static void timer_stop` helpers beside libbttestmode's global timer_stop).
        for name in (symbol, base):
            if name in owners:
                kept = {b for b in owners[name] if b in (None, ROM, STUB) or b == source or not static_only(b, name)}
                owners = {**owners, name: kept} if kept else {k: v for k, v in owners.items() if k != name}
        if symbol in owners or base in owners:
            built = owners.get(symbol, set())
            if source in built:
                found["linked"].append(key)
            elif base != symbol and source in owners.get(base, ()):
                # A GCC-clone key (NAME.isra.0): the ledger source defines NAME and another unit
                # gives the clone's name to a thunk that calls it, so the graded body runs.
                found["linked_via_base"].append(key)
            elif built == {ROM}:
                # The link resolves NAME to the chip ROM, as retail does: neither the C nor the
                # blob's flash copy runs (placement_audit.py's "resolved to ROM").
                found["rom"].append(key)
            elif built == {STUB}:
                # NAME = 0 in a ROM script: the feature is compiled out and nothing runs.
                found["stub"].append(key)
            elif built and all(b is None for b in built):
                if source in compiled:  # compiled but lost the link: link_owners.py's finding
                    found["not_c"].append(key)
                else:
                    found["not_built"].append({"key": key, "ledger": source})
            else:
                found["mismatch"].append({"key": key, "ledger": source,
                                          "built": ", ".join(sorted(b for b in built if b)) or "(not repo C)"})
        elif source in compiled:
            found["unlinked"].append(key)
        else:
            found["absent"].append({"key": key, "ledger": source})
    return found, applicable


# ---------------------------------------------------------------- build mode

def source_root(build):
    cache = (build / "CMakeCache.txt").read_text()
    home = re.search(r"^CMAKE_HOME_DIRECTORY:INTERNAL=(.*)$", cache, re.M)
    project = Path(os.path.realpath(home[1]))
    # The diagnostic's project is <repo>/targets/esp32c3/baseline. An app-ab wrapper project
    # (bench/app-ab/build.sh: OUT_DIR/project, anywhere) symlinks main/ into the repository, and its
    # depth below the repository depends on OUT_DIR: find the repository by its ledger instead.
    for start in (project, Path(os.path.realpath(project / "main"))):
        for candidate in (start, *start.parents):
            if (candidate / "ledger/esp32c3.json").is_file():
                return candidate
    return project.parents[2]


def relative(path, root):
    real = os.path.realpath(path)
    try:
        return str(Path(real).relative_to(root))
    except ValueError:
        return None


def compiled_sources(build, root):
    out = set()
    for unit in json.loads((build / "compile_commands.json").read_text()):
        path = unit["file"] if os.path.isabs(unit["file"]) else os.path.join(unit["directory"], unit["file"])
        rel = relative(path, root)
        if rel is not None:
            out.add(rel)
    return out


def cu_names(elf):
    """{CU offset: source path} from the top-level DIEs of .debug_info."""
    text = subprocess.check_output([tool("readelf"), "--debug-dump=info", "--dwarf-depth=1", str(elf)],
                                   text=True, errors="replace")
    names = {}
    offset = name = comp_dir = None

    def flush():
        if offset is not None and name is not None:
            names[offset] = name if os.path.isabs(name) or not comp_dir else os.path.join(comp_dir, name)
    for line in text.splitlines():
        m = re.match(r"\s*Compilation Unit @ offset (0x[0-9a-f]+):", line)
        if m:
            flush()
            offset, name, comp_dir = int(m[1], 16), None, None
            continue
        m = re.match(r"\s*<[0-9a-f]+>\s+DW_AT_(name|comp_dir)\s*:\s*(?:\(.*?\):\s*)?(.*)$", line)
        if m and offset is not None:
            if m[1] == "name" and name is None:
                name = m[2].strip()
            elif m[1] == "comp_dir" and comp_dir is None:
                comp_dir = m[2].strip()
    flush()
    return names


def cu_ranges(elf):
    """Sorted (start, end, CU offset) from .debug_aranges."""
    text = subprocess.check_output([tool("readelf"), "--debug-dump=aranges", str(elf)], text=True)
    ranges, cu = [], None
    for line in text.splitlines():
        m = re.match(r"\s*Offset into \.debug_info:\s*(0x[0-9a-f]+|\d+)", line)
        if m:
            cu = int(m[1], 0)
            continue
        m = re.match(r"\s+([0-9a-f]{8})\s+([0-9a-f]{8})\s*$", line)
        if m and cu is not None:
            start, length = int(m[1], 16), int(m[2], 16)
            if start and length:
                ranges.append((start, start + length, cu))
    ranges.sort()
    return ranges


def staged_origins(build, root, sources):
    """{build-dir copy: ledger source} for sources the build staged byte-for-byte into its own
    tree (targets/esp32c3/baseline/main/CMakeLists.txt copies C3_FREE_BSS_SOURCE to free_bss_candidate.c)."""
    by_bytes = {}
    for source in sources:
        try:
            by_bytes.setdefault((root / source).read_bytes(), source)
        except OSError:
            pass
    out = {}
    build_rel = relative(build, root)
    # The diagnostic stages under BUILD/esp-idf/main; an app-ab build (bench/app-ab/ours.cmake, included
    # at project level) stages the same copies at the build root.
    staged = list((build / "esp-idf").rglob("*.c")) if (build / "esp-idf").is_dir() else []
    for path in staged + sorted(build.glob("*.c")):
        origin = by_bytes.get(path.read_bytes())
        if origin:
            out[relative(path, root) or str(path)] = origin
    return out, build_rel


def map_fallback(build, compiled, rust_objects=None):
    """address -> source for code without DWARF (top-level asm entry stubs): the linker map's
    libmain.a(NAME.c.obj) input section, resolved to the one compiled file named NAME.c
    ("ambiguous:NAME.c" if two are)."""
    path = build / "c3_diagnostic.map"
    if not path.exists():
        return lambda address: None
    ranges = link_owners.map_ranges(path.read_text())
    starts = [r[0] for r in ranges]
    by_name = collections.defaultdict(set)
    rust_objects = dict(rust_objects or {})
    for source in compiled:
        by_name[Path(source).name].add(source)

    def lookup(address):
        obj = link_owners.owner(ranges, starts, address)
        rust = re.search(r"/libmain\.a\(([^/()]+\.o)\)$", obj or "")
        if rust and rust[1] in rust_objects:
            return rust_objects[rust[1]]
        m = link_owners.C_MEMBER.search(obj or "")
        if not m:
            return None
        hits = by_name.get(m[1], set())
        return next(iter(hits)) if len(hits) == 1 else f"ambiguous:{m[1]}"
    return lookup


def cache_list(build, name):
    """Return one semicolon-separated CMake cache list."""
    cache = (Path(build) / "CMakeCache.txt").read_text()
    match = re.search(rf"^{re.escape(name)}:\w+=(.*)$", cache, re.M)
    return [item for item in (match[1].split(";") if match else []) if item]


def rust_sources(entries, selected, ledger=RUST_LEDGER):
    """Replace selected C ledger sources with their independently graded Rust source."""
    selected = set(selected)
    if not selected:
        return list(entries), {}, set()
    rust = json.loads(Path(ledger).read_text())["entries"]
    missing = selected - rust.keys()
    if missing:
        raise ValueError("C3_RUST_HELPERS missing from Rust ledger: " + ", ".join(sorted(missing)))
    replaced, objects, sources = [], {}, set()
    for key, symbol, family, source in entries:
        if key in selected:
            source = rust[key]["source"]
            objects[f"{symbol}.o"] = source
            sources.add(source)
        replaced.append((key, symbol, family, source))
    return replaced, objects, sources


def elf_owners(elf, root, symbols, staged=None, fallback=None):
    """{symbol: {repo-relative defining source, or None if not repo C}} for wanted symbols."""
    staged = staged or {}
    fallback = fallback or (lambda address: None)
    wanted = set(symbols) | {CLONE.sub("", s) for s in symbols}
    addresses = collections.defaultdict(set)
    rom, stub = set(), set()
    for line in subprocess.check_output([tool("nm"), "--defined-only", str(elf)], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[2] in wanted:
            if parts[1] in "TtWw":
                addresses[parts[2]].add(int(parts[0], 16))
            elif parts[1] == "A":
                (stub if int(parts[0], 16) == 0 else rom).add(parts[2])
    names = cu_names(elf)
    ranges = cu_ranges(elf)
    starts = [r[0] for r in ranges]
    owners = collections.defaultdict(set)
    for symbol, found in addresses.items():
        for address in found:
            i = bisect.bisect_right(starts, address) - 1
            path = names.get(ranges[i][2]) if i >= 0 and ranges[i][0] <= address < ranges[i][1] else None
            # Top-level asm entry stubs have no compile unit, or one named after the
            # assembler's temporary /tmp/ccXXXX.s: use the linker map for those.
            rel = (relative(path, root) if path else None) or fallback(address)
            owners[symbol].add(staged.get(rel, rel))
    for symbol in rom - set(owners):
        owners[symbol] = {ROM}
    for symbol in stub - set(owners):
        owners[symbol] = {STUB}
    return dict(owners)


def is_retail(build):
    cache = (build / "CMakeCache.txt").read_text()
    helpers = re.search(r"^C3_RATE_HELPERS:\w+=(.*)$", cache, re.M)
    return not (helpers and helpers[1].strip())


def runs_from_findings(found, ledger_entries, overridden):
    """Ledger "runs_from" against the build's classes. found: compare()'s result;
    ledger_entries: the ledger's {key: entry}; overridden: the build has C3_ROM_OVERRIDE on."""
    bad = []
    for kind, value in (("rom", "rom"), ("stub", "stub")):
        for key in found.get(kind, ()):
            if ledger_entries.get(key, {}).get("runs_from") != value:
                bad.append({"key": key, "ledger": f"runs_from={ledger_entries.get(key, {}).get('runs_from')}",
                            "built": f"resolved to {kind}: mark it \"runs_from\": \"{value}\""})
    if not overridden:
        for key in found.get("linked", ()):
            if ledger_entries.get(key, {}).get("runs_from") == "rom":
                bad.append({"key": key, "ledger": "runs_from=rom",
                            "built": "linked from C without C3_ROM_OVERRIDE: drop runs_from"})
    return bad


def audit_build(build, entries, ledger=LEDGER):
    build = Path(build)
    root = source_root(build)
    variant = sdkconfig_variant((build / "sdkconfig").read_text())
    variant["ble_workload"] = bool(re.search(r"^C3_BLE_WORKLOAD:\w+=(ON|1|TRUE|YES)$",
                                             (build / "CMakeCache.txt").read_text(), re.M | re.I))
    staged, _ = staged_origins(build, root, {e[3] for e in entries})
    entries, rust_objects, rust_compiled = rust_sources(entries, cache_list(build, "C3_RUST_HELPERS"))
    compiled = {staged.get(p, p) for p in compiled_sources(build, root)} | rust_compiled
    owners = elf_owners(build / "c3_diagnostic.elf", root, {e[1] for e in entries}, staged,
                        map_fallback(build, compiled, rust_objects))
    found, applicable = compare(entries, variant, compiled, owners)
    for kind, items in compare_data(data_rows(), variant, compiled, data_locator(build, compiled)).items():
        found[kind] = items
    overridden = bool(re.search(r"^C3_ROM_OVERRIDE:\w+=(ON|1|TRUE|YES)$",
                                (build / "CMakeCache.txt").read_text(), re.M | re.I))
    found["runs_from"] = runs_from_findings(found, json.loads(Path(ledger).read_text())["entries"], overridden)
    return {"build": str(build), "variant": variant, "compiled": compiled, "found": found,
            "applicable": applicable, "families": None, "staged": staged}


# ---------------------------------------------------------------- static mode

def cmake_sources(text, flash, helpers=()):
    """Repo-relative .c files integration.cmake can add, taking every condition as true."""
    dirs = {"C3_RATE_SOURCE_DIR": "targets/esp32c3/baseline/main/rate_helpers",
            "C3_SUPPORT_DIR": "targets/esp32c3/baseline/main",
            "C3_BTDM_SRC_DIR": "targets/esp32c3/baseline/main/btdm_flash_helpers" if flash else "targets/esp32c3/baseline/main/rate_helpers",
            "CMAKE_CURRENT_LIST_DIR": "tools/leaf-campaign", "rate_dir": "tools/leaf-campaign"}
    out = set()
    for var, rest in re.findall(r'"\$\{(\w+)\}(/[^"$*]+\.c)"', text):
        if var in dirs:
            out.add(os.path.normpath(dirs[var] + rest))
    for symbol in helpers:  # foreach(symbol IN LISTS C3_RATE_HELPERS)
        out.add(f"{dirs['C3_RATE_SOURCE_DIR']}/{symbol}.c")
    return out


def audit_static(entries, flash, cmake_text, slots=True, **slot_args):
    """slots (flash only): also check the compiled btdm_flash sources' ROM-table references against
    btdm_flash_rom_tables.c (audit_slots; slot_args: shim_text, override, baseline, allowlist)."""
    variant = {"bt": True, "flash": flash, "mesh": False, "mesh_lc": False}
    bt = [e for e in entries if e[2] == ("btdm_flash" if flash else "btdm")]
    compiled = cmake_sources(cmake_text, flash)
    found, applicable = compare(bt, variant, compiled)
    table = None
    if flash and slots:
        sources = {e[3] for e in bt} & compiled
        sources |= set(slot_args.get("override") or ()) & compiled
        slot_args.setdefault("bodies", {e[3]: e[1] for e in bt})
        more, table = audit_slots(sources, **slot_args)
        found.update(more)
    return {"build": f"static:{'flash' if flash else 'iram'}", "variant": variant, "compiled": compiled,
            "found": found, "applicable": applicable, "families": {"btdm_flash" if flash else "btdm"},
            "table": table}


# ---------------------------------------------------------------- report

def summarize(reports, entries):
    compiled_anywhere = set().union(*(r["compiled"] for r in reports)) if reports else set()
    applicable_anywhere = set().union(*(r["applicable"] for r in reports)) if reports else set()
    never = collections.defaultdict(list)
    scope = set()
    for r in reports:
        scope |= r["families"] if r["families"] is not None else {e[2] for e in entries}
    for key, _symbol, family, source in entries:
        if family in scope and source not in compiled_anywhere:
            reason = "applies, not compiled" if source in applicable_anywhere else "no variant applies"
            never[(family, reason, str(Path(source).parent))].append(key)
    return [{"family": f, "reason": r, "dir": d, "count": len(keys), "examples": keys[:5]}
            for (f, r, d), keys in sorted(never.items())]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("builds", nargs="*", type=Path)
    parser.add_argument("--static", choices=("flash", "iram"), action="append", default=[])
    parser.add_argument("--cmake", type=Path, default=CMAKE)
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--write-slot-baseline", action="store_true",
                        help="with --static flash: rewrite empty_slot_baseline.json from the current tree")
    args = parser.parse_args(argv)
    if not args.builds and not args.static:
        parser.error("give BUILD_DIR(s) or --static")
    entries = ledger_entries(args.ledger)
    reports = [audit_static(entries, mode == "flash", args.cmake.read_text()) for mode in args.static]
    if args.write_slot_baseline:
        for r in reports:
            if r.get("table"):
                if r["table"]["fallbacks"]:
                    parser.error(f"{len(r['table']['fallbacks'])} raw-text fallback(s); not pinning a baseline without cpp")
                SLOT_BASELINE.write_text(json.dumps(baseline_document(r["table"]["refs"]), indent=1) + "\n")
                print(f"graded-built: wrote {SLOT_BASELINE}")
        reports = [audit_static(entries, mode == "flash", args.cmake.read_text()) for mode in args.static]
    for build in args.builds:
        if is_retail(build):
            print(f"graded-built {build}: retail build (no C3_RATE_HELPERS), skipped")
        else:
            reports.append(audit_build(build, entries, args.ledger))
    bad = 0
    for r in reports:
        f = r["found"]
        counts = {k: len(f.get(k, ())) for k in ("linked", "linked_via_base", "rom", "stub", "unlinked", "not_c", "absent",
                                                 "data_linked", "data_not_c") + FAILING
                  if r.get("table") or k not in SLOT_FAILING}
        bad += sum(counts.get(k, 0) for k in FAILING)
        v = r["variant"]
        tag = ("ble-workload " if v.get("ble_workload", True) else "wifi-workload ") + (
            "bt-flash" if v["flash"] else "bt-iram" if v["bt"] else "no-bt") + ("+mesh" if v["mesh"] else "")
        print(f"graded-built {r['build']} [{tag}]: " + ", ".join(f"{k} {n}" for k, n in counts.items()))
        if r.get("table"):
            t = r["table"]
            const = [x for x in t["refs"] if x["offset"] is not None and x["form"] != "store"]
            calls = [x for x in t["refs"] if x["form"] != "asm_string"]
            print(f"  rom-table slots: {len(calls)} refs, {len(const)} constant "
                  f"({len([x for x in const if x['form'] == 'direct'])} direct), {len(f.get('slot_filled', ()))} filled, "
                  f"{len(f.get('slot_allowed', ()))} allowlisted, {len(f.get('empty_slot', ()))} empty, "
                  f"{len(f.get('slot_unresolved', ()))} unresolved, {len(f.get('slot_store', ()))} stores; "
                  f"shim {t['slots']} slots; preprocessor {t['compiler'] or 'none'}, {len(t['fallbacks'])} raw-text fallback(s); "
                  f"{len(f.get('slot_asm_string', ()))} table name(s) inside asm strings, not checked")
            if t["fallbacks"]:
                print(f"  note: no preprocessed text for {len(t['fallbacks'])} source(s) (e.g. {t['fallbacks'][0]}); "
                      f"raw text cannot expand macros, so unresolved references rise")
            for item in f.get("empty_slot", ()):
                print(f"  EMPTY_SLOT      {item['file']}:{item['line']}: {item['expression']} = "
                      f"{item['table']} byte {item['offset']}, not filled by btdm_flash_rom_tables.c")
            for item in f.get("unresolved_new", ()):
                print(f"  UNRESOLVED_NEW  {item['source']}: {item['expression']} x{item['count']} "
                      f"(baseline {item['baseline']}); const-evaluate it, or pin it with --write-slot-baseline")
            for item in f.get("slot_allowlist", ()):
                print(f"  SLOT_ALLOWLIST  {item['entry']}: {item['why']}")
            print(f"  slot targets: " + ", ".join(f"{h} {len(f.get('slot_target_' + h, ()))}" for h in
                                                  ("direct", "split", "address", "inlined", "allowed")) +
                  f"; shim/map: {len(f.get('shim_map_both', ()))} slots set in both, "
                  f"{len(f.get('shim_map_allowed', ()))} allowlisted differences")
            for item in f.get("shim_map", ()):
                print(f"  SHIM_MAP        {item['key']}: shim {item['shim']}, verify_btdm_flash map {item['map']}; "
                      f"fix one side or allowlist it in slot_target_allowlist.json with a reason")
            for item in f.get("slot_target", ()):
                print(f"  SLOT_TARGET     {item['file']}:{item['line']}: {item['expression']} = {item['target']}: "
                      f"{item['detail']}")
            for kind in ("shim_map_allowlist", "slot_target_allowlist", "slot_target_archive"):
                for item in f.get(kind, ()):
                    print(f"  {kind.upper():15} {item.get('entry', item['key'])}: {item['why']}")
            for note in list(f.get("slot_notes", [])) + list(f.get("slot_target_notes", [])):
                print(f"  note: {note}")
        for kind in FAILING:
            if kind in SLOT_FAILING:
                continue
            for item in f.get(kind, ()):
                detail = item.get("built") or ", ".join(item.get("compiled", ())) or "(not compiled)"
                print(f"  {kind.upper():15} {item['key']}: ledger {item['ledger']}; build {detail}")
    missing, stale = no_source(args.ledger)
    for key in missing[:50]:
        print(f"  NO_SOURCE       {key}: no `source` field and not in graded_built_allowlist.json")
    if len(missing) > 50:
        print(f"  NO_SOURCE       ... {len(missing) - 50} more")
    for key in stale:
        print(f"  STALE_ALLOW     {key}: allowlisted but has a source (or is gone); remove it")
    bad += len(missing) + len(stale)
    never = summarize(reports, entries)
    for row in never:
        print(f"  never compiled  {row['count']:5} {row['family']} {row['dir']} ({row['reason']})")
    print(f"graded-built: {'FAIL' if bad else 'PASS'} {bad} finding(s) across {len(reports)} build(s)")
    if args.json:
        args.json.write_text(json.dumps({
            "builds": [{"build": r["build"], "variant": r["variant"],
                        "counts": {k: len(v) for k, v in r["found"].items()},
                        "findings": {k: r["found"].get(k, []) for k in FAILING},
                        "not_c": r["found"].get("not_c", [])} for r in reports],
            "never_compiled": never, "no_source": missing, "stale_allowlist": stale,
            "failing": bad}, indent=2) + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
