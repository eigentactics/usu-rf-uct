#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Restore retail ESP_LOG text in wave58 (libopenthread_br.a) C sources from strict-log traces.

Runs retail and the C over every fixture case with C3_STRICT_LOGS=1, pairs their log
calls case by case (only when both made the same number), and maps each C call site
(file:line from the -g build) to the retail tag, format and %s values seen there. A site
is edited only when every retail call paired with it agrees; then the call's string
literal arguments are replaced: the format, a literal tag (or the file's single
`tag = "..."` declaration it names), and %s arguments given as "" or __func__.
Sites reached with different retail texts (several ESP_LOGE calls folded into one C
call) are reported and left alone.

    C3_STRICT_LOGS=1 uv run ... python -B oracle/rv32/w58_logfix.py NAME... [--apply]
"""
import argparse
import importlib.util
import os
import re
import sys
import tempfile
from pathlib import Path

os.environ["C3_STRICT_LOGS"] = "1"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location("rv32verify", HERE / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
shared = V.shared
from targets import cases  # noqa: E402
sys.path.insert(0, str(ROOT / "tools"))
from fix_logs_from_traces import c_literal  # noqa: E402

SPEC = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?(hh|h|ll|l|z|j|t)?([diouxXcspfgeEG%])")


def split_args(text):
    """Top-level comma split of a call's argument text."""
    out, depth, cur, quote, esc = [], 0, "", False, False
    for ch in text:
        if quote:
            cur += ch
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                quote = False
            continue
        if ch == '"':
            quote = True
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        cur += ch
    out.append(cur)
    return out


def traces(name, src):
    with tempfile.TemporaryDirectory() as work:
        code, err = V.build(Path(work), name, src)
        if code:
            raise SystemExit(f"{name}: build failed {err[:200]}")
        r = V.Machine(Path(work) / "retail.elf", name)
        c = V.Machine(Path(work) / "candidate.elf", name)
        sites = {}
        unpaired = 0
        for index, (args, mem) in enumerate(cases(name, shared.ARENA, V.NVS, V.IC, V.case)):
            try:
                rc = r.run(args, mem, index)[2]
                cc = c.run(args, mem, index)[2]
            except Exception:  # noqa: BLE001
                continue
            rl = [x for x in rc if isinstance(x, tuple) and len(x) == 6 and x[0] == "log_write"]
            cl = [x for x in cc if isinstance(x, tuple) and len(x) == 6 and x[0] == "log_write"]
            ras = list(c.log_sites)
            if len(rl) != len(cl) or len(cl) != len(ras):
                unpaired += 1
                continue
            locs = V.log_sites(Path(work) / "candidate.elf", ras)
            for loc, a, b in zip(locs, rl, cl):
                sites.setdefault(loc, set()).add((a[2], a[4], tuple(a[5]), b[2], b[4], tuple(b[5])))
        return sites, unpaired


def plan(path, sites):
    lines = path.read_text().split("\n")
    text = "\n".join(lines)
    alias = set(re.findall(r"(\w+)\s*\([^;]*?\)\s*__asm__\(\"esp_log\"\)", text, re.S)) | {"esp_log", "otLogInfoPlat"}
    edits, notes = [], []
    tag_vars = {}
    for loc, seen in sorted(sites.items()):
        fname, _, line = loc.rpartition(":")
        if fname != path.name or not line.isdigit():
            notes.append(f"{loc}: not in {path.name}")
            continue
        retail = {(t, f) for t, f, vals, *_ in seen}
        selector = None
        if len(retail) != 1:
            # One C call standing for several retail messages that differ only in text and
            # in an integer they print (the __LINE__ of each ESP_LOGE): choose the format
            # by that integer, if the C passes it as a variable at the same position.
            tags = {t for t, _ in retail}
            convs = {tuple(mm.group(2) for mm in SPEC.finditer(f) if mm.group(2) != "%") for _, f in retail}
            by_value = {}
            if len(tags) == 1 and len(convs) == 1:
                conv0 = next(iter(convs))
                for k, ch in enumerate(conv0):
                    if ch not in "du":
                        continue
                    pairs = {(vals[k], f) for t, f, vals, *_ in seen if k < len(vals)}
                    values = {v for v, _ in pairs}
                    if len(pairs) == len(values) == len(retail):
                        by_value = {v: f for v, f in pairs}
                        selector = k
                        break
            if selector is None:
                notes.append(f"{loc}: {len(retail)} different retail texts at one C call")
                continue
            rtag = next(iter(tags))
            rfmt = sorted(retail)[0][1]
        else:
            rtag, rfmt = next(iter(retail))
        texts = [rtag, rfmt] + ([f for _, f in retail] if selector is not None else [])
        if any("\ufffd" in t or "<unmapped" in t or any(ord(ch) < 9 for ch in t) for t in texts):
            # The retail string is not printable text (it lies in fixture memory, e.g. a
            # .rodata object the arena image overwrites); leave the site alone.
            notes.append(f"{loc}: retail text is not a string literal")
            continue
        rvals = next(iter(seen))[2]
        number = int(line) - 1
        start = number
        while start > 0 and not lines[start - 1].rstrip().endswith((";", "{", "}", ":")):
            start -= 1
        end = number
        while end < len(lines) - 1 and not lines[end].rstrip().endswith(";"):
            end += 1
        window = "\n".join(lines[start:end + 1])
        m = re.search(r"\b(" + "|".join(map(re.escape, sorted(alias))) + r")\s*\(", window)
        if not m:
            notes.append(f"{loc}: no log call in statement")
            continue
        depth, i = 1, m.end()
        while i < len(window) and depth:
            depth += {"(": 1, ")": -1}.get(window[i], 0)
            i += 1
        args = split_args(window[m.end():i - 1])
        fmt_i = 0 if m.group(1) == "otLogInfoPlat" else 2
        if len(args) <= fmt_i:
            notes.append(f"{loc}: too few arguments")
            continue
        new_args = list(args)
        if selector is not None:
            sel_ai = fmt_i + 1 + selector
            var = args[sel_ai].strip() if sel_ai < len(args) else ""
            if not re.fullmatch(r"[A-Za-z_]\w*", var) or not new_args[fmt_i].strip().startswith('"'):
                notes.append(f"{loc}: several retail texts and no selector variable")
                continue
            chain = sorted(by_value.items())
            expr = "".join(f"{var} == {v} ? {c_literal(f)} : " for v, f in chain[:-1]) + c_literal(chain[-1][1])
            new_args[fmt_i] = re.sub(r'".*"', lambda _: "(" + expr + ")", new_args[fmt_i], flags=re.S)
        elif new_args[fmt_i].strip().startswith('"'):
            new_args[fmt_i] = re.sub(r'".*"', lambda _: c_literal(rfmt), new_args[fmt_i], flags=re.S)
        else:
            notes.append(f"{loc}: format is not a literal")
            continue
        if fmt_i == 2:
            tag_arg = new_args[1].strip()
            if tag_arg.startswith('"'):
                new_args[1] = new_args[1].replace(tag_arg, c_literal(rtag))
            elif re.fullmatch(r"\w+", tag_arg):
                tag_vars.setdefault(tag_arg, set()).add(rtag)
        conv = [mm.group(2) for mm in SPEC.finditer(rfmt) if mm.group(2) != "%"]
        # Arguments the C omits: walk the retail conversions; a %s whose C argument is a
        # number or a non-string variable (the C skipped it) gets the retail string inserted,
        # when every retail call at this site printed the same text; missing trailing values
        # that are constant across the retail calls are appended.
        per_pos = [set() for _ in conv]
        for _t, _f, vals, *_ in seen:
            for k in range(min(len(vals), len(conv))):
                per_pos[k].add(vals[k])
        tag_expr = new_args[1].strip() if fmt_i == 2 else None
        tail = new_args[fmt_i + 1:]
        out, ci, ok = [], 0, True
        for k, ch in enumerate(conv):
            const = next(iter(per_pos[k])) if len(per_pos[k]) == 1 else None
            if ci >= len(tail):
                if const is None:
                    ok = False
                    break
                out.append(" " + (c_literal(const) if isinstance(const, str) else str(const)))
                continue
            a = tail[ci].strip()
            stringish = a.startswith('"') or a == "__func__" or a == tag_expr or "tag" in a.lower() or "name" in a.lower() or "text" in a.lower()
            if ch == "s" and not stringish:
                if not isinstance(const, str):
                    ok = False
                    break
                out.append(" " + c_literal(const))
                continue
            out.append(tail[ci])
            ci += 1
        if ok:
            out.extend(tail[ci:])
            new_args = new_args[:fmt_i + 1] + out
        for k, ch in enumerate(conv):
            ai = fmt_i + 1 + k
            if ai >= len(new_args) or ch != "s" or k >= len(rvals) or len(per_pos[k]) != 1:
                continue
            a = new_args[ai].strip()
            if a in ('""', "__func__") and isinstance(rvals[k], str) and "<unmapped" not in rvals[k]:
                new_args[ai] = new_args[ai].replace(a, c_literal(rvals[k]))
            elif re.fullmatch(r"\w+", a) and fmt_i == 2 and a == new_args[1].strip():
                pass  # the tag variable again
        call = window[m.start():i]
        new_call = window[m.start():m.end()] + ",".join(new_args) + ")"
        if call != new_call:
            edits.append((start, end, window, window.replace(call, new_call, 1)))
    out = list(lines)
    for start, end, old, new in sorted(edits, reverse=True):
        if "\n".join(out[start:end + 1]) == old:
            out[start:end + 1] = new.split("\n")
    result = "\n".join(out)
    for var, tags in tag_vars.items():
        decls = re.findall(r"(const\s+char\s*\*\s*(?:const\s+)?" + var + r"\s*=\s*)\"([^\"]*)\"", result)
        decls += re.findall(r"(static\s+const\s+char\s+" + var + r"\s*\[\]\s*=\s*)\"([^\"]*)\"", result)
        if len(tags) == 1 and len(decls) >= 1 and all(d[1] == "" for d in decls):
            tag = next(iter(tags))
            for prefix, _ in decls:
                result = result.replace(prefix + '""', prefix + c_literal(tag))
        else:
            notes.append(f"tag variable {var}: retail tags {tags}, {len(decls)} declarations")
    return result, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dump", action="store_true", help="list the retail texts seen at each C call site")
    a = ap.parse_args()
    for name in a.names:
        src = ROOT / "targets/esp32c3/baseline/main/rate_helpers" / f"{name}.c"
        sites, unpaired = traces(name, src)
        if a.dump:
            for loc, seen in sorted(sites.items()):
                print(loc)
                for t, f, vals, *_ in sorted({x[:3] for x in seen}, key=str)[:12]:
                    print(f"    {t!r} {f!r} {list(vals)}")
        new, notes = plan(src, sites)
        changed = new != src.read_text()
        print(f"{name}: {len(sites)} sites, {unpaired} unpaired cases, {'edited' if changed else 'unchanged'}")
        for n in notes:
            print("   ", n)
        if changed and a.apply:
            src.write_text(new)


if __name__ == "__main__":
    main()
