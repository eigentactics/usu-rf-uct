/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

/* The signature below represents the five RV32 ILP32 argument words. */
typedef void (*enc_dispatch_fn)(uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t);

uint32_t f_hci_le_enc_cmd_handler(uint32_t cmd)
{
    void **ip_funcs = r_ip_funcs_p;
    void **modules_funcs = r_modules_funcs_p;
    uint32_t callback = (uint32_t)(uintptr_t)ip_funcs[1276u / 4u];
    enc_dispatch_fn dispatch = (enc_dispatch_fn)modules_funcs[812u / 4u];

    dispatch(cmd, cmd + 16u, 1u, callback, 0u);
    return 0u;
}
