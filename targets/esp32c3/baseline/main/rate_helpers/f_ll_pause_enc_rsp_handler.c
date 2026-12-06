/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) env_word_t;
typedef uint16_t __attribute__((__may_alias__)) env_halfword_t;

typedef uint32_t (*get_state_fn)(uint32_t, uint32_t);
typedef void (*continue_proc_fn)(uint32_t, uint32_t, uint32_t);

static inline void *ip_func_at(uint32_t byte_offset)
{
    return ((void *volatile *)r_ip_funcs_p)[byte_offset / 4u];
}

uint32_t f_ll_pause_enc_rsp_handler(uint32_t link_id)
{
    uint32_t env_address =
        *(const volatile env_word_t *)(llc_env + (link_id << 2));
    const volatile env_halfword_t *flags =
        (const volatile env_halfword_t *)((uintptr_t)env_address + 66u);
    get_state_fn get_state = (get_state_fn)ip_func_at(1656u);

    if ((*flags & 1u) != 0u) {
        if (get_state(link_id, 0u) == 3u) {
            ((continue_proc_fn)ip_func_at(1428u))(link_id, 1u, 0u);
            return 0u;
        }

        if ((*flags & 1u) != 0u)
            return 36u;
    }

    get_state = (get_state_fn)ip_func_at(1656u);
    if (get_state(link_id, 1u) != 3u)
        return 36u;

    ((continue_proc_fn)ip_func_at(1436u))(link_id, 11u, 0u);
    return 0u;
}
