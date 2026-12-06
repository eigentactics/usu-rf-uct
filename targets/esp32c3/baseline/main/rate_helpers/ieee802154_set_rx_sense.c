/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_bb_set_rx_sense(uint32_t, uint32_t, uint32_t);

void ieee802154_set_rx_sense(uint32_t first, uint32_t second, uint32_t third)
{
    (void)third;
    bt_bb_set_rx_sense(first, 4u, second);
}
