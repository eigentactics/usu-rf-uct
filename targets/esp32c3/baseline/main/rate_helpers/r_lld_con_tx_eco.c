/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t r_lld_con_tx(uint32_t);

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint32_t (*word_call)(uint32_t);

uint32_t r_lld_con_tx_eco(uint32_t link_id)
{
    uint32_t link_offset = link_id << 2;
    uint32_t env_addr = *(const volatile u32_alias *)(uintptr_t)
        ((uint32_t)(uintptr_t)lld_con_env + link_offset);
    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)env_addr;
    volatile u16_alias *flags = (volatile u16_alias *)(env + 132);

    uint16_t initial_flags = *flags;
    uint32_t group = env[142];
    uint32_t index = env[144];

    if (initial_flags & 0x8000u) {
        void *volatile *plf = *(void **volatile *)&r_plf_funcs_p;
        uint32_t base = ((word_call)plf[47])(0x1400u);
        uint32_t desc_offset = ((group * 9u + index) & 0xffu) * 14u;

        if (*(const volatile u16_alias *)(uintptr_t)
                (base + desc_offset) & 0x8000u) {
            plf = *(void **volatile *)&r_plf_funcs_p;
            base = ((word_call)plf[47])(0x1400u);

            plf = *(void **volatile *)&r_plf_funcs_p;
            uint16_t desc = *(const volatile u16_alias *)(uintptr_t)
                (base + desc_offset);
            base = ((word_call)plf[47])(0x1400u);

            *(volatile u16_alias *)(uintptr_t)(base + desc_offset) =
                (uint16_t)(desc & 0x7fffu);
            *flags = (uint16_t)(*flags | 0x0800u);
        }
    }

    uint32_t tx_result = r_lld_con_tx(link_id);
    void *volatile *ip = *(void **volatile *)&r_ip_funcs_p;
    uint32_t record_addr = ((word_call)ip[583])(tx_result) + link_offset;
    volatile uint8_t *record = (volatile uint8_t *)(uintptr_t)record_addr;

    if (record[0] != 0 && record[2] == 0) {
        uint32_t expected = link_id * 9u + env[144];
        if (expected == record[1])
            record[2] = 1;
    }

    return record_addr;
}
