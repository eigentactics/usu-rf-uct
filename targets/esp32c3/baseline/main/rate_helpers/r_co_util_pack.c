/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t pack_u16 __attribute__((__may_alias__));
typedef uint32_t pack_u32 __attribute__((__may_alias__));

typedef void (*pack_assert_fn)(int, const char *, int);
typedef uint32_t (*pack_read_count_fn)(const char **);

static uint8_t pack_load8(uintptr_t addr)
{
    return *(const volatile unsigned char *)addr;
}

static uint16_t pack_load16(uintptr_t addr)
{
    return *(const volatile pack_u16 *)addr;
}

static uint32_t pack_load32(uintptr_t addr)
{
    return *(const volatile pack_u32 *)addr;
}

static void pack_store8(uintptr_t addr, uint32_t value)
{
    *(volatile unsigned char *)addr = (unsigned char)value;
}

static void pack_write_scalar(uintptr_t dst, uint32_t value,
                              unsigned width, int little_endian)
{
    for (unsigned i = 0; i < width; ++i) {
        unsigned byte = little_endian ? i : width - 1u - i;
        pack_store8(dst + i, value >> (8u * byte));
    }
}

uint32_t r_co_util_pack(uint32_t dst_addr, uint32_t src_addr,
                        uint32_t out_len_addr, uint32_t src_len,
                        uint32_t format_addr)
{
    uintptr_t dst = dst_addr;
    uintptr_t src = src_addr;
    const uintptr_t src_end = src + src_len;
    const int copying = dst_addr != 0 && src_addr != 0;
    const char *fmt = (const char *)(uintptr_t)format_addr;
    uint32_t count = 1;
    uint32_t status = 0;
    int little_endian = 1;

    if (format_addr == 0)
        ((pack_assert_fn)r_plf_funcs_p[2])(0, "co_utils.c", 171);

    uint8_t first = pack_load8((uintptr_t)fmt);
    if (first == '<' || first == '>') {
        little_endian = first == '<';
        ++fmt;
    }

    for (;;) {
        uint8_t ch = pack_load8((uintptr_t)fmt);
        if (ch == 0 || status != 0)
            break;

        if (ch >= '0' && ch <= '9')
            count = ((pack_read_count_fn)r_modules_funcs_p[5])(&fmt);

        ch = pack_load8((uintptr_t)fmt++);
        switch (ch) {
        case 'B':
        case 'G':
        case 'n': {
            uintptr_t next = src + count;

            if (copying) {
                if (next > src_end) {
                    status = 1;
                    break;
                }
                if (ch == 'G' && !little_endian) {
                    uintptr_t out = dst;
                    uint32_t remaining = count;
                    while (remaining != 0) {
                        remaining = (uint16_t)(remaining - 1u);
                        pack_store8(out++, pack_load8(src + remaining));
                    }
                } else {
                    memmove((void *)dst, (const void *)src, count);
                }
            }

            dst += count;
            count = ch == 'n' ? pack_load8(next - 1u) : 1u;
            src = next;
            break;
        }

        case 'H':
        case 'N': {
            uintptr_t aligned = 0;
            uint8_t i = 0;

            while (i < count) {
                aligned = (src + 1u) & ~(uintptr_t)1u;
                uintptr_t next = aligned + 2u;

                if (copying) {
                    if (next > src_end) {
                        status = 1;
                        break;
                    }
                    pack_write_scalar(dst, pack_load16(aligned), 2,
                                      little_endian);
                }

                i = (uint8_t)(i + 1u);
                dst += 2u;
                src = next;
            }

            /* N reloads the last aligned input word after packing. */
            count = ch == 'N' ? pack_load16(aligned) : 1u;
            break;
        }

        case 'D':
        case 'L': {
            uintptr_t aligned = (src + 3u) & ~(uintptr_t)3u;
            uintptr_t next = aligned + 4u;
            unsigned width = ch == 'D' ? 3u : 4u;

            if (copying) {
                if (next > src_end) {
                    status = 1;
                    break;
                }
                pack_write_scalar(dst, pack_load32(aligned), width,
                                  little_endian);
            }

            dst += width;
            src = next;
            break;
        }

        default:
            status = 3;
            break;
        }
    }

    if (status == 0)
        *(volatile pack_u16 *)(uintptr_t)out_len_addr =
            (uint16_t)(dst - dst_addr);

    return status;
}
