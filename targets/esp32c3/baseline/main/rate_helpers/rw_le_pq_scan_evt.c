/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);
extern void rw_le_pq_ET_init(void);
extern void read_macaddr_from_otp(uint8_t *mac);
extern void rw_ble_CS_init(uint32_t, uint32_t, uint32_t, uint32_t,
                          uint32_t, uint32_t, uint32_t, uint32_t);
extern void rw_ble_scan_txptr_init(uint32_t, uint32_t);
extern void rw_ble_rxptr_init(void);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_pq_scan_evt_refresh(uint32_t, uint32_t, uint32_t);
extern uint32_t GetStopCmd(void);
extern uint32_t rf_rw_v9_le_disable(void);

uint32_t rw_le_pq_scan_evt(void)
{
    const uint32_t et = UINT32_C(0x3fcd0100);
    volatile uint32_t *const reg18 =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031018);
    volatile uint32_t *const reg364 =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031364);
    _Alignas(uint32_t) uint8_t mac[8];

    phy_printf("RW pq BLE SCAN\n");
    rw_le_pq_ET_init();
    read_macaddr_from_otp(mac);

    const uint32_t mac_lo = (uint32_t)mac[0]
                          | ((uint32_t)mac[1] << 8)
                          | ((uint32_t)mac[2] << 16)
                          | ((uint32_t)mac[3] << 24);
    const uint32_t mac_hi = (uint32_t)mac[4] | ((uint32_t)mac[5] << 8);
    rw_ble_CS_init(1, 2000, 9, 0, 0, mac_lo, mac_hi, 39);
    rw_ble_scan_txptr_init(3, 3);
    rw_ble_rxptr_init();

    *reg18 = *reg18 | UINT32_C(0x20);
    *reg364 = (*reg364 & ~UINT32_C(0x1ff)) | UINT32_C(1);

    const uint32_t clkn = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clkn + UINT32_C(2)) & UINT32_C(0x0ffffffe));
    rw_le_v9_kick_start(0);
    rw_le_v9_wait_4_kick_start();
    phy_printf("scan start!\n");

    do {
        rw_le_v9_error_print();
        rw_le_pq_scan_evt_refresh(et, 1, 0);
    } while (GetStopCmd() != 0);

    phy_printf("rw done!\n");
    return rf_rw_v9_le_disable();
}
