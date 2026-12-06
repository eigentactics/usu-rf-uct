/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 combined address configuration.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct ieee802154_addresses {
    uint16_t pan[3];
    uint16_t short_address[3];
    uint8_t long_address[3][8];
};

extern const volatile uint32_t rail_ieee802154_default_addresses[9];

extern uint32_t sli_rail_7f52347882ddbba7a077ea8579225490(void *handle, uint16_t address, uint8_t index);
extern uint32_t sli_rail_0bdeace83920f49d6521258171637f3c(void *handle, uint16_t address, uint8_t index);
extern uint32_t sli_rail_3ec854c4301ae6ed04c0338b9dec6a8d(void *handle, const uint8_t *address, uint8_t index);

uint32_t sli_rail_7ccc3c14971040883cbefc15a5cc66b4(void *handle, const struct ieee802154_addresses *config)
{
    union {
        uint32_t words[9];
        struct ieee802154_addresses addresses;
    } defaults;
    for (unsigned i = 0; i < 9; ++i) {
        defaults.words[i] = rail_ieee802154_default_addresses[i];
    }
    if (!config) {
        config = &defaults.addresses;
    }
    for (uint8_t index = 0; index < 3; ++index) {
        uint32_t status = sli_rail_7f52347882ddbba7a077ea8579225490(handle, config->pan[index], index);
        if (!status) {
            status = sli_rail_0bdeace83920f49d6521258171637f3c(handle, config->short_address[index], index);
        }
        if (!status) {
            status = sli_rail_3ec854c4301ae6ed04c0338b9dec6a8d(handle, config->long_address[index], index);
        }
        if (status) {
            return status;
        }
    }
    return 0;
}
