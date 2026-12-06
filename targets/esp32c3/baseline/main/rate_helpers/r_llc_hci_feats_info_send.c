/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*send_fn)(void *);
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_llc_hci_feats_info_send(void *link, uint32_t status,
                                  uint32_t features_addr)
{
    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200 / 4];
    unsigned char *msg = alloc(0x1104u, link, 0u, 12u);

    msg[0] = 4;
    msg[1] = (uint8_t)status;
    *(alias_u16 *)(msg + 2) = (uint16_t)(uintptr_t)link;

    /* Keep memcpy as an external call even when optimizing. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(msg + 4, (const void *)(uintptr_t)features_addr, 8);

    send_fn send = (send_fn)r_ip_funcs_p[140 / 4];
    return send(msg);
}
