/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*construct_fn)(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint16_t *, uint16_t *, uint16_t *);

static inline uint8_t read8(uintptr_t addr)
{
    return *(volatile uint8_t *)addr;
}

static inline uint16_t read16(uintptr_t addr)
{
    return *(volatile uint16_t *)addr;
}

static inline uint32_t read32(uintptr_t addr)
{
    return *(volatile uint32_t *)addr;
}

static inline void write8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void write16(uintptr_t addr, uint16_t value)
{
    *(volatile uint16_t *)addr = value;
}

static inline void write32(uintptr_t addr, uint32_t value)
{
    *(volatile uint32_t *)addr = value;
}

static inline uint32_t map_address(uint32_t offset)
{
    return ((uint32_t (*)(uint32_t))r_plf_funcs_p[188 / 4])(offset);
}

static inline void report_assertion(uint32_t line)
{
    ((void (*)(uint32_t, const char *, uint32_t))r_plf_funcs_p[8 / 4])(
        0, "lld_adv.c", line);
}

uint32_t r_lld_adv_ext_chain_none_construct_hack(uint32_t id)
{
    const uintptr_t env = read32((uintptr_t)lld_adv_env + (id << 2));
    const uint32_t slot = read8(env + 135);
    uint32_t flags = read16(env + 116);
    const uint32_t mode = flags & 3u;
    const uint32_t first = (uint8_t)(9u * slot);
    uint32_t previous = (uint8_t)(first + 1u);
    uint16_t state[3] = {(uint16_t)(0x2000u + 75u * slot), 0, 0};
    uint32_t force_aux = 0;
    uint32_t mapped;
    uint32_t count = 1;

    if (mode == 0) {
        const uint32_t remaining = read16(env + 130);
        if (remaining == 0) {
            force_aux = (flags >> 2) & 1u;
            const uintptr_t config =
                ((uint32_t (*)(uint32_t))r_plf_funcs_p[240 / 4])(id);
            if (read8(config + 26) != 0)
                force_aux = 1;
        }
    }

    construct_fn construct = (construct_fn)r_ip_funcs_p[432 / 4];
    flags = read16(env + 116);

    if (read16(env + 130) == 0 && read32(env + 104) == 0 && !force_aux) {
        const uint32_t delta = construct(
            id, first, 7, mode, ((flags >> 5) ^ 1u) & 1u,
            (flags >> 2) & 1u, 0, 0, 0, (flags >> 6) & 1u,
            &state[0], &state[1], &state[2]);
        const uint32_t total = read32(env + 108);
        const uint32_t current_slot = read8(env + 135);

        write8(env + 149, 0);
        write32(env + 108, total + delta);
        mapped = map_address(0x1400);
        write16(mapped + 14u * (9u * current_slot + 1u) + 4u, 0);
    } else {
        const uint32_t first_flag =
            (flags & 0x40u) != 0 && read8(env + 142) == 0;
        uint32_t delta = construct(
            id, first, 7, mode, 0, 0, 1, 1, 0, first_flag,
            &state[0], &state[1], &state[2]);

        uint32_t total = read32(env + 108);
        flags = read16(env + 116);
        void **ip_table = r_ip_funcs_p;
        write32(env + 108, total + delta);
        state[1] = read16(env + 126);
        state[2] = read16(env + 130);

        const uint32_t has_data = read32(env + 104) != 0;
        construct = (construct_fn)ip_table[432 / 4];
        delta = construct(
            id, previous, 7, mode, ((flags >> 5) ^ 1u) & 1u,
            (flags >> 2) & 1u, 1, 0, has_data, (flags >> 6) & 1u,
            &state[0], &state[1], &state[2]);

        total = read32(env + 108);
        uint32_t bits = (uint32_t)read8(env + 145) << 10;
        write32(env + 108, total + delta);
        if ((bits & 0x30000u) != 0)
            report_assertion(1589);

        const uint32_t control = 90u * id;
        mapped = map_address(0x400);
        uint16_t word = (uint16_t)((read16(mapped + control + 38u) & 0x3ffu)
                                   | bits);
        mapped = map_address(0x400);
        write16(mapped + control + 38u, word);

        bits = (uint32_t)read8(env + 144) << 4;
        if ((bits & ~0x30u) != 0)
            report_assertion(447);

        mapped = map_address(0x400);
        word = (uint16_t)((read16(mapped + control + 4u) & ~0x30u) | bits);
        mapped = map_address(0x400);
        write16(mapped + control + 4u, word);

        mapped = map_address(0x400);
        write16(mapped + control + 52u, (uint16_t)(0x1400u + 14u * previous));

        while (state[2] != 0) {
            const uint32_t next_count = (uint8_t)(count + 1u);
            const uint32_t next_slot = read8(env + 135);
            flags = read16(env + 116);
            construct = (construct_fn)r_ip_funcs_p[432 / 4];

            const uint32_t next = (uint8_t)(9u * next_slot + next_count);
            delta = construct(
                id, next, 7, 0, 0, 0, 1, 0, 0, (flags >> 6) & 1u,
                &state[0], &state[1], &state[2]);
            write32(env + 108, read32(env + 108) + delta);

            const uint32_t offset = 14u * previous;
            mapped = map_address(0x1400);
            word = read16(mapped + offset);
            mapped = map_address(0x1400);
            write16(mapped + offset,
                    (uint16_t)((word & 0x8000u) | (0x1400u + 14u * next)));
            previous = next;
            count = next_count;
        }
    }

    write8(env + 146, (uint8_t)(count + 1u));
    /* The original leaves the last mapping result in the return register. */
    return mapped;
}
