/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t r_lld_adv_ext_pkt_prepare_set_hack[];
extern uint8_t r_lld_adv_ext_chain_none_construct_hack[];
extern uint8_t r_lld_adv_ext_chain_scannable_construct_hack[];
extern uint8_t r_lld_adv_pkt_rx_send_scan_req_evt_hack[];
extern uint8_t r_lld_per_adv_sched_hack[];
extern uint8_t r_lld_per_adv_frm_isr_hack[];
extern uint8_t r_lld_per_adv_data_update_hack[];
extern uint8_t r_lld_ext_adv_dynamic_aux_pti_process_eco[];
extern uint8_t r_lld_ch_idx_get_hack[];

uint32_t ble_ext_adv_funcs_reset(void)
{
    /* The original leaves the incoming return register unchanged. */
    register uint32_t incoming_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(incoming_a0) : : "memory");

    void *volatile *const table = r_ip_funcs_p;

    table[474] = r_lld_adv_ext_pkt_prepare_set_hack;
    table[475] = r_lld_adv_ext_chain_none_construct_hack;
    table[477] = r_lld_adv_ext_chain_scannable_construct_hack;
    table[115] = r_lld_adv_pkt_rx_send_scan_req_evt_hack;
    table[192] = r_lld_per_adv_sched_hack;
    table[188] = r_lld_per_adv_frm_isr_hack;
    table[182] = r_lld_per_adv_data_update_hack;
    table[472] = r_lld_ext_adv_dynamic_aux_pti_process_eco;
    table[543] = r_lld_ext_adv_dynamic_aux_pti_process_eco;
    table[140] = r_lld_ch_idx_get_hack;

    return incoming_a0;
}
