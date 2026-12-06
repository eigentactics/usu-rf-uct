/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t em_base_reg_lut[];
extern void **r_plf_funcs_p;

typedef void (*emi_check_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*emi_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint16_t emi_lut_halfword __attribute__((__may_alias__));

uint32_t r_emi_get_mem_addr_by_offset(uint32_t offset)
{
    static const char source[] = "emi.c";
    const uint32_t index = offset >> 10;

    if (index > 50u)
        ((emi_check_fn)r_plf_funcs_p[3])(offset, index, source, 326u);

    const volatile uint8_t *entry = em_base_reg_lut + 4u * index;
    const uint32_t reg_index = entry[0];
    const volatile emi_lut_halfword *lut_base =
        (const volatile emi_lut_halfword *)(entry + 2);

    if (reg_index > 55u)
        ((emi_assert_fn)r_plf_funcs_p[2])(0u, source, 0x27b9u);

    const uintptr_t reg_addr =
        (reg_index <= 47u ? 0x60031204u : 0x60031220u) + 4u * reg_index;
    const volatile uint32_t *reg = (const volatile uint32_t *)reg_addr;

    const uint32_t reg_base = (*reg >> 18) << 2;
    const uint32_t expected_base = *lut_base;
    if (expected_base != reg_base)
        ((emi_check_fn)r_plf_funcs_p[3])(reg_base, expected_base, source, 331u);

    const uint32_t delta = offset - (uint32_t)*lut_base;
    if ((delta & 0x80000000u) != 0u)
        ((emi_check_fn)r_plf_funcs_p[3])(delta, index, source, 334u);

    if (reg_index > 55u)
        ((emi_assert_fn)r_plf_funcs_p[2])(0u, source, 0x27c8u);

    return (0x3fc00000u | ((*reg << 2) & 0x000ffffcu)) + delta;
}
