/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_osi_funcs_p;
extern uint8_t lld_per_adv_env[];

typedef void (*osi_callback_t)(void);
typedef uint32_t u32_alias_t __attribute__((__may_alias__));
typedef uint16_t u16_alias_t __attribute__((__may_alias__));

uint32_t r_lld_per_adv_sync_info_get(uint32_t index, void *out_word,
                                    void *out_counter, uint32_t out_map)
{
    ((osi_callback_t)r_osi_funcs_p[5])();

    uintptr_t slot = (uintptr_t)lld_per_adv_env + (index << 2);
    uintptr_t env = *(const volatile u32_alias_t *)slot;
    uint32_t status = 12;

    if (env != 0) {
        *(volatile u32_alias_t *)out_word =
            *(const volatile u32_alias_t *)(env + 4);
        *(volatile u16_alias_t *)out_counter =
            *(const volatile u16_alias_t *)(env + 76);

        uintptr_t map_offset = 47;
        if (*(const volatile uint8_t *)(env + 61) != 0) {
            uint16_t counter = *(const volatile u16_alias_t *)(env + 76);
            uint16_t instant = *(const volatile u16_alias_t *)(env + 58);
            if (counter == instant)
                map_offset = 52;
        }

        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy((void *)(uintptr_t)out_map, (const void *)(env + map_offset), 5);
        status = 0;
    }

    ((osi_callback_t)r_osi_funcs_p[6])();
    return status;
}
