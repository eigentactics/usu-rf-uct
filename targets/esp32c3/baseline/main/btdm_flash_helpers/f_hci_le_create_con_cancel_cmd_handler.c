/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern unsigned char *volatile p_llm_env;
extern const unsigned char *volatile bt_rf_coex_hooks_p;
extern const unsigned char sdk_cfg_priv_opts[];

extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_assert_err(const char *condition, const char *file, int line);
extern uint8_t r_lld_init_stop(void);
extern void r_ke_msg_forward(const void *param, uint16_t dest_id,
                             uint16_t src_id);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_ke_msg_free(void *message);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);

typedef void (*coex_hook_t)(uint8_t activity, unsigned int mode,
                            unsigned int enable);

static unsigned char *activity_at(uint8_t index)
{
    const unsigned char *env = p_llm_env;
    unsigned char *table;

    memcpy(&table, env + 8, sizeof table);
    return table + (size_t)index * 68;
}

int f_hci_le_create_con_cancel_cmd_handler(const void *param, uint16_t opcode)
{
    uint8_t index = 0;
    uintptr_t pending;

    while (index < r_sdk_config_get_opts()[13]) {
        if (activity_at(index)[64] == 5)
            break;
        ++index;
    }

    /* Recheck the limit even if the scan reached the first limit. */
    if (index >= r_sdk_config_get_opts()[13]) {
        uint16_t flags;

        memcpy(&flags, sdk_cfg_priv_opts + 14, sizeof flags);
        r_llm_cmd_cmp_send(opcode, (flags & 0x20u) ? 0 : 12);
        return 0;
    }

    memcpy(&pending, activity_at(index), sizeof pending);
    if (pending == 0) {
        /* The listing does not include the contents of .LC0. */
        r_assert_err(NULL, "llm_init.c", 628);
    }

    if (r_lld_init_stop() == 12) {
        r_ke_msg_forward(param, 0, opcode);
        r_ble_log_internal_x1(UINT32_C(0x802e01ec), 12);
        return 1;
    }

    const unsigned char *hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_hook_t hook;

        memcpy(&hook, hooks, sizeof hook);
        if (hook != NULL) {
            unsigned int mode = p_llm_env[215] == 2 ? 3u : 1u;
            hook(index, mode, 0);
        }
    }

    memcpy(&pending, activity_at(index), sizeof pending);
    r_ke_msg_free((void *)(pending - 12u));

    /* Resolve the slot again after the free call. */
    pending = 0;
    memcpy(activity_at(index), &pending, sizeof pending);
    return 0;
}
