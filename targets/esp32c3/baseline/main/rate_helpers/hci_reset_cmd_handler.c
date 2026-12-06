/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void btdm_controller_on_reset(uint32_t, uint32_t);
extern void **r_ip_funcs_p;

uint32_t hci_reset_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    typedef void (*reset_complete_fn)(uint32_t, uint32_t);

    btdm_controller_on_reset(arg0, arg1);

    reset_complete_fn complete =
        (reset_complete_fn)r_ip_funcs_p[1208 / sizeof(void *)];
    complete(arg1, 0);

    return 0;
}
