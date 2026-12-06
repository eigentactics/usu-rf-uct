/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern void ets_delay_us(uint32_t us);
extern void start_tx_tone(uint32_t, uint32_t, uint32_t,
                          uint32_t, uint32_t, uint32_t);
extern void stop_tx_tone(uint32_t);

typedef uint32_t (*phy_tone_control_fn)(uint32_t);

uint32_t force_txtone(uint32_t tone, uint32_t duration)
{
    ((phy_tone_control_fn)g_phyFuns[50])(1u);
    ets_delay_us(3u);
    start_tx_tone(1u, 0u, tone, 0u, 0u, 0u);
    ets_delay_us((uint16_t)duration);
    stop_tx_tone(1u);
    return ((phy_tone_control_fn)g_phyFuns[50])(0u);
}
