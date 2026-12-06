#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Which ledger bodies can a change affect? (regress.py --since REV; merge.py --gate affected)

The selection is a superset by design: a body is selected when any file its grade depends on
changed in REV..HEAD (plus uncommitted and untracked files, unless worktree=False). Rules, in
the order the summary prints them:

  source     the body's ledger `source` file changed.
  header     the body's source includes a changed C file or header, transitively. Includes are
             read with a textual scan of every tracked .c/.h/.inc/.S/.def file, ignoring #if
             (so a conditional include counts), and an include string "a/b.h" matches every
             path ending in /a/b.h (so it never misses the file the compiler would pick, whatever
             the -I list). A "../" include also matches its path relative to the includer.
             The scan is cached by blob hash in local/regress/include-cache.json.
  ledger     the body's replacements.json entry was added or changed.
  case-file  a per-function case file `tools/<dir>/*_cases/<NAME>.json` changed: bodies whose
             verifier target is NAME (or the key's function name is NAME).
  family     `oracle/rv32/case_families/<F>.py` changed: bodies whose catalog family is
             F, or a family whose module imports F's module (closure). If anything outside
             case_families/ imports that module by name, or F is not a family and no family
             module imports it, the verifier rule below applies instead.
  catalog    lines of the TARGETS dict in rv32-capacity/catalog.py changed and nothing else in
             that file did: the bodies whose target is a changed TARGETS key.
  verifier   any other verifier input changed: every body that verifier grades. A .py file is an
             input of a verifier script when python_closure() reaches it (static and lazy imports,
             literal "x.py" paths, import_module patterns such as f"{family}_callbacks"; an
             unnamed dynamic import takes its whole directory). verify.py's closure is all of
             rv32-capacity's Python (arity_null_args imports modules by computed name), so its
             Machine, targets.py, packet.py and *_callbacks.py (wave7's stubs serve wave16/21/22,
             so stubs are not narrowed by family) select every verify.py body; verify_btdm_flash.py
             reaches 59 files and verify_ble_mesh.py 6. Other files (case tables, *_live_args.json,
             .S stubs) count by directory: VERIFIER_ROOTS, closed over ROOT_DEPS (rv32-capacity
             also loads leaf-campaign/support.S, rom-survey, remove-getter-bodies.py; leaf-campaign
             also loads the public reach receipts; parallel-*, channel-policy and rate-negotiation
             load leaf-campaign). Markdown and test_*.py
             select nothing. btdm_app_fixtures/<NAME>.py selects body NAME like a case file.
  global     sdk/c3-radio-archives.sha256 changed: every body.

Everything else (evidence under evidence, docs, lane tooling, regress.py itself) selects
no body and is listed as such. Load this module by path; it never touches sys.path."""
import json
import posixpath
import re
import runpy
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
C_LIKE = (".c", ".h", ".inc", ".S", ".def")
INCLUDE = re.compile(r'^[ \t]*#[ \t]*include[ \t]*[<"]([^>"\n]+)[>"]', re.M)
CACHE = Path("local/regress/include-cache.json")
LEDGER = "ledger/esp32c3.json"
CATALOG = "oracle/rv32/catalog.py"
FAMILY_DIR = "oracle/rv32/case_families/"
GLOBAL = ("sdk/c3-radio-archives.sha256",)
# Code each verifier's grade depends on, by the directory of the script regress runs: a root
# ending in "/" is a directory (recursive), otherwise a file. Closed over ROOT_DEPS below.
VERIFIER_ROOTS = {
    "oracle/rv32": ["oracle/rv32/", "tools/rom-survey/", "tools/remove-getter-bodies.py",
                               "tools/leaf-campaign/support.S"],
    "tools/leaf-campaign": ["tools/leaf-campaign/", "tools/build-wifi-archive.py",
                               "tools/audit-getter-link.py", "tools/reach-receipts/"],
    "tools/parallel-rate": ["tools/parallel-rate/", "tools/leaf-campaign/"],
    "tools/parallel-channel": ["tools/parallel-channel/", "tools/leaf-campaign/"],
    "bench/channel-policy": ["bench/channel-policy/", "tools/leaf-campaign/", "tools/remove-getter-bodies.py"],
    "tools/parallel-queue": ["tools/parallel-queue/", "tools/leaf-campaign/"],
    "tools/rate-negotiation": ["tools/rate-negotiation/", "tools/leaf-campaign/"],
}
ROOT_DEPS = {"tools/leaf-campaign/": "tools/leaf-campaign"}  # a root that is itself a verifier dir


def verifier_roots(script_dir):
    roots, todo = set(), list(VERIFIER_ROOTS.get(script_dir, [script_dir + "/"]))
    while todo:
        r = todo.pop()
        if r in roots:
            continue
        roots.add(r)
        if r in ROOT_DEPS:
            todo += VERIFIER_ROOTS[ROOT_DEPS[r]]
    return roots


IMPORT_LINE = re.compile(r"^[ \t]*import[ \t]+([\w., \t]+)", re.M)
FROM_LINE = re.compile(r"^[ \t]*from[ \t]+(\.*[\w.]*)[ \t]+import[ \t]+\(?([\w, \t\n]+)", re.M)
PY_LITERAL = re.compile(r"[\"']([\w./-]+\.py)[\"']")
DYNAMIC = re.compile(r"import_module\(|__import__\(|runpy\.run_path\(")
PER_BODY_PACKAGES = ("btdm_app_fixtures",)  # <package>/<body name>.py opts a body in (verify.py, targets.py)


def python_closure(root, script):
    """(files, package dirs) of the Python a verifier SCRIPT can load: static imports, lazy imports,
    literal "x.py" paths and import_module("pkg." ...) prefixes, resolved against the script's
    directory, its case_families/, leaf-campaign/ and each importer's own directory. Unresolved
    names are standard or third-party modules. A dynamic load this cannot name pulls in every
    .py file of the loader's directory (returned as a package dir)."""
    root = Path(root)
    base = posixpath.dirname(script)
    search = [base, base + "/case_families", "tools/leaf-campaign"]
    files, dirs, todo = set(), set(), [script]

    def resolve(name, here):
        parts = name.split(".")
        found = []
        for d in dict.fromkeys([here] + search):
            for cand in (f"{d}/{'/'.join(parts)}.py", f"{d}/{'/'.join(parts)}/__init__.py"):
                if (root / cand).is_file():
                    found.append(cand)
        return found

    while todo:
        path = todo.pop()
        if path in files or not (root / path).is_file():
            continue
        files.add(path)
        here = posixpath.dirname(path)
        text = (root / path).read_text(errors="replace")
        names = []
        for m in IMPORT_LINE.finditer(text):
            names += [n.strip().split()[0] for n in m.group(1).split(",") if n.strip()]
        for m in FROM_LINE.finditer(text):
            mod = m.group(1).lstrip(".")
            subs = [n.strip().split()[0] for n in m.group(2).replace("\n", ",").split(",") if n.strip()]
            names += ([mod] if mod else []) + [f"{mod}.{n}" if mod else n for n in subs]
        for name in names:
            for k in range(1, name.count(".") + 2):
                todo += resolve(".".join(name.split(".")[:k]), here)
        for lit in PY_LITERAL.findall(text):
            for d in (here, posixpath.dirname(here)):
                cand = posixpath.normpath(f"{d}/{lit}")
                if (root / cand).is_file():
                    todo.append(cand)
        for line in text.splitlines():
            if not DYNAMIC.search(line) or line.lstrip().startswith("#"):
                continue
            if "import_module(" in line:
                m = re.search(r"import_module\(\s*f?[\"']([^\"']+)[\"']", line)
                if m:  # f"case_families.{fam}" -> case_families/*.py; f"{family}_callbacks" -> *_callbacks.py
                    pattern = m.group(1).replace("{__name__}.", "")
                    pattern = re.sub(r"\{[^}]*\}", "*", pattern).replace(".", "/")
                    hits = [p.relative_to(root).as_posix() for d in dict.fromkeys([here] + search)
                            for p in (root / d).glob(pattern + ".py")]
                    if hits:
                        todo += hits
                        continue
                dirs.add(here + "/")
            elif "__import__(" in line:
                m = re.search(r"__import__\(\s*[\"']([\w.]+)[\"']", line)
                if m:
                    todo += resolve(m.group(1), here)
                else:
                    dirs.add(here + "/")
            elif not PY_LITERAL.search(line):  # run_path(VAR): fine if VAR is bound to a "x.py" literal here
                m = re.search(r"run_path\(\s*(?:str\(\s*)?([A-Za-z_]\w*)\s*\)", line)
                if not (m and re.search(rf"^\s*{m.group(1)}\s*=.*\.py[\"']", text, re.M)):
                    dirs.add(here + "/")
    return files, dirs


def under(path, roots):
    return any(path.startswith(r) if r.endswith("/") else path == r for r in roots)


def git(root, *args, check=True):
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and proc.returncode:
        raise SystemExit(f"affected: git {' '.join(args)} failed: {proc.stderr.strip()[:300]}")
    return proc.stdout


def changed_files(root, rev, worktree=True):
    """(merge base of REV and HEAD, sorted changed paths). Renames count as delete + add."""
    base = git(root, "merge-base", rev, "HEAD").strip()
    names = set(git(root, "diff", "--name-only", "--no-renames", base, "HEAD").split("\n"))
    if worktree:
        names |= set(git(root, "diff", "--name-only", "--no-renames", "HEAD").split("\n"))
        names |= set(git(root, "ls-files", "--others", "--exclude-standard").split("\n"))
    return base, sorted(n for n in names if n)


def old_text(root, base, path):
    proc = subprocess.run(["git", "show", f"{base}:{path}"], cwd=root, capture_output=True)
    return proc.stdout.decode("utf-8", "replace") if proc.returncode == 0 else None


def new_text(root, path, worktree=True):
    if worktree:
        p = Path(root) / path
        return p.read_text(errors="replace") if p.is_file() else None
    return old_text(root, "HEAD", path)


# ---------------------------------------------------------------- includes

def include_index(root, worktree=True, cache_path=None):
    """{path: [include strings]} for every tracked (and, in worktree mode, untracked) C-like file."""
    root = Path(root)
    cache_file = root / (cache_path or CACHE)
    try:
        cache = json.loads(cache_file.read_text())
    except (OSError, ValueError):
        cache = {}
    dirty = set()
    if worktree:
        dirty = set(git(root, "diff", "--name-only", "HEAD").split()) | set(
            git(root, "ls-files", "--others", "--exclude-standard").split())
    index, fresh = {}, {}
    pattern = [f"*{ext}" for ext in C_LIKE]
    listing = git(root, "ls-files", "-s", "--", *pattern) if worktree else git(root, "ls-tree", "-r", "HEAD")
    for line in listing.splitlines():
        meta, path = line.split("\t", 1)
        if not path.endswith(C_LIKE):
            continue
        blob = meta.split()[1] if worktree else meta.split()[2]
        if path in dirty:
            continue
        if blob not in cache and worktree:
            p = root / path
            cache[blob] = INCLUDE.findall(p.read_text(errors="replace") if p.is_file() else "")
        index[path] = blob
    missing = sorted({b for b in index.values() if b not in cache})
    if missing:  # committed-tree mode: read the blobs in one git process
        out = subprocess.run(["git", "cat-file", "--batch"], cwd=root, input="\n".join(missing).encode() + b"\n",
                             capture_output=True, check=True).stdout
        pos = 0
        for blob in missing:
            header_end = out.index(b"\n", pos)
            size = int(out[pos:header_end].split()[2])
            cache[blob] = INCLUDE.findall(out[header_end + 1:header_end + 1 + size].decode("utf-8", "replace"))
            pos = header_end + 1 + size + 1
    for path, blob in list(index.items()):
        fresh[blob] = index[path] = cache[blob]
    for path in dirty:
        p = root / path
        if path.endswith(C_LIKE) and p.is_file():
            index[path] = INCLUDE.findall(p.read_text(errors="replace"))
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(fresh))
    except OSError:
        pass
    return index


def include_matches(header, includer, string):
    """Can `#include STRING` in INCLUDER resolve to HEADER? Errs towards yes."""
    norm = posixpath.normpath(string)
    if norm.startswith(".."):
        if header == posixpath.normpath(posixpath.join(posixpath.dirname(includer), string)):
            return True
        while norm.startswith("../"):
            norm = norm[3:]
    return header == norm or header.endswith("/" + norm)


def includers(changed, index):
    """{file: changed file it (transitively) includes} for every file reaching a changed C-like file."""
    by_base = defaultdict(list)
    for includer, strings in index.items():
        for s in strings:
            by_base[posixpath.basename(s)].append((includer, s))
    reached, todo = {}, [p for p in changed if p.endswith(C_LIKE)]
    origin = {p: p for p in todo}
    while todo:
        h = todo.pop()
        for includer, s in by_base.get(posixpath.basename(h), ()):
            if includer in origin or not include_matches(h, includer, s):
                continue
            origin[includer] = origin[h]
            reached[includer] = origin[h]
            todo.append(includer)
    return reached


# ---------------------------------------------------------------- fixtures

def targets_span(text):
    lines = text.splitlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.startswith("TARGETS = {"))
        end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("}"))
    except StopIteration:
        return None
    return start + 1, end + 1  # 1-based, both inclusive of the dict's braces


# Keys are written with either quote style (most of catalog.py uses single quotes).
TARGET_LINE = re.compile(r'''^\s*(["'])([^"']+)\1:\s*\(''')


def catalog_names(root, base, worktree=True):
    """Names of TARGETS entries changed in catalog.py, or None if anything else in it changed."""
    args = ["diff", "-U0", "--no-renames", base] + ([] if worktree else ["HEAD"]) + ["--", CATALOG]
    diff = git(root, *args)
    old, new = old_text(root, base, CATALOG), new_text(root, CATALOG, worktree)
    if old is None or new is None:
        return None
    spans = {"-": targets_span(old), "+": targets_span(new)}
    if None in spans.values():
        return None
    names, line = set(), {"-": 0, "+": 0}
    for row in diff.splitlines():
        m = re.match(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", row)
        if m:
            line = {"-": int(m.group(1)), "+": int(m.group(2))}
            continue
        if not row or row[0] not in "+-" or row.startswith(("+++", "---")):
            continue
        side, body = row[0], row[1:]
        n = line[side]
        line[side] += 1
        if not body.strip() or body.strip().startswith("#"):
            continue
        lo, hi = spans[side]
        hit = TARGET_LINE.match(body)
        if not (lo < n < hi and hit):
            return None
        names.add(hit.group(2))
    return names


IMPORT = r"(?:^|\n)[ \t]*(?:from[ \t]+(?:case_families\.)?{0}\b|import[ \t]+(?:case_families\.)?{0}\b|from[ \t]+case_families[ \t]+import[^\n]*\b{0}\b|from[ \t]+\.[ \t]+import[^\n]*\b{0}\b|from[ \t]+\.{0}\b)"


def family_closure(root, stem, families, code_files):
    """Families affected by case_families/STEM.py, or None if the module is used outside family code."""
    found = {stem} if stem in families else set()
    todo, seen = [stem], {stem}
    while todo:
        mod = todo.pop()
        pat = re.compile(IMPORT.format(re.escape(mod)))
        for path, text in code_files.items():
            if not pat.search(text):
                continue
            if path.startswith(FAMILY_DIR):
                other = Path(path).stem
                if other not in seen:
                    seen.add(other)
                    todo.append(other)
                    if other in families:
                        found.add(other)
            elif path.endswith(f"/{mod}.py"):
                continue
            else:
                return None
    return found or None


# ---------------------------------------------------------------- selection

def script_of(job):
    if "script" in job:
        return job["script"]
    argv = job["argv"](job["target"], job["source"], "RECEIPT")
    return str(next(a for a in argv if str(a).endswith(".py")))


def fn_name(key):
    return key.split("::", 1)[-1].split("@")[0]


def select(root, base, changed, jobs, board_only=(), worktree=True, index=None, families=None):
    """Return dict(selected={key: [reasons]}, groups={reason: [keys]}, ignored=[paths], notes=[...])."""
    root = Path(root)
    rows = [dict(job, script=script_of(job)) for job in jobs]
    rows = [dict(r, script_dir=posixpath.dirname(r["script"])) for r in rows]
    rows += [dict(r, script=None, script_dir=None) for r in board_only]
    groups = defaultdict(set)
    notes = []
    ignored = []
    by_source = defaultdict(list)
    for r in rows:
        by_source[str(r["source"])].append(r["key"])
    all_keys = {r["key"] for r in rows}
    roots_of = {d: verifier_roots(d) for d in {r["script_dir"] for r in rows if r["script_dir"]}}
    closure_of = {}

    def loads(row, path):
        if not path.endswith(".py"):  # data, assembly stubs, case tables: by directory
            return under(path, roots_of[row["script_dir"]])
        if row["script"] not in closure_of:
            closure_of[row["script"]] = python_closure(root, row["script"])
        files, dirs = closure_of[row["script"]]
        return path in files or any(path.startswith(d) for d in dirs)

    def bodies_of_root(path):
        owners_by_script = {}
        for r in rows:
            if r["script"]:
                if r["script"] not in owners_by_script:
                    owners_by_script[r["script"]] = loads(r, path)
                if owners_by_script[r["script"]]:
                    yield r["key"]

    if families is None:
        try:
            families = {k: v[3] for k, v in runpy.run_path(str(root / CATALOG))["TARGETS"].items()}
        except Exception as error:  # a broken catalog is a verifier change; the rule below covers it
            families = {}
            notes.append(f"catalog.py did not load ({error!r}); family narrowing off")
    family_set = set(families.values())
    code_files = None
    if index is None:
        index = include_index(root, worktree) if any(p.endswith(C_LIKE) for p in changed) else {}
    reached = includers(changed, index)
    for path, header in reached.items():
        for key in by_source.get(path, ()):
            groups[f"header {header}"].add(key)
    catalog = None

    for path in changed:
        hit = False
        if path in by_source:
            groups[f"source {path}"].update(by_source[path])
            hit = True
        if path.endswith(C_LIKE) and path not in by_source and includers([path], index):
            hit = True  # its includers are selected (they may be changed sources themselves)
        if path in GLOBAL:
            groups[f"global {path}"].update(r["key"] for r in rows)
            continue
        if path == LEDGER:
            old = json.loads(old_text(root, base, LEDGER) or '{"entries": {}}')["entries"]
            new = json.loads(new_text(root, LEDGER, worktree) or '{"entries": {}}')["entries"]
            keys = {k for k in new if old.get(k) != new[k]}
            groups["ledger entry added or changed"].update(keys & all_keys)
            continue
        name = posixpath.basename(path)
        if path.endswith(".md") or name.startswith("test_") or "/__pycache__/" in path:
            if not hit:
                ignored.append(path)
            continue
        if path in by_source:
            continue  # a ledger source is graded as a candidate, not run as verifier code
        owners = set(bodies_of_root(path))
        if not owners:
            if not hit:
                ignored.append(path)
            continue
        stem = posixpath.splitext(name)[0]
        parent = posixpath.basename(posixpath.dirname(path))
        if parent in PER_BODY_PACKAGES and name.endswith(".py") and stem != "__init__":
            keys = [r["key"] for r in rows if r["key"] in owners and stem in (r.get("target"), fn_name(r["key"]))]
            if keys:
                groups[f"case-file {path}"].update(keys)
                continue
            notes.append(f"{path}: no body is named {stem}; treated as verifier code")
        elif parent.endswith("_cases") and name.endswith(".json"):
            keys = [r["key"] for r in rows if r["key"] in owners and stem in (r.get("target"), fn_name(r["key"]))]
            if keys:
                groups[f"case-file {path}"].update(keys)
                continue
            notes.append(f"{path}: no body is named {stem}; treated as verifier code")
        elif path.startswith(FAMILY_DIR) and name.endswith(".py") and stem != "__init__":
            if code_files is None:
                code_files = {}
                for p in git(root, "ls-files", "tools", "oracle").split("\n"):
                    q = root / p
                    if p.endswith(".py") and not posixpath.basename(p).startswith("test_") and q.is_file():
                        code_files[p] = q.read_text(errors="replace")
            fams = family_closure(root, stem, family_set, code_files)
            if fams:
                keys = [r["key"] for r in rows if r["key"] in owners and families.get(r.get("target")) in fams]
                groups[f"family {stem} -> {','.join(sorted(fams))}"].update(keys)
                if not keys:
                    notes.append(f"{path}: family {sorted(fams)} has no ledger body")
                continue
            notes.append(f"{path}: imported outside case_families or not a family; treated as verifier code")
        elif path == CATALOG:
            if catalog is None:
                catalog = catalog_names(root, base, worktree)
            if catalog is not None:
                keys = [r["key"] for r in rows if r["key"] in owners and r.get("target") in catalog]
                groups["catalog TARGETS " + ",".join(sorted(catalog))[:120]].update(keys)
                if not keys:
                    notes.append(f"catalog.py: changed TARGETS keys {sorted(catalog)} have no ledger body")
                continue
            notes.append("catalog.py: lines outside TARGETS entries changed; treated as verifier code")
        scripts = sorted({posixpath.basename(r["script"]) for r in rows if r["key"] in owners})
        groups[f"verifier code {path} ({', '.join(scripts)})"].update(owners)

    selected = defaultdict(list)
    for reason, keys in groups.items():
        for key in keys:
            selected[key].append(reason)
    return dict(base=base, changed=list(changed), selected=dict(selected),
                groups={k: sorted(v) for k, v in groups.items()}, ignored=ignored, notes=notes)


def summary(result, limit=6):
    lines = [f"--since {result['base'][:10]}: {len(result['changed'])} changed file(s), "
             f"{len(result['selected'])} bod{'y' if len(result['selected']) == 1 else 'ies'} selected"]
    groups = dict(result["groups"])
    sources = [k for k in groups if k.startswith("source ")]
    if len(sources) > 8:  # one line for many changed sources
        keys = sorted({key for k in sources for key in groups.pop(k)})
        groups[f"source ({len(sources)} changed ledger sources)"] = keys
    for reason, keys in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        shown = ", ".join(keys[:limit]) + (", ..." if len(keys) > limit else "")
        lines.append(f"  {len(keys):5d}  {reason}: {shown}")
    if result["ignored"]:
        ig = result["ignored"]
        lines.append(f"  no body depends on {len(ig)} changed file(s): {', '.join(ig[:limit])}" + (", ..." if len(ig) > limit else ""))
    for note in result["notes"]:
        lines.append(f"  note: {note}")
    return "\n".join(lines)
