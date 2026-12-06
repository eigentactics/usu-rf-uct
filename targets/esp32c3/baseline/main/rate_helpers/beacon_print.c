/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void set_mac_filter(uint32_t, uint32_t);
extern uint32_t get_rxctrl_addr(void);
extern int phy_printf(const char *, ...);

static inline uint32_t read32(uint32_t address)
{
    return *(volatile uint32_t *)(uintptr_t)address;
}

static inline void write32(uint32_t address, uint32_t value)
{
    *(volatile uint32_t *)(uintptr_t)address = value;
}

uint32_t beacon_print(uint32_t duration)
{
    const uint32_t timer = UINT32_C(0x60035000);
    const uint32_t control = UINT32_C(0x60033c40);
    uint32_t index = 0;
    unsigned int gain = 0;

    set_mac_filter(UINT32_C(0x07060504), UINT32_C(0x0908));
    write32(UINT32_C(0x60033800), 0);
    write32(UINT32_C(0x60035004), 0);
    uint32_t start = read32(timer);
    write32(control, read32(control) | 12u);

    uint32_t calibration = read32(UINT32_C(0x6001c018));
    uint32_t rx = get_rxctrl_addr();
    uint32_t result = rx;
    int correction = ((int)((calibration >> 5) & 1023u) - 1024) * 10 / 40;

    do {
        uint32_t status = read32(UINT32_C(0x60033c3c));
        uint32_t rx_status = read32(UINT32_C(0x600330a8));

        if (status & 4u) {
            if ((rx_status & 255u) == 0) {
                uint32_t info = read32(UINT32_C(0x600330ac));
                (void)read32(UINT32_C(0x600330b0));
                uint32_t frame = read32(rx + 48u);
                result = read32(rx + 52u);
                uint32_t mac_hi = read32(rx + 56u);
                uint32_t mac_lo = read32(rx + 60u);

                if ((info & UINT32_C(0x00df0000)) == 0 &&
                    frame == 128u && result == UINT32_MAX &&
                    (mac_hi & 65535u) == 65535u) {
                    int rssi = (int)(info >> 24);
                    if (rssi >= 128)
                        rssi -= 256;

                    uint32_t timestamp = read32(timer);
                    result = (uint32_t)phy_printf(
                        "i= %d, time=%d, mac=0x%x-%x, rssi=%d, gain=%d, rate=%d\n",
                        (int32_t)index, (int32_t)timestamp,
                        (unsigned int)(mac_hi >> 16), (unsigned int)mac_lo,
                        rssi + correction, (int)gain, 0);
                    ++index;
                }
            }
            write32(control, read32(control) | 12u);
        } else if (status & 8u) {
            gain = read32(UINT32_C(0x6001c06c)) & 255u;
            write32(control, read32(control) | 8u);
        }
    } while (read32(timer) - start <= duration);

    write32(control, read32(control) | 12u);
    return result;
}
