# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wifitxout_func(words, argc): the "wifitxout" console command: channel = words[0],
rate = words[1] and, with three or more words, a signed backoff byte words[2]; it
enables TX power tracking, tunes the channel (HT40 when tx_cbw40m_en), picks the
continuous-TX bias (channel 14 also patches 0x6001c400 bits 13..14 around the burst),
removes the 4.8 GHz spur, applies the backoff and sends a 4095-byte packet with the
guard-interval flag from short_gi_enable.  The generic cases' word buffer was zero and
argc was 0..3, so channel 14, the rate, the backoff and the GI bit never varied.  These
cases pass channels 1, 6, 13 and 14, OFDM/HT rate codes, backoffs of -8..+12 (signed
dB*4) with argc 2 and 3, short_gi_enable and tx_cbw40m_en set or clear, and phy_param
byte 0x31e (the bias-table choice) zero and non-zero through an overlay."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    lay = {k: arena + v[1] for k, v in w52.LAYOUT.items()}
    for k, (chan, rate, backoff, argc, gi, ht40, p31e) in enumerate((
            (1, 0x0b, 0, 2, 0, 0, 0), (6, 0x17, 12, 3, 1, 0, 1), (14, 0x1b, 0xf8, 3, 0, 1, 0),
            (13, 0x10, 4, 3, 1, 1, 5), (14, 0x03, 0x80, 2, 1, 0, 2))):
        param = bytearray((0x35 + 7 * i + k) & 0xff for i in range(844))
        param[0x31e] = p31e
        args, memory = case((bufs[0], argc), [
            *ctx["phy_base"], *rets(w52, k),
            (bufs[0], struct.pack("<3I", chan, rate, backoff | 0x1200)),
            (lay["short_gi_enable"], struct.pack("<I", gi)), (lay["tx_cbw40m_en"], bytes((ht40,))),
            (arena + 0x890, struct.pack("<I", 0x00006000 if k & 1 else 0xffff9fff))])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], bytes(param)),)
        yield args, memory
