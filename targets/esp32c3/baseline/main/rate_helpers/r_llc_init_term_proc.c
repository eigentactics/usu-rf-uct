/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_llc_init_term_proc(void *link, uint32_t reason)
{
    typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*init_fn)(void *, void *, uint32_t);
    typedef uint32_t (*send_fn)(void *);

    uint32_t task = ((uint32_t)(uintptr_t)link << 8) | UINT32_C(1);
    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *proc = alloc(264, task, task, 12);

    proc[4] = 1;
    init_fn init = (init_fn)r_ip_funcs_p[1668 / 4];
    init(proc, link, 0);

    void *callback = r_ip_funcs_p[1384 / 4];
    proc[8] = (uint8_t)reason;
    proc[9] = (uint8_t)reason;
    *(void **)proc = callback;

    send_fn send = (send_fn)r_modules_funcs_p[224 / 4];
    return send(proc);
}
