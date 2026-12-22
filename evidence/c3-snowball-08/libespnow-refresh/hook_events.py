#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""What tools/hook_audit.py saw short of a hit, and the value-check inputs (espnow-refresh, 2026-12-21).

hook_audit.py reports no read / foreign write / re-read hit in any libespnow body. This wrapper
runs the same instrumentation and, per body, also tallies what the audit saw before its last
step: every foreign write (Python hook `P` or out-of-body guest store `G`) by writer, and the
"half windows" (a foreign write that changed a byte the body had read or written before, whether
or not the body read it again), and "consumed" writes: bytes a foreign write changed that the body
then reads (first read or re-read), counted per byte, by writer and reading body pc. Consumed
writes are the input to the value check (the 2026-12-19 synthetic-output rule). Last, "unwritten
reads": after a stubbed call, body reads of bytes within WINDOW above one of the call's pointer
arguments (within the callee's arity) that nothing changed since the call (candidate
out-parameters the hook leaves alone). A body whose hooks write nothing it touched cannot have a
hit; a half window that is never re-read is not a hit either (the body does not branch on it
again).

    uv run --script evidence/c3-snowball-08/libespnow-refresh/hook_events.py NAME... --out DIR
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import hook_audit  # noqa: E402

TALLY = {}
base_analyse = hook_audit.analyse


def analyse(events):
    name = CURRENT[0]
    t = TALLY.setdefault(name, {"foreign_writes": collections.Counter(), "half_windows": collections.Counter(),
                                "consumed": collections.Counter()})
    outparams(events)
    events = [ev for ev in events if ev[0] != "C"]
    touched = set()
    written = {}  # byte -> foreign writer of its current value
    for ev in events:
        if ev[0] == "R":
            for b in range(ev[2], ev[2] + ev[3]):
                if b in written:
                    t["consumed"][f"{written.pop(b)} -> body {ev[1]:#x}"] += 1
        if ev[0] in ("R", "B"):
            touched.update(range(ev[2], ev[2] + ev[3]))
            if ev[0] == "B":
                for b in range(ev[2], ev[2] + ev[3]):
                    written.pop(b, None)
        else:
            _, writer, address, size, old, new = ev
            kind = "python" if ev[0] == "P" else "guest"
            t["foreign_writes"][f"{kind} {writer}"] += 1
            if any(old[i] != new[i] and address + i in touched for i in range(size)):
                t["half_windows"][f"{kind} {writer}"] += 1
            for i in range(size):
                if old[i] != new[i]:
                    written[address + i] = f"{kind} {writer}"
    return base_analyse(events)


CURRENT = [None]
hook_audit.analyse = analyse
WINDOW = 0x100  # bytes above a pointer argument treated as reachable through it


def outparams(events):
    """Body reads, after a stubbed call, of bytes within WINDOW above one of the call's pointer
    arguments that neither the body (since the call) nor any foreign write changed: candidate
    out-parameters the fixture leaves as they were (arena fill, stack leftovers, caller values)."""
    t = TALLY[CURRENT[0]].setdefault("unwritten_reads", collections.Counter())
    owner = {}  # byte -> (callee, k, offset) of the latest call whose argument window holds it
    for ev in events:
        if ev[0] == "C":
            _, callee, args = ev
            for k, v in enumerate(args):
                if v >= 0x1000:
                    for b in range(v, v + WINDOW):
                        owner[b] = (callee, k, b - v)
        elif ev[0] == "R":
            for b in range(ev[2], ev[2] + ev[3]):
                o = owner.pop(b, None)
                if o is not None:
                    t[f"{o[0]} a{o[1]}+{o[2] & ~3:#x} -> body {ev[1]:#x}"] += 1
        else:  # a body store or a foreign write settles the byte
            for b in range(ev[2], ev[2] + ev[3]):
                owner.pop(b, None)


def wrap_observe(module):
    base = module.observe

    def observe(machine, callback, arena, cpu, rv_mod):
        cur = hook_audit.REC.current
        if cur is not None and cur[0] is machine:
            # Only the callee's own arguments (wave48_callbacks.ARITY, default 2 as observe() uses);
            # registers past its arity are leftovers, not pointers it receives.
            n = min(module.ARITY.get(callback, 2), 8)
            regs = [cpu.reg_read(rv_mod.UC_RISCV_REG_A0 + k) for k in range(n)]
            cur[2].append(("C", callback, regs))
        return base(machine, callback, arena, cpu, rv_mod)
    module.observe = observe


def main():
    out = Path(sys.argv[sys.argv.index("--out") + 1])
    names = [n for n in sys.argv[1:sys.argv.index("--out")]]
    out.mkdir(parents=True, exist_ok=True)
    verify = hook_audit.load_verify()
    hook_audit.install(verify)
    wrap_observe(verify.wave48_callbacks)
    for name in names:
        CURRENT[0] = name
        hook_audit.REC.runs = []
        receipt = out / f"{name}.receipt.json"
        sys.argv = ["verify.py", name, "--receipt", str(receipt)]
        try:
            verify.main()
        except SystemExit:
            pass
        hits = sum(len(r["hits"]) for r in hook_audit.REC.runs)
        t = TALLY.get(name, {"foreign_writes": {}, "half_windows": {}})
        print(name, len(hook_audit.REC.runs), "hits", hits, "foreign", sum(t["foreign_writes"].values()),
              "half", sum(t["half_windows"].values()),
              "consumed", sum(t.get("consumed", {}).values()),
              "unwritten", sum(t.get("unwritten_reads", {}).values()), flush=True)
    (out / "events.json").write_text(json.dumps(
        {n: {k: dict(sorted(v.items())) for k, v in t.items()} for n, t in sorted(TALLY.items())}, indent=1) + "\n")


if __name__ == "__main__":
    main()
