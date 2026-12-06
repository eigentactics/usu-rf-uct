/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/if_hwctrl.h"
#include "pp/lmac.h"
#include "pp/wdev.h"
#include "core/wifi_menuconfig.h"

extern uint8_t TxRxCxt[];
extern uint8_t pp_sig_cnt[];
extern uint8_t s_fragment[];
extern uint8_t ap_no_lr[];
extern uint8_t rcLoRaSchedTbl[];
extern uint8_t rc11NSchedTbl[];
extern uint8_t rc11BSchedTbl[];
extern uint8_t BasicOFDMSched[];
extern uint8_t trc_ctl[];
extern uint8_t g_pm_cfg[];
extern uint8_t g_pm[];
extern uint8_t g_txop_queue_status[];
extern uint8_t g_pm_cnt[];

extern void *pTxRx;
extern void *lmacConfMib_ptr;
extern void *wDevCtrl_ptr;
extern void *wDevMacSleep_ptr;
extern void *g_lmac_cnt_ptr;
extern void *pp_sig_cnt_ptr;
extern void *g_wifi_menuconfig_ptr;
extern void *g_eb_list_desc_ptr;
extern void *s_fragment_ptr;
extern void *if_ctrl_ptr;
extern void *ap_no_lr_ptr;
extern void *rcLoRaSchedTbl_ptr;
extern void *rc11NSchedTbl_ptr;
extern void *rc11BSchedTbl_ptr;
extern void *BasicOFDMSched_ptr;
extern void *trc_ctl_ptr;
extern void *g_pm_cfg_ptr;
extern void *g_pm_ptr;
extern void *g_txop_queue_status_ptr;
extern void *g_pm_cnt_ptr;

void wdev_data_init(void)
{
    pTxRx = TxRxCxt;
    lmacConfMib_ptr = &lmacConfMib;
    wDevCtrl_ptr = &wDevCtrl;
    wDevMacSleep_ptr = &wDevMacSleep;
    g_lmac_cnt_ptr = &g_lmac_cnt;
    pp_sig_cnt_ptr = pp_sig_cnt;
    g_wifi_menuconfig_ptr = &g_wifi_menuconfig;
    g_eb_list_desc_ptr = g_eb_list_desc;
    s_fragment_ptr = s_fragment;
    if_ctrl_ptr = if_ctrl;
    ap_no_lr_ptr = ap_no_lr;
    rcLoRaSchedTbl_ptr = rcLoRaSchedTbl;
    rc11NSchedTbl_ptr = rc11NSchedTbl;
    rc11BSchedTbl_ptr = rc11BSchedTbl;
    BasicOFDMSched_ptr = BasicOFDMSched;
    trc_ctl_ptr = trc_ctl;
    g_pm_cfg_ptr = g_pm_cfg;
    g_pm_ptr = g_pm;
    g_txop_queue_status_ptr = g_txop_queue_status;
    g_pm_cnt_ptr = g_pm_cnt;

    /* Match the original register state without changing the void prototype. */
#ifndef __riscv

#else /* __riscv */
    __asm__ __volatile__("li a0, 0" ::: "a0", "memory");
#endif /* __riscv */
}
