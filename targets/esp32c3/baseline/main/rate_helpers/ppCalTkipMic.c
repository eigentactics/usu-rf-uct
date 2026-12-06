/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pp.h"

extern uint8_t s_fragment[sizeof(struct pp_rx_fragment)];
extern uint32_t roundup2(uint32_t, uint32_t);
extern void ppAssembleMicHdr(const uint8_t *, uint8_t *);
extern uint32_t getle32(const void *);
extern uint32_t xswap(uint32_t);

/* The original returns the value left in a0 by the final putle32 call. */
extern uint32_t putle32(void *, uint32_t);

/* Keep this as an external call rather than a compiler memcpy builtin. */
extern void *mic_copy(void *, const void *, size_t) __asm__("memcpy");

static uint32_t mic_load_address(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t ppCalTkipMic(uint32_t key_addr, uint32_t packet_addr,
                     uint32_t header_len, uint32_t output_addr)
{
    /* struct pp_rx_fragment.len: the reassembled length. */
    uint32_t fragment_len = (uint32_t)s_fragment[offsetof(struct pp_rx_fragment, len)]
                          | ((uint32_t)s_fragment[offsetof(struct pp_rx_fragment, len) + 1] << 8);
    uint32_t remaining = fragment_len - header_len;
    uint32_t mic_len = roundup2(remaining + 13u, 4u);
    _Alignas(16) uint8_t input[(mic_len + 15u) & ~15u];

    const uint8_t *packet = (const uint8_t *)(uintptr_t)packet_addr;
    const uint8_t *descriptor =
        (const uint8_t *)(uintptr_t)mic_load_address(packet + offsetof(struct esf_buf, desc));
    const uint8_t *frame =
        (const uint8_t *)(uintptr_t)mic_load_address(descriptor + offsetof(struct pp_lldesc, buf));

    ppAssembleMicHdr(frame, input);
    mic_copy(input + 16, frame + header_len, remaining - 8u);

    uint32_t marker = remaining + 8u;
    input[marker] = 0x5a;
    uint32_t zero_count = mic_len - marker - 1u;
    for (uint8_t i = 0; (uint32_t)i < zero_count; ++i)
        input[marker + 1u + i] = 0;

    uint32_t left = getle32((const void *)(uintptr_t)(key_addr + 16u));
    uint32_t right = getle32((const void *)(uintptr_t)(key_addr + 20u));

    for (uint32_t offset = 0; offset < mic_len; offset += 4u) {
        left ^= getle32(input + offset);
        right ^= (left << 17) | (left >> 15);
        left += right;
        right ^= xswap(left);
        left += right;
        right ^= (left << 3) | (left >> 29);
        left += right;
        right ^= (left >> 2) | (left << 30);
        left += right;
    }

    putle32((void *)(uintptr_t)output_addr, left);
    return putle32((void *)(uintptr_t)(output_addr + 4u), right);
}
