#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Board entry-state dumps -> oracle cases (c3-snowball-08 option ii).

Reads a board console log with the STATE dump of tools/mesh_state_dump/gen.py wrappers and, per dumped
entry of a body, builds an oracle case against generic base case b:

  globals  each recorded libmesh data object is written at its arena offset (the family's LAYOUT entry
           whose section list holds the object's input section); objects without one are left at b;
  args     a register holding the address of (or inside) a recorded object becomes that arena address;
           a register holding another DRAM address points at bufs[i] (arena+0x2800+i*0x180, as the
           generic cases use) with the recorded pointer bytes written there; others are passed as is;
  fidelity every aligned word of copied bytes that holds a DRAM address (a deeper pointer, meaningless
           in the oracle) keeps base b's bytes instead: deeper pointers fall back to the base fill.

Credit rule (coordinator, 2026-12-18): an arm is credited only when its tested value derives from
captured bytes. The case is run on retail under all twelve generic base fills b = 0..11 with the same
captured overlay; let I be the branch outcomes reached under every fill. The case is emitted (with the
base b that reaches the most new outcomes) only if every outcome it reaches that the body's existing
cases do not (computed here by running the body's current case list on the same retail machine) is in I. So no outcome a board case
adds can depend on the fallback bytes.

Identity scrub (--scrub FILE, kept out of the tree): the round's MACs, mesh ID, mesh-AP password and
router SSID are replaced everywhere in the captured bytes, consistently (same value -> same placeholder,
so equalities between captured fields survive), before anything is written; an argument register or
an aligned captured word whose four bytes occur inside one of those secrets is zeroed. FILE is JSON
{"replace": [[hex_from, hex_to], ...]}.

Writes oracle/rv32/mesh_board_cases/<body>.json (case family "mesh-board"; provenance per case: board
role, scenario, round, call number, the image the dump came from).

    uv run --script tools/mesh_state_dump/to_cases.py LOG MANIFEST.json --scenario a --round TS --image retail \\
        [--body NAME ...] [--out oracle/rv32/mesh_board_cases]
"""
import argparse, json, struct, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RV32 = ROOT / "oracle/rv32"
sys.path.insert(0, str(RV32))
DRAM = (0x3FC80000, 0x3FCE0000)
GENERIC = 12
FIDELITY = ("Board-derived cases (c3-snowball-08 option ii): arguments, the libmesh data objects the body's "
            "retail section references, and one level of pointer-argument bytes are copied from a board "
            "entry; deeper pointers keep the base case's fill. A case is kept only if every branch outcome it "
            "adds is reached under all twelve generic base fills with the same captured bytes, so its credit "
            "derives from captured bytes alone.")


def parse(log, manifest):
    bodies = manifest["bodies"]
    blob = bytearray()
    names = {}
    for line in Path(log).read_bytes().decode(errors="replace").splitlines():
        if line.startswith("STATEMAP "):
            p = line.split()
            names[int(p[1])] = p[2]
        elif line.startswith("STATELOG "):
            p = line.split()
            if int(p[1], 16) != len(blob):
                raise SystemExit(f"STATELOG gap at {p[1]} (have {len(blob):x})")
            blob += bytes.fromhex(p[2])
    for i, b in enumerate(bodies):
        if names.get(i, b["name"]) != b["name"]:
            raise SystemExit(f"dump id {i} is {names.get(i)}, manifest says {b['name']} (different build?)")
    out, pos = [], 0
    while pos < len(blob):
        magic, ident, call = struct.unpack_from("<HHI", blob, pos); pos += 8
        if magic != 0xC35D:
            raise SystemExit(f"bad record at {pos - 8:x}")
        regs = list(struct.unpack_from("<8I", blob, pos)); pos += 32
        objs = []
        for g in bodies[ident]["globals"]:
            addr, size = struct.unpack_from("<IH", blob, pos); pos += 6
            objs.append(dict(g, addr=addr, data=bytes(blob[pos:pos + size]))); pos += size
        ptrs = []
        for _ in range(8):
            flag = blob[pos]; pos += 1
            if flag:
                ptrs.append(bytes(blob[pos:pos + manifest["ptr"]])); pos += manifest["ptr"]
            else:
                ptrs.append(None)
        out.append(dict(body=bodies[ident]["name"], call=call, regs=regs, objs=objs, ptrs=ptrs))
    return out


def load_scrub(path):
    if not path:
        return []
    rows = json.loads(Path(path).read_text())["replace"]
    return [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in rows]


def scrub_bytes(data, rules):
    data = bytes(data)
    for a, b in rules:
        data = data.replace(a, b)
    out = bytearray(data)
    for i in range(0, len(out) - 3, 4):
        w = bytes(out[i:i + 4])
        if w != bytes(4) and any(len(a) >= 4 and w in a for a, _ in rules):
            out[i:i + 4] = bytes(4)
    return bytes(out)


def scrub_record(rec, rules):
    if not rules:
        return rec
    regs = scrub_bytes(struct.pack("<8I", *rec["regs"]), rules)
    rec = dict(rec, regs=list(struct.unpack("<8I", regs)))
    rec["objs"] = [dict(o, data=scrub_bytes(o["data"], rules)) for o in rec["objs"]]
    rec["ptrs"] = [None if p is None else scrub_bytes(p, rules) for p in rec["ptrs"]]
    return rec


def layout_offsets(cb):
    """input section name -> (arena offset, size) from the family LAYOUT."""
    sec = {}
    for name, (sections, off, size) in cb.LAYOUT.items():
        for s in sections or []:
            sec.setdefault(s, (off, size))
    return sec


def sanitize(data, base_bytes):
    """Aligned DRAM-address words fall back to the base bytes."""
    data = bytearray(data)
    for i in range(0, len(data) - 3, 4):
        w = struct.unpack_from("<I", data, i)[0]
        if DRAM[0] <= w < DRAM[1]:
            data[i:i + 4] = base_bytes[i:i + 4]
    return bytes(data)


def overlay(rec, base_mem, arena, cb):
    secs = layout_offsets(cb)
    writes = {}  # arena offset -> bytes
    placed = []  # (board addr, size, arena addr)
    for o in rec["objs"]:
        hit = secs.get(o["section"])
        if not hit or not o["addr"]:
            continue
        off, size = hit
        data = o["data"][:size]
        writes[off] = sanitize(data, base_mem[off:off + len(data)])
        placed.append((o["addr"], len(o["data"]), arena + off))
    args = []
    for i, r in enumerate(rec["regs"]):
        inside = next((a + (r - b) for b, n, a in placed if b <= r < b + n), None)
        if inside is not None:
            args.append(inside)
        elif rec["ptrs"][i] is not None and i < 6:
            off = 0x2800 + i * 0x180
            data = rec["ptrs"][i][:0x180]
            writes[off] = sanitize(data, base_mem[off:off + len(data)])
            args.append(arena + off)
        else:
            args.append(r)
    return args, writes


def apply(base_mem, writes):
    m = bytearray(base_mem)
    for off, data in writes.items():
        m[off:off + len(data)] = data
    return bytes(m)


def outcomes(searcher, args, memory, index):
    s = searcher
    s.m.edges = {pc: set() for pc in s.m.edges}
    got = s.try_case(tuple(args), memory, index)
    if got is None:
        return None
    return {(pc - s.m.entry, nxt - s.m.entry) for pc, e in s.m.edges.items() for nxt in e}


def existing(receipts, body):
    p = Path(receipts) / f"{body}.json"
    if not p.is_file():
        return None
    e = json.loads(p.read_text()).get("conditional_branch_edges") or {}
    return {(int(s, 16), int(t, 16)) for s, ts in e.items() for t in ts}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log"); ap.add_argument("manifest")
    ap.add_argument("--scenario", required=True); ap.add_argument("--round", required=True)
    ap.add_argument("--image", required=True, choices=("retail", "source"))
    ap.add_argument("--body", action="append", default=[])
    ap.add_argument("--out", default=str(RV32 / "mesh_board_cases"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--scrub", help="identity replacement rules (JSON, not committed)")
    args = ap.parse_args(argv)
    import case_search as CS
    from targets import TARGETS
    manifest = json.loads(Path(args.manifest).read_text())
    rules = load_scrub(args.scrub)
    recs = [scrub_record(r, rules) for r in parse(args.log, manifest)]
    bodies = sorted({r["body"] for r in recs} & (set(args.body) or {r["body"] for r in recs}))
    report = {}
    for body in bodies:
        if body not in TARGETS:
            report[body] = "not an oracle target"; continue
        cfg = CS.config_for(body)
        with tempfile.TemporaryDirectory() as work:
            code, error = CS.V.build(Path(work), body, None)
            if code:
                report[body] = f"build failed: {error}"; continue
            s = CS.Searcher(Path(work) / "retail.elf", body, cfg)
            base = cfg.base_cases(body)[:GENERIC]
            # Existing coverage: every outcome the body's current case list reaches on retail (the same
            # machine, run case by case as the verifier runs them).
            have = set()
            for i, (ca, cm) in enumerate(CS.T.cases(body, CS.ARENA, CS.V.NVS, CS.V.IC, CS.V.case)):
                got = outcomes(s, ca, cm, i)
                if got:
                    have |= got
            cb = cfg.callbacks(body)
            kept = []
            out_path = Path(args.out) / f"{body}.json"
            prior = json.loads(out_path.read_text())["cases"] if out_path.is_file() else []
            gained = set()
            for rec in [r for r in recs if r["body"] == body]:
                per = []
                for b, (bargs, bmem) in enumerate(base):
                    a, w = overlay(rec, bytes(bmem), CS.ARENA, cb)
                    per.append((a, w, outcomes(s, a, apply(bytes(bmem), w), b)))
                if any(o is None for *_, o in per):
                    report.setdefault(body, []).append(f"call {rec['call']}: retail faults under some base fill")
                    continue
                inv = set.intersection(*[o for *_, o in per])
                best = None
                for b, (a, w, o) in enumerate(per):
                    new = o - have - gained
                    if new and new <= inv and (best is None or len(new) > len(best[3])):
                        best = (b, a, w, new)
                if best is None:
                    anynew = set().union(*[o for *_, o in per]) - have - gained
                    report.setdefault(body, []).append(
                        f"call {rec['call']}: nothing new that is fill-invariant"
                        + (f" (new only under some fills: {sorted(f'{x:#x}->{y:#x}' for x, y in anynew)})" if anynew else ""))
                    continue
                b, a, w, new = best
                gained |= new
                diff = [[off, data.hex()] for off, data in sorted(w.items()) if data != bytes(base[b][1])[off:off + len(data)]]
                kept.append({"base": b, "args": a, "diff": diff, "credited": sorted(f"{x:#x}->{y:#x}" for x, y in new),
                             "provenance": {"board": "dut", "peer": "peer", "scenario": args.scenario,
                                            "round": args.round, "call": rec["call"], "image": args.image}})
            report.setdefault(body, [])
            if kept and not args.dry_run:
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(json.dumps({"function": body, "family": "mesh-board", "generator":
                                                "tools/mesh_state_dump/to_cases.py", "fidelity": FIDELITY,
                                                "cases": prior + kept}, indent=1) + "\n")
            report[body] = {"kept": len(kept), "new_outcomes": sorted(f"{x:#x}->{y:#x}" for x, y in gained),
                            "notes": report[body]}
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
