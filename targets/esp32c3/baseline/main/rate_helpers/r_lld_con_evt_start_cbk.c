/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uintptr_t (*em_base_fn)(uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*link_fn)(uint32_t);
typedef void (*link_channel_fn)(uint32_t, uint32_t);
typedef void (*channel_flags_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef uint32_t (*link_result_fn)(uint32_t);

struct program_request {
    void *callback;
    uint32_t time;
    uint32_t time_aux;
    uint32_t duration;
    uint32_t link;
    uint8_t priority;
    uint8_t zero_21;
    uint16_t flags;
    uint8_t link_byte;
    uint8_t zero_25;
    uint8_t zero_26;
    uint8_t untouched_27;
    uint8_t zero_28;
};

typedef uint32_t (*program_fn)(struct program_request *);

static inline uint8_t read8(uintptr_t address)
{
    return *(volatile uint8_t *)address;
}

static inline uint16_t read16(uintptr_t address)
{
    return *(volatile alias_u16 *)address;
}

static inline uint32_t read32(uintptr_t address)
{
    return *(volatile alias_u32 *)address;
}

static inline void write8(uintptr_t address, uint8_t value)
{
    *(volatile uint8_t *)address = value;
}

static inline void write16(uintptr_t address, uint16_t value)
{
    *(volatile alias_u16 *)address = value;
}

static inline uintptr_t em_base(void)
{
    return ((em_base_fn)r_plf_funcs_p[188 / 4])(1024);
}

static inline uint32_t report_assert(uint32_t line)
{
    return ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_con.c", line);
}

static inline void update_em16(uint32_t offset, uint16_t mask, uint32_t bits)
{
    uint16_t old = read16(em_base() + offset);
    uint16_t value = (uint16_t)((old & (uint16_t)~mask) | bits);
    write16(em_base() + offset, value);
}

uint32_t r_lld_con_evt_start_cbk(uint32_t arg)
{
    if (arg == 0)
        return report_assert(0xcf9);

    uintptr_t env = (uintptr_t)arg;
    uint32_t link = read8(env + 142);
    uint32_t em_offset = 90u * link;

    uintptr_t base = em_base();
    uint16_t step = read16(env + 126);
    uint16_t counter = (uint16_t)(read16(env + 124) + step);
    uint16_t control = read16(base + em_offset);

    write16(env + 124, counter);
    write16(em_base() + em_offset + 80, counter);

    ((link_channel_fn)r_ip_funcs_p[940 / 4])(link, control & 31u);
    ((link_fn)r_ip_funcs_p[880 / 4])(read8(env + 142));

    struct program_request request;
    uint8_t flag7;
    uint8_t *flag6 = (uint8_t *)&request;
    channel_flags_fn get_flags =
        (channel_flags_fn)r_modules_funcs_p[480 / 4];
    uint32_t channel = read16(em_base() + em_offset) & 31u;
    get_flags(channel, link, &flag7, flag6);

    uint32_t bits = (uint32_t)flag7 << 7;
    if (bits & ~0x80u)
        report_assert(130);
    update_em16(em_offset, 0x80, bits);

    bits = (uint32_t)*flag6 << 6;
    if (bits & ~0x40u)
        report_assert(142);
    update_em16(em_offset, 0x40, bits);

    uint16_t state = read16(env + 132);
    write16(env + 132, state & 0xbeffu);
    if (state & 0x0200u) {
        uint32_t hop = read8(env + 141);
        uint32_t increment = read16(env + 126);
        uint32_t old_channel = read16(env + 128);
        uint16_t next_channel =
            (uint16_t)((hop * increment + old_channel) % 37u);
        update_em16(em_offset + 22, 0x3f, next_channel);
        write16(env + 128, next_channel);
    }

    state = read16(env + 132);
    write16(env + 126, 0);
    if (state & 1u) {
        uint32_t half = (read32(env + 76) + 1u) >> 1;
        uint16_t window;
        if (half < 0x4000u) {
            window = (uint16_t)((half + 1u) >> 1);
        } else {
            window = (uint16_t)((half + 624u) / 625u);
            if (window & 0x8000u)
                report_assert(1195);
            window |= 0x8000u;
        }
        write16(em_base() + em_offset + 26, window);
    }

    unsigned finish = 0;
    uint8_t pending = read8(env + 70);
    if (pending != 0) {
        uint16_t instant = read16(env + 68);
        uint16_t now = read16(env + 124);
        if ((uint16_t)(now - instant) <= 0x7ffeu) {
            if (pending == 2) {
                if (read8(env + 56) & 0xe0u)
                    report_assert(3102);

                uint16_t map = (uint16_t)((uint16_t)read8(env + 53) << 8);
                map |= read8(env + 52);
                write16(em_base() + em_offset + 34, map);

                map = (uint16_t)((uint16_t)read8(env + 55) << 8);
                map |= read8(env + 54);
                write16(em_base() + em_offset + 36, map);

                bits = read8(env + 56);
                if (bits & ~0x1fu)
                    report_assert(1613);
                update_em16(em_offset + 38, 0x1f, bits);
            }

            if (read8(env + 70) == 3) {
                bits = (uint32_t)read8(env + 53) << 2;
                if (bits & ~0x0cu)
                    report_assert(459);
                update_em16(em_offset + 4, 0x0c, bits);

                bits = read8(env + 52);
                if (bits & ~0x03u)
                    report_assert(471);
                update_em16(em_offset + 4, 0x03, bits);
            }

            finish = read8(env + 70) != 1 || read8(env + 67) != 0;
        }
    }

    void **ip = r_ip_funcs_p;
    request.callback = ip[856 / 4];
    request.time = read32(env + 4);
    request.time_aux = read32(env + 8);
    request.duration = read32(env + 16);
    request.link = link;
    request.priority = read8(env + 22);
    request.zero_21 = 0;
    request.flags = 0x0f00;
    request.link_byte = (uint8_t)link;
    request.zero_25 = 0;
    request.zero_26 = 0;
    request.zero_28 = 0;

    uint32_t result = ((program_fn)ip[1736 / 4])(&request);
    if (read8(env + 143) != 2)
        write8(env + 143, 1);

    if (finish)
        return ((link_result_fn)r_ip_funcs_p[980 / 4])(read8(env + 142));
    return result;
}
