/*
 * Reconstructed EFR32xG21 RAIL timer queue service.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "timer-driver-node.h"

#define MAX_DELAY UINT32_C(0xbffffffc)

extern volatile uint8_t sli_rail_35985d5e207085bd0b2732f22402317a;
extern volatile uint8_t sli_rail_5782d0243456f19238863d289b193327;
extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);
extern uint32_t sli_rail_abc89e51fb0f0b165674472bafe45d14(void);
extern uint32_t sli_rail_aa3a995de07590d4d5e7e5cfad81bfea(void);
extern uint32_t sli_rail_d1008e2751086b8b90f09902908ed2a4(struct timer_node *timer);
extern uint32_t sli_rail_8931cfe3636cb537526bf64506d3cb6d(uint32_t deadline);
extern uint32_t sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e(void);

void sli_rail_2af208258cadf4bd85c12ebb02c90137(uint32_t now)
{
    uint32_t atomic = CORE_EnterAtomic();
    if (sli_rail_35985d5e207085bd0b2732f22402317a) {
        sli_rail_5782d0243456f19238863d289b193327 = 1;
        CORE_ExitAtomic(atomic);
        return;
    }
    sli_rail_35985d5e207085bd0b2732f22402317a = 1;

    for (;;) {
        sli_rail_5782d0243456f19238863d289b193327 = 0;
        if (sli_rail_abc89e51fb0f0b165674472bafe45d14()) {
            sli_rail_aa3a995de07590d4d5e7e5cfad81bfea();
        }

        struct timer_node *node = sli_rail_d620a81264ef4c96820fe504d41a4ec3;
        while (node) {
            if (node->active) {
                uint32_t expires = node->expires;
                if (expires == now || expires - now > MAX_DELAY) {
                    uint32_t period = node->period;
                    node->expires = expires + period;
                    uint8_t callback_pending = node->callback != 0;
                    node->active = period != 0;
                    node->pending = callback_pending;
                }
            }
            node = node->next;
        }

        struct timer_node *head;
        for (uint32_t delivered = 0;; ++delivered) {
            uint32_t count = sli_rail_3cd6e3eb26b79066c57acbc15bb361a0;
            head = sli_rail_d620a81264ef4c96820fe504d41a4ec3;
            if (delivered >= count) {
                break;
            }
            struct timer_node *chosen = 0;
            uint8_t priority = UINT8_MAX;
            for (node = head; node; node = node->next) {
                if (node->pending) {
                    uint8_t candidate = node->priority;
                    if (candidate <= priority) {
                        priority = candidate;
                        chosen = node;
                    }
                }
            }
            if (!chosen) {
                break;
            }
            uint32_t expires = chosen->expires;
            uint32_t period = chosen->period;
            chosen->pending = 0;
            timer_callback_t callback = chosen->callback;
            void *context = chosen->context;
            callback(chosen, expires - period, context);
        }

        struct timer_node *next = 0;
        uint32_t best = UINT32_MAX;
        for (node = head; node; node = node->next) {
            if (node->active) {
                uint32_t remaining = node->expires - now;
                if (remaining == 0 || remaining > MAX_DELAY) {
                    best = 0;
                    next = node;
                } else if (remaining <= best) {
                    best = remaining;
                    next = node;
                }
            }
        }
        if (next && sli_rail_d1008e2751086b8b90f09902908ed2a4(next)) {
            head = sli_rail_d620a81264ef4c96820fe504d41a4ec3;
            sli_rail_d620a81264ef4c96820fe504d41a4ec3 = next;
            next->next = head;
            ++sli_rail_3cd6e3eb26b79066c57acbc15bb361a0;
        }

        head = sli_rail_d620a81264ef4c96820fe504d41a4ec3;
        uint32_t retry = 0;
        // Keep the queue service's original low-address read when the list is empty.
        if (*(const volatile uint8_t *)((uintptr_t)head + offsetof(struct timer_node, active))) {
            retry = sli_rail_8931cfe3636cb537526bf64506d3cb6d(head->expires);
        }
        now = sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e();
        if (!retry && !sli_rail_5782d0243456f19238863d289b193327) {
            break;
        }
    }
    sli_rail_35985d5e207085bd0b2732f22402317a = 0;
    CORE_ExitAtomic(atomic);
}
