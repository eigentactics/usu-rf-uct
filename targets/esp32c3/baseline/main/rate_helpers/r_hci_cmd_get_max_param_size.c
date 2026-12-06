/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_hci_cmd_get_max_param_size(uint32_t opcode)
{
    /* r_ip_funcs_p[36] = r_hci_look_for_cmd_desc(opcode): retail forwards entry a0. */
    typedef const unsigned char *(*lookup_fn)(uint32_t);
    const unsigned char *params = ((lookup_fn)r_ip_funcs_p[36])(opcode);

    return params != 0 ? (uint32_t)params[3] : UINT32_C(255);
}
