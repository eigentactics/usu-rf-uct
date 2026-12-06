/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_rpa_renew_env[];
extern uint8_t rwip_prog_delay[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) word32_t;
typedef uint32_t (*callback1_t)(uint32_t);
typedef uint32_t (*assert_callback_t)(uint32_t, const char *, uint32_t);

uint32_t r_lld_rpa_renew_evt_start_cbk(uint32_t event)
{
    if (*(const volatile word32_t *)(const void *)lld_rpa_renew_env == 0) {
        assert_callback_t report =
            (assert_callback_t)r_plf_funcs_p[8 / 4];
        return report(0, "lld.c", 1168); /* .LC0 is unavailable. */
    }

    callback1_t get_clock = (callback1_t)r_ip_funcs_p[612 / 4];
    uint32_t clock = get_clock(event);

    volatile word32_t *const control =
        (volatile word32_t *)(uintptr_t)0x60031000u;
    uint32_t value = *control;
    *control = value | 0x02000000u;
    value = *control;
    *control = value | 0x01000000u;

    *(volatile word32_t *)(uintptr_t)(event + 40u) =
        (clock + rwip_prog_delay[0]) & 0x0fffffffu;

    void **table = r_ip_funcs_p;
    uint32_t field = (uint32_t)(uintptr_t)table[672 / 4];
    callback1_t submit = (callback1_t)table[1804 / 4];
    *(volatile word32_t *)(uintptr_t)(event + 44u) = field;

    return submit(event + 36u);
}
