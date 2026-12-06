/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_llc_hci_command_handler_get(uint32_t opcode)
{
    typedef uint32_t (*handler_fn)(uint32_t);
    handler_fn handler = (handler_fn)r_ip_funcs_p[569];
    return handler(opcode);
}
