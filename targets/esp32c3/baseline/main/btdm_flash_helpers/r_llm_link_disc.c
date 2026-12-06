/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef uintptr_t (*coex_hook_t)(uint32_t, uint32_t, uint32_t);

extern unsigned char *volatile p_llm_env;
extern coex_hook_t *volatile bt_rf_coex_hooks_p;

extern void r_ble_log_internal_x1(const char *, uint32_t);
extern void r_sch_plan_rem(void *);
extern uint32_t r_llm_dev_list_search(const void *, uint32_t);
extern void r_lld_white_list_add(uint32_t, const void *, uint32_t);
extern void r_lld_res_list_peer_update_hack(const void *, uint32_t, uint32_t);
extern void r_hci_ble_conhdl_unregister(uint32_t);
extern const unsigned char *r_sdk_config_get_opts(void);

static unsigned char *link_at(unsigned char *env, uint32_t offset)
{
    unsigned char *base;
    memcpy(&base, env + 8, sizeof base);
    return base + offset;
}

uintptr_t r_llm_link_disc(uint32_t link_id)
{
    const uint32_t offset = link_id * 68u;
    unsigned char *link = link_at(p_llm_env, offset);

    link[64] = 0;
    r_ble_log_internal_x1((const char *)(uintptr_t)0x404e0173u, link_id);
    r_sch_plan_rem(link + 12);

    link = link_at(p_llm_env, offset);
    uint32_t device = r_llm_dev_list_search(link + 4, link[65]);
    if (device <= 11u) {
        unsigned char *env = p_llm_env;
        if ((env[45u + device * 10u] & 2u) != 0u) {
            link = link_at(env, offset);
            r_lld_white_list_add(device, link + 4, link[65]);
        }
    }

    link = link_at(p_llm_env, offset);
    r_lld_res_list_peer_update_hack(link + 4, link[65], 0);
    r_hci_ble_conhdl_unregister(link_id);

    uint8_t i = 0;
    for (;;) {
        const unsigned char *opts = r_sdk_config_get_opts();
        if (i >= opts[13])
            break;
        if (link_at(p_llm_env, (uint32_t)i * 68u)[64] == 9u)
            break;
        ++i;
    }

    const unsigned char *opts = r_sdk_config_get_opts();
    if (i >= opts[13]) {
        coex_hook_t *hooks = bt_rf_coex_hooks_p;
        if (hooks != 0) {
            coex_hook_t hook = hooks[0];
            if (hook != 0)
                return hook(link_id, 7, 0);
        }
    }

    return (uintptr_t)opts;
}
