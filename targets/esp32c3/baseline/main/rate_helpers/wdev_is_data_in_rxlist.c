/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern void *hal_mac_rx_get_last_dscr(void);

typedef uint32_t rx_word_t __attribute__((__may_alias__));

__attribute__((__section__(".iram1.12")))
int wdev_is_data_in_rxlist(void)
{
    uintptr_t desc = *(const volatile rx_word_t *)&wDevCtrl.rx_head;
    const uintptr_t last = (uintptr_t)hal_mac_rx_get_last_dscr();

    while (desc != 0) {
        const uint32_t flags = *(const volatile rx_word_t *)desc;
        const uintptr_t next = *(const volatile rx_word_t *)(desc + 8u);
        const int has_data = (int)((flags >> 30) & 1u);

        if (has_data || desc == last)
            return has_data;

        desc = next;
    }

    return 0;
}
