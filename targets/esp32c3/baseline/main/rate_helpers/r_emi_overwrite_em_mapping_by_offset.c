/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*word_callback_t)(uint32_t);
typedef void (*assert_callback_t)(int, const char *, int);

uint32_t r_emi_overwrite_em_mapping_by_offset(uint32_t offset, uint32_t value)
{
    uint32_t result = ((word_callback_t)r_osi_funcs_p[30])(value);
    if (result == 0)
        return 7;

    uint32_t mapping = (result >> 2) & UINT32_C(0x0003ffff);
    uint32_t index = ((word_callback_t)r_plf_funcs_p[46])(offset);

    if (index > 55)
        ((assert_callback_t)r_plf_funcs_p[2])(0, "emi.c", 0x27c1);

    int32_t signed_index = (int32_t)index;
    uint32_t mapping_base = signed_index <= 47
        ? UINT32_C(0x60031204)
        : UINT32_C(0x60031220);
    volatile uint32_t *mapping_reg =
        (volatile uint32_t *)(uintptr_t)(mapping_base + (index << 2));

    uint32_t old_mapping = *mapping_reg;
    *mapping_reg = (old_mapping & UINT32_C(0xfffc0000)) | mapping;

    if (index > 55)
        ((assert_callback_t)r_plf_funcs_p[2])(0, "emi.c", 0x27fa);

    uintptr_t enable_addr;
    uint32_t bit;
    if (signed_index <= 31) {
        enable_addr = UINT32_C(0x600312c4);
        bit = index;
    } else if (signed_index <= 47) {
        enable_addr = UINT32_C(0x600312c8);
        bit = index - 32u;
    } else {
        enable_addr = UINT32_C(0x60031300);
        bit = index - 48u;
    }

    volatile uint32_t *enable_reg = (volatile uint32_t *)enable_addr;
    uint32_t old_enable = *enable_reg;
    *enable_reg = old_enable | (UINT32_C(1) << (bit & 31u));

    return 0;
}
