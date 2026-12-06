/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t rwip_coex_cfg[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t read8(uintptr_t addr)
{
    return *(volatile uint8_t *)addr;
}

static inline uint16_t read16(uintptr_t addr)
{
    return *(volatile alias_u16 *)addr;
}

static inline uint32_t read32(uintptr_t addr)
{
    return *(volatile alias_u32 *)addr;
}

static inline void write8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void write16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void write32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uintptr_t exchange_base(uint32_t region)
{
    return ((uintptr_t (*)(uint32_t))r_plf_funcs_p[188 / 4])(region);
}

static inline void report_assertion(uint32_t line)
{
    ((void (*)(uint32_t, const char *, uint32_t))r_plf_funcs_p[8 / 4])
        (0, "lld_con.c", line);
}

uint32_t r_lld_con_tx(uint32_t link)
{
    const uintptr_t env = read32((uintptr_t)lld_con_env + (link << 2));
    uint32_t result = link << 8;
    const uint32_t destination = result | 1u;
    uint32_t index = 9u * read8(env + 142);
    index = (uint8_t)(index + read8(env + 144));

    while (read8(env + 146) != 0) {
        const uint32_t descriptor = 14u * index;
        const uint32_t header_offset = descriptor + 2u;

        result = exchange_base(0x1400) + descriptor;
        if ((read16(result) & 0x8000u) == 0)
            break;

        uint32_t type = read16(exchange_base(0x1400) + header_offset) & 3u;
        uint32_t buffer = read16(exchange_base(0x1400) + descriptor + 4u);

        if (type == 3) {
            ((void (*)(uint32_t))r_ip_funcs_p[248 / 4])(buffer);
            ((void (*)(uint32_t, uint32_t, uint32_t))
                r_modules_funcs_p[228 / 4])(524, destination, 255);
        } else if (type == 0) {
            report_assertion(2886);
        } else {
            uint32_t length =
                read16(exchange_base(0x1400) + header_offset) >> 8;
            if (length > 4 && (read16(env + 132) & 0x40u) != 0)
                length -= 4;

            if (length != 0) {
                uintptr_t node = read32(env + 40);
                if (node == 0)
                    report_assertion(2854);

                uint32_t end = read16(node + 6) & 0x3ffu;
                end += read16(node + 4);
                if (buffer + length >= end) {
                    ((void (*)(uintptr_t))r_modules_funcs_p[64 / 4])
                        (env + 40);
                    if (read32(env + 48) == node)
                        write32(env + 48, 0);

                    ((void (*)(uint32_t))r_ip_funcs_p[208 / 4])
                        (read16(node + 4));
                    ((void (*)(uint32_t, uint32_t, uint32_t))
                        r_modules_funcs_p[228 / 4])(526, destination, 255);
                }
            }
        }

        uint16_t header = read16(exchange_base(0x1400) + header_offset);
        result = exchange_base(0x1400) + header_offset;
        write16(result, (uint16_t)(header & ~0x10u));

        uint8_t pending = (uint8_t)(read8(env + 146) - 1u);
        write8(env + 146, pending);
        if (pending == 0) {
            uint32_t channel = read8(env + 142);
            uint8_t flag7 = 0;
            uint8_t flag6 = 0;
            uint32_t offset = 90u * channel;

            uint32_t mode = read16(exchange_base(0x400) + offset) & 31u;
            ((void (*)(uint32_t, uint32_t, uint8_t *, uint8_t *))
                r_modules_funcs_p[480 / 4])(mode, channel, &flag7, &flag6);

            uint32_t bits7 = (uint32_t)flag7 << 7;
            uint32_t cfg = read8((uintptr_t)rwip_coex_cfg);
            uint32_t bits6 = (uint32_t)flag6 << 6;
            mode = read16(exchange_base(0x400) + offset) & 31u;

            if ((bits7 & ~0x80u) != 0)
                report_assertion(66);
            if ((bits6 & ~0x40u) != 0)
                report_assertion(67);

            uint16_t control = (uint16_t)(
                mode | bits7 | bits6 |
                ((cfg << 6) & 0x100u) |
                ((cfg << 8) & 0x200u) |
                ((cfg & 1u) << 10));
            result = exchange_base(0x400) + offset;
            write16(result, control);
        }

        index = 9u * read8(env + 142);
        uint8_t slot = (uint8_t)((read8(env + 144) + 1u) & 1u);
        write8(env + 144, slot);
        index = (uint8_t)(index + slot);
    }

    uint32_t pending_bit = read8(env + 146) != 0 ? 8u : 0u;
    uint16_t state = read16(env + 132);
    write16(env + 132, (uint16_t)((state & ~8u) | pending_bit));
    return result;
}
