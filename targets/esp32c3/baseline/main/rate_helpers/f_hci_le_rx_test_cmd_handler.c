/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void rw_rf_le_enter_test_mode(void);

uint32_t f_hci_le_rx_test_cmd_handler(uint32_t command, uint32_t opcode)
{
    typedef uint32_t (*test_allowed_fn)(void);
    typedef uint32_t (*test_start_fn)(void *);
    typedef void (*command_complete_fn)(uint32_t, uint32_t);

    const volatile uint8_t *const channel =
        (const volatile uint8_t *)(uintptr_t)command;
    uint32_t status;

    if (!((test_allowed_fn)r_ip_funcs_p[1292 / 4])()) {
        status = 12;
    } else if (*channel > 39) {
        status = 18;
    } else {
        _Alignas(4) uint8_t params[8];

        rw_rf_le_enter_test_mode();
        params[0] = 0;
        params[1] = *channel;
        params[4] = 1;
        status = ((test_start_fn)r_ip_funcs_p[536 / 4])(params);
    }

    ((command_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
