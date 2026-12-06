/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct ble_log_filter_config {
    uint8_t reserved[20];
    uint8_t minimum_level;
    uint8_t padding[3];
    uint32_t module_mask;
    const volatile uint32_t *event_masks;
};

/* This reference must bind to the original storage at .LANCHOR2.
   If the anchor is local, expose it when integrating this replacement. */
extern const volatile struct ble_log_filter_config *volatile ble_log_filter_config_ref
    __asm__("w59_ble_log_LANCHOR2");

int r_ble_log_filter_callback(uint32_t packed)
{
    const volatile struct ble_log_filter_config *config = ble_log_filter_config_ref;

    if ((packed >> 29) < config->minimum_level)
        return 0;

    uint32_t module = (packed >> 16) & 31u;
    if ((config->module_mask & (UINT32_C(1) << module)) == 0)
        return 0;

    const volatile uint32_t *event_masks = config->event_masks;
    uint32_t event = (packed >> 21) & 31u; /* RV32 sll uses the low five bits. */
    return (event_masks[module] & (UINT32_C(1) << event)) != 0;
}
