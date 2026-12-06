/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void rw_rf_le_exit_test_mode(void);

typedef uint32_t (*test_stop_fn)(void);
typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);

uint32_t f_hci_le_test_end_cmd_handler(void)
{
    uint32_t status = ((test_stop_fn)r_ip_funcs_p[540 / 4])();

    if (status == 0) {
        rw_rf_le_exit_test_mode();
    } else {
        msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
        uint8_t *event = alloc(0x1101, 0, 0x201f, 4);

        event[0] = (uint8_t)status;
        void **ip_funcs = r_ip_funcs_p;
        *(uint16_t *)(event + 2) = 0;
        ((msg_send_fn)ip_funcs[140 / 4])(event);
    }

    return 0;
}
