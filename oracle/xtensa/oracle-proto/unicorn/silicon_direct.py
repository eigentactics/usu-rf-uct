#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The silicon FP captures against the Unicorn engine directly, without xtemu in between.

  silicon_direct.py fp CAPTURE_DIR        (local/s3-silicon/fp/cap1 or cap2)
      All 126 fp_vectors families as the board returned them against what the Unicorn engine
      computes.  Four families are expected to differ, for reasons that are not the engine's FPU,
      and each must differ for its reason and no other:
        the two that read PS and WindowBase/WindowStart show the board's state at the call
        (interrupt level, where its window was), which no harness reproduces;
        the CCOUNT family reads the board's clock;
        the unaligned lsi family faults here because the emulated scratch page is outside
        internal DRAM, and must equal the board exactly once that page is declared DRAM.
  silicon_direct.py heldout CAPTURE_DIR   (local/s3-silicon/fp/held1)
      The held-out capture (heldout.py: fresh NaN-weighted divide and square-root vectors and
      unaligned FP loads and stores) against the Unicorn engine, row for row.

heldout.py reproduce shows that Unicorn gives xtemu's committed predictions and heldout.py score
that silicon gave them; this closes the triangle from the third side.
"""
import json, struct, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import fp_silicon, fp_vectors, heldout, xtemu       # noqa: E402

ENTRY_STATE = ("rsil, rsr/wsr/xsr ps", "rsr/wsr/xsr windowbase, windowstart")
CLOCK = "rsr/wsr/xsr ccount"
SCRATCH = "lsi at an unaligned address"


def silicon_rows(blob, r):
    return list(struct.iter_unpack("<4I", blob[r["offset"]:r["offset"] + 16 * r["count"]]))


def fp(capture):
    fams = fp_vectors.families()
    elf, _ = fp_vectors.build(fams)
    results = json.loads((capture / "results.json").read_text())
    blob = (capture / "out.bin").read_bytes()
    same = vectors = bad = 0
    named = []
    for r in results:
        n, fam = r["family"], fams[r["family"]]
        if r["status"] != "ok":
            print(f"#{n} {fam.name}: silicon did not complete ({r['status']})")
            bad += 1
            continue
        silicon = silicon_rows(blob, r)
        rows = fp_silicon.run_model(elf, n, fam, engine="unicorn")
        if rows == silicon:
            same += 1
            vectors += len(silicon)
            continue
        if fam.name.startswith(ENTRY_STATE) or fam.name.startswith(CLOCK):
            # the FPU columns (FSR, BR) must still agree: only the register reads may differ
            ok = not isinstance(rows, str) and all(a[1:3] == b[1:3] for a, b in zip(rows, silicon))
            why = "the board's clock" if fam.name.startswith(CLOCK) else "the board's PS and window at the call"
        elif fam.name.startswith(SCRATCH):
            lo, hi = xtemu.DRAM_LO, xtemu.DRAM_HI
            xtemu.DRAM_LO, xtemu.DRAM_HI = fp_vectors.SCRATCH, fp_vectors.SCRATCH + 0x1000
            try:
                ok = isinstance(rows, str) and "LoadStoreAlignment" in rows and fp_silicon.run_model(elf, n, fam, engine="unicorn") == silicon
            finally:
                xtemu.DRAM_LO, xtemu.DRAM_HI = lo, hi
            why = "the scratch page is outside internal DRAM here; identical to the board once it is declared DRAM"
        else:
            ok, why = False, "UNEXPECTED"
        named.append(fam.name)
        bad += not ok
        print(f"#{n} {fam.name}: differs from the board, {'as expected' if ok else 'NOT as expected'}: {why}")
    print(f"silicon FP capture {capture.name}: the Unicorn engine equals the board on {same} of {len(results)} families "
          f"({vectors} vectors); {len(named)} differ for named reasons that are not the FPU model")
    return bad or len(named) != 4


def held(capture):
    results = json.loads((capture / "results.json").read_text())
    blob = (capture / "out.bin").read_bytes()
    computed = heldout.predictions("unicorn")
    total = miss = families = 0
    for r in results:
        rows = computed[str(r["family"])]["rows"]
        if r["status"] != "ok" or isinstance(rows, str):
            print(f"#{r['family']}: silicon {r['status']}; unicorn {'faults: ' + rows[:80] if isinstance(rows, str) else 'completes'}")
            miss += 1
            continue
        silicon = ["%08x %08x %08x %08x" % row for row in silicon_rows(blob, r)]
        differing = [i for i, (a, b) in enumerate(zip(rows, silicon)) if a != b] if len(rows) == len(silicon) else list(range(len(silicon)))
        total += len(silicon)
        miss += len(differing)
        families += not differing
        if differing:
            print(f"#{r['family']} {computed[str(r['family'])]['name']}: {len(differing)} of {len(silicon)} differ; first: unicorn "
                  f"{rows[differing[0]]} silicon {silicon[differing[0]]}")
    print(f"held-out capture {capture.name}: the Unicorn engine equals the board on {total - miss} of {total} vectors, "
          f"{families} of {len(results)} families")
    return miss


if __name__ == "__main__":
    sys.exit(1 if {"fp": fp, "heldout": held}[sys.argv[1]](Path(sys.argv[2])) else 0)
