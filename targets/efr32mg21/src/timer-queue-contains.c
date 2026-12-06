/*
 * Reconstructed EFR32xG21 RAIL timer queue lookup.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "timer-driver-node.h"

uint32_t sli_rail_a741044b416d54c41874013f6f8e3672(const struct timer_node *timer)
{
    const volatile struct timer_node *node = sli_rail_d620a81264ef4c96820fe504d41a4ec3;
    while (node) {
        if (node == timer) {
            return 1;
        }
        node = node->next;
    }
    return 0;
}
