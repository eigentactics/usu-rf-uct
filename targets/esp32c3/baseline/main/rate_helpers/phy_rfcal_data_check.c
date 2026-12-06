/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"

extern void phy_set_mac_data(uint32_t, uint32_t);

typedef uint32_t (*rfcal_read_word_fn)(uint32_t);

/*
 * data is an esp_phy_calibration_data_t: store version in its version[4],
 * then checksum its first PHY_CAL_DATA_CHECKSUM_OFFSET bytes (version, mac
 * and the phy_param image) and either compare
 * (check != 0) or store the result after the image.
 */
uint32_t phy_rfcal_data_check(uint32_t check, uint32_t data,
                             uint32_t unused, uint32_t version)
{
    uint32_t sum = 0;

    (void)unused;
    phy_set_mac_data(data, version);

    for (uint32_t offset = 0; offset < PHY_CAL_DATA_CHECKSUM_OFFSET;
         offset += 4u) {
        rfcal_read_word_fn read_word = (rfcal_read_word_fn)g_phyFuns->phy_byte_to_word;
        sum += read_word(data + offset);
    }

    const uint32_t checksum = ~sum;
    const uint32_t addr = data + PHY_CAL_DATA_CHECKSUM_OFFSET;
    rfcal_read_word_fn read_word = (rfcal_read_word_fn)g_phyFuns->phy_byte_to_word;
    const uint32_t stored = read_word(addr);

    if (check != 0u)
        return checksum != stored;

    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)addr;
    out[0] = (uint8_t)checksum;
    out[1] = (uint8_t)(checksum >> 8);
    out[2] = (uint8_t)(checksum >> 16);
    out[3] = (uint8_t)(checksum >> 24);
    return 0;
}
