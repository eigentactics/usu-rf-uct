#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build a diagnostic "hybrid" of an app-ab "ours" image: chosen retail bodies, the rest C.

Bisects a behavioural difference between the retail and reconstructed Wi-Fi stacks in an
ordinary app (bench/app-ab/build.sh). The named libnet80211.a / libpp.a members, or single
functions, keep their retail code; every C source that defines one of their global functions
is left out (C3_DROP_SOURCES). C sources that define global data of a kept member (or of a kept
function's member) are compiled with those symbols weak (C3_HYBRID_WEAK_SOURCES): retail code
reaches its own data through section anchors (.LANCHOR), not through the symbol, so the retail
definition must be the single copy and the C links against it. (--weaken-data instead weakens the retail data; it splits state
and is kept only to demonstrate that.)

    python3 -B bench/app-ab/hybrid.py OUT_DIR --name lmac --keep pp:lmac.o
    python3 -B bench/app-ab/hybrid.py OUT_DIR --name pp-all --keep-archive pp
    python3 -B bench/app-ab/hybrid.py OUT_DIR --name tx --keep-function lmacTxDone rcUpdateTxDone

OUT_DIR is a build.sh output directory (its project/ and its ours/ build). The image lands in
OUT_DIR/hybrid/NAME/c3_diagnostic.bin. Every build is audited, and fails unless the image's
retail-owned ledger bodies are exactly the kept ones and every retail Wi-Fi code byte comes
from a kept member or a kept function's section. Hybrids are diagnostic only: never ship one.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent.parent
IDF = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
ARCHIVES = {"net": IDF / "components/esp_wifi/lib/esp32c3/libnet80211.a",
            "pp": IDF / "components/esp_wifi/lib/esp32c3/libpp.a",
            "coex": IDF / "components/esp_coex/lib/esp32c3/libcoexist.a"}
KEEP_VARS = {"net": ("C3_KEEP_RETAIL_MEMBERS", "C3_KEEP_RETAIL_FUNCTIONS"),
             "pp": ("C3_PP_KEEP_RETAIL_MEMBERS", "C3_PP_KEEP_RETAIL_FUNCTIONS"),
             "coex": ("C3_COEX_KEEP_RETAIL_MEMBERS", "C3_COEX_KEEP_RETAIL_FUNCTIONS")}
HYBRID_VARS = {v for pair in KEEP_VARS.values() for v in pair} | {
    "C3_DROP_SOURCES", "C3_HYBRID_UNDEFINED", "C3_HYBRID_WEAKEN_DATA", "C3_COVERAGE",
    "C3_HYBRID_WEAK_SOURCES", "C3_HYBRID_WEAK_HEADER"}
sys.path.insert(0, str(ROOT / "bench/app-ab"))
import blob_bytes  # noqa: E402


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


def nm(path, *flags):
    return subprocess.check_output([tool("nm"), *flags, str(path)], text=True, stderr=subprocess.DEVNULL)


def archive_symbols(archive):
    """{member: (function globals, data globals, undefined)} from nm over a retail archive."""
    table, member = {}, None
    for line in nm(archive).splitlines():
        if line.endswith(":") and not line.startswith(" "):
            member = line[:-1]
            table[member] = (set(), set(), set())
            continue
        parts = line.split()
        if not member or not parts:
            continue
        if len(parts) == 2 and parts[0] in "Uw":  # weak references too (wifi_assert)
            table[member][2].add(parts[1])
        elif len(parts) == 3 and parts[1] in "TW":
            table[member][0].add(parts[2])
        elif len(parts) == 3 and parts[1] in "DBRGSVC":
            table[member][1].add(parts[2])
    return table


def object_globals(path):
    functions, data = set(), set()
    for line in nm(path, "--defined-only").splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "TW":
            functions.add(parts[2])
        elif len(parts) == 3 and parts[1] in "DBRGSV":
            data.add(parts[2])
    return functions, data


def c_objects(build):
    """[(source, object path)] for the reconstruction's C in an ours build."""
    out = []
    for entry in json.loads((build / "compile_commands.json").read_text()):
        source = entry["file"]
        if "/esp-idf/components/" in source or not source.endswith(".c"):
            continue
        # CMake writes "output" relative to the entry's directory or (newer releases, e.g. with
        # ESP-IDF v6.1's toolchain) relative to the top build directory; accept either.
        for base in (Path(entry["directory"]), build):
            obj = base / entry["output"]
            if obj.exists():
                out.append((source, obj))
                break
    return out


def cache_settings(build):
    settings = []
    for line in (build / "CMakeCache.txt").read_text().splitlines():
        match = re.match(r"^(C3_[A-Z0-9_]+):[A-Z]+=(.*)$", line)
        if match and match[1] not in HYBRID_VARS:
            settings += ["-D", f"{match[1]}={match[2]}"]
    return settings


def strip_clone(name):
    return re.sub(r"(\.(constprop|isra|part)\.\d+)+$", "", name.split("@")[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path, help="build.sh OUT_DIR")
    parser.add_argument("--name", required=True)
    parser.add_argument("--keep", nargs="*", default=[], help="ARCHIVE:MEMBER to keep retail (net:, pp:, coex:)")
    parser.add_argument("--keep-archive", nargs="*", default=[], choices=sorted(ARCHIVES),
                        help="keep every member of the archive that defines a ledger body")
    parser.add_argument("--except", dest="exclude", nargs="*", default=[],
                        help="ARCHIVE:MEMBER left as C in --keep-archive")
    parser.add_argument("--keep-function", nargs="*", default=[], help="single ledger functions to keep retail")
    parser.add_argument("--weaken-data", dest="weaken", action="store_true",
                        help="weaken retail data instead of dropping C data (splits state; do not use)")
    parser.add_argument("--dry-run", action="store_true", help="print the plan, do not build")
    args = parser.parse_args()
    out = args.out.resolve()
    ours = out / "ours"
    # build.sh copies targets/esp32c3/baseline/CMakeLists.txt into the wrapper project; a stale copy silently
    # ignores the hybrid settings.
    wrapper = ((ROOT / "targets/esp32c3/baseline/CMakeLists.txt").read_text().replace("${CMAKE_CURRENT_LIST_DIR}/../../../", f"{ROOT}/")
               .replace('${CMAKE_CURRENT_LIST_DIR}/../../.."', f'{ROOT}"'))  # build.sh's two seds
    if not (out / "project/CMakeLists.txt").read_text().startswith(wrapper):
        raise SystemExit(f"{out}/project is stale: rerun bench/app-ab/build.sh")
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    short = {"libnet80211.a": "net", "libpp.a": "pp", "libcoexist.a": "coex"}
    ledger_by_member = collections.defaultdict(set)
    for key, entry in ledger.items():
        archive = short.get(Path(entry.get("archive", "libnet80211.a")).name)
        if archive:
            ledger_by_member[archive, entry["member"]].add(key)
    symbols = {a: archive_symbols(p) for a, p in ARCHIVES.items()}

    keep = set()
    for spec in args.keep:
        archive, _, member = spec.partition(":")
        if archive not in ARCHIVES or member not in symbols[archive]:
            raise SystemExit(f"unknown member {spec}")
        keep.add((archive, member))
    for archive in args.keep_archive:
        keep |= {(a, m) for a, m in ledger_by_member if a == archive}
    keep -= {tuple(s.split(":", 1)) for s in args.exclude}
    functions = {}
    for name in args.keep_function:
        entry = ledger.get(name)
        archive = entry and short.get(Path(entry.get("archive", "libnet80211.a")).name)
        if not archive:
            raise SystemExit(f"{name} is not a libnet80211.a/libpp.a/libcoexist.a ledger body")
        if (archive, entry["member"]) in keep:
            raise SystemExit(f"{name} is in a kept member already")
        functions[name] = (archive, entry["member"])

    # Function globals owned by kept code, per archive.
    kept_functions = {(a, n) for a, m in keep for n in symbols[a][m][0]}
    kept_functions |= {(a, strip_clone(n)) for n, (a, _) in functions.items()}
    kept_data = set() if args.weaken else {
        (a, n) for a, m in keep | set(functions.values()) for n in symbols[a][m][1]}
    owner = {}
    for archive, table in symbols.items():
        for member, (funcs, _, _) in table.items():
            for name in funcs:
                owner.setdefault(name, set()).add((archive, member))
    data_owner = {n for table in symbols.values() for _, d, _ in table.values() for n in d}
    drop, mixed, weak_sources, weak_names, c_only = [], [], [], set(), set()
    for source, obj in c_objects(ours):
        funcs, data = object_globals(obj)
        hits = {n for n in funcs if any((a, n) in kept_functions for a in ARCHIVES)}
        data_hits = {n for n in data if any((a, n) in kept_data for a in ARCHIVES)}
        if hits:
            others = {n for n in funcs - hits if n in owner}
            if others:
                mixed.append((source, sorted(hits), sorted(others)))
            drop.append(source)
        elif data_hits:
            # Keep the C data but make the kept members' symbols weak: the retail definitions win,
            # so C and retail code share the copy that retail reaches through its anchors. C-only
            # globals here (retail statics of the kept member) stay C and are reported.
            weak_sources.append(source)
            weak_names |= data_hits
            c_only |= {n for n in data - data_hits if n not in data_owner}
    if mixed:
        for source, hits, others in mixed:
            print(f"MIXED {source}: kept {hits[:4]} also defines replaced {others[:4]}", file=sys.stderr)
        raise SystemExit("C sources span kept and replaced bodies")
    # Kept code imports C symbols; removed siblings in a kept function's member now live in C.
    forced = set()
    for archive, member in keep | set(functions.values()):
        forced |= symbols[archive][member][2]
    for name, (archive, member) in functions.items():
        forced |= {strip_clone(k) for k in ledger_by_member[archive, member]
                   if k != name and "@" not in k and "." not in strip_clone(k)}
    forced -= {n for _, n in kept_functions}

    expected = {k for am in keep for k in ledger_by_member[am]} | set(functions)
    build = out / "hybrid" / args.name
    build.mkdir(parents=True, exist_ok=True)
    plan = {"name": args.name,
            "keep_members": sorted(f"{a}:{m}" for a, m in keep),
            "keep_functions": sorted(functions),
            "weaken_data": args.weaken,
            "dropped_sources": sorted(os.path.relpath(s, ROOT) for s in drop),
            "weak_data_sources": sorted(os.path.relpath(s, ROOT) for s in weak_sources),
            "weak_data_symbols": len(weak_names),
            "c_only_globals_in_weak_sources": sorted(c_only),
            "expected_retail_bodies": len(expected)}
    if args.dry_run:
        print(json.dumps(plan, indent=1))
        return 0
    drop_file = build / "drop-sources.txt"
    drop_file.write_text("".join(f"{s}\n" for s in sorted(drop)))
    weak_header = build / "hybrid-weak.h"
    weak_header.write_text("".join(f"#pragma weak {n}\n" for n in sorted(weak_names)))
    weak_file = build / "weak-sources.txt"
    weak_file.write_text("".join(f"{s}\n" for s in sorted(weak_sources)))
    if not (build / "sdkconfig").exists():
        shutil.copyfile(ours / "sdkconfig", build / "sdkconfig")
    hybrid = []
    for archive, (members_var, functions_var) in KEEP_VARS.items():
        hybrid += ["-D", f"{members_var}=" + ";".join(sorted(m for a, m in keep if a == archive)),
                   "-D", f"{functions_var}=" + ";".join(sorted(n for n, (a, _) in functions.items() if a == archive))]
    # Archive-out (tools/archive-out/archives.py): a hybrid keeps retail code from the archives it
    # names, so those come back in (with the loud C3_ARCHIVE_IN warning); every other 'out' archive
    # stays out. The later -D overrides the C3_ARCHIVE_OUT cached from the ours build.
    kept_archives = sorted({full for full, s in short.items() if s in {a for a, _ in keep} | {a for a, _ in functions.values()}})
    archive_table = runpy.run_path(str(ROOT / "tools/archive-out/archives.py"), run_name="hybrid_archives")
    hybrid += ["-D", "C3_ARCHIVE_OUT=" + ";".join(archive_table["out_list"](
        archive_table["load"](), os.environ.get("C3_ARCHIVE_OUT", ""), ";".join(kept_archives)))]
    cmd = ["idf.py", "-C", str(out / "project"), "-B", str(build), "-D", f"SDKCONFIG={build}/sdkconfig",
           *cache_settings(ours), *hybrid, "-D", f"C3_DROP_SOURCES={drop_file}",
           "-D", f"C3_HYBRID_WEAK_SOURCES={weak_file}", "-D", f"C3_HYBRID_WEAK_HEADER={weak_header}",
           "-D", "C3_HYBRID_UNDEFINED=" + ";".join(sorted(forced)),
           "-D", f"C3_HYBRID_WEAKEN_DATA={'ON' if args.weaken else 'OFF'}", "build"]
    with (build.parent / f"{args.name}.log").open("w") as log:
        code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
    if code:
        text = (build.parent / f"{args.name}.log").read_text(errors="replace")
        print("\n".join(l for l in text.splitlines() if re.search(r"error|undefined reference|multiple definition", l))[:4000],
              file=sys.stderr)
        raise SystemExit(f"build failed; see {build.parent / (args.name + '.log')}")

    # Audit: exactly the kept bodies are retail, and only kept code contributes retail Wi-Fi bytes.
    owners_json = build / "link-owners.json"
    subprocess.run([sys.executable, "-B", str(ROOT / "tools/link_owners.py"), str(build), "--json", str(owners_json),
                    "--allow-retail", *sorted(expected)], stdout=subprocess.DEVNULL, check=False)
    owners = json.loads(owners_json.read_text())
    retail_owned = {name for name, _, _ in owners["retail_owned"]}
    linked = {line.split()[2] for line in nm(build / "c3_diagnostic.elf", "--defined-only").splitlines()
              if len(line.split()) == 3 and line.split()[1] in "TtWw"}
    # A kept member's static that shares a ledger name with a global elsewhere ("name@member")
    # shows up under the global's name; ESP-IDF's strong overrides of weak retail bodies win in
    # retail images too.
    statics = {(k.split("@")[0], k.split("@")[1]) for k in expected if "@" in k}
    unexpected = sorted(name for name, _, source in owners["retail_owned"] if name not in expected
                        and (name, re.search(r"\((.+)\)$", source)[1]) not in statics)
    idf = {name for name, _, _ in owners["idf_owned"]}
    still_c = sorted(n for n in expected - retail_owned - idf if "@" not in n and n in linked)
    # Bodies that are local (static) in the retail member but global in C stay linked as C when
    # C data (a weakened descriptor table) points at them; retail code calls its own copy.
    c_statics = sorted(n for n in still_c if (short[Path(ledger[n].get("archive", "libnet80211.a")).name], strip_clone(n))
                       not in kept_functions)
    still_c = sorted(set(still_c) - set(c_statics))
    totals, sections, _ = blob_bytes.scan((build / "c3_diagnostic.map").read_text())
    kept_sections = {(functions[n][1], ledger[n]["section"]) for n in functions}
    stray = []
    for archive, rows in sections.items():
        tag = short.get(archive)
        for section, size, source in rows:
            member = re.search(r"\((.+)\)$", source)[1]
            if tag and (tag, member) in keep:
                continue
            if tag and (member, section) in kept_sections:
                continue
            if archive in blob_bytes.WIFI:
                stray.append((archive, member, section, size))
    audit = {"retail_owned": len(retail_owned), "expected_retail": len(expected),
             "unexpected_retail": unexpected, "kept_but_c": still_c, "retail_statics_also_linked_as_c": c_statics, "stray_retail_code": stray,
             "retail_code_bytes": {a: t["code"] for a, t in totals.items() if t["code"]}}
    image = build / "c3_diagnostic.bin"
    plan.update(audit=audit, passed=not (unexpected or still_c or stray), image=str(image),
                image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                retail_bodies=sorted(retail_owned))
    (build / "hybrid.json").write_text(json.dumps(plan, indent=1) + "\n")
    print(f"{args.name}: {len(retail_owned)} retail ledger bodies (expected {len(expected)} kept), "
          f"retail code bytes {audit['retail_code_bytes']}, unexpected {len(unexpected)}, "
          f"kept-but-C {len(still_c)}, stray sections {len(stray)} -> {'PASS' if plan['passed'] else 'FAIL'}")
    return 0 if plan["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
