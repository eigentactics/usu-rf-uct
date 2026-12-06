/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern uint8_t rwip_coex_cfg[];
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint16_t halfword_t __attribute__((__may_alias__));
typedef uint32_t word_t __attribute__((__may_alias__));

typedef uint32_t (*map_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*coex_bits_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef uint32_t (*packet_coex_fn)(uint32_t);

static uint8_t read_byte(uint32_t addr)
{
    return *(const volatile uint8_t *)(uintptr_t)addr;
}

static uint16_t read_halfword(uint32_t addr)
{
    return *(const volatile halfword_t *)(uintptr_t)addr;
}

static void write_halfword(uint32_t addr, uint16_t value)
{
    *(volatile halfword_t *)(uintptr_t)addr = value;
}

static map_fn get_mapper(void)
{
    return (map_fn)r_plf_funcs_p[188 / 4];
}

static void coex_assert(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_con.c", line);
}

uint32_t r_lld_con_tx_prog_new_packet_coex(uint32_t env)
{
    uint8_t coex_ready = read_byte(env + 146u);
    uint32_t link = read_byte(env + 142u);
    uint32_t packet = read_byte(env + 145u);

    if (coex_ready == 0) {
        uint8_t bit7_out = 0;
        uint8_t bit6_out = 0;
        uint32_t offset = 90u * link;
        uint32_t base = get_mapper()(0x400u);
        uint32_t channel = read_halfword(base + offset) & 31u;

        ((coex_bits_fn)r_modules_funcs_p[480 / 4])(
            channel, link, &bit7_out, &bit6_out);

        uint32_t bit7 = (uint32_t)bit7_out << 7;
        uint32_t cfg = ((const volatile uint8_t *)rwip_coex_cfg)[1];
        uint32_t bit6 = (uint32_t)bit6_out << 6;

        if (bit7 & ~0x80u)
            coex_assert(66);
        if (bit6 & ~0x40u)
            coex_assert(67);

        uint32_t control = channel | bit7 | bit6
                         | ((cfg << 6) & 0x100u)
                         | ((cfg << 8) & 0x200u)
                         | ((cfg << 10) & 0x400u);
        base = get_mapper()(0x400u);
        write_halfword(base + offset, (uint16_t)control);
    }

    void **modules = r_modules_funcs_p;
    uint32_t current_link = read_byte(env + 142u);
    packet_coex_fn select = (packet_coex_fn)modules[416 / 4];
    uint32_t base = get_mapper()(0x400u);
    uint32_t channel = read_halfword(base + 90u * current_link) & 31u;
    uint32_t params = select(channel != 2u);

    if (params == 0)
        return 0;

    if ((int32_t)*(const volatile word_t *)(const void *)
            g_bt_plf_log_level > 2) {
        int second = read_byte(params + 5u);
        int first = read_byte(params + 4u);
        ets_printf("TX PTI [CON] [EN%d] [%d] \n", first, second);
    }

    uint32_t field = (uint32_t)read_byte(params + 5u) << 8;
    if (field & 0xf000u)
        coex_assert(831);

    uint32_t offset = 14u * (uint8_t)(packet + 9u * link) + 10u;
    base = get_mapper()(0x1400u);
    uint16_t value = (uint16_t)((read_halfword(base + offset) & 0xf0ffu)
                                | field);

    base = get_mapper()(0x1400u);
    map_fn next_mapper = get_mapper();
    write_halfword(base + offset, value);

    /* Retail clears only bit 12 (`and` with 0xffffefff, +0x1a8/+0x1f8); bits 13..15
       of the descriptor word are kept (Bug #68). */
    field = (uint32_t)read_byte(params + 4u) << 12;
    base = next_mapper(0x1400u);
    value = (uint16_t)((read_halfword(base + offset) & 0xefffu) | field);

    uint32_t destination = get_mapper()(0x1400u) + offset;
    write_halfword(destination, value);
    return destination;
}
