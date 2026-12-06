/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint16_t dig_reg_cal;
extern uint16_t dig_reg_default;
extern uint8_t tx_reg_opt;
extern uint32_t tx_pocket_num;
extern uint8_t tx_contin_fcc_en;
extern uint8_t adaptive_test_en;
extern uint8_t fcc_mode_flag;
extern uint8_t phy_tx_pwr_track_en;
extern uint8_t phy_tx_pwr_correct_en;

extern void phy_set_rate(uint8_t);
extern void test_tx_frame(uint32_t, uint32_t, uint32_t,
                          uint32_t, uint32_t, uint32_t);
extern uint32_t GetStopCmd(void);

typedef uint32_t (*phy_reg_fn)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
typedef void (*phy_hook_fn)(void);

#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t WifiTxStart(uint32_t packed, uint32_t count, uint32_t arg2,
                     uint32_t arg3, uint32_t arg4, uint32_t arg5)
{
    const uint32_t upper = packed >> 16;
    const uint32_t lower = packed & UINT32_C(0xffff);

    phy_reg_fn reg = (phy_reg_fn)g_phyFuns[111];
    reg(109, 0, 6, 4, 0, *(const unsigned char *)&dig_reg_cal);

    if (tx_reg_opt != 0)
        phy_set_rate((uint8_t)lower);

    *(volatile uint32_t *)&tx_pocket_num = 0;
    *(volatile uint8_t *)&tx_contin_fcc_en = 0;
    MMIO32(0x6001c458) &= UINT32_C(0xffefffff);
    MMIO32(0x6001c400) &= UINT32_C(0xffdfffff);

    if (arg5 != 0 && adaptive_test_en == 0)
        ((phy_hook_fn)g_phyFuns[4])();

    MMIO32(0x60033ca8) = 0;

    if (count != 0) {
        test_tx_frame(upper, lower, count, arg2, arg3, arg4);
    } else {
        do {
            test_tx_frame(upper, lower, 1, arg2, arg3, arg4);
        } while (GetStopCmd() != 0);
    }

    if (fcc_mode_flag != 0) {
        ((phy_hook_fn)g_phyFuns[118])();
        *(volatile uint8_t *)&phy_tx_pwr_track_en = 0;
        *(volatile uint8_t *)&phy_tx_pwr_correct_en = 0;
        *(volatile uint8_t *)&fcc_mode_flag = 0;
    }

    if (arg5 != 0 && adaptive_test_en == 0)
        ((phy_hook_fn)g_phyFuns[5])();

    reg = (phy_reg_fn)g_phyFuns[111];
    reg(106, 0, 0, 3, 0, 12);

    reg = (phy_reg_fn)g_phyFuns[111];
    return reg(109, 0, 6, 4, 0, *(const unsigned char *)&dig_reg_default);
}
