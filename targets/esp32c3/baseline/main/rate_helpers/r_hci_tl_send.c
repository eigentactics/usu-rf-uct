/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

uint32_t r_hci_tl_send(uint32_t message)
{
    typedef void (*critical_fn)(void);
    typedef uint32_t (*check_fn)(uint32_t);
    typedef void (*enqueue_fn)(void *, uint32_t);
    typedef uint32_t (*trigger_fn)(void);

    ((critical_fn)r_osi_funcs_p[5])();

    const uint8_t *msg = (const uint8_t *)(uintptr_t)message;
    const uint32_t id = (uint32_t)msg[4] | ((uint32_t)msg[5] << 8);

    if (id == UINT32_C(0x1106)) {
        ((enqueue_fn)r_modules_funcs_p[17])(hci_tl_env + 8, message);
    } else if (((check_fn)r_ip_funcs_p[2])(message) == 0) {
        ((enqueue_fn)r_modules_funcs_p[17])(hci_tl_env, message);
    }

    ((critical_fn)r_osi_funcs_p[6])();
    return ((trigger_fn)r_ip_funcs_p[27])();
}
