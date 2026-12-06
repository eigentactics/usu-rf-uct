# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""High-word second pass for verify.py (hiword; verifier-audit-01 class H, mutant H1).

The family stubs of callees that return a 64-bit value in a0:a1 give a1 a constant (0 in
wave21, wave28, wave40; 0x55667788 in wave30; 0 or 1 in wave42) or leave it as the caller's
argument register (wave56/57), and wave21's __divdi3/__moddi3 divide the low words only. C that
drops or truncates the high word then passes: H1 declares hal_get_tsf_time as uint32_t.

The pass re-runs a case, on retail and candidate alike, with every call to such a stub
answered with a varied high word:
  - a 64-bit getter (GETTERS) keeps the low word its stub returns (the primary run's a0) and
    returns a nonzero high word that depends on the case and on the call's ordinal in the run;
  - r_rwip_time_get returns rwip_time_t {hs, hus} in a0:a1; a1 is the half-microsecond part,
    0..624 on hardware, so it gets a varied value in 1..624 instead;
  - __divdi3, __moddi3, __udivdi3 and __umoddi3 return the true 64-bit quotient or remainder
    of a0:a1 by a2:a3 on both words (a zero divisor keeps the stub's own answer).

Mechanism. A code hook at each stub's entry, registered after every family hook (so the
family's observer, callmem, spmem and calleeargs see the call unchanged), saves ra and a0..a3
and points ra at TRAMPOLINE, a page of its own (read/execute, never written, so widemem does
not see it). The stub runs as in the main pass and returns there; the trampoline hook sets
a0/a1 as above, restores ra and continues at the saved return address. Only result registers
change, and only in this pass.

Which symbols: a pair callee defined in the linked image with st_size 0 (the families' asm and
callback stubs). A sized definition is a real implementation (libgcc linked by wave49..58, or
the graded body itself) and already returns a real high word; it is left alone and listed as
"real" in the receipt. The soft-float helpers (__extendsfdf2, __muldf3, ...) are not hooked:
every family that stubs one computes the true double on both words.

The main pass's machines carry the same entry hooks as a counter only (no register changes,
so their streams are unchanged): a case where neither retail nor the candidate called a pair
stub would repeat the main pass and is Unchanged, never re-run. The pass only compares; it
never counts for branch coverage, exemptions or the negative control.
"""
GETTERS = ("hal_get_tsf_time", "tsf_hal_get_time", "hal_tsf_get_tbttstart",
           "hal_get_time_to_sta_next_tbtt", "hal_mac_ftm_get_t3", "rwip_time_get_us")
RWIP_TIME = ("r_rwip_time_get",)
# name -> (signed, remainder)
DIVMOD = {"__divdi3": (True, False), "__moddi3": (True, True),
          "__udivdi3": (False, False), "__umoddi3": (False, True)}
CALLEES = GETTERS + RWIP_TIME + tuple(DIVMOD)

# libmesh is coord-4's area (wave50/51 stub hal_get_tsf_time and __extendsfdf2 themselves).
SKIP_FAMILIES = ("wave50", "wave51")

TRAMPOLINE = 0x0FF00000
PAGE = 0x1000
# Nonzero, positive as int32 (a TSF is an unsigned count; __divdi3 is signed), spread from 1
# to 2^30 so that a high word dropped anywhere in a chain of divisions still shows.
HI_WORDS = (0x1, 0x37, 0x1234, 0x20001, 0x3, 0x7F0123, 0x40000005)


class Unchanged(Exception):
    """Neither side called a pair stub in the main pass: the run would repeat it."""


class Skip(Exception):
    """The pass cannot be applied to this case safely (reason in the message)."""


def high_word(index, n):
    """The high word of the n-th pair call of case `index`."""
    return HI_WORDS[(index + 3 * n) % len(HI_WORDS)]


def rwip_hus(index, n):
    return 1 + (37 * index + 11 * n + 5) % 624


def divmod64(name, a0, a1, a2, a3):
    """(lo, hi) of the true 64-bit result, or None for a zero divisor."""
    signed, remainder = DIVMOD[name]
    u = (a1 & 0xFFFFFFFF) << 32 | (a0 & 0xFFFFFFFF)
    v = (a3 & 0xFFFFFFFF) << 32 | (a2 & 0xFFFFFFFF)
    if v == 0:
        return None
    if signed:
        u -= (u >> 63) << 64
        v -= (v >> 63) << 64
        q = abs(u) // abs(v)
        if (u < 0) != (v < 0):
            q = -q
        result = u - v * q if remainder else q  # C: truncation toward zero
    else:
        result = u % v if remainder else u // v
    result &= (1 << 64) - 1
    return result & 0xFFFFFFFF, result >> 32


_STUBS = {}


def stubs(image):
    """({address: name} of the pair stubs linked into IMAGE, sorted names defined with a body).
    Cached per image file (path, size, mtime): a grade builds five or six machines per image."""
    import os
    st = os.stat(image)
    key = (os.path.realpath(image), st.st_size, st.st_mtime_ns)
    if key not in _STUBS:
        _STUBS[key] = _scan(image)
    found, real = _STUBS[key]
    return dict(found), list(real)


def _scan(image):
    from elftools.elf.elffile import ELFFile  # here, so the unit test loads this module bare
    found, real = {}, []
    with open(image, "rb") as stream:
        symtab = ELFFile(stream).get_section_by_name(".symtab")
        for name in CALLEES:
            symbols = symtab.get_symbol_by_name(name) if symtab else None
            if not symbols:
                continue
            sym = symbols[0]
            if sym["st_shndx"] in ("SHN_UNDEF", "SHN_ABS"):
                continue
            if sym["st_size"]:
                real.append(name)
            else:
                found[sym["st_value"]] = name
    return found, sorted(real)


class Tracker:
    """Per Machine. active=False: count pair-stub calls (main pass). active=True: the pass."""

    def __init__(self, cpu, uc, rv, found, active):
        self.cpu, self.rv, self.stubs, self.active = cpu, rv, found, active
        for address in found:
            cpu.hook_add(uc.UC_HOOK_CODE, self.entry, begin=address, end=address)
        if active:
            if any(lo <= TRAMPOLINE + PAGE - 1 and TRAMPOLINE <= hi for lo, hi, _ in cpu.mem_regions()):
                raise ValueError(f"hiword trampoline page {TRAMPOLINE:#x} is already mapped")
            cpu.mem_map(TRAMPOLINE, PAGE, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
            cpu.mem_write(TRAMPOLINE, b"\x02\x90" * (PAGE // 2))  # c.ebreak: never executed
            cpu.hook_add(uc.UC_HOOK_CODE, self.back, begin=TRAMPOLINE, end=TRAMPOLINE)
        self.reset(0)

    def reset(self, index):
        self.index = index
        self.calls = 0
        self.pending = []
        self.applied = []
        self.problem = None

    def entry(self, cpu, address, size, _):
        n = self.calls
        self.calls += 1
        if not self.active:
            return
        rv = self.rv
        if cpu.reg_read(rv.UC_RISCV_REG_PC) != address:
            # An earlier hook already sent the call elsewhere: the stub will not return here.
            self.problem = self.problem or f"{self.stubs[address]} call {n} redirected by another hook"
            return
        regs = tuple(cpu.reg_read(rv.UC_RISCV_REG_A0 + k) for k in range(4))
        self.pending.append((self.stubs[address], n, cpu.reg_read(rv.UC_RISCV_REG_RA), regs))
        cpu.reg_write(rv.UC_RISCV_REG_RA, TRAMPOLINE)

    def back(self, cpu, address, size, _):
        rv = self.rv
        if not self.pending:
            self.problem = self.problem or "hiword trampoline reached with no pending call"
            cpu.emu_stop()
            return
        name, n, ra, regs = self.pending.pop()
        lo = cpu.reg_read(rv.UC_RISCV_REG_A0)
        if name in DIVMOD:
            result = divmod64(name, *regs)
            hi = cpu.reg_read(rv.UC_RISCV_REG_A1)
            if result is not None:
                lo, hi = result
        elif name in RWIP_TIME:
            hi = rwip_hus(self.index, n)
        else:
            hi = high_word(self.index, n)
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        cpu.reg_write(rv.UC_RISCV_REG_RA, ra)
        cpu.reg_write(rv.UC_RISCV_REG_PC, ra)
        self.applied.append((name, n, lo, hi))

    def finish(self):
        """After a pass run: Skip if a call was not answered the way the pass intends."""
        if self.problem:
            raise Skip(self.problem)
        if self.pending:
            raise Skip(f"{self.pending[-1][0]} call {self.pending[-1][1]} never returned")
