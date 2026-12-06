/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void otPlatInfraIfDiscoverNat64PrefixDone(void *instance,
                                                uint32_t infra_if_index,
                                                const void *prefix);

uint32_t otPlatInfraIfDiscoverNat64Prefix(void)
{
    register void *instance __asm__("a0");
    register uint32_t infra_if_index __asm__("a1");

    /* The original forwards the incoming a0 and a1 unchanged. */
    __asm__ volatile ("" : "=r"(instance), "=r"(infra_if_index) : : "memory");

    volatile struct {
        uint32_t address[4];
        uint8_t length;
    } prefix;

    prefix.address[0] = 0;
    prefix.address[1] = 0;
    prefix.address[2] = 0;
    prefix.address[3] = 0;
    prefix.length = 0;

    otPlatInfraIfDiscoverNat64PrefixDone(instance, infra_if_index,
                                        (const void *)&prefix);
    return 0;
}
