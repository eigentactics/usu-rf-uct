#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Held-out check of rules inferred from the phase 2 FP silicon run (the integrator's condition).

The divide/square-root NaN rule (SILICON_QUESTIONS divsqrt_nan) and unaligned lsi in DRAM were fitted
to fp_vectors families 20-23 and 125.  This file makes FRESH vectors (seed below, never used before):
  * thousands of divide and square-root operands weighted toward NaN: both operands NaN, sNaN and
    qNaN, every sign combination, payload extremes, NaN against zero, infinity, denormals and normals,
    in all four rounding modes; they run through the same routines as families 20-23;
  * unaligned FP loads and stores at offsets and immediates the fit never saw: lsi, ssi, lsx, lsip at
    base + 1, 2, 3 with several immediates (new routines, appended after the fp_vectors families).

  heldout.py predict OUT.json     xtemu's predictions, written (and committed) BEFORE the board run
  heldout.py inputs OUT.bin       the board inputs, in silicon_fp/fp_serial.py's format
  heldout.py score CAPTURE_DIR PREDICTIONS.json
  heldout.py reproduce PREDICTIONS.json ENGINE
                                  run the same vectors on another engine (unicorn: the Unicorn build,
                                  unicorn/ on PYTHONPATH) and require every committed prediction, row for row
"""
import json, random, struct, sys
from pathlib import Path
import xtemu, fp_vectors, fp_silicon

SEED = 0x20261204
DIV_FAMS, SQRT_FAMS = (20, 21), (22, 23)


def nan(rng, sign=None, quiet=None):
    payload = rng.choice([1, 2, 3, 0x1FFFFF, 0x200000, 0x3FFFFE, 0x3FFFFF, 0x2AAAAA, 0x155555,
                          rng.randrange(1, 0x400000)])
    q = rng.random() < 0.5 if quiet is None else quiet
    s = rng.random() < 0.5 if sign is None else sign
    return (0x80000000 if s else 0) | 0x7F800000 | (0x400000 if q else 0) | payload


def other(rng):
    return rng.choice([0, 0x80000000, 0x7F800000, 0xFF800000, 0x3F800000, 0xBF800000, 0x00000001, 0x80000001,
                       0x007FFFFF, 0x807FFFFF, 0x7F7FFFFF, 0xFF7FFFFF, 0x00800000, rng.getrandbits(32) & 0xBF7FFFFF])


def ctl(rng):
    return rng.randrange(4) | rng.getrandbits(16) << 16


def div_vectors(rng, n):
    out = []
    for i in range(n):
        kind = i % 4
        if kind == 0:                                   # both NaN, every sign / quiet combination
            a = nan(rng, sign=bool(i & 4), quiet=bool(i & 8)); b = nan(rng, sign=bool(i & 16), quiet=bool(i & 32))
        elif kind == 1:
            a, b = nan(rng), other(rng)
        elif kind == 2:
            a, b = other(rng), nan(rng)
        else:                                           # numeric controls, so a NaN-only fit cannot pass
            a, b = rng.getrandbits(32), rng.getrandbits(32)
        out.append((a, b, 0, ctl(rng)))
    return out


def sqrt_vectors(rng, n):
    out = []
    for i in range(n):
        x = nan(rng, sign=bool(i & 1), quiet=bool(i & 2)) if i % 3 else rng.getrandbits(32)
        out.append((x, 0, 0, ctl(rng)))
    return out


def unaligned_families(rng):
    fams = []
    def add(name, body, count=40):
        vec = [(rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32) & 0x7F7FFFFF, ctl(rng)) for _ in range(count)]
        fams.append(fp_vectors.Family(name, body, vec, lambda v: None, unicorn=None, reference="held-out"))
    for k in (1, 2, 3):
        for imm in (0, 4, 252):
            pre = [f"s32i a8, a5, {imm}", f"s32i a9, a5, {imm + 4}", f"addi a12, a5, {k}"]
            add(f"held-out lsi base+{k} imm {imm}", pre + [f"lsi f3, a12, {imm}", "rfr a13, f3"])
            add(f"held-out ssi base+{k} imm {imm}", pre + ["wfr f3, a10", f"ssi f3, a12, {imm}", "memw",
                                                         f"l32i a13, a5, {imm}", f"l32i a14, a5, {imm + 4}"])
        add(f"held-out lsx base+{k} index 8", [f"s32i a8, a5, 8", f"s32i a9, a5, 12", f"addi a12, a5, {k}",
                                                "movi a15, 8", "lsx f3, a12, a15", "rfr a13, f3"])
        add(f"held-out lsip base+{k} imm 16", [f"s32i a8, a5, 0", f"s32i a9, a5, 4", f"addi a12, a5, {k}",
                                                "lsip f3, a12, 16", "rfr a13, f3", "sub a14, a12, a5"])
    return fams


def build():
    rng = random.Random(SEED)
    base = fp_vectors.families()
    reuse = {n: div_vectors(rng, 3000) for n in DIV_FAMS}
    reuse.update({n: sqrt_vectors(rng, 1200) for n in SQRT_FAMS})
    extra = unaligned_families(rng)
    return base, reuse, extra


def plan():
    """[(family index in the image, Family with held-out vectors)]"""
    base, reuse, extra = build()
    out = []
    for n, vec in reuse.items():
        f = base[n]
        out.append((n, fp_vectors.Family(f.name + " [held-out]", f.body, vec, None)))
    out += [(len(base) + i, f) for i, f in enumerate(extra)]
    return out


def predictions(engine="xtemu"):
    base, _, extra = build()
    elf, _ = fp_vectors.build(base + extra)
    lo, hi = xtemu.DRAM_LO, xtemu.DRAM_HI
    xtemu.DRAM_LO, xtemu.DRAM_HI = fp_vectors.SCRATCH, fp_vectors.SCRATCH + 0x1000   # the board's scratch is DRAM
    try:
        pred = {}
        for n, fam in plan():
            rows = fp_silicon.run_model(elf, n, fam, engine=engine)
            pred[str(n)] = dict(name=fam.name, rows=rows if isinstance(rows, str) else ["%08x %08x %08x %08x" % r for r in rows])
    finally:
        xtemu.DRAM_LO, xtemu.DRAM_HI = lo, hi
    return pred


def predict(path):
    pred = predictions()
    Path(path).write_text(json.dumps(dict(seed=SEED, xtemu_model=xtemu.MODEL, predictions=pred), indent=0))
    print(f"{sum(len(p['rows']) for p in pred.values())} predictions for {len(pred)} families -> {path}")


def reproduce(path, engine):
    """The committed predictions against a fresh run on `engine`: families and rows that differ."""
    committed = json.loads(Path(path).read_text())
    assert committed["seed"] == SEED
    want, got = committed["predictions"], predictions(engine)
    total = miss = bad_families = 0
    for key in sorted(want, key=int):
        w, g = want[key]["rows"], got.get(key, {}).get("rows")
        if isinstance(w, str) or isinstance(g, str) or g is None:
            same = isinstance(w, str) and isinstance(g, str)       # both fault (no committed prediction is a fault)
            bad = [] if same else [0]
            count = 1
            detail = f"committed {str(w)[:60]}; {engine} {str(g)[:60]}"
        else:
            count = len(w)
            bad = [i for i, (a, b) in enumerate(zip(w, g)) if a != b] if len(w) == len(g) else list(range(len(w)))
            detail = f"first miss vector {bad[0]}: committed {w[bad[0]]} {engine} {g[bad[0]]}" if bad else ""
        total += count
        miss += len(bad)
        bad_families += bool(bad)
        if bad:
            print(f"#{key} {want[key]['name']}: {count - len(bad)} of {count} reproduced; {detail}")
    print(f"held-out: {engine} reproduces {total - miss} of {total} committed predictions in {len(want) - bad_families} of "
          f"{len(want)} families ({path})")
    return miss


def inputs(path):
    with open(path, "wb") as f:
        for n, fam in plan():
            f.write(struct.pack("<II", n, len(fam.vectors)))
            f.write(b"".join(struct.pack("<4I", *v) for v in fam.vectors))


def score(capture, predictions):
    capture = Path(capture)
    pred = json.loads(Path(predictions).read_text())["predictions"]
    results = json.loads((capture / "results.json").read_text())
    blob = (capture / "out.bin").read_bytes()
    total = miss = 0
    for r in results:
        p = pred[str(r["family"])]
        if r["status"] != "ok":
            print(f"#{r['family']} {p['name']}: SILICON {r['status']} {r['note'][:120]}; predicted "
                  f"{'fault' if isinstance(p['rows'], str) else 'values'}")
            miss += 1
            continue
        si = ["%08x %08x %08x %08x" % row for row in struct.iter_unpack("<4I", blob[r["offset"]:r["offset"] + 16 * r["count"]])]
        bad = [i for i, (a, b) in enumerate(zip(p["rows"], si)) if a != b] if not isinstance(p["rows"], str) else list(range(len(si)))
        total += len(si)
        miss += len(bad)
        print(f"#{r['family']} {p['name']}: {len(si) - len(bad)} of {len(si)} as predicted"
              + (f"; first miss vector {bad[0]}: predicted {p['rows'][bad[0]] if not isinstance(p['rows'], str) else p['rows']} silicon {si[bad[0]]}" if bad else ""))
    print(f"held-out: {total - miss} of {total} vectors exactly as xtemu predicted before the run")
    return miss


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "predict":
        predict(sys.argv[2])
    elif cmd == "inputs":
        inputs(sys.argv[2])
    elif cmd == "reproduce":
        sys.exit(1 if reproduce(sys.argv[2], sys.argv[3]) else 0)
    else:
        sys.exit(1 if score(sys.argv[2], sys.argv[3]) else 0)
