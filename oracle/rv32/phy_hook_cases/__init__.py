# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand-written libphy and librftest cases that use phy_hooks.py, one module per function.

A module `phy_hook_cases/<function>.py` defines `cases(ctx)`, a generator of
(args, memory) cases; ctx holds the wave43/wave44 (libphy) or wave52 (librftest)
fixture pieces (w43 = the family's callback module, case, arena, phy_param, bufs,
phy_base, params).  In wave52, phy_param lies outside the case arena: set it with a
targets.CaseMemory overlay.
Each case states which retail branch outcome or surviving mutant it is for and
why its hook values are ones the hardware or callee really produces."""
import importlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def module_name(name):
    return name.replace(".", "_")


def cases(name, ctx):
    if not (HERE / f"{module_name(name)}.py").is_file():
        return
    yield from importlib.import_module(f"phy_hook_cases.{module_name(name)}").cases(ctx)


def rets(w43, value=0, **over):
    """RET_MAP writes: every stub returns `value`, except the named overrides."""
    from struct import pack
    out = {cb: value for cb in w43.CALLBACKS if not cb.startswith(("__", "atan", "phy_printf", "sprintf"))}
    out.update(over)
    return [(w43.RET_MAP[cb], pack("<I", v & 0xffffffff)) for cb, v in out.items()]


def mmio_target(name):
    """Whether verify.py installs the phy_hooks MMIO read hook for `name`."""
    if not (HERE / f"{module_name(name)}.py").is_file():
        return False
    return bool(getattr(importlib.import_module(f"phy_hook_cases.{module_name(name)}"), "MMIO", False))


DUMP_MAX = 0x40000  # verify.py maps 0x3fcb0000..0x3fcf0000 for wave52


def dump_bytes(name):
    """How many bytes of wave52's 0x3fcb0000 dump buffer verify.py appends to the
    observation for `name` (module attribute DUMP; 0 = not compared)."""
    if not (HERE / f"{module_name(name)}.py").is_file():
        return 0
    n = int(getattr(importlib.import_module(f"phy_hook_cases.{module_name(name)}"), "DUMP", 0))
    assert 0 <= n <= DUMP_MAX, (name, n)
    return n
