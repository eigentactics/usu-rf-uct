/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/esf_buf.h"
#include "pp/trc.h"

extern uint8_t *g_wifi_nvs;

extern void rcUpdateRate(struct trc *);
extern int wl_is_ap_no_lr(void);

/* Retail keeps these two accessors out of line. */
static void set_sched(struct esf_txdesc *tx, struct rc_sched *sched)
{
    tx->sched = sched;
}

static const struct rc_sched *get_sched(const struct esf_txdesc *tx)
{
    return tx->sched;
}

void rcGetSched(struct trc *trc, struct esf_txdesc *txdesc)
{
    if (trc == NULL)
        return;

    uint32_t flags = txdesc->word0;
    uint8_t rc_flags = trc->rc_flags;

    if ((flags & 0x02000008u) == 0x00000008u) {
        set_sched(txdesc, trc->cur_sched);
        if (rc_flags & TRC_RC_FIX_RATE) {
            txdesc->rate = trc->fix_rate[0];
            return;
        }

        if (flags & 0x02u)
            set_sched(txdesc, trc->alt_sched);
        else if (!(rc_flags & TRC_RC_DEFAULT))
            rcUpdateRate(trc);
    } else {
        set_sched(txdesc, trc->basic_sched);
        if (rc_flags & TRC_RC_FIX_RATE_OTHER) {
            txdesc->rate = trc->fix_rate[1];
            return;
        }

        if (rc_flags & TRC_RC_DEFAULT) {
            uint32_t selection = txdesc->word4;

            if (selection & 0x00080000u) {
                if (g_wifi_nvs[1341] != 0)
                    set_sched(txdesc, &rcLoRaSchedTbl[1]);
            } else if (selection & 0x00010000u) {
                set_sched(txdesc, &rcLoRaSchedTbl[1]);
            } else if (!(selection & 0x00020000u) || wl_is_ap_no_lr()) {
                set_sched(txdesc, &rc11BSchedTbl[3]);
            } else if (g_wifi_nvs[1185] != 0) {
                set_sched(txdesc, &rcLoRaSchedTbl[1]);
            }
        } else if ((flags & 0x00200800u) && trc->phy_mode != TRC_PHY_11B) {
            set_sched(txdesc, BasicOFDMSched);
            if (trc->rs_nrate != 0)
                set_sched(txdesc, rcLoRaSchedTbl);
        }
    }

    /* The frame starts at the schedule's first rate. */
    txdesc->rate = get_sched(txdesc)->tries[0].rate;
}
