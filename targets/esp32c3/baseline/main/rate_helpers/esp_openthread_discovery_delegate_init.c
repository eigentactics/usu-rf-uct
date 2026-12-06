/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct otInstance otInstance;
typedef struct esp_openthread_mainloop_context_t esp_openthread_mainloop_context_t;

typedef void (*discovery_query_callback)(void *, const char *);
typedef void (*workflow_update_callback)(esp_openthread_mainloop_context_t *);
typedef void (*workflow_process_callback)(
    otInstance *, const esp_openthread_mainloop_context_t *);

extern int32_t _ZL15s_mdns_event_fd;

extern otInstance *esp_openthread_get_instance(void);
extern int eventfd(unsigned int initial_value, int flags);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern void otDnssdQuerySetCallbacks(otInstance *, discovery_query_callback,
                                    discovery_query_callback, void *);
extern uint32_t esp_openthread_platform_workflow_register(
    workflow_update_callback, workflow_process_callback, const char *);

extern void _ZL26handle_discovery_subscribePvPKc(void *, const char *);
extern void _ZL28handle_discovery_unsubscribePvPKc(void *, const char *);
extern void _ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t(
    esp_openthread_mainloop_context_t *);
extern void _ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t(
    otInstance *, const esp_openthread_mainloop_context_t *);

uint32_t esp_openthread_discovery_delegate_init(void)
{
    otInstance *instance = esp_openthread_get_instance();

    if (_ZL15s_mdns_event_fd >= 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Discovery delegate already initialized\n", timestamp, "OPENTHREAD", "esp_openthread_discovery_delegate_init", 608);
        return 258;
    }

    int fd = eventfd(0, 0);
    _ZL15s_mdns_event_fd = fd;
    if (fd < 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to create discovery delegate eventfd\n", timestamp, "OPENTHREAD", "esp_openthread_discovery_delegate_init", 611);
        return UINT32_MAX;
    }

    otDnssdQuerySetCallbacks(instance,
                             _ZL26handle_discovery_subscribePvPKc,
                             _ZL28handle_discovery_unsubscribePvPKc,
                             NULL);

    return esp_openthread_platform_workflow_register(
        _ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t,
        _ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t,
        "discovery");
}
