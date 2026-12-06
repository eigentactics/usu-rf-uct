# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""do_rx_poll(arg): the RF-test receive loop.  arg = wanted rate (bits 0..15; bits 4..15
non-zero also select the second RSSI byte at ctrl[21] for frames with word1 bit 7),
detail print (bit 17), sampled error code and RSSI bin base (bits 24..31).  Each pass
polls the RX status register 0x60033c3c: bit 2 = a frame ended (its error code in
0x600330a8 bits 0..7: 0 good, 65 FCS, 128 address, others), bit 3 = a noise reading
(0x6001c06c bits 0..7).  A good frame reads the rate words 0x600330ac/0x600330b0 and
the RSSI byte from get_rxctrl_addr(); a frame at the wanted rate is timed (MAC timer
0x60035000), summed, put into one of 11 RSSI bins and has its frequency offset read.
The loop ends when GetStopCmd() returns 0; then the counts and averages go into
esp_rx_result and are printed.

wave52's generic register sequence (seed, 0xffffffff, 0, counter bytes per address)
gave every case one or two passes with the same register words, so error codes 65/128,
the sampled-error path, the bins, rate matching in mode 0 and HT modes, min/max RSSI
and the per-frame log were barely reached.  These cases give each register a per-read
sequence (phy_hooks MMIO) built from a list of RX events, the timer a TICK (1 MHz MAC
microsecond timer, 137..913 us per read: frames take that long), GetStopCmd a RET
sequence (non-zero until the last pass), get_rxctrl_addr a RET sequence of RX control
buffers (one per frame, as the RX descriptor ring hands out) holding the frame's RSSI
in dBm (-30..-95, signed bytes) at bytes 0 and 21, and get_rx_freq_local per-call
offsets (kHz-scale signed values, ret_by_cb).  short_log_en and rssi_min_max_print are
set in some cases, as rftest commands set them.  The noise reading is the AGC's byte;
the gain register 0x6001c018 holds a 10-bit gain code at bits 5..14 (overlay).

Error codes are the hardware's: 0, 65 (0x41, FCS), 128 (0x80, address), and other
non-zero codes (0x11, 0x42, 0x7f, 0x81, 0xc0); one case samples 0x42 more than four
times so the sampled_errors limit ends that path, with noise readings after the fourth
and fifth samples (the 30 us delay is skipped from then on).  The 500-entry log limit is out of reach (each
sequence holds at most 16 reads)."""
import struct

import phy_hooks
from targets import CaseMemory

MMIO = True

STATUS, ERROR, TIMER, WORD0, WORD1, NOISE, GAIN = (
    0x60033c3c, 0x600330a8, 0x60035000, 0x600330ac, 0x600330b0, 0x6001c06c, 0x6001c018)


def rate_words(mode, rate, wide=False):
    """word0/word1 for a frame: mode 0 = 11b/11g rate code in word0 bits 16..20, else
    HT with MCS in word1 bits 0..3 (word1 bit 7: HT40, the second RSSI byte)."""
    word0 = (mode << 22) | ((rate & 31) << 16) | 0x0000_0a5c
    word1 = (rate & 15) | (0x80 if wide else 0) | 0x0300
    return word0, word1


def build(arg, events):
    """Per-read register sequences for `events`; each event is ('frame', error, mode,
    rate, rssi, wide), ('noise', value) or ('idle',).  Mirrors the retail read order."""
    error_sample = arg >> 24
    status, error, w0, w1, noise, ctrl_rssi = [], [], [], [], [], []
    sampled = 0
    for ev in events:
        if ev[0] == "frame":
            _, err, mode, rate, rssi, wide = ev
            status.append(0x4 | 0x10)
            error.append(0xa500 | err)
            word0, word1 = rate_words(mode, rate, wide)
            if err == 0:
                w0.append(word0); w1.append(word1); ctrl_rssi.append(rssi)
            elif err == 65:
                w0.append(word0); w1.append(word1)
            if err != 0 and err == error_sample and sampled <= 4:
                sampled += 1
                w0 += [0x1111 * sampled, 0x2222 * sampled]
        elif ev[0] == "noise":
            status.append(0x8)
            error.append(0x5a00)
            noise.append(0x7700 | ev[1])
        else:
            status.append(0x10)
            error.append(0)
    return status, error, w0, w1, noise, ctrl_rssi


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    lay = w52.LAYOUT
    F = "frame"
    scenarios = (
        # arg, short_log_en, rssi_min_max_print, gain register, timer step, events
        (0xc0 << 24 | 0x0b, 0, 1, 0x00001f60, 137, [
            ("noise", 0x9c), (F, 0, 0, 11, -63, False), (F, 0, 0, 11, -60, False),
            (F, 65, 0, 11, 0, False), (F, 65, 0, 3, 0, False), (F, 128, 0, 11, 0, False),
            (F, 0, 0, 3, -50, False), ("idle",), (F, 0, 0, 11, -69, False),
            ("noise", 0x80), (F, 0x11, 0, 11, 0, False), (F, 0, 0, 11, -70, False),
            (F, 0, 0, 11, -59, False), (F, 0, 0, 11, -58, False)]),
        (0x42 << 24 | 1 << 17 | 0x37, 0, 0, 0x00007fe0, 521, [
            (F, 0, 2, 7, -40, True), (F, 0x42, 0, 0, 0, False), (F, 0x42, 0, 0, 0, False),
            ("noise", 0x10), (F, 0x42, 0, 0, 0, False), (F, 0x42, 0, 0, 0, False),
            ("noise", 0x11), (F, 0x42, 0, 0, 0, False), ("noise", 0x12),
            (F, 0x42, 0, 0, 0, False), (F, 0, 2, 7, -95, True),
            (F, 65, 2, 7, 0, True), (F, 0, 1, 7, -41, False), (F, 0, 2, 7, -30, False)]),
        (0xbf << 24 | 0x1b, 1, 1, 0x00000020, 913, [
            (F, 0, 0, 0x1b, -80, False), ("noise", 0xff), (F, 0, 0, 0x1b, -75, True),
            (F, 0x80, 0, 0x1b, 0, False), (F, 0xc0, 0, 0, 0, False), (F, 0, 0, 0x1a, -60, False),
            (F, 0, 0, 0x1b, -86, False), (F, 0, 0, 0x1b, -64, False)]),
        (0x0002 | 1 << 17, 0, 1, 0x0000a5a0, 300, [
            ("noise", 0x33), (F, 0, 0, 2, -55, False), (F, 0, 0, 2, -45, False),
            (F, 0, 0, 2, -47, True), (F, 65, 0, 2, 0, False), ("noise", 0x44),
            (F, 0, 0, 2, -61, False)]),
        (0xc0 << 24 | 0x20 | 0x05, 0, 0, 0x00003000, 211, [
            (F, 0, 2, 5, -64, True), (F, 0, 2, 5, -65, False), (F, 0, 2, 5, -66, True),
            (F, 0xc0, 0, 0, 0, False), (F, 65, 2, 5, 0, True), (F, 128, 2, 5, 0, True),
            (F, 0, 2, 5, -59, True), (F, 0, 2, 5, -68, True)]),
        (0x00, 0, 1, 0x00000000, 400, [("idle",), ("noise", 0x01), ("idle",)]),
        (1 << 17 | 0x01, 0, 1, 0x00005550, 250, [
            (F, 0, 0, 1, -52, True), (F, 0x81, 0, 1, 0, False), (F, 0, 0, 1, -57, False),
            (F, 0x7f, 0, 1, 0, False), (F, 0, 0, 1, -49, True), (F, 128, 0, 1, 0, False),
            (F, 0x81, 0, 1, 0, False), (F, 0x7f, 0, 1, 0, False), (F, 0x7f, 0, 1, 0, False)]),
    )
    for k, (arg, short_log, minmax, gain, step, events) in enumerate(scenarios):
        status, error, w0, w1, noise, ctrl_rssi = build(arg, events)
        passes = len(events)
        assert passes <= 15 and len(w0) <= 16 and len(w1) <= 16 and len(noise) <= 16
        # One RX control buffer per good frame: bufs[0..4] at 0x60-byte steps.
        ctrl_bufs = [bufs[i % 5] + 0x60 * (i // 5) for i in range(len(ctrl_rssi))]
        writes = []
        for i, (ptr, rssi) in enumerate(zip(ctrl_bufs, ctrl_rssi)):
            alt = rssi - 3 - (i % 4)  # second antenna/HT40 RSSI byte
            buf = bytearray(0x40)
            buf[0] = rssi & 0xff
            buf[21] = alt & 0xff
            buf[1:21] = bytes((0x30 + i + j) & 0xff for j in range(20))
            writes.append((ptr, bytes(buf)))
        entries = [
            (phy_hooks.MMIO, STATUS, status),
            (phy_hooks.MMIO, ERROR, error),
            (phy_hooks.TICK, TIMER, phy_hooks.tick(0x10000 * (k + 1) + 17 * k, step)),
            (phy_hooks.MMIO, WORD0, w0 or [0]),
            (phy_hooks.MMIO, WORD1, w1 or [0]),
            (phy_hooks.MMIO, NOISE, noise or [0]),
            (phy_hooks.RET, "GetStopCmd", [1] * (passes - 1) + [0]),
            (phy_hooks.RET, "get_rxctrl_addr", ctrl_bufs or [bufs[0]]),
        ]
        args, memory = case((arg,), [
            *ctx["phy_base"], *writes,
            (arena + lay["short_log_en"][1], bytes([short_log])),
            (arena + lay["rssi_min_max_print"][1], bytes([minmax])),
            (arena + lay["esp_rx_valid"][1], b"\x07"),
            *phy_hooks.writes(arena, entries, w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((GAIN, struct.pack("<I", gain)),)
        memory.ret_by_cb = {"get_rx_freq_local": [(-37 + 29 * i - 11 * k) & 0xffffffff for i in range(16)]}
        yield args, memory
