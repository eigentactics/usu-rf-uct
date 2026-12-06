/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int hal_mac_is_dma_enable(void);
extern uint32_t hal_mac_interrupt_get_event(void);
extern uint32_t hal_pwr_interrupt_get_event(void);
extern void hal_mac_interrupt_clr_event(uint32_t);
extern void hal_pwr_interrupt_clr_event(uint32_t);
extern void wdev_process_tbtt(uint32_t);
extern void wdev_process_tsf_timer(uint32_t);
extern void wdev_process_beacon_filter(void);
extern void pp_post(uint32_t, uint32_t);
extern void lmacProcessRxSucData(void);
extern void lmacPostTxComplete(void);
extern void lmacProcessAllTxTimeout(void);
extern void lmacProcessCollisions(void);

__attribute__((section(".iram1.36")))
void wDev_ProcessFiq(void)
{
    uint32_t mac_events = 0;

    for (;;) {
        /* Keep the previous MAC event value while DMA is enabled. */
        if (!hal_mac_is_dma_enable())
            mac_events = hal_mac_interrupt_get_event();

        uint32_t pwr_events = hal_pwr_interrupt_get_event();
        if ((mac_events | pwr_events) == 0)
            return;

        hal_mac_interrupt_clr_event(mac_events);
        hal_pwr_interrupt_clr_event(pwr_events);

        uint32_t tbtt_events = pwr_events & 0x01eu;
        if (tbtt_events != 0)
            wdev_process_tbtt(tbtt_events);

        uint32_t tsf_events = pwr_events & 0x1e0u;
        if (tsf_events != 0)
            wdev_process_tsf_timer(tsf_events);

        if (mac_events & 0x00008000u)
            wdev_process_beacon_filter();
        if (mac_events & 0x00200000u)
            pp_post(14u, 1u);
        if (mac_events & 0x01004000u)
            lmacProcessRxSucData();
        if (mac_events & 0x00000080u)
            lmacPostTxComplete();
        if (mac_events & 0x00080000u)
            lmacProcessAllTxTimeout();
        if (mac_events & 0x00000100u)
            lmacProcessCollisions();
    }
}
