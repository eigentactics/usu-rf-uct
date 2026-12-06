/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

uint32_t esp_openthread_check_netif_ip6_addr_state_offset(uint32_t offset)
{
    if (offset == 364u) {
        return 1u;
    }

    uint32_t timestamp = esp_log_timestamp();
    esp_log(1, "OT_TEST", "E (%lu) %s: The offset of `%s` is mismatched, %d in lib but %d in IDF\n", timestamp, "OT_TEST", "ip6_addr_state", 364u, offset);
    return 0u;
}
