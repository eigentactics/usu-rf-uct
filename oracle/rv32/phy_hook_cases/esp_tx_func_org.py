# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_tx_func_org(params, count): the console "tx" command.  W(0) = channel, W(1) = rate,
byte 8 = signed power back-off, W(3) = length, W(4) = delay, W(5) = packet count; the
optional ones are used only when `count` says they were typed (> 2, > 3, > 4, > 5),
otherwise the length comes from the rate class (overhead 200/100/40 for rate <= 3,
<= 7, else; budget 600 or 200 for change_data_rate()'s code <= 19) and the delay is
1200 or 400.

The generic cases passed a zero array with count 0..3 and change_data_rate returning 0
or 1, so the count thresholds, the rate-class boundaries and the code-19 boundary were
never crossed.  These cases pass a typed parameter array (channels 1..14, rates around
3/4 and 7/8, negative and positive back-offs, lengths, delays and counts as a host types
them), count 2..6 and change_data_rate codes on both sides of 19 (its codes are rate
indices 0..31, RET hook); short_gi_enable and tx_cbw40m_en are 0 or 1, and the TX
status register 0x60033c68 holds a word with distinct low bytes (overlay)."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

SHORT_GI, CBW40 = 6040, 6092


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    rows = (
        # count, chan, rate, backoff byte, len, delay, tx_num, change_data_rate code
        (2, 1, 3, 0x05, 777, 333, 9, 19),
        (3, 6, 4, 0xf6, 1500, 250, 10, 20),
        (4, 11, 7, 0x0c, 1024, 4000, 11, 18),
        (5, 13, 8, 0xfe, 600, 700, 12, 21),
        (6, 14, 0, 0x7f, 64, 1, 100, 11),
        (3, 3, 2, 0x80, 99, 5, 6, 19),
        (3, 7, 9, 0x10, 99, 5, 6, 31),
        (3, 9, 6, 0x03, 99, 5, 6, 5),
        (4, 0x105, 0x11, 0x01, 4095, 8, 3, 20),
        (5, 2, 5, 0xf0, 2048, 300, 2, 2),
        (2, 4, 1, 0x01, 1, 1, 1, 19),
        (2, 5, 12, 0x02, 1, 1, 1, 20),
        (3, 8, 7, 0x04, 1, 1, 1, 20),
        (2, 10, 8, 0xfd, 1, 1, 1, 19),
    )
    for k, (count, chan, rate, bk, length, delay, num, code) in enumerate(rows):
        words = struct.pack("<II", chan, rate) + bytes([bk, 0x5a, 0xa5, 0x3c]) + struct.pack("<III", length, delay, num)
        args, memory = case((bufs[0], count), [
            *ctx["phy_base"], *rets(w52, k & 3, change_data_rate=code),
            (bufs[0], words),
            (arena + SHORT_GI, struct.pack("<I", k & 1)),
            (arena + CBW40, bytes([(k >> 1) & 1]))])
        memory = CaseMemory(memory)
        memory.overlay = ((0x60033c68, struct.pack("<I", 0x12345600 | (0x81 + 7 * k))),)
        yield args, memory
