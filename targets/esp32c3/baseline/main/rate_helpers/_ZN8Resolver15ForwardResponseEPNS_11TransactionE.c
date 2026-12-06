/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <unistd.h>

extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t timeout);
extern void *esp_openthread_get_instance(void);
extern void *otUdpNewMessage(void *instance, const void *settings);
extern int otMessageAppend(void *message, const void *data, uint16_t length);

/* These declarations capture the raw RV32 a0 values left by the callees. */
extern uint32_t otPlatDnsUpstreamQueryDone(void *instance, void *query,
                                         void *message);
extern uint32_t otMessageFree(void *message);

typedef uint32_t transaction_word __attribute__((__may_alias__));

uint32_t _ZN8Resolver15ForwardResponseEPNS_11TransactionE(
    uint32_t resolver, uint32_t transaction)
{
    unsigned char buffer[512];
    const transaction_word *txn =
        (const transaction_word *)(uintptr_t)transaction;

    (void)resolver;

    esp_openthread_task_switching_lock_release();
    ssize_t length = read((int32_t)txn[1], buffer, sizeof(buffer));
    uint32_t result = esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    if (length <= 0)
        return result;

    void *instance = esp_openthread_get_instance();
    void *message = otUdpNewMessage(instance, 0);
    if (message == 0)
        return 0;

    if (otMessageAppend(message, buffer, (uint16_t)length) != 0)
        return otMessageFree(message);

    instance = esp_openthread_get_instance();
    return otPlatDnsUpstreamQueryDone(instance, (void *)(uintptr_t)txn[0],
                                     message);
}
