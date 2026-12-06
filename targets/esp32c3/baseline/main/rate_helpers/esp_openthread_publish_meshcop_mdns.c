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

extern uint8_t s_service_published[];

extern otInstance *esp_openthread_get_instance(void);
extern uint16_t otBorderAgentGetUdpPort(otInstance *instance);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int32_t mdns_service_add(const char *instance_name,
                                const char *service_type,
                                const char *protocol,
                                uint16_t port,
                                mdns_txt_item_t txt[],
                                size_t txt_count);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern void update_meshcop_mdns(void *context);
extern void otBorderAgentSetMeshCoPServiceChangedCallback(
    otInstance *instance, void (*callback)(void *), void *context);

uint32_t esp_openthread_publish_meshcop_mdns(void)
{
    const char *instance_name;

    /* The object passes the incoming a0 to mdns_service_add even though
       the supplied C prototype declares no arguments. */
    __asm__ volatile ("mv %0, a0" : "=r"(instance_name) : : "memory");

    if (s_service_published[0] != 0) {
        return 0;
    }

    otInstance *instance = esp_openthread_get_instance();
    uint16_t port = otBorderAgentGetUdpPort(instance);
    esp_openthread_task_switching_lock_release();

    int32_t result = mdns_service_add(instance_name, "_meshcop", "_udp",
                                      port, NULL, 0);
    if (result != 0) {
        uint32_t timestamp = esp_log_timestamp();
        /* The supplied dump does not include the .LC0 tag bytes. */
        const char *tag = "OPENTHREAD";
        esp_log(1, tag, "E (%lu) %s: %s(%d): Failed to publish meshcop mdns service\n", timestamp, tag, "esp_openthread_publish_meshcop_mdns", 77);
        (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
        return (uint32_t)result;
    }

    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    s_service_published[0] = 1;
    otBorderAgentSetMeshCoPServiceChangedCallback(instance,
                                                 update_meshcop_mdns, NULL);
    return 0;
}
