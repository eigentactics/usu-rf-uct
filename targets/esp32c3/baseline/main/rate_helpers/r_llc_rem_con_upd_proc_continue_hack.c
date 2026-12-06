/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

extern void llc_ll_connection_param_rsp_pdu_send(uint32_t, uint32_t);

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

typedef uint32_t (*fn1)(uint32_t);
typedef uint32_t (*fn2)(uint32_t, uint32_t);
typedef uint32_t (*fn3)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn4)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn5)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn7)(uint32_t, uint32_t, uint32_t, uint32_t,
                        uint32_t, uint32_t, uint32_t);
typedef uint32_t (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))
#define IP(offset, type) SLOT(r_ip_funcs_p, offset, type)
#define U16(base, offset) (*(u16_alias *)((base) + (offset)))
#define U32(base, offset) (*(u32_alias *)((base) + (offset)))

uint32_t r_llc_rem_con_upd_proc_continue_hack(uint32_t link,
                                             uint32_t expected_state,
                                             uint32_t status)
{
    uint32_t proc = IP(1652, fn2)(link, 1u);
    uint8_t *p = (uint8_t *)(uintptr_t)proc;
    uint8_t *env = (uint8_t *)(uintptr_t)U32(llc_env, link * 4u);
    uint32_t state;

    if (expected_state == 11u) {
        IP(1668, fn3)(proc, link, 11u);
        IP(968, fn2)(link, U16(env, 14));
    }

    state = IP(1664, fn1)(proc);
    if (state != expected_state) {
        report_fn report = SLOT(r_plf_funcs_p, 16, report_fn);
        state = IP(1664, fn1)(proc);
        return report(state, expected_state, "llc_con_upd.c", 501u);
    }

    state = IP(1664, fn1)(proc);
    switch (state) {
    case 7u:
        goto start_update;
    case 8u:
        goto respond;
    case 9u:
        if (status != 0u)
            goto complete_update;
        IP(1676, fn3)(link, 1u, 0u);
        p[44] = 1u;
        goto start_update;
    default:
        if (state > 9u && (uint8_t)(state - 10u) <= 1u)
            goto complete_update;
        {
            report_fn report = SLOT(r_plf_funcs_p, 12, report_fn);
            state = IP(1664, fn1)(proc);
            return report(link, state, "llc_con_upd.c", 628u);
        }
    }

start_update:
    U16(env, 66) |= 16u;
    if (p[44] != 0u) {
        status = IP(888, fn7)(link, p[38], U16(p, 34), U16(p, 40),
                              U16(p, 12), U16(p, 14), U16(p, 36));
        if (status != 0u)
            goto complete_update;
        return IP(1668, fn3)(proc, link, 10u);
    }

    {
        uint32_t min_interval = U16(p, 8);
        uint32_t interval = U16(env, 14);
        uint32_t max_interval = U16(p, 10);

        if (interval < min_interval || interval > max_interval ||
            U32(p, 12) != U32(env, 16)) {
            uint32_t result;
            IP(1516, fn5)(link, min_interval, max_interval,
                          U16(p, 12), U16(p, 14));
            result = IP(1668, fn3)(proc, link, 8u);
            p[46] = 1u;
            return result;
        }

        U16(p, 8) = (uint16_t)interval;
        U16(p, 10) = (uint16_t)interval;
    }

respond:
    if (status != 0u) {
        IP(1468, fn4)(link, 15u, status, 0u);
        goto finish;
    }

    if ((U16(env, 66) & 1u) == 0u) {
        U16(p, 20) = (uint16_t)IP(824, fn1)(link);
        IP(1532, fn2)(link, proc);
        U16(p, 22) = U16(p, 42);
        llc_ll_connection_param_rsp_pdu_send(link, proc);
        IP(1668, fn3)(proc, link, 9u);
        IP(1676, fn3)(link, 1u, 1u);
        return IP(968, fn2)(link, U16(p, 8));
    }

    {
        uint32_t task = (link << 8) | 1u;
        uint32_t msg = SLOT(r_modules_funcs_p, 200, fn4)(267u, task, task, 48u);
        uint8_t *m = (uint8_t *)(uintptr_t)msg;
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        void **ip;
        uint32_t descriptor;
        fn3 set_state;

        copy(m, p, 48u);
        ip = r_ip_funcs_p;
        descriptor = (uint32_t)(uintptr_t)ip[1528u / 4u];
        set_state = SLOT(ip, 1668, fn3);
        U32(m, 0) = descriptor;
        set_state(msg, link, 1u);
        SLOT(r_modules_funcs_p, 224, fn1)(msg);
        goto finish;
    }

complete_update:
    IP(1520, fn3)(link, status, proc);
    U16(env, 66) &= (uint16_t)~16u;

finish:
    return IP(1680, fn2)(link, 1u);
}
