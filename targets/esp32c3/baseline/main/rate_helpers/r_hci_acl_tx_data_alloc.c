/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern uint8_t hci_tl_env[];

uint32_t r_hci_acl_tx_data_alloc(void *header, uint32_t length)
{
    typedef const uint8_t *(*get_config_fn)(void *, uint32_t);
    typedef uint32_t (*alloc_data_fn)(uint32_t);
    typedef uint8_t *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*send_msg_fn)(void *);

    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[8])(header, length);
    uint32_t raw_header = (uint32_t)(uintptr_t)header;

    if ((raw_header & UINT32_C(0xfff)) >= config[0] ||
        (raw_header >> 14) != 0)
        return 0;

    /* Retail returns s0 here, which holds raw_header >> 14: zero on this path. */
    if (length > 251)
        return 0;

    uint32_t buffer = ((alloc_data_fn)r_ip_funcs_p[49])(length);
    if (buffer != 0)
        return buffer;

    uint8_t *message = ((alloc_msg_fn)r_modules_funcs_p[50])(0x1103, 0, 26, 1);
    message[0] = 1;
    ((send_msg_fn)r_ip_funcs_p[35])(message);
    hci_tl_env[23] = 1;

    return 0;
}
