/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_test_end_cmd_handler(uint32_t, uint32_t);

uint32_t hci_le_test_end_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    typedef const uint8_t *(*platform_fn)(uint32_t, uint32_t);
    typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*send_fn)(void *);

    const uint8_t *platform =
        ((platform_fn)r_plf_funcs_p[240 / 4])(arg0, arg1);

    if (platform[31] != 0)
        return f_hci_le_test_end_cmd_handler(arg0, arg1);

    uint8_t *response =
        ((alloc_fn)r_modules_funcs_p[200 / 4])(0x1101, 0, 0x201f, 4);

    response[0] = 0x0c;
    *(uint16_t *)(response + 2) = 0;

    ((send_fn)r_ip_funcs_p[140 / 4])(response);
    return 0;
}
