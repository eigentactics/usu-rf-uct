/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint8_t r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack[];
extern uint8_t r_bt_rtp_get_txpwr_idx_by_act_hack[];
extern uint8_t r_rf_txpwr_cs_get_hack[];
extern uint8_t r_rf_txpwr_dbm_get_hack[];
extern uint8_t r_btdm_task_post_hack[];
extern uint8_t r_btdm_task_post_from_isr_hack[];
extern uint8_t r_btdm_task_recycle_hack[];
extern uint8_t r_ke_task_schedule_hack[];
extern uint8_t r_hci_register_vendor_desc_tab_hack[];
extern uint8_t r_llc_hci_command_handler_hack[];
extern uint8_t r_register_esp_vendor_cmd_handler_hack[];
extern uint8_t r_bt_bb_isr_hack[];
extern uint8_t r_rwble_isr_hack[];
extern uint8_t r_rwbtdm_isr_wrapper_hack[];
extern uint8_t r_rwip_assert_hack[];
extern uint8_t r_rwip_wakeup_end_hack[];
extern uint8_t r_rwip_prevent_sleep_set_hack[];
extern uint8_t r_rwip_prevent_sleep_clear_hack[];
extern uint8_t r_sch_arb_event_start_isr_hack[];
extern uint8_t r_sch_plan_set_hack[];
extern uint8_t r_sch_prog_end_isr_hack[];
extern uint8_t r_sch_prog_ble_push_hack[];
extern uint8_t r_lld_rxdesc_check_hack[];
extern uint8_t r_llm_le_features_get_hack[];

uint32_t ble_base_funcs_reset(void)
{
    /* The original leaves a0 untouched; it does not set a status code. */
    register uint32_t entry_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(entry_a0) : : "memory");

    void *volatile *modules = *(void **volatile *)&r_modules_funcs_p;
    modules[392 / 4] = r_bt_rf_coex_conn_phy_coded_data_time_limit_en_get_hack;
    modules[520 / 4] = r_bt_rtp_get_txpwr_idx_by_act_hack;
    modules[548 / 4] = r_rf_txpwr_cs_get_hack;
    modules[552 / 4] = r_rf_txpwr_dbm_get_hack;

    void *volatile *plf = *(void **volatile *)&r_plf_funcs_p;
    plf[40 / 4] = r_btdm_task_post_hack;
    plf[44 / 4] = r_btdm_task_post_from_isr_hack;
    plf[48 / 4] = r_btdm_task_recycle_hack;
    modules[380 / 4] = r_ke_task_schedule_hack;

    void *volatile *ip = *(void **volatile *)&r_ip_funcs_p;
    ip[168 / 4] = r_hci_register_vendor_desc_tab_hack;
    ip[1864 / 4] = r_llc_hci_command_handler_hack;
    modules[624 / 4] = r_register_esp_vendor_cmd_handler_hack;
    plf[132 / 4] = r_bt_bb_isr_hack;
    ip[300 / 4] = r_rwble_isr_hack;
    plf[144 / 4] = r_rwbtdm_isr_wrapper_hack;
    modules[632 / 4] = r_rwip_assert_hack;
    modules[740 / 4] = r_rwip_wakeup_end_hack;
    modules[692 / 4] = r_rwip_prevent_sleep_set_hack;
    modules[688 / 4] = r_rwip_prevent_sleep_clear_hack;
    ip[1704 / 4] = r_sch_arb_event_start_isr_hack;
    ip[1788 / 4] = r_sch_plan_set_hack;
    ip[1728 / 4] = r_sch_prog_end_isr_hack;
    ip[1960 / 4] = r_sch_prog_ble_push_hack;
    ip[676 / 4] = r_lld_rxdesc_check_hack;
    ip[1252 / 4] = r_llm_le_features_get_hack;

    return entry_a0;
}
