#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""CmpLog-guided branch-coverage case search for libble_mesh.a (verify_ble_mesh.py).

Runs the pinned retail body in MeshMachine, records arena reads and branch
comparison operands, and mutates args, read arena bytes, and callback return
sequences to discover minimal cases that reach unreached retail branch
outcomes. The retail body is the sole oracle used to keep cases; the candidate
C is checked only to report divergences.

  uv run --script oracle/rv32/ble_mesh_search.py FN MEMBER CAND.c [--iters 400] [--write]
"""
import argparse
import json
import random
from struct import pack
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if sys.path and Path(sys.path[0]).resolve() == HERE:
    sys.path.pop(0)
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402

sys.path.append(str(HERE))
import verify_ble_mesh as vm  # noqa: E402
import wave60_callbacks as w60  # noqa: E402

uc = vm.uc
rv = vm.rv
ARENA = vm.ARENA
ARENA_BYTES = vm.ARENA_BYTES
OUT = HERE / "ble_mesh_cases"

INTERESTING = (
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 20, 31, 32, 63, 64, 100,
    127, 128, 255, 256, 0x7fff, 0x8000, 0xbfff, 0xc000, 0xffff,
    0xfffffffe, 0xffffffff,
)


def _base_seeds():
    bufs = [ARENA + 0x2800 + i * 0x180 for i in range(6)]
    P = w60.ENV_BUF + 0x800
    raw = [
        ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), 0, False, False, False, None),
        ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), 1, False, True, False, None),
        ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), 0, True, False, False, None),
        ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), P, False, False, True, None),
        ((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), P, True, False, True, None),
        ((bufs[0], bufs[1], 1, 0, bufs[4], bufs[5]), 1, False, False, False, None),
        ((0, bufs[1], bufs[2], 2, bufs[4], bufs[5]), 0, False, False, False, None),
        ((0, 0, 0, 0, 0, 0), 0, True, False, False, None),
        ((bufs[0], bufs[1], 0, 0, 0, 0), 0, True, True, False, None),
        ((1, 1, 1, 1, 1, 1), 1, False, False, False, None),
    ]
    seqs = [
        [P, 0] * 32,
        [0, P] * 32,
        [P, P, 0] * 22,
        [P, 0, 0] * 22,
        [P, 1, 0, 2] * 16,
        [1, P, P, 0] * 16,
    ]
    for s in seqs:
        raw.append(((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]), 0, False, False, False, s))
        raw.append(((bufs[0], 1, 2, bufs[3], 3, bufs[5]), 0, False, True, False, s))
    out = []
    for idx, (args, ret_v, z41, ptr_bufs, ptr_globals, seq) in enumerate(raw):
        mem = bytearray(
            (pack("<I", (w60.ENV_BUF + 0x800) if z41 else (w60.ENV_BUF + 0x400)) * (ARENA_BYTES // 4))
            if ptr_globals else ARENA_BYTES
        )
        mem[0x980:0x984] = pack("<I", (w60.ENV_BUF + 0x800 + (idx & 3) * 0x100) if (idx & 1) else ret_v)
        for b in bufs:
            off = b - ARENA
            if ptr_globals:
                mem[off:off + 0x160] = b"\x00" * 0x160
            else:
                mem[off:off + 0x160] = (
                    (pack("<I", w60.ENV_BUF) * (0x160 // 4))
                    if ptr_bufs else bytes(((j + idx) & 3) for j in range(0x160))
                )
        out.append((idx, args, bytes(mem), z41, seq))
    return bufs, out


def _sparse_diff(base: bytes, mem: bytes):
    patches = {}
    i, n = 0, len(mem)
    while i < n:
        if mem[i] != base[i]:
            j = i
            while j < n and (mem[j] != base[j] or (j + 1 < n and mem[j + 1] != base[j + 1])):
                j += 1
            patches[hex(i)] = mem[i:j].hex()
            i = j
        else:
            i += 1
    return patches


def _is_forbidden(v: int) -> bool:
    v &= 0xffffffff
    return (0x10000 <= v < 0x30000) or (vm.CB_BASE <= v < vm.CB_BASE + 0x8000)


def _decode_branch_regs(insn_bytes: bytes):
    """Extract (rs1, rs2) register indices for RV32I B-type or RVC c.beqz/c.bnez."""
    lo = insn_bytes[0]
    if (lo & 3) == 3 and len(insn_bytes) >= 4:
        w = int.from_bytes(insn_bytes[:4], "little")
        if (w & 0x7f) == 0x63:
            return (w >> 15) & 31, (w >> 20) & 31
    elif len(insn_bytes) >= 2:
        h = int.from_bytes(insn_bytes[:2], "little")
        op = (h >> 13) & 7
        if (h & 3) == 1 and op in (6, 7):
            return 8 + ((h >> 7) & 7), 0
    return None


_RET_WIDTH = {"uint8_t": (8, False), "bool": (1, False), "_Bool": (1, False), "int8_t": (8, True),
              "char": (8, False), "uint16_t": (16, False), "int16_t": (16, True)}
_RET_DOMAIN = None


def ret_domain():
    """{callee: (bits, signed)} for callees whose return type is narrower than a register:
    the ESP-IDF ext.c shims and the reconstructed helpers (their ledger C prototypes). A
    callee's result outside its type is an ABI violation (the callee zero- or sign-extends),
    so --strict-domain masks such a ret_seq value to the type."""
    global _RET_DOMAIN
    if _RET_DOMAIN is not None:
        return _RET_DOMAIN
    import re
    rx = re.compile(r"^(?:static\s+)?(?:inline\s+)?(?:const\s+)?(uint8_t|int8_t|bool|_Bool|char|uint16_t|int16_t)"
                    r"\s+(\w+)\s*\(", re.M)
    out = {}
    ext = Path.home() / "esp/esp-idf/components/bt/esp_ble_mesh/lib/ext.c"
    texts = [ext.read_text(errors="ignore")] if ext.is_file() else []
    helpers = HERE.parents[1] / "targets/esp32c3/baseline/main/ble_mesh_helpers"
    texts += [f.read_text(errors="ignore") for f in sorted(helpers.glob("*.c"))]
    for text in texts:
        for m in rx.finditer(text):
            if "*" not in text[m.start():m.end()]:
                out.setdefault(m.group(2), _RET_WIDTH[m.group(1)])
    _RET_DOMAIN = out
    return out


def _in_type(v, width):
    bits, signed = width
    v &= 0xffffffff
    if signed:
        return v < (1 << (bits - 1)) or v >= (1 << 32) - (1 << (bits - 1))
    return v < (1 << bits)


def _to_type(v, width):
    bits, signed = width
    v &= (1 << bits) - 1
    if signed and v >> (bits - 1):
        v = (v - (1 << bits)) & 0xffffffff
    return v


def _track_pops():
    """Record, per run, which callee consumed each ret_seq position (search process only)."""
    if getattr(w60.observe, "_tracks_pops", False):
        return
    inner = w60.observe

    def observe(machine, callback, arena, cpu, rv_mod):
        seq = getattr(machine, "ret_seq", None)
        n = len(seq) if seq else 0
        inner(machine, callback, arena, cpu, rv_mod)
        if seq is not None and len(seq) < n and hasattr(machine, "pops"):
            machine.pops.append(callback)
    observe._tracks_pops = True
    w60.observe = observe


def _stored(fn):
    path = OUT / f"{fn}.json"
    return json.loads(path.read_text()).get("cases", []) if path.is_file() else []


def search_one(fn: str, member: str, cand_path: Path | None, iters: int, seed: int, time_limit: float,
               resume: bool = False, strict: bool = False):
    """resume: replay ble_mesh_cases/<fn>.json after the generic cases (as verify_ble_mesh.py
    does), keep every stored case, and append new ones. strict: a new case is rejected when
    retail calls __assert_func or loads data from its own image (a case-made pointer)."""
    rng = random.Random(seed)
    bufs, seeds = _base_seeds()
    P = w60.ENV_BUF + 0x800
    ptr_pool = bufs + [P, w60.ENV_BUF + 0x400, w60.ENV_BUF + 0xa00, ARENA + 0x3400, 0]

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        if cand_path is None:
            cand_path = Path("targets/esp32c3/baseline/main/ble_mesh_helpers") / f"{fn}.c"
        st, msg, cand_fn = vm.build_pair(d, fn, member, cand_path, vm.ARCH_STD)
        if st != "ok":
            raise SystemExit(f"{fn}: build failed ({st}: {msg})")

        if strict:
            _track_pops()
        rm = vm.MeshMachine(d / "retail.elf", fn)
        rm.pops = []
        rm.track_branches(d / "retail.elf")
        cm = vm.MeshMachine(d / "candidate.elf", cand_fn)
        cm.init_secs = list(rm.init_secs) + list(cm.init_secs)
        cand_text = cand_path.read_text(errors="ignore")
        is_void = bool(vm.re.search(rf"(?m)^\s*(?:static\s+)?void\s+{vm.re.escape(cand_fn)}\s*\(", cand_text))

        # Track arena + ENV_BUF reads and branch comparison values on retail.
        ENV_LO, ENV_HI = w60.ENV_BUF, w60.ENV_BUF + 0x1800
        cur_reads = {}
        cur_env_reads = {}
        cur_cmp = set()
        cmpvals = set(INTERESTING)
        branch_regs = {}
        for pc in rm.edges:
            raw = bytes(rm.cpu.mem_read(pc, 4))
            regs = _decode_branch_regs(raw)
            if regs is not None:
                branch_regs[pc] = regs

        def on_read(cpu, access, address, size, value, _):
            if ARENA <= address < ARENA + ARENA_BYTES:
                cur_reads[address] = max(cur_reads.get(address, 0), size)
            elif ENV_LO <= address < ENV_HI:
                cur_env_reads[address] = max(cur_env_reads.get(address, 0), size)

        def on_branch_cmp(cpu, address, size, _):
            regs = branch_regs.get(address)
            if regs is not None:
                r1, r2 = regs
                if r1:
                    v1 = cpu.reg_read(rv.UC_RISCV_REG_X0 + r1)
                    if not _is_forbidden(v1):
                        cur_cmp.add(v1)
                        cmpvals.add(v1)
                if r2:
                    v2 = cpu.reg_read(rv.UC_RISCV_REG_X0 + r2)
                    if not _is_forbidden(v2):
                        cur_cmp.add(v2)
                        cmpvals.add(v2)

        image_read = [False]

        def on_image_read(cpu, access, address, size, value, _):
            image_read[0] = True
        if strict:
            from elftools.elf.elffile import ELFFile
            with open(d / "retail.elf", "rb") as f:
                sec = ELFFile(f).get_section_by_name(".text")
                t_lo, t_hi = sec["sh_addr"], sec["sh_addr"] + sec["sh_size"]
            rm.cpu.hook_add(uc.UC_HOOK_MEM_READ, on_image_read, begin=t_lo, end=t_hi - 1)
        rm.cpu.hook_add(uc.UC_HOOK_MEM_READ, on_read, begin=ARENA, end=ARENA + ARENA_BYTES - 1)
        rm.cpu.hook_add(uc.UC_HOOK_MEM_READ, on_read, begin=ENV_LO, end=ENV_HI - 1)
        if branch_regs and rm.size:
            rm.cpu.hook_add(uc.UC_HOOK_CODE, on_branch_cmp, begin=rm.entry, end=rm.entry + rm.size - 1)

        def edge_set():
            return {(pc, t) for pc, ts in rm.edges.items() for t in ts}

        base_corpus = []
        found_corpus = []
        base_mems = {}
        for bi, args, mem_b, z41, seq in seeds:
            base_mems[bi] = mem_b
            cur_reads.clear()
            cur_env_reads.clear()
            cur_cmp.clear()
            try:
                rr = rm.run(args, mem_b, z41, seq)
            except Exception:
                continue
            if len(rr[3]) > 2000:
                rm.edges = rm.before
                continue
            ext_slots = sorted({x[1] for x in rr[3] if x[0] == "mesh_ext_func"})
            base_corpus.append((bi, args, mem_b, z41, list(seq) if seq else [], {}, {}, dict(cur_reads), dict(cur_env_reads), len(rr[3]), list(cur_cmp), ext_slots))

        base_both = sum(len(ts) == 2 for ts in rm.edges.values())
        total_branches = len(rm.edges)
        kept = []
        divergences = []
        if resume:
            # The stored cases, in the verifier's order; each is kept whatever it reaches.
            for sc in _stored(fn):
                bi = sc.get("base", 0)
                if bi not in base_mems:
                    continue
                mem = bytearray(base_mems[bi])
                for k, v in sc.get("patches", {}).items():
                    raw = bytes.fromhex(v)
                    mem[int(k, 16):int(k, 16) + len(raw)] = raw
                menv = {int(k, 16): bytes.fromhex(v) for k, v in sc.get("env_patches", {}).items()}
                mext = {int(k): v for k, v in sc.get("ext_ret", {}).items()}
                margs_t, z41, used_seq = tuple(sc["args"]), bool(sc.get("z41", False)), list(sc.get("ret_seq") or [])
                kept.append(sc)
                cur_reads.clear()
                cur_env_reads.clear()
                cur_cmp.clear()
                try:
                    rr = rm.run(margs_t, bytes(mem), z41, used_seq or None, env_patches=menv or None, ext_ret=mext or None)
                except Exception:
                    continue
                if len(rr[3]) > 2000:
                    rm.edges = rm.before
                    continue
                slots = sorted({x[1] for x in rr[3] if x[0] == "mesh_ext_func"})
                found_corpus.append((bi, margs_t, bytes(mem), z41, used_seq, menv, mext, dict(cur_reads),
                                     dict(cur_env_reads), len(rr[3]), list(cur_cmp), slots))
        resumed_both = sum(len(ts) == 2 for ts in rm.edges.values())
        resumed = len(kept)
        seen = edge_set()
        t0 = time.monotonic()

        for it in range(iters):
            if total_branches and sum(len(ts) == 2 for ts in rm.edges.values()) == total_branches:
                break
            if time.monotonic() - t0 > time_limit:
                break
            if not base_corpus and not found_corpus:
                break
            if found_corpus and rng.random() < 0.78:
                if len(found_corpus) > 8 and rng.random() < 0.55:
                    entry_src = rng.choice(found_corpus[-8:])
                else:
                    entry_src = rng.choice(found_corpus)
            else:
                entry_src = rng.choice(base_corpus or found_corpus)
            bi, args, mem_b, z41, seq, env_p, ext_r, reads, env_reads, ncalls, local_cmp, ext_slots = entry_src
            mem = bytearray(mem_b)
            margs = list(args)
            mseq = list(seq)
            want_seq = max(16, min(64, ncalls + 12))
            if len(mseq) < want_seq:
                pad_v = P if rng.random() < 0.7 else 0
                mseq.extend([pad_v] * (want_seq - len(mseq)))
            menv = dict(env_p)
            mext = {k: (list(v) if isinstance(v, list) else v) for k, v in ext_r.items()}
            pool = list(cmpvals)
            read_items = list(reads.items())
            env_items = list(env_reads.items())

            def pick_val(cur):
                r = rng.random()
                if r < 0.42 and local_cmp:
                    v = (rng.choice(local_cmp) + rng.choice((0, 0, 0, 1, -1))) & 0xffffffff
                elif r < 0.58 and pool:
                    v = (rng.choice(pool) + rng.choice((0, 0, 0, 1, -1))) & 0xffffffff
                elif r < 0.74:
                    v = rng.choice(INTERESTING)
                elif r < 0.86:
                    v = rng.choice(ptr_pool)
                elif r < 0.94:
                    v = (cur + rng.choice((1, -1, 2, -2, 4, -4))) & 0xffffffff
                else:
                    v = rng.getrandbits(32)
                return 0 if _is_forbidden(v) else v

            for _ in range(rng.choice((1, 1, 2, 2, 3, 4))):
                c = rng.random()
                if c < 0.16 and margs:
                    i = rng.randrange(len(margs))
                    margs[i] = pick_val(margs[i])
                elif c < 0.36 and ext_slots:
                    sl = rng.choice(ext_slots)
                    cur = mext.get(sl, 0)
                    cur_v = cur[0] if isinstance(cur, list) else cur
                    if rng.random() < 0.25:
                        mext[sl] = [pick_val(cur_v), pick_val(cur_v)]
                    else:
                        mext[sl] = pick_val(cur_v)
                elif c < 0.56 and mseq:
                    i = rng.randrange(min(len(mseq), max(6, ncalls + 2)))
                    mseq[i] = pick_val(mseq[i])
                elif c < 0.74 and env_items:
                    addr, sz = rng.choice(env_items)
                    if rng.random() < 0.3:
                        sz = 4
                        addr &= ~3
                    sz = min(sz, ENV_HI - addr)
                    cur = int.from_bytes(menv.get(addr, b"\x00" * sz)[:sz].ljust(sz, b"\x00"), "little")
                    v = pick_val(cur) & ((1 << (8 * sz)) - 1)
                    menv[addr] = v.to_bytes(sz, "little")
                elif read_items:
                    addr, sz = rng.choice(read_items)
                    off = addr - ARENA
                    if rng.random() < 0.3:
                        sz = 4
                        off &= ~3
                    sz = min(sz, ARENA_BYTES - off)
                    cur = int.from_bytes(mem[off:off + sz], "little")
                    v = pick_val(cur) & ((1 << (8 * sz)) - 1)
                    mem[off:off + sz] = v.to_bytes(sz, "little")
                else:
                    off = rng.randrange(0, 0x300, 4) + (bufs[0] - ARENA)
                    cur = int.from_bytes(mem[off:off + 4], "little")
                    mem[off:off + 4] = pick_val(cur).to_bytes(4, "little")

            cur_reads.clear()
            cur_env_reads.clear()
            cur_cmp.clear()
            margs_t = tuple(margs)
            mem_cand = bytes(mem)
            image_read[0] = False
            try:
                rm.pops = []
                rr = rm.run(margs_t, mem_cand, z41, mseq, env_patches=menv, ext_ret=mext or None)
                if strict:
                    # A callee result outside its return type: mask it to the type and rerun.
                    dom = ret_domain()
                    bad = [(i, dom[c]) for i, c in enumerate(rm.pops) if c in dom and i < len(mseq)
                           and not _in_type(mseq[i], dom[c])]
                    if bad:
                        rm.edges = rm.before
                        for i, width in bad:
                            mseq[i] = _to_type(mseq[i], width)
                        rm.pops = []
                        image_read[0] = False
                        cur_reads.clear()
                        cur_env_reads.clear()
                        cur_cmp.clear()
                        rr = rm.run(margs_t, mem_cand, z41, mseq, env_patches=menv, ext_ret=mext or None)
                        if any(c in dom and i < len(mseq) and not _in_type(mseq[i], dom[c]) for i, c in enumerate(rm.pops)):
                            rm.edges = rm.before
                            continue
            except Exception:
                continue
            if len(rr[3]) > 2000 or (strict and (image_read[0] or any(x[0] == "__assert_func" for x in rr[3]))):
                rm.edges = rm.before
                continue
            now = edge_set()
            if now <= seen:
                continue
            seen = now
            used_seq = mseq[:max(1, min(len(mseq), len(rr[3]) + 2))]
            patches = _sparse_diff(base_mems[bi], mem_cand)
            new_ext_slots = sorted(set(ext_slots) | {x[1] for x in rr[3] if x[0] == "mesh_ext_func"})
            entry = {
                "base": bi,
                "args": list(margs_t),
                "z41": z41,
                "patches": patches,
                "env_patches": {hex(a): b.hex() for a, b in sorted(menv.items())},
                "ret_seq": used_seq,
            }
            if mext:
                entry["ext_ret"] = {str(k): v for k, v in sorted(mext.items())}
            kept.append(entry)
            found_corpus.append((bi, margs_t, mem_cand, z41, used_seq, dict(menv), dict(mext), dict(cur_reads), dict(cur_env_reads), len(rr[3]), list(cur_cmp), new_ext_slots))

            r_hi = rm.hi_out
            r_env = rm.env_out if menv else None
            try:
                cr = cm.run(margs_t, mem_cand, z41, used_seq, env_patches=menv, ext_ret=mext or None)
                rc = [x for x in rr[3] if x[0] not in vm.LOG_SYMS]
                cc = [x for x in cr[3] if x[0] not in vm.LOG_SYMS]
                ret_ok = is_void or rr[0] == cr[0] or (rr[4] is not None and cr[4] is not None and rr[4] == cr[4])
                if rc != cc or not ret_ok or rr[2] != cr[2] or r_hi != cm.hi_out or (r_env is not None and r_env != cm.env_out):
                    divergences.append(len(kept) - 1)
            except Exception as e:
                divergences.append((len(kept) - 1, str(e)))

        after_both = sum(len(ts) == 2 for ts in rm.edges.values())
        return {
            "generator": "ble_mesh_search.py",
            "function": fn,
            "member": member,
            "seed": seed,
            "total_branches": total_branches,
            "base_both_ways": base_both,
            "resumed_cases": resumed,
            "resumed_both_ways": resumed_both,
            "after_both_ways": after_both,
            "divergences": divergences,
            "cases": kept,
        }


def _write(res, out_dir, resume):
    """Write the case file; on --resume keep the stored file's metadata and every stored case
    (divergent bodies too: a divergence is a C bug to fix, never a case to drop)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{res['function']}.json"
    data = json.loads(path.read_text()) if resume and path.is_file() else \
        {k: v for k, v in res.items() if k != "divergences"}
    if resume and res["cases"][res["resumed_cases"]:]:
        data["searched"] = data.get("searched", []) + [dict(generator="ble_mesh_search.py", seed=res["seed"],
                                                           strict_domain=res.get("strict_domain", False),
                                                           first_case=res["resumed_cases"])]
    data["cases"] = res["cases"]
    (out_dir / path.name).write_text(json.dumps(data, indent=1) + "\n")


def _batch_worker(job):
    fn, member, cand_str, iters, seed, time_limit, write, resume, strict, out_dir = job
    try:
        res = search_one(fn, member, Path(cand_str) if cand_str else None, iters, seed, time_limit, resume, strict)
    except (Exception, SystemExit) as e:
        return {"function": fn, "member": member, "error": str(e)}
    res["strict_domain"] = strict
    new = len(res["cases"]) - res["resumed_cases"]
    if write and new:
        _write(res, out_dir, resume)
    summary = {k: v for k, v in res.items() if k != "cases"}
    summary["kept_cases"] = len(res["cases"])
    summary["new_cases"] = new
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fn", nargs="?")
    ap.add_argument("member", nargs="?")
    ap.add_argument("cand", nargs="?", type=Path)
    ap.add_argument("--from-report", type=Path, help="batch-search all partial bodies in a regress.py report")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--iters", type=int, default=400)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--time-limit", type=float, default=15.0)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--partial", action="store_true",
                    help="batch-search every libble_mesh.a ledger body with branch outcomes left (no report needed)")
    ap.add_argument("--resume", action="store_true", help="replay and keep the stored cases, then append")
    ap.add_argument("--strict-domain", action="store_true",
                    help="reject new cases on which retail asserts or loads data from its own .text")
    ap.add_argument("--out-dir", type=Path, default=OUT, help="where case files are written (default ble_mesh_cases/)")
    ap.add_argument("--shard", help="K/N: every N-th body from K")
    ap.add_argument("--summary", type=Path, help="write the per-body summaries (JSON) here")
    ap.add_argument("--only", nargs="*", help="with --partial: only these ledger keys")
    args = ap.parse_args()
    if args.partial:
        ledger = json.loads(Path("ledger/esp32c3.json").read_text())["entries"]
        jobs = []
        for sym, rec in sorted(ledger.items()):
            bc = rec.get("branch_coverage") or ""
            if rec.get("archive") != "libble_mesh.a" or "/" not in bc or sym in vm.TARGET_CASES:
                continue
            if "@" in sym:
                # A local name shared by several members (timeout_handler@agg_cli.c.o, ...): one
                # case file would serve all of them, so these are not searched here.
                continue
            both, total = map(int, bc.split("/"))
            if total > both and (not args.only or sym in args.only):
                jobs.append((sym, rec["member"], rec["source"], args.iters, args.seed, args.time_limit, args.write,
                             args.resume, args.strict_domain, args.out_dir))
        if args.shard:
            k, n = map(int, args.shard.split("/"))
            jobs = jobs[k::n]
        rows = []
        with ProcessPoolExecutor(max_workers=max(1, args.workers)) as ex:
            for fut in as_completed([ex.submit(_batch_worker, j) for j in jobs]):
                rows.append(fut.result())
                print(json.dumps({k: rows[-1].get(k) for k in ("function", "base_both_ways", "resumed_both_ways",
                                                              "after_both_ways", "total_branches", "new_cases",
                                                              "divergences", "error")}), flush=True)
        if args.summary:
            args.summary.parent.mkdir(parents=True, exist_ok=True)
            args.summary.write_text(json.dumps(sorted(rows, key=lambda r: r["function"]), indent=1) + "\n")
        print(json.dumps(dict(searched=len(rows), resumed=sum(r.get("resumed_both_ways", 0) for r in rows),
                              after=sum(r.get("after_both_ways", 0) for r in rows),
                              divergent=[r["function"] for r in rows if r.get("divergences")],
                              errors=[r["function"] for r in rows if "error" in r])))
        return
    if args.from_report:
        rep = json.loads(args.from_report.read_text())
        ledger = json.loads(Path("ledger/esp32c3.json").read_text())
        by_fn = {}
        for sym, rec in ledger["entries"].items():
            if rec.get("archive") == "libble_mesh.a":
                by_fn[sym] = (rec["member"], rec["source"])
        jobs = []
        for r in rep.get("results", []):
            br = r.get("branches") or {}
            if br.get("total", 0) > br.get("both_ways", 0):
                fn = r["target"]
                if fn in vm.TARGET_CASES:
                    continue
                member, src = by_fn.get(fn, (None, r.get("source")))
                if member:
                    jobs.append((fn, member, src, args.iters, args.seed, args.time_limit, args.write,
                                 False, False, OUT))
        jobs.sort(key=lambda j: j[0])
        improved = 0
        gained = 0
        base_sum = 0
        after_sum = 0
        total_sum = 0
        divs = []
        errs = []
        with ProcessPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = [ex.submit(_batch_worker, j) for j in jobs]
            for fut in as_completed(futs):
                s = fut.result()
                if "error" in s:
                    errs.append(s)
                    continue
                base_sum += s["base_both_ways"]
                after_sum += s["after_both_ways"]
                total_sum += s["total_branches"]
                if s["divergences"]:
                    divs.append((s["function"], s["divergences"], s["base_both_ways"], s["after_both_ways"]))
                elif s["after_both_ways"] > s["base_both_ways"]:
                    improved += 1
                    gained += s["after_both_ways"] - s["base_both_ways"]
        print(json.dumps({
            "searched": len(jobs),
            "improved": improved,
            "gained_both_ways": gained,
            "base_both_ways": base_sum,
            "after_both_ways": after_sum,
            "total_branches_in_partial": total_sum,
            "divergences": divs,
            "errors": errs,
        }, indent=2))
        return
    if not args.fn or not args.member:
        ap.error("fn and member are required unless --from-report is set")
    res = search_one(args.fn, args.member, args.cand, args.iters, args.seed, args.time_limit)
    if args.write and res["cases"] and not res["divergences"]:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{args.fn}.json").write_text(json.dumps(res, indent=1) + "\n")
    summary = {k: v for k, v in res.items() if k != "cases"}
    summary["kept_cases"] = len(res["cases"])
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
