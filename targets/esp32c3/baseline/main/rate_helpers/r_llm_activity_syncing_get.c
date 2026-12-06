/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *p_llm_env;

uint32_t r_llm_activity_syncing_get(void)
{
    typedef const uint8_t *(*get_config_fn)(void);
    uint8_t id = 0;

    for (;;) {
        get_config_fn get_config = (get_config_fn)r_plf_funcs_p[14];
        const uint8_t *config = get_config();

        if (id >= config[13])
            return id;

        const uint8_t *env = (const uint8_t *)p_llm_env;
        const uint8_t *activities =
            *(const uint8_t *const *)(env + 8);

        if (activities[68u * id + 64u] == 14u)
            return id;

        ++id;
    }
}
