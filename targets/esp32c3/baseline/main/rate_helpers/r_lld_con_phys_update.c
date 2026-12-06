/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t byte_tx_time[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

typedef void (*critical_fn)(void);
typedef void (*update_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_con_phys_update(uint32_t link_id, uint32_t tx_rate,
                              uint32_t rx_rate, uint32_t instant)
{
    uint32_t status = 12;

    ((critical_fn)r_osi_funcs_p[5])();

    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)
        *(const volatile u32_alias *)(lld_con_env + (link_id << 2));

    if (env != 0) {
        uint32_t pending = env[70];

        if (pending != 0) {
            ((report_fn)r_plf_funcs_p[3])(pending, 0, "lld_con.c", 0x1107);
        } else {
            uint32_t current_rate = env[148];

            env[70] = 3;
            *(volatile u16_alias *)(env + 68) = (uint16_t)instant;
            env[52] = (uint8_t)tx_rate;
            env[53] = (uint8_t)rx_rate;

            uint16_t new_time = *(const volatile u16_alias *)
                (byte_tx_time + (tx_rate << 1));
            uint16_t current_time = *(const volatile u16_alias *)
                (byte_tx_time + (current_rate << 1));

            if (current_time < new_time) {
                void **ip_funcs = r_ip_funcs_p;
                uint32_t arg = *(const volatile u32_alias *)(env + 100);
                ((update_fn)ip_funcs[241])(link_id, tx_rate, arg);
            }

            status = 0;
        }
    }

    ((critical_fn)r_osi_funcs_p[6])();
    return status;
}
