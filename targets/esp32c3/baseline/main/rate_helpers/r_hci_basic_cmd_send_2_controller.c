/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_hci_basic_cmd_send_2_controller(uint32_t command)
{
    typedef uint32_t (*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*send_fn)(uint32_t);

    uint32_t message = ((alloc_fn)r_modules_funcs_p[50])(
        UINT32_C(0x1105), 0, command, 0);

    return ((send_fn)r_ip_funcs_p[34])(message);
}
