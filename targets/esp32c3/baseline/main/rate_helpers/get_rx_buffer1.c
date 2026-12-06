/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rx_11b_opt(uint32_t);
extern void adctrig(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                    uint32_t, uint32_t, uint32_t, uint32_t);
extern void *get_rxctrl_addr(void);
extern int GetStopCmd(void);
extern int phy_printf(const char *, ...);
extern void **g_phyFuns;

typedef uint32_t rx_word __attribute__((__may_alias__));
typedef int32_t (*rx_freq_fn)(uint32_t, uint32_t);

#define REG32(addr) (*(volatile rx_word *)(uintptr_t)(addr))
#define RX_CONTROL  REG32(0x60033084u)
#define RX_CONFIG   REG32(0x60033080u)
#define RX_TIMER    REG32(0x60035000u)

static uint32_t rx_read_word(const volatile uint8_t *base, unsigned offset)
{
    return *(const volatile rx_word *)(base + offset);
}

static unsigned rx_byte(uint32_t word, unsigned index)
{
    return (word >> (8u * index)) & 0xffu;
}

uint32_t get_rx_buffer1(void *arg0, void *arg1)
{
    uint32_t start = RX_TIMER;
    uint32_t saved_control = RX_CONTROL;
    uint32_t saved_config = RX_CONFIG;
    uint32_t requested_mode = (uint32_t)(uintptr_t)arg0;
    uint32_t key = (uint32_t)(uintptr_t)arg1;
    uint32_t packets = 0;
    uint32_t matches = 0;
    uint32_t reports = 0;
    uint32_t mode = 0;
    uint32_t failures = 0;

    RX_CONTROL &= 0x1fffffffu;
    RX_CONFIG &= 0xefffffffu;
    rx_11b_opt(0);

    for (;;) {
        RX_CONTROL |= 0x40000000u;
        RX_CONTROL |= 0x20000000u;

        if (failures > 10u) {
            adctrig(0x2000u, 0, 0, 1, 0, 0, 0, 0, 0);
            phy_printf("dump_start");
            for (unsigned i = 0; i < 4096u; ++i) {
                if ((i & 7u) == 0)
                    phy_printf("\n");
                uint32_t sample = REG32(0x3fcb0000u + 4u * i);
                phy_printf("0x%x,", sample);
            }
            phy_printf("dump_end\n");
        }

        int stopped = 0;
        while ((RX_CONTROL & 0x20000000u) != 0) {
            if (GetStopCmd() == 0) {
                stopped = 1;
                break;
            }
            if ((RX_CONTROL & 0x40000000u) != 0)
                continue;

            uint32_t now = RX_TIMER;
            if (now - start <= 1000000u)
                continue;

            phy_printf("rx_num=%d", (int32_t)packets);
            if (reports > 10u)
                mode = requested_mode;
            if (reports != 0 && matches == 0 && requested_mode == 1u) {
                phy_printf(",fail\n");
                ++failures;
                mode = 0;
            } else {
                phy_printf("\n");
            }
            start = RX_TIMER;
            ++reports;
            matches = 0;
        }

        uint32_t hw_status = REG32(0x6001c06cu);
        uint32_t rx_info = REG32(0x600330acu);
        uint32_t bb_info = REG32(0x60033c3cu);
        uint32_t rx_status = REG32(0x600330a8u) & 0xffu;
        uint32_t timestamp = RX_TIMER;
        phy_printf("0x%08x,0x%x,0x%x,0x%x,%d\n",
                   rx_info, bb_info, rx_status, hw_status & 0xffu,
                   (int32_t)timestamp);

        if (!stopped && rx_status == 0)
            ++packets;

        const volatile uint8_t *ctrl = get_rxctrl_addr();
        int rssi = *(const volatile signed char *)ctrl;
        uint32_t header = rx_read_word(ctrl, 0);
        int extended = (header & 0xc000u) != 0;
        uint32_t rate;
        if (extended) {
            uint32_t word = rx_read_word(ctrl, 4);
            rate = ((header >> 10) & 0x30u) + (word & 0x7fu);
        } else {
            rate = (header >> 8) & 0x1fu;
        }

        uint32_t freq_arg = rx_read_word(ctrl, 16);
        uint32_t length;
        if (extended)
            length = (rx_read_word(ctrl, 4) >> 8) & 0xffffu;
        else
            length = (header >> 16) & 0xfffu;

        rx_freq_fn get_freq = (rx_freq_fn)g_phyFuns[55];
        int32_t frequency = get_freq(rate, freq_arg);
        uint32_t sa_tail = rx_read_word(ctrl, 60);

        if (rx_status == 0) {
            uint32_t sa_key = (sa_tail << 24) |
                              ((sa_tail << 8) & 0x00ff0000u) |
                              ((sa_tail >> 8) & 0x0000ff00u) |
                              (sa_tail >> 24);
            int sa_match = sa_key == key;
            matches += (uint32_t)sa_match;

            int print_frame = 1;
            if (mode == 1u) {
                print_frame = sa_match;
            } else if (mode == 2u) {
                uint32_t addr = rx_read_word(ctrl, 56);
                uint32_t da_key = ((addr & 0x00ff0000u) << 8) |
                                  ((addr & 0xff000000u) >> 8) |
                                  ((sa_tail & 0xffu) << 8);
                print_frame = da_key == key;
            }

            if (print_frame) {
                uint32_t addr = rx_read_word(ctrl, 56);
                uint32_t seq = rx_read_word(ctrl, 68);
                phy_printf("SA:%02x:%02x:%02x:%02x:%02x:%02x, ",
                           rx_byte(addr, 2), rx_byte(addr, 3),
                           rx_byte(sa_tail, 0), rx_byte(sa_tail, 1),
                           rx_byte(sa_tail, 2), rx_byte(sa_tail, 3));

                uint32_t da_head = rx_read_word(ctrl, 52);
                uint32_t da_tail = rx_read_word(ctrl, 56);
                phy_printf("DA:%02x:%02x:%02x:%02x:%02x:%02x, ",
                           rx_byte(da_head, 0), rx_byte(da_head, 1),
                           rx_byte(da_head, 2), rx_byte(da_head, 3),
                           rx_byte(da_tail, 0), rx_byte(da_tail, 1));

                uint32_t fc = rx_read_word(ctrl, 48);
                phy_printf("FC:%02x:%02x:%02x:%02x,",
                           rx_byte(fc, 3), rx_byte(fc, 2),
                           rx_byte(fc, 1), rx_byte(fc, 0));
                phy_printf("rssi:%02d, rate:%02d, len:%03d, freq:%02d,%d\n",
                           rssi, (int)rate, (int)length, frequency,
                           (int)(seq >> 20));
            }
        }

        if (stopped || GetStopCmd() == 0)
            break;
    }

    int result = phy_printf("rx_num=%d\n", (int32_t)packets);
    RX_CONTROL = saved_control;
    RX_CONFIG = saved_config;
    return (uint32_t)result;
}
