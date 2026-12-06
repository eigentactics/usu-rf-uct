# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture for btdm_controller_init (libbtdm_app.a arch_main.o, family wave57).

`uint32_t btdm_controller_init(esp_bt_controller_config_t *cfg)` is the controller
bring-up. Retail (`.text.btdm_controller_init`, pinned archive 2c503e2f...):

- +0x00..0x1e: returns -1 through btdm_controller_deinit_internal when g_rw_init_sem
  is already set (the generic and searched cases stop here or at the next steps).
- +0x20..: allocates the three ROM function tables with r_osi_funcs_p[120/4]
  (280, 976 and 2532 bytes), memcpy's r_plf_funcs_ro, r_modules_funcs_ro and
  r_ip_funcs_ro into them and calls every later platform/IP hook through the copies.
  The generic fixture leaves those *_ro tables holding ENV_BUF data words, so every
  call through a copy faulted. Here the *_ro tables (in the big-BSS block at
  0x410000, wave57 LAYOUT) hold the plf_slot_/mod_slot_/ip_slot_ observation stubs,
  so the copied table dispatches to recorded stubs like the generic tables do.
- then validates the config (magic 0x5a5aa5a5 at +0, version 0x02509280 at +4,
  the two mode bytes at +46/+47 in 1..2, +48 forced to at least 2, +52 <= 256,
  +30 <= 15), pushes it to sdk_config_*, checks platform state, allocates the
  40-byte btdm_env (osi +116) and four pools (osi +120), the optional 12-byte block
  at env+36, two semaphores, a queue, the platform-env semaphore, the waking
  semaphore, and the controller task.

Memory: every buffer the body allocates or is handed lives in the zeroed
0x3fca0000 RAM block (wave57 maps 0x3fca0000..0x40000000 and zeroes it per run).
The config is a 64-byte block there too, so the +48 store is visible.

EXTRA_COMPARE adds that RAM block (the copied function tables, btdm_env, the
env+36 block, the platform env at plf +248 with its +8 semaphore store, the
config) and the big-BSS words g_bt_plf_log_level .. g_rw_schd_queue
(0x410a00..0x410fff), where the body stores the init semaphore and queue.

CALLBACK_MEMORY:
- plf_slot_36 (`r_plf_funcs_p[36/4](limits)`): retail +0x1fa..0x20e builds a
  two-byte array on the stack (`sb` of plf+56 byte 13 and priv byte 11 at sp+12,
  sp+13) and passes `addi a0,sp,12`; the trace alone records only "SP".
- plf_slot_68 (`r_plf_funcs_p[68/4](cfg)`): the config after the +48 fixup. 64
  bytes covers every field the body reads (+0..+53).
"""
from struct import pack

import wave57_callbacks as w57
from btdm_app_fixtures import case_memory

RAM = 0x3fca0000
PLF_BUF, MOD_BUF, IP_BUF = RAM + 0x0000, RAM + 0x0200, RAM + 0x0600   # 280 / 976 / 2532 bytes
ENVP = RAM + 0x1000            # btdm_env (40 bytes, osi +116)
POOLS = [RAM + 0x1100 + 0x10 * i for i in range(4)]   # pool buffers: only their address is stored
BLK36 = RAM + 0x1200           # optional 12-byte block at env+36
CFG56 = w57.ENV_BUF            # r_plf_funcs_p[56/4]() platform config: the wave57 observer
                               # always returns ENV_BUF for plf_slot_56, so its fields live there
CFG240 = RAM + 0x1400          # r_plf_funcs_p[240/4]() platform state
ENV248 = RAM + 0x1500          # r_plf_funcs_p[248/4]() platform env (+8: semaphore)
CFG = RAM + 0x1600             # the controller config argument
SEMS = [RAM + 0x1800 + 0x10 * i for i in range(3)]
QUEUE = RAM + 0x1900

BSS = 0x400000                 # LAYOUT offsets are relative to the arena base
LOG_LEVEL = BSS + w57.LAYOUT["g_bt_plf_log_level"][1]
INIT_SEM = BSS + w57.LAYOUT["g_rw_init_sem"][1]
PRIV = w57.LAYOUT["sdk_cfg_priv_opts"][1]   # arena offset; the body reads bytes 9..11

EXTRA_COMPARE = ((RAM, 0x2000), (LOG_LEVEL, 0x600))
CALLBACK_MEMORY = {"plf_slot_36": 2, "plf_slot_68": 64}


def _stubs(prefix, count, modulo):
    return b"".join(pack("<I", w57.ADDR_MAP.get(f"{prefix}_{4 * i}", w57.ADDR_MAP[f"{prefix}_{4 * (i % modulo)}"]))
                    for i in range(count))


# Sentinel words around each copied table's last word and first word past its end. The
# stub addresses (0x0002bxxx) have a zero top byte and the region after them is zero, so
# without these a copy one byte short or long would be invisible. The body never calls
# the last slot of any table (plf +276, modules +972, ip +2528; the highest it uses are
# plf +248 and ip +1232), so replacing it is safe.
SENTINEL = pack("<I", 0xa5c3e1f7)
IP_RO, MOD_RO, PLF_RO = (BSS + w57.LAYOUT[s][1] for s in ("r_ip_funcs_ro", "r_modules_funcs_ro", "r_plf_funcs_ro"))
TABLES = (
    (IP_RO, _stubs("ip_slot", 632, 512) + SENTINEL * 2),
    (MOD_RO, _stubs("mod_slot", 64, 512)),
    (MOD_RO + 972, SENTINEL * 2),
    (PLF_RO, _stubs("plf_slot", 69, 256) + SENTINEL * 2),
)


def config(mode2=1, mode3=1, b48=2, n52=8, b30=4, b23=1, w24=0, magic=0x5a5aa5a5, version=0x02509280):
    c = bytearray(64)
    c[0:8] = pack("<II", magic, version)
    c[23] = b23
    c[24:28] = pack("<I", w24)
    c[30] = b30
    c[32:36] = pack("<I", 0x00012345)          # sdk_config mask
    c[44:48] = bytes([3, 4, mode2, mode3])
    c[48] = b48
    c[52:54] = pack("<H", n52)
    return bytes(c)


def plat56(n=2, mode23=0, stack=0x1000, prio=23, core=0):
    p = bytearray(32)
    p[8:10] = pack("<H", stack)
    p[10], p[11], p[13], p[23] = prio, core, n, mode23
    return bytes(p)


def plat240(b24=0, b30=0, b35=0, h6=3, h8=5):
    p = bytearray(40)
    p[6:8] = pack("<H", h6)
    p[8:10] = pack("<H", h8)
    p[24], p[30], p[35] = b24, b30, b35
    return bytes(p)


def make(base, cfg=None, log=0, priv=(0, 0, 0), p56=None, p240=None, allocs=None, env=ENVP,
         ready=(1, 1, 1, 1, 1), check=0, sems=None, queue=QUEUE, task=1, init_sem=0):
    """One case. `allocs` is the osi +120 result sequence (defaults: the three tables,
    then the pools and the env+36 block); `ready` the results of ip +580, ip +1232,
    ip +228, plf +76 and ip +68."""
    args, memory = base[0]
    arena = bytearray(memory)
    arena[PRIV + 9:PRIV + 12] = bytes(priv)
    overlay = [*TABLES,
               (LOG_LEVEL, pack("<i", log)),
               (INIT_SEM, pack("<I", init_sem)),
               (CFG, cfg if cfg is not None else config()),
               (CFG56, p56 if p56 is not None else plat56()),
               (CFG240, p240 if p240 is not None else plat240()),
               (ENV248, bytes(range(0x40, 0x50)))]
    if allocs is None:
        allocs = [PLF_BUF, MOD_BUF, IP_BUF, *POOLS, BLK36]
    rets = {
        "osi_slot_120": list(allocs),
        "osi_slot_116": env,
        "osi_slot_36": list(sems if sems is not None else SEMS),
        "osi_slot_76": queue,
        "osi_slot_100": task,
        "osi_slot_52": 1,
        "plf_slot_240": CFG240,
        "plf_slot_248": ENV248,
        "plf_slot_232": check,
        "ip_slot_580": ready[0],
        "ip_slot_1232": ready[1],
        "ip_slot_228": ready[2],
        "plf_slot_76": ready[3],
        "ip_slot_68": ready[4],
        "btdm_hli_get_funcs": RAM + 0x1a00,
        "btdm_hli_get_null_funcs": RAM + 0x1a40,
    }
    return (CFG,), case_memory(arena, overlay=overlay, ret_by_cb=rets)


def cases(base):
    T = [PLF_BUF, MOD_BUF, IP_BUF]
    # Success paths: pool-size variants, optional env+36 block, logging.
    yield make(base)                                                       # 0
    yield make(base, log=3, priv=(1, 1, 3), p56=plat56(n=3, mode23=1),
               p240=plat240(b24=1, b35=1))                                 # 1
    yield make(base, log=3, priv=(0, 1, 20), p56=plat56(n=1, mode23=2),
               p240=plat240(b24=0, b35=1, h6=7, h8=9))                     # 2 (400*20 >= 6144)
    yield make(base, priv=(0, 1, 0), cfg=config(b48=0, b23=0, w24=7))     # 3 (+48 fixup, check passes)
    yield make(base, cfg=config(b48=1, mode2=2, mode3=2, n52=256, b30=15))  # 4 boundary values
    # Table allocation failures.
    yield make(base, allocs=[0])                                           # 5
    yield make(base, log=1, allocs=[PLF_BUF, 0])                           # 6
    yield make(base, log=1, allocs=[PLF_BUF, MOD_BUF, 0])                  # 7
    # Config validation.
    yield make(base, cfg=config(magic=0x5a5aa5a4))                         # 8
    yield make(base, log=1, cfg=config(version=0x02509281))                # 9
    yield make(base, log=1, cfg=config(mode2=0))                           # 10
    yield make(base, cfg=config(mode2=3))                                  # 11
    yield make(base, log=1, cfg=config(mode3=0))                           # 12
    yield make(base, cfg=config(mode3=3))                                  # 13
    yield make(base, log=1, cfg=config(n52=257))                           # 14
    yield make(base, cfg=config(n52=257))                                  # 15
    yield make(base, log=1, cfg=config(b30=16))                            # 16
    yield make(base, cfg=config(b30=16))                                   # 17
    yield make(base, log=1, p240=plat240(b30=1))                           # 18 -11
    yield make(base, p240=plat240(b30=1))                                  # 19
    yield make(base, cfg=config(b23=0, w24=9), check=1)                    # 20 check fails
    # btdm_env and readiness failures (env_failure).
    # (osi +116 returning NULL is not exercised: retail's env_failure path then reads
    # btdm_env_p[0] through the NULL pointer, retail +0x674..0x678, a load fault.)
    yield make(base, ready=(0, 1, 1, 1, 1))                                # 23
    yield make(base, ready=(1, 0, 1, 1, 1))                                # 24
    yield make(base, ready=(1, 1, 0, 1, 1))                                # 25
    yield make(base, priv=(1, 0, 0), ready=(1, 1, 1, 0, 1))                # 26
    yield make(base, priv=(1, 0, 0), ready=(1, 1, 1, 1, 0))                # 27
    yield make(base, ready=(3, 1, 1, 1, 1))                                # 28 (ready bit 0 still set)
    yield make(base, ready=(2, 1, 1, 1, 1))                                # 29 (bit 0 clear)
    # Pool allocation failures; freeing whatever was allocated. These reach env_failure
    # with a dead a0 left over from the pool checks, and the four deinit hooks it calls
    # (ip +576 r_lld_env_deinit, ip +1228 r_llm_env_deinit, ip +224
    # r_ble_util_buf_env_deinit, ip +64 r_hci_tl_env_deinit) are recorded with the
    # default two argument registers, so retail and C differ in a0 only. They are
    # enabled once wave57_callbacks.ARITY records those slots as zero-argument
    # (a shared change, proof in the btapp-wave report).
    if all(w57.ARITY.get(s) == 0 for s in ("ip_slot_576", "ip_slot_1228", "ip_slot_224", "ip_slot_64")):
        yield make(base, allocs=[*T, 0, POOLS[1], POOLS[2]])
        yield make(base, allocs=[*T, POOLS[0], 0, POOLS[2]])
        yield make(base, allocs=[*T, POOLS[0], POOLS[1], 0])
        yield make(base, priv=(0, 1, 2), allocs=[*T, *POOLS[:3], 0])
    yield make(base, priv=(1, 1, 2), p56=plat56(mode23=1), allocs=[*T, *POOLS, 0])  # 34 env+36 NULL
    # OS object failures.
    yield make(base, sems=[0])                                             # 35 -5
    yield make(base, queue=0)                                              # 36 -6
    yield make(base, sems=[SEMS[0], 0])                                    # 37 -7
    yield make(base, sems=[SEMS[0], SEMS[1], 0])                           # 38 -8
    yield make(base, task=0)                                               # 39 -9
    yield make(base, task=2)                                               # 40 -9
