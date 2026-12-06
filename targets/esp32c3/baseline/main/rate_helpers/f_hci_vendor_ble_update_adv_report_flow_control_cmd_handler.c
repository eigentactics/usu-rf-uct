/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t (*flow_update_fn)(uint32_t, uint32_t);
typedef uint32_t (*word_step_fn)(uint32_t);
typedef void (*word_finish_fn)(uint32_t);
typedef uint8_t *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(uint8_t *);

uint32_t f_hci_vendor_ble_update_adv_report_flow_control_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    uint32_t count = 0;

    (void)arg0;
    (void)arg2;

    if (arg1 != 0) {
        const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;
        count = (uint32_t)params[0] | ((uint32_t)params[1] << 8);
    }

    if (count != 0) {
        uint32_t result =
            ((flow_update_fn)(uintptr_t)r_ip_funcs_p[1324 / 4])(count, arg3);

        result = ((word_step_fn)(uintptr_t)r_ip_funcs_p[96 / 4])(result);
        ((word_finish_fn)(uintptr_t)r_ip_funcs_p[52 / 4])(result);
    } else {
        uint8_t *message =
            ((message_alloc_fn)(uintptr_t)r_modules_funcs_p[200 / 4])(
                0x1101u, arg3, 0xfd0au, 1u);

        message[0] = 0x12u;
        ((message_send_fn)(uintptr_t)r_ip_funcs_p[140 / 4])(message);
    }

    return 0;
}
