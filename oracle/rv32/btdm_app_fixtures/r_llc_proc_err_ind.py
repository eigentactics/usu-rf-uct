# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_proc_err_ind (llc.o, libbtdm_app.a, wave55).

(link, proc_id, error, param): forwards an LLCP procedure error to the error callback of
the link's local (proc_id 0) or remote (proc_id 1) procedure: env = llc_env[link] (+0x18),
proc = env[proc_id] (+0x4e), callback = proc[0] (+0x54), tail call callback(link, error,
param) (+0x58..+0x6c).

verifier-audit-02 section-btlld (P1): every generic case points llc_env at the ENV_BUF
chain, whose procedure words all hold the same coex_slot_0 stub, so a callback read from
the wrong procedure word (proc + 4) was invisible. These cases hold procedures the way the
LLCP procedure start paths build them (llc_ver_exch.o hci_rd_rem_ver_info_cmd_handler
+0x62..+0xb4, llc_chmap_upd.o +0x7a..+0xb4, llc_disconnect.o +0xac..+0xd4,
llc_dl_upd.o +0xd0..+0xfa): the procedure is a ke_msg_alloc parameter block with its type
byte at +4 (`sb a5,4(a0)`: 2 version exchange, 6 channel-map update, 1 disconnect, 7 data
length update), its error callback at +0 (`sw a5,0(s)` of r_ip_funcs_ro[395], [390],
[346], [371]; ip_funcs.o relocations at 0x62c r_llc_ver_proc_err_cb, 0x618
r_llc_ch_map_up_proc_err_cb, 0x568 r_llc_disconnect_proc_err_cb, 0x5cc
r_llc_dle_proc_err_cb) and, for the version exchange, state 1 at +8. r_llc_proc_reg
(llc.o +0x3e..+0x6c) stores the procedure in env[proc_id]. The callback words point at the
wave55 stubs of those four functions; no stub is added.

Domain: links 0..2 (an established connection), proc_id 0/1, error codes 0x28 (LMP/LL
response timeout), 0x1e (invalid LL parameters), 0x1a (unsupported remote feature), param a
small PDU code; one link with no remote procedure (NULL env[1])."""
from struct import pack

import wave55_callbacks as w55
from btdm_app_fixtures import case_memory

ARENA = 0x400000
LLC_ENV = ARENA + w55.LAYOUT["llc_env"][1]          # 0x411800: one env pointer per link
ENV = ARENA + 0x3200                                 # llc_env_tag of the link (zero-filled)
PROCS = ARENA + 0x3300                               # procedure blocks, 0x20 apart

KINDS = {  # name: (error callback, type byte at +4, state byte at +8)
    "ver": ("r_llc_ver_proc_err_cb", 2, 1),
    "chmap": ("r_llc_ch_map_up_proc_err_cb", 6, 0),
    "disc": ("r_llc_disconnect_proc_err_cb", 1, 0),
    "dle": ("r_llc_dle_proc_err_cb", 7, 0),
}


def _proc(kind):
    cb, typ, state = KINDS[kind]
    block = bytearray(0x20)
    block[0:4] = pack("<I", w55.ADDR_MAP[cb])
    block[4] = typ
    block[8] = state
    return bytes(block)


def _case(base, link, proc_id, error, param, local, remote):
    _, mem = base[0]
    arena = bytearray(bytes(mem))
    env = bytearray(0x80)
    for i, kind in enumerate((local, remote)):
        addr = PROCS + 0x20 * i if kind else 0
        env[4 * i:4 * i + 4] = pack("<I", addr)
        if kind:
            arena[addr - ARENA:addr - ARENA + 0x20] = _proc(kind)
    arena[ENV - ARENA:ENV - ARENA + 0x80] = env
    overlay = [(LLC_ENV + 4 * link, pack("<I", ENV))]
    return (link, proc_id, error, param), case_memory(arena, overlay)


SCENARIOS = [
    (0, 0, 0x28, 0x0c, "ver", "chmap"),     # local version exchange times out
    (0, 1, 0x1e, 0x01, "ver", "chmap"),     # remote channel-map update rejected
    (1, 0, 0x1a, 0x14, "dle", "disc"),      # local data-length update: unsupported feature
    (1, 1, 0x28, 0x02, "dle", "disc"),      # remote disconnect procedure times out
    (2, 0, 0x28, 0x0c, "chmap", None),      # local procedure only
    (2, 1, 0x28, 0x0c, "chmap", None),      # no remote procedure: returns link
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, *sc)
