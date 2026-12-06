/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uint32_t (*rx_handler_t)(uint32_t);
typedef uint32_t (*fallback_handler_t)(uint32_t, uint32_t,
                                       const char *, uint32_t);

uint32_t r_lld_con_rx_isr(uint32_t link_id)
{
    const env_word_t *slot =
        (const env_word_t *)((uintptr_t)lld_con_env + (link_id << 2));

    if (*slot != 0)
        return ((rx_handler_t)r_ip_funcs_p[227])(link_id);

    /* The original .LC0 string is not available. */
    return ((fallback_handler_t)r_plf_funcs_p[3])(link_id, 0, "lld_con.c", 3479);
}
