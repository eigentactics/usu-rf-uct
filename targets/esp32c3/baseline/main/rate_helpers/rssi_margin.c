/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

int rssi_margin(uint8_t rssi, uint8_t rate)
{
    static const uint8_t thresholds[32] = {
        10, 10, 11, 14,  0, 10, 11, 14, /*  0–7  */
        26, 16, 11,  8, 29, 21, 13,  9, /*  8–15 */
         8, 11, 13, 16, 21, 26, 29, 33, /* 16–23 */
         8, 11, 13, 16, 21, 26, 29, 33  /* 24–31 */
    };

    if (rate >= 32)
        return 0;

    const int threshold = thresholds[rate];
    if (threshold == 0 || rssi <= threshold || rssi == 127)
        return 0;

    /* The original truncates to eight bits before applying the cap. */
    const uint8_t margin = (uint8_t)(3 * ((rssi - threshold) / 2));
    return margin > 32 ? 32 : margin;
}
