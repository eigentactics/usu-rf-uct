/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern uint8_t g_bt_plf_log_level[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern int ets_printf(const char *, ...);

/* Keep both copies as external calls, even at fixed sizes. */
extern void *pkt_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t half_alias __attribute__((__may_alias__));
typedef uint32_t word_alias __attribute__((__may_alias__));

typedef uintptr_t (*em_addr_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef int32_t (*power_adjust_fn)(void);
typedef uint32_t (*duration_fn)(uint32_t, uint32_t);
typedef uintptr_t (*pti_lookup_fn)(uint32_t);

static inline uint32_t rd8(uintptr_t addr)
{
    return *(volatile const uint8_t *)addr;
}

static inline uint32_t rd16(uintptr_t addr)
{
    return *(volatile const half_alias *)addr;
}

static inline uint32_t rd32(uintptr_t addr)
{
    return *(volatile const word_alias *)addr;
}

static inline void wr8(uintptr_t addr, uint32_t value)
{
    *(volatile uint8_t *)addr = (uint8_t)value;
}

static inline void wr16(uintptr_t addr, uint32_t value)
{
    *(volatile half_alias *)addr = (uint16_t)value;
}

static inline uintptr_t em_addr(uint32_t offset)
{
    return ((em_addr_fn)r_plf_funcs_p[188 / 4])(offset);
}

static inline uintptr_t desc_base(void)
{
    return em_addr(0x1400u);
}

static inline void pkt_assert(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_per_adv.c", line);
}

__attribute__((__noinline__, __noclone__))
uint32_t r_lld_per_adv_ext_pkt_prepare(void *activity, uint32_t desc_index,
                                      uint32_t pdu_type, uint32_t mode,
                                      uint32_t tx_power, void *unused,
                                      uint32_t header_cursor,
                                      uint32_t data_cursor)
{
    /*
     * The retail routine reads a ninth RV32 ABI argument at entry sp+0.
     * Valid callers must supply that stack word despite the eight-argument
     * declaration. It contains the address of the remaining-length halfword.
     */
    const uintptr_t entry_sp = (uintptr_t)__builtin_dwarf_cfa();
    const uintptr_t remaining = rd32(entry_sp);
    const uintptr_t env = rd32((uintptr_t)lld_per_adv_env +
                                ((uint32_t)(uintptr_t)activity << 2));
    const uint32_t first_index = 9u * rd8(env + 82u);
    const uint32_t desc = 14u * desc_index;
    const int first = desc_index == first_index;
    uint32_t header_len = tx_power != 0u ? 2u : 0u;
    uint32_t budget_header;
    uint32_t header_written = 0;
    uint32_t fragment = 0;
    uint32_t aux_slots = 0;
    uint32_t word;
    uint32_t left;
    uint32_t duration;
    uintptr_t addr;

    (void)unused;

    word = rd16(desc_base() + desc);
    addr = desc_base() + desc;
    wr16(addr, word & 0x8000u);

    budget_header = first ? (tx_power != 0u ? 11u : 10u) : header_len;
    const int chained = rd16(remaining) + budget_header > 254u;
    if (chained) {
        if (tx_power == 0u && budget_header == 0u)
            budget_header = 1u;
        budget_header += 3u;
        header_len = tx_power != 0u ? 5u : 4u;
        header_written = 3u;
    }

    if (tx_power != 0u) {
        uint32_t power = rd8(env + 86u);
        int32_t adjust = ((power_adjust_fn)r_ip_funcs_p[1272 / 4])();
        power += (uint32_t)(adjust / 10);
        addr = em_addr((uint16_t)(rd16(header_cursor) + header_written));
        wr8(addr, power);
        ++header_written;
    }

    if (first) {
        _Alignas(4) uint8_t acad[9];
        void **plf;
        uint32_t interval;
        uint32_t offset;

        wr8(env + 89u, header_written);
        plf = r_plf_funcs_p;
        wr16((uintptr_t)acad, 0x2808u);
        pkt_copy(acad + 2, (const void *)(env + 47u), 5);
        interval = rd16(env + 58u);
        offset = rd16(header_cursor);
        acad[7] = (uint8_t)interval;
        acad[8] = (uint8_t)(interval >> 8);
        addr = ((em_addr_fn)plf[188 / 4])(
            (uint16_t)(offset + header_written));
        pkt_copy((void *)addr, acad, sizeof acad);
        header_written += 9u;
    }

    left = rd16(remaining);
    if (left != 0u) {
        fragment = (uint8_t)(254u - budget_header);
        if (fragment > left)
            fragment = left;
        wr16(remaining, left - fragment);
    }

    mode <<= 6;
    if ((mode & ~0xc0u) != 0u)
        pkt_assert(500);
    word = (tx_power << 14) | mode | header_len |
           ((uint32_t)chained << 12);
    addr = desc_base() + desc + 6u;
    wr16(addr, word);

    duration = ((duration_fn)r_modules_funcs_p[4 / 4])(
        (uint8_t)(fragment + budget_header + 1u), rd8(env + 85u));
    if (chained) {
        aux_slots = (duration + 300u) / 30u + 1u;
        duration = aux_slots * 30u;
        wr16(env + 74u, aux_slots);
    }

    {
        const uintptr_t lld = (uintptr_t)p_lld_env;
        const uint32_t channel = rd8(env + 87u);
        const uint32_t short_interval = rd16(lld + 212u) < 51u;

        if ((channel & ~0x3fu) != 0u)
            pkt_assert(688);
        word = channel | (short_interval << 6) | (aux_slots << 8);
        addr = desc_base() + desc + 8u;
        wr16(addr, word);
    }

    const uint32_t pti_word_offset = desc + 10u;
    {
        const uint32_t aux_high = rd16(env + 74u) >> 8;
        const uint32_t rate_bits = rd8(env + 85u) << 5;

        if ((rate_bits & ~0xe0u) != 0u)
            pkt_assert(796);
        if ((aux_high & ~0x1fu) != 0u)
            pkt_assert(797);
        addr = desc_base() + pti_word_offset;
        wr16(addr, aux_high | rate_bits);
    }

    word = rd16(header_cursor);
    addr = desc_base() + desc + 12u;
    wr16(addr, word);
    wr16(header_cursor, rd16(header_cursor) + header_written);

    word = (uint32_t)(uint8_t)(fragment + header_len + 1u) << 8;
    if ((pdu_type & ~0x0fu) != 0u)
        pkt_assert(294);
    addr = desc_base() + desc + 2u;
    wr16(addr, word | pdu_type | 0x20u);

    word = rd16(data_cursor);
    addr = desc_base() + desc + 4u;
    wr16(addr, word);
    wr16(data_cursor, rd16(data_cursor) + fragment);

    word = rd16(desc_base() + desc);
    addr = desc_base() + desc;
    wr16(addr, word & 0x7fffu);

    if (first) {
        wr8(env + 90u, header_len);
        wr8(env + 91u, fragment);
    }

    const uintptr_t pti = ((pti_lookup_fn)r_modules_funcs_p[416 / 4])(4);
    if (pti != 0u) {
        uint32_t bits;

        if ((int32_t)rd32((uintptr_t)g_bt_plf_log_level) > 2) {
            const int value = (int)rd8(pti + 5u);
            const int enabled = (int)rd8(pti + 4u);
            ets_printf("TX PTI [PER ADV DATA] [EN%d] [%d] \n", enabled, value);
        }

        bits = rd8(pti + 5u) << 8;
        if ((bits & 0xf000u) != 0u)
            pkt_assert(831);
        word = rd16(desc_base() + pti_word_offset);
        addr = desc_base() + pti_word_offset;
        wr16(addr, (word & 0xf0ffu) | bits);

        /* Retail clears only bit 12 (`and` with 0xffffefff, +0x496/+0x49a);
           bits 13..15 are kept (Bug #67). */
        bits = rd8(pti + 4u) << 12;
        word = rd16(desc_base() + pti_word_offset);
        addr = desc_base() + pti_word_offset;
        wr16(addr, (word & 0xefffu) | bits);
    }

    return duration;
}
