/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void wifi_log(int, uint32_t, int, const char *, ...);
extern int ieee80211_is_lr_only(const uint8_t *);

void ieee80211_setup_phy_mode(uint8_t *state, uint32_t mode_flag)
{
    uint32_t config_address = 0;

    if (state != NULL)
        memcpy(&config_address, state, sizeof config_address);

    if (config_address == 0) {
        wifi_log(1, UINT32_C(0x800), 1, "%s %d\n",
                 "ieee80211_input.c", 307);
        for (;;) {
        }
    }

    volatile uint8_t *mode_bytes = state;

    if (ieee80211_is_lr_only(state) != 0) {
        mode_bytes[50] = 4;
        return;
    }

    const uint8_t *config = (const uint8_t *)(uintptr_t)config_address;
    uint8_t configured_mode = config[340];
    uint8_t phy_mode = 3;

    if (mode_flag == 0) {
        unsigned int rate_count = state[115];

        if (rate_count > 4) {
            phy_mode = 2;
        } else {
            phy_mode = 1;
            for (unsigned int i = 0; i < rate_count; ++i) {
                unsigned int rate = state[116 + i] & 0x7fu;

                if (rate != 2 && rate != 4 && rate != 11 && rate != 22) {
                    phy_mode = 2;
                    break;
                }
            }
        }
    }

    mode_bytes[49] = phy_mode;
    mode_bytes[50] = configured_mode < phy_mode ? configured_mode : phy_mode;
    if (configured_mode == 4)
        mode_bytes[50] = 4;
}
