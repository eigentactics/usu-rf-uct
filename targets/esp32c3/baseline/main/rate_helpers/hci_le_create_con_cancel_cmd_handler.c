/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_create_con_cancel_cmd_handler(void *, uint32_t);

typedef const uint8_t *(*plf_lookup_fn)(void *, uint32_t);
typedef void (*ip_complete_fn)(uint32_t, uint32_t);

uint32_t hci_le_create_con_cancel_cmd_handler(void *param, uint32_t opcode)
{
    const uint8_t *state =
        ((plf_lookup_fn)r_plf_funcs_p[240 / 4])(param, opcode);

    if (state[34] != 0)
        return f_hci_le_create_con_cancel_cmd_handler(param, opcode);

    ((ip_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, 12u);
    return 0;
}
