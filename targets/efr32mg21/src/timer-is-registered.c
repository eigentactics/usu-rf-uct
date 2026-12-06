/*
 * Reconstructed EFR32xG21 RAIL timer registration predicate.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "timer-driver-node.h"

extern uint32_t sli_rail_a741044b416d54c41874013f6f8e3672(const struct timer_node *timer);

uint32_t sli_rail_c9f5f82992a5491cdc5f474e9fb4397f(const struct timer_node *timer)
{
    return sli_rail_a741044b416d54c41874013f6f8e3672(timer);
}
