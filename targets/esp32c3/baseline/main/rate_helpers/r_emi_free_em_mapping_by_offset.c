/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef int32_t (*get_index_fn)(uint32_t offset);
typedef uint32_t (*assert_fn)(int, const char *, int);
typedef uint32_t (*release_fn)(void *);

typedef int32_t log_level_word __attribute__((__may_alias__));

static int emi_log_enabled(void)
{
    return *(const volatile log_level_word *)g_bt_plf_log_level > 2;
}

static uint32_t emi_assert_failed(int line)
{
    return ((assert_fn)r_plf_funcs_p[2])(0, "emi.c", line);
}

uint32_t r_emi_free_em_mapping_by_offset(uint32_t offset)
{
    const int32_t index = ((get_index_fn)r_plf_funcs_p[46])(offset);
    const uint32_t uindex = (uint32_t)index;
    const int out_of_range = uindex > 55u;
    uintptr_t enable_addr;
    uint32_t bit;

    if (index <= 31) {
        enable_addr = 0x600312c4u;
        bit = uindex;
    } else if (index <= 47) {
        enable_addr = 0x600312c8u;
        bit = uindex - 32u;
    } else {
        enable_addr = 0x60031300u;
        bit = uindex - 48u;
    }

    volatile uint32_t *const enable = (volatile uint32_t *)enable_addr;
    const uint32_t mask = UINT32_C(1) << (bit & 31u);

    if (((*enable & mask) == 0u) && emi_log_enabled())
        ets_printf("EMI: em mapping [%d] already disable\n", (int)index);

    if (out_of_range)
        (void)emi_assert_failed(0x27c8);

    const uint32_t mapping_base =
        index <= 47 ? 0x60031204u : 0x60031220u;
    volatile uint32_t *const mapping =
        (volatile uint32_t *)(uintptr_t)(mapping_base + (uindex << 2));

    if (((*mapping & 0x0003ffffu) == 0u) && emi_log_enabled())
        ets_printf("EMI: em mapping [%d] already freed\n", (int)index);

    if (out_of_range)
        (void)emi_assert_failed(0x27fa);

    *enable = *enable & ~mask;

    if (out_of_range)
        (void)emi_assert_failed(0x27c8);

    const uint32_t address =
        0x3fc00000u | ((*mapping & 0x0003ffffu) << 2);
    uint32_t result = ((release_fn)r_osi_funcs_p[31])(
        (void *)(uintptr_t)address);

    if (out_of_range)
        result = emi_assert_failed(0x27c1);

    *mapping = *mapping & 0xfffc0000u;
    return result;
}
