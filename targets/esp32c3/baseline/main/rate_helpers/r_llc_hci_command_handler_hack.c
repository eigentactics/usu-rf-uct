/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*llc_hci_handler_t)(uint32_t, void *, uint32_t);
typedef llc_hci_handler_t (*llc_hci_lookup_t)(uint32_t);

uint32_t r_llc_hci_command_handler_hack(uint32_t unused0, void *param,
                                       uint32_t unused2, uint32_t opcode)
{
    (void)unused0;
    (void)unused2;

    llc_hci_lookup_t lookup = (llc_hci_lookup_t)r_ip_funcs_p[568];
    llc_hci_handler_t handler = lookup(opcode);
    if (handler == 0)
        return 0;

    void **table = r_ip_funcs_p;
    uint32_t id = *(const uint8_t *)param;
    llc_hci_handler_t pre = (llc_hci_handler_t)table[567];
    uint32_t result = pre(id, param, opcode);

    if (result == 0)
        return handler(id, param, opcode);

    return result == 1 ? 0u : 2u;
}
