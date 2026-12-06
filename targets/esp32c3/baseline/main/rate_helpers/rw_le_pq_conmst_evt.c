/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t PRBS9[1028];
extern int phy_printf(const char *, ...);

extern void rw_le_v9_em_clean(uint32_t, uint32_t);
extern void prbs9_gen(uint8_t *);
extern void rw_v9_init_em_radio_table(void);

extern void rw_le_v9_prep_et(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

extern void rw_le_v9_prep_cs(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

extern void rw_le_v9_set_etptr(uint32_t);
extern void rw_le_v9_set_currentrxdescptr(uint32_t);
extern void rf_rw_v9_le_enable(void);
extern uint32_t rf_rw_v9_le_disable(void);
extern void read_macaddr_from_otp(uint8_t *);
extern void rw_ble_con_txptr_init(uint32_t, uint8_t *, uint32_t,
                                uint8_t *, uint32_t);
extern void rw_ble_rxptr_init(void);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_pq_conm_refresh(uint32_t, uint32_t *, uint32_t *);
extern uint32_t GetStopCmd(void);

/* Use the external memcpy symbol even when building with builtins enabled. */
extern void *copy_payload(void *, const void *, size_t) __asm__("memcpy");

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define MMIO16(addr) (*(volatile uint16_t *)(uintptr_t)(addr))

#define EM_BASE UINT32_C(0x3fcd0000)
#define LE_BASE UINT32_C(0x60031000)

static const uint8_t payload_template[24] = {
    0x02, 0x01, 0x01, 0x0a, 0x09, 0x50, 0x65, 0x64,
    0x6f, 0x6d, 0x65, 0x74, 0x65, 0x72, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
};

static void count_completed_tx(uint32_t addr, uint32_t *count)
{
    if (MMIO32(addr) & UINT32_C(0x8000)) {
        ++*(volatile uint32_t *)count;
        MMIO32(addr) &= UINT32_C(0xffff7fff);
    }
}

uint32_t rw_le_pq_conmst_evt(uint32_t timing, uint32_t param1,
                            uint32_t param2, uint32_t target)
{
    const uint32_t et = EM_BASE + 0x100;
    const uint32_t cs = EM_BASE + 0x200;
    uint32_t counts[2] = {0, 0};
    _Alignas(8) union {
        uint8_t bytes[8];
        uint16_t halves[4];
        uint32_t words[2];
    } mac;
    _Alignas(8) uint8_t payload[24];
    uint32_t mac_lo, mac_hi, reg, lo, hi, clock;

    phy_printf("RW pq BLE CONM\n");
    rw_le_v9_em_clean(EM_BASE, 1024);
    prbs9_gen(PRBS9);
    rw_v9_init_em_radio_table();

    rw_le_v9_prep_et(
        et, 15, 0, 0, 0, 0, 0, 0,
        2, 0, 0, UINT32_C(0x1fe68100), 0,
        1000, 0, 0, 15, 0);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(EM_BASE + 0x2c0);
    rf_rw_v9_le_enable();

    MMIO32(cs) |= UINT32_C(0x00400000);
    read_macaddr_from_otp(mac.bytes);

    reg = MMIO32(LE_BASE + 0x120);
    mac_hi = mac.halves[2];
    mac_lo = mac.words[0];
    MMIO32(LE_BASE + 0x120) = (reg & UINT32_C(0xffffc000)) | 2000u;
    MMIO32(LE_BASE) &= UINT32_C(0xffffbfff);

    rw_le_v9_prep_cs(
        cs, 2, 1, 1, 1, 0, 1, 0,
        /* Stack arguments, offsets 0 through 136. */
        0, 0, 0, timing, timing,
        0, 1, 1, mac_lo, mac_hi,
        UINT32_C(0xae69bed2), UINT32_C(0x00555555), param1, 10, 0,
        0, param2, 0, 0, 0,
        0, 0, 0, 0, 10,
        1, EM_BASE + 0x300, 1000, 0, 7,
        0, 255, 0, UINT32_C(0xdeadbeef), UINT32_C(0xbeef));

    lo = MMIO16(EM_BASE + 0x222);
    hi = MMIO16(EM_BASE + 0x224);
    (void)MMIO16(EM_BASE + 0x222);
    reg = ((hi << 16) | lo) | UINT32_C(0xffff);
    MMIO16(EM_BASE + 0x222) = (uint16_t)reg;
    (void)MMIO16(EM_BASE + 0x224);
    MMIO16(EM_BASE + 0x224) = (uint16_t)(reg >> 16);

    MMIO32(EM_BASE + 0x224) |= UINT32_C(0xffff);

    lo = MMIO16(EM_BASE + 0x226);
    hi = MMIO16(EM_BASE + 0x228);
    reg = ((hi << 16) | lo) | UINT32_C(0x1f);
    (void)MMIO16(EM_BASE + 0x226);
    MMIO16(EM_BASE + 0x226) = (uint16_t)reg;
    (void)MMIO16(EM_BASE + 0x228);
    MMIO16(EM_BASE + 0x228) = (uint16_t)(reg >> 16);

    copy_payload(payload, payload_template, sizeof payload);
    rw_ble_con_txptr_init(20, payload, 6, PRBS9, 5);
    rw_ble_rxptr_init();

    MMIO32(LE_BASE + 0x18) |= UINT32_C(0x20);
    MMIO32(cs) |= UINT32_C(0x00400000);
    MMIO32(LE_BASE) &= UINT32_C(0xfffbffff);
    MMIO32(LE_BASE) &= UINT32_C(0xfff7ffff);
    MMIO32(LE_BASE) |= UINT32_C(0x00100000);

    clock = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clock + 2u) & UINT32_C(0x0ffffffe));
    rw_le_v9_kick_start(0);
    rw_le_v9_wait_4_kick_start();

    count_completed_tx(EM_BASE + 0x300, &counts[0]);
    phy_printf("conm start!\n");

    for (;;) {
        count_completed_tx(EM_BASE + 0x300, &counts[0]);
        count_completed_tx(EM_BASE + 0x320, &counts[0]);
        rw_le_v9_error_print();
        rw_le_pq_conm_refresh(et, &counts[0], &counts[1]);

        if (counts[0] == target) {
            rf_rw_v9_le_disable();
            return (uint32_t)phy_printf("done:t%d r%d\n",
                                        (int)counts[0], (int)counts[1]);
        }

        if (GetStopCmd() == 0) {
            phy_printf("rw done!\n");
            return rf_rw_v9_le_disable();
        }
    }
}
