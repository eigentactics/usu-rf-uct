/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void *p_lld_env;

uint32_t r_lld_ch_map_set(uint32_t map_addr)
{
    void **osi = r_osi_funcs_p;
    ((void (*)(uint32_t))(uintptr_t)osi[5])(map_addr);

    volatile uint8_t *env = p_lld_env;
    const volatile uint8_t *map =
        (const volatile uint8_t *)(uintptr_t)map_addr;
    uint32_t count = 0;

    for (uint32_t channel = 0; channel < 37; ++channel) {
        if ((map[channel >> 3] >> (channel & 7u)) & 1u) {
            env[219u + count] = (uint8_t)channel;
            ++count;
        }
    }

    osi = r_osi_funcs_p;
    env[256] = (uint8_t)count;

    /* The tail call sees the final bit index (36 & 7) in a0. */
    return ((uint32_t (*)(uint32_t))(uintptr_t)osi[6])(36u & 7u);
}
