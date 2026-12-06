/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Cipher descriptors for SMS4 (WAPI) and GCMP. Retail defines them in
 * ieee80211_crypto_{sms4,gcmp}.o next to static encap/decap bodies, so keeping
 * the retail data would keep the retail code. Layout (24 bytes, as retail):
 * cipher id, header length, MIC length, fourth word, encap, decap.
 */
extern int sms4_encap(uint8_t *key, uint8_t *buf, uint8_t keyid);
extern int sms4_decap(uint8_t *key, uint8_t *buf, uint32_t hdrlen);
extern int gcmp_encap(uint8_t *ctx, uint8_t *packet, uint8_t key_flags);
extern int gcmp_decap(uint8_t *ctx, uint8_t *packet, uint32_t hdrlen);

uint32_t sms4[6] = {4, 0x12, 0x10, 0x10, (uint32_t)(uintptr_t)sms4_encap, (uint32_t)(uintptr_t)sms4_decap};
uint32_t gcmp[6] = {9, 8, 0x10, 0, (uint32_t)(uintptr_t)gcmp_encap, (uint32_t)(uintptr_t)gcmp_decap};
