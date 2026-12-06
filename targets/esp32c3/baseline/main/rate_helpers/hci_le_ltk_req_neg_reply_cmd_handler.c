/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_ltk_req_neg_reply_cmd_handler(void *, uint32_t,
                                                       uint32_t);

uint32_t hci_le_ltk_req_neg_reply_cmd_handler(void *param, uint32_t arg1,
                                             uint32_t arg2)
{
    typedef const uint8_t *(*get_config_fn)(void *, uint32_t, uint32_t);
    typedef void (*ip_handler_fn)(void *, uint32_t, uint32_t);

    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[240 / 4];
    const uint8_t *config = get_config(param, arg1, arg2);

    if (config[32] != 0)
        return f_hci_le_ltk_req_neg_reply_cmd_handler(param, arg1, arg2);

    ip_handler_fn ip_handler = (ip_handler_fn)r_ip_funcs_p[1584 / 4];
    ip_handler(param, arg2, 12);
    return 0;
}
