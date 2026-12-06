/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t lld_con_env[];
extern uint8_t lld_con_fake_rx[];
extern uint32_t r_lld_con_start(uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*ip_get_fn)(void);
typedef void (*ip_link_fn)(uint32_t);
typedef uint32_t (*ip_hook_fn)(uint32_t, uint8_t *, uint32_t, uint32_t);
typedef void (*plf_assert_fn)(uint32_t, const char *, uint32_t);

static inline void *ip_entry(uint32_t offset)
{
    return (*(void **volatile *)&r_ip_funcs_p)[offset / 4u];
}

static inline void report_index_assert(uint32_t line)
{
    void **table = *(void **volatile *)&r_plf_funcs_p;
    ((plf_assert_fn)table[2])(0u, "lld_con.c", line);
}

uint32_t r_lld_con_start_eco(uint32_t link_id, uint32_t params)
{
    uint8_t status = 12u;
    uint32_t base = ((ip_get_fn)ip_entry(2332u))();
    uint32_t value = ((ip_get_fn)ip_entry(612u))();

    *(volatile alias_u32 *)(uintptr_t)(base + 80u) = value;
    ip_link_fn first = (ip_link_fn)ip_entry(2008u);
    *(volatile alias_u16 *)(uintptr_t)(base + 40u + 2u * link_id) = 0u;
    first(link_id);
    ((ip_link_fn)ip_entry(2004u))(link_id);

    if (((ip_hook_fn)ip_entry(2088u))(1u, &status, link_id, params) != 0u)
        return status;

    uint32_t result = r_lld_con_start(link_id, params);
    status = (uint8_t)result;

    if (result == 0u) {
        uint32_t offset = 4u * link_id;
        uint32_t env = *(volatile alias_u32 *)(lld_con_env + offset);

        if (env != 0u) {
            *(volatile alias_u16 *)(uintptr_t)(env + 152u) = UINT16_MAX;
            *(volatile alias_u32 *)(lld_con_fake_rx + offset) = 0u;

            uint8_t mode = *(volatile uint8_t *)(uintptr_t)(env + 147u);
            if (mode == 2u || mode == 3u) {
                if (link_id > 11u)
                    report_index_assert(0x29bbu);

                volatile uint32_t *reg =
                    (volatile uint32_t *)(uintptr_t)(0x6003132cu + offset);
                value = *reg;
                *reg = (value & 0xfffffff0u) | 14u;

                if (link_id > 11u)
                    report_index_assert(0x295au);

                value = *reg;
                *reg = (value & 0xdfffffffu) | 0x20000000u;
            }
        }
    }

    (void)((ip_hook_fn)ip_entry(2088u))(0u, &status, link_id, params);
    return status;
}
