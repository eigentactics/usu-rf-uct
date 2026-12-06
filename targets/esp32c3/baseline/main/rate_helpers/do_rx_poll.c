/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_rx_valid;
extern uint8_t esp_rx_result[12];
extern uint8_t short_log_en;
extern uint8_t rssi_min_max_print;

extern void flash_test_run(uint32_t);
extern int GetStopCmd(void);
extern const int8_t *get_rxctrl_addr(void);
extern int32_t get_rx_freq_local(void);
extern void ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);

typedef uint32_t rx_result_word __attribute__((__may_alias__));

static inline uint32_t rx_read32(uintptr_t addr)
{
    return *(volatile uint32_t *)addr;
}

static inline void rx_write32(uintptr_t addr, uint32_t value)
{
    *(volatile uint32_t *)addr = value;
}

static inline void rx_set_bits(uintptr_t addr, uint32_t bits)
{
    rx_write32(addr, rx_read32(addr) | bits);
}

static inline uint32_t rx_rate(uint32_t word0, uint32_t word1)
{
    uint32_t mode = (word0 >> 22) & 3u;
    uint32_t rate = mode ? ((word1 & 15u) | 16u) : ((word0 >> 16) & 31u);
    return (mode << 4) | rate;
}

static inline int32_t rx_div(int32_t numerator, int32_t denominator)
{
    /* RV32 DIV returns INT32_MIN for this overflow case. */
    if (numerator == INT32_MIN && denominator == -1)
        return INT32_MIN;
    return numerator / denominator;
}

uint32_t do_rx_poll(uint32_t arg)
{
    const uint32_t wanted_rate = arg & 0xffffu;
    const uint32_t report_detail = (arg >> 17) & 1u;
    const uint32_t error_sample = arg >> 24;
    const int32_t rssi_base = ((int32_t)error_sample - 256) * 10;

    struct {
        uint32_t error;
        uint32_t time;
        uint32_t noise;
        uint32_t delta;
    } log[500];

    unsigned logged = 0;
    unsigned sampled_errors = 0;
    unsigned freq_slot = 0;
    int16_t first_freq = 0;
    uint32_t last_time = 0;
    uint32_t noise = 0;
    uint32_t correct = 0;
    uint32_t desired = 0;
    uint32_t errors = 0;
    uint32_t fcs_errors = 0;
    uint32_t addr_errors = 0;
    uint32_t rssi_sum = 0;
    uint32_t noise_sum = 0;
    uint32_t bins[11] = {0};
    int32_t rssi_min = 0;
    int32_t rssi_max = -1280;

    *(volatile uint8_t *)&esp_rx_valid = 0;
    rx_write32(0x60033800u, 0);
    rx_write32(0x60035004u, 0);
    rx_set_bits(0x60033c40u, 12u);

    uint32_t gain_bits = (rx_read32(0x6001c018u) >> 5) | 0xfffffc00u;
    int32_t gain = (int32_t)(gain_bits * 10u) / 4;

    do {
        flash_test_run(32);
        uint32_t status = rx_read32(0x60033c3cu);
        uint32_t error = rx_read32(0x600330a8u);

        if (status & 4u) {
            error &= 0xffu;
            if (logged < 500) {
                log[logged].error = error;
                uint32_t time = rx_read32(0x60035000u);
                log[logged].time = time;
                log[logged].noise = noise;
                log[logged].delta = time - last_time;
                ++logged;
                if (error == 0 || error == 65)
                    last_time = time;
            }

            if (error == 0) {
                uint32_t word0 = rx_read32(0x600330acu);
                uint32_t word1 = rx_read32(0x600330b0u);
                const int8_t *ctrl = get_rxctrl_addr();
                unsigned offset = ((arg & 0xfff0u) && (word1 & 0x80u))
                                ? 21u : 0u;
                int32_t rssi = ctrl[offset];

                ++correct;
                if (rx_rate(word0, word1) == wanted_rate) {
                    rssi *= 10;
                    last_time = rx_read32(0x60035000u);
                    ++desired;
                    noise_sum += noise;
                    rssi_sum += (uint32_t)rssi;
                    if (rssi < rssi_min)
                        rssi_min = rssi;
                    if (rssi > rssi_max)
                        rssi_max = rssi;

                    int16_t freq = (int16_t)get_rx_freq_local();
                    if (freq_slot == 0)
                        first_freq = freq;
                    freq_slot = (freq_slot + 1u) & 3u;

                    int32_t bin_offset = rssi - (rssi_base - 55);
                    if ((uint32_t)bin_offset < 110u)
                        ++bins[(uint32_t)bin_offset / 10u];
                } else {
                    ++addr_errors;
                }
            } else {
                ++errors;
                if (error == 128) {
                    ++addr_errors;
                } else if (error == 65) {
                    uint32_t word0 = rx_read32(0x600330acu);
                    uint32_t word1 = rx_read32(0x600330b0u);
                    if (rx_rate(word0, word1) == wanted_rate)
                        ++fcs_errors;
                }

                if (error == error_sample && sampled_errors <= 4) {
                    (void)rx_read32(0x600330acu);
                    ++sampled_errors;
                    (void)rx_read32(0x600330acu);
                }
            }

            rx_set_bits(0x60033c40u, 12u);
        } else if (status & 8u) {
            noise = rx_read32(0x6001c06cu) & 0xffu;
            rx_set_bits(0x60033c40u, 8u);
            if (sampled_errors <= 4)
                ets_delay_us(30);
        }
    } while (GetStopCmd() != 0);

    rx_set_bits(0x60033c40u, 12u);

    int32_t avg_rssi = 0;
    int32_t avg_noise = 0;
    if (desired != 0) {
        avg_noise = rx_div((int32_t)(noise_sum * 10u), (int32_t)desired);
        avg_rssi = rx_div((int32_t)rssi_sum, (int32_t)desired);
    }

    *(volatile uint8_t *)&esp_rx_valid = 1;
    volatile rx_result_word *result = (volatile rx_result_word *)esp_rx_result;
    result[0] = desired;
    result[1] = (uint32_t)avg_rssi;
    result[2] = correct;

    if (report_detail) {
        /* Retail passes the averaged per-frame value under "gain:" and the AGC
         * register reading under "noise:" here, the reverse of the line below. */
        phy_printf("Correct: %d Desired: %d RSSI: %d gain: %d noise: %d "
                   "err: %d err_fcs: %d err_a1: %d gooddata: %d, freq: %d",
                   (int32_t)correct, (int32_t)desired, avg_rssi, avg_noise,
                   gain, (int32_t)errors, (int32_t)fcs_errors,
                   (int32_t)addr_errors, 0, (int)first_freq);
        for (unsigned i = 0; i < logged; ++i) {
            phy_printf("err=0x%x,t=%d,gain=%d,dt=%d;#",
                       (unsigned int)log[i].error, (int32_t)log[i].time,
                       (int32_t)log[i].noise, (int32_t)log[i].delta);
        }
        return (uint32_t)phy_printf("print done!\n");
    }

    if (short_log_en != 0) {
        phy_printf("rx_num: %d rx_rssi: %d\n", (int32_t)desired, avg_rssi);
    } else {
        phy_printf("Correct: %d Desired: %d RSSI: %d noise: %d gain: %d "
                   "para1: %d para2: %d freq: %d ",
                   (int32_t)correct, (int32_t)desired, avg_rssi, gain,
                   avg_noise, (int32_t)errors, (int32_t)fcs_errors,
                   (int)first_freq);
    }

    if (rssi_min_max_print != 0)
        phy_printf("rssi_min: %d rssi_max: %d", rssi_min, rssi_max);

    if (error_sample != 0) {
        phy_printf("rssi_base_p5: %d rssi_base_p4: %d rssi_base_p3: %d "
                   "rssi_base_p2: %d rssi_base_p1: %d rssi_base_n0: %d "
                   "rssi_base_n1: %d rssi_base_n2: %d rssi_base_n3: %d "
                   "rssi_base_n4: %d rssi_base_n5: %d ",
                   (int32_t)bins[0], (int32_t)bins[1], (int32_t)bins[2],
                   (int32_t)bins[3], (int32_t)bins[4], (int32_t)bins[5],
                   (int32_t)bins[6], (int32_t)bins[7], (int32_t)bins[8],
                   (int32_t)bins[9], (int32_t)bins[10]);
    }

    return (uint32_t)phy_printf("\n");
}
