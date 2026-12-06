# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Contents behind a stack-pointer argument (spmem; verifier-audit-01 class C, mutants C1, C2).

The family observers record a callee argument that points into the stack as the token "SP"
and nothing behind it. A body whose output is a block it builds on its own stack and hands to
a callee (an LLCP PDU, an HCI event, a mesh message) was therefore graded on the pointer
alone: C1 (an instant written big-endian) and C2 (the wrong opcode byte) passed both modes.

spmem keeps a map of the stack bytes the code under test stored to during the run (an
emulated store: the harness's fills and the Python callee models' mem_write calls are not
marked). A 4-byte store of a callee-saved register's entry value or of the return address the
harness passed (STOP) is a prologue spill and is marked SPILL, not WRITTEN. At every recorded
call (each record a family observer appends to band_calls, except "mmio_w"), for every
argument register a0..a7 whose field in the record is "SP" and whose value lies in the stack
mapping, it keeps a window of up to CAP bytes from that address: the bytes and their marks.

The comparison (compare) pairs retail's and the candidate's sites by (record, field); the
call traces are already equal, so both sides have the same sites. A field is compared only
where both sides' register holds a stack address; where neither does it is skipped
("outside_stack"), and where only one does the comparison fails. How many bytes
it compares is the extent the candidate's DWARF gives (spmem_extent.py: "type", "length" or
"local"): every byte retail wrote must be written by the candidate with the same value. A byte
retail left unwritten (stack fill, or a spill) holds an indeterminate value that no correct
callee can depend on, and is not compared. A site with no extent ("fallback") compares the
written run from the address, spills ending it, exactly: length, truncation and bytes. In
every class a 4-byte window (any alignment) whose value is a stack address is compared as the
token STACK_WORD: where a frame puts an object is layout, not behaviour.

What it does not cover (section-spmem.md): stack arguments past a7; bytes past CAP; which
stack object an embedded stack pointer points at; the block's contents at any other time than
the call; bodies whose observer does not record the argument as "SP".
"""

STACK_LO = 0x800000          # leaf-campaign/verify.py STACK
STACK_BYTES = 0x4000
CAP = 256
SKIP = ("mmio_w",)
UNWRITTEN, WRITTEN, SPILL = 0, 1, 2
STACK_WORD = b"\xffSP\xff"
STOP = 0x2fff0               # leaf-campaign/verify.py STOP (ra at entry)
CALLEE_SAVED = (8, 9, *range(18, 28))

# Opt-out only: body name -> written reason. Starts empty.
SPMEM_EXEMPT = {}

# Records whose fields after the first N are not argument registers: callee label -> (N, reason).
# Every other record is read as (label, a0, a1, ..., a7). A field listed here is never a site, so
# an entry must say where the field comes from instead.
REGISTER_FIELDS = {
    "ppSubFromAMPDU": (2, "wave41_callbacks records (a0, a1, *(a0+8), *(*(a0+8)+8), *(*(a1+8)+8)) "
                          "(ARITY 2): field 3 is 'SP' when the destination's desc_last points into "
                          "the stack, not a2, which the callee never reads; the C's dead a2 can hold "
                          "a stack address where retail's does not (ppResortTxAMPDU case 20)."),
}


def record_registers(label):
    """The registers record fields 1.. stand for, by default: a0, a1, ... up to register_fields."""
    return list(range(register_fields(label)))


def register_fields(label):
    entry = REGISTER_FIELDS.get(label)
    if entry is None:
        return 8
    n, reason = entry
    if not (isinstance(reason, str) and len(reason.strip()) > 40):
        raise ValueError(f"REGISTER_FIELDS[{label!r}] needs a written reason")
    return n


def exempt_reason(name):
    reason = SPMEM_EXEMPT.get(name)
    if reason is not None and not (isinstance(reason, str) and reason.strip()):
        raise ValueError(f"SPMEM_EXEMPT[{name!r}] needs a written reason")
    return reason


def entry_values(index):
    """The words a prologue may spill: the entry values leaf-campaign's run() gives the
    callee-saved registers for case INDEX, and STOP."""
    return {((0x9158ca1d * i) ^ (index * 0x9137)) & 0xffffffff for i in CALLEE_SAVED} | {STOP}


class Tracker:
    """Per-Machine state: the stack marks of the current run and its sites."""

    def __init__(self, cpu, uc, rv, regmap=None):
        self.cpu, self.rv = cpu, rv
        self.regmap = regmap or record_registers  # label -> the register each record field holds
        self.extents = None  # spmem_extent.Extents of the candidate image; None for retail
        self.reset(0)
        cpu.hook_add(uc.UC_HOOK_MEM_WRITE, self.on_write, begin=STACK_LO, end=STACK_LO + STACK_BYTES - 1)

    def reset(self, index):
        self.marks = bytearray(STACK_BYTES)
        self.spills = entry_values(index)
        self.observed = []
        self.records = 0

    def on_write(self, cpu, access, address, size, value, user_data):
        start = address - STACK_LO
        end = min(start + size, STACK_BYTES)
        mark = SPILL if size == 4 and (value & 0xffffffff) in self.spills else WRITTEN
        self.marks[start:end] = bytes([mark]) * (end - start)

    def capture(self, item):
        if not (isinstance(item, tuple) and item) or item[0] in SKIP:
            return
        ordinal = self.records
        self.records += 1
        label = item[0] if isinstance(item[0], str) else "observe_band"
        a0 = self.rv.UC_RISCV_REG_A0
        for field, i in zip(item[1:], self.regmap(label)):
            if not (isinstance(field, str) and field == "SP"):
                continue
            address = self.cpu.reg_read(a0 + i)
            if not STACK_LO <= address < STACK_LO + STACK_BYTES:
                # No stack object: the observers' "SP" token spans 0x700000..0x900000, wider
                # than the stack mapping (a searched input value), or the field did not come
                # from a<i>. Kept as a marker so compare() skips the field on both sides.
                self.observed.append((ordinal, label, i, None, b"", b"", None))
                continue
            start = address - STACK_LO
            n = min(CAP + 1, STACK_BYTES - start)  # one past CAP shows truncation
            extent = None
            if self.extents is not None:
                ra = self.cpu.reg_read(self.rv.UC_RISCV_REG_RA)
                extent = self.extents.extent(ra, i, address, lambda r: self.cpu.reg_read(a0 + r))
            self.observed.append((ordinal, label, i, address, bytes(self.cpu.mem_read(address, n)),
                                  bytes(self.marks[start:start + n]), extent))


def normalise(data):
    """DATA with every 4-byte window (any alignment: packed structs) that holds a stack address
    replaced by STACK_WORD."""
    out = bytearray(data)
    for off in range(len(data) - 3):
        if STACK_LO <= int.from_bytes(data[off:off + 4], "little") < STACK_LO + STACK_BYTES:
            out[off:off + 4] = STACK_WORD
    return bytes(out)


def _run(marks):
    n = 0
    while n < len(marks) and marks[n] == WRITTEN:
        n += 1
    return n


def check(r, c):
    """None if candidate site C agrees with retail site R, else (class, why, retail, candidate).

    With an extent (type, length or local) of n bytes: every byte retail wrote must be written
    by the candidate with the same value (after normalise); a byte retail left unwritten holds
    an indeterminate value, which nothing correct can depend on, so it is not compared.
    Fallback: the WRITTEN runs must be equal: length, truncation and bytes."""
    cls, length = c[6] if c[6] is not None else ("fallback", None)
    if cls == "fallback":
        nr, nc = _run(r[5]), _run(c[5])
        vr = (min(nr, CAP), nr > CAP, normalise(r[4][:min(nr, CAP)]))
        vc = (min(nc, CAP), nc > CAP, normalise(c[4][:min(nc, CAP)]))
        if vr != vc:
            return cls, "written run differs", [vr[0], vr[1], vr[2].hex()], [vc[0], vc[1], vc[2].hex()]
        return None
    n = min(length, CAP)
    if len(r[4]) < n or len(c[4]) < n:
        return cls, f"extent {n} passes the stack top", len(r[4]), len(c[4])
    rd, cd = normalise(r[4][:n]), normalise(c[4][:n])
    for k in range(n):
        if r[5][k] == WRITTEN and (c[5][k] != WRITTEN or rd[k] != cd[k]):
            why = "candidate left a byte retail wrote unwritten" if c[5][k] != WRITTEN else "byte differs"
            return cls, f"{why} at +{k} of {n}", [r[4][:n].hex(), r[5][:n].hex()], [c[4][:n].hex(), c[5][:n].hex()]
    return None


def compare(expected, actual, counts=None):
    """None if retail's sites EXPECTED and the candidate's sites ACTUAL agree, else where they
    first differ (for the receipt). Both come from the same records (the call trace is compared
    first), so they pair by (record, field). COUNTS, if given, gains the candidate's compared
    sites per extent class, and "outside_stack" for fields skipped on both sides."""
    if [s[:3] for s in expected] != [s[:3] for s in actual]:
        return dict(reason="site lists differ", retail=[list(s[:3]) for s in expected][:20],
                    candidate=[list(s[:3]) for s in actual][:20])
    for n, (r, c) in enumerate(zip(expected, actual)):
        if (r[3] is None) != (c[3] is None):
            return dict(position=n, record=r[0], callee=r[1], register=r[2],
                        why="stack pointer on one side only",
                        retail=None if r[3] is None else hex(r[3]), candidate=None if c[3] is None else hex(c[3]))
        if r[3] is None:
            if counts is not None:
                counts["outside_stack"] = counts.get("outside_stack", 0) + 1
                key = f"outside_stack:{r[1]}:a{r[2]}"
                counts[key] = counts.get(key, 0) + 1
            continue
        if counts is not None:
            cls = c[6][0] if c[6] is not None else "fallback"
            counts[cls] = counts.get(cls, 0) + 1
        bad = check(r, c)
        if bad is not None:
            return dict(position=n, record=r[0], callee=r[1], register=r[2], extent=list(c[6]) if c[6] else None,
                        cls=bad[0], why=bad[1], retail=bad[2], candidate=bad[3])
    return None
