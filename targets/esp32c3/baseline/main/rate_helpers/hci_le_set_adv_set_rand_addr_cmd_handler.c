/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_set_adv_set_rand_addr_cmd_handler(void *, uint32_t);

typedef const unsigned char *(*platform_callback_t)(void *, uint32_t);
typedef void (*status_callback_t)(uint32_t, uint32_t);

uint32_t hci_le_set_adv_set_rand_addr_cmd_handler(void *cmd, uint32_t opcode)
{
    const unsigned char *config =
        ((platform_callback_t)r_plf_funcs_p[240 / 4])(cmd, opcode);

    if (config[24] != 0)
        return f_hci_le_set_adv_set_rand_addr_cmd_handler(cmd, opcode);

    ((status_callback_t)r_ip_funcs_p[1208 / 4])(opcode, 12);
    return 0;
}
