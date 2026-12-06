/*
 * Reconstructed EFR32xG21 RAIL timer interval conversion to clock cycles.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define CLOCK_CONTROL (*(const volatile uint32_t *)UINT32_C(0xb800c020))

extern uint32_t sli_rail_c7980f557a73b849d1407fee61157f91(void);
extern uint32_t sli_rail_5f12b34062831b04c973e29e5af1c3e1(void);
extern void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t condition, uint32_t file, uint32_t line);

uint64_t sli_rail_7d3a1869e513ae489062baee556a687c(uint32_t interval)
{
    if (!(CLOCK_CONTROL & (1u << 15))) {
        return (uint64_t)sli_rail_5f12b34062831b04c973e29e5af1c3e1() * interval;
    }
    uint32_t frequency = sli_rail_c7980f557a73b849d1407fee61157f91();
    uint32_t control = CLOCK_CONTROL;
    uint32_t denominator = (control >> 21) & 31u;
    if (!denominator) {
        sli_rail_205167ae842e22724c3f35c6430eeddb(0, 43, 1114);
        denominator = 1;
    }
    uint32_t divisor = ((control >> 16) & 31u) * 64u / denominator + (control >> 26) * 64u;
    if (!divisor) {
        sli_rail_205167ae842e22724c3f35c6430eeddb(0, 43, 1119);
        divisor = 1;
    }
    return (uint64_t)frequency * interval / divisor;
}
