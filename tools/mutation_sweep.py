#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Source-mutation sweep: for each function, mutate its C body one site at a time and
run tools/regress.py (normal mode) on it. Prints surviving mutants.

Run from an ESP-IDF shell (source ~/esp/esp-idf/export.sh); reports go to local/mutation/.

  python3 -B tools/mutation_sweep.py [-j N] NAME            # NAME's body, graded through regress.py's
      verifier for NAME, on mutant copies in parallel (falls back to editing the ledger source in
      place, one mutant at a time, if that verifier rejects a copy of the unmutated source);
      C3_STRICT_LOGS=1 in the environment grades in strict-log mode (report: sweep-NAME-strict.json)
      Reports fingerprint the source, verifier Python closure and target case data so survey
      resume cannot silently reuse a result after any of those inputs changes.
  Mutant labels are "old->new@N": N is the offset from the start of NAME's body text
  (the character after its opening brace; see body_span), not a line or file offset.
  Condition negation (`if (C)`, `while (C)`, the C of `for (A; C; B)` become `!(C)`) is
  labelled "negate-if@N", "negate-while@N" or "negate-for@N", N the keyword's offset;
  it skips preprocessor lines, comments, literals and sizeof/offsetof operands.
  A naked body that is only asm (`tail helper`) is a trampoline: its mutants also cover
  the C functions in the same file that its asm jumps to or calls, labelled
  "helper:old->new@N" with N counted from helper's body. A sweep that finds nothing to
  mutate (an asm-only body whose target has no C body here, or `ret`) writes
  "mutants": 0 with "no_mutable_body": REASON: it measured nothing, which is not a clean result.
  Only behavior_failure counts as killed; any other non-accepting outcome is listed in "other".
  python3 -B tools/mutation_sweep.py --direct [-j N] [--all-functions] [--target T] NAME
      grades each mutant of rate_helpers/NAME.c with rv32-capacity/verify.py directly
      (for bodies whose ledger entry still names another source file), in parallel;
      --all-functions also mutates the file's static helpers. --strict, or C3_STRICT_LOGS=1 in
      the environment, grades in strict-log mode (report: direct-NAME-strict.json, "mode": "strict")."""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

W = Path(__file__).resolve().parent.parent  # repo root
S = W / "local" / "mutation"
S.mkdir(parents=True, exist_ok=True)
HELPERS = W / "targets/esp32c3/baseline/main/rate_helpers"

SWAPS = [("==", "!="), ("!=", "=="), ("&&", "||"), ("||", "&&"), (">>", "<<"), ("<<", ">>"),
         ("<=", "<"), (">=", ">"), (" < ", " <= "), (" > ", " >= "), (" & ", " | "), (" | ", " & "),
         (" - ", " + "), (" + ", " - "), ("~", ""), ("TRC_DEFAULT_STA", "TRC_DEFAULT_AP"),
         ("TRC_DEFAULT_AP", "TRC_DEFAULT_STA"), ("active_mask", "ifx_mask[0]"), ("ifx_mask[ifx]", "ifx_mask[0]"),
         ("ifx_mask[0]", "ifx_mask[1]"), ("== 0", "== 1"), ("&= ", "|= ")]
NUM = re.compile(r"(?<![\w.])(0x[0-9a-fA-F]+|\d+)([uU]?)(?![\w.])")

# Mutations which are semantically important but are not expressible as one
# of the token substitutions above.  Keep these exact and small: each entry
# documents a realistic error found while reviewing a refactor, and gives the
# fixture a durable negative control for it.
SEMANTIC_MUTATIONS = {
    "esp_now_get_peer_num": [
        ("reject a newly created mutex", "if (!espnow_lock_create())",
         "bool had_lock = g_espnow_lock != NULL;\n    if (!espnow_lock_create() || !had_lock)"),
    ],
    "mt_get_peer_num": [
        ("swap peer totals", [
            ("num->total_num = g_mt.peer_num;", "num->total_num = g_mt.encrypt_num;"),
            ("num->encrypt_num = g_mt.encrypt_num;", "num->encrypt_num = g_mt.peer_num;"),
        ]),
    ],
    "ppMapWaitTxq": [
        (
            "swap ppSearchTxQueue tid/ac arguments",
            "info & 15u, (info >> 4) & 15u",
            "(info >> 4) & 15u, info & 15u",
        ),
    ],
    # Hand mutants from the wifi_nvs_set fixture round (84d13d4). Each was
    # accepted by the old 18-case fixture; the two log-argument entries are
    # killed in strict-log mode only.
    "wifi_nvs_set": [
        ("u8 callback prototype widened, passing value unnarrowed", [
            ("typedef int (*nvs_set_u8_fn)(uint32_t, const char *, uint8_t);",
             "typedef int (*nvs_set_u8_fn)(uint32_t, const char *, uint32_t);"),
            ("NVS_HANDLE(g_wifi_nvs), key, *nvs_item_dest(item));",
             "NVS_HANDLE(g_wifi_nvs), key, value);"),
        ]),
        ("u16 callback prototype widened, passing value unnarrowed", [
            ("typedef int (*nvs_set_u16_fn)(uint32_t, const char *, uint16_t);",
             "typedef int (*nvs_set_u16_fn)(uint32_t, const char *, uint32_t);"),
            ("NVS_HANDLE(g_wifi_nvs), key, v);", "NVS_HANDLE(g_wifi_nvs), key, value);"),
        ]),
        ("i8 callback prototype unsigned", [
            ("typedef int (*nvs_set_i8_fn)(uint32_t, const char *, int8_t);",
             "typedef int (*nvs_set_i8_fn)(uint32_t, const char *, uint8_t);"),
        ]),
        ("str copied with memcpy", "strncpy((char *)nvs_item_dest(item), (const char *)value,",
         "memcpy((char *)nvs_item_dest(item), (const char *)value,"),
        ("blob copied with strncpy", "memcpy(nvs_item_dest(item), (const void *)value,",
         "strncpy((char *)nvs_item_dest(item), (const char *)value,"),
        ("nvs_enable test != 1", "g_wifi_menuconfig.nvs_enable == 0",
         "g_wifi_menuconfig.nvs_enable != 1"),
        ("nvs_enable tested as a byte", "g_wifi_menuconfig.nvs_enable == 0",
         "(uint8_t)g_wifi_menuconfig.nvs_enable == 0"),
        ("u8 persist test != 1", "        if (!persist)\n            return 0;\n        rc = NVS_SLOT(nvs_set_u8_fn",
         "        if (persist != 1)\n            return 0;\n        rc = NVS_SLOT(nvs_set_u8_fn"),
        ("blob length loaded as a byte",
         "memcpy(nvs_item_dest(item), (const void *)value, nvs_load16(item + ITEM_LENGTH));",
         "memcpy(nvs_item_dest(item), (const void *)value, item[ITEM_LENGTH]);"),
        ("str terminator index unsigned", "[(ptrdiff_t)nvs_load16(item + ITEM_LENGTH) - 1]",
         "[(uint16_t)(nvs_load16(item + ITEM_LENGTH) - 1)]"),
        ("str terminator skipped at length 0", "        nvs_item_dest(item)[(ptrdiff_t)",
         "        if (nvs_load16(item + ITEM_LENGTH)) nvs_item_dest(item)[(ptrdiff_t)"),
        ("default-type log prints the argument index",
         "(unsigned)type, (unsigned)item[offsetof(struct wifi_nvs_cfg_item, index)]);",
         "(unsigned)type, (unsigned)index);"),
        ("fail log prints the item index", "(unsigned)index, rc);",
         "(unsigned)item[offsetof(struct wifi_nvs_cfg_item, index)], rc);"),
        ("default type masked with 7", "switch (type) {", "switch (type & 7) {"),
        ("u16 stored as a byte", "*(nvs_halfword *)nvs_item_dest(item) = v;",
         "*nvs_item_dest(item) = v;"),
    ],
    "ppRecycleAmpdu": [
        ("delete pending AMPDU clear", "pTxRx->txq[index].ampdu = NULL;", "(void)0;"),
        ("delete frame next clear", "PP_EBUF_NEXT(buf) = NULL;", "(void)0;"),
        ("delete descriptor next clear", "desc_last->next = NULL;", "(void)0;"),
        (
            "delete recycled flag store",
            "txdesc->word0 |= LMAC_TXDESC_AMPDU;",
            "(void)0;",
        ),
    ],
    "ppRegressAmpdu": [
        ("delete descriptor next clear", "last->desc_last->next = NULL;", "(void)0;"),
        ("delete tail link store", "PP_EBUF_NEXT(last) = old_head;", "(void)0;"),
        (
            "delete empty-queue tail store",
            "q->frames.last = &PP_EBUF_NEXT(last);",
            "(void)0;",
        ),
        ("delete queue head store", "q->frames.first = first;", "(void)0;"),
        ("delete pending AMPDU clear", "q->ampdu = NULL;", "(void)0;"),
    ],
    "ppReSendBar": [
        ("delete word1 truncation", "txdesc->word1 = (uint8_t)txdesc->word1;", "(void)0;"),
        (
            "delete queue selection store",
            "PP_TXDESC_WORD4(txdesc) =\n        (PP_TXDESC_WORD4(txdesc) & 0xff0fffffu) | ((queue & 15u) << 20);",
            "(void)0;",
        ),
        ("delete timestamp store", "txdesc->timestamp = timestamp;", "(void)0;"),
        (
            "delete BAR buffer store",
            "desc->buf = (uint8_t *)&bars[ac].frame_control;",
            "(void)0;",
        ),
        ("delete owner-bit store", "desc->ctrl |= PP_LLDESC_OWNER_MASK;", "(void)0;"),
        ("delete eof-bit store", "desc->ctrl |= PP_LLDESC_EOF_MASK;", "(void)0;"),
        ("delete sosf-bit clear", "desc->ctrl &= ~PP_LLDESC_SOSF_MASK;", "(void)0;"),
        (
            "delete descriptor length store",
            "desc->ctrl = (desc->ctrl & ~PP_LLDESC_LENGTH_MASK)\n               | ((length & 0xfffu) << PP_LLDESC_LENGTH_SHIFT);",
            "(void)0;",
        ),
    ],
}


# ---------------------------------------------------------------- RV32 view
# The tools mutate what RV32 compiles. A ledger source may carry another
# target's code behind `#ifndef __riscv` / `#ifdef __XTENSA__` (the ESP32-S3
# port's overrides, folded in with `diff -D __riscv`). Such branches are dead on
# RV32: mutating them yields unkillable mutants, shifts the body-relative offsets
# in mutant labels, and can split a function header so body_span cannot find
# it. rv32_view() is a small unifdef: it drops the lines that the RV32
# preprocessor discards for groups whose conditions depend only on the target
# symbols below (and the directive lines of those groups), and keeps every other
# line, directive or not, verbatim. Mutants are generated on the view and each
# is mapped back into the real file, so a file with no such group is handled
# exactly as before, byte for byte.
RV32_DEFINED = {"__riscv": 1, "__riscv_xlen": 32, "__riscv_compressed": 1}
RV32_UNDEFINED = ("__XTENSA__", "__xtensa__", "__XTENSA_EL__", "__XTENSA_WINDOWED_ABI__")
_RV32_SYMS = "|".join(map(re.escape, [*RV32_DEFINED, *RV32_UNDEFINED]))
_TARGET_DIRECTIVE = re.compile(r"(?m)^[ \t]*#[ \t]*(?:if|ifdef|ifndef|elif)\b[^\n]*\b(?:" + _RV32_SYMS + r")\b")
_DIRECTIVE = re.compile(r"[ \t]*#[ \t]*(if|ifdef|ifndef|elif|else|endif)\b(.*)", re.S)


def _directive_value(kind, rest):
    """True/False for a decidable RV32 condition, None when it involves
    anything but the target symbols (left to the real preprocessor)."""
    expr = re.sub(r"/\*.*?\*/|//.*", " ", rest).strip()
    if not expr or expr.endswith("\\"):
        return None
    if kind in ("ifdef", "ifndef"):
        if not re.fullmatch(r"\w+", expr) or not re.fullmatch(_RV32_SYMS, expr):
            return None
        return (expr in RV32_DEFINED) == (kind == "ifdef")
    if not re.search(r"\b(?:" + _RV32_SYMS + r")\b", expr):
        return None
    expr = re.sub(r"\bdefined\s*\(\s*(\w+)\s*\)|\bdefined\s+(\w+)",
                  lambda m: m.group(0) if not re.fullmatch(_RV32_SYMS, m.group(1) or m.group(2))
                  else str(int((m.group(1) or m.group(2)) in RV32_DEFINED)), expr)
    expr = re.sub(r"\b(?:" + _RV32_SYMS + r")\b",
                  lambda m: str(RV32_DEFINED.get(m.group(0), 0)), expr)
    if not re.fullmatch(r"[\d\s()!<>=&|]*", expr) or re.search(r"(?<![&|<>=!])[&|](?![&|])", expr):
        return None
    try:
        return bool(eval(expr.replace("&&", " and ").replace("||", " or ")
                         .replace("!=", " NE ").replace("!", " not ").replace(" NE ", "!="),
                         {"__builtins__": {}}))
    except Exception:  # noqa: BLE001
        return None


def rv32_view(text):
    """(view, runs): TEXT as the RV32 preprocessor's conditional pass sees it,
    for groups decided by target symbols only, and the kept text as runs
    (view_start, real_start, length). A TEXT with no such group is its own
    view with one run."""
    if not _TARGET_DIRECTIVE.search(text):
        return text, [(0, 0, len(text))]
    lines = text.splitlines(keepends=True)
    # Pass 1: groups. Each frame: [decided, values-so-far, taken, line indexes of its directives]
    keep = [True] * len(lines)
    stack = []  # frames: {"lines": [...], "values": [...]} for every #if group
    groups = []
    for i, line in enumerate(lines):
        m = _DIRECTIVE.match(line)
        if not m:
            continue
        kind, rest = m.group(1), m.group(2)
        if kind in ("if", "ifdef", "ifndef"):
            stack.append({"lines": [i], "values": [_directive_value(kind, rest)]})
        elif not stack:
            return text, [(0, 0, len(text))]  # unbalanced: leave it alone
        elif kind == "elif":
            stack[-1]["lines"].append(i)
            stack[-1]["values"].append(_directive_value("if", rest))
        elif kind == "else":
            stack[-1]["lines"].append(i)
            stack[-1]["values"].append(True)
        else:
            frame = stack.pop()
            frame["lines"].append(i)
            groups.append(frame)
    if stack:
        return text, [(0, 0, len(text))]
    for frame in groups:
        if None in frame["values"]:
            continue  # not decidable from the target symbols alone
        marks = frame["lines"]
        taken = frame["values"].index(True) if True in frame["values"] else None
        for j in marks:
            keep[j] = False
        for k in range(len(marks) - 1):
            if k != taken:
                for j in range(marks[k] + 1, marks[k + 1]):
                    keep[j] = False
    runs, view, real, vpos = [], [], 0, 0
    for line, kept in zip(lines, keep):
        if kept:
            if runs and runs[-1][1] + runs[-1][2] == real:
                vs, rs, n = runs[-1]
                runs[-1] = (vs, rs, n + len(line))
            else:
                runs.append((vpos, real, len(line)))
            view.append(line)
            vpos += len(line)
        real += len(line)
    return "".join(view), runs


def _unview(text, view, runs, mutated):
    """TEXT with the edit that turned VIEW into MUTATED applied at the same
    place. The edit must fall inside one run of kept text."""
    if mutated == view:
        return text
    n = min(len(view), len(mutated))
    p = 0
    while p < n and view[p] == mutated[p]:
        p += 1
    s = 0
    while s < n - p and view[-1 - s] == mutated[-1 - s]:
        s += 1
    q = len(view) - s
    rep = mutated[p:len(mutated) - s]
    for vs, rs, length in reversed(runs):  # the later run wins at a boundary
        if vs <= p and q <= vs + length:
            return text[:rs + p - vs] + rep + text[rs + q - vs:]
    raise ValueError("mutation spans text that RV32 does not compile")


def _rv32(func):
    """Run FUNC (text, ...) on the RV32 view of its text and map every mutated
    text it yields back into the real file."""
    import functools

    @functools.wraps(func)
    def wrapper(text, *args, **kwargs):
        view, runs = rv32_view(text)
        if view is text:
            return func(text, *args, **kwargs)
        out = func(view, *args, **kwargs)
        if func.__name__ in ("select", "body_mutants"):
            selected, note = out
            return [(label, _unview(text, view, runs, m)) for label, m in selected], note
        if func.__name__ in ("resolve_entry", "entry_fields"):
            return out
        return ((label, _unview(text, view, runs, m)) for label, m in out)
    return wrapper


def _definition(text, name):
    return re.search(r"^[^\n;]*\b" + re.escape(name) + r"\s*\([^;{]*\)\s*\{", text, re.M)


def body_span(text, name):
    m = _definition(text, name)
    if m is None:
        raise ValueError(f"no C body for {name}")
    start = m.end()
    depth, i = 1, start
    while depth:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return start, i - 1


def c_comment_mask(text, literals=False):
    """Return one truthy byte per character that belongs to a C comment
    (with LITERALS, also to a string or character literal, quotes included)."""
    mask = bytearray(len(text))
    state = "code"
    i = 0
    while i < len(text):
        char = text[i]
        next_char = text[i + 1] if i + 1 < len(text) else ""
        if state == "code":
            if char == "/" and next_char == "/":
                mask[i:i + 2] = b"\x01\x01"
                state = "line_comment"
                i += 2
                continue
            if char == "/" and next_char == "*":
                mask[i:i + 2] = b"\x01\x01"
                state = "block_comment"
                i += 2
                continue
            if char == '"':
                state = "string"
            elif char == "'":
                state = "char"
            if literals and state != "code":
                mask[i] = 1
        elif state == "line_comment":
            if char == "\n":
                state = "code"
            else:
                mask[i] = 1
        elif state == "block_comment":
            mask[i] = 1
            if char == "*" and next_char == "/":
                mask[i + 1] = 1
                state = "code"
                i += 2
                continue
        elif state in ("string", "char"):
            if literals:
                mask[i] = 1
            if char == "\\" and next_char:
                if literals:
                    mask[i + 1] = 1
                i += 2
                continue
            if state == "string" and char == '"':
                state = "code"
            elif state == "char" and char == "'":
                state = "code"
        i += 1
    return mask


def _literal(lit):
    """(value, render) for an integer literal NUM matched. A leading-zero literal
    ("01", "0755") is octal in C; one that is not valid octal ("09", seen inside
    string literals) is kept as zero-padded decimal text."""
    if lit.lower().startswith("0x"):
        return int(lit, 16), hex
    if len(lit) > 1 and lit.startswith("0"):
        if re.fullmatch(r"0[0-7]+", lit):
            return int(lit, 8), lambda v: "0" + format(v, "o")
        return int(lit, 10), lambda v: str(v).zfill(len(lit))
    return int(lit), str


@_rv32
def mutants(text, name):
    start, end = body_span(text, name)
    body = text[start:end]
    comment = c_comment_mask(body)
    seen = set()
    for old, new in SWAPS:
        for m in re.finditer(re.escape(old), body):
            if any(comment[m.start():m.end()]):
                continue
            mut = body[:m.start()] + new + body[m.end():]
            if mut not in seen:
                seen.add(mut)
                yield f"{old!r}->{new!r}@{m.start()}", text[:start] + mut + text[end:]
    for m in NUM.finditer(body):
        if any(comment[m.start():m.end()]):
            continue
        lit, suffix = m.group(1), m.group(2)
        v, render = _literal(lit)
        for nv in {v + 1, v ^ 1, max(v - 1, 0)} - {v}:
            rep = render(nv) + suffix
            mut = body[:m.start()] + rep + body[m.end():]
            if mut not in seen:
                seen.add(mut)
                yield f"{lit}{suffix}->{rep}@{m.start()}", text[:start] + mut + text[end:]
    for label, mut in negated_conditions(body):
        if mut not in seen:
            seen.add(mut)
            yield label, text[:start] + mut + text[end:]


def _closing(code, j):
    """Index just past the parenthesis that closes the one opened before J."""
    depth = 1
    while depth and j < len(code):
        depth += {"(": 1, ")": -1}.get(code[j], 0)
        j += 1
    return j


def _unconditioned_mask(body):
    """Characters of BODY whose conditions must not be negated: comments,
    string and character literals, preprocessor lines (with their backslash
    continuations), and the operands of sizeof, _Alignof and offsetof, which
    are never evaluated."""
    mask = c_comment_mask(body, literals=True)
    for m in re.finditer(r"(?m)^[ \t]*#(?:[^\n]*\\\n)*[^\n]*", body):
        mask[m.start():m.end()] = b"\x01" * (m.end() - m.start())
    code = "".join(" " if mask[i] else ch for i, ch in enumerate(body))
    for m in re.finditer(r"\b(?:sizeof|_Alignof|__alignof__|offsetof|__builtin_offsetof)\s*\(", code):
        j = _closing(code, m.end())
        mask[m.start():j] = b"\x01" * (j - m.start())
    return mask


def negated_conditions(body):
    """Condition-negation mutants of BODY: each `if (C)`, `while (C)` (do-while
    included) and the middle clause of `for (A; C; B)` becomes `!(C)`.
    Labelled "negate-if@N", "negate-while@N" or "negate-for@N", N the offset
    of the keyword in BODY. Keywords in comments, literals, preprocessor lines
    (`#if (X)`) or sizeof operands are skipped. Yields (label, mutated body)."""
    mask = _unconditioned_mask(body)
    code = "".join(" " if mask[i] else ch for i, ch in enumerate(body))
    for m in re.finditer(r"\b(if|while|for)\s*\(", code):
        if mask[m.start()]:
            continue
        open_, close = m.end(), _closing(code, m.end()) - 1
        if m.group(1) == "for":
            depth, semis = 0, []
            for k in range(open_, close):
                depth += {"(": 1, ")": -1}.get(code[k], 0)
                if code[k] == ";" and depth == 0:
                    semis.append(k)
            if len(semis) != 2 or not code[semis[0] + 1:semis[1]].strip():
                continue  # `for (;;)` has no condition to negate
            open_, close = semis[0] + 1, semis[1]
        cond = body[open_:close]
        lead = len(cond) - len(cond.lstrip())
        trail = len(cond.rstrip())
        if trail <= lead:
            continue
        mutated = body[:open_ + lead] + "!(" + cond[lead:trail] + ")" + body[open_ + trail:]
        yield f"negate-{m.group(1)}@{m.start()}", mutated


ASM_STMT = re.compile(r"\b(?:__asm__|asm)\s*(?:volatile\s*|__volatile__\s*)?\(")
# `jal ra, sym` names its link register first; `.L` labels are local branches.
ASM_JUMP = re.compile(r"\b(?:tail|j|call|jal)\s+(?:(?:ra|t[0-6]|x\d+)\s*,\s*)?(?!\.L)([A-Za-z_.$][\w.$]*)")


def _asm_only(body):
    """The asm text of BODY if it holds nothing but asm statements (a naked
    trampoline), else None."""
    comment = c_comment_mask(body)
    code = "".join(" " if comment[i] else ch for i, ch in enumerate(body))
    rest, asm, i = [], [], 0
    for m in ASM_STMT.finditer(code):
        if m.start() < i:
            continue
        rest.append(code[i:m.start()])
        depth, j = 1, m.end()
        while depth and j < len(code):
            depth += {"(": 1, ")": -1}.get(code[j], 0)
            j += 1
        asm.append(code[m.end():j - 1])
        i = j
    rest.append(code[i:])
    if not asm or re.sub(r"[\s;]", "", "".join(rest)):
        return None
    return "".join(asm)


def _c_function_for_symbol(text, symbol):
    """Name of the C function in TEXT whose body defines assembler symbol SYMBOL
    (by name, or through an `__asm__("SYMBOL")` label on a declaration), or None.
    A labelled prototype without a body (the public declaration beside an
    `_impl` that carries the same label) is skipped."""
    if _definition(text, symbol):
        return symbol
    for m in re.finditer(r"\b(\w+)\s*\([^;{)]*\)\s*(?:__attribute__\s*\(\([^;{]*?\)\)\s*)*"
                         r"__asm__\s*\(\s*\"" + re.escape(symbol) + r"\"", text):
        if _definition(text, m.group(1)):
            return m.group(1)
    return None


SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")  # as regress.py


def symbol_candidates(name, aliases=()):
    """Names NAME's body may have in its C file: the ledger key, without a
    member qualifier (offchan_in_progress@lmac.o) or a GCC clone suffix
    (.isra.0, .constprop.0, .part.N), then ALIASES (the verifier target and
    the source file's stem), then each of those with dots as underscores."""
    base = name.split("@")[0]
    names = [name, base, SUFFIX.sub("", base), *aliases]
    # A dotted assembler name is often spelled with underscores in C
    # (coex_core_unlock.isra.0 is coex_core_unlock_isra_0).
    return list(dict.fromkeys(names + [n.replace(".", "_") for n in names]))


TOP_ASM = re.compile(r"^(?:__asm__|asm)\s*(?:volatile\s*|__volatile__\s*)?\(", re.M)


def _file_scope_asm(text, symbol):
    """The instruction text after `SYMBOL:` in a file-scope asm block that
    defines it (a hand-written entry stub), up to its .size or the block end,
    or None."""
    for m in TOP_ASM.finditer(text):
        depth, j = 1, m.end()
        while depth and j < len(text):
            depth += {"(": 1, ")": -1}.get(text[j], 0)
            j += 1
        strings = "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', text[m.end():j - 1]))
        asm = strings.replace("\\n", "\n").replace("\\t", " ")
        label = re.search(r"(?m)^\s*" + re.escape(symbol) + r":", asm)
        if label:
            rest = asm[label.end():]
            stop = re.search(r"(?m)^\s*\.size\b", rest)
            return rest[:stop.start()] if stop else rest
    return None


@_rv32
def resolve_entry(text, name, aliases=()):
    """How NAME is defined in TEXT: ("c", function) for a C body (under its own
    name, a clone-stripped name, an alias, or an `__asm__` label), ("asm",
    instructions) for a file-scope asm entry stub, or (None, None)."""
    candidates = symbol_candidates(name, aliases)
    for candidate in candidates:
        if _definition(text, candidate):
            return "c", candidate
    for candidate in candidates:
        fn = _c_function_for_symbol(text, candidate)
        if fn:
            return "c", fn
    for candidate in candidates:
        asm = _file_scope_asm(text, candidate)
        if asm is not None:
            return "asm", asm
    return None, None


def _follow_asm(text, asm, seen):
    found, unresolved = [], []
    for symbol in dict.fromkeys(ASM_JUMP.findall(asm)):
        fn = _c_function_for_symbol(text, symbol)
        if fn is None:
            unresolved.append(symbol)
        elif fn not in seen:
            found.append((fn, symbol))
            more, missing = trampoline_targets(text, fn, seen)
            found += more
            unresolved += missing
    return found, unresolved


def trampoline_targets(text, name, _seen=None):
    """For a naked asm-only body, the C functions in TEXT its asm jumps to or
    calls (followed through further trampolines), as (function, symbol) pairs,
    plus the symbols that have no C body in TEXT. Empty for an ordinary body."""
    seen = set() if _seen is None else _seen
    seen.add(name)
    start, end = body_span(text, name)
    asm = _asm_only(text[start:end])
    if asm is None:
        return [], []
    return _follow_asm(text, asm, seen)


class Unsweepable(Exception):
    """The ledger body cannot be swept; the message says why."""


def _shape(text, fn):
    """Why FN's body has no token mutants, for the report."""
    start, end = body_span(text, fn)
    body = text[start:end]
    comment = c_comment_mask(body)
    code = re.sub(r"\s+", " ", "".join(" " if comment[i] else ch for i, ch in enumerate(body))).strip()
    statements = [part.strip() for part in code.split(";") if part.strip()]
    if all(re.fullmatch(r"\(void\)\s*\w+|return", part) for part in statements):
        return "the body is empty"
    if re.search(r"\bswitch\b|\?", code):
        return "it branches only through switch or ?:, whose conditions no operator rewrites"
    return "straight-line code (calls, loads, stores, returns) with no operator tokens"


@_rv32
def body_mutants(text, name, aliases=()):
    """Token mutants of NAME's body; for a naked trampoline or a file-scope asm
    entry stub, also of the C bodies in the same file that it reaches
    (labelled "helper:label"). Returns (mutants, note): NOTE explains a body
    with nothing to mutate. ALIASES are further names the body may have (see
    symbol_candidates). Raises Unsweepable if TEXT defines no body for NAME."""
    kind, where = resolve_entry(text, name, aliases)
    if kind is None:
        raise Unsweepable(f"no C body or asm entry for any of {', '.join(symbol_candidates(name, aliases))} "
                          "in the ledger source")
    if kind == "c":
        fn = where
        selected = list(mutants(text, fn))
        targets, unresolved = trampoline_targets(text, fn)
    else:
        fn = None
        selected = []
        targets, unresolved = _follow_asm(text, where, set())
    seen = {mutated for _, mutated in selected}
    for target, _ in targets:
        for label, mutated in mutants(text, target):
            if mutated not in seen:
                seen.add(mutated)
                selected.append((f"{target}:{label}", mutated))
    note = None
    if not selected:
        stub = "naked trampoline" if fn else "file-scope asm entry stub"
        if unresolved:
            note = (f"no mutable body: {stub} to " + ", ".join(unresolved)
                    + ", which has no C body in this file")
        elif targets:
            note = f"no mutable body: the {stub}'s C targets have no mutable tokens"
        elif fn is None or _asm_only(text[slice(*body_span(text, fn))]) is not None:
            note = f"no mutable body: {stub} with no jump or call (`ret`)"
        else:
            note = "no mutable body: nothing in it matches a mutation operator: " + _shape(text, fn)
    return selected, note


@_rv32
def semantic_mutants(text, name, fn=None):
    """Apply NAME's SEMANTIC_MUTATIONS. A (label, old, new) entry edits the
    first OLD inside NAME's body. A (label, [(old, new), ...]) entry edits
    the whole file (for prototypes, typedefs and signatures); each OLD must
    occur exactly once in the file. Raises ValueError if an entry no longer
    applies, so a stale mutant is never silently dropped. FN is the C function
    holding NAME's body when its name differs (see resolve_entry)."""
    if not SEMANTIC_MUTATIONS.get(name):
        return
    start, end = body_span(text, fn or name)
    body = text[start:end]
    for entry in SEMANTIC_MUTATIONS.get(name, ()):
        if len(entry) == 2:
            label, pairs = entry
            mutated = text
            for old, new in pairs:
                if mutated.count(old) != 1:
                    raise ValueError(f"semantic mutation no longer matches {name}: {label} "
                                     f"({mutated.count(old)} matches for {old!r})")
                mutated = mutated.replace(old, new, 1)
            yield label, mutated
            continue
        label, old, new = entry
        if old not in body:
            raise ValueError(f"semantic mutation no longer matches {name}: {label}")
        mutated = body.replace(old, new, 1)
        yield label, text[:start] + mutated + text[end:]


def strict_mode():
    """True when the verifiers will grade in strict-log mode (they test == "1")."""
    return os.environ.get("C3_STRICT_LOGS") == "1"


@lru_cache(maxsize=None)
def _verifier_base_inputs(script):
    """Files in SCRIPT's Python closure, cached across a survey process.

    affected.py already owns the conservative import analysis used by regress gates. Reusing it
    here keeps mutation-report freshness aligned with those gates: shared pass modules such as
    altfill.py and dynamically selected case-family modules are included.
    """
    spec = importlib.util.spec_from_file_location("c3_mutation_affected", W / "tools/affected.py")
    affected = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(affected)
    files, dirs = affected.python_closure(W, script)
    for directory in dirs:
        files.update(p.relative_to(W).as_posix() for p in (W / directory).glob("*.py"))
    return tuple(sorted(files))


@lru_cache(maxsize=None)
def _file_sha(path, mtime_ns, size):
    del mtime_ns, size  # cache-key fields; reading uses the repository-relative path
    return hashlib.sha256((W / path).read_bytes()).hexdigest()


def _input_sha(path):
    stat = (W / path).stat()
    return _file_sha(path, stat.st_mtime_ns, stat.st_size)


def verifier_fingerprint(script, target):
    """Content fingerprint of the verifier inputs used to grade TARGET.

    Besides the Python closure, include per-target searched-case JSON and per-body fixture
    modules. A new import changes SCRIPT itself, so recomputing the closure also discovers newly
    added dependencies instead of trusting the path list saved in an old report.
    """
    script = Path(script).as_posix()
    files = set(_verifier_base_inputs(script))
    parent = W / Path(script).parent
    for case_dir in parent.glob("*_cases"):
        case = case_dir / f"{target}.json"
        if case.is_file():
            files.add(case.relative_to(W).as_posix())
    fixture = parent / "btdm_app_fixtures" / f"{target}.py"
    if fixture.is_file():
        files.add(fixture.relative_to(W).as_posix())
    inputs = {path: _input_sha(path) for path in sorted(files)}
    packed = "".join(f"{path}\0{digest}\n" for path, digest in inputs.items()).encode()
    return {"verifier_script": script, "verifier_target": target,
            "verifier_sha256": hashlib.sha256(packed).hexdigest(),
            "verifier_inputs": inputs}


def job_fingerprint(job):
    """Fingerprint fields for regress.py's planned mutation job."""
    argv = job["argv"](job["target"], job["source"], "unused-receipt.json")
    return {"mutation_source": str(job["source"]), **verifier_fingerprint(argv[0], job["target"])}


@_rv32
def select(original, name, semantic_only, every_function=False, aliases=()):
    """(mutants, note) for NAME: its semantic mutants, then (unless SEMANTIC_ONLY)
    its token mutants. NOTE is set only when there is nothing to grade.
    Raises Unsweepable when ORIGINAL defines no body for NAME."""
    kind, where = resolve_entry(original, name, aliases)
    if kind is None:
        raise Unsweepable(f"no C body or asm entry for any of {', '.join(symbol_candidates(name, aliases))} "
                          "in the ledger source")
    selected = list(semantic_mutants(original, name, where if kind == "c" else None))
    note = None
    if not semantic_only:
        if every_function:
            selected.extend(all_mutants(original, name))
        else:
            body, note = body_mutants(original, name, aliases)
            selected.extend(body)
    if selected:
        note = None
    elif note is None:
        note = "no mutable body: no semantic mutants selected"
    if note:
        print(f"{name}: {note}; this sweep measured nothing", file=sys.stderr)
    return selected, note


def tally(results):
    """Counts from (label, outcome) pairs. Only behavior_failure counts as killed;
    infrastructure outcomes (no-receipt, exit-N, ...) go to "other", never to killed."""
    survivors = [label for label, outcome in results if outcome == "accepted"]
    broken = sum(outcome in ("compile_failure", "link_failure") for _, outcome in results)
    killed = sum(outcome == "behavior_failure" for _, outcome in results)
    other = [(label, outcome) for label, outcome in results
             if outcome not in ("accepted", "behavior_failure", "compile_failure", "link_failure")]
    return survivors, killed, broken, other


UNSWEEPABLE = 3  # exit status of a sweep that wrote an "unsweepable" report


def report_path(name, strict):
    return S / f"sweep-{name}{'-strict' if strict else ''}.json"


def unsweepable(name, reason):
    """Write NAME's report as unsweepable, with REASON, and exit UNSWEEPABLE.
    The report has "mutants": 0 like a no_mutable_body one, but says the
    sweep could not run at all rather than that it found nothing to mutate."""
    strict = strict_mode()
    summary = {"function": name, "strict": strict, "mode": "strict" if strict else "normal",
               "mutants": 0, "killed": 0, "uncompilable": 0, "other": [], "survivors": [],
               "unsweepable": reason}
    report_path(name, strict).write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary))
    print(f"{name}: unsweepable: {reason}", file=sys.stderr)
    raise SystemExit(UNSWEEPABLE)


@_rv32
def entry_fields(original, name, aliases=()):
    """Report fields saying which C function was swept as NAME's body, when
    that is not NAME itself."""
    kind, where = resolve_entry(original, name, aliases)
    if kind == "asm":
        return {"asm_entry": "file-scope asm entry stub: its instructions are not mutated, "
                             "only the C bodies in the file that it jumps to or calls"}
    return {"c_function": where} if where and where != name else {}


def regress_outcome(name, report):
    """regress.py's outcome for ledger key NAME's current (tracked) source, graded alone."""
    report.unlink(missing_ok=True)
    subprocess.run(["python3", "-B", "tools/regress.py", "-j", "1",
                    "--report", str(report), name], capture_output=True, text=True)
    try:
        data = json.loads(report.read_text())
    except (OSError, ValueError):
        data = {}
    if data.get("graded") == 1 and data.get("passed") == 1:
        return "accepted"
    if data.get("failed"):
        return data["failed"][0].get("outcome", "unknown")
    return "no-report" if not data else "unknown"


def run(name, semantic_only=False, path=None, aliases=(), fingerprint=None):
    run_started = time.perf_counter()
    path = path or HELPERS / f"{name}.c"
    original = path.read_text()
    # This sweep grades the tracked file in place. If regress rejects even the unmutated
    # source, every mutant would count as "killed" by a failure the mutation did not cause
    # (a strict-log baseline failure, say): measure nothing.
    baseline = regress_outcome(name, S / f"mut-{name}.json")
    if baseline != "accepted":
        unsweepable(name, f"unmutated source not accepted by regress in place ({baseline}); "
                          "fix the baseline first")
    results, mutant_seconds = [], {}
    try:
        selected, note = select(original, name, semantic_only, aliases=aliases)
    except Unsweepable as reason:
        unsweepable(name, f"{reason} ({path.relative_to(W)})")
    try:
        for label, text in selected:
            mutant_started = time.perf_counter()
            path.write_text(text)
            report = S / f"mut-{name}.json"
            report.unlink(missing_ok=True)
            subprocess.run(["python3", "-B", "tools/regress.py", "-j", "1",
                            "--report", str(report), name], capture_output=True, text=True)
            try:
                data = json.loads(report.read_text())
            except (OSError, ValueError):
                data = {}
            if data.get("graded") == 1 and data.get("passed") == 1:
                outcome = "accepted"
            elif data.get("failed"):
                outcome = data["failed"][0].get("outcome", "unknown")
            else:
                outcome = "no-report" if not data else "unknown"
            results.append((label, outcome))
            mutant_seconds[label] = round(time.perf_counter() - mutant_started, 6)
    finally:
        path.write_text(original)
    survivors, killed, broken, other = tally(results)
    strict = strict_mode()
    summary = {"function": name, "semantic_only": semantic_only, "serial": True,
               "strict": strict, "mode": "strict" if strict else "normal",
               "mutants": len(results), "killed": killed,
               "uncompilable": broken, "other": other, "survivors": survivors,
               **entry_fields(original, name, aliases),
               "source_sha256": hashlib.sha256(original.encode()).hexdigest(),
               **(fingerprint or {}),
               **({"no_mutable_body": note} if note else {}),
               "elapsed_seconds": round(time.perf_counter() - run_started, 6),
               "mutant_seconds": mutant_seconds}
    report_path(name, strict).write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "mutant_seconds"}))


def _ledger_job(name):
    """regress.py's grading job for ledger key NAME (verifier argv factory, target, source)."""
    sys.path.insert(0, str(W / "tools"))
    import regress  # noqa: E402  (same planner and verifier table as regress.py)
    ledger = json.loads((W / "ledger/esp32c3.json").read_text())
    jobs, _ = regress.plan({name: ledger["entries"][name]}, default_sha=ledger["archive"]["sha256"])
    if not jobs:
        unsweepable(name, "no host verifier: regress.py plans it as board-only "
                          f"(evidence {ledger['entries'][name].get('evidence')})")
    return jobs[0]


def _grade_copy(job, source, receipt_dir):
    """Grade SOURCE (a mutant copy) with JOB's verifier; returns the outcome string."""
    receipt = Path(receipt_dir) / (source.stem + ".json")
    rel = source.relative_to(W)
    argv = ["uv", "run", "-q", "--script", *job["argv"](job["target"], str(rel), str(receipt))]
    proc = subprocess.run(argv, cwd=W, capture_output=True, text=True,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    try:
        data = json.loads(receipt.read_text())
        outcome = data.get("outcome") or data.get("verdict") or "unknown"
    except (OSError, ValueError):
        outcome = "no-receipt"
    finally:
        receipt.unlink(missing_ok=True)
    if proc.returncode and outcome == "accepted":
        outcome = f"exit-{proc.returncode}"
    return outcome


def run_parallel(name, jobs, semantic_only=False):
    """Like run(), but grades mutant copies concurrently and never edits the tracked source."""
    import tempfile
    run_started = time.perf_counter()
    if name not in json.loads((W / "ledger/esp32c3.json").read_text())["entries"]:
        raise SystemExit(f"{name}: not a ledger key")
    job = _ledger_job(name)
    fingerprint = job_fingerprint(job)
    path = W / job["source"]
    original = path.read_text()
    aliases = (job["target"], path.stem)
    try:
        selected, note = select(original, name, semantic_only, aliases=aliases)
    except Unsweepable as reason:
        unsweepable(name, f"{reason} ({job['source']})")
    with tempfile.TemporaryDirectory() as receipts:
        def copy_grade(index, text):
            mutant = path.parent / f"zz_mut_{path.stem}_{os.getpid()}_{index}.c"  # unique per process
            mutant.write_text(text)
            try:
                return _grade_copy(job, mutant, receipts)
            finally:
                mutant.unlink(missing_ok=True)

        baseline_started = time.perf_counter()
        baseline = copy_grade("base", original)
        baseline_seconds = round(time.perf_counter() - baseline_started, 6)
        if baseline != "accepted":
            print(f"{name}: verifier {job['verifier']} did not accept a copy of the unmutated source "
                  f"({baseline}); falling back to the in-place serial sweep", file=sys.stderr)
            return run(name, semantic_only, path, aliases, fingerprint)  # checks baseline first

        def one(item):
            index, (label, text) = item
            started = time.perf_counter()
            return label, copy_grade(index, text), round(time.perf_counter() - started, 6)

        with ThreadPoolExecutor(jobs) as pool:
            results = list(pool.map(one, enumerate(selected)))
    survivors, killed, broken, other = tally([(label, outcome) for label, outcome, _ in results])
    strict = strict_mode()
    summary = {"function": name, "semantic_only": semantic_only, "verifier": job["verifier"],
               "strict": strict, "mode": "strict" if strict else "normal", "parallel_jobs": jobs,
               "mutants": len(results), "killed": killed, "uncompilable": broken,
               "other": other, "survivors": survivors,
               **entry_fields(original, name, aliases),
               "source_sha256": hashlib.sha256(original.encode()).hexdigest(),
               **fingerprint,
               **({"no_mutable_body": note} if note else {}),
               "baseline_seconds": baseline_seconds,
               "elapsed_seconds": round(time.perf_counter() - run_started, 6),
               "mutant_seconds": {label: seconds for label, _, seconds in results}}
    suffix = "-strict" if summary["strict"] else ""
    (S / f"sweep-{name}{suffix}.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "mutant_seconds"}))


FUNCTION = re.compile(r"^[A-Za-z_][^\n;=]*\b(\w+)\s*\([^;{]*\)\s*\{", re.M)


@_rv32
def all_mutants(text, name):
    """Mutants of every function body in the file (static helpers included)."""
    seen = set()
    for m in FUNCTION.finditer(text):
        fn = m.group(1)
        if fn in ("if", "for", "while", "switch"):
            continue
        for label, mutated in mutants(text, fn):
            if mutated not in seen:
                seen.add(mutated)
                yield f"{fn}:{label}", mutated


def grade_direct(target, path, strict):
    receipt = S / (path.stem + ".json")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("C3_STRICT_LOGS", None)  # STRICT alone decides, so the report's mode is what was graded
    if strict:
        env["C3_STRICT_LOGS"] = "1"
    out = subprocess.run(["uv", "run", "-q", "--script", "oracle/rv32/verify.py", target, str(path),
                          "--receipt", str(receipt)], cwd=W, capture_output=True, text=True, env=env)
    try:
        data = json.loads(receipt.read_text())
    except (OSError, ValueError):
        return "no-receipt", None
    finally:
        receipt.unlink(missing_ok=True)
    return data.get("outcome"), data.get("case")


def run_direct(name, target, jobs, every_function, semantic_only, strict):
    run_started = time.perf_counter()
    path = HELPERS / f"{name}.c"
    original = path.read_text()
    baseline_started = time.perf_counter()
    outcome, _ = grade_direct(target, path, strict)
    baseline_seconds = round(time.perf_counter() - baseline_started, 6)
    if outcome != "accepted":
        raise SystemExit(f"{name}: the unmutated source is not accepted ({outcome})")
    selected, note = select(original, name, semantic_only, every_function)

    def one(item):
        index, (label, text) = item
        mutant_started = time.perf_counter()
        mutant = HELPERS / f"zz_mut_{name}_{os.getpid()}_{index}.c"  # unique per process
        mutant.write_text(text)
        try:
            outcome, case = grade_direct(target, mutant, strict)
        finally:
            mutant.unlink(missing_ok=True)
        return label, outcome, case, round(time.perf_counter() - mutant_started, 6)

    with ThreadPoolExecutor(jobs) as pool:
        results = list(pool.map(one, enumerate(selected)))
    survivors, killed, broken, other = tally([(label, outcome) for label, outcome, _, _ in results])
    report = {"function": name, "target": target, "mode": "strict" if strict else "normal",
              "source_sha256": hashlib.sha256(original.encode()).hexdigest(),
              "mutation_source": str(path.relative_to(W)),
              **verifier_fingerprint("oracle/rv32/verify.py", target),
              "strict": strict,
              "all_functions": every_function, "mutants": len(results), "killed": killed,
              "uncompilable": broken, "other": other, "survivors": survivors,
              **({"no_mutable_body": note} if note else {}),
              "killing_case": {label: case for label, outcome, case, _ in results
                               if outcome == "behavior_failure"},
              "baseline_seconds": baseline_seconds,
              "elapsed_seconds": round(time.perf_counter() - run_started, 6),
              "mutant_seconds": {label: seconds for label, _, _, seconds in results}}
    (S / f"direct-{name}{'-strict' if strict else ''}.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({k: v for k, v in report.items()
                      if k not in ("killing_case", "mutant_seconds")}))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--direct"]:
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument("--direct", action="store_true")
        parser.add_argument("-j", "--jobs", type=int, default=8)
        parser.add_argument("--all-functions", action="store_true")
        parser.add_argument("--semantic-only", action="store_true")
        parser.add_argument("--strict", action="store_true",
                            help="grade with C3_STRICT_LOGS=1 (implied when it is already set)")
        parser.add_argument("--target", help="verifier target (default NAME)")
        parser.add_argument("name")
        opts = parser.parse_args(args)
        # --strict, or C3_STRICT_LOGS=1 inherited from the environment (testq --env), grades strict.
        run_direct(opts.name, opts.target or opts.name, opts.jobs, opts.all_functions, opts.semantic_only,
                   opts.strict or strict_mode())
    elif args[:1] == ["--serial"]:
        job = _ledger_job(args[1])
        run(args[1], fingerprint=job_fingerprint(job))  # original in-place sweep
    else:
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument("-j", "--jobs", type=int, default=8)
        parser.add_argument("--semantic-only", action="store_true")
        parser.add_argument("name")
        opts = parser.parse_args(args)
        run_parallel(opts.name, opts.jobs, opts.semantic_only)
