/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t lld_sync_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

uint32_t r_lld_sync_init(void *arg)
{
    uintptr_t mode = (uintptr_t)arg;

    if (mode == 2u) {
        typedef const uint8_t *(*config_fn)(void *);
        typedef void (*cleanup_fn)(void *);

        config_fn get_config = (config_fn)(uintptr_t)r_plf_funcs_p[14];
        const uint8_t *config = get_config(arg);
        int index = (int)(((uint32_t)config[13] - 1u) & 0xffu);

        /* The initial index is the signed low byte of config[13] - 1. */
        if (index >= 128)
            index -= 256;

        for (; index >= 0; --index) {
            const uint8_t *slot = lld_sync_env + 4u * (unsigned)index;
            uint32_t entry = (uint32_t)slot[0]
                           | ((uint32_t)slot[1] << 8)
                           | ((uint32_t)slot[2] << 16)
                           | ((uint32_t)slot[3] << 24);

            if (entry != 0u) {
                cleanup_fn cleanup =
                    (cleanup_fn)(uintptr_t)r_modules_funcs_p[68];
                cleanup((void *)(uintptr_t)entry);
            }
        }
    } else if (mode != 1u) {
        return (uint32_t)mode;
    }

    /* Keep the external call and propagate its return value. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    return (uint32_t)(uintptr_t)clear(lld_sync_env, 0, 40);
}
