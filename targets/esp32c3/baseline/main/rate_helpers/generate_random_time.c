/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern uint32_t esp_random(void);

uint32_t generate_random_time(uint32_t base, uint32_t spread)
{
    if (base < spread) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Invalid jitter\n", timestamp, "OPENTHREAD", "generate_random_time", 138);
        return 750;
    }

    uint32_t random_value = esp_random();
    uint32_t span = 2u * spread + 1u;
    return (base - spread) + random_value % span;
}
