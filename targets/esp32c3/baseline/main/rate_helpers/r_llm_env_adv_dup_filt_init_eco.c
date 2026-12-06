/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern uint32_t r_llm_env_adv_dup_filt_init(void);

uint32_t r_llm_env_adv_dup_filt_init_eco(void)
{
    const unsigned char *env = p_llm_env;
    uint32_t filter;

    if (env[215] == 2)
        return r_llm_env_adv_dup_filt_init();

    __builtin_memcpy(&filter, env + 204, sizeof filter);
    if (filter != 0) {
        typedef void (*plf_callback_t)(uint32_t, const char *, uint32_t);
        plf_callback_t callback = (plf_callback_t)r_plf_funcs_p[2];
        callback(0, "llm_scan.c", 1704);
    }

    return 1;
}
