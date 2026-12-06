/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void ram1_wifi_set_tx_gain(uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

typedef uint16_t alias_uint16_t __attribute__((__may_alias__));

uint32_t esp_set_wifi_index(uint32_t index)
{
    volatile uint8_t *p = phy_param;

    for (unsigned int i = 244; i < 258; ++i)
        p[i] = (uint8_t)index;

    p[373] = 48;
    uint32_t gain = p[498];
    p[367] = 8;
    *(volatile alias_uint16_t *)(p + 368) = 0x0808;

    ram1_wifi_set_tx_gain(gain, 0);

    int value442 = (int8_t)p[442];
    unsigned int value456 = *(const volatile alias_uint16_t *)(p + 456);
    unsigned int value484 = p[484];

    return (uint32_t)phy_printf("0x%x,0x%x,%d,%d\n",
                                value484, value456, value442, (int32_t)index);
}
