#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Run the per-instruction vectors (gen_vectors.py) under xtemu and compare with the reference model.

Usage: run_vectors.py [--engine xtemu|unicorn] [--dump out.json]
  Builds vectors/xv.elf from vectors/xv.S, calls xv_run(in, out, scratch) through a synthetic call8,
  and checks every output word against xv.json.  The fault vectors run one by one and must fault
  with the named class.  --dump writes the raw outputs, so engines and silicon can be diffed
  directly; the sha256 of the output block is the vector-suite digest.
"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
import xtemu, xtelf
from run_torture import call, STACK_LO, STACK_HI

HERE = Path(__file__).resolve().parent
OUT, SCRATCH = 0x3FCB0000, 0x3FCAF000


def build():
    vec = HERE / "vectors"
    cc = ["xtensa-esp32s3-elf-gcc", "-nostdlib", "-T", str(HERE / "torture/link.ld"), "-Wl,-e,xv_run"]
    subprocess.run(cc + ["-o", vec / "xv.elf", vec / "xv.S"], check=True)
    return xtelf.Elf(vec / "xv.elf"), json.loads((vec / "xv.json").read_text())


def machine(engine, elf):
    if engine == "xtemu":
        xt = xtemu.Xt()
    else:
        import ucxt                                   # the Unicorn adapter, on hosts that have the build
        xt = ucxt.UcXt()
    xt.mem_map(STACK_LO, STACK_HI - STACK_LO)
    xt.mem_map(SCRATCH, 0x1000)
    xt.mem_map(OUT, 0x10000)
    elf.load(xt)
    return xt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="xtemu")
    ap.add_argument("--dump")
    args = ap.parse_args()
    elf, manifest = build()
    xt = machine(args.engine, elf)
    count = manifest["count"]
    try:
        call(xt, elf.symbols["xv_run"][0], [elf.symbols["xv_in"][0], OUT, SCRATCH], count=2_000_000)
    except Exception as fault:
        print(f"{args.engine}: xv_run did not complete: {fault}")
        sys.exit(1)
    raw = xt.mem_read(OUT, 4 * count)
    got = [int.from_bytes(raw[4 * i:4 * i + 4], "little") for i in range(count)]
    bad = [(v, g) for v, g in zip(manifest["vectors"], got) if v["expect"] is not None and g != v["expect"]]
    by = {}
    for v in manifest["vectors"]:
        by.setdefault(v["mnemonic"], [0, 0])[0] += 1
    for v, _ in bad:
        by[v["mnemonic"]][1] += 1
    print(f"{args.engine}: {count} vectors, {count - len(bad)} match the reference, {len(bad)} differ; "
          f"output sha256 {hashlib.sha256(raw).hexdigest()}")
    for v, g in bad[:40]:
        print(f"   DIFF #{v['index']} {v['text']}: reference {v['expect']:#010x} {args.engine} {g:#010x}")
    faults_ok = 0
    for f in manifest["faults"]:
        fx = machine(args.engine, elf)
        try:
            call(fx, elf.symbols[f"xv_fault{f['index']}"][0], [0, 0, SCRATCH], count=1000)
            outcome = "no fault"
        except Exception as fault:              # xtemu.XtFault, or the adapter's fault type
            outcome = str(fault)
        ok = any(word.lower() in outcome.lower() for word in f["expect"].split("|"))
        faults_ok += ok
        print(f"   fault vector {f['mnemonic']:6} ({f['text'].splitlines()[-1].strip()}): "
              f"{'ok' if ok else 'WRONG'} -> {outcome[:90]}")
        xt.seen |= getattr(fx, "seen", set())
    seen = getattr(xt, "seen", set())
    target = set((HERE / "dis/target.set").read_text().split()) - {".byte"}
    print(f"mnemonics executed: {len(seen)}; of the {len(target)} used by S3 libphy+libcoexist: "
          f"{len(seen & target)} executed, missing: {' '.join(sorted(target - seen)) or 'none'}")
    if args.dump:
        Path(args.dump).write_text(json.dumps(dict(engine=args.engine, sha256=hashlib.sha256(raw).hexdigest(), out=got)))
    sys.exit(0 if not bad and faults_ok == len(manifest["faults"]) else 1)


if __name__ == "__main__":
    main()
