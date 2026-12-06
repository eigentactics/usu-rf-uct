# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""get_rx_buffer(mode, key): the RF-test packet receive loop.  It arms RX (0x60033084 bit
30), polls until hardware clears bit 30 (a frame), printing "rx_num=" with ",fail" every
time the MAC timer 0x60035000 has advanced more than 1000000 us since the last report,
then decodes the frame's RX control record (get_rxctrl_addr: rssi byte, rate and length
from word 0 or, for HT/extended frames (bits 14/15), word 4; the frequency through
g_phyFuns[55]; SA/DA/FC/sequence words at 48..68) and prints it, filtered by the source
(mode 1) or a destination key (mode 2) once more than ten reports have passed, until
GetStopCmd() returns 0.  It restores 0x60033084/0x60033080 and returns the last print.

The generic cases passed buffer addresses as mode and key, left the record all zeros, and
the registers on wave52's generic read sequence, so the decode, the filters, the report
timing and the counters were never compared.

These cases use:
- TICK on the MAC timer: steps of 1000001 (a report on every poll), 1000000 (exactly the
  limit, so every second poll reports) and 400000 us per read;
- MMIO on 0x60033084: the saved word and the read-modify-write reads keep the
  configuration bits (and set bits 29..31, which the body masks), then bit 30 reads as
  set (still waiting) for `busy` polls and clears (frame received) from then on;
- RET sequences for GetStopCmd (1 = keep going, 0 = stop, either during a poll or after
  a frame), get_rxctrl_addr (one record per frame) and per-frame frequency returns;
- three RX control records as the MAC writes them: a legacy one (rate bits 8..12, length
  16..27, with neighbouring bits set so a wrong mask shows), two extended ones (bit 15 or
  both 14 and 15) with rate and length in word 4, distinct SA/DA/FC/sequence bytes.
Keys are the byte-swapped source (mode 1) or the DA-derived key of one record (mode 2),
so the filters pass some frames and reject others."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

RXC = 0x60033084
TIMER = 0x60035000
CFG = 0x8c0f1234  # 0x60033084 configuration bits (bits 29, 30 clear)


def record(word0, word4, freq_arg, fc, da0, w56, w60, seq):
    out = bytearray(0x48)
    struct.pack_into("<II", out, 0, word0, word4)
    struct.pack_into("<I", out, 16, freq_arg)
    struct.pack_into("<IIIII", out, 48, fc, da0, w56, w60, 0x5a5a5a5a)
    struct.pack_into("<I", out, 68, seq)
    return bytes(out)


RECORDS = (
    # legacy: rssi -45, rate 0x0b (bit 13 set too), length 0x3a7, bits 28..31 set
    record(0xf3a72bd3, 0x77665544, 0x1234, 0x88012c00, 0xd4c3b2a1, 0x66550f1e, 0x44332311, 0xabc12345),
    # extended (bit 15): rate 0x20 + 0x15, length 0x1235 from word 4
    record(0x00018a9c, 0xa5123595, 0x0b0a, 0x08024000, 0x13579bdf, 0x2468ace0, 0x10203040, 0x00500001),
    # extended (bits 14, 15): rate 0x30 + 0x7f, length 0xfedc
    record(0x7f00c07f, 0x01fedcff, 0xffff, 0xc4000000, 0x01020304, 0x77880507, 0x0a0b0c0e, 0xfff00000),
)


def sa_key(rec):
    w60 = struct.unpack_from("<I", rec, 60)[0]
    return int.from_bytes(w60.to_bytes(4, "little"), "big")


def da_key(rec):
    w56, w60 = struct.unpack_from("<II", rec, 56)
    return ((w56 & 0x00ff0000) << 8) | ((w56 & 0xff000000) >> 8) | ((w60 & 0xff) << 8)


def record_writes(bufs):
    return [(bufs[2 + i], rec) for i, rec in enumerate(RECORDS)]


def rxctrl_values(bufs, order):
    return [bufs[2 + i] for i in order]


ROWS = (
    # mode, key (record index, "sa"/"da" or a raw value), timer step, busy polls,
    # GetStopCmd results, record order, frequencies
    (1, (0, "sa"), 1000001, 12, [1] * 12 + [1, 1, 0], (0, 1, 2), [5, -3, 7]),
    (2, (2, "da"), 1000001, 12, [1] * 12 + [1, 1, 0], (1, 2, 0), [-1, 9, 2]),
    (0, (1, "sa"), 1000000, 6, [1] * 6 + [1, 1, 0], (1, 0, 2), [3, 4, 5]),
    (3, 0x12345678, 400000, 5, [1, 1, 1, 0], (2,), [-7]),
    (1, 0x0badf00d, 1000001, 12, [1] * 12 + [1, 0], (2, 0), [1, 2]),
    (2, (0, "da"), 1000001, 12, [1] * 12 + [1, 1, 0], (0, 1, 2), [6, 6, 6]),
    # exactly eleven reports (timeouts 0..10): the filter must not apply yet
    (1, 0x0badf00d, 1000001, 11, [1] * 11 + [1, 0], (0, 1), [2, 4]),
)


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k, (mode, key, step, busy, stops, order, freqs) in enumerate(ROWS):
        if isinstance(key, tuple):
            key = (sa_key if key[1] == "sa" else da_key)(RECORDS[key[0]])
        rxc = [CFG | 0x20000000, CFG | 0xe0000000, CFG | 0x80000000] + [CFG | 0x40000000] * busy + [CFG]
        args, memory = case((mode, key), [
            *ctx["phy_base"], *rets(w52, k & 1), *record_writes(bufs),
            *phy_hooks.writes(arena, [
                (phy_hooks.MMIO, RXC, rxc[:16]),
                (phy_hooks.TICK, TIMER, phy_hooks.tick(0x00f00000 + 0x1111 * k, step)),
                (phy_hooks.RET, "GetStopCmd", stops),
                (phy_hooks.RET, "get_rxctrl_addr", rxctrl_values(bufs, order)),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.ret_by_cb = {"phyfun_slot_220": [f & 0xffffffff for f in freqs]}
        yield args, memory
