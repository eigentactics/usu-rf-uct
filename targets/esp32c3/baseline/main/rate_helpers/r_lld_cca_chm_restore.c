/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;

typedef uint16_t cca_u16 __attribute__((__may_alias__));
typedef uint32_t cca_u32 __attribute__((__may_alias__));
typedef uint32_t (*cca_clock_fn)(void);

uint32_t r_lld_cca_chm_restore(void)
{
    uint32_t now = ((cca_clock_fn)r_ip_funcs_p[153])();
    uintptr_t env = (uintptr_t)p_lld_cca;
    uintptr_t entry = *(const volatile cca_u32 *)(env + 40u);

    for (uint32_t channel = 0; channel < 40u; ++channel, entry += 12u) {
        uint8_t flags = *(const volatile uint8_t *)entry;

        if ((flags & 4u) != 0u) {
            uint32_t interval = *(const volatile uint8_t *)(env + 37u);
            uint32_t timestamp = *(const volatile cca_u32 *)(entry + 4u);
            uint32_t threshold = *(const volatile cca_u16 *)(env + 18u);
            uint32_t elapsed = (now - timestamp) & UINT32_C(0x0fffffff);

            interval *= 640u;
            threshold *= 2u;
            if (threshold < interval)
                threshold = interval;

            if (elapsed >= threshold) {
                uintptr_t map = *(const volatile cca_u32 *)(env + 28u);
                volatile uint8_t *map_byte =
                    (volatile uint8_t *)(map + (channel >> 3));

                *map_byte = (uint8_t)(*map_byte | (1u << (channel & 7u)));
                *(volatile uint8_t *)entry =
                    (uint8_t)((flags & ~6u) | 1u);
            }
        }
    }

    return now;
}
