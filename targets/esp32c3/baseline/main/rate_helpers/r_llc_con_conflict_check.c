/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_llc_con_conflict_check(void *arg)
{
    typedef void *(*platform_fn)(void *);
    typedef uintptr_t (*ip_fn)(uintptr_t);

    const uint8_t *cfg = ((platform_fn)r_plf_funcs_p[14])(arg);
    uintptr_t index = (uintptr_t)arg;

    if (index < cfg[13]) {
        const uint8_t *slot = llc_env + 4u * index;
        uintptr_t addr = (uintptr_t)slot[0]
                       | ((uintptr_t)slot[1] << 8)
                       | ((uintptr_t)slot[2] << 16)
                       | ((uintptr_t)slot[3] << 24);

        if (addr != 0) {
            const uint8_t *env = (const uint8_t *)addr;

            if ((env[68] & 3u) != 3u && (env[69] & 0x90u) == 0) {
                uintptr_t result = ((ip_fn)r_ip_funcs_p[316])(index);
                return (uint32_t)((ip_fn)r_ip_funcs_p[578])(result);
            }
        }
    }

    return (uint32_t)(uintptr_t)cfg;
}
