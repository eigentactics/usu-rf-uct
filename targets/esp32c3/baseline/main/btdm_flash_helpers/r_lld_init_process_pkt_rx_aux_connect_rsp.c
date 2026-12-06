/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly identifies the assertion string as .LC0 but does not
 * include its bytes. Supply the original string as LLD_INIT_ASSERT_FILE
 * or expose the original string data under the link-visible symbol .LC0.
 */
#ifndef LLD_INIT_ASSERT_FILE
extern const char lld_init_lc0[] __asm__("w59_lld_init_LC0");
#define LLD_INIT_ASSERT_FILE lld_init_lc0
#endif

extern void *volatile lld_init_env;
extern void *volatile p_lld_env;
extern const volatile uint16_t lld_exp_sync_pos_tab[];

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uint32_t r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern uint32_t r_ble_log_internal_x2(uint32_t event, uint32_t arg1, uint32_t arg2);
extern void *firmware_memcpy(void *dst, const void *src, size_t n)
    __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t addr)
{
    return *(const volatile unsigned char *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile unsigned char *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uint16_t rx_read16(uint32_t offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(0x1000u);
    return load16(base + offset);
}

uint32_t r_lld_init_process_pkt_rx_aux_connect_rsp(uint32_t activity,
                                                  uint32_t packet_offset)
{
    uintptr_t env = (uintptr_t)lld_init_env;
    uintptr_t lld = (uintptr_t)p_lld_env;
    uint32_t rx_index = load8(lld + 216u);
    uint32_t desc = 20u * rx_index;
    uintptr_t ctx = load32(env + (activity << 2));

    uint32_t status = rx_read16(desc + 16u);
    uint32_t header = rx_read16(desc + 4u);
    if ((header & 0xfu) != 8u)
        return r_assert_err(0, LLD_INIT_ASSERT_FILE, 810u);

    uint32_t expected = load16(ctx + 56u);
    uint32_t received = load16(ctx + 58u);
    uint32_t event, arg1, arg2;

    if (expected == received && (status & 0x300u) == 0x300u &&
        (rx_read16(desc + 2u) & 0x1000u) != 0) {
        uint32_t rate = rx_read16(desc + 6u) >> 14;
        uint32_t clock_hi = rx_read16(desc + 10u);
        if ((clock_hi & 0xf000u) != 0)
            (void)r_assert_err(0, LLD_INIT_ASSERT_FILE, 1000u);

        uint32_t clock = (clock_hi << 16) | rx_read16(desc + 8u);
        lld = (uintptr_t)p_lld_env;
        uint32_t current_desc = 20u * load8(lld + 216u);
        uint32_t fine = rx_read16(current_desc + 12u) & 0x3ffu;
        uint32_t sync_index = rx_read16(desc + 6u) >> 14;
        uint32_t sync_pos = lld_exp_sync_pos_tab[sync_index];
        uint32_t delta = 625u - 2u * (sync_pos + 150u) + (624u - fine);

        store32(env + 84u,
                (clock - 1u + (delta + 624u) / 625u) & 0x0fffffffu);

        uint16_t copy_flag = rx_read16(desc + 14u);
        store16(env + 76u, copy_flag);
        if (copy_flag != 0) {
            uintptr_t src = r_emi_get_mem_addr_by_offset(packet_offset);
            (void)firmware_memcpy((void *)(ctx + 50u), (const void *)src, 6u);
        }

        store8(env + 88u, 1u);
        store8(env + 78u, (uint8_t)rate);
        header = rx_read16(desc + 4u);
        store8(env + 80u, 1u);
        store8(env + 89u, 1u);
        store8(env + 51u, (uint8_t)((header >> 6) & 1u));

        uintptr_t base = r_emi_get_mem_addr_by_offset(0x1000u);
        uint32_t ctx_tag = load8(ctx + 82u);
        uint32_t rx_info = load16(base + desc + 6u);
        event = 0x40820125u;
        arg1 = (uint32_t)(((uint64_t)clock * 625u + delta) >> 1);
        arg2 = (rx_index << 24) | (ctx_tag << 16) | rx_info;
    } else {
        uintptr_t base = r_emi_get_mem_addr_by_offset(0x1000u);
        uint32_t ctx_tag = load8(ctx + 82u);
        expected = load16(ctx + 56u);
        uint32_t rx_info = load16(base + desc + 2u);
        received = load16(ctx + 58u);
        event = 0x80820126u;
        arg1 = (rx_info << 16) | status;
        arg2 = (received << 24) | (expected << 16) | (rx_index << 8) | ctx_tag;
    }

    uint32_t result = r_ble_log_internal_x2(event, arg1, arg2);
    store8(ctx + 61u, 0);
    return result;
}
