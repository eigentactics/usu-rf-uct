/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uintptr_t (*map_fn)(uint32_t);
typedef uint32_t (*alloc_fn)(void);
typedef void (*release_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

static inline volatile uint8_t *load_env(void)
{
    return *(void *volatile *)&p_lld_env;
}

static inline void *load_slot(void **volatile *table, unsigned slot)
{
    return ((void *volatile *)*table)[slot];
}

static inline map_fn load_mapper(void)
{
    return (map_fn)load_slot(&r_plf_funcs_p, 47);
}

static inline volatile uint16_t *descriptor_word(uintptr_t address)
{
    return (volatile uint16_t *)address;
}

static void report_descriptor_assertion(uint32_t line)
{
    volatile uint8_t *env = load_env();
    void *volatile *table = *(void **volatile *)&r_plf_funcs_p;
    uint32_t consumer = env[216];
    assert_fn report = (assert_fn)table[3];
    uint32_t producer = env[217];

    report(producer, consumer, "lld.c", line);
}

uint32_t r_lld_rxdesc_free(void)
{
    volatile uint8_t *env;
    uint32_t offset;
    uintptr_t address;
    uint16_t word;
    map_fn map;

    offset = 20u * load_env()[216];
    address = load_mapper()(0x1000u) + offset + 18u;
    if (*descriptor_word(address) != 0u) {
        release_fn release = (release_fn)load_slot(&r_ip_funcs_p, 66);
        offset = 20u * load_env()[216];
        address = load_mapper()(0x1000u) + offset + 18u;
        release(*descriptor_word(address));
    }

    offset = 20u * load_env()[216];
    address = load_mapper()(0x1000u) + offset + 18u;
    env = load_env();
    *descriptor_word(address) = 0u;

    offset = 20u * env[216];
    address = load_mapper()(0x1000u) + offset;
    map = load_mapper();
    word = *descriptor_word(address);
    address = map(0x1000u) + offset;
    env = load_env();
    *descriptor_word(address) = (uint16_t)(word | 0x8000u);

    offset = 20u * env[216] + 2u;
    address = load_mapper()(0x1000u) + offset;
    map = load_mapper();
    word = *descriptor_word(address);
    address = map(0x1000u) + offset;
    env = load_env();
    *descriptor_word(address) = (uint16_t)(word | 0x8000u);

    env[216] = (uint8_t)((env[216] + 1u) % 10u);
    if (env[257] != 0u)
        return (uint32_t)address;

    for (;;) {
        alloc_fn allocate = (alloc_fn)load_slot(&r_ip_funcs_p, 64);
        uint32_t buffer = allocate();
        uint32_t producer;

        if (buffer == 0u)
            return buffer;

        env = load_env();
        producer = (env[217] + 1u) % 10u;
        env[217] = (uint8_t)producer;
        address = load_mapper()(0x1000u) + 20u * producer;
        if ((*descriptor_word(address) & 0x8000u) == 0u)
            report_descriptor_assertion(1226u);

        offset = 20u * load_env()[217];
        address = load_mapper()(0x1000u) + offset + 18u;
        if (*descriptor_word(address) != 0u)
            report_descriptor_assertion(1227u);

        offset = 20u * load_env()[217];
        address = load_mapper()(0x1000u) + offset + 18u;
        env = load_env();
        *descriptor_word(address) = (uint16_t)buffer;

        offset = 20u * env[217];
        address = load_mapper()(0x1000u) + offset;
        map = load_mapper();
        word = *descriptor_word(address);
        address = map(0x1000u) + offset;
        *descriptor_word(address) = (uint16_t)(word & 0x7fffu);
    }
}
