/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void *p_llm_env;
extern void lld_peer_rpa_to_id(uint8_t *addr, uint8_t *addr_type);

uint32_t hci_le_add_dev_to_wlst_cmd_handler(uint32_t command,
                                           uint32_t opcode)
{
    typedef uint32_t (*query_fn)(void);
    typedef uint32_t (*lookup_fn)(uint8_t *, uint32_t);
    typedef void (*add_fn)(uint32_t, uint8_t *, uint32_t);
    typedef void (*complete_fn)(uint32_t, uint32_t);

    const uint8_t *params = (const uint8_t *)(uintptr_t)command;
    uint32_t status = 12;

    if (((query_fn)r_ip_funcs_p[1288 / 4])() != 0) {
        uint8_t addr_type = params[0];
        _Alignas(8) uint8_t addr[6];
        uint32_t index;

        status = 18;
        if ((uint8_t)(addr_type - 2) <= 252)
            goto complete;

        void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
        copy_bytes(addr, params + 1, sizeof addr);
        lld_peer_rpa_to_id(addr, &addr_type);

        index = ((lookup_fn)r_ip_funcs_p[1224 / 4])(addr, addr_type);
        if (index <= 11) {
            status = 0;
            if (((uint8_t *)p_llm_env)[10 * index + 45] & 2)
                goto complete;
        } else {
            index = ((query_fn)r_ip_funcs_p[1220 / 4])();
            status = 7;
            if (index == 12)
                goto complete;
        }

        uint8_t *entry = (uint8_t *)p_llm_env + 10 * index;
        copy_bytes(entry + 36, addr, sizeof addr);
        entry[45] |= 3;
        entry[44] = addr_type;

        if (((lookup_fn)r_ip_funcs_p[1240 / 4])(addr, addr_type) == 0)
            ((add_fn)r_ip_funcs_p[700 / 4])(index, addr, addr_type);

        status = 0;
    }

complete:
    ((complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
