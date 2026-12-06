/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t lld_sync_env[];

typedef uint32_t env_word_t __attribute__((__may_alias__));

typedef uint32_t (*hook_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*env_fn)(volatile uint8_t *, uint32_t);
typedef uintptr_t (*map_fn)(uint32_t);
typedef void (*index_fn)(uint32_t);
typedef void (*index_arg_fn)(uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

#define TABLE_FN(table, offset, type) \
    ((type)((void *volatile *)(table))[(offset) / 4u])

static volatile uint16_t *sync_status_reg(uint32_t offset)
{
    uintptr_t base = TABLE_FN(r_plf_funcs_p, 188u, map_fn)(1024u);
    return (volatile uint16_t *)(base + offset);
}

uint32_t r_lld_sync_frm_eof_isr(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    uint32_t result =
        TABLE_FN(r_ip_funcs_p, 2128u, hook_fn)(1u, index, arg1, arg2);
    if (result != 0u)
        return result;

    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)
        *(const volatile env_word_t *)(lld_sync_env + 4u * index);

    if (env == 0) {
        TABLE_FN(r_plf_funcs_p, 8u, assert_fn)(0u, "lld_sync.c", 1096u);
    } else {
        env_fn prepare = TABLE_FN(r_ip_funcs_p, 1720u, env_fn);
        uint32_t slot = env[85];
        prepare(env, 1u);

        uint32_t offset = 90u * slot + 24u;
        if ((*sync_status_reg(offset) & 0x0400u) != 0u) {
            uint16_t status = *sync_status_reg(offset);
            status = (uint16_t)(status & 0xfbffu);
            *sync_status_reg(offset) = status;

            if (env[98] == 1u)
                TABLE_FN(r_ip_funcs_p, 376u, index_fn)(index);
            env[99] = 0u;
        }

        TABLE_FN(r_ip_funcs_p, 348u, index_fn)(index);

        uint8_t state = env[99];
        if ((state == 2u || (env[100] == 0u && state == 1u)) &&
            env[98] == 1u) {
            TABLE_FN(r_ip_funcs_p, 376u, index_fn)(index);
            env[99] = 0u;
        }

        if (env[91] == 2u)
            TABLE_FN(r_ip_funcs_p, 316u, index_arg_fn)(index, 0u);
        else
            TABLE_FN(r_ip_funcs_p, 364u, index_arg_fn)(index, arg2);
    }

    return TABLE_FN(r_ip_funcs_p, 2128u, hook_fn)(0u, index, arg1, arg2);
}
