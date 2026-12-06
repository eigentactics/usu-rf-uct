/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;

typedef void (*osi_hook_t)(void);
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_lld_con_evt_sd_evt_time_get(uint32_t link_id,
                                       uint32_t out_time,
                                       uint32_t out_interval)
{
    ((osi_hook_t)r_osi_funcs_p[5])();

    uintptr_t slot = (uintptr_t)lld_con_env + (link_id << 2);
    uintptr_t env = *(const volatile alias_u32 *)slot;
    uint32_t status = 2;

    if (env != 0) {
        uint16_t time = *(const volatile alias_u16 *)(env + 120u);
        status = 255;

        if (time != 0 &&
            *(const volatile alias_u16 *)(env + 118u) != 0) {
            if (out_time != 0)
                *(volatile alias_u16 *)(uintptr_t)out_time = time;

            if (out_interval != 0) {
                uint16_t interval =
                    *(const volatile alias_u16 *)(env + 118u);
                *(volatile alias_u16 *)(uintptr_t)out_interval = interval;
            }

            status = 0;
        }
    }

    ((osi_hook_t)r_osi_funcs_p[6])();
    return status;
}
