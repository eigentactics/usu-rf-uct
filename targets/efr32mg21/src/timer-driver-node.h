/*
 * EFR32xG21 RAIL timer driver's internal descriptor layout.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#ifndef EFR32_TIMER_DRIVER_NODE_H
#define EFR32_TIMER_DRIVER_NODE_H

#include <stddef.h>
#include <stdint.h>

struct timer_node;
typedef void (*timer_callback_t)(struct timer_node *, uint32_t, void *);

struct timer_node {
    volatile uint32_t expires;
    volatile uint32_t period;
    timer_callback_t volatile callback;
    void *volatile context;
    struct timer_node *volatile next;
    volatile uint8_t priority;
    volatile uint8_t active;
    volatile uint8_t pending;
};

_Static_assert(offsetof(struct timer_node, next) == 16, "timer link ABI");
_Static_assert(offsetof(struct timer_node, active) == 21, "timer active flag ABI");
_Static_assert(sizeof(struct timer_node) == 24, "timer descriptor ABI");

extern struct timer_node *volatile sli_rail_d620a81264ef4c96820fe504d41a4ec3;
extern volatile uint32_t sli_rail_3cd6e3eb26b79066c57acbc15bb361a0;

#endif
