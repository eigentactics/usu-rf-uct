#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""oracle_demo.py's differential harness on both engines, on the three retail ESP32-S3 libphy bodies.

The harness (oracle_demo.Machine) is the same code for both; only the CPU under it changes.  Per
body and per window pass (clean, deep, forced): every case's observation record (return value,
arena hash, ordered callee calls with their arguments, MMIO stores and loads, unaligned accesses)
must be identical between xtemu and Unicorn for the retail image, the candidate C and the retail
opcode mutation; the branch-edge sets and the instruction count must be identical; the candidate
must be accepted and the mutation caught on both; and every wrong-C mutant must be rejected by
both at the same case and key.

Usage: test_oracle_demo.py [--fast | --exact]
  --fast   Unicorn without per-instruction hooks (hooks only on the pages that hold stubs)
  --exact  Unicorn with one hook per callee address, as oracle/rv32/verify.py hooks RV32
Both skip the branch-edge and instruction-count comparison, which need per-instruction hooks.
"""
import hashlib, sys, time, types
from uxt_test import check, finish, xtemu, ucxt
import oracle_demo as od

exact = "--exact" in sys.argv
fast = "--fast" in sys.argv or exact
ENGINES = {"xtemu": xtemu,
           "unicorn": types.SimpleNamespace(Xt=lambda: ucxt.UcXt(trace_all=not fast, exact=exact), XtFault=xtemu.XtFault,
                                            M32=xtemu.M32)}


def digest(value):
    return hashlib.sha256(repr(value).encode()).hexdigest()[:12]


def where(verdict):
    """'case N [pass] key' of a first_difference() verdict; the fault wording after it differs by engine."""
    return None if verdict is None else verdict.split(":")[0]


def main():
    for target, spec in od.TARGETS.items():
        directory = od.HERE / "demo/build" / target
        source = (od.HERE / f"demo/cand_{target}.c").read_text()
        cases, void = spec["cases"](), spec["void"]
        functions = od.build(directory, spec["member"], target, od.HERE / f"demo/cand_{target}.c")
        seen = {}
        for name, engine in ENGINES.items():
            od.xtemu = engine
            started = time.perf_counter()
            images = {"retail": od.Machine(directory / "retail.elf", target, functions, track=not fast),
                      "candidate": od.Machine(directory / "candidate.elf", target, functions),
                      "mutated": od.Machine(directory / "retail.elf", target, functions, mutate=spec["mutation"])}
            record, windows = {}, {}
            for image, machine in images.items():
                for mode in od.MODES:
                    before = machine.xt.spills, machine.xt.fills
                    record[image, mode] = [od.observe(machine, case, i, void, mode) for i, case in enumerate(cases)]
                    if image == "retail":
                        windows[mode] = (machine.xt.spills - before[0], machine.xt.fills - before[1])
            retail = images["retail"]
            seen[name] = dict(record=record, windows=windows, edges={pc: sorted(n) for pc, n in retail.edges.items()},
                              icount=retail.xt.icount, elapsed=time.perf_counter() - started,
                              faults=sum("fault" in o for (image, mode), rows in record.items() if image != "mutated" for o in rows),
                              accepted=all(record["retail", m] == record["candidate", m] for m in od.MODES),
                              caught=any(record["retail", m] != record["mutated", m] for m in od.MODES))
        x, u = seen["xtemu"], seen["unicorn"]
        differing = [key for key in x["record"] if x["record"][key] != u["record"][key]]
        for image, mode in differing[:2]:
            for index, (a, b) in enumerate(zip(x["record"][image, mode], u["record"][image, mode])):
                if a != b:
                    keys = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
                    print(f"      first difference: {image} [{mode}] case {index} keys {keys}\n         xtemu   "
                          f"{str({k: a.get(k) for k in keys})[:260]}\n         unicorn {str({k: b.get(k) for k in keys})[:260]}")
                    break
        check(not differing and not x["faults"] and not u["faults"] and x["accepted"] and u["accepted"] and x["caught"] and u["caught"]
              and x["windows"] == u["windows"] and (fast or (x["edges"] == u["edges"] and x["icount"] == u["icount"])),
              f"{target}: {len(cases)} cases x {len(od.MODES)} window passes x 3 images: observation records identical "
              f"({len(x['record']) - len(differing)} of {len(x['record'])} record sets, sha {digest(sorted(x['record'].items()))} / "
              f"{digest(sorted(u['record'].items()))}); candidate accepted {x['accepted']}/{u['accepted']}; retail mutation caught "
              f"{x['caught']}/{u['caught']}; overflows/underflows by pass "
              + ", ".join(f"{m} {x['windows'][m][0]}/{x['windows'][m][1]} vs {u['windows'][m][0]}/{u['windows'][m][1]}" for m in od.MODES)
              + ("" if fast else f"; branch edges {'identical' if x['edges'] == u['edges'] else 'DIFFER'} ({len(x['edges'])} branches); "
                                 f"instructions {x['icount']}/{u['icount']}")
              + f"; time {x['elapsed']:.2f}s / {u['elapsed']:.2f}s")
        rejected = 0
        for label, edits in spec["mutants"].items():
            text = source
            for old, new in (edits if isinstance(edits[0], tuple) else (edits,)):
                assert old in text, (target, label)
                text = text.replace(old, new)
            (directory / "mutant.c").write_text(text)
            od.build(directory, spec["member"], target, directory / "mutant.c")
            verdicts = {}
            for name, engine in ENGINES.items():
                od.xtemu = engine
                retail = od.Machine(directory / "retail.elf", target, functions)
                verdicts[name] = od.first_difference(cases, retail, od.Machine(directory / "candidate.elf", target, functions), void)
            ok = verdicts["xtemu"] is not None and where(verdicts["xtemu"]) == where(verdicts["unicorn"])
            rejected += ok
            if not ok:
                check(False, f"{target} wrong C [{label}]: xtemu {verdicts['xtemu']}; unicorn {verdicts['unicorn']}")
        check(rejected == len(spec["mutants"]), f"{target}: {rejected} of {len(spec['mutants'])} wrong-C mutants rejected by both engines "
                                                 f"at the same case, pass and key")
    finish()


if __name__ == "__main__":
    main()
