# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""TX-descriptor store census (flow-insensitive, interprocedural, over-approximating).

usage: descscan.py OUT_JSON LISTING [LISTING ...]
LISTING is `riscv32-esp-elf-objdump -dr --no-show-raw-insn` output of an archive or a ROM ELF
(regenerate as in README.md; no listing is shipped).

A frame (esf_buf) points at its TX descriptor at +44. A register is tagged DESC+k when, by any
definition anywhere in the function (flow-insensitive, so every path is covered):
  - it is loaded from 44(any register)            -> DESC+0  (over-approximates: every +44 load)
  - it is a parameter the propagation marked DESC  -> DESC+0
  - it is copied (mv) or offset (addi) from DESC+j -> DESC+j(+imm), kept within -128..128
    (a store reaching bytes 0..23 from outside that window would need an offset beyond it; the
    bound also terminates loops such as addi r,r,4)
A store sb/sh/sw x,off(r) with r tagged DESC+k writes descriptor bytes [k+off, k+off+width).
A call or tail call whose argument register holds DESC marks that callee parameter DESC, and the
scan repeats until no new parameter is marked. memset/memcpy/memmove with a0 = DESC is a bulk
write. Every write to descriptor offsets 0..23 is reported with the function, site and the stored
register's definitions in that function, for the proof to classify.
"""
import collections, json, re, sys

INS = re.compile(r"^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$")
FUNC = re.compile(r"^([0-9a-f]+) <([^>]+)>:$")
RELOC = re.compile(r"^\s+[0-9a-f]+:\s+R_RISCV_(CALL|CALL_PLT|JAL|RVC_JUMP)\s+(\S+)")
ARG = [f"a{i}" for i in range(8)]
BULK = {"memset", "memcpy", "memmove"}


def parse(paths):
    funcs = collections.OrderedDict()
    for path in paths:
        fn = None
        for line in open(path, errors="replace"):
            m = FUNC.match(line)
            if m:
                name = m.group(2)
                if not name.startswith(".L"):
                    fn = f"{path.split('/')[-1]}:{name}"
                    funcs[fn] = {"name": name, "ins": [], "calls": {}}
                continue
            if fn is None:
                continue
            m = RELOC.match(line)
            if m and funcs[fn]["ins"]:
                funcs[fn]["calls"][funcs[fn]["ins"][-1][0]] = m.group(2)
                continue
            m = INS.match(line)
            if m and "R_RISCV" not in line:
                ops = [o.strip() for o in m.group(3).split("#")[0].split(",")] if m.group(3) else []
                funcs[fn]["ins"].append((m.group(1), m.group(2), ops))
                # ROM listings carry no relocations: a direct jal/j names its target in <...>
                t = re.search(r"<([^>+]+)>\s*$", m.group(3).split("#")[0]) if m.group(2) in ("jal", "j") else None
                if t:
                    funcs[fn]["calls"][m.group(1)] = t.group(1)
    return funcs


def offset_reg(op):
    m = re.match(r"(-?\d+)\((\w+)\)", op)
    return (int(m.group(1)), m.group(2)) if m else (None, None)


def tags_of(f, params):
    """Flow-insensitive DESC tags: reg -> set of offsets k."""
    tags = collections.defaultdict(set)
    for p in params:
        tags[ARG[p]].add(0)
    changed = True
    while changed:
        changed = False
        for _, op, ops in f["ins"]:
            new = None
            if op == "lw" and len(ops) == 2:
                off, base = offset_reg(ops[1])
                if off == 44:
                    new = (ops[0], {0})
            elif op in ("mv", "c.mv") and len(ops) == 2 and tags.get(ops[1]):
                new = (ops[0], set(tags[ops[1]]))
            elif op in ("addi", "c.addi") and len(ops) == 3 and tags.get(ops[1]):
                try:
                    imm = int(ops[2], 0)
                except ValueError:
                    imm = None
                if imm is not None:
                    # offsets outside a window around the descriptor cannot reach bytes 0..23 through
                    # a store's 12-bit offset at our scale; the bound also ends loops (addi r,r,4)
                    new = (ops[0], {k + imm for k in tags[ops[1]] if -128 <= k + imm <= 128})
            if new and not new[1] <= tags[new[0]]:
                tags[new[0]] |= new[1]
                changed = True
    return tags


def defs_of(f, reg):
    return [f"{a}:{op} {','.join(o)}" for a, op, o in f["ins"] if o and o[0] == reg and not op.startswith("s")][:4]


def main():
    out_path, listings = sys.argv[1], sys.argv[2:]
    funcs = parse(listings)
    by_name = collections.defaultdict(list)
    for key, f in funcs.items():
        by_name[f["name"]].append(key)
    params = collections.defaultdict(set)
    tagcache = {}
    work = collections.deque(funcs)
    queued = set(funcs)
    while work:  # worklist: re-tag a function only when its DESC parameters grow
        key = work.popleft(); queued.discard(key)
        f = funcs[key]
        tags = tags_of(f, params[key])
        tagcache[key] = tags
        for addr, callee in f["calls"].items():
            regs_at = tags
            for i, r in enumerate(ARG):
                if 0 in regs_at.get(r, ()):
                    for ck in by_name.get(callee, ()):
                        if i not in params[ck]:
                            params[ck].add(i)
                            if ck not in queued:
                                work.append(ck); queued.add(ck)
    writes = []
    for key, f in funcs.items():
        tags = tagcache[key]
        for addr, op, ops in f["ins"]:
            if op in ("sb", "sh", "sw") and len(ops) == 2:
                off, base = offset_reg(ops[1])
                if off is None:
                    continue
                width = {"sb": 1, "sh": 2, "sw": 4}[op]
                for k in sorted(tags.get(base, ())):
                    lo = k + off
                    if 0 <= lo < 24:
                        writes.append({"function": f["name"], "listing": key.split(":")[0], "site": addr,
                                       "desc_offset": lo, "width": width, "value": ops[0],
                                       "value_defs": defs_of(f, ops[0]) if ops[0] != "zero" else ["zero"]})
            callee = f["calls"].get(addr)
            if callee in BULK and 0 in tags.get("a0", ()):
                writes.append({"function": f["name"], "listing": key.split(":")[0], "site": addr,
                               "desc_offset": 0, "width": "bulk", "value": callee,
                               "value_defs": [f"{callee}(a0=DESC)"]})
    report = {"listings": [l.split("/")[-1] for l in listings],
              "desc_params": {k: sorted(v) for k, v in sorted(params.items()) if v},
              "writes": writes}
    json.dump(report, open(out_path, "w"), indent=1)
    byoff = collections.Counter((w["desc_offset"], w["width"]) for w in writes)
    print(f"{len(writes)} descriptor writes in {len({w['function'] for w in writes})} functions;",
          f"{len(report['desc_params'])} functions take a DESC parameter")
    print(sorted(byoff.items(), key=str)[:24])


if __name__ == "__main__":
    main()
