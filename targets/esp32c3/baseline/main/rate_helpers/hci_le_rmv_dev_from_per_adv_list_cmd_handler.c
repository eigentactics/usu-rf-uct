/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_rmv_dev_from_per_adv_list_cmd_handler(
    uint32_t, uint32_t);

uint32_t hci_le_rmv_dev_from_per_adv_list_cmd_handler(uint32_t arg0,
                                                    uint32_t arg1)
{
    typedef const uint8_t *(*get_config_fn)(uint32_t, uint32_t);
    typedef void (*send_status_fn)(uint32_t, uint32_t);

    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[240 / 4];
    const uint8_t *config = get_config(arg0, arg1);

    if (config[24] != 0)
        return f_hci_le_rmv_dev_from_per_adv_list_cmd_handler(arg0, arg1);

    send_status_fn send_status = (send_status_fn)r_ip_funcs_p[1208 / 4];
    send_status(arg1, 12);
    return 0;
}
