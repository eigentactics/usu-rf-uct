/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void *bt_rf_coex_cfg_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*module_cb_t)(uint32_t);
typedef uint32_t (*diagnostic_cb_t)(uint32_t, const char *, uint32_t);

static uint16_t load_u16(const volatile uint8_t *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint32_t load_u32(const volatile uint8_t *p)
{
    return *(const volatile alias_u32 *)p;
}

static const volatile uint8_t *pti_config(void)
{
    const volatile uint8_t *base = bt_rf_coex_cfg_p;
    return (const volatile uint8_t *)(uintptr_t)load_u32(base + 48);
}

static uint32_t diagnostic(uint32_t line)
{
    /* The object refers to .LC0, whose contents were not supplied. */
    return ((diagnostic_cb_t)r_plf_funcs_p[2])(0, "lld_con.c", line);
}

uint32_t r_lld_conn_dynamic_pti_process_hack(uint32_t link_id)
{
    const volatile uint8_t *env = (const volatile uint8_t *)(uintptr_t)
        load_u32(lld_con_env + (link_id << 2));
    if (env == 0)
        return link_id;

    uint32_t result = ((module_cb_t)r_modules_funcs_p[97])(link_id);
    if (result == 0)
        return 0;

    const int out_of_range = link_id > 11;
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)
        (UINT32_C(0x6003132c) + (link_id << 2));

    if (env[70] == 0) {
        const volatile uint8_t *cfg = pti_config();
        uint32_t current = load_u16(env + 124);
        if (cfg[4] < current) {
            uint32_t limit = 0;
            uint32_t interval_limit = (uint32_t)cfg[6] << 1;
            uint32_t interval = load_u32(env + 100);

            if (interval <= interval_limit)
                limit = cfg[5];
            else if (interval <= ((uint32_t)cfg[8] << 1))
                limit = cfg[7];
            else if (interval <= ((uint32_t)cfg[10] << 1))
                limit = cfg[9];

            int32_t delta = (int32_t)current - (int32_t)load_u16(env + 152);
            if (delta <= (int32_t)limit) {
                if (out_of_range)
                    result = diagnostic(0x293a);
                *reg = *reg & UINT32_C(0x7fffffff);
                return result;
            }
        }
    }

    uint32_t field = 0;
    uint8_t state = env[147];
    if ((uint8_t)(state - 2) <= 1) {
        if (out_of_range)
            result = diagnostic(0x29ab);
    } else {
        field = pti_config()[2];
        if (out_of_range)
            result = diagnostic(0x29ab);
        field <<= 4;
        if (field & UINT32_C(0xffffff0f))
            result = diagnostic(0x29ad);
    }
    *reg = (*reg & UINT32_C(0xffffff0f)) | field;

    field = pti_config()[3];
    if (out_of_range)
        result = diagnostic(0x298b);
    field <<= 12;
    if (field & UINT32_C(0x000f0000))
        result = diagnostic(0x298d);
    *reg = (*reg & UINT32_C(0xffff0fff)) | field;

    field = pti_config()[1];
    if (out_of_range)
        result = diagnostic(0x297b);
    field <<= 16;
    if (field & UINT32_C(0x00f00000))
        result = diagnostic(0x297d);
    *reg = (*reg & UINT32_C(0xfff0ffff)) | field;

    field = pti_config()[0];
    if (out_of_range)
        result = diagnostic(0x296a);
    *reg = (*reg & UINT32_C(0xe00fffff)) | (field << 20);

    if (out_of_range)
        result = diagnostic(0x293a);
    *reg = *reg | UINT32_C(0x80000000);
    return result;
}
