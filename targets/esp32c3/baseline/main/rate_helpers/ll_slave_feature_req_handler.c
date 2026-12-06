/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void llc_ll_feature_rsp_pdu_send(uint32_t link_id);

typedef uint8_t *llc_env_slot_t __attribute__((__may_alias__));
typedef uint16_t llc_flags_t __attribute__((__may_alias__));

uint32_t ll_slave_feature_req_handler(uint32_t link_id, void *pdu)
{
    const volatile llc_env_slot_t *slot =
        (const volatile llc_env_slot_t *)(llc_env + (link_id << 2));
    volatile uint8_t *env = *slot;
    volatile llc_flags_t *flags_ptr = (volatile llc_flags_t *)(env + 66);
    uint16_t flags = *flags_ptr;

    if ((flags & 1u) == 0)
        return 36u;

    const volatile uint8_t *packet = pdu;
    for (unsigned int i = 0; i < 7; ++i)
        env[48 + i] = packet[1 + i];

    uint8_t last = packet[8];
    *flags_ptr = (uint16_t)(flags | 0x80u);
    env[55] = last;

    llc_ll_feature_rsp_pdu_send(link_id);
    return 0;
}
