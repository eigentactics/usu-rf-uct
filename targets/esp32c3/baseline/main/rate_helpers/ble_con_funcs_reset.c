/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

extern uint8_t r_llc_llcp_send_eco[];
extern uint8_t r_llc_loc_ch_map_proc_continue_hack[];
extern uint8_t r_lld_con_rx_hack[];
extern uint8_t r_lld_con_rx_channel_assess_hack[];
extern uint8_t r_llc_loc_phy_upd_proc_continue_hack[];
extern uint8_t r_llc_loc_con_upd_proc_continue_hack[];
extern uint8_t r_llc_rem_con_upd_proc_continue_hack[];
extern uint8_t r_lld_con_evt_canceled_cbk_eco[];
extern uint8_t r_lld_con_evt_time_update_eco[];
extern uint8_t r_lld_con_tx_eco[];
extern uint8_t r_lld_con_evt_start_cbk_eco[];
extern uint8_t r_lld_con_frm_isr_eco[];
extern uint8_t r_lld_con_sched_hack[];
extern uint8_t r_lld_con_stop_hack[];
extern uint8_t r_lld_con_tx_prog_new_packet_hack[];
extern uint8_t r_lld_llcp_rx_ind_handler_hack[];
extern uint8_t r_lld_conn_dynamic_pti_process_hack[];
extern uint8_t r_lld_con_start_eco[];
extern uint8_t r_llc_start_eco_hack[];

uint32_t ble_con_funcs_reset(void)
{
    void *volatile *const table = r_ip_funcs_p;

#define SLOT(byte_offset) table[(byte_offset) / sizeof(void *)]
    SLOT(1460) = r_llc_llcp_send_eco;
    SLOT(2164) = r_llc_llcp_send_eco;
    SLOT(1564) = r_llc_loc_ch_map_proc_continue_hack;
    SLOT(908) = r_lld_con_rx_hack;
    SLOT(912) = r_lld_con_rx_channel_assess_hack;
    SLOT(1608) = r_llc_loc_phy_upd_proc_continue_hack;
    SLOT(1524) = r_llc_loc_con_upd_proc_continue_hack;
    SLOT(1536) = r_llc_rem_con_upd_proc_continue_hack;
    SLOT(828) = r_lld_con_evt_canceled_cbk_eco;
    SLOT(2184) = r_lld_con_evt_canceled_cbk_eco;
    SLOT(844) = r_lld_con_evt_time_update_eco;
    SLOT(2188) = r_lld_con_evt_time_update_eco;
    SLOT(952) = r_lld_con_tx_eco;
    SLOT(2200) = r_lld_con_tx_eco;
    SLOT(840) = r_lld_con_evt_start_cbk_eco;
    SLOT(2204) = r_lld_con_evt_start_cbk_eco;
    SLOT(860) = r_lld_con_frm_isr_eco;
    SLOT(2196) = r_lld_con_frm_isr_eco;
    SLOT(936) = r_lld_con_sched_hack;
    SLOT(948) = r_lld_con_stop_hack;
    SLOT(1936) = r_lld_con_tx_prog_new_packet_hack;
    SLOT(1872) = r_lld_llcp_rx_ind_handler_hack;
    SLOT(880) = r_lld_conn_dynamic_pti_process_hack;
    SLOT(944) = r_lld_con_start_eco;
    SLOT(2192) = r_lld_con_start_eco;
    SLOT(1688) = r_llc_start_eco_hack;
    SLOT(2168) = r_llc_start_eco_hack;
#undef SLOT

    return (uint32_t)((uintptr_t)table + 2048u);
}
