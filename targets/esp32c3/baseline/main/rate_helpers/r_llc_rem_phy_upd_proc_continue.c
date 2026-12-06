/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern uint8_t co_phy_to_rate[];
extern uint8_t co_phy_mask_to_value[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

extern void llc_ll_phy_rsp_pdu_send(uint32_t, uint32_t, uint32_t);

typedef uint8_t *(*get_proc_fn)(uint32_t, uint32_t);
typedef uint32_t (*hook_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*get_state_fn)(uint8_t *);
typedef void (*link_arg_fn)(uint32_t, uint32_t);
typedef void (*set_state_fn)(uint8_t *, uint32_t, uint32_t);
typedef void (*link_two_args_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*complete_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*diagnostic_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(uint8_t *);
typedef uint32_t (*apply_phy_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

#define IP(offset, type) ((type)r_ip_funcs_p[(offset) / 4u])
#define MODULE(offset, type) ((type)r_modules_funcs_p[(offset) / 4u])
#define PLF(offset, type) ((type)r_plf_funcs_p[(offset) / 4u])

static inline uint16_t load16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

uint32_t r_llc_rem_phy_upd_proc_continue(uint32_t link,
                                       uint32_t expected_state,
                                       uint32_t status)
{
    uint8_t *env;
    memcpy(&env, llc_env + (link << 2), sizeof env);

    uint8_t *proc = IP(1652, get_proc_fn)(link, 1);
    uint32_t old_tx = env[28];
    uint32_t old_rx = env[29];
    uint32_t handled = IP(2024, hook_fn)(1, link, expected_state, status);

    if (handled != 0)
        return handled;

    if (status != 0)
        goto reset_rate;

    if (IP(1664, get_state_fn)(proc) != expected_state) {
        diagnostic_fn report = PLF(16, diagnostic_fn);
        uint32_t actual = IP(1664, get_state_fn)(proc);
        report(actual, expected_state, "llc_phy_upd.c", 633);
        goto exit_hook;
    }

    switch (IP(1664, get_state_fn)(proc)) {
    case 5: {
        uint16_t flags = load16(env + 66);
        store16(env + 66, (uint16_t)(flags | 0x10u));

        if ((flags & 1u) != 0) {
            uint32_t task = (link << 8) | 1u;
            uint8_t *msg = MODULE(200, alloc_fn)(270, task, task, 20);
            msg[4] = 9;
            IP(1668, set_state_fn)(msg, link, 1);

            void *callback = r_ip_funcs_p[1612 / 4];
            memcpy(msg, &callback, sizeof callback);
            msg[10] = (uint8_t)(proc[10] & env[38]);
            msg[11] = (uint8_t)(proc[11] & env[39]);
            store16(msg + 16, load16(env + 36));
            uint8_t coding = proc[15];
            msg[14] = 0;
            msg[15] = coding;
            MODULE(224, send_fn)(msg);
            goto finish;
        }

        uint32_t mask = proc[10] & env[38];
        uint32_t rate;
        if ((mask & 4u) != 0)
            rate = load16(env + 36) == 2 ? 2u : 3u;
        else
            rate = (~mask) & 1u;

        IP(972, link_arg_fn)(link, rate);
        IP(1668, set_state_fn)(proc, link, 6);
        llc_ll_phy_rsp_pdu_send(link, env[38], env[39]);
        IP(1676, link_two_args_fn)(link, 1, 1);
        goto exit_hook;
    }

    case 6: {
        IP(1676, link_two_args_fn)(link, 1, 0);
        if (load16(proc + 12) == 0)
            goto reset_rate;

        uint32_t tx_mask = proc[13];
        uint32_t tx_phy = tx_mask != 0
            ? co_phy_mask_to_value[tx_mask] : env[28];
        uint32_t tx_rate = co_phy_to_rate[tx_phy];
        if (tx_phy == 3 && load16(proc + 16) == 2)
            tx_rate = 2;

        uint32_t rx_mask = proc[12];
        uint32_t rx_phy = rx_mask != 0
            ? co_phy_mask_to_value[rx_mask] : env[29];
        uint32_t instant = load16(proc + 8);
        uint32_t rx_rate = co_phy_to_rate[rx_phy];
        status = IP(892, apply_phy_fn)(link, tx_rate, rx_rate, instant);

        if (status == 0) {
            IP(1668, set_state_fn)(proc, link, 7);
            goto exit_hook;
        }

        diagnostic_fn report = PLF(12, diagnostic_fn);
        uint32_t rx = proc[12];
        uint32_t tx = proc[13];
        report(tx, rx, "llc_phy_upd.c", 743);
        goto finish;
    }

    case 7: {
        uint32_t rx_mask = proc[12];
        if (rx_mask != 0)
            env[29] = co_phy_mask_to_value[rx_mask];

        uint32_t tx_mask = proc[13];
        if (tx_mask != 0)
            env[28] = co_phy_mask_to_value[tx_mask];
        goto finish;
    }

    default: {
        status = 31;
        diagnostic_fn report = PLF(12, diagnostic_fn);
        uint32_t actual = IP(1664, get_state_fn)(proc);
        report(link, actual, "llc_phy_upd.c", 768);
        goto exit_hook;
    }
    }

reset_rate:
    IP(972, link_arg_fn)(link, 4);

finish: {
        uint16_t flags = load16(env + 66);
        if ((flags & 1u) == 0) {
            store16(env + 66, (uint16_t)(flags & ~0x10u));
            if (load16(proc + 12) != 0) {
                IP(1604, complete_fn)(link, status, env[28], env[29]);
                IP(1600, link_two_args_fn)(link, old_tx, old_rx);
            }
        }
        IP(1680, link_arg_fn)(link, 1);
    }

exit_hook:
    return IP(2024, hook_fn)(0, link, expected_state, status);
}
