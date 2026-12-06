/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t pp_gettid(uint32_t frame_addr);

/* Use a non-builtin C name to retain calls to the external memcpy symbol. */
extern void *mic_hdr_memcpy(void *dst, const void *src, size_t len)
    __asm__("memcpy");

uint32_t ppAssembleMicHdr(uint32_t frame_addr, uint32_t out_addr)
{
    const uint8_t *frame = (const uint8_t *)(uintptr_t)frame_addr;
    uint8_t *out = (uint8_t *)(uintptr_t)out_addr;
    unsigned ds = frame[1] & 3u;
    unsigned dst_offset = (ds & 1u) ? 16u : 4u;
    unsigned src_offset = ds == 3u ? 24u : (ds == 2u ? 16u : 10u);

    mic_hdr_memcpy(out, frame + dst_offset, 6);
    mic_hdr_memcpy(out + 6, frame + src_offset, 6);

    uint32_t tid = pp_gettid(frame_addr);
    if (tid == 16u)
        tid = 0;

    out[12] = (uint8_t)tid;
    out[13] = 0;
    out[14] = 0;
    out[15] = 0;

    return tid;
}
