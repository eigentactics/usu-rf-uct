/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *volatile lld_con_env[];
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);

uintptr_t r_lld_con_rx_enc(uint32_t link_id, uint32_t enable)
{
    uintptr_t env = (uintptr_t)lld_con_env[link_id];

    /* Preserve the value left in a0 on both exit paths. */
    if (env == 0)
        return link_id;

    uint16_t log_field = *(volatile uint16_t *)(env + 124u);
    r_ble_log_internal_x1(0x40c3011fu,
                          (uint32_t)log_field | (link_id << 16) |
                          (enable << 24));

    uint32_t offset = 90u * link_id + 2u;
    uintptr_t read_addr = r_emi_get_mem_addr_by_offset(1024u) + offset;
    uint16_t control = *(volatile uint16_t *)read_addr;
    control = (uint16_t)(((uint32_t)control & ~0x0100u) | (enable << 8));

    uintptr_t write_addr = r_emi_get_mem_addr_by_offset(1024u) + offset;
    *(volatile uint16_t *)write_addr = control;

    volatile uint16_t *flags_addr = (volatile uint16_t *)(env + 132u);
    uint16_t flags = *flags_addr;
    *flags_addr = (uint16_t)(((uint32_t)flags & ~0x0020u) | (enable << 5));

    return write_addr;
}
