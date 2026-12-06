/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t scan_env_word_t __attribute__((__may_alias__));
typedef void (*scan_callback_t)(void);

uint32_t r_lld_scan_stop(void)
{
    ((scan_callback_t)r_osi_funcs_p[5])();

    uint32_t status = 12;
    if (*(const scan_env_word_t *)lld_scan_env != 0) {
        ((scan_callback_t)r_ip_funcs_p[249])();
        status = 0;
    }

    ((scan_callback_t)r_osi_funcs_p[6])();
    return status;
}
