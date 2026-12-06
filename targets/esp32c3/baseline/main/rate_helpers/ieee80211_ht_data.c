/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t g_phy_cap_rx_stbc = 1;

extern void ieee80211_ampdu_stop_age_timer(void);
extern void ieee80211_ampdu_age_bss(uint8_t *, int32_t *);
extern void ampdu_rx_stop(uint8_t *, uint8_t);
extern int ampdu_rx_start(uint8_t *, uint16_t, uint16_t, uint8_t);

void ieee80211_ampdu_stop_age_timer_isra(void) __asm__("ieee80211_ampdu_stop_age_timer.isra.0");
void ieee80211_ampdu_stop_age_timer_isra(void)
{
    ieee80211_ampdu_stop_age_timer();
}

void ieee80211_ampdu_age_bss_isra(uint8_t *ni, int32_t *min_age) __asm__("ieee80211_ampdu_age_bss.isra.0");
void ieee80211_ampdu_age_bss_isra(uint8_t *ni, int32_t *min_age)
{
    ieee80211_ampdu_age_bss(ni, min_age);
}

void ampdu_rx_stop_constprop(uint8_t *ni, uint8_t tid) __asm__("ampdu_rx_stop.constprop.0");
void ampdu_rx_stop_constprop(uint8_t *ni, uint8_t tid)
{
    ampdu_rx_stop(ni, tid);
}

int ampdu_rx_start_constprop(uint8_t *ni, uint16_t param, uint16_t ssn, uint8_t token) __asm__("ampdu_rx_start.constprop.0");
int ampdu_rx_start_constprop(uint8_t *ni, uint16_t param, uint16_t ssn, uint8_t token)
{
    return ampdu_rx_start(ni, param, ssn, token);
}
