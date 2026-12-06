# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""read_ram_init_para(src, dst): copies the 128 init-parameter bytes at src + 8 to dst
byte by byte, reloading each source word before each store because the two may overlap,
unless src + 136 wraps below src + 8; returns src + 136.  The generic cases' buffers
were all zero, so the byte order, the shifts and the overlap handling were never
compared.  These cases copy distinct bytes to a separate buffer, onto the source itself
shifted by -8, +4 and +8 bytes, and pass a source address whose end wraps (no copy)."""
import struct

from phy_hook_cases import rets


def cases(ctx):
    w52, case, bufs = ctx["w43"], ctx["case"], ctx["bufs"]
    data = bytes((0x11 + 13 * i) & 0xff for i in range(0x100))
    for src, dst in ((bufs[2], bufs[3]), (bufs[2], bufs[2]), (bufs[2], bufs[2] + 12),
                     (bufs[2] + 8, bufs[2]), (bufs[2], bufs[2] + 16), (0xffffff80, bufs[3])):
        yield case((src, dst), [*ctx["phy_base"], *rets(w52, 0), (bufs[2], data)])
