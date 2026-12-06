/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *p_llm_env;

typedef const uint8_t *(*config_getter_t)(void);
typedef const uint8_t *byte_pointer_t __attribute__((__may_alias__));

uint32_t r_llm_is_wl_accessible(void)
{
    for (uint8_t i = 0; ; ++i) {
        const uint8_t *config = ((config_getter_t)r_plf_funcs_p[14])();
        if (i >= config[13])
            return 1;

        const uint8_t *env = p_llm_env;
        const uint8_t *activities = *(const byte_pointer_t *)(env + 8);
        const uint8_t *activity = activities + 68u * i;
        unsigned offset;

        switch (activity[64]) {
        case 2:
        case 3:
            offset = 19;
            break;
        case 5:
            offset = 0;
            break;
        case 7:
            offset = 1;
            break;
        default:
            continue;
        }

        const uint8_t *params = *(const byte_pointer_t *)activity;
        if (params[offset] != 0)
            return 0;
    }
}
