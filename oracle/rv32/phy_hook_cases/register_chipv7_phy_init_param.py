# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""register_chipv7_phy_init_param(init_data): copies esp_phy_init_data_t into
phy_param / chip7_phy_init_ctrl and clamps bytes 2..15 (the per-rate target
powers, signed) to retail's limits table.  Survivors of the strict sweep showed
the clamp limits and several byte offsets unobserved: no case put a power byte on
or next to its limit, and adjacent init_data bytes were not told apart.  Each case
fills the 128-byte record with distinct bytes (offsets 16..127), and puts every
power byte at limit - 1, limit, limit + 1, a negative power, or 0x7f/0x80.  Target
powers are quarter-dBm values as in phy_init_data.h (0x44..0x52 at most)."""
from phy_hook_cases import rets

LIMITS = (0x02, 0x00, 0x52, 0x52, 0x50, 0x4c, 0x4c, 0x48,
          0x4c, 0x48, 0x48, 0x46, 0x4a, 0x46, 0x46, 0x44)


def cases(ctx):
    w43, case, buf = ctx["w43"], ctx["case"], ctx["bufs"][2] + 0x20  # (written when bufs[0] overlapped wave44 RET slots; see targets.phy_bufs)
    for k, delta in enumerate((0, 1, -1, None, "max", "min", 2, -8)):
        rec = bytearray(((i * 37 + k * 11 + 5) & 0xff) for i in range(128))
        for i in range(2, 16):
            if delta == "max":
                rec[i] = 0x7f
            elif delta == "min":
                rec[i] = 0x80
            elif delta is None:
                rec[i] = (-(i * 3)) & 0xff
            else:
                rec[i] = (LIMITS[i] + delta + (i & 1 if delta == 2 else 0)) & 0xff
        yield case((buf,), [*ctx["phy_base"], (buf, bytes(rec)), *rets(w43, k)])
