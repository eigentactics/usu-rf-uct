/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void target_power_backoff(uint32_t);
extern uint32_t auto_ack_test(uint32_t, uint8_t, uint32_t);
extern uint32_t tx_ack_test(uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t);

uint32_t esp_txrx_test(uint32_t mode, uint32_t arg1, uint32_t arg2,
                       uint32_t backoff, uint32_t arg4, uint32_t arg5,
                       uint32_t arg6, uint32_t arg7)
{
    target_power_backoff(backoff);

    if (mode == 0)
        return auto_ack_test(arg1, (uint8_t)arg2, arg7);

    return tx_ack_test(0x0134fe18u, 770u, arg1, arg2, arg4,
                       3u, 1u, arg5, arg6, 1u);
}
