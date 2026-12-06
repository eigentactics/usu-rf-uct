/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern void *p_lld_env;
extern uint8_t rwip_priority[];
extern uint8_t rwip_coex_cfg[];
extern uint8_t rwip_rf[];
extern uint8_t rwip_prog_delay[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

/* Keep the original external memset call, even with builtins enabled. */
extern void *per_adv_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef void * __attribute__((__may_alias__)) alias_ptr;

#define B(p) (*(volatile uint8_t *)(p))
#define H(p) (*(volatile alias_u16 *)(p))
#define W(p) (*(volatile alias_u32 *)(p))
#define P(p) (*(volatile alias_ptr *)(p))
#define FN(table, byte_offset, type) ((type)((table)[(byte_offset) / 4u]))

static void per_adv_assert(uint32_t line)
{
    FN(r_plf_funcs_p, 8, void (*)(uint32_t, const char *, uint32_t))
        (0, "lld_per_adv.c", line);
}

static void per_adv_cs_write(uint32_t offset, uint16_t value)
{
    uintptr_t base = FN(r_plf_funcs_p, 188, uintptr_t (*)(uint32_t))(1024);
    H(base + offset) = value;
}

static void per_adv_write_pti(uint32_t activity, const uint8_t *cfg)
{
    static const struct {
        uint8_t offset;
        uint8_t shift;
        uint16_t index_line;
        uint16_t value_line;
        uint32_t keep_mask;
        uint32_t invalid_mask;
    } fields[] = {
        {  1,  8, 0x299b, 0x299d, 0xfffff0ffu, 0x0000f000u },
        {  0, 30, 0x294a,      0, 0xbfffffffu, 0 },
        {  3,  0, 0x29bb, 0x29bd, 0xfffffff0u, 0xfffffff0u },
        {  2, 29, 0x295a,      0, 0xdfffffffu, 0 },
        {  7, 12, 0x298b, 0x298d, 0xffff0fffu, 0x000f0000u },
        {  8,  4, 0x29ab, 0x29ad, 0xffffff0fu, 0xffffff0fu },
        {  9, 16, 0x297b, 0x297d, 0xfff0ffffu, 0x00f00000u },
        { 10, 20, 0x296a, 0x296c, 0xe00fffffu, 0xe0000000u },
        {  6, 31, 0x293a,      0, 0x7fffffffu, 0 }
    };
    uintptr_t reg = (uintptr_t)(0x6003132cu + 4u * activity);

    for (size_t i = 0; i < sizeof fields / sizeof fields[0]; ++i) {
        uint32_t v;
        if (fields[i].offset == 10)
            v = H(cfg + 10);
        else
            v = B(cfg + fields[i].offset);

        if (activity > 11)
            per_adv_assert(fields[i].index_line);

        v <<= fields[i].shift;
        if (v & fields[i].invalid_mask)
            per_adv_assert(fields[i].value_line);

        W(reg) = (W(reg) & fields[i].keep_mask) | v;
    }

    if ((int32_t)W(g_bt_plf_log_level) > 2) {
        int dtx = B(cfg + 9);
        int prten = B(cfg + 6);
        int ifs = B(cfg + 1);
        int ifsen = B(cfg + 0);
        int rx = B(cfg + 3);
        int rxen = B(cfg + 2);
        int drx = B(cfg + 8);
        int difs = B(cfg + 7);
        int time = H(cfg + 10);

        ets_printf("PTI CNTL CS[%d] REG[%08x] TYPE[PER_ADV] RXEN[%d] RX[%d] IFSEN[%d] IFS[%d] PRTEN[%d] TIME[%d] DIFS[%d] DRX[%d] DTX[%d]\n", activity, (uint32_t)reg, rxen, rx, ifsen, ifs,
                   prten, time, difs, drx, dtx);
    }
}

uint32_t r_lld_per_adv_start(uint32_t activity, uint32_t config)
{
    typedef uint32_t (*start_hook_t)(uint32_t, uint8_t *, uint32_t, uint32_t);

    uint8_t locals[3];
    locals[0] = 12;
    if (FN(r_ip_funcs_p, 2124, start_hook_t)(1, locals, activity, config))
        return locals[0];

    uint8_t *slot = lld_per_adv_env + 4u * activity;
    if (W(slot) == 0) {
        uint8_t *env =
            FN(r_modules_funcs_p, 288, uint8_t *(*)(uint32_t, uint32_t))(96, 0);
        W(slot) = (uint32_t)(uintptr_t)env;

        if (env == NULL) {
            per_adv_assert(1443);
        } else {
            uint8_t *params = (uint8_t *)(uintptr_t)config;

            locals[1] = 0;
            locals[2] = 0;
            per_adv_memset(env, 0, 96);

            void **ip = r_ip_funcs_p;
            P(env + 32) = ip[736 / 4];
            void *cancel_cb = ip[740 / 4];
            B(env + 82) = (uint8_t)activity;
            P(env + 24) = cancel_cb;
            B(env + 22) = B(rwip_priority + 18);
            H(env + 72) = H(params + 2);
            W(env + 64) = (uint32_t)H(params) << 2;
            H(env + 58) = 10;
            B(env + 84) = B(params + 10);
            B(env + 86) = B(params + 11);

            uint32_t phy = B(params + 12);
            if (phy <= 2 || B((uint8_t *)p_lld_env + 218) == 0)
                --phy;
            B(env + 85) = (uint8_t)phy;

            uint16_t param6 = H(params + 6);
            uint8_t *lld = (uint8_t *)p_lld_env;
            H(env + 80) = param6;
            uint16_t param4 = H(params + 4);
            B(env + 47) = 0;
            B(env + 48) = 0;
            H(env + 78) = param4;
            B(env + 49) = 0;
            B(env + 50) = 0;
            B(env + 51) = 0;

            unsigned channel_count = B(lld + 256);
            for (unsigned i = 0; i < channel_count; ++i) {
                unsigned channel = B(lld + 219 + i);
                uint8_t *map_byte = env + 47 + (channel >> 3);
                B(map_byte) = (uint8_t)(B(map_byte) | (1u << (channel & 7u)));
            }

            FN(ip, 708, void (*)(uint32_t))(activity);
            FN(r_modules_funcs_p, 480,
               void (*)(uint32_t, uint32_t, uint8_t *, uint8_t *))
                (6, activity, &locals[1], &locals[2]);

            uint32_t rx = (uint32_t)B(&locals[1]) << 7;
            uint32_t coex = B(rwip_coex_cfg + 2);
            uint32_t tx = (uint32_t)B(&locals[2]) << 6;
            if (rx & ~0x80u)
                per_adv_assert(66);
            if (tx & ~0x40u)
                per_adv_assert(67);

            uint32_t cs = 90u * activity;
            per_adv_cs_write(cs, (uint16_t)(rx | tx | 6u |
                             ((coex & 1u) << 10) |
                             ((coex & 2u) << 8) |
                             ((coex & 4u) << 6)));

            const uint8_t *pti =
                FN(r_modules_funcs_p, 416, const uint8_t *(*)(uint32_t))(4);
            if (pti != NULL)
                per_adv_write_pti(activity, pti);

            per_adv_cs_write(cs + 22, 0xc027);
            int32_t power = (int8_t)B(env + 86);
            if (power != 127) {
                void (*set_power)(uint32_t, uint32_t) =
                    FN(r_modules_funcs_p, 508, void (*)(uint32_t, uint32_t));
                uint32_t code =
                    ((uint32_t (*)(int32_t, uint32_t))P(rwip_rf + 24))(power, 0);
                set_power(activity, code);
            }

            per_adv_cs_write(cs + 24, 0);
            FN(r_ip_funcs_p, 772, void (*)(uint32_t, uint32_t))(activity, 6);

            uint16_t word = (uint16_t)((uint32_t)B(env + 48) << 8);
            word |= B(env + 47);
            per_adv_cs_write(cs + 34, word);

            word = (uint16_t)((uint32_t)B(env + 50) << 8);
            word |= B(env + 49);
            per_adv_cs_write(cs + 36, word);
            per_adv_cs_write(cs + 38, B(env + 51));

            FN(r_ip_funcs_p, 544, void (*)(uint8_t *, uint32_t))(env + 40, activity);
            uint32_t crc = FN(r_osi_funcs_p, 136, uint32_t (*)(void))();
            H(env + 44) = (uint16_t)crc;
            B(env + 46) = (uint8_t)(crc >> 16);

            per_adv_cs_write(cs + 12, H(env + 40));
            per_adv_cs_write(cs + 14, H(env + 42));
            per_adv_cs_write(cs + 16, H(env + 44));
            per_adv_cs_write(cs + 18, B(env + 46));
            per_adv_cs_write(cs + 40, 0);

            uint32_t duration = W(env + 68);
            per_adv_cs_write(cs + 42, 0);
            per_adv_cs_write(cs + 32, (uint16_t)(duration / 625u + 1u));

            phy = B(env + 85);
            if (phy & ~3u) {
                per_adv_assert(398);
                per_adv_assert(399);
                per_adv_assert(400);
            }
            per_adv_cs_write(cs + 4, (uint16_t)((phy << 4) | (phy << 2) | phy));

            uint32_t addr_type = (B(params + 10) & 1u) << 7;
            if (activity & ~31u)
                per_adv_assert(230);
            per_adv_cs_write(cs + 2, (uint16_t)(0x800u | addr_type | activity));

            const uint32_t clock_mask = 0x0fffffffu;
            uint32_t clock = FN(r_ip_funcs_p, 612, uint32_t (*)(void))();
            uint32_t delay = B(rwip_prog_delay);
            uint32_t interval = W(env + 64);
            uint32_t tick = (clock + delay + 1u) & clock_mask;
            if (interval == 0)
                per_adv_assert(148);

            uint32_t offset = 2u * H(params + 8);
            W(env + 8) = 0;
            /* RV32 REMU returns the dividend when the divisor is zero. */
            uint32_t remainder = interval ? tick % interval : tick;
            W(env + 4) = (tick + interval + offset - remainder) & clock_mask;

            uint32_t priority_step = B(rwip_priority + 19);
            H(env + 20) = (uint16_t)(0x2000u | (priority_step & 15u));

            for (unsigned attempts = 15; ; ) {
                if (FN(r_ip_funcs_p, 1712, uint32_t (*)(uint8_t *))(env) == 0) {
                    B(env + 83) = 0;
                    break;
                }

                uint32_t priority = B(env + 22);
                uint32_t step = W(env + 64);
                B(env + 22) = (uint8_t)(priority + priority_step);
                W(env + 4) = (W(env + 4) + step) & clock_mask;

                if (--attempts == 0) {
                    per_adv_assert(1433);
                    break;
                }
            }

            FN(r_ip_funcs_p, 720, void (*)(uint8_t *))(env);
            locals[0] = 0;
        }
    }

    FN(r_ip_funcs_p, 2124, start_hook_t)(0, locals, activity, config);
    return locals[0];
}
