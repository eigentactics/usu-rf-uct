/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZN3idf10TcpSession14s_session_listE[];

uint32_t _ZN3idf10TcpSessionD1Ev(uint32_t self)
{
    uintptr_t base = (uintptr_t)self;
    uint32_t prev = *(const uint32_t *)(base + 44u);
    uint32_t next = *(const uint32_t *)(base + 40u);

    if (prev != 0u)
        *(uint32_t *)((uintptr_t)prev + 40u) = next;
    else
        *(uint32_t *)(void *)_ZN3idf10TcpSession14s_session_listE = next;

    if (next != 0u)
        *(uint32_t *)((uintptr_t)next + 44u) = prev;

    return self;
}
