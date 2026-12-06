/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_llm_ch_map_update(void);
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void *p_llm_env;

uint32_t r_llm_ch_map_update_hack(void)
{
    typedef uint8_t *(*platform_fn)(uint32_t);
    typedef uint32_t (*module_fn)(uint32_t, uint32_t);

    /* The original leaves a0 unchanged between these two calls. */
    uint32_t update_result = r_llm_ch_map_update();
    uint8_t *config = ((platform_fn)r_plf_funcs_p[60])(update_result);

    if (config[27] != 0)
        return (uint32_t)(uintptr_t)config;

    uint32_t result = ((module_fn)r_modules_funcs_p[46])(4, 0);
    ((uint8_t *)p_llm_env)[34] = 1;
    return result;
}
