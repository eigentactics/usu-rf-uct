/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZN3idf11IcmpSession14s_next_icmp_IDE[];
extern uint8_t _ZN3idf11IcmpSession19s_icmp_session_listE[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t _ZN3idf11IcmpSession16get_next_icmp_IDEv(void)
{
    alias_u16 *const next_id =
        (alias_u16 *)(void *)_ZN3idf11IcmpSession14s_next_icmp_IDE;
    const uint16_t start = *next_id;
    const uint32_t head =
        *(const alias_u32 *)(const void *)_ZN3idf11IcmpSession19s_icmp_session_listE;
    uint16_t candidate = start;

    do {
        uint32_t node = head;

        while (node != 0) {
            if (*(const alias_u16 *)(uintptr_t)(node + 32u) == candidate)
                break;
            node = *(const alias_u32 *)(uintptr_t)(node + 36u);
        }

        if (node == 0) {
            *next_id = (uint16_t)(candidate + 1u);
            return candidate;
        }

        candidate = (uint16_t)(candidate + 1u);
    } while (candidate != start);

    return 0;
}
