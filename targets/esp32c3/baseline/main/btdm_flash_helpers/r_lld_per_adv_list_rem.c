/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Interface types describe the raw RV32 ILP32 argument and return words. */
extern unsigned char *p_lld_env;
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uint32_t r_lld_ral_search(uint32_t arg0, uint32_t arg1);
extern uint32_t r_ble_log_internal_x1(uint32_t descriptor, uint32_t value);

static volatile uint16_t *entry_word(uint32_t region, uint32_t byte_offset)
{
    return (volatile uint16_t *)
        (r_emi_get_mem_addr_by_offset(region) + byte_offset);
}

uint32_t r_lld_per_adv_list_rem(uint32_t index, uint32_t search_arg0,
                               uint32_t search_arg1, uint32_t mask)
{
    volatile uint16_t *flags = (volatile uint16_t *)
        ((uintptr_t)p_lld_env + (index << 1) + UINT32_C(188));
    uint16_t remaining = (uint16_t)((uint32_t)*flags & ~mask);
    *flags = remaining;

    if (remaining == 0) {
        uint32_t offset = index << 3;
        uint16_t word = *entry_word(UINT32_C(0xC00), offset);
        *entry_word(UINT32_C(0xC00), offset) =
            (uint16_t)(word & UINT32_C(0xFFFE));

        word = *entry_word(UINT32_C(0xC00), offset);
        if ((word & UINT32_C(2)) == 0) {
            word = *entry_word(UINT32_C(0xC00), offset);
            *entry_word(UINT32_C(0xC00), offset) =
                (uint16_t)(word & UINT32_C(0x7FFF));
        }

        /* The search result replaces the index even when it exceeds 9. */
        index = r_lld_ral_search(search_arg0, search_arg1);
        if (index <= UINT32_C(9)) {
            uint32_t ral_offset = index * UINT32_C(52);
            word = *entry_word(UINT32_C(0xC60), ral_offset);
            *entry_word(UINT32_C(0xC60), ral_offset) =
                (uint16_t)(word & UINT32_C(0xEFFF));
        }
    }

    uint32_t word = *entry_word(UINT32_C(0xC00), index << 3);
    return r_ble_log_internal_x1(UINT32_C(0x408800D4),
                                 (index << 16) | word);
}
