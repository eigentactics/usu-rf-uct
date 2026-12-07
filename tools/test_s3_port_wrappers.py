# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the Xtensa (S3) wrappers of RV32 register-forwarding tail calls forward every argument.

Several C3 MAC sources enter their body through an RV32 asm `tail IMPL`, which hands IMPL every argument register
unchanged.  The S3 build replaces that with a C wrapper under `#ifndef __riscv`.  If the wrapper takes fewer
parameters than IMPL, or passes a constant where RV32 forwards a register, it drops an argument.
pm_process_tim did exactly that: `pm_process_tim(a0) { return impl(a0, 0); }` lost the caller's multicast flag, so
an S3 station in modem sleep never stayed awake for DTIM broadcasts (deliverable 4b, evidence/s3-mac-dtim-01).

This test requires each such wrapper to pass IMPL exactly its own parameters, as many as IMPL's prototype takes.
The only exception is an audited entry in ALLOWED, with its reason.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "targets/esp32c3/baseline/main"

# Wrappers that pass a constant 0 where the RV32 tail call forwards a0, audited 2026-12-06 (s3 lane, 4b).  In each,
# IMPL's parameter only models the leftover RV32 a0 value: it is returned unchanged on an early exit, or forwarded to
# a callee that does not read it.  It is never a real argument, so the S3 behaviour does not depend on it.
ALLOWED = {
    "pm_sleep": "leftover a0: returned on the early exit, then overwritten by ppCheckTxQIdle/ppCheckTxIdle before any use",
    "pm_stop": "leftover a0: pm_stop takes no argument; entry_a0 is only the value returned when nothing runs",
    "pm_on_channel": "leftover a0: returned on the early exits, then overwritten by pm_go_to_wake",
    "pm_off_channel": "leftover a0: threaded through the RV32 call-boundary views (call_osi_a0) of callees that take no argument",
    "pm_deattach": "leftover a0: the inactive path returns the caller's a0 unchanged; no use as an argument",
    "pm_enable_keep_alive_timer": "leftover a0: the zero-delay path returns without writing a0; no use as an argument",
    "pm_enable_disconnected_sleep_delay_timer": "leftover a0: the early exit leaves a0 unchanged; the arm path returns the callback's a0",
    "pm_active_timeout_process": ("leftover a0: returned on the early exit, or passed to pm_enable_active_timer, which is "
                                  "declared and defined `uint32_t pm_enable_active_timer(void)` and never reads it; then "
                                  "overwritten by ppCheckTxIdle"),
}
BLOCK = re.compile(r"#ifndef __riscv\n(.*?)#else[^\n]*\n(.*?)#endif", re.S)
WRAPPER = re.compile(r"^[\w\s\*]*?\b(\w+)\s*\(([^)]*)\)\s*\{\s*return\s+(\w+)\s*\(([^)]*)\)\s*;\s*\}", re.M)


def params(text):
    text = text.strip()
    if text in ("", "void"):
        return []
    return [re.findall(r"\w+", part)[-1] if re.findall(r"\w+", part) else "" for part in text.split(",")]


def arity(source, name):
    """The number of parameters in a prototype or definition of NAME in SOURCE (None if not found)."""
    found = re.search(rf"\b{re.escape(name)}\s*\(([^)]*)\)\s*(?:__asm__\([^)]*\)\s*)?(?:__attribute__\(\(.*?\)\)\s*)?[;{{]", source, re.S)
    return len(params(found.group(1))) if found else None


def findings():
    out = []
    for path in sorted(SOURCES.rglob("*.c")):
        source = path.read_text(errors="replace")
        for xtensa, riscv in BLOCK.findall(source):
            tails = set(re.findall(r"\btail\s+(\w+)", riscv))
            for wrapper, formals, target, actuals in WRAPPER.findall(xtensa):
                if target not in tails:
                    continue
                formal, actual = params(formals), [a.strip() for a in actuals.split(",") if a.strip()]
                want = arity(source, target)
                ok = want is not None and len(actual) == want and actual == formal[:len(actual)] and len(formal) == want
                if not ok and wrapper not in ALLOWED:
                    out.append(f"{path.relative_to(ROOT)}: {wrapper}({formals.strip()}) -> {target}({', '.join(actual)}); "
                               f"{target} takes {want}")
    return out


class S3PortWrappers(unittest.TestCase):
    def test_every_tail_call_wrapper_forwards_its_arguments(self):
        self.assertEqual(findings(), [])

    def test_the_allowlist_is_still_needed_and_has_reasons(self):
        names = set()
        for path in sorted(SOURCES.rglob("*.c")):
            for xtensa, riscv in BLOCK.findall(path.read_text(errors="replace")):
                tails = set(re.findall(r"\btail\s+(\w+)", riscv))
                names |= {w for w, _, t, _ in WRAPPER.findall(xtensa) if t in tails}
        self.assertTrue(set(ALLOWED) <= names, sorted(set(ALLOWED) - names))
        self.assertTrue(all(len(reason) > 30 for reason in ALLOWED.values()))

    def test_the_pm_process_tim_defect_is_caught(self):
        source = (SOURCES / "rate_helpers/pm_process_tim.c").read_text()
        broken = source.replace("uint32_t pm_process_tim(uint32_t a0, uint32_t a1) { return pm_process_tim_impl(a0, a1); }",
                                "uint32_t pm_process_tim(uint32_t a0) { return pm_process_tim_impl(a0, 0); }")
        self.assertNotEqual(broken, source)
        xtensa, riscv = BLOCK.findall(broken)[0]
        wrapper, formals, target, actuals = WRAPPER.findall(xtensa)[0]
        self.assertEqual((wrapper, target), ("pm_process_tim", "pm_process_tim_impl"))
        self.assertIn(target, re.findall(r"\btail\s+(\w+)", riscv))
        self.assertNotEqual([a.strip() for a in actuals.split(",")], params(formals))


if __name__ == "__main__":
    unittest.main()
