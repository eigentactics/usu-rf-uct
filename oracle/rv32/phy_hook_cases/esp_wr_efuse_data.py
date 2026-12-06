# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_wr_efuse_data(verbose): packs RF calibration bytes from phy_param into a 32-byte
eFuse write block (flags byte phy_param[516]: low nibble 1 adds the MAC/version bytes
517..525 and 344..352, high nibble 1 adds 377..380 and 526..527), writes it to the eFuse
program registers 0x60008800.., reads back 0x6000895c.. and reports pass or fail.

librftest's phy_param copy lies outside the case arena, so it was all zero in every case:
the flags byte selected neither block.  These cases set phy_param through an overlay
(targets.CaseMemory) with each flags combination and distinct calibration bytes, and set
the MMIO seed so the read-back words are not zero.

Those read-back words came from wave52's generic read sequence and never equalled the
written block, so every case took the "fail" exit and the comparison loop (its bounds,
its start index, the byte extraction of each read-back word) was never tested.  The
cases after them (MMIO = True) give the eight read-back registers 0x6000895c.. MMIO
entries holding what the eFuse controller returns after a good program: the written
block exactly (pass), and the block with one programmed byte read back wrong (byte 0,
byte 13, byte 22 or byte 31; a bit that failed to burn reads 0, a stuck bit reads 1), as
a marginal eFuse does."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory
import phy_hooks

MMIO = True
READBACK = 0x6000895c


def wr_block(param):
    """The 32-byte block esp_wr_efuse_data writes for `param` (phy_param bytes)."""
    wr = bytearray(32)
    flags = param[516]
    wr[0] = flags
    if flags & 0x0f == 1:
        wr[1] = param[517]
        wr[2:8] = param[518:524]
        wr[12:14] = param[524:526]
        wr[16:25] = param[344:353]
    if flags & 0xf0 == 0x10:
        wr[8] = param[380]
        wr[9] = param[377]
        wr[10:12] = param[378:380]
        wr[14:16] = param[526:528]
    return bytes(wr)


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    pp = ctx["phy_param"]
    for k, flags in enumerate((0x01, 0x10, 0x11, 0x21, 0x12, 0x00, 0xf1)):
        param = bytearray((0x20 + 5 * i + k) & 0xff for i in range(844))
        param[516] = flags
        for verbose in (0, 1):
            args, memory = case((verbose,), [*ctx["phy_base"], *rets(w52, k),
                                             (arena + 0x890, struct.pack("<I", 0x01234567 * (k + 1) & 0xffffffff))])
            memory = CaseMemory(memory)
            memory.overlay = ((pp, bytes(param)),)
            yield args, memory

    # Read-back cases: (flags, wrong byte or None, xor mask, verbose)
    for k, (flags, bad, mask, verbose) in enumerate((
            (0x11, None, 0, 1), (0x11, None, 0, 0), (0x01, None, 0, 0), (0x10, None, 0, 1),
            (0x11, 0, 0x01, 0), (0x11, 31, 0x80, 0), (0x11, 13, 0x10, 0), (0x11, 22, 0x04, 1),
            (0x21, None, 0, 0))):
        param = bytearray((0x91 + 7 * i + 3 * k) & 0xff for i in range(844))
        param[516] = flags
        rd = bytearray(wr_block(param))
        if bad is not None:
            rd[bad] ^= mask
        words = struct.unpack("<8I", bytes(rd))
        args, memory = case((verbose,), [
            *ctx["phy_base"], *rets(w52, k),
            *phy_hooks.writes(arena, [(phy_hooks.MMIO, READBACK + 4 * i, [w]) for i, w in enumerate(words)],
                              w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((pp, bytes(param)),)
        yield args, memory
