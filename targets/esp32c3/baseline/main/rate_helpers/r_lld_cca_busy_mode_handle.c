/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*cca_handler_fn)(uint32_t);
typedef uint32_t (*cca_assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_lld_cca_busy_mode_handle(uint32_t arg)
{
    const volatile uint16_t *const config =
        (const volatile uint16_t *)((uintptr_t)p_lld_cca + 4u);
    const uint32_t mode = (*config >> 8) & 0x0fu;

    switch (mode) {
    case 0:
        return ((cca_handler_fn)r_ip_funcs_p[607])(
            arg != 0u ? (uint32_t)-120 : 0u);
    case 1:
        return ((cca_handler_fn)r_ip_funcs_p[609])(arg);
    case 2:
        return ((cca_handler_fn)r_ip_funcs_p[610])(arg);
    default:
        return ((cca_assert_fn)r_plf_funcs_p[2])(0u, "lld_cca.c", 394u);
    }
}
