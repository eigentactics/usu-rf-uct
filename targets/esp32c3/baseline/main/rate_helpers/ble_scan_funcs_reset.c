/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

extern uint8_t r_lld_scan_process_pkt_rx_hack[];
extern uint8_t r_lld_scan_process_pkt_rx_adv_rep_hack[];
extern uint8_t r_lld_scan_try_sched_eco[];
extern uint8_t r_lld_scan_start_eco[];
extern uint8_t r_lld_ext_scan_dynamic_pti_process_eco[];
extern uint8_t r_llm_scan_start_eco[];
extern uint8_t r_lld_scan_frm_skip_isr_eco[];
extern uint8_t r_lld_scan_evt_start_cbk_eco[];
extern uint8_t r_llm_adv_rep_flow_control_update_eco[];
extern uint8_t r_llm_env_adv_dup_filt_init_eco[];
extern uint8_t r_llm_adv_rep_flow_control_check_eco[];
extern uint8_t r_llm_env_adv_dup_filt_deinit_eco[];

uint32_t ble_scan_funcs_reset(void)
{
    /* The original returns without modifying the incoming RV32 a0. */
    register uint32_t entry_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(entry_a0) : : "memory");
    const uint32_t result = entry_a0;

    void *volatile *const table = r_ip_funcs_p;

    table[1032 / 4] = r_lld_scan_process_pkt_rx_hack;
    table[1060 / 4] = r_lld_scan_process_pkt_rx_adv_rep_hack;
    table[1952 / 4] = r_lld_scan_try_sched_eco;
    table[2344 / 4] = r_lld_scan_try_sched_eco;
    table[1080 / 4] = r_lld_scan_start_eco;
    table[2212 / 4] = r_lld_scan_start_eco;
    table[ 984 / 4] = r_lld_ext_scan_dynamic_pti_process_eco;
    table[2216 / 4] = r_lld_ext_scan_dynamic_pti_process_eco;
    table[1300 / 4] = r_llm_scan_start_eco;
    table[2248 / 4] = r_llm_scan_start_eco;
    table[1020 / 4] = r_lld_scan_frm_skip_isr_eco;
    table[2348 / 4] = r_lld_scan_frm_skip_isr_eco;
    table[1004 / 4] = r_lld_scan_evt_start_cbk_eco;
    table[2208 / 4] = r_lld_scan_evt_start_cbk_eco;
    table[1332 / 4] = r_llm_adv_rep_flow_control_update_eco;
    table[2232 / 4] = r_llm_adv_rep_flow_control_update_eco;
    table[1336 / 4] = r_llm_env_adv_dup_filt_init_eco;
    table[2236 / 4] = r_llm_env_adv_dup_filt_init_eco;
    table[1328 / 4] = r_llm_adv_rep_flow_control_check_eco;
    table[2244 / 4] = r_llm_adv_rep_flow_control_check_eco;
    table[1340 / 4] = r_llm_env_adv_dup_filt_deinit_eco;
    table[2240 / 4] = r_llm_env_adv_dup_filt_deinit_eco;

    return result;
}
