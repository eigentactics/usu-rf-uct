/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void rw_rf_le_enter_test_mode(void);

uint32_t f_hci_le_enh_rx_test_cmd_handler(uint32_t param_addr, uint32_t opcode)
{
    typedef uint32_t (*test_allowed_fn)(uint32_t, uint32_t);
    typedef uint32_t (*test_start_fn)(void *);
    typedef void (*cmd_complete_fn)(uint32_t, uint32_t);

    const uint8_t *params = (const uint8_t *)(uintptr_t)param_addr;
    uint32_t status;

    if (((test_allowed_fn)r_ip_funcs_p[1292 / 4])(param_addr, opcode) == 0) {
        status = 0x0c;
    } else if (params[0] > 39 ||
               (uint8_t)(params[1] - 1u) > 2 ||
               params[2] > 1) {
        status = 0x12;
    } else {
        _Alignas(4) uint8_t test_params[8];

        rw_rf_le_enter_test_mode();
        test_params[0] = 0;
        test_params[1] = params[0];
        test_params[4] = params[1];
        status = ((test_start_fn)r_ip_funcs_p[536 / 4])(test_params);
    }

    ((cmd_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
