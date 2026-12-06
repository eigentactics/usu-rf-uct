/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void **r_ip_funcs_p;

/* Use a non-builtin name so the three calls to memcpy are retained. */
extern void *copy_pdu_field(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*pdu_send_fn)(uint32_t, void *, uint32_t);

uint32_t llc_ll_enc_req_pdu_send(uint32_t link_id, uint32_t ediv,
                                 uint32_t rand_addr, uint32_t skdm_addr,
                                 uint32_t ivm_addr)
{
    _Alignas(4) uint8_t pdu[24];

    pdu[0] = 3;
    /* Byte 9 is padding and is left untouched by the original. */
    pdu[10] = (uint8_t)ediv;
    pdu[11] = (uint8_t)(ediv >> 8);

    copy_pdu_field(pdu + 1, (const void *)(uintptr_t)rand_addr, 8);
    copy_pdu_field(pdu + 12, (const void *)(uintptr_t)skdm_addr, 8);
    copy_pdu_field(pdu + 20, (const void *)(uintptr_t)ivm_addr, 4);

    pdu_send_fn send = (pdu_send_fn)r_ip_funcs_p[1460 / 4];
    return send(link_id, pdu, 0);
}
