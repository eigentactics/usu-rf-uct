/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;

typedef uint32_t (*plf_map_fn)(uint32_t);

static uint32_t store_halfword(uint32_t offset, uint16_t value)
{
    plf_map_fn map = (plf_map_fn)r_plf_funcs_p[47];
    uint32_t address = map(1024u) + offset;
    *(volatile uint16_t *)(uintptr_t)address = value;
    return address;
}

uint32_t r_lld_con_enc_key_load(uint32_t link_id, uint32_t key_addr,
                               uint32_t iv_addr)
{
    const uint8_t *entry = lld_con_env + (link_id << 2);
    if ((entry[0] | entry[1] | entry[2] | entry[3]) == 0)
        return link_id;

    uint32_t base = link_id * 90u;

    for (uint32_t offset = 68u; offset < 80u; offset += 2u)
        store_halfword(base + offset, 0);

    for (uint32_t i = 0; i < 8u; i += 2u) {
        const volatile uint8_t *p =
            (const volatile uint8_t *)(uintptr_t)(iv_addr + i);
        uint16_t high = p[1];
        uint16_t low = p[0];
        store_halfword(base + 60u + i, (uint16_t)((high << 8) | low));
    }

    uint32_t address = 0;
    for (uint32_t i = 0; i < 16u; i += 2u) {
        const volatile uint8_t *p =
            (const volatile uint8_t *)(uintptr_t)(key_addr + 14u - i);
        uint16_t high = p[0];
        uint16_t low = p[1];
        address = store_halfword(base + 44u + i,
                                 (uint16_t)((high << 8) | low));
    }

    return address;
}
