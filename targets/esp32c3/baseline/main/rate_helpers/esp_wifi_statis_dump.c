/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int wifi_init_completed(void);
extern void dbg_lmac_statis_dump(uint32_t);
extern void dbg_hmac_statis_dump(uint32_t);

int esp_wifi_statis_dump(uint32_t mask)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    dbg_lmac_statis_dump(mask);
    dbg_hmac_statis_dump(mask);
    return 0;
}
