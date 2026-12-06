/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t llm_hci_env_init(void);

/* Storage represented by llm.o's .LANCHOR0. */
extern void *p_le_scan_duplicate_option;

typedef void *(*alloc_fn)(size_t);
typedef const uint8_t *(*config_fn)(void);
typedef void (*failure_fn)(void);

uint32_t r_llm_env_init(void)
{
    void *env = ((alloc_fn)r_osi_funcs_p[30])(220);
    p_llm_env = env;
    if (env == NULL)
        goto fail;

    memset(env, 0, 220);

    alloc_fn alloc = (alloc_fn)r_osi_funcs_p[30];
    const uint8_t *config = ((config_fn)r_plf_funcs_p[14])();
    void *activities = alloc((size_t)config[13] * 68u);
    if (activities == NULL)
        goto fail;

    *(void **)((uint8_t *)p_llm_env + 8) = activities;

    uint32_t result = llm_hci_env_init();
    if (result == 0)
        goto fail;

    const uint8_t *platform_config = ((config_fn)r_plf_funcs_p[60])();
    uint32_t duplicate_option = platform_config[35];
    if (duplicate_option == 0)
        return result;

    void *options = ((alloc_fn)r_osi_funcs_p[30])(60);
    p_le_scan_duplicate_option = options;
    if (options == NULL)
        goto fail;

    memset(options, 0, 60);
    return duplicate_option;

fail:
    ((failure_fn)r_ip_funcs_p[307])();
    return 0;
}
