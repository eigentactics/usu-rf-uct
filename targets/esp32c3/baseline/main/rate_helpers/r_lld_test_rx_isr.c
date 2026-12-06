/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_test_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_lld_test_rx_isr(void)
{
    typedef uint32_t (*rx_check_fn)(uint32_t);
    typedef void (*rx_consume_fn)(uint32_t);
    typedef uint32_t (*platform_fn)(uint32_t, const char *, uint32_t);

    uint32_t env_word = (uint32_t)lld_test_env[0]
                      | ((uint32_t)lld_test_env[1] << 8)
                      | ((uint32_t)lld_test_env[2] << 16)
                      | ((uint32_t)lld_test_env[3] << 24);

    if (env_word == 0) {
        platform_fn report = (platform_fn)r_plf_funcs_p[8 / 4];
        return report(0, "lld_test.c", 492);
    }

    for (;;) {
        rx_check_fn check = (rx_check_fn)r_ip_funcs_p[676 / 4];
        uint32_t result = check(0);

        if (result == 0)
            return 0;

        rx_consume_fn consume = (rx_consume_fn)r_ip_funcs_p[680 / 4];
        consume(result);
    }
}
