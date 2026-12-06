/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* its real alignment (round 12) */
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

/* the retail body returns with a2 still holding the address of the last function it called through the table */
uint32_t txcal_debuge_mode(void)
{
    uint8_t index = phy_param[524];
    uint8_t gain = phy_param[14 + index];
    uint16_t word = *(const uint16_t *)(phy_param + 32 + 2 * index);   /* one 16-bit load, as retail (round 12) */
    uint32_t step;
    void (*last)(void);

    SLOT(0x44, void (*)(uint32_t))(1);
    SLOT(0x1b0, void (*)(void))();
    SLOT(0x1c8, void (*)(uint32_t, uint32_t))(gain, word);
    step = SLOT(0xdc, uint32_t (*)(uint32_t))(word);
    SLOT(0x1cc, void (*)(uint8_t *))(phy_param + 8 * (uint16_t)step + 292);
    last = SLOT(0xe8, void (*)(void));
    last();
    return (uint32_t)last;
}
