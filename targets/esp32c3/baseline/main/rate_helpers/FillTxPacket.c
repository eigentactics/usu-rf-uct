/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t fill_tx_frame(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t);

/*
 * The original reads eight register arguments and four stack arguments.
 * The supplied seven-argument prototype omits those last five words.
 */
uint32_t FillTxPacket(
    uint32_t p0, uint32_t p1, uint32_t p2, uint32_t p3,
    uint32_t p4, uint32_t p5, uint32_t p6, uint32_t p7,
    uint32_t p8, uint32_t p9, uint32_t p10, uint32_t p11)
{
    uint32_t total = p0 & 0xffffu;
    uint32_t part0 = p1 & 0xffffu;
    uint32_t part1 = p1 >> 16;
    uint32_t part2 = p2 & 0xffffu;
    uint32_t remainder = 0;

    if ((p1 | p2) != 0)
        remainder = total - (part0 + part1 + part2);

    return fill_tx_frame(
        p0 >> 16, p3, total, part0,
        part2, part1, remainder, p4,
        p5 & 0xffu, (p5 >> 8) & 0x3ffffu, (p5 >> 28) & 1u,
        p6, p7, p8, p9, p10, p11);
}
