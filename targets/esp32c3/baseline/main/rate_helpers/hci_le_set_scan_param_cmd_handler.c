/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_set_scan_param_cmd_handler(uint32_t, uint32_t);

uint32_t hci_le_set_scan_param_cmd_handler(uint32_t param, uint32_t opcode)
{
    typedef const uint8_t *(*config_fn)(uint32_t, uint32_t);
    typedef void (*completion_fn)(uint32_t, uint32_t);

    const uint8_t *config =
        ((config_fn)r_plf_funcs_p[240 / 4])(param, opcode);

    if (config[35] != 0)
        return f_hci_le_set_scan_param_cmd_handler(param, opcode);

    ((completion_fn)r_ip_funcs_p[1208 / 4])(opcode, 12);
    return 0;
}
