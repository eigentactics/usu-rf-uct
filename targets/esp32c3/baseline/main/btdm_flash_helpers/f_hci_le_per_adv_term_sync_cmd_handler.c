/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct llm_env_layout {
    unsigned char reserved_0[8];
    unsigned char *sync_table;
    unsigned char reserved_12[203];
    unsigned char procedure_state;
};

typedef void (*coex_hook_fn)(uint32_t, uint32_t, uint32_t);

struct bt_rf_coex_hooks_layout {
    coex_hook_fn on_sync_event;
};

_Static_assert(offsetof(struct llm_env_layout, sync_table) == 8,
               "unexpected sync table offset");
_Static_assert(offsetof(struct llm_env_layout, procedure_state) == 215,
               "unexpected procedure state offset");

extern struct llm_env_layout *volatile p_llm_env;
extern struct bt_rf_coex_hooks_layout *volatile bt_rf_coex_hooks_p;

extern const unsigned char *r_sdk_config_get_opts(void);
extern uint32_t r_lld_sync_stop(uint32_t sync_index);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t arg);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status);

uint32_t f_hci_le_per_adv_term_sync_cmd_handler(const unsigned char *cmd,
                                               uint32_t opcode)
{
    struct llm_env_layout *env = p_llm_env;
    if (env->procedure_state == 1) {
        r_llm_cmd_cmp_send(opcode, 12);
        return 0;
    }

    env->procedure_state = 2;
    uint32_t index = cmd[0];
    const unsigned char *opts = r_sdk_config_get_opts();

    uint32_t state_offset = index * 68u + 64u;
    if (index >= opts[13] ||
        p_llm_env->sync_table[state_offset] != 15) {
        r_ble_log_internal_x1(UINT32_C(0x802e0214), (index << 8) | 12u);
        r_llm_cmd_cmp_send(opcode, 12);
        return 0;
    }

    uint32_t status = r_lld_sync_stop(index);
    if (status != 0) {
        r_ble_log_internal_x1(UINT32_C(0x802e0216), (index << 8) | status);
        r_llm_cmd_cmp_send(opcode, status);
        return 0;
    }

    p_llm_env->sync_table[state_offset] = 16;
    r_ble_log_internal_x1(UINT32_C(0x404e0215), UINT32_C(0x1000) | index);

    struct bt_rf_coex_hooks_layout *hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_hook_fn hook = hooks->on_sync_event;
        if (hook != NULL)
            hook(index, 5, 0);
    }

    return 0;
}
