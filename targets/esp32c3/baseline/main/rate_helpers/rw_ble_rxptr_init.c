/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_ble_init_rx_descryptor(uint32_t, uint32_t, uint32_t,
                                         uint32_t, uint32_t, uint32_t);

uint32_t rw_ble_rxptr_init(void)
{
    (void)rw_ble_init_rx_descryptor(0x3fcd02c0u, 0x3fcd02e0u,
                                   0x3fcd0b00u, 0x3fcd0700u, 1u, 1u);

    return rw_ble_init_rx_descryptor(0x3fcd02e0u, 0x3fcd02c0u,
                                    0x3fcd0f00u, 0x3fcd1300u, 1u, 1u);
}
