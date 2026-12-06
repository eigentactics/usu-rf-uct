/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

extern uint8_t _ZL25s_completed_searches_head[];
extern uint8_t _ZL25s_completed_searches_tail[];
extern uint8_t _ZL15s_mdns_event_fd[];

typedef struct otInstance otInstance;
typedef void (*dnssd_query_callback)(void *, const char *);

extern bool esp_openthread_task_switching_lock_acquire(uint32_t);
extern void esp_openthread_task_switching_lock_release(void);
extern int close(int);
extern otInstance *esp_openthread_get_instance(void);
extern void otDnssdQuerySetCallbacks(otInstance *, dnssd_query_callback,
                                    dnssd_query_callback, void *);
extern int32_t esp_openthread_platform_workflow_unregister(const char *);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int32_t alias_i32 __attribute__((__may_alias__));

uint32_t esp_openthread_discovery_delegate_deinit(void)
{
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    alias_u32 *head = (alias_u32 *)(void *)_ZL25s_completed_searches_head;
    alias_u32 *tail = (alias_u32 *)(void *)_ZL25s_completed_searches_tail;
    uint32_t current = *head;
    *head = 0;
    *tail = 0;

    esp_openthread_task_switching_lock_release();

    alias_i32 *fd = (alias_i32 *)(void *)_ZL15s_mdns_event_fd;
    (void)close(*fd);
    *fd = -1;

    while (current != 0) {
        uint8_t *node = (uint8_t *)(uintptr_t)current;
        uint32_t next = *(const alias_u32 *)(const void *)(node + 4);
        free(node);
        current = next;
    }

    otDnssdQuerySetCallbacks(esp_openthread_get_instance(), 0, 0, NULL);

    return (uint32_t)esp_openthread_platform_workflow_unregister("discovery");
}
