/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t lld_scan_env[];
extern uint8_t lld_scan_sync_env[];
extern uint8_t rwip_priority[];
extern uint8_t sch_slice_params[];
extern uint8_t rwip_coex_cfg[];
extern uint8_t g_scan_forever[];
extern uint8_t g_bt_plf_log_level[];
extern uint8_t scan_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

/* Alternate C identifiers keep these as calls to the external symbols. */
extern void *scan_memset(void *, int, size_t) __asm__("memset");
extern void *scan_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

static uint8_t rd8(const void *p, unsigned offset)
{
    return *(const volatile uint8_t *)((const uint8_t *)p + offset);
}

static uint16_t rd16(const void *p, unsigned offset)
{
    return *(const volatile scan_u16 *)((const uint8_t *)p + offset);
}

static uint32_t rd32(const void *p, unsigned offset)
{
    return *(const volatile scan_u32 *)((const uint8_t *)p + offset);
}

static void wr8(void *p, unsigned offset, uint8_t value)
{
    *(volatile uint8_t *)((uint8_t *)p + offset) = value;
}

static void wr16(void *p, unsigned offset, uint16_t value)
{
    *(volatile scan_u16 *)((uint8_t *)p + offset) = value;
}

static void wr32(void *p, unsigned offset, uint32_t value)
{
    *(volatile scan_u32 *)((uint8_t *)p + offset) = value;
}

#define TABLE_ENTRY(table, offset) ((table)[(offset) / 4u])

static void scan_assert(unsigned line)
{
    ((void (*)(uint32_t, const char *, uint32_t))
        TABLE_ENTRY(r_plf_funcs_p, 8))(0, "lld_scan.c", line);
}

static uint8_t *exchange_base(unsigned offset)
{
    return ((uint8_t *(*)(uint32_t))
        TABLE_ENTRY(r_plf_funcs_p, 188))(offset);
}

static void control_write(unsigned offset, uint16_t value)
{
    wr16(exchange_base(0x400), offset, value);
}

static uint8_t *scan_alloc(unsigned size)
{
    return ((uint8_t *(*)(uint32_t, uint32_t))
        TABLE_ENTRY(r_modules_funcs_p, 288))(size, 0);
}

static const uint8_t *scan_config(unsigned key)
{
    return ((const uint8_t *(*)(uint32_t))
        TABLE_ENTRY(r_modules_funcs_p, 416))(key);
}

static unsigned init_phy(uint8_t *env, const uint8_t *params,
                         unsigned slot, uint32_t activity)
{
    uint8_t *phy = scan_alloc(132);
    wr32(env, slot * 4, (uint32_t)(uintptr_t)phy);
    if (!phy) {
        scan_assert(slot ? 0xbf4 : 0xbc8);
        return 0;
    }

    scan_memset(phy, 0, 132);
    void **ip = r_ip_funcs_p;
    uint32_t cb32 = (uint32_t)(uintptr_t)TABLE_ENTRY(ip, 1000);
    uint32_t cb24 = (uint32_t)(uintptr_t)TABLE_ENTRY(ip, 1004);
    wr32(phy, 32, cb32);
    wr32(phy, 24, cb24);
    wr8(phy, 22, rd8(rwip_priority, 0));

    uint16_t window = rd16(params, 12 + 2 * slot);
    uint32_t duration = 1250u * window;
    uint32_t limit = rd16(sch_slice_params, 4);
    wr32(phy, 16, duration < limit ? duration : limit);
    wr16(phy, 20, 0x6000u | (rd8(rwip_priority, 1) & 15u));

    uint16_t interval = rd16(params, 8 + 2 * slot);
    wr16(phy, 50, window);
    wr16(phy, 48, interval);
    uint8_t type = rd8(params, 16 + slot);
    if (slot) {
        wr8(phy, 59, 3);
        wr8(phy, 64, 1);
        wr8(phy, 56, 11);
        wr8(phy, 57, type);
        wr32(phy, 36, window);
    } else {
        wr32(phy, 36, window);
        wr8(phy, 56, (uint8_t)activity);
        wr8(phy, 57, type);
    }
    wr8(env, 12, rd8(env, 12) | (1u << slot));
    return type == 1;
}

static void program_radio(unsigned index, const uint8_t *cfg, uint8_t *phy)
{
    static const struct {
        uint8_t offset;
        uint8_t shift;
        uint8_t wide;
        uint32_t mask;
        uint16_t index_line;
        uint16_t value_line;
    } fields[] = {
        {  1,  8, 0, 0x00000f00u, 0x299b, 0x299d },
        {  0, 30, 0, 0x40000000u, 0x294a, 0 },
        {  3,  0, 0, 0x0000000fu, 0x29bb, 0x29bd },
        {  2, 29, 0, 0x20000000u, 0x295a, 0 },
        {  7, 12, 0, 0x0000f000u, 0x298b, 0x298d },
        {  8,  4, 0, 0x000000f0u, 0x29ab, 0x29ad },
        {  9, 16, 0, 0x000f0000u, 0x297b, 0x297d },
        { 10, 20, 1, 0x1ff00000u, 0x296a, 0x296c },
        {  6, 31, 0, 0x80000000u, 0x293a, 0 }
    };
    void *reg = (void *)(uintptr_t)(0x6003132cu + 4u * index);

    for (unsigned i = 0; i < sizeof fields / sizeof fields[0]; ++i) {
        uint32_t value = fields[i].wide ? rd16(cfg, fields[i].offset)
                                       : rd8(cfg, fields[i].offset);
        if (index > 11)
            scan_assert(fields[i].index_line);
        value <<= fields[i].shift;
        if (fields[i].value_line && (value & ~fields[i].mask))
            scan_assert(fields[i].value_line);
        wr32(reg, 0, (rd32(reg, 0) & ~fields[i].mask) | value);
    }

    if ((int32_t)rd32(g_bt_plf_log_level, 0) > 2) {
        ets_printf("PTI CNTL CS[%d] REG[%08x] TYPE[SCAN[%d]] RXEN[%d] RX[%d] "
                   "IFSEN[%d] IFS[%d] PRTEN[%d] TIME[%d] DIFS[%d] DRX[%d] DTX[%d]\n",
                   (int)index, (unsigned)(uintptr_t)reg, rd8(phy, 58),
                   rd8(cfg, 2), rd8(cfg, 3), rd8(cfg, 0), rd8(cfg, 1),
                   rd8(cfg, 6), rd16(cfg, 10), rd8(cfg, 7), rd8(cfg, 8), rd8(cfg, 9));
    }
}

static void program_phy(uint8_t *phy, const uint8_t *params,
                        const uint8_t *env, uint16_t descriptor)
{
    uint8_t flag87 = 0, flag88 = 0;
    unsigned index = rd8(phy, 56);
    unsigned cs = 90u * index;

    wr8(phy, 66, rd8(params, 6));
    wr8(phy, 63, 9);
    wr8(phy, 61, 0);

    control_write(cs + 12, 0xbed6);
    control_write(cs + 14, 0x8e89);
    control_write(cs + 16, 0x5555);
    control_write(cs + 18, 0x0055);
    control_write(cs + 70, 0);

    const uint8_t *sync =
        (const uint8_t *)(uintptr_t)rd32(lld_scan_sync_env, 0);
    unsigned sync_enabled = sync && rd8(sync, 1) != 0;
    wr8(phy, 68, sync_enabled);

    unsigned addr_type = rd8(params, 18);
    unsigned filter_override = rd8(env, 22);
    unsigned filter_high = rd8(env, 21);
    unsigned filter_policy = rd8(params, 20);
    unsigned low_bit = filter_override ? 1u : ((rd8(env, 20) >> 1) & 1u);
    control_write(cs + 20, (filter_policy << 6) |
                  ((addr_type & 2u) << 1) | (filter_high << 8) |
                  (sync_enabled << 3) | low_bit);
    control_write(cs + 22, 0x8027);
    control_write(cs + 40, 0);
    control_write(cs + 42, 0);

    addr_type = rd8(params, 18);
    unsigned priv = rd8(scan_priv_opts_bytes, 6);
    if (index > 31)
        scan_assert(230);
    control_write(cs + 2, 0x800u | index | (priv << 5) |
                  ((addr_type & 1u) << 7));

    for (unsigned i = 0; i < 6; i += 2) {
        unsigned high = rd8(params, i + 1);
        unsigned low = rd8(params, i);
        control_write(cs + 6 + i, (high << 8) | low);
    }

    unsigned rate;
    if (rd8(phy, 57) == 1) {
        control_write(cs + 28, descriptor);
        control_write(cs + 52, descriptor);
        rate = rd8(phy, 66) ? 11 : 9;
    } else {
        control_write(cs + 28, 0);
        uint8_t *base = exchange_base(0x400);
        rate = rd8(phy, 66) ? 10 : 8;
        wr16(base, cs + 52, 0);
    }

    wr8(phy, 58, rate);
    ((void (*)(uint32_t, uint32_t, uint8_t *, uint8_t *))
        TABLE_ENTRY(r_modules_funcs_p, 480))(rate, index, &flag87, &flag88);
    control_write(cs + 24, 0);
    ((void (*)(uint32_t, uint32_t))
        TABLE_ENTRY(r_ip_funcs_p, 1076))(index, rd8(phy, 58));

    rate = rd8(phy, 58);
    unsigned f88 = (unsigned)flag88 << 6;
    unsigned coex = rd8(rwip_coex_cfg, 3);
    unsigned f87 = (unsigned)flag87 << 7;
    if (f87 & ~0x80u)
        scan_assert(66);
    if (f88 & ~0x40u)
        scan_assert(67);
    if (rate & ~31u)
        scan_assert(69);
    control_write(cs, rate | f87 | f88 | 0x20u |
                  ((coex & 1u) << 10) | ((coex & 2u) << 8) |
                  ((coex & 4u) << 6));

    unsigned mode = rd8(phy, 59);
    if ((mode << 2) & ~12u)
        scan_assert(399);
    if (mode & ~3u)
        scan_assert(400);
    control_write(cs + 4, 0x1000u | mode | (mode << 2));

    if (rd8(g_scan_forever, 0)) {
        control_write(cs + 32, 0);
        control_write(cs + 26, 0xbfff);
    } else {
        uint16_t window16 = rd16(phy, 36);
        uint8_t *base = exchange_base(0x400);
        uint32_t window = rd32(phy, 36);
        wr16(base, cs + 32, window16);
        if (window >= 0x4000)
            window = 0x3fff;
        control_write(cs + 26, 0x8000u | window);
    }

    rate = rd8(phy, 58);
    if (rate < 8 || rate > 11) {
        scan_assert(0xca2);
        return;
    }
    const uint8_t *cfg = scan_config(rate - 3);
    if (cfg)
        program_radio(index, cfg, phy);
}

static uint16_t descriptor_read(unsigned offset)
{
    return rd16(exchange_base(0x1400), offset);
}

static void descriptor_write(unsigned offset, uint16_t value)
{
    wr16(exchange_base(0x1400), offset, value);
}

static void program_descriptor(unsigned offset)
{
    uint16_t value = descriptor_read(offset + 2);
    descriptor_write(offset + 2, (value & 0xfff0u) | 3u);
    descriptor_write(offset + 4, 0);

    value = descriptor_read(offset + 2);
    descriptor_write(offset + 2, (value & 0x00ffu) | 0x0c00u);
    value = descriptor_read(offset);
    descriptor_write(offset, value & 0x8000u);
    value = descriptor_read(offset);
    descriptor_write(offset, value & 0x7fffu);

    const uint8_t *cfg = scan_config(6);
    if (!cfg)
        return;

    if ((int32_t)rd32(g_bt_plf_log_level, 0) > 2)
        ets_printf("TX PTI [ACT_SCAN] [EN%d] [%d] \n", rd8(cfg, 4), rd8(cfg, 5));

    unsigned field = (unsigned)rd8(cfg, 5) << 8;
    if (field & 0xf000u)
        scan_assert(831);
    value = descriptor_read(offset + 10);
    descriptor_write(offset + 10, (value & 0xf0ffu) | field);

    field = (unsigned)rd8(cfg, 4) << 12;
    value = descriptor_read(offset + 10);
    descriptor_write(offset + 10, (value & 0xefffu) | field);
}

uint32_t r_lld_scan_start(uint32_t activity, uint32_t params_addr)
{
    if (rd32(lld_scan_env, 0))
        return 12;

    uint8_t *env = scan_alloc(32);
    wr32(lld_scan_env, 0, (uint32_t)(uintptr_t)env);
    if (!env) {
        scan_assert(0xd00);
        return 12;
    }

    uint32_t clock = ((uint32_t (*)(void))
        TABLE_ENTRY(r_ip_funcs_p, 612))();
    unsigned descriptor_offset = 14u * (uint8_t)(9u * activity);
    scan_memset((void *)(uintptr_t)rd32(lld_scan_env, 0), 0, 32);

    const uint8_t *params = (const uint8_t *)(uintptr_t)params_addr;
    unsigned active = 0;
    if (rd8(params, 7) & 1u)
        active = init_phy(env, params, 0, activity);
    if (rd8(params, 7) & 4u)
        active |= init_phy(env, params, 1, activity);

    scan_memcpy(env + 14, params, 6);
    wr8(env, 20, rd8(params, 18));
    uint8_t policy = rd8(params, 19);
    wr8(env, 13, (uint8_t)activity);
    wr8(env, 21, policy);
    wr8(env, 22, rd8(params, 20));
    uint32_t timeout = rd16(params, 22);
    wr32(env, 8, timeout ? (clock + (timeout << 5)) & 0x0fffffffu
                         : UINT32_MAX);

    for (unsigned slot = 0; slot < 2; ++slot) {
        uint8_t *phy = (uint8_t *)(uintptr_t)rd32(env, slot * 4);
        if (phy)
            program_phy(phy, params, env, 0x1400u + descriptor_offset);
    }

    if (active)
        program_descriptor(descriptor_offset);

    wr32((void *)(uintptr_t)0x60031124u, 0, 0x00010001u);
    uint32_t priv = rd16(scan_priv_opts_bytes, 4);
    if (priv & ~0x1ffu)
        scan_assert(0x29ed);
    void *reg = (void *)(uintptr_t)0x60031364u;
    wr32(reg, 0, (rd32(reg, 0) & ~0x1ffu) | priv);

    for (unsigned slot = 0; slot < 2; ++slot) {
        uint8_t *phy = (uint8_t *)(uintptr_t)rd32(env, slot * 4);
        if (!phy)
            continue;

        wr32(phy, 4, clock);
        wr32(phy, 40, clock);
        if (((uint32_t (*)(void *))TABLE_ENTRY(r_ip_funcs_p, 1712))(phy)) {
            scan_assert(0xcf4);
        } else {
            uint32_t window = rd16(phy, 50);
            wr8(phy, 67, 0);
            wr16(phy, 54, 0);
            clock = (clock + 2u * window) & 0x0fffffffu;
        }
    }

    wr8(env, 23, 0);
    uint32_t stamp = ((uint32_t (*)(void))
        TABLE_ENTRY(r_modules_funcs_p, 708))();
    wr32(env, 24, stamp);
    wr32(env, 28, stamp);
    return 0;
}
