/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern uint8_t lld_scan_sync_env[];

typedef void *scan_env_slot_t __attribute__((__may_alias__));
typedef void (*osi_callback_t)(void);
typedef void (*module_callback_t)(void *);

uint32_t r_lld_scan_create_sync_cancel(void)
{
    ((osi_callback_t)r_osi_funcs_p[5])();

    scan_env_slot_t *slot = (scan_env_slot_t *)(void *)lld_scan_sync_env;
    void *env = *slot;
    uint32_t status = 12;

    if (env != 0) {
        ((module_callback_t)r_modules_funcs_p[68])(env);
        *slot = 0;
        status = 0;
    }

    ((osi_callback_t)r_osi_funcs_p[6])();
    return status;
}
