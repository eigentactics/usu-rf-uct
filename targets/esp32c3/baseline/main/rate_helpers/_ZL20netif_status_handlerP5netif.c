/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void _ZL23handle_netif_state_taskPv(void *);
extern int32_t esp_openthread_task_queue_post(void (*task)(void *), void *arg);
extern _Noreturn void __assert_func(const char *file, int line,
                                    const char *function, const char *expr);

uint32_t _ZL20netif_status_handlerP5netif(void)
{
    if (esp_openthread_task_queue_post(_ZL23handle_netif_state_taskPv, 0) != 0) {
        __assert_func(0, 0, 0, 0);
    }

    return 0;
}
