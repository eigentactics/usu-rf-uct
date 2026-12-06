/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "phy/phy_param.h"

#define OFF(field) offsetof(struct phy_param, field)

typedef uint32_t phy_word_t __attribute__((__may_alias__));

static inline volatile phy_word_t *phy_word_at(unsigned offset)
{
    return (volatile phy_word_t *)(PHY_PARAM_BYTES + offset);
}

uint32_t rf_cal_level_check(uint32_t a0, uint32_t a1, uint32_t a2,
                            uint32_t a3, uint32_t a4, uint32_t a5,
                            uint32_t a6)
{
    (void)a1;
    (void)a2;
    (void)a3;
    (void)a4;
    (void)a5;
    (void)a6;

    volatile uint8_t *const p = PHY_PARAM_BYTES;
    const uint8_t level = p[162];

    if (level != 16 && level != 17)
        return a0;

    p[163] = 9;
    p[164] = 6;

    if (level == 17) {
        *phy_word_at(OFF(cct)) = UINT32_C(0x0b040d0b);
        *phy_word_at(OFF(cct) + 4) = UINT32_C(0x0d0b040d);
        p[OFF(cct[2][2])] = 4;

        for (unsigned offset = OFF(rxdc_rfrx_wifi); offset < OFF(rxdc_rxbb_wifi) + sizeof(phy_param.rxdc_rxbb_wifi); offset += 4)
            *phy_word_at(offset) = UINT32_C(0x01000100);

        for (unsigned offset = OFF(rxdc_chan_wifi); offset < OFF(rxdc_rfrx_bt); offset += 4)
            *phy_word_at(offset) = UINT32_C(0x01000100);

        *phy_word_at(OFF(param_flag)) |= UINT32_C(0x001c4400);
    }

    return a0;
}
