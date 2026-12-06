/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **bt_rf_coex_hooks_p;

static uint8_t *llm_link_at(const uint8_t *env, uint32_t index)
{
    uint8_t *base;
    memcpy(&base, env + 8, sizeof base);
    return (uint8_t *)((uintptr_t)base + 68u * index);
}

uint32_t r_llm_link_disc(uint32_t link_id)
{
    uint8_t *link = llm_link_at(p_llm_env, link_id);
    link[64] = 0;
    ((void (*)(void *))r_ip_funcs_p[1780 / 4])(link + 12);

    link = llm_link_at(p_llm_env, link_id);
    uint32_t slot = ((uint32_t (*)(void *, uint32_t))
                     r_ip_funcs_p[1224 / 4])(link + 4, link[65]);

    if (slot <= 11u) {
        uint8_t *env = p_llm_env;
        if ((env[45u + 10u * slot] & 2u) != 0) {
            link = llm_link_at(env, link_id);
            ((void (*)(uint32_t, void *, uint32_t))
             r_ip_funcs_p[700 / 4])(slot, link + 4, link[65]);
        }
    }

    link = llm_link_at(p_llm_env, link_id);
    ((void (*)(void *, uint32_t, uint32_t))
     r_ip_funcs_p[648 / 4])(link + 4, link[65], 0);

    uint32_t a0 = ((uint32_t (*)(uint32_t))r_ip_funcs_p[120 / 4])(link_id);
    uint8_t index = 0;

    /* Each platform call receives the value left in a0 by the prior call. */
    for (;;) {
        a0 = ((uint32_t (*)(uint32_t))r_plf_funcs_p[56 / 4])(a0);
        if (index >= ((const uint8_t *)(uintptr_t)a0)[13])
            break;
        if (llm_link_at(p_llm_env, index)[64] == 9u)
            break;
        ++index;
    }

    a0 = ((uint32_t (*)(uint32_t))r_plf_funcs_p[56 / 4])(a0);
    if (index >= ((const uint8_t *)(uintptr_t)a0)[13]) {
        void **hooks = bt_rf_coex_hooks_p;
        if (hooks != 0) {
            uint32_t (*hook)(uint32_t, uint32_t, uint32_t) =
                (uint32_t (*)(uint32_t, uint32_t, uint32_t))hooks[0];
            if (hook != 0)
                return hook(link_id, 7, 0);
        }
    }

    return a0;
}
