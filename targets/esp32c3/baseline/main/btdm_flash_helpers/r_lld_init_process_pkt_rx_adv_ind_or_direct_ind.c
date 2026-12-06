/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern unsigned char *volatile lld_init_env;
extern unsigned char *volatile p_lld_env;
extern const volatile uint16_t lld_exp_sync_pos_tab[];

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uint32_t r_co_ble_pkt_dur_in_us(uint32_t length, uint32_t rate);
extern uint32_t r_assert_err(uint32_t condition, const char *file,
                             uint32_t line);
extern uint32_t r_ble_log_internal_x2(uint32_t event, uint32_t arg1,
                                     uint32_t arg2);

/* Use a separate C identifier so the compiler emits the external call. */
extern void *copy_bytes(void *dst, const void *src, size_t n)
    __asm__("memcpy");

/*
 * The disassembly identifies the assertion string as .LC0 but does not
 * include its bytes. Expose that literal from lld_init.o when linking.
 */
extern const char assertion_file[] __asm__("w59_lld_init_LC0");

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

static inline uint16_t rx_halfword(uint32_t offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(0x1000u);
    return load16(base + offset);
}

/* Return the a0 value forwarded by the original tail calls. */
uint32_t r_lld_init_process_pkt_rx_adv_ind_or_direct_ind(
    uint32_t index, uint32_t payload_offset)
{
    uintptr_t env = (uintptr_t)lld_init_env;
    uintptr_t lld = (uintptr_t)p_lld_env;
    uint32_t rx_index = load8(lld + 216u);
    uint32_t desc = 20u * rx_index;
    uint32_t header_offset = desc + 4u;
    uintptr_t entry = load32(env + (index << 2));

    uint16_t header = rx_halfword(header_offset);
    if ((header & 0x000eu) != 0u)
        return r_assert_err(0, assertion_file, 658u);

    uint32_t length = rx_halfword(header_offset) >> 8;
    uint32_t rate = rx_halfword(desc + 6u) >> 14;
    uint32_t clock_hi = rx_halfword(desc + 10u);
    if ((clock_hi & 0xf000u) != 0u)
        (void)r_assert_err(0, assertion_file, 1000u);

    uint32_t clock_lo = rx_halfword(desc + 8u);
    uint32_t clock = (clock_hi << 16) | clock_lo;

    lld = (uintptr_t)p_lld_env;
    uint32_t fine_desc = 20u * load8(lld + 216u);
    uint32_t fine = rx_halfword(fine_desc + 12u) & 0x03ffu;

    uint32_t elapsed = r_co_ble_pkt_dur_in_us(length, rate);
    elapsed -= lld_exp_sync_pos_tab[rate];
    uint32_t reply_duration = r_co_ble_pkt_dur_in_us(34u, rate);
    uint32_t delta = ((elapsed + 150u + reply_duration) << 1)
                   + (624u - fine);

    store32(env + 84u,
            (clock + (delta + 624u) / 625u) & 0x0fffffffu);

    uint16_t rx_info = rx_halfword(desc + 14u);
    store16(env + 76u, rx_info);

    header = rx_halfword(header_offset);
    store8(env + 78u, (uint8_t)rate);
    store8(env + 88u, (uint8_t)((header >> 5) & 1u));

    uintptr_t payload = r_emi_get_mem_addr_by_offset(payload_offset);
    (void)copy_bytes((void *)(entry + 50u), (const void *)payload, 6u);

    header = rx_halfword(header_offset);
    store8(env + 89u, 0);
    store8(env + 51u, (uint8_t)((header >> 6) & 1u));
    store8(env + 80u, 1);

    uintptr_t base = r_emi_get_mem_addr_by_offset(0x1000u);
    uint32_t entry_byte = load8(entry + 82u);
    header = load16(base + header_offset);

    uint32_t log_time = (uint32_t)(((uint64_t)clock * 625u + delta) >> 1);
    uint32_t log_info = (rx_index << 24) | (entry_byte << 16) | header;
    return r_ble_log_internal_x2(0x40820124u, log_time, log_info);
}
