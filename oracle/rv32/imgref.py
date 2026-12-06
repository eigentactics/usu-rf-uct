# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Which image object a "RODATA" argument names, and what it holds (imgref; verifier-audit-01 class D).

The BT, BLE-test, librftest and libmesh observers (wave51..60) record a callee argument that
points into the image as the token "RODATA": which object, and what it holds, is not compared.
D3 (esp_mesh_rx_task_init names its task "MTX" instead of "MRX") and D4
(_mesh_roots_process_conflict_table swaps its two reason strings) passed both modes.

At every recorded call the run looks at two sets of argument registers: each field 1..N of the
record that is "RODATA" (N: spmem's REGISTER_FIELDS, else 8), and every register the callee
provably reads by the family's live table (LIVE_TABLES; under LIVE_ARGS a dead register is
equivalent) whose value is in the image window. The second set catches observers that drop an
argument altogether: wave56 records the BT assert slot plf_slot_8 as ('plf_slot_8', 0) although
the slot reads a1 (the source-file string) and a2. For each register the run records
(record ordinal, label, register, token), the token from that side's own image:
  - an address in an executable section: the covering function symbol (+off), folded as
    calleeargs.fold(); none: "IMG";
  - an address in read-only data: ("RO", bytes). The extent is the covering sized object's,
    from the address to its end, at most RO_BYTES; with no sized symbol (retail's anonymous
    .LC strings), up to and including the first NUL, at most RO_BYTES. Each side uses its own
    extent, so two objects of different sizes differ (counted as "ro_size_differs");
  - anything else in the image window (writable data): the value. The shared LAYOUT puts the
    globals at the same addresses in both images, which this relies on.
A register that holds no image address on either side is skipped ("outside_image"); on one side
only it fails. The list is a separate observation: band_calls streams are unchanged.
"""
import calleeargs
import spmem

IMAGE_LO, IMAGE_HI = 0x10000, 0x2B000  # the window the observers tokenise as "RODATA"
RO_BYTES = 32

# Opt-out only: body name -> written reason. Starts empty.
IMGREF_EXEMPT = {}


def exempt_reason(name):
    reason = IMGREF_EXEMPT.get(name)
    if reason is not None and not (isinstance(reason, str) and reason.strip()):
        raise ValueError(f"IMGREF_EXEMPT[{name!r}] needs a written reason")
    return reason


def ro_extent(image, value):
    """Bytes from VALUE to the end of the smallest sized symbol covering it, or None."""
    best = None
    for lo, hi, _ in image.symbols:
        if lo > value:
            break
        if value < hi and (best is None or hi - lo < best[1] - best[0]):
            best = (lo, hi)
    return None if best is None else best[1] - value


def ro_string(data):
    end = data.find(b"\0")
    return (data[:end + 1] if 0 <= end else data).hex()


def token(image, value, read, counts):
    """The side's token for VALUE. Read-only data carries both readings, ("RO", sized bytes or
    None, NUL-terminated string); compare() picks one for both sides."""
    if any(lo <= value < hi for lo, hi in image.rodata):
        extent = ro_extent(image, value)
        data = bytes(read(value, RO_BYTES))
        sized = bytes(read(value, min(extent, RO_BYTES))).hex() if extent is not None else None
        counts["ro_sized" if sized is not None else "ro_string"] = \
            counts.get("ro_sized" if sized is not None else "ro_string", 0) + 1
        return ("RO", sized, ro_string(data))
    if any(lo <= value < hi for lo, hi in image.code):
        return image.normalise(value, counts)
    counts["data"] = counts.get("data", 0) + 1
    return value


# Which live table a family's labels follow: the BT families' and libmesh's own, else calleeargs'.
LIVE_TABLES = {"wave50": "mesh_live_args.json", "wave51": "mesh_live_args.json",
               **{f"wave{n}": "btdm_live_args.json" for n in range(53, 58)}}
DEFAULT_TABLE = "calleeargs_live.json"


class Tracker:
    def __init__(self, cpu, rv, image, live, regmap=None):
        self.cpu, self.rv, self.image, self.live = cpu, rv, image, live
        self.regmap = regmap or spmem.record_registers
        self.reset()

    def reset(self, args=(), memory=b""):
        self.observed = []
        self.records = 0
        self.counts = {}
        # The case's own input words: its arguments and every 4-byte window of its memory, at any
        # alignment (esp_mesh_refresh_routing_table case 12 assembles 0x10000 from halfwords at
        # arena+0x982). A value in the image window that is one of them was passed through, not
        # formed by the body.
        # Kept as is and searched only for the few values that need it (an image address in code
        # or read-only data): building a set of every window cost +30% CPU.
        self.input_args = {v & 0xffffffff for v in args if isinstance(v, int)}
        self.input_data = memory

    def is_input(self, value):
        return value in self.input_args or bytes(self.input_data).find(value.to_bytes(4, "little")) >= 0

    def _read(self, address, size):
        for n in range(size, 0, -1):
            try:
                return self.cpu.mem_read(address, n)
            except Exception:
                continue
        return b""

    def capture(self, item):
        if not (isinstance(item, tuple) and item) or item[0] in spmem.SKIP:
            return
        ordinal = self.records
        self.records += 1
        label = item[0] if isinstance(item[0], str) else "observe_band"
        a0 = self.rv.UC_RISCV_REG_A0
        tokens = {i for field, i in zip(item[1:], self.regmap(label))
                  if isinstance(field, str) and field == "RODATA"}
        live = {i for i in self.live.get(label, ()) if 0 <= i < 8}
        for i in sorted(tokens | live):
            value = self.cpu.reg_read(a0 + i)
            if not IMAGE_LO <= value < IMAGE_HI:
                if i in tokens:  # the observer said "RODATA": an image address is expected
                    self.observed.append((ordinal, label, i, None, value, False))
                elif i in live:  # a live register that is no image address: not this pass's
                    self.observed.append((ordinal, label, i, ("value",), value, False))
                continue
            tok = token(self.image, value, self._read, self.counts)
            self.observed.append((ordinal, label, i, tok, value, _named(tok) and self.is_input(value)))


def _named(tok):
    """Whether a token names code or read-only data (symbol, "IMG" or "RO"), not a plain value."""
    return isinstance(tok, str) or (isinstance(tok, tuple) and tok and tok[0] == "RO")


def compare(expected, actual, counts=None):
    """None if equal, else where they first differ. Pairs by (record, label, register)."""
    if [s[:3] for s in expected] != [s[:3] for s in actual]:  # (record, label, register)
        return dict(reason="site lists differ", retail=[list(s[:3]) for s in expected][:20],
                    candidate=[list(s[:3]) for s in actual][:20])
    for n, (r, c) in enumerate(zip(expected, actual)):
        if r[3] == ("value",) and c[3] == ("value",):
            continue
        if r[3] is None and c[3] is None:
            if counts is not None:
                counts["outside_image"] = counts.get("outside_image", 0) + 1
            continue
        if (r[3] is None) != (c[3] is None):
            return dict(position=n, record=r[0], callee=r[1], register=r[2],
                        why="image address on one side only", retail=r[3], candidate=c[3])
        if counts is not None:
            counts["compared"] = counts.get("compared", 0) + 1
        if r[4] == c[4] and (not (_named(r[3]) or _named(c[3])) or (r[5] and c[5])):
            # The same number on both sides, outside both images' code and read-only data (a
            # fixture word, an arena or RAM address in the window): it compares as is. Inside
            # code or read-only data the same address can hold different objects in the two
            # layouts, so it is compared by symbol and content (integrator review #930), unless
            # the word is one of the case's own inputs on both sides: a searched argument or
            # memory word (0x10000, the start of .text, in libmesh cases 12..14) passed through.
            if r[3] != c[3] and counts is not None:
                counts["input_word"] = counts.get("input_word", 0) + 1
            continue
        rt, ct = r[3], c[3]
        if isinstance(rt, tuple) and isinstance(ct, tuple) and rt[0] == "RO" and ct[0] == "RO":
            # Sized extents only when both sides have a sized symbol there: retail's anonymous
            # .LC labels are string literals, and a C array may hold several (MTX\0MTXON).
            both = rt[1] is not None and ct[1] is not None
            rv, cv = (rt[1], ct[1]) if both else (rt[2], ct[2])
            if not both and (rt[1] is None) != (ct[1] is None) and counts is not None \
                    and len(rt[1] or rt[2]) != len(ct[1] or ct[2]):
                counts["ro_size_differs"] = counts.get("ro_size_differs", 0) + 1
            if rv != cv:
                sized = both and len(rv) != len(cv)
                if sized and counts is not None:
                    counts["ro_size_differs"] = counts.get("ro_size_differs", 0) + 1
                return dict(position=n, record=r[0], callee=r[1], register=r[2],
                            why="read-only object size differs" if sized else "object differs",
                            retail=rv, candidate=cv)
            continue
        if rt != ct:
            return dict(position=n, record=r[0], callee=r[1], register=r[2], why="object differs",
                        retail_value=hex(r[4]), candidate_value=hex(c[4]),
                        retail=list(rt) if isinstance(rt, tuple) else rt,
                        candidate=list(ct) if isinstance(ct, tuple) else ct)
    return None
