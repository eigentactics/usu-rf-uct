/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t r_llm_env_adv_dup_filt_deinit(void);

typedef uint32_t llm_word_t __attribute__((__may_alias__));
typedef void (*llm_assert_fn)(int, const char *, int);
typedef uint32_t (*llm_deinit_fn)(void);

uint32_t r_llm_env_adv_dup_filt_deinit_eco(void)
{
    const unsigned char *env = p_llm_env;

    if (env[215] == 2)
        return r_llm_env_adv_dup_filt_deinit();

    if (*(const llm_word_t *)(env + 204) != 0)
        ((llm_assert_fn)r_plf_funcs_p[2])(0, "llm_scan.c", 1718);

    return ((llm_deinit_fn)r_ip_funcs_p[566])();
}
