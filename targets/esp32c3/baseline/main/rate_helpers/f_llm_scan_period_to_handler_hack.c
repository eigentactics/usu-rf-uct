/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern void *p_llm_env;

typedef const unsigned char *(*config_getter_t)(void);
typedef void (*scan_start_t)(uint32_t, uint32_t);
typedef void (*coex_notify_t)(uint32_t, uint32_t, uint32_t);
typedef const unsigned char * __attribute__((__may_alias__)) activity_ptr_t;

uint32_t f_llm_scan_period_to_handler_hack(void)
{
    uint8_t index = 0;

    for (;;) {
        const unsigned char *config =
            ((config_getter_t)r_plf_funcs_p[56 / 4])();

        if (index >= config[13])
            break;

        const unsigned char *activities =
            *(const activity_ptr_t *)((const unsigned char *)p_llm_env + 8);

        if (activities[68u * index + 64u] == 7)
            break;

        index = (uint8_t)(index + 1u);
    }

    const unsigned char *config =
        ((config_getter_t)r_plf_funcs_p[56 / 4])();

    if (index < config[13]) {
        ((scan_start_t)r_ip_funcs_p[1300 / 4])(index, 1);

        void **hooks = bt_rf_coex_hooks_p;
        if (hooks != 0) {
            coex_notify_t notify = (coex_notify_t)hooks[0];
            if (notify != 0)
                notify(index, 3, 1);
        }
    }

    return 0;
}
