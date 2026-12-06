/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_osi_funcs_p;

typedef struct {
    uint8_t reserved[204];
    void *filter;
    uint8_t filter_state;
} llm_dup_filter_env;

typedef uint32_t (*dup_filter_release_fn)(void *);

_Static_assert(offsetof(llm_dup_filter_env, filter) == 204, "filter offset");
_Static_assert(offsetof(llm_dup_filter_env, filter_state) == 208, "state offset");

uint32_t r_llm_env_adv_dup_filt_deinit(void)
{
    llm_dup_filter_env *env = p_llm_env;
    void *filter = env->filter;

    env->filter_state = 0;
    if (filter == NULL)
        return 0;

    dup_filter_release_fn release = (dup_filter_release_fn)r_osi_funcs_p[31];
    uint32_t result = release(filter);

    env = p_llm_env;
    env->filter = NULL;
    return result;
}
