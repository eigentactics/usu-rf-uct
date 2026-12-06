/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t tx_cbw40m_en;
extern int phy_printf(const char *, ...);

uint32_t change_data_rate(uint32_t rate)
{
    switch (rate) {
    case 0:
    case 4:
        return 1;
    case 1:
    case 5:
        return 2;
    case 2:
    case 6:
        return 5;
    case 3:
    case 7:
        return 11;
    case 8:
        return 48;
    case 9:
        return 24;
    case 10:
        return 12;
    case 11:
        return 6;
    case 12:
        return 54;
    case 13:
        return 36;
    case 14:
        return 18;
    case 15:
        return 9;
    case 16:
        return tx_cbw40m_en ? 13 : 6;
    case 17:
        return tx_cbw40m_en ? 27 : 13;
    case 18:
        return tx_cbw40m_en ? 40 : 19;
    case 19:
        return tx_cbw40m_en ? 54 : 26;
    case 20:
        return tx_cbw40m_en ? 81 : 39;
    case 21:
        return tx_cbw40m_en ? 108 : 52;
    case 22:
        return tx_cbw40m_en ? 121 : 58;
    case 23:
        return tx_cbw40m_en ? 135 : 65;
    default:
        phy_printf("input data rate error!!! it must be in [0x0 : 0x17]\n");
        return 1;
    }
}
