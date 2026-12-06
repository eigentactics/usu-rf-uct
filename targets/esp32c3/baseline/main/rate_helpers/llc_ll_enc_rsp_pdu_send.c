/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;

uint32_t llc_ll_enc_rsp_pdu_send(uint32_t link, uint32_t skd, uint32_t iv)
{
    typedef uint32_t (*send_fn)(uint32_t, uint8_t *, uint32_t);
    _Alignas(16) uint8_t pdu[13];
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    pdu[0] = 0x04;
    copy(pdu + 1, (const void *)(uintptr_t)skd, 8);
    copy(pdu + 9, (const void *)(uintptr_t)iv, 4);

    send_fn send = (send_fn)r_ip_funcs_p[1460 / 4];
    return send(link, pdu, 0);
}
