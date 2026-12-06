/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint8_t OPENTHREAD_EVENT[];
extern uint8_t s_e_service_published[];

extern int32_t esp_event_post(const char *event_base, int32_t event_id,
                              const void *event_data, size_t event_data_size,
                              uint32_t ticks_to_wait);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks_to_wait);
extern int32_t mdns_service_remove(const char *service_type, const char *proto);

uint32_t esp_openthread_remove_meshcope_mdns(void)
{
    const char *event_base;
    __builtin_memcpy(&event_base, OPENTHREAD_EVENT, sizeof event_base);

    if (esp_event_post(event_base, 16, NULL, 0, 0) != 0) {
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to post OpenThread remove meshcop-e service event\n", esp_log_timestamp(), "OPENTHREAD");
    }

    if (s_e_service_published[0] == 0) {
        return 0;
    }

    esp_openthread_task_switching_lock_release();
    int32_t result = mdns_service_remove("_meshcop-e", "_udp");
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    if (result == 0) {
        s_e_service_published[0] = 0;
    } else {
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to remove meshcop-e mdns service\n", esp_log_timestamp(), "OPENTHREAD");
    }

    return (uint32_t)result;
}
