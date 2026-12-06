/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void *p_lld_env;
extern void *sdk_cfg_priv_opts;
extern uint8_t lld_con_env[];
extern uint8_t lld_con_fake_rx[];

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static inline uint8_t read8(uintptr_t addr)
{
    return *(volatile uint8_t *)addr;
}

static inline uint16_t read16(uintptr_t addr)
{
    return *(volatile u16_alias *)addr;
}

static inline uint32_t read32(uintptr_t addr)
{
    return *(volatile u32_alias *)addr;
}

static inline void write8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void write16(uintptr_t addr, uint16_t value)
{
    *(volatile u16_alias *)addr = value;
}

static inline void write32(uintptr_t addr, uint32_t value)
{
    *(volatile u32_alias *)addr = value;
}

static inline uintptr_t exchange_base(uint32_t offset)
{
    return ((uintptr_t (*)(uint32_t))r_plf_funcs_p[188 / 4])(offset);
}

uint32_t r_lld_con_rx_hack(uint32_t link)
{
    /* On RV32 ILP32 the low and high words are returned in a0 and a1. */
    uint64_t clock = ((uint64_t (*)(uint32_t))r_modules_funcs_p[708 / 4])(link);
    uint32_t clock_coarse = (uint32_t)clock;
    uint32_t clock_fine = (uint32_t)(clock >> 32);
    uint32_t link_offset = link * 4u;
    uintptr_t env = read32((uintptr_t)lld_con_env + link_offset);
    uintptr_t saved_rx = (uintptr_t)lld_con_fake_rx + link_offset;
    uintptr_t flags_addr = env + 132u;

    write16(flags_addr, (uint16_t)(read16(flags_addr) & ~4u));

    for (;;) {
        uint32_t rx = ((uint32_t (*)(uint32_t))r_ip_funcs_p[676 / 4])(link);
        if (rx == 0)
            return rx;

        uint32_t desc = 20u * read8((uintptr_t)p_lld_env + 216u);
        uint16_t status = read16(exchange_base(4096u) + desc + 2u);
        uint16_t header = read16(exchange_base(4096u) + desc + 4u);
        uint32_t rate = read16(exchange_base(4096u) + desc + 6u) >> 14;

        if (rate >= 2u) {
            if ((status & 47u) == 0 && (header >> 8) == 0) {
                uint32_t ts_hi = read16(exchange_base(4096u) + desc + 10u);
                if ((ts_hi & 0xf000u) != 0) {
                    ((void (*)(uint32_t, const char *, uint32_t))
                        r_plf_funcs_p[8 / 4])(0u, "lld_con.c", 1000u);
                }

                uint32_t ts_lo = read16(exchange_base(4096u) + desc + 8u);
                uint32_t ts = (ts_hi << 16) | ts_lo;
                uint32_t fine = 624u -
                    (read16(exchange_base(4096u) + desc + 12u) & 1023u);
                uint32_t delta = (clock_coarse - ts) & 0x0fffffffu;
                uint32_t coarse_adjust;
                if (delta <= 0x08000000u)
                    coarse_adjust = delta * 625u;
                else
                    coarse_adjust = ((ts - clock_coarse) & 0x0fffffffu) *
                                    (0u - 625u);

                /* The configuration access is symbol-relative, not indirect. */
                uint32_t config = read16((uintptr_t)&sdk_cfg_priv_opts + 62u);
                uint32_t timing = clock_fine - fine + coarse_adjust + 2u * config;
                uint16_t flags = read16(flags_addr);
                uint32_t limit = rate == 2u ? 767u : 251u;

                /* The RV32 branch compares timing as a signed word. */
                int match = (timing ^ 0x80000000u) <= (limit ^ 0x80000000u);
                if (!match && (read8(saved_rx + 2u) & 46u) == 0) {
                    uint16_t previous = read16(saved_rx);
                    match = ((previous ^ header) & 0xffu) == 0 &&
                            (previous >> 8) != 0;
                }
                if (match) {
                    write16(flags_addr, (uint16_t)(flags | 0x8000u));
                    write8(saved_rx + 2u, (uint8_t)status);
                    write16(saved_rx, header);
                }
            }

            uint16_t flags = read16(flags_addr);
            if ((flags & 0x8000u) == 0)
                write16(flags_addr, (uint16_t)(flags & ~0x0800u));

            if ((status & 1u) == 0 && (read16(flags_addr) & 0x8000u) == 0) {
                write8(saved_rx + 2u, (uint8_t)status);
                write16(saved_rx, header);
            }
        }

        if ((status & 1u) != 0) {
            rx = 0;
        } else {
            ((void (*)(uint32_t, uintptr_t))r_ip_funcs_p[924 / 4])(link, env);
            if ((status & 8u) != 0) {
                rx = 0;
            } else {
                write32(env + 88u, read32(env + 80u));
                if ((status & 102u) == 0) {
                    uint16_t flags = read16(flags_addr);
                    if ((status & 16u) != 0) {
                        write16(flags_addr, (uint16_t)(flags | 0x0080u));
                        write8(env + 143u, 2u);
                    } else {
                        write16(flags_addr, (uint16_t)(flags | 0x4000u));
                        uint16_t value =
                            read16(exchange_base(1024u) + 90u * link + 80u);
                        write16(env + 152u, value);

                        uint32_t length = header >> 8;
                        uint32_t llid = header & 3u;
                        if (length != 0 && llid != 0) {
                            if (length > 4u && (read16(flags_addr) & 32u) != 0)
                                length -= 4u;

                            uint32_t result =
                                ((uint32_t (*)(uint32_t, uintptr_t, uint32_t, uint32_t))
                                    r_ip_funcs_p[916 / 4])(link, env, llid, length);
                            if (result == 0)
                                write16(exchange_base(4096u) + desc + 18u, 0);
                        }
                    }
                }
            }
        }

        uint32_t result =
            ((uint32_t (*)(uintptr_t, uint32_t))r_ip_funcs_p[912 / 4])(env, rx);
        ((void (*)(uint32_t))r_ip_funcs_p[680 / 4])(result);
    }
}
