/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_env[];
extern void *sdk_cfg_priv_opts;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint32_t (*plf_check_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*plf_assert_fn)(uint32_t, const char *, uint32_t);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

/* The contents of .LC0 are not included in the disassembly. */
static const char lc0[] = "rwip_driver.c";

uint32_t r_rwip_timer_hus_set(uint32_t target, uint32_t hus)
{
    uint32_t result = target;
    const volatile uint8_t *const private_flag =
        (const volatile uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 69u);

    *(volatile alias_u32 *)(rwip_env + 4) = target;

    if (target == UINT32_MAX) {
        MMIO32(0x6003100c) &= ~UINT32_C(0x800);
        if (*private_flag != 0)
            MMIO32(0x6003138c) = UINT32_C(0x800);
        return result;
    }

    if (hus > 624u)
        result = ((plf_check_fn)r_plf_funcs_p[3])(hus, 0, lc0, 1224);

    if ((target & UINT32_C(0xf0000000)) != 0)
        result = ((plf_assert_fn)r_plf_funcs_p[2])(0, lc0, 3165);

    MMIO32(0x600310ec) = target;

    uint32_t fine = (uint16_t)(624u - hus);
    if ((fine & UINT32_C(0xfc00)) != 0)
        result = ((plf_assert_fn)r_plf_funcs_p[2])(0, lc0, 3208);

    MMIO32(0x600310f0) = fine;

    uint8_t flag = *private_flag;
    MMIO32(0x60031018) = UINT32_C(0x800);
    if (flag != 0)
        MMIO32(0x6003138c) = UINT32_C(0x800);

    MMIO32(0x6003100c) |= UINT32_C(0x800);
    return result;
}
