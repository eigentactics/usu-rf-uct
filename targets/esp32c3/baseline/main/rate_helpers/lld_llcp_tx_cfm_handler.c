/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uintptr_t alias_word __attribute__((__may_alias__));
typedef uint16_t alias_halfword __attribute__((__may_alias__));

typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint8_t *(*pop_fn)(void *);
typedef void (*confirm_fn)(uint32_t, uint32_t);
typedef void (*release_fn)(void *);
typedef void (*link_fn)(uint32_t);

uint32_t lld_llcp_tx_cfm_handler(uint32_t msg_id, uint32_t param,
                                uint32_t src_id)
{
    (void)msg_id;
    (void)param;

    uint32_t link_id = src_id >> 8;
    uint8_t *env = (uint8_t *)(uintptr_t)
        *(const alias_word *)(const void *)(llc_env + 4u * link_id);

    if (env == 0) {
        /* The contents of the original .LC0 were not supplied. */
        ((assert_fn)r_plf_funcs_p[3])(link_id, 0, "llc_llcp.c", 1023);
    } else {
        uint8_t *entry = ((pop_fn)r_modules_funcs_p[16])(env + 40);
        uintptr_t callback =
            *(const alias_word *)(const void *)(entry + 4);

        if (callback != 0)
            ((confirm_fn)callback)(link_id, entry[9]);

        ((release_fn)r_modules_funcs_p[68])(entry);

        volatile alias_halfword *flags =
            (volatile alias_halfword *)(void *)(env + 66);
        *flags = (uint16_t)(*flags & 0xfffdu);
    }

    ((link_fn)r_ip_funcs_p[366])(link_id);
    return 0;
}
