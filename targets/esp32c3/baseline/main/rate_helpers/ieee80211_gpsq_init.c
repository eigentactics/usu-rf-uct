/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void ieee80211_gpsq_init(uint8_t *queue)
{
    /* Preserve the external call even when memset is a compiler builtin. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    clear(queue, 0, 20);

    uint32_t count = (uint32_t)(g_wifi_menuconfig.tx_buf_type != 0
                                ? g_wifi_menuconfig.dynamic_tx_buf_num
                                : g_wifi_menuconfig.static_tx_buf_num);

    /* Match RV32 srai, including when the high bit is set. */
    count = (count >> 1) | (count & UINT32_C(0x80000000));

    queue[4] = (uint8_t)count;
    queue[5] = (uint8_t)(count >> 8);
    queue[6] = (uint8_t)(count >> 16);
    queue[7] = (uint8_t)(count >> 24);

    wifi_log(1, 16, 3, "Total power save buffer number: %u", (unsigned)count);
}
