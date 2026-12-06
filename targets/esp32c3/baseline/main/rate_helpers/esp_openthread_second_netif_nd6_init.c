/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_netif_prefix[];
extern uint8_t s_raw_pcb[];
extern uint8_t s_netif[];

struct esp_netif_obj;
struct otInstance;

extern void *esp_netif_get_netif_impl(struct esp_netif_obj *netif);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t timeout);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *arg);
extern int32_t second_netif_do_init(void *arg);
extern int32_t notify_lwip_send_ra(void *arg);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern struct otInstance *esp_openthread_get_instance(void);
extern void br_second_netif_callback(uint32_t flags, void *context);
extern int otSetStateChangedCallback(struct otInstance *instance,
                                     void (*callback)(uint32_t, void *),
                                     void *context);

/* Keep the external memcpy call even when fixed-size copies are inlined. */
extern void *prefix_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t __attribute__((__may_alias__)) word32;

uint32_t esp_openthread_second_netif_nd6_init(uint32_t netif,
                                            uint32_t prefix,
                                            uint32_t prefix_length)
{
    uint8_t *copied = prefix_copy(s_netif_prefix,
                                  (const void *)(uintptr_t)prefix, 16);
    uint32_t raw_pcb = *(const volatile word32 *)(const void *)s_raw_pcb;
    ((volatile uint8_t *)copied)[16] = (uint8_t)prefix_length;

    if (raw_pcb != 0)
        return 259;
    if (netif == 0)
        return 258;

    void *impl = esp_netif_get_netif_impl(
        (struct esp_netif_obj *)(uintptr_t)netif);
    *(volatile word32 *)(void *)s_netif = (uint32_t)(uintptr_t)impl;

    esp_openthread_task_switching_lock_release();

    int32_t result = esp_netif_tcpip_exec(second_netif_do_init, NULL);
    if (result != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to initialize the second netif\n", timestamp, "OPENTHREAD");
    } else {
        result = esp_netif_tcpip_exec(notify_lwip_send_ra, NULL);
    }

    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    if (result != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Unable to notify lwip to send RA\n", timestamp, "OPENTHREAD");
        return (uint32_t)result;
    }

    struct otInstance *instance = esp_openthread_get_instance();
    return otSetStateChangedCallback(instance, br_second_netif_callback, NULL)
               ? UINT32_MAX
               : 0;
}
