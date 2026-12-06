/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_set_ext_adv_data_cmd_handler(void *, uint32_t);

uint32_t hci_le_set_ext_adv_data_cmd_handler(void *param, uint32_t opcode)
{
    typedef const uint8_t *(*config_fn)(void *, uint32_t);
    typedef void (*status_fn)(uint32_t, uint32_t);

    /* The first indirect call receives the original a0 and a1. */
    config_fn get_config = (config_fn)r_plf_funcs_p[240 / 4];
    const uint8_t *config = get_config(param, opcode);

    if (config[24] != 0)
        return f_hci_le_set_ext_adv_data_cmd_handler(param, opcode);

    status_fn send_status = (status_fn)r_ip_funcs_p[1208 / 4];
    send_status(opcode, 12);
    return 0;
}
