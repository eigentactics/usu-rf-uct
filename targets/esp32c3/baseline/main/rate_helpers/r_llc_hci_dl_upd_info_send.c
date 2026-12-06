/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *(*event_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*event_send_fn)(void *);

uint32_t r_llc_hci_dl_upd_info_send(void *arg0, uint32_t arg1,
                                   uint32_t arg2, uint32_t arg3,
                                   uint32_t arg4, void *arg5)
{
    event_alloc_fn alloc = (event_alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1104u, arg0, 62u, 12u);

    ( (volatile uint8_t *)event )[0] = 7u;
    void **ip_funcs = r_ip_funcs_p;

    *(volatile uint16_t *)(event + 2) = (uint16_t)(uintptr_t)arg0;
    *(volatile uint16_t *)(event + 8) = (uint16_t)(uintptr_t)arg5;
    *(volatile uint16_t *)(event + 10) = (uint16_t)arg4;
    *(volatile uint16_t *)(event + 4) = (uint16_t)arg3;
    *(volatile uint16_t *)(event + 6) = (uint16_t)arg2;

    return ((event_send_fn)ip_funcs[35])(event);
}
