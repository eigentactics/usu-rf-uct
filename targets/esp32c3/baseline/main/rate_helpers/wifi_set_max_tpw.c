/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void phy_set_most_tpw(int8_t);

int wifi_set_max_tpw(void *arg)
{
    phy_set_most_tpw(((const int8_t *)arg)[8]);
    return 0;
}
