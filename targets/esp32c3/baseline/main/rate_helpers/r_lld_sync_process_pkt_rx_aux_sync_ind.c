/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_sync_env[];
extern uint8_t lld_exp_sync_pos_tab[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void *sdk_cfg_priv_opts;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static uint16_t load16(uintptr_t addr)
{
    return *(const volatile u16_alias *)addr;
}

static uint32_t load32(uintptr_t addr)
{
    return *(const volatile u32_alias *)addr;
}

static uint32_t rx_desc_offset(void)
{
    return 20u * load8((uintptr_t)p_lld_env + 216u);
}

static uint32_t map_rx_memory(void)
{
    typedef uint32_t (*map_fn)(uint32_t);
    return ((map_fn)r_plf_funcs_p[47])(0x1000u);
}

static uint32_t report_assertion(uint32_t line)
{
    typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
    return ((assert_fn)r_plf_funcs_p[2])(0u, "lld_sync.c", line);
}

static int32_t signed_low16(uint32_t value)
{
    uint32_t low = value & 0xffffu;
    return (int32_t)(low ^ 0x8000u) - 0x8000;
}

uint32_t r_lld_sync_process_pkt_rx_aux_sync_ind(uint32_t sync_id,
                                               uint32_t process)
{
    uintptr_t sync = load32((uintptr_t)lld_sync_env + (sync_id << 2));
    uint32_t desc = rx_desc_offset();
    uint32_t result = map_rx_memory();
    uint16_t status = load16(result + desc + 2u);

    if (process == 0u || (status & 1u) != 0u)
        return result;

    desc = rx_desc_offset();
    result = map_rx_memory();
    uint32_t clock_hi = load16(result + desc + 10u);
    if ((clock_hi & 0xf000u) != 0u)
        (void)report_assertion(1000u);

    desc = rx_desc_offset();
    result = map_rx_memory();
    uint32_t clock = (clock_hi << 16) | load16(result + desc + 8u);

    desc = rx_desc_offset();
    result = map_rx_memory();
    uint8_t rate = load8(sync + 88u);
    uint32_t expected = load16((uintptr_t)lld_exp_sync_pos_tab + 2u * rate);
    uint32_t phase = load16(result + desc + 12u) & 0x3ffu;
    int32_t fine = signed_low16(624u - 2u * expected - phase);

    uintptr_t cfg = (uintptr_t)&sdk_cfg_priv_opts;
    if ((load8(cfg + 60u) & 4u) != 0u && (rate == 2u || rate == 3u))
        fine = signed_low16((uint32_t)fine - 2u * load16(cfg + 62u));

    if ((uint16_t)(fine + 1249) > 1873u)
        result = report_assertion(418u);

    uint32_t adjusted_clock = clock;
    while (fine < 0) {
        fine += 625;
        adjusted_clock = (adjusted_clock - 1u) & 0x0fffffffu;
    }

    *(volatile u32_alias *)(sync + 68u) = adjusted_clock;
    *(volatile u16_alias *)(sync + 72u) = (uint16_t)fine;
    *(volatile u32_alias *)(sync + 56u) = clock;
    *(volatile u16_alias *)(sync + 82u) = 0;
    *(volatile uint8_t *)(sync + 84u) = 0;
    return result;
}
