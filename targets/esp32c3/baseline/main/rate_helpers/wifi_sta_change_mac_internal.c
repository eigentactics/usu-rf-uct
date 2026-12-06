/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void ieee80211_action_vendor_reset_seq_state(void);
extern void ic_set_mac(int, const uint8_t *);
extern void wifi_log(int, int, int, const char *, ...);

typedef uint8_t *node_ptr_t __attribute__((__may_alias__));
typedef uint16_t seq_word_t __attribute__((__may_alias__));

int wifi_sta_change_mac_internal(const uint8_t *mac, int reset_seq)
{
    if (mac == NULL)
        return ESP_ERR_INVALID_ARG;
    if (reset_seq != 0) {
        uint8_t *node = *(node_ptr_t *)(NET80211_CNX_BYTES +
                                       NET80211_CNX_OFFSET(current_bss));
        g_ic.sta_security.reset_nvs_pmk = 1;
        ieee80211_action_vendor_reset_seq_state();
        if (node != NULL) {
            for (unsigned offset = 174; offset < 210; offset += 2) {
                uint32_t value = g_osi_funcs_p->_rand();
                *(seq_word_t *)(node + offset) = (uint16_t)value;
            }
        }
        wifi_log(1, 4, 4, "Cleared driver PMK due to MAC change");
    }
    int program_mac = g_ic.init_state > 1; /* started */
    uint8_t *sta_mac = g_ic.sta_mac;
    memcpy(sta_mac, mac, 6);
    if (program_mac)
        ic_set_mac(0, sta_mac);
    wifi_log(1, 4, 4,
             program_mac
                 ? "Changed STA MAC to %02x:%02x:%02x:%02x:%02x:%02x"
                 : "Set STA MAC (not started yet): %02x:%02x:%02x:%02x:%02x:%02x",
             (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
             (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5]);
    return 0;
}
