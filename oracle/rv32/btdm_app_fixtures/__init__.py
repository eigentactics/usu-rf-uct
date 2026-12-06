# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-body hand fixtures for libbtdm_app (verify.py families wave53..wave57).

A body opts in by having a module here named after it: `btdm_app_fixtures/<name>.py`.
Bodies without a module are unaffected (their case streams and observations stay
byte-identical). A module may define any of:

  cases(base)      yield (args, memory) hand cases. They replay after the generic
                   cases and the searched cases in btdm_cases/<name>.json, so every
                   stored case keeps its index. `base` is the list of generic cases;
                   use `case_memory()` below for out-of-arena overlays and per-callback
                   returns (the CaseMemory fields that verify.py's Machine.run applies).
  EXTRA_COMPARE    ((address, size), ...): memory outside the 16 KiB arena that the
                   body writes through pointers (ENV_BUF structures, the big-BSS block
                   at 0x410000, the 0x3fcX0000 RAM block). It is read after the run and
                   appended to the compared memory, for every case of the body.
  CALLBACK_MEMORY  {callback: spec}: caller-owned blocks whose contents are part of a
                   call. Without a snapshot the trace records only the pointer (or "SP"
                   for a stack block). spec is a byte count read from a0, or a tuple of
                   (argument-register index, byte count) pairs. Sizes must come from
                   retail disassembly; quote it in the module.
  CALL_ARGS        {callback: n}: also record a0..a(n-1) of each call (as "<callback>#args")
                   when the family stub records fewer argument registers than the callee
                   reads. Recording more never hides a difference; cite the disassembly.
  CALLBACK_EFFECTS {callback: fn(machine, cpu, rv, n, regs)}: a model of what the real
                   callee does that the body depends on (an out-parameter it fills, a
                   return value computed from its arguments). It runs after the stub has
                   recorded the call (n counts this callback's calls from 0; regs are
                   a0..a7 at the call) and may write memory and a0. It must model the
                   real callee: cite its source or disassembly in the module. A model
                   runs for every case of the body (generic and searched cases too)
                   unless the module limits it to its own cases, e.g. with a marker in
                   their ret_by_cb.

  MMIO_READ        fn(machine, address, n) -> value or None: the value the body's n-th read
                   (from 0, per case) of a radio register returns, for registers the
                   body polls; None falls back to the family's read model. Cite the
                   hardware behaviour modelled.

Observation additions only ever compare more; they never drop anything already
compared. See tools/lanes/bt-controller-log.md (btapp-wave)."""
import importlib
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
_CACHE = {}


def module(name):
    """The fixture module for body `name`, or None."""
    if name not in _CACHE:
        path = HERE / f"{name}.py"
        _CACHE[name] = importlib.import_module(f"{__name__}.{name}") if path.is_file() else None
    return _CACHE[name]


def path(name):
    p = HERE / f"{name}.py"
    return p if p.is_file() else None


def case_memory(arena, overlay=(), ret_by_cb=None):
    """Arena bytes plus out-of-arena overlays and per-callback returns."""
    from targets import CaseMemory
    memory = CaseMemory(bytes(arena))
    if overlay:
        memory.overlay = tuple((address, bytes(data)) for address, data in overlay)
    if ret_by_cb:
        memory.ret_by_cb = dict(ret_by_cb)
    return memory


def cases(name, base):
    mod = module(name)
    if mod is not None and hasattr(mod, "cases"):
        yield from mod.cases(base)


# Survey mode (C3_BTDM_COMPARE_ENV=1, not used by any gate): every libbtdm_app body also
# compares the ENV_BUF block and the low exchange memory that the generic fixtures point
# their structures and allocations at, to find stores no case compared before.
SURVEY_REGIONS = ((0x425000, 0x2000), (0x3fcb0000, 0x2000))


def extra_compare(name):
    mod = module(name)
    regions = tuple(getattr(mod, "EXTRA_COMPARE", ())) if mod is not None else ()
    if os.environ.get("C3_BTDM_COMPARE_ENV") == "1":
        regions = regions + SURVEY_REGIONS
    return regions


def callback_memory(name):
    mod = module(name)
    return getattr(mod, "CALLBACK_MEMORY", None) if mod is not None else None


def mmio_model(name):
    mod = module(name)
    return getattr(mod, "MMIO_READ", None) if mod is not None else None


def callback_hooks(name):
    """(CALLBACK_MEMORY, CALLBACK_EFFECTS, CALL_ARGS) of body `name`, or None if it has neither."""
    mod = module(name)
    if mod is None:
        return None
    mem = getattr(mod, "CALLBACK_MEMORY", None) or {}
    eff = getattr(mod, "CALLBACK_EFFECTS", None) or {}
    args = getattr(mod, "CALL_ARGS", None) or {}
    return (mem, eff, args) if (mem or eff or args) else None


def before_call(machine, callback, cpu, rv):
    """The opt-in argument records and snapshots of one callback call, read from the
    registers before the family stub overwrites a0 with its return value."""
    hooks = machine._btdm_cbmem
    records = []
    regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
    if callback in hooks[2]:
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(hooks[2][callback])]
        records.append((callback + "#args", *("SP" if 0x700000 <= r <= 0x900000 else r for r in regs)))
    if callback in hooks[0]:
        records.append(snapshot(callback, cpu, rv, hooks[0][callback]))
    return records, regs


def after_call(machine, callback, cpu, rv, pre):
    """Append the records after the stub's own call record, then run the effect model."""
    hooks = machine._btdm_cbmem
    records, regs = pre
    machine.band_calls.extend(records)
    if callback in hooks[1]:
        n = sum(1 for c in machine.band_calls if c and c[0] == callback) - 1
        hooks[1][callback](machine, cpu, rv, n, regs)


def snapshot(callback, cpu, rv, spec):
    """The snapshot record of a callback's pointer arguments."""
    pairs = ((0, spec),) if isinstance(spec, int) else spec
    snaps = []
    for reg, size in pairs:
        address = cpu.reg_read(rv.UC_RISCV_REG_A0 + reg)
        try:
            snaps.append(bytes(cpu.mem_read(address, size)).hex())
        except Exception:
            snaps.append(f"<unmapped {reg}>")
    return (callback + "#mem", *snaps)
