/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t init_param_default[128];
extern uint8_t phy_param[844];

extern int phy_printf(const char *, ...);
extern volatile uint32_t *Plcp1AddrGet(uint32_t);
extern volatile uint32_t *Plcp0AddrGet(uint32_t);
extern void rtc_wdt_feed(void);
extern void register_chipv7_phy(uint8_t *, void *, uint32_t);
extern void chip_v7_set_chan(uint32_t, uint32_t);
extern void target_power_backoff(uint32_t);
extern void FillTxPacket(void *, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t);
extern void WifiTxStart(uint32_t, uint32_t, uint32_t,
                        uint32_t, uint32_t, uint32_t);
extern void fill_txbeacon(uint8_t *, uint8_t *, uint8_t *,
                          uint8_t *, uint8_t *);
extern void ets_delay_us(uint32_t);
extern uint32_t GetStopCmd(void);

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))
#define TEST_TIMER REG32(0x60035000u)

uint32_t crystal_test(void *power_arg, void *tx_base, uint32_t tx_arg)
{
    _Alignas(4) uint8_t beacon[20];
    _Alignas(16) uint8_t calibration[2048];

    beacon[1] = 0;
    volatile uint32_t *plcp1 = Plcp1AddrGet(10);
    volatile uint32_t *plcp0 = Plcp0AddrGet(10);
    for (unsigned i = 4; i < 18; ++i)
        beacon[i] = 0;

    const uint32_t power = (uint32_t)(uintptr_t)power_arg;
    const uint32_t low_byte = (power + 8u) & 0xffu;
    const uint32_t beacon_power = (low_byte ^ 0x80u) - 0x80u;

    for (;;) {
        phy_printf("\nnew loop begin:\n\n");
        rtc_wdt_feed();

        uint32_t start = TEST_TIMER;
        register_chipv7_phy(init_param_default, calibration, 2);
        chip_v7_set_chan(14, 0);
        phy_printf("WifiInit_TIME=%dus\n\n", (int32_t)(TEST_TIMER - start));

        target_power_backoff(power);
        start = TEST_TIMER;
        FillTxPacket((void *)((uintptr_t)tx_base + 0xa0000u),
                     1000, 0, 18, 0, 0, 1, 2, 3, 4, 5, 6);
        WifiTxStart(0xa0012u, 200, tx_arg, 0, 0, 1);
        phy_printf("TX_TIME=%dus\n\n", (int32_t)(TEST_TIMER - start));

        beacon[3] = 0;
        target_power_backoff(beacon_power);
        fill_txbeacon(&beacon[2], &beacon[1], &beacon[3],
                      phy_param + 0x120, &beacon[4]);

        start = TEST_TIMER;
        chip_v7_set_chan(1, 0);
        REG32(0x60033ca8u) = 0;
        *plcp1 = (*plcp1 & 0xfffe0fffu) | 0x1000u;
        *plcp1 &= 0xf9ffffffu;

        unsigned attempt = 0;
        for (;;) {
            REG32(0x60033c04u) = 0x40000002u;
            REG32(0x60033c34u) |= 0x84u;
            REG32(0x60033c40u) |= 0x81u;
            *plcp0 |= 0xc0000000u;

            while ((REG32(0x60033c3cu) & 0x80u) == 0) {
                if (TEST_TIMER - start >= 400000u) {
                    attempt = 1;
                    ++beacon[1];
                    break;
                }
            }

            if ((REG32(0x60033c68u) >> 28) != 0)
                phy_printf("0x%x\n", (unsigned)REG32(0x60033c68u));

            ets_delay_us(5000);
            if (TEST_TIMER - start >= 200000u && attempt != 0)
                break;
            if (++attempt == 3)
                break;
        }

        uint32_t elapsed = TEST_TIMER - start;
        if (elapsed < 200000u) {
            uint32_t delays = (200000u - elapsed) / 1000u;
            for (uint32_t i = 0; i < delays; ++i)
                ets_delay_us(1000);
        }

        phy_printf("BEA_TIME=%dus\n\n", (int32_t)(TEST_TIMER - start));

        uint32_t watchdog_resets = REG32(0x60008050u);
        beacon[2] = (uint8_t)(watchdog_resets > 250u ? 250u : watchdog_resets);
        if (beacon[1] > 250u)
            beacon[1] = 250u;

        phy_printf("WatchDog_rst_num=%d\n\n", (int32_t)watchdog_resets);
        phy_printf("UNTX BEACON NUM=%d\n\n", (int)beacon[1]);
        phy_printf("%d, %d, %d\n\n",
                   (int)beacon[2], (int)beacon[1], (int)beacon[3]);

        uint32_t result = GetStopCmd();
        if (result == 0)
            return result;
    }
}
