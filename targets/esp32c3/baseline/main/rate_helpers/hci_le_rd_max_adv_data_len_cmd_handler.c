/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_rd_max_adv_data_len_cmd_handler(void *, uint32_t);

uint32_t hci_le_rd_max_adv_data_len_cmd_handler(void *cmd, uint32_t opcode)
{
    typedef const uint8_t *(*get_config_fn)(void *, uint32_t);
    typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*send_fn)(void *);

    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[60])(cmd, opcode);

    if (config[24] != 0)
        return f_hci_le_rd_max_adv_data_len_cmd_handler(cmd, opcode);

    uint8_t *response =
        ((alloc_fn)r_modules_funcs_p[50])(0x1101u, 0u, opcode, 4u);

    response[0] = 12;
    void **ip_funcs = r_ip_funcs_p;
    *(uint16_t *)(response + 2) = 31;
    ((send_fn)ip_funcs[35])(response);

    return 0;
}
