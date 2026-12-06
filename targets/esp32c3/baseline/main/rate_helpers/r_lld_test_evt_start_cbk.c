/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_test_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
typedef volatile uint16_t *(*map_reg_fn)(uint32_t);
typedef void (*set_channel_fn)(uint32_t, uint32_t);
typedef void (*get_flags_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef uint32_t (*start_fn)(void *);

#define TABLE(symbol) (*(void **volatile *)&(symbol))
#define SLOT(table, offset) (((void *volatile *)(table))[(offset) / 4u])

struct start_params {
    void *entry;          /* 0x00 */
    uint32_t context_04;  /* 0x04 */
    uint32_t zero_08;     /* 0x08 */
    uint32_t context_10;  /* 0x0c */
    uint32_t zero_10;     /* 0x10 */
    uint8_t context_16;   /* 0x14 */
    uint8_t zero_15;      /* 0x15 */
    uint16_t value_16;    /* 0x16 */
    uint16_t zero_18;     /* 0x18 */
    uint8_t zero_1a;      /* 0x1a */
    uint8_t zero_1b;      /* 0x1b: untouched */
    uint8_t zero_1c;      /* 0x1c */
};

static uint32_t load_word(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

uint32_t r_lld_test_evt_start_cbk(void *arg)
{
    uint8_t *ctx = arg;
    void **plf;
    void **ip;
    volatile uint16_t *reg;
    uint32_t channel, bits, value, result;
    void *entry;
    struct {
        uint8_t unused[3];
        uint8_t flag7;
        struct start_params params;
    } local;
    static const char file[] = "lld_test.c";

    if (load_word(lld_test_env) != (uintptr_t)arg)
        ((assert_fn)SLOT(TABLE(r_plf_funcs_p), 8))(0, file, 387);

    plf = TABLE(r_plf_funcs_p);
    if (ctx == 0)
        return ((assert_fn)SLOT(plf, 8))(0, file, 431);

    reg = ((map_reg_fn)SLOT(plf, 188))(1024);
    ip = TABLE(r_ip_funcs_p);
    channel = *reg & 31u;
    ((set_channel_fn)SLOT(ip, 532))(0, channel);

    ((get_flags_fn)SLOT(TABLE(r_modules_funcs_p), 480))(
        channel, 0, &local.flag7, (uint8_t *)&local.params);

    bits = (uint32_t)local.flag7 << 7;
    if ((bits & ~128u) != 0)
        ((assert_fn)SLOT(TABLE(r_plf_funcs_p), 8))(0, file, 130);

    reg = ((map_reg_fn)SLOT(TABLE(r_plf_funcs_p), 188))(1024);
    value = *reg;
    reg = ((map_reg_fn)SLOT(TABLE(r_plf_funcs_p), 188))(1024);
    *reg = (uint16_t)((value & ~128u) | bits);

    bits = (uint32_t)*(uint8_t *)&local.params << 6;
    if ((bits & ~64u) != 0)
        ((assert_fn)SLOT(TABLE(r_plf_funcs_p), 8))(0, file, 142);

    reg = ((map_reg_fn)SLOT(TABLE(r_plf_funcs_p), 188))(1024);
    plf = TABLE(r_plf_funcs_p);
    value = *reg;
    reg = ((map_reg_fn)SLOT(plf, 188))(1024);
    ip = TABLE(r_ip_funcs_p);
    entry = SLOT(ip, 516);
    *reg = (uint16_t)((value & ~64u) | bits);

    local.params.entry = entry;
    local.params.context_04 = load_word(ctx + 4);
    local.params.zero_15 = 0;
    local.params.zero_18 = 0;
    local.params.context_10 = load_word(ctx + 16);
    local.params.zero_08 = 0;
    local.params.zero_10 = 0;
    local.params.context_16 = ctx[22];
    local.params.zero_1c = 0;
    local.params.zero_1a = 0;
    local.params.value_16 = 0x0f00;

    result = ((start_fn)SLOT(ip, 1736))(&local.params);
    ctx[42] = 1;
    return result;
}
