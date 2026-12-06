/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t PRBS9[1028];
extern uint32_t adv_end;

extern int phy_printf(const char *, ...);
extern void prbs9_gen(uint8_t *);
extern void rw_le_pq_ET_init(void);
extern void read_macaddr_from_otp(uint8_t *);
extern void rw_ble_CS_init(uint32_t, uint32_t, uint32_t, uint32_t,
                          uint32_t, uint32_t, uint32_t, uint32_t);
extern void rw_ble_adv_txptr_init(uint32_t, uint32_t, uint8_t *,
                                 uint32_t, uint8_t *, uint32_t);
extern void rw_ble_rxptr_init(void);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_pq_adv_evt_refresh(uint32_t, uint32_t, uint32_t);
extern uint32_t GetStopCmd(void);
extern uint32_t rf_rw_v9_le_disable(void);

/* Use a distinct C identifier so the two copies remain external calls. */
extern void *pq_memcpy(void *, const void *, size_t) __asm__("memcpy");

static const uint8_t payloads[44] = {
    0x02, 0x01, 0x01, 0x0a, 0x09, 0x50, 0x65, 0x64,
    0x6f, 0x6d, 0x65, 0x74, 0x65, 0x72, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x11, 0x07, 0xbd, 0x6a, 0x87, 0xf0, 0xff, 0x9c,
    0x78, 0x7c, 0x73, 0x39, 0x0a, 0x62, 0x20, 0x18,
    0x70, 0x14, 0x00, 0x00
};

static inline volatile uint32_t *reg32(uintptr_t address)
{
    return (volatile uint32_t *)address;
}

uint32_t rw_le_pq_adv_evt(void)
{
    enum { EVENT_TABLE = 0x3fcd0100 };
    struct {
        _Alignas(uint32_t) uint8_t mac[8];
        uint8_t scan_rsp[20];
        uint8_t adv[24];
    } buffers;

    phy_printf("RW pq BLE ADV\n");
    prbs9_gen(PRBS9);
    rw_le_pq_ET_init();
    read_macaddr_from_otp(buffers.mac);

    uint32_t mac_lo = (uint32_t)buffers.mac[0]
                    | ((uint32_t)buffers.mac[1] << 8)
                    | ((uint32_t)buffers.mac[2] << 16)
                    | ((uint32_t)buffers.mac[3] << 24);
    uint32_t mac_hi = (uint32_t)buffers.mac[4]
                    | ((uint32_t)buffers.mac[5] << 8);

    rw_ble_CS_init(0, 2000, 4, 0, 0, mac_lo, mac_hi, 39);
    pq_memcpy(buffers.adv, payloads, sizeof buffers.adv);
    pq_memcpy(buffers.scan_rsp, payloads + sizeof buffers.adv,
              sizeof buffers.scan_rsp);
    rw_ble_adv_txptr_init(0, 4, buffers.adv, 6, buffers.scan_rsp, 5);
    rw_ble_rxptr_init();

    *reg32(0x60031018u) |= 0x00000020u;
    *reg32(0x3fcd0200u) |= 0x00400000u;

    uint32_t clkn = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(EVENT_TABLE, (clkn + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0);
    rw_le_v9_wait_4_kick_start();
    phy_printf("adv start!\n");

    do {
        rw_le_v9_error_print();
        rw_le_pq_adv_evt_refresh(EVENT_TABLE, 1, 0);
        if (*(volatile uint32_t *)&adv_end != 0u &&
            (*reg32(0x60031014u) & 2u) == 0u) {
            phy_printf("adv done!\n");
            *reg32(0x60031000u) |= 0x02000000u;
            rf_rw_v9_le_disable();
        }
    } while (GetStopCmd() != 0u);

    phy_printf("rw done!\n");
    return rf_rw_v9_le_disable();
}
