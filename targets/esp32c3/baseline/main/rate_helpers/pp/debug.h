/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a(pp_debug.o) power-save statistics: g_pm_cnt (nm -S 0x48,
 * 8-aligned), defined in pp_debug_data.c as a byte array of that size.
 *
 * The field names are the column headings dbg_lmac_ps_statis_dump() logs,
 * in the order it prints them; structmap.py on the retail archive names the
 * single pm.o function that bumps each counter.
 */
#ifndef PP_DEBUG_H
#define PP_DEBUG_H

#include <stddef.h>
#include <stdint.h>

struct pm_ps_statis {
    uint32_t tbtt;       /* pm_tbtt_process() */
    uint32_t beacon;     /* pm_on_beacon_rx() */
    uint32_t timset;     /* pm_process_tim() */
    uint32_t dtimset;    /* pm_process_tim() */
    uint32_t tbttdrm;    /* pm_tbtt_process() */
    uint32_t actto;      /* pm_active_timeout_process() */
    uint32_t txwake;     /* pm_tx_data_process() */
    uint32_t null1;      /* pm_tx_null_data_done_process() */
    uint32_t null0;      /* pm_tx_null_data_done_process() */
    uint32_t bcndly;     /* pm_beacon_timestamp_statistic() */
    uint32_t sleep;      /* pm_sleep() */
    uint32_t wake;       /* pm_dream() */
    uint64_t sleept;     /* pm_dream(); "percent" is sleept / totalt */
    uint64_t waket;      /* pm_sleep() */
    uint64_t totalt;     /* pm_dream(), pm_sleep() */
};

_Static_assert(sizeof(struct pm_ps_statis) == 72, "g_pm_cnt size");
_Static_assert(_Alignof(struct pm_ps_statis) == 8, "g_pm_cnt alignment");
_Static_assert(offsetof(struct pm_ps_statis, bcndly) == 0x24, "bcndly");
_Static_assert(offsetof(struct pm_ps_statis, sleept) == 0x30, "sleept");
_Static_assert(offsetof(struct pm_ps_statis, waket) == 0x38, "waket");
_Static_assert(offsetof(struct pm_ps_statis, totalt) == 0x40, "totalt");

extern struct pm_ps_statis g_pm_cnt;

/*
 * Wi-Fi MAC statistics registers. The names are the column headings
 * dbg_lmac_hw_statis_dump(), dbg_lmac_rxtx_statis_dump() and
 * dbg_lmac_diag_statis_dump() print above each value (" Hardware:",
 * " HW RX:" and " DIAG:" tables); ESP-IDF has no definitions for them.
 */
#define WIFI_MAC_STAT_RXCCKERR_REG  0x600332c0u
#define WIFI_MAC_STAT_OFDMERR_REG   0x600332c4u
#define WIFI_MAC_STAT_RX_AGC_REG    0x600332c8u
#define WIFI_MAC_STAT_RXSF_REG      0x600332ccu
#define WIFI_MAC_STAT_RX_ABORT_REG  0x600332d0u
#define WIFI_MAC_STAT_RX_FCS_REG    0x600332d4u
#define WIFI_MAC_STAT_FIFOFULL_REG  0x600332d8u
#define WIFI_MAC_STAT_FULL1_REG     0x600332dcu  /* "full#1" */
#define WIFI_MAC_STAT_AFULL_REG     0x600332e0u
#define WIFI_MAC_STAT_RX_OTH_REG    0x600332e4u
#define WIFI_MAC_STAT_TKIPERR_REG   0x600332e8u
#define WIFI_MAC_STAT_SAMEBM_REG    0x600332ecu
#define WIFI_MAC_STAT_ACK_INT_REG   0x600332f0u
#define WIFI_MAC_STAT_RTS_INT_REG   0x600332f4u
#define WIFI_MAC_STAT_RX_SUC_REG    0x600332f8u
#define WIFI_MAC_STAT_RX_END_REG    0x600332fcu
#define WIFI_MAC_STAT_BLOCKERR_REG  0x60033304u
#define WIFI_MAC_STAT_FULL2_REG     0x60033308u  /* "full#2" */
#define WIFI_MAC_STAT_TRCTS_REG     0x6003330cu
#define WIFI_MAC_STAT_HOPERR_REG    0x60033d2cu
#define WIFI_MAC_STAT_TXRTS_REG     0x60033d30u
#define WIFI_MAC_STAT_TXCTS_REG     0x60033d34u
#define WIFI_MAC_STAT_TRACK_REG     0x60033d38u
#define WIFI_MAC_STAT_TRIGGER_REG   0x60033d3cu
#define WIFI_MAC_STAT_TXHUNG_REG    0x60033d40u
/* " DIAG:" columns diag0 to diag10, diag12 and diagsel. */
#define WIFI_MAC_DIAG0_REG          0x60033d78u
#define WIFI_MAC_DIAG1_REG          0x60033d7cu
#define WIFI_MAC_DIAG2_REG          0x60033d80u
#define WIFI_MAC_DIAG3_REG          0x60033d84u
#define WIFI_MAC_DIAG4_REG          0x60033314u
#define WIFI_MAC_DIAG5_REG          0x60033318u
#define WIFI_MAC_DIAG6_REG          0x6003331cu
#define WIFI_MAC_DIAG7_REG          0x60033320u
#define WIFI_MAC_DIAG8_REG          0x60033434u
#define WIFI_MAC_DIAG9_REG          0x60033438u
#define WIFI_MAC_DIAG10_REG         0x6003343cu
#define WIFI_MAC_DIAG12_REG         0x60033440u
#define WIFI_MAC_DIAGSEL_REG        0x60033d88u

#endif
