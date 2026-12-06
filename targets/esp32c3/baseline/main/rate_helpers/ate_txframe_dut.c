/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t *ConfAddrGet(uint32_t);
extern void chip_v7_set_chan(int32_t, uint32_t);
extern void phy_set_freq(uint32_t, uint32_t);
extern void set_macrxfilter(uint32_t);
extern void get_macaddr(void *);
extern uint32_t *fill_txdataframe(uint32_t, uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t *, uint32_t *);
extern void *get_rxctrl_addr(void);
extern uint32_t tx_data_frame(uint32_t);
extern void ets_delay_us(uint32_t);
extern void target_power_backoff(int32_t);
extern int32_t get_rx_freq_local(void);
extern int phy_printf(const char *, ...);

extern uint16_t dut_rx_test_num;
extern uint32_t ate_length;
extern uint32_t test_pwr_backoff;

/* Keep both calls to the external memset, rather than expanding a builtin. */
extern void *ate_clear(void *, int, size_t) __asm__("memset");

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

static unsigned count_low_bits(uint32_t value, unsigned width)
{
    unsigned count = 0;
    for (unsigned bit = 0; bit < width; ++bit)
        count += (value >> bit) & 1u;
    return count;
}

static int32_t clamp_rssi(int32_t value)
{
    if (value > 127)
        return 127;
    if (value < -127)
        return -127;
    return value;
}

uint32_t ate_txframe_dut(void *unused, void *channel_arg, uint32_t frequency,
                         uint32_t sweep_power, uint32_t verbose)
{
    (void)unused;

    uint32_t channel = (uint32_t)(uintptr_t)channel_arg;
    volatile uint32_t *config = ConfAddrGet(10);
    int32_t dut_rssi[8];
    int32_t fb_rssi[8];
    uint8_t dut_count[8] = {0};
    uint8_t fb_count[8] = {0};
    int16_t freq_samples[4];

    ate_clear(dut_rssi, 0, sizeof dut_rssi);
    ate_clear(fb_rssi, 0, sizeof fb_rssi);
    for (unsigned i = 0; i < 4; ++i)
        freq_samples[i] = 0;

    if (channel != 0) {
        chip_v7_set_chan((int8_t)channel, 1);
        phy_set_freq(frequency, 0);
    }

    uint32_t noise_reg = REG32(0x6001c018);
    if (verbose)
        phy_printf("\n\ntx chan=%d, freq=%dMHz\n",
                   (int32_t)channel, (int32_t)frequency);

    uint32_t mac[2];
    set_macrxfilter(1);
    get_macaddr(mac);
    REG32(0x60033040) = mac[0];
    REG32(0x60033044) = mac[1];
    REG32(0x60033c78) |= 2u;

    uint32_t frame_out0, frame_out1;
    volatile uint32_t *request =
        fill_txdataframe(5, 32, 0x60504030, 0x2010, 0x74657373,
                         &frame_out0, &frame_out1);

    REG32(0x60033084) &= 0x1fffffffu;
    REG32(0x60033080) &= 0xefffffffu;
    REG32(0x60033c44) = (REG32(0x60033c44) & 0xffff00ffu) | 0x4000u;
    REG32(0x60033c44) = (REG32(0x60033c44) & 0xffffff00u) | 0x40u;

    volatile uint32_t *rx = get_rxctrl_addr();
    volatile int8_t *rx_rssi = (volatile int8_t *)rx;
    uint32_t request_start = REG32(0x60035000);
    uint32_t reply_word = UINT32_MAX;
    uint32_t reply_type = 0;
    int32_t reply_rssi = 0;
    uint32_t request_ok = 0;
    uint32_t tries = 0;

    do {
        ++tries;
        request[0] = 1;
        REG32(0x60033084) |= 0x40000000u;
        uint32_t selector = (REG32(0x6003507c) & 7u) + 1u;
        *config = (*config & 0xffc00fffu) | (selector << 15);

        uint32_t status = tx_data_frame(5000);
        if ((status & 0xff000000u) == 0 &&
            (REG32(0x60033084) & 0x40000000u) == 0) {
            reply_rssi = *rx_rssi;
            reply_type = rx[21];
            if (reply_type == 2) {
                reply_word = rx[22];
                request_ok = 1;
            }
        }

        if (verbose)
            phy_printf("txerr: 0x%x, %d, 0x%x\n",
                       status, reply_rssi, reply_type);
    } while (!request_ok && tries != 21);

    uint32_t dut_bits[4] = {0};
    uint32_t fb_bits[4] = {0};
    uint32_t data_start = 0;
    uint32_t data_elapsed = UINT32_MAX;
    uint32_t data_ok = 0;
    uint32_t seq = 0;

    if (reply_word != UINT32_MAX) {
        volatile uint32_t *data =
            fill_txdataframe(2, ate_length, 0x60504030, 0x2010, 0x74657373,
                             &frame_out0, &frame_out1);
        *config = (*config & 0xffc00fffu) | 0x1000u;
        ets_delay_us(1000);
        data[0] = 3;
        data_start = REG32(0x60035000);

        unsigned freq_slot = 0;
        for (uint32_t group = 0;
             group < (uint32_t)(int32_t)(int16_t)dut_rx_test_num;
             ++group) {
            uint32_t backoff = sweep_power ? group * 2u
                                           : (test_pwr_backoff + 2u) * 4u;
            target_power_backoff((int8_t)backoff);
            dut_rssi[group] = 0;
            fb_rssi[group] = 0;

            uint32_t end = (group + 1u) * 16u;
            uint32_t now;
            do {
                REG32(0x60033084) |= 0x40000000u;
                data[2] = seq++;
                data[1] = reply_word;

                if ((tx_data_frame(5000) & 0xff000000u) == 0) {
                    if ((REG32(0x60033084) & 0x40000000u) == 0 &&
                        rx[21] == 4) {
                        int32_t local_rssi = *rx_rssi;
                        uint32_t remote_rssi = rx[24];
                        uint32_t index = rx[23];

                        dut_rssi[group] += local_rssi;
                        fb_rssi[group] =
                            (int32_t)((uint32_t)fb_rssi[group] + remote_rssi);
                        freq_samples[freq_slot] = (int16_t)get_rx_freq_local();
                        freq_slot = (freq_slot + 1u) & 3u;

                        fb_bits[0] = rx[25];
                        fb_bits[1] = rx[26];
                        fb_bits[2] = rx[27];
                        fb_bits[3] = rx[28];
                        if (index < 128u)
                            dut_bits[index >> 5] |= 1u << (index & 31u);
                    }
                    (void)REG32(0x60035000);
                }
                now = REG32(0x60035000);
            } while (seq != end);

            data_elapsed = now - data_start;
            data_ok = 1;
        }
    }

    REG32(0x600330d8) = 0x7960u;
    REG32(0x60033084) = 0x80000000u;

    if (verbose) {
        int32_t noise = (int32_t)((noise_reg >> 5) | 0xfffffc00u);
        phy_printf("noise: %d, %d\n", noise, (noise + 2) / 4);
    }

    unsigned dut_total = 0;
    unsigned fb_total = 0;
    for (unsigned i = 0; i < 8; ++i) {
        unsigned shift = (i & 1u) * 16u;
        unsigned d = count_low_bits(dut_bits[i >> 1] >> shift, 16);
        unsigned f = count_low_bits(fb_bits[i >> 1] >> shift, 16);
        dut_count[i] = (uint8_t)d;
        fb_count[i] = (uint8_t)f;

        if (d != 0) {
            dut_rssi[i] /= (int32_t)d;
            fb_rssi[i] /= (int32_t)d;
        }
        dut_rssi[i] = clamp_rssi(dut_rssi[i]);
        fb_rssi[i] = clamp_rssi((int32_t)((uint32_t)fb_rssi[i] - 96u));
        dut_total += d;
        fb_total += f;
    }

    if (!verbose)
        return fb_count[7];

    phy_printf("fb_rxrssi: ");
    for (unsigned i = 0; i < 8; ++i)
        phy_printf("%d, ", fb_rssi[i]);
    phy_printf("\n");

    phy_printf("dut_rxrssi: ");
    for (unsigned i = 0; i < 8; ++i)
        phy_printf("%d, ", dut_rssi[i]);
    phy_printf("\n");

    phy_printf("fb_rx_num: ");
    for (unsigned i = 0; i < 8; ++i)
        phy_printf("%d, ", fb_count[i]);
    phy_printf("\n");

    phy_printf("dut_rx_num: ");
    for (unsigned i = 0; i < 8; ++i)
        phy_printf("%d, ", dut_count[i]);
    phy_printf("\n");

    phy_printf("FREQ_OFFSET, ");
    for (unsigned i = 0; i < 4; ++i) {
        int32_t offset = (-1000 * (int32_t)freq_samples[i]) / 2484;
        phy_printf("%d, ", offset);
    }
    phy_printf("\n");

    phy_printf("txp_state: 0x%08x%08x%08x%08x, 0x%08x%08x%08x%08x;\n",
               fb_bits[3], fb_bits[2], fb_bits[1], fb_bits[0],
               dut_bits[3], dut_bits[2], dut_bits[1], dut_bits[0]);

    int32_t dut_first = (int32_t)count_low_bits(dut_bits[0], 8);
    int32_t fb_first = (int32_t)count_low_bits(fb_bits[0], 8);
    phy_printf("txp_result: %d, %d, %d, %d\n",
               (int)fb_total, (int)dut_total, (int)(fb_total - dut_total),
               (int)(uint8_t)((int32_t)fb_total - (int32_t)dut_total +
                              dut_first - fb_first));

    phy_printf("%d: req_suc:%d req_times:%d data_suc:%d "
               "txdata_use_timer:0x%x %d ",
               (int32_t)reply_word, (int32_t)request_ok, (int32_t)tries,
               (int32_t)data_ok, data_elapsed, (int32_t)seq);

    return (uint32_t)phy_printf(
        "txreq_start_time:0x%x txdata_start_time:0x%x \n",
        request_start, data_start);
}
