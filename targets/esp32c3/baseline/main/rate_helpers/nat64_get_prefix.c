/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *esp_openthread_get_instance(void);
extern int otBorderRoutingGetNat64Prefix(void *instance, void *prefix);
extern void __assert_func(const char *file, int line, const char *func,
                          const char *expr);

uint32_t nat64_get_prefix(uint32_t address)
{
    uint8_t *out = (uint8_t *)(uintptr_t)address;
    _Alignas(4) uint8_t prefix[20];
    void *(*volatile clear_bytes)(void *, int, size_t) = memset;

    clear_bytes(out, 0, 24);

    void *instance = esp_openthread_get_instance();
    if (otBorderRoutingGetNat64Prefix(instance, prefix) == 0) {
        uint8_t length = prefix[16];

        if ((length & 7u) != 0)
            __assert_func(NULL, 0, NULL, NULL);

        void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
        copy_bytes(out, prefix, 16);
        out[20] = length;
    }

    return address;
}
