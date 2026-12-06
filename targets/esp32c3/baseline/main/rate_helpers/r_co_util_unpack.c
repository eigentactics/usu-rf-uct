/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*read_array_size_fn)(const char **);

static inline uint32_t load_byte(uint32_t addr)
{
    return *(const volatile unsigned char *)(uintptr_t)addr;
}

static inline uint32_t load_half(uint32_t addr)
{
    return *(const volatile alias_u16 *)(uintptr_t)addr;
}

static inline void store_half(uint32_t addr, uint32_t value)
{
    *(volatile alias_u16 *)(uintptr_t)addr = (uint16_t)value;
}

static inline void store_word(uint32_t addr, uint32_t value)
{
    *(volatile alias_u32 *)(uintptr_t)addr = value;
}

uint32_t r_co_util_unpack(uint32_t dst, uint32_t src, void *dst_len,
                          uint32_t src_len, void *format)
{
    const uint32_t dst_end = dst + load_half((uint32_t)(uintptr_t)dst_len);
    const uint32_t src_end = src + src_len;
    const int copy = dst != 0 && src != 0;
    uint32_t out = dst;
    uint32_t count = 1;
    uint32_t status = 0;
    const char *fmt = format;
    const int little_endian = *fmt != '>';

    if (*fmt == '<' || *fmt == '>')
        ++fmt;

    for (;;) {
        unsigned int op = (unsigned char)*fmt;
        if (op == 0 || status != 0)
            break;

        if (op >= '0' && op <= '9')
            count = ((read_array_size_fn)r_modules_funcs_p[5])(&fmt);

        op = (unsigned char)*fmt++;
        switch (op) {
        case 'B':
        case 'G':
        case 'n': {
            uint32_t next_src = src + count;
            uint32_t next_out = out + count;

            if (copy) {
                if (src_end < next_src) {
                    status = 1;
                    break;
                }
                if (dst_end < next_out) {
                    status = 2;
                    break;
                }

                if (op == 'G' && !little_endian) {
                    uint32_t remaining = count;
                    uint32_t write_at = out;
                    while (remaining != 0) {
                        remaining = (uint16_t)(remaining - 1);
                        unsigned char byte = (unsigned char)load_byte(src + remaining);
                        *(volatile unsigned char *)(uintptr_t)write_at = byte;
                        ++write_at;
                    }
                } else {
                    memmove((void *)(uintptr_t)out,
                            (const void *)(uintptr_t)src, count);
                }
            }

            out = next_out;
            count = op == 'n' ? load_byte(next_src - 1) : 1;
            src = next_src;
            break;
        }

        case 'H':
        case 'N': {
            uint32_t aligned = 0;
            uint8_t i = 0;
            while (i < count) {
                aligned = (out + 1) & ~UINT32_C(1);
                uint32_t next_src = src + 2;
                uint32_t next_out = aligned + 2;

                if (copy) {
                    if (src_end < next_src) {
                        status = 1;
                        break;
                    }
                    if (dst_end < next_out) {
                        status = 2;
                        break;
                    }

                    uint32_t hi = load_byte(src + 1);
                    uint32_t lo = load_byte(src);
                    store_half(aligned, little_endian
                                        ? (hi << 8) | lo
                                        : (lo << 8) | hi);
                }

                out = next_out;
                src = next_src;
                ++i;
            }
            count = op == 'N' ? load_half(aligned) : 1;
            break;
        }

        case 'D':
        case 'L': {
            uint32_t aligned = (out + 3) & ~UINT32_C(3);
            uint32_t next_src = src + (op == 'D' ? 3u : 4u);
            uint32_t next_out = aligned + 4;

            if (copy) {
                if (src_end < next_src) {
                    status = 1;
                    break;
                }
                if (dst_end < next_out) {
                    status = 2;
                    break;
                }

                uint32_t b0, b1, b2, value;
                if (op == 'D') {
                    b2 = load_byte(src + 2);
                    b0 = load_byte(src);
                    b1 = load_byte(src + 1);
                    value = little_endian ? b0 | (b1 << 8) | (b2 << 16)
                                          : b2 | (b1 << 8) | (b0 << 16);
                } else {
                    b1 = load_byte(src + 1);
                    b0 = load_byte(src);
                    b2 = load_byte(src + 2);
                    uint32_t b3 = load_byte(src + 3);
                    value = little_endian
                          ? b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)
                          : b3 | (b2 << 8) | (b1 << 16) | (b0 << 24);
                }
                store_word(aligned, value);
            }

            out = next_out;
            src = next_src;
            break;
        }

        default:
            status = 3;
            break;
        }
    }

    if (src_end < src)
        status = 1;
    store_half((uint32_t)(uintptr_t)dst_len, out - dst);
    return status;
}
