/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t);
extern int32_t esp_netif_tcpip_exec(int32_t (*)(void *), void *);

/* The original object's local callback must be exposed to this translation unit at link time. */
extern int32_t _ZL18dhcp6_pd_send_taskPv(void *);

struct dhcp6_pd_send_args {
    uint32_t message;
    uint8_t address[20];
    uint32_t length;
};

_Static_assert(offsetof(struct dhcp6_pd_send_args, address) == 4, "address offset");
_Static_assert(offsetof(struct dhcp6_pd_send_args, length) == 24, "length offset");
_Static_assert(sizeof(struct dhcp6_pd_send_args) == 28, "context size");

uint32_t otPlatInfraIfDhcp6PdClientSend(uint32_t unused, uint32_t message,
                                      uint32_t address, uint32_t length)
{
    struct dhcp6_pd_send_args args;

    (void)unused;
    args.message = message;
    args.length = length;
    copy_bytes(args.address, (const void *)(uintptr_t)address, sizeof args.address);

    esp_openthread_task_switching_lock_release();
    (void)esp_netif_tcpip_exec(_ZL18dhcp6_pd_send_taskPv, &args);
    return esp_openthread_task_switching_lock_acquire(UINT32_MAX);
}
