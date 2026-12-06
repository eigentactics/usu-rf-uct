/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Flash-only body (libbtdm_app_flash.a flash.o). The IRAM build's body
 * (rate_helpers/) writes the identify pattern through r_plf_funcs_p[29]
 * (r_writebyte); the flash retail body stores the four bytes into the
 * emulated flash buffer (flash_env word 0) itself (flash_slot_audit.py). */
extern void *sdk_cfg_priv_opts;
extern uint8_t flash_env[];

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_flash_identify(uint32_t result_addr)
{
    const uintptr_t cfg_addr = (uintptr_t)&sdk_cfg_priv_opts;
    volatile alias_u32 *const flash_base =
        (volatile alias_u32 *)(void *)flash_env;

    if (*(const volatile uint8_t *)(cfg_addr + 9u) == 0)
        return 31u;

    ((volatile uint8_t *)(uintptr_t)*flash_base)[0] = 0x34u;
    ((volatile uint8_t *)(uintptr_t)*flash_base)[1] = 0x12u;
    ((volatile uint8_t *)(uintptr_t)*flash_base)[2] = 0xffu;
    ((volatile uint8_t *)(uintptr_t)*flash_base)[3] = 0xffu;

    ((volatile uint8_t *)flash_env)[8] = 4u;
    *(volatile alias_u32 *)(void *)(flash_env + 4) = 0x800u;
    *(volatile uint8_t *)(uintptr_t)result_addr = 4u;
    return 0u;
}
