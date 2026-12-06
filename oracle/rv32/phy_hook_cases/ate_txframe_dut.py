# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ate_txframe_dut(unused, channel, freq, sweep_power, verbose): the ATE DUT side of the
TX/RX handshake.  It sends a request frame (fill_txdataframe(5, 32, ...)) up to 21 times
until the feedback unit answers with a type-2 frame (rx[21] == 2; its rx[22] word is
the reply token), then sends dut_rx_test_num groups of 16 data frames (power back-off
per group), and for every type-4 answer accumulates the local RSSI (rx byte 0), the
remote RSSI (rx[24]), a frequency offset sample and the per-frame index bit (rx[23]),
then prints per-group averages, bit counts and the MAC timer (0x60035000) deltas.

The generic cases could not get past the request loop: every pointer callee
(ConfAddrGet, fill_txdataframe, get_rxctrl_addr) returned the same arena word, so the
"rx descriptor" was the request frame itself, rx[21] never became 2 and then 4, the
timer was one fixed word, and verbose/sweep_power were always buffer addresses
(non-zero), so the quiet return (fb_count[7]) and the test_pwr_backoff back-off were
never run.

These cases give the request and data frames their own buffers (RET on
fill_txdataframe) and put the RX control descriptor that get_rxctrl_addr returns in an
otherwise unused page of the mapped MMIO window (0x6003f000), so the words the MAC's
RX DMA rewrites per received frame can be given per-read sequences (MMIO entries): the
frame type rx[21] (garbage/other types, then 2 for the request reply, then 4 for data
answers with an occasional other type), the RSSI byte (signed dBm: -40..-90, plus a
strong +5 and the -128 edge), the remote RSSI word (the feedback unit's RSSI + 96, the
offset the body subtracts) and the frame index rx[23], a TICK counting answered
frames (the index of the frame being answered; one case starts at 120 so the indices
pass 128, which the body ignores).  wave52 has eight hook slots, so the four feedback
bit-map words rx[25..28] follow the family's generic read sequence; two cases get a
single answer, so they keep their distinct DMA words (overlay).  The case with no
reply and the one with no data group need no RX entries, so their slots give the TX
power selector 0x6003507c a per-try sequence, get_macaddr a MAC address (FILL) and
0x60033c44 plain register reads (BITS with an empty mask).  The RX config 0x60033080 and
0x60033c44 hold distinct power-on words.  The RX-done bit
30 of 0x60033084 is a BITS entry: the register keeps what the body writes (its
read-modify-writes stay visible) and bit 30 reads clear (frame received) for the first
N reads, set after that (the link drops).  The MAC timer is a TICK (wraps in one case).
tx_data_frame's status (top byte non-zero = TX error) and get_rx_freq_local's offsets
are per-call sequences (ret_by_cb).  dut_rx_test_num is 8 (the arrays' size), 3 and 0
(a negative count is compared unsigned, 2**32 groups: not a terminating input); the noise register 0x6001c018 and the config word hold distinct patterns."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

RX = 0x6003f000
CTRL = 0x60033084
TIMER = 0x60035000
NOISE = 0x6001c018
SELECT = 0x6003507c


def _rssi_words(values):
    return [(v & 0xff) | 0x5a5a00 for v in values]


ROWS = (
    # channel, freq, sweep_power, verbose, groups, ate_length, test_pwr_backoff,
    # ctrl polls with bit 30 clear, timer (start, step), noise reg, select,
    # statuses (request tries then data), types, rssi, remote, index, freq samples
    dict(chan=6, freq=2437, sweep=1, verbose=1, groups=8, length=0x100, backoff=0,
         clear=100000, tick=(0x00012340, 0x35), noise=0x00003a60, select=5,
         status=[0x01000000, 0, 0] + [0x80000000 if i % 11 == 5 else 0 for i in range(128)],
         types=[3, 0, 2, 4, 4, 4, 1, 4, 4, 4, 4, 4, 4, 4, 4, 4],
         rssi=[-42, -60, -90, 5, -128, -71, -55, -48, -66, -80, -45, -50, -52, -58, -61, -64],
         remote=[96 - 40, 96 - 55, 96 - 70, 96 + 3, 96 - 33, 96 - 88, 96 - 47, 96 - 61,
                 96 - 52, 96 - 44, 96 - 39, 96 - 75, 96 - 66, 96 - 58, 96 - 49, 96 - 50],
         index=(40, 1),
         freqs=[-12, 40, 300, -300, 7, -1, 2484, -2484]),
    dict(chan=0x1f3, freq=2412, sweep=0, verbose=0, groups=8, length=0x5dc, backoff=3,
         clear=100000, tick=(0xfffff000, 0x101), noise=0x0000ffe0, select=0xfffffff8,
         status=[0, 0] + [0x02000000 if i % 7 == 0 else 0 for i in range(128)],
         types=[2, 4, 4, 9, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4],
         rssi=[-30, -31, -100, -127, 127, -1, -2, -3, -20, -25, -27, -29, -35, -37, -39, -41],
         remote=[96 + 40, 96 + 31, 255, 0, 96 - 127, 96 - 2, 96 - 3, 96 - 9,
                 96 - 1, 96 - 4, 96 - 5, 96 - 6, 96 - 7, 96 - 8, 96 - 10, 96 - 11],
         index=(0, 1),
         freqs=[5, -5, 1000, -1000, 0, 249]),
    dict(chan=11, freq=2462, sweep=0, verbose=1, groups=3, length=0x40, backoff=0xfffffffe,
         clear=40, tick=(0x7ffffff0, 0x1000), noise=0x00000c40, select=2,
         status=[0, 0x00ffffff, 0x01000000, 0] + [0] * 48,
         types=[2, 4, 3, 1, 0, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
         rssi=[-10, -20, -30, -40, -50, -60, -70, -80, -90, -100, -110, -120, -126, -127, -128, -128],
         remote=[0x60, 0x61, 0x5f, 0x100, 0x1ff, 0x10, 0x20, 0x30,
                 0x40, 0x50, 0x70, 0x80, 0x90, 0xa0, 0xb0, 0xc0],
         index=(7, 1),
         freqs=[11, 22, 33]),
    # The feedback unit never answers with a reply frame: 21 request tries.
    dict(chan=1, freq=2412, sweep=1, verbose=1, groups=8, length=0x100, backoff=1,
         clear=100000, tick=(0x100, 0x7), noise=0x12345678, select=7,
         status=[0] * 21, types=[0, 1, 3, 4, 5, 3, 1, 0, 4, 4, 1, 3, 3, 0, 1, 4],
         rssi=None, remote=None, index=None, freqs=[0],
         # No data phase rewrites the config word, so the last selector stays in it.
         selects=[5, 2, 7, 0, 3, 6, 1, 4, 5, 2, 7, 0, 3, 6, 1, 5],
         mac=bytes.fromhex("24 0a c4 12 34 56 00 00")),
    # Reply received, but no data group (dut_rx_test_num 0).
    dict(chan=13, freq=2472, sweep=1, verbose=1, groups=0, length=0x20, backoff=0,
         clear=100000, tick=(0x55, 0x3), noise=0x00007fe0, select=1,
         status=[0x7f000000, 0], types=[2], rssi=None, remote=None, index=None, freqs=[0],
         selects=[6, 1], mac=bytes.fromhex("30 ae a4 ff 00 81 00 00")),
    # Frame indices from 120 on: the answers after the eighth carry 128.. (ignored).
    dict(chan=3, freq=2422, sweep=1, verbose=1, groups=8, length=0x80, backoff=0,
         clear=100000, tick=(0x2000, 0x11), noise=0x00001000, select=3,
         status=[0x00ffffff] + [0x04000000 if i % 3 == 1 else 0 for i in range(128)],
         types=[2, 4, 4, 4, 6, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4],
         rssi=[-44, -46, -48, -50, -52, -54, -56, -58, -60, -62, -64, -66, -68, -70, -72, -74],
         remote=[96 - 44, 96 - 46, 96 - 48, 96 - 50, 96 - 52, 96 - 54, 96 - 56, 96 - 58,
                 96 - 60, 96 - 62, 96 - 64, 96 - 66, 96 - 68, 96 - 70, 96 - 72, 96 - 74],
         index=(120, 1), freqs=[-3, 9, -27, 81, -243, 729, 17, -17]),
    # A single data answer (frame index 8), so the feedback bit maps keep their
    # distinct DMA words; quiet (returns fb_count[7]) and printing.
    dict(chan=7, freq=2442, sweep=1, verbose=0, groups=1, length=0x100, backoff=0,
         clear=100000, tick=(0x9000, 0x21), noise=0x00000c40, select=6,
         status=[0, 0] + [0] * 16, types=[2, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
         rssi=[-33], remote=[96 - 20], index=(8, 1), freqs=[13]),
    dict(chan=7, freq=2442, sweep=1, verbose=1, groups=1, length=0x100, backoff=0,
         clear=100000, tick=(0x9000, 0x21), noise=0x00000c40, select=6,
         status=[0, 0] + [0] * 16, types=[2, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
         rssi=[-33], remote=[96 - 20], index=(8, 1), freqs=[13]),
)


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    lay = w52.LAYOUT
    for k, r in enumerate(ROWS):
        hooks = [
            (phy_hooks.RET, "fill_txdataframe", [bufs[2], bufs[3]]),
            (phy_hooks.RET, "get_rxctrl_addr", [RX]),
            (phy_hooks.BITS, CTRL, [r["clear"], 0x40000000]),
            (phy_hooks.TICK, TIMER, phy_hooks.tick(*r["tick"])),
            (phy_hooks.MMIO, RX + 84, r["types"]),
        ]
        if r["rssi"] is not None:
            hooks += [(phy_hooks.MMIO, RX + 0, _rssi_words(r["rssi"])),
                      (phy_hooks.MMIO, RX + 96, r["remote"]),
                      (phy_hooks.TICK, RX + 92, phy_hooks.tick(*r["index"]))]
        else:
            # No data answers: the slots go to the TX power selector (per try) and
            # the station MAC address get_macaddr reads from eFuse.
            hooks += [(phy_hooks.MMIO, SELECT, r["selects"]),
                      (phy_hooks.FILL, "get_macaddr", phy_hooks.fill_values(r["mac"]), phy_hooks.snap_spec(0, 8)),
                      # 0x60033c44 as a plain register (keeps what was written: BITS with
                      # no bits), not the generic sequence's all-ones second read.
                      (phy_hooks.BITS, 0x60033c44, [0, 0])]
        args, memory = case((0, r["chan"], r["freq"], r["sweep"], r["verbose"]), [
            *ctx["phy_base"], *rets(w52, k & 1),
            (arena + lay["dut_rx_test_num"][1], struct.pack("<H", r["groups"])),
            (arena + lay["ate_length"][1], struct.pack("<I", r["length"])),
            (arena + lay["test_pwr_backoff"][1], struct.pack("<I", r["backoff"] & 0xffffffff)),
            (arena + 0x2f80, struct.pack("<I", 0x9e3779b9 ^ (k * 0x01010101))),
            *phy_hooks.writes(arena, hooks, w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = (
            (CTRL, struct.pack("<I", 0x9f00a5c3 ^ (k << 4) ^ (k & 1))),
            (0x60033080, struct.pack("<I", (0xffffffff, 0x5a5a5a5a, 0x10000001)[k % 3])),
            (0x60033c44, struct.pack("<I", (0xffffffff, 0x12345678, 0x00ff00ff)[k % 3])),
            (NOISE, struct.pack("<I", r["noise"])),
            (SELECT, struct.pack("<I", r["select"] & 0xffffffff)),
            # The rest of the descriptor (rx[22] reply token, rx[25..28] feedback bit
            # maps) as the DMA left it; later reads follow wave52's generic sequence.
            (RX + 88, struct.pack("<I", 0x13572468 + k)),
            (RX + 100, struct.pack("<4I", 0x0000ffff, 0xa5a50f0f, 0x80000001, 0x7fff0000 ^ k)),
        )
        # One offset per answered frame, cycling, so the four samples kept are distinct.
        freqs = [r["freqs"][(i * 5) % len(r["freqs"])] + i for i in range(160)]
        memory.ret_by_cb = {"tx_data_frame": r["status"], "get_rx_freq_local": [v & 0xffffffff for v in freqs]}
        yield args, memory
