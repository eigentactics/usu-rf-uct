/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;

typedef uint32_t (*activity_check_fn)(uint32_t, uint32_t);
typedef uint32_t (*peer_lookup_fn)(const uint8_t *, uint32_t);
typedef uint32_t (*resolving_list_add_fn)(const uint8_t *, const uint8_t *,
                                          const uint8_t *, uint32_t,
                                          uint32_t, uint32_t);
typedef void (*command_complete_fn)(uint32_t, uint32_t);

uint32_t hci_le_add_dev_to_rslv_list_cmd_handler(uint32_t param_addr,
                                               uint32_t opcode)
{
    const uint8_t *param = (const uint8_t *)(uintptr_t)param_addr;
    uint32_t status = 18;

    if (param[0] <= 1u) {
        if (((const uint8_t *)p_llm_env)[198] != 0u &&
            ((activity_check_fn)r_ip_funcs_p[1284 / 4])(param_addr, 18u) != 0u) {
            status = 12;
        } else {
            const uint8_t *peer_addr = param + 1;
            uint32_t index =
                ((peer_lookup_fn)r_ip_funcs_p[1224 / 4])(peer_addr, param[0]);
            uint32_t flag = 0;

            if (index <= 11u) {
                const uint8_t *env = (const uint8_t *)p_llm_env;
                flag = (env[45u + 10u * index] >> 1) & 1u;
            }

            status = ((resolving_list_add_fn)r_ip_funcs_p[628 / 4])(
                peer_addr, param + 7, param + 23, param[0], 0u, flag);
        }
    }

    ((command_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
