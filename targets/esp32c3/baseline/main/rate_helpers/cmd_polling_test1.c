/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t arga[8];
extern int phy_printf(const char *, ...);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t cmd_polling_test1(void)
{
    unsigned int high = (unsigned int)load_le32(arga + 4);
    unsigned int low = (unsigned int)load_le32(arga);

    return (uint32_t)phy_printf("j%x,%x\n", low, high);
}
