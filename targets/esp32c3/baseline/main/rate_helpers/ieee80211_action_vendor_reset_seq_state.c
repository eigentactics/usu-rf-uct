/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_random_seq_num_set;
extern uint16_t s_global_vendor_seq;

void ieee80211_action_vendor_reset_seq_state(void)
{
    s_random_seq_num_set = 0;
    s_global_vendor_seq = 1;
}
