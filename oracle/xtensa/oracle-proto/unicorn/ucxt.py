# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""UcXt: the xtemu.Xt interface on the Unicorn Xtensa (ESP32-S3) engine.

The harness drives either engine through the same calls: mem_map / mem_read / mem_write / load /
store / reg / ar / hook_code / hook_mem / emu_start, the window registers, `unaligned`,
`unaligned_log`, `model` and `use()`.  A fault is xtemu.XtFault on both, worded as xtemu words
it, so that a harness which compares fault classes sees the same class for the same condition.

Where the two engines work differently, on purpose:
  * Window overflow, underflow and the alloca exception run handler code in guest memory
    (vectors.S at VECBASE), as on a board; xtemu performs the same stores in Python.  Handler
    instructions are not counted in icount; handler entries are counted in spills / fills.
  * icount, range hooks, per-instruction hooks and `seen` (the mnemonics executed, named by
    xtemu's decoder) need trace_all=True (one Python callback per instruction).  trace_all=False
    runs at engine speed and calls back only at hooked addresses.
  * CCOUNT does not advance (xtemu counts one per instruction, a convention of its own).
  * PS.OWB follows the last window exception, as on the chip; xtemu keeps what was written.
  * Instructions xtemu does not model (MAC16, s32c1i, the exception registers, ...) run here.

What the adapter guarantees to a harness, as xtemu does:
  * mem_write and store take effect on code as well as data: translated blocks that cover the
    bytes are dropped (stock Unicorn keeps running the old translation);
  * what a code hook writes (registers, WindowBase, WindowStart, memory) is in effect for the
    instruction it was called before, and a hook is called once per executed instruction;
  * a read hook's value is what the load returns, and memory keeps its bytes;
  * hooks added after a run take effect;
  * after a fault the machine can be set up and run again.

The engine's reset state is the ESP32-S3 as measured.  This class sets what xtemu sets by
default instead (unaligned = "fault"), so a script behaves the same on both engines, and takes
the DRAM and IRAM ranges, the model's questions and the decoder from the xtemu module that
defines its Fault class (the harness may have loaded xtemu.py under another module name).

Environment switches, for negative controls only (they make the engine wrong on purpose):
  UXT_MODEL=<int>       OR these UC_XTENSA_MODEL_* deviations into every machine
  UXT_UNALIGNED=<name>  force this unaligned policy (fault, mask, silicon) whatever a script sets
  UXT_GUEST_EXC=<int>   which EXCCAUSE values enter the guest handlers (default 1 << 5, Alloca)
  UXT_STALE_CODE=1      do not drop translated blocks when memory is written
"""
import importlib.util
import os
import subprocess
import sys
import threading
from pathlib import Path

from uxt import *

HERE = Path(__file__).resolve().parent


def _load_xtemu():
    """xtemu.py from the directory above, without putting that directory on sys.path."""
    if "xtemu" not in sys.modules:
        spec = importlib.util.spec_from_file_location("xtemu", HERE.parent / "xtemu.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules["xtemu"] = module
        spec.loader.exec_module(module)
    return sys.modules["xtemu"]


xtemu = _load_xtemu()     # the fault type, the model's questions, the memory ranges, the decoder

VEC = 0x403C0000                     # VECBASE used by the harness
UNHANDLED = 0x400                    # _uxt_unhandled in vectors.S
M32 = 0xFFFFFFFF
EXC_NAMES = {UC_XTENSA_EXC_KERNEL: "KernelException", UC_XTENSA_EXC_USER: "UserException",
             UC_XTENSA_EXC_DOUBLE: "DoubleException"}
CAUSES = {0: "IllegalInstruction", 1: "Syscall", 2: "InstructionFetchError", 3: "LoadStoreError",
          4: "Level1Interrupt", 5: "Alloca", 6: "IntegerDivideByZero", 8: "Privileged", 9: "LoadStoreAlignment",
          12: "InstrPIFDataError", 13: "LoadStorePIFDataError", 14: "InstrPIFAddrError", 15: "LoadStorePIFAddrError",
          20: "InstFetchProhibited", 28: "LoadProhibited", 29: "StoreProhibited", 32: "Coprocessor0Disabled"}
ALLOCA_CAUSE, ILLEGAL_CAUSE = 5, 0
EPS_DEBUG = UC_XTENSA_REG_SR0 + 194 + 6 - 2      # EPS6: the ESP32-S3's debug level is 6
HELPERS = {UC_XTENSA_FP_HELPER_NEG: "neg.s", UC_XTENSA_FP_HELPER_DIV0: "div0.s", UC_XTENSA_FP_HELPER_SQRT0: "sqrt0.s",
           UC_XTENSA_FP_HELPER_NEXP01: "nexp01.s", UC_XTENSA_FP_HELPER_MKDADJ: "mkdadj.s", UC_XTENSA_FP_HELPER_MKSADJ: "mksadj.s",
           UC_XTENSA_FP_HELPER_ADDEXP: "addexp.s", UC_XTENSA_FP_HELPER_ADDEXPM: "addexpm.s", UC_XTENSA_FP_HELPER_MADDN: "maddn.s"}
UNALIGNED = {"fault": UC_XTENSA_UNALIGNED_FAULT, "mask": UC_XTENSA_UNALIGNED_MASK, "silicon": UC_XTENSA_UNALIGNED_REGION}
# answers to xtemu.SILICON_QUESTIONS that are not xtemu's choice -> the engine deviation that gives them
DEVIATIONS = {
    ("nan_propagation", "first"): UC_XTENSA_MODEL_NAN_FIRST,
    ("nan_propagation", "default"): UC_XTENSA_MODEL_NAN_DEFAULT,
    ("nan_signaling", False): UC_XTENSA_MODEL_NO_SNAN,
    ("fsr_flags", "none"): UC_XTENSA_MODEL_NO_FSR_FLAGS,
    ("fcr_fsr_fields", "qemu-5.0.1"): UC_XTENSA_MODEL_FCR_FSR_QEMU5,
    ("fcr_fsr_fields", "qemu-9.2.2"): UC_XTENSA_MODEL_FCR_FSR_QEMU9,
    ("tininess", "before"): UC_XTENSA_MODEL_TININESS_BEFORE,
    ("madd_rounding", "separate"): UC_XTENSA_MODEL_MADD_SEPARATE,
    ("divsqrt_nan", "nan_propagation"): UC_XTENSA_MODEL_DIVSQRT_NAN_ARITH,
}


_VECTORS = None
_VECTORS_LOCK = threading.Lock()


def vectors_image():
    """(bytes to map at VECBASE, {symbol: offset}) from vectors.S, linked once per checkout and read
    once per process.  Several processes may start at once on a fresh checkout (the harness grades in
    a pool), so every file is written under a private name and moved into place; several threads
    of one process may make their first machine at once, so they take turns."""
    global _VECTORS
    with _VECTORS_LOCK:
        if _VECTORS is None:
            _VECTORS = _link_vectors()
    return _VECTORS


def _link_vectors():
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    source, elf = HERE / "vectors.S", build / "vectors.elf"
    private = build / f"vectors.{os.getpid()}.tmp"
    if not elf.exists() or elf.stat().st_mtime < source.stat().st_mtime:
        # linked, not just assembled: the handlers branch to each other through global symbols
        subprocess.run([tool("gcc"), "-nostdlib", "-Wl,--no-relax", f"-Wl,--section-start=.WindowVectors.text={VEC:#x}",
                        "-Wl,-e,_WindowOverflow4", "-o", private, source], check=True)
        os.replace(private, elf)
    subprocess.run([tool("objcopy"), "-O", "binary", "-j", ".WindowVectors.text", elf, private], check=True)
    blob = private.read_bytes()
    private.unlink()
    listing = subprocess.run([tool("nm"), elf], check=True, capture_output=True, text=True).stdout
    symbols = {name: int(value, 16) - VEC for value, kind, name in (line.split() for line in listing.splitlines())
               if kind in "Tt"}
    return blob, symbols


def spill_older(xt):
    """Write every live frame except the current one to its save area, oldest first, and poison its
    registers: what a context switch does.  Works on either engine; returns the number of frames."""
    count = 0
    while True:
        wb, ws = xt.wb, xt.ws
        older = ((ws | ws << 16) >> wb) & 0xFFFE
        if not older:
            return count
        window = (wb + (older & -older).bit_length() - 1) & 15
        size = next(k for k in (1, 2, 3) if ws >> ((window + k) & 15) & 1)
        frame = [xt.ar[(window * 4 + n) & 63] for n in range(4 * size + 2)]
        callee_sp = frame[4 * size + 1]
        for i in range(4):
            xt.store(callee_sp - 16 + 4 * i, 4, frame[i], hooked=False)
        if size > 1:
            outer_sp = xt.load(frame[1] - 12, 4, hooked=False)
            for i in range(4, 4 * size):
                xt.store(outer_sp - 16 * size + 4 * (i - 4), 4, frame[i], hooked=False)
        for n in range(4 * size):
            xt.ar[(window * 4 + n) & 63] = 0xDEC0DE00 | n
        xt.ws = ws & ~(1 << window)
        count += 1


class _Phys:
    """xt.ar[i]: the physical address-register file."""

    def __init__(self, uc):
        self.uc = uc

    def __getitem__(self, index):
        return self.uc.reg_read(UC_XTENSA_REG_AR0 + index)

    def __setitem__(self, index, value):
        self.uc.reg_write(UC_XTENSA_REG_AR0 + index, value & M32)


class _Float:
    """xt.fr[i]: the FP registers as binary32 bit patterns.  A register that holds the result of a
    divide/square-root helper reads as None: it has no value (xtemu keeps the expression there)."""

    def __init__(self, uc):
        self.uc = uc

    def __len__(self):
        return 16

    def __getitem__(self, index):
        if self.uc.reg_read(UC_XTENSA_REG_FR_HELPER) >> index & 1:
            return None
        return self.uc.reg_read(UC_XTENSA_REG_F0 + index)

    def __setitem__(self, index, value):
        self.uc.reg_write(UC_XTENSA_REG_F0 + index, value & M32)


def _sr(regid):
    return property(lambda self: self.uc.reg_read(regid), lambda self, value: self.uc.reg_write(regid, value & M32))


class UcXt:
    Fault = xtemu.XtFault

    def __init__(self, trace_all=True, exact=False):
        self.uc = uc = Uc(UC_ARCH_XTENSA, UC_MODE_LITTLE_ENDIAN)
        self.pages = {}
        self.ar, self._fr = _Phys(uc), _Float(uc)
        self.code_hooks, self.range_hooks, self._read_hooks, self._write_hooks = {}, [], [], []
        self.icount = self.spills = self.fills = 0
        self.seen, self.vector_hits, self.alloca_exceptions = set(), {}, 0
        self.trace_all, self.exact = trace_all, exact
        self.model = {name: answer for name, answer in self._xtemu().MODEL.items() if name != "unaligned"}
        self.deviations = 0          # extra UC_XTENSA_MODEL_* bits, beyond what self.model asks for
        self.unaligned = "fault"     # as xtemu.Xt; oracle_demo sets "silicon"
        self.guest_exc = 1 << ALLOCA_CAUSE
        self._callinc, self._fault, self._moved, self._steps, self._bound = 0, None, False, 0, 0
        self._hooked_pages, self._ulog, self._pending_restore, self._mnemonics = set(), [], None, {}
        self._ran = self._from_alloca = self._underflow_at_retw = False
        blob, symbols = vectors_image()
        uc.mem_map(VEC, 0x1000)
        uc.mem_write(VEC, blob)
        uc.reg_write(UC_XTENSA_REG_VECBASE, VEC)
        uc.reg_write(UC_XTENSA_REG_CPENABLE, 0xFF)
        uc.reg_write(UC_XTENSA_REG_PS, PS_WOE | PS_UM)
        assert symbols["_uxt_unhandled"] == UNHANDLED and symbols["_UserExceptionVector"] == 0x340
        self._vec = (VEC, VEC + len(blob) - 1)
        for name in ("_WindowOverflow4", "_WindowUnderflow4", "_WindowOverflow8", "_WindowUnderflow8",
                     "_WindowOverflow12", "_WindowUnderflow12"):
            uc.hook_add(UC_HOOK_CODE, self._on_vector, begin=VEC + symbols[name], end=VEC + symbols[name])
        uc.hook_add(UC_HOOK_CODE, self._on_unhandled, begin=VEC + UNHANDLED, end=VEC + UNHANDLED)
        uc.hook_add(UC_HOOK_CODE, self._on_alloca, begin=VEC + symbols["_xt_alloca_exc"], end=VEC + symbols["_xt_alloca_exc"])
        if trace_all:
            uc.hook_add(UC_HOOK_CODE, self._on_code)
        uc.hook_add(UC_HOOK_INTR, self._on_intr)
        uc.hook_add(UC_HOOK_MEM_READ_UNMAPPED | UC_HOOK_MEM_WRITE_UNMAPPED | UC_HOOK_MEM_FETCH_UNMAPPED, self._on_unmapped)

    # ---- memory ----
    def mem_map(self, base, size):
        self.uc.mem_map(base, size)
        for page in range(base >> 12, (base + size) >> 12):
            self.pages[page] = base

    @classmethod
    def _xtemu(cls):
        """The xtemu module this machine mirrors: the one that defines its Fault class."""
        module = sys.modules.get(cls.Fault.__module__)
        return module if hasattr(module, "SILICON_QUESTIONS") else xtemu

    def _written(self, address, size):
        """Bytes changed behind the engine's back: drop the translated blocks that cover them."""
        if size and os.environ.get("UXT_STALE_CODE") != "1":
            self.uc.ctl_remove_cache(address, address + size)
            if self._mnemonics:
                self._mnemonics.clear()

    def _hooks_changed(self):
        """A hook added after code ran: blocks and TLB entries made without it must go."""
        if self._ran:
            self.uc.ctl_flush_tb()

    def mem_write(self, address, data):
        data = bytes(data)
        self.uc.mem_write(address, data)
        self._written(address, len(data))

    def mem_read(self, address, size):
        return bytes(self.uc.mem_read(address, size))

    def _align(self, address, size):
        """xtemu's rules for an access the harness makes through load() or store(): the same bus and
        alignment policy as an instruction's, and the same entry in the unaligned log."""
        model = self._xtemu()
        if size < 4 and model.IRAM_LO <= address < model.IRAM_HI and not address & (size - 1):
            raise self.Fault(f"LoadStoreError (sub-word access to IRAM) at pc={self.pc:#x} address={address:#x}")
        if size > 1 and address & (size - 1):
            self._drain_unaligned()
            self._ulog.append((self.pc, address, size))
            policy = os.environ.get("UXT_UNALIGNED", self.unaligned)
            if policy == "mask":
                return address & ~(size - 1)
            if policy == "silicon" and model.DRAM_LO <= address and address + size <= model.DRAM_HI:
                return address
            raise self.Fault(f"LoadStoreAlignment at pc={self.pc:#x} address={address:#x}")
        return address

    def load(self, address, size, hooked=True):
        """A load as xtemu.Xt.load does it, for harness code: policy, then read hooks if asked for."""
        address = self._align(address, size)
        if hooked:
            for lo, hi, callback in self._read_hooks:
                if lo <= address <= hi:
                    value = callback(self, address, size)
                    if value is not None:
                        return value
        try:
            return int.from_bytes(self.uc.mem_read(address, size), "little")
        except UcError:
            raise self.Fault(f"load from unmapped {address:#x} at pc={self.pc:#x}") from None

    def store(self, address, size, value, hooked=True):
        model = self._xtemu()
        if model.IRAM_LO <= address < model.IRAM_HI:
            raise self.Fault(f"StoreProhibited (store to IRAM, unmeasured) at pc={self.pc:#x} address={address:#x}")
        address = self._align(address, size)
        value &= (1 << 8 * size) - 1
        try:
            self.uc.mem_read(address, size)
        except UcError:
            raise self.Fault(f"store to unmapped {address:#x} at pc={self.pc:#x}") from None
        if hooked:
            for lo, hi, callback in self._write_hooks:
                if lo <= address <= hi:
                    callback(self, address, size, value)
        self.uc.mem_write(address, value.to_bytes(size, "little"))
        self._written(address, size)

    def hook_mem(self, lo, hi, read=None, write=None):
        self._hooks_changed()
        if read:
            self._read_hooks.append((lo, hi, read))
        if write:
            self._write_hooks.append((lo, hi, write))
        if read:
            def on_read(uc, access, address, size, value, user):
                got = read(self, address, size)
                if got is not None:
                    # the load returns what the callback returned, and memory keeps what it held
                    self._pending_restore = (address, bytes(uc.mem_read(address, size)))
                    uc.mem_write(address, (got & ((1 << 8 * size) - 1)).to_bytes(size, "little"))

            def after_read(uc, access, address, size, value, user):
                if self._pending_restore and self._pending_restore[0] == address:
                    uc.mem_write(address, self._pending_restore[1])
                    self._pending_restore = None
            self.uc.hook_add(UC_HOOK_MEM_READ, on_read, begin=lo, end=hi)
            self.uc.hook_add(UC_HOOK_MEM_READ_AFTER, after_read, begin=lo, end=hi)
        if write:
            def on_write(uc, access, address, size, value, user):
                write(self, address, size, value & ((1 << 8 * size) - 1))
            self.uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=lo, end=hi)

    # ---- code hooks ----
    def hook_code(self, address, callback, end=None):
        self._hooks_changed()
        if end is None:
            self.code_hooks.setdefault(address, []).append(callback)
            if not self.trace_all and self.exact:
                # one Unicorn hook per callee address, as oracle/rv32/verify.py does on RV32
                self.uc.hook_add(UC_HOOK_CODE, self._on_exact, begin=address, end=address)
            elif not self.trace_all and address >> 12 not in self._hooked_pages:
                self._hooked_pages.add(address >> 12)
                self.uc.hook_add(UC_HOOK_CODE, self._on_code, begin=address & ~0xFFF, end=address | 0xFFF)
        else:
            self.range_hooks.append((address, end, callback))
            if not self.trace_all:
                self.uc.hook_add(UC_HOOK_CODE, self._on_range, begin=address, end=end, user_data=callback)

    def _on_vector(self, uc, address, size, user):
        self.vector_hits[address - VEC] = self.vector_hits.get(address - VEC, 0) + 1
        if (address - VEC) & 0x40:
            self.fills += 1
            self._underflow_at_retw, self._from_alloca = not self._from_alloca, False
        else:
            self.spills += 1
            self._underflow_at_retw = False

    def _on_alloca(self, uc, address, size, user):
        self.alloca_exceptions += 1         # movsp found its caller spilled; the handler reloads it
        self._from_alloca = True

    def _on_unhandled(self, uc, address, size, user):
        cause = uc.reg_read(UC_XTENSA_REG_EXCCAUSE)
        self._fault = (f"{CAUSES.get(cause, 'cause %d' % cause)} reached the guest vectors, which handle only "
                       f"Alloca (pc={uc.reg_read(UC_XTENSA_REG_EPC1):#x})")
        uc.emu_stop()

    def _callbacks(self, address):
        """Run the callbacks hooked at this address; True if one of them redirected the PC."""
        callbacks = self.code_hooks.get(address)
        if not callbacks:
            return False
        self._moved = False
        for callback in callbacks:
            callback(self, address)
        return self._moved

    def _on_code(self, uc, address, size, user):
        if self._vec[0] <= address <= self._vec[1]:
            return                           # handler code is not part of the function under test
        self._steps += 1
        if self._steps > self._bound:
            self._fault = "instruction bound reached"
            uc.emu_stop()
            return
        if self._callbacks(address):
            return
        if self.trace_all:
            for lo, hi, callback in self.range_hooks:
                if lo <= address <= hi:
                    callback(self, address)
            self.icount += 1
            name = self._mnemonics.get(address)
            if name is None:
                name = self._mnemonics[address] = self._mnemonic(uc, address)
            self.seen.add(name)

    def _mnemonic(self, uc, address):
        """What xtemu's decoder calls the instruction here ("?" if it has no name for it)."""
        try:
            raw = bytes(uc.mem_read(address, 3))
        except UcError:
            try:
                raw = bytes(uc.mem_read(address, 2)) + b"\0"     # a narrow instruction at the end of a mapping
            except UcError:
                return "?"
        decoded = self._xtemu().decode(raw[0], raw[1], raw[2], address)
        return decoded[1] if decoded else "?"

    def _on_exact(self, uc, address, size, user):
        self._callbacks(address)

    def _on_range(self, uc, address, size, callback):
        callback(self, address)

    def _illegal(self, uc, pc, intno, plain):
        """An IllegalInstruction exception, in the words xtemu has for the same condition."""
        try:
            raw = bytes(uc.mem_read(pc, 3))
        except UcError:
            return plain
        decoded = self._xtemu().decode(raw[0], raw[1], raw[2], pc)
        if decoded is None:                  # xtemu has no model for it either, and says so at the fetch
            return f"unmodelled instruction {raw.hex()} at {pc:#x} (IllegalInstruction on the Unicorn engine)"
        _size, name, operands = decoded
        # PS before the exception: EXCM was clear unless this is a double exception
        no_windows = not uc.reg_read(UC_XTENSA_REG_PS) & PS_WOE or intno == UC_XTENSA_EXC_DOUBLE
        if name in ("ill", "ill.n"):
            return f"IllegalInstruction at {pc:#x}"
        if name in ("retw", "retw.n"):
            if no_windows:
                return f"retw with PS.WOE clear or PS.EXCM set at {pc:#x}"
            a0 = uc.reg_read(UC_XTENSA_REG_A0)
            if a0 >> 30 == 0:
                return f"retw with a0={a0:#x} (call0-style return address) at pc={pc:#x}"
        if name == "entry":
            if operands[0] > 3:
                return "entry with as > a3"
            if no_windows:
                return f"entry with PS.WOE clear or PS.EXCM set at {pc:#x}"
        return plain                         # xtemu would run it: a real disagreement, in the engine's own words

    def _on_intr(self, uc, intno, user):
        pc = uc.reg_read(UC_XTENSA_REG_PC)
        if intno == UC_XTENSA_EXC_UNMODELLED:
            fault = uc.reg_read(UC_XTENSA_REG_FAULT)
            reason, detail = fault & 0xFF, fault >> 8
            if reason == UC_XTENSA_FAULT_UNALIGNED_LOG_FULL:     # not a fault: take the log and let the instruction run again
                self._drain_unaligned()
                return
            if reason == UC_XTENSA_FAULT_FP_HELPER_VALUE:
                self._fault = (f"f{detail & 15} holds the result of {HELPERS.get(detail >> 8, 'a helper')}, a divide/square-root "
                               f"helper whose value is not modelled outside the libgcc sequences; read at pc={pc:#x}")
            elif reason == UC_XTENSA_FAULT_FP_DIVN:
                self._fault = (f"divn.s at {pc:#x}: its operands were not built by the libgcc __divsf3 or "
                               f"__ieee754_sqrtf helper sequence, the only uses of the divide/square-root helpers modelled")
            elif reason == UC_XTENSA_FAULT_FP_CONST:
                self._fault = f"const.s with reserved immediate {detail} at {pc:#x}"
            else:
                self._fault = f"unmodelled behaviour (engine fault {fault:#x}) at {pc:#x}"
        elif intno == UC_XTENSA_EXC_DEBUG:
            self._fault = f"break (Debug exception, DEBUGCAUSE={uc.reg_read(UC_XTENSA_REG_DEBUGCAUSE):#x}) at pc={pc:#x}"
            # the fault is reported, not taken: PS back from where the debug exception saved it
            uc.reg_write(UC_XTENSA_REG_PS, uc.reg_read(EPS_DEBUG))
        else:
            cause = uc.reg_read(UC_XTENSA_REG_EXCCAUSE)
            where = uc.reg_read(UC_XTENSA_REG_DEPC if intno == UC_XTENSA_EXC_DOUBLE else UC_XTENSA_REG_EPC1)
            self._fault = (f"{CAUSES.get(cause, 'cause %d' % cause)} ({EXC_NAMES.get(intno, 'exception %d' % intno)}) at "
                           f"pc={where:#x} excvaddr={uc.reg_read(UC_XTENSA_REG_EXCVADDR):#x}")
            if intno != UC_XTENSA_EXC_DOUBLE:
                # the fault is reported, not taken: PS as the instruction found it (xtemu changes nothing)
                uc.reg_write(UC_XTENSA_REG_PS, uc.reg_read(UC_XTENSA_REG_PS) & ~PS_EXCM)
            if cause == ILLEGAL_CAUSE:
                self._fault = self._illegal(uc, where, intno, self._fault)
        uc.emu_stop()

    def _on_unmapped(self, uc, access, address, size, value, user):
        kind = {UC_MEM_READ_UNMAPPED: "load from", UC_MEM_WRITE_UNMAPPED: "store to",
                UC_MEM_FETCH_UNMAPPED: "InstrFetchProhibited at"}.get(access, "access to")
        self._fault = f"{kind} unmapped {address:#x} (pc={uc.reg_read(UC_XTENSA_REG_PC):#x})"
        return False

    # ---- registers ----
    def reg(self, n, value=None):
        if value is None:
            return self.uc.reg_read(UC_XTENSA_REG_A0 + n)
        self.uc.reg_write(UC_XTENSA_REG_A0 + n, value & M32)

    def freg(self, n, value=None):
        """FP register n as a binary32 bit pattern; a helper result is not a value, as in xtemu."""
        if value is None:
            if self.uc.reg_read(UC_XTENSA_REG_FR_HELPER) >> n & 1:
                raise self.Fault(f"f{n} holds the result of a divide/square-root helper whose value is not modelled "
                                 f"outside the libgcc sequences")
            return self.uc.reg_read(UC_XTENSA_REG_F0 + n)
        self.uc.reg_write(UC_XTENSA_REG_F0 + n, value & M32)

    @property
    def fr(self):
        return self._fr

    @fr.setter
    def fr(self, values):
        """xt.fr = [0] * 16, as a harness resets xtemu's FP registers between runs."""
        if len(values) != 16:
            raise ValueError("xt.fr takes sixteen values")
        for index, value in enumerate(values):
            self._fr[index] = value

    wb = _sr(UC_XTENSA_REG_WINDOWBASE)
    ws = _sr(UC_XTENSA_REG_WINDOWSTART)
    sar = _sr(UC_XTENSA_REG_SAR)
    lbeg = _sr(UC_XTENSA_REG_LBEG)
    lend = _sr(UC_XTENSA_REG_LEND)
    lcount = _sr(UC_XTENSA_REG_LCOUNT)
    br = _sr(UC_XTENSA_REG_BR)
    scompare1 = _sr(UC_XTENSA_REG_SCOMPARE1)
    ccount = _sr(UC_XTENSA_REG_CCOUNT)
    threadptr = _sr(UC_XTENSA_REG_THREADPTR)
    fcr = _sr(UC_XTENSA_REG_FCR)
    fsr = _sr(UC_XTENSA_REG_FSR)

    @property
    def ps(self):
        return self.uc.reg_read(UC_XTENSA_REG_PS) & ~PS_CALLINC | self._callinc << 16

    @ps.setter
    def ps(self, value):
        self._callinc = value >> 16 & 3
        self.uc.reg_write(UC_XTENSA_REG_PS, value & 0x70F3F)

    @property
    def callinc(self):
        return self._callinc

    @callinc.setter
    def callinc(self, value):
        self._callinc = value & 3

    @property
    def pc(self):
        return self.uc.reg_read(UC_XTENSA_REG_PC)

    @pc.setter
    def pc(self, value):
        self._moved = True
        self.uc.reg_write(UC_XTENSA_REG_PC, value & M32)

    # ---- the window, for harness code that spills or reloads frames itself (as xtemu.Xt) ----
    def _frame(self, window, n, value=None):
        index = (window * 4 + n) & 63
        if value is None:
            return self.ar[index]
        self.ar[index] = value

    def _spill(self, window):
        """What _WindowOverflow4/8/12 store for the live frame that starts at `window`."""
        ws = self.ws
        size = next(k for k in (1, 2, 3) if ws >> ((window + k) & 15) & 1)
        callee_sp = self._frame(window, 4 * size + 1)
        for i in range(4):
            self.store(callee_sp - 16 + 4 * i, 4, self._frame(window, i))
        if size > 1:
            outer_sp = self.load(self._frame(window, 1) - 12, 4)
            for i in range(4, 4 * size):
                self.store(outer_sp - 16 * size + 4 * (i - 4), 4, self._frame(window, i))
            self._frame(window, 0, outer_sp)      # the handlers leave the outer stack pointer in a0
        self.ws = ws & ~(1 << window)
        self.spills += 1

    def _fill(self, window, size, callee_sp):
        """What _WindowUnderflow4/8/12 load for the frame that starts at `window`."""
        for i in range(4):
            self._frame(window, i, self.load(callee_sp - 16 + 4 * i, 4))
        if size > 1:
            outer_sp = self.load(self._frame(window, 1) - 12, 4)
            for i in range(4, 4 * size):
                self._frame(window, i, self.load(outer_sp - 16 * size + 4 * (i - 4), 4))
        self.ws |= 1 << window
        self.fills += 1

    # ---- the behaviour model ----
    def use(self, answers):
        """Adopt answers to xtemu.SILICON_QUESTIONS, as xtemu.Xt.use does."""
        for name, answer in answers.items():
            if name == "unaligned":
                self.unaligned = answer
            else:
                self.model[name] = answer

    def _model_bits(self):
        bits = self.deviations | int(os.environ.get("UXT_MODEL", "0"), 0)
        for name, answer in self.model.items():
            if answer != self._xtemu().MODEL[name]:
                if (name, answer) not in DEVIATIONS:
                    raise ValueError(f"xt.model[{name!r}] = {answer!r} is not implemented by the Unicorn engine")
                bits |= DEVIATIONS[name, answer]
        return bits

    def _drain_unaligned(self):
        uc = self.uc
        count = min(uc.reg_read(UC_XTENSA_REG_UNALIGNED_COUNT), UC_XTENSA_UNALIGNED_LOG_SIZE)
        for i in range(count):
            base = UC_XTENSA_REG_UNALIGNED_LOG0 + 3 * i
            self._ulog.append((uc.reg_read(base), uc.reg_read(base + 1), uc.reg_read(base + 2)))
        uc.reg_write(UC_XTENSA_REG_UNALIGNED_COUNT, 0)

    @property
    def unaligned_log(self):
        """(pc, address, size) of every unaligned 16/32-bit access attempted, in order."""
        self._drain_unaligned()
        return self._ulog

    @unaligned_log.setter
    def unaligned_log(self, value):
        self._drain_unaligned()
        self._ulog = list(value)

    # ---- execution ----
    def _settle(self, fault):
        """After a fault: leave the machine as xtemu leaves it, ready to be set up again, and word
        a fault inside a window handler as xtemu words the same failure of its own spill or fill."""
        uc = self.uc
        pc = uc.reg_read(UC_XTENSA_REG_PC)
        if self._vec[0] <= pc <= self._vec[1]:
            # The exception that entered the handler set PS.EXCM and rotated the window; the handler
            # did not get to its rfwo / rfwu.  xtemu's spill or fill fails with both untouched.
            ps = uc.reg_read(UC_XTENSA_REG_PS)
            if pc - VEC < 0x180:             # a window handler, or _xt_alloca_exc on its way to one
                uc.reg_write(UC_XTENSA_REG_WINDOWBASE, ps >> 8 & 15)
            uc.reg_write(UC_XTENSA_REG_PS, ps & ~PS_EXCM)
            if self._underflow_at_retw and pc - VEC < 0x180 and pc - VEC & 0x40:
                fault = (f"window underflow at retw (pc={uc.reg_read(UC_XTENSA_REG_EPC1):#x}) reloading a spilled caller: "
                         f"{fault}")
        return fault

    def emu_start(self, begin, until, count=500000):
        uc = self.uc
        model = self._xtemu()
        self._fault, self._steps, self._bound, self._ran = None, 0, count, True
        self._from_alloca = self._underflow_at_retw = False
        policy = os.environ.get("UXT_UNALIGNED", self.unaligned)
        uc.reg_write(UC_XTENSA_REG_UNALIGNED, UNALIGNED[policy] | UC_XTENSA_UNALIGNED_LOG_STOP)
        uc.reg_write(UC_XTENSA_REG_DRAM_LO, model.DRAM_LO)
        uc.reg_write(UC_XTENSA_REG_DRAM_HI, model.DRAM_HI)
        uc.reg_write(UC_XTENSA_REG_IRAM_LO, model.IRAM_LO)
        uc.reg_write(UC_XTENSA_REG_IRAM_HI, model.IRAM_HI)
        uc.reg_write(UC_XTENSA_REG_MODEL, self._model_bits())
        uc.reg_write(UC_XTENSA_REG_GUEST_EXC, int(os.environ.get("UXT_GUEST_EXC", str(self.guest_exc)), 0))
        uc.reg_write(UC_XTENSA_REG_PS, uc.reg_read(UC_XTENSA_REG_PS) & ~PS_CALLINC | self._callinc << 16)
        try:
            if self.trace_all:
                uc.emu_start(begin, until)
            else:
                uc.emu_start(begin, until, count=count)
        except UcError as error:
            raise self.Fault(self._settle(self._fault or f"{error} (pc={uc.reg_read(UC_XTENSA_REG_PC):#x})")) from None
        finally:
            self._callinc = uc.reg_read(UC_XTENSA_REG_PS) >> 16 & 3
        if self._fault:
            raise self.Fault(self._settle(self._fault))
        if uc.reg_read(UC_XTENSA_REG_PC) != until:
            raise self.Fault("instruction bound reached")
