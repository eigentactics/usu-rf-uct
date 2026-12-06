/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t _ZL10g_resolver[] __attribute__((aligned(4)));
extern uint8_t _ZL3TAG[];

typedef struct otInstance otInstance;
typedef struct esp_openthread_mainloop_context_t esp_openthread_mainloop_context_t;
typedef void (*workflow_update_fn)(esp_openthread_mainloop_context_t *);
typedef void (*workflow_process_fn)(otInstance *,
                                    const esp_openthread_mainloop_context_t *);

extern uint32_t esp_openthread_get_alloc_caps(void);
extern void *heap_caps_calloc(size_t, size_t, uint32_t);
extern int32_t _ZN8Resolver4InitEv(void *);
extern void _ZN8Resolver6DeinitEv(void *);
extern void _ZdlPvj(void *, size_t);

extern void _ZL28dns_upstream_resolver_updateP33esp_openthread_mainloop_context_t(
    esp_openthread_mainloop_context_t *);
extern void _ZL29dns_upstream_resolver_processP10otInstancePK33esp_openthread_mainloop_context_t(
    otInstance *, const esp_openthread_mainloop_context_t *);
extern int32_t esp_openthread_platform_workflow_register(
    workflow_update_fn, workflow_process_fn, const char *);

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

typedef uintptr_t resolver_word __attribute__((__may_alias__));

uint32_t esp_openthread_dns_upstream_resolver_init(void)
{
    resolver_word *const slot = (resolver_word *)(void *)_ZL10g_resolver;

    if (*slot != 0) {
        return 259;
    }

    uint32_t caps = esp_openthread_get_alloc_caps();
    uint32_t *resolver = heap_caps_calloc(1, 8, caps);
    if (resolver == NULL) {
        *slot = 0;
        return 257;
    }

    resolver[0] = 0;
    resolver[1] = 0;
    *slot = (uintptr_t)resolver;

    uint32_t result = 257;
    if (_ZN8Resolver4InitEv(resolver) == 0) {
        /* Retail .LC18: "dns_upstream_query". */
        result = (uint32_t)esp_openthread_platform_workflow_register(
            _ZL28dns_upstream_resolver_updateP33esp_openthread_mainloop_context_t,
            _ZL29dns_upstream_resolver_processP10otInstancePK33esp_openthread_mainloop_context_t,
            "dns_upstream_query");
        if (result == 0) {
            return 0;
        }
        _ZN8Resolver6DeinitEv((void *)*slot);
    }

    void *current = (void *)*slot;
    if (current != NULL) {
        _ZdlPvj(current, 8);
    }
    *slot = 0;

    uint32_t timestamp = esp_log_timestamp();
    /* Retail: esp_log(1, TAG, .LC19, timestamp, TAG). */
    esp_log(1, (const char *)_ZL3TAG, "E (%lu) %s: Failed to initialize dns upstream resolver\n",
            timestamp, (const char *)_ZL3TAG);
    return result;
}
