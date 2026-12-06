/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t (*plf_address_fn)(uint32_t);

uint32_t r_lld_con_rx_enc(uint32_t link_id, uint32_t enable)
{
    const uintptr_t env_slot = (uintptr_t)lld_con_env + (link_id << 2);
    const uint32_t env = *(const alias_u32 *)env_slot;

    if (env == 0)
        return link_id;

    const uint32_t offset = link_id * 90u + 2u;
    plf_address_fn get_address = (plf_address_fn)r_plf_funcs_p[47];
    uint32_t address = get_address(1024u) + offset;
    uint16_t value = *(volatile alias_u16 *)(uintptr_t)address;

    value = (uint16_t)(((uint32_t)value & ~UINT32_C(0x100)) |
                       (enable << 8));

    get_address = (plf_address_fn)r_plf_funcs_p[47];
    address = get_address(1024u) + offset;
    *(volatile alias_u16 *)(uintptr_t)address = value;

    volatile alias_u16 *flags =
        (volatile alias_u16 *)(uintptr_t)(env + 132u);
    const uint16_t old_flags = *flags;
    *flags = (uint16_t)(((uint32_t)old_flags & ~UINT32_C(0x20)) |
                        (enable << 5));

    return address;
}
