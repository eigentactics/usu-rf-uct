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

#define U8(addr)  (*(volatile uint8_t *)(uintptr_t)(addr))
#define U16(addr) (*(volatile alias_u16 *)(uintptr_t)(addr))
#define U32(addr) (*(volatile alias_u32 *)(uintptr_t)(addr))

uint32_t r_lld_con_llcp_tx(uint32_t link_id, uint32_t packet)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    uint32_t result = 12;

    ((void (*)(void))r_osi_funcs_p[20 / 4])();

    uintptr_t slot = (uintptr_t)lld_con_env + (link_id << 2);
    uintptr_t env = U32(slot);

    if (env != 0) {
        if (U32(env + 36) != 0) {
            ((void (*)(const char *, const char *, uint32_t))
                r_plf_funcs_p[8 / 4])(0, "lld_con.c", 4012);
        }

        uint16_t flags = U16(env + 132);
        U32(env + 36) = packet;
        U16(env + 132) = (uint16_t)(flags | 8u);
        ((void (*)(uint32_t))r_ip_funcs_p[976 / 4])(link_id);

        result = 0;
        if (U8(env + 143) == 0 &&
            (U16(env + 132) & 1u) != 0 &&
            U8(env + 150) != 0) {
            uint32_t current_env = U32(slot);
            uint32_t now = ((uint32_t (*)(void))r_ip_funcs_p[612 / 4])();
            uint32_t anchor = U32(env + 72);
            uint32_t interval = U32(env + 100);

            if (((anchor - now) & clock_mask) > interval) {
                ((void (*)(uint32_t, uint32_t))
                    r_ip_funcs_p[1720 / 4])(current_env, 0);

                for (;;) {
                    anchor = U32(env + 72);
                    interval = U32(env + 100);
                    if (((anchor - now) & clock_mask) <= interval)
                        break;

                    if (U16(env + 126) == 0) {
                        ((void (*)(const char *, const char *, uint32_t))
                            r_plf_funcs_p[8 / 4])(0, "lld_con.c", 4040);
                    }

                    anchor = U32(env + 72);
                    interval = U32(env + 100);
                    U32(env + 72) = (anchor - interval) & clock_mask;
                    uint16_t counter = U16(env + 126);
                    U16(env + 126) = (uint16_t)(counter - 1u);
                }

                ((void (*)(uint32_t, uint32_t, uint32_t))
                    r_ip_funcs_p[936 / 4])(link_id, now, 0);
            }
        }
    }

    ((void (*)(void))r_osi_funcs_p[24 / 4])();
    return result;
}
