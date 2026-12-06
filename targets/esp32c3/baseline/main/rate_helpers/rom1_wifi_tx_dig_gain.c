/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

#include "phy/phy_param.h"

static uint32_t pack_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t rom1_wifi_tx_dig_gain(uint32_t address)
{
    const uint8_t *input = (const uint8_t *)(uintptr_t)address;
    uint8_t gain[14];

    for (unsigned i = 0; i < 14; ++i)
        gain[i] = (uint8_t)(input[i] + PHY_PARAM_BYTES[i]);

    gain[0] = (uint8_t)(gain[0] + 4u);
    gain[1] = (uint8_t)(gain[1] + 4u);
    for (unsigned i = 10; i < 14; ++i)
        gain[i] = (uint8_t)(gain[i] + 2u);

    *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x24u) = pack_le32(gain);
    *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x28u) = pack_le32(gain + 4);
    *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x2cu) = pack_le32(gain + 8);

    /* The last byte is loaded with sign extension before being packed. */
    uint32_t last = gain[13];
    if (last & 0x80u)
        last |= UINT32_C(0xffffff00);

    *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x30u) =
        (uint32_t)gain[12]
        | (last << 24)
        | ((last << 16) & UINT32_C(0x00ff0000))
        | ((last << 8) & UINT32_C(0x0000ffff));

    return address;
}
