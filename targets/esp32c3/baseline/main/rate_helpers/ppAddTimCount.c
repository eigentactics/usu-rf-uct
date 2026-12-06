/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/esf_buf.h"

#define EB(field) offsetof(struct esf_buf, field)
#define LLD(field) offsetof(struct pp_lldesc, field)
/* The TIM element (ID 5): ID, length, DTIM count, DTIM period, bitmap
   control. */
#define TIM_ELEMID 5u
#define TIM_DTIM_COUNT 2u
#define TIM_DTIM_PERIOD 3u
#define TIM_BITMAP_CONTROL 4u
extern uint32_t pp_hdrsize(uint32_t);

typedef uint16_t pp_tim_u16 __attribute__((__may_alias__));
typedef uint32_t pp_tim_u32 __attribute__((__may_alias__));

static uint32_t pp_tim_read8(uint32_t addr)
{
    return *(const volatile unsigned char *)(uintptr_t)addr;
}

static uint32_t pp_tim_read16(uint32_t addr)
{
    return *(const volatile pp_tim_u16 *)(uintptr_t)addr;
}

static uint32_t pp_tim_read32(uint32_t addr)
{
    return *(const volatile pp_tim_u32 *)(uintptr_t)addr;
}

static uint32_t pp_tim_first_end(uint32_t first, uint32_t base)
{
    return base + (pp_tim_read32(first + LLD(ctrl)) & PP_LLDESC_SIZE_MASK);
}

static int pp_tim_in_first(uint32_t addr, uint32_t first, uint32_t base)
{
    return addr >= base && addr < pp_tim_first_end(first, base);
}

static uint32_t pp_tim_second_data(uint32_t packet)
{
    uint32_t second = pp_tim_read32(packet + EB(desc_last));
    return pp_tim_read32(second + LLD(buf));
}

static uint32_t pp_tim_resolve(uint32_t addr, uint32_t packet,
                               uint32_t first, uint32_t base)
{
    if (pp_tim_in_first(addr, first, base))
        return addr;

    uint32_t offset = addr - pp_tim_first_end(first, base);
    return pp_tim_second_data(packet) + offset;
}

uint32_t ppAddTimCount(uint32_t packet)
{
    /* A beacon in one or two data blocks (desc, then desc_last). */
    uint32_t count = pp_tim_read16(packet + EB(desc_count));
    if (count > 2u)
        return packet;

    uint32_t control = pp_tim_read32(packet + EB(txdesc));
    uint32_t first = pp_tim_read32(packet + EB(desc));
    uint32_t flags = pp_tim_read32(control + offsetof(struct esf_txdesc, word0));
    uint32_t frame = pp_tim_read32(first + LLD(buf));
    if (flags & ESF_TXDESC_PREFIXED)
        frame += 8u;

    uint32_t header_size = pp_hdrsize(frame);
    uint32_t frame_len = pp_tim_read16(packet + EB(len));
    uint32_t base = pp_tim_read32(packet + EB(data));
    uint32_t end = frame + sizeof(struct net80211_frame) +
                   (uint16_t)(frame_len - 4u - header_size);

    if (!pp_tim_in_first(end, first, base) && count == 1u)
        return header_size;

    /* The elements follow the header and the beacon's fixed fields. */
    uint32_t cursor = frame + sizeof(struct net80211_frame) +
                      sizeof(struct net80211_beacon_body);
    int in_first = 1;

    for (;;) {
        uint32_t remaining = end - cursor;
        if (remaining <= 1u || remaining > UINT32_C(0x7fffffff))
            return 1u;

        if (count == 2u && in_first &&
            !pp_tim_in_first(cursor, first, base)) {
            in_first = 0;
            uint32_t second_data = pp_tim_second_data(packet);
            cursor = cursor - pp_tim_first_end(first, base) + second_data;
            end = end - pp_tim_first_end(first, base) + second_data;
        }

        uint32_t tim = pp_tim_read8(cursor) == TIM_ELEMID ? cursor : 0u;
        uint32_t length_addr = cursor + 1u;
        if (in_first && !pp_tim_in_first(length_addr, first, base))
            length_addr = pp_tim_second_data(packet);
        uint32_t length = pp_tim_read8(length_addr);

        if (tim == 0u) {
            cursor += length + 2u;
            continue;
        }

        uint32_t dtim_count = tim + TIM_DTIM_COUNT;
        uint32_t dtim_period = tim + TIM_DTIM_PERIOD;
        uint32_t bitmap_control = tim + TIM_BITMAP_CONTROL;
        if (in_first && count == 2u) {
            dtim_count = pp_tim_resolve(dtim_count, packet, first, base);
            dtim_period = pp_tim_resolve(dtim_period, packet, first, base);
            bitmap_control = pp_tim_resolve(bitmap_control, packet, first, base);
        }

        uint32_t value = pp_tim_read8(dtim_count);
        if (value == 0u)
            value = pp_tim_read8(dtim_period);

        uint8_t next = (uint8_t)(value - 1u);
        *(volatile unsigned char *)(uintptr_t)dtim_count = next;
        if (next == 0u) {
            uint32_t bitmap = pp_tim_read8(bitmap_control);
            *(volatile unsigned char *)(uintptr_t)bitmap_control =
                (unsigned char)(bitmap | 1u);
        }
        return 1u;
    }
}
