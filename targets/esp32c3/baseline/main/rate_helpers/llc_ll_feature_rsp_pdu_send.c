/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

typedef const uint8_t *(*feature_get_fn)(uint32_t);
typedef uint32_t (*pdu_send_fn)(uint32_t, uint8_t *, uint32_t);

uint32_t llc_ll_feature_rsp_pdu_send(uint32_t link_id)
{
    uint8_t pdu[9];
    pdu[0] = 9;

    feature_get_fn get_features =
        (feature_get_fn)(uintptr_t)r_ip_funcs_p[1252 / 4];
    const uint8_t *features = get_features(link_id);

    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    copy_bytes(pdu + 1, features, 8);

    const uint8_t *slot = llc_env + (link_id << 2);
    uint32_t env_addr = (uint32_t)slot[0]
                      | ((uint32_t)slot[1] << 8)
                      | ((uint32_t)slot[2] << 16)
                      | ((uint32_t)slot[3] << 24);
    const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;

    pdu[1] &= env[48];
    pdu[4] &= 0xf7u;

    pdu_send_fn send_pdu =
        (pdu_send_fn)(uintptr_t)r_ip_funcs_p[1460 / 4];
    return send_pdu(link_id, pdu, 0);
}
