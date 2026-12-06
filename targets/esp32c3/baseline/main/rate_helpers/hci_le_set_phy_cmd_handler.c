/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_set_phy_cmd_handler(void *, uint32_t, uint32_t);

uint32_t hci_le_set_phy_cmd_handler(void *param, uint32_t arg1, uint32_t arg2)
{
    typedef const uint8_t *(*platform_fn)(void *, uint32_t, uint32_t);
    typedef void (*forward_fn)(void *, uint32_t, uint32_t);

    const uint8_t *config =
        ((platform_fn)r_plf_funcs_p[240 / 4])(param, arg1, arg2);

    if (config[24] != 0)
        return f_hci_le_set_phy_cmd_handler(param, arg1, arg2);

    ((forward_fn)r_ip_funcs_p[1588 / 4])(param, arg2, 12);
    return 0;
}
