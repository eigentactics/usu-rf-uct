/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void rw_rf_le_enter_test_mode(void);

typedef uint32_t (*test_check_fn)(uint32_t, uint32_t);
typedef uint32_t (*test_start_fn)(const uint8_t *);
typedef void (*command_complete_fn)(uint32_t, uint32_t);

uint32_t f_hci_le_tx_test_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)arg0;
    uint32_t status;

    if (((test_check_fn)r_ip_funcs_p[1292 / 4])(arg0, arg1) == 0) {
        status = 12;
    } else if (cmd[0] > 39 || cmd[2] > 7) {
        status = 18;
    } else {
        uint8_t params[5];

        rw_rf_le_enter_test_mode();
        params[0] = 1;
        params[1] = cmd[0];
        params[2] = cmd[1];
        params[3] = cmd[2];
        params[4] = 1;
        status = ((test_start_fn)r_ip_funcs_p[536 / 4])(params);
    }

    ((command_complete_fn)r_ip_funcs_p[1208 / 4])(arg1, status);
    return 0;
}
