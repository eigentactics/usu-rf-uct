/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/scan.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *chm_get_chan_info(uint8_t);
extern int ieee80211_regdomain_is_active_scan(uint8_t);
extern int scan_send_probe(void);

/*
 * Kept as an out-of-line helper: this body's ledger evidence is partial,
 * so it must compile to the same code (see tools/wifi-refactor-brief.md).
 */
static uint32_t load_u32(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

/* chm_start_op() start callback: the scan channel is now current. */
void scan_op_start(const uint8_t *op, uint32_t arg)
{
    struct net80211_scan *scan = g_scan;
    unsigned state = (scan->ss_state & ~NET80211_SCAN_SS_CHAN_PENDING) | NET80211_SCAN_SS_ON_CHANNEL;
    scan->ss_state = (uint8_t)state;

    unsigned detail = op[1];
    unsigned channel = op[0];
    wifi_log(1, 8, 5, "scan operation: state=0x%x, chan<%d,%d>, arg=%p, status=%d",
             state, channel, detail, (void *)op, arg);

    uint8_t *chan_info = chm_get_chan_info(op[0]);
    if (chan_info == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_scan.c", 611);
        for (;;) {
        }
    }

    uint8_t ic_scan_flags = g_ic.scan_flags;
    if (ic_scan_flags & NET80211_IC_SCAN_F_OWE_CHANNEL_INSERTED)
        g_ic.scan_flags =
            (uint8_t)(ic_scan_flags | NET80211_IC_SCAN_F_OWE_CHANNEL_VISITED);

    scan = g_scan;
    uint32_t type = load_u32(&scan->type);
    scan->probe_index = (uint8_t)((type >> 13) & 1u);

    if ((type & NET80211_SCAN_T_PASSIVE) ||
        (load_u32(chan_info + 8) & 0x200u) ||
        !ieee80211_regdomain_is_active_scan(op[0])) {
        wifi_log(1, 8, 5, "passive scan, listen only");
        return;
    }

    (void)scan_send_probe();
}
