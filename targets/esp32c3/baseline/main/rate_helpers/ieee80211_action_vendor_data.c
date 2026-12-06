/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void *(*get_key_cb)(const uint8_t *);
uint32_t avs_tx_content;
uint8_t s_random_seq_num_set;
uint16_t s_global_vendor_seq = 1;
uint8_t avs_rx_content[4];
void (*avs_cb)(void *, uint8_t *, uint16_t);
