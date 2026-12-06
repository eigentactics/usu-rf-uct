/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;
extern uint8_t flash_env[];
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*flash_write_byte_fn)(uint32_t, uint8_t);

uint32_t r_flash_identify(uint32_t result_addr)
{
    const uintptr_t cfg_addr = (uintptr_t)&sdk_cfg_priv_opts;
    volatile alias_u32 *const flash_base =
        (volatile alias_u32 *)(void *)flash_env;
    static const uint8_t id[4] = {0x34, 0x12, 0xff, 0xff};

    if (*(const volatile uint8_t *)(cfg_addr + 9u) == 0)
        return 31u;

    for (uint32_t i = 0; i < 4u; ++i) {
        flash_write_byte_fn write_byte =
            (flash_write_byte_fn)r_plf_funcs_p[29];
        write_byte(*flash_base + i, id[i]);
    }

    ((volatile uint8_t *)flash_env)[8] = 4u;
    *(volatile alias_u32 *)(void *)(flash_env + 4) = 0x800u;
    *(volatile uint8_t *)(uintptr_t)result_addr = 4u;
    return 0u;
}
