#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Case-independence audit for verify.py (verifier-audit-02/case-indep.md).

verify.py reuses one Machine per pass across a body's cases. Machine.run() rewrites the arena,
the stack and some family regions, but widemem compares all writable memory outside the arena,
and the second passes (altfill, hiword, gret) do not run the candidate on every case retail
runs. A store left by an earlier case can then reach a later case's observation.

For each body this runs every case on RETAIL twice, per pass:
  (a) sequential: one machine, cases in verify.py's order and with verify.py's gating;
  (b) fresh: a new machine for each case.
and compares every observation verify.py compares: (value, arena, calls), mmio_loads, callmem,
widemem, mmiow, calleeargs, imgref, spmem, the outcome (exception / Unchanged / Skip), and the
hiword/gret applied answers. Any difference means the case's observation depends on history.

For widemem page differences it reads both machines' bytes and reports the differing byte
ranges. For every history-dependent case of a second pass, it also checks the asymmetric-skip
hazard: an earlier case of the same pass where retail emulated (or wrote its setup) but
verify.py would not run the candidate (Unchanged/Skip/fault/world-assert). It replays
[i, j] and [j] on fresh machines; if they differ, case i's leftover reaches case j, so a
candidate that skipped case i sees a different case j than retail did (a false failure, or a
masked difference).

    uv run --script oracle/rv32/case_indep.py NAME [NAME ...] [--out DIR] [--passes main,altfill,hiword,gret]

gret runs only under C3_STRICT_LOGS=1, as in verify.py. Retail only; it grades nothing.
"""
import argparse
import importlib.util
import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location("verify_rv32_caseindep", HERE / "verify.py")
v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v)
shared = v.shared

MAX_ATTRIB = 12
PLANT = None  # --plant ADDR: positive control
MAX_CASES = 0  # --max-cases N: only the first N cases (the unit test)  # attribution replays per body and pass


def outcome_of(exc):
    if exc is None:
        return "ran"
    for mod, kind in ((v.altfill, "altfill"), (v._hiword, "hiword"), (v._gret, "gret")):
        if isinstance(exc, getattr(mod, "Unchanged", ())):
            return f"{kind}.Unchanged"
        if isinstance(exc, getattr(mod, "Skip", ())):
            return f"{kind}.Skip: {str(exc)[:120]}"
    return f"{type(exc).__name__}: {str(exc)[:160]}"


def run_case(m, args, memory, index):
    """Run one case; return (observation dict, outcome)."""
    exc = None
    result = None
    try:
        result = m.run(args, memory, index)
    except Exception as e:  # Unchanged/Skip/ValueError/UcError: all are outcomes here
        if isinstance(e, (KeyboardInterrupt, MemoryError)):
            raise
        exc = e
    out = outcome_of(exc)
    if result is not None and hasattr(memory, "world_ranges"):
        from btdm_world import asserted
        if asserted(result[2]):
            out = "world-assert"
    obs = {
        "outcome": out,
        "result": repr(result) if result is not None else None,
        "arena": result[1] if result is not None else None,
        "mmio_loads": list(m.mmio_loads),
        "callmem": list(m.callmem),
        "widemem": list(getattr(m, "widemem", []) or []) if result is not None else None,
        "mmiow": v.mmiow_of(m),
        "calleeargs": repr(v.calleeargs_of(m)),
        "imgref": repr(v.imgref_of(m)),
        "spmem": repr(v.spmem_of(m)),
    }
    if m.hiword is not None:
        obs["hiword_calls"] = m.hiword.calls
        obs["hiword_applied"] = list(m.hiword.applied)
    if m.gret is not None:
        obs["gret_calls"] = m.gret.calls
        obs["gret_applied"] = list(m.gret.applied)
    return obs, out


# Which observations each pass compares in verify.py (others are reported but not graded).
COMPARED = {
    "main": {"outcome", "result", "mmio_loads", "callmem", "widemem", "mmiow", "calleeargs", "imgref", "spmem"},
    "rom": {"outcome", "result", "callmem", "widemem", "mmiow", "calleeargs", "imgref", "spmem"},
    "altfill": {"outcome", "result", "mmio_loads", "callmem", "mmiow", "calleeargs", "imgref", "spmem"},
    "hiword": {"outcome", "result", "mmio_loads", "callmem", "widemem", "mmiow", "calleeargs", "imgref", "spmem",
               "hiword_applied"},
    "gret": {"outcome", "result", "mmio_loads", "callmem", "widemem", "mmiow", "calleeargs", "imgref", "spmem",
             "gret_applied"},
}


def byte_ranges(a, b, base, limit=6):
    out = []
    i, n = 0, min(len(a), len(b))
    while i < n and len(out) < limit:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            out.append([hex(base + i), j - i, a[i:min(j, i + 8)].hex(), b[i:min(j, i + 8)].hex()])
            i = j
        else:
            i += 1
    return out


def diff(seq_obs, fresh_obs, seq_m, fresh_m):
    """{field: detail} for differing observations."""
    d = {}
    for k in seq_obs:
        if k == "arena":
            continue
        if seq_obs[k] != fresh_obs.get(k):
            if k == "widemem" and seq_obs[k] and fresh_obs[k]:
                pages = [p for (p, h), (_, g) in zip(seq_obs[k], fresh_obs[k]) if h != g]
                ranges = []
                for p in pages[:8]:
                    size = v.WIDEMEM_PAGE - (p % v.WIDEMEM_PAGE)
                    try:
                        a = bytes(seq_m.cpu.mem_read(p, size))
                        b = bytes(fresh_m.cpu.mem_read(p, size))
                    except Exception:
                        continue
                    ranges += byte_ranges(a, b, p, 4)
                d[k] = {"pages": [hex(p) for p in pages[:16]], "npages": len(pages), "bytes": ranges[:12]}
            elif k == "result" and seq_obs["arena"] is not None and fresh_obs["arena"] is not None \
                    and seq_obs["arena"] != fresh_obs["arena"]:
                d[k] = {"arena_bytes": byte_ranges(seq_obs["arena"], fresh_obs["arena"], 0, 6),
                        "arena_len": [len(seq_obs["arena"]), len(fresh_obs["arena"])]}
            elif k == "mmio_loads":
                a, b = seq_obs[k], fresh_obs[k]
                i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                d[k] = {"position": i, "seq": repr(a[i:i + 2])[:200], "fresh": repr(b[i:i + 2])[:200],
                        "len": [len(a), len(b)]}
            else:
                d[k] = {"seq": repr(seq_obs[k])[:240], "fresh": repr(fresh_obs.get(k))[:240]}
    return d


def py_state(m):
    """Plain Python attributes of a machine (family callback state such as allocator bumps)."""
    out = {}
    for k, val in vars(m).items():
        if isinstance(val, (bool, int, str, bytes, tuple)) or (isinstance(val, dict) and len(val) < 64):
            out[k] = repr(val)[:200]
    return out


def py_state_diff(a, b):
    sa, sb = py_state(a), py_state(b)
    skip = {"entry_regs", "edges"}  # edges: branch coverage, accumulated on purpose
    return {k: [sa.get(k), sb.get(k)] for k in sorted(set(sa) | set(sb)) if k not in skip and sa.get(k) != sb.get(k)}


SKIPLIKE = ("Unchanged", "Skip", "Error", "world-assert", "ValueError", "UcError")


def candidate_skipped(outcome, pass_name):
    """True if verify.py would not run the candidate after retail's outcome in this pass."""
    if pass_name in ("main", "rom"):
        return False  # a retail fault aborts the grade; no case is skipped on one side only
    return outcome != "ran"


def audit(name, passes, out_dir):
    t0 = time.time()
    rec = {"name": name, "family": v.TARGETS[name][3], "passes": {}}
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        code, error = v.build(work, name, None)
        if code:
            rec["error"] = f"build: {error}"
            return rec
        v.shared.MUTATIONS = {name: v.TARGETS[name][-1]}
        elf = work / "retail.elf"
        case_list = list(v.cases(name, shared.ARENA, v.NVS, v.IC, v.case))
        if MAX_CASES:
            case_list = case_list[:MAX_CASES]
        rec["cases"] = len(case_list)
        rec["build_s"] = round(time.time() - t0, 2)

        def make(kind):
            if kind == "main":
                return v.Machine(elf, name, track=True)
            if kind == "rom":
                return v.Machine(elf, name, track=True, rom_real=v.rom_real.spec(name, v.TARGETS[name][3]))
            return v.Machine(elf, name, **{kind: True})

        t1 = time.time()
        make("main")
        rec["machine_s"] = round(time.time() - t1, 3)

        plan = ["main"]
        if "rom" in passes and v.rom_real.spec(name, v.TARGETS[name][3]) is not None:
            plan.append("rom")
        if "altfill" in passes and v.altfill_exempt(name) is None:
            plan.append("altfill")
        gate = {}
        for p in ["main", "rom", "altfill", "hiword", "gret"]:
            if p not in passes:
                continue
            if p == "rom" and "rom" not in plan:
                continue
            if p == "altfill" and "altfill" not in plan:
                continue
            if p == "hiword" and v.hiword_exempt(name) is not None:
                continue
            if p == "gret" and (not v.gret_enabled() or v.gret_exempt(name) is not None):
                continue
            if p in ("hiword", "gret"):
                probe = make("main")
                if getattr(probe, p) is None:
                    continue  # no pair stub / not a gret family: the pass never runs
                # verify.py runs the pass only on cases where a main-pass machine counted a call
                # (retail or candidate; retail here). The gate is read from the main sequential run.
                indices = [i for i, n in enumerate(gate.get(p, [])) if n]
                if p == "gret":
                    if v.gret_skip(name) is not None:
                        continue
            else:
                indices = list(range(len(case_list)))
            tp = time.time()
            seq = None
            prec = {"run_cases": len(indices), "dependent": [], "outcomes": {}}
            history = []  # (index, outcome)
            for i in indices:
                if seq is None:
                    seq = make(p)  # hiword/gret machines are built on the first gated case, as in verify.py
                args, memory = case_list[i]
                s_obs, s_out = run_case(seq, args, memory, i)
                if PLANT is not None:
                    # Positive control: a leftover store after every sequential case, as a
                    # body would leave one (the next case's widemem must show it).
                    seq.cpu.mem_write(PLANT, bytes([0xA5 ^ (i & 0xFF)]))
                if p == "main":
                    for g in ("hiword", "gret"):
                        cnt = s_obs.get(f"{g}_calls")
                        gate.setdefault(g, []).append(cnt or 0)
                fresh = make(p)
                f_obs, f_out = run_case(fresh, args, memory, i)
                key = s_out.split(":")[0]
                prec["outcomes"][key] = prec["outcomes"].get(key, 0) + 1
                d = diff(s_obs, f_obs, seq, fresh)
                ps = py_state_diff(seq, fresh)
                if ps:
                    prec["py_state_cases"] = prec.get("py_state_cases", 0) + 1
                    keys = prec.setdefault("py_state_keys", {})
                    for k in ps:
                        keys[k] = keys.get(k, 0) + 1
                if d:
                    # Determinism control: a second fresh machine must agree with the first.
                    again, _ = run_case(make(p), args, memory, i)
                    nondet = sorted(k for k in d if again.get(k) != f_obs.get(k))
                    graded = sorted(set(d) & COMPARED[p])
                    entry = {"case": i, "fields": sorted(d), "graded": graded, "detail": d,
                             "nondeterministic": nondet, "py_state": ps}
                    hazards = [(h, o) for h, o in history if candidate_skipped(o, p)]
                    entry["earlier_candidate_skips"] = len(hazards)
                    prec["dependent"].append(entry)
                    if isinstance(d.get("result"), dict) and "arena_bytes" in d["result"]:
                        prec.setdefault("arena_cases", []).append(i)  # untruncated
                    if hazards and graded and len(prec.setdefault("attrib", [])) < MAX_ATTRIB:
                        # Replay the most recent skip-like case h, then j, on a fresh machine.
                        found = []
                        for h, o in reversed(hazards[-4:]):
                            m2 = make(p)
                            run_case(m2, *case_list[h], h)
                            a_obs, _ = run_case(m2, args, memory, i)
                            dd = diff(a_obs, f_obs, m2, fresh)
                            g2 = sorted(set(dd) & COMPARED[p])
                            if g2:
                                found.append({"earlier": h, "earlier_outcome": o, "graded": g2,
                                              "detail": {k: dd[k] for k in g2}})
                        prec["attrib"].append({"case": i, "hazards_tried": [h for h, _ in hazards[-4:]],
                                               "leaks_from_skipped": found})
                history.append((i, s_out))
            prec["seconds"] = round(time.time() - tp, 2)
            prec["n_dependent"] = len(prec["dependent"])
            prec["n_dependent_graded"] = sum(1 for e in prec["dependent"] if e["graded"])
            prec["dependent"] = prec["dependent"][:20]
            rec["passes"][p] = prec
    rec["seconds"] = round(time.time() - t0, 2)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--all", action="store_true", help="every TARGETS entry")
    ap.add_argument("--shard", default="0/1", help="K/N: this process takes names[K::N]")
    ap.add_argument("--out", type=Path, required=True, help="directory for NAME.json records")
    ap.add_argument("--passes", default="main,rom,altfill,hiword,gret")
    ap.add_argument("--plant", type=lambda x: int(x, 0), help="positive control: store a byte here after every sequential case")
    ap.add_argument("--max-cases", type=int, default=0, help="only the first N cases of each body")
    a = ap.parse_args()
    global PLANT, MAX_CASES
    PLANT = a.plant
    MAX_CASES = a.max_cases
    names = sorted(v.TARGETS) if a.all else a.names
    k, n = (int(x) for x in a.shard.split("/"))
    names = names[k::n]
    passes = set(a.passes.split(","))
    a.out.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = a.out / f"{name}.json"
        if path.exists():
            continue
        try:
            rec = audit(name, passes, a.out)
        except Exception as exc:
            rec = {"name": name, "error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1500:]}
        path.write_text(json.dumps(rec, default=lambda o: o.hex() if isinstance(o, (bytes, bytearray)) else repr(o)) + "\n")
        print(name, rec.get("seconds"), {p: r.get("n_dependent") for p, r in rec.get("passes", {}).items()},
              rec.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
