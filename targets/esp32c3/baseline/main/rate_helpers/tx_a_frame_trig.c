/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t tx_queue;
extern volatile uint32_t *Plcp0AddrGet(uint32_t);
extern volatile uint32_t *ConfAddrGet(uint32_t);

uint32_t tx_a_frame_trig(void *arg0, void *arg1)
{
    (void)arg0;
    (void)arg1;

    volatile uint32_t *plcp = Plcp0AddrGet(10);
    volatile uint32_t *conf = ConfAddrGet(10);

    *(volatile uint32_t *)&tx_queue = 10;

    volatile uint32_t *reg_c34 = (volatile uint32_t *)(uintptr_t)0x60033c34u;
    volatile uint32_t *reg_c40 = (volatile uint32_t *)(uintptr_t)0x60033c40u;

    *reg_c34 = *reg_c34 | 0x2u;
    *reg_c40 = *reg_c40 | 0x3u;
    *conf = (*conf & 0xffc00fffu) | 0x00001000u;
    *plcp = *plcp | 0xc0000000u;

    return (uint32_t)(uintptr_t)conf;
}
