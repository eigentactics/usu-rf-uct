/*
 * Reconstructed EFR32xG21 RAIL radio RX start dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_f66fab2bd9ca95e764ec1163bf5d8b5d(const uint8_t *handle);
extern uint32_t sli_rail_f6dbb0a8d6338735e61b94958eb4964b(const uint8_t *handle, uint32_t channel);
extern uint32_t sli_rail_dadf1c52f26190429dcacf7151424c68(const uint8_t *handle, uint32_t channel);

uint32_t sli_rail_7a1b83c18f57d5dc8774009ae81ab08e(const uint8_t *handle, uint32_t channel)
{
    if (!sli_rail_f66fab2bd9ca95e764ec1163bf5d8b5d(handle)) {
        return 14;
    }
    uint32_t status = sli_rail_f6dbb0a8d6338735e61b94958eb4964b(handle, channel);
    if (status) {
        return status;
    }
    return sli_rail_dadf1c52f26190429dcacf7151424c68(handle, channel);
}
