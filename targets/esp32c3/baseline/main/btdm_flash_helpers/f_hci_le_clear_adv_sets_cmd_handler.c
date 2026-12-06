/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern unsigned char *volatile p_llm_env;

extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_adv_set_release_hack(uint8_t index);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint8_t status);

static uint8_t adv_set_state(uint8_t index)
{
    const unsigned char *env = p_llm_env;
    const unsigned char *sets;

    memcpy(&sets, env + 8, sizeof sets);
    return sets[68u * index + 64u];
}

int f_hci_le_clear_adv_sets_cmd_handler(const void *params, uint32_t opcode)
{
    unsigned char *env = p_llm_env;
    uint8_t index = 0;

    (void)params;

    if (env[215] == 1) {
        r_llm_cmd_cmp_send(opcode, 12);
        return 0;
    }

    env[215] = 2;

    while (index < r_sdk_config_get_opts()[13]) {
        uint8_t state = adv_set_state(index);
        uint32_t event;

        if (state == 2 || state == 3) {
            event = UINT32_C(0x802e01b3);
        } else if (state == 12 || state == 13) {
            event = UINT32_C(0x802e01b4);
        } else {
            ++index;
            continue;
        }

        r_ble_log_internal_x1(event, ((uint32_t)state << 16) |
                                     ((uint32_t)index << 8) | 12u);
        break;
    }

    if (index < r_sdk_config_get_opts()[13]) {
        r_llm_cmd_cmp_send(opcode, 12);
        return 0;
    }

    for (index = 0; index < r_sdk_config_get_opts()[13]; ++index) {
        if (adv_set_state(index) == 1)
            r_llm_adv_set_release_hack(index);
    }

    r_llm_cmd_cmp_send(opcode, 0);
    return 0;
}
