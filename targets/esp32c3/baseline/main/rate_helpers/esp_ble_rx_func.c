/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t u32;

extern uint8_t lerx_valid;
extern uint8_t esp_rx_valid;
extern uint8_t esp_rx_result[12];
extern uint8_t short_log_en;
extern int phy_printf(const char *, ...);

extern void rw_le_v9_em_clean(u32, u32);
extern void rw_v9_init_em_radio_table(void);
extern void rw_le_v9_prep_et(
    u32, u32, u32, u32, u32, u32, u32, u32,
    u32, u32, u32, u32, u32, u32, u32, u32, u32, u32);
extern void rw_le_v9_set_etptr(u32);
extern void rw_le_v9_set_currentrxdescptr(u32);
extern void rf_rw_v9_le_enable(void);
extern void rf_rw_v9_le_disable(void);
extern u32 ble_xtal_freq_cal(u32, u32, u32);
extern void rw_le_v9_prep_cs(
    u32, u32, u32, u32, u32, u32, u32, u32,
    u32, u32, u32, u32, u32, u32, u32, u32,
    u32, u32, u32, u32, u32, u32, u32, u32,
    u32, u32, u32, u32, u32, u32, u32, u32,
    u32, u32, u32, u32, u32, u32, u32, u32,
    u32, u32, u32);
extern void rw_le_v9_init_rx_descryptor(u32, u32, u32, u32);
extern u32 rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(u32, u32);
extern void rw_le_v9_kick_start(u32);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern u32 ble_pll_track_refesh(void);
extern u32 GetStopCmd(void);

/* Eight RV32 register arguments, then three word-sized stack arguments. */
extern void rw_le_v9_rxstat_unpack_adv(
    u32, u32 *, u32 *, u32 *, u32 *, u32 *, u32 *, u32 *,
    u32 *, u32 *, u32 *);
extern void rw_le_v9_set_rxundone(u32);
extern void rw_le_v9_rx_phyinfo(u32, u32, u32 *, u32 *, u32 *, u32 *);

typedef u32 result_word __attribute__((__may_alias__));

#define MMIO32(addr) (*(volatile u32 *)(uintptr_t)(addr))

static int32_t signed_low_byte(u32 word)
{
    return (int32_t)(word & 0xffu) - (int32_t)((word & 0x80u) << 1);
}

uint32_t esp_ble_rx_func(uint32_t chan, uint32_t syncw, uint32_t rate)
{
    const u32 em = 0x3fcd0000u;
    const u32 regs = 0x60031000u;
    const u32 et = em + 0x100u;
    const u32 cs = em + 0x200u;
    const u32 rx0 = em + 0x2c0u;
    const u32 rx1 = em + 0x2e0u;
    const u32 buf0 = em + 0xb00u;
    const u32 buf1 = em + 0xf00u;
    const u32 cal_chan = chan & 0xffffu;

    phy_printf("ble_rx, chan=%d, syncw=0x%x, rate=%d\n",
               (int32_t)chan, syncw, (int32_t)rate);
    lerx_valid = 0;
    rw_le_v9_em_clean(em, 1024);
    rw_v9_init_em_radio_table();
    rw_le_v9_prep_et(et, 15, 0, 0, 0, 0, 0, 0,
                    2, 0, 0, 0x1fe68100u, 0, 1000, 0, 0, 10, 0);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(rx0);
    rf_rw_v9_le_enable();
    MMIO32(regs + 0xd0u) |= 0x08000000u;
    ble_xtal_freq_cal(1, cal_chan, 0);

    rw_le_v9_prep_cs(
        cs, 10, 1, 0, 0, 0, 1, 0,
        0, 0, 0, rate, rate, 0, 1, 1,
        0xdeadbeefu, 0xbeefu, syncw, 0x555555u, chan, 10, 0, 0,
        4, 0, 0, 0, 0, 0, 0, 0,
        0x7fffu, 1, 0, 0, 0, 7, 0, 255,
        0, 0xdeadbeefu, 0xbeefu);
    MMIO32(cs) |= 0x00400000u;
    rw_le_v9_init_rx_descryptor(rx0, rx1, buf0, em + 0x700u);
    rw_le_v9_init_rx_descryptor(rx1, rx0, buf1, em + 0x1300u);

    MMIO32(em + 0x300u) = 0xfa010320u;
    MMIO32(em + 0x304u) = 0;
    MMIO32(em + 0x304u) = (MMIO32(em + 0x304u) & 0xffff0000u) | 0x340u;
    MMIO32(em + 0x320u) = 0xfa010300u;
    MMIO32(em + 0x324u) = 0;
    MMIO32(em + 0x324u) = (MMIO32(em + 0x324u) & 0xffff0000u) | 0x340u;

    MMIO32(regs + 0x18u) |= 0x20u;
    rw_le_v9_set_rawstp_et(et, (rw_le_v9_get_clkn() + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0);
    rw_le_v9_wait_4_kick_start();
    phy_printf("RW LE V9 RX PER\n");

    u32 out[14];
    for (unsigned i = 0; i < 14; ++i)
        ((volatile u32 *)out)[i] = 0;

    u32 stop_polls = 0;
    u32 received = 0, good = 0;
    u32 count224 = 0, count228 = 0, count204 = 0;
    u32 count216 = 0, count212 = 0;
    u32 sum_rssi = 0, sum_in = 0, sum_full = 0, sum_gain = 0;
    u32 max_rssi = 0, min_rssi = 0;
    int32_t last_rssi = 0, last_in = 0, last_full = 0;
    u32 last_gain = 0;

    for (;;) {
        rw_le_v9_error_print();
        u32 refresh = ble_pll_track_refesh();
        u32 cmd = GetStopCmd();
        int stopping = cmd == 0 || cmd == 3 || refresh != 0;

        if (stopping) {
            MMIO32(regs) |= 0x04000000u;
            while (!(MMIO32(regs + 0x14u) & 0x20u)) {
                MMIO32(regs) |= 0x04000000u;
                if (++stop_polls > 10000u)
                    break;
            }
            MMIO32(regs + 0x18u) |= 0x20u;
        }

        for (unsigned i = 0; i < 2; ++i) {
            u32 desc = i == 0 ? rx0 : rx1;
            u32 buf = i == 0 ? buf0 : buf1;
            if (!(MMIO32(desc) & 0x8000u))
                continue;

            rw_le_v9_rxstat_unpack_adv(
                desc, &out[0], &out[3], &out[4], &out[5], &out[9],
                &out[1], &out[7], &out[6], &out[2], &out[8]);
            rw_le_v9_set_rxundone(desc);
            rw_le_v9_rx_phyinfo(desc, buf, &out[10], &out[11],
                                &out[12], &out[13]);

            if (out[2] != 0)
                continue;
            ++received;

            if (out[6] != 0) {
                ++count224;
            } else if (out[7] != 0) {
                ++count228;
            } else if (out[1] != 0) {
                ++count204;
                last_rssi = signed_low_byte(out[8]);
                last_in = signed_low_byte(out[11]);
                last_full = signed_low_byte(out[12]);
                last_gain = out[13];
            } else if (out[4] != 0) {
                ++count216;
            } else if (out[3] != 0) {
                ++count212;
            } else {
                u32 rssi = (u32)signed_low_byte(out[8]);
                if (++good == 1) {
                    min_rssi = rssi;
                    max_rssi = rssi;
                } else if (max_rssi < out[8]) {
                    max_rssi = rssi;
                } else if (out[8] < max_rssi) {
                    min_rssi = rssi;
                }
                sum_rssi += rssi;
                sum_in += (u32)signed_low_byte(out[11]);
                sum_full += (u32)signed_low_byte(out[12]);
                sum_gain += out[13];
            }
        }

        if (stopping)
            break;
    }

    rf_rw_v9_le_disable();
    MMIO32(regs) |= 0x80000000u;

    int32_t average = 0;
    if (good != 0) {
        int32_t numerator = (int32_t)sum_rssi;
        int32_t denominator = (int32_t)good;
        average = numerator == INT32_MIN && denominator == -1
                    ? INT32_MIN : numerator / denominator;
    }

    esp_rx_valid = 2;
    volatile result_word *result = (volatile result_word *)(void *)esp_rx_result;
    result[0] = good;
    result[1] = (u32)average;
    result[2] = received;

    if (short_log_en) {
        phy_printf("rx_num: %d rx_rssi: %d\n", (int32_t)good, average);
    } else {
        phy_printf("%x %x %x %x %x %x %x %x %x %x p %d %d %d %x %d %d %d %d %d %d\n",
                   received, good, count224, count228, count204,
                   0u, 0u, 0u, count216, count212,
                   (int32_t)sum_rssi, (int32_t)sum_in, (int32_t)sum_full,
                   sum_gain, (int32_t)max_rssi, (int32_t)min_rssi,
                   last_rssi, last_in, last_full, (int32_t)last_gain);
    }

    return ble_xtal_freq_cal(0, cal_chan, 0);
}
