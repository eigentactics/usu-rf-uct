/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t word_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));

uint32_t f_ll_pause_enc_req_handler(uint32_t link_id)
{
    const uint8_t *env =
        (const uint8_t *)(uintptr_t)*(const word_t *)(llc_env + (link_id << 2));

    if ((*(const halfword_t *)(env + 66) & 1u) != 0u)
        return 36u;

    typedef uint32_t (*check_fn)(uint32_t, uint32_t);
    if (((check_fn)r_ip_funcs_p[1656 / 4])(link_id, 1u) != 0u)
        return 36u;

    typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    uint8_t *proc =
        ((alloc_fn)r_modules_funcs_p[200 / 4])(265u, 1u, 1u, 60u);
    proc[4] = 3u;

    typedef void (*init_fn)(uint8_t *, uint32_t, uint32_t);
    ((init_fn)r_ip_funcs_p[1668 / 4])(proc, link_id, 10u);

    typedef void (*register_fn)(uint32_t, uint32_t, uint8_t *);
    void **ip_funcs = r_ip_funcs_p;
    word_t callback = (word_t)(uintptr_t)ip_funcs[1440 / 4];
    register_fn register_proc = (register_fn)ip_funcs[1660 / 4];

    *(word_t *)proc = callback;
    proc[58] = 1u;
    register_proc(link_id, 1u, proc);

    typedef void (*continue_fn)(uint32_t, uint32_t, uint32_t);
    ((continue_fn)r_ip_funcs_p[1436 / 4])(link_id, 10u, 0u);

    return 0u;
}
