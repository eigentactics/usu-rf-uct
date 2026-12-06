/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile lld_per_adv_env[];

extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);

/* Model the a0 register values that this entry point passes through. */
extern uint32_t r_lld_per_adv_chain_construct(uint32_t);
extern uint32_t r_ble_util_buf_adv_tx_free_in_isr(uint32_t);
extern uint32_t r_ble_util_buf_adv_tx_free(uint32_t);

uint32_t r_lld_per_adv_data_set(uint32_t index, uint32_t arg1,
                               uint32_t arg2, uint32_t release_old,
                               uint32_t in_isr)
{
    uint8_t *env = lld_per_adv_env[index];
    uint16_t old_buffer = 0;

    r_ble_log_internal_x2(UINT32_C(0x40040131),
                         (index << 16) | (arg1 << 24) | arg2,
                         (in_isr << 8) | release_old);

    if (release_old != 0) {
        uintptr_t base = r_emi_get_mem_addr_by_offset(UINT32_C(0x1400));
        uint32_t offset = 4u + 14u * (uint8_t)(9u * index);
        old_buffer = *(const volatile uint16_t *)(base + offset);
    }

    uint32_t chain_id = *(const volatile uint8_t *)(env + 82);
    *(volatile uint16_t *)(env + 80) = (uint16_t)arg1;
    *(volatile uint16_t *)(env + 78) = (uint16_t)arg2;
    uint32_t result = r_lld_per_adv_chain_construct(chain_id);

    if (release_old != 0 && old_buffer != 0) {
        if (in_isr != 0)
            return r_ble_util_buf_adv_tx_free_in_isr(old_buffer);
        return r_ble_util_buf_adv_tx_free(old_buffer);
    }

    return result;
}
