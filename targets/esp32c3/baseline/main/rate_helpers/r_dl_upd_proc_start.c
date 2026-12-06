/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*proc_init_fn)(void *, void *, uint32_t);
typedef uint32_t (*msg_send_fn)(void *);

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u16(uint8_t *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

static void store_u32(uint8_t *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

uint32_t r_dl_upd_proc_start(void *arg)
{
    uint32_t link = (uint32_t)(uintptr_t)arg;
    uint8_t *env;
    uint16_t requested;
    uint16_t current;

    memcpy(&env, llc_env + (link << 2), sizeof env);

    requested = load_u16(env + 32);
    current = load_u16(env + 20);
    if (requested == current) {
        requested = load_u16(env + 34);
        current = load_u16(env + 24);
        if (requested == current)
            return link;
    }

    uint32_t task = (link << 8) | 1u;
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *msg = alloc(266u, task, task, 20u);

    msg[4] = 7;
    proc_init_fn init = (proc_init_fn)r_ip_funcs_p[1668 / 4];
    init(msg, arg, 0u);

    store_u32(msg, (uint32_t)(uintptr_t)r_ip_funcs_p[1484 / 4]);
    store_u16(msg + 8, load_u16(env + 32));
    requested = load_u16(env + 34);
    msg[16] = 0;
    store_u16(msg + 10, requested);
    store_u32(msg + 12, UINT32_C(0x429000fb));

    msg_send_fn send = (msg_send_fn)r_modules_funcs_p[224 / 4];
    return send(msg);
}
