/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern uint8_t lld_adv_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*packet_fn)(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint16_t *, uint16_t *, uint16_t *);
typedef uintptr_t (*em_address_fn)(uint32_t);
typedef uint32_t (*packet_time_fn)(uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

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

static inline void write16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void write32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uintptr_t em_address(uint32_t offset)
{
    return ((em_address_fn)r_plf_funcs_p[188 / 4])(offset);
}

static inline void link_descriptor(uint8_t from, uint8_t to)
{
    uint32_t offset = 14u * from;
    uintptr_t base = em_address(0x1400u);
    uint16_t old = read16(base + offset);
    base = em_address(0x1400u);
    write16(base + offset,
            (uint16_t)((old & 0x8000u) | (0x1400u + 14u * to)));
}

__attribute__((section(C3_BTDM_SECTION(".iram1.3", ".text.r_lld_adv_ext_chain_scannable_construct_hack"))))
uint32_t r_lld_adv_ext_chain_scannable_construct_hack(uint32_t handle)
{
    uintptr_t env = read32((uintptr_t)lld_adv_env + (handle << 2));
    uint32_t slot = read8(env + 135u);
    uint16_t flags = read16(env + 116u);
    uint32_t mode = flags & 3u;
    uint8_t first = (uint8_t)(9u * slot);
    uint8_t second = (uint8_t)(first + 1u);
    uint16_t state[3] = { (uint16_t)(0x2000u + 75u * slot), 0, 0 };
    uint32_t flag6 = 0;
    uint32_t result;
    uint32_t duration;
    uint32_t field;
    uint32_t offset;
    uintptr_t base;
    uint16_t word;
    uint32_t phy;
    uint8_t previous;
    uint8_t count = 2;
    packet_fn packet;

    if (flags & 0x40u)
        flag6 = (read8(env + 142u) == 0);

    packet = (packet_fn)r_ip_funcs_p[432 / 4];
    result = packet(handle, first, 7, mode, 0, 0, 1, 1,
                    0, flag6, &state[0], &state[1], &state[2]);

    duration = read32(env + 108u);
    flags = read16(env + 116u);
    write32(env + 108u, duration + result);

    packet = (packet_fn)r_ip_funcs_p[432 / 4];
    result = packet(handle, second, 7, mode, 1, (flags >> 2) & 1u, 1, 0,
                    0, (flags >> 6) & 1u, &state[0], &state[1], &state[2]);

    duration = read32(env + 108u);
    field = (uint32_t)read8(env + 145u) << 10;
    write32(env + 108u, duration + result);
    if (field & 0x30000u)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", 1589);

    offset = 90u * handle;
    base = em_address(1024);
    word = read16(base + offset + 38u);
    base = em_address(1024);
    write16(base + offset + 38u, (uint16_t)((word & 0x03ffu) | field));

    base = em_address(1024);
    word = read16(base + offset + 4u);
    base = em_address(1024);
    write16(base + offset + 4u, (uint16_t)((word & 0xffcfu) | 0x10u));

    base = em_address(1024);
    write16(base + offset + 52u, (uint16_t)(0x1400u + 14u * second));

    phy = read8(env + 144u);
    if (phy == 3u)
        phy = 2u;
    result = ((packet_time_fn)r_modules_funcs_p[4 / 4])(12, phy);

    duration = read32(env + 108u);
    slot = read8(env + 135u);
    write32(env + 108u, duration + result + 150u);

    previous = (uint8_t)(9u * slot + 2u);
    state[1] = read16(env + 128u);
    state[2] = read16(env + 132u);

    link_descriptor(second, previous);
    flags = read16(env + 116u);
    packet = (packet_fn)r_ip_funcs_p[432 / 4];
    result = packet(handle, previous, 7, 0, 1, 0, 0, 0,
                    0, (flags >> 6) & 1u, &state[0], &state[1], &state[2]);
    write32(env + 108u, read32(env + 108u) + result);

    for (;;) {
        uint16_t remaining = state[2];
        uint8_t next;

        count = (uint8_t)(count + 1u);
        if (remaining == 0)
            break;

        slot = read8(env + 135u);
        flags = read16(env + 116u);
        next = (uint8_t)(9u * slot + count);
        packet = (packet_fn)r_ip_funcs_p[432 / 4];
        result = packet(handle, next, 7, 0, 0, 0, 0, 0,
                        0, (flags >> 6) & 1u, &state[0], &state[1], &state[2]);
        write32(env + 108u, read32(env + 108u) + result);
        link_descriptor(previous, next);
        previous = next;
    }

    *(volatile uint8_t *)(env + 146u) = count;
    return result;
}
