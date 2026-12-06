/*
 * Reconstructed EFR32xG21 RAIL channel entry selection.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t word_field_t __attribute__((may_alias));
typedef uint16_t channel_field_t __attribute__((may_alias));
typedef int16_t power_field_t __attribute__((may_alias));
typedef void (*channel_callback_t)(void *handle, uint32_t event, const void *entry, void *context);

extern uint8_t RAIL_ConvertDbmToRaw(void *handle, uint8_t mode, int16_t power);

uint32_t sli_rail_a414401b72e85e008bc59287e035ef41(void *handle, uint16_t channel)
{
    enum { INVALID_CALL = 14, INVALID_PARAMETER = 33, ENTRY_SIZE = 36 };
    volatile unsigned char *cached = handle;
    volatile word_field_t *active = (volatile word_field_t *)(cached + 224);
    volatile channel_field_t *current = (volatile channel_field_t *)(cached + 46);
    if (*active && *current == channel) {
        return 0;
    }
    uintptr_t config = *(const volatile word_field_t *)(cached + 220);
    if (!config) {
        return INVALID_CALL;
    }
    uintptr_t entries = *(const volatile word_field_t *)(config + 8);
    if (!entries) {
        return INVALID_CALL;
    }
    uint32_t count = *(const volatile word_field_t *)(config + 12);
    if (!count) {
        return INVALID_CALL;
    }

    int32_t first = 0;
    int32_t last = (int16_t)(count - 1);
    while (first <= last) {
        int32_t middle = (first + last) / 2;
        uintptr_t entry = entries + (uint32_t)middle * ENTRY_SIZE;
        if (channel < *(const volatile channel_field_t *)(entry + 14)) {
            last = middle - 1;
        } else if (channel > *(const volatile channel_field_t *)(entry + 16)) {
            first = middle + 1;
        } else {
            int16_t maximum = *(const volatile power_field_t *)(entry + 18);
            uint8_t mode = cached[304];
            uintptr_t callback = *(const volatile word_field_t *)(cached + 240);
            uint8_t level = RAIL_ConvertDbmToRaw(handle, mode, maximum);
            if (callback) {
                ((channel_callback_t)callback)(handle, 0, (const void *)entry, 0);
            }
            *current = channel;
            *active = entry;
            cached[313] = level;
            return 0;
        }
    }
    return INVALID_PARAMETER;
}
