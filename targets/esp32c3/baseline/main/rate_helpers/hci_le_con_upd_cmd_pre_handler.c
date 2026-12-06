/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

uint32_t hci_le_con_upd_cmd_pre_handler(void *command, uint32_t opcode)
{
    const uint8_t *cmd = command;
    uint32_t link_id = cmd[0];
    const uint8_t *slot = llc_env + 4u * link_id;
    uintptr_t env_addr = (uintptr_t)slot[0]
                       | ((uintptr_t)slot[1] << 8)
                       | ((uintptr_t)slot[2] << 16)
                       | ((uintptr_t)slot[3] << 24);

    if (env_addr == 0)
        return 0;

    uint32_t interval = (uint32_t)cmd[2] | ((uint32_t)cmd[3] << 8);
    if (interval > 10u)
        return 0;

    typedef uint32_t (*query_fn)(void *, uint32_t);
    uint32_t result = ((query_fn)r_ip_funcs_p[1992u / 4u])(command, opcode);

    const uint8_t *env = (const uint8_t *)env_addr;
    if (result <= 1u && env[28] != 3u && env[29] != 3u)
        return 0;

    typedef void (*status_fn)(uint32_t, uint32_t, uint32_t);
    ((status_fn)r_ip_funcs_p[1588u / 4u])(link_id, opcode, 18u);
    return 1;
}
