/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

extern volatile u32_alias lld_con_env[];

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_lld_con_tx_prog_new_packet_hack(uint32_t link_id,
                                             uint32_t opcode);
extern uint32_t r_ble_log_internal_x3(uint32_t event, uint32_t arg1,
                                      uint32_t arg2, uint32_t arg3);

static inline uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile u16_alias *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile u32_alias *)addr;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile u16_alias *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile u32_alias *)addr = value;
}

uint32_t r_lld_con_tx_prog(uint32_t link_id)
{
    uintptr_t env = lld_con_env[link_id];
    uint32_t current = load32(env + 48u);

    if (current == 0u) {
        current = load32(env + 40u);
        store32(env + 48u, current);
        if (current != 0u) {
            store16(env + 130u, (uint16_t)(load16(current + 6u) & 0x3ffu));
        }
    }

    uint16_t flags = load16(env + 132u);
    current = load32(env + 48u);
    int data_pending = 0;

    if ((flags & 0x10u) != 0u && current != 0u) {
        data_pending = load16(env + 130u) != 0u ||
                       load32(current) != 0u;
    }

    uint32_t control = load32(env + 36u);
    if (control != 0u || data_pending) {
        if (load8(env + 146u) == 2u) {
            uint32_t group = load8(env + 142u);
            uint32_t slot = (load8(env + 145u) + 1u) & 1u;
            uint32_t offset = 14u * (uint8_t)(9u * group + slot);
            uintptr_t base = r_emi_get_mem_addr_by_offset(0x1400u);

            if ((load16(base + offset) & 0x8000u) == 0u) {
                base = r_emi_get_mem_addr_by_offset(0x1400u);
                uint16_t value = load16(base + offset + 2u);
                base = r_emi_get_mem_addr_by_offset(0x1400u);
                store16(base + offset + 2u, (uint16_t)(value | 0x10u));
            }
        } else {
            uint32_t opcode = 35u;
            if (control != 0u) {
                uint16_t offset = load16(control + 4u);
                uintptr_t addr = r_emi_get_mem_addr_by_offset(offset);
                opcode = load8(addr);
            }
            r_lld_con_tx_prog_new_packet_hack(link_id, opcode);
        }
    }

    uint32_t remaining = load16(env + 130u);
    uint32_t state = load8(env + 146u);
    current = load32(env + 48u);
    control = load32(env + 36u);

    return r_ble_log_internal_x3(0x20e3010fu, control, current,
                                 remaining | (link_id << 16) | (state << 24));
}
