# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_wr_cal_data(flash_addr): builds the RF calibration record in a 2 KiB stack
buffer (station MAC from eFuse at bytes 4..9, then rf_cal_data_backup and
phy_rfcal_data_check), erases the flash sector flash_addr >> 12 and writes the 2048
bytes at flash_addr, then prints "write rf_cal_data done".

Two gaps: read_macaddr_from_otp never wrote its buffer, and the record reaches its
callees only as "SP", so the MAC copy (loop bound, byte offsets) was never compared;
and the generic flash_addr values 0..3 give sector 0 under any shift.  A FILL entry
writes a real MAC (six distinct bytes, Espressif OUIs) into the reader's buffer; SNAP
entries record bytes 4..9 of the record as rf_cal_data_backup, phy_rfcal_data_check
and esp_rom_spiflash_write receive it.  flash_addr takes sector-aligned partition
offsets as the RF test tool passes them (0xf000, the 4 MiB part's last sectors
0x3fe000, 0x3ff000) and one unaligned offset, kept out of 0x10000..0x1ffff (the call
record shows that range as "RODATA")."""
import phy_hooks
from phy_hook_cases import rets

MACS = (
    bytes([0x24, 0x0a, 0xc4, 0x5e, 0x91, 0x3b]),
    bytes([0x7c, 0xdf, 0xa1, 0x02, 0xe8, 0x6d]),
    bytes([0xa0, 0x76, 0x4e, 0xb7, 0x19, 0xf4]),
    bytes([0x84, 0xf7, 0x03, 0xc6, 0x2a, 0x58]),
)
ADDRS = (0xf000, 0x3fe000, 0x3ff000, 0x2d0a40)


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (mac, addr) in enumerate(zip(MACS, ADDRS)):
        yield case((addr,), [
            *ctx["phy_base"], *rets(w52, k & 1),
            *phy_hooks.writes(arena, [
                (phy_hooks.FILL, "read_macaddr_from_otp", phy_hooks.fill_values(mac),
                 phy_hooks.snap_spec(0, 6)),
                (phy_hooks.SNAP, "rf_cal_data_backup", [0], phy_hooks.snap_spec(0, 6, 4)),
                (phy_hooks.SNAP, "phy_rfcal_data_check", [0], phy_hooks.snap_spec(1, 6, 4)),
                (phy_hooks.SNAP, "esp_rom_spiflash_write", [0], phy_hooks.snap_spec(1, 6, 4)),
            ], w52.CALLBACKS)])
