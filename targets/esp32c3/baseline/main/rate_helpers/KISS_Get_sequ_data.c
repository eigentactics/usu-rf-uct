/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t SnifGlob[32];
extern void *SC_TAG;
extern void **g_osi_funcs_p;

/* Declare the raw RV32 a0 result, of which the CRC check uses seven bits. */
extern uint32_t esp_crc8(uint8_t *, uint32_t);

/* Use non-builtin names so the two library calls in each path stay calls. */
extern void *kiss_move(void *, const void *, size_t) __asm__("memmove");
extern void *kiss_zero(void *, int, size_t) __asm__("memset");

static uint16_t read16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static void write16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void write32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

/* The original exits with the last value left in a0, including after logging. */
typedef uint32_t (*log_fn)(int, const void *, const char *, ...);
typedef uint32_t (*timestamp_fn)(void);

static uint32_t log_sequence(uint32_t result, int crc_error, unsigned index)
{
    void **ops;
    log_fn log;
    timestamp_fn timestamp;
    const void *tag;
    uint32_t ticks;

    if (SnifGlob[24] != 1)
        return result;
    ops = g_osi_funcs_p;
    if (ops == NULL || ops[83] == NULL)
        return result;

    log = (log_fn)ops[83];
    tag = SC_TAG;
    timestamp = (timestamp_fn)ops[85];
    ticks = timestamp();

    if (crc_error)
        return log(3, tag, "I (%d) %s: T|crc\n", (int)ticks, SC_TAG);
    return log(3, tag, "I (%d) %s: T|seq:%d\n",
               (int)ticks, SC_TAG, (int)index);
}

uint32_t KISS_Get_sequ_data(uint8_t *frame, uint8_t *state)
{
    uint32_t result = (uint32_t)(uintptr_t)frame;
    uint16_t length = (uint16_t)((read16(frame + 44) & 0xfffu) - state[4]);
    unsigned full_count = read16(state + 18);
    unsigned tail_count = read16(state + 88);
    uint16_t seq = read16(frame + 70) >> 4;
    uint16_t previous;
    unsigned index;
    unsigned mode;
    uint32_t bit;
    uint16_t pending;
    uint8_t crc_data[5];
    uint8_t *dest;
    uint8_t first;

    if (frame[48] == 136 && state[20] == 1 &&
        read16(state + 22) !=
            (uint16_t)(((uint16_t)frame[72] << 8) | frame[73]))
        return result;

    if ((uint16_t)(length - 64u) > 447u)
        return result;

    previous = read16(state + 32);
    if (previous >= seq) {
        write16(state + 32, seq);
        return result;
    }

    if (seq != (uint16_t)(previous + 1u)) {
        kiss_zero(state + 188, 0, 10);
        result = (uint32_t)(uintptr_t)kiss_zero(state + 200, 0, 10);
        write16(state + 198, length);
        write16(state + 210, seq);
        write16(state + 32, seq);
        return result;
    }

    kiss_move(state + 188, state + 190, 10);
    write16(state + 198, length);
    result = (uint32_t)(uintptr_t)kiss_move(state + 200, state + 202, 10);
    write16(state + 210, seq);
    write16(state + 32, seq);

    index = read16(state + 190);
    if (index < 128u || index > 127u + (uint8_t)(full_count + tail_count) ||
        (uint16_t)(read16(state + 188) - 128u) > 127u)
        return result;

    index &= 127u;
    bit = UINT32_C(1) << (index & 31u);
    if ((read16(state + 30) & bit) == 0)
        return result;

    crc_data[0] = (uint8_t)index;
    if (index < full_count) {
        crc_data[1] = (uint8_t)read16(state + 192);
        crc_data[2] = (uint8_t)read16(state + 194);
        crc_data[3] = (uint8_t)read16(state + 196);
        crc_data[4] = (uint8_t)length;
        result = esp_crc8(crc_data, 5);
        if (((read16(state + 188) ^ result) & 127u) != 0)
            return log_sequence(result, 1, 0);
    } else {
        uint32_t last;
        unsigned crc_length;
        int padded;

        mode = read16(state + 28);
        if (mode < 1 || mode > 3)
            return result;

        for (unsigned i = 0; i < mode; ++i) {
            uint16_t word = read16(state + 192 + 2u * i);
            if ((word & 256u) == 0)
                return result;
            crc_data[i + 1] = (uint8_t)word;
        }

        last = read16(state + 202 + 2u * mode);
        switch (mode) {
        case 1:
            if (last - 1u != read16(state + 202) ||
                last - 2u != read16(state + 200))
                return result;
            break;
        case 2:
            result = last - 1u;
            if (result != read16(state + 204))
                return result;
            result = read16(state + 202);
            if (last - 2u != result || last - 3u != read16(state + 200))
                return result;
            break;
        case 3:
            result = read16(state + 206);
            if (last - 1u != result)
                return result;
            result = last - 2u;
            if (result != read16(state + 204))
                return result;
            result = last - 3u;
            if (result != read16(state + 202))
                return result;
            result = read16(state + 200);
            if (last - 4u != result)
                return result;
            break;
        }

        padded = state[68] == 1;
        if (!padded || full_count < (unsigned)(read16(state + 26) >> 2)) {
            crc_length = mode + 1u;
            if (padded) {
                for (unsigned i = mode; i < 3; ++i)
                    crc_data[i + 1] = (uint8_t)read16(state + 192 + 2u * i);
                crc_data[4] = (uint8_t)length;
                crc_length = 5;
            }
            result = esp_crc8(crc_data, crc_length);
            if (((read16(state + 188) ^ result) & 127u) != 0)
                return log_sequence(result, 1, 0);
        }
        index = read16(state + 190) & 127u;
        bit = UINT32_C(1) << (index & 31u);
    }

    result = log_sequence(result, 0, index);
    pending = (uint16_t)(read16(state + 30) & ~bit);
    first = (uint8_t)read16(state + 192);
    write16(state + 30, pending);

    dest = state + 90 + 4u * index;
    dest[0] = first;
    dest[1] = (uint8_t)read16(state + 194);
    dest[2] = (uint8_t)read16(state + 196);
    dest[3] = (uint8_t)read16(state + 198);

    if (pending == 0)
        write32(state, 5);
    return result;
}
