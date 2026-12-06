/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int GetStopCmd(void);
extern void *get_rxctrl_addr(void);
extern void **g_phyFuns;
extern int phy_printf(const char *, ...);

typedef uint32_t rx_word __attribute__((__may_alias__));
typedef int32_t (*rx_phy_fn)(uint32_t, uint32_t);

static uint32_t rx_read_word(const volatile uint8_t *p)
{
    return *(const volatile rx_word *)p;
}

static unsigned rx_byte(uint32_t word, unsigned index)
{
    return (word >> (8u * index)) & 0xffu;
}

uint32_t get_rx_buffer(void *arg0, void *arg1)
{
    volatile uint32_t *const timer = (volatile uint32_t *)(uintptr_t)0x60035000u;
    volatile uint32_t *const reg84 = (volatile uint32_t *)(uintptr_t)0x60033084u;
    volatile uint32_t *const reg80 = (volatile uint32_t *)(uintptr_t)0x60033080u;
    const uint32_t requested_mode = (uint32_t)(uintptr_t)arg0;
    const uint32_t address_key = (uint32_t)(uintptr_t)arg1;
    uint32_t start = *timer;
    const uint32_t saved84 = *reg84;
    const uint32_t saved80 = *reg80;
    uint32_t rx_count = 0;
    uint32_t timeouts = 0;
    uint32_t matches = 0;
    uint32_t mode = 0;

    *reg84 = *reg84 & 0x1fffffffu;
    *reg80 = *reg80 & 0xefffffffu;

    for (;;) {
        int stopped = 0;

        *reg84 = *reg84 | 0x40000000u;
        for (;;) {
            if ((*reg84 & 0x40000000u) == 0) {
                ++rx_count;
                break;
            }
            if (GetStopCmd() == 0) {
                stopped = 1;
                break;
            }
            if ((uint32_t)(*timer - start) <= 1000000u)
                continue;

            phy_printf("rx_num=%d", (int32_t)rx_count);
            if (timeouts > 10u)
                mode = requested_mode;
            if (timeouts != 0 && matches == 0 && requested_mode == 1u)
                phy_printf(",fail\n");
            else
                phy_printf("\n");

            ++timeouts;
            start = *timer;
            matches = 0;
        }

        const volatile uint8_t *ctrl = get_rxctrl_addr();
        const int rssi = (int8_t)ctrl[0];
        const uint32_t word0 = rx_read_word(ctrl);
        const int extended = (word0 & 0xc000u) != 0;
        uint32_t rate;
        if (extended)
            rate = ((word0 >> 10) & 0x30u) + (rx_read_word(ctrl + 4) & 0x7fu);
        else
            rate = (word0 >> 8) & 0x1fu;

        const uint32_t phy_arg = rx_read_word(ctrl + 16);
        const uint32_t length = extended
            ? (rx_read_word(ctrl + 4) >> 8) & 0xffffu
            : (word0 >> 16) & 0xfffu;
        const int32_t freq = ((rx_phy_fn)g_phyFuns[55])(rate, phy_arg);

        const uint32_t word60 = rx_read_word(ctrl + 60);
        const uint32_t key = __builtin_bswap32(word60);
        const int matched = key == address_key;
        matches += (uint32_t)matched;

        int print_packet = 1;
        if (mode == 1u) {
            print_packet = matched;
        } else if (mode == 2u) {
            const uint32_t word56 = rx_read_word(ctrl + 56);
            /* Retail: DA bytes 2 and 3 of word 56, then word 60's low byte at bits 8..15. */
            const uint32_t other_key =
                ((word56 >> 16) << 24) |
                ((word56 >> 24) << 16) |
                ((word60 << 8) & 0xff00u);
            print_packet = other_key == address_key;
        }

        if (print_packet) {
            const uint32_t sa = rx_read_word(ctrl + 56);
            const uint32_t word68 = rx_read_word(ctrl + 68);
            phy_printf("SA:%02x:%02x:%02x:%02x:%02x:%02x, ",
                       rx_byte(sa, 2), rx_byte(sa, 3),
                       rx_byte(word60, 0), rx_byte(word60, 1),
                       rx_byte(word60, 2), rx_byte(word60, 3));

            const uint32_t da0 = rx_read_word(ctrl + 52);
            const uint32_t da1 = rx_read_word(ctrl + 56);
            phy_printf("DA:%02x:%02x:%02x:%02x:%02x:%02x, ",
                       rx_byte(da0, 0), rx_byte(da0, 1),
                       rx_byte(da0, 2), rx_byte(da0, 3),
                       rx_byte(da1, 0), rx_byte(da1, 1));

            const uint32_t fc = rx_read_word(ctrl + 48);
            phy_printf("FC:%02x:%02x:%02x:%02x, ",
                       rx_byte(fc, 3), rx_byte(fc, 2),
                       rx_byte(fc, 1), rx_byte(fc, 0));
            phy_printf("rssi:%02d, rate:%02d, len:%03d, freq:%02d,%d\n",
                       rssi, (int)rate, (int)length, freq, (int)(word68 >> 20));
        }

        if (stopped || GetStopCmd() == 0)
            break;
    }

    const int result = phy_printf("rx_num=%d\n", (int32_t)rx_count);
    *reg84 = saved84;
    *reg80 = saved80;
    return (uint32_t)result;
}
