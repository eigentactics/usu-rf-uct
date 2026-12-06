/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t hci_unknown_hci_cmd_handler(uint32_t arg0, uint32_t arg1,
                                     uint32_t arg2, uint32_t arg3)
{
    typedef void (*callback_t)(uint32_t, uint32_t);

    (void)arg0;
    (void)arg1;
    (void)arg2;

    /* Byte offset 1208 is slot 302 on ILP32. */
    callback_t callback = (callback_t)r_ip_funcs_p[302];
    callback(arg3, 1u);
    return 0u;
}
