/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


typedef uint32_t __attribute__((__may_alias__)) rfcal_word_t;
typedef uint32_t (*rfcal_rom_fn_t)(uint32_t, uint32_t);

/*
 * Copy the phy_param image to (mode != 0) or from (mode == 0) the
 * esp_phy_calibration_data_t at base, one word at a time.
 */
uint32_t phy_rfcal_data_sub(uint32_t base, uint32_t mode)
{
    uint32_t result;

    for (uint32_t offset = PHY_PARAM_CAL_DATA_OFFSET;
         offset < PHY_PARAM_CAL_DATA_OFFSET + sizeof(struct phy_param);
         offset += 4) {
        volatile rfcal_word_t *word = (volatile rfcal_word_t *)(void *)
            ((uint8_t *)&phy_param + (offset - PHY_PARAM_CAL_DATA_OFFSET));
        uint32_t address = base + offset;

        if (mode != 0) {
            for (unsigned shift = 0; shift < 32; shift += 8) {
                uint32_t value = *word;
                *(uint8_t *)(uintptr_t)address = (uint8_t)(value >> shift);
                ++address;
            }
            result = address;
        } else {
            rfcal_rom_fn_t rom_fn = (rfcal_rom_fn_t)g_phyFuns->phy_byte_to_word;
            result = rom_fn(address, mode);
            *word = result;
        }
    }

    return result;
}
