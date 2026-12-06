/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int wifi_init_completed(void);
extern void ic_beacon_offset_set_rx_beacon_standard(uint32_t);

int esp_wifi_beacon_offset_set_rx_beacon_standard(uint32_t standard)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    ic_beacon_offset_set_rx_beacon_standard(standard);
    return 0;
}
