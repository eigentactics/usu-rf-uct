/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

typedef const uint8_t *(*get_features_fn)(uint32_t);
typedef uint32_t (*send_pdu_fn)(uint32_t, const uint8_t *, uint32_t);

/* Keep the external memcpy call even with builtin optimization enabled. */
extern void *copy_feature_bytes(void *, const void *, size_t) __asm__("memcpy");

uint32_t llc_ll_feature_req_pdu_send(uint32_t link_id)
{
    uint8_t pdu[9];
    uint32_t env_addr = *(const alias_u32 *)(llc_env + link_id * 4u);
    const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;
    uint16_t flags = *(const alias_u16 *)(env + 66);

    pdu[0] = (flags & 1u) ? 0x08u : 0x0eu;

    get_features_fn get_features =
        (get_features_fn)r_ip_funcs_p[1252u / 4u];
    const uint8_t *features = get_features(link_id);
    copy_feature_bytes(pdu + 1, features, 8);
    pdu[4] &= 0xf7u;

    send_pdu_fn send_pdu = (send_pdu_fn)r_ip_funcs_p[1460u / 4u];
    return send_pdu(link_id, pdu, 0);
}
