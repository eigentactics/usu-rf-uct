/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];

extern uint32_t Plcp1AddrGet(uint32_t);
extern uint32_t Plcp0AddrGet(uint32_t);
extern void rtc_wdt_feed(void);
extern void phy_init(void);
extern void chip_v7_set_chan(uint32_t, uint32_t);
extern void target_power_backoff(uint32_t);
extern void FillTxPacket(uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t);
extern void WifiTxStart(uint32_t, uint32_t, uint32_t,
                        uint32_t, uint32_t, uint32_t);
extern void fill_txbeacon(uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *);
extern void ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);

#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))

static uint32_t burnin_timer(void)
{
    return MMIO32(0x60035000u);
}

uint32_t burnin_test_func(void *arg0, void *arg1)
{
    (void)arg0;
    (void)arg1;

    uint8_t untx_beacon_count = 0;
    uintptr_t plcp1 = Plcp1AddrGet(10);
    uintptr_t plcp0 = Plcp0AddrGet(10);
    _Alignas(uint32_t) uint8_t beacon_data[14] = {0};
    uint8_t watchdog_count;
    uint8_t beacon_result;

    rtc_wdt_feed();
    uint32_t start = burnin_timer();
    phy_init();
    chip_v7_set_chan(14, 0);
    phy_printf("WifiInit_TIME=%dus\n\n", (int32_t)(burnin_timer() - start));

    target_power_backoff(8);
    start = burnin_timer();
    FillTxPacket(0x000a03e8u, 1000, 0, 18, 0, 0, 1, 2, 3, 4, 5, 6);
    WifiTxStart(0x000a0012u, 60, 3000, 0, 0, 1);
    phy_printf("TX_TIME=%dus\n\n", (int32_t)(burnin_timer() - start));

    beacon_result = 0;
    fill_txbeacon(&watchdog_count, &untx_beacon_count, &beacon_result,
                  phy_param + 0x120, beacon_data);

    start = burnin_timer();
    chip_v7_set_chan(1, 0);
    MMIO32(0x60033ca8u) = 0;
    MMIO32(plcp1) = (MMIO32(plcp1) & 0xfffe0fffu) | 0x1000u;
    MMIO32(plcp1) &= 0xf9ffffffu;

    uint32_t attempt = 0;
    do {
        MMIO32(0x60033c04u) = 0x40000002u;
        MMIO32(0x60033c34u) |= 0x84u;
        MMIO32(0x60033c40u) |= 0x81u;
        MMIO32(plcp0) |= 0xc0000000u;

        while ((MMIO32(0x60033c3cu) & 0x80u) == 0) {
            if (burnin_timer() - start > 399999u) {
                ++untx_beacon_count;
                attempt = 1;
                break;
            }
        }

        if ((MMIO32(0x60033c68u) >> 28) != 0)
            phy_printf("0x%x\n", MMIO32(0x60033c68u));

        ets_delay_us(5000);
        if (burnin_timer() - start > 199999u && attempt != 0)
            break;
    } while (++attempt != 4);

    uint32_t elapsed = burnin_timer() - start;
    if (elapsed <= 199999u) {
        uint32_t delays = (200000u - elapsed) / 1000u;
        for (uint32_t i = 0; i < delays; ++i)
            ets_delay_us(1000);
    }

    phy_printf("BEA_TIME=%dus\n\n", (int32_t)(burnin_timer() - start));

    uint32_t watchdog_raw = MMIO32(0x60008050u);
    watchdog_count = (uint8_t)(watchdog_raw > 250u ? 250u : watchdog_raw);
    if (untx_beacon_count > 250u)
        untx_beacon_count = 250;

    phy_printf("WatchDog_rst_num=%d\n\n", (int32_t)watchdog_raw);
    phy_printf("UNTX BEACON NUM=%d\n\n", untx_beacon_count);
    return (uint32_t)phy_printf("%d, %d, %d\n\n",
                                watchdog_count, untx_beacon_count, beacon_result);
}
