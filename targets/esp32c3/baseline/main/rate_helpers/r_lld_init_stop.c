/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_init_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*init_stop_callback)(void);

uint32_t r_lld_init_stop(void)
{
    ((init_stop_callback)r_osi_funcs_p[5])();

    uint32_t status = 12;
    if (*(const alias_u32 *)(const void *)lld_init_env != 0) {
        ((init_stop_callback)r_ip_funcs_p[277])();
        status = 0;
    }

    ((init_stop_callback)r_osi_funcs_p[6])();
    return status;
}
