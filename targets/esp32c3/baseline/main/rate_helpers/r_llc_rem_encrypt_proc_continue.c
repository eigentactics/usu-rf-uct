/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern uint32_t llc_ll_pause_enc_rsp_pdu_send(uint32_t, uint32_t);
extern uint32_t llc_ll_enc_rsp_pdu_send(uint32_t, uint32_t, uint32_t);
extern uint32_t llc_ll_start_enc_req_pdu_send(uint32_t);
extern uint32_t llc_ll_start_enc_rsp_pdu_send(uint32_t, uint32_t);

typedef uint32_t (*rv_call1)(uint32_t);
typedef uint32_t (*rv_call2)(uint32_t, uint32_t);
typedef uint32_t (*rv_call3)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*rv_call4)(uint32_t, uint32_t, uint32_t, uint32_t);

typedef uint16_t __attribute__((__may_alias__)) rv_half;
typedef uint32_t __attribute__((__may_alias__)) rv_word;

static inline uint8_t load_byte(uint32_t addr)
{
    return *(const volatile uint8_t *)(uintptr_t)addr;
}

static inline uint16_t load_half(uint32_t addr)
{
    return *(const volatile rv_half *)(uintptr_t)addr;
}

static inline uint32_t load_word(uint32_t addr)
{
    return *(const volatile rv_word *)(uintptr_t)addr;
}

static inline void store_half(uint32_t addr, uint16_t value)
{
    *(volatile rv_half *)(uintptr_t)addr = value;
}

#define IP_SLOT(off) (r_ip_funcs_p[(off) / 4u])
#define PLF_SLOT(off) (r_plf_funcs_p[(off) / 4u])
#define IP1(off) ((rv_call1)(uintptr_t)IP_SLOT(off))
#define IP2(off) ((rv_call2)(uintptr_t)IP_SLOT(off))
#define IP3(off) ((rv_call3)(uintptr_t)IP_SLOT(off))
#define IP4(off) ((rv_call4)(uintptr_t)IP_SLOT(off))

uint32_t r_llc_rem_encrypt_proc_continue(uint32_t link_id,
                                        uint32_t expected_state,
                                        uint32_t status)
{
    const uint32_t env_slot = (uint32_t)(uintptr_t)llc_env + (link_id << 2);
    const uint32_t env = load_word(env_slot);
    const uint32_t proc = IP2(1652)(link_id, 1);
    uint32_t a0 = IP1(1664)(proc);
    uint8_t state_index;

    if (a0 != expected_state) {
        if (expected_state != 19 || status == 61) {
            status = 61;
            a0 = IP3(1372)(link_id, 61, 1);
        }
        goto finish;
    }

    state_index = (uint8_t)(IP1(1664)(proc) - 10u);
    switch (state_index) {
    case 0: /* State 10 */
        IP2(808)(link_id, 0);
        IP3(1672)(link_id, 0, 1);
        if (load_byte(proc + 58) != ((load_half(env + 66) >> 5) & 1u)) {
            IP4(1468)(link_id, 3, 36, (uint32_t)(uintptr_t)IP_SLOT(1420));
            IP3(1668)(proc, link_id, 18);
        }
        if (load_byte(proc + 58) == 0) {
            IP3(1636)(link_id, 2, 2);
            IP1(1412)(link_id);
            return IP3(1668)(proc, link_id, 13);
        }
        IP2(928)(link_id, 0);
        IP3(1636)(link_id, 2, 1);
        llc_ll_pause_enc_rsp_pdu_send(link_id, 0);
        IP3(1668)(proc, link_id, 11);
        return IP3(1676)(link_id, 1, 1);

    case 1: /* State 11 */
        IP2(956)(link_id, 0);
        IP3(1668)(proc, link_id, 12);
        return IP3(1676)(link_id, 1, 1);

    case 2: /* State 12 */
        IP3(1636)(link_id, 2, 2);
        IP1(1412)(link_id);
        IP3(1668)(proc, link_id, 13);
        return IP3(1676)(link_id, 1, 0);

    case 3: /* State 13 */
        if (IP1(1248)(4) == 0)
            goto reject;
        llc_ll_enc_rsp_pdu_send(link_id, proc + 48, proc + 36);
        IP3(1408)(link_id, load_half(proc + 56), proc + 8);
        return IP3(1668)(proc, link_id, 14);

    case 4: /* State 14 */
        if (status != 0)
            goto reject;
        IP3(1444)(link_id, proc + 16, proc + 40);
        return IP3(1668)(proc, link_id, 15);

    case 5: /* State 15 */
        IP3(820)(link_id, proc + 16, proc + 32);
        IP2(928)(link_id, 1);
        llc_ll_start_enc_req_pdu_send(link_id);
        IP3(1668)(proc, link_id, 16);
        a0 = IP3(1676)(link_id, 1, 1);
        store_half(env + 66, (uint16_t)(load_half(env + 66) | 0x0200u));
        return a0;

    case 6: /* State 16 */
        IP3(1676)(link_id, 1, 0);
        IP2(956)(link_id, 1);
        IP3(1668)(proc, link_id, 17);
        return llc_ll_start_enc_rsp_pdu_send(
            link_id, (uint32_t)(uintptr_t)IP_SLOT(1424));

    case 8: /* State 18 */
        status = 6;
        /* fall through */
    case 7: /* State 17 */
        /* The jump-table dispatch leaves its byte offset in a0. */
        a0 = (uint32_t)state_index << 2;
        goto finish;

    default: {
        rv_call4 report = (rv_call4)(uintptr_t)PLF_SLOT(12);
        uint32_t actual_state = IP1(1664)(proc);
        return report(link_id, actual_state,
                      (uint32_t)(uintptr_t)"llc_encrypt.c", 1139);
    }
    }

reject:
    IP4(1468)(link_id, 3, 6, (uint32_t)(uintptr_t)IP_SLOT(1420));
    return IP3(1668)(proc, link_id, 18);

finish: {
    const uint32_t config = ((rv_call1)(uintptr_t)PLF_SLOT(56))(a0);
    if (link_id < load_byte(config + 13)) {
        const uint32_t current_env = load_word(env_slot);
        if (current_env != 0 && (load_byte(current_env + 68) & 3u) != 3u) {
            uint8_t refresh;
            uint16_t flags;

            IP2(808)(link_id, 1);
            IP3(1636)(link_id, 2, 0);
            refresh = load_byte(proc + 58);
            if (status == 0 || refresh != 0)
                IP3(1404)(link_id, status, refresh);

            flags = (uint16_t)(load_half(env + 66) & ~0x0020u);
            if (status == 0)
                flags |= 0x0020u;
            store_half(env + 66, flags);

            IP1(1552)(link_id);
            IP3(1672)(link_id, 0, 0);
        }
    }
    a0 = IP2(1680)(link_id, 1);
    store_half(env + 66, (uint16_t)(load_half(env + 66) & ~0x0200u));
    return a0;
}
}
