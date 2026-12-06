/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t scan_env_word_t __attribute__((__may_alias__));

typedef uint32_t (*scan_gate_fn)(uint32_t, uint32_t);
typedef uint32_t (*scan_pti_fn)(uint32_t, uint32_t, void *);
typedef uint32_t (*scan_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*scan_map_fn)(uint32_t);

static uint32_t scan_assert(uint32_t line)
{
    return ((scan_assert_fn)r_plf_funcs_p[2])(0, "lld_scan.c", line);
}

static uint32_t scan_map(uint32_t offset)
{
    return ((scan_map_fn)r_plf_funcs_p[47])(offset);
}

uint32_t r_lld_ext_scan_dynamic_pti_process(uint32_t context, uint32_t arg)
{
    static const struct {
        uint8_t byte_offset;
        uint8_t shift;
        uint16_t index_line;
        uint16_t value_line;
        uint32_t invalid_bits;
        uint32_t keep_bits;
    } fields[] = {
        {0,  8, 0x299b, 0x299d, 0x0000f000u, 0xfffff0ffu},
        {1, 30, 0x294a, 0x294c, 0x80000000u, 0xbfffffffu},
        {3,  0, 0x29bb, 0x29bd, 0x000000f0u, 0xfffffff0u},
        {4, 29, 0x295a, 0x295c, 0xc0000000u, 0xdfffffffu},
    };
    uint32_t pti_words[3] = {0, 0, 0};
    const volatile unsigned char *pti =
        (const volatile unsigned char *)pti_words;
    const volatile uint8_t *scan =
        (const volatile uint8_t *)(uintptr_t)context;

    if (context == 0 ||
        *(const volatile scan_env_word_t *)(const void *)lld_scan_env == 0)
        return context;

    if (((scan_gate_fn)r_modules_funcs_p[100])(context, arg) == 0)
        return 0;

    uint32_t result = ((scan_pti_fn)r_ip_funcs_p[487])(
        context, arg, pti_words);

    for (unsigned i = 0; i < sizeof fields / sizeof fields[0]; ++i) {
        uint32_t index = scan[56];
        uint32_t value = pti[fields[i].byte_offset];

        if (index > 11)
            result = scan_assert(fields[i].index_line);

        value <<= fields[i].shift;
        if ((value & fields[i].invalid_bits) != 0)
            result = scan_assert(fields[i].value_line);

        volatile uint32_t *reg =
            (volatile uint32_t *)(uintptr_t)(0x6003132cu + 4u * index);
        *reg = (*reg & fields[i].keep_bits) | value;
    }

    if (scan[57] != 1)
        return result;

    uint32_t index = scan[56];
    uint32_t base = scan_map(0x400u);
    uint32_t value = (uint32_t)pti[5] << 8;
    uint32_t descriptor =
        *(const volatile uint16_t *)(uintptr_t)(base + 90u * index + 52u);
    uint32_t slot = (uint8_t)((descriptor - 0x1400u) / 14u);

    if ((value & 0xfffff0ffu) != 0)
        (void)scan_assert(831);

    uint32_t offset = 14u * slot + 10u;
    uint32_t address = scan_map(0x1400u) + offset;
    uint32_t word = *(const volatile uint16_t *)(uintptr_t)address;
    word = (word & 0xfffff0ffu) | value;
    address = scan_map(0x1400u) + offset;
    *(volatile uint16_t *)(uintptr_t)address = (uint16_t)word;

    value = (uint32_t)pti[6] << 12;
    if ((value & 0xffffefffu) != 0)
        (void)scan_assert(819);

    address = scan_map(0x1400u) + offset;
    word = *(const volatile uint16_t *)(uintptr_t)address;
    word = (word & 0xffffefffu) | value;
    address = scan_map(0x1400u) + offset;
    *(volatile uint16_t *)(uintptr_t)address = (uint16_t)word;

    return address;
}
