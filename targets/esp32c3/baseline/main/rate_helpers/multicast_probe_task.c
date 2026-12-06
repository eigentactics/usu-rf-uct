/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int32_t esp_openthread_probe_backbone_listeners(void);
extern uint32_t esp_log_timestamp(void);

/* Preserve the return register from the original tail call. */
extern uint32_t esp_log_return_register(uint32_t level, const char *tag,
                                        const char *format, ...)
    __asm__("esp_log");

uint32_t multicast_probe_task(void)
{
    if (esp_openthread_probe_backbone_listeners() == 0) {
        return 0;
    }

    const uint32_t timestamp = esp_log_timestamp();
    const char *const tag = "OPENTHREAD"; /* Retail .LC0. */
    /* Retail: esp_log(1, .LC0, .LC5, timestamp, .LC0). */
    return esp_log_return_register(1, tag, "E (%lu) %s: Failed to probe backbone multicast listeners\n",
                                   timestamp, tag);
}
