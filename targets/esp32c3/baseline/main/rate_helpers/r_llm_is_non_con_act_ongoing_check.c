/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *p_llm_env;

uint32_t r_llm_is_non_con_act_ongoing_check(void)
{
    typedef const uint8_t *(*get_config_fn)(void);

    for (uint32_t i = 0; ; ++i) {
        get_config_fn get_config = (get_config_fn)r_plf_funcs_p[14];
        const uint8_t *config = get_config();

        if (i >= config[13])
            return 0;

        const uint8_t *activities;
        __builtin_memcpy(&activities, (const uint8_t *)p_llm_env + 8,
                         sizeof activities);

        switch (activities[68u * i + 64u]) {
        case 2:
        case 3:
        case 5:
        case 7:
        case 14:
            return 1;
        }
    }
}
