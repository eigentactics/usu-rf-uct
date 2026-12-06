/*
 * Reconstructed EFR32xG21 RAIL radio channel setup.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define RADIO_CHANNEL_FLAG (*(volatile uint8_t *)UINT32_C(0xb0001ec4))

typedef uint16_t channel_field_t __attribute__((may_alias));
typedef uint32_t radio_flags_t __attribute__((may_alias));

extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);
extern uint32_t sli_rail_a414401b72e85e008bc59287e035ef41(void *handle, uint16_t channel);
extern void sli_rail_3e587e95c937431090ed1e304e004f0f(void);
extern uint32_t sli_rail_eff06dff73e0f32be1552c4011c2dec9(void *handle, uint16_t channel, uint32_t option);
extern uint32_t sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(void *handle);

uint32_t sli_rail_f6dbb0a8d6338735e61b94958eb4964b(void *handle, uint16_t channel)
{
    const volatile unsigned char *cached = handle;
    uint32_t state = CORE_EnterCritical();
    uint32_t status = sli_rail_a414401b72e85e008bc59287e035ef41(handle, channel);
    if (status == 0) {
        sli_rail_3e587e95c937431090ed1e304e004f0f();
        status = sli_rail_eff06dff73e0f32be1552c4011c2dec9(handle, channel, 0);
        if (status == 0 && sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(handle)) {
            uint8_t flag = 0;
            if ((cached[37] & 1) && (*(const volatile radio_flags_t *)(cached + 148) & (1u << 10))) {
                flag = *(const volatile channel_field_t *)(cached + 298) == channel
                    || *(const volatile channel_field_t *)(cached + 300) == channel;
            }
            RADIO_CHANNEL_FLAG = flag;
        }
    }
    CORE_ExitCritical(state);
    return status;
}
