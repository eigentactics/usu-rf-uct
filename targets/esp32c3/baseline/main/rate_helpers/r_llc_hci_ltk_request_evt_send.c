/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

/* Use a non-builtin C name to retain the external memcpy call. */
extern void *event_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void *(*event_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*event_send_fn)(void *);

uint32_t r_llc_hci_ltk_request_evt_send(void *handle, uint32_t ediv,
                                      uint32_t rand_addr)
{
    event_alloc_fn alloc = (event_alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1104u, handle, 0u, 14u);

    event[0] = 5;
    *(uint16_t *)(event + 2) = (uint16_t)(uintptr_t)handle;
    *(uint16_t *)(event + 12) = (uint16_t)ediv;
    event_memcpy(event + 4, (const void *)(uintptr_t)rand_addr, 8);

    return ((event_send_fn)r_ip_funcs_p[35])(event);
}
