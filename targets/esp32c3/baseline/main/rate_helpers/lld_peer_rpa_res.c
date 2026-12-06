/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t lld_rpa_res(uint32_t, uint32_t);

typedef uint32_t (*plf_addr_fn)(uint32_t);

uint32_t lld_peer_rpa_res(uint32_t peer_addr, uint32_t index)
{
    uint32_t offset = index * UINT32_C(52);
    uint32_t base = ((plf_addr_fn)r_plf_funcs_p[47])(UINT32_C(0x0c60));
    uint16_t flags = *(const volatile uint16_t *)(uintptr_t)(base + offset);

    if ((flags & 2u) == 0)
        return 0;

    uint32_t irk_addr =
        ((plf_addr_fn)r_plf_funcs_p[47])((uint16_t)(UINT32_C(0x0c62) + offset));
    return lld_rpa_res(irk_addr, peer_addr);
}
