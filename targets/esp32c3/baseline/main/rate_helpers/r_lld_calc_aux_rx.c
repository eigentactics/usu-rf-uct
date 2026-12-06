/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void *p_lld_env;
extern uint8_t lld_exp_sync_pos_tab[];
extern uint8_t lld_aux_phy_to_rate[];

/* The object code reads byte 26 relative to the symbol itself. */
extern uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

static uint16_t load16(uintptr_t address)
{
    return *(const volatile uint16_t *)address;
}

static uintptr_t exchange_memory_base(void)
{
    return ((uint32_t (*)(uint32_t))r_plf_funcs_p[47])(0x1000u);
}

uint32_t r_lld_calc_aux_rx(uint32_t result, uint32_t descriptor,
                          uint32_t aux_ptr)
{
    uint32_t offset = (aux_ptr >> 8) & 0x1fffu;
    if (offset == 0)
        return 0;

    uint32_t unit = (aux_ptr & 0x80u) ? 300u : 30u;
    uint32_t delay = offset * unit;
    uint32_t phy = (aux_ptr >> 21) & 7u;
    uint32_t local_ppm = 20u;

    if (((uint32_t (*)(void))r_modules_funcs_p[163])() == 0)
        local_ppm = load16((uintptr_t)p_lld_env + 212u);

    uint32_t ppm = local_ppm + ((aux_ptr & 0x40u) ? 50u : 500u);
    uint32_t descriptor_offset = descriptor * 20u;
    uint32_t clock_hi = load16(exchange_memory_base() + descriptor_offset + 10u);

    if ((clock_hi & 0xf000u) != 0)
        ((void (*)(uint32_t, const char *, uint32_t))r_plf_funcs_p[2])
            (0u, "lld.c", 1000u);

    uint32_t clock_lo = load16(exchange_memory_base() + descriptor_offset + 8u);
    uint32_t clock = (clock_hi << 16) | clock_lo;
    uint32_t fine = load16(exchange_memory_base() + descriptor_offset + 12u);
    uint32_t phase = (uint16_t)(624u - (fine & 0x3ffu));

    const volatile uint8_t *margin = sdk_cfg_priv_opts_bytes + 26;
    uint32_t widening = (delay * ppm) / 1000000u;
    uint32_t window = 2u * ((uint32_t)*margin + unit + widening);
    uint32_t start = 2u * (delay + unit / 2u) + phase - window;

    uint32_t status = load16(exchange_memory_base() + descriptor_offset + 6u);
    uint32_t sync_pos = load16((uintptr_t)lld_exp_sync_pos_tab +
                               2u * (status >> 14));
    uint8_t rate = lld_aux_phy_to_rate[phy];
    uint32_t delta = start - 2u * sync_pos;

    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)result;
    out[13] = rate;
    int32_t slots = (int32_t)delta / 625;
    out[12] = (uint8_t)(aux_ptr & 0x3fu);
    *(volatile uint32_t *)(out + 8) = window;
    *(volatile uint32_t *)(out + 0) =
        (clock + (uint32_t)slots) & 0x0fffffffu;
    *(volatile uint32_t *)(out + 4) = delta % 625u;

    if (phy == 2u)
        *(volatile uint32_t *)(out + 8) = window + 14u * (uint32_t)*margin;

    return 1;
}
