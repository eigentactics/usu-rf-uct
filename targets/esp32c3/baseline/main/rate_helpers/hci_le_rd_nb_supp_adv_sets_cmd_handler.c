/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_rd_nb_supp_adv_sets_cmd_handler(void *, uint32_t);

typedef const uint8_t *(*config_fn)(void *, uint32_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);

uint32_t hci_le_rd_nb_supp_adv_sets_cmd_handler(void *param, uint32_t opcode)
{
    const uint8_t *config = ((config_fn)r_plf_funcs_p[60])(param, opcode);

    if (config[24] != 0)
        return f_hci_le_rd_nb_supp_adv_sets_cmd_handler(param, opcode);

    uint8_t *response = ((alloc_fn)r_modules_funcs_p[50])(0x1101u, 0u, opcode, 2u);
    volatile uint8_t *payload = response;
    payload[1] = 0;
    payload[0] = 0x0c;
    ((send_fn)r_ip_funcs_p[35])(response);

    return 0;
}
