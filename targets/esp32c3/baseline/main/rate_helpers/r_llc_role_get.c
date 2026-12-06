/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t llc_env[];

typedef void *(*platform_get_fn)(void *, void *);
typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

uint32_t r_llc_role_get(void *link_arg, void *role_out)
{
    uintptr_t link = (uintptr_t)link_arg;
    platform_get_fn platform_get = (platform_get_fn)r_plf_funcs_p[14];
    const volatile uint8_t *config = platform_get(link_arg, role_out);

    if (link >= config[13])
        return 2;

    uint32_t env_addr =
        *(const volatile alias_u32 *)(llc_env + (link << 2));
    if (env_addr == 0)
        return 2;

    const volatile uint8_t *env = (const volatile uint8_t *)(uintptr_t)env_addr;
    if ((env[68] & 3u) == 3u)
        return 2;

    if ((*(const volatile alias_u16 *)(env + 66) & 1u) == 0)
        return 2;

    *(uint8_t *)role_out = 0;
    return 0;
}
