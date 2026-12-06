/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *vflash_mem;
extern void **r_osi_funcs_p;

uint32_t r_flash_env_deinit(void)
{
    void *mem = vflash_mem;
    uint32_t result = 0;

    if (mem != 0) {
        typedef uint32_t (*deinit_callback_t)(void *);
        deinit_callback_t callback = (deinit_callback_t)r_osi_funcs_p[31];
        result = callback(mem);
    }

    vflash_mem = 0;
    return result;
}
