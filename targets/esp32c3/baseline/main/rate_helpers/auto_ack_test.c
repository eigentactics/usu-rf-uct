/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);
extern void ack_rate_tab(void *);
extern void set_macrxfilter(uint32_t);
extern int GetStopCmd(void);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t auto_ack_test(void *rate_table, void *unused, uint32_t print_packets)
{
    const uint32_t expected_source = 0x34010203u;
    uint32_t rx_count = 0;
    uint32_t tx_status;

    (void)unused;

    phy_printf("auto ack start\n");
    ack_rate_tab(rate_table);
    set_macrxfilter(1);

    REG32(0x60033040u) = 0x0134fe18u;
    REG32(0x60033044u) = 0x05040302u;
    REG32(0x60033c78u) |= 1u;
    REG32(0x60033084u) &= 0x1fffffffu;
    REG32(0x60033080u) &= 0xefffffffu;

    for (;;) {
        int stopped = 0;

        REG32(0x60033084u) |= 0x40000000u;
        while (REG32(0x60033084u) & 0x40000000u) {
            if (GetStopCmd() == 0) {
                stopped = 1;
                break;
            }
        }

        uint32_t descriptor = REG32(0x60033094u);
        uint32_t buffer = REG32(descriptor + 4u);
        uint32_t rx = buffer + (REG32(0x60033080u) & 0xffu);
        uint32_t frame = rx + 48u;
        uint32_t sa = REG32(frame + 12u);
        uint32_t source = (sa << 24) |
                          ((sa & 0x0000ff00u) << 8) |
                          ((sa & 0x00ff0000u) >> 8) |
                          (sa >> 24);

        if (source == expected_source)
            ++rx_count;

        uint32_t header = REG32(rx);
        int rate;
        int length;

        if (header & 0xc000u) {
            uint32_t extended = REG32(rx + 4u);
            rate = (int8_t)(((header >> 10) & 0x30u) +
                            (extended & 0x7fu));
            length = (int)((extended >> 8) & 0xffffu);
        } else {
            rate = (int)((header >> 8) & 0x1fu);
            length = (int)((header >> 16) & 0xfffu);
        }

        if (print_packets != 0) {
            uint32_t addresses = REG32(frame + 8u);
            int rssi = *(volatile const int8_t *)(uintptr_t)rx;

            phy_printf("SA:%02x:%02x:%02x:%02x:%02x:%02x, ",
                       (unsigned)((addresses >> 16) & 0xffu),
                       (unsigned)(addresses >> 24),
                       (unsigned)(sa & 0xffu),
                       (unsigned)((sa >> 8) & 0xffu),
                       (unsigned)((sa >> 16) & 0xffu),
                       (unsigned)(sa >> 24));

            uint32_t da = REG32(frame + 4u);
            addresses = REG32(frame + 8u);
            phy_printf("DA:%02x:%02x:%02x:%02x:%02x:%02x, ",
                       (unsigned)(da & 0xffu),
                       (unsigned)((da >> 8) & 0xffu),
                       (unsigned)((da >> 16) & 0xffu),
                       (unsigned)(da >> 24),
                       (unsigned)(addresses & 0xffu),
                       (unsigned)((addresses >> 8) & 0xffu));

            phy_printf("rssi:%02d, rate:%02d, len:%03d, source_id=0x%x,g=0x%x\n",
                       rssi, rate, length, (unsigned)expected_source,
                       (unsigned)source);
        }

        tx_status = REG32(frame + 32u);
        if (stopped || GetStopCmd() == 0)
            break;
    }

    return (uint32_t)phy_printf("rx_num=%d, tx_num=%d\n",
                                (int)(rx_count - 1u), (int)(tx_status >> 16));
}
