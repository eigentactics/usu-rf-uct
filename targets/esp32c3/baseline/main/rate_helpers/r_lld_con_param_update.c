/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_lld_con_param_update(uint32_t link_id, uint32_t arg1,
                                uint32_t arg2, uint32_t arg3,
                                uint32_t arg4, uint32_t arg5,
                                uint32_t arg6)
{
    uint32_t status = 12;

    ((void (*)(void))r_osi_funcs_p[5])();

    const uint32_t slot = link_id << 2;
    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)
        *(volatile const alias_u32 *)(lld_con_env + slot);

    if (env != 0) {
        uint8_t pending = env[70];

        if (pending != 0) {
            ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
                r_plf_funcs_p[3])(pending, 0, "lld_con.c", 0x1082u);
        } else {
            uint32_t previous = *(volatile const alias_u32 *)(env + 100);
            uint32_t scaled = arg3 << 2;

            env[70] = 1;
            *(volatile alias_u16 *)(env + 68) = (uint16_t)arg6;
            *(volatile alias_u16 *)(env + 64) = (uint16_t)(arg1 << 2);
            *(volatile alias_u16 *)(env + 60) = (uint16_t)(arg2 << 2);
            *(volatile alias_u32 *)(env + 52) = scaled;
            *(volatile alias_u16 *)(env + 62) = (uint16_t)arg4;
            *(volatile alias_u32 *)(env + 56) = arg5 << 5;

            if (scaled < previous && env[148] > 1)
                ((void (*)(uint32_t, uint32_t, uint32_t))r_ip_funcs_p[241])(
                    link_id, env[148], scaled);
        }

        *(volatile alias_u16 *)(env + 66) = 0;
        status = 0;
    }

    ((void (*)(void))r_osi_funcs_p[6])();
    return status;
}
