/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void *scan_addr_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t ble_ll_scan_set_perfer_addr(uint32_t addr)
{
    if (addr == 0)
        return 0;

    typedef uint8_t *(*get_addr_fn)(uint32_t);
    get_addr_fn get_addr = (get_addr_fn)r_ip_funcs_p[581];
    uint8_t *dst = get_addr(addr);

    return (uint32_t)(uintptr_t)scan_addr_memcpy(
        dst + 2, (const void *)(uintptr_t)addr, 6);
}
