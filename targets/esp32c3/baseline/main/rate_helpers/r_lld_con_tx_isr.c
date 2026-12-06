/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));

uint32_t r_lld_con_tx_isr(uint32_t link_id)
{
    uint32_t offset = link_id * UINT32_C(4);
    env_word_t env = *(const env_word_t *)(lld_con_env + offset);

    if (env == 0) {
        typedef uint32_t (*report_fn_t)(uint32_t, uint32_t,
                                        const char *, uint32_t);
        report_fn_t report = (report_fn_t)r_plf_funcs_p[12 / 4];
        return report(link_id, 0, "lld_con.c", 0xDB1);
    }

    typedef void (*prepare_fn_t)(uint32_t);
    typedef uint32_t (*finish_fn_t)(uint32_t);

    ((prepare_fn_t)r_ip_funcs_p[952 / 4])(link_id);
    return ((finish_fn_t)r_ip_funcs_p[976 / 4])(link_id);
}
