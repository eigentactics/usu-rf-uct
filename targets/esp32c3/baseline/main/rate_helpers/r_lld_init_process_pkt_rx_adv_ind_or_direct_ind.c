/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t lld_init_env[];
extern uint8_t lld_exp_sync_pos_tab[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t (*translate_fn)(uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*duration_fn)(uint32_t, uint32_t);

static inline uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile uint16_t *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile uint32_t *)addr;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile uint16_t *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile uint32_t *)addr = value;
}

static inline uintptr_t translate(uint32_t offset)
{
    return ((translate_fn)r_plf_funcs_p[47])(offset);
}

static inline uint32_t report_assert(uint32_t line)
{
    return ((assert_fn)r_plf_funcs_p[2])(0, "lld_init.c", line);
}

static inline uint32_t packet_duration(uint32_t length, uint32_t rate)
{
    return ((duration_fn)r_modules_funcs_p[1])(length, rate);
}

uint32_t r_lld_init_process_pkt_rx_adv_ind_or_direct_ind(void *index,
                                                       uint32_t data_offset)
{
    const uintptr_t env = load32((uintptr_t)lld_init_env);
    const uint32_t desc = 20u * load8((uintptr_t)p_lld_env + 216u);
    const translate_fn first_translate = (translate_fn)r_plf_funcs_p[47];
    const uintptr_t entry = load32(env + 4u * (uintptr_t)index);
    const uint32_t status_offset = desc + 4u;
    uintptr_t base = first_translate(0x1000u);

    if (load16(base + status_offset) & 0x000eu)
        return report_assert(658u);

    base = translate(0x1000u);
    const uint32_t length = load16(base + status_offset) >> 8;

    base = translate(0x1000u);
    const uint32_t rate = load16(base + desc + 6u) >> 14;

    base = translate(0x1000u);
    const uint32_t clock_hi = load16(base + desc + 10u);
    if (clock_hi & 0xf000u)
        (void)report_assert(1000u);

    base = translate(0x1000u);
    const uint32_t clock_lo = load16(base + desc + 8u);
    const uint32_t clock = (clock_hi << 16) | clock_lo;

    const uint32_t fine_desc = 20u * load8((uintptr_t)p_lld_env + 216u);
    base = translate(0x1000u);
    const uint32_t fine = load16(base + fine_desc + 12u);

    const uint32_t rx_duration = packet_duration(length, rate);
    const uint32_t sync_pos =
        load16((uintptr_t)lld_exp_sync_pos_tab + 2u * rate);
    const uint32_t tx_duration = packet_duration(34u, rate);
    const uint32_t delta =
        (2u * (rx_duration - sync_pos + 150u + tx_duration)
         - (fine & 0x03ffu) + 1248u) / 625u;
    store32(env + 84u, (clock + delta) & 0x0fffffffu);

    base = translate(0x1000u);
    store16(env + 76u, load16(base + desc + 14u));

    base = translate(0x1000u);
    uint16_t status = load16(base + status_offset);
    store8(env + 78u, (uint8_t)rate);
    store8(env + 88u, (uint8_t)((status >> 5) & 1u));

    const uintptr_t data = translate(data_offset);
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    (void)copy((void *)(entry + 50u), (const void *)data, 6u);

    base = translate(0x1000u);
    status = load16(base + status_offset);
    store8(env + 89u, 0u);
    store8(env + 51u, (uint8_t)((status >> 6) & 1u));
    store8(env + 80u, 1u);
    return (uint32_t)base;
}
