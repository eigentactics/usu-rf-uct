/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

uint32_t esp_openthread_check_netif_state_offset(uint32_t offset)
{
    const uint32_t expected_offset = 492u;
    const char *tag = "OT_TEST";

    if (offset == expected_offset) {
        return 1u;
    }

    uint32_t timestamp = esp_log_timestamp();
    esp_log(1, tag, "E (%lu) %s: The offset of `%s` is mismatched, %d in lib but %d in IDF\n", timestamp, tag, "state", expected_offset, offset);
    return 0u;
}
