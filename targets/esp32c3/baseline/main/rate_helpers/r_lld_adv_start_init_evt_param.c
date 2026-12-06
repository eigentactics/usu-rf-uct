/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern uint8_t lld_adv_env[];
extern uint8_t rwip_priority[];
extern uint8_t one_bits[];
extern uint8_t g_bt_plf_log_level[];
extern void *p_lld_env;
extern void *sdk_cfg_priv_opts;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint16_t halfword __attribute__((__may_alias__));
typedef uint32_t word __attribute__((__may_alias__));

static uint8_t read8(const void *base, unsigned off)
{
    return *(const volatile uint8_t *)((uintptr_t)base + off);
}

static uint16_t read16(const void *base, unsigned off)
{
    return *(const volatile halfword *)((uintptr_t)base + off);
}

static uint32_t read32(const void *base, unsigned off)
{
    return *(const volatile word *)((uintptr_t)base + off);
}

static void write8(void *base, unsigned off, uint8_t value)
{
    *(volatile uint8_t *)((uintptr_t)base + off) = value;
}

static void write16(void *base, unsigned off, uint16_t value)
{
    *(volatile halfword *)((uintptr_t)base + off) = value;
}

static void write32(void *base, unsigned off, uint32_t value)
{
    *(volatile word *)((uintptr_t)base + off) = value;
}

typedef uint32_t (*start_hook_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*report_fn)(uint32_t, const char *, uint32_t);
typedef void (*report_value_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*set_data_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint8_t *(*map_fn)(uint32_t);

static void copy_address(void *dst, const void *src)
{
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(dst, src, 6);
}

static uint8_t *map_exchange(uint32_t address)
{
    return ((map_fn)r_plf_funcs_p[188 / 4])(address);
}

static uint16_t desc_read(unsigned off)
{
    return read16(map_exchange(0x1400), off);
}

static void desc_write(unsigned off, uint16_t value)
{
    write16(map_exchange(0x1400), off, value);
}

static void desc_update(unsigned off, uint16_t mask, uint16_t bits)
{
    uint16_t old = desc_read(off);
    desc_write(off, (old & mask) | bits);
}

/* Retail prints .LC5 for the advertising descriptor (+0x394..+0x39c) and the
 * "[LDC ADV]" text of r_lld_adv_adv_data_set's .LC3 for the scan response (+0x698..+0x6a0). */
static void set_descriptor_pti(unsigned desc, const char *fmt)
{
    const uint8_t *cfg =
        ((const uint8_t *(*)(uint32_t))r_modules_funcs_p[416 / 4])(2);

    if (cfg == NULL)
        return;

    if ((int32_t)read32(g_bt_plf_log_level, 0) > 2) {
        unsigned pti = read8(cfg, 5);
        unsigned enabled = read8(cfg, 4);
        ets_printf(fmt, enabled, pti);
    }

    unsigned pti = (unsigned)read8(cfg, 5) << 8;
    if (pti & 0xf000u)
        ((report_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", 831);

    desc_update(desc + 10, 0xf0ff, pti);
    unsigned enabled = (unsigned)read8(cfg, 4) << 12;
    desc_update(desc + 10, 0xefff, enabled);
}

static uint8_t phy_index(uint8_t phy)
{
    if (phy <= 2 || read8(p_lld_env, 218) == 0)
        return (uint8_t)(phy - 1);
    return phy;
}

uint32_t r_lld_adv_start_init_evt_param(uint32_t activity, uint32_t params)
{
    const uint8_t *p = (const uint8_t *)(uintptr_t)params;
    uint8_t *env = (uint8_t *)(uintptr_t)
        read32(lld_adv_env, activity << 2);
    uint32_t result =
        ((start_hook_fn)r_ip_funcs_p[2064 / 4])(1, activity, params);

    if (result != 0)
        return result;

    void **ip = r_ip_funcs_p;
    uint32_t primary_start = (uint32_t)(uintptr_t)ip[420 / 4];
    uint32_t primary_cancel = (uint32_t)(uintptr_t)ip[424 / 4];
    write8(env, 135, activity);
    write32(env, 32, primary_start);
    write32(env, 24, primary_cancel);
    uint8_t priority = read8(rwip_priority, 12);
    uint8_t priority_flags = read8(rwip_priority, 13);
    write32(env, 28, 0);
    write8(env, 22, priority);
    write16(env, 20, 0x6000u | (priority_flags & 15u));

    uint32_t interval = read32(p, 12);
    write32(env, 8, 0);
    write32(env, 100, interval);
    write16(env, 116, read16(p, 24));
    write8(env, 138, read8(p, 38));
    copy_address(env + 44, p + 6);

    write8(env, 139, read8(p, 30));
    write8(env, 140, read8(p, 31));
    write8(env, 141, read8(p, 33));
    write8(env, 143, read8(p, 35));
    write8(env, 142, phy_index(read8(p, 34)));
    write8(env, 144, phy_index(read8(p, 36)));

    unsigned channels = read8(p, 29);
    unsigned high_count = read8(one_bits, channels >> 4);
    unsigned low_count = read8(one_bits, channels & 15u);
    write8(env, 147, high_count + low_count);

    uint32_t random = ((uint32_t (*)(void))r_osi_funcs_p[136 / 4])();
    write16(env, 118, (read16(env, 118) & 0xf000u) | (random & 0xfffu));
    unsigned sid = read8(p, 37);
    if (sid & 0xf0u)
        ((report_value_fn)r_plf_funcs_p[12 / 4])(0xf000, sid, "lld_adv.c", 3170);

    uint16_t did = read16(env, 118);
    sid = read8(p, 37);
    void **plf = r_plf_funcs_p;
    write16(env, 118, (did & 0xfffu) | (sid << 12));
    write16(env, 120, read8(p, 28));
    write8(env, 136, 0xff);
    write16(env, 130, read16(p, 20));
    write16(env, 126, read16(p, 16));
    write16(env, 132, read16(p, 22));
    write16(env, 128, read16(p, 18));

    uint16_t props = read16(env, 116);
    if ((props & 0x10u) == 0) {
        const uint8_t *cfg = ((const uint8_t *(*)(void))plf[240 / 4])();
        if (read8(cfg, 24) == 0)
            ((report_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", 3184);

        uint8_t aux = read8(env, 143);
        uint8_t id = read8(env, 135);
        write8(env, 149, aux != 0);
        ((void (*)(uint32_t))r_ip_funcs_p[428 / 4])(id);

        if (read8(env, 149) != 0) {
            ip = r_ip_funcs_p;
            uint32_t aux_start = (uint32_t)(uintptr_t)ip[392 / 4];
            uint32_t aux_cancel = (uint32_t)(uintptr_t)ip[396 / 4];
            write32(env, 80, 0);
            write32(env, 84, aux_start);
            write32(env, 76, aux_cancel);
            priority = read8(rwip_priority, 16);
            write32(env, 60, 0);
            write8(env, 74, priority);
            write32(env, 68, read32(env, 16));
            write16(env, 72, 0x6000u | (read8(rwip_priority, 17) & 15u));
        }
    } else {
        unsigned index = (uint8_t)(9u * read8(env, 135));
        unsigned next_index = (uint8_t)(index + 1u);
        unsigned mode = 0;
        unsigned channel_time = 1838;
        int supported = 1;

        switch ((uint16_t)(props - 16u)) {
        case 0:
            mode = 2;
            channel_time = 1458;
            break;
        case 2:
            mode = 6;
            break;
        case 3:
            break;
        case 5:
        case 13:
            mode = 1;
            break;
        default:
            supported = 0;
            ((report_fn)plf[8 / 4])(0, "lld_adv.c", 3241);
            break;
        }

        if (supported) {
            unsigned count = read8(env, 147);
            unsigned adjustment = read16(&sdk_cfg_priv_opts, 50);
            write32(env, 16, count * channel_time + adjustment - 300u);
        }

        unsigned peer_type = 0;
        if (mode == 1)
            peer_type = read8(p, 31) & 1u;
        unsigned own_type = read8(p, 30) & 1u;
        unsigned adv_desc = 14u * index;
        unsigned rsp_desc = 14u * next_index;
        desc_write(adv_desc + 2,
                   0x620u | (own_type << 6) | (peer_type << 7) | mode);

        if (read16(env, 116) & 4u) {
            unsigned addr = 0x2000u + 75u * read8(env, 135);
            copy_address(map_exchange(addr), p + 6);
            ((set_data_fn)r_ip_funcs_p[380 / 4])(activity, 6, addr, 0, 0);
        } else {
            uint16_t len = read16(p, 20);
            if (len != 0) {
                uint16_t addr = read16(p, 16);
                ((set_data_fn)r_ip_funcs_p[380 / 4])(
                    activity, (uint8_t)len, addr, 0, 0);
            } else {
                desc_write(adv_desc + 4, 0);
                set_descriptor_pti(adv_desc, "TX PTI [LDC] [EN%d] [%d] \n");
            }
        }

        own_type = read8(p, 30) & 1u;
        desc_write(rsp_desc + 2, 4u | (own_type << 6));

        if ((read16(env, 116) & 4u) == 0) {
            uint16_t len = read16(p, 22);
            if (len != 0) {
                uint16_t addr = read16(p, 18);
                ((set_data_fn)r_ip_funcs_p[472 / 4])(
                    activity, (uint8_t)len, addr, 0, 0);
            } else {
                desc_update(rsp_desc + 2, 0x00ff, 0x0600);
                desc_write(rsp_desc + 4, 0);
                desc_update(rsp_desc, 0x8000, 0x1400u + adv_desc);
                set_descriptor_pti(rsp_desc, "TX PTI [LDC ADV] [EN%d] [%d] \n");
            }
        }

        if ((read16(env, 116) & 6u) == 2u) {
            desc_update(adv_desc, 0x8000, 0x1400u + rsp_desc);
            desc_update(rsp_desc, 0x7fff, 0);
        } else {
            desc_update(adv_desc, 0x8000, 0);
        }
        desc_update(adv_desc, 0x7fff, 0);
    }

    return ((start_hook_fn)r_ip_funcs_p[2064 / 4])(0, activity, params);
}
