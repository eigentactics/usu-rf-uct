# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_chg_freqoff(ppm, address): reads the 144-byte init-parameter image from flash
(read_flash_init_para), copies its 128 parameter bytes to init_param_default, checks
their CRC8 (esp_crc8 against byte 127), stores the crystal frequency offset derived from
ppm (-2484 * ppm / 1000 + 4, >> 3) into bytes 76 and 75, re-signs, applies and writes the
image back, reads it again and compares.  read_flash_init_para never filled the image,
so the copy, the CRC test and the compare saw only the harness's stack fill.  FILL
entries give the flash image distinct bytes (the same on both reads, so the compare
finds the changed offset bytes, or none when they did not change); esp_crc8 returns the
stored CRC byte or another value (RET sequences); ppm covers 0, +-1..+-40 ppm and
31, -66, -5 and 105 ppm, where the rounding (/ 1000, + 4, >> 3) sits next to a step."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (ppm, crc_ok) in enumerate(((0, 1), (10, 1), (0xfffffff6, 1), (40, 0), (1, 1), (0xffffffd8, 1),
            (31, 1), ((-66) & 0xffffffff, 1), ((-5) & 0xffffffff, 1), (105, 1))):
        image = bytearray((0x0d + 17 * i + k) & 0xff for i in range(144))
        if k == 4:
            image[8 + 75], image[8 + 76] = 0, 0      # 1 ppm: offset 0, so nothing changes ("ok")
        crc = image[8 + 127]
        rets_crc = ([crc] if k == 4 else [crc, 0x5a]) if crc_ok else [crc ^ 1]
        yield case((ppm, 0x3f000 + 0x1000 * k), [
            *ctx["phy_base"], *rets(w52, k),
            *phy_hooks.writes(arena, [
                (phy_hooks.FILL, "read_flash_init_para", phy_hooks.fill_values(image[:64]), phy_hooks.snap_spec(1, 64, 0)),
                (phy_hooks.FILL, "read_flash_init_para", phy_hooks.fill_values(image[64:128]), phy_hooks.snap_spec(1, 64, 64)),
                (phy_hooks.FILL, "read_flash_init_para", phy_hooks.fill_values(image[128:]), phy_hooks.snap_spec(1, 16, 128)),
                (phy_hooks.RET, "esp_crc8", rets_crc)], w52.CALLBACKS)])
