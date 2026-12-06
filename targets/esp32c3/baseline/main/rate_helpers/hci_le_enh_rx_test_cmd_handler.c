/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t f_hci_le_enh_rx_test_cmd_handler(uint32_t, uint32_t);

typedef const uint8_t *(*config_fn)(uint32_t, uint32_t);
typedef void (*test_complete_fn)(uint32_t, uint32_t);

uint32_t hci_le_enh_rx_test_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    const uint8_t *config = ((config_fn)r_plf_funcs_p[240 / 4])(arg0, arg1);

    if (config[31] != 0)
        return f_hci_le_enh_rx_test_cmd_handler(arg0, arg1);

    /* Use the helper body supplied in the prompt, whose dump is labeled
       hci_le_rx_test_cmd_handler.part.0 (without "_enh"). */
    ((test_complete_fn)r_ip_funcs_p[1208 / 4])(arg1, 12);
    return 0;
}
