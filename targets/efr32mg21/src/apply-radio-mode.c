/*
 * Reconstructed EFR32xG21 RAIL radio mode transition.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define MODE_FLAGS (*(const volatile uint32_t *)UINT32_C(0xb800404c))
#define MODE_FLAGS_CLEAR (*(volatile uint32_t *)UINT32_C(0xb800604c))
#define MODE_FLAGS_SET (*(volatile uint32_t *)UINT32_C(0xb800504c))

typedef uint32_t radio_flags_t __attribute__((may_alias));
typedef void (*radio_callback_t)(uint32_t first, uint32_t second);

extern const volatile uint8_t sli_rail_417251fad03e6d4c34ea8c4282e6100d[4];
extern const volatile uint8_t sli_rail_0af1320fbfee9e6481c1437e22490236[4];
extern const volatile uint8_t sli_rail_6925835e9e41fb5ff23a481cbc0c61ad[4];
extern void *volatile RAIL_ActiveHandle;
extern volatile uint32_t sli_rail_5a9077e9c0cbcd4a8e8818747521397a;
extern radio_callback_t volatile sli_rail_e249e111bd82b72456bdb4a8b657bbcc[];
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);
extern uint32_t sli_rail_0e4fab607515a0ae94861cde84b8a317(void);
extern uint32_t sli_rail_7eff40ec14ab746668317fbad941367b(void);
extern void sli_rail_e56520736dccfc6b4febe00b533ea27a(uint32_t first, uint32_t second,
                                                     uint32_t third, uint32_t fourth,
                                                     uint32_t fifth, uint32_t sixth);
extern void sli_rail_cf4e885725a47449d7a6caf77bda2061(uint8_t mode, uint8_t items);
extern void sli_rail_415699d4fedc812ab5645a39d53b6366(uint8_t mode, uint8_t items, uint8_t extra);
extern void sli_rail_1161b5fbd248b16b9006cacb961f2bf2(void *state, uint32_t flags);
extern void sli_rail_57fa2c163b50cc6661e10e0e7662afb8(uint32_t previous);

void sli_rail_99f0e717b1ae5f07aeace88464176fa9(uint32_t mode, uint32_t notify)
{
    if (mode > 3) {
        return;
    }
    uint8_t setting = sli_rail_417251fad03e6d4c34ea8c4282e6100d[mode];
    uint8_t items = sli_rail_0af1320fbfee9e6481c1437e22490236[mode];
    uint8_t extra = sli_rail_6925835e9e41fb5ff23a481cbc0c61ad[mode];
    uint32_t state = CORE_EnterCritical();
    uint32_t restore = sli_rail_0e4fab607515a0ae94861cde84b8a317();
    if (restore) {
        sli_rail_e56520736dccfc6b4febe00b533ea27a(1, 0, 0, 0, 0, 0);
    }
    if (sli_rail_7eff40ec14ab746668317fbad941367b()) {
        sli_rail_e56520736dccfc6b4febe00b533ea27a(0, 0x8000, 0, 0, 0, 0);
    }
    uint32_t saved_flags = items ? MODE_FLAGS & 8 : 0;
    MODE_FLAGS_CLEAR = saved_flags;
    sli_rail_cf4e885725a47449d7a6caf77bda2061(setting, items);
    sli_rail_415699d4fedc812ab5645a39d53b6366(setting, items, extra);
    MODE_FLAGS_SET = saved_flags;
    if (restore) {
        unsigned char *handle = RAIL_ActiveHandle;
        uint32_t flags = *(const volatile radio_flags_t *)(handle + 148);
        sli_rail_1161b5fbd248b16b9006cacb961f2bf2(handle + 248, flags);
        uint32_t previous = sli_rail_5a9077e9c0cbcd4a8e8818747521397a;
        sli_rail_57fa2c163b50cc6661e10e0e7662afb8(previous);
        sli_rail_5a9077e9c0cbcd4a8e8818747521397a = UINT32_MAX;
    }
    if (notify) {
        sli_rail_e249e111bd82b72456bdb4a8b657bbcc[1](3, 0);
    }
    CORE_ExitCritical(state);
}
