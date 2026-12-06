/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

uint8_t g_pp_tx_pkt_num = 0;

uint8_t g_txop_queue_status[3] = { 0x01, 0x01, 0x01 };

struct lmac_conf_mib lmacConfMib = {
    .frag_threshold = 0x100,
    .rts_long_ampdu = 1,
    .rts_short_ampdu = 1,
};

uint8_t txopstart_index = 0x05;
