/*
 * Reconstructed EFR32xG21 RAIL radio setup completion.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define RADIO_CONTROL (*(volatile uint32_t *)UINT32_C(0xb0001ea0))
#define RAC_COMMAND_SET (*(volatile uint32_t *)UINT32_C(0xb8021008))

typedef void (*radio_callback_t)(uint32_t first, uint32_t second);

extern radio_callback_t volatile sli_rail_e249e111bd82b72456bdb4a8b657bbcc[];
extern uint32_t sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(void *handle);
extern void sli_rail_f3943c2e36906a503d93e1ea68d18ac2(uint32_t enabled);
extern void sli_rail_a06f36e75bf41143ad151f38401105ae(void *handle);
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);

uint32_t sli_rail_dadf1c52f26190429dcacf7151424c68(void *handle)
{
    if (sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(handle)) {
        sli_rail_f3943c2e36906a503d93e1ea68d18ac2(1);
    }
    sli_rail_a06f36e75bf41143ad151f38401105ae(handle);
    uint32_t state = CORE_EnterCritical();
    RADIO_CONTROL = RADIO_CONTROL & ~(UINT32_C(1) << 5);
    RAC_COMMAND_SET = 2;
    sli_rail_e249e111bd82b72456bdb4a8b657bbcc[1](1, 1);
    CORE_ExitCritical(state);
    return 0;
}
