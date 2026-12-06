/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *esp_openthread_get_instance(void);
extern uint32_t otThreadGetDeviceRole(void *instance);
extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int32_t notify_lwip_send_ra(void *context);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *context);
extern uint32_t esp_log_timestamp(void);

/* Capture the RV32 a0 value exposed by the original tail call. */
extern uint32_t esp_log(int level, const char *tag, const char *format, ...);

uint32_t br_second_netif_callback(uint32_t flags)
{
    if ((flags & 4u) == 0u)
        return 0u;

    uint32_t role = otThreadGetDeviceRole(esp_openthread_get_instance());
    esp_openthread_task_switching_lock_release();

    int32_t status = 0;
    if (role - 2u <= 2u) {
        status = esp_netif_tcpip_exec(notify_lwip_send_ra,
                                     (void *)(uintptr_t)1u);
    } else if (role == 0u) {
        status = esp_netif_tcpip_exec(notify_lwip_send_ra,
                                     (void *)(uintptr_t)3u);
    }

    uint32_t lock_result =
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    if (status == 0)
        return lock_result;

    uint32_t timestamp = esp_log_timestamp();
    const char *tag = "OPENTHREAD"; /* Retail .LC0. */
    /* Retail: esp_log(1, .LC0, .LC1, timestamp, .LC0, __FUNCTION__, 224). */
    return esp_log(1, tag, "E (%lu) %s: %s(%d): Failed to notify lwip to send RA\n", timestamp, tag, __func__, 224);
}
