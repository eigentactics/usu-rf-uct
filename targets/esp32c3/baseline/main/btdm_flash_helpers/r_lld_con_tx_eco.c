/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Return declarations expose the raw RV32 a0 value. */
extern uint32_t r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uint32_t r_lld_con_tx(uint32_t link_id);
extern uint8_t *volatile lld_con_env[];

/*
 * Bind this reference to the original .LANCHOR1 storage. If the archive
 * leaves the anchor local, the link must expose an alias at that address.
 */
extern volatile uint8_t tx_eco_state[] __asm__("w59_lld_con_LANCHOR1");

typedef uint16_t mem16_t __attribute__((__may_alias__));

static uint16_t load16(uintptr_t address)
{
    return *(const volatile mem16_t *)address;
}

static void store16(uintptr_t address, uint16_t value)
{
    *(volatile mem16_t *)address = value;
}

uint32_t r_lld_con_tx_eco(uint32_t link_id)
{
    volatile uint8_t *env = lld_con_env[link_id];
    uintptr_t env_addr = (uintptr_t)env;
    uint32_t log_byte = env[146];
    uint32_t group = env[142];
    uint32_t index = env[144];

    r_ble_log_internal_x1(0x20e30100u, (log_byte << 8) | link_id);

    if (load16(env_addr + 132u) & 0x8000u) {
        uintptr_t base = r_emi_get_mem_addr_by_offset(0x1400u);
        uint32_t entry = (uint8_t)(index + 9u * group);
        uint32_t offset = 14u * entry;

        if (load16(base + offset) & 0x8000u) {
            r_ble_log_internal_x1(0x20e30101u, (entry << 8) | link_id);

            base = r_emi_get_mem_addr_by_offset(0x1400u);
            uint16_t descriptor = load16(base + offset);
            base = r_emi_get_mem_addr_by_offset(0x1400u);
            store16(base + offset, (uint16_t)(descriptor & 0x7fffu));

            uint16_t flags = load16(env_addr + 132u);
            store16(env_addr + 132u, (uint16_t)(flags | 0x0800u));
        }
    }

    uint32_t result = r_lld_con_tx(link_id);
    volatile uint8_t *state = tx_eco_state + (link_id << 2);

    if (state[0] != 0 && state[2] == 0) {
        uint32_t current = 9u * link_id + env[144];
        if (current == state[1]) {
            uint32_t value = load16(env_addr + 124u);
            state[2] = 1;
            return r_ble_log_internal_x1(0x40a30102u,
                                         (link_id << 16) | value);
        }
    }

    return result;
}
