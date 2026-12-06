/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * RV32 ILP32 ABI: the original exits through tail calls. Word return
 * declarations on those callees forward a0 without imposing a narrower
 * return type.
 *
 * The disassembly identifies the assertion string only as the object-local
 * symbol .LC0. The link must expose that original constant under
 * llc_phy_upd_assert_file; its contents cannot be recovered from this text.
 * If llc_ll_phy_rsp_pdu_send is local in the archive member, the link must
 * expose that helper as well.
 */
extern uint8_t *volatile llc_env[];
extern const volatile uint8_t co_phy_to_rate[];
extern const volatile uint8_t co_phy_mask_to_value[];
extern const char llc_phy_upd_assert_file[] __asm__("w59_llc_phy_upd_LC0");

extern uint8_t *r_llc_proc_get(uint32_t, uint32_t);
extern uint32_t r_llc_proc_state_get(const void *);
extern uint32_t r_llc_proc_state_set(void *, uint32_t, uint32_t);
extern uint32_t r_llc_proc_timer_set(uint32_t, uint32_t, uint32_t);
extern uint32_t r_llc_proc_unreg(uint32_t, uint32_t);
extern void r_lld_con_tx_len_update_for_rate(uint32_t, uint32_t);
extern uint32_t r_lld_con_phys_update(uint32_t, uint32_t, uint32_t, uint32_t);
extern void llc_ll_phy_rsp_pdu_send(uint32_t, uint32_t, uint32_t);
extern void r_llc_hci_le_phy_upd_cmp_evt_send(uint32_t, uint32_t,
                                            uint32_t, uint32_t);
extern void r_llc_dl_chg_check(uint32_t, uint32_t, uint32_t);
extern uint8_t *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_ke_msg_send(void *);
extern void r_llc_loc_phy_upd_proc_err_cb(void);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern uint32_t r_assert_warn(uint32_t, uint32_t, const char *, uint32_t);
extern uint32_t r_assert_param(uint32_t, uint32_t, const char *, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t load16(const uint8_t *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline void store8(uint8_t *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

uint32_t r_llc_rem_phy_upd_proc_continue(uint32_t link_id,
                                        uint32_t expected_state,
                                        uint32_t status)
{
    uint8_t *env = llc_env[link_id];
    uint8_t *proc = r_llc_proc_get(link_id, 1);
    uint8_t old_tx_phy = load8(env + 28);
    uint8_t old_rx_phy = load8(env + 29);
    uint16_t flags;
    uint32_t state;

    if (status != 0)
        goto reset_tx_length;

    state = r_llc_proc_state_get(proc);
    if (state != expected_state) {
        state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(UINT32_C(0x804f00bc),
                             (expected_state << 16) | (state << 8) | link_id);
        state = r_llc_proc_state_get(proc);
        return r_assert_warn(state, expected_state, llc_phy_upd_assert_file, 633);
    }

    switch (r_llc_proc_state_get(proc)) {
    case 5: {
        uint8_t mask;
        uint32_t rate;

        flags = load16(env + 66);
        store16(env + 66, (uint16_t)(flags | 16u));

        if (flags & 1u) {
            uint32_t task = (link_id << 8) | 1u;
            uint8_t *msg = r_ke_msg_alloc(270, task, task, 20);

            store8(msg + 4, 9);
            r_llc_proc_state_set(msg, link_id, 1);
            store32(msg, (uint32_t)(uintptr_t)&r_llc_loc_phy_upd_proc_err_cb);

            mask = load8(proc + 10);
            mask &= load8(env + 38);
            store8(msg + 10, mask);

            mask = load8(env + 39);
            mask &= load8(proc + 11);
            store8(msg + 11, mask);

            store16(msg + 16, load16(env + 36));
            mask = load8(proc + 15);
            store8(msg + 14, 0);
            store8(msg + 15, mask);
            r_ke_msg_send(msg);
            goto finish;
        }

        mask = load8(proc + 10);
        mask &= load8(env + 38);
        if (mask & 4u)
            rate = load16(env + 36) == 2 ? 2u : 3u;
        else
            rate = ((uint32_t)mask ^ 1u) & 1u;

        r_lld_con_tx_len_update_for_rate(link_id, rate);
        r_llc_proc_state_set(proc, link_id, 6);
        {
            uint8_t rx_mask = load8(env + 39);
            uint8_t tx_mask = load8(env + 38);
            llc_ll_phy_rsp_pdu_send(link_id, tx_mask, rx_mask);
        }
        return r_llc_proc_timer_set(link_id, 1, 1);
    }

    case 6: {
        uint8_t tx_mask, rx_mask, tx_phy, rx_phy, tx_rate, rx_rate;
        uint16_t instant;

        r_llc_proc_timer_set(link_id, 1, 0);
        if (load16(proc + 12) == 0)
            goto reset_tx_length;

        tx_mask = load8(proc + 13);
        tx_phy = tx_mask ? co_phy_mask_to_value[tx_mask] : load8(env + 28);
        tx_rate = co_phy_to_rate[tx_phy];
        if (tx_phy == 3 && load16(proc + 16) == 2)
            tx_rate = 2;

        rx_mask = load8(proc + 12);
        rx_phy = rx_mask ? co_phy_mask_to_value[rx_mask] : load8(env + 29);
        instant = load16(proc + 8);
        rx_rate = co_phy_to_rate[rx_phy];

        status = r_lld_con_phys_update(link_id, tx_rate, rx_rate, instant);
        if (status == 0)
            return r_llc_proc_state_set(proc, link_id, 7);

        tx_mask = load8(proc + 13);
        rx_mask = load8(proc + 12);
        r_ble_log_internal_x1(UINT32_C(0x804f00bd),
                             ((uint32_t)tx_mask << 16) |
                             ((uint32_t)rx_mask << 24) |
                             (status << 8) | link_id);
        rx_mask = load8(proc + 12);
        tx_mask = load8(proc + 13);
        r_assert_param(tx_mask, rx_mask, llc_phy_upd_assert_file, 743);
        goto finish;
    }

    case 7: {
        uint8_t mask = load8(proc + 12);
        if (mask != 0)
            store8(env + 29, co_phy_mask_to_value[mask]);

        mask = load8(proc + 13);
        if (mask != 0)
            store8(env + 28, co_phy_mask_to_value[mask]);
        goto finish;
    }

    default:
        state = r_llc_proc_state_get(proc);
        return r_assert_param(link_id, state, llc_phy_upd_assert_file, 768);
    }

reset_tx_length:
    r_lld_con_tx_len_update_for_rate(link_id, 4);

finish:
    flags = load16(env + 66);
    if ((flags & 1u) == 0) {
        store16(env + 66, (uint16_t)(flags & ~16u));
        if (load16(proc + 12) != 0) {
            uint8_t tx_phy = load8(env + 28);
            uint8_t rx_phy = load8(env + 29);
            r_llc_hci_le_phy_upd_cmp_evt_send(link_id, status, tx_phy, rx_phy);
            r_llc_dl_chg_check(link_id, old_tx_phy, old_rx_phy);
        }
    }
    return r_llc_proc_unreg(link_id, 1);
}
