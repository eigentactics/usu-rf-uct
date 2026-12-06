/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef struct otInstance otInstance;
typedef struct otSrpServerHost otSrpServerHost;

extern bool otSrpServerHostIsDeleted(const otSrpServerHost *host);
extern const char *otSrpServerHostGetFullName(const otSrpServerHost *host);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int32_t mdns_delegate_hostname_remove(const char *hostname);
extern otInstance *esp_openthread_get_instance(void);
extern uint32_t handle_host_update(uint32_t update_id, uint32_t host_word);

/* Model the RV32 a0 value that the original wrapper leaves as its return. */
extern uint32_t otSrpServerHandleServiceUpdateResult(otInstance *instance,
                                                    uint32_t update_id,
                                                    int error);

uint32_t handle_service_update(uint32_t update_id, uint32_t host_word)
{
    const otSrpServerHost *host = (const otSrpServerHost *)(uintptr_t)host_word;

    if (!otSrpServerHostIsDeleted(host)) {
        esp_log(3, "OPENTHREAD", "I (%lu) %s: Host update\n", esp_log_timestamp(), "OPENTHREAD");
        return handle_host_update(update_id, host_word);
    }

    esp_log(3, "OPENTHREAD", "I (%lu) %s: Host delete\n", esp_log_timestamp(), "OPENTHREAD");

    char hostname[65];
    const char *full_name = otSrpServerHostGetFullName(host);
    const char *dot = strchr(full_name, '.');
    uintptr_t length = (uintptr_t)dot - (uintptr_t)full_name;
    if (length > 64u) {
        length = 64u;
    }
    strncpy(hostname, full_name, (size_t)length);
    hostname[length] = '\0';

    /* Retail: esp_log(3, .LC0, .LC19, timestamp, .LC0, hostname). */
    esp_log(3, "OPENTHREAD", "I (%lu) %s: delete host %s\n", esp_log_timestamp(), "OPENTHREAD", hostname);
    esp_openthread_task_switching_lock_release();
    int32_t status = mdns_delegate_hostname_remove(hostname);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    otInstance *instance = esp_openthread_get_instance();
    return otSrpServerHandleServiceUpdateResult(instance, update_id, status != 0);
}
