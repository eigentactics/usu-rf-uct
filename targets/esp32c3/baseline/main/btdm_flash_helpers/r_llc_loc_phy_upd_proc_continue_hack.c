/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* These declarations describe the RV32 register interface. For calls whose
 * a0 is forwarded to the caller, the result is declared as a full register. */
extern uint8_t *llc_env[];
extern const uint8_t co_phy_value_to_mask[];
extern const uint8_t co_phy_mask_to_value[];
extern const uint8_t co_phy_to_rate[];

extern uint8_t *r_llc_proc_get(uint32_t, uint32_t);
extern uint32_t r_llc_proc_state_get(const void *);
extern uint32_t r_llc_proc_state_set(void *, uint32_t, uint32_t);
extern void r_llc_proc_timer_set(uint32_t, uint32_t, uint32_t);
extern uint32_t r_llc_proc_unreg(uint32_t, uint32_t);

extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uint32_t r_assert_warn(uint32_t, uint32_t, const char *, uint32_t);
extern uint32_t r_assert_param(uint32_t, uint32_t, const char *, uint32_t);

extern void r_lld_con_tx_len_update_for_rate(uint32_t, uint32_t);
extern uint32_t r_lld_con_event_counter_get(uint32_t);
extern uint32_t r_lld_con_phys_update(uint32_t, uint32_t, uint32_t, uint32_t);
extern void llc_ll_phy_req_pdu_send(uint32_t, uint32_t, uint32_t);
extern uint32_t llc_llcp_phy_upd_ind_pdu_send(uint32_t, uint32_t, uint32_t,
                                            uint32_t);
extern void r_llc_hci_le_phy_upd_cmp_evt_send(uint32_t, uint32_t, uint32_t,
                                            uint32_t);
extern void r_llc_dl_chg_check(uint32_t, uint32_t, uint32_t);

/* The listing does not include the bytes of .LC0. Override this literal
 * with the archive's exact string if assertion diagnostics must match. */
#ifndef LLC_PHY_UPD_ASSERT_FILE
#define LLC_PHY_UPD_ASSERT_FILE "llc_phy_upd.c"
#endif
static const char phy_upd_assert_file[] = LLC_PHY_UPD_ASSERT_FILE;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(base, off)  (*(volatile uint8_t *)((base) + (off)))
#define U16(base, off) (*(volatile alias_u16 *)((base) + (off)))
#define U32(base, off) (*(volatile alias_u32 *)((base) + (off)))

enum {
    ENV_INTERVAL = 16,
    ENV_TX_PHY = 28,
    ENV_RX_PHY = 29,
    ENV_PHY_OPTIONS = 36,
    ENV_TX_PREF = 38,
    ENV_RX_PREF = 39,
    ENV_FLAGS = 66,
    ENV_FLAGS_69 = 69
};

enum {
    PROC_INSTANT = 8,
    PROC_TX_PREF = 10,
    PROC_RX_PREF = 11,
    PROC_FIRST_MASK = 12,
    PROC_SECOND_MASK = 13,
    PROC_HOST_REQ = 14,
    PROC_SYMMETRIC = 15,
    PROC_PHY_OPTIONS = 16
};

static uint8_t select_phy_mask(uint8_t pref, uint8_t current_phy)
{
    if (pref & co_phy_value_to_mask[current_phy])
        return 0;
    if (pref & 2u)
        return 2;
    if (pref & 1u)
        return 1;
    return 4;
}

static uint8_t effective_phy(const uint8_t *proc, unsigned mask_offset,
                             const uint8_t *env, unsigned phy_offset)
{
    uint8_t mask = U8(proc, mask_offset);
    return mask ? co_phy_mask_to_value[mask] : U8(env, phy_offset);
}

static uint32_t tx_rate_for_phy(uint8_t phy, const uint8_t *proc)
{
    uint32_t rate = co_phy_to_rate[phy];
    if (phy == 3 && U16(proc, PROC_PHY_OPTIONS) == 2)
        rate = 2;
    return rate;
}

uint32_t r_llc_loc_phy_upd_proc_continue_hack(uint32_t link_id,
                                             uint32_t expected_state,
                                             uint32_t status)
{
    uint8_t *env = llc_env[link_id];
    uint8_t *proc = r_llc_proc_get(link_id, 0);
    uint32_t flags = U16(env, ENV_FLAGS);
    uint8_t old_tx = U8(env, ENV_TX_PHY);
    uint8_t old_rx = U8(env, ENV_RX_PHY);

    r_ble_log_internal_x2(0x404f00b8u,
                         flags | (link_id << 16) | (expected_state << 24),
                         status);

    if (status != 0) {
        r_llc_proc_timer_set(link_id, 0, 0);
        goto reset_tx_length;
    }

    if (r_llc_proc_state_get(proc) != expected_state) {
        uint32_t actual = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(0x804f00b9u,
                             link_id | (actual << 8) | (expected_state << 16));
        actual = r_llc_proc_state_get(proc);
        return r_assert_warn(actual, expected_state, phy_upd_assert_file, 161);
    }

    switch (r_llc_proc_state_get(proc)) {
    case 0: {
        uint16_t initial_flags = U16(env, ENV_FLAGS);
        uint8_t rx_phy = U8(env, ENV_RX_PHY);
        uint16_t previous_options = U16(env, ENV_PHY_OPTIONS);
        U16(env, ENV_FLAGS) = initial_flags | 16u;

        uint8_t rx_pref = U8(proc, PROC_RX_PREF);
        U8(env, ENV_RX_PREF) = rx_pref;
        uint8_t tx_pref = U8(proc, PROC_TX_PREF);
        uint8_t rx_mask = co_phy_value_to_mask[rx_phy];
        U8(env, ENV_TX_PREF) = tx_pref;
        uint16_t options = U16(proc, PROC_PHY_OPTIONS);
        U16(env, ENV_PHY_OPTIONS) = options;

        if ((rx_mask & rx_pref) != 0) {
            uint8_t tx_phy = U8(env, ENV_TX_PHY);
            if ((co_phy_value_to_mask[tx_phy] & tx_pref) != 0) {
                if (tx_phy != 3 || options == 0 || options == previous_options)
                    goto finish;

                uint32_t rx_rate = co_phy_to_rate[rx_phy];
                uint32_t tx_rate = options == 2 ? 2u : 3u;
                uint32_t instant = r_lld_con_event_counter_get(link_id);
                U16(proc, PROC_INSTANT) = (uint16_t)instant;
                status = r_lld_con_phys_update(link_id, tx_rate, rx_rate,
                                               instant);
                if (status == 0)
                    return r_llc_proc_state_set(proc, link_id, 4);

                U16(proc, PROC_INSTANT) = 0;
                U16(proc, PROC_FIRST_MASK) = 0;
                goto finish;
            }
        }

        llc_ll_phy_req_pdu_send(link_id, tx_pref, rx_pref);
        r_llc_proc_timer_set(link_id, 0, 1);
        if (U16(env, ENV_FLAGS) & 1u)
            return r_llc_proc_state_set(proc, link_id, 2);

        tx_pref = U8(proc, PROC_TX_PREF);
        uint32_t rate;
        if (tx_pref & 4u)
            rate = U16(proc, PROC_PHY_OPTIONS) == 2 ? 2u : 3u;
        else
            rate = (~(uint32_t)tx_pref) & 1u;
        r_lld_con_tx_len_update_for_rate(link_id, rate);
        return r_llc_proc_state_set(proc, link_id, 3);
    }

    case 2:
        r_llc_proc_timer_set(link_id, 0, 0);
        /* fall through */
    case 1: {
        uint8_t pref = U8(proc, PROC_TX_PREF);
        if (pref != 0)
            U8(proc, PROC_FIRST_MASK) =
                select_phy_mask(pref, U8(env, ENV_TX_PHY));

        pref = U8(proc, PROC_RX_PREF);
        if (pref != 0)
            U8(proc, PROC_SECOND_MASK) =
                select_phy_mask(pref, U8(env, ENV_RX_PHY));

        if (U8(proc, PROC_SYMMETRIC) != 0) {
            uint8_t tx_phy = effective_phy(proc, PROC_FIRST_MASK, env, ENV_TX_PHY);
            uint8_t rx_phy = effective_phy(proc, PROC_SECOND_MASK, env, ENV_RX_PHY);
            if (tx_phy != rx_phy)
                U16(proc, PROC_FIRST_MASK) = 0;
        }

        int pending = 0;
        if (U16(proc, PROC_FIRST_MASK) != 0) {
            uint8_t tx_phy = effective_phy(proc, PROC_FIRST_MASK, env, ENV_TX_PHY);
            uint32_t tx_rate = tx_rate_for_phy(tx_phy, proc);
            uint8_t rx_phy = effective_phy(proc, PROC_SECOND_MASK, env, ENV_RX_PHY);
            uint32_t rx_rate = co_phy_to_rate[rx_phy];
            uint32_t counter = r_lld_con_event_counter_get(link_id);
            uint16_t instant = (uint16_t)(counter + U16(env, ENV_INTERVAL) + 9u);
            U16(proc, PROC_INSTANT) = instant;
            status = r_lld_con_phys_update(link_id, tx_rate, rx_rate, instant);
            if (status == 0) {
                (void)r_llc_proc_state_set(proc, link_id, 4);
                pending = 1;
            } else {
                U16(proc, PROC_INSTANT) = 0;
                U16(proc, PROC_FIRST_MASK) = 0;
            }
        }

        uint16_t instant = U16(proc, PROC_INSTANT);
        uint8_t second = U8(proc, PROC_SECOND_MASK);
        uint8_t first = U8(proc, PROC_FIRST_MASK);
        uint32_t result =
            llc_llcp_phy_upd_ind_pdu_send(link_id, first, second, instant);
        if (pending)
            return result;
        goto finish;
    }

    case 3: {
        r_llc_proc_timer_set(link_id, 0, 0);
        if (U16(proc, PROC_FIRST_MASK) == 0)
            goto reset_tx_length;

        uint8_t tx_phy = effective_phy(proc, PROC_SECOND_MASK, env, ENV_TX_PHY);
        uint32_t tx_rate = tx_rate_for_phy(tx_phy, proc);
        uint8_t rx_phy = effective_phy(proc, PROC_FIRST_MASK, env, ENV_RX_PHY);
        uint16_t instant = U16(proc, PROC_INSTANT);
        uint32_t rx_rate = co_phy_to_rate[rx_phy];
        status = r_lld_con_phys_update(link_id, tx_rate, rx_rate, instant);
        if (status == 0)
            return r_llc_proc_state_set(proc, link_id, 4);

        uint8_t second = U8(proc, PROC_SECOND_MASK);
        uint8_t first = U8(proc, PROC_FIRST_MASK);
        r_ble_log_internal_x1(0x804f00bau,
                             link_id | (status << 8) |
                             ((uint32_t)second << 16) | ((uint32_t)first << 24));
        first = U8(proc, PROC_FIRST_MASK);
        second = U8(proc, PROC_SECOND_MASK);
        (void)r_assert_param(second, first, phy_upd_assert_file, 425);
        goto finish;
    }

    case 4: {
        uint8_t mask = U8(proc, PROC_FIRST_MASK);
        uint16_t role_flags = U16(env, ENV_FLAGS);
        if (mask != 0)
            U8(env, (role_flags & 1u) ? ENV_TX_PHY : ENV_RX_PHY) =
                co_phy_mask_to_value[mask];

        mask = U8(proc, PROC_SECOND_MASK);
        if (mask != 0)
            U8(env, (role_flags & 1u) ? ENV_RX_PHY : ENV_TX_PHY) =
                co_phy_mask_to_value[mask];
        goto finish;
    }

    default: {
        uint32_t actual = r_llc_proc_state_get(proc);
        return r_assert_param(link_id, actual, phy_upd_assert_file, 465);
    }
    }

reset_tx_length:
    r_lld_con_tx_len_update_for_rate(link_id, 4);

finish:
    U16(env, ENV_FLAGS) = (uint16_t)(U16(env, ENV_FLAGS) & ~16u);
    if ((U32(proc, PROC_FIRST_MASK) & 0x00ffffffu) != 0) {
        uint8_t rx_phy = U8(env, ENV_RX_PHY);
        uint8_t tx_phy = U8(env, ENV_TX_PHY);
        r_llc_hci_le_phy_upd_cmp_evt_send(link_id, status, tx_phy, rx_phy);
        r_llc_dl_chg_check(link_id, old_tx, old_rx);
        if (U8(proc, PROC_HOST_REQ) != 0)
            U8(env, ENV_FLAGS_69) = (uint8_t)(U8(env, ENV_FLAGS_69) & ~64u);
    }
    return r_llc_proc_unreg(link_id, 0);
}
