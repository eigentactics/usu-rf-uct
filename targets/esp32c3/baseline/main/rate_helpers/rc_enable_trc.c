/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/osi_funcs.h"
#include "pp/trc.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int rc_set_per_conn_fix_rate(uint8_t);

struct trc *rc_enable_trc(uint8_t ifx, const uint8_t *addr, uint8_t index,
                          uint8_t flags)
{
    struct trc **slot = &g_per_conn_trc[index];
    struct trc *trc = *slot;
    const uint32_t bit = UINT32_C(1) << index;

    if (trc == NULL) {
        trc = g_osi_funcs_p->_wifi_zalloc(sizeof *trc);
        *slot = trc;
        if (trc == NULL) {
            wifi_log(6, 512, 1, "rc_enable_trc fail, no mem");
            return NULL;
        }
    } else {
        if ((trc_ctl.active_mask & bit) != 0) {
            if ((trc_ctl.ifx_mask[ifx] & bit) == 0 ||
                memcmp(trc->addr, addr, sizeof trc->addr) != 0) {
                wifi_log(6, 2048, 2, "add mismatch ");
                return NULL;
            }
        }
        memset(trc, 0, sizeof *trc);
    }

    trc_ctl.active_mask |= bit;

    const uint32_t old_if_mask = trc_ctl.ifx_mask[ifx];
    trc->index = index;
    trc->ifx = ifx;
    trc_ctl.ifx_mask[ifx] = old_if_mask | bit;

    trc->enable_flags = flags;
    trc->ampdu_tid_started = 0;
    memcpy(trc->addr, addr, sizeof trc->addr);
    (void)rc_set_per_conn_fix_rate(index);
    return trc;
}
