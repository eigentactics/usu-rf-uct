/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_raw_pcb[];
extern uint8_t s_netif[];

typedef struct otInstance otInstance;
typedef int32_t (*tcpip_callback_t)(void *);
typedef void (*state_change_callback_t)(uint32_t, void *);
typedef uint32_t alias_word_t __attribute__((__may_alias__));

extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int32_t esp_netif_tcpip_exec(tcpip_callback_t callback, void *context);
extern int32_t second_netif_do_deinit(void *context);
extern otInstance *esp_openthread_get_instance(void);
extern void br_second_netif_callback(uint32_t flags, void *context);
extern void otRemoveStateChangeCallback(otInstance *instance,
                                        state_change_callback_t callback,
                                        void *context);

uint32_t esp_openthread_second_netif_nd6_deinit(void)
{
    if (*(const alias_word_t *)(const void *)s_raw_pcb == 0)
        return 259u;

    esp_openthread_task_switching_lock_release();
    (void)esp_netif_tcpip_exec(second_netif_do_deinit, NULL);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    otInstance *instance = esp_openthread_get_instance();
    otRemoveStateChangeCallback(instance, br_second_netif_callback, NULL);

    *(alias_word_t *)(void *)s_netif = 0;
    return 0;
}
