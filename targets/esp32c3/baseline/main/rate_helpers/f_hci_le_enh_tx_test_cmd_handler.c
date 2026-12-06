/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void rw_rf_le_enter_test_mode(void);

uint32_t f_hci_le_enh_tx_test_cmd_handler(uint32_t param, uint32_t opcode)
{
    typedef uint32_t (*check_fn)(uint32_t, uint32_t);
    typedef uint32_t (*start_fn)(uint8_t *);
    typedef void (*complete_fn)(uint32_t, uint32_t);

    const volatile uint8_t *cmd = (const volatile uint8_t *)(uintptr_t)param;
    uint32_t status = 12;

    if (((check_fn)r_ip_funcs_p[1292 / 4])(param, opcode) != 0) {
        status = 18;
        if (cmd[0] <= 39 && cmd[2] <= 7 &&
            (uint8_t)(cmd[3] - 1) <= 3) {
            _Alignas(4) uint8_t test[5];

            rw_rf_le_enter_test_mode();
            test[0] = 1;
            test[1] = cmd[0];
            test[2] = cmd[1];
            test[3] = cmd[2];
            test[4] = cmd[3];

            status = ((start_fn)r_ip_funcs_p[536 / 4])(test);
        }
    }

    ((complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
