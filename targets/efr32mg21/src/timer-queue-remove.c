/*
 * Reconstructed EFR32xG21 RAIL timer queue removal.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "timer-driver-node.h"

uint32_t sli_rail_d1008e2751086b8b90f09902908ed2a4(struct timer_node *timer)
{
    struct timer_node *volatile *link = &sli_rail_d620a81264ef4c96820fe504d41a4ec3;
    for (struct timer_node *node = *link; node; node = *link) {
        if (node == timer) {
            *link = node->next;
            --sli_rail_3cd6e3eb26b79066c57acbc15bb361a0;
            return 1;
        }
        link = &node->next;
    }
    return 0;
}
