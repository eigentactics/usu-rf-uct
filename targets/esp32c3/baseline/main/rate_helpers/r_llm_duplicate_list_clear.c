/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint32_t llm_util_flush_list(void *list);

typedef unsigned char *(*get_duplicate_env_fn)(void);
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_llm_duplicate_list_clear(void)
{
    get_duplicate_env_fn get_env =
        (get_duplicate_env_fn)r_ip_funcs_p[585];
    unsigned char *env = get_env();

    (void)llm_util_flush_list(env + 16);
    uint32_t result = llm_util_flush_list(env);

    *(volatile alias_u32 *)(env + 24) = 0;
    *(volatile alias_u32 *)(env + 28) = 0;
    return result;
}
