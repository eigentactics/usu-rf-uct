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

#define U8_AT(base, offset)  (*(volatile uint8_t *)((base) + (offset)))
#define U16_AT(base, offset) (*(volatile alias_u16 *)((base) + (offset)))
#define U32_AT(base, offset) (*(volatile alias_u32 *)((base) + (offset)))

uint32_t r_lld_con_data_flow_set(uint32_t link_id, uint32_t enable)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    uint32_t status = 12;

    ((void (*)(void))r_osi_funcs_p[20 / 4])();

    uint8_t *slot = lld_con_env + (link_id << 2);
    uint8_t *env = (uint8_t *)(uintptr_t)U32_AT(slot, 0);

    if (env != 0) {
        uint16_t flags = U16_AT(env, 132);
        U16_AT(env, 132) =
            (uint16_t)((flags & ~UINT32_C(0x10)) | (enable << 4));
        status = 0;

        if (enable != 0) {
            ((void (*)(uint32_t))r_ip_funcs_p[976 / 4])(link_id);

            if (U8_AT(env, 146) != 0 &&
                U8_AT(env, 143) == 0 &&
                (U16_AT(env, 132) & 1u) != 0 &&
                U8_AT(env, 150) != 0) {
                void **ip = r_ip_funcs_p;
                void *event = (void *)(uintptr_t)U32_AT(slot, 0);
                uint32_t now = ((uint32_t (*)(void))ip[612 / 4])();
                uint32_t anchor = U32_AT(env, 72);
                uint32_t interval = U32_AT(env, 100);

                if (interval < ((anchor - now) & clock_mask)) {
                    ((void (*)(void *, uint32_t))
                        r_ip_funcs_p[1720 / 4])(event, 0);

                    for (;;) {
                        anchor = U32_AT(env, 72);
                        interval = U32_AT(env, 100);
                        if (interval >= ((anchor - now) & clock_mask)) {
                            ((void (*)(uint32_t, uint32_t, uint32_t))
                                r_ip_funcs_p[936 / 4])(link_id, now, 0);
                            break;
                        }

                        if (U16_AT(env, 126) == 0) {
                            ((void (*)(uint32_t, const char *, uint32_t))
                                r_plf_funcs_p[8 / 4])(0, "lld_con.c", 0x1049);
                        }

                        anchor = U32_AT(env, 72);
                        interval = U32_AT(env, 100);
                        U32_AT(env, 72) = (anchor - interval) & clock_mask;
                        uint16_t count = U16_AT(env, 126);
                        U16_AT(env, 126) = (uint16_t)(count - 1u);
                    }
                }
            }
        }
    }

    ((void (*)(void))r_osi_funcs_p[24 / 4])();
    return status;
}
