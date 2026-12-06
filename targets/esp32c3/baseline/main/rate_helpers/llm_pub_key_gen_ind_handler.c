/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_llm_env;
extern uint8_t rwip_param[];

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);
typedef uint8_t (*param_set_fn)(uint8_t, uint8_t, uint8_t *);
typedef param_set_fn param_set_slot __attribute__((__may_alias__));

uint32_t llm_pub_key_gen_ind_handler(uint32_t unused, uint32_t key_addr)
{
    (void)unused;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1104, 0, 62, 66);
    const uint8_t *key = (const uint8_t *)(uintptr_t)key_addr;

    event[0] = 8;
    event[1] = 0;

    /* Keep these as two external calls even when built with optimization. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(event + 2, key, 32);
    copy(event + 34, key + 32, 32);

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(event);

    uint8_t *env = p_llm_env;
    param_set_fn set_param = *(const param_set_slot *)(rwip_param + 4);
    (void)set_param(128, 32, env + 164);

    return 0;
}
