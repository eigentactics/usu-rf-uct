/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct llm_env_layout {
    unsigned char reserved[8];
    const unsigned char *activities;
};

extern const struct llm_env_layout *p_llm_env;
extern const void *r_sdk_config_get_opts(void);

_Static_assert(offsetof(struct llm_env_layout, activities) == 8,
               "Unexpected activity table pointer offset");

bool r_llm_is_non_con_act_ongoing_check(void)
{
    for (unsigned int i = 0; ; ++i) {
        const unsigned char *opts = r_sdk_config_get_opts();

        if (i >= opts[13])
            return false;

        const unsigned char *activities = p_llm_env->activities;
        switch (activities[68u * i + 64u]) {
        case 2:
        case 3:
        case 5:
        case 7:
        case 14:
            return true;
        default:
            break;
        }
    }
}
