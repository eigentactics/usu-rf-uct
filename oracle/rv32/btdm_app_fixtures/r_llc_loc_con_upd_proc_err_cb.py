# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_loc_con_upd_proc_err_cb (libbtdm_app.a, wave54).

(link, event, data): the error callback of an LLCP procedure. On an LL_UNKNOWN_RSP for
LL_CONNECTION_PARAM_REQ (15) (event 1) or an LL_REJECT_EXT_IND of it with UNSUPPORTED_REMOTE_FEATURE (event 3) it
clears feature bit 1 of the link's env[48] (`env[48] &= 0xfd`), then continues the
procedure through r_ip_funcs_p[381].

verifier-audit-02 section-btlld (P3): env[48] was a generic ENV_BUF pointer byte (0) in
every earlier case, so the other local-feature bits were never there to keep. Here it holds
the local LE features as r_llc_start copies them (see _bitfields.py: 0xfb, less bits
earlier rejections cleared), the environment is r_llc_start's 76-byte block, and
r_plf_funcs_p[14] returns a configuration block with 6 links (byte 13).
Domain: links 0..2, events 1 and 3 with the procedure's own opcode, env[48] in
{0xfb, 0xd9, 0xf3}."""
from btdm_app_fixtures import _bitfields as B
import wave54_callbacks as W


def cases(base):
    yield from B.llc_feature_cases(base, W.LAYOUT["llc_env"][1], 15, 26)
