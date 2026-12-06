/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uintptr_t (*exchange_base_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static inline void **platform_table(void)
{
    return *(void **volatile *)&r_plf_funcs_p;
}

static inline exchange_base_fn exchange_slot(void **table)
{
    return (exchange_base_fn)((void *volatile *)table)[47];
}

static inline uintptr_t exchange_base(void)
{
    return exchange_slot(platform_table())(0x1400u);
}

static inline void report_assert(uint32_t line)
{
    assert_fn fn = (assert_fn)((void *volatile *)platform_table())[2];
    fn(0u, "lld_adv.c", line);
}

static inline uint16_t read_halfword(uintptr_t address)
{
    return *(const volatile uint16_t *)address;
}

static inline void write_halfword(uintptr_t address, uint32_t value)
{
    *(volatile uint16_t *)address = (uint16_t)value;
}

uint32_t r_lld_ext_adv_dynamic_aux_pti_process(uint32_t flags,
                                              uint32_t index,
                                              void *context)
{
    const volatile uint8_t *ctx = context;
    const uint32_t first_mask = UINT32_C(0xfffff0ff);
    const uint32_t second_mask = UINT32_C(0xffffefff);

    if (flags == 0u) {
        for (;;) {
            uint32_t first = (uint32_t)ctx[7] << 8;
            index = (uint8_t)(index + 1u);
            if (first & first_mask)
                report_assert(831u);

            uintptr_t base = exchange_base();
            uint32_t offset = 14u * index;
            uint32_t field_offset = offset + 10u;
            exchange_base_fn store_base = exchange_slot(platform_table());
            uint16_t old = read_halfword(base + field_offset);
            base = store_base(0x1400u);
            write_halfword(base + field_offset, (old & first_mask) | first);

            uint32_t second = (uint32_t)ctx[8] << 12;
            if (second & second_mask)
                report_assert(819u);

            base = exchange_base();
            void **table = platform_table();
            old = read_halfword(base + field_offset);
            store_base = exchange_slot(table);
            base = store_base(0x1400u);
            exchange_base_fn next_base = exchange_slot(platform_table());
            write_halfword(base + field_offset, (old & second_mask) | second);

            uintptr_t descriptor = next_base(0x1400u) + offset;
            if ((read_halfword(descriptor) & 0x7fffu) == 0u)
                return (uint32_t)descriptor;
        }
    }

    uint32_t context_offset;
    if (flags & 1u)
        context_offset = 11u;
    else if (flags & 2u)
        context_offset = 9u;
    else
        return 0u;

    uint32_t first = (uint32_t)ctx[context_offset] << 8;
    uint32_t field_offset = 14u * (uint8_t)(index + 1u) + 10u;
    if (first & 0xf000u)
        report_assert(831u);

    uintptr_t base = exchange_base();
    uint16_t old = read_halfword(base + field_offset);
    base = exchange_base();
    write_halfword(base + field_offset, (old & first_mask) | first);

    uint32_t second = (uint32_t)ctx[context_offset + 1u] << 12;
    if (second & second_mask)
        report_assert(819u);

    base = exchange_base();
    old = read_halfword(base + field_offset);
    uintptr_t address = exchange_base() + field_offset;
    write_halfword(address, (old & second_mask) | second);
    return (uint32_t)address;
}
