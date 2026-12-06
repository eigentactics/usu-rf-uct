#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Negative controls for the Unicorn engine: switch off one measured behaviour at a time and show
which acceptance checks then fail.

Each control makes the engine wrong in one named way through an environment switch that ucxt.py
passes to the engine (UXT_MODEL, UXT_UNALIGNED, UXT_GUEST_EXC); nothing is rebuilt and no check
is changed.  A control is good when the checks listed for it fail and every other check still
passes: the behaviour is load-bearing, and the damage is confined to what it should touch.
With no switch every check must pass.  The script fails if the observed pattern is not the
expected one.

Usage: negative_controls.py CAPTURE.log [--harness CHECKOUT] [--only TEXT]
  CAPTURE.log  the silicon run that run_si_probes.py compares (local/s3-silicon/s2-run4-iram.log)
  --harness    a checkout of the S3 harness (branch agent/s3-harness): adds the check `harness`,
               harness_xcheck.py on its phy_demo and coexist families
"""
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTO = HERE.parent

CHECKS = {   # name -> command, run in the oracle-proto directory
    "vectors": ["run_vectors.py", "--engine", "unicorn"],
    "fp_vectors": ["fp_vectors.py", "--unicorn"],
    "torture_fp": ["run_torture_fp.py", "--engine", "unicorn"],
    "si_probes": ["run_si_probes.py", "{log}", "--engines", "xtemu,unicorn"],
    "heldout": ["heldout.py", "reproduce", "results/silicon/heldout-predictions.json", "unicorn"],
    "regions": ["unicorn/test_regions.py"],
    "handlers": ["unicorn/test_handlers.py"],
    "engine": ["unicorn/test_engine.py"],
    "faults": ["unicorn/test_faults.py"],
}
# fp_vectors and heldout both write torture/fpv.elf; the tests in unicorn/ share unicorn/build/probes.elf
GROUPS = (("vectors", "fp_vectors", "torture_fp", "si_probes", "regions", "harness"), ("heldout", "handlers"), ("engine",), ("faults",))
CONTROLS = [   # (what is switched off, environment, the checks that must then fail)
    ("nothing (baseline)", {}, set()),
    ("unaligned access by region -> QEMU's masking", {"UXT_UNALIGNED": "mask"},
     {"vectors", "fp_vectors", "heldout", "regions", "engine", "faults"}),
    ("unaligned access by region -> fault everywhere", {"UXT_UNALIGNED": "fault"}, {"fp_vectors", "heldout", "regions", "engine"}),
    ("instruction-bus RAM rules", {"UXT_MODEL": "0x800"}, {"regions", "faults"}),
    ("alloca exception into the guest handler", {"UXT_GUEST_EXC": "0"}, {"si_probes", "handlers", "engine"}),
    ("NaN: last operand -> first operand", {"UXT_MODEL": "0x1"}, {"fp_vectors"}),
    ("signaling NaNs (quieting, Invalid)", {"UXT_MODEL": "0x4"}, {"fp_vectors", "torture_fp", "heldout"}),
    ("FSR flags", {"UXT_MODEL": "0x8"}, {"fp_vectors", "torture_fp", "heldout"}),
    ("FCR/FSR: all bits read back -> QEMU 5.0.1's fields", {"UXT_MODEL": "0x10"}, {"fp_vectors", "engine"}),
    ("tininess after rounding -> before", {"UXT_MODEL": "0x40"}, {"fp_vectors", "torture_fp"}),
    ("fused madd.s/msub.s -> product rounded first", {"UXT_MODEL": "0x80"}, {"fp_vectors", "torture_fp"}),
    ("measured divide/square-root NaN rule -> the arithmetic rule", {"UXT_MODEL": "0x100"}, {"fp_vectors", "heldout"}),
    ("const.s and the div0.s family (as QEMU 5.0.1)", {"UXT_MODEL": "0x200"},
     {"fp_vectors", "torture_fp", "heldout", "faults", "engine"}),
    ("lsip/ssip/lsxp/ssxp (as QEMU 5.0.1)", {"UXT_MODEL": "0x400"}, {"fp_vectors", "heldout", "regions"}),
    ("a hook's window writes take effect at once -> the translated block runs on", {"UXT_MODEL": "0x1000"}, {"engine", "harness"}),
    ("one hook call per instruction -> again after each guest-handled exception", {"UXT_MODEL": "0x2000"},
     {"engine", "handlers", "harness"}),
    ("memory writes reach translated code -> stock Unicorn's stale blocks", {"UXT_STALE_CODE": "1"}, {"engine", "harness"}),
]


def run(command, env, log):
    argv = [sys.executable, "-B"] + [part.replace("{log}", log) for part in command]
    done = subprocess.run(argv, cwd=PROTO, env=dict(os.environ, **env), capture_output=True, text=True)
    lines = [l.strip() for l in (done.stdout + done.stderr).splitlines()]
    hint = next((l for l in lines if any(k in l for k in ("FAIL ", "WRONG", "DIFFER", "differ;", "FAULT", "fault:", "Traceback",
                                                           "reproduced;"))
                 and "0 differ" not in l and not l.startswith("ok")), "")
    return done.returncode == 0, hint


def main():
    argv = sys.argv[1:]
    only = argv[argv.index("--only") + 1] if "--only" in argv else ""
    harness = argv[argv.index("--harness") + 1] if "--harness" in argv else None
    log = str(Path(argv[0]).resolve())
    if harness:
        CHECKS["harness"] = ["unicorn/harness_xcheck.py", str(Path(harness).resolve()), "--family", "phy_demo", "--family", "coexist"]
    bad = 0
    started = time.perf_counter()
    for label, env, expected in CONTROLS:
        if only not in label:
            continue
        failed, hints = set(), {}
        for group in GROUPS:                 # checks in one group write no file another one reads
            with ThreadPoolExecutor(max_workers=len(group)) as pool:
                names = [name for name in group if name in CHECKS]
                for name, (ok, hint) in zip(names, pool.map(lambda name: run(CHECKS[name], env, log), names)):
                    if not ok:
                        failed.add(name)
                        hints[name] = hint
        good = failed == expected & set(CHECKS)
        bad += not good
        switch = " ".join(f"{k}={v}" for k, v in env.items()) or "no switch"
        print(f"{'ok  ' if good else 'BAD '} {label} [{switch}]: fails {', '.join(sorted(failed)) or 'nothing'}"
              + ("" if good else f"; expected {', '.join(sorted(expected & set(CHECKS))) or 'nothing'}"))
        for name in sorted(failed):
            print(f"        {name}: {hints[name][:150]}")
        sys.stdout.flush()
    print(f"{'PASS' if not bad else 'FAIL'}: {len(CONTROLS) - 1} controls x {len(CHECKS)} checks, {bad} unexpected patterns, "
          f"{time.perf_counter() - started:.0f}s")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
