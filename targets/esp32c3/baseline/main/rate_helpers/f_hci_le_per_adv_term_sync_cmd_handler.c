/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **bt_rf_coex_hooks_p;

typedef const uint8_t *(*get_config_fn)(void);
typedef uint32_t (*stop_sync_fn)(uint32_t);
typedef void (*send_complete_fn)(uint32_t, uint32_t);
typedef void (*coex_update_fn)(uint32_t, uint32_t, uint32_t);

static uint8_t *activity_state(uint32_t activity_id)
{
    const uint8_t *p = (const uint8_t *)p_llm_env + 8;
    uint32_t base = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);

    return (uint8_t *)(uintptr_t)base + 68u * activity_id + 64u;
}

uint32_t f_hci_le_per_adv_term_sync_cmd_handler(uint32_t command,
                                                uint32_t opcode)
{
    uint8_t *env = (uint8_t *)p_llm_env;
    uint32_t status = 12u;

    if (env[215] != 1u) {
        env[215] = 2u;

        uint32_t activity_id = *(const uint8_t *)(uintptr_t)command;
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])();

        if (activity_id < config[13] &&
            *activity_state(activity_id) == 15u) {
            status = ((stop_sync_fn)r_ip_funcs_p[93])(activity_id);
            if (status == 0u) {
                *activity_state(activity_id) = 16u;

                void **hooks = bt_rf_coex_hooks_p;
                if (hooks != 0 && hooks[0] != 0)
                    ((coex_update_fn)hooks[0])(activity_id, 5u, 0u);

                return 0u;
            }
        }
    }

    ((send_complete_fn)r_ip_funcs_p[302])(opcode, status);
    return 0u;
}
