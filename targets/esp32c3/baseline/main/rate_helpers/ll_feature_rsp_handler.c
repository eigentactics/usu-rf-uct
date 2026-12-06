/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

typedef uint8_t *llc_env_slot_t __attribute__((__may_alias__));
typedef uint16_t llc_flags_t __attribute__((__may_alias__));

typedef uint32_t (*llc_query_fn)(uint32_t, uint32_t);
typedef void (*llc_continue_fn)(uint32_t, uint32_t);

uint32_t ll_feature_rsp_handler(uint32_t link_id, void *pdu)
{
    uint8_t *env = ((const llc_env_slot_t *)(const void *)llc_env)[link_id];
    const volatile uint8_t *src = pdu;
    volatile uint8_t *dst = env + 48;

    for (unsigned i = 0; i < 8; ++i)
        dst[i] = src[i + 1];

    volatile llc_flags_t *flags = (volatile llc_flags_t *)(void *)(env + 66);
    *flags = (uint16_t)(*flags | 0x0080u);

    llc_query_fn query = (llc_query_fn)r_ip_funcs_p[1656 / 4];
    if (query(link_id, 0) == 4u) {
        llc_continue_fn advance = (llc_continue_fn)r_ip_funcs_p[1456 / 4];
        advance(link_id, 0);
    }

    return 0;
}
