/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t r_lld_adv_start_update_filter_policy_hack[];
extern uint8_t r_lld_adv_adv_data_update_hack[];
extern uint8_t r_lld_adv_scan_rsp_data_update_hack[];
extern uint8_t r_lld_adv_start_schedule_asap_hack[];
extern uint8_t r_llm_adv_set_release_hack[];
extern uint8_t r_lld_adv_scan_rsp_data_set_hack[];
extern uint8_t r_lld_adv_pkt_rx_connect_ind_hack[];
extern uint8_t r_lld_adv_evt_canceled_cbk_hack[];
extern uint8_t r_lld_adv_end_hack[];
extern uint8_t r_lld_adv_adv_data_set_hack[];
extern uint8_t r_lld_adv_frm_isr_eco[];
extern uint8_t r_lld_adv_start_eco[];

uint32_t ble_42_adv_funcs_reset(void)
{
    /* The original leaves the incoming RV32 return register unchanged. */
    register uint32_t entry_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(entry_a0) : : "memory");
    uint32_t result = entry_a0;

    void *volatile *table = r_ip_funcs_p;

    table[1924 / 4] = r_lld_adv_start_update_filter_policy_hack;
    table[384 / 4] = r_lld_adv_adv_data_update_hack;
    table[476 / 4] = r_lld_adv_scan_rsp_data_update_hack;
    table[1928 / 4] = r_lld_adv_start_schedule_asap_hack;
    table[1360 / 4] = r_llm_adv_set_release_hack;
    table[472 / 4] = r_lld_adv_scan_rsp_data_set_hack;
    table[456 / 4] = r_lld_adv_pkt_rx_connect_ind_hack;
    table[420 / 4] = r_lld_adv_evt_canceled_cbk_hack;
    table[416 / 4] = r_lld_adv_end_hack;
    table[380 / 4] = r_lld_adv_adv_data_set_hack;
    table[2176 / 4] = r_lld_adv_frm_isr_eco;
    table[440 / 4] = r_lld_adv_frm_isr_eco;
    table[484 / 4] = r_lld_adv_start_eco;
    table[2180 / 4] = r_lld_adv_start_eco;

    return result;
}
