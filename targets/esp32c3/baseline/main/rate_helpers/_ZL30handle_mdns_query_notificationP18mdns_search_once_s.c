/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>

struct completed_search {
    uint32_t search;
    struct completed_search *next;
};

extern struct completed_search *_ZL25s_completed_searches_head;
extern struct completed_search *_ZL25s_completed_searches_tail;
extern int _ZL15s_mdns_event_fd;

extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_log_timestamp(void);

/* Observe RV32 a0 on return, as the original failure path does. */
extern uint32_t esp_log(uint32_t config, const char *tag,
                        const char *format, ...);

uint32_t _ZL30handle_mdns_query_notificationP18mdns_search_once_s(uint32_t search)
{
    uint64_t notification = 1;
    struct completed_search *entry = malloc(8);

    if (entry == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        return esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to queue completed mDNS search %p\n", timestamp, "OPENTHREAD", "handle_mdns_query_notification", 206, search);
    }

    entry->search = search;
    entry->next = NULL;

    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    struct completed_search *tail = _ZL25s_completed_searches_tail;
    if (tail != NULL) {
        tail->next = entry;
    } else {
        _ZL25s_completed_searches_head = entry;
    }
    _ZL25s_completed_searches_tail = entry;
    esp_openthread_task_switching_lock_release();

    return (uint32_t)write(_ZL15s_mdns_event_fd, &notification, 8);
}
