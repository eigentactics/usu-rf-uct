#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build our ESP32-S3 libphy from the oracle-verified C and relink an app against it (build_coex.py for libphy).

Sources, one per libphy.a body, compiled exactly as the S3 oracle graded them (oracle/layout.CFLAGS, the same
source text and #define renames, the source directory's header folders beside it):
  - the source of the body's strong entry in ledger/esp32s3.json (preferred);
  - else, with --trial, the C3 source of a c3trial.py row with outcome "accepted", unchanged except the
    renames that row lists: phy-map pairs (C3 name -> S3 name, targets/esp32s3/phy-map/) and static aliases.
Anything not strong and not accepted stays retail.

The retail archive is kept for its data and its remaining bodies:
  - every function our objects define is weakened in a copy of libphy.a and our objects go on the link line
    ahead of the archives, so every by-name reference (calls, and the R_XTENSA_32 literals through which
    phy_get_romfunc_addr installs its RAM overrides into the ROM's g_phyFuns table) resolves to our C;
  - a stripped static our C reaches (by the section alias the oracle binds it to: build.py names `bss_x`
    for .bss.x, the natural `x`, ...) gets a global symbol at that section of the body's own member; our
    object's reference is renamed to a member-qualified name, so two members' statics never collide;
  - placement copies retail: a function retail keeps in .iram1 goes to .iram1.<name>, the rest to .text.<name>;
  - the stock ROM linker scripts stay: libphy bodies call ROM (rom_*, phy_get_romfuncs) exactly as retail does.

Audit (fails on any): a replaced function whose symbol resolves into retail libphy code, a retail libphy code
section linked that holds only replaced functions, our function placed in IRAM/flash unlike retail, an override
phy_get_romfunc_addr installs that does not resolve to the linked definition, a static alias unresolved.
Reported, not failed: retail libphy code sections still linked (bodies without verified C), retail bytes of
replaced functions left as dead code inside a shared retail .iram1 section, our functions the ROM script binds.

Usage:
  build_phy.py --out DIR [--trial c3trial.json] [--relink BUILD_DIR --target coex_station]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PORT = Path(__file__).resolve().parent
REPO = PORT.parent.parent
sys.path.insert(0, str(PORT))
sys.path.insert(0, str(PORT.parent.parent / "oracle" / "xtensa"))      # the oracle package (oracle/xtensa/oracle)
from oracle import catalog, layout  # noqa: E402
import linkcmd  # noqa: E402

PFX = "xtensa-esp32s3-elf-"
# build_radio.py --coverage sets ["-finstrument-functions"]: a coverage image, never a replacement image
EXTRA_CFLAGS = []
GCC, OBJCOPY, NM, AR, OBJDUMP = (PFX + t for t in ("gcc", "objcopy", "nm", "ar", "objdump"))
ARCHIVE = "libphy.a"
RETAIL = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / "components/esp_phy/lib/esp32s3/libphy.a"
EXEC = re.compile(r"^\s*(\.text|\.literal|\.iram1|\.iram|\.phyiram)")
ROM = (0x40000000, 0x40060000)
IRAM = (0x40370000, 0x403E0000)


def lines(*argv):
    return subprocess.check_output([str(a) for a in argv], text=True).splitlines()


STRONG = ("strong",)
ALL_ACCEPTED = ("strong", "survivors-pending", "provisional", "partial", "single-engine", "fixture-held")   # every entry
# the ledger holds comes from an accepted (or, held, accepted_held) grade of its source; revoked ones are excluded



def c3_path(source):
    """A c3trial row names the C3 source as the development tree did (baseline/...); here it is targets/esp32c3/baseline/."""
    return "targets/esp32c3/" + source if source.startswith("baseline/") else source


def sources(trial=None, strengths=STRONG):
    """[(function, path, {old: new}, origin)] with origin "s3" (a ledger entry of one of `strengths`; by default strong
    only) or "c3" (accepted C3 source)."""
    ledger = json.loads((PORT.parent.parent / "ledger/esp32s3.json").read_text())["entries"]
    out = {}
    for name, entry in sorted(ledger.items()):
        if entry["archive"] == ARCHIVE and entry.get("evidence_strength") in strengths and "revoked" not in entry:
            out[name] = (name, REPO / entry["source"].split(":", 1)[-1], {}, "s3")
    for row in json.loads(Path(trial).read_text()) if trial else ():
        if row["outcome"] != "accepted" or row["function"] in out:
            continue
        renames = {}
        for item in row.get("substitutions") or []:
            old, rest = item.split(" -> ", 1)
            renames[old] = rest.split(" (", 1)[0]
        out[row["function"]] = (row["function"], REPO / c3_path(row["c3_source"]), renames, "c3")
    return list(out.values())


def compile_all(rows, out):
    """Compile each source as verify.py did; returns {function: object}, {function: error}."""
    objs, failed = {}, {}
    for name, path, renames, origin in rows:
        obj = out / "objs" / (catalog.c_name(name) + ".o")
        obj.parent.mkdir(parents=True, exist_ok=True)
        if origin == "s3" and not renames:          # graded in place (its includes are relative to its own directory)
            src = path
        else:
            work = out / "src" / catalog.c_name(name)
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            defines = "".join(f"#define {old} {new}\n" for old, new in sorted(renames.items()))
            (work / "candidate.c").write_text(defines + path.read_text())
            for item in path.parent.iterdir():
                if item.is_dir():
                    shutil.copytree(item, work / item.name)
            src = work / "candidate.c"
        done = subprocess.run([GCC, *layout.CFLAGS, *EXTRA_CFLAGS, "-c", str(src), "-o", str(obj)], capture_output=True, text=True)
        if done.returncode:
            failed[name] = done.stderr.strip().splitlines()[-1][-200:] if done.stderr.strip() else "gcc failed"
        else:
            objs[name] = obj
    return objs, failed


def symbols_of(obj):
    """(defined global functions, defined global data, undefined) of an object."""
    funcs, data, undef = set(), set(), set()
    for line in lines(NM, obj):
        parts = line.split()
        if len(parts) == 2 and parts[0] == "U":
            undef.add(parts[1])
        elif len(parts) == 3 and parts[1] in ("T", "W"):
            funcs.add(parts[2])
        elif len(parts) == 3 and parts[1] in "DBR":
            data.add(parts[2])
    return funcs, data, undef


def retail_index():
    """{global symbol: member}, {function: section}, {function: size} of retail libphy, and its weak definitions."""
    member, where, sizes = None, {}, {}
    defined, weak = {}, set()
    for line in lines(OBJDUMP, "-t", RETAIL):
        m = re.match(r"^(\S+\.o):\s+file format", line)
        if m:
            member = m[1]
            continue
        parts = line.split()
        if len(parts) >= 6 and parts[1] in ("g", "w") and parts[-3] != "*UND*":
            defined[parts[-1]] = member
            if parts[1] == "w":
                weak.add(parts[-1])
        if len(parts) >= 6 and "F" in parts[2:4] and parts[-3] != "*UND*":
            where[parts[-1]] = parts[-3]
            sizes[parts[-1]] = int(parts[-2], 16)
    return defined, where, sizes, weak


def static_aliases(member):
    """{C name: section} the oracle's build.py binds for a member's unnamed data sections."""
    obj = catalog.members(ARCHIVE)[member]
    have = {s.name for s in obj.symbols if s.name}
    out = {}
    for sec in obj.sections:
        if sec.kind in ("rodata", "data", "bss") and sec.size:
            natural = re.match(r"^\.(?:bss|data|rodata)\.([A-Za-z_]\w*)$", sec.name)
            for alias in (catalog.section_alias(member, sec.name), natural and natural[1]):
                if alias and alias not in have and alias not in out:
                    out[alias] = sec.name
    return out


def bind_statics(objs, ours, retail_defined, out):
    """Rename each stripped-static reference of our objects to a member-qualified name and return
    {member: [(qualified name, section)]} to add to the retail members; also unresolved aliases."""
    adds, unresolved, bound = {}, [], {}
    for name, obj in objs.items():
        member = catalog.find(name, ARCHIVE)["member"]
        aliases = static_aliases(member)
        _, _, undef = symbols_of(obj)
        renames = []
        for sym in sorted(undef):
            if sym in ours or sym in retail_defined:
                continue
            if sym in aliases:
                qualified = f"__phy_{catalog.c_name(member[:-2])}__{sym}"
                renames.append(f"--redefine-sym={sym}={qualified}")
                if (qualified, aliases[sym]) not in adds.setdefault(member, []):
                    adds[member].append((qualified, aliases[sym]))
                bound.setdefault(name, []).append(f"{sym} -> {member}:{aliases[sym]}")
        if renames:
            subprocess.run([OBJCOPY, *renames, str(obj)], check=True)
    return adds, bound


def place_like_retail(objs, iram):
    """IRAM functions into .iram1.<name> (literals .iram1.<name>.literal), the rest into .text.<name>."""
    moved = {}
    for obj in objs.values():
        renames = []
        for line in lines(OBJDUMP, "-t", obj):
            parts = line.split()
            if len(parts) < 6 or "F" not in parts[2:4] or parts[1] not in ("g", "w"):
                continue
            name, section = parts[-1], parts[-3]
            want = f".iram1.{name}" if name in iram else f".text.{name}"
            if section != want:
                renames.append((section, want))
                moved[name] = (section, want)
        flags = []
        for old, new in renames:
            flags.append(f"--rename-section={old}={new}")
            lit_old = old.replace(".text.", ".literal.", 1) if old.startswith(".text.") else old + ".literal"
            lit_new = new + ".literal" if new.startswith(".iram1.") else new.replace(".text.", ".literal.", 1)
            flags.append(f"--rename-section={lit_old}={lit_new}")
        if flags:
            subprocess.run([OBJCOPY, *flags, str(obj)], check=True)
    return moved


def weakened_archive(names, adds, out):
    archive = out / "libphy.a"
    shutil.copy(RETAIL, archive)
    subprocess.run([OBJCOPY, *[f"--weaken-symbol={n}" for n in sorted(names)], str(archive)], check=True)
    work = out / "members"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    for member, syms in sorted(adds.items()):
        subprocess.run([AR, "x", str(archive), member], cwd=work, check=True)
        flags = [f"--add-symbol={sym}={section}:0,global,object" for sym, section in syms]
        subprocess.run([OBJCOPY, *flags, member], cwd=work, check=True)
        subprocess.run([AR, "r", str(archive), member], cwd=work, check=True)
    return archive


def relink_argv(bdir, target, stem, objs, archive):
    """The app's link command as argv: our objects and the weakened archive in place of libphy.a."""
    text = subprocess.check_output(["ninja", "-C", str(bdir), "-t", "commands", f"{target}.elf"], text=True)
    argv = linkcmd.link_argv(text, target)
    argv, n = linkcmd.replace_archive(argv, "libphy.a", [*objs.values(), archive], count=1)
    assert n == 1, "libphy.a not on the link line"
    argv, _ = linkcmd.replace_archive(argv, "libphy.a", [archive])
    return linkcmd.retarget(argv, target, stem)


def relink(build, target, objs, archive):
    bdir = Path(build).resolve()
    stem = linkcmd.stem(f"{linkcmd.stem(target)}_ours_phy")
    argv = relink_argv(bdir, target, stem, objs, archive)
    subprocess.run(argv, cwd=bdir, check=True)
    subprocess.run(["esptool", "--chip", "esp32s3", "elf2image", "--flash-mode", "dio", "--flash-freq", "80m",
                    "--flash-size", "4MB", "-o", str(bdir / f"{stem}.bin"), str(bdir / f"{stem}.elf")],
                   check=True, stdout=subprocess.DEVNULL)
    return bdir / f"{stem}.elf", bdir / f"{stem}.map"


def installed_overrides():
    """The functions phy_get_romfunc_addr stores into the g_phyFuns table, by its R_XTENSA_32 literals."""
    work = Path(os.environ.get("TMPDIR", "/tmp"))
    blob = subprocess.check_output([PFX + "ar", "p", str(RETAIL), "phy_init.o"])
    path = work / f"build_phy_phy_init_{os.getpid()}.o"
    path.write_bytes(blob)
    try:
        text = lines(OBJDUMP, "-r", "-j", ".text.phy_get_romfunc_addr", path)
    finally:
        path.unlink()
    return sorted({l.split()[-1] for l in text if "R_XTENSA_32" in l} - {"g_phyFuns", "phy_param", "phy_get_romfuncs",
                                                                         "rom_phy_param_addr"})


def audit(elf, mapfile, names, objs, where, sizes, iram, overrides):
    text = mapfile.read_text(errors="replace")
    text = text[text.index("Linker script and memory map"):]
    retail_sections = []
    for m in re.finditer(r"^ (\.\S+)\s*\n?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S*libphy\.a\((\S+)\))", text, re.M):
        section, addr, size, _, member = m.groups()
        if int(size, 16) and int(addr, 16) and EXEC.match(section):
            retail_sections.append((member, section, int(size, 16)))
    symbols = {}
    for line in lines(NM, elf):
        parts = line.split()
        if len(parts) == 3:
            symbols.setdefault(parts[2], int(parts[0], 16))
    in_rom = lambda a: ROM[0] <= a < ROM[1]
    in_iram = lambda a: IRAM[0] <= a < IRAM[1]
    rom = sorted(n for n in names if n in symbols and in_rom(symbols[n]))
    linked = sorted(n for n in names if n in symbols and not in_rom(symbols[n]))
    misplaced = sorted(n for n in linked if in_iram(symbols[n]) != (n in iram))   # (re-filtered below)
    # which retail functions sit in each linked retail section
    by_section = {}
    for fn, sec in where.items():
        by_section.setdefault(sec, []).append(fn)
    linked_sections, only_ours, dead = [], [], []
    for member, section, size in retail_sections:
        fns = [f for f in by_section.get(section, []) if catalog_member(f) == member]
        replaced = [f for f in fns if f in names]
        kept = [f for f in fns if f not in names]
        linked_sections.append(dict(member=member, section=section, size=size, retail_functions=kept, replaced_dead=replaced))
        if fns and not kept:
            only_ours.append(f"{member}:{section}")
        dead.extend(replaced)
    # a replaced function must resolve to our object: its address lies in one of our input sections
    ours_ranges = []
    for m in re.finditer(r"^ (\.\S+)\s*\n?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+\.o)$", text, re.M):
        if m[4] in {str(o) for o in objs.values()} and int(m[3], 16):
            ours_ranges.append((int(m[2], 16), int(m[2], 16) + int(m[3], 16)))
    is_ours = lambda a: any(lo <= a < hi for lo, hi in ours_ranges)
    owners = [(int(m[2], 16), int(m[2], 16) + int(m[3], 16), m[4]) for m in
              re.finditer(r"^ (\.\S+)\s*\n?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+)$", text, re.M) if int(m[3], 16)]
    owner = lambda a: next((o for lo, hi, o in owners if lo <= a < hi), "?")
    elsewhere = {n: owner(symbols[n]) for n in linked if not is_ours(symbols[n]) and "libphy.a(" not in owner(symbols[n])}
    not_ours = sorted(n for n in linked if not is_ours(symbols[n]) and n not in elsewhere)
    installed = dict(ours=sorted(o for o in overrides if o in names and o in symbols and is_ours(symbols[o])),
                     retail=sorted(o for o in overrides if o not in names))
    bad_install = sorted(o for o in overrides if o in names and not (o in symbols and is_ours(symbols[o])))
    retail_fns = sorted({f for s in linked_sections for f in s["retail_functions"]})
    misplaced = [n for n in misplaced if n not in elsewhere]    # placed by their own library, not by us
    in_app = {f for f in where if f in symbols}
    rom_all = {f for f in in_app if in_rom(symbols[f])}
    from_c = sorted(in_app - rom_all - set(elsewhere) & names)
    still_retail = sorted(in_app - rom_all - set(elsewhere) - names)
    counts = dict(libphy_functions=len(where), in_app=len(in_app), bound_to_rom_by_stock_script=len(rom_all),
                  superseded_by_esp_phy_strong_definition=len(elsewhere), linked_from_c=len(from_c),
                  linked_from_retail=len(still_retail), ours_not_referenced_by_app=len(names - in_app))
    return dict(counts=counts, retail_functions_linked=still_retail, ours_not_referenced_by_app=sorted(names - in_app),
                ours_defined=len(names), ours_linked_from_c=len(linked), ours_linked_from_c_names=sorted(linked), ours_bound_to_rom=rom,
                replaced_not_resolving_to_ours=not_ours, superseded_by_another_library=elsewhere, misplaced=misplaced,
                linked_in_iram=sorted(n for n in linked if in_iram(symbols[n])),
                retail_code_sections_linked=len(linked_sections), retail_code_bytes_linked=sum(s["size"] for s in linked_sections),
                retail_functions_in_linked_sections=retail_fns,
                retail_sections_holding_only_replaced=only_ours,
                replaced_dead_in_shared_retail_section=sorted(set(dead)),
                g_phyFuns_overrides_installed=installed, g_phyFuns_override_not_ours=bad_install,
                retail_sections=linked_sections)


_MEMBERS = {}


def catalog_member(function):
    if not _MEMBERS:
        for body in catalog.load()["bodies"]:
            if body["archive"] == ARCHIVE:
                for n in body["names"]:
                    _MEMBERS[n] = body["member"]
    return _MEMBERS.get(function)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--trial", help="c3trial.py --json rows for libphy (accepted C3 sources join the build)")
    ap.add_argument("--relink", help="IDF build directory of the app to relink")
    ap.add_argument("--target", type=linkcmd.arg_type(linkcmd.stem), help="the app's ELF stem (coex_station)")
    args = ap.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = sources(args.trial)
    objs, archive, names, where, sizes, iram, moved, summary = prepare(rows, args.out)
    if summary["compile_failed"] or summary["duplicate_definitions"] or summary["own_data_definitions"] or summary["defined_but_not_retail_libphy"]:
        sys.exit("refusing to relink: compile failures, duplicate or unexpected definitions (see build.json)")
    if not args.relink:
        return
    elf, mapfile = relink(args.relink, args.target, objs, archive)
    result = audit(elf, mapfile, names, objs, where, sizes, iram, installed_overrides())
    result["sections_moved"] = moved
    result["elf"] = str(elf)
    (args.out / f"audit-{elf.stem}.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: (v if not isinstance(v, (list, dict)) or len(v) < 12 else f"{len(v)} items") for k, v in result.items()
                      if k != "retail_sections"}, indent=1))
    sys.exit(1 if failed_audit(result) else 0)


def failed_audit(result):
    return bool(result["replaced_not_resolving_to_ours"] or result["misplaced"] or result["retail_sections_holding_only_replaced"]
                or result["g_phyFuns_override_not_ours"])


def prepare(rows, out):
    """Compile the sources, weaken retail, bind statics, place like retail: (objs, archive, names, where, sizes, iram,
    sections moved, summary); summary is also written to OUT/build.json.  (build_radio.py uses this too.)"""
    objs, failed = compile_all(rows, out)
    retail_defined, where, sizes, retail_weak = retail_index()
    names, extra, collide = set(), {}, {}
    for name, obj in objs.items():
        funcs, data, _ = symbols_of(obj)
        names |= funcs
        if funcs != {name}:
            extra[name] = sorted(funcs - {name})
        for d in data:
            collide.setdefault(d, []).append(name)
    owned = {}
    for name, obj in objs.items():
        for f in symbols_of(obj)[0]:
            owned.setdefault(f, []).append(name)
    dupes = {f: o for f, o in owned.items() if len(o) > 1}
    not_retail = sorted(n for n in names if n not in where)
    iram = {fn for fn, sec in where.items() if sec.startswith(".iram1")}
    weak_ours = sorted(names & retail_weak)          # retail's weak defaults (ESP-IDF's esp_phy overrides some): ours are weak too
    for name, obj in objs.items():
        here = [f for f in symbols_of(obj)[0] if f in retail_weak]
        if here:
            subprocess.run([OBJCOPY, *[f"--weaken-symbol={f}" for f in here], str(obj)], check=True)
    adds, bound = bind_statics(objs, names, retail_defined, out)
    moved = place_like_retail(objs, iram)
    archive = weakened_archive(names, adds, out)
    summary = dict(bodies=len(rows), from_s3_ledger=sum(r[3] == "s3" for r in rows), from_c3_trial=sum(r[3] == "c3" for r in rows),
                   compiled=len(objs), compile_failed=failed, global_functions=len(names), extra_globals=extra,
                   duplicate_definitions=dupes, own_data_definitions=collide, defined_but_not_retail_libphy=not_retail,
                   statics_bound=bound, static_symbols_added={m: [s for s, _ in v] for m, v in adds.items()},
                   iram_functions_ours=sorted(names & iram), weak_like_retail=weak_ours, retail_libphy_functions=len(where), archive=str(archive))
    (out / "build.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps({k: (v if not isinstance(v, (list, dict)) or len(v) < 12 else f"{len(v)} items") for k, v in summary.items()}, indent=1))
    return objs, archive, names, where, sizes, iram, moved, summary


if __name__ == "__main__":
    main()
