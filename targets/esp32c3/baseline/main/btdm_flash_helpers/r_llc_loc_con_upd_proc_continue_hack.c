/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the assertion filename only as .LC0.
 * Define LLC_CON_UPD_ASSERT_FILE to the exact string literal from the object,
 * or supply the external array below with those same bytes. The local .LC0
 * label in the original object is not itself a linkable external symbol.
 */
#ifndef LLC_CON_UPD_ASSERT_FILE
extern const char llc_con_upd_assert_file[] __asm__("w59_llc_con_upd_LC0");
#define LLC_CON_UPD_ASSERT_FILE llc_con_upd_assert_file
#endif

/*
 * These declarations describe the RV32 register interface. A uint32_t return
 * on a forwarded call preserves a0 without assuming a source-level return
 * type. The count-get declaration similarly exposes the incoming a0 value
 * present at its call site, even if the callee does not use it.
 */
extern unsigned char *volatile llc_env[];
extern unsigned char *r_llc_proc_get(uint32_t, uint32_t);
extern uint32_t r_llc_proc_state_get(unsigned char *);
extern uint32_t r_llc_proc_state_set(unsigned char *, uint32_t, uint32_t);
extern void r_llc_proc_timer_set(uint32_t, uint32_t, uint32_t);
extern uint32_t r_llc_proc_unreg(uint32_t, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uint32_t r_assert_warn(uint32_t, uint32_t, const char *, uint32_t);
extern uint32_t r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern const unsigned char *r_sdk_config_get_opts(void);
extern unsigned char *r_llm_plan_elt_get(uint32_t);
extern void r_llc_hci_con_upd_info_send_eco(uint32_t, uint32_t, unsigned char *);
extern void r_llc_pref_param_compute_eco(uint32_t, unsigned char *);
extern void r_lld_con_tx_len_update_for_intv(uint32_t, uint32_t);
extern uint32_t r_lld_con_event_counter_get(uint32_t);
extern uint32_t r_lld_con_count_get(uint32_t);
extern uint32_t r_lld_con_param_update(uint32_t, uint32_t, uint32_t, uint32_t,
                                        uint32_t, uint32_t, uint32_t);
extern void llc_ll_connection_param_req_pdu_send(uint32_t, unsigned char *);
extern uint32_t llc_ll_connection_update_ind_pdu_send(uint32_t, unsigned char *);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define BYTE(p, off) (*(volatile unsigned char *)((p) + (off)))
#define HALF(p, off) (*(volatile alias_u16 *)((p) + (off)))
#define WORD(p, off) (*(volatile alias_u32 *)((p) + (off)))

uint32_t
r_llc_loc_con_upd_proc_continue_hack(uint32_t link, uint32_t expected,
                                    uint32_t status)
{
    unsigned char *env = llc_env[link];
    unsigned char *proc = r_llc_proc_get(link, 0);
    uint32_t state;

    r_ble_log_internal_x2(0x404f0085u,
                          (expected << 24) | (link << 16) | HALF(env, 66),
                          status);

    if (expected == 6) {
        r_llc_proc_state_set(proc, link, 6);
        r_lld_con_tx_len_update_for_intv(link, HALF(env, 14));
    }

    if (r_llc_proc_state_get(proc) != expected) {
        state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(0x804f0086u,
                              (expected << 16) | link | (state << 8));
        state = r_llc_proc_state_get(proc);
        return r_assert_warn(state, expected, LLC_CON_UPD_ASSERT_FILE, 299);
    }

    switch (r_llc_proc_state_get(proc)) {
    case 0:
        goto start_update;

    case 1:
        goto force_update;

    case 2:
        r_llc_proc_timer_set(link, 0, 0);
        if (status != 0) {
            const unsigned char *opts = r_sdk_config_get_opts();
            if (link < BYTE(opts, 13)) {
                unsigned char *current_env = llc_env[link];
                uint32_t flags = HALF(env, 66);

                if (current_env != 0 && (BYTE(current_env, 48) & 2u) != 0) {
                    if ((flags & 1u) == 0) {
                        unsigned char *plan = r_llm_plan_elt_get(link);
                        if (plan == 0)
                            r_assert_err(0, LLC_CON_UPD_ASSERT_FILE, 318);
                        if (WORD(plan, 4) == 0)
                            r_assert_err(0, LLC_CON_UPD_ASSERT_FILE, 319);
                        WORD(plan, 24) = 0;
                        BYTE(plan, 22) = 0;
                    }
                    goto finish;
                }
            }
        }
        goto force_update;

    case 3: {
        uint32_t interval, instant, latency, timeout, offset, window;

        r_llc_proc_timer_set(link, 0, 0);
        if (status != 0)
            goto finish;

        interval = HALF(proc, 34);
        instant = HALF(proc, 36);
        timeout = HALF(proc, 14);
        latency = HALF(proc, 12);
        offset = HALF(proc, 40);
        window = BYTE(proc, 38);
        status = r_lld_con_param_update(link, window, interval, offset,
                                        latency, timeout, instant);
        if (status != 0)
            goto finish;
        return r_llc_proc_state_set(proc, link, 4);
    }

    case 4:
    case 6:
        goto finish;

    default:
        state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(0x804f0087u, (state << 8) | link);
        state = r_llc_proc_state_get(proc);
        return r_assert_param(link, state, LLC_CON_UPD_ASSERT_FILE, 454);
    }

force_update:
    if ((HALF(env, 66) & 1u) == 0)
        r_assert_param(link, status, LLC_CON_UPD_ASSERT_FILE, 333);
    BYTE(proc, 44) = 1;

start_update:
    HALF(env, 66) = (uint16_t)(HALF(env, 66) | 16u);

    if (BYTE(proc, 44) == 0) {
        HALF(proc, 20) = (uint16_t)r_lld_con_event_counter_get(link);
        r_llc_pref_param_compute_eco(link, proc);
        HALF(proc, 22) = HALF(proc, 42);
        WORD(proc, 24) = UINT32_MAX;
        WORD(proc, 28) = UINT32_MAX;
        HALF(proc, 32) = UINT16_MAX;
        llc_ll_connection_param_req_pdu_send(link, proc);
        r_llc_proc_timer_set(link, 0, 1);
        if ((HALF(env, 66) & 1u) != 0)
            return r_llc_proc_state_set(proc, link, 2);
        r_lld_con_tx_len_update_for_intv(link, HALF(proc, 8));
        return r_llc_proc_state_set(proc, link, 3);
    } else {
        uint32_t event = r_lld_con_event_counter_get(link);
        unsigned char *current_env = llc_env[link];
        uint32_t delay = HALF(current_env, 16);
        uint32_t sum;
        uint32_t interval, window, instant, timeout, latency, offset;

        BYTE(proc, 38) = 1;
        sum = event + delay + 9u;
        HALF(proc, 36) = (uint16_t)sum;
        if (r_lld_con_count_get(sum) > 1u)
            HALF(proc, 20) = HALF(proc, 36);

        r_llc_pref_param_compute_eco(link, proc);
        interval = HALF(proc, 42);
        window = BYTE(proc, 38);
        instant = HALF(proc, 36);
        timeout = HALF(proc, 14);
        latency = HALF(proc, 12);
        offset = HALF(proc, 40);
        HALF(proc, 34) = (uint16_t)interval;
        status = r_lld_con_param_update(link, window, interval, offset,
                                        latency, timeout, instant);
        r_llc_proc_state_set(proc, link, 4);
        if (status == 0)
            return llc_ll_connection_update_ind_pdu_send(link, proc);
    }

finish:
    if (BYTE(proc, 45) == 0)
        BYTE(env, 69) = (unsigned char)(BYTE(env, 69) & 0x7fu);
    r_llc_hci_con_upd_info_send_eco(link, status, proc);
    {
        uint32_t result = r_llc_proc_unreg(link, 0);
        HALF(env, 66) = (uint16_t)(HALF(env, 66) & ~16u);
        return result;
    }
}
