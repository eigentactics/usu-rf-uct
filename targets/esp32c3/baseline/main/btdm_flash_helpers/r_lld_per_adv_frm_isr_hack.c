/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Per-activity "data pending" flags at .LANCHOR0 of lld_per_adv.o,
   exported by the archive rewrite. */
extern volatile uint8_t frame_flags[] __asm__("w59_lld_per_adv_LANCHOR0");

extern uintptr_t volatile lld_per_adv_env[];
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x4(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_lld_per_adv_data_set(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t);
extern uint32_t r_lld_per_adv_frm_isr(uint32_t, uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t read8(uintptr_t addr)
{
    return *(volatile const unsigned char *)addr;
}

static inline uint32_t read16(uintptr_t addr)
{
    return *(volatile const alias_u16 *)addr;
}

static inline uint32_t read32(uintptr_t addr)
{
    return *(volatile const alias_u32 *)addr;
}

uint32_t r_lld_per_adv_frm_isr_hack(uint32_t index, uint32_t arg1,
                                   uint32_t arg2)
{
    const uintptr_t env = lld_per_adv_env[index];

    if (env != 0) {
        const uint32_t row = 90u * read8(env + 82u);

        uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
        const uint32_t field22 = read16(base + row + 22u);

        base = r_emi_get_mem_addr_by_offset(1024u);
        const uint32_t field4_first = read16(base + row + 4u);

        base = r_emi_get_mem_addr_by_offset(1024u);
        const uint32_t field4_second = read16(base + row + 4u);
        const uint32_t flags = ((field4_first << 2) & 0x30u)
                             | (field4_second & 3u);

        base = r_emi_get_mem_addr_by_offset(1024u);
        const uint32_t field14 = read16(base + row + 14u);

        base = r_emi_get_mem_addr_by_offset(1024u);
        const uint32_t coarse = read32(env + 4u);
        const uint32_t slot = read8(env + 82u);
        const uint32_t field12 = read16(base + row + 12u);
        const uint32_t fine = read32(env + 8u);
        const uint32_t field76 = read16(env + 76u);

        const uint32_t time =
            (uint32_t)(((uint64_t)coarse * 625u + fine) >> 1);
        const uint32_t packed = slot | (arg2 << 8)
                              | ((field22 & 0x3fu) << 16)
                              | (flags << 24);

        r_ble_log_internal_x4(0x40440002u, (field14 << 16) | field12,
                              time, field76, packed);
    }

    const uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
    const uint32_t field0 = read16(base + 90u * index);
    r_ble_log_internal_x1(0x4044012du, (index << 16) | (field0 & 31u));

    if (frame_flags[index] != 0) {
        *(volatile alias_u32 *)(env + 36u) = 0;
        r_lld_per_adv_data_set(index, 0u, 0u, 1u, 1u);
        frame_flags[index] = 0;
    }

    return r_lld_per_adv_frm_isr(index, arg1, arg2);
}
