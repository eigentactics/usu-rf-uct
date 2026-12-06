/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_rd_per_adv_list_size_cmd_handler(uint32_t, uint32_t);

uint32_t hci_le_rd_per_adv_list_size_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    typedef const uint8_t *(*config_fn)(uint32_t, uint32_t);
    typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*send_fn)(void *);

    const uint8_t *config = ((config_fn)r_plf_funcs_p[60])(arg0, arg1);
    if (config[24] != 0)
        return f_hci_le_rd_per_adv_list_size_cmd_handler(arg0, arg1);

    uint8_t *event = ((alloc_fn)r_modules_funcs_p[50])(0x1101u, 0u, arg1, 2u);
    event[0] = 12u;
    event[1] = 0u;
    ((send_fn)r_ip_funcs_p[35])(event);
    return 0u;
}
