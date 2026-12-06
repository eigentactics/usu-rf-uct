/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t);
extern int close(int);

static volatile uint32_t *resolver_word(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

uint32_t _ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery(
    uint32_t self, uint32_t query)
{
    uint32_t result = self;

    for (uint32_t i = 0; i < *resolver_word(self + 4u); ++i) {
        uint32_t offset = i * 8u;
        uint32_t entry = *resolver_word(self) + offset;

        if (*resolver_word(entry) != query) {
            continue;
        }

        if ((*resolver_word(entry + 4u) & UINT32_C(0x80000000)) == 0) {
            esp_openthread_task_switching_lock_release();

            entry = *resolver_word(self) + offset;
            close((int32_t)*resolver_word(entry + 4u));

            result = esp_openthread_task_switching_lock_acquire(UINT32_MAX);

            entry = *resolver_word(self) + offset;
            *resolver_word(entry + 4u) = UINT32_MAX;
        }

        *resolver_word(entry) = 0;
    }

    return result;
}
