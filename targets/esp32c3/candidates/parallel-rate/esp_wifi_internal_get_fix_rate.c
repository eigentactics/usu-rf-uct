/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int wifi_init_completed(void);
extern int ic_get_fix_rate(uint32_t, uint8_t *, uint32_t *);

int esp_wifi_internal_get_fix_rate(uint32_t interface_id,
                                  uint8_t *rate,
                                  uint32_t *rate_info)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (interface_id > 2u)
        return 0x3004;

    if (rate_info == NULL || rate == NULL)
        return 258;

    return ic_get_fix_rate(interface_id, rate, rate_info);
}
