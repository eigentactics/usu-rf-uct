/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_set_rx_policy(uint32_t);
extern void ic_enable_rx(void);

void chip_enable(void)
{
    wifi_log(1, 12, 4, "filter: set rx policy=%d", 0);
    wifi_set_rx_policy(0);
    ic_enable_rx();
}
