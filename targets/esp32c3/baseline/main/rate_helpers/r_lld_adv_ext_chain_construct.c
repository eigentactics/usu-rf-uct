/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_ip_funcs_p;
extern void *sdk_cfg_priv_opts;

typedef uint16_t adv_u16 __attribute__((__may_alias__));
typedef uint32_t adv_u32 __attribute__((__may_alias__));
typedef uint32_t (*adv_ip_fn)(uint32_t);

/* The halfword is relative to the symbol, not to its pointer value. */
extern uint8_t adv_cfg_bytes[] __asm__("sdk_cfg_priv_opts");

uint32_t r_lld_adv_ext_chain_construct(uint32_t handle)
{
    volatile adv_u32 *const env_slot =
        (volatile adv_u32 *)(lld_adv_env + (handle << 2));
    volatile uint8_t *const env =
        (volatile uint8_t *)(uintptr_t)*env_slot;
    adv_ip_fn const initial = (adv_ip_fn)r_ip_funcs_p[560 / 4];
    const uint8_t flags = env[116];

    env[145] = (uint8_t)initial(handle);
    *(volatile adv_u16 *)(env + 122) = 0;
    *(volatile adv_u16 *)(env + 124) = 0;
    *(volatile adv_u32 *)(env + 108) = 0;

    unsigned int slot;
    if ((flags & 3u) == 0)
        slot = 1900 / 4;
    else if (flags & 1u)
        slot = 1904 / 4;
    else
        slot = 1908 / 4;

    const uint32_t result = ((adv_ip_fn)r_ip_funcs_p[slot])(handle);

    /* Reload the destination after the call, but use the original environment for the duration. */
    volatile uint8_t *const dest =
        (volatile uint8_t *)(uintptr_t)*env_slot;
    const uint32_t duration = *(volatile adv_u32 *)(env + 108);
    const uint16_t base = *(const volatile adv_u16 *)(adv_cfg_bytes + 50);
    *(volatile adv_u32 *)(dest + 16) = (duration << 1) + base;

    return result;
}
