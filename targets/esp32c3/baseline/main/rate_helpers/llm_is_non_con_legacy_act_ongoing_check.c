/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *p_llm_env;

uint32_t llm_is_non_con_legacy_act_ongoing_check(void)
{
    typedef const uint8_t *(*get_config_fn)(void);
    typedef const uint8_t *activity_ptr __attribute__((__may_alias__));

    for (uint32_t i = 0; ; ++i) {
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])();
        if (i >= config[13])
            return 0;

        const uint8_t *env = p_llm_env;
        const uint8_t *activities = *(const activity_ptr *)(env + 8);
        const uint8_t legacy = env[215];
        const uint8_t state = activities[68u * i + 64u];

        if ((legacy == 1 && (state == 2 || state == 3)) ||
            state == 14 || (state & 0xfdu) == 5)
            return 1;
    }
}
