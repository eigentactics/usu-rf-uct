/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t lld_con_env[];
extern uint8_t rwip_priority[];
extern uint8_t rwip_coex_cfg[];
extern uint8_t co_sca2ppm[];
extern uint8_t connect_req_dur_tab[];
extern uint8_t g_bt_plf_log_level[];
extern void *sdk_cfg_priv_opts;
extern void *p_lld_env;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define B(base, off) (*(volatile uint8_t *)((uintptr_t)(base) + (off)))
#define H(base, off) (*(volatile alias_u16 *)((uintptr_t)(base) + (off)))
#define W(base, off) (*(volatile alias_u32 *)((uintptr_t)(base) + (off)))
#define SLOT(table, off) (((void *volatile *)(table))[(off) / 4u])

typedef uintptr_t (*map_fn)(uint32_t);
typedef uintptr_t (*role_config_fn)(uint32_t);

static void con_check(uint32_t line)
{
    ((void (*)(uint32_t, const char *, uint32_t))
        SLOT(r_plf_funcs_p, 8))(0, "lld_con.c", line);
}

static uintptr_t con_map(uint32_t region)
{
    return ((map_fn)SLOT(r_plf_funcs_p, 188))(region);
}

static void con_write_half(uint32_t region, uint32_t off, uint16_t value)
{
    uintptr_t base = con_map(region);
    H(base, off) = value;
}

static uint16_t con_parameter_pair(uintptr_t param, uint32_t off)
{
    uint32_t hi = B(param, off + 1u);
    return (uint16_t)((hi << 8) | B(param, off));
}

static int con_logging_enabled(void)
{
    return (int32_t)W(g_bt_plf_log_level, 0) > 2;
}

static void con_config_field(uintptr_t reg, uint32_t link, uint32_t value,
                             unsigned shift, uint32_t mask,
                             uint32_t link_line, uint32_t value_line)
{
    if (link > 11u)
        con_check(link_line);
    value <<= shift;
    if (value_line != 0 && (value & ~mask) != 0)
        con_check(value_line);
    W(reg, 0) = (W(reg, 0) & ~mask) | value;
}

uint32_t r_lld_con_start(uint32_t link, uint32_t param_addr)
{
    uintptr_t param = param_addr;
    uint32_t env_off = link << 2;

    if (W(lld_con_env, env_off) != 0)
        return 12;

    uintptr_t env = ((uintptr_t (*)(uint32_t, uint32_t))
        SLOT(r_modules_funcs_p, 288))(156, 0);
    W(lld_con_env, env_off) = (uint32_t)env;
    if (env == 0) {
        con_check(0xf96);
        return 12;
    }

    uint32_t start_stamp =
        ((uint32_t (*)(uintptr_t))SLOT(r_ip_funcs_p, 612))(env);
    uint8_t coex_a = 0;
    uint8_t coex_b = 0;
    void *(*volatile clear_env)(void *, int, size_t) = memset;
    clear_env((void *)env, 0, 156);

    void **ip = r_ip_funcs_p;
    uint32_t event_fn = (uint32_t)(uintptr_t)SLOT(ip, 828);
    uint32_t cancel_fn = (uint32_t)(uintptr_t)SLOT(ip, 840);
    B(env, 142) = (uint8_t)link;
    W(env, 32) = event_fn;
    W(env, 24) = cancel_fn;
    B(env, 22) = B(rwip_priority, 10);
    H(env, 20) = 0x2000;

    uint32_t role = B(param, 36);
    if (role > 1u) {
        ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
            SLOT(r_plf_funcs_p, 12))(1, role, "lld_con.c", 0xec0);
    }

    uint32_t flags = H(env, 132);
    flags = (flags & ~1u) | B(param, 36);
    H(env, 112) = (uint16_t)(B(param, 7) << 2);
    W(env, 96) = (uint32_t)H(param, 8) << 2;
    W(env, 100) = (uint32_t)H(param, 10) << 2;
    H(env, 114) = H(param, 12);
    W(env, 104) = (uint32_t)H(param, 14) << 5;
    B(env, 141) = B(param, 21);
    uint16_t ppm = H(co_sca2ppm, (uint32_t)B(param, 22) * 2u);
    H(env, 144) = 0;
    B(env, 146) = 0;
    H(env, 122) = ppm;
    H(env, 132) = (uint16_t)((flags & ~0x400u) | 0x10u);
    H(env, 134) = 27;
    W(env, 36) = 0;
    W(env, 48) = 0;
    W(env, 124) = 0;
    W(env, 128) = 0;

    uint32_t rate = B(param, 37);
    uint16_t duration = (uint8_t)(rate - 2u) <= 1u ? 2704 : 328;
    H(env, 136) = duration;
    H(env, 138) = duration;
    B(env, 140) = 27;
    B(env, 147) = (uint8_t)rate;
    B(env, 148) = (uint8_t)rate;
    B(env, 149) = 0;
    if (flags & 1u)
        ((void (*)(uint32_t))SLOT(r_ip_funcs_p, 876))(B(env, 142));

    uint32_t coex_type = 2u + (B(param, 36) != 0);
    ((void (*)(uint32_t, uint32_t, uint8_t *, uint8_t *))
        SLOT(r_modules_funcs_p, 480))(coex_type, link, &coex_a, &coex_b);
    uint32_t a = coex_a;
    uint32_t cfg = B(rwip_coex_cfg, 0);
    uint32_t b = coex_b;
    if (a > 1u)
        con_check(66);
    if (b > 1u)
        con_check(67);

    uint32_t cs = link * 90u;
    con_write_half(0x400, cs, (uint16_t)(
        coex_type | (a << 7) | (b << 6) |
        ((cfg & 1u) << 10) | ((cfg & 2u) << 8) | ((cfg & 4u) << 6)));

    /* The firmware reads the configuration bytes at the symbol itself. */
    uintptr_t priv = (uintptr_t)&sdk_cfg_priv_opts;
    rate = B(param, 37);
    uint32_t other_rate = rate;
    if (B(priv, 67) != 0 && (uint8_t)(rate - 2u) <= 1u)
        other_rate = (uint8_t)(B(p_lld_env, 218) + 2u);
    if ((rate & ~3u) != 0)
        con_check(399);
    if ((other_rate & ~3u) != 0)
        con_check(400);
    con_write_half(0x400, cs + 4u,
                   (uint16_t)(0x1100u | (rate << 2) | other_rate));

    if ((link & ~31u) != 0)
        con_check(230);
    con_write_half(0x400, cs + 2u, (uint16_t)(link | 0x800u));
    con_write_half(0x400, cs + 12u, H(param, 0));
    con_write_half(0x400, cs + 14u, H(param, 2));
    con_write_half(0x400, cs + 16u, H(param, 4));
    con_write_half(0x400, cs + 18u, B(param, 6));

    uint32_t hop = B(env, 141);
    uint32_t selection = B(param, 38);
    con_write_half(0x400, cs + 22u,
                   (uint16_t)(0x8000u | ((hop & 31u) << 8) |
                              (selection << 14)));
    selection = B(param, 38);
    H(env, 132) = (uint16_t)((H(env, 132) & ~0x200u) |
                            ((selection ^ 1u) << 9));
    con_write_half(0x400, cs + 24u, 0);
    ((void (*)(uint32_t, uint32_t))SLOT(r_ip_funcs_p, 940))(link, coex_type);
    ((void (*)(uint32_t))SLOT(r_ip_funcs_p, 844))(link);

    con_write_half(0x400, cs + 40u, 251);
    con_write_half(0x400, cs + 42u, 0);
    con_write_half(0x400, cs + 26u, B(priv, 26));
    con_write_half(0x400, cs + 34u, con_parameter_pair(param, 16));
    con_write_half(0x400, cs + 36u, con_parameter_pair(param, 18));
    con_write_half(0x400, cs + 38u, con_parameter_pair(param, 20));

    uintptr_t config = ((role_config_fn)SLOT(r_modules_funcs_p, 416))(
        B(param, 36) != 0);
    if (config != 0) {
        uintptr_t reg = UINT32_C(0x6003132c) + (link << 2);
        con_config_field(reg, link, B(config, 1), 8, 0x00000f00u,
                         0x299b, 0x299d);
        con_config_field(reg, link, B(config, 0), 30, 0x40000000u,
                         0x294a, 0);
        con_config_field(reg, link, B(config, 3), 0, 0x0000000fu,
                         0x29bb, 0x29bd);
        con_config_field(reg, link, B(config, 2), 29, 0x20000000u,
                         0x295a, 0);
        con_config_field(reg, link, B(config, 7), 12, 0x0000f000u,
                         0x298b, 0x298d);
        con_config_field(reg, link, B(config, 8), 4, 0x000000f0u,
                         0x29ab, 0x29ad);
        con_config_field(reg, link, B(config, 9), 16, 0x000f0000u,
                         0x297b, 0x297d);
        con_config_field(reg, link, H(config, 10), 20, 0x1ff00000u,
                         0x296a, 0x296c);
        con_config_field(reg, link, B(config, 6), 31, 0x80000000u,
                         0x293a, 0);

        if (con_logging_enabled()) {
            uint32_t c9 = B(config, 9);
            uint32_t c1 = B(config, 1);
            uint32_t c0 = B(config, 0);
            uint32_t c3 = B(config, 3);
            uint32_t c2 = B(config, 2);
            uint32_t c8 = B(config, 8);
            uint32_t c7 = B(config, 7);
            uint32_t c10 = H(config, 10);
            uint32_t c6 = B(config, 6);
            uint32_t log_role = B(param, 36);
            ets_printf("PTI CNTL CS[%d] REG[%08x] TYPE[CON[%d]] RXEN[%d] RX[%d] IFSEN[%d] IFS[%d] PRTEN[%d] TIME[%d] DIFS[%d] DRX[%d] DTX[%d]\n", link, (uint32_t)reg, log_role, c2, c3, c0, c1,
                       c6, c10, c7, c8, c9);
        }
    }

    for (uint32_t i = 0; i < 2; ++i) {
        uint32_t first = (uint8_t)(9u * B(env, 142));
        uintptr_t base = con_map(0x1400);
        uint32_t off = 14u * (uint8_t)(first + i);
        uint32_t next = 14u * (uint8_t)(first + ((i + 1u) & 1u));
        H(base, off) = (uint16_t)(0x8000u | (0x1400u + next));

        base = con_map(0x1400);
        map_fn map = (map_fn)SLOT(r_plf_funcs_p, 188);
        H(base, off + 2u) = 0;
        base = map(0x1400);
        void **modules = r_modules_funcs_p;
        H(base, off + 4u) = 0;

        config = ((role_config_fn)SLOT(modules, 416))(B(param, 36) != 0);
        if (config != 0) {
            if (con_logging_enabled()) {
                uint32_t c5 = B(config, 5);
                uint32_t c4 = B(config, 4);
                ets_printf("TX PTI [CON] [EN%d] [%d] \n", c4, c5);
            }

            uint32_t field = (uint32_t)B(config, 5) << 8;
            if (field & ~0x0f00u)
                con_check(831);
            off += 10u;
            base = con_map(0x1400);
            uint16_t value = (uint16_t)((H(base, off) & ~0x0f00u) | field);
            base = con_map(0x1400);
            void **platform = r_plf_funcs_p;
            H(base, off) = value;

            field = (uint32_t)B(config, 4) << 12;
            base = ((map_fn)SLOT(platform, 188))(0x1400);
            value = (uint16_t)((H(base, off) & ~0x1000u) | field);
            con_write_half(0x1400, off, value);
        }
    }

    con_write_half(0x400, cs + 28u,
                   (uint16_t)(0x1400u + 126u * B(env, 142)));

    uint32_t timed = H(env, 132) & 1u;
    uint32_t anchor;
    uint16_t fine = 0;
    if (timed) {
        rate = B(param, 37);
        uint32_t request = H(connect_req_dur_tab, 2u * rate);
        uint32_t initial_fine = H(param, 24);
        uint32_t original_clock = W(param, 28);
        uint32_t clock = original_clock;
        fine = (uint16_t)(2u * request + initial_fine);
        while (fine > 624u) {
            fine = (uint16_t)(fine - 625u);
            clock = (clock + 1u) & 0x0fffffffu;
        }

        uint32_t alternate = B(param, 39);
        W(env, 80) = original_clock;
        H(env, 110) = fine;
        uint32_t delay = alternate == 0 ? 4u : (rate <= 1u ? 8u : 12u);
        uint32_t half_window = H(env, 112) >> 1;
        anchor = (half_window + W(env, 96) + clock + delay) & 0x0fffffffu;
    } else {
        anchor = W(param, 32);
        H(env, 110) = 0;
        W(env, 80) = anchor;
    }

    uint32_t reference = W(env, 80);
    W(env, 72) = anchor;
    W(env, 84) = reference;
    W(env, 88) = reference;
    H(env, 108) = fine;
    W(env, 76) = timed ? 625u * H(env, 112) : 2u * B(priv, 26);
    W(env, 8) = fine;

    ((void (*)(uint32_t, uint32_t, uint32_t))
        SLOT(r_ip_funcs_p, 936))(link, start_stamp, 0);

    ip = r_ip_funcs_p;
    uint32_t event_info = H(env, 16);
    uint32_t interval = W(env, 100);
    void (*notify)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t) =
        (void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))
        SLOT(ip, 1836);
    notify(4, B(env, 142), interval, event_info, 0);
    return 0;
}
