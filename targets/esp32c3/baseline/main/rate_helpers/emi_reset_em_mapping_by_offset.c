/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;

typedef uint32_t (*emi_index_fn)(uint32_t offset);
typedef uint32_t (*emi_check_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*emi_release_fn)(void *);

static uint32_t emi_report_check(uint32_t line)
{
    return ((emi_check_fn)r_plf_funcs_p[2])(0, "emi.c", line);
}

uint32_t emi_reset_em_mapping_by_offset(uint32_t offset)
{
    /* The return value is the a0 left by the most recent callback. */
    uint32_t result = ((emi_index_fn)r_plf_funcs_p[46])(offset);
    uint32_t index = result;
    int32_t signed_index = (int32_t)index;
    uintptr_t enable_address;
    uint32_t bit;

    if (signed_index <= 31) {
        enable_address = 0x600312c4u;
        bit = index;
    } else if (signed_index <= 47) {
        enable_address = 0x600312c8u;
        bit = index - 32u;
    } else {
        enable_address = 0x60031300u;
        bit = index - 48u;
    }

    volatile uint32_t *enable = (volatile uint32_t *)enable_address;
    uint32_t mask = UINT32_C(1) << (bit & 31u);

    if ((*enable & mask) != 0u) {
        if (index > 55u)
            result = emi_report_check(0x27fau);

        uint32_t enabled = *enable;
        *enable = enabled & ~mask;
    }

    if (index > 55u)
        result = emi_report_check(0x27c8u);

    uint32_t mapping_base = signed_index <= 47 ? 0x60031204u : 0x60031220u;
    uintptr_t mapping_address = (uint32_t)(mapping_base + index * 4u);
    volatile uint32_t *mapping = (volatile uint32_t *)mapping_address;

    if ((*mapping & 0x0003ffffu) != 0u) {
        if (index > 55u)
            result = emi_report_check(0x27c8u);

        uint32_t entry = *mapping;
        uintptr_t buffer = 0x3fc00000u | ((entry << 2) & 0x000ffffcu);
        result = ((emi_release_fn)r_osi_funcs_p[31])((void *)buffer);

        if (index > 55u)
            result = emi_report_check(0x27c1u);

        entry = *mapping;
        *mapping = entry & 0xfffc0000u;
    }

    return result;
}
