/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern void wdev_record_rx_linked_list(uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void wdev_dump_rx_linked_list(uint32_t first, uint32_t second)
{
    wdev_record_rx_linked_list(2);
    wifi_log(1, 32, 3, "reload(%x, %x)", first, second);

    for (unsigned i = 0; i < WDEV_RX_RECORD_NUM; i++) {
        const struct wdev_rx_record *entry = &s_record_list[i];
        wifi_log(1, 32, 3, "%u (%x, %x, %x, %x, %x)",
                 entry->time, entry->dscr_base, entry->dscr_last,
                 entry->dscr_next, entry->mac_reg_098, entry->mac_reg_094);
        wifi_log(1, 32, 3, "(%x, %x, %x, %x, %x)",
                 entry->rx_head, entry->rx_tail, entry->rx_tail_next,
                 entry->mac_reg_318, entry->mac_reg_320);
    }
}
