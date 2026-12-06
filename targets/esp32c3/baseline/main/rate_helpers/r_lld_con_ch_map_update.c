/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

/* Use the external symbol without allowing builtin memcpy expansion. */
extern void *copy_channel_map(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uint16_t instant_word_t __attribute__((__may_alias__));
typedef void (*osi_hook_t)(void);
typedef void (*assert_hook_t)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_con_ch_map_update(uint32_t link_id, uint32_t channel_map,
                                 uint32_t instant)
{
    uint32_t status = 12;

    ((osi_hook_t)r_osi_funcs_p[5])();

    uint32_t offset = link_id << 2;
    uint32_t env_addr =
        *(const env_word_t *)((uintptr_t)lld_con_env + offset);

    if (env_addr != 0) {
        uint8_t *env = (uint8_t *)(uintptr_t)env_addr;
        uint8_t pending = *(volatile uint8_t *)(env + 70);

        if (pending == 0) {
            *(volatile uint8_t *)(env + 70) = 2;
            *(volatile instant_word_t *)(env + 68) = (uint16_t)instant;
            copy_channel_map(env + 52, (const void *)(uintptr_t)channel_map, 5);
            status = 0;
        } else {
            /* The string referenced by .LC0 was not supplied. */
            ((assert_hook_t)r_plf_funcs_p[3])(pending, 0, "lld_con.c", 0x10ba);
        }
    }

    ((osi_hook_t)r_osi_funcs_p[6])();
    return status;
}
