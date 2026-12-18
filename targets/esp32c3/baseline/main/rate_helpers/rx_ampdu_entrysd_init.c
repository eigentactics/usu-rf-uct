/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Retail tail-calls rx_ampdu_entrysd_fresh with a0-a1 untouched, and the callee reads both, so the
 * arguments are declared and passed (argfix batch, 2026-12-17); it still compiles to a bare tail call. */
extern uint32_t rx_ampdu_entrysd_fresh(uint32_t, uint32_t);

uint32_t rx_ampdu_entrysd_init(uint32_t a0, uint32_t a1)
{
    return rx_ampdu_entrysd_fresh(a0, a1);
}
