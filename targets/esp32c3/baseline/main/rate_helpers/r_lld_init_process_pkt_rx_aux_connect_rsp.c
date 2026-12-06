/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t lld_init_env[];
extern uint8_t lld_exp_sync_pos_tab[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;

extern void *copy_rx_address(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*map_fn)(uint32_t);
typedef uint32_t (*report_fn)(uint32_t, const char *, uint32_t);

static inline uint8_t read8(uint32_t addr)
{
    return *(const volatile uint8_t *)(uintptr_t)addr;
}

static inline uint16_t read16(uint32_t addr)
{
    return *(const volatile alias_u16 *)(uintptr_t)addr;
}

static inline uint32_t read32(uint32_t addr)
{
    return *(const volatile alias_u32 *)(uintptr_t)addr;
}

static inline void write8(uint32_t addr, uint8_t value)
{
    *(volatile uint8_t *)(uintptr_t)addr = value;
}

static inline void write16(uint32_t addr, uint16_t value)
{
    *(volatile alias_u16 *)(uintptr_t)addr = value;
}

static inline void write32(uint32_t addr, uint32_t value)
{
    *(volatile alias_u32 *)(uintptr_t)addr = value;
}

static inline uint32_t map_address(uint32_t address)
{
    return ((map_fn)r_plf_funcs_p[188 / 4])(address);
}

static inline uint32_t report_failure(uint32_t line)
{
    return ((report_fn)r_plf_funcs_p[8 / 4])(0, "lld_init.c", line);
}

uint32_t r_lld_init_process_pkt_rx_aux_connect_rsp(void *index, uint32_t address)
{
    const uint32_t env = read32((uint32_t)(uintptr_t)lld_init_env);
    const uint32_t rx_offset =
        20u * read8((uint32_t)(uintptr_t)p_lld_env + 216u);
    const uint32_t conn = read32(env + ((uint32_t)(uintptr_t)index << 2));

    uint32_t base = map_address(0x1000u);
    const uint16_t status = read16(base + rx_offset + 16u);

    uint32_t result = map_address(0x1000u) + rx_offset + 4u;
    if ((read16(result) & 0x0fu) != 8u)
        return report_failure(810u);

    const uint16_t expected = read16(conn + 56u);
    const uint16_t observed = read16(conn + 58u);
    if (expected != observed || (status & 0x0300u) != 0x0300u)
        goto clear_pending;

    result = map_address(0x1000u);
    if ((read16(result + rx_offset + 2u) & 0x1000u) == 0)
        goto clear_pending;

    base = map_address(0x1000u);
    const uint8_t rate = (uint8_t)(read16(base + rx_offset + 6u) >> 14);

    base = map_address(0x1000u);
    const uint32_t clock_hi = read16(base + rx_offset + 10u);
    if ((clock_hi & 0xf000u) != 0)
        (void)report_failure(1000u);

    base = map_address(0x1000u);
    const uint32_t clock_lo = read16(base + rx_offset + 8u);
    const uint32_t fine_offset =
        20u * read8((uint32_t)(uintptr_t)p_lld_env + 216u);
    const uint32_t clock = ((clock_hi << 16) | clock_lo) - 1u;

    base = map_address(0x1000u);
    const uint32_t fine = read16(base + fine_offset + 12u) & 0x03ffu;

    base = map_address(0x1000u);
    const uint32_t sync_index = read16(base + rx_offset + 6u) >> 14;
    const uint32_t sync_pos =
        read16((uint32_t)(uintptr_t)lld_exp_sync_pos_tab + 2u * sync_index);
    const uint32_t correction =
        (625u - 2u * (sync_pos + 150u) - fine + 1248u) / 625u;

    write32(env + 84u, (clock + correction) & 0x0fffffffu);

    base = map_address(0x1000u);
    const uint16_t copy_flag = read16(base + rx_offset + 14u);
    write16(env + 76u, copy_flag);
    if (copy_flag != 0) {
        const uint32_t source = map_address(address);
        (void)copy_rx_address((void *)(uintptr_t)(conn + 50u),
                              (const void *)(uintptr_t)source, 6u);
    }

    write8(env + 78u, rate);
    write8(env + 88u, 1u);

    result = map_address(0x1000u) + rx_offset + 4u;
    const uint16_t header = read16(result);
    write8(env + 80u, 1u);
    write8(env + 89u, 1u);
    write8(env + 51u, (uint8_t)((header >> 6) & 1u));

clear_pending:
    write8(conn + 61u, 0u);
    return result;
}
