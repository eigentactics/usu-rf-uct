# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""init_param_read(): reads 128 bytes of RF init parameters from flash 0x60000 into a
stack array (spi_flash_read(0x60000, buf, 128)); when its first 16 bytes are all 0x5a
(the "valid" marker the flash tool writes) it copies bytes 16..19, 20..21, 22..41, 42 and
43 into init_param_default (offsets 44, 48, 61..80, 105, 106) and returns 1, else 0.
The spi_flash_read stub never wrote the array, so it held the harness's stack fill and
the marker test always failed: no copy was ever compared.  FILL entries write the 128
flash bytes the read returns: the marker (complete, one byte off at each end, and
absent) followed by distinct parameter bytes."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    body = bytes((0x30 + 7 * i) & 0xff for i in range(112))
    for k, marker in enumerate((b"\x5a" * 16, b"\x5b" + b"\x5a" * 15, b"\x5a" * 15 + b"\x00",
                                bytes(16), b"\x5a" * 8 + b"\xa5" + b"\x5a" * 7, b"\x5a" * 16)):
        flash = marker + bytes((b + 11 * k) & 0xff for b in body)
        if k == 5:
            flash = flash[:16] + b"\x5a" + flash[17:]   # a 17th marker byte: only 16 are tested
        yield case((), [*ctx["phy_base"], *rets(w52, k),
                        *phy_hooks.writes(arena, [
                            (phy_hooks.FILL, "spi_flash_read", phy_hooks.fill_values(flash[:64]),
                             phy_hooks.snap_spec(1, 64, 0)),
                            (phy_hooks.FILL, "spi_flash_read", phy_hooks.fill_values(flash[64:]),
                             phy_hooks.snap_spec(1, 64, 64))], w52.CALLBACKS)])
