/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZN3idf10TcpSession11s_next_portE[];
extern uint8_t _ZN3idf10TcpSession14s_session_listE[];

static uint16_t load_u16_le(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t load_u32_le(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uint16_t advance_port(uint16_t port)
{
    uint16_t next = (uint16_t)(port + 1u);
    return next > 0xceffu ? 0xc000u : next;
}

uint32_t _ZN3idf10TcpSession17FindNextLocalPortEv(void)
{
    uint8_t *const next_port = _ZN3idf10TcpSession11s_next_portE;
    const uint16_t start = load_u16_le(next_port);
    const uint32_t head = load_u32_le(_ZN3idf10TcpSession14s_session_listE);
    uint16_t candidate = start;

    do {
        uint32_t address = head;
        while (address != 0) {
            const uint8_t *node = (const uint8_t *)(uintptr_t)address;
            if (load_u16_le(node + 32) == candidate)
                break;
            address = load_u32_le(node + 40);
        }

        if (address == 0) {
            const uint16_t next = advance_port(candidate);
            next_port[0] = (uint8_t)next;
            next_port[1] = (uint8_t)(next >> 8);
            return candidate;
        }

        candidate = advance_port(candidate);
    } while (candidate != start);

    return 0;
}
