/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t *p_llm_env;

extern uint32_t r_llm_adv_hdl_to_id(uint8_t handle, void *out);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);
extern const uint8_t *r_sdk_config_get_opts(void);
extern void r_llm_adv_set_release_hack(uint32_t id);

static const uint8_t *adv_entry(const uint8_t *env, uint32_t id)
{
    const uint8_t *table;
    memcpy(&table, env + 8, sizeof table);
    return table + 68u * id;
}

int f_hci_le_rmv_adv_set_cmd_handler(const uint8_t *params, uint16_t opcode)
{
    uint8_t *env = p_llm_env;
    uint8_t status = 0x0c;

    if (env[215] != 1) {
        uint32_t lookup_out;
        env[215] = 2;
        uint32_t id = r_llm_adv_hdl_to_id(params[0], &lookup_out);

        if (id == 0xffu) {
            r_ble_log_internal_x1(0x802e01b0u,
                                  0x00ff0042u | ((uint32_t)params[0] << 8));
            status = 0x42;
        } else {
            const uint8_t *entry = adv_entry(p_llm_env, id);
            uint32_t state = entry[64];

            if (state != 1u) {
                r_ble_log_internal_x1(0x802e01b1u,
                                      (state << 16) | (id << 8) | 0x0cu);
            } else {
                uint32_t related_id = entry[61];
                const uint8_t *opts = r_sdk_config_get_opts();

                if (related_id < opts[13]) {
                    uint32_t related_state = adv_entry(p_llm_env, related_id)[64];

                    if (related_state != 10u) {
                        r_ble_log_internal_x1(
                            0x802e01b2u,
                            (related_state << 24) | (related_id << 16) |
                            (id << 8) | 0x0cu);
                        goto complete;
                    }
                }

                r_llm_adv_set_release_hack(id);
                status = 0;
            }
        }
    }

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
