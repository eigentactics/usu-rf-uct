/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint32_t load32(const uint8_t *p)
{
    return *(const volatile alias_u32 *)p;
}

static uint16_t load16(const uint8_t *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint8_t load8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static void store32(uint8_t *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

static void store16(uint8_t *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

uint32_t r_lld_con_data_tx(uint32_t link_id, uint32_t tx_data)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    uint32_t status = 12;

    ((void (*)(void))r_osi_funcs_p[5])();

    const uint8_t *slot = lld_con_env + (link_id << 2);
    uint8_t *env = (uint8_t *)(uintptr_t)load32(slot);

    if (env != 0) {
        ((void (*)(void *, uint32_t))r_modules_funcs_p[17])(env + 40,
                                                          tx_data);
        store16(env + 132, (uint16_t)(load16(env + 132) | 8u));
        ((void (*)(uint32_t))r_ip_funcs_p[244])(link_id);

        status = 0;
        if (load8(env + 143) == 0 &&
            (load16(env + 132) & 1u) != 0 &&
            load8(env + 150) != 0) {
            void *current_env = (void *)(uintptr_t)load32(slot);
            uint32_t now = ((uint32_t (*)(void))r_ip_funcs_p[153])();
            uint32_t anchor = load32(env + 72);
            uint32_t interval = load32(env + 100);

            if (interval < ((anchor - now) & clock_mask)) {
                ((void (*)(void *, uint32_t))r_ip_funcs_p[430])(current_env,
                                                              0);
                for (;;) {
                    anchor = load32(env + 72);
                    interval = load32(env + 100);
                    if (interval >= ((anchor - now) & clock_mask)) {
                        ((void (*)(uint32_t, uint32_t, uint32_t))
                             r_ip_funcs_p[234])(link_id, now, 0);
                        break;
                    }

                    if (load16(env + 126) == 0) {
                        ((void (*)(uint32_t, const char *, uint32_t))
                             r_plf_funcs_p[2])(0, "lld_con.c", 0x1009);
                    }

                    anchor = load32(env + 72);
                    interval = load32(env + 100);
                    store32(env + 72, (anchor - interval) & clock_mask);
                    store16(env + 126, (uint16_t)(load16(env + 126) - 1u));
                }
            }
        }
    }

    ((void (*)(void))r_osi_funcs_p[6])();
    return status;
}
