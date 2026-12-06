/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* File-static globals from retired libsmartconfig.a members */
uint8_t sc_aes_key[32] = {0};
uint8_t sc_enc_evt[216] = {0};
uint8_t sc_restart_flag = 0;
uint32_t sc_v2_fixed_delta = 0;
uint32_t sc_v2_lock_start = 0;
uint8_t sc_v2_mask_data = 0;
uint8_t sc_v2_mask_ssid = 0;
uint8_t sc_sScanTime = 1;
uint8_t sc_sScanTimeMax = 2;
