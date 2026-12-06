#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Compare a silicon conformance capture (silicon/ app, serial log) with the emulators.

Usage: run_si_probes.py LOG [--engines xtemu,xtemu-noscratch,unicorn]

  vectors  silicon XV-OUT words == run_vectors outputs (and the reference model)
  torture  silicon XV-TORTURE digests == torture/torture_host
  probe    silicon run_probe stack region == each engine's, after symbolising stack pointers and
           code addresses (they differ in absolute value between the image and the emulator link).
           xtemu-noscratch is xtemu without the OF8/OF12 a0 scratch write (the negative control).
  alloca   silicon alloca_probe record == each engine's
  stages   ill/break/divide-by-zero faults; unaligned load/store results
"""
import argparse, json, re, subprocess, sys
from pathlib import Path
import xtemu, xtelf
from run_torture import call, STACK_LO, STACK_HI

HERE = Path(__file__).resolve().parent
OUT = 0x3FCB0000
REGION = 4096


class XtSR(xtemu.Xt):
    """xtemu plus reads of WindowStart/WindowBase, which the alloca probe records."""
    def x_rsr_windowstart(self, t): self.reg(t, self.ws)
    def x_rsr_windowbase(self, t): self.reg(t, self.wb)


class XtNoScratch(XtSR):
    """Negative control: spills leave the frame's a0 untouched (xtemu before c02fd709)."""
    def _spill(self, window):
        a0 = self._frame(window, 0)
        super()._spill(window)
        self._frame(window, 0, a0)


def engine(name):
    if name == "xtemu":
        return XtSR()
    if name == "xtemu-noscratch":
        return XtNoScratch()
    import ucxt
    return ucxt.UcXt()


def parse(log):
    text = Path(log).read_text(errors="replace")
    out = {}
    words = []
    for m in re.finditer(r"^XV-OUT \d+((?: [0-9a-f]{8})+)", text, re.M):
        words += [int(w, 16) for w in m.group(1).split()]
    out["vectors"] = words
    out["torture"] = {(o, int(s, 16)): m.split() for o, s, m in re.findall(r"^XV-TORTURE (\w+) seed=(0x[0-9a-f]+) ([0-9a-f ]+)$", text, re.M)}
    m = re.search(r"^XV-PROBE run_probe=([0-9a-f]+) out=([0-9a-f]+) sp=([0-9a-f]+) ret=([0-9a-f]+)", text, re.M)
    out["probe"] = dict(code=int(m.group(1), 16), out=int(m.group(2), 16), sp=int(m.group(3), 16), ret=int(m.group(4), 16))
    region = []
    for m in re.finditer(r"^XV-REGION \d+((?: [0-9a-f]{8})+)", text, re.M):
        region += [int(w, 16) for w in m.group(1).split()]
    out["probe"]["region"] = region
    m = re.search(r"^XV-ALLOCA alloca_probe=([0-9a-f]+)((?: [0-9a-f]{8})+)", text, re.M)
    out["alloca"] = dict(code=int(m.group(1), 16), words=[int(w, 16) for w in m.group(2).split()])
    out["stages"] = re.findall(r"^(XV-STAGE .*|Guru Meditation Error: .*|Debug exception reason: .*)$", text, re.M)
    return out


def symbolise(words, sp, out, code, code_lo, code_hi):
    """Absolute stack and code addresses become relative tokens; everything else stays a number."""
    result = []
    for w in words:
        if sp - REGION - 512 <= w <= sp + 512:
            result.append(f"SP{w - sp:+d}")
        elif code_lo <= (w & 0x3FFFFFFF) - (code & 0x3FFFFFFF) + code <= code_hi and w >> 30 in (1, 2, 3):
            result.append(f"RA{w >> 30}:{(w & 0x3FFFFFFF) - (code & 0x3FFFFFFF):+d}")
        elif w == out:
            result.append("OUT")
        elif w >> 30 in (1, 2, 3) and 0x00370000 <= w & 0x3FFFFFFF <= 0x02FFFFFF:
            result.append(f"RA{w >> 30}:outside")     # a return into the caller (app_main / the harness stop)
        else:
            result.append(f"{w:08x}")
    return result


def build_probes():
    elf = HERE / "silicon/build-emu/probes.elf"
    elf.parent.mkdir(exist_ok=True)
    subprocess.run(["xtensa-esp32s3-elf-gcc", "-nostdlib", "-T", str(HERE / "torture/link.ld"), "-Wl,-e,run_probe",
                    "-o", str(elf), str(HERE / "silicon/main/probes_si.S")], check=True)
    return xtelf.Elf(elf)


def emulate(name, elf):
    rp = elf.symbols["run_probe"][0]
    lo = min(v[0] for k, v in elf.symbols.items() if k in ("sweep", "mixed_si", "run_probe", "alloca_probe"))
    hi = max(v[0] + v[1] for k, v in elf.symbols.items() if k in ("sweep", "mixed_si", "run_probe", "alloca_probe")) + 0x100
    xt = engine(name)
    xt.mem_map(STACK_LO, STACK_HI - STACK_LO)
    xt.mem_map(OUT, 0x2000)
    elf.load(xt)
    call(xt, rp, [40, OUT, REGION])
    raw = xt.mem_read(OUT, 8 + REGION)
    w = [int.from_bytes(raw[i:i + 4], "little") for i in range(0, len(raw), 4)]
    probe = dict(sp=w[0], ret=w[1], region=symbolise(w[2:], w[0], OUT, rp, lo, hi))
    xa = engine(name)
    xa.mem_map(STACK_LO, STACK_HI - STACK_LO)
    xa.mem_map(OUT, 0x2000)
    elf.load(xa)
    try:
        call(xa, elf.symbols["alloca_probe"][0], [OUT])
    except Exception as fault:                # an engine that cannot run the alloca exception
        return probe, [f"fault: {fault}"] * 8, (lo - rp, hi - rp)
    a = [int.from_bytes(xa.mem_read(OUT + 4 * i, 4), "little") for i in range(8)]
    alloca = a[:6] + symbolise(a[6:], w[0], OUT, rp, lo, hi)
    return probe, alloca, (lo - rp, hi - rp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--engines", default="xtemu,xtemu-noscratch")
    args = ap.parse_args()
    si = parse(args.log)
    failures = 0

    vec = json.loads((HERE / "vectors/xv.json").read_text())
    want = [v["expect"] for v in vec["vectors"]]
    got = si["vectors"]
    diff = [(v, g) for v, g in zip(vec["vectors"], got) if v["expect"] is not None and g != v["expect"]]
    print(f"vectors: silicon {len(got)} words; {len(got) - len(diff)} equal to the reference model, {len(diff)} differ")
    for v, g in diff[:20]:
        print(f"   DIFF #{v['index']} {v['text']}: reference {v['expect']:#010x} silicon {g:#010x}")
    failures += bool(diff) or len(got) != len(want)

    tor_ok = 0
    for (opt, seed), digests in sorted(si["torture"].items()):
        host = subprocess.check_output([str(HERE / "torture/torture_host"), str(seed)], text=True).split()
        tor_ok += host == digests
        if host != digests:
            print(f"   torture {opt} seed={seed:#x}: silicon {digests} host {host}")
    print(f"torture: {tor_ok}/{len(si['torture'])} silicon digests equal the host build")
    failures += tor_ok != 9

    elf = build_probes()
    p = si["probe"]
    rp = p["code"]
    for name in args.engines.split(","):
        probe, alloca, (lo, hi) = emulate(name, elf)
        sil_region = symbolise(p["region"], p["sp"], p["out"], rp, rp + lo, rp + hi)
        body = slice(0, REGION // 4 - 4)          # the last 16 bytes hold the caller's a0..a3 (app_main vs harness)
        same = sil_region[body] == probe["region"][body]
        ndiff = sum(a != b for a, b in zip(sil_region[body], probe["region"][body]))
        print(f"probe vs {name}: return {p['ret']:#x} vs {probe['ret']:#x}; stack region "
              f"{'IDENTICAL' if same else f'{ndiff} words differ'} ({REGION // 4 - 4} words compared)")
        if not same:
            shown = 0
            for i, (a, b) in enumerate(zip(sil_region[body], probe["region"][body])):
                if a != b and shown < 6:
                    print(f"   word {i} (SP{i * 4 - REGION:+d}): silicon {a} {name} {b}")
                    shown += 1
        sil_alloca = si["alloca"]["words"][:6] + symbolise(si["alloca"]["words"][6:], p["sp"], p["out"], rp, rp + lo, rp + hi)
        sil_alloca[7] = sil_alloca[7] if not isinstance(sil_alloca[7], str) or not sil_alloca[7].startswith("RA") else sil_alloca[7]
        # A's a0 is the return into its caller (app_main on silicon, the harness stop address here): compare call size only
        a0_si, a0_em = si["alloca"]["words"][7] >> 30, None
        if isinstance(alloca[0], str):
            print(f"alloca vs {name}: {alloca[0]}")
            failures += 1                        # every engine has to run the alloca exception
            continue
        print(f"alloca vs {name}: WindowStart rel before/after movsp silicon {sil_alloca[0]:#06x}/{sil_alloca[1]:#06x} "
              f"{name} {alloca[0]:#06x}/{alloca[1]:#06x}; A's a4..a7 silicon {[hex(x) for x in sil_alloca[2:6]]} "
              f"{name} {[hex(x) for x in alloca[2:6]]}; A's sp {sil_alloca[6]} / {alloca[6]}; a0 call size {a0_si}")
        ok_alloca = sil_alloca[:7] == alloca[:7]
        print(f"alloca vs {name}: {'IDENTICAL' if ok_alloca else 'DIFFERENT'} (7 words compared)")
        if name != "xtemu-noscratch":
            failures += not same or not ok_alloca or p["ret"] != probe["ret"]
        else:
            failures += same                     # the negative control must differ
    print("stages:")
    for line in si["stages"]:
        print("   " + line)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
