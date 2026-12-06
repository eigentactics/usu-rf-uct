/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_lld_cca_chan_sel_1(uint32_t base, uint32_t step,
                             void *event, uint32_t map_addr,
                             uint32_t enabled_count)
{
    uint32_t sum = base + ((uint32_t)(uintptr_t)event + UINT32_C(1)) * step;
    uint32_t rem = (uint32_t)((int32_t)sum % 37);
    uint32_t byte_addr = map_addr + (rem >> 3);
    uint32_t bits = *(const volatile uint8_t *)(uintptr_t)byte_addr;
    uint32_t channel = (uint8_t)rem;

    if ((bits >> (rem & 7u)) & 1u)
        return channel;

    /* RV32 REMU returns the dividend when the divisor is zero. */
    uint32_t index = enabled_count ? channel % enabled_count : channel;
    typedef uint32_t (*remap_fn)(uint32_t, uint32_t);
    return ((remap_fn)r_ip_funcs_p[598])(map_addr, index);
}
