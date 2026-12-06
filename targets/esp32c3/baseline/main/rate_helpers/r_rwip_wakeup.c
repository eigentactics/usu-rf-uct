/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t btdm_pwr_state[];
extern uint8_t rwip_env[];
extern void *sdk_cfg_priv_opts;

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

typedef uint32_t __attribute__((__may_alias__)) alias_u32;

uint32_t r_rwip_wakeup(void)
{
    uint32_t sleep_count = REG32(0x60042008u);
    void (*wakeup_hook)(void) = (void (*)(void))r_osi_funcs_p[40];

    if (wakeup_hook != 0)
        wakeup_hook();

    *(volatile alias_u32 *)(void *)btdm_pwr_state = 3;
    ((void (*)(uint32_t))r_modules_funcs_p[172])(16);
    ((void (*)(uint32_t))r_modules_funcs_p[173])(1);

    REG32(0x60042000u) &= UINT32_C(0x7fffffff);

    uint32_t elapsed =
        ((uint32_t (*)(uint32_t, uint8_t *))r_modules_funcs_p[171])(
            sleep_count, rwip_env + 12);
    uint32_t slots = elapsed / 625u;

    REG32(0x60031044u) = UINT32_C(0x80000000) | slots;

    uint32_t fine = (uint16_t)(slots * 625u - elapsed + 624u);
    /* fine is always in [0, 624], so the original assertion cannot fire. */
    REG32(0x60031040u) = fine;

    REG32(0x60042000u) |= 8u;
    REG32(0x6003100cu) &= UINT32_C(0x8fffffff);
    REG32(0x60031018u) = UINT32_MAX;

    /* The relocation addresses the symbol itself, not its stored pointer. */
    if (*(volatile const uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 0x45u)) {
        while (((REG32(0x600312d8u) >> 5) & 31u) != 0)
            REG32(0x600312d8u) |= 1u;
    }

    REG32(0x6003100cu) = 9u;
    return elapsed;
}
