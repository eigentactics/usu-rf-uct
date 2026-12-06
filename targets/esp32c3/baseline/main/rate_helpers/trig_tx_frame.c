/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t tx_queue;
extern uint8_t tx_frame_enable;
extern uint32_t tx_frame_time;
extern uint32_t tx_frame_delay_us;

extern uint32_t Plcp0AddrGet(uint32_t queue);
extern uint32_t ConfAddrGet(uint32_t queue);

static inline volatile uint32_t *trig_tx_word(uint32_t addr)
{
    return (volatile uint32_t *)(uintptr_t)addr;
}

uint32_t trig_tx_frame(void *arg0, void *arg1)
{
    (void)arg0;
    (void)arg1;

    uint32_t plcp_addr = Plcp0AddrGet(tx_queue);
    uint32_t conf_addr = ConfAddrGet(tx_queue);

    if (tx_frame_enable != 0 &&
        (*trig_tx_word(0x60033c3cu) & 2u) != 0) {
        uint32_t last = *(volatile uint32_t *)&tx_frame_time;
        uint32_t now = *trig_tx_word(0x60035000u);
        uint32_t delay = *(volatile uint32_t *)&tx_frame_delay_us;

        if ((uint32_t)(now - last) > delay) {
            *trig_tx_word(0x60033c34u) |= 2u;
            *trig_tx_word(0x60033c40u) |= 3u;

            volatile uint32_t *conf = trig_tx_word(conf_addr);
            *conf = (*conf & 0xffc00fffu) | 0x00001000u;

            *trig_tx_word(plcp_addr) |= 0xc0000000u;
            tx_frame_time = *trig_tx_word(0x60035000u);
        }
    }

    return conf_addr;
}
