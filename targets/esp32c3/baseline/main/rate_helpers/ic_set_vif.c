/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "pp/hal_mac.h"
#include "pp/if_hwctrl.h"
#include "pp/wdev.h"

extern void wifi_log(int, int, int, const char *, ...);
extern uint32_t wifi_set_rx_policy(uint32_t);
extern uint32_t ic_enable_sniffer(void);
extern uint32_t ic_disable_sniffer(void);
extern uint32_t ic_disable_crypto(uint32_t, uint32_t);
extern uint32_t rc_disable_trc_by_interface(uint32_t);
extern uint32_t pm_force_scan_unlock(void);

void ic_set_vif(uint32_t vif, uint32_t op, void *addr,
                uint8_t param6, uint8_t param7, uint32_t crypto_arg)
{
    volatile uint8_t *const active = &wDevCtrl.ifx_enabled;
    volatile uint32_t *const rx_ctrl = &WIFI_MAC_REG32(WIFI_MAC_RX_CTRL_REG);
    const uint32_t vif_bit = UINT32_C(1) << (vif & 31u);

    switch (op) {
    case 2: {
        volatile struct ic_if_ctrl *entry = &if_ctrl[vif];
        entry->type = param6;
        entry->no_11b_rate = param7;
        return;
    }

    case 0: {
        if (vif == 0u) {
            wifi_log(1, 12, 4, "filter: set rx policy=%d", 1);
            wifi_set_rx_policy(1u);
        } else if (vif == 1u) {
            wifi_log(1, 12, 4, "filter: set rx policy=%d", 8);
            wifi_set_rx_policy(8u);
        } else if (vif == 3u) {
            ic_enable_sniffer();
        }

        volatile struct ic_if_ctrl *entry = memcpy(if_ctrl[vif].mac, addr, 6u);
        uint8_t mask = (uint8_t)(*active | vif_bit);
        entry->type = param6;
        entry->no_11b_rate = param7;
        *active = mask;

        if (mask != 0u) {
            uint32_t value = *rx_ctrl;
            *rx_ctrl = value | WIFI_MAC_RX_CTRL_ENABLE;
        }

        ic_disable_crypto(vif, crypto_arg);
        return;
    }

    case 1: {
        uint8_t mask = *active;
        if ((mask & vif_bit) != 0u) {
            *active = (uint8_t)(mask & ~vif_bit);
            rc_disable_trc_by_interface(vif);
        }

        if (*active == 0u) {
            uint32_t value = *rx_ctrl;
            *rx_ctrl = value & ~WIFI_MAC_RX_CTRL_ENABLE;
            pm_force_scan_unlock();
        }

        if (vif == 0u) {
            wifi_log(1, 12, 4, "filter: set rx policy=%d", 2);
            wifi_set_rx_policy(2u);
        } else if (vif == 1u) {
            wifi_log(1, 12, 4, "filter: set rx policy=%d", 9);
            wifi_set_rx_policy(9u);
        } else if (vif == 3u) {
            ic_disable_sniffer();
        }
        return;
    }

    default:
        wifi_log(6, 1, 1, "set vif: invalid index=%d", vif);
        return;
    }
}
