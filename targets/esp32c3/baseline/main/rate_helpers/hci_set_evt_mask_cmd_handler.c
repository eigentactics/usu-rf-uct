/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t hci_set_evt_mask_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    typedef uint32_t (*first_fn)(uint32_t, uint32_t);
    typedef void (*second_fn)(uint32_t, uint32_t);

    uint32_t result = ((first_fn)r_ip_funcs_p[128 / sizeof(void *)])(arg0, 3);
    ((second_fn)r_ip_funcs_p[1208 / sizeof(void *)])(arg1, result);

    return 0;
}
