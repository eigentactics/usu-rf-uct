/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern uint32_t llc_ll_connection_param_req_pdu_send(uint32_t, uint32_t);
extern uint32_t llc_ll_connection_update_ind_pdu_send(uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(base, off)  (*(volatile uint8_t *)((uintptr_t)(base) + (off)))
#define U16(base, off) (*(volatile alias_u16 *)((uintptr_t)(base) + (off)))
#define U32(base, off) (*(volatile alias_u32 *)((uintptr_t)(base) + (off)))

typedef uint32_t (*call1_t)(uint32_t);
typedef uint32_t (*call2_t)(uint32_t, uint32_t);
typedef uint32_t (*call3_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*call7_t)(uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t, uint32_t);
typedef uint32_t (*report3_t)(uint32_t, const char *, uint32_t);
typedef uint32_t (*report4_t)(uint32_t, uint32_t, const char *, uint32_t);

#define IP(type, off)  ((type)(uintptr_t)U32(r_ip_funcs_p, (off)))
#define PLF(type, off) ((type)(uintptr_t)U32(r_plf_funcs_p, (off)))

static const char source_file[] = "llc_con_upd.c";

uint32_t r_llc_loc_con_upd_proc_continue_hack(uint32_t link,
                                            uint32_t expected,
                                            uint32_t status)
{
    const uint32_t env_offset = link << 2;
    const uint32_t env = U32(llc_env, env_offset);
    const uint32_t proc = IP(call2_t, 1652)(link, 0);
    uint32_t state;
    uint32_t result;
    uint32_t current_env;
    uint32_t event;
    uint32_t window_size;
    uint32_t window_offset;
    uint32_t interval;
    uint32_t latency;
    uint32_t timeout;
    uint32_t instant;
    uint16_t flags;
    uint8_t forced;
    call7_t schedule;
    report4_t report;

    if (expected == 6) {
        IP(call3_t, 1668)(proc, link, 6);
        IP(call2_t, 968)(link, U16(env, 14));
    }

    state = IP(call1_t, 1664)(proc);
    if (state != expected) {
        report = PLF(report4_t, 16);
        state = IP(call1_t, 1664)(proc);
        return report(state, expected, source_file, 299);
    }

    switch (IP(call1_t, 1664)(proc)) {
    case 0:
        goto start_update;
    case 1:
        goto force_update;
    case 2:
        result = IP(call3_t, 1676)(link, 0, 0);
        if (status == 0)
            goto force_update;

        result = PLF(call1_t, 56)(result);
        if (link >= U8(result, 13))
            goto force_update;

        current_env = U32(llc_env, env_offset);
        flags = U16(env, 66);
        if (current_env == 0 || (U8(current_env, 48) & 2u) == 0)
            goto force_update;

        if ((flags & 1u) == 0) {
            uint32_t context = IP(call1_t, 1264)(link);
            if (context == 0)
                PLF(report3_t, 8)(0, source_file, 318);
            if (U32(context, 4) == 0)
                PLF(report3_t, 8)(0, source_file, 319);
            U32(context, 24) = 0;
            U8(context, 22) = 0;
        }
        goto finish;

    case 3:
        IP(call3_t, 1676)(link, 0, 0);
        if (status != 0)
            goto finish;

        schedule = IP(call7_t, 888);
        instant = U16(proc, 36);
        latency = U16(proc, 12);
        interval = U16(proc, 40);
        timeout = U16(proc, 14);
        window_offset = U16(proc, 34);
        window_size = U8(proc, 38);
        status = schedule(link, window_size, window_offset, interval,
                          latency, timeout, instant);
        if (status != 0)
            goto finish;
        return IP(call3_t, 1668)(proc, link, 4);

    case 4:
    case 6:
        goto finish;

    case 5:
    default:
        report = PLF(report4_t, 12);
        state = IP(call1_t, 1664)(proc);
        return report(link, state, source_file, 454);
    }

force_update:
    if ((U16(env, 66) & 1u) == 0)
        PLF(report4_t, 12)(link, status, source_file, 333);
    U8(proc, 44) = 1;

start_update:
    flags = U16(env, 66);
    forced = U8(proc, 44);
    U16(env, 66) = (uint16_t)(flags | 16u);
    event = IP(call1_t, 824)(link);

    if (forced == 0) {
        U16(proc, 20) = (uint16_t)event;
        IP(call2_t, 1532)(link, proc);
        U16(proc, 22) = U16(proc, 42);
        U32(proc, 24) = UINT32_MAX;
        U32(proc, 28) = UINT32_MAX;
        U16(proc, 32) = UINT16_MAX;
        llc_ll_connection_param_req_pdu_send(link, proc);
        IP(call3_t, 1676)(link, 0, 1);

        if ((U16(env, 66) & 1u) != 0)
            return IP(call3_t, 1668)(proc, link, 2);

        IP(call2_t, 968)(link, U16(proc, 8));
        return IP(call3_t, 1668)(proc, link, 3);
    }

    current_env = U32(llc_env, env_offset);
    instant = U16(current_env, 16);
    U8(proc, 38) = 1;
    event += instant + 9u;
    U16(proc, 36) = (uint16_t)event;
    if (IP(call1_t, 1992)(event) > 1u)
        U16(proc, 20) = U16(proc, 36);

    IP(call2_t, 1532)(link, proc);
    schedule = IP(call7_t, 888);
    window_offset = U16(proc, 42);
    window_size = U8(proc, 38);
    instant = U16(proc, 36);
    timeout = U16(proc, 14);
    latency = U16(proc, 12);
    interval = U16(proc, 40);
    U16(proc, 34) = (uint16_t)window_offset;
    status = schedule(link, window_size, window_offset, interval,
                      latency, timeout, instant);
    IP(call3_t, 1668)(proc, link, 4);
    if (status == 0)
        return llc_ll_connection_update_ind_pdu_send(link, proc);

finish:
    if (U8(proc, 45) == 0)
        U8(env, 69) = (uint8_t)(U8(env, 69) & 127u);

    IP(call3_t, 1520)(link, status, proc);
    result = IP(call2_t, 1680)(link, 0);
    U16(env, 66) = (uint16_t)(U16(env, 66) & ~16u);
    return result;
}
