# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""RF_init_sel(selection, flash_addr): chooses the PHY init parameters, as
RF_init_ram_sel does but from flash.  Selection 0 copies a 128-byte factory default
(bytes 0, 2..15 set) into init_param_default; otherwise
read_flash_init_para(flash_addr + 8, init_param_default) loads them and the body checks
byte 127 against esp_crc8(p, 127), printing the CRC as a signed byte, and returns early
on a mismatch.  It then runs phy_init and prints p[0..16], p[75], p[76] and p[127].

In the generic cases init_param_default was all zero (and the factory bytes 2/3, 5/6,
9/10, 13/14 are pairwise equal), esp_crc8 returned 0 or 1, so the printed indices, the
CRC length, the signed-byte conversion and the factory copy length were not
observable.  These cases leave distinct bytes in init_param_default as the flash copy
read_flash_init_para made (the stub does not write it; arena write), with byte 127 a CRC
value and esp_crc8 returning that value (0x00, 0x7f, 0x80, 0x81, 0xff) or a mismatch,
and run selection 0 over the same stale bytes so a short factory copy shows."""
import struct

from phy_hook_cases import rets

PARAMS = 5864  # init_param_default (wave52_callbacks.LAYOUT)


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    rows = (
        # selection, flash_addr, byte 127, esp_crc8 result
        (1, 0x000f0000, 0x7f, 0x7f),
        (1, 0x003fa000, 0x80, 0x80),
        (2, 0x00000400, 0x81, 0x81),
        (1, 0x000f0000, 0xff, 0xff),
        (3, 0x12345678, 0x00, 0x00),
        (1, 0x000f0000, 0x5a, 0x15a),
        (1, 0x000f0000, 0x80, 0xffffff80),
        (1, 0x000f0000, 0x33, 0x34),
        (0, 0x000f0000, 0xc3, 0xc3),
        (0, 0x00000000, 0x01, 0x00),
    )
    for k, (sel, addr, last, crc) in enumerate(rows):
        data = bytes((0x11 + 7 * i + 13 * k) & 0xff for i in range(127)) + bytes([last])
        yield case((sel, addr), [*ctx["phy_base"], *rets(w52, k & 1, esp_crc8=crc),
                                 (arena + PARAMS, data)])
