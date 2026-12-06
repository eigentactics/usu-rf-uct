/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_pkt_record_en[];

uint32_t lld_le_pkt_err_state_check(void)
{
    return lld_pkt_record_en[0];
}
