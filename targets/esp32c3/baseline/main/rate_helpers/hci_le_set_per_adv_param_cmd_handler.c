/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_set_per_adv_param_cmd_handler(void *, uint32_t);

uint32_t hci_le_set_per_adv_param_cmd_handler(void *param, uint32_t opcode)
{
    typedef const unsigned char *(*get_config_fn)(void *, uint32_t);
    typedef void (*send_status_fn)(uint32_t, uint32_t);

    const unsigned char *config =
        ((get_config_fn)r_plf_funcs_p[240 / 4])(param, opcode);

    if (config[24] != 0)
        return f_hci_le_set_per_adv_param_cmd_handler(param, opcode);

    ((send_status_fn)r_ip_funcs_p[1208 / 4])(opcode, 12);
    return 0;
}
