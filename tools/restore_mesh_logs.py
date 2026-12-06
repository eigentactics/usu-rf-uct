#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.32"]
# ///
"""Map libble_mesh C log calls to retail format strings and restore them.

Input: the retail log sites from mesh_log_sites.py (standard build). For each
ledger source under targets/esp32c3/baseline/main/ble_mesh_helpers, the bt_mesh_lib_log_*
calls are parsed and paired with the retail calls of the same function:

1. a C call whose format already equals a retail format of the same level
   keeps it (and consumes that retail site);
2. the rest are grouped by (level, argument count = conversions in the
   retail format); a group with as many C calls as retail sites is paired
   in order (C source order, retail address order). One-element groups are
   "unique", larger ones "ordered" (review those);
3. anything else is reported as unresolved.

Formats given through an identifier are resolved when the file defines it
(static array, #define) or declares it as a firmware anchor
(__asm__("w60_<member>_LC<n>"), the retail member's .LC<n>).

    python3 -B tools/restore_mesh_logs.py local/meshlog/retail-sites.json [--apply]
"""
import argparse
import io
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from elftools.elf.elffile import ELFFile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from fix_logs_from_traces import c_literal  # noqa: E402

ARCH = Path.home() / "esp/esp-idf/components/bt/esp_ble_mesh/lib/lib/esp32c3/libble_mesh.a"
CALL = re.compile(r"\bbt_mesh_lib_log_(error|warn|info|debug)\s*\(")
SPEC = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?(?:hh|h|ll|l|z|j|t)?([diouxXcspfgeEG%])")
ANCHOR = re.compile(r"__asm__\(\"w60_(\w+?)_LC(\d+)\"\)")


def nconv(fmt):
    return sum(1 for m in SPEC.finditer(fmt) if m.group(1) != "%")


def split_args(text, start):
    """Arguments of the call whose '(' is at text[start]; returns (args, end)."""
    depth, i, cur, args, arg_start = 0, start, [], [], start + 1
    spans = []
    while i < len(text):
        ch = text[i]
        if ch in "\"'":
            q = ch
            i += 1
            while text[i] != q:
                i += 2 if text[i] == "\\" else 1
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                spans.append((arg_start, i))
                return spans, i
        elif ch == "," and depth == 1:
            spans.append((arg_start, i))
            arg_start = i + 1
        i += 1
    raise ValueError("unbalanced call")


def unescape(lit):
    """C string literal pieces -> text."""
    out = ""
    for piece in re.findall(r'"((?:[^"\\]|\\.)*)"', lit):
        out += bytes(piece, "utf-8").decode("unicode_escape")
    return out


def member_strings(member, cache={}):
    if member not in cache:
        data = subprocess.run(["ar", "p", str(ARCH), member], capture_output=True, check=True).stdout
        elf = ELFFile(io.BytesIO(data))
        st = elf.get_section_by_name(".symtab")
        out = {}
        for s in st.iter_symbols():
            if s.name.startswith(".LC") and s["st_shndx"] not in ("SHN_UNDEF", "SHN_ABS"):
                sec = elf.get_section(s["st_shndx"])
                blob = sec.data()
                end = blob.find(b"\0", s["st_value"])
                out[int(s.name[3:])] = blob[s["st_value"]:end].decode(errors="replace")
        cache[member] = out
    return cache[member]


def resolve_ident(text, ident, member_of):
    m = re.search(rf"\b{re.escape(ident)}\s*\[\s*\]\s*=\s*((?:\"(?:[^\"\\]|\\.)*\"\s*)+);", text)
    if m:
        return unescape(m.group(1))
    m = re.search(rf"#define\s+{re.escape(ident)}\s+((?:\"(?:[^\"\\]|\\.)*\"\s*)+)\s*$", text, re.M)
    if m:
        return unescape(m.group(1))
    m = re.search(rf"\b{re.escape(ident)}\s*\[\s*\]\s*{ANCHOR.pattern}", text)
    if m:
        stem, n = m.group(1), int(m.group(2))
        strs = member_strings(stem + ".c.o")
        return strs.get(n)
    return None


def c_calls(text):
    calls = []
    for m in CALL.finditer(text):
        paren = m.end() - 1
        spans, end = split_args(text, paren)
        first = text[spans[0][0]:spans[0][1]]
        if "const char" in first:
            continue  # a declaration
        calls.append(dict(level=m.group(1), span=spans[0], first=first.strip(), argc=len(spans) - 1,
                          args=spans, end=end, line=text.count("\n", 0, m.start()) + 1))
    return calls


def plan_file(path, retail, member):
    text = path.read_text()
    calls = c_calls(text)
    for c in calls:
        f = c["first"]
        if f.startswith('"'):
            c["text"] = unescape(f)
        elif re.fullmatch(r"\w+", f):
            c["text"] = resolve_ident(text, f, member)
        else:
            c["text"] = None
    # retail sites: one per (load), with a single level
    sites = []
    seen = set()
    for s in retail:
        if s["load"] in seen:
            continue
        seen.add(s["load"])
        sites.append(s)
    # GCC numbers .LC constants in the order the function body uses them,
    # which follows source order; code placement (cold paths moved to the
    # end) does not.
    def lc_order(s):
        m = re.fullmatch(r"\.LC(\d+)(?:\+0x([0-9a-f]+))?", s.get("lc") or "")
        return (int(m.group(1)), int(m.group(2) or "0", 16), s["load"]) if m else (1 << 30, 0, s["load"])
    sites.sort(key=lc_order)
    pool = list(sites)
    edits, kept, unresolved = [], [], []
    rest = []
    for c in calls:
        # An identifier named after the retail constant (brc_srv_init_lc11 is
        # brc_srv.c.o's .LC11) that the file does not define: firmware links
        # it to an empty fallback. The retail function loads that .LC for a
        # log call of the same level.
        m = re.search(r"_lc(\d+)$", c["first"], re.I) if c["text"] is None else None
        if m:
            lc = f".LC{m.group(1)}"
            hit = next((s for s in pool if s["level"] == c["level"] and s.get("lc") == lc), None)
            hit = hit or next((s for s in sites if s["level"] == c["level"] and s.get("lc") == lc), None)
            if hit is not None:
                if hit in pool:
                    pool.remove(hit)
                edits.append(dict(c, fmt=hit["fmt"], how="lc-name"))
                continue
        hit = next((s for s in pool if s["level"] == c["level"] and s["fmt"] == c["text"]), None)
        if hit is not None:
            pool.remove(hit)
            kept.append(c)
            if not c["first"].startswith('"'):
                # Right text through an identifier (anchor or array): inline it,
                # so neither build depends on a firmware anchor for log text.
                edits.append(dict(c, fmt=hit["fmt"], how="inline"))
        else:
            rest.append(c)
    groups = defaultdict(lambda: ([], []))
    for c in rest:
        groups[(c["level"], c["argc"])][0].append(c)
    for s in pool:
        groups[(s["level"], nconv(s["fmt"]))][1].append(s)
    for key, (cs, rs) in groups.items():
        if cs and len(cs) == len(rs):
            for c, r in zip(cs, rs):
                edits.append(dict(c, fmt=r["fmt"], how="unique" if len(cs) == 1 else "ordered"))
        elif cs and rs and len({r["fmt"] for r in rs}) == 1:
            # every retail call of this (level, arity) logs the same text; the
            # compiler shares one load between merged calls
            for c in cs:
                edits.append(dict(c, fmt=rs[0]["fmt"], how="same-text"))
        else:
            for c in cs:
                unresolved.append(dict(c, why=f"group {key}: {len(cs)} C vs {len(rs)} retail"))
    leftover = [s for key, (cs, rs) in groups.items()
                if not (cs and (len(cs) == len(rs) or (rs and len({r["fmt"] for r in rs}) == 1))) for s in rs]
    return text, calls, kept, edits, unresolved, leftover


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sites", type=Path, nargs="?")
    ap.add_argument("--from-strict", type=Path, help="regress.py --report of a C3_STRICT_LOGS=1 run")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--only", choices=["unique", "ordered", "lc-name", "inline", "same-text", "all"], default="all")
    ap.add_argument("--only-empty", action="store_true", help="edit only calls whose format is \"\" (or an identifier)")
    ap.add_argument("--report", type=Path)
    args = ap.parse_args()
    if args.from_strict:
        return from_strict(args.from_strict, args.apply, args.report)
    retail = json.loads(args.sites.read_text())
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    files = {}
    for key, e in ledger.items():
        if e.get("archive") != "libble_mesh.a":
            continue
        files[ROOT / e["source"]] = (e["member"], e["section"][len(".text."):])
    stats = defaultdict(int)
    report = {}
    for path, (member, fn) in sorted(files.items()):
        r = retail.get(f"{member}:{fn}", {"sites": []})["sites"]
        text, calls, kept, edits, unresolved, leftover = plan_file(path, r, member)
        stats["c_calls"] += len(calls)
        stats["kept"] += len(kept)
        stats["unresolved"] += len(unresolved)
        stats["retail_unmatched"] += len(leftover)
        todo = [e for e in edits if (args.only == "all" or e["how"] == args.only)
                and (not args.only_empty or e["first"] == '""' or not e["first"].startswith('"'))]
        for e in edits:
            stats[e["how"]] += 1
        if todo or unresolved or leftover:
            report[path.name] = dict(
                edits=[dict(line=e["line"], level=e["level"], old=e["first"], new=e["fmt"], how=e["how"]) for e in edits],
                unresolved=[dict(line=u["line"], level=u["level"], first=u["first"], argc=u["argc"], why=u["why"]) for u in unresolved],
                retail_unmatched=[dict(level=s["level"], fmt=s["fmt"], load=hex(s["load"])) for s in leftover])
        if args.apply and todo:
            for e in sorted(todo, key=lambda e: -e["span"][0]):
                a, b = e["span"]
                seg = text[a:b]
                a2, b2 = a + len(seg) - len(seg.lstrip()), a + len(seg.rstrip())
                text = text[:a2] + c_literal(e["fmt"]) + text[b2:]
            path.write_text(text)
    print(dict(stats))
    if args.report:
        args.report.write_text(json.dumps(report, indent=1) + "\n")



# ---------------------------------------------------------------------------
# Trace mode: edit the call at each reported candidate log site.

def enclosing_function(text, pos):
    """Name of the function definition that contains offset pos."""
    best = None
    for m in re.finditer(r"^[A-Za-z_][\w \t\*]*?\b(\w+)\s*\([^;{]*\)\s*\{", text, re.M):
        if m.start() > pos:
            break
        best = m.group(1)
    return best


def from_strict(report_path, apply, out):
    report = json.loads(Path(report_path).read_text())
    stats = defaultdict(int)
    notes = []
    for row in report["failed"]:
        d = row.get("diagnostic_detail")
        if not isinstance(d, dict) or "retail_logs" not in d:
            continue
        R, C, S = d["retail_logs"], d["candidate_logs"], d.get("candidate_log_sites") or []
        if len(R) != len(C) or len(S) != len(C):
            stats["count differs"] += 1
            notes.append(dict(key=row["key"], why="count", retail=R, cand=C, sites=S))
            continue
        path = ROOT / row["source"]
        text = path.read_text()
        calls = c_calls(text)
        edits = {}
        for (rf, rv), (cf, cv), site, rl, cl in zip(R, C, S, d["retail_log_levels"], d["candidate_log_levels"]):
            if (rf, rv) == (cf, cv) and rl == cl:
                continue
            name, _, line = site.rpartition(":")
            if name != path.name or not line.isdigit():
                stats["no site"] += 1
                notes.append(dict(key=row["key"], why="no site", retail=[rf, rv], cand=[cf, cv], site=site))
                continue
            line = int(line)
            hits = [c for c in calls if c["line"] <= line <= c["line"] + text.count("\n", c["span"][0], c["end"])]
            if len(hits) != 1:
                stats["site not unique"] += 1
                notes.append(dict(key=row["key"], why="site", retail=[rf, rv], cand=[cf, cv], site=site))
                continue
            c = hits[0]
            if rl != cl:
                stats["level differs"] += 1
                notes.append(dict(key=row["key"], why="level", retail=[rf, rv, rl], cand=[cf, cv, cl], site=site))
                continue
            if rf != cf:
                edits[c["span"]] = c_literal(rf)
            if len(rv) != len(cv) or nconv(rf) != c["argc"]:
                stats["arity differs (fmt only)"] += 1
                notes.append(dict(key=row["key"], why="arity", retail=[rf, rv], cand=[cf, cv], site=site))
                continue
            for k, (r_val, c_val) in enumerate(zip(rv, cv)):
                if r_val == c_val:
                    continue
                a, b = c["args"][k + 1]
                arg = text[a:b].strip()
                if isinstance(r_val, str) and isinstance(c_val, str) and (arg.startswith('"') or arg == "__func__"):
                    fn = enclosing_function(text, a)
                    edits[(a, b)] = "__func__" if r_val == fn else c_literal(r_val)
                else:
                    stats["value differs"] += 1
                    notes.append(dict(key=row["key"], why="value", arg=arg, retail=r_val, cand=c_val, site=site))
        if not edits:
            continue
        for (a, b), new in sorted(edits.items(), key=lambda kv: -kv[0][0]):
            seg = text[a:b]
            a2, b2 = a + len(seg) - len(seg.lstrip()), a + len(seg.rstrip())
            if not new.startswith('"') and new != "__func__":
                new = c_literal(new)
            text = text[:a2] + new + text[b2:]
        stats["functions edited"] += 1
        stats["edits"] += len(edits)
        if apply:
            path.write_text(text)
    print(dict(stats))
    if out:
        Path(out).write_text(json.dumps(notes, indent=1) + "\n")



# ---------------------------------------------------------------------------
# Marker mode. addr2line cannot attribute a log call to a source line when
# -Os cross-jumps several `log(X); return` tails into one call, so the trace
# mode above can edit the wrong call. Instead, --mark prefixes the format of
# every log call in the given files with a unique "\002<id>\002" marker, a
# strict run then reports exactly which C call produced each candidate log,
# and --unmark pairs those calls with the retail trace by position and writes
# retail text, restoring every other call to its original first argument.

MARK = re.compile(r'"\\002(\d+)\\002(?:[^"\\]|\\.)*"')


def mark(files, table_path):
    table = {}
    for path in files:
        text = path.read_text()
        calls = c_calls(text)
        for c in sorted(calls, key=lambda c: -c["span"][0]):
            a, b = c["span"]
            seg = text[a:b]
            a2, b2 = a + len(seg) - len(seg.lstrip()), a + len(seg.rstrip())
            orig = text[a2:b2]
            if orig.startswith('"'):
                cur = unescape(orig)
            elif re.fullmatch(r"\w+", orig):
                cur = resolve_ident(text, orig, None) or ""
            else:
                cur = ""
            i = len(table)
            table[i] = dict(file=str(path), orig=orig, cur=cur)
            text = text[:a2] + c_literal(f"\x02{i}\x02" + cur) + text[b2:]
        path.write_text(text)
    Path(table_path).write_text(json.dumps(table, indent=1) + "\n")
    print(f"marked {len(table)} calls in {len(files)} files")


def unmark(report_path, table_path, apply, out):
    table = {int(k): v for k, v in json.loads(Path(table_path).read_text()).items()}
    report = json.loads(Path(report_path).read_text())
    new_first, new_args, append_args = {}, defaultdict(dict), {}
    stats, notes = defaultdict(int), []
    for row in report["failed"]:
        d = row.get("diagnostic_detail")
        if not isinstance(d, dict) or "retail_logs" not in d:
            continue
        R, C = d["retail_logs"], d["candidate_logs"]
        RL, CL = d["retail_log_levels"], d["candidate_log_levels"]
        if len(R) != len(C):
            stats["count differs"] += 1
            notes.append(dict(key=row["key"], why="count", retail=R, cand=C))
            continue
        for (rf, rv), (cf, cv), rl, cl in zip(R, C, RL, CL):
            m = re.match(r"\x02(\d+)\x02", cf)
            if not m:
                stats["unmarked call"] += 1
                notes.append(dict(key=row["key"], why="unmarked", retail=[rf, rv], cand=[cf, cv]))
                continue
            i = int(m.group(1))
            cf = cf[m.end():]
            if rl != cl:
                stats["level differs"] += 1
                notes.append(dict(key=row["key"], why="level", id=i, retail=[rf, rv, rl], cand=[cf, cv, cl]))
                continue
            if rf != cf or not table[i]["orig"].startswith('"'):
                # (an identifier whose text only the marker carried: inline it)
                if new_first.get(i, rf) != rf:
                    stats["one call, two retail texts"] += 1
                    notes.append(dict(key=row["key"], why="conflict", id=i, retail=[rf, new_first[i]]))
                    continue
                new_first[i] = rf
            if len(rv) > len(cv) and all(isinstance(v, str) and re.fullmatch(r"[A-Za-z_]\w*", v) for v in rv[len(cv):]):
                # trailing %s arguments the C omits, each a function name
                # (__func__ of the function or of an inlined callee)
                append_args[i] = rv[len(cv):]
                continue
            if nconv(rf) != len(cv) or len(rv) != len(cv):
                stats["arity differs"] += 1
                notes.append(dict(key=row["key"], why="arity", id=i, retail=[rf, rv], cand=[cf, cv]))
                continue
            for k, (r_val, c_val) in enumerate(zip(rv, cv)):
                if r_val != c_val:
                    if isinstance(r_val, str) and isinstance(c_val, str) and re.fullmatch(r"[A-Za-z_]\w*", r_val) \
                            and r_val not in ("Idle",):
                        # only function names (__func__ values) are copied: other
                        # strings in a trace are runtime values (bt_hex output,
                        # state names) that the C must compute
                        new_args[i][k + 1] = r_val
                    elif isinstance(r_val, str) and isinstance(c_val, str):
                        stats["runtime string differs"] += 1
                        notes.append(dict(key=row["key"], why="runtime string", id=i, arg=k + 1, retail=r_val, cand=c_val, fmt=rf))
                    else:
                        stats["value differs"] += 1
                        notes.append(dict(key=row["key"], why="value", id=i, arg=k + 1, retail=r_val, cand=c_val, fmt=rf))
    by_file = defaultdict(list)
    for i, t in table.items():
        by_file[t["file"]].append(i)
    for f, ids in by_file.items():
        path = Path(f)
        text = path.read_text()
        calls = {}
        for c in c_calls(text):
            m = MARK.fullmatch(text[c["span"][0]:c["span"][1]].strip())
            if m:
                calls[int(m.group(1))] = c
        edits = []
        for i, c in calls.items():
            a, b = c["span"]
            seg = text[a:b]
            a2, b2 = a + len(seg) - len(seg.lstrip()), a + len(seg.rstrip())
            orig = table[i]["orig"]
            if i in new_first:
                repl = c_literal(new_first[i])
            elif not orig.startswith('"') and table[i].get("cur"):
                # an identifier the file resolves statically (anchor __asm__
                # name, array, #define): inline its text
                repl = c_literal(table[i]["cur"])
                stats["identifiers inlined"] += 1
            else:
                repl = orig
            edits.append((a2, b2, repl))
            if i in new_first:
                stats["formats restored"] += 1
            missing = [r for k, r in sorted(new_args.get(i, {}).items()) if k >= len(c["args"])]
            if missing and len(c["args"]) + len(missing) == nconv(new_first.get(i, table[i]["cur"] or "")) + 1 \
                    and all(re.fullmatch(r"[A-Za-z_]\w*", v) for v in missing):
                # trailing %s arguments the C omits (read as garbage), each a
                # function name: __func__ of the function or of an inlined callee
                fn = enclosing_function(text, a)
                edits.append((c["end"], c["end"], "".join(", " + ("__func__" if v == fn else c_literal(v)) for v in missing)))
                stats["function-name args added"] += len(missing)
            for k, r_val in new_args.get(i, {}).items():
                if k >= len(c["args"]):
                    continue
                x, y = c["args"][k]
                arg = text[x:y].strip()
                if not (arg.startswith('"') or arg == "__func__" or re.fullmatch(r"\w+", arg)):
                    stats["string arg not a literal"] += 1
                    notes.append(dict(file=path.name, why="string arg", id=i, arg=arg, retail=r_val))
                    continue
                if re.fullmatch(r"\w+", arg) and arg != "__func__" and not re.search(rf"\b{arg}\s*\[\s*\]", text):
                    stats["string arg is a variable"] += 1
                    notes.append(dict(file=path.name, why="string var", id=i, arg=arg, retail=r_val))
                    continue
                fn = enclosing_function(text, x)
                x2, y2 = x + len(text[x:y]) - len(text[x:y].lstrip()), x + len(text[x:y].rstrip())
                edits.append((x2, y2, "__func__" if r_val == fn else c_literal(r_val)))
                stats["string args restored"] += 1
        for i, c in calls.items():
            if i in append_args and c["argc"] == 0:
                fn = enclosing_function(text, c["span"][0])
                extra = "".join(", " + ("__func__" if v == fn else c_literal(v)) for v in append_args[i])
                edits.append((c["end"], c["end"], extra))
                stats["function-name args added"] += 1
        for a, b, new in sorted(edits, key=lambda e: -e[0]):
            text = text[:a] + new + text[b:]
        if MARK.search(text):
            raise SystemExit(f"marker left in {path}")
        if apply:
            path.write_text(text)
    print(dict(stats))
    if out:
        Path(out).write_text(json.dumps(notes, indent=1) + "\n")


def marker_main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mark", type=Path, help="strict report: mark the files of its failing functions")
    ap.add_argument("--unmark", type=Path, help="strict report of the marked tree")
    ap.add_argument("--table", type=Path, required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--report", type=Path)
    a = ap.parse_args(argv)
    if a.mark:
        rows = json.loads(a.mark.read_text())["failed"]
        files = sorted({ROOT / r["source"] for r in rows if isinstance(r.get("diagnostic_detail"), dict)
                        and "retail_logs" in r["diagnostic_detail"]})
        mark(files, a.table)
    else:
        unmark(a.unmark, a.table, a.apply, a.report)


if __name__ == "__main__":
    if "--table" in sys.argv:
        marker_main(sys.argv[1:])
    else:
        main()
