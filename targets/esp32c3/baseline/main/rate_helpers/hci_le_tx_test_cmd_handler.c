/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_tx_test_cmd_handler(uint32_t, uint32_t);

uint32_t hci_le_tx_test_cmd_handler(uint32_t param, uint32_t opcode)
{
    typedef const uint8_t *(*get_config_fn)(uint32_t, uint32_t);
    typedef void (*send_complete_fn)(uint32_t, uint32_t);

    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[240u / 4u];
    const uint8_t *config = get_config(param, opcode);

    if (config[31] != 0)
        return f_hci_le_tx_test_cmd_handler(param, opcode);

    /*
     * Use the supplied helper body here. Its dump is labeled as an RX
     * helper, so equivalence on this branch assumes the TX helper shares
     * that body.
     */
    send_complete_fn send_complete =
        (send_complete_fn)r_ip_funcs_p[1208u / 4u];
    send_complete(opcode, 12u);
    return 0u;
}
