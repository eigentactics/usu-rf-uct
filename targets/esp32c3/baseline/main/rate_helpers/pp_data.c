/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t TxRxCxt[960] __attribute__((aligned(4)));
uint8_t SigInMacISR[400] __attribute__((aligned(4)));
uint8_t bars[160] __attribute__((aligned(4)));
uint8_t pp_sig_cnt[33] __attribute__((aligned(4)));
uint8_t DefFreqCalTimer[20] __attribute__((aligned(4)));
uint8_t s_fragment[16] __attribute__((aligned(8)));

const char *libpp_reversion_git = "5bb751d";

int16_t LowestFreqOffsetInOneChk = 0;
int16_t HighestFreqOffsetInOneChk = 0;
uint16_t NoiseTimerInterval = 100;
uint16_t CurSigIdxToBeUse = 0;
uint16_t CurFreeSigIdx = 0;

uint8_t CanDoFreqCal = 1;
uint8_t pend_flag_periodic_cal = 0;
uint8_t pp_allow_cut_sevt = 0;
uint8_t pp_need_cut_rx = 0;
uint8_t is_easy_fragment = 0;
uint8_t current_ifidx_0 = 0;
