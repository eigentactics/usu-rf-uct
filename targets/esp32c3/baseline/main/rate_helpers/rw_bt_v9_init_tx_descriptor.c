/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Retail tail-calls rw_init_tx_descriptor with a0-a7 untouched, and its body uses all eight, so they
 * are declared and passed ((argfix batch, 2026-12-17)); it still compiles to a bare tail call. */
extern uint32_t rw_init_tx_descriptor(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                                      uint32_t);

uint32_t rw_bt_v9_init_tx_descriptor(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4,
                                     uint32_t a5, uint32_t a6, uint32_t a7)
{
    return rw_init_tx_descriptor(a0, a1, a2, a3, a4, a5, a6, a7);
}
