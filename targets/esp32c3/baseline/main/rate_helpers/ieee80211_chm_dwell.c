/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void chm_end_op_timeout_process(void *);

int ieee80211_chm_dwell(uint8_t *arg)
{
    uint32_t word;
    memcpy(&word, arg + 4, sizeof word);
    chm_end_op_timeout_process((void *)(uintptr_t)word);
    return 1;
}
