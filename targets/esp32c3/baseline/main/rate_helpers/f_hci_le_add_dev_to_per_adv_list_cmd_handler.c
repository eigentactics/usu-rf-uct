/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void *p_llm_env;

uint32_t f_hci_le_add_dev_to_per_adv_list_cmd_handler(uint32_t command,
                                                     uint32_t opcode)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)command;
    const uint8_t *address = cmd + 1;
    void **initial_ip = r_ip_funcs_p;
    uint32_t status;
    uint32_t count;
    uint32_t slot;
    const uint8_t *config;
    uint8_t *entry;
    uint16_t *sid_mask;

    if (cmd[7] > 15u || cmd[0] > 1u) {
        status = 18u;
        goto complete;
    }

    uint8_t *env = (uint8_t *)p_llm_env;
    if (env[215] == 1u) {
        status = 12u;
        goto complete;
    }
    env[215] = 2u;

    count = ((uint32_t (*)(void))initial_ip[1296u / 4u])();
    config = ((const uint8_t *(*)(void))r_plf_funcs_p[56u / 4u])();
    if (count < config[13]) {
        status = 12u;
        goto complete;
    }

    slot = ((uint32_t (*)(const uint8_t *, uint32_t))
                r_ip_funcs_p[1224u / 4u])(address, cmd[0]);
    if (slot <= 11u) {
        entry = (uint8_t *)p_llm_env + 36u + 10u * slot;
        if ((entry[9] & 4u) != 0u &&
            ((*(const uint16_t *)(entry + 6) >> (cmd[7] & 31u)) & 1u) != 0u) {
            status = 18u;
            goto complete;
        }
    } else {
        slot = ((uint32_t (*)(void))r_ip_funcs_p[1220u / 4u])();
        if (slot == 12u) {
            status = 7u;
            goto complete;
        }
    }

    entry = (uint8_t *)p_llm_env + 36u + 10u * slot;
    {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(entry, address, 6u);
    }

    entry = (uint8_t *)p_llm_env + 36u + 10u * slot;
    entry[8] = cmd[0];
    sid_mask = (uint16_t *)(entry + 6);
    *sid_mask = (uint16_t)(*sid_mask | (UINT32_C(1) << (cmd[7] & 31u)));
    entry[9] |= 5u;

    /* r_llm_is_dev_synced(addr, addr_type, adv_sid) */
    if (((uint32_t (*)(const uint8_t *, uint32_t, uint32_t))
             r_ip_funcs_p[1244u / 4u])(address, cmd[0], cmd[7]) == 0u) {
        ((void (*)(uint32_t, const uint8_t *, uint32_t, uint32_t))
             r_ip_funcs_p[600u / 4u])(slot, address, cmd[0], cmd[7]);
    }
    status = 0u;

complete:
    ((void (*)(uint32_t, uint32_t))r_ip_funcs_p[1208u / 4u])(opcode, status);
    return 0u;
}
