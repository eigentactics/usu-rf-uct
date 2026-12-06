/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *p_llm_env;

typedef const uint8_t *(*llm_config_getter_t)(void);
typedef const uint8_t *llm_activity_ptr_t __attribute__((__may_alias__));

static uint8_t llm_activity_limit(void)
{
    llm_config_getter_t get_config = (llm_config_getter_t)r_plf_funcs_p[14];
    return get_config()[13];
}

uint32_t r_llm_no_activity(void)
{
    uint8_t index = 0;

    while (index < llm_activity_limit()) {
        const uint8_t *env = p_llm_env;
        const uint8_t *activities = *(const llm_activity_ptr_t *)(env + 8);

        if (activities[68u * index + 64u] != 0)
            break;

        ++index;
    }

    return (uint32_t)(index >= llm_activity_limit());
}
