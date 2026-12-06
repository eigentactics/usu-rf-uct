/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int hal_agreement_add_rx_ba(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);

int ic_add_rx_ba(uint32_t a0, uint32_t a1, uint32_t a2,
                 uint32_t a3, uint32_t a4, uint32_t a5)
{
    return hal_agreement_add_rx_ba(a1, a0, a2, a3, a4, a5);
}
