/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_add_dev_to_per_adv_list_cmd_handler(uint32_t,
                                                           uint32_t);

uint32_t hci_le_add_dev_to_per_adv_list_cmd_handler(uint32_t arg0,
                                                  uint32_t arg1)
{
    typedef const uint8_t *(*platform_fn)(uint32_t, uint32_t);
    typedef void (*completion_fn)(uint32_t, uint32_t);

    const uint8_t *state =
        ((platform_fn)r_plf_funcs_p[240u / 4u])(arg0, arg1);

    if (state[24] != 0u)
        return f_hci_le_add_dev_to_per_adv_list_cmd_handler(arg0, arg1);

    ((completion_fn)r_ip_funcs_p[1208u / 4u])(arg1, 12u);
    return 0u;
}
