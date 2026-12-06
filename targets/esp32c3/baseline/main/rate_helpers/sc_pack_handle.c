/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t SnifGlob[32];
extern uint32_t sc_sniffer_cb(uint8_t *, uint32_t, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t sc_pack_handle(uint8_t *packet, uint32_t type)
{
    if (SnifGlob[16] == 1u)
        return (uint32_t)(uintptr_t)packet;

    uint32_t length = load_le32(packet + 44) & 0xfffu;
    uint32_t flags = load_le32(packet + 4);

    if ((flags & 0x08000000u) != 0u && type == 3u)
        length = (uint16_t)(length - 4u);

    if (length - 127u > 1073u)
        return (uint32_t)(uintptr_t)packet;

    return sc_sniffer_cb(packet, length - 4u, type);
}
