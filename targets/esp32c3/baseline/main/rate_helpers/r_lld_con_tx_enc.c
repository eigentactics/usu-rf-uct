/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t (*plf_fn)(uint32_t);

uint32_t r_lld_con_tx_enc(uint32_t link_id, uint32_t enable)
{
    uint32_t env = *(const volatile alias_u32 *)
        ((uintptr_t)lld_con_env + (link_id << 2));

    if (env == 0)
        return link_id;

    uint32_t offset = link_id * 90u + 2u;
    uint32_t addr = ((plf_fn)r_plf_funcs_p[47])(1024u) + offset;
    uint16_t ctrl = *(const volatile alias_u16 *)(uintptr_t)addr;
    ctrl = (uint16_t)((ctrl & ~0x0200u) | (enable << 9));

    addr = ((plf_fn)r_plf_funcs_p[47])(1024u) + offset;
    *(volatile alias_u16 *)(uintptr_t)addr = ctrl;

    volatile alias_u16 *flags =
        (volatile alias_u16 *)(uintptr_t)(env + 132u);
    *flags = (uint16_t)((*flags & ~0x0040u) | (enable << 6));

    return addr;
}
