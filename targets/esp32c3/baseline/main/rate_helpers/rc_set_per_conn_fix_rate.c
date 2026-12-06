/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"
#include "pp/trc.h"

extern uint32_t s_fix_rate_mask;
_Alignas(4) extern uint8_t s_fix_rate[8];

extern void trcResumeAmpdu(struct trc *);
extern void trcStopAmpdu(struct trc *);
extern void trcAmpduSetState(struct trc *, uint8_t);
extern uint16_t rx11NRate2AMPDULimit(uint8_t);
extern void rcSetTxAmpduLimit(struct trc *, uint16_t);
extern void wifi_log(int, int, int, const char *, ...);

static uint32_t load_fixed_rate_word(const uint8_t *slot)
{
    uint32_t word;
    memcpy(&word, slot, sizeof word);
    return word;
}

int rc_set_per_conn_fix_rate(uint8_t conn)
{
    if (conn >= TRC_SLOTS)
        return ESP_ERR_INVALID_ARG;

    struct trc *trc = g_per_conn_trc[conn];
    if (trc == 0)
        return ESP_ERR_INVALID_ARG;

    volatile struct trc *state = trc;
    /* rc_set_fix_rate() slot: 0 for the station trcs, 1 for SoftAP ones. */
    unsigned int group = (conn != 0 && conn != TRC_DEFAULT_STA);
    uint32_t enabled = (s_fix_rate_mask >> group) & 1u;
    uint8_t flags = state->rc_flags;
    const uint8_t fix_mask = TRC_RC_FIX_RATE | TRC_RC_FIX_RATE_OTHER |
                             TRC_RC_FIX_AMPDU_RATE;

    if (!enabled) {
        uint8_t ampdu_on = state->ampdu_flags & TRC_AMPDU_ON;
        state->rc_flags = flags & (uint8_t)~fix_mask;
        if (ampdu_on && state->tx_ampdu_state != TRC_TX_AMPDU_OPERATIONAL)
            trcResumeAmpdu(trc);
        return 0;
    }

    const uint8_t *slot = &s_fix_rate[4u * group];
    uint32_t rate_word = load_fixed_rate_word(slot);
    state->fix_rate[0] = (uint8_t)rate_word;
    state->fix_rate[1] = (uint8_t)rate_word;

    if (rate_word >= 16u && rate_word <= 31u && (rate_word & 7u) > 2u) {
        if ((state->ampdu_flags & TRC_AMPDU_ON) &&
            state->tx_ampdu_state != TRC_TX_AMPDU_OPERATIONAL)
            trcResumeAmpdu(trc);

        uint8_t rate = slot[0];
        state->rc_flags = flags | fix_mask;
        state->fix_ampdu_rate = rate;

        uint16_t limit = rx11NRate2AMPDULimit(rate);
        if (limit != 0)
            rcSetTxAmpduLimit(trc, limit);
    } else {
        uint8_t ampdu_state = state->tx_ampdu_state;
        state->rc_flags = (flags & (uint8_t)~TRC_RC_FIX_AMPDU_RATE) |
                          TRC_RC_FIX_RATE | TRC_RC_FIX_RATE_OTHER;

        if (ampdu_state == TRC_TX_AMPDU_OPERATIONAL) {
            trcStopAmpdu(trc);
            wifi_log(6, 64, 2, "fix rate 0x%x below aggregation floor, stop ampdu",
                     (unsigned int)load_fixed_rate_word(slot));
        } else {
            trcAmpduSetState(trc, TRC_TX_AMPDU_IDLE);
            state->tx_ampdu_state = TRC_TX_AMPDU_IDLE;
        }
    }

    return 0;
}
