/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/hal_mac.h"
#include "pp/wdev.h"

typedef uint32_t __attribute__((__may_alias__)) alias_u32;

#define WORD_AT(addr) (*(volatile alias_u32 *)(addr))
#define MAC_REG(offset) WORD_AT((uintptr_t)0x60033000u + (offset))

void __attribute__((section(".iram1.38")))
wdev_record_rx_linked_list(uint32_t index)
{
    if (index > 2u)
        return;

    uint32_t timestamp = (uint32_t)g_osi_funcs_p->_esp_timer_get_time();
    struct wdev_rx_record *record = &s_record_list[index];

    WORD_AT(&record->time) = timestamp;
    WORD_AT(&record->dscr_base) = WORD_AT(WIFI_MAC_RX_DSCR_BASE_REG);
    WORD_AT(&record->dscr_last) = WORD_AT(WIFI_MAC_RX_DSCR_LAST_REG);
    WORD_AT(&record->dscr_next) = WORD_AT(WIFI_MAC_RX_DSCR_NEXT_REG);
    WORD_AT(&record->mac_reg_098) = MAC_REG(0x098u);
    WORD_AT(&record->mac_reg_094) = MAC_REG(0x094u);

    uint32_t head = WORD_AT(&wDevCtrl.rx_head);
    uint32_t tail = WORD_AT(&wDevCtrl.rx_tail);
    WORD_AT(&record->rx_head) = head;
    WORD_AT(&record->rx_tail) = tail;
    WORD_AT(&record->rx_tail_next) =
        WORD_AT(&((const struct pp_lldesc *)(uintptr_t)tail)->next);

    WORD_AT(&record->mac_reg_318) = MAC_REG(0x318u);
    WORD_AT(&record->mac_reg_320) = MAC_REG(0x320u);
}
