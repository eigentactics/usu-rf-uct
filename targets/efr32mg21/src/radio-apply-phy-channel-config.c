/*
 * Reconstructed EFR32xG21 RAIL PHY channel configuration and initial channel selection.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct channel_entry {
    uint8_t prefix[14];
    volatile uint16_t first;
    uint8_t suffix[20];
};

extern uint32_t sl_rail_core_config_channels_helper(void *handle, const void *configuration);
extern uint32_t sli_rail_f6dbb0a8d6338735e61b94958eb4964b(void *handle, uint16_t channel);
extern void sli_rail_d0c6e35df4f62ff2ccc30047bb6d7dd3(void);

uint16_t sli_rail_f0f851116f368bc625e2a9fc0cccaa69(void *handle, const volatile uint32_t *configuration)
{
    if (sl_rail_core_config_channels_helper(handle, (const void *)configuration)) {
        return 0;
    }
    uint16_t channel = UINT16_MAX;
    uint32_t count = configuration[3];
    for (uint8_t index = 0; index < count; ++index) {
        const struct channel_entry *entries = (const void *)(uintptr_t)configuration[2];
        const uint16_t first = entries[index].first;
        if (first < channel) {
            channel = first;
            if (!channel) {
                break;
            }
        }
    }
    sli_rail_f6dbb0a8d6338735e61b94958eb4964b(handle, channel);
    sli_rail_d0c6e35df4f62ff2ccc30047bb6d7dd3();
    return channel;
}
