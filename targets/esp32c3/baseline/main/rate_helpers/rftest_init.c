/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern int phy_printf(const char *, ...);

extern void open_pwr_domain(void);
extern void phy_get_romfunc_addr(void);
extern void phy_init(void);
extern void mac_init(void);
extern void crypto_disable(void);
extern void FillTxPacket(uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint32_t, uint32_t, uint32_t);
extern void bt_testmode_init(void);
extern void rftest_optimize(void);
extern void rf_version_print(void);

uint32_t rftest_init(void)
{
    volatile uint8_t *const param = phy_param;

    phy_printf("rftest_init  start\n");
    param[534] = 1;

    open_pwr_domain();
    phy_get_romfunc_addr();
    *(volatile uint32_t *)(uintptr_t)0x60026014u = UINT32_MAX;

    phy_init();
    mac_init();
    crypto_disable();
    FillTxPacket(0x000a0400u, 1024u, 0u, 0u, 0u, 0u,
                 1u, 2u, 3u, 4u, 5u, 6u);
    bt_testmode_init();
    rftest_optimize();

    param[796] = 0;
    param[795] = 0;
    rf_version_print();

    return (uint32_t)phy_printf("*RFTestBIN %d\n", 118);
}
