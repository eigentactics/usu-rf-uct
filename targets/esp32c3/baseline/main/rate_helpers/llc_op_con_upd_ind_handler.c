/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint8_t *env_word_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));

typedef const uint8_t *(*config_fn)(void *, void *, uint32_t);
typedef uint32_t (*busy_fn)(uint32_t, uint32_t);
typedef uint32_t (*op_kind_fn)(void *);
typedef void (*op_fn)(uint32_t, uint32_t, void *);
typedef void (*continue_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

#define SLOT(table, byte_offset, type) \
    ((type)((void *volatile *)(table))[(byte_offset) / 4u])

uint32_t llc_op_con_upd_ind_handler(void *arg0, void *op, uint32_t arg2)
{
    const uint32_t link = arg2 >> 8;
    env_word_t volatile *const entry =
        (env_word_t volatile *)(llc_env + 4u * link);
    const config_fn get_config = SLOT(r_plf_funcs_p, 56, config_fn);
    volatile uint8_t *const saved_env = *entry;
    const volatile uint8_t *const config = get_config(arg0, op, arg2);
    volatile uint8_t *current_env;

    if (link >= config[13] ||
        (current_env = *entry) == 0 ||
        (current_env[68] & 3u) == 3u) {
        if (((const volatile uint8_t *)op)[45] != 0) {
            uint32_t reason = saved_env[70];
            if (reason == 0)
                reason = saved_env[71];
            SLOT(r_ip_funcs_p, 1520, op_fn)(link, reason, op);
        } else {
            saved_env[69] = (uint8_t)(saved_env[69] & 0x7fu);
        }
        return 0;
    }

    if (SLOT(r_ip_funcs_p, 1656, busy_fn)(link, 0) != 0)
        return 2;

    const op_kind_fn initial_kind = SLOT(r_ip_funcs_p, 1664, op_kind_fn);
    if ((*(const volatile halfword_t *)(saved_env + 66) & 0x10u) != 0 &&
        initial_kind(op) == 0)
        return 2;

    if (SLOT(r_ip_funcs_p, 1664, op_kind_fn)(op) != 0 &&
        SLOT(r_ip_funcs_p, 1664, op_kind_fn)(op) != 1) {
        const report_fn report = SLOT(r_plf_funcs_p, 12, report_fn);
        const uint32_t kind = SLOT(r_ip_funcs_p, 1664, op_kind_fn)(op);
        report(link, kind, "llc_con_upd.c", 1690);
    }

    SLOT(r_ip_funcs_p, 1660, op_fn)(link, 0, op);

    void **const ip = r_ip_funcs_p;
    const continue_fn advance = SLOT(ip, 1524, continue_fn);
    const uint32_t kind = SLOT(ip, 1664, op_kind_fn)(op);
    advance(link, kind, 0);
    return 1;
}
