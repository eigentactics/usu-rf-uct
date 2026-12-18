/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Retail tail-calls cbw40m_en with a0 untouched, and the callee reads it, so the
 * arguments are declared and passed (argfix batch, 2026-12-17); it still compiles to a bare tail call. */
extern uint32_t cbw40m_en(uint32_t);

uint32_t esp_phy_cbw40m_en(uint32_t a0)
{
    return cbw40m_en(a0);
}
