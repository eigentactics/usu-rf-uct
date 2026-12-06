/*
 * Reconstructed EFR32xG21 RAIL cached transmit-power setup for the active channel.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define RADIO_POWER_CONTROL (*(const volatile uint32_t *)UINT32_C(0xb0001ffc))

typedef uint32_t address_field_t __attribute__((may_alias));
typedef int16_t power_field_t __attribute__((may_alias));

extern const volatile uint8_t sli_rail_2dac4ed8c80d79f278d68b4e89ff5319;
extern uint32_t sli_rail_cd62b828417e3475c6b58e9a311685cc(void *handle, uint8_t level, uint32_t defer);
extern void sli_rail_692f9e407ff0da6bb4b5f2aa1969c134(void *handle);
extern void sli_rail_970d9248a37232567f89ad6c94dd6fe8(void *state, uint32_t control,
                                                     const void *registers, uint32_t flag);
extern uint16_t sli_rail_df85229c6d47168c8487fa45183eedc6(void *handle);
extern uint32_t sli_rail_f6dbb0a8d6338735e61b94958eb4964b(void *handle, uint16_t channel);

uint32_t sli_rail_63a89db964f651a01db7d72312883c55(void *handle, uint8_t level)
{
    enum { PA_UNCONFIGURED = 12, INVALID_STATE = 2 };
    volatile unsigned char *cached = handle;
    if (cached[304] == PA_UNCONFIGURED) {
        return INVALID_STATE;
    }
    volatile address_field_t *active_channel = (volatile address_field_t *)(cached + 224);
    uint32_t previous = *active_channel;
    cached[42] = level;
    if (previous == 0) {
        cached[43] = UINT8_MAX;
        return 0;
    }

    uintptr_t custom_channel = *(const volatile address_field_t *)(cached + 240);
    int clamp;
    if (custom_channel) {
        int16_t power = *(const volatile power_field_t *)(cached + 66);
        int16_t allowed = *(const volatile power_field_t *)(previous + 18);
        clamp = power > allowed;
    } else {
        clamp = level > cached[313];
    }
    if (clamp) {
        uint32_t status = sli_rail_cd62b828417e3475c6b58e9a311685cc(handle, cached[313], 0);
        if (status) {
            return status;
        }
        *active_channel = 0;
        uint16_t channel = sli_rail_df85229c6d47168c8487fa45183eedc6(handle);
        return channel == UINT16_MAX ? 0 : sli_rail_f6dbb0a8d6338735e61b94958eb4964b(handle, channel);
    }

    uint32_t status = sli_rail_cd62b828417e3475c6b58e9a311685cc(handle, level, 0);
    if (status) {
        return status;
    }
    if (sli_rail_2dac4ed8c80d79f278d68b4e89ff5319 <= 2) {
        sli_rail_692f9e407ff0da6bb4b5f2aa1969c134(handle);
        sli_rail_970d9248a37232567f89ad6c94dd6fe8((unsigned char *)handle + 248, RADIO_POWER_CONTROL,
                                                 (const void *)UINT32_C(0xb0001f58), 1);
    }
    return 0;
}
