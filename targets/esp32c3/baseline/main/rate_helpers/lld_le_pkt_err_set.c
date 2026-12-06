/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint16_t lld_le_pkt_env[24];

uint32_t lld_le_pkt_err_set(uint32_t link_id, uint32_t packet_index)
{
    typedef void (*assert_param_fn)(uint32_t, uint32_t, const char *, uint32_t);
    typedef uint32_t (*get_base_fn)(uint32_t);

    if (link_id >= 12u)
        ((assert_param_fn)r_plf_funcs_p[3])(link_id, 12u, "lld.c", 717u);

    uint32_t base = ((get_base_fn)r_plf_funcs_p[47])(0x1000u);
    uint32_t address = base + 20u * packet_index + 2u;
    uint16_t status = *(const volatile uint16_t *)(uintptr_t)address;

    if ((status & 1u) != 0)
        ++lld_le_pkt_env[2u * link_id];
    if ((status & 8u) != 0)
        ++lld_le_pkt_env[2u * link_id + 1u];

    return base;
}
