#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Do the btdm_flash ledger C's ROM-table calls land in slots btdm_flash_rom_tables.c fills?

In flash-only images r_ip_funcs_p / r_modules_funcs_p / r_plf_funcs_p are NULL until the
constructor shim targets/esp32c3/baseline/main/btdm_flash_rom_tables.c (gen-btdm-flash-tables.py) points them at
tables of the flash archive's functions. A btdm_flash ledger source that calls through a
(table, byte offset) the shim leaves empty jumps to NULL on that path, which nothing but a board
run would show. graded_built_audit.py --static flash runs this over every compiled btdm_flash
ledger source (rulings #1307, #1309; evidence/ledger-truth-04/empty-slot.md).

Each source is preprocessed (gcc -E with the build's include dirs and flash defines; raw text,
counted as a fallback, when that fails) so macros expand. Every table reference is found and its
index const-evaluated by a whitelisted parser (literals, u/U/l/L suffixes, arithmetic, shifts,
bitwise and logical operators, ?:, sizeof(void *) = 4, integer casts, the unit's enumerators and
const integers; never eval()). Reference forms:

  direct   r_X_funcs_p[INDEX]
  cast     ((void *volatile *)r_X_funcs_p)[INDEX], load_table(&r_X_funcs_p)[INDEX]
  byte     (const uint8_t *)r_X_funcs_p + OFFSET
  alias    NAME[INDEX] after NAME = r_X_funcs_p (through casts, *, &, a loader call)
  helper   a call of a file-local function whose body indexes a table (or a table parameter) by
           its parameters, e.g. adv_entry(&r_ip_funcs_p, 612) or plf_entry(47): each call site
           is a reference with the arguments substituted
  accessor NAME()[INDEX] where NAME(void) returns the table
  opaque   any other use of a table name (passed to an unrecognised function, compared, ...)

Findings:
  empty_slot      (failing) a constant (table, offset) absent from the shim and not allowlisted
  unresolved_new  (failing) a reference with no constant index (or an opaque use) that the pinned
                  baseline (empty_slot_baseline.json) does not list, or more of one than it counts
  slot_allowlist  (failing) an allowlist entry without a written reason, or matching nothing
  shim_map        (failing) a slot the shim and verify_btdm_flash's IP/MOD/PLF_MAP both set to
                  different functions, not in slot_target_allowlist.json "shim_map" (#1462)
  slot_target     (failing) a filled constant slot whose function the FLASH retail body of the same
                  name neither calls (directly or through a split), takes the address of, nor inlines
                  as a trivial getter, not in slot_target_allowlist.json "slot_target" (#1413)
  shim_map_allowlist / slot_target_allowlist (failing) an entry without a reason, or stale
  slot_target_archive (failing) libbtdm_app_flash.a is not the pinned archive; without one (no
                  IDF_PATH) the slot-target half is skipped with a note
(fixtures/ledger-truth-04/slot-target.md.)
A store into a slot (`r_X[i] = f`) is not a call and is only counted.

    python3 -B tools/rom_table_slots.py [--json OUT]       (the same check, standalone)
"""
import bisect
import collections
import concurrent.futures
import itertools
import json
import operator
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
TABLES = ("r_ip_funcs_p", "r_modules_funcs_p", "r_plf_funcs_p")
TABLE = r"\b(r_(?:ip|modules|plf)_funcs_p)\b"
SLOT_BASELINE = Path(__file__).resolve().parent / "empty_slot_baseline.json"
SLOT_ALLOWLIST = Path(__file__).resolve().parent / "empty_slot_allowlist.json"
TARGET_ALLOWLIST = Path(__file__).resolve().parent / "slot_target_allowlist.json"
WAVE59 = Path(__file__).resolve().parent / "rv32-capacity" / "wave59_callbacks.py"
ARCHIVE_PINS = Path(__file__).resolve().parent / "c3-radio-archives.sha256"
FLASH_ARCHIVE = "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app_flash.a"
MAP_TABLES = {"IP_MAP": "r_ip_funcs_p", "MOD_MAP": "r_modules_funcs_p", "PLF_MAP": "r_plf_funcs_p"}
SLOT_FAILING = ("empty_slot", "unresolved_new", "slot_allowlist", "shim_map", "shim_map_allowlist",
                "slot_target", "slot_target_allowlist", "slot_target_archive")
CPP_INCLUDES = ("targets/esp32c3/baseline/main/rate_helpers", "targets/esp32c3/baseline/main")
CPP_DEFINES = ("C3_BTDM_FLASH_ONLY", "CONFIG_BT_ENABLED=1", "CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=1",
               "CONFIG_IDF_TARGET_ESP32C3=1")
KEYWORDS = {"if", "while", "for", "switch", "return", "sizeof", "do", "else", "case"}


# ---------------------------------------------------------------- constant expressions

class NotConstant(Exception):
    pass


_TOKEN = re.compile(r"\s*(?:(0[xX][0-9a-fA-F]+|\d+)[uUlL]*|([A-Za-z_]\w*)|"
                    r"(<<|>>|<=|>=|==|!=|&&|\|\||[-+*/%()?:<>&|^~!]))")
_BINARY = {  # C precedence, higher binds tighter
    "||": 1, "&&": 2, "|": 3, "^": 4, "&": 5, "==": 6, "!=": 6, "<": 7, ">": 7, "<=": 7, ">=": 7,
    "<<": 8, ">>": 8, "+": 9, "-": 9, "*": 10, "/": 10, "%": 10}
_OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "<<": operator.lshift,
        ">>": operator.rshift, "&": operator.and_, "|": operator.or_, "^": operator.xor,
        "==": operator.eq, "!=": operator.ne, "<": operator.lt, ">": operator.gt, "<=": operator.le,
        ">=": operator.ge, "&&": lambda a, b: bool(a and b), "||": lambda a, b: bool(a or b)}
_INT_TYPE = r"(?:unsigned(?:\s+int|\s+long)?|signed|int|long|size_t|uintptr_t|u?int(?:8|16|32)_t)"


def const_eval(text, names=None):
    """Value of a C integer constant expression; raises NotConstant for anything outside the
    whitelist: literals (u/U/l/L suffixes), + - * / % << >> & | ^ ~ ! comparisons && || ?:,
    parentheses, sizeof of a pointer or 32-bit integer type (4), casts to an integer type, and
    identifiers in `names` (the unit's enumerators and const integers). A recursive-descent parser
    over those tokens; nothing is passed to eval()."""
    text = re.sub(r"\bsizeof\s*\(\s*(?:const\s+|volatile\s+)*[\w\s]*\*[\s*]*(?:const\s*|volatile\s*)*\)", " 4 ", text)
    text = re.sub(r"\bsizeof\s*\(\s*(?:unsigned\s+int|unsigned|int|u?int32_t|uintptr_t|size_t)\s*\)", " 4 ", text)
    text = re.sub(rf"\(\s*(?:const\s+)?{_INT_TYPE}\s*\)", " ", text)
    tokens, pos = [], 0
    while text[pos:].strip():
        m = _TOKEN.match(text, pos)
        if not m:
            raise NotConstant(text)
        if m[2]:
            if m[2] not in (names or {}):
                raise NotConstant(text)
            tokens.append(names[m[2]])
        else:
            tokens.append(int(m[1], 0) if m[1] else m[3])
        pos = m.end()
    tokens.append(None)
    at = [0]

    def peek():
        return tokens[at[0]]

    def take(want=None):
        tok = tokens[at[0]]
        if tok is None or (want is not None and tok != want):
            raise NotConstant(text)
        at[0] += 1
        return tok

    def unary():
        tok = take()
        if isinstance(tok, int):
            return tok
        if tok == "(":
            value = ternary()
            take(")")
            return value
        if tok in ("-", "+", "~", "!"):
            v = unary()
            return {"-": -v, "+": v, "~": ~v, "!": int(not v)}[tok]
        raise NotConstant(text)

    def binary(level):
        left = unary()
        while isinstance(peek(), str) and _BINARY.get(peek(), 0) >= level:
            op = take()
            right = binary(_BINARY[op] + 1)
            if op in ("/", "%"):
                if right == 0:
                    raise NotConstant(text)
                q = abs(left) // abs(right) * (1 if (left < 0) == (right < 0) else -1)  # C truncation
                left = q if op == "/" else left - q * right
            elif op in ("<<", ">>") and not 0 <= right < 64:
                raise NotConstant(text)
            else:
                left = int(_OPS[op](left, right))
        return left

    def ternary():
        cond = binary(1)
        if peek() == "?":
            take()
            yes = ternary()
            take(":")
            no = ternary()
            return yes if cond else no
        return cond

    value = ternary()
    if peek() is not None:
        raise NotConstant(text)
    return value


def index_values(index, names=None, candidates=None):
    """[(arm, value or None)]: one constant value; for `cond ? A : B` whose condition is not
    constant but whose arms are, both arms ('then', 'else'); for an index naming one local
    variable that the unit only ever assigns constants (candidates), each value ('NAME=V');
    else [(None, None)]."""
    try:
        return [(None, const_eval(index, names))]
    except (NotConstant, RecursionError):
        pass
    unknown = {t for t in re.findall(r"\b[A-Za-z_]\w*\b", index) if t not in (names or {})}
    unknown -= {"sizeof", "void", "const", "volatile", "unsigned", "int", "char", "u", "U"}
    if len(unknown) == 1 and next(iter(unknown)) in (candidates or {}):
        var = next(iter(unknown))
        try:
            return [(f"{var}={v}", const_eval(index, {**(names or {}), var: v}))
                    for v in sorted(set(candidates[var]))]
        except (NotConstant, RecursionError):
            pass
    depth, question = 0, None
    for i, c in enumerate(index):
        depth += 1 if c in "([" else -1 if c in ")]" else 0
        if depth == 0 and c == "?" and question is None:
            question = i
        elif depth == 0 and c == ":" and question is not None:
            try:
                return [("then", const_eval(index[question + 1:i], names)),
                        ("else", const_eval(index[i + 1:], names))]
            except (NotConstant, RecursionError):
                break
    return [(None, None)]


def named_constants(text):
    """{name: value} for the enumerators and const integer objects of a unit whose initialisers
    are constant. A name defined twice with different values (two functions' enums) is left out."""
    values, clash = {}, set()

    def define(name, expr):
        try:
            value = const_eval(expr, {k: v for k, v in values.items() if k not in clash})
        except (NotConstant, RecursionError):
            clash.add(name)
            return None
        if name in values and values[name] != value:
            clash.add(name)
        values[name] = value
        return value
    for body in re.findall(r"\benum\b\s*\w*\s*\{([^{}]*)\}", text):
        nxt = 0
        for item in body.split(","):
            m = re.match(r"\s*([A-Za-z_]\w*)\s*(?:=(.*))?$", item, re.S)
            if m:
                value = define(m[1], m[2] if m[2] is not None else str(nxt))
                nxt = value + 1 if value is not None else nxt
    for name, expr in re.findall(rf"\bconst\s+{_INT_TYPE}\s+(\w+)\s*=\s*([^;,{{}}]+);", text):
        define(name, expr)
    return {k: v for k, v in values.items() if k not in clash}


def constant_variables(text, names):
    """{variable: [values]} for names whose every assignment and initialiser in the unit is a
    constant, that are never updated in place (+=, ++, ...) and never have their address taken."""
    values, bad = collections.defaultdict(list), set()
    for m in re.finditer(r"(?<![\w.>])([A-Za-z_]\w*)\s*=(?!=)\s*([^;,{}]+)[;,]", text):
        try:
            values[m[1]].append(const_eval(m[2], names))
        except (NotConstant, RecursionError):
            bad.add(m[1])
    for m in re.finditer(r"(?<![\w.>])([A-Za-z_]\w*)\s*(?:[-+*/%&|^]|<<|>>)=|(?:\+\+|--)\s*([A-Za-z_]\w*)|"
                         r"([A-Za-z_]\w*)\s*(?:\+\+|--)|&\s*([A-Za-z_]\w*)", text):
        bad.add(m[1] or m[2] or m[3] or m[4])
    return {k: v for k, v in values.items() if k not in bad and k not in names}


# ---------------------------------------------------------------- C text

_LEXEMES = re.compile(r"""/\*.*?(?:\*/|\Z)|//[^\n]*|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?""", re.S)


def strip_c(text):
    """Comments and string/char literal contents blanked; length and newlines kept."""
    def blank(m):
        t = m[0]
        if t[0] in "\"'":
            return t[0] + re.sub(r"[^\n]", " ", t[1:-1]) + t[-1] if len(t) > 1 else t
        return re.sub(r"[^\n]", " ", t)
    return _LEXEMES.sub(blank, text)


def _blank_directives(text):
    """Raw-text mode: blank preprocessor lines other than #define (whose bodies may hold table
    references), with their continuations."""
    out, skip = [], False
    for line in text.split("\n"):
        if not skip and re.match(r"\s*#", line) and not re.match(r"\s*#\s*define\b", line):
            skip = True
        out.append(" " * len(line) if skip else line)
        skip = skip and line.rstrip().endswith("\\")
    return "\n".join(out)


def _balanced(text, start, close):
    """(text from `start` to the first `close` character at bracket depth 0, its index), or
    (None, index) when a bracket closes first."""
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if depth == 0 and c in close:
            return text[start:i], i
        if c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0:
                return None, i
            depth -= 1
    return None, len(text)


def _split_args(text):
    out, depth, start = [], 0, 0
    for i, c in enumerate(text):
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 0:
            out.append(text[start:i])
            start = i + 1
    out.append(text[start:])
    return [a.strip() for a in out] if text.strip() else []


# A table expression: the token through casts, *, & and parentheses, or passed by address to a
# loader: `r_X`, `(void **)r_X`, `*(void **volatile *)&r_X`, `load_table(&r_X)`.
def _table_expr(token):
    return re.compile(r"(?:[\s*&(]|\([\w\s*]+\))*(?:\w+\s*\(\s*&?\s*)?" + token + r"[\s)]*")


def _functions(text):
    """[(name, [param names], body start, body end, definition start)] for function definitions."""
    out = []
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", text):
        if m[1] in KEYWORDS:
            continue
        params, close = _balanced(text, m.end(), ")")
        if params is None or close >= len(text):
            continue
        brace = re.match(r"\s*\{", text[close + 1:])
        if not brace:
            continue
        start = close + 1 + brace.end()
        _, end = _balanced(text, start, "}")
        names = []
        for p in _split_args(params):
            name = re.search(r"(\w+)\s*(?:\[[^\]]*\])?\s*$", p)
            names.append(name[1] if name and p not in ("void", "...") else None)
        out.append((m[1], [n for n in names if n] if names != [None] else [], start, end, m.start()))
    return out


_BYTE_CAST = re.compile(r"\(\s*(?:const\s+|volatile\s+)*(?:unsigned\s+char|signed\s+char|char|u?int8_t|uintptr_t)"
                        r"[\s*]*(?:const\s*|volatile\s*)*\)\s*$")


def table_refs_in(text, token=TABLE, resolve=None):
    """[(offset, table, index text, form)] and the set of consumed token offsets, for references
    through `token` (a pattern whose group 1 names a table; resolve maps it to the table)."""
    resolve = resolve or (lambda name: name)
    refs, used = [], set()
    for m in re.finditer(token + r"((?:\s*\))*)\s*\[", text):
        index, end = _balanced(text, m.end(), "]")
        if index is None:
            continue
        form = "accessor" if "(" in m[1] else "cast" if ")" in m[2] else "direct"
        if form == "cast" and _BYTE_CAST.search(text, max(0, m.start() - 80), m.start()):
            continue  # ((uint8_t *)r_X)[i] indexes bytes, not slots
        if re.match(r"\s*=[^=]", text[end + 1:]):
            form = "store"
        refs.append((m.start(), resolve(m[1]), index, form))
        used.add(m.start())
    for m in re.finditer(r"\(\s*(?:const\s+|volatile\s+)*(?:unsigned\s+char|signed\s+char|char|u?int8_t|uintptr_t)"
                         r"[\s*]*(?:const\s*|volatile\s*)*\)\s*" + token + r"\s*\+", text):
        index, _ = _balanced(text, m.end(), "),;")
        if index is not None:
            refs.append((m.start(1), resolve(m[1]), index, "byte"))
            used.add(m.start(1))
    # Local aliases, scoped from each assignment to the name's next assignment.
    expr = _table_expr(token)
    spans = collections.defaultdict(list)
    for m in re.finditer(r"(?<![\w.>])(\w+)\s*=(?!=)([^;{}]*);", text):
        if re.fullmatch(token, m[1]):
            continue
        alias = expr.fullmatch(m[2])
        spans[m[1]].append((m.start(), resolve(alias[1]) if alias else None))
        if alias:
            used.add(m.start(2) + alias.start(1))
    for name, assigned in spans.items():
        if not any(t for _, t in assigned):
            continue
        starts = [a for a, _ in assigned]
        for m in re.finditer(rf"(?<![\w.>]){re.escape(name)}((?:\s*\))*)\s*\[", text):
            k = bisect.bisect_right(starts, m.start()) - 1
            if k < 0 or assigned[k][1] is None:
                continue
            index, end = _balanced(text, m.end(), "]")
            if index is None:
                continue
            form = "store" if re.match(r"\s*=[^=]", text[end + 1:]) else f"alias {name}"
            refs.append((m.start(), assigned[k][1], index, form))
    return sorted(refs), used


def unit_refs(text):
    """References in one preprocessed, stripped unit: [(offset, table, index, form)], plus
    [(offset, statement)] for opaque uses."""
    functions = _functions(text)
    accessors = {}
    for name, params, start, end, _ in functions:
        body = re.fullmatch(r"\s*return\s+([^;]*);\s*", text[start:end])
        tbl = body and not params and _table_expr(TABLE).fullmatch(body[1])
        if tbl:
            accessors[name] = tbl[1]
    token = TABLE if not accessors else \
        r"(\b(?:r_(?:ip|modules|plf)_funcs_p\b|(?:" + "|".join(map(re.escape, accessors)) + r")\s*\(\s*\)))"
    resolve = lambda t: accessors.get(t.split("(")[0].strip(), t)  # noqa: E731
    refs, used = table_refs_in(text, token, resolve)
    for name, params, start, end, _ in functions:
        if name in accessors:
            used.update(m.start() + start for m in re.finditer(TABLE, text[start:end]))
    # Helpers: a function whose body references a table (or one of its parameters used as a table)
    # with an index that names a parameter. Each call site becomes a reference; the body's own
    # reference is replaced by them.
    names = named_constants(text)
    out, drop = [], set()
    for name, params, start, end, defined in functions:
        if not params or name in accessors:
            continue
        body = text[start:end]
        ptoken = r"(\b(?:r_(?:ip|modules|plf)_funcs_p\b|" + "|".join(map(re.escape, params)) + r"\b" + \
            ("|(?:" + "|".join(map(re.escape, accessors)) + r")\s*\(\s*\)" if accessors else "") + "))"
        prefs, _ = table_refs_in(body, ptoken, resolve)
        mine = [r for r in prefs if r[1] in params or re.search(r"\b(" + "|".join(params) + r")\b", r[2])]
        if not mine:
            continue
        calls = declarations = 0
        for call in re.finditer(rf"(?<![\w.>]){re.escape(name)}\s*\(", text):
            before = re.search(r"(\w+)[\s*]*$", text[max(0, call.start() - 40):call.start()])
            if call.start() == defined or (before and before[1] not in KEYWORDS):
                declarations += 1  # the definition, or a prototype (`void *entry(`)
                continue
            args_text, _ = _balanced(text, call.end(), ")")
            if args_text is None:
                continue
            args = _split_args(args_text)
            if len(args) != len(params):
                continue
            binding = dict(zip(params, args))
            calls += 1
            for _, table, index, form in mine:
                if table in params:
                    t = _table_expr(token).fullmatch(binding[table])
                    if not t:
                        continue  # a table parameter bound to something else: not a table call
                    table = resolve(t[1])
                sub = re.sub(r"\b(" + "|".join(map(re.escape, params)) + r")\b",
                             lambda p: f"({binding[p[1]]})", index)
                out.append((call.start(), table, sub, "byte" if form == "byte" else
                            "store" if form == "store" else f"helper {name}"))
            for t in re.finditer(TABLE, args_text):
                used.add(call.end() + t.start())
        # The body's own references give way to the call sites only when every use is a direct
        # call; an unused helper, or one whose address is taken, keeps them (unresolved).
        uses = len(re.findall(rf"(?<![\w.>]){re.escape(name)}\b", text))
        if calls and uses == calls + declarations:
            drop.update((start + r[0]) for r in mine)
    refs = [r for r in refs if r[0] not in drop] + out
    used.update(r[0] for r in refs)
    opaque = []
    for m in re.finditer(TABLE, text):
        if m.start() in used:
            continue
        if re.match(r"\s*[!=]=", text[m.end():]) or re.search(r"(?:[!=]=|!)\s*$", text[max(0, m.start() - 8):m.start()]):
            continue  # a NULL check, not a call
        stmt_start = max(text.rfind(c, 0, m.start()) for c in ";{}") + 1
        stmt_end = min((i for i in (text.find(c, m.end()) for c in ";{}") if i >= 0), default=len(text))
        statement = re.sub(r'"[\s"]*"', '""', " ".join(text[stmt_start:stmt_end].split()))
        if re.match(r"extern\b", statement) or re.fullmatch(r"[\w\s*]*\b" + m[1], statement):
            continue  # a declaration
        opaque.append((m.start(), m[1], statement))
    return sorted(refs), opaque


# ---------------------------------------------------------------- preprocessing

def _compiler():
    prefix = os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-")
    for name in (prefix + "gcc", "gcc", "cc", "clang"):
        path = shutil.which(name)
        if path:
            return path
    return None


_PP_CACHE = {}


def _preprocess(paths, root, compiler):
    """{path: [(file, line, text)]} for each input that preprocessed; gcc -E takes several inputs
    and preprocesses each as its own translation unit, in order. Only the unit's own lines and repo
    headers are kept."""
    if not paths or compiler is None:
        return {}
    cmd = [compiler, "-E", *(f"-I{root / d}" for d in CPP_INCLUDES), *(f"-D{d}" for d in CPP_DEFINES), *paths]
    proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, errors="replace")
    if proc.returncode != 0:
        if len(paths) == 1:
            return {}
        out = {}
        for p in paths:
            out.update(_preprocess([p], root, compiler))
        return out
    out, current, k, where, line = {}, None, 0, None, 0
    for raw in proc.stdout.split("\n"):
        mark = re.match(r'#\s*(\d+)\s+"((?:[^"\\]|\\.)*)"(.*)', raw)
        if mark:
            where, line = mark[2], int(mark[1])
            flags = mark[3].split()
            if k < len(paths) and where == paths[k] and "1" not in flags and "2" not in flags:
                current = paths[k]
                out[current] = []
                k += 1
            continue
        if current is not None and (where == current or where.startswith(str(root) + os.sep)):
            out[current].append((where, line, raw))
        line += 1
    return out


def _mentions_table(path, root, seen=None):
    """Can preprocessing `path` yield a table reference: does it, or a repo header it includes
    (recursively), name a table? Files that cannot are not preprocessed (speed)."""
    seen = set() if seen is None else seen
    if path in seen or not path.is_file():
        return False
    seen.add(path)
    text = path.read_text(errors="replace")
    if re.search(TABLE, text):
        return True
    return any(_mentions_table(base / name, root, seen)
               for name in re.findall(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', text, re.M)
               for base in (path.parent, *(root / d for d in CPP_INCLUDES)))


def table_refs(sources, root=ROOT, override=None, jobs=None, compiler="auto"):
    """Every table reference in `sources` (repo-relative .c paths): dicts with source, file, line,
    table, index, form, offset (bytes; None when not constant), expression. override: {source:
    replacement text} (tests). compiler: a path, None for raw text only, or "auto".
    Returns (refs, raw-text fallbacks, compiler)."""
    override = override or {}
    compiler = _compiler() if compiler == "auto" else compiler
    sources = [s for s in sources if s in override or _mentions_table(root / s, root)]
    todo = [s for s in sources if s not in override and (s, compiler, root) not in _PP_CACHE]
    jobs = jobs or os.cpu_count() or 8
    chunks = [todo[i::jobs] for i in range(jobs) if todo[i::jobs]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        for result in pool.map(lambda c: _preprocess(c, root, compiler), chunks):
            for src, lines in result.items():
                _PP_CACHE[(src, compiler, root)] = lines
    for src in todo:
        _PP_CACHE.setdefault((src, compiler, root), None)
    texts = {s: _PP_CACHE[(s, compiler, root)] for s in sources if s not in override}
    if override:
        with tempfile.TemporaryDirectory() as tmp:
            names = {}
            for src, body in override.items():
                path = Path(tmp) / src
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body)
                names[str(path)] = src
            done = _preprocess(list(names), root, compiler)
            for path, src in names.items():
                lines = done.get(path)
                texts[src] = None if lines is None else [(src if f == path else f, n, t) for f, n, t in lines]
    refs, fallbacks = [], []
    for src in sorted(texts):
        key = (src, compiler, root)
        if src in override or key not in _REF_CACHE:
            body = override[src] if src in override else (root / src).read_text(errors="replace")
            result = _source_refs(src, texts[src], body, root)
            if src not in override:
                _REF_CACHE[key] = result
        else:
            result = _REF_CACHE[key]
        refs.extend(result[0])
        if result[1]:
            fallbacks.append(src)
    return refs, fallbacks, compiler


_REF_CACHE = {}


def _source_refs(src, lines, body, root):
    """(refs, raw-text fallback?) for one source from its preprocessed lines (None: raw text)."""
    refs = []
    fallback = lines is None
    if fallback:
        lines = [(src, n + 1, t) for n, t in enumerate(_blank_directives(strip_c(body)).split("\n"))]
    # Table names inside string literals (inline asm %hi/%lo loads) are counted, not checked.
    for lexeme in re.finditer(r'"(?:\\.|[^"\\\n])*"', re.sub(r"/\*.*?\*/|//[^\n]*", "", body, flags=re.S)):
        for m in re.finditer(TABLE, lexeme[0]):
            refs.append({"source": src, "file": src, "line": body.count("\n", 0, body.find(lexeme[0])) + 1,
                         "table": m[1], "index": None, "form": "asm_string", "offset": None,
                         "expression": f"asm string: {m[1]}", "arm": None})
    text = strip_c("\n".join(t for _, _, t in lines))
    starts = list(itertools.accumulate((len(t) + 1 for _, _, t in lines), initial=0))

    def where(at):
        file, line, _ = lines[bisect.bisect_right(starts, at) - 1]
        return (os.path.relpath(file, root) if os.path.isabs(file) else file), line
    names = named_constants(text)
    candidates = constant_variables(text, names)
    found, opaque = unit_refs(text)
    for at, table, index, form in found:
        file, line = where(at)
        index = " ".join(index.split())
        expr = f"{table} + {index}" if form == "byte" else f"{table}[{index}]" + (
            f" via {form.split()[1]}" if " " in form else "")
        for arm, value in index_values(index, names, candidates):
            offset = None if value is None else value if form == "byte" else 4 * value
            refs.append({"source": src, "file": file, "line": line, "table": table, "index": index,
                         "form": form.split()[0], "offset": offset, "expression": expr, "arm": arm})
    for at, table, statement in opaque:
        file, line = where(at)
        refs.append({"source": src, "file": file, "line": line, "table": table, "index": None,
                     "form": "opaque", "offset": None, "expression": f"opaque: {statement[:160]}", "arm": None})
    return refs, fallback


# ---------------------------------------------------------------- findings

def shim_slots(text=None):
    saved = list(sys.path)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import flash_iram_equiv
    finally:
        sys.path[:] = saved
    return flash_iram_equiv.shim_slots(text)


def _load(path, default):
    return json.loads(Path(path).read_text()) if Path(path).is_file() else default


def slot_findings(refs, slots, baseline=SLOT_BASELINE, allowlist=SLOT_ALLOWLIST):
    """{kind: [finding]}; failing kinds: empty_slot, unresolved_new, slot_allowlist."""
    allowed = _load(allowlist, {}).get("entries", [])
    base = _load(baseline, {})
    found = collections.defaultdict(list)
    used = set()
    for ref in refs:
        if ref["form"] == "store":
            found["slot_store"].append(ref)
        elif ref["form"] == "asm_string":
            found["slot_asm_string"].append(ref)
        elif ref["offset"] is None:
            found["slot_unresolved"].append(ref)
        elif (ref["table"], ref["offset"]) in slots:
            found["slot_filled"].append(ref)
        else:
            hit = [i for i, a in enumerate(allowed) if (a.get("source"), a.get("table"), a.get("offset")) ==
                   (ref["source"], ref["table"], ref["offset"]) and str(a.get("reason", "")).strip()]
            if hit:
                used.update(hit)
                found["slot_allowed"].append(ref)
            else:
                found["empty_slot"].append(dict(ref, key=ref["source"]))
    for i, a in enumerate(allowed):
        if i not in used:
            why = "no written reason" if not str(a.get("reason", "")).strip() else "matches no empty slot"
            found["slot_allowlist"].append({"key": a.get("source"), "entry": a, "why": why})
    pinned = collections.Counter({(u["source"], u["expression"]): u.get("count", 1)
                                  for u in base.get("unresolved", [])})
    seen = collections.Counter((u["source"], u["expression"]) for u in found["slot_unresolved"])
    for (src, expr), n in sorted(seen.items()):
        if n > pinned.get((src, expr), 0):
            found["unresolved_new"].append({"key": src, "source": src, "expression": expr,
                                            "count": n, "baseline": pinned.get((src, expr), 0)})
    total, limit = len(found["slot_unresolved"]), base.get("unresolved_count", 0)
    if total > limit and not found["unresolved_new"]:  # only with a baseline whose count disagrees with its list
        found["unresolved_new"].append({"key": "(total)", "source": "(total)", "expression": "(all)",
                                        "count": total, "baseline": limit})
    found["slot_notes"] = []
    if total < limit:
        found["slot_notes"].append(f"unresolved table refs {total} < baseline {limit}: lower the baseline "
                                   f"(graded_built_audit.py --static flash --write-slot-baseline)")
    return found


def baseline_document(refs):
    seen = collections.Counter((r["source"], r["expression"]) for r in refs
                               if r["form"] not in ("store", "asm_string") and r["offset"] is None)
    return {"_doc": "ROM-table references in btdm_flash ledger C whose slot graded_built_audit.py --static "
                    "flash cannot const-evaluate (tools/rom_table_slots.py; fixtures/ledger-truth-04/"
                    "empty-slot.md). The audit fails on a reference not listed here or on more of one than "
                    "its count; when the total drops it asks for this file to be regenerated with "
                    "--write-slot-baseline. Never add an entry by hand to silence a finding.",
            "unresolved_count": sum(seen.values()),
            "unresolved": [{"source": s, "expression": e, "count": n} for (s, e), n in sorted(seen.items())]}


def audit_slots(sources, shim_text=None, override=None, baseline=SLOT_BASELINE, allowlist=SLOT_ALLOWLIST,
                compiler="auto", bodies=None, maps=None, archive="auto", index=None,
                target_allowlist=TARGET_ALLOWLIST):
    """(findings, details) for the given repo-relative sources against the shim: empty slots, then
    (bodies: {source: ledger symbol}) the shim/verifier-map and slot-target checks (audit_targets)."""
    slots = shim_slots(shim_text)
    refs, fallbacks, used = table_refs(sorted(sources), override=override, compiler=compiler)
    found = slot_findings(refs, slots, baseline, allowlist)
    if bodies is not None:
        for kind, items in audit_targets(refs, slots, bodies, maps, archive, index, target_allowlist).items():
            found[kind] = items
    return found, {"refs": refs, "fallbacks": fallbacks, "compiler": used, "slots": len(slots)}


# ---------------------------------------------------------------- slot targets and verifier maps
#
# (A) shim_map (#1462): verify_btdm_flash.py fills its own ROM tables from wave59_callbacks.py
#     IP_MAP / MOD_MAP / PLF_MAP ({index: function}). A slot both the shim and the maps set must name
#     the same function, or the ledger C calling it is graded against one function and runs another
#     on the board. Differences need an entry in slot_target_allowlist.json "shim_map" with a reason.
# (B) slot_target (#1413): each constant slot the btdm_flash ledger C calls through must hold a
#     callee of the FLASH retail body of the same name (libbtdm_app_flash.a, by relocations):
#       direct   the body (not one of its splits) calls the function, or tail-calls it;
#       split    a .part/.constprop/.isra/.cold split of the body calls it, or the body calls the
#                function's own split (r_rwip_init -> r_rwip_wlcoex_set.part.0);
#       address  the body takes the function's address (a callback the C passes on);
#       inlined  the function is a trivial getter (<= 12 bytes, no calls, every relocation against one
#                data symbol) and the body references that data symbol (r_ble_ll_qa_config_get read as
#                lld_adv.o .LANCHOR0). Same member for a local anchor; the addend is not compared, so
#                any field of the anchor counts.
#     Anything else is a slot_target finding unless slot_target_allowlist.json "slot_target" lists it
#     with a reason.

_CALLS = ("R_RISCV_CALL", "R_RISCV_CALL_PLT", "R_RISCV_JAL")
_SPLIT = re.compile(r"(\.(?:constprop|isra|part|cold|lto_priv)(?:\.\d+)?)+$")


def verifier_maps(path=WAVE59):
    """{(table pointer, byte offset): function} from wave59_callbacks.py's IP/MOD/PLF_MAP, read as
    literals (the module itself is not imported)."""
    import ast
    out = {}
    for line in Path(path).read_text().splitlines():
        name = line.split(" = ", 1)[0]
        if name in MAP_TABLES:
            for index, fn in ast.literal_eval(line.split(" = ", 1)[1]).items():
                out[(MAP_TABLES[name], 4 * index)] = fn
    return out


def verifier_stubs(path=WAVE59):
    """{(table pointer, byte offset): the stub verify_btdm_flash puts there}: the slot's map name when
    wave59_callbacks.CALLBACKS has a stub for it, else "rom_slot_fallback" (its table fill,
    `ADDR_MAP.get(MAP.get(i, ""), fb)`). A named slot that falls back is graded as a call to nothing."""
    import ast
    line = next(t for t in Path(path).read_text().splitlines() if t.startswith("CALLBACKS = "))
    stubs = set(ast.literal_eval(line.split(" = ", 1)[1]))
    return {k: fn if fn in stubs else "rom_slot_fallback" for k, fn in verifier_maps(path).items()}


def _entries(path, key):
    return [e for e in _load(path, {}).get(key, []) if isinstance(e, dict)]


def _reason(entry):
    return str(entry.get("reason", "")).strip()


def shim_map_findings(slots, maps, allowlist=TARGET_ALLOWLIST):
    """{kind: [finding]}: shim_map (failing) for a slot both sides set to different functions;
    shim_map_allowed; shim_map_allowlist (failing) for an entry without a reason or that matches no
    difference (the two sides agree again, or one changed: update or drop the entry)."""
    allowed = _entries(allowlist, "shim_map")
    found = collections.defaultdict(list)
    used = set()
    both = sorted(set(slots) & set(maps))
    for table, offset in both:
        shim, mapped = slots[(table, offset)], maps[(table, offset)]
        if shim == mapped:
            continue
        item = {"key": f"{table}[{offset // 4}]", "table": table, "index": offset // 4, "offset": offset,
                "shim": shim, "map": mapped}
        hit = [i for i, a in enumerate(allowed) if (a.get("table"), a.get("index"), a.get("shim"), a.get("map")) ==
               (table, offset // 4, shim, mapped) and _reason(a)]
        if hit:
            used.update(hit)
            found["shim_map_allowed"].append(item)
        else:
            found["shim_map"].append(item)
    for i, a in enumerate(allowed):
        if i not in used:
            why = "no written reason" if not _reason(a) else "matches no shim/map difference"
            found["shim_map_allowlist"].append({"key": f"{a.get('table')}[{a.get('index')}]", "entry": a, "why": why})
    found["shim_map_both"] = both
    return found


def flash_archive():
    """The pinned libbtdm_app_flash.a: $C3_BTDM_FLASH_ARCHIVE, else under $IDF_PATH or ~/esp/esp-idf."""
    if os.environ.get("C3_BTDM_FLASH_ARCHIVE"):
        return Path(os.environ["C3_BTDM_FLASH_ARCHIVE"])
    for idf in (os.environ.get("IDF_PATH"), str(Path.home() / "esp/esp-idf")):
        if idf and (Path(idf) / FLASH_ARCHIVE).is_file():
            return Path(idf) / FLASH_ARCHIVE
    return None


def pinned_sha(name="libbtdm_app_flash.a"):
    for line in ARCHIVE_PINS.read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].endswith("/" + name):
            return parts[0]
    return None


_INDEX_CACHE = {}


def archive_index(path, readelf=None):
    """{"funcs": {(member, name): {"size", "bind", "relocs": [(type, symbol, addend)]}},
        "locals": {member: {local symbol names}}, "globals": {name: (member, name)}}
    from one `readelf -SsrW` of the archive. A relocation belongs to the function whose symbol covers
    its offset in the relocated section."""
    path = Path(path)
    key = (str(path), path.stat().st_mtime_ns)
    if key in _INDEX_CACHE:
        return _INDEX_CACHE[key]
    readelf = readelf or shutil.which(os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + "readelf") or \
        shutil.which("readelf")
    if readelf is None:
        return None
    text = subprocess.run([readelf, "-SsrW", str(path)], capture_output=True, text=True, errors="replace").stdout
    funcs, local_names, global_names = {}, {}, {}
    for block in re.split(r"^File: ", text, flags=re.M)[1:]:
        head = re.match(r".*\((.*)\)", block.split("\n", 1)[0])
        if not head:
            continue
        member = head[1]
        sections = {int(m[1]): m[2] for m in re.finditer(r"^\s*\[\s*(\d+)\]\s+(\S+)", block, re.M)}
        by_section = collections.defaultdict(list)
        names = local_names.setdefault(member, set())
        for m in re.finditer(r"^\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+(\w+)\s+(\w+)\s+\w+\s+(\w+)\s+(\S+)$", block, re.M):
            value, size, kind, bind, ndx, name = int(m[1], 16), int(m[2]), m[3], m[4], m[5], m[6]
            if bind == "LOCAL":
                names.add(name)
            if kind != "FUNC" or not ndx.isdigit():
                continue
            by_section[sections.get(int(ndx))].append((value, size, name))
            funcs[(member, name)] = {"size": size, "bind": bind, "relocs": []}
            if bind != "LOCAL":
                global_names.setdefault(name, (member, name))
        for m in re.finditer(r"^Relocation section '\.rela(\S+)'[^\n]*\n[^\n]*\n((?:[0-9a-f]{8} [^\n]*(?:\n|$))*)",
                             block, re.M):
            owners = sorted(by_section.get(m[1], []))
            starts = [o[0] for o in owners]
            for line in m[2].splitlines():
                f = line.split()
                if len(f) < 5 or f[2] == "R_RISCV_RELAX":
                    continue
                k = bisect.bisect_right(starts, int(f[0], 16)) - 1
                if k >= 0:
                    addend = int(f[6], 16) if len(f) > 6 and f[5] == "+" else 0
                    funcs[(member, owners[k][2])]["relocs"].append((f[2], f[4], addend))
    index = {"funcs": funcs, "locals": local_names, "globals": global_names}
    _INDEX_CACHE[key] = index
    return index


def _resolve(index, member, name):
    """The (member, name) a reference from `member` to `name` reaches: a local of that member, else
    the global definition, else (None, name) (undefined in the archive)."""
    if name in index["locals"].get(member, ()):
        return (member, name)
    return index["globals"].get(name, (None, name))


def body_parts(index, name):
    """[(member, name)] of the retail body `name` and every split of it that it reaches by call
    (name.part.0, name.constprop.0.isra.0, ...), transitively; [] when the archive has no body."""
    start = index["globals"].get(name) or next((k for k in index["funcs"] if k[1] == name), None)
    if start is None:
        return []
    out = [start]
    for member, fn in out:
        for kind, sym, _ in index["funcs"][(member, fn)]["relocs"]:
            target = _resolve(index, member, sym)
            if kind in _CALLS and target in index["funcs"] and target not in out and _SPLIT.sub("", sym) == name:
                out.append(target)
    return out


def getter_anchor(index, name):
    """(member or None, data symbol) a trivial getter `name` returns or reads, else None."""
    key = index["globals"].get(name)
    entry = index["funcs"].get(key) if key else None
    if not entry or entry["size"] > 12 or not entry["relocs"]:
        return None
    if any(kind in _CALLS for kind, _, _ in entry["relocs"]):
        return None
    syms = {sym for _, sym, _ in entry["relocs"]}
    if len(syms) != 1:
        return None
    member, sym = _resolve(index, key[0], next(iter(syms)))
    return (member, sym)


def classify_target(index, body, target):
    """(how, detail): how is direct / split / address / inlined, or None when the retail body does
    not reach `target`; "no_body" when the archive defines no `body`."""
    parts = body_parts(index, body)
    if not parts:
        return "no_body", f"libbtdm_app_flash.a defines no {body}"
    want = index["globals"].get(target, (None, target))
    calls, data = [], []
    for member, fn in parts:
        for kind, sym, _ in index["funcs"][(member, fn)]["relocs"]:
            (calls if kind in _CALLS else data).append(((member, fn), _resolve(index, member, sym), sym))
    for part, reached, _ in calls:
        if reached == want:
            return ("direct", f"{part[1]} calls {target}") if part == parts[0] else \
                ("split", f"{part[1]} (a split of {body}) calls {target}")
    for part, reached, sym in calls:
        if reached[0] == want[0] and _SPLIT.sub("", sym) == target:
            return "split", f"{part[1]} calls {sym}"
    for part, reached, sym in data:
        if reached == want or (reached[0] == want[0] and _SPLIT.sub("", sym) == target):
            return "address", f"{part[1]} takes the address of {sym}"
    anchor = getter_anchor(index, target)
    if anchor:
        for part, reached, sym in data:
            if reached == anchor:
                return "inlined", f"{part[1]} reads {anchor[0] or ''}:{anchor[1]}, which {target} returns"
    return None, f"{body} ({', '.join(p[1] for p in parts)}) neither calls, splits to, takes the address of " \
                 f"nor inlines {target}"


def slot_target_findings(filled, slots, bodies, index, allowlist=TARGET_ALLOWLIST):
    """{kind: [finding]} for the filled constant refs: slot_target_<how> (counted), slot_target
    (failing), slot_target_allowed, slot_target_allowlist (failing: no reason, or stale)."""
    allowed = _entries(allowlist, "slot_target")
    found = collections.defaultdict(list)
    used = set()
    for ref in filled:
        target = slots[(ref["table"], ref["offset"])]
        body = bodies.get(ref["source"])
        how, detail = classify_target(index, body, target) if body else ("no_body", "no ledger body")
        item = dict(ref, key=ref["source"], body=body, target=target, how=how, detail=detail)
        if how in ("direct", "split", "address", "inlined"):
            found[f"slot_target_{how}"].append(item)
            continue
        hit = [i for i, a in enumerate(allowed) if (a.get("source"), a.get("table"), a.get("offset"), a.get("target")) ==
               (ref["source"], ref["table"], ref["offset"], target) and _reason(a)]
        if hit:
            used.update(hit)
            found["slot_target_allowed"].append(item)
        else:
            found["slot_target"].append(item)
    for i, a in enumerate(allowed):
        if i not in used:
            why = "no written reason" if not _reason(a) else "matches no unmatched slot target"
            found["slot_target_allowlist"].append({"key": a.get("source"), "entry": a, "why": why})
    return found


def audit_targets(refs, slots, bodies, maps=None, archive="auto", index=None, allowlist=TARGET_ALLOWLIST):
    """(A) and (B) over the slot audit's refs. archive: a path, None (skip B) or "auto"
    (flash_archive(), checked against the pinned SHA-256); index: a prebuilt archive_index (tests)."""
    import hashlib
    found = shim_map_findings(slots, verifier_maps() if maps is None else maps, allowlist)
    found["slot_target_notes"] = []
    if index is None:
        path = flash_archive() if archive == "auto" else archive
        if path is None or not Path(path).is_file():
            found["slot_target_notes"].append("slot targets not checked: no libbtdm_app_flash.a (set IDF_PATH)")
            return found
        digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if digest != pinned_sha():
            found["slot_target_archive"].append({"key": str(path), "why": f"sha256 {digest} is not the pinned "
                                                 f"{pinned_sha()} (c3-radio-archives.sha256)"})
            return found
        index = archive_index(path)
        if index is None:
            found["slot_target_notes"].append("slot targets not checked: no readelf")
            return found
    filled = [r for r in refs if r["form"] not in ("store", "asm_string") and r["offset"] is not None
              and (r["table"], r["offset"]) in slots]
    more = slot_target_findings(filled, slots, bodies, index, allowlist)
    for kind, items in more.items():
        found[kind].extend(items)
    return found


def main(argv=None):
    import argparse
    import graded_built_audit as audit
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    report = audit.audit_static(audit.ledger_entries(), True, audit.CMAKE.read_text())
    found, table = report["found"], report["table"]
    bad = sum(len(found.get(k, ())) for k in SLOT_FAILING)
    print(f"rom-table slots: {sum(r['form'] != 'asm_string' for r in table['refs'])} refs, {len(found.get('slot_filled', ()))} filled, "
          f"{len(found.get('empty_slot', ()))} empty, {len(found.get('slot_unresolved', ()))} unresolved, "
          f"{len(table['fallbacks'])} fallback(s); targets " +
          ", ".join(f"{h} {len(found.get('slot_target_' + h, ()))}" for h in ("direct", "split", "address", "inlined", "allowed")) +
          f", unmatched {len(found.get('slot_target', ()))}; shim/map differences {len(found.get('shim_map', ()))} "
          f"(+{len(found.get('shim_map_allowed', ()))} allowlisted): {'FAIL' if bad else 'PASS'}")
    if args.json:
        args.json.write_text(json.dumps({"refs": table["refs"], "fallbacks": table["fallbacks"],
                                         "findings": {k: v for k, v in found.items()}}, indent=1) + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
