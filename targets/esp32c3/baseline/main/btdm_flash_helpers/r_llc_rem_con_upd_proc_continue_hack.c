/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * RV32 ILP32 ABI declarations. Word returns on terminal calls preserve the
 * value left in a0, including on paths that originally used a tail call.
 * Link against the firmware symbols without cross-unit type checking or LTO.
 */
extern unsigned char *r_llc_proc_get(uint32_t, uint32_t);
extern unsigned char *llc_env[];
extern uint32_t r_llc_proc_state_get(void *);
extern uint32_t r_llc_proc_state_set(void *, uint32_t, uint32_t);
extern uint32_t r_llc_proc_unreg(uint32_t, uint32_t);
extern void r_llc_proc_timer_set(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uint32_t r_assert_warn(uint32_t, uint32_t, const char *, uint32_t);
extern uint32_t r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern uint32_t r_lld_con_tx_len_update_for_intv(uint32_t, uint32_t);
extern uint32_t r_lld_con_param_update(uint32_t, uint32_t, uint32_t,
                                     uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_con_event_counter_get(uint32_t);
extern void r_llc_hci_con_upd_info_send_eco(uint32_t, uint32_t, void *);
extern void r_llc_hci_con_param_req_evt_send(uint32_t, uint32_t, uint32_t,
                                            uint32_t, uint32_t);
extern void r_llc_pref_param_compute_eco(uint32_t, void *);
extern void llc_ll_connection_param_rsp_pdu_send(uint32_t, void *);
extern void r_llc_ll_reject_ind_pdu_send(uint32_t, uint32_t, uint32_t, uint32_t);
extern unsigned char *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_ke_msg_send(void *);
extern void r_llc_loc_con_upd_proc_err_cb(void);
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");

/*
 * The listing shows the relocation to .LC0, but not the string bytes.
 * At link time, bind this name to the original .LC0 or an exact copy.
 */
extern const char llc_con_upd_assert_file[] __asm__("w59_llc_con_upd_LC0");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint8_t load8(const unsigned char *p, size_t off)
{
    return *(const volatile unsigned char *)(p + off);
}

static uint16_t load16(const unsigned char *p, size_t off)
{
    return *(const volatile alias_u16 *)(p + off);
}

static uint32_t load32(const unsigned char *p, size_t off)
{
    return *(const volatile alias_u32 *)(p + off);
}

static void store8(unsigned char *p, size_t off, uint8_t v)
{
    *(volatile unsigned char *)(p + off) = v;
}

static void store16(unsigned char *p, size_t off, uint16_t v)
{
    *(volatile alias_u16 *)(p + off) = v;
}

static void store32(unsigned char *p, size_t off, uint32_t v)
{
    *(volatile alias_u32 *)(p + off) = v;
}

uint32_t r_llc_rem_con_upd_proc_continue_hack(uint32_t link_id,
                                             uint32_t expected_state,
                                             uint32_t status)
{
    unsigned char *proc = r_llc_proc_get(link_id, 1);
    unsigned char *env = llc_env[link_id];
    uint32_t state;

    r_ble_log_internal_x2(0x404f0088u,
                          (expected_state << 24) | (link_id << 16) |
                              load16(env, 66),
                          status);

    if (expected_state == 11) {
        r_llc_proc_state_set(proc, link_id, 11);
        r_lld_con_tx_len_update_for_intv(link_id, load16(env, 14));
    }

    if (r_llc_proc_state_get(proc) != expected_state) {
        state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(0x804f0089u,
                              (expected_state << 16) | (state << 8) | link_id);
        state = r_llc_proc_state_get(proc);
        return r_assert_warn(state, expected_state, llc_con_upd_assert_file, 501);
    }

    state = r_llc_proc_state_get(proc);
    if (state == 9) {
        if (status != 0)
            goto complete;
        r_llc_proc_timer_set(link_id, 1, 0);
        store8(proc, 44, 1);
    } else if (state > 9 && (uint8_t)(state - 10u) <= 1u) {
        goto complete;
    } else if (state != 7 && state != 8) {
        state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(0x804f008au, (state << 8) | link_id);
        state = r_llc_proc_state_get(proc);
        return r_assert_param(link_id, state, llc_con_upd_assert_file, 628);
    }

    if (state != 8) {
        uint16_t minimum, current, maximum;

        store16(env, 66, load16(env, 66) | 0x10u);
        if (load8(proc, 44) != 0) {
            uint32_t a6 = load16(proc, 36);
            uint32_t a5 = load16(proc, 14);
            uint32_t a4 = load16(proc, 12);
            uint32_t a3 = load16(proc, 40);
            uint32_t a2 = load16(proc, 34);
            uint32_t a1 = load8(proc, 38);

            status = r_lld_con_param_update(link_id, a1, a2, a3, a4, a5, a6);
            if (status != 0)
                goto complete;
            return r_llc_proc_state_set(proc, link_id, 10);
        }

        minimum = load16(proc, 8);
        current = load16(env, 14);
        maximum = load16(proc, 10);
        if (current >= minimum && current <= maximum) {
            uint32_t requested = load32(proc, 12);
            uint32_t active = load32(env, 16);

            if (requested == active) {
                store16(proc, 8, current);
                store16(proc, 10, current);
                goto respond;
            }
        }

        {
            uint32_t a4 = load16(proc, 14);
            uint32_t a3 = load16(proc, 12);
            uint32_t result;

            r_llc_hci_con_param_req_evt_send(link_id, minimum, maximum, a3, a4);
            result = r_llc_proc_state_set(proc, link_id, 8);
            store8(proc, 46, 1);
            return result;
        }
    }

respond:
    if (status != 0) {
        r_llc_ll_reject_ind_pdu_send(link_id, 15, status, 0);
        goto unregister;
    }

    if ((load16(env, 66) & 1u) == 0) {
        store16(proc, 20, (uint16_t)r_lld_con_event_counter_get(link_id));
        r_llc_pref_param_compute_eco(link_id, proc);
        store16(proc, 22, load16(proc, 42));
        llc_ll_connection_param_rsp_pdu_send(link_id, proc);
        r_llc_proc_state_set(proc, link_id, 9);
        r_llc_proc_timer_set(link_id, 1, 1);
        return r_lld_con_tx_len_update_for_intv(link_id, load16(proc, 8));
    }

    {
        uint32_t task = (link_id << 8) | 1u;
        unsigned char *msg = r_ke_msg_alloc(267, task, task, 48);

        call_memcpy(msg + 4, proc + 4, 44);
        store32(msg, 0, (uint32_t)(uintptr_t)&r_llc_loc_con_upd_proc_err_cb);
        r_llc_proc_state_set(msg, link_id, 1);
        r_ke_msg_send(msg);
    }
    goto unregister;

complete:
    r_llc_hci_con_upd_info_send_eco(link_id, status, proc);
    store16(env, 66, load16(env, 66) & 0xffefu);

unregister:
    return r_llc_proc_unreg(link_id, 1);
}
