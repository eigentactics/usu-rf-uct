/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void ieee80211_tx_ftm_msmt_process(void *);

int ieee80211_tx_ftm_msmt(uint8_t *arg)
{
    void *context;
    memcpy(&context, arg + 4, sizeof context);
    ieee80211_tx_ftm_msmt_process(context);
    return 1;
}
