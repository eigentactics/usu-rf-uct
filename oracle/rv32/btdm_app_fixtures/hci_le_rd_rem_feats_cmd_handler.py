# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: hci_le_rd_rem_feats_cmd_handler (llc_feat_exch.o, libbtdm_app.a, wave55).

(link, -, opcode): HCI LE Read Remote Features. When the link is up, no feature exchange is
pending (env[69] bit 2) and the exchange is possible (env[48] bit 3, or env[66] & 0x81), it
starts the procedure (a ke_msg procedure block, type 4) and sets env[69] bit 2 with a
read-modify-write.

verifier-audit-02 section-btlld (P3): env[69] was 0 in every earlier case that started the
procedure, so the other host-command bits were never there to keep. env[69] holds one
"HCI command in progress" bit per remote-information command: bit 1 Read Remote Version
Information (llc_ver_exch.o hci_rd_rem_ver_info_cmd_handler +0xac..+0xb4 `ori a5,a5,2`)
and bit 6 LE Set PHY (wave54 f_hci_le_set_phy_cmd_handler, scan finding 0x0 -> 0x40). A
host may issue these back to back, so either may be in progress when this one starts.
The environment is r_llc_start's 76-byte block: env[68] (LLCP states, neither 3), env[48]
the local features as copied (0xfb, bit 3 set; _bitfields.py), r_plf_funcs_p[14] returns
6 links.
Domain: links 0..2, env[69] in {0x02, 0x40, 0x42}, opcode 0x2016."""
from btdm_app_fixtures import _bitfields as B
import wave55_callbacks as w55

LLC_ENV = B.ARENA + w55.LAYOUT["llc_env"][1]
ENV, CFG = 0x3200, 0x3340


def cases(base):
    for link, busy, states in ((0, 0x02, 0x00), (1, 0x40, 0x05), (2, 0x42, 0x01)):
        env = bytearray(((j * 29 + 0x11) & 0xff) for j in range(76))
        env[48:56] = bytes([0xfb, 0, 0, 0, 0, 0, 0, 0])
        env[66:68] = bytes([0, 0])
        env[68], env[69] = states, busy
        cfg = bytearray(16)
        cfg[13] = B.LINKS_MAX
        yield B.seeded(base, (link, 0, 0x2016), LLC_ENV + 4 * link, B.word(B.ARENA + ENV),
                       arena_writes=((ENV, bytes(env)), (CFG, bytes(cfg))),
                       ret_by_cb={"plf_slot_56": B.ARENA + CFG})
