/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *lld_sync_env[];
extern uint8_t sdk_cfg_priv_opts[];

extern uint32_t r_sch_arb_insert(void *element);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_lld_sync_trunc_ind(uint32_t index);
extern uint32_t r_ble_log_internal_x3(uint32_t event, uint32_t word1,
                                     uint32_t word2, uint32_t word3);

/* ESP32-C3 GCC: retain the aligned halfword and word accesses to raw storage. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint16_t load16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint32_t load32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static uint16_t emi_read16(uint32_t offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
    return load16((const void *)(base + offset));
}

static void emi_write16(uint32_t offset, uint16_t value)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
    *(volatile alias_u16 *)(base + offset) = value;
}

/* Valid inputs satisfy the original assertions. Their diagnostic paths
 * are omitted because the disassembly does not supply the .LC0 string.
 */
uint32_t r_lld_sync_insert(uint32_t index, volatile uint8_t *failed,
                           uint32_t window, uint32_t mode,
                           volatile uint8_t *inserted)
{
    uint8_t *element = lld_sync_env[index];
    volatile uint8_t *env = element;
    uint32_t index_bits = index << 16;

    if (r_sch_arb_insert(element) != 0u) {
        *failed = 1u;
        if (env[99] == 1u) {
            r_lld_sync_trunc_ind(index);
            env[99] = 0u;
        }

        uint32_t counter = load16(element + 74);
        uint32_t tag = env[22];
        uint32_t word2 = load32(element + 16);
        uint32_t word1 = load32(element + 4);
        return r_ble_log_internal_x3(0x6045015cu, word1, word2,
                                     counter | index_bits | (tag << 24));
    }

    uint32_t slot = index * 90u;
    emi_write16(slot + 4u, (uint16_t)(0x1000u | (mode << 4) | (mode << 2)));

    if (env[99] == 1u) {
        uint32_t channel = env[48];
        emi_write16(slot + 22u, (uint16_t)(0x4000u | channel));

        uint16_t interval = (uint16_t)(1650u - load16(element + 82));
        uint16_t old = emi_read16(slot + 40u);
        emi_write16(slot + 40u, (uint16_t)((old & 0xf800u) | interval));

        channel = env[48];
        old = emi_read16(slot + 38u);
        emi_write16(slot + 38u,
                    (uint16_t)((old & 0x03ffu) | (channel << 10)));
    } else {
        if (env[97] != 0u) {
            uint16_t instant = load16(element + 80);
            uint16_t counter = load16(element + 74);
            if ((uint16_t)(counter - instant) <= 0x7ffeu) {
                uint32_t hi = env[93];
                uint32_t lo = env[92];
                emi_write16(slot + 34u, (uint16_t)((hi << 8) | lo));

                hi = env[95];
                lo = env[94];
                emi_write16(slot + 36u, (uint16_t)((hi << 8) | lo));

                uint32_t map = env[96];
                uint16_t old = emi_read16(slot + 38u);
                emi_write16(slot + 38u,
                            (uint16_t)((old & 0xffe0u) | (map & 0x1fu)));
                env[97] = 0u;
            }
        }

        emi_write16(slot + 22u, 0xc000u);
        emi_write16(slot + 40u, 0x3e72u);
        emi_write16(slot + 70u, 0u);
    }

    uint32_t clock = load32(element + 16);
    uint32_t adjustment = load16(sdk_cfg_priv_opts + 50);
    uint32_t ticks = ((clock >> 1) - adjustment + 624u) / 625u;
    emi_write16(slot + 32u, (uint16_t)ticks);

    if (window < 0x4000u) {
        emi_write16(slot + 26u, (uint16_t)((window + 37u) >> 1));
    } else {
        uint32_t units = (window + 624u) / 625u;
        emi_write16(slot + 26u, (uint16_t)(0x8000u | units));
    }

    uint16_t event_counter = load16(element + 74);
    emi_write16(slot + 80u, event_counter);
    env[91] = 0u;
    *inserted = 1u;

    uint32_t counter = load16(element + 74);
    uint32_t tag = env[22];
    uint32_t word2 = load32(element + 16);
    uint32_t word1 = load32(element + 4);
    return r_ble_log_internal_x3(0x4045015bu, word1, word2,
                                 counter | index_bits | (tag << 24));
}
