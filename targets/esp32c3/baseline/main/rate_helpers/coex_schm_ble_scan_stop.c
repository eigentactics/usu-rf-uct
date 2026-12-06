/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_osi_funcs_p;
extern uint32_t adv_itf_version_is_legacy(void);
extern void coex_lld_scan_stop(void);

typedef uint32_t scan_env_word_t __attribute__((__may_alias__));

uint32_t coex_schm_ble_scan_stop(void)
{
    typedef void (*enter_fn_t)(void);
    typedef uint32_t (*exit_fn_t)(void);

    if (adv_itf_version_is_legacy() == 0)
        return 0;

    ((enter_fn_t)r_osi_funcs_p[5])();

    if (*(const scan_env_word_t *)(const void *)lld_scan_env != 0)
        coex_lld_scan_stop();

    return ((exit_fn_t)r_osi_funcs_p[6])();
}
