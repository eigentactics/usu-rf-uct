/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct otInstance otInstance;
typedef void (*otBorderAgentMeshCoPServiceChangedCallback)(void *context);

extern uint8_t s_service_published[];
extern otInstance *esp_openthread_get_instance(void);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks_to_wait);
extern int32_t mdns_service_remove(const char *service_type, const char *proto);
extern void otBorderAgentSetMeshCoPServiceChangedCallback(
    otInstance *instance,
    otBorderAgentMeshCoPServiceChangedCallback callback,
    void *context);

uint32_t esp_openthread_remove_meshcop_mdns(void)
{
    if (s_service_published[0] == 0) {
        return 0;
    }

    otInstance *instance = esp_openthread_get_instance();
    esp_openthread_task_switching_lock_release();
    int32_t result = mdns_service_remove("_meshcop", "_udp");
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    if (result == 0) {
        s_service_published[0] = 0;
        otBorderAgentSetMeshCoPServiceChangedCallback(instance, NULL, NULL);
    }

    return (uint32_t)result;
}
