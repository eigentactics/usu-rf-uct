/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t (*phy_slot_fn)(void);
typedef uint32_t (*phy_unary_fn)(uint32_t);
typedef uint32_t (*phy_binary_fn)(uint32_t, uint32_t);
typedef uint32_t (*phy_dco_fn)(const uint16_t *);

extern uint16_t phy_param[];
extern phy_slot_fn const volatile *volatile g_phyFuns;

uint32_t txcal_debuge_mode(uint32_t arg0, uint32_t arg1,
                           uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    const volatile unsigned char *param_bytes =
        (const volatile unsigned char *)phy_param;
    const volatile uint16_t *param_words = phy_param;
    uint32_t selector = param_bytes[0x20c];
    uint32_t byte_param = param_bytes[0x0e + selector];
    uint32_t word_param = param_words[0x20 / 2 + selector];

    uint32_t result = ((phy_unary_fn)g_phyFuns[0x44 / 4])(1u);
    (void)((phy_unary_fn)g_phyFuns[0x1b0 / 4])(result);
    (void)((phy_binary_fn)g_phyFuns[0x1c8 / 4])(byte_param, word_param);
    uint32_t dco_index = ((phy_unary_fn)g_phyFuns[0xdc / 4])(word_param);
    dco_index &= UINT32_C(0xffff);

    const uint16_t *dco = &phy_param[0x124 / 2 + 4u * dco_index];
    result = ((phy_dco_fn)g_phyFuns[0x1cc / 4])(dco);
    return ((phy_unary_fn)g_phyFuns[0xe8 / 4])(result);
}
