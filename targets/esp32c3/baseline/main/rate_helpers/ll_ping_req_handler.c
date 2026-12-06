/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void llc_ll_ping_rsp_pdu_send(void *);

typedef const uint8_t *(*ping_context_fn)(void *);

uint32_t ll_ping_req_handler(void *arg)
{
    ping_context_fn get_context = (ping_context_fn)r_plf_funcs_p[60];
    const uint8_t *context = get_context(arg);

    if (context[32] == 0)
        return 12;

    llc_ll_ping_rsp_pdu_send(arg);
    return 0;
}
