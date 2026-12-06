/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*event_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*event_send_fn)(void *);

uint32_t r_llc_hci_con_param_req_evt_send(void *connection,
                                         uint32_t interval_min,
                                         uint32_t interval_max,
                                         uint32_t latency,
                                         uint32_t timeout)
{
    event_alloc_fn allocate = (event_alloc_fn)r_modules_funcs_p[200 / 4];
    volatile uint8_t *event = allocate(0x1104u, connection, 0x3eu, 12u);

    event[0] = 6u;
    void **ip_table = *(void **volatile *)&r_ip_funcs_p;

    /* Byte 1 is padding and is left unchanged. */
    *(volatile uint16_t *)(event + 2) = (uint16_t)(uintptr_t)connection;
    *(volatile uint16_t *)(event + 4) = (uint16_t)interval_min;
    *(volatile uint16_t *)(event + 6) = (uint16_t)interval_max;
    *(volatile uint16_t *)(event + 8) = (uint16_t)latency;
    *(volatile uint16_t *)(event + 10) = (uint16_t)timeout;

    event_send_fn send = (event_send_fn)((void *volatile *)ip_table)[140 / 4];
    return send((void *)event);
}
