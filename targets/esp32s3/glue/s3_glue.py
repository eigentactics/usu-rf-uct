#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ESP32-S3 port-glue check: does our Xtensa MAC pass and use arguments and results as retail S3 does?

Our MAC's C was graded on the C3 (RV32). On RV32, an asm `tail` call or a compiler sibling call forwards
every argument register, so a thunk or wrapper can name fewer arguments than its callee reads, or drop a
result, and still work. Xtensa's windowed ABI has no sibling calls: the callee gets stale window registers.
This check compares our linked S3 MAC with the retail S3 objects, which were compiled from the real
prototypes, so they are the ground truth for which argument words each function reads and which results
matter (design: the S3 port-glue audit, 2026-12-06).

Two signatures, both committed and both reduced to interface facts (no code, bytes or listings):
  retail-s3-signature.json  per retail function: argument registers read (`in`), whether a2 is defined at
                            every return (`ret`), the direct callees, and the callees whose result it
                            computes on (`sem`). Carries the SHA-256 of every archive it was derived from.
  ours-s3-signature.json    per function of our libnet80211/libpp/libcore: `in`, `ret`, and each call
                            site's callee, the argument words written before it, and whether the result is
                            computed on. Carries the hash of the sources it was built from.

Four checks per function (`check`, hermetic):
  livein   our function reads at least the argument registers retail reads (pm_process_tim, D1)
  supply   at every direct call, each argument word the callee reads (retail's view, else ours) was
           written since entry or the previous call (the sibling-call thunks, D4-D9)
  result   where retail computes on a call's result, so do we; and we never compute on the result of a
           function that does not define a2 on every return (D2, D3, L1)
  callees  our callee set equals retail's, modulo our own helpers, retail's local functions and NOISE

A function only ours defines (a helper such as pm_process_tim_impl) is folded into its caller for the
result and callee checks. Known noise is listed in glue-allow.json, each entry with its reason.

usage:
  s3_glue.py check                          compare the committed signatures (tier 1)
  s3_glue.py regen --mac-libs DIR [--check] rebuild both signatures from ESP-IDF's retail archives and our
                                            built archives; --check fails if they differ from the committed
                                            files (tier 2). Needs ESP-IDF v6.1.1 (IDF_PATH) and its toolchain.
"""
import argparse
import hashlib
import json
import os
import re
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
RETAIL_SIG = HERE / "retail-s3-signature.json"
OURS_SIG = HERE / "ours-s3-signature.json"
ALLOW = HERE / "glue-allow.json"

OURS_ARCHIVES = ("libnet80211.a", "libpp.a", "libcore.a")
RETAIL_ARCHIVES = (
    "components/esp_wifi/lib/esp32s3/libnet80211.a", "components/esp_wifi/lib/esp32s3/libpp.a",
    "components/esp_wifi/lib/esp32s3/libcore.a", "components/esp_wifi/lib/esp32s3/libmesh.a",
    "components/esp_wifi/lib/esp32s3/libespnow.a", "components/esp_phy/lib/esp32s3/libphy.a",
    "components/esp_coex/lib/esp32s3/libcoexist.a",
)
# Callees that are not part of any interface the check compares: compiler and C-library helpers that
# either side may call or inline.
NOISE_PREFIXES = ("__",)
NOISE = {"memcpy", "memset", "memmove", "memcmp", "bzero", "strlen", "strcmp", "strncmp", "strcpy", "strncpy",
         "abort", "<indirect>", "<direct?>"}


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


CLONE = re.compile(r"[.$](?:constprop|isra|part|cold|lto_priv)[.$]\d+")


def base(name):
    """A GCC clone's base name (retail spells `f$constprop$0`, ours `f.constprop.0`): one interface."""
    return CLONE.sub("", name)


def noise(name):
    return name in NOISE or name.startswith(NOISE_PREFIXES) or name.startswith("static@")


# ---------------------------------------------------------------------------------------------- sources

GENERATED = "targets/esp32c3/gen/data"   # git-ignored retail data regen-data.py writes from the SDK


def mac_sources(repo=REPO):
    """Every tracked file the S3 MAC build compiles or includes: build_libs.py's source lists, our headers and
    overrides, and build_libs.py itself. The retail data sources build_libs.py also compiles (GENERATED) are
    left out: they are not in the repository, they are bound by the SDK and archive pins instead, and they hold
    no function the signature describes. Their bytes depend on whether and how regen-data.py ran (tier 2 runs
    it before this check), so hashing them made the binding depend on the order of the tier-2 steps."""
    sys.path.insert(0, str(repo / "targets/esp32s3"))
    try:
        import build_libs
    finally:
        sys.path.pop(0)
    per = build_libs.ledger_sources(repo)
    files = set()
    for archive in build_libs.WANTED:
        files.update(build_libs.sources_for(repo, archive, per[archive]))
    base = repo / "targets/esp32c3/baseline/main"
    files.update(base.rglob("*.h"))
    files.update((repo / "targets/esp32s3/overrides").rglob("*"))
    files.add(repo / "targets/esp32s3/build_libs.py")
    return sorted(p for p in files if p.is_file() and not p.resolve().is_relative_to((repo / GENERATED).resolve()))


def sources_sha256(repo=REPO):
    h = hashlib.sha256()
    for p in mac_sources(repo):
        h.update(f"{p.relative_to(repo)}\0{sha256(p)}\n".encode())
    return h.hexdigest()


# ---------------------------------------------------------------------------------------------- regen

def tool(name):
    return os.environ.get("S3_" + name.upper(), f"xtensa-esp32s3-elf-{name}")


def fakelink(out, archives, work):
    """A whole-archive link of ARCHIVES with one stub per undefined symbol, so the disassembly is relaxed and
    every call target resolves. Returns (elf, map)."""
    work.mkdir(parents=True, exist_ok=True)
    defined, undef = set(), set()
    for line in subprocess.run([tool("nm"), "--defined-only", *archives], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3:
            defined.add(p[2])
    for line in subprocess.run([tool("nm"), "-u", *archives], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 2 and p[0] == "U":
            undef.add(p[1])
    stubs = work / "stubs.S"
    with stubs.open("w") as f:
        f.write('.section .text.fakestubs,"ax",@progbits\n')
        for s in sorted(undef - defined):
            f.write(f".global {s}\n.type {s},@function\n.p2align 2\n{s}: .word 0\n")
    subprocess.check_call([tool("gcc"), "-c", str(stubs), "-o", str(work / "stubs.o")])
    elf, mapf = work / out, work / (out + ".map")
    subprocess.check_call([tool("ld"), f"-Map={mapf}", "-o", str(elf), "-e", "0", "--allow-multiple-definition",
                           "--no-check-sections", "--whole-archive", *map(str, archives), "--no-whole-archive",
                           str(work / "stubs.o")], stdout=subprocess.DEVNULL)
    return elf, mapf


def image_facts(elf, mapf, work):
    sys.path.insert(0, str(HERE))
    try:
        import xtflow
    finally:
        sys.path.pop(0)
    dis, nm = work / (elf.name + ".dis"), work / (elf.name + ".nm")
    with dis.open("w") as f:
        subprocess.check_call([tool("objdump"), "-d", "--no-show-raw-insn", str(elf)], stdout=f)
    with nm.open("w") as f:
        subprocess.check_call([tool("nm"), str(elf)], stdout=f)
    globals_ = set()
    for line in nm.read_text().splitlines():
        p = line.split()
        if len(p) == 3 and p[1] in "TW":
            globals_.add(p[2])
    return xtflow.facts(dis, nm, mapf), globals_


def defined_in(archives):
    names = set()
    for line in subprocess.run([tool("nm"), "--defined-only", *map(str, archives)], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3 and p[1] in "TtWw":
            names.add(p[2])
    return names


def named(calls):
    return [c for c in calls if not noise(c["callee"])]


def reduce_retail(facts, globals_):
    out = {}
    for name, r in sorted(facts.items()):
        if name.startswith("static@"):
            continue
        calls = named(r["calls"])
        out[name] = {"in": r["livein"], "ret": r["ret_def"],
                     "callees": sorted({c["callee"] for c in calls}),
                     "sem": sorted({c["callee"] for c in calls if "sem" in c.get("fate", [])}),
                     **({"local": True} if name not in globals_ else {}),
                     **({"jump_table": True} if r.get("jump_table") else {})}
    return out


def reduce_ours(facts, ours_names):
    out = {}
    for name, r in sorted(facts.items()):
        if name not in ours_names:
            continue
        sites = sorted({(c["callee"], tuple(c["supplied"]), "sem" in c.get("fate", [])) for c in r["calls"]
                        if c["callee"] not in ("<indirect>", "<direct?>")})
        out[name] = {"in": r["livein"], "ret": r["ret_def"],
                     "sites": [[g, list(s), sem] for g, s, sem in sites],
                     **({"jump_table": True} if r.get("jump_table") else {})}
    return out


def pinned():
    pins = {}
    for line in (REPO / "sdk/s3-archives.sha256").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            digest, path = line.split()
            pins[path] = digest
    return pins


def regen(mac_libs, idf, work):
    idf = pathlib.Path(idf)
    pins = pinned()
    retail = [idf / a for a in RETAIL_ARCHIVES]
    hashes = {a: sha256(idf / a) for a in RETAIL_ARCHIVES}
    wrong = {a: h for a, h in hashes.items() if a in pins and pins[a] != h}
    if wrong:
        sys.exit(f"retail archives differ from sdk/s3-archives.sha256: {sorted(wrong)}")
    elf, mapf = fakelink("retail.elf", retail, work / "retail")
    rfacts, rglobals = image_facts(elf, mapf, work / "retail")
    ours = [pathlib.Path(mac_libs) / a for a in OURS_ARCHIVES]
    elf, mapf = fakelink("ours.elf", ours, work / "ours")
    ofacts, _ = image_facts(elf, mapf, work / "ours")
    retail_sig = {"what": "ESP32-S3 retail Wi-Fi archives: per-function interface facts (s3_glue.py)",
                  "esp_idf": "v6.1.1", "archives_sha256": hashes,
                  "functions": reduce_retail(rfacts, rglobals)}
    ours_sig = {"what": "our ESP32-S3 libnet80211/libpp/libcore: per-function interface facts (s3_glue.py)",
                "sources_sha256": sources_sha256(),
                "functions": reduce_ours(ofacts, defined_in(ours))}
    return retail_sig, ours_sig


def dump(obj):
    return json.dumps(obj, indent=0, sort_keys=True) + "\n"


# ---------------------------------------------------------------------------------------------- check

def load_allow(path=ALLOW):
    """(allow, known_defects, variadic): each a {key: reason} map."""
    data = json.loads(path.read_text())
    return data["allow"], data["known_defects"], data["variadic_callees"]


def findings(retail, ours, variadic=()):
    """Every difference the four checks find, as stable keys `check:function:detail`. VARIADIC callees are not
    held to a fixed argument count by the supply check."""
    R, O = retail["functions"], ours["functions"]
    # The boundary both sides are compared at: functions retail exports. Our helpers and retail's local
    # functions (and their GCC clones) are folded into their callers on both sides.
    exported = {g for g in R if not R[g].get("local") and not CLONE.search(g)}

    def ours_fold(f, seen):
        """[(callee, result computed on)] of F and of every non-exported function it calls, transitively."""
        if f in seen or f not in O:
            return []
        seen.add(f)
        got = []
        for g, _, sem in O[f]["sites"]:
            got.append((g, sem))
            if g not in exported:
                got.extend(ours_fold(g, seen))
        return got

    def retail_fold(f, seen):
        if f in seen or f not in R:
            return []
        seen.add(f)
        got = []
        for g in R[f]["callees"]:
            got.append((g, g in R[f]["sem"]))
            if g not in exported:
                got.extend(retail_fold(g, seen))
        return got

    def compared(sites):
        return {g for g, _ in sites if not noise(g) and g in exported}

    def calls_of(g):
        """Exported callees of exported G on either side, folded."""
        return compared(ours_fold(g, set())) | compared(retail_fold(g, set()))

    out = set()
    for f in sorted(set(O) & set(R)):
        r, o = R[f], O[f]
        for k in sorted(set(r["in"]) - set(o["in"])):
            out.add(f"livein:{f}:a{k + 2}")
        osites, rsites = ours_fold(f, set()), retail_fold(f, set())
        mine, theirs = compared(osites), compared(rsites)
        # results are compared for every callee, local or exported (by clone base name)
        ours_called = {base(g) for g, _ in osites if not noise(g)}
        ours_sem = {base(g) for g, sem in osites if sem}
        retail_sem = {base(g) for g, sem in rsites if sem and not noise(g)}
        for g in sorted((retail_sem & ours_called) - ours_sem):
            out.add(f"result:{f}:{g}:dropped")
        # One level of inlining either way is not a difference: a callee one side calls and the other inlined
        # is accepted when the other side calls something that callee calls.
        missing = theirs - mine
        for g in sorted(missing):
            if not (calls_of(g) & mine):
                out.add(f"callees:{f}:{g}:missing")
        for g in sorted(mine - theirs):
            if not (calls_of(g) & theirs) and not any(g in calls_of(h) for h in missing):
                out.add(f"callees:{f}:{g}:extra")
    for f in sorted(O):
        for g, sup, sem in O[f]["sites"]:
            callee = R.get(g) or O.get(g)
            if callee is None or noise(g):
                continue
            if g in variadic:
                continue
            for k in sorted(set(callee["in"]) - set(sup)):
                out.add(f"supply:{f}:{g}:a{k + 2}")
            # computing on a result our callee does not define on every return, where retail's does (L1)
            if sem and g in O and O[g]["ret"] in (False, "pass") and R.get(g, {}).get("ret") not in (False, "pass"):
                out.add(f"result:{f}:{g}:undefined")
    return out


def verdict(retail, ours, allow, known, variadic):
    found = findings(retail, ours, variadic)
    return dict(new=sorted(found - set(allow) - set(known)),
                fixed=sorted(set(known) - found),
                unneeded_allow=sorted(set(allow) - found))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    g = sub.add_parser("regen")
    g.add_argument("--mac-libs", required=True, help="build_libs.py output directory")
    g.add_argument("--idf", default=os.environ.get("IDF_PATH"))
    g.add_argument("--work", type=pathlib.Path)
    g.add_argument("--check", action="store_true", help="fail if the regenerated signatures differ from the committed")
    args = ap.parse_args()
    if args.cmd == "regen":
        if not args.idf:
            sys.exit("regen needs ESP-IDF: set IDF_PATH or pass --idf")
        with tempfile.TemporaryDirectory() as tmp:
            retail, ours = regen(args.mac_libs, args.idf, args.work or pathlib.Path(tmp))
        pairs = ((RETAIL_SIG, dump(retail)), (OURS_SIG, dump(ours)))
        if args.check:
            stale = [p.name for p, text in pairs if not p.exists() or p.read_text() != text]
            if stale:
                sys.exit(f"s3_glue: committed signatures differ from the archives and sources: {stale} (run regen)")
            print("s3_glue: committed signatures match the archives and sources")
            return
        for p, text in pairs:
            p.write_text(text)
        print(f"s3_glue: wrote {RETAIL_SIG.name} ({len(retail['functions'])}) and {OURS_SIG.name} ({len(ours['functions'])})")
        return
    retail, ours = json.loads(RETAIL_SIG.read_text()), json.loads(OURS_SIG.read_text())
    allow, known, variadic = load_allow()
    v = verdict(retail, ours, allow, known, variadic)
    current = ours["sources_sha256"] == sources_sha256()
    print(f"s3_glue: {len(findings(retail, ours, variadic))} findings; {len(known)} known defects open, {len(allow)} allowed")
    if not current:
        print("s3_glue: NOTE ours-s3-signature.json was built from other MAC sources (tier 2 regenerates it)")
    for k in ("new", "fixed", "unneeded_allow"):
        for item in v[k]:
            print(f"  {k}: {item}")
    sys.exit(1 if any(v.values()) else 0)


if __name__ == "__main__":
    main()
