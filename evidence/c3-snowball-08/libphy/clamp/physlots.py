# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Flow-insensitive g_phyFuns slot-reader census over libphy.a (phy-clamp, 2026-12-22).

usage: python3 -I physlots.py PHY.dis PHY.syms [OFF ...]
       (PHY.dis = riscv32-esp-elf-objdump -dr libphy.a; PHY.syms = riscv32-esp-elf-readelf -sW libphy.a;
        OFF = slot byte offsets, default 40)

Relocations name g_phyFuns, its section symbol, or (inside the defining member, phy_init.o) a
section anchor .LANCHORn; an anchor counts when PHY.syms puts it in g_phyFuns's section at
g_phyFuns's value and the relocation has no addend (anchor- and addend-aware, as the writer-census
rules ask).

For every function (section-at-zero member function) that loads the g_phyFuns pointer (an `lw`
carrying a R_RISCV_LO12_I / PCREL_LO12_I relocation against g_phyFuns or its own .bss section) or
forms its address (an addi/mv carrying that relocation), the table registers are the destinations
of those loads, of displacement-0 word loads through an address register (phy_init.o
phy_rfcal_data_check_value keeps the address in a saved register: the known positive the first
version missed), `mv` copies of either, and registers reloaded from a stack slot a table register
was stored to (all flow-insensitive, iterated to a fixpoint).  For each slot offset it prints:
  tracked  `lw rd, OFF(base)` with base a table register;
  any      every `lw rd, OFF(base)` (base != sp) in a table-loading function (over-approximation,
           read by hand where it differs from tracked).
Functions that never load the pointer are listed with their count only: the table pointer is a
global loaded where used (no libphy.a function takes it as an argument; checked below by the
`a0..a7 <- table` copies before calls, printed as 'passes-table')."""
import collections, re, sys

funcs = collections.OrderedDict()
fmember = {}
cur = None
member = "?"
for line in open(sys.argv[1]):
    m = re.match(r"^(\S+\.o):\s+file format", line)
    if m:
        member = m.group(1); continue
    m = re.match(r"^([0-9a-f]{8}) <(.*)>:$", line)
    if m:
        if not m.group(2).startswith(".L"):      # local labels stay inside their function
            cur = f"{member}:{m.group(2)}"; funcs.setdefault(cur, []); fmember[cur] = member
        continue
    m = re.match(r"^\s+([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
    if m and cur:
        funcs[cur].append([int(m.group(1), 16), m.group(2), m.group(3).split("#")[0].strip(), None])
        continue
    m = re.match(r"^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)", line)
    if m and cur and funcs[cur] and m.group(2) != "R_RISCV_RELAX":
        funcs[cur][-1][3] = (m.group(2), m.group(3))

offs = [int(x) for x in sys.argv[3:]] or [40]

# per member: the local names (anchors, section symbol) that denote g_phyFuns itself
aliases = collections.defaultdict(set)
syms, mem = collections.defaultdict(list), None
for line in open(sys.argv[2]):
    m = re.match(r"^File: .*\((\S+\.o)\)$", line.strip())
    if m:
        mem = m.group(1); continue
    f = line.split()
    if mem and len(f) >= 8 and re.fullmatch(r"\d+:", f[0]):
        syms[mem].append((f[7], f[6], int(f[1], 16)))          # name, section index, value
for mem, rows in syms.items():
    for name, ndx, val in rows:
        if name == "g_phyFuns" and ndx != "UND":
            aliases[mem] |= {n for n, nx, v in rows if nx == ndx and v == val}
for mem in aliases:
    aliases[mem].add("g_phyFuns")


def is_tab(rel, mem):
    if not rel or rel[0] not in ("R_RISCV_LO12_I", "R_RISCV_PCREL_LO12_I"):
        return False
    name = re.sub(r"\+0x0$", "", rel[1])
    return name in aliases.get(mem, {"g_phyFuns"})

seeds, tracked, anyhits, passes = 0, collections.defaultdict(list), collections.defaultdict(list), []
for f, ins in funcs.items():
    tab = {re.match(r"(\w+),", a).group(1) for _, op, a, rel in ins if op in ("lw", "c.lw") and is_tab(rel, fmember[f])}
    # registers holding the ADDRESS of g_phyFuns (addi/mv carrying the LO12 relocation): a word load
    # through one of them at displacement 0 loads the table pointer
    addr = {re.match(r"(\w+),", a).group(1) for _, op, a, rel in ins if op not in ("lw", "c.lw") and is_tab(rel, fmember[f])
            and re.match(r"(\w+),", a)}
    if not tab and not addr:
        continue
    seeds += 1
    spill = set()
    for _ in range(6):
        for _, op, a, _r in ins:
            ops = [x.strip() for x in a.split(",")]
            if op in ("mv", "c.mv") and len(ops) == 2 and ops[1] in addr:
                addr.add(ops[0])
            m0 = re.match(r"(\w+),0\((\w+)\)$", a)
            if op in ("lw", "c.lw") and m0 and m0.group(2) in addr:
                tab.add(m0.group(1))
            if op in ("mv", "c.mv") and len(ops) == 2 and ops[1] in tab:
                tab.add(ops[0])
            m = re.match(r"(\w+),(-?\d+)\(sp\)$", a)
            if op in ("sw", "c.swsp") and m and m.group(1) in tab:
                spill.add(int(m.group(2)))
            if op in ("lw", "c.lwsp") and m and int(m.group(2)) in spill:
                tab.add(m.group(1))
    for ad, op, a, _r in ins:
        m = re.match(r"(\w+),(-?\d+)\((\w+)\)$", a)
        if op in ("lw", "c.lw") and m and int(m.group(2)) in offs and m.group(3) != "sp":
            anyhits[int(m.group(2))].append(f"{f}+{ad:#x}" + ("" if m.group(3) in tab else "(untracked base)"))
            if m.group(3) in tab:
                tracked[int(m.group(2))].append(f"{f}+{ad:#x}")
        if op in ("mv", "c.mv"):
            d, s = [x.strip() for x in a.split(",")]
            if s in tab and d in {f"a{i}" for i in range(8)} and d not in tab:
                passes.append(f"{f}+{ad:#x}")
print("functions:", len(funcs), "loading g_phyFuns:", seeds)
for off in offs:
    t = tracked.get(off, [])
    print(f"slot {off} ({off // 4} words) tracked {len(t)} sites in {len({x.rsplit('+', 1)[0] for x in t})} functions")
    for x in t:
        print("  tracked", x)
    for x in anyhits.get(off, []):
        if x not in t:
            print("  any    ", x)
print("passes-table:", passes or "none")
print("g_phyFuns aliases:", {m: sorted(a) for m, a in aliases.items()})
