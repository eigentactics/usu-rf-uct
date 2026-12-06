/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_llc_cmd_stat_send(void *dest, uint32_t src, uint32_t status)
{
    typedef uint8_t *(*alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
    typedef uint32_t (*send_fn)(void *);

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *event = alloc(0x1102u, dest, src, 1u);
    event[0] = (uint8_t)status;

    send_fn send = (send_fn)r_ip_funcs_p[140 / 4];
    return send(event);
}
