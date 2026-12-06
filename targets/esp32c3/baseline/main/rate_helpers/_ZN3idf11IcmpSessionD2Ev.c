/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t _ZN3idf11IcmpSession19s_icmp_session_listE[];

uint32_t _ZN3idf11IcmpSessionD2Ev(uint32_t self)
{
    const uint8_t *session = (const uint8_t *)(uintptr_t)self;
    uint32_t prev;
    uint32_t next;

    memcpy(&prev, session + 40, sizeof prev);
    memcpy(&next, session + 36, sizeof next);

    if (prev != 0) {
        memcpy((uint8_t *)(uintptr_t)prev + 36, &next, sizeof next);
    } else {
        memcpy(_ZN3idf11IcmpSession19s_icmp_session_listE, &next, sizeof next);
    }

    if (next != 0) {
        memcpy((uint8_t *)(uintptr_t)next + 40, &prev, sizeof prev);
    }

    return self;
}
