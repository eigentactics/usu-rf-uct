/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint8_t *con_env_ptr __attribute__((__may_alias__));
typedef uint16_t latency_field __attribute__((__may_alias__));

uint32_t r_lld_con_pref_slave_latency_set(uint32_t link_id,
                                         uint32_t latency)
{
    typedef void (*enter_fn)(uint32_t, uint32_t);
    typedef uint32_t (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
    typedef uint32_t (*leave_fn)(uint32_t);

    ((enter_fn)r_osi_funcs_p[5])(link_id, latency);

    uint32_t offset = link_id << 2;
    uint8_t *env = *(const con_env_ptr *)(lld_con_env + offset);
    uint32_t a0 = link_id;

    if (env != 0) {
        latency_field *field = (latency_field *)(env + 114);
        uint32_t current = *field;
        *field = (uint16_t)(latency < current ? latency : current);
    } else {
        a0 = ((assert_fn)r_plf_funcs_p[3])(link_id, 0, "lld_con.c", 4742);
    }

    /* The tail call inherits a0 and supplies the function's return value. */
    return ((leave_fn)r_osi_funcs_p[6])(a0);
}
