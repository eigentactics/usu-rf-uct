/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"

extern void *pp_wdev_funcs;

extern uint32_t esp_pp_rom_version_get(void);
extern int pp_printf(const char *, ...);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wdev_data_init(void);

extern void pp_post(uint32_t, uint32_t);
extern int hal_mac_is_low_rate_enabled(void);
extern void esf_buf_recycle(void *);
extern void *esf_buf_alloc(uint32_t, uint32_t, uint32_t);
extern void wDev_AppendRxBlocks(void *, void *, void *, uint32_t);
extern void wDev_IndicateCtrlFrame(void *, uint32_t, uint32_t, uint32_t);
extern void wDev_IndicateFrame(void *, uint32_t, uint32_t);
extern void wDev_DiscardFrame(void *, uint32_t);
extern uint32_t wdev_csi_len_align(void *);
extern void wdev_csi_rx_process(void *, uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t);
extern void lmacRxDone(void *);
extern void wDev_SnifferRxAmpdu(void *, uint32_t, uint32_t);
extern int ic_interface_enabled(uint32_t);
extern void wDev_ProcessRxSucData(void *, uint32_t);
extern void wDev_SnifferRxData(void *, uint32_t, uint32_t, uint32_t);
extern void wdev_mac_reg_store(void *);
extern void wdev_mac_reg_load(void *);
extern void wdev_mac_special_reg_store(void);
extern void wdev_mac_special_reg_load(void);
extern void wdev_bank_store(uint32_t, uint32_t, uint32_t);
extern void wdev_bank_load(uint32_t, uint32_t, uint32_t);
extern int wdev_is_data_in_rxlist(void);
extern int hal_mac_is_dma_enable(void);

extern void wDev_record_ftm_data(void *);
extern void lmac_record_txtime(void);
extern void wDev_ftm_set_t1t4(void);

/* Byte offsets, in store order. Offset 672 is not written. */
#define WDEV_STORES(F, D, K, Z, P) \
    K(4, pp_post) \
    F(0, wDev_ProcessFiq) \
    F(8, rcUpdateTxDone) \
    F(12, rcUpdateTxDoneAmpdu2) \
    F(16, rcGetSched) \
    F(20, trc_isTxAmpduOperational) \
    F(24, trc_tid_isTxAmpduOperational) \
    F(28, rcUpdateAckSnr) \
    F(32, rcTxUpdatePer) \
    F(36, rcLowerSched) \
    F(40, rcClearCurSched) \
    F(44, rcClearCurStat) \
    F(48, rcAmpduLowerRate) \
    D(52, TRC_AMPDU_PER_DOWN_THRESHOLD) \
    D(56, rssi_margin) \
    F(60, trcAmpduSetState) \
    F(64, trc_SetTxAmpduState) \
    F(68, trc_onAmpduOp) \
    F(72, rcClearCurAMPDUSched) \
    F(76, rcSetTxAmpduLimit) \
    D(80, rx11NRate2AMPDULimit) \
    F(84, trc_calc_duration) \
    D(88, TRC_AMPDU_PER_UP_THRESHOLD) \
    F(92, rcUpdateRate) \
    K(96, hal_mac_is_low_rate_enabled) \
    D(100, TRC_PER_IS_GOOD) \
    F(104, rcUpSched) \
    F(108, GetAccess) \
    F(112, lmacRecycleMPDU) \
    F(116, lmacEndFrameExchangeSequence) \
    F(120, lmacMSDUAged) \
    F(124, lmacAdjustTimestamp) \
    F(128, lmacTxFrame) \
    F(132, lmacTxDone) \
    F(136, is_lmac_idle) \
    F(140, pp_process_hmac_waiting_txq) \
    F(144, ppTask) \
    F(148, ppCalFrameTimes) \
    F(152, ppTxFragmentProc) \
    F(156, ppAssembleMicHdr) \
    F(160, ppCalTkipMic) \
    F(164, ppCalTxopDur) \
    F(168, ppTxProtoProc) \
    F(172, ppTxPkt) \
    F(176, ppProcessTxQ) \
    F(180, ppResumeTxAMPDU) \
    F(184, ppCalSubFrameLength) \
    F(188, ppEmptyDelimiterLength) \
    F(192, ppSubFromAMPDU) \
    F(196, ppCalTxAMPDULength) \
    F(200, ppResortTxAMPDU) \
    F(204, ppSearchTxframe) \
    F(208, ppSearchTxQueue) \
    F(212, ppMapTxQueue) \
    F(216, ppProcTxSecFrame) \
    F(220, lmacIsIdle) \
    F(224, ppEnqueueTxDone) \
    F(228, lmacIsLongFrame) \
    F(232, lmacSetTxFrame) \
    F(236, hal_mac_tx_set_ppdu) \
    F(240, ppRecordBarRRC) \
    F(244, lmacRequestTxopQueue) \
    F(248, lmacReleaseTxopQueue) \
    F(252, ppRecycleAmpdu) \
    F(256, lmacDiscardAgedMSDU) \
    F(260, lmacDiscardMSDU) \
    F(264, ppDequeueTxQ) \
    F(268, hal_mac_tx_get_blockack) \
    F(272, lmacReachShortLimit) \
    F(276, lmacReachLongLimit) \
    F(280, ppTxqUpdateBitmap) \
    F(284, ppReSendBar) \
    F(288, ppRegressAmpdu) \
    F(292, lmacRetryTxFrame) \
    F(296, lmacEndRetryAMPDUFail) \
    F(300, RC_GetBlockAckTime) \
    K(304, esf_buf_recycle) \
    F(308, esf_buf_recycle_default_handler) \
    F(312, ppGetTxframe) \
    F(316, ppSelectNextQueue) \
    F(320, ppDisableQueue) \
    F(324, ppProcessWaitingQueue) \
    F(328, pm_on_data_tx) \
    F(332, ppAMPDU2Normal) \
    F(336, pm_is_waked) \
    F(340, ppCheckTxAMPDUlength) \
    F(344, ppAssembleAMPDU) \
    F(348, rcGetAmpduSched) \
    F(352, ppFillAMPDUBar) \
    F(356, pp_timer_do_process) \
    F(360, ppRxPkt) \
    F(732, ppProcTxCallback) \
    F(364, ppProcTxDone) \
    F(368, ppProcessRxPktHdr) \
    F(372, lmacProcessTxTimeout) \
    F(376, lmacProcessTxComplete) \
    F(380, lmacProcessCollisions_task) \
    F(384, wdevProcessRxSucDataAll) \
    F(388, rc_get_trc) \
    K(392, esf_buf_alloc) \
    F(396, esf_buf_alloc_dynamic) \
    F(400, esf_buf_alloc_default_handler) \
    F(404, esf_buf_alloc_dynamic_default_handler) \
    F(408, ppRxProtoProc) \
    F(412, pp_hdrsize) \
    F(416, rcUpdateRxDone) \
    F(420, pm_on_data_rx) \
    F(424, pm_sleep_for) \
    F(428, pm_on_beacon_rx) \
    F(432, ppRxFragmentProc) \
    F(436, ppRecycleRxPkt) \
    K(440, wDev_AppendRxBlocks) \
    F(444, ppEnqueueRxq) \
    F(448, ppDequeueRxq_Locked) \
    F(452, wDevCheckBlockError) \
    K(728, wDev_IndicateCtrlFrame) \
    K(456, wDev_IndicateFrame) \
    K(460, wDev_DiscardFrame) \
    K(464, wdev_csi_len_align) \
    F(468, wdev_csi_hw_bug_check) \
    K(472, wdev_csi_rx_process) \
    K(476, lmacRxDone) \
    Z(480) \
    K(484, wDev_SnifferRxAmpdu) \
    K(488, ic_interface_enabled) \
    F(492, ic_obtain_key) \
    F(496, ic_get_key) \
    K(500, wDev_ProcessRxSucData) \
    K(504, wDev_SnifferRxData) \
    F(508, wdev_mac_sleep) \
    F(512, wdev_mac_wakeup) \
    K(520, wdev_mac_reg_store) \
    K(516, wdev_mac_reg_load) \
    K(528, wdev_mac_special_reg_store) \
    K(524, wdev_mac_special_reg_load) \
    K(532, wdev_bank_store) \
    K(536, wdev_bank_load) \
    K(540, wdev_is_data_in_rxlist) \
    K(544, hal_mac_is_dma_enable) \
    F(548, ic_get_trc) \
    F(552, rc_get_trc_by_index) \
    F(556, pp_coex_tx_request) \
    F(560, pm_on_tbtt) \
    F(564, pm_enable_active_timer) \
    F(568, pm_send_nullfunc) \
    F(572, pm_dream) \
    F(576, pm_disable_dream_timer) \
    F(580, pm_enable_dream_timer) \
    F(584, pm_pend_noise_check) \
    F(592, pm_mac_wakeup) \
    F(588, pm_mac_sleep) \
    F(596, ic_mac_init) \
    F(600, ic_mac_deinit) \
    F(604, pm_disable_sleep_delay_timer) \
    F(608, pm_sleep) \
    F(612, pm_check_state) \
    F(616, pm_update_params) \
    F(620, pm_set_next_tbtt) \
    F(624, pm_mesh_set_next_tbtt) \
    F(628, pm_coex_tbtt_process) \
    F(632, pm_tbtt_process) \
    F(636, pm_go_to_wake) \
    F(640, pm_rx_beacon_process) \
    F(644, pm_beacon_misc_process) \
    F(648, pm_local_tsf_process) \
    F(652, pm_set_beacon_filter) \
    F(656, pm_is_in_wifi_slice_threshold) \
    F(660, pm_parse_beacon) \
    F(664, pm_update_next_tbtt) \
    F(668, pm_process_tim) \
    F(676, pm_rx_data_process) \
    F(680, pm_hmac_rx_data_process) \
    F(684, pm_enable_sleep_delay_timer) \
    F(688, config_is_cache_tx_buf_enabled) \
    F(692, ppDequeueTxDone_Locked) \
    F(696, pp_coex_tx_release) \
    F(700, trc_onPPTxDone) \
    F(704, pm_tx_data_done_process) \
    F(708, ppMapWaitTxq) \
    Z(712) \
    F(716, pp_default_event_handler) \
    F(740, pm_on_tsf_timer) \
    F(744, lmac_update_tx_statistic) \
    F(748, sta_reset_beacon_timeout) \
    F(752, pm_disable_beacon_monitor_timer) \
    F(756, pm_enable_beacon_monitor_timer) \
    F(760, pm_noise_check) \
    F(764, pm_update_by_connectionless_status) \
    P(720, wDev_record_ftm_data, 4u) \
    P(724, lmac_record_txtime, 8u) \
    P(736, wDev_ftm_set_t1t4, 8u) \
    F(768, ppCheckTxIdle) \
    F(772, pm_enable_disconnected_sleep_delay_timer) \
    F(776, pm_scale_listen_interval) \
    F(780, ppProcessLifeTime)

#define DECL_FUNC(offset, sym) extern void sym(void);
#define DECL_DATA(offset, sym) extern uint8_t sym[];
#define NO_DECL(...)
WDEV_STORES(DECL_FUNC, DECL_DATA, NO_DECL, NO_DECL, NO_DECL)
#undef NO_DECL
#undef DECL_DATA
#undef DECL_FUNC

int wdev_funcs_init(void *arg)
{
    uint32_t version = esp_pp_rom_version_get();
    pp_printf("pp rom version: %s\n", version);
    wdev_data_init();

    void *block = g_osi_funcs_p->_calloc_internal(1u, 784u);
    pp_wdev_funcs = block;
    if (block == NULL) {
        wifi_log(6u, 1u, 1u, "alloc pp wdev funcs fail\n");
        return 257;
    }

    uintptr_t flags = (uintptr_t)arg;
    volatile uint32_t *words = block;

#define STORE_ADDR(offset, sym) words[(offset) / 4u] = (uint32_t)(uintptr_t)&sym;
#define STORE_ZERO(offset) words[(offset) / 4u] = 0u;
#define STORE_OPTIONAL(offset, sym, mask) \
    words[(offset) / 4u] = (flags & (mask)) ? (uint32_t)(uintptr_t)&sym : 0u;
    WDEV_STORES(STORE_ADDR, STORE_ADDR, STORE_ADDR, STORE_ZERO, STORE_OPTIONAL)
#undef STORE_OPTIONAL
#undef STORE_ZERO
#undef STORE_ADDR

    return 0;
}

#undef WDEV_STORES
