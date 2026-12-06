/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_clear_per_adv_list_cmd_handler(uint32_t, uint32_t);

uint32_t hci_le_clear_per_adv_list_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    typedef const uint8_t *(*platform_fn)(uint32_t, uint32_t);
    typedef void (*completion_fn)(uint32_t, uint32_t);

    platform_fn get_config = (platform_fn)r_plf_funcs_p[240 / 4];
    const uint8_t *config = get_config(arg0, arg1);

    if (config[24] != 0)
        return f_hci_le_clear_per_adv_list_cmd_handler(arg0, arg1);

    completion_fn complete = (completion_fn)r_ip_funcs_p[1208 / 4];
    complete(arg1, 12u);
    return 0u;
}
