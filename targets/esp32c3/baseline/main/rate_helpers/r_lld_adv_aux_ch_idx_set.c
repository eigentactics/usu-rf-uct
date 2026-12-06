/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*map_fn)(uint32_t);
typedef uint32_t (*channel_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static void *plf_entry(unsigned slot)
{
    void **table = *(void **volatile *)&r_plf_funcs_p;
    return ((void *volatile *)table)[slot];
}

static uint32_t map_memory(uint32_t selector)
{
    return ((map_fn)plf_entry(47))(selector);
}

static void report_assert(uint32_t line)
{
    ((assert_fn)plf_entry(2))(0, "lld_adv.c", line);
}

static uint16_t read_halfword(uint32_t address)
{
    return *(volatile uint16_t *)(uintptr_t)address;
}

static void write_halfword(uint32_t address, uint16_t value)
{
    *(volatile uint16_t *)(uintptr_t)address = value;
}

uint32_t r_lld_adv_aux_ch_idx_set(uint32_t index)
{
    uint32_t env_slot = (uint32_t)(uintptr_t)lld_adv_env + (index << 2);
    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)
        *(volatile uint32_t *)(uintptr_t)env_slot;

    uint32_t descriptor = 14u * (uint8_t)(9u * env[135]);
    uint32_t base = map_memory(0x1400);
    if ((read_halfword(base + descriptor + 6u) & 0x1000u) == 0)
        return base;

    void **ip_table = *(void **volatile *)&r_ip_funcs_p;
    uint32_t activity = env[135];
    channel_fn get_channel = (channel_fn)((void *volatile *)ip_table)[140];
    /* The dispatch leaves the preceding mapping result in a0. */
    uint32_t channel = get_channel(base);
    env[145] = (uint8_t)channel;
    if ((channel & ~0x3fu) != 0)
        report_assert(746);

    uint32_t offset = descriptor + 8u;
    base = map_memory(0x1400);
    uint16_t word = read_halfword(base + offset);
    uint16_t updated = (uint16_t)((word & 0xffc0u) | channel);
    base = map_memory(0x1400);
    write_halfword(base + offset, updated);

    uint32_t channel_bits = (uint32_t)env[145] << 10;
    if ((channel_bits & 0x30000u) != 0)
        report_assert(1589);

    base = map_memory(0x0400);
    map_fn write_map = (map_fn)plf_entry(47);
    offset = 90u * activity + 38u;
    word = read_halfword(base + offset);
    base = write_map(0x0400);
    write_halfword(base + offset, (uint16_t)((word & 0x03ffu) | channel_bits));

    uint8_t step = 0;
    for (;;) {
        uint32_t activity_times_nine = 9u * env[135];
        step = (uint8_t)(step + 1u);
        base = map_memory(0x1400);
        write_map = (map_fn)plf_entry(47);
        offset = 14u * (uint8_t)(activity_times_nine + step);
        word = read_halfword(base + offset);
        uint32_t destination = write_map(0x1400) + offset;
        write_halfword(destination, (uint16_t)(word & 0x7fffu));

        if ((int)step == (int)env[146] - 1)
            return destination;

        channel = env[145];
        if ((channel & ~0x3fu) != 0)
            report_assert(746);

        offset += 8u;
        base = map_memory(0x1400);
        word = read_halfword(base + offset);
        updated = (uint16_t)((word & 0xffc0u) | channel);
        base = map_memory(0x1400);
        write_halfword(base + offset, updated);
    }
}
