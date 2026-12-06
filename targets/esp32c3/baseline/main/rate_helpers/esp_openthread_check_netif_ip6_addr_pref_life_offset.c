/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

uint32_t esp_openthread_check_netif_ip6_addr_pref_life_offset(uint32_t offset)
{
    if (offset == UINT32_C(424)) {
        return UINT32_C(1);
    }

    uint32_t timestamp = esp_log_timestamp();
    const char *tag = "OT_TEST";
    esp_log(1, tag, "E (%lu) %s: The offset of `%s` is mismatched, %d in lib but %d in IDF\n", timestamp, tag, "ip6_addr_pref_life", 424, offset);
    return UINT32_C(0);
}
