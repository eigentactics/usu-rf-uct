/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*send_fn)(void *);

uint32_t r_llc_hci_nb_cmp_pkts_evt_send(void *handle, uint32_t count)
{
    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    unsigned char *event = alloc(0x1103u, handle, 19u, 6u);

    *(volatile unsigned char *)event = 1;

    void **ip = *(void **volatile *)&r_ip_funcs_p;

    *(volatile uint16_t *)(event + 2) = (uint16_t)(uintptr_t)handle;
    *(volatile uint16_t *)(event + 4) = (uint16_t)count;

    send_fn send = (send_fn)((void *volatile *)ip)[35];
    return send(event);
}
