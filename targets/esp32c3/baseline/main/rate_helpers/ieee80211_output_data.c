/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t he_dcm_max_constellation_tx = 0;
uint8_t len_dh_ie = 0;
void *s_netstack_ref = 0;
uint32_t s_tx_cacheq[2] = {0, 0};
