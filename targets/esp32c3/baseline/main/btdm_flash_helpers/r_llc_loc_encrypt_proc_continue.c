/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * RV32 ILP32 register-level interface. The return word preserves a0 from
 * the final call, even on paths where that callee has no C return value.
 */
typedef uint32_t rv_word;
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef void (*ack_handler_t)(void);

extern uint8_t *volatile llc_env[];

extern uint8_t *r_llc_proc_get(rv_word, rv_word);
extern rv_word r_llc_proc_state_get(uint8_t *);
extern rv_word r_llc_proc_state_set(uint8_t *, rv_word, rv_word);
extern rv_word r_llc_proc_unreg(rv_word, rv_word);
extern rv_word r_llc_proc_timer_set(rv_word, rv_word, rv_word);
extern void r_llc_proc_timer_pause_set(rv_word, rv_word, rv_word);
extern rv_word r_llc_llcp_state_set(rv_word, rv_word, rv_word);
extern void r_llc_disconnect(rv_word, rv_word, rv_word);
extern const uint8_t *r_sdk_config_get_opts(void);
extern void r_lld_con_data_flow_set(rv_word, rv_word);
extern void r_llc_le_ping_restart_hack(rv_word);
extern void r_llc_hci_enc_evt_send(rv_word, rv_word, rv_word);
extern void r_lld_con_rx_enc(rv_word, rv_word);
extern void r_lld_con_tx_enc(rv_word, rv_word);
extern void r_lld_con_enc_key_load(rv_word, uint8_t *, uint8_t *);
extern void r_llc_iv_skd_rand_gen(rv_word);
extern void r_llc_sk_gen(rv_word, uint8_t *, uint8_t *);
extern void llc_ll_pause_enc_req_pdu_send(rv_word);
extern void r_llc_ll_pause_enc_rsp_ack_handler(void);
extern void llc_ll_pause_enc_rsp_pdu_send(rv_word, ack_handler_t);
extern void llc_ll_enc_req_pdu_send(rv_word, rv_word, uint8_t *,
                                    uint8_t *, uint8_t *);
extern void llc_ll_start_enc_rsp_pdu_send(rv_word, ack_handler_t);
extern rv_word r_assert_param(rv_word, rv_word, const char *, rv_word);

rv_word r_llc_loc_encrypt_proc_continue(rv_word link_id,
                                      rv_word expected_state,
                                      rv_word status)
{
    uint8_t *const env = llc_env[link_id];
    uint8_t *const proc = r_llc_proc_get(link_id, 0);
    const rv_word state = r_llc_proc_state_get(proc);
    volatile alias_u16 *const flags =
        (volatile alias_u16 *)(env + 66);

    if (state != expected_state) {
        if (expected_state != 9 ||
            !(status == 8 || status == 19 || status == 34 ||
              (status == 6 && (state == 4 || state == 5)) ||
              (status == 26 && state == 4))) {
            r_llc_disconnect(link_id, 61, 1);
            status = 61;
        }
        goto finish;
    }

    switch (expected_state) {
    case 0:
        r_lld_con_data_flow_set(link_id, 0);
        if (proc[58] != 0) {
            llc_ll_pause_enc_req_pdu_send(link_id);
            r_llc_proc_state_set(proc, link_id, 1);
            return r_llc_llcp_state_set(link_id, 1, 1);
        }
        r_llc_iv_skd_rand_gen(link_id);
        return r_llc_proc_state_set(proc, link_id, 3);

    case 1:
        r_llc_llcp_state_set(link_id, 0, 1);
        r_llc_proc_timer_pause_set(link_id, 1, 1);
        r_llc_proc_timer_set(link_id, 0, 0);
        r_lld_con_rx_enc(link_id, 0);
        r_lld_con_tx_enc(link_id, 0);
        llc_ll_pause_enc_rsp_pdu_send(link_id,
                                     r_llc_ll_pause_enc_rsp_ack_handler);
        return r_llc_proc_state_set(proc, link_id, 2);

    case 2:
        r_llc_iv_skd_rand_gen(link_id);
        return r_llc_proc_state_set(proc, link_id, 3);

    case 3:
        llc_ll_enc_req_pdu_send(link_id,
                               *(const alias_u16 *)(proc + 56),
                               proc + 8, proc + 40, proc + 32);
        r_llc_proc_state_set(proc, link_id, 4);
        r_llc_proc_timer_set(link_id, 0, 1);
        return r_llc_llcp_state_set(link_id, proc[58] != 0 ? 2 : 1, 2);

    case 4:
        r_llc_llcp_state_set(link_id, 0, 2);
        r_llc_proc_timer_pause_set(link_id, 1, 1);
        r_llc_proc_state_set(proc, link_id, 5);
        return r_llc_proc_timer_set(link_id, 0, 1);

    case 5:
        r_llc_sk_gen(link_id, proc + 16, proc + 40);
        r_llc_proc_state_set(proc, link_id, 6);
        return r_llc_proc_timer_set(link_id, 0, 0);

    case 6: {
        rv_word result;
        r_lld_con_enc_key_load(link_id, proc + 16, proc + 32);
        r_lld_con_rx_enc(link_id, 1);
        r_lld_con_tx_enc(link_id, 1);
        llc_ll_start_enc_rsp_pdu_send(link_id, 0);
        r_llc_proc_state_set(proc, link_id, 8);
        result = r_llc_proc_timer_set(link_id, 0, 1);
        *flags = (uint16_t)(*flags | 0x0200u);
        return result;
    }

    case 8:
        r_llc_proc_timer_set(link_id, 0, 0);
        goto finish;

    default:
        /* Invalid state: the supplied listing does not include .LC0. */
        return r_assert_param(link_id, expected_state, "llc_encrypt.c", 684);
    }

finish:
    {
        const uint8_t *const opts = r_sdk_config_get_opts();

        if (link_id < opts[13]) {
            const uint8_t *const current_env = llc_env[link_id];

            if (current_env != 0 && (current_env[68] & 3u) != 3u) {
                volatile uint8_t *const flow_flags = env + 69;
                *flow_flags = (uint8_t)(*flow_flags & 0xf7u);
                r_lld_con_data_flow_set(link_id, 1);
                r_llc_llcp_state_set(link_id, 2, 0);
                r_llc_proc_timer_pause_set(link_id, 1, 0);
                *flags = (uint16_t)((*flags & 0xffdfu) |
                                    (status == 0 ? 0x0020u : 0u));
                r_llc_le_ping_restart_hack(link_id);
            }
        }

        r_llc_hci_enc_evt_send(link_id, status, proc[58]);
        const rv_word result = r_llc_proc_unreg(link_id, 0);
        *flags = (uint16_t)(*flags & 0xfdffu);
        return result;
    }
}
