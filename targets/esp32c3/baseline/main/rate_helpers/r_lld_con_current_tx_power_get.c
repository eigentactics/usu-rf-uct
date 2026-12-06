/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t lld_con_env[];
extern uint8_t rwip_rf[];

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef void (*critical_fn)(void);
typedef uint32_t (*exchange_memory_fn)(uint32_t);
typedef uint32_t (*tx_power_fn)(uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_con_current_tx_power_get(uint32_t link_id, uint32_t phy)
{
    uint32_t result;

    ((critical_fn)r_osi_funcs_p[5])();

    uintptr_t env_slot = (uintptr_t)lld_con_env + (link_id << 2);
    uint32_t env = *(const alias_u32 *)env_slot;
    void **plf = r_plf_funcs_p;

    if (env != 0u) {
        uint32_t base = ((exchange_memory_fn)plf[47])(1024u);
        uint32_t target = *(const alias_u32 *)(const void *)(rwip_rf + 20u);
        uintptr_t address = base + link_id * 90u + 24u;
        uint16_t power_word = *(const volatile uint16_t *)address;

        result = ((tx_power_fn)(uintptr_t)target)(power_word & 0xffu, phy);
    } else {
        ((assert_fn)plf[3])(link_id, 0u, "lld_con.c", 0x123du);
        result = 0u;
    }

    ((critical_fn)r_osi_funcs_p[6])();
    return result;
}
