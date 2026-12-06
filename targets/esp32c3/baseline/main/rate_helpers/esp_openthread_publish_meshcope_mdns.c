/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct otInstance otInstance;

typedef struct mdns_txt_item {
    const char *key;
    const char *value;
} mdns_txt_item_t;

extern uint8_t OPENTHREAD_EVENT[];
extern uint8_t s_e_service_published[];

extern otInstance *esp_openthread_get_instance(void);
extern int32_t esp_event_post(const char *event_base, int32_t event_id,
                              const void *event_data, size_t event_data_size,
                              uint32_t ticks_to_wait);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern uint16_t otBorderAgentEphemeralKeyGetUdpPort(otInstance *instance);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks_to_wait);
extern int32_t mdns_service_add(const char *instance_name,
                                const char *service_type, const char *proto,
                                uint16_t port, mdns_txt_item_t *txt,
                                size_t num_items);

uint32_t esp_openthread_publish_meshcope_mdns(uint32_t instance_name)
{
    otInstance *instance = esp_openthread_get_instance();
    uint32_t event_base = (uint32_t)OPENTHREAD_EVENT[0]
                        | (uint32_t)OPENTHREAD_EVENT[1] << 8
                        | (uint32_t)OPENTHREAD_EVENT[2] << 16
                        | (uint32_t)OPENTHREAD_EVENT[3] << 24;

    /* The original log tag and format strings were not supplied. */
    const char *tag = "OPENTHREAD";
    if (esp_event_post((const char *)(uintptr_t)event_base, 15, NULL, 0, 0) != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, tag, "E (%lu) %s: Failed to post OpenThread publish meshcop-e service event\n", timestamp, tag);
    }

    if (s_e_service_published[0] != 0) {
        return 0;
    }

    uint16_t port = otBorderAgentEphemeralKeyGetUdpPort(instance);
    esp_openthread_task_switching_lock_release();
    int32_t result = mdns_service_add((const char *)(uintptr_t)instance_name,
                                      "_meshcop-e", "_udp", port, NULL, 0);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    if (result != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, tag, "E (%lu) %s: %s(%d): Failed to publish meshcop-e mdns service\n", timestamp, tag, "esp_openthread_publish_meshcope_mdns", 120);
        return (uint32_t)result;
    }

    s_e_service_published[0] = 1;
    return 0;
}
