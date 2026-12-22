#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM read-set / write-set census for the BT domain screen's stub callees (bt-slots, 2026-12-22).

Coordinator ruling 2026-12-22 ("BT domain screen", item 2): a ROM-table callee may be treated as
uncoupled only when a census shows it reads no state the case otherwise determines (other stub
results, globals the case sets, argument memory) and stores through no argument pointer.

usage:
  btrw.py scan-rom ELF OUT_JSON            per-function local summaries, one ROM revision
  btrw.py scan-flash OUT_JSON ARCHIVE      per-function local summaries, libbtdm_app.a
  btrw.py verdict RETURNS CALLERS RUN_DIR OUT_JSON
        RETURNS  oracle/rv32/btdm_stub_returns.json (bt-audit-2), CALLERS btdm_stub_callers.json;
        RUN_DIR  holds rom-rw-rev{0,3,101}.json, flash-rw.json and flash.json (btslots.py flash,
                 for the slot map); BTSLOTS_HELD must name the held list (output is scrubbed).
  btrw.py selftest

Engine: btslots.py's dataflow with RWMODE on. Every load and store is classified by its base
register's tags: argument memory (`arg`, a value derived from an entry argument register, or a
pointer loaded from argument memory), a global (`glob`: a DRAM constant address, a relocation to a
non-constant symbol, or `*G`, memory reached through a pointer loaded from global G), MMIO
(`mmio`, by 4 KB page), constant data (ROM DROM/IROM, flash .rodata: not state), the stack (not
state), the funcs tables (resolved as calls), or `unknown` (a callee return, a value from unknown
memory, anything else). Calls are recorded with every argument register's tags: direct jal/j
out of the function (ROM), R_RISCV_CALL (flash), funcs-slot calls (resolved through the slot map
and the C3 ROM linker scripts: a name bound to ROM runs the ROM copy of that revision, otherwise
the flash body), and opaque indirect calls.

Transitive summary (fixpoint over the call graph): a callee's argument reads and writes are mapped
through the caller's argument tags at the call site (entry-derived -> the caller's argument; a
global -> that global; the stack -> local, dropped; anything else -> unknown). Opaque calls and
unresolved targets make the summary `opaque`.

Verdict per (body, callee) pair the screen meets, and per callee:
  uncoupled  only if the callee's transitive summary has no argument read, no store through an
             argument, no unknown read, no opaque or unresolved call, no read of a global (or of
             memory reached through it) that the body's own transitive summary touches (the body
             with its stubbed callees cut: the state the case sets), and no call (transitive) to
             another callee the body stubs; and only if this holds in rev3 and rev101 (the default
             image runs on both; rev0 is reported).
  coupled    otherwise, with every reason.
"""
import collections, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # siblings under python3 -I
import btslots as B


# ------------------------------------------------------------------ scans

def summarize(ev, mode, member_of=None):
    S = collections.defaultdict(lambda: dict(R=set(), W=set(), argR=set(), argW=set(), unkR=0, unkW=0,
                                             mmioR=set(), mmioW=set(), calls=[], opaque=0, retR=set(), retW=set(),
                                             rets=set()))
    for e in ev:
        f = e["func"]
        if mode == "flash":
            f = f"{e['member']}|{f}"
        s = S[f]
        k = e["kind"]
        if k == "RW":
            ident = e["ident"]
            if mode == "flash" and isinstance(ident, str) and ident.lstrip("*").startswith("."):
                ident = ("*" if ident.startswith("*") else "") + f"{e['member']}:{ident.lstrip('*')}"
            if e["cls"] == "arg":
                s["argR" if e["op"] == "R" else "argW"].add(ident)
            elif e["cls"] == "glob":
                s["R" if e["op"] == "R" else "W"].add(ident)
            elif e["cls"] == "ret":
                s["retR" if e["op"] == "R" else "retW"].add(ident)
            elif e["cls"] == "mmio":
                s["mmioR" if e["op"] == "R" else "mmioW"].add(ident)
            else:
                s["unkR" if e["op"] == "R" else "unkW"] += 1
        elif k == "JAL":
            s["calls"].append(dict(kind="addr", target=e["target"], args=_args(e), pc=e["pc"], tail=e.get("tail", False)))
        elif k == "CALL":
            s["calls"].append(dict(kind="slot", target=f"{e['table']}+{e['slot']}", args=_args(e), pc=e["pc"],
                                   tail=e.get("tail", False)))
        elif k == "DIRECT":
            s["calls"].append(dict(kind="name", target=e["callee"], args=_args(e), pc=e["pc"]))
        elif k in ("RW-OPAQUE", "CALL-INDEXED"):
            s["opaque"] += 1
            s["calls"].append(dict(kind="opaque", target="?", args=_args(e), pc=e["pc"], tail=e.get("tail", False),
                                   via=e.get("target", [])))
        elif k == "RET":
            s["rets"] |= set(e["a0"])
    out = {}
    for f, s in S.items():
        out[f] = {k: (sorted(v, key=str) if isinstance(v, set) else v) for k, v in s.items()}
    return out


def _args(e):
    return {r: [t for t in a["tags"] if not t.startswith("LK:")] for r, a in e["args"].items()}


def scan_rom(elf, out):
    B.RWMODE = True
    streams, starts, names = B.rom_streams(elf)
    words = B.rom_words(elf)
    wl = sorted(words)
    import bisect
    ev = []
    for s in streams:
        lo, hi = s["ins"][0][0], s["ins"][-1][0] + 4
        jt = set(wl[bisect.bisect_left(wl, lo):bisect.bisect_left(wl, hi)]) | B.code_consts(s["ins"], lo, hi)
        B.run_stream(s["name"], s["ins"], {s["start"]: s["name"]}, ev, "rom", jt=jt)
    nm = subprocess.run([B.tool("nm"), "-n", elf], capture_output=True, text=True, check=True).stdout
    data = sorted({(int(p[0], 16), p[-1]) for p in (l.split() for l in nm.splitlines())
                   if len(p) >= 3 and B.DRAM[0] <= int(p[0], 16) < B.DRAM[1]})
    json.dump(dict(schema="bt-rw-rom/1", elf=os.path.basename(elf),
                   elf_sha256=subprocess.run(["sha256sum", elf], capture_output=True, text=True).stdout.split()[0],
                   functions=summarize(ev, "rom"), func_addr={n: hex(a) for a, n in names.items()},
                   data_symbols=[[hex(a), n] for a, n in data]), open(out, "w"), sort_keys=True)


def scan_flash(out, ar):
    B.RWMODE = True
    txt = subprocess.run([B.tool("objdump"), "-dr", ar], capture_output=True, text=True, check=True).stdout
    jts = B.flash_jumptargets(ar)
    ev = []
    for s in B.parse_listing(txt, "flash"):
        if "text" not in s["section"] and "iram" not in s["section"]:
            continue
        e0 = len(ev)
        B.run_stream(s["name"], s["ins"], s["entries"] or {0: s["section"]}, ev, "flash",
                     faddr=B._flash_faddr(s), jt=jts.get((s["member"], s["section"]), set()))
        for e in ev[e0:]:
            e["member"] = s["member"]
    json.dump(dict(schema="bt-rw-flash/1", archive=os.path.basename(ar),
                   sha256=subprocess.run(["sha256sum", ar], capture_output=True, text=True).stdout.split()[0],
                   functions=summarize(ev, "flash")), open(out, "w"), sort_keys=True)


# ------------------------------------------------------------------ closure

class World:
    """The code a default BT image runs for one ROM revision: ROM functions and flash bodies."""

    def __init__(self, rom, flash, slotmap, binds):
        self.rom, self.flash = rom, flash
        self.addr2rom = {int(a, 16): n for n, a in rom["func_addr"].items()}
        self.flash_by_name = {}
        for k in flash["functions"]:
            self.flash_by_name.setdefault(k.split("|", 1)[1], k)
        self.slotmap, self.binds = slotmap, binds
        self.zero = default_zero_names()
        # one name per address: linker section markers (_bss_start_*, *_end, ...) never name an object
        marker = re.compile(r"^_(bss|data|rodata|stack|heap|dram|iram)_|_(start|end)$|^_(bss|data)_(start|end)")
        best = {}
        for a, n in rom["data_symbols"]:
            a = int(a, 16)
            if a not in best or (marker.search(best[a]) and not marker.search(n)):
                best[a] = n
        self.data = sorted(best.items())
        self.data_addrs = [a for a, _ in self.data]

    def node_for_name(self, n):
        if n in self.zero:
            return ("zero", n)
        if n in self.binds:
            a = self.binds[n][0]
            return ("rom", self.addr2rom[a]) if a in self.addr2rom else None
        if n in self.flash_by_name:
            return ("flash", self.flash_by_name[n])
        return None

    def putc_targets(self, call):
        """An indirect call through the ROM console pointers _putc1/_putc2 -> the handlers a default
        ESP-IDF v6.1.1 C3 image installs (README): _putc1 = ROM ets_write_char_uart (installed by
        ets_install_uart_printf from esp_rom_install_uart_printf, cpu_start.c, UART console default);
        _putc2 = NULL (never installed: no call is made). Anything else -> None (opaque)."""
        via = call.get("via") or []
        if not via:
            return None
        out = []
        for tag in via:
            k, _, v = tag.partition(":")
            if k != "GP":
                return None
            name = self.ident(hex(int(v)) if v.isdigit() else v)
            if name not in PUTC_DEFAULTS:
                return None
            fn = PUTC_DEFAULTS[name]
            if fn is None:
                continue            # never installed in a default image: the guarded call is not made
            if fn not in self.rom["func_addr"]:
                return None
            out.append(("rom", fn))
        return out

    def callback_target(self, tag):
        """A function pointer passed as an argument -> 'arg' (the caller's own argument), a list of
        nodes (a ROM function address, a flash or bound name, the default console handlers), or
        None (opaque)."""
        k, _, v = tag.partition(":")
        if k in ("E", "ED"):
            return "arg"
        if k == "C":
            a = int(v, 16)
            return [("rom", self.addr2rom[a])] if a in self.addr2rom else None
        if k == "F":
            n = self.node_for_name(v)
            return [n] if n and n[0] in ("rom", "flash") else None
        if k == "GP":
            return self.putc_targets(dict(via=[tag]))
        return None

    def resolve(self, call):
        k, t = call["kind"], call["target"]
        if k == "addr":
            if t == "?":
                return [None]
            a = int(t, 16)
            return [("rom", self.addr2rom[a])] if a in self.addr2rom else [None]
        if k == "name":
            return [self.node_for_name(t)]
        if k == "slot":
            occ = self.slotmap.get(t)
            if not occ:
                return [None]
            return [self.node_for_name(n) for n in sorted(occ)]
        return [None]

    def local(self, node):
        if node[0] == "rom":
            return self.rom["functions"].get(node[1], _EMPTY)
        if node[0] == "flash":
            return self.flash["functions"].get(node[1], _EMPTY)
        return _EMPTY

    def ident(self, x):
        """ROM DRAM address -> the data symbol containing it (name), else the address."""
        if isinstance(x, str) and re.fullmatch(r"\*?0x[0-9a-f]+", x):
            star = x.startswith("*")
            a = int(x.lstrip("*"), 16)
            import bisect
            i = bisect.bisect_right(self.data_addrs, a) - 1
            n = self.data[i][1] if i >= 0 else hex(a)
            return ("*" if star else "") + n
        return x


def default_zero_names():
    """Names the default BT configuration's active stub scripts (ble_cca.ld: CCA mode NONE;
    ble_test.ld: BLE QA test off) bind to 0 (the desk-1 `stub` roots): never called."""
    d = os.path.join(os.environ.get("IDF_PATH", ""), "components/esp_rom/esp32c3/ld")
    out = set()
    for f in ("esp32c3.rom.ble_cca.ld", "esp32c3.rom.ble_test.ld"):
        p = os.path.join(d, f)
        if os.path.exists(p):
            txt = re.sub(r"/\*.*?\*/", "", open(p).read(), flags=re.S)
            out |= set(re.findall(r"^\s*([A-Za-z_]\w*)\s*=\s*0\s*;", txt, flags=re.M))
    return out


_EMPTY = dict(R=[], W=[], argR=[], argW=[], unkR=0, unkW=0, mmioR=[], mmioW=[], calls=[], opaque=0, retR=[], retW=[], rets=[])

# The ROM console output path (coordinator ruling 2026-12-22): ESP-IDF's default putc handlers.
# Set to {} to treat every call through _putc1/_putc2 as opaque (the pre-ruling behaviour).
PUTC_DEFAULTS = {"_putc1": "ets_write_char_uart", "_putc2": None, "ets_printf_lock": None,
                 "ets_printf_unlock": None}
if os.environ.get("BTRW_PUTC_OPAQUE") == "1":
    PUTC_DEFAULTS = {}

# The output path itself: ets_printf formats through ets_vprintf, whose character callback is
# ets_write_char, which dispatches to _putc1/_putc2.
PRINTF_PATH = {"ets_printf", "ets_vprintf", "ets_write_char"}

# OS-adapter slots (struct osi_funcs_t in components/bt/controller/esp32c3/bt.c, 4 bytes per member):
# critical sections, yields and assert touch no case state; every other member is an OS result or
# effect the case may determine (allocation, queues, semaphores, rand, time, coexistence).
OSI_NOSTATE = {20: "_global_intr_disable", 24: "_global_intr_restore", 28: "_task_yield",
               32: "_task_yield_from_isr", 248: "_assert"}


def closure(world, roots, cut=lambda caller, call, node: False):
    """Transitive summaries for every node reachable from roots. cut(caller, call, node) drops a call.
    Pointer meanings: 'g:N' (points into global N; 'g:*N' memory reached through N), 'arg:aK',
    'stack', 'const', 'unk'. A read through 'g:N' is a read of N; through a pointer loaded from that
    memory, of '*N'. Callee argument accesses map through the caller's argument tags at the call."""
    order, seen, stack = [], set(), list(roots)
    while stack:
        n = stack.pop()
        if n in seen or n is None:
            continue
        seen.add(n)
        order.append(n)
        for c in world.local(n)["calls"]:
            ms = world.resolve(c) if c["kind"] != "opaque" else (world.putc_targets(c) or [])
            for tags in c["args"].values():
                for tag in tags:
                    cbt = world.callback_target(tag) if tag.split(":")[0] in ("C", "F", "GP") else None
                    if isinstance(cbt, list):
                        ms = list(ms) + cbt
            for m in ms:
                if m is not None and m[0] in ("rom", "flash") and not cut(n, c, m):
                    stack.append(m)
    T = {}
    for n in order:
        l = world.local(n)
        T[n] = dict(R=set(map(world.ident, l["R"])), W=set(map(world.ident, l["W"])), argR=set(l["argR"]),
                    argW=set(l["argW"]), unkR=l["unkR"] > 0, unkW=l["unkW"] > 0, mmioR=set(l["mmioR"]),
                    mmioW=set(l["mmioW"]), opaque=False, unresolved=set(), calls=set(), ret=set(), osi=set(),
                    cb=set())
    callsite = {n: {c["pc"]: c for c in world.local(n)["calls"]} for n in order}

    def meanings(n, tag, depth=0):
        k, _, v = tag.partition(":")
        if k in ("E", "ED", "EP"):
            return {"arg:" + v}
        if k in ("G", "GP"):
            v2 = world.ident(hex(int(v)) if v.isdigit() else v)
            return {"g:" + ("*" + v2.lstrip("*") if k == "GP" else v2)}
        if k == "F":
            return {"const"} if B._is_const_sym(v) else {"g:" + v}
        if k == "C":
            a = int(v, 16)
            if B.DRAM[0] <= a < B.DRAM[1]:
                return {"g:" + world.ident(hex(a))}
            return {"const"} if 0x3ff00000 <= a < 0x40060000 or a == 0 else {"unk"}
        if k == "SP":
            return {"stack"}
        if k in ("R", "RP") and v and depth < 8:
            pc = v if v.startswith("0x") else hex(int(v))
            ms = ret_meanings(n, pc, depth + 1)
            if k == "RP":
                ms = {deref(m) for m in ms}
            return ms
        if k in ("P", "S", "A", "AK", "PI", "SI", "H"):
            return {"const"}
        return {"unk"}

    def deref(m):
        if m.startswith("g:"):
            return "g:*" + m[2:].lstrip("*")
        return m if m in ("unk", "const") or m.startswith("arg:") else "unk"

    def ret_meanings(n, pc, depth):
        c = callsite[n].get(pc)
        if c is None:
            return {"unk"}
        out = set()
        for m in world.resolve(c):
            if m is None or m not in T:
                out.add("unk")
                continue
            for r in T[m]["ret"]:
                if r.startswith("arg:"):
                    for t in c["args"].get(r[4:], ["X"]):
                        out |= meanings(n, t, depth)
                else:
                    out.add(r)
        return out

    def access(t, which, m, star=False, deep=False):
        dst = "R" if which == "R" else "W"
        if m.startswith("g:"):
            name = m[2:]
            t[dst].add("*" + name.lstrip("*") if star else name)
            if deep:
                t[dst].add("*" + name.lstrip("*"))
        elif m.startswith("arg:"):
            t["argR" if which == "R" else "argW"].add(m[4:])
        elif m == "unk":
            t["unkR" if which == "R" else "unkW"] = True

    changed = True
    rounds = 0
    while changed and rounds < 50:
        changed, rounds = False, rounds + 1
        for n in order:
            t, l = T[n], world.local(n)
            before = _size(t)
            for tag in l["rets"]:
                t["ret"] |= meanings(n, tag)
            for which in ("R", "W"):
                for ident in l["ret" + which]:
                    star = ident.startswith("*")
                    for m in ret_meanings(n, ident.lstrip("*"), 0):
                        access(t, which, m, star=star)
            for c in l["calls"]:
                if c["kind"] == "opaque":
                    hs = world.putc_targets(c)
                    via = c.get("via") or []
                    if hs is None and via and all(v.split(":")[0] in ("E", "ED") for v in via):
                        # a function pointer received in an argument: the callers resolve it
                        t["cb"] |= {v.split(":", 1)[1] for v in via}
                        continue
                    if hs is None:
                        t["opaque"] = True
                        if c.get("tail"):
                            t["ret"].add("unk")
                        continue
                    # the ROM console output callback: ESP-IDF's default handler(s), analysed
                    for h in hs:
                        u = T.get(h)
                        t["calls"].add(h)
                        if u:
                            for key in ("R", "W", "mmioR", "mmioW", "unresolved", "calls", "osi"):
                                t[key] |= u[key]
                            for key in ("unkR", "unkW", "opaque"):
                                t[key] = t[key] or u[key]
                    continue
                if c["kind"] == "slot" and c["target"].startswith("osi+"):
                    off = int(c["target"][4:])
                    if off in OSI_NOSTATE:
                        continue
                    t["osi"].add(c["target"])
                    continue
                for m in world.resolve(c):
                    if m is None:
                        t["unresolved"].add(f"{c['kind']}:{c['target']}")
                        continue
                    if m[0] == "zero" or cut(n, c, m):
                        continue
                    t["calls"].add(m)
                    u = T.get(m)
                    if u is None:
                        continue
                    if m[0] == "rom" and m[1] in PRINTF_PATH and PUTC_DEFAULTS:
                        # coordinator ruling 2026-12-22: the ROM ets_printf output path through the
                        # default putc handlers is state-free for coupling; its named global reads
                        # and writes still count, so a path that touches case state stays coupled
                        t["R"] |= u["R"]
                        t["W"] |= u["W"]
                        for reg in u["cb"]:
                            for tag in c["args"].get(reg, ["X"]):
                                tgt = world.callback_target(tag)
                                for h in (tgt if isinstance(tgt, list) else []):
                                    hu = T.get(h)
                                    if hu:
                                        t["R"] |= hu["R"]
                                        t["W"] |= hu["W"]
                        continue
                    for key in ("R", "W", "mmioR", "mmioW", "unresolved", "calls", "osi"):
                        t[key] |= u[key]
                    for key in ("unkR", "unkW", "opaque"):
                        t[key] = t[key] or u[key]
                    for reg in u["cb"]:
                        for tag in c["args"].get(reg, ["X"]):
                            tgt = world.callback_target(tag)
                            if tgt == "arg":
                                t["cb"].add(tag.split(":", 1)[1])
                            elif tgt is None:
                                t["opaque"] = True
                            else:
                                for h in tgt:
                                    hu = T.get(h)
                                    t["calls"].add(h)
                                    if hu:
                                        for key in ("R", "W", "mmioR", "mmioW", "unresolved", "calls", "osi"):
                                            t[key] |= hu[key]
                                        for key in ("unkR", "unkW", "opaque"):
                                            t[key] = t[key] or hu[key]
                    if c.get("tail"):
                        # a tail call returns the callee's value
                        for r in u["ret"]:
                            if r.startswith("arg:"):
                                for tag in c["args"].get(r[4:], ["X"]):
                                    t["ret"] |= meanings(n, tag)
                            else:
                                t["ret"].add(r)
                    for which, regs in (("R", u["argR"]), ("W", u["argW"])):
                        for reg in regs:
                            for tag in c["args"].get(reg, ["X"]):
                                for mm in meanings(n, tag):
                                    access(t, which, mm, deep=True)
            if _size(t) != before:
                changed = True
    return T


def _size(t):
    return tuple(len(v) if isinstance(v, set) else int(v) for v in t.values())


def _strip(x):
    return x.lstrip("*")


TABLE_PTRS = {f"r_{t}_funcs_p" for t in ("plf", "osi", "modules", "ip", "hli")}


def _is_state(x):
    """Function-pointer tables (the five r_*_funcs_p pointers and the tables they point to) are
    fixed after controller init: not case state."""
    return _strip(x) not in TABLE_PTRS


def verdict_for(world, callee_node, body_node, body_stub_nodes):
    reasons = []
    T = closure(world, [callee_node])
    t = T[callee_node]
    if t["argR"]:
        reasons.append("reads argument memory (" + ",".join(sorted(t["argR"])) + ")")
    if t["argW"]:
        reasons.append("stores through an argument pointer (" + ",".join(sorted(t["argW"])) + ")")
    if t["unkR"]:
        reasons.append("reads memory the census cannot name (callee return or unknown pointer)")
    if t["opaque"] or t["cb"]:
        reasons.append("opaque indirect call")
    if t["unresolved"]:
        reasons.append("unresolved call target(s): " + ",".join(sorted(t["unresolved"])[:6]))
    if t["osi"]:
        reasons.append("OS-adapter call with a result or effect the case may determine: " + ",".join(sorted(t["osi"])))
    body_state = None
    if body_node is not None:
        cutset = set(body_stub_nodes)
        TB = closure(world, [body_node], cut=lambda caller, call, node: caller == body_node and node in cutset)
        tb = TB[body_node]
        body_state = {_strip(x) for x in tb["R"] | tb["W"] if _is_state(x)}
        shared = sorted({x for x in t["R"] if _is_state(x) and _strip(x) in body_state})
        if shared:
            reasons.append("reads state the body's case sets: " + ",".join(shared[:12]))
        wshared = sorted({x for x in t["W"] if _is_state(x) and _strip(x) in body_state})
        if wshared:
            reasons.append("writes state the body's case sets: " + ",".join(wshared[:12]))
        others = (set(body_stub_nodes) - {callee_node}) & (t["calls"] | {callee_node})
        if others:
            reasons.append("calls another callee the body stubs")
    summary = dict(reads=sorted(x for x in t["R"] if _is_state(x)), writes=sorted(x for x in t["W"] if _is_state(x)), arg_reads=sorted(t["argR"]), arg_writes=sorted(t["argW"]),
                   unknown_read=t["unkR"], unknown_write=t["unkW"], mmio_reads=sorted(t["mmioR"]), mmio_writes=sorted(t["mmioW"]),
                   opaque=t["opaque"], unresolved=sorted(t["unresolved"]), osi=sorted(t["osi"]), callees=len(t["calls"]))
    return reasons, summary


def cmd_verdict(returns_p, callers_p, run_dir, out_p):
    import btslots_apply as BA
    idf = os.environ["IDF_PATH"]
    returns = json.load(open(returns_p))
    callers = json.load(open(callers_p))
    flash_slots = json.load(open(os.path.join(run_dir, "flash.json")))
    slotmap = collections.defaultdict(set)
    for key, tab in flash_slots["ro_tables"].items():
        an, t = key.split(":")
        if an == "libbtdm_app.a":
            for off, d in tab.items():
                slotmap[f"{t}+{int(off) + d['addend']}"].add(d["sym"])
    for e in flash_slots["events"]:
        if e["archive"] == "libbtdm_app.a" and e["kind"] == "SLOT-WRITE":
            for v in e["value"]:
                if v.startswith("F:"):
                    slotmap[f"{e['table']}+{e['slot']}"].add(v[2:])
    binds, _ = B.ld_bindings(idf)
    flash = json.load(open(os.path.join(run_dir, "flash-rw.json")))
    worlds = {r: World(json.load(open(os.path.join(run_dir, f"rom-rw-{r}.json"))), flash, slotmap, binds)
              for r in ("rev0", "rev3", "rev101")}
    fn = returns["function"]
    is_held = BA.held_checker(idf)
    met = collections.defaultdict(list)
    held_pairs = 0
    for body, stubs in callers.items():
        for cb in stubs:
            if cb in returns["exact"]:
                if is_held(body) or is_held(cb) or is_held(fn.get(cb, cb)):
                    held_pairs += 1      # held (private); see coordinator: counted, not listed
                    continue
                met[cb].append(body)
    out = dict(schema="bt-stub-coupling-census/1", about=__doc__.strip().splitlines()[0],
               ruling="COORDINATOR-NOTES 2026-12-22 rulings: BT domain screen, item 2",
               inputs=dict(returns=os.path.basename(returns_p), callers=os.path.basename(callers_p),
                           rom={r: w.rom["elf_sha256"] for r, w in worlds.items()}, flash=flash["sha256"]),
               callees={}, pairs={})
    for cb in sorted(met):
        name = fn.get(cb, cb)
        per_rev = {}
        for r, w in worlds.items():
            node = w.node_for_name(name)
            if node is None:
                per_rev[r] = dict(node=None, reasons=["callee not found in this revision or in flash"], summary=None)
                continue
            reasons, summ = verdict_for(w, node, None, [])
            per_rev[r] = dict(node=f"{node[0]}:{node[1]}", reasons=reasons, summary=summ)
        unc = all(not per_rev[r]["reasons"] for r in ("rev3", "rev101"))
        out["callees"][cb] = dict(function=name, met_by=sorted(met[cb]), callee_only_uncoupled=unc,
                                  rev0_agrees=(not per_rev["rev0"]["reasons"]) == unc, revisions=per_rev)
        for body in sorted(met[cb]):
            pr = {}
            for r, w in worlds.items():
                bnode = ("flash", w.flash_by_name[body]) if body in w.flash_by_name else None
                stubs = [w.node_for_name(fn.get(s, s)) for s in callers[body]]
                node = w.node_for_name(name)
                if node is None or bnode is None:
                    pr[r] = ["callee or body not found"]
                    continue
                reasons, _ = verdict_for(w, node, bnode, [s for s in stubs if s is not None])
                pr[r] = reasons
            v = "uncoupled" if not pr["rev3"] and not pr["rev101"] else "coupled"
            out["pairs"][f"{body} {cb}"] = dict(body=body, callee=cb, verdict=v, reasons=pr["rev3"] or pr["rev101"],
                                                rev0_agrees=(not pr["rev0"]) == (v == "uncoupled"))
    c = collections.Counter(p["verdict"] for p in out["pairs"].values())
    out["summary"] = dict(held_pairs_left_out=held_pairs, callees=len(out["callees"]),
                          callees_uncoupled=sum(1 for x in out["callees"].values() if x["callee_only_uncoupled"]),
                          pairs=len(out["pairs"]), pairs_by_verdict=dict(c),
                          reasons=dict(collections.Counter(r.split(" (")[0].split(":")[0] for p in out["pairs"].values() for r in p["reasons"])))
    out["uncoupled_pairs"] = sorted(k for k, p in out["pairs"].items() if p["verdict"] == "uncoupled")
    # retail-input controls (rev3): (a) every pair coupled only by shared state names the global;
    # (b) mutation: for each uncoupled pair whose callee reads a global, make the body write that
    # global too; the pair must turn coupled
    w = worlds["rev3"]
    ctl = dict(shared_state_only=[], mutation=[])
    for k, p in out["pairs"].items():
        if p["verdict"] == "coupled" and p["reasons"] and all(r.startswith("reads state the body") for r in p["reasons"]):
            ctl["shared_state_only"].append(dict(pair=k, reason=p["reasons"][0]))
    for k in out["uncoupled_pairs"]:
        p = out["pairs"][k]
        reads = out["callees"][p["callee"]]["revisions"]["rev3"]["summary"]["reads"]
        if not reads:
            continue
        bkey = w.flash_by_name[p["body"]]
        saved = w.flash["functions"][bkey]
        w.flash["functions"][bkey] = dict(saved, W=list(saved["W"]) + [reads[0]])
        node = w.node_for_name(fn.get(p["callee"], p["callee"]))
        stubs = [w.node_for_name(fn.get(s, s)) for s in callers[p["body"]]]
        reasons, _ = verdict_for(w, node, ("flash", bkey), [s for s in stubs if s is not None])
        w.flash["functions"][bkey] = saved
        ctl["mutation"].append(dict(pair=k, injected_body_write=reads[0], turned_coupled=bool(reasons)))
    # (c) printf-path control: for each uncoupled pair whose callee reaches the ROM output path,
    # make the default handler write a global from the body's state; the pair must turn coupled
    ctl["printf_path_writes_case_state"] = []
    handler = PUTC_DEFAULTS.get("_putc1")
    for k in out["uncoupled_pairs"]:
        p = out["pairs"][k]
        node = w.node_for_name(fn.get(p["callee"], p["callee"]))
        T = closure(w, [node])
        if not any(n[0] == "rom" and n[1] in PRINTF_PATH for n in T[node]["calls"]):
            continue
        bkey = w.flash_by_name[p["body"]]
        stubs = [w.node_for_name(fn.get(s2, s2)) for s2 in callers[p["body"]]]
        TB = closure(w, [("flash", bkey)], cut=lambda c0, c1, nn: c0 == ("flash", bkey) and nn in set(stubs))
        state = sorted(x for x in TB[("flash", bkey)]["R"] | TB[("flash", bkey)]["W"] if _is_state(x))
        if not state or handler not in w.rom["functions"]:
            continue
        saved = w.rom["functions"][handler]
        w.rom["functions"][handler] = dict(saved, W=list(saved["W"]) + [state[0]])
        reasons, _ = verdict_for(w, node, ("flash", bkey), [s2 for s2 in stubs if s2 is not None])
        w.rom["functions"][handler] = saved
        ctl["printf_path_writes_case_state"].append(dict(pair=k, injected_handler_write=state[0],
                                                          turned_coupled=bool(reasons)))
    out["controls"] = ctl
    json.dump(BA.scrub(out, idf), open(out_p, "w"), indent=1, sort_keys=True)
    print(json.dumps(out["summary"], indent=1))


def load_slotmap(run_dir):
    fs = json.load(open(os.path.join(run_dir, "flash.json")))
    slotmap = collections.defaultdict(set)
    for key, tab in fs["ro_tables"].items():
        an, t = key.split(":")
        if an == "libbtdm_app.a":
            for off, d in tab.items():
                slotmap[f"{t}+{int(off) + d['addend']}"].add(d["sym"])
    for e in fs["events"]:
        if e["archive"] == "libbtdm_app.a" and e["kind"] == "SLOT-WRITE":
            for v in e["value"]:
                if v.startswith("F:"):
                    slotmap[f"{e['table']}+{e['slot']}"].add(v[2:])
    return slotmap, fs


def cmd_escapes(run_dir, out_p, table="modules"):
    """Each reachable escape of the table pointer into a callee argument register: is the register
    ever dereferenced (read, written or called) by the callee's transitive summary?
      harmless       the callee never dereferences the register and makes no opaque, unresolved or
                     stateful OS-adapter call (it cannot hand the pointer on unseen);
      derefs         the callee reads, writes or calls through the register;
      opaque-callee  no dereference seen, but the closure holds an opaque or unresolved call;
      unresolved     the callee itself is not known."""
    import btslots_apply as BA
    idf = os.environ["IDF_PATH"]
    slotmap, fs = load_slotmap(run_dir)
    binds, _ = B.ld_bindings(idf)
    flash = json.load(open(os.path.join(run_dir, "flash-rw.json")))
    out = dict(schema="bt-slots-escapes/1", table=table, about=cmd_escapes.__doc__.strip().splitlines()[0], revisions={})
    for rev in ("rev0", "rev3", "rev101", "flash"):
        w = World(json.load(open(os.path.join(run_dir, f"rom-rw-{'rev3' if rev == 'flash' else rev}.json"))), flash, slotmap, binds)
        ev = json.load(open(os.path.join(run_dir, "flash.json" if rev == "flash" else f"rom-{rev}.json")))["events"]
        rows = []
        for e in ev:
            if e["kind"] != "ESC-ARG" or not e.get("reachable", True) or e.get("archive", "libbtdm_app.a") != "libbtdm_app.a":
                continue
            if not any(f":{table}" in t for t in e["tags"]):
                continue
            verdict = "harmless"
            for c in e["callee"]:
                if c.startswith("S:"):
                    _, t, k = c.split(":")
                    nodes = [w.node_for_name(n) for n in sorted(slotmap.get(f"{t}+{k}", ()))] or [None]
                elif c.startswith("jal:"):
                    a = int(c[4:], 16)
                    nodes = [("rom", w.addr2rom[a])] if a in w.addr2rom else [None]
                elif c.startswith("F:"):
                    nodes = [w.node_for_name(c[2:])]
                else:
                    nodes = [None]
                for n in nodes:
                    if n is None or n[0] not in ("rom", "flash"):
                        verdict = "unresolved"
                        continue
                    tt = closure(w, [n])[n]
                    if e["reg"] in tt["argR"] | tt["argW"] | tt["cb"]:
                        verdict = "derefs" if verdict != "unresolved" else verdict
                    elif (tt["opaque"] or tt["unresolved"] or tt["osi"]) and verdict == "harmless":
                        verdict = "opaque-callee"
            rows.append(dict(func=e["func"], pc=e["pc"], reg=e["reg"], callee=e["callee"], verdict=verdict))
        out["revisions"][rev] = dict(counts=dict(collections.Counter(r["verdict"] for r in rows)),
                                     not_harmless=[r for r in rows if r["verdict"] != "harmless"])
    json.dump(BA.scrub(out, idf), open(out_p, "w"), indent=1, sort_keys=True)
    print(json.dumps({r: v["counts"] for r, v in out["revisions"].items()}))


# ------------------------------------------------------------------ controls

def selftest():
    """Synthetic controls: a callee reading a global the body sets stays coupled; a pure status
    reader of its own state is uncoupled; argument reads/stores and unknown pointers couple."""
    import btslots_selftest as T
    B.RWMODE = True
    try:
        def summ(text):
            ev = []
            ins = T.lst(text)
            B.run_stream("f", ins, {ins[0][0]: "f"}, ev, "rom")
            return summarize(ev, "rom")["f"] if ev else dict(_EMPTY)
        own = summ("""
        100: lui a5,0x3fce0
        104: lbu a0,-200(a5)
        108: ret""")
        assert own["R"] == [hex(0x3fce0000 - 200)] and not own["argR"] and not own["unkR"], own
        deref = summ("""
        100: lui a5,0x3fce0
        104: lw a5,-104(a5)
        108: lbu a0,12(a5)
        10c: ret""")
        assert set(deref["R"]) == {hex(0x3fce0000 - 104), "*" + hex(0x3fce0000 - 104)} and not deref["unkR"], deref
        argr = summ("""
        100: addi a0,a0,8
        102: lbu a0,4(a0)
        106: ret""")
        assert argr["argR"] == ["a0"], argr
        argw = summ("""
        100: li a5,1
        102: sb a5,0(a1)
        106: ret""")
        assert argw["argW"] == ["a1"], argw
        unk = summ("""
        100: jal 400
        104: lbu a0,0(a0)
        108: ret""")
        assert unk["retR"] == ["0x100"] and unk["unkR"] == 0, unk
        # verdicts on a tiny world: body B writes G; callee C1 reads G (coupled); C2 reads H only (uncoupled)
        G, H = 0x3fcdfa00, 0x3fcdfb00
        rom = dict(functions={
            "C1": dict(_EMPTY, R=[hex(G)]), "C2": dict(_EMPTY, R=[hex(H)]),
            "C3": dict(_EMPTY, calls=[dict(kind="addr", target="0x4000a000", args={"a0": ["E:a0"]}, pc="0x4")]),
            "C4": dict(_EMPTY, argR=["a0"]),
            # C5 reads through the pointer its callee GET returns; GET returns &g_state
            "C5": dict(_EMPTY, retR=["0x8"], calls=[dict(kind="addr", target="0x4000b000", args={}, pc="0x8")]),
            "GET": dict(_EMPTY, rets=[f"C:{hex(G)}"]),
            # C6 calls an OS-adapter critical section only, then reads its own state
            "C6": dict(_EMPTY, R=[hex(H)], calls=[dict(kind="slot", target="osi+20", args={}, pc="0xc")])},
            func_addr={"C1": "0x40001000", "C2": "0x40002000", "C3": "0x40003000", "C4": "0x4000a000",
                       "C5": "0x40005000", "GET": "0x4000b000", "C6": "0x40006000"},
            data_symbols=[[hex(G), "g_state"], [hex(H), "own_state"]])
        flash = dict(functions={"m.o|Body": dict(_EMPTY, W=["g_state"], calls=[
            dict(kind="name", target="C1", args={}, pc="0x0"), dict(kind="name", target="C2", args={}, pc="0x4")])})
        binds = {"C1": (0x40001000, "t"), "C2": (0x40002000, "t"), "C3": (0x40003000, "t"), "C4": (0x4000a000, "t"),
                 "C5": (0x40005000, "t"), "GET": (0x4000b000, "t"), "C6": (0x40006000, "t")}
        w = World(rom, flash, {}, binds)
        body = ("flash", "m.o|Body")
        r1, _ = verdict_for(w, ("rom", "C1"), body, [("rom", "C1"), ("rom", "C2")])
        r2, _ = verdict_for(w, ("rom", "C2"), body, [("rom", "C1"), ("rom", "C2")])
        r3, _ = verdict_for(w, ("rom", "C3"), body, [("rom", "C3")])
        assert r1 and "g_state" in r1[0], r1
        assert r2 == [], r2
        assert r3 and r3[0].startswith("reads argument memory"), r3
        r5, _ = verdict_for(w, ("rom", "C5"), body, [("rom", "C5")])
        assert r5 and "g_state" in r5[0], r5          # read through a returned pointer to the body's state
        r6, _ = verdict_for(w, ("rom", "C6"), body, [("rom", "C1"), ("rom", "C2"), ("rom", "C6")])
        assert r6 == [], r6
        # printf path: C7 prints through _putc1; the default handler OUT writes only MMIO -> uncoupled;
        # control: a handler that writes g_state (the body's state) must stay coupled
        P1 = 0x3fcdf638
        rom["functions"]["C7"] = dict(_EMPTY, calls=[dict(kind="opaque", target="?", args={}, pc="0x10",
                                                          via=[f"GP:{P1}"])])
        rom["functions"]["ets_write_char_uart"] = dict(_EMPTY, mmioW=["0x60000000"])
        rom["func_addr"].update(C7="0x40007000", ets_write_char_uart="0x40008000")
        rom["data_symbols"] = sorted(rom["data_symbols"] + [[hex(P1), "_putc1"]])
        binds["C7"] = (0x40007000, "t")
        w = World(rom, flash, {}, binds)
        r7, _ = verdict_for(w, ("rom", "C7"), body, [("rom", "C1"), ("rom", "C2"), ("rom", "C7")])
        assert r7 == [], r7
        rom["functions"]["ets_write_char_uart"] = dict(_EMPTY, W=[hex(G)])
        w = World(rom, flash, {}, binds)
        r7b, _ = verdict_for(w, ("rom", "C7"), body, [("rom", "C1"), ("rom", "C2"), ("rom", "C7")])
        assert r7b and "writes state" in r7b[0], r7b
        global PUTC_DEFAULTS
        saved = PUTC_DEFAULTS
        PUTC_DEFAULTS = {}
        w = World(rom, flash, {}, binds)
        r7c, _ = verdict_for(w, ("rom", "C7"), body, [("rom", "C1"), ("rom", "C2"), ("rom", "C7")])
        PUTC_DEFAULTS = saved
        assert r7c == ["opaque indirect call"], r7c
        # mutation: the body stops writing g_state -> C1 becomes uncoupled
        flash["functions"]["m.o|Body"]["W"] = []
        w = World(rom, flash, {}, binds)
        r1b, _ = verdict_for(w, ("rom", "C1"), body, [("rom", "C1"), ("rom", "C2")])
        assert r1b == [], r1b
        print("btrw selftest: 14/14 controls pass")
    finally:
        B.RWMODE = False


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "scan-rom":
        scan_rom(sys.argv[2], sys.argv[3])
    elif c == "scan-flash":
        scan_flash(sys.argv[2], sys.argv[3])
    elif c == "verdict":
        cmd_verdict(*sys.argv[2:6])
    elif c == "escapes":
        cmd_escapes(sys.argv[2], sys.argv[3])
    elif c == "selftest":
        selftest()
    else:
        sys.exit(__doc__)
