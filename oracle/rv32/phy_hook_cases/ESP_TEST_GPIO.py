# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ESP_TEST_GPIO(settings, results): the GPIO loop-back test.  It prints the banner,
saves the 20 IO-mux words at 0x60009004.. into ini_gpio_val, applies a 2-bit mode per
pin from settings[pin / 16] (0: output disable through gpio_output_set, 1: input,
2/3: drive 0/1 through dig_gpio_out), then samples GPIO 0..21: each input pin's field
in results[word] becomes 2 | level (dig_gpio_in), and it returns the packed word as it
was before the last OR.

The generic cases had one mux seed for every register, settings words with few input
fields, and dig_gpio_in returning one constant, so the save loop's bounds, the field
shifts and the 21-pin bound were not compared.  An overlay gives each mux word its
own value (as each pin's IO_MUX register holds its own function/drive bits), the
settings words mix all four modes over every pin (pins 16..21 in settings[1] fields
0..5, with fields 6..15 set too, which the sampler must skip), and a RET sequence
gives dig_gpio_in per-pin levels 0 and 1."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MUX = 0x60009004

ROWS = (
    (0x55555555, 0x55555555, [1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 0, 1, 0, 1]),
    (0xe4e4e4e4, 0x1b1b1b1b, [0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 1, 0, 0, 1, 1]),
    (0x41104110, 0xfff55555, [1, 1, 0, 1, 0, 1, 1, 1, 0, 0, 1, 0, 1, 1, 0, 0]),
    (0x00000000, 0x00000555, [1, 0, 0, 1, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 1, 1]),
    (0xaaaaaaa9, 0x5555555a, [0, 0, 1, 1, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 1, 1]),
)


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k, (s0, s1, levels) in enumerate(ROWS):
        args, memory = case((bufs[0], bufs[1]), [
            *ctx["phy_base"], *rets(w52, k),
            (bufs[0], struct.pack("<II", s0, s1)),
            (bufs[1], struct.pack("<II", 0xdeadbeef, 0x0badcafe)),
            *phy_hooks.writes(arena, [(phy_hooks.RET, "dig_gpio_in", levels)], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((MUX, b"".join(struct.pack("<I", (0x1b00 + 0x91 * i + (k << 20)) ^ (0x5a5a0000 if i & 1 else 0)) for i in range(24))),)
        yield args, memory
