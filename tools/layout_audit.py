#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Check that the addresses fixture cases write for named globals are where both images link them.

A family's cases set globals at addresses taken from its fixture tables: the callbacks
module's LAYOUT dict (sym -> [sections, arena offset, size]) and hard-coded
`arena + 0xN` writes that name the symbol on the same line. verify.build links each
target's retail and candidate images from one linker script, and the first PROVIDE
of a symbol wins: the shared build's PROVIDE list comes before a family's LAYOUT
PROVIDEs, so a global in both is linked at the shared address, and a case writing
the LAYOUT offset only ever tests the arena fill (the wave51 g_mesh_is_root finding,
main c0b2e0b4). No stream proof catches it, because the case stream is self-consistent.

For every target of each family this tool builds both images as verify.build does,
reads their symbol tables, and reports:

  mismatch   a fixture-named global linked at another address in either image,
             with the cases that write the fixture address, the cases that write the
             linked address, and whether the target's retail or candidate code reads it;
  split      a global linked at different addresses in the retail and candidate images;
  clobber    a fixture address range that lands on a different linked symbol;
  dead       fixture names that no image of the family links at all (writes that land
             on no symbol: harmless, listed for completeness);
  ret_slots  linked data symbols inside the callback return-slot block (RET_MAP);
  stubs      callbacks whose ADDR_MAP stub is not where the image resolves the name.

    uv run -q --script tools/layout_audit.py [--families wave47,wave48,...] \\
        [-j N] [--targets GLOB ...] [--json OUT.json]

Exit status 1 when a global some body reads is mismatched, or on any split, clobber,
spill or build error.
"""
import argparse
import fnmatch
import json
import os
import re
import sys
import tempfile
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
import concurrent.futures.process  # noqa: F401  (stdlib queue before rv32-capacity/queue.py is on sys.path)
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "tools" / "rv32-capacity"
# Lane D: libwapi, libespnow, libsmartconfig, libmesh (two families), libopenthread_br.
DEFAULT_FAMILIES = ("wave47", "wave48", "wave49", "wave50", "wave51", "wave58")
ARENA = 0x400000
ARENA_BYTES = 0x4000

_ARENA_LITERAL = re.compile(r"\b(?:arena|ARENA)\s*\+\s*(0x[0-9a-fA-F]+|\d+)\b")
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")


# ---- pure helpers (unit-tested without the emulator) ---------------------------------

def layout_claims(layout):
    """LAYOUT {sym: [sections, offset, size]} -> {sym: (address, size)}."""
    return {sym: (ARENA + entry[1], max(int(entry[2]), 1)) for sym, entry in layout.items()}


def literal_claims(text, names, origin):
    """Hard-coded `arena + N` addresses whose line comment names a known symbol.

    Returns [(sym, address, origin:line)]. Only a line whose code part holds exactly one
    `arena + N` literal and whose `#` comment names a symbol in `names` (the linked data
    symbols) is attributed: `(arena + 0x2f80, ...)  # g_foo` claims g_foo at ARENA+0x2f80.
    A literal used as a pointer value with no symbol comment is not a claim."""
    claims = []
    for lineno, line in enumerate(text.splitlines(), 1):
        code, sep, comment = line.partition("#")
        if not sep:
            continue
        offsets = [int(m.group(1), 0) for m in _ARENA_LITERAL.finditer(code)]
        if len(offsets) != 1:
            continue  # a line with several arena literals cannot be attributed to one name
        idents = {tok for tok in _IDENT.findall(comment) if tok in names}
        for sym in sorted(idents):
            claims.append((sym, ARENA + offsets[0], f"{origin}:{lineno}"))
    return claims


def overlapping(start, size, symbols, exclude=None):
    """Names of linked symbols whose [addr, addr+size) meets [start, start+size)."""
    hits = []
    for sym, (addr, sz) in symbols.items():
        if sym == exclude:
            continue
        if addr < start + size and start < addr + max(sz, 1):
            hits.append(sym)
    return sorted(hits)


def compare(claims, images, sizes=None):
    """Compare fixture claims {sym: (address, size)} with linked images {label: {sym: (addr, size)}}.

    Returns (mismatches, splits, clobbers): mismatch rows (sym, claim, {label: addr}),
    split rows (sym, {label: addr}) where the images disagree with each other, and
    clobber rows (sym, claim, label, [other symbols]) for a claim of a name that image
    does not link but whose range lands on other symbols."""
    mismatches, splits, clobbers = [], [], []
    for sym, (claim, size) in sorted(claims.items()):
        linked = {label: syms[sym][0] for label, syms in images.items() if sym in syms}
        if len(set(linked.values())) > 1:
            splits.append((sym, linked))
        if any(addr != claim for addr in linked.values()):
            mismatches.append((sym, claim, linked))
        for label, syms in images.items():
            if sym in syms:
                continue
            hit = overlapping(claim, size, syms)
            if hit:
                clobbers.append((sym, claim, label, hit))
    return mismatches, splits, clobbers


def spills(claims, images):
    """Claims whose fixture size, written at the address an image links the name, runs onto
    other linked symbols: rows (sym, label, linked address, size, [other symbols])."""
    rows = []
    for sym, (_, size) in sorted(claims.items()):
        for label, syms in images.items():
            if sym in syms:
                addr = syms[sym][0]
                hit = overlapping(addr, size, {k: v for k, v in syms.items() if v[0] != addr})
                if hit:
                    rows.append((sym, label, addr, size, hit))
    return rows


def written(memory, address, size, initial):
    """True when a case's arena bytes at [address, address+size) differ from the fill."""
    start = address - ARENA
    if start < 0 or start + size > len(memory):
        return False
    return memory[start:start + size] != initial[start:start + size]


# ---- image reading -------------------------------------------------------------------

def image_symbols(elf_path, code_ranges=()):
    """{name: (address, size)} of named data symbols linked into an ELF."""
    from elftools.elf.elffile import ELFFile
    out = {}
    with open(elf_path, "rb") as stream:
        elf = ELFFile(stream)
        exec_secs = {i for i, s in enumerate(elf.iter_sections()) if s["sh_flags"] & 0x4}
        for sym in elf.get_section_by_name(".symtab").iter_symbols():
            kind = sym["st_info"]["type"]
            if not sym.name or kind in ("STT_FUNC", "STT_SECTION", "STT_FILE") or sym.name.startswith(".L"):
                continue
            shndx = sym["st_shndx"]
            if isinstance(shndx, int) and shndx in exec_secs:
                continue  # stub labels and code
            addr = sym["st_value"]
            if any(lo <= addr < hi for lo, hi in code_ranges):
                continue
            out.setdefault(sym.name, (addr, sym["st_size"]))
    return out


def stub_symbols(elf_path):
    """{name: address} of every named code symbol (FUNC or a label in an executable section)."""
    from elftools.elf.elffile import ELFFile
    out = {}
    with open(elf_path, "rb") as stream:
        elf = ELFFile(stream)
        exec_secs = {i for i, s in enumerate(elf.iter_sections()) if s["sh_flags"] & 0x4}
        for sym in elf.get_section_by_name(".symtab").iter_symbols():
            shndx = sym["st_shndx"]
            if sym.name and (sym["st_info"]["type"] == "STT_FUNC" or (isinstance(shndx, int) and shndx in exec_secs)):
                out.setdefault(sym.name, sym["st_value"])
    return out


def referenced_symbols(obj_path, sections=None):
    """Symbol names the relocations of an object's code sections refer to.

    `sections`: only relocations of these section names (None: every executable section)."""
    from elftools.elf.elffile import ELFFile
    from elftools.elf.relocation import RelocationSection
    names = set()
    with open(obj_path, "rb") as stream:
        elf = ELFFile(stream)
        symtab = elf.get_section_by_name(".symtab")
        for sec in elf.iter_sections():
            if not isinstance(sec, RelocationSection):
                continue
            target = elf.get_section(sec["sh_info"])
            if not target["sh_flags"] & 0x4:
                continue
            if sections is not None and target.name not in sections:
                continue
            for rel in sec.iter_relocations():
                sym = symtab.get_symbol(rel["r_info_sym"])
                if sym.name:
                    names.add(sym.name)
    return names


def target_section(obj_path, name):
    """The section that defines `name` in the (build-modified) retail object."""
    from elftools.elf.elffile import ELFFile
    with open(obj_path, "rb") as stream:
        elf = ELFFile(stream)
        for sym in elf.get_section_by_name(".symtab").iter_symbols():
            if sym.name == name and isinstance(sym["st_shndx"], int):
                return elf.get_section(sym["st_shndx"]).name
    return None


# ---- per-target audit (worker process) -----------------------------------------------

_V = None


def _verify():
    global _V
    if _V is None:
        import importlib.util
        sys.path.insert(0, str(HERE))
        sys.path.insert(0, str(HERE / "case_families"))
        spec = importlib.util.spec_from_file_location("verify_rv32", HERE / "verify.py")
        _V = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_V)
    return _V


def family_tables(family):
    """(callbacks module, LAYOUT claims, case/callback source texts) of a family."""
    import importlib
    _verify()
    mod = importlib.import_module(f"{family}_callbacks")
    layout = getattr(mod, "LAYOUT", {}) or {}
    texts = {}
    for path in (HERE / "case_families" / f"{family}.py", HERE / f"{family}_callbacks.py"):
        if path.is_file():
            texts[str(path.relative_to(ROOT))] = path.read_text()
    return mod, layout_claims(layout), texts


def audit_target(job):
    name, family, source = job
    v = _verify()
    mod, claims, texts = family_tables(family)
    row = dict(target=name, family=family, source=source)
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        try:
            code, err = v.build(work, name, ROOT / source if source else None)
        except Exception as exc:  # a build that cannot run is reported, not hidden
            row["error"] = f"build: {exc!r}"
            return row
        if not (work / "retail.elf").is_file():
            row["error"] = f"build: no retail.elf ({code} {err[-300:]})"
            return row
        images = {"retail": image_symbols(work / "retail.elf")}
        if source and code == 0 and (work / "candidate.elf").is_file():
            images["candidate"] = image_symbols(work / "candidate.elf")
        elif source:
            row["candidate_error"] = f"{code}: {err[-300:]}"
        names = set().union(*images.values())
        lits = []
        for origin, text in texts.items():
            lits.extend(literal_claims(text, names, origin))
        literal = {}
        for sym, addr, where in lits:
            literal.setdefault((sym, addr), []).append(where)
        sec = target_section(work / "retail.o", name)
        reads = {"retail": referenced_symbols(work / "retail.o", {sec} if sec else None)}
        if "candidate" in images and (work / "candidate.o").is_file():
            reads["candidate"] = referenced_symbols(work / "candidate.o")
        mism, splits, clobbers = compare(claims, images)
        row["spills"] = [dict(symbol=sym, image=lab, linked=hex(a), size=sz, onto=hit)
                         for sym, lab, a, sz, hit in spills(claims, images)]
        lit_claims = {}
        for (sym, addr), where in literal.items():
            lit_claims[f"{sym}@{addr:#x}"] = (sym, addr, where)
        lit_rows = []
        for key, (sym, addr, where) in sorted(lit_claims.items()):
            linked = {label: syms[sym][0] for label, syms in images.items() if sym in syms}
            if any(a != addr for a in linked.values()):
                lit_rows.append((sym, addr, linked, where))
        # The cases' writes to each mismatched global: at the fixture address, at the linked one.
        stubs = {label: stub_symbols(work / f"{label}.elf") for label in images}
        ret_base = getattr(mod, "RET_SLOT_BASE", getattr(mod, "RET_SLOT", None))
        rows = []
        if mism or lit_rows:
            init = sys.modules[v.case.__module__].INITIAL  # leaf-campaign/cases.py's arena fill
            memories = []
            try:
                for args, memory in v.cases(name, v.shared.ARENA, v.NVS, v.IC, v.case):
                    memories.append(bytes(memory))
            except Exception as exc:
                row["cases_error"] = repr(exc)
            row["cases"] = len(memories)
            for sym, claim, linked, origin in ([(s, c, l, "LAYOUT") for s, c, l in mism]
                                               + [(s, a, l, ",".join(w)) for s, a, l, w in lit_rows]):
                size = claims.get(sym, (claim, 4))[1] if origin == "LAYOUT" else 4
                real = sorted(set(linked.values()))
                rows.append(dict(
                    symbol=sym, origin=origin, fixture=hex(claim), size=size,
                    linked={k: hex(a) for k, a in linked.items()},
                    reads=sorted(label for label, refs in reads.items() if sym in refs),
                    cases_fixture=[i for i, m in enumerate(memories) if written(m, claim, size, init)],
                    cases_linked=[i for i, m in enumerate(memories)
                                  if any(written(m, a, size, init) for a in real)]))
        row["mismatches"] = rows
        row["splits"] = [dict(symbol=s, linked={k: hex(a) for k, a in l.items()}) for s, l in splits]
        row["clobbers"] = [dict(symbol=s, fixture=hex(c), image=lab, lands_on=h) for s, c, lab, h in clobbers]
        row["linked_claims"] = sorted(s for s in claims if any(s in syms for syms in images.values()))
        row["linked_at"] = {s: sorted({syms[s][0] for syms in images.values() if s in syms}) for s in row["linked_claims"]}
        row["read"] = sorted(s for s in row["linked_claims"] if any(s in refs for refs in reads.values()))
        if ret_base is not None and hasattr(mod, "CALLBACKS"):
            hi = ret_base + 4 * len(mod.CALLBACKS)
            row["ret_slots"] = sorted({s for syms in images.values() for s, (a, _) in syms.items() if ret_base <= a < hi})
        addr_map = getattr(mod, "ADDR_MAP", {})
        row["stubs"] = sorted({cb for label, st in stubs.items() for cb, a in st.items()
                               if cb in addr_map and cb != name and a != addr_map[cb]})
    return row


# ---- CLI ------------------------------------------------------------------------------

def target_sources(names):
    """Ledger source of each verifier target (regress.py's resolution)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("regress_mod", ROOT / "tools" / "regress.py")
    regress = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(regress)
    entries = json.loads((ROOT / "tools" / "replacements.json").read_text())["entries"]
    out = {}
    for key, entry in entries.items():
        base = key.split("@")[0]
        source = regress.resolve_source(key, entry)
        if source is None:
            continue
        options = [base, regress.SUFFIX.sub("", base)]
        if "@" in key:
            options.insert(0, source.stem)
        hit = next((n for n in options if n in names), None)
        if hit and hit not in out:
            out[hit] = str(source)
    return out


def summarise(rows, families):
    """Per-family totals and the distinct mismatched globals."""
    fam = {f: dict(targets=0, errors=0, globals={}, splits=set(), clobbers=set(), spills=set(), dead=set(), ret_slots=set(),
                   stub_targets=0) for f in families}
    linked_any = {f: set() for f in families}
    for row in rows:
        f = fam[row["family"]]
        f["targets"] += 1
        if "error" in row:
            f["errors"] += 1
            continue
        linked_any[row["family"]].update(row["linked_claims"])
        for m in row["mismatches"]:
            key = (m["symbol"], m["origin"], m["fixture"])
            g = f["globals"].setdefault(key, dict(symbol=m["symbol"], origin=m["origin"], fixture=m["fixture"],
                                                  linked=set(), targets=0, readers=[], cases_fixture=0,
                                                  reader_cases_fixture=0, reader_cases_linked=0))
            g["linked"].update(f"{k}={a}" for k, a in m["linked"].items())
            g["targets"] += 1
            g["cases_fixture"] += len(m["cases_fixture"])
            if m["reads"]:
                g["readers"].append(row["target"])
                g["reader_cases_fixture"] += len(m["cases_fixture"])
                g["reader_cases_linked"] += len(m["cases_linked"])
        f["splits"].update(s["symbol"] for s in row["splits"])
        f["clobbers"].update(f"{c['symbol']}@{c['fixture']}->{'/'.join(c['lands_on'])}" for c in row["clobbers"])
        f["spills"].update(f"{x['symbol']}+{x['size']}@{x['linked']}->{'/'.join(x['onto'])}"
                           for x in row["spills"])
        f["ret_slots"].update(row.get("ret_slots", ()))
        f["stub_targets"] += bool(row["stubs"])
    return fam, linked_any


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--families", default=",".join(DEFAULT_FAMILIES),
                        help="comma-separated fixture families (default: lane D's)")
    parser.add_argument("--targets", nargs="*", default=(), help="fnmatch filters on target names")
    parser.add_argument("-j", "--jobs", type=int, default=int(os.environ.get("TESTQ_JOBS", os.cpu_count() or 4)))
    parser.add_argument("--json", type=Path, help="write every target's rows here")
    args = parser.parse_args()
    families = [f.strip() for f in args.families.split(",") if f.strip()]
    v = _verify()
    names = sorted(n for n, t in v.TARGETS.items() if t[3] in families
                   and (not args.targets or any(fnmatch.fnmatchcase(n, p) for p in args.targets)))
    if not names:
        raise SystemExit(f"layout_audit: no targets in {families}")
    sources = target_sources(set(names))
    jobs = [(n, v.TARGETS[n][3], sources.get(n)) for n in names]
    with ProcessPoolExecutor(args.jobs, mp_context=multiprocessing.get_context("fork")) as pool:
        rows = list(pool.map(audit_target, jobs, chunksize=4))
    fam, linked_any = summarise(rows, families)
    for f in families:
        _, claims, _ = family_tables(f)
        fam[f]["dead"] = sorted(set(claims) - linked_any[f])
    report = dict(families=families, targets=len(rows), rows=rows,
                  summary={f: dict(targets=d["targets"], errors=d["errors"],
                                   globals=[{**g, "linked": sorted(g["linked"])} for g in d["globals"].values()],
                                   splits=sorted(d["splits"]), clobbers=sorted(d["clobbers"]), spills=sorted(d["spills"]),
                                   dead=d["dead"], ret_slots=sorted(d["ret_slots"]),
                                   stub_targets=d["stub_targets"]) for f, d in fam.items()})
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=1) + "\n")
    bad = 0
    for f in families:
        s = report["summary"][f]
        print(f"{f}: {s['targets']} targets ({s['errors']} build errors); "
              f"{len({g['symbol'] for g in s['globals']})} mismatched globals, {len(s['splits'])} split, "
              f"{len(s['clobbers'])} clobber, {len(s['spills'])} spill, {len(s['dead'])} never linked, ret-slot overlaps {len(s['ret_slots'])}, "
              f"targets with re-resolved stubs {s['stub_targets']}")
        for g in s["globals"]:
            print(f"  {g['symbol']} [{g['origin']}] fixture {g['fixture']} linked {', '.join(g['linked'])}: "
                  f"{g['targets']} targets, {len(g['readers'])} read it; reader cases writing fixture "
                  f"{g['reader_cases_fixture']}, linked {g['reader_cases_linked']}")
        for c in s["clobbers"]:
            print(f"  clobber {c}")
        for c in s["spills"]:
            print(f"  spill {c}")
        # A mismatch nobody reads is harmless.
        open_ = [g for g in s["globals"] if g["readers"]]
        bad += len(open_) + len(s["splits"]) + len(s["clobbers"]) + len(s["spills"])
    errors = [r for r in rows if "error" in r]
    for r in errors[:20]:
        print(f"  error {r['target']}: {r['error'][:200]}")
    raise SystemExit(1 if bad or errors else 0)


if __name__ == "__main__":
    main()
