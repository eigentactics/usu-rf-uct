/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

uint32_t r_hci_acl_tx_data_received(void *header, uint32_t length,
                                     uint32_t data)
{
    if (hci_tl_env[23] != 0) {
        hci_tl_env[23] = 0;
        return (uint32_t)(uintptr_t)header;
    }

    typedef const uint8_t *(*get_config_fn)(void *, uint32_t, uint32_t);
    const uint8_t *config =
        ((get_config_fn)r_plf_funcs_p[8])(header, length, data);
    uint32_t handle = (uint32_t)(uintptr_t)header & 0xfffu;

    if (handle >= config[0]) {
        typedef uint32_t (*report_fn)(uint32_t, void *, const char *, uint32_t);
        return ((report_fn)r_plf_funcs_p[3])(length, header, "hci_tl.c", 1911u);
    }

    typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*send_fn)(void *);

    void *message = ((alloc_fn)r_modules_funcs_p[50])(
        0x1106u, (uint16_t)((handle << 8) | 1u), 0u, 12u);
    volatile uint16_t *fields = message;
    fields[0] = (uint16_t)(uintptr_t)header;
    fields[1] = (uint16_t)length;

    void **modules = r_modules_funcs_p;
    fields[2] = length != 0 ? (uint16_t)data : 0;
    return ((send_fn)modules[56])(message);
}
