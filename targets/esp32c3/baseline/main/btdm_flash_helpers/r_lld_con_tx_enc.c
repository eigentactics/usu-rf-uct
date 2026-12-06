/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *lld_con_env[];
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);

uint32_t r_lld_con_tx_enc(uint32_t link_id, uint32_t enable)
{
    unsigned char *env = lld_con_env[link_id];
    if (env == 0)
        return link_id;

    uint32_t log_value = *(const volatile uint16_t *)(env + 124);
    log_value |= (link_id << 16) | (enable << 24);
    r_ble_log_internal_x1(UINT32_C(0x40e3011e), log_value);

    uintptr_t first_base = r_emi_get_mem_addr_by_offset(1024);
    uint32_t offset = link_id * UINT32_C(90) + UINT32_C(2);
    uint32_t tx = *(const volatile uint16_t *)(first_base + offset);
    tx = (tx & ~UINT32_C(0x0200)) | (enable << 9);

    uintptr_t second_base = r_emi_get_mem_addr_by_offset(1024);
    uintptr_t tx_addr = second_base + offset;
    *(volatile uint16_t *)tx_addr = (uint16_t)tx;

    volatile uint16_t *flags = (volatile uint16_t *)(env + 132);
    uint32_t old_flags = *flags;
    *flags = (uint16_t)((old_flags & ~UINT32_C(0x0040)) | (enable << 6));

    return (uint32_t)tx_addr;
}
