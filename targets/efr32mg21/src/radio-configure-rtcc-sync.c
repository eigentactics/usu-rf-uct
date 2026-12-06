/*
 * Reconstructed EFR32xG21 RAIL RTCC synchronization setup.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

struct sync_state {
    volatile uint32_t clock_scale;
    volatile uint32_t timer_scale;
    uint32_t reserved[2];
    volatile uint8_t unit;
    volatile uint8_t channel;
};

extern struct sync_state sli_rail_b1a34801bf30cc1514fb2857dcf77060;
extern const volatile uint32_t sli_rail_77815a23ee974b1b058991f6802f3a27;
extern uint32_t sli_rail_71aca977b0b0dada253660a43297fafa(void);
extern void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t condition, uint32_t file, uint32_t line);

uint32_t sli_rail_b0d09aa0d08a9ecba14eb758811c09b4(uint8_t unit, uint8_t channel)
{
    if (unit == 0xff) {
        unit = 7;
    }
    if (channel == 0xff) {
        channel = 0;
    }
    if (unit > 11 || channel > 2) {
        return 33;
    }

    struct sync_state *state = &sli_rail_b1a34801bf30cc1514fb2857dcf77060;
    state->channel = channel;
    state->unit = unit;
    REG32(0x50038000u + (unit + 6u) * sizeof(uint32_t)) = 0xc0300u | channel;
    uint64_t clock = sli_rail_77815a23ee974b1b058991f6802f3a27;
    uint32_t rate = sli_rail_71aca977b0b0dada253660a43297fafa();
    state->clock_scale = (uint32_t)(((clock << 31) / rate) >> 23);
    uint32_t period = REG32(0xb801c030) + 256u;
    if (!period) {
        sli_rail_205167ae842e22724c3f35c6430eeddb(0, 43, 428);
        period = 2;
    }
    state->timer_scale = (uint32_t)((UINT64_C(1) << 32) / period);
    return 0;
}
