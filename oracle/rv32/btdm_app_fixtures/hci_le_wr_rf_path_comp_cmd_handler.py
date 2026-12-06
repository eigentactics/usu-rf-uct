# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: hci_le_wr_rf_path_comp_cmd_handler (wave57; arity-crossarchive-01 btdm).

(param, opcode): HCI LE Write RF Path Compensation. Retail (+0x0..+0x7a) allocates the
command-complete event, reads the controller configuration (r_plf_funcs_p[60]); when its
byte 24 is set it reads the RX compensation (lh 2(a0)) and then the TX compensation
(lh 0(a0)) and accepts each only within -1280..1280 (0.1 dB: (v + 1280) & 0xffff <= 2560),
storing both in llm_env +200/+202 (status 0), else status 0x12.
The catalog typed param as an integer before arity-crossarchive-01, so the generic cases read
the parameters at addresses 0..3; they now get a buffer whose bytes keep both values in range,
which left the range checks with one outcome (4 strict mutants of the bounds survived).
Model: the parameter block at bufs[0] (TX, RX as int16); the configuration r_plf_funcs_p[60]
returns (plf_slot_240) is a block at R = 0x427000 whose byte 24 (the compensation enable)
is 1 (0 in the first case).
Observation: ENV_BUF..+0xc00 is added to the compared memory for every case of the body
(EXTRA_COMPARE): p_llm_env points at ENV_BUF (wave57 PTR_4B) and the event buffer the
allocation stub returns is ENV_BUF+0x800..+0xb00, both outside the arena, so neither the
compensation stores (+200/+202) nor the status byte was compared before.
Domain: compensations around both bounds (+-1280, +-1281), 0, and out-of-range values."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
PARAM = ARENA + 0x2800
ENV_BUF = 0x425000
EXTRA_COMPARE = ((ENV_BUF, 0xc00),)

VALUES = [(0, 0), (1280, 1280), (-1280, -1280), (1281, 0), (0, 1281), (-1281, 0), (0, -1281),
          (1280, -1281), (-1281, 1280), (100, -100), (0x7fff, 0), (0, -0x8000)]


R = 0x427000


def cases(base):
    for k, (tx, rx) in enumerate(VALUES):
        args, mem = base[k % len(base)]
        arena = bytearray(mem)
        arena[PARAM - ARENA:PARAM - ARENA + 4] = pack("<hh", tx, rx)
        cfg = bytearray(32)
        cfg[24] = 0 if k == 0 else 1
        yield (PARAM, *args[1:]), case_memory(arena, [(R, bytes(cfg))], {"plf_slot_240": R})
