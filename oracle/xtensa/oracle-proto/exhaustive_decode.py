#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Exhaustive decode check of xtemu.decode against the ESP32-S3 objdump.

Every 24-bit encoding whose op0 nibble (b0 & 15) is 0..7 (8,388,608 encodings) and every 16-bit
encoding with op0 8..15 (32,768, of which 14 and 15 are the S3's 32-bit "ee." formats) is
disassembled by `xtensa-esp32s3-elf-objdump -EL -z -D -b binary -m xtensa` and by xtemu.decode at
the same pc, then classified:

  a  both decode, same mnemonic and operands (check_decode.py's comparison, plus an operand count
     check that check_decode.py's zip() does not make)
  b  both decode, different                                   -> decode bug
  c  xtemu decodes, objdump prints .byte (illegal encoding)   -> decode bug
  d  objdump decodes, xtemu returns None                      -> unmodelled (fine)
  e  both decode, different sizes                             -> decode bug
  n  neither decodes

Layout: encodings sit at a stride of 7 bytes (so the pc modulo 4 cycles through 0..3, which l32r
and call targets depend on), each followed by pad bytes.  A slot is used only if objdump printed a
line at exactly the slot address; slots where an earlier misaligned decode ran into them are redone
one per file.  Notes from setting this up: `-b binary` defaults to big-endian, so -EL is required;
without -z objdump folds runs of zero bytes into "...", hiding the `ill` encoding 00 00 00.

Usage (after `source ~/esp/esp-idf/export.sh`):
  python3 exhaustive_decode.py [--jobs N] [--sample K] [--out results/exhaustive_decode.txt]
--sample K checks K random encodings per chunk instead of all (for a quick smoke run).
"""
import argparse, collections, hashlib, multiprocessing, os, random, re, subprocess, sys, tempfile, time

import xtemu

OBJDUMP = "xtensa-esp32s3-elf-objdump"
FLAGS = ["-EL", "-z", "-D", "-b", "binary", "-m", "xtensa"]
BASE = 0x42000000          # flash text, a realistic pc for pc-relative targets
STRIDE = 7
PAD = 0x0D            # "0d 0d" is mov.n; chosen by trial as the pad that resynchronises best
LINE = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)(?:\s+(.*))?$")
EXAMPLES = 6


def objdump_lines(data, base):
    with tempfile.NamedTemporaryFile(suffix=".bin", dir=os.environ.get("XTDEC_TMP")) as f:
        f.write(data)
        f.flush()
        out = subprocess.run([OBJDUMP, *FLAGS, f"--adjust-vma={base:#x}", f.name],
                             check=True, capture_output=True, text=True).stdout
    lines = {}
    for line in out.splitlines():
        m = LINE.match(line)
        if m:
            lines[int(m.group(1), 16)] = (m.group(2), m.group(3), (m.group(4) or "").strip())
    return lines


def xtemu_text(got):
    size, name, ops = got
    fmt = xtemu.FORMAT.get(name, "r")
    parts = []
    for i, op in enumerate(ops):
        kind = fmt[i] if i < len(fmt) else "?"
        parts.append(f"{'afb'['rfb'.index(kind)]}{op}" if kind in "rfb" else f"b{op}:.." if kind in "48"
                     else f"{op & 0xFFFFFFFF:x}" if kind == "t" else str(op))
    return f"{name}\t{', '.join(parts)}".rstrip()


def compare(name, rest, got):
    """check_decode.py's comparison.  Returns None if equal, else a short reason."""
    gsize, gname, gops = got
    if gname != name:
        return "mnemonic"
    fmt = xtemu.FORMAT.get(gname, "r")
    texts = [x.strip() for x in rest.split(",")] if rest else []
    if not (len(texts) == len(fmt) == len(gops)):
        return f"operand count objdump={len(texts)} xtemu={len(gops)} format={len(fmt)}"
    for i, (kind, text, op) in enumerate(zip(fmt, texts, gops)):
        token = text.split()[0]
        try:
            want = xtemu.operand_value(kind, token)
        except ValueError:
            return f"operand {i} unparsable ({kind})"
        if (want - op) & 0xFFFFFFFF:
            return f"operand {i} ({kind})"
    return None


def classify(enc, pc, line, stats):
    """enc: bytes of the slot (2 or 3) followed by what really follows it in memory."""
    got = xtemu.decode(enc[0], enc[1], enc[2], pc)
    raw, name, rest = line
    osize = len(raw) // 2
    hexenc = " ".join(f"{b:02x}" for b in enc[:3])
    if name == ".byte":
        if got is None:
            stats["n"] += 1
        else:
            stats["c"] += 1
            add_example(stats["c_groups"], (got[1],), (hexenc, f"{pc:#x}", ".byte", xtemu_text(got)))
        return
    stats["osize"][(enc[0] & 15, osize)] += 1
    if got is None:
        stats["d"] += 1
        stats["d_names"][name] += 1
        return
    if got[0] != osize:
        stats["e"] += 1
        add_example(stats["e_groups"], (name, got[1], osize, got[0]),
                    (hexenc, f"{pc:#x}", f"{name}\t{rest}".rstrip(), xtemu_text(got)))
        return
    reason = compare(name, rest, got)
    if reason is None:
        stats["a"] += 1
        stats["a_names"][name] += 1
    else:
        stats["b"] += 1
        add_example(stats["b_groups"], (name, got[1], reason),
                    (hexenc, f"{pc:#x}", f"{name}\t{rest}".rstrip(), xtemu_text(got)))


def add_example(groups, key, example):
    count, examples = groups.get(key, (0, []))
    if len(examples) < EXAMPLES:
        examples.append(example)
    groups[key] = (count + 1, examples)


def new_stats():
    return {"a": 0, "b": 0, "c": 0, "d": 0, "e": 0, "n": 0, "isolated": 0, "slots": 0,
            "a_names": collections.Counter(), "d_names": collections.Counter(),
            "osize": collections.Counter(), "b_groups": {}, "c_groups": {}, "e_groups": {}}


def merge(total, part):
    for k in ("a", "b", "c", "d", "e", "n", "isolated", "slots"):
        total[k] += part[k]
    for k in ("a_names", "d_names", "osize"):
        total[k].update(part[k])
    for k in ("b_groups", "c_groups", "e_groups"):
        for key, (count, examples) in part[k].items():
            c0, e0 = total[k].get(key, (0, []))
            total[k][key] = (c0 + count, (e0 + examples)[:EXAMPLES])


def run_chunk(job):
    """job = (b0, sample): all 65,536 (b1, b2) for a 24-bit b0, or all 256 b1 for a 16-bit b0."""
    b0, sample = job
    wide = (b0 & 15) < 8
    slots = [bytes((b0, b1, b2)) for b1 in range(256) for b2 in range(256)] if wide else \
            [bytes((b0, b1)) for b1 in range(256)]
    if sample:
        slots = random.Random(b0).sample(slots, min(sample, len(slots)))
    data = bytearray()
    for enc in slots:
        data += enc + bytes([PAD]) * (STRIDE - len(enc))
    data += bytes([PAD]) * 16
    lines = objdump_lines(bytes(data), BASE)
    stats = new_stats()
    for i, enc in enumerate(slots):
        pc = BASE + i * STRIDE
        line = lines.get(pc)
        follow = bytes(data[i * STRIDE: i * STRIDE + 4])
        if line is None:
            # an earlier misaligned decode ran over this slot: redo it alone at the same pc
            stats["isolated"] += 1
            alone = enc + bytes([PAD]) * 16
            line = objdump_lines(alone, pc).get(pc)
            follow = alone[:4]
            if line is None:
                raise RuntimeError(f"no objdump line for {enc.hex()} at {pc:#x}")
        stats["slots"] += 1
        classify(follow, pc, line, stats)
    return b0, stats


def report(total, elapsed, args, out):
    w = out.write
    w("Exhaustive decode check: xtemu.decode vs xtensa-esp32s3-elf-objdump (binutils 2.45, "
      "ESP-IDF v6.1.1 toolchain esp-15.2.0_20251204)\n")
    w(f"xtemu.py sha256 {hashlib.sha256(open(xtemu.__file__, 'rb').read()).hexdigest()}\n")
    w(f"objdump flags: {' '.join(FLAGS)} --adjust-vma=<slot base {BASE:#x}>; stride {STRIDE}, "
      f"pad {PAD:#04x}; pc = {BASE:#x} + 7*slot within each b0 chunk\n")
    w(f"sample per chunk: {args.sample or 'all'}; slots checked {total['slots']:,}; "
      f"redone in isolation {total['isolated']:,}; elapsed {elapsed:.0f} s with {args.jobs} jobs\n\n")
    w("Categories\n")
    for k, text in (("a", "both decode, same"), ("b", "both decode, different (BUG)"),
                    ("c", "xtemu decodes, objdump .byte (BUG: executes an illegal encoding)"),
                    ("d", "objdump decodes, xtemu None (unmodelled)"),
                    ("e", "size disagreement (BUG)"), ("n", "neither decodes")):
        w(f"  ({k}) {text}: {total[k]:,}\n")
    w("\nobjdump instruction size by op0 (valid decodes only; op0 14/15 sizes include pad bytes)\n")
    for op0 in range(16):
        sizes = {s: c for (o, s), c in total["osize"].items() if o == op0}
        if sizes:
            w(f"  op0 {op0:2d}: " + ", ".join(f"{s} bytes x {c:,}" for s, c in sorted(sizes.items())) + "\n")
    for key, title in (("b_groups", "(b) both decode, different: (objdump, xtemu, reason)"),
                       ("c_groups", "(c) xtemu decodes, objdump .byte: (xtemu mnemonic)"),
                       ("e_groups", "(e) size disagreement: (objdump, xtemu, objdump size, xtemu size)")):
        groups = total[key]
        w(f"\n{title}: {len(groups)} groups\n")
        for gkey, (count, examples) in sorted(groups.items(), key=lambda kv: (-kv[1][0], str(kv[0]))):
            w(f"  {gkey}: {count:,}\n")
            for hexenc, pc, otext, xtext in examples:
                w(f"      bytes {hexenc} @ {pc}: objdump '{otext}'  xtemu '{xtext}'\n")
    w(f"\n(d) objdump decodes, xtemu None, by objdump mnemonic: {len(total['d_names'])} mnemonics\n")
    for name, count in total["d_names"].most_common():
        w(f"  {name:40s} {count:>10,}\n")
    missing = sorted(n for n in total["a_names"] if not hasattr(xtemu.Xt, "x_" + n.replace(".", "_")))
    w(f"\nDecoded (and agreeing) but no Xt.x_* handler, so executing one raises AttributeError, "
      f"not XtFault: {len(missing)}\n  {' '.join(missing) or '-'}\n")
    w(f"\n(a) agreeing mnemonics: {len(total['a_names'])}\n")
    for name, count in sorted(total["a_names"].items()):
        w(f"  {name:40s} {count:>10,}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                  "results", "exhaustive_decode.txt"))
    args = ap.parse_args()
    jobs = [(b0, args.sample) for b0 in range(256)]
    jobs.sort(key=lambda j: (j[0] & 15) >= 8)    # big chunks first
    total, start, done = new_stats(), time.time(), 0
    with multiprocessing.Pool(args.jobs) as pool:
        for b0, stats in pool.imap_unordered(run_chunk, jobs):
            merge(total, stats)
            done += 1
            if done % 16 == 0:
                print(f"{done}/256 chunks, {time.time() - start:.0f} s, b={total['b']} c={total['c']} "
                      f"e={total['e']}", file=sys.stderr, flush=True)
    with open(args.out, "w") as out:
        report(total, time.time() - start, args, out)
    print(open(args.out).read().split("\nobjdump instruction size")[0])


if __name__ == "__main__":
    main()
