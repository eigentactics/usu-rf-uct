/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t lld_init_env[];
extern uint8_t rwip_priority[];
extern uint8_t sch_slice_params[];
extern uint8_t rwip_coex_cfg[];
extern uint8_t g_bt_plf_log_level[];
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint8_t byte;
typedef uint16_t half_alias __attribute__((__may_alias__));
typedef uint32_t word_alias __attribute__((__may_alias__));

#define HALF(p, off) (*(half_alias *)((byte *)(p) + (off)))
#define WORD(p, off) (*(word_alias *)((byte *)(p) + (off)))
#define SLOT(table, off, type) ((type)((table)[(off) / 4u]))

typedef uint32_t (*word_call)(uintptr_t);
typedef uint32_t (*hook_call)(unsigned, byte *, void *);
typedef void *(*alloc_call)(unsigned, unsigned);
typedef void (*assert_call)(unsigned, const char *, unsigned);
typedef byte *(*map_call)(unsigned);
typedef void (*address_call)(byte *, unsigned);
typedef void (*pack_call)(byte *, byte *);
typedef unsigned (*resolve_call)(const byte *, unsigned);
typedef void (*control_call)(unsigned, unsigned);
typedef void (*coex_call)(unsigned, unsigned, byte *, byte *);
typedef const byte *(*pti_call)(unsigned);
typedef unsigned (*insert_call)(void *);

static void copy_bytes(void *dst, const void *src, size_t n)
{
    void *(*volatile call)(void *, const void *, size_t) = memcpy;
    (void)call(dst, src, n);
}

static void clear_bytes(void *dst, size_t n)
{
    void *(*volatile call)(void *, int, size_t) = memset;
    (void)call(dst, 0, n);
}

static void report_assertion(unsigned line)
{
    SLOT(r_plf_funcs_p, 8, assert_call)(0, "lld_init.c", line);
}

static byte *exchange_address(unsigned address)
{
    return SLOT(r_plf_funcs_p, 188, map_call)(address);
}

static uint16_t exchange_read(unsigned base, unsigned offset)
{
    byte *p = exchange_address(base);
    return *(volatile half_alias *)(p + offset);
}

static void exchange_write(unsigned base, unsigned offset, uint16_t value)
{
    byte *p = exchange_address(base);
    *(volatile half_alias *)(p + offset) = value;
}

static uint16_t byte_pair(const byte *p)
{
    return (uint16_t)((unsigned)p[0] | ((unsigned)p[1] << 8));
}

static void load_connection_params(byte *dst, const byte *src)
{
    HALF(dst, 0) = HALF(src, 28);
    HALF(dst, 2) = HALF(src, 30);
    HALF(dst, 4) = HALF(src, 32);
    HALF(dst, 6) = HALF(src, 34);
}

static void write_connection_request(byte *fields, byte *packed,
                                     byte *params, unsigned address)
{
    HALF(fields, 10) = HALF(params, 0);
    HALF(fields, 12) = HALF(params, 4);
    HALF(fields, 14) = HALF(params, 6);
    SLOT(r_ip_funcs_p, 1104, pack_call)(packed, fields);
    copy_bytes(exchange_address(address), packed, 22);
}

static byte *allocate_scan(byte *env, unsigned slot, const byte *params,
                           const byte *input)
{
    byte *scan = SLOT(r_modules_funcs_p, 288, alloc_call)(84, 0);
    WORD(env, slot) = (uintptr_t)scan;
    if (scan == NULL) {
        report_assertion(slot == 0 ? 1788 : 1885);
        return NULL;
    }

    clear_bytes(scan, 84);
    void **ip = r_ip_funcs_p;
    WORD(scan, 32) = (uintptr_t)ip[1112 / 4];
    WORD(scan, 24) = (uintptr_t)ip[1116 / 4];
    scan[22] = rwip_priority[6];
    unsigned window = HALF(params, 26);
    unsigned limit = HALF(sch_slice_params, 4);
    unsigned duration = window * 1250u;
    WORD(scan, 16) = duration < limit ? duration : limit;
    HALF(scan, 20) = 0x6000u | (rwip_priority[7] & 15u);
    unsigned interval = HALF(params, 24);
    HALF(scan, 46) = window;
    WORD(scan, 36) = window;
    HALF(scan, 44) = interval;

    if (slot == 0) {
        scan[60] = 127;
        scan[62] = 1;
        scan[82] = input[19];
    } else {
        scan[48] = 3;
        scan[81] = 1;
        scan[62] = 1;
        scan[60] = 127;
        scan[82] = 10;
    }
    return scan;
}

static int logging_enabled(void)
{
    return (int32_t)WORD(g_bt_plf_log_level, 0) > 2;
}

static void program_rx_pti(unsigned cs, const byte *pti)
{
    static const struct {
        byte offset;
        byte shift;
        uint16_t cs_line;
        uint16_t value_line;
        uint32_t mask;
        uint32_t invalid;
    } fields[] = {
        {  1,  8, 0x299b, 0x299d, 0x00000f00u, 0x0000f000u },
        {  0, 30, 0x294a,      0, 0x40000000u, 0 },
        {  3,  0, 0x29bb, 0x29bd, 0x0000000fu, 0x000000f0u },
        {  2, 29, 0x295a,      0, 0x20000000u, 0 },
        {  7, 12, 0x298b, 0x298d, 0x0000f000u, 0x000f0000u },
        {  8,  4, 0x29ab, 0x29ad, 0x000000f0u, 0x00000f00u },
        {  9, 16, 0x297b, 0x297d, 0x000f0000u, 0x00f00000u },
        { 10, 20, 0x296a, 0x296c, 0x1ff00000u, 0xe0000000u },
        {  6, 31, 0x293a,      0, 0x80000000u, 0 }
    };
    uintptr_t reg_address = 0x6003132cu + 4u * cs;
    volatile word_alias *reg = (volatile word_alias *)reg_address;

    for (unsigned i = 0; i < sizeof(fields) / sizeof(fields[0]); ++i) {
        unsigned off = fields[i].offset;
        uint32_t value = off == 10 ? HALF(pti, 10) : pti[off];
        if (cs > 11)
            report_assertion(fields[i].cs_line);
        value <<= fields[i].shift;
        if (value & fields[i].invalid)
            report_assertion(fields[i].value_line);
        *reg = (*reg & ~fields[i].mask) | value;
    }

    if (logging_enabled()) {
        int (*volatile print)(const char *, ...) = ets_printf;
        print("PTI CNTL CS[%d] REG[%08x] TYPE[INITIATOR] RXEN[%d] RX[%d] IFSEN[%d] IFS[%d] PRTEN[%d] TIME[%d] DIFS[%d] DRX[%d] DTX[%d]\n",
              cs, (uint32_t)reg_address, pti[2], pti[3], pti[0],
              pti[1], pti[6], HALF(pti, 10), pti[7], pti[8], pti[9]);
    }
}

static void program_scan(byte *env, byte *scan, const byte *input,
                         uint16_t tx_address, uint16_t resolving_address,
                         unsigned resolve_enabled, unsigned address_flag,
                         byte *rx_coex, byte *tx_coex)
{
    unsigned cs = scan[82];
    unsigned mode = (byte)(input[17] + 14u);
    unsigned offset = cs * 90u;

    SLOT(r_ip_funcs_p, 1168, control_call)(cs, mode);
    exchange_write(0x400, offset + 34, HALF(env, 12));
    exchange_write(0x400, offset + 56, HALF(env, 22));
    exchange_write(0x400, offset + 60, HALF(env, 32));
    exchange_write(0x400, offset + 28, tx_address);
    exchange_write(0x400, offset + 52, tx_address);

    SLOT(r_modules_funcs_p, 480, coex_call)(mode, cs, rx_coex, tx_coex);
    unsigned cfg = rwip_coex_cfg[4];
    unsigned rx = (unsigned)*rx_coex << 8;
    unsigned tx = (unsigned)*tx_coex << 7;
    if (rx & ~0x100u)
        report_assertion(65);
    if (tx & ~0x80u)
        report_assertion(66);

    exchange_write(0x400, offset,
                   (uint16_t)(mode | rx | tx | ((cfg & 1u) << 10) |
                              ((cfg & 2u) << 8) | ((cfg & 4u) << 3)));
    exchange_write(0x400, offset + 12, 0xbed6);
    exchange_write(0x400, offset + 14, 0x8e89);
    exchange_write(0x400, offset + 16, 0x5555);
    exchange_write(0x400, offset + 18, 0x0055);
    exchange_write(0x400, offset + 70, 0);
    exchange_write(0x400, offset + 20,
                   (uint16_t)(((unsigned)input[22] << 8) |
                              ((unsigned)input[60] << 6) | address_flag |
                              ((unsigned)env[74] << 1) | resolve_enabled));

    if (env[74] != 0)
        exchange_write(0x400, offset + 44, resolving_address);
    if (input[22] == 0 && env[74] == 0) {
        for (unsigned i = 0; i < 6; i += 2)
            exchange_write(0x400, offset + 44 + i, byte_pair(input + 6 + i));
        exchange_write(0x400, offset + 50, input[21] & 1u);
    }

    exchange_write(0x400, offset + 22, 0x8027);
    exchange_write(0x400, offset + 40, 0);
    exchange_write(0x400, offset + 42, 0);

    unsigned own_address_type = (input[20] & 1u) << 7;
    if (cs > 31)
        report_assertion(230);
    exchange_write(0x400, offset + 2,
                   (uint16_t)(0x0800u | own_address_type | cs));

    for (unsigned i = 0; i < 6; i += 2)
        exchange_write(0x400, offset + 6 + i, byte_pair(input + i));

    unsigned rate = scan[48];
    if (rate > 3)
        report_assertion(399);
    if (rate > 3)
        report_assertion(400);
    exchange_write(0x400, offset + 4,
                   (uint16_t)(0x2000u | (rate << 2) | rate));
    exchange_write(0x400, offset + 32, HALF(scan, 36));
    uint16_t window = (uint16_t)WORD(scan, 36);
    if (window & 0x8000u)
        report_assertion(1195);
    exchange_write(0x400, offset + 26, (uint16_t)(0x8000u | window));

    const byte *pti = SLOT(r_modules_funcs_p, 416, pti_call)(input[17] + 9u);
    if (pti != NULL)
        program_rx_pti(cs, pti);
}

static void program_tx_descriptor(unsigned offset, const byte *input)
{
    uint16_t value = exchange_read(0x1400, offset + 2);
    exchange_write(0x1400, offset + 2, (uint16_t)((value & 0xfff0u) | 5u));
    exchange_write(0x1400, offset + 4, 0x7400);

    value = exchange_read(0x1400, offset + 2);
    exchange_write(0x1400, offset + 2, (uint16_t)((value & 0xffu) | 0x2200u));

    value = exchange_read(0x1400, offset);
    exchange_write(0x1400, offset, value & 0x8000u);
    exchange_write(0x1400, offset + 2,
                   (uint16_t)(0x2225u | ((input[21] & 1u) << 7)));

    value = exchange_read(0x1400, offset);
    exchange_write(0x1400, offset, value & 0x7fffu);

    const byte *pti = SLOT(r_modules_funcs_p, 416, pti_call)(input[17] + 9u);
    if (pti == NULL)
        return;

    if (logging_enabled()) {
        int (*volatile print)(const char *, ...) = ets_printf;
        print("TX PTI [Initiator] [EN%d] [%d] \n", pti[4], pti[5]);
    }
    unsigned tx_pti = (unsigned)pti[5] << 8;
    if (tx_pti & 0xf000u)
        report_assertion(831);

    value = exchange_read(0x1400, offset + 10);
    exchange_write(0x1400, offset + 10,
                   (uint16_t)((value & 0xf0ffu) | tx_pti));
    unsigned tx_enable = (unsigned)pti[4] << 12;
    value = exchange_read(0x1400, offset + 10);
    exchange_write(0x1400, offset + 10,
                   (uint16_t)((value & 0xefffu) | tx_enable));
}

uint32_t r_lld_init_start(void *arg)
{
    byte *input = arg;
    byte status = 12;
    unsigned initial_cs = input[19];

    uint32_t time = SLOT(r_ip_funcs_p, 612, word_call)((uintptr_t)arg);
    uint32_t random = SLOT(r_osi_funcs_p, 136, word_call)(time);
    if (SLOT(r_ip_funcs_p, 2104, hook_call)(1, &status, arg) != 0)
        return status;

    if (WORD(lld_init_env, 0) == 0) {
        byte *env = SLOT(r_modules_funcs_p, 288, alloc_call)(92, 0);
        WORD(lld_init_env, 0) = (uintptr_t)env;
        if (env == NULL) {
            report_assertion(2116);
        } else {
            _Alignas(4) byte fields[24];
            _Alignas(4) byte packed[24];

            clear_bytes(env, 92);
            env[44] = input[19];
            env[50] = input[20];
            env[51] = input[21];
            env[79] = input[22];

            copy_bytes(env + 62, input, 6);
            copy_bytes(env + 68, input + 6, 6);
            copy_bytes(env + 45, input + 12, 5);
            SLOT(r_ip_funcs_p, 544, address_call)(env + 52, input[19]);

            random &= 0xffffffu;
            HALF(env, 56) = (uint16_t)random;
            env[58] = (byte)(random >> 16);
            env[59] = 2;
            unsigned hop = random % 12u + 5u;
            env[60] = (byte)hop;
            unsigned sca = ((byte *)p_lld_env)[214];
            env[61] = (byte)sca;

            copy_bytes(fields, env + 52, 4);
            copy_bytes(fields + 4, env + 56, 3);
            fields[7] = 2;
            HALF(fields, 8) = 0;
            copy_bytes(fields + 16, input + 12, 5);
            fields[21] = (byte)(hop | (sca << 5));

            uint16_t common[4];
            for (unsigned i = 0; i < 4; ++i)
                common[i] = HALF(input, 28 + 2 * i);
            for (unsigned phy = 0; phy < 3; ++phy) {
                byte *params = env + 12 + 10 * phy;
                for (unsigned i = 0; i < 4; ++i)
                    HALF(params, 2 * i) = common[i];
                params[8] = 0;
            }

            unsigned index = input[18] & 1u;
            if (index != 0) {
                if (allocate_scan(env, 0, input, input) != NULL) {
                    load_connection_params(env + 12, input);
                    env[20] = 0;
                    env[43] |= 1;
                } else {
                    index = 0;
                }
            }
            write_connection_request(fields, packed, env + 12, 0x7400);

            if (input[18] & 2u) {
                load_connection_params(env + 22, input + 12 * index);
                env[30] = (byte)index;
                ++index;
            }
            write_connection_request(fields, packed, env + 22, 0x7422);

            if (input[18] & 4u) {
                const byte *params = input + 12 * index;
                if (allocate_scan(env, 4, params, input) != NULL) {
                    load_connection_params(env + 32, params);
                    env[40] = (byte)index;
                    env[43] |= 2;
                }
            }
            write_connection_request(fields, packed, env + 32, 0x7444);

            env[42] = input[17];
            unsigned resolve_enabled = 0;
            uint16_t resolving_address = 0;
            if ((input[20] & 2u) || input[60] != 0) {
                if (input[22] != 0) {
                    resolve_enabled = 1;
                } else {
                    unsigned entry = SLOT(r_ip_funcs_p, 608, resolve_call)
                        (input + 6, input[21]);
                    if (entry <= 9) {
                        resolving_address = (uint16_t)(0xc60u + 52u * entry);
                        resolve_enabled = 1;
                    }
                }
            }

            unsigned tx_offset = 14u * (byte)(9u * initial_cs);
            unsigned address_flag = ((unsigned)input[20] << 1) & 4u;
            env[74] = resolving_address != 0;
            for (unsigned slot = 0; slot < 8; slot += 4) {
                byte rx_coex = 0, tx_coex = 0;
                byte *scan = (byte *)(uintptr_t)WORD(env, slot);
                if (scan != NULL)
                    program_scan(env, scan, input, (uint16_t)(0x1400u + tx_offset),
                                 resolving_address, resolve_enabled, address_flag,
                                 &rx_coex, &tx_coex);
            }
            program_tx_descriptor(tx_offset, input);

            WORD(env, 8) = 0;
            for (unsigned slot = 0; slot < 8; slot += 4) {
                byte *scan = (byte *)(uintptr_t)WORD(env, slot);
                if (scan == NULL)
                    continue;

                WORD(scan, 4) = time;
                WORD(scan, 40) = time;
                if (SLOT(r_ip_funcs_p, 1712, insert_call)(scan) != 0) {
                    report_assertion(2106);
                } else {
                    unsigned window = HALF(scan, 46);
                    scan[80] = 0;
                    time = (time + 2u * window) & 0x0fffffffu;
                }
                status = 0;
            }
        }
    }

    (void)SLOT(r_ip_funcs_p, 2104, hook_call)(0, &status, arg);
    return status;
}
