/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_set_scan_en_cmd_handler(uint32_t, uint32_t);

uint32_t hci_le_set_scan_en_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    typedef const uint8_t *(*platform_fn)(uint32_t, uint32_t);
    typedef void (*ip_fn)(uint32_t, uint32_t);

    const uint8_t *config =
        ((platform_fn)r_plf_funcs_p[240 / 4])(arg0, arg1);

    if (config[35] != 0)
        return f_hci_le_set_scan_en_cmd_handler(arg0, arg1);

    ((ip_fn)r_ip_funcs_p[1208 / 4])(arg1, 12);
    return 0;
}
