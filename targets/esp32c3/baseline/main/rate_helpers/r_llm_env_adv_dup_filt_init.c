/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef void *llm_ptr_slot_t __attribute__((__may_alias__));
typedef int32_t llm_log_level_t __attribute__((__may_alias__));
typedef const uint8_t *(*llm_get_config_t)(void);
typedef void *(*llm_alloc_t)(size_t);

uint32_t r_llm_env_adv_dup_filt_init(void)
{
    uint8_t *env = p_llm_env;
    if (*(llm_ptr_slot_t *)(env + 204) != NULL)
        return 1;

    const uint8_t *config = ((llm_get_config_t)r_plf_funcs_p[14])();
    uint8_t count = config[18];
    uint8_t *alloc_env = p_llm_env;

    alloc_env[208] = count;
    void *filter = ((llm_alloc_t)r_osi_funcs_p[29])((size_t)count * 14);

    env = p_llm_env;
    *(llm_ptr_slot_t *)(alloc_env + 204) = filter;
    if (*(llm_ptr_slot_t *)(env + 204) != NULL)
        return 1;

    env[208] = 0;
    if (*(const llm_log_level_t *)g_bt_plf_log_level > 1)
        ets_printf("LLM Scan dup filt init failed!\n");

    return 0;
}
