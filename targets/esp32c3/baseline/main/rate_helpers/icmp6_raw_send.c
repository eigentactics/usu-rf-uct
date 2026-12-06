/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern int32_t infra_if_raw_send_task(void *);
extern int32_t esp_netif_tcpip_exec(int32_t (*)(void *), void *);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t);

struct icmp6_raw_send_args {
    uint8_t address[20];
    uint8_t address_type;
    uint8_t padding[3];
    uint32_t arg2;
    uint32_t arg0;
};

_Static_assert(offsetof(struct icmp6_raw_send_args, address_type) == 20, "address type offset");
_Static_assert(offsetof(struct icmp6_raw_send_args, arg2) == 24, "arg2 offset");
_Static_assert(offsetof(struct icmp6_raw_send_args, arg0) == 28, "arg0 offset");
_Static_assert(sizeof(struct icmp6_raw_send_args) == 32, "argument block size");

uint32_t icmp6_raw_send(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    struct icmp6_raw_send_args args;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    int32_t result;

    args.arg2 = arg2;
    args.address_type = 6;
    copy(args.address, (const void *)(uintptr_t)arg1, sizeof(args.address));
    args.arg0 = arg0;

    if (arg3 != 0) {
        return (uint32_t)infra_if_raw_send_task(&args);
    }

    esp_openthread_task_switching_lock_release();
    result = esp_netif_tcpip_exec(infra_if_raw_send_task, &args);
    esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    return (uint32_t)result;
}
