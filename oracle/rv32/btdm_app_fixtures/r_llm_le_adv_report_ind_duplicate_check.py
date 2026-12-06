# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llm_le_adv_report_ind_duplicate_check (llm_scan.o, libbtdm_app.a, wave57).

(report, address): the duplicate filter for one advertising report. It returns 1
(report it) unless duplicate filtering is on; otherwise it flushes the lists whose
reset flags are set, builds a key (address, data, properties, type) on the stack,
checks the exception list, then the mesh list (for mesh advertising) or the hashed
report list (by address, by data, or by address and data per the filter mode).
Model (R = 0x427000): llm env at R ([212] duplicate flags, [215] HCI version state);
the duplicate-scan configuration r_ip_funcs_p[2340] (r_llm_le_scan_duplicate_opt_get,
see Bug #60) at R+0x280 ([8] mesh filter, [9] mode, [36]/[37] reset flags, +0/+16
lists); the report at R+0x300 ([21] properties, [23] address type, [32] length, +36
data pointer, [40] offset), its data at R+0x380, the address at R+0x200.
Observation: R..R+0x400 compared (reset flags cleared); the key the exception list
gets (a0, len + 8 bytes up to 237), the mesh payload, and the hashed block (a0, up to
237 bytes) are snapshotted at their callees.
Domain: lengths 0..240 (229 is the cap), modes 0..2, mesh and other advertising."""
from struct import pack

from btdm_app_fixtures import case_memory

R = 0x427000
ENV, ADDR, CFG, REPORT, DATA = R, R + 0x200, R + 0x280, R + 0x300, R + 0x380
P_LLM_ENV = 4660
EXTRA_COMPARE = ((R, 0x400),)
CALLBACK_MEMORY = {"llm_adv_is_in_duplicate_scan_duplicate_exceptional_list": 237,
                   "llm_util_check_mesh_adv_report_list": 32, "llm_hash_function_blob": 64}


def _case(base, env215=2, dup=0x01, mesh_flag=0, mode=0, r36=0, r37=0, props=0x13, length=20,
          mesh=False, exc=0, found=0):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", ENV)
    env = bytearray(0x100)
    env[212], env[215] = dup, env215
    cfg = bytearray(0x40)
    cfg[8], cfg[9], cfg[36], cfg[37] = mesh_flag, mode, r36, r37
    rep = bytearray(48)
    rep[21], rep[23], rep[32] = props, 1, length
    rep[36:40] = pack("<I", DATA)
    rep[40] = 2
    data = bytearray((j * 3 + 7) & 0xff for j in range(0x100))
    if mesh:
        data[2 + 1] = 0x2a          # payload[1] (AD type) = Mesh message
    overlay = [(ENV, bytes(env)), (CFG, bytes(cfg)), (ADDR, bytes([0xa1, 0xa2, 0xa3, 0xa4, 0xa5, 0xc6])),
               (REPORT, bytes(rep)), (DATA, bytes(data))]
    model = {"ip_slot_2340": CFG, "llm_adv_is_in_duplicate_scan_duplicate_exceptional_list": exc,
             "llm_util_check_mesh_adv_report_list": found, "llm_util_check_adv_report_list_by_hash": found,
             "llm_hash_function_blob": 0x1234abcd}
    return (REPORT, ADDR), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(env215=2, dup=0x00),                         # extended HCI, no mesh flag: report
    dict(env215=1, dup=0x00),                         # legacy HCI, filtering off: report
    dict(env215=2, dup=0x40),                         # mesh flag only: filtering off
    dict(env215=1, dup=0x01),                         # filter by address (mode 0), new
    dict(env215=1, dup=0x01, found=1),                # ... already reported: drop
    dict(dup=0x41, mode=1),                           # by data
    dict(dup=0x41, mode=2, length=240),               # by address and data, length capped
    dict(dup=0x41, r36=1, r37=1, mesh_flag=1),        # both resets pending
    dict(dup=0x41, r36=0, r37=1, mesh_flag=0),        # second reset needs the mesh flag
    dict(dup=0x41, exc=1),                            # in the exception list
    dict(dup=0x41, mesh_flag=1, props=0x00, mesh=True, length=20),            # mesh advertising
    dict(dup=0x41, mesh_flag=1, props=0x10, mesh=True, length=20, found=1),   # mesh, seen
    dict(dup=0x41, mesh_flag=1, props=0x01, mesh=True, length=20),            # connectable: hash path
    dict(dup=0x41, mesh_flag=1, props=0x00, mesh=True, length=11),            # too short for mesh
    dict(dup=0x41, mesh_flag=1, props=0x00, mesh=False, length=20),           # not a mesh AD type
    dict(dup=0x41, length=0),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
