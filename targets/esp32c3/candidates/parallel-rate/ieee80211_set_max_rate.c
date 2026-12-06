/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void wifi_log(int, uint32_t, int, const char *, ...);
extern void ic_set_sta(int, uint8_t *);

static const char rate_change_format[] =
    "set max rate: from <rate=%d, phy=%d, sig=%d> to "
    "<rate=%d, phy=%d sig=%d>";
static const char rate_candidates_format[] =
    "sig_b=%d, sig_g=%d, sig_n=%d, max_b=%d, max_g=%d, max_n=%d";
static const char update_format[] = "update trc";

void ieee80211_set_max_rate(uint8_t *sta)
{
    enum {
        LOG_FLAGS = 10,
        PHY = 50,
        MAX_B = 748,
        MAX_G = 749,
        MAX_N = 750,
        RATE = 751,
        SIG_B = 752,
        SIG_G = 753,
        SIG_N = 754,
        SIGNAL = 755,
        CONTEXT_STATE = 152,
        CONTEXT_STA = 228
    };

    const int old_phy = sta[PHY];
    if (old_phy == 4)
        return;

    const int max_n = sta[MAX_N];
    const int max_g = sta[MAX_G];
    const int old_rate = sta[RATE];

    sta[RATE] = max_n;
    if (max_n < max_g) {
        sta[RATE] = max_g;
        sta[PHY] = 2;
    }

    const int max_b = sta[MAX_B];
    if (sta[RATE] < max_b) {
        sta[RATE] = max_b;
        sta[PHY] = 1;
    }

    const int phy = sta[PHY];
    const int signal = sta[phy == 1 ? SIG_B :
                           (phy == 2 || phy == 5) ? SIG_G : SIG_N];

    if ((sta[LOG_FLAGS] & 4) != 0) {
        const int rate = sta[RATE];
        const int old_signal = sta[SIGNAL];

        if (rate != old_rate || signal != old_signal) {
            wifi_log(1, 8, 4, rate_change_format,
                     old_rate, old_phy, old_signal, rate, phy, signal);
            wifi_log(1, 8, 4, rate_candidates_format,
                     sta[SIG_B], sta[SIG_G], sta[SIG_N],
                     sta[MAX_B], sta[MAX_G], sta[MAX_N]);

            uint8_t *context;
            memcpy(&context, sta, sizeof context);
            sta[SIGNAL] = signal;

            if (context != NULL) {
                uint8_t *context_sta;
                memcpy(&context_sta, context + CONTEXT_STA,
                       sizeof context_sta);
                if (context_sta == sta) {
                    uint32_t state;
                    memcpy(&state, context + CONTEXT_STATE, sizeof state);
                    if (state == 5) {
                        wifi_log(1, 8, 4, update_format);
                        ic_set_sta(1, sta);
                    }
                }
            }

            goto clear_candidates;
        }
    }

    sta[SIGNAL] = signal;

clear_candidates:
    memset(sta + MAX_B, 0, 2);
    sta[MAX_N] = 0;
    memset(sta + SIG_B, 0, 2);
    sta[SIG_N] = 0;
}
