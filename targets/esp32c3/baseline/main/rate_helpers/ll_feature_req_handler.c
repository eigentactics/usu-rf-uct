/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void llc_ll_feature_rsp_pdu_send(uint32_t link_id);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t ll_feature_req_handler(uint32_t link_id, void *pdu)
{
    uint32_t offset = link_id << 2;
    uintptr_t slot = (uintptr_t)llc_env + offset;
    uintptr_t address = *(const volatile alias_u32 *)slot;
    volatile uint8_t *env = (volatile uint8_t *)address;
    volatile alias_u16 *flags = (volatile alias_u16 *)(address + 66u);
    uint16_t old_flags = *flags;

    if ((old_flags & 1u) != 0u)
        return 36u;

    const volatile uint8_t *req = (const volatile uint8_t *)pdu;
    for (unsigned i = 0; i < 7u; ++i)
        env[48u + i] = req[1u + i];

    uint8_t last = req[8];
    *flags = (uint16_t)(old_flags | 0x80u);
    env[55] = last;

    llc_ll_feature_rsp_pdu_send(link_id);
    return 0u;
}
