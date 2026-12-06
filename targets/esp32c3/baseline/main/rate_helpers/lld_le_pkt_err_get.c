/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t lld_le_pkt_env[48];

typedef void (*assert_cb_t)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint16_t pkt_halfword_t __attribute__((__may_alias__));

uint32_t lld_le_pkt_err_get(uint32_t index, uint32_t errors_out,
                            uint32_t reserved_out)
{
    if (index > 11u) {
        ((assert_cb_t)r_plf_funcs_p[3])(index, 12u, "lld.c", 702u);
    }

    if (errors_out != 0u) {
        uintptr_t address = (uintptr_t)lld_le_pkt_env + (index << 2);
        const volatile pkt_halfword_t *entry =
            (const volatile pkt_halfword_t *)address;
        uint32_t high = entry[0];
        uint32_t low = entry[1];

        *(volatile uint32_t *)(uintptr_t)errors_out = (high << 16) | low;
    }

    if (reserved_out != 0u) {
        *(volatile uint32_t *)(uintptr_t)reserved_out = 0u;
    }

    return 0u;
}
