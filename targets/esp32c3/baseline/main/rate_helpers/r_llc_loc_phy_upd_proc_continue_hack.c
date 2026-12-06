/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern uint8_t co_phy_value_to_mask[];
extern uint8_t co_phy_mask_to_value[];
extern uint8_t co_phy_to_rate[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern void llc_ll_phy_req_pdu_send(uint32_t, uint32_t, uint32_t);
extern uint32_t llc_llcp_phy_upd_ind_pdu_send(uint32_t, uint32_t,
                                            uint32_t, uint32_t);

/* The firmware records contain aligned little-endian fields at fixed offsets. */
typedef uint16_t phy_u16 __attribute__((__may_alias__));
typedef uint32_t phy_u32 __attribute__((__may_alias__));

#define U8(p, off)  (*(volatile uint8_t *)((p) + (off)))
#define U16(p, off) (*(volatile phy_u16 *)((p) + (off)))
#define U32(p, off) (*(volatile phy_u32 *)((p) + (off)))

typedef uint32_t (*word1_fn)(uint32_t);
typedef uint32_t (*word2_fn)(uint32_t, uint32_t);
typedef uint32_t (*word3_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*word4_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*diag_fn)(uint32_t, uint32_t, const char *, uint32_t);

#define IP(off, type) ((type)(uintptr_t)r_ip_funcs_p[(off) / 4u])
#define PLF(off) ((diag_fn)(uintptr_t)r_plf_funcs_p[(off) / 4u])

static uint8_t select_phy_mask(uint8_t requested, uint8_t current)
{
    if (requested & co_phy_value_to_mask[current])
        return 0;
    if (requested & 2u)
        return 2;
    return (requested & 1u) ? 1 : 4;
}

uint32_t r_llc_loc_phy_upd_proc_continue_hack(uint32_t link_id,
                                              uint32_t expected_state,
                                              uint32_t status)
{
    static const char source_file[] = "llc_phy_upd.c";
    uint8_t *env = (uint8_t *)(uintptr_t)U32(llc_env, link_id * 4u);
    uint32_t proc_word = IP(1652, word2_fn)(link_id, 0);
    uint8_t *proc = (uint8_t *)(uintptr_t)proc_word;
    uint8_t old_tx = U8(env, 28);
    uint8_t old_rx = U8(env, 29);
    uint32_t state;

    if (status != 0) {
        IP(1676, word3_fn)(link_id, 0, 0);
        goto reset_rate;
    }

    state = IP(1664, word1_fn)(proc_word);
    if (state != expected_state) {
        diag_fn report = PLF(16);
        state = IP(1664, word1_fn)(proc_word);
        return report(state, expected_state, source_file, 161);
    }

    state = IP(1664, word1_fn)(proc_word);
    switch (state) {
    case 0: {
        uint16_t flags = U16(env, 66);
        uint8_t rx_phy = U8(env, 29);
        uint16_t old_options = U16(env, 36);
        U16(env, 66) = flags | 16u;

        uint8_t rx_mask = U8(proc, 11);
        U8(env, 39) = rx_mask;
        uint8_t tx_mask = U8(proc, 10);
        uint8_t rx_current_mask = co_phy_value_to_mask[rx_phy];
        U8(env, 38) = tx_mask;
        uint16_t options = U16(proc, 16);
        U16(env, 36) = options;

        if ((rx_mask & rx_current_mask) != 0) {
            uint8_t tx_phy = U8(env, 28);
            if ((tx_mask & co_phy_value_to_mask[tx_phy]) != 0) {
                if (tx_phy == 3 && options != 0 && options != old_options) {
                    uint32_t rx_rate = co_phy_to_rate[rx_phy];
                    uint32_t tx_rate = options == 2 ? 2u : 3u;
                    uint32_t instant = IP(824, word1_fn)(link_id);
                    U16(proc, 8) = (uint16_t)instant;
                    status = IP(892, word4_fn)(link_id, tx_rate, rx_rate,
                                               instant);
                    if (status == 0)
                        goto advance_to_four;
                    U16(proc, 8) = 0;
                    U16(proc, 12) = 0;
                }
                goto finish;
            }
        }

        llc_ll_phy_req_pdu_send(link_id, tx_mask, rx_mask);
        IP(1676, word3_fn)(link_id, 0, 1);
        if (U16(env, 66) & 1u)
            return IP(1668, word3_fn)(proc_word, link_id, 2);

        tx_mask = U8(proc, 10);
        uint32_t rate = (tx_mask & 4u) ? (U16(proc, 16) == 2 ? 2u : 3u)
                                      : ((~(uint32_t)tx_mask) & 1u);
        IP(972, word2_fn)(link_id, rate);
        return IP(1668, word3_fn)(proc_word, link_id, 3);
    }

    case 1:
    case 2: {
        if (state == 2)
            IP(1676, word3_fn)(link_id, 0, 0);

        uint8_t mask = U8(proc, 10);
        if (mask != 0)
            U8(proc, 12) = select_phy_mask(mask, U8(env, 28));
        mask = U8(proc, 11);
        if (mask != 0)
            U8(proc, 13) = select_phy_mask(mask, U8(env, 29));

        if (U8(proc, 15) != 0) {
            uint8_t tx = U8(proc, 12);
            uint8_t tx_phy = tx ? co_phy_mask_to_value[tx] : U8(env, 28);
            uint8_t rx = U8(proc, 13);
            uint8_t rx_phy = rx ? co_phy_mask_to_value[rx] : U8(env, 29);
            if (tx_phy != rx_phy)
                U16(proc, 12) = 0;
        }

        int pending = 0;
        if (U16(proc, 12) != 0) {
            uint8_t tx = U8(proc, 12);
            uint8_t tx_phy = tx ? co_phy_mask_to_value[tx] : U8(env, 28);
            uint32_t tx_rate = co_phy_to_rate[tx_phy];
            if (tx_phy == 3 && U16(proc, 16) == 2)
                tx_rate = 2;

            uint8_t rx = U8(proc, 13);
            uint8_t rx_phy = rx ? co_phy_mask_to_value[rx] : U8(env, 29);
            uint32_t rx_rate = co_phy_to_rate[rx_phy];
            uint32_t now = IP(824, word1_fn)(link_id);
            uint16_t instant = (uint16_t)(now + U16(env, 16) + 9u);
            U16(proc, 8) = instant;

            status = IP(892, word4_fn)(link_id, tx_rate, rx_rate, instant);
            if (status == 0) {
                IP(1668, word3_fn)(proc_word, link_id, 4);
                pending = 1;
            } else {
                U16(proc, 8) = 0;
                U16(proc, 12) = 0;
            }
        }

        uint16_t instant = U16(proc, 8);
        uint8_t rx_mask = U8(proc, 13);
        uint8_t tx_mask = U8(proc, 12);
        uint32_t result =
            llc_llcp_phy_upd_ind_pdu_send(link_id, tx_mask, rx_mask, instant);
        if (pending)
            return result;
        goto finish;
    }

    case 3: {
        IP(1676, word3_fn)(link_id, 0, 0);
        if (U16(proc, 12) == 0)
            goto reset_rate;

        uint8_t tx = U8(proc, 13);
        uint8_t tx_phy = tx ? co_phy_mask_to_value[tx] : U8(env, 28);
        uint32_t tx_rate = co_phy_to_rate[tx_phy];
        if (tx_phy == 3 && U16(proc, 16) == 2)
            tx_rate = 2;

        uint8_t rx = U8(proc, 12);
        uint8_t rx_phy = rx ? co_phy_mask_to_value[rx] : U8(env, 29);
        uint16_t instant = U16(proc, 8);
        uint32_t rx_rate = co_phy_to_rate[rx_phy];
        status = IP(892, word4_fn)(link_id, tx_rate, rx_rate, instant);
        if (status == 0)
            goto advance_to_four;

        diag_fn report = PLF(12);
        uint8_t first = U8(proc, 12);
        uint8_t second = U8(proc, 13);
        report(second, first, source_file, 425);
        goto finish;
    }

    case 4: {
        uint8_t first = U8(proc, 12);
        uint16_t flags = U16(env, 66);
        if (first != 0)
            U8(env, (flags & 1u) ? 28 : 29) = co_phy_mask_to_value[first];
        uint8_t second = U8(proc, 13);
        if (second != 0)
            U8(env, (flags & 1u) ? 29 : 28) = co_phy_mask_to_value[second];
        goto finish;
    }

    default: {
        diag_fn report = PLF(12);
        state = IP(1664, word1_fn)(proc_word);
        return report(link_id, state, source_file, 465);
    }
    }

advance_to_four:
    return IP(1668, word3_fn)(proc_word, link_id, 4);

reset_rate:
    IP(972, word2_fn)(link_id, 4);

finish:
    U16(env, 66) = (uint16_t)(U16(env, 66) & ~16u);
    if ((U32(proc, 12) & UINT32_C(0x00ffffff)) != 0) {
        word4_fn notify = IP(1604, word4_fn);
        uint8_t rx_phy = U8(env, 29);
        uint8_t tx_phy = U8(env, 28);
        notify(link_id, status, tx_phy, rx_phy);
        IP(1600, word3_fn)(link_id, old_tx, old_rx);
        if (U8(proc, 14) != 0)
            U8(env, 69) = (uint8_t)(U8(env, 69) & ~64u);
    }
    return IP(1680, word2_fn)(link_id, 0);
}
