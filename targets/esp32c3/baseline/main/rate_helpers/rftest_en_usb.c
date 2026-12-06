/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void **g_phyFuns;

uint32_t rftest_en_usb(uint32_t enable)
{
    typedef void (*first_fn)(uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*second_fn)(uint32_t, uint32_t, uint32_t);

    phy_param[799] = (uint8_t)enable;
    if (enable != 0)
        return enable;

    ((first_fn)g_phyFuns[111])(102, 0, 5, 7, 7, 0);

    uint32_t result = ((second_fn)g_phyFuns[107])(102, 0, 5);
    phy_param[794] = (uint8_t)result;
    return result;
}
