/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_netif_prefix[];

/* Use the external symbol without allowing memcpy to be inlined. */
extern void *prefix_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t esp_openthread_second_netif_get_prefix(void)
{
    /* The RV32 caller supplies the result buffer in a0. */
    register void *dst __asm__("a0");
    __asm__ volatile ("" : "=r"(dst));

    return (uint32_t)(uintptr_t)prefix_memcpy(dst, s_netif_prefix, 17);
}
