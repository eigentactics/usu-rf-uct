/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t rwip_priority[];

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

typedef uint32_t (*scan_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*scan_assert_param_fn)(uint32_t, uint32_t,
                                        const char *, uint32_t);
typedef uint32_t (*scan_clock_fn)(void);
typedef const uint8_t *(*scan_get_config_fn)(void);
typedef void (*scan_release_fn)(uint32_t);
typedef uint32_t (*scan_insert_fn)(uint32_t);
typedef uint32_t (*scan_restart_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_scan_evt_canceled_cbk(uint32_t event)
{
    if (event == 0)
        return ((scan_assert_fn)r_plf_funcs_p[2])(0, "lld_scan.c", 0xb10u);

    uint8_t *e = (uint8_t *)(uintptr_t)event;
    uint32_t state = e[60];
    if (state != 0)
        return ((scan_assert_param_fn)r_plf_funcs_p[3])(
            state, e[64], "lld_scan.c", 0xb0bu);

    uint32_t now = ((scan_clock_fn)r_ip_funcs_p[612 / 4])();

    if (e[61] == 3) {
        const uint8_t *config =
            ((scan_get_config_fn)r_plf_funcs_p[240 / 4])();
        if (config[24] == 0)
            ((scan_assert_fn)r_plf_funcs_p[2])(0, "lld_scan.c", 0xae7u);

        ((scan_release_fn)r_ip_funcs_p[1096 / 4])(e[64]);
        e[61] = 0;
    }

    uint32_t previous = *(const scan_u32 *)(e + 40);
    uint32_t interval = *(const scan_u16 *)(e + 48);
    if (((now - previous) & UINT32_C(0x0fffffff)) >= 2u * interval) {
        uint32_t increment = rwip_priority[1];
        if ((uint32_t)e[22] + increment > 255u)
            ((scan_assert_fn)r_plf_funcs_p[2])(0, "lld_scan.c", 0xaf2u);

        uint32_t priority = (uint32_t)e[22] + increment;
        *(scan_u32 *)(e + 40) = now;
        e[22] = (uint8_t)priority;
    }

    uint32_t restart = e[62];
    void **ip = r_ip_funcs_p;
    if (restart == 1) {
        e[62] = 0;
        return ((scan_restart_fn)ip[1072 / 4])(e[64], now, 1);
    }

    if (((scan_insert_fn)ip[1712 / 4])(event) == 0)
        return 0;

    return ((scan_assert_fn)r_plf_funcs_p[2])(0, "lld_scan.c", 0xafeu);
}
