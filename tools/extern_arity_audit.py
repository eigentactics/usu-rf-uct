#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Find C prototypes of reconstructed functions that declare fewer parameters than the callee takes.

A caller that declares `extern void rcGetAmpduSched(uint32_t);` and calls it with one argument
leaves a1 holding whatever the caller had there, while the retail caller passes a pointer in
a1. Emulator fixtures that record only a0 of the stubbed callee cannot see it (the
ppCalTxAMPDULength bug, evidence/tx-bisect-01). This audit compares every prototype
in the reconstruction's C with the parameter count of the callee's own C definition
(targets/esp32c3/baseline/main/*_helpers/NAME.c) and of the catalog prototype (oracle/rv32/catalog.py).

Callers in every *_helpers directory are scanned. A definition is looked up in the link
configurations the caller is built into: btdm_flash_helpers/NAME.c replaces rate_helpers/NAME.c
in the flash-controller build (integration.cmake's C3_BTDM_SRC_DIR), ble_mesh_helpers joins
both. A callee with no reconstruction definition is looked up in the IDF C the radio blobs link
against (IDF_SOURCES; function definitions, then header prototypes) and flagged, with source
"idf", only when the IDF definition takes more registers than the caller declares.

    python3 -B tools/extern_arity_audit.py [--json OUT] [--idf PATH | --no-idf]

Exit status 1 when a declaration takes fewer parameters than the definition.

This default mode compares C with C: a prototype that is short in the catalog and in the
callee's C alike passes, and a short catalog prototype even suppresses a finding (the
`n < cat_n` filter). The --catalog-retail mode compares the catalog prototypes of one
archive's bodies with retail object code instead (tools/retail_arity.py): the argument
registers each body reads before writing, the ones it dereferences, and what every retail
caller in all pinned archives sets up at each direct call:

    python3 -B tools/extern_arity_audit.py --catalog-retail libmesh.a --report-dir DIR

It writes DIR/report.json and DIR/report.md and exits 1 when a catalog prototype of that
archive is short (the body reads a register past it) or lists a dereferenced register as an
integer. Short prototypes found in other archives' catalogs (as callees whose own bodies are
not audited, through the call sites seen) are listed for the integrator, not counted.

Argument indexes 0..7 are a0..a7 and 8.. the incoming stack words at entry sp+0, +4, ...
(retail_arity.STACK_ARGS of them are modelled). `direct`, `derived`, `needed`,
`pointer_as_int` and `int_as_pointer` count and index them like catalog parameters; `reads`,
`derefs`, `pointers` and `nullchecks` list registers only, and `stack_args` gives each argument
past a7 as {arg, offset, class: pointer|int}.
"""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import sys

ROOT = Path(__file__).resolve().parent.parent
HELPERS = ROOT / "targets/esp32c3/baseline/main"
BASE_DIR = "rate_helpers"
# A variant directory replaces same-stem sources of BASE_DIR in its own link configuration.
VARIANTS = ("btdm_flash_helpers",)
# IDF C (relative to IDF_PATH) that the radio blobs and our C call. Definitions come first;
# header prototypes are a fallback for names with no definition here.
IDF_SOURCES = ("components/bt/esp_ble_mesh/lib/ext.c", "components/bt/esp_ble_mesh/lib/include/**/*.h",
               "components/bt/controller/esp32c3/*.c", "components/bt/porting/**/*.c",
               "components/bt/porting/**/*.h", "components/esp_wifi/src/*.c", "components/esp_wifi/esp32c3/*.c",
               "components/esp_wifi/include/**/*.h", "components/esp_phy/src/*.c",
               "components/esp_phy/esp32c3/*.c", "components/esp_phy/include/**/*.h",
               "components/esp_coex/src/*.c", "components/esp_coex/esp32c3/*.c",
               "components/esp_coex/include/**/*.h")
PROTO = re.compile(r"(?:^|(?<=[;{}]))\s*(?:extern\s+)?(?:(?:static|inline|const|unsigned|signed|struct|enum)\s+)*"
                   r"[A-Za-z_][\w\s\*]*?\b([A-Za-z_]\w*)\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*"
                   r"(?:__asm__\s*\([^)]*\)\s*)?(?:__attribute__\s*\(\(.*?\)\)\s*)*([;{])", re.S)
FORWARD = re.compile(r"(?:return\s+)?(?:\(\s*void\s*\)\s*)?[A-Za-z_]\w*\s*\(([^()]*)\)\s*;", re.S)
STATEMENT = re.compile(r"\s*(?:return|else|do|case|goto)\b")
KEYWORDS = {"if", "while", "for", "switch", "return", "sizeof", "__asm__", "asm", "__attribute__", "defined"}


def _blank(match):
    """Replace a comment or directive with whitespace, keeping its newlines (line numbers hold)."""
    return "\n" * match[0].count("\n") or " "


def strip(text):
    text = re.sub(r"/\*.*?\*/", _blank, text, flags=re.S)
    text = re.sub(r"//[^\n]*", " ", text)
    return re.sub(r"^[ \t]*#[^\n]*(?:\\\n[^\n]*)*", _blank, text, flags=re.M)


WIDE = re.compile(r"\b(?:u?int64_t|long\s+long|double)\b")


def split(params):
    out, depth, cur = [], 0, ""
    for ch in params + ",":
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        depth += (ch == "(") - (ch == ")")
        cur += ch
    return out


def width(param):
    """Argument registers one parameter takes: a 64-bit scalar takes an aligned pair under ilp32."""
    return 2 if WIDE.search(param) and "*" not in param and "(" not in param else 1


def count(params):
    """Argument registers the parameter list occupies (None when unspecified or varargs)."""
    params = params.strip()
    if not params:
        return None  # "f()": unspecified parameters
    if params == "void":
        return 0
    if "..." in params:
        return None
    n = 0
    for param in split(params):
        if width(param) == 2 and n % 2:
            n += 1  # ilp32 passes a 64-bit scalar in an even/odd register pair
        n += width(param)
    return n


def prototypes(path, where=None):
    """(name, registers, is_definition, params, body) per prototype; WHERE collects
    {name: (line, is_static)} for each match."""
    text = strip(path.read_text(errors="replace"))
    for match in PROTO.finditer(text):
        name, params, end = match[1], match[2], match[3]
        if name in KEYWORDS or STATEMENT.match(match[0]):
            continue  # "return f(x);" is a call, not a prototype
        body = ""
        if end == "{":
            depth, i = 1, match.end()
            while i < len(text) and depth:
                depth += (text[i] == "{") - (text[i] == "}")
                i += 1
            body = text[match.end():i]
        if where is not None:
            head = text[match.start():match.start(1)]
            where[name] = (text.count("\n", 0, match.start(1)) + 1, re.search(r"\bstatic\b", head) is not None)
        yield name, count(params), end == "{", params, body


def param_names(params):
    """The parameter name held in each argument register (a 64-bit parameter fills two)."""
    names = []
    for cur in split(params):
        found = re.findall(r"[A-Za-z_]\w*", re.sub(r"\(\s*\*\s*([A-Za-z_]\w*)\s*\).*", r" \1", cur))
        if width(cur) == 2 and len(names) % 2:
            names.append(None)
        names.extend([found[-1] if found else None] * width(cur))
    return names


def called(name, text):
    """TEXT (stripped, declarations removed) calls NAME, not only takes its address for a table."""
    return re.search(r"\b" + re.escape(name) + r"\s*\(", text) is not None


def used(name, body):
    """The parameter is read somewhere other than a (void) cast."""
    body = re.sub(r"\(\s*void\s*\)\s*" + re.escape(name) + r"\b", " ", body)
    return re.search(r"\b" + re.escape(name) + r"\b", body) is not None or "__asm__" in body


def definition(params, body):
    """(registers, [register read?]) of a C definition, or None for varargs or ()."""
    n = count(params)
    if n is None:
        return None
    return n, [nm is not None and used(nm, body) for nm in param_names(params)]


def reconstruction(dirs):
    """{dir name: {stem: definition}} and the forwarder-resolved definitions, keyed by path."""
    by_dir, forwards, defs = {}, {}, {}
    for d in dirs:
        by_dir[d.name] = {}
        for path in sorted(d.glob("*.c")):
            for name, n, is_def, params, body in prototypes(path):
                if not (is_def and name == path.stem):
                    continue
                got = definition(params, body)
                if got is None:
                    continue
                defs[path] = got
                by_dir[d.name][name] = path
                names = param_names(params)
                fwd = FORWARD.fullmatch(body.strip().rstrip("}").strip())
                if fwd:
                    fargs = [a.strip() for a in split(fwd[1]) if a.strip()]
                    own = list(dict.fromkeys(nm for nm in names if nm and n))
                    if fargs == own[:len(fargs)]:
                        target = re.match(r"\s*(?:return\s+)?(?:\(\s*void\s*\)\s*)?(\w+)", fwd[0])[1]
                        forwards[path] = (target, sum(nm in fargs for nm in names) if n else 0)
                break
    return by_dir, forwards, defs


def configurations(by_dir):
    """{configuration: {name: [definition paths]}}: the base build, and one per variant dir
    whose stems replace BASE_DIR's."""
    plain = [d for d in by_dir if d not in VARIANTS]
    configs = {"base": {}}
    for d in plain:
        for name, path in by_dir[d].items():
            configs["base"].setdefault(name, []).append(path)
    for v in VARIANTS:
        if v not in by_dir:
            continue
        cfg = {name: [p for p in paths if not (p.parent.name == BASE_DIR and name in by_dir[v])]
               for name, paths in configs["base"].items()}
        for name, path in by_dir[v].items():
            cfg.setdefault(name, []).append(path)
        configs[v] = {k: ps for k, ps in cfg.items() if ps}
    return configs


def caller_configs(path, configs, by_dir):
    """Link configurations that build the caller PATH: a variant dir's sources only its own;
    a BASE_DIR source every configuration whose variant dir has no same-stem source."""
    d = path.parent.name
    if d in VARIANTS:
        return [d]
    return [c for c in configs if c == "base" or not (d == BASE_DIR and path.stem in by_dir.get(c, {}))]


def resolve_forwards(defs, forwards, lookup):
    """A pure forwarder ("return g(a0, a1, a2, a3);") reads a parameter only if its target does.
    LOOKUP(path, name) gives the definition path NAME resolves to from PATH's build."""
    out = dict(defs)
    for path in forwards:
        seen, cur, (target, nargs) = {path}, path, forwards[path]
        tpath = lookup(cur, target)
        while tpath in forwards and tpath not in seen:
            seen.add(tpath)
            target, n2 = forwards[tpath]
            nargs = min(nargs, n2)
            cur, tpath = tpath, lookup(tpath, target)
        if tpath in defs:
            n, _ = defs[path]
            tuses = defs[tpath][1]
            out[path] = (n, [i < nargs and i < len(tuses) and tuses[i] for i in range(n)])
    return out


def idf_definitions(idf, patterns=IDF_SOURCES):
    """{name: (registers, uses, "file:line")} for extern IDF functions; definitions win over
    header prototypes, and conflicting #if branches keep the fewest registers."""
    defs, protos = {}, {}
    files = sorted({p for pat in patterns for p in Path(idf).glob(pat) if p.is_file()})
    for path in files:
        where = {}
        for name, n, is_def, params, body in prototypes(path, where):
            line, static = where[name]
            if static or name in KEYWORDS or STATEMENT.match(name):
                continue
            got = definition(params, body) if is_def else (n, [True] * n) if n is not None else None
            if got is None:
                continue
            rel = f"{path.relative_to(idf)}:{line}"
            table = defs if is_def else protos
            if name not in table or got[0] < table[name][0]:
                table[name] = (*got, rel)
    return {**{k: v for k, v in protos.items() if k not in defs}, **defs}


def idf_prototypes(idf, patterns=IDF_SOURCES):
    """{name: parameter list} of extern IDF functions (definitions win over header prototypes;
    a name with conflicting lists keeps the first in path order)."""
    defs, protos = {}, {}
    for path in sorted({p for pat in patterns for p in Path(idf).glob(pat) if p.is_file()}):
        where = {}
        for name, n, is_def, params, _ in prototypes(path, where):
            if where[name][1] or name in KEYWORDS or n is None:
                continue
            (defs if is_def else protos).setdefault(name, " ".join(params.split()))
    return {**protos, **defs}


TYPEDEF_FN = re.compile(r"\btypedef\s+[^;{}]*?\(\s*\*\s*([A-Za-z_]\w*)\s*\)\s*\([^;]*\)\s*;")
TYPEDEF_PTR = re.compile(r"\btypedef\s+[^;{}()]*\*\s*([A-Za-z_]\w*)\s*;")
TYPEDEF_ALIAS = re.compile(r"\btypedef\s+(?:const\s+)?([A-Za-z_]\w*)\s+([A-Za-z_]\w*)\s*;")


def pointer_typedefs(idf=None, patterns=IDF_SOURCES, texts=None):
    """Names the IDF sources typedef to a pointer or function-pointer type (`typedef void
    (*esp_now_recv_cb_t)(...)`, `typedef struct x *h_t`), and aliases of those. A parameter of
    such a type is a pointer although its text has no `*`. TEXTS replaces reading IDF."""
    if texts is None:
        texts = [p.read_text(errors="replace") for p in
                 sorted({p for pat in patterns for p in Path(idf).glob(pat) if p.is_file()})]
    names, alias = set(), []
    for text in texts:
        text = re.sub(r"/\*.*?\*/|//[^\n]*", " ", text, flags=re.S)
        names |= set(TYPEDEF_FN.findall(text)) | set(TYPEDEF_PTR.findall(text))
        alias += TYPEDEF_ALIAS.findall(text)
    while True:
        more = {b for a, b in alias if a in names} - names
        if not more:
            return names
        names |= more


def is_pointer(param, typedefs=frozenset()):
    """A parameter type is a pointer: `*`, an array, or a pointer typedef from TYPEDEFS."""
    return bool(POINTER.search(param)) or any(w in typedefs for w in re.findall(r"[A-Za-z_]\w*", param))


def ledger_members():
    """{source path: (archive, member)} from ledger/esp32c3.json."""
    try:
        data = json.loads((ROOT / "ledger/esp32c3.json").read_text())
    except (OSError, ValueError):
        return {}
    default = data.get("archive", {}).get("name")
    # An entry without "source" is rate_helpers/<key>.c (regress.py's fallback).
    return {e.get("source") or f"targets/esp32c3/baseline/main/rate_helpers/{key}.c": (Path(e.get("archive", default)).name,
                                                                       e.get("member"))
            for key, e in data.get("entries", {}).items()}


def audit(helpers=HELPERS, idf=None, catalog=None, root=ROOT):
    dirs = sorted(d for d in Path(helpers).glob("*_helpers") if d.is_dir())
    by_dir, forwards, defs = reconstruction(dirs)
    configs = configurations(by_dir)
    files = [p for d in dirs for p in sorted(d.glob("*.c"))]
    links = {p: caller_configs(p, configs, by_dir) for p in files}

    def lookup(path, name):
        for c in links.get(path, ["base"]):
            ps = configs[c].get(name)
            if ps:
                return ps[0]
        return None

    defs = resolve_forwards(defs, forwards, lookup)
    idf_defs = idf_definitions(idf) if idf else {}
    catalog = catalog if catalog is not None else {}
    findings = []
    for path in files:
        text = strip(path.read_text(errors="replace"))
        # Drop declarations; keep definitions and statements PROTO also matches ("return f(x);").
        calls = PROTO.sub(lambda m: m[0] if m[3] == "{" or STATEMENT.match(m[0]) else ";", text)
        seen = set()
        for name, n, is_def, _, _ in prototypes(path):
            if is_def or n is None or name == path.stem or (name, n) in seen:
                continue
            if not called(name, calls):
                continue  # address only: stored in a table or registered, never called here
            seen.add((name, n))  # a repeated identical prototype is one row
            targets = {}
            for c in links[path]:
                for tp in configs[c].get(name, []):
                    targets.setdefault(tp, []).append(c)
            rows = []
            for tp, cs in targets.items():
                want, uses = defs[tp]
                rows.append(("reconstruction", str(tp.relative_to(root)), want, uses, cs))
            if not targets and name in idf_defs:
                want, uses, where = idf_defs[name]
                rows.append(("idf", where, want, uses, links[path]))
            cat = catalog.get(name)
            cat_n = count(cat[2]) if cat else None
            for source, where, want, uses, cs in rows:
                # Only parameters the callee actually reads make a short prototype a bug.
                if n < want and (cat_n is None or n < cat_n) and any(uses[n:]):
                    findings.append({"file": str(path.relative_to(root)), "callee": name, "declared": n,
                                     "definition": want, "catalog": cat_n, "source": source,
                                     "definition_file": where, "links": cs,
                                     "ambiguous": len(targets) > 1,
                                     "unpassed_used": [i for i in range(n, want) if uses[i]]})
    return findings, files


POINTER = re.compile(r"\*|\[")  # a pointer, or an array parameter


def catalog_registers(params):
    """[parameter type per argument register] of a catalog parameter list (None for varargs)."""
    params = params.strip()
    if params in ("", "void"):
        return []
    if "..." in params:
        return None
    out = []
    for p in split(params):
        if width(p) == 2 and len(out) % 2:
            out.append(None)
        out.extend([p.strip()] * width(p))
    return out


def retail_rows(target, funcs, catalog, member_archive, ret_regs=lambda name: (), site_tags=False, idf=None,
                idf_typedefs=frozenset()):
    """Compare TARGET archive's catalog prototypes with retail code. FUNCS {archive: [Function]}
    (retail_arity.load) are scanned for callers, TARGET among them. IDF {name: params} gives the
    parameter lists of IDF functions (headers and C) the blobs call, IDF_TYPEDEFS the IDF type
    names that are pointers without a `*` (pointer_typedefs). One row per catalog body of
    TARGET. Callee arities and pointer parameters come from retail (every archive in FUNCS),
    IDF and the C library, never from the catalog under audit."""
    import retail_arity as ra
    idf = idf or {}
    tgt = funcs[target]
    taint = {}
    for arch, fs in funcs.items():
        for f in fs:
            taint[(f"{arch}:{f.member}", f.name)] = ra.entry_taint(f, f.text_labels, ret_regs(f.name))

    def idf_n(name):
        r = catalog_registers(idf[name]) if name in idf else None
        return None if r is None else len(r)

    def idf_ptrs(name):
        r = catalog_registers(idf[name]) if name in idf else None
        return {k for k, t in enumerate(r or []) if t and is_pointer(t, idf_typedefs)}

    derived, unresolved = ra.derive_arity(taint, idf_n)
    pointers = ra.derive_pointers(taint, idf_ptrs)
    key_of = lambda arch, f: (f"{arch}:{f.member}", f.name)
    names = {f.name for f in tgt}
    sites = {}
    for arch, fs in funcs.items():
        for f in fs:
            want = {s for i in f.insns for t, s in i.relocs if s in names and t in ("CALL", "CALL_PLT", "JAL", "RVC_JUMP")}
            if not want:
                continue
            carity = derived[key_of(arch, f)]
            for callee, off, kind, tags in ra.call_sites(f, f.text_labels, want):
                st = {a: ra.site_state(t, carity) for a, t in tags.items()}
                sites.setdefault(callee, []).append({
                    "archive": arch, "member": f.member, "caller": f.name, "offset": off, "kind": kind,
                    "set": [int(a[1:]) for a in ra.AREGS if st[a] == "set"],
                    "maybe": [int(a[1:]) for a in ra.AREGS if st[a] == "maybe"],
                    "pointer": [int(a[1:]) for a in ra.AREGS if tags[a] == {"P"}],
                    "constant": [int(a[1:]) for a in ra.AREGS if tags[a] == {"I"}],
                    **({"tags": {a: sorted(t) for a, t in tags.items() if t != {"X"}}} if site_tags else {})})
    refs = set()
    for f in (f for fs in funcs.values() for f in fs):
        for ins in f.insns:
            for t, s in ins.relocs:
                if t in ("HI20", "LO12_I", "PCREL_HI20") and s in names:
                    refs.add(s)
    rows = []
    for f in tgt:
        key = key_of(target, f)
        e = catalog.get(f.name)
        if not e or e[0] != f.member or member_archive(e[0], e[3]) != target:
            continue
        cregs = catalog_registers(e[2])
        t = taint[key]
        n = derived[key]
        cs = sites.get(f.name, [])
        caller_set = max([max(c["set"]) + 1 for c in cs if c["set"]], default=0)
        all_set = min([max(c["set"]) + 1 if c["set"] else 0 for c in cs], default=0)
        direct = max(t["reads"]) + 1 if t["reads"] else 0
        row = {"name": f.name, "member": f.member, "family": e[3], "catalog": e[2],
               "catalog_registers": None if cregs is None else len(cregs),
               "idf": idf.get(f.name), "direct": direct, "derived": n, "reads": _regs(t["reads"]), "derefs": _regs(t["derefs"]),
               "pointers": _regs(pointers[key]), "nullchecks": _regs(t["nullchecks"]),
               "stack_args": stack_args(n, pointers[key]),
               "forwarded_unknown": sorted(set(unresolved.get(key, []))),
               "varargs": t["varargs"], "direct_sites": len(cs),
               "caller_set_max": caller_set, "caller_set_all": all_set,
               "address_taken": f.name in refs, "sites": cs, "findings": []}
        if cregs is None or t["varargs"]:
            row["findings"].append("varargs")
        else:
            # A register the body only passes on untouched to a callee that takes it is an
            # argument only if every retail caller sets it up (a callee may read it on paths
            # this caller never takes).
            covered = lambda k: bool(cs) and all(k in c["set"] for c in cs)
            fwd = max([k + 1 for k in range(direct, n) if covered(k)], default=0)
            want = max(direct, fwd, idf_n(f.name) or 0)
            if want > len(cregs):
                row["findings"].append("short")
                row["needed"] = want
            elif n > len(cregs):
                row["findings"].append("forward_only")
            ptr = pointers[key] | idf_ptrs(f.name)
            cptr = {k for k in range(8) if cs and all(k in c["pointer"] for c in cs)}
            bad = sorted(k for k in (ptr | cptr) if k < len(cregs) and cregs[k] and not POINTER.search(cregs[k]))
            if bad:
                row["findings"].append("pointer_as_int")
                row["pointer_as_int"] = bad
                row["pointer_evidence"] = {k: ("deref" if k in t["derefs"] else "idf" if k in idf_ptrs(f.name)
                                               else "callee" if k in ptr else "")
                                           + ("+callers" if k in cptr else "") for k in bad}
            # A pointer in the catalog that retail never dereferences and every caller passes as
            # a `li` constant is an integer: generic cases would pass a buffer address instead.
            iap = sorted(k for k in range(len(cregs)) if cregs[k] and POINTER.search(cregs[k])
                         and k not in ptr and (cs and all(k in c["constant"] for c in cs)
                                               or k < (idf_n(f.name) or 0) and k not in idf_ptrs(f.name)))
            if iap:
                row["findings"].append("int_as_pointer")
                row["int_as_pointer"] = iap
            if cs and all_set > max(n, len(cregs)):
                row["findings"].append("callers_wider")
            if len(cregs) > max(n, caller_set):
                row["findings"].append("long")
        rows.append(row)
    return rows


def _regs(ks):
    """The register (a0..a7) entries of a set of argument indexes, sorted."""
    return sorted(k for k in ks if k < 8)


def stack_args(n, pointers):
    """Arguments past a7 (incoming stack words) of an N-argument body: [{arg, offset, class}],
    class 'pointer' when retail dereferences it (directly or through a callee), else 'int'."""
    return [{"arg": k, "offset": 4 * (k - 8), "class": "pointer" if k in pointers else "int"} for k in range(8, n)]


def argname(k):
    return f"a{k}" if k < 8 else f"sp+{4 * (k - 8)}"


def other_archive_shorts(funcs, catalog, member_archive, ret_regs=lambda name: (), skip=()):
    """Catalog bodies of the other archives in FUNCS whose retail body reads past the catalog
    prototype or dereferences a register it lists as an integer."""
    import retail_arity as ra
    out = []
    for arch, fs in funcs.items():
        if arch in skip:
            continue
        taint = ra.analyse(fs, ret_regs)
        for f in fs:
            e = catalog.get(f.name)
            if not e or e[0] != f.member or member_archive(e[0], e[3]) != arch:
                continue
            cregs = catalog_registers(e[2])
            if cregs is None or taint[(f.member, f.name)]["varargs"]:
                continue
            t = taint[(f.member, f.name)]
            n = max(t["reads"]) + 1 if t["reads"] else 0
            bad = sorted(k for k in t["derefs"] if k < len(cregs) and cregs[k] and not POINTER.search(cregs[k]))
            if n > len(cregs) or bad:
                out.append({"archive": arch, "name": f.name, "member": f.member, "family": e[3],
                            "catalog": e[2], "catalog_registers": len(cregs), "derived": n,
                            "reads": _regs(t["reads"]), "stack_args": stack_args(n, t["derefs"]), "pointer_as_int": bad,
                            "findings": (["short"] if n > len(cregs) else []) + (["pointer_as_int"] if bad else [])})
    return out


def _stack_md(r):
    return "".join(f",sp+{a['offset']}({a['class'][0]})" for a in r.get("stack_args", ()))


def markdown(target, rows, others, header=""):
    lines = [f"# Catalog prototypes against retail: {target}", "", header,
             "| finding | bodies |", "|---|---|"]
    kinds = ("short", "pointer_as_int", "int_as_pointer", "forward_only", "callers_wider", "long", "varargs")
    for k in kinds:
        lines.append(f"| {k} | {sum(k in r['findings'] for r in rows)} |")
    lines.append(f"| none | {sum(not r['findings'] for r in rows)} |")
    lines += ["", f"{len(rows)} catalog bodies audited.", "",
              "## Short, pointer-as-integer or integer-as-pointer", "",
              "| body | member | catalog | regs | derived | reads | derefs | direct sites | callers set (max/all) | finding |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if {"short", "pointer_as_int", "int_as_pointer"} & set(r["findings"]):
            lines.append(f"| `{r['name']}` | {r['member']} | `{r['catalog']}` | {r['catalog_registers']} | {r['derived']} | "
                         f"{','.join(f'a{k}' for k in r['reads'])}{_stack_md(r)} | {','.join(f'a{k}' for k in r['derefs'])} | "
                         f"{r['direct_sites']} | {r['caller_set_max']}/{r['caller_set_all']} | "
                         f"{', '.join(r['findings'])}{' ' + str([argname(k) for k in r.get('pointer_as_int', [])]) if r.get('pointer_as_int') else ''}{' int ' + str([argname(k) for k in r.get('int_as_pointer', [])]) if r.get('int_as_pointer') else ''} |")
    lines += ["", "## Callers wider than both body and catalog", "",
              "| body | catalog regs | derived | callers set (max/all) | sites |", "|---|---|---|---|---|"]
    for r in rows:
        if "callers_wider" in r["findings"]:
            lines.append(f"| `{r['name']}` | {r['catalog_registers']} | {r['derived']} | {r['caller_set_max']}/{r['caller_set_all']} | "
                         + "; ".join(f"{c['caller']}+{c['offset']:#x} set {c['set']}" for c in r["sites"][:4]) + " |")
    lines += ["", "## Other archives (for the integrator; not fixed here)", "",
              "| archive | body | catalog | regs | derived | reads | finding |", "|---|---|---|---|---|---|---|"]
    for o in others:
        lines.append(f"| {o['archive']} | `{o['name']}` | `{o['catalog']}` | {o['catalog_registers']} | {o['derived']} | "
                     f"{','.join(f'a{k}' for k in o['reads'])}{_stack_md(o)} | {', '.join(o['findings'])}"
                     f"{' ' + str([argname(k) for k in o['pointer_as_int']]) if o['pointer_as_int'] else ''} |")
    return "\n".join(lines) + "\n"


def catalog_retail_main(args):
    sys.path.insert(0, str(ROOT / "tools"))
    sys.path.insert(0, str(ROOT / "oracle/rv32"))
    cat = runpy.run_path(str(ROOT / "oracle/rv32/catalog.py"))
    catalog = cat["TARGETS"]
    import ret_width
    archives = {name: args.idf / rel for name, (rel, _) in cat["PINNED_ARCHIVES"].items()}
    member_archive = lambda m, fam: cat["archive_for"](m, fam)[0]

    def ret_regs(name):
        e = catalog.get(name)
        if not e or e[1].strip() == "void":
            return ()
        return ("a0", "a1") if ret_width.is_pair_type(e[1]) else ("a0",)

    import retail_arity as ra
    funcs = {name: ra.load(path) for name, path in archives.items() if path.is_file()}
    missing = sorted(set(archives) - set(funcs))
    if missing:
        print(f"warning: archives not found under {args.idf}: {missing}", file=sys.stderr)
    idf = idf_prototypes(args.idf) if (args.idf / "components").is_dir() and not args.no_idf else {}
    typedefs = pointer_typedefs(args.idf) if idf else frozenset()
    rows = retail_rows(args.catalog_retail, funcs, catalog, member_archive, ret_regs, args.site_tags, idf, typedefs)
    others = other_archive_shorts(funcs, catalog, member_archive, ret_regs, skip={args.catalog_retail})
    out = args.report_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text("{\"archive\": " + json.dumps(args.catalog_retail) + ",\n\"rows\": [\n"
                                     + ",\n".join(json.dumps(r, default=sorted) for r in rows) + "],\n\"others\": [\n"
                                     + ",\n".join(json.dumps(o, default=sorted) for o in others) + "]}\n")
    (out / "report.md").write_text(markdown(args.catalog_retail, rows, others))
    bad = [r for r in rows if {"short", "pointer_as_int", "int_as_pointer"} & set(r["findings"])]
    for r in bad:
        print(f"{r['name']}: catalog `{r['catalog']}` ({r['catalog_registers']} regs); retail reads "
              f"{['a%d' % k for k in r['reads']] + ['sp+%d' % a['offset'] for a in r['stack_args']]}, derefs {['a%d' % k for k in r['derefs']]}: {', '.join(r['findings'])}")
    print(f"{len(bad)} of {len(rows)} {args.catalog_retail} catalog prototypes short or pointer-as-int; "
          f"{len(others)} in other archives")
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--catalog-retail", metavar="ARCHIVE", help="compare ARCHIVE's catalog prototypes with retail")
    parser.add_argument("--report-dir", type=Path)
    parser.add_argument("--site-tags", action="store_true", help="keep each call site's register tags in report.json")
    parser.add_argument("--idf", type=Path, default=Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")))
    parser.add_argument("--no-idf", action="store_true", help="compare with reconstruction definitions only")
    args = parser.parse_args()
    if args.catalog_retail:
        if not args.report_dir:
            parser.error("--catalog-retail needs --report-dir")
        return catalog_retail_main(args)
    idf = None if args.no_idf or not (args.idf / "components").is_dir() else args.idf
    if idf is None and not args.no_idf:
        print(f"warning: no IDF tree at {args.idf}; IDF callees are not checked", file=sys.stderr)
    catalog = runpy.run_path(str(ROOT / "oracle/rv32/catalog.py"))["TARGETS"]
    findings, files = audit(idf=idf, catalog=catalog)
    members = ledger_members()
    for f in findings:
        f["archive"], f["member"] = members.get(f["file"], (None, None))
        print(f"{f['file']}: {f['callee']} declared with {f['declared']} parameter(s); "
              f"its {f['source']} definition ({f['definition_file']}) takes {f['definition']} "
              f"(catalog {f['catalog']}) and reads a{f['unpassed_used']}"
              + (f" [ambiguous: links {','.join(f['links'])}]" if f["ambiguous"] else ""))
    print(f"{len(findings)} short prototype(s) across {len(files)} sources")
    if args.json:
        args.json.write_text(json.dumps(findings, indent=1) + "\n")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
