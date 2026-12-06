/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_sync_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint32_t (*rx_handler_t)(uint32_t);
typedef uint32_t (*assert_handler_t)(uint32_t, const char *, uint32_t);

uint32_t r_lld_sync_frm_rx_isr(uint32_t sync_id)
{
    const alias_u32 *slot =
        (const alias_u32 *)(lld_sync_env + (sync_id << 2));

    if (*slot != 0) {
        rx_handler_t handler = (rx_handler_t)r_ip_funcs_p[87];
        return handler(sync_id);
    }

    assert_handler_t handler = (assert_handler_t)r_plf_funcs_p[2];
    return handler(0, "lld_sync.c", 1120);
}
