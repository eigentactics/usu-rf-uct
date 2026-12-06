/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_osi_funcs_p;
extern uint8_t lld_per_adv_env[];

typedef void (*osi_hook_t)(void);
typedef uint32_t env_word_t __attribute__((__may_alias__));

uint32_t r_lld_per_adv_init_info_get(uint32_t index, uint32_t out0,
                                    uint32_t out1, uint32_t out2)
{
    ((osi_hook_t)r_osi_funcs_p[5])();

    uintptr_t slot = (uintptr_t)lld_per_adv_env + (index << 2);
    uintptr_t env = *(const volatile env_word_t *)slot;
    uint32_t status = 12;

    if (env != 0) {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;

        copy((void *)(uintptr_t)out0, (const void *)(env + 40u), 4);
        copy((void *)(uintptr_t)out1, (const void *)(env + 44u), 3);
        copy((void *)(uintptr_t)out2, (const void *)(env + 47u), 5);
        status = 0;
    }

    ((osi_hook_t)r_osi_funcs_p[6])();
    return status;
}
