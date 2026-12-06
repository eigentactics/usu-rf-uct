/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t lld_per_adv_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

uint32_t r_lld_per_adv_init(void *arg)
{
    uintptr_t mode = (uintptr_t)arg;

    if (mode == 2u) {
        typedef const uint8_t *(*config_fn)(void *);
        typedef void (*cleanup_fn)(void *);

        const uint8_t *config = ((config_fn)r_plf_funcs_p[56u / 4u])(arg);
        int i = (uint8_t)((unsigned int)config[13] - 1u);
        if (i >= 128)
            i -= 256;

        for (; i >= 0; --i) {
            const uint8_t *slot = lld_per_adv_env + 4u * (unsigned int)i;
            uint32_t entry = (uint32_t)slot[0]
                           | ((uint32_t)slot[1] << 8)
                           | ((uint32_t)slot[2] << 16)
                           | ((uint32_t)slot[3] << 24);

            if (entry != 0u) {
                cleanup_fn cleanup = (cleanup_fn)r_modules_funcs_p[272u / 4u];
                cleanup((void *)(uintptr_t)entry);
            }
        }
    } else if (mode != 1u) {
        return (uint32_t)mode;
    }

    /* Retain the external call and use its actual return value. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    return (uint32_t)(uintptr_t)clear(lld_per_adv_env, 0, 40u);
}
