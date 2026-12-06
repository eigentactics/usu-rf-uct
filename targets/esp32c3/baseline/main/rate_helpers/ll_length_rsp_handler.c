/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*proc_id_fn)(void *, uint32_t);
typedef void *(*proc_get_fn)(void *, uint32_t);
typedef void (*proc_complete_fn)(void *, uint32_t);

/* The original uses aligned, little-endian halfword accesses. */
typedef uint16_t halfword __attribute__((__may_alias__));

uint32_t ll_length_rsp_handler(void *link, void *pdu)
{
    const volatile halfword *rsp = pdu;
    uint32_t status = 32;

    if (((proc_id_fn)r_ip_funcs_p[1656 / 4])(link, 0) != 7)
        return 36;

    if (rsp[1] > 26 && rsp[3] > 26 &&
        rsp[2] > 327 && rsp[4] > 327) {
        volatile halfword *proc =
            ((proc_get_fn)r_ip_funcs_p[1652 / 4])(link, 0);

        for (unsigned i = 0; i < 4; ++i) {
            uint16_t peer = rsp[1 + i];
            uint16_t current = proc[4 + i];
            proc[4 + i] = peer < current ? peer : current;
        }
        status = 0;
    }

    ((proc_complete_fn)r_ip_funcs_p[1492 / 4])(link, status);
    return status;
}
