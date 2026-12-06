/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"

/* Use a non-builtin name so the five calls to memcpy are retained. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

extern uint32_t gen_rx_gain_table(void *, uint32_t, void *, void *,
                                  void *, uint32_t, uint32_t);
extern void set_rf_freq_offset(uint32_t, uint32_t, uint32_t);
extern void set_rx_gain_param(uint32_t, void *, void *, uint32_t,
                              void *, uint32_t);
extern uint32_t wr_rx_gain_mem(uint32_t, uint32_t, void *, void *,
                               void *, void *, uint32_t, void *);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static const uint8_t gain_data[83] = {
    0x07, 0x10, 0x0a, 0x0b, 0x04, 0x06, 0x03, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x02, 0x02, 0x05, 0x06, 0x0c, 0x0d, 0x0e, 0x0a,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0xa0, 0x84, 0x8e, 0xe6, 0xee, 0xd0, 0xd4, 0xf2,
    0xa0, 0x84, 0x8e, 0xe8, 0xee, 0xd2, 0xf2, 0xf8,
    0xfe, 0x00, 0x00, 0x00, 0x06, 0x0c, 0x0a, 0x0d,
    0x0c, 0x09, 0x04, 0x04, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x03, 0x02, 0x01, 0x00,
    0x08, 0x08, 0x0e, 0x0d, 0x0c, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00
};

/* Volatile phy_param accesses: named fields, and reserved byte offsets. */
#define PARAM8(field)  (*(volatile uint8_t *)&phy_param.field)
#define PARAM32(field) (*(volatile alias_u32 *)&phy_param.field)
#define RAW8(off)      (*(volatile uint8_t *)(PHY_PARAM_BYTES + (off)))
#define RAW32(off)     (*(volatile alias_u32 *)(PHY_PARAM_BYTES + (off)))
#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

static uint32_t spread_gain(uint32_t x)
{
    x -= 5u;
    return x | (x << 8) | (x << 16) | (x << 24);
}

uint32_t set_rx_gain_table(uint32_t freq_arg, uint32_t gain_arg)
{
    /* Keep the scratch regions in one object for the indexed byte load. */
    _Alignas(16) uint8_t scratch[496];
    uint8_t *const gain0 = scratch + 12;
    uint8_t *const gain1 = scratch + 20;
    uint8_t *const table1 = scratch + 96;
    uint8_t *const table0 = scratch + 296;
    uint32_t result;
    uint32_t n;
    uint32_t count1;
    uint32_t count0;
    uint32_t reg;

    *(alias_u32 *)(scratch + 12) = 0xe68e84a0u;
    *(alias_u32 *)(scratch + 16) = 0xf2d4d0eeu;
    copy_bytes(gain1, gain_data + 40, 9);
    copy_bytes(scratch + 32, gain_data, 15);
    copy_bytes(scratch + 48, gain_data + 52, 15);
    copy_bytes(scratch + 64, gain_data + 16, 15);
    result = (uint32_t)(uintptr_t)copy_bytes(scratch + 80, gain_data + 68, 15);

    const uint8_t index = (uint8_t)(8u - gain_arg);
    RAW8(241) = scratch[11u + index];

    uint32_t gain1_len = 9;
    if (PARAM8(current_level) & 2u) {
        scratch[28] = 0;
        scratch[27] = 0;
        scratch[54] = 0;
        scratch[55] = 0;
        gain1_len = 7;
    }

    const uint8_t adjustment = PARAM8(rx_delta);
    const uint32_t gain0_len =
        (adjustment >= 0x80u && adjustment < 0xfau) ? 5u : 8u;

    if ((PARAM32(param_flag) & 0x200u) == 0) {
        n = gen_rx_gain_table(table1, 22, gain1, scratch + 48,
                              scratch + 80, gain1_len, 0);
        RAW8(501) = (uint8_t)(n > 79u ? 79u : n);

        n = gen_rx_gain_table(table0, 36, gain0, scratch + 32,
                              scratch + 64, gain0_len, 0);
        RAW8(502) = (uint8_t)(n > 79u ? 79u : n);

        set_rf_freq_offset(PARAM8(init_data_param[1]), freq_arg, 0);
        set_rx_gain_param(1, &phy_param.param_flag, gain1,
                          (uint8_t)(RAW8(501) + 1u), table1, 9);

        if (RAW8(162) != 17u) {
            set_rf_freq_offset(PARAM8(init_data_param[1]), freq_arg, 0);
            set_rx_gain_param(0, &phy_param.param_flag, gain0,
                              (uint8_t)(RAW8(502) + 1u), table0, index);
        }

        wr_rx_gain_mem(1, 0, gain1, phy_param.rxdc_rfrx_bt, phy_param.rxdc_rxbb_wifi,
                       phy_param.rxdc_chan_wifi, (uint8_t)(RAW8(501) + 1u), table1);
        result = wr_rx_gain_mem(0, 0, gain0, phy_param.rxdc_rfrx_wifi, phy_param.rxdc_rxbb_wifi,
                                phy_param.rxdc_chan_wifi, (uint8_t)(RAW8(502) + 1u),
                                table0);
        PARAM32(param_flag) |= 0x200u;
    }

    count0 = RAW8(502);
    reg = MMIO32((PHY_AGC_BASE + 0x2cu));
    MMIO32((PHY_AGC_BASE + 0x2cu)) = (reg & 0xffff80ffu) | ((count0 << 8) & 0x7f00u);

    count0 = RAW8(502);
    reg = MMIO32((PHY_AGC_BASE + 0x13cu));
    MMIO32((PHY_AGC_BASE + 0x13cu)) = (reg & 0xfe03ffffu) |
                         ((count0 > 76u ? 76u : count0) << 18);

    reg = MMIO32((PHY_AGC_BASE + 0xd0u));
    MMIO32((PHY_AGC_BASE + 0xd0u)) = (reg & 0xfe01ffffu) | 0x00a00000u;

    reg = MMIO32((PHY_BTAGC_BASE + 0x48u));
    MMIO32((PHY_BTAGC_BASE + 0x48u)) = (reg & 0xff00ffffu) | 0x00500000u;

    count1 = RAW8(501);
    reg = MMIO32((PHY_AGC_BASE + 0xa4u));
    MMIO32((PHY_AGC_BASE + 0xa4u)) = (reg & 0xffc07fffu) |
                         ((count1 << 15) & 0x003f8000u);

    MMIO32((DR_REG_FE_BASE + 0x7cu)) |= 0x00000800u;
    MMIO32((DR_REG_FE_BASE + 0x7cu)) |= 0x00001000u;
    MMIO32((DR_REG_FE_BASE + 0x7cu)) |= 0x08000000u;
    MMIO32((DR_REG_FE_BASE + 0x7cu)) |= 0x10000000u;

    if (PARAM8(rx_sat) != 0) {
        RAW32(212) = spread_gain(RAW8(502));
        RAW32(832) = spread_gain(count1);
    }

    /* The original leaves a0 holding the last call's result. */
    return result;
}
