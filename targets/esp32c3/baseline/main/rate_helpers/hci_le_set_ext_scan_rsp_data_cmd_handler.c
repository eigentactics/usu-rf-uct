/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_set_ext_scan_rsp_data_cmd_handler(void *, uint32_t);

uint32_t hci_le_set_ext_scan_rsp_data_cmd_handler(void *param, uint32_t opcode)
{
    typedef const uint8_t *(*get_config_fn)(void *, uint32_t);
    typedef void (*send_status_fn)(uint32_t, uint32_t);

    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[60])(param, opcode);

    if (config[24] != 0)
        return f_hci_le_set_ext_scan_rsp_data_cmd_handler(param, opcode);

    ((send_status_fn)r_ip_funcs_p[302])(opcode, 12u);
    return 0u;
}
