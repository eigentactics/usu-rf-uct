/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct mdns_result_s;

extern void esp_openthread_task_switching_lock_release(void);
extern void mdns_query_results_free(struct mdns_result_s *results);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t ticks);

uint32_t _ZL30mdns_query_results_free_lockedP13mdns_result_s(uint32_t results)
{
    esp_openthread_task_switching_lock_release();
    mdns_query_results_free((struct mdns_result_s *)(uintptr_t)results);
    return esp_openthread_task_switching_lock_acquire(UINT32_MAX);
}
