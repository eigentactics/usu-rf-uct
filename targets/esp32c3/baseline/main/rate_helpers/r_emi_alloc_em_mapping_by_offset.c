/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint32_t (*mapping_lookup_fn)(uint32_t, uint32_t);
typedef void *(*alloc_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*assert_param_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef int32_t log_level_word __attribute__((__may_alias__));

static const char emi_file[] = "emi.c";

static int logging_enabled(void)
{
    return *(const volatile log_level_word *)(const void *)g_bt_plf_log_level > 0;
}

uint32_t r_emi_alloc_em_mapping_by_offset(uint32_t offset, uint32_t size)
{
    uint32_t index = ((mapping_lookup_fn)r_plf_funcs_p[46])(offset, size);
    int32_t signed_index = (int32_t)index;
    uintptr_t enable_addr;
    uint32_t bit_index;

    if (signed_index <= 31) {
        enable_addr = UINT32_C(0x600312c4);
        bit_index = index;
    } else if (signed_index <= 47) {
        enable_addr = UINT32_C(0x600312c8);
        bit_index = index - 32u;
    } else {
        enable_addr = UINT32_C(0x60031300);
        bit_index = index - 48u;
    }

    volatile uint32_t *enable_reg = (volatile uint32_t *)enable_addr;
    uint32_t enable_bit = UINT32_C(1) << (bit_index & 31u);

    if ((*enable_reg & enable_bit) != 0) {
        if (logging_enabled())
            ets_printf("EMI: alloc must after em mapping [%d] disable\n",
                       (int)signed_index);
        ((assert_param_fn)r_plf_funcs_p[3])(offset, 0, emi_file, 377);
        return 31;
    }

    if (index > 55u)
        ((assert_fn)r_plf_funcs_p[2])(0, emi_file, 0x27c8);

    uint32_t mapping_base = signed_index <= 47
                          ? UINT32_C(0x60031204)
                          : UINT32_C(0x60031220);
    volatile uint32_t *mapping_reg =
        (volatile uint32_t *)(uintptr_t)(mapping_base + 4u * index);
    const uint32_t mapping_mask = UINT32_C(0x0003ffff);

    if ((*mapping_reg & mapping_mask) != 0) {
        if (logging_enabled())
            ets_printf("EMI: alloc must after em mapping [%d] free\n",
                       (int)signed_index);
        ((assert_param_fn)r_plf_funcs_p[3])(offset, 0, emi_file, 383);
        return 31;
    }

    uintptr_t allocation = (uintptr_t)((alloc_fn)r_osi_funcs_p[30])(size);
    if (allocation == 0)
        return 7;

    uint32_t mapping = (uint32_t)(allocation >> 2) & mapping_mask;

    if (index > 55u)
        ((assert_fn)r_plf_funcs_p[2])(0, emi_file, 0x27c1);

    uint32_t old_mapping = *mapping_reg;
    *mapping_reg = (old_mapping & ~mapping_mask) | mapping;

    if (index > 55u)
        ((assert_fn)r_plf_funcs_p[2])(0, emi_file, 0x27fa);

    uint32_t old_enable = *enable_reg;
    *enable_reg = old_enable | enable_bit;
    return 0;
}
