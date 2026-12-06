/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

extern uint8_t s_ch[2];
extern uint32_t s_current_channel_duration;

extern int ieee80211_regdomain_chan_in_range(uint8_t);
extern int ieee80211_regdomain_is_active_scan(uint8_t);
extern uint8_t *chm_get_chan_info(uint8_t);
extern uint8_t *chm_get_home_channel(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_gpio_debug(uint32_t, uint32_t);
extern void pm_on_coex_schm_status_config(uint32_t);
extern void pm_on_coex_schm_process_restart(void);
extern void chm_start_op(const uint8_t *, uint32_t, uint32_t,
                         void *, void *, void *);
extern void scan_op_start(const uint8_t *, uint32_t);
extern void scan_op_end(uint32_t, uint32_t);
extern void scan_done(uint32_t, uint32_t);

/*
 * Kept as out-of-line helpers: this body's ledger evidence is partial, so
 * it must compile to the same code (tools/wifi-refactor-brief.md).
 */
static uint32_t load_u32(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint8_t *load_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)load_u32(p);
}

void scan_next_channel(void)
{
    _Alignas(uint32_t) uint8_t channel_arg[2] = {0, 0};
    uint8_t preferred = g_scan->des_chan;
    uint8_t channel;
    struct net80211_scan *scan;
    uint32_t min_time, max_time, duration;

    if (preferred == 255)
        preferred = 0;

    for (;;) {
        scan = g_scan;
        uint8_t index = scan->chan_index;

        if (index >= scan->nchans) {
            channel = 255;
            break;
        }

        channel = load_ptr(&scan->chan_list)[index];
        if (!ieee80211_regdomain_chan_in_range(channel))
            goto skip_channel;

        const uint8_t *info = chm_get_chan_info(channel);
        if (info == 0) {
            wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_scan.c", 1463u);
            for (;;) {
            }
        }

        uint32_t channel_flags = load_u32(info + 8);
        scan = g_scan;
        if ((channel_flags & 3u) != 3u)
            goto skip_channel;

        if ((load_u32(&scan->type) & 0x0800u) != 0 &&
            chm_get_home_channel()[0] == channel)
            goto skip_channel;

        scan = g_scan;
        uint32_t scan_flags = load_u32(&scan->type);
        if ((scan_flags & NET80211_SCAN_T_DES_CHAN) != 0 && channel != preferred)
            goto skip_channel;
        if ((scan_flags & 0x10000u) != 0 &&
            (load_u32(info + 8) & 0x0200u) != 0)
            goto skip_channel;

        ++scan->chan_index;
        break;

    skip_channel:
        scan = g_scan;
        ++scan->chan_index;
    }

    channel_arg[0] = channel;
    if (channel == 255) {
        scan_done(0, 0);
        return;
    }

    const struct net80211_vap *sta =
        (const struct net80211_vap *)load_ptr(&g_ic.sta_vif);
    if (sta == 0) {
        wifi_log(1, 8, 2, "scan: sta is null");
        return;
    }

    scan = g_scan;
    if ((load_u32(&scan->type) & NET80211_SCAN_T_PASSIVE) != 0) {
        min_time = max_time = load_u32(&scan->passive);
    } else {
        int active = ieee80211_regdomain_is_active_scan(channel);
        scan = g_scan;
        if (active) {
            min_time = load_u32(&scan->active_min);
            max_time = load_u32(&scan->active_max);
        } else {
            min_time = max_time = load_u32(&scan->passive);
        }
    }

    if (sta->connect_status == 5) {
        scan = g_scan;
        if (load_u32(&scan->passive) == max_time &&
            load_u32(&scan->active_max) < max_time) {
            wifi_log(1, 8, 4, "reduce passive scan %d -> %d (connected)",
                     (unsigned)max_time, 120u);
            max_time = 120;
            min_time = load_u32(&g_scan->active_min);
        }
    }

    scan = g_scan;
    uint8_t status = scan->ss_state | NET80211_SCAN_SS_CHAN_PENDING;
    s_ch[1] = channel_arg[1];
    scan->ss_state = status;
    s_ch[0] = channel_arg[0];
    wifi_log(1, 8, 4, "perform scan: ss_state=0x%x, chan<%d,%d>, dur<%d,%d>",
             (unsigned)status, (unsigned)channel_arg[0],
             (unsigned)channel_arg[1], (unsigned)min_time,
             (unsigned)max_time);

    wifi_gpio_debug(14, 2);
    pm_on_coex_schm_status_config(1);

    duration = max_time;
    if (g_osi_funcs_p->_coex_status_get()) {
        pm_on_coex_schm_process_restart();
        min_time = 0;
        duration = g_osi_funcs_p->_coex_schm_curr_period_get() * 10u;
        if (max_time > 120u)
            duration = (max_time * duration) / 120u;
    }

    s_current_channel_duration = duration;
    chm_start_op(channel_arg, min_time, duration,
                 (void *)scan_op_start, (void *)scan_op_end, s_ch);
}
