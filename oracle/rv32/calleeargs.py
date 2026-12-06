# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callee arguments the observers do not record (calleeargs; verifier-audit-01 class B, mutant B1).

The family observers record a hand-written tuple per callee, often fewer registers than the
callee reads (83 (family, callee) pairs in 19 families). B1 (ic_add_rx_ba passes 0 instead of
its a5 as the sixth argument of hal_agreement_add_rx_ba) passed both modes.

At every recorded call (each band_calls record whose label is a callee named in
calleeargs_live.json, the registers retail code provably reads; calleeargs_live.py), the run
records (call ordinal, label, normalised a<k> for each listed k). The candidate's list must equal
retail's on every case. It is a separate observation, so band_calls streams are unchanged.

Normalisation, per side, from that side's own image:
  - a stack address -> "SP" (frame layout);
  - an address in an executable section -> the function symbol that covers it, "+off" if
    inside it, compiler-generated name parts folded to a stable class (fold()); no covering
    symbol -> "IMG";
  - an address in a read-only data section -> ("RO", the bytes there): a NUL-terminated string
    up to RO_BYTES, else RO_BYTES bytes. Retail's strings are anonymous (.LC) where the C names
    them, so a name could not match; the content is the stronger identity anyway;
  - anything else -> the value. Writable data (the arena, .bss, .data) is laid out at the same
    addresses on both sides, so an address there compares as is.

Families whose observers choose their recorded registers from their own live tables (wave50/51:
mesh_live_args; wave53..57: btdm_live_args) are compared only on the registers their records DROP
(round 3, section-calleeargs.md): at each recorded call, the registers the callee provably reads
minus the registers the record's fields carry (verify.record_registers_of). "Provably reads" is
dropped_table(): for a BT table-slot label (ip_/mod_/plf_/osi_/coex_/hli_slot_<off>) the
under-approximation in calleeargs_btdm.json (btdm_live_args.py --calleeargs; osi slots have no
entry, their registers being declared, not read); for any other label calleeargs_live.json, as for
every family. Labels whose records follow a special observer branch (verify.RECORD_UNALIGNED) are
not compared and are counted as "unaligned:<label>".
"""
import re

STACK_LO, STACK_HI = 0x800000, 0x804000
RO_BYTES = 32
SKIP_LABELS = ("mmio_w",)
DROPPED_ONLY_FAMILIES = ("wave50", "wave51", "wave53", "wave54", "wave55", "wave56", "wave57")
BT_FAMILIES = ("wave53", "wave54", "wave55", "wave56", "wave57")
BT_SLOT = re.compile(r"^(ip|mod|plf|osi|coex|hli)_slot_\d+$")

# Opt-out only: body name -> written reason. Starts empty.
CALLEEARGS_EXEMPT = {}

_SUFFIX = re.compile(r"(\.(constprop|isra|part|cold|lto_priv|clone|localalias)(\.\d+)?)+$")
_NUMBERED = re.compile(r"^(CSWTCH|\.LC|\.LANCHOR|__func__|__FUNCTION__|__PRETTY_FUNCTION__)\.?\d*$")
_STATIC_LOCAL = re.compile(r"^([A-Za-z_][\w]*)\.\d+$")


def exempt_reason(name):
    reason = CALLEEARGS_EXEMPT.get(name)
    if reason is not None and not (isinstance(reason, str) and reason.strip()):
        raise ValueError(f"CALLEEARGS_EXEMPT[{name!r}] needs a written reason")
    return reason


def fold(name):
    """A symbol name with compiler-generated parts replaced by a stable class, and whether it
    changed: CSWTCH.12 -> CSWTCH, f.part.0 / f.constprop.0.isra.0 -> f, a static local x.3 -> x."""
    m = _NUMBERED.match(name)
    if m:
        return m.group(1), True
    stripped = _SUFFIX.sub("", name)
    if stripped != name:
        return stripped, True
    m = _STATIC_LOCAL.match(name)
    if m:
        return m.group(1), True
    return name, False


_LINKS = None


def links():
    """calleeargs_links.json (table_links.py): table-stub labels linked to the retail routine
    in their slot."""
    global _LINKS
    if _LINKS is None:
        import json
        from pathlib import Path
        _LINKS = json.loads((Path(__file__).resolve().parent / "calleeargs_links.json").read_text())
    return _LINKS


def linked_table(table, family, body, data=None):
    """TABLE plus the linked labels of FAMILY (and of BODY within it): a stub stored in a
    function-pointer table slot is compared on the registers of the routine retail keeps there.
    A label the table already names keeps its entry; a link with no register adds nothing (as
    calleeargs_live leaves empty sets out)."""
    data = links() if data is None else data
    extra = dict(data.get("families", {}).get(family, {}))
    extra.update(data.get("bodies", {}).get(family, {}).get(body, {}))
    add = {label: v["reads"] for label, v in extra.items() if v["reads"] and label not in table}
    return {**table, **add} if add else table


def dropped_table(family, live, btdm):
    """{label: registers provably read} for a DROPPED_ONLY family: LIVE (calleeargs_live.json) for
    every label but the BT families' table slots, which take BTDM (calleeargs_btdm.json). LIVE's
    osi_slot_* entries name Wi-Fi's wifi_osi_funcs_t, not the BT osi_funcs_t, so a BT family never
    reads a slot label from LIVE."""
    if family not in BT_FAMILIES:
        return live
    table = {k: v for k, v in live.items() if not BT_SLOT.match(k)}
    table.update((k, v) for k, v in btdm.items() if BT_SLOT.match(k))
    return table


class Image:
    """Symbols and allocated ranges of one ELF, for normalise()."""

    def __init__(self, elf):
        self.code = []     # (lo, hi): allocated executable sections
        self.rodata = []   # (lo, hi): allocated read-only data
        self.symbols = []  # (lo, hi, name), sized symbols
        for section in elf.iter_sections():
            flags = section["sh_flags"]
            if not (flags & 0x2 and section["sh_size"]) or section["sh_type"] == "SHT_NOBITS":  # SHF_ALLOC
                continue
            span = (section["sh_addr"], section["sh_addr"] + section["sh_size"])
            if flags & 0x4:      # SHF_EXECINSTR
                self.code.append(span)
            elif not flags & 0x1:  # not SHF_WRITE
                self.rodata.append(span)
        symtab = elf.get_section_by_name(".symtab")
        for sym in symtab.iter_symbols() if symtab else ():
            if sym["st_size"] and sym["st_shndx"] not in ("SHN_UNDEF", "SHN_ABS") and sym.name \
                    and sym["st_info"]["type"] in ("STT_FUNC", "STT_OBJECT"):
                self.symbols.append((sym["st_value"], sym["st_value"] + sym["st_size"], sym.name))
        self.symbols.sort()

    def normalise(self, value, counts, read=None):
        if STACK_LO <= value < STACK_HI:
            return "SP"
        if read is not None and any(lo <= value < hi for lo, hi in self.rodata):
            counts["rodata"] = counts.get("rodata", 0) + 1
            data = bytes(read(value, RO_BYTES))
            end = data.find(b"\0")
            return ("RO", (data[:end + 1] if 0 <= end else data).hex())
        if not any(lo <= value < hi for lo, hi in self.code):
            return value
        best = None
        for lo, hi, name in self.symbols:
            if lo > value:
                break
            if value < hi and (best is None or hi - lo < best[1] - best[0]):
                best = (lo, hi, name)
        if best is None:
            counts["img"] = counts.get("img", 0) + 1
            return "IMG"
        name, folded = fold(best[2])
        counts["folded" if folded else "symbol"] = counts.get("folded" if folded else "symbol", 0) + 1
        return name if value == best[0] else f"{name}+{value - best[0]}"


class Tracker:
    """Per-Machine: the argument records of the current run."""

    def __init__(self, cpu, rv, image, table, regmap=None, unaligned=frozenset()):
        """REGMAP (label -> the register each record field holds) makes this a dropped-only tracker:
        only table registers no field of the record carries are compared; UNALIGNED labels none."""
        self.cpu, self.rv, self.image, self.table = cpu, rv, image, table
        self.regmap, self.unaligned = regmap, unaligned
        self.reset()

    def _read(self, address, size):
        try:
            return self.cpu.mem_read(address, size)
        except Exception:  # a window that runs off the mapping: what is there
            for n in range(size - 1, 0, -1):
                try:
                    return self.cpu.mem_read(address, n)
                except Exception:
                    continue
            return b""

    def reset(self):
        self.observed = []
        self.calls = 0
        self.counts = {}

    def capture(self, item):
        if not (isinstance(item, tuple) and item) or item[0] in SKIP_LABELS:
            return
        ordinal = self.calls
        self.calls += 1
        regs = self.table.get(item[0]) if isinstance(item[0], str) else None
        if not regs:
            if isinstance(item[0], str) and item[0] not in self.table:
                key = "uncovered:" + item[0]  # no pinned body: a ROM, IDF or libc callee
                self.counts[key] = self.counts.get(key, 0) + 1
            return
        if self.regmap is not None:
            if item[0] in self.unaligned:
                key = "unaligned:" + item[0]
                self.counts[key] = self.counts.get(key, 0) + 1
                return
            carried = set(self.regmap(item[0])[:len(item) - 1])
            kept = [k for k in regs if k not in carried]
            self.counts["carried"] = self.counts.get("carried", 0) + len(regs) - len(kept)
            regs = kept
            if not regs:
                return
            self.counts["dropped_calls"] = self.counts.get("dropped_calls", 0) + 1
        a0 = self.rv.UC_RISCV_REG_A0
        values = tuple(self.image.normalise(self.cpu.reg_read(a0 + k), self.counts, self._read) for k in regs)
        self.counts["regs"] = self.counts.get("regs", 0) + len(regs)
        self.observed.append((ordinal, item[0], tuple(regs), values))


def difference(expected, actual):
    """None if equal, else where they first differ (for the receipt)."""
    if expected == actual:
        return None
    n = next((i for i, (x, y) in enumerate(zip(expected, actual)) if x != y), min(len(expected), len(actual)))
    shown = lambda v: v if isinstance(v, str) else (list(v) if isinstance(v, tuple) else hex(v))
    show = lambda seq: ([seq[n][0], seq[n][1], list(seq[n][2]), [shown(v) for v in seq[n][3]]]
                        if n < len(seq) else None)
    return dict(position=n, retail_calls=len(expected), candidate_calls=len(actual),
                retail=show(expected), candidate=show(actual))
