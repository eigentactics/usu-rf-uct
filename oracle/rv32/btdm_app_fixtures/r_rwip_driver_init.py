# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_rwip_driver_init (rwip_driver.o, libbtdm_app.a, wave56).

(mode): mode 0 registers the BLE event handlers and enables interrupts; modes 1/2
reset the core (polls 0x60031000 bit 31 until clear), then read the sleep and wake-up
parameters from NVDS through rwip_param's get function (rwip_param[0](id, &len, out)),
falling back to sdk_cfg_priv_opts, converts the delays and programs the low-power
registers 0x6004200c/0x60042000; any other mode returns mode - 1.
Model: the configurations r_plf_funcs_p[60] and [14] at R = 0x427000 (+0x40);
rwip_param[0] is the coexistence stub coex_slot_0 (family fill), whose effect writes
the case's value for each parameter id through a2 and returns 0, or returns 1 (absent);
the delay converter r_modules_funcs_p[169] answers per call; MMIO_READ makes the core
reset complete at once (0x60031000 reads back the last write with bit 31 clear).
Observation: rwip_env (LAYOUT 0x412900) and rwip_prog_delay compared; MMIO writes
recorded by the family hook.
Domain: modes 0..3, configuration flags 0/1, parameters present or absent with
NVDS-sized values, delays within and beyond the register fields (labelled)."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
CFG60, CFG14 = R, R + 0x40
RWIP_ENV, PROG_DELAY = ARENA + 76032, ARENA + 76800
PRIV = 5724
EXTRA_COMPARE = ((RWIP_ENV, 32), (PROG_DELAY, 4))


def MMIO_READ(machine, address, n):
    if address != 0x60031000 or "w56_params" not in (getattr(machine, "ret_by_cb", None) or {}):
        return None
    return int.from_bytes(machine.cpu.mem_read(address, 4), "little") & 0x7fffffff


def _param(machine, cpu, rv, n, regs):
    model = getattr(machine, "ret_by_cb", None) or {}
    params = model.get("w56_params")
    if params is None:
        return
    value = params.get(str(regs[0] & 0xff))
    if value is None:
        cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
        return
    data = bytes.fromhex(value)
    cpu.mem_write(regs[2], data)
    cpu.mem_write(regs[1], bytes([len(data)]))
    cpu.reg_write(rv.UC_RISCV_REG_A0, 0)


CALLBACK_EFFECTS = {"coex_slot_0": _param}


def _case(base, mode, c32=1, c25=1, c14=1, flag=1, fifo=1, params=None, conv=(0x10, 0x20, 0x30)):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[PRIV + 69] = fifo
    arena[PRIV + 7] = 1
    arena[PRIV + 28:PRIV + 34] = pack("<HHH", 1500, 300, 200)
    arena[PRIV + 44] = 3
    cfg60 = bytearray(0x40)
    cfg60[32], cfg60[25] = c32, c25
    cfg14 = bytearray(0x20)
    cfg14[14] = c14
    overlay = [(CFG60, bytes(cfg60)), (CFG14, bytes(cfg14)), (RWIP_ENV, bytes(32)), (PROG_DELAY, bytes([7, 0, 0, 0]))]
    model = {"plf_slot_240": CFG60, "plf_slot_56": CFG14, "plf_slot_52": flag,
             "w56_params": {str(k): v for k, v in (params or {}).items()}, "mod_slot_676": list(conv)}
    return (mode,), case_memory(arena, overlay, model)


ALL = {17: "01", 46: "c800", 15: "dc05", 14: "2c01", 13: "c800", 24: "02"}
SCENARIOS = [
    dict(mode=0), dict(mode=0, c32=0, fifo=0, c25=0),
    dict(mode=3), dict(mode=2),
    dict(mode=1, params=ALL),                         # every parameter present
    dict(mode=1, params={}),                          # every parameter absent: defaults
    dict(mode=1, params=ALL, c14=0),                  # sleep disabled by configuration
    dict(mode=1, params=ALL, flag=0),                 # sleep flag off
    dict(mode=2, params={17: "01", 24: "05"}),        # only some parameters
    dict(mode=1, params=ALL, conv=(0x1f, 0x3ff, 0x20)),         # delays at the field limits
    dict(mode=1, params=ALL, conv=(0x20, 0x800, 0x400)),        # delays beyond the fields (labelled)
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
